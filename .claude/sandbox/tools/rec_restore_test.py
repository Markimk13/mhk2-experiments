"""Does the video come back after the game's window was minimized and restored? (sandbox; no keyboard, focus
or mouse)

usage: rec_restore_test.py [--out DIR] [--cases A,B,...]     (default runs\\rec_restore; about 2 min)

The race recorder films a test game in its menu (the background moves). A fullscreen game that loses the
activation gets minimized by Windows and restored on return; Windows' capture then sends one frame of the
minimized window (160x26). Each case does that with the test game's window (SW_SHOWMINNOACTIVE /
SW_SHOWNOACTIVATE, no activation) and the game's own messages (WM_KILLFOCUS / WM_SETFOCUS posted), in a
different order:
  A  minimized 3 s while the game draws
  B  focus lost, minimized, 3 s, restored, focus back
  C  focus lost, minimized, 3 s, restored, 3 s without drawing, focus back
  D  focus lost, minimized, 3 s, focus back, 2 s drawing while minimized, restored
  E  focus lost, the window 160x26 (the size Windows' capture saw of the minimized fullscreen game), 3 s,
     its size back, focus back
  F  as E, minimized while small
  G  focus lost, 160x26, focus back, 3 s drawing small, size back
  S  the game suspended for 4 s (NtSuspendProcess): it draws nothing and still counts as in front, as the
     game did for the stuck capture of 2026-12-20 22-38-53; the recorder must go on in a new file
After each case the game draws for 6 s. The video's frozen stretches (ffmpeg freezedetect, 1 s) and the
number of frames after each resume until the picture moves again are printed.
"""
import argparse
import ctypes
import ctypes.wintypes
import os
import shutil
import subprocess
import sys
import threading
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import ghostlib as G  # noqa: E402
import ghosttest as T  # noqa: E402
import harness as H  # noqa: E402
import prep_fps  # noqa: E402
import pause_look  # noqa: E402,F401  (puts tools\ on the path, as in rec_tab_test.py)
import race_recorder as R  # noqa: E402

if not hasattr(R, "Recorder"):
    sys.path.insert(0, os.path.join(TOOLS, "..", "..", "..", "tools"))
    del sys.modules["race_recorder"]
    import race_recorder as R

u32 = ctypes.windll.user32
KILLFOCUS, SETFOCUS = 8, 7
MIN, SHOW = 7, 4                     # SW_SHOWMINNOACTIVE, SW_SHOWNOACTIVATE


def build(src, out):
    d = bytearray(open(src, "rb").read())
    prep_fps.patch(d, 0x004728F2, "C6 05 94 4F 5C 00 01", bytes.fromhex("C6 05 94 4F 5C 00 00"))
    open(out, "wb").write(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(TOOLS), "runs", "rec_restore"))
    ap.add_argument("--cases", default="A,B,C,D,E,F,G,S")
    a = ap.parse_args()
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(a.out)
    T.restore()
    exe = os.path.join(T.GAME, "restore_test.exe")
    build(T.NEW_EXE, exe)
    g = G.Game(exe)
    hwnd, inner = H.main_window(), g.u32(0x87B0C8)
    pid = H.get_pid()
    rec = R.Recorder(a.out, {"data": False, "video": True, "audio": False, "merge": False, "quality": "normal"})
    print(rec.check() or "recorder ready")
    th = threading.Thread(target=rec._session, args=(pid,))
    marks = []                        # (case, wall clock of the resume)

    def focus(out):
        u32.PostMessageW(inner, KILLFOCUS if out else SETFOCUS, 0, 0)

    def show(out):
        u32.ShowWindow(hwnd, MIN if out else SHOW)
        if not out:
            u32.SetWindowPos(hwnd, 1, 0, 0, 0, 0, 0x13)        # behind all others, not activated

    rect = ctypes.wintypes.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(rect))

    def tiny(out):                    # the size Windows gives a minimized window, as a fullscreen game's capture saw it
        w, h = (160, 26) if out else (rect.right - rect.left, rect.bottom - rect.top)
        u32.SetWindowPos(hwnd, 1, 0, 0, w, h, 0x12)            # SWP_NOMOVE | SWP_NOACTIVATE, behind all others

    k32 = ctypes.windll.kernel32
    nt = ctypes.windll.ntdll
    k32.OpenProcess.restype = ctypes.c_void_p
    hp = k32.OpenProcess(0x0800, False, pid)                   # PROCESS_SUSPEND_RESUME, this test's own game

    def suspend(out):
        (nt.NtSuspendProcess if out else nt.NtResumeProcess)(ctypes.c_void_p(hp))

    steps = {"S": [(suspend, True, 4), (suspend, False, 0)],
             "E": [(focus, True, 0.2), (tiny, True, 3), (tiny, False, 0.2), (focus, False, 0)],
             "F": [(focus, True, 0.2), (tiny, True, 0.5), (show, True, 3), (show, False, 0.2), (tiny, False, 0.2), (focus, False, 0)],
             "G": [(focus, True, 0.2), (tiny, True, 1), (focus, False, 3), (tiny, False, 0)],
             "A": [(show, True, 3), (show, False, 0)],
             "B": [(focus, True, 0.2), (show, True, 3), (show, False, 0.2), (focus, False, 0)],
             "C": [(focus, True, 0.2), (show, True, 3), (show, False, 3), (focus, False, 0)],
             "D": [(focus, True, 0.2), (show, True, 3), (focus, False, 2), (show, False, 0)]}
    try:
        th.start()
        time.sleep(6)
        for c in a.cases.split(","):
            print("case", c)
            for fn, out, wait in steps[c]:
                fn(out)
                time.sleep(wait)
            marks.append((c, time.time()))
            time.sleep(6)
        rec.stop_event.set()
        th.join()
    finally:
        rec.stop_event.set()
        g.kill()
        if th.is_alive():
            th.join()
    print("pauses:", [("%.2f" % (x - rec.pauses.spans[0][0]), "%.2f" % (b - x) if b else "open") for x, b in rec.pauses.spans])
    vids = sorted(f for f in os.listdir(os.path.join(a.out, "video")) if f.endswith(".mkv"))
    print("files:", vids)
    import json
    for v in vids:
        mkv = os.path.join(a.out, "video", v)
        info = json.load(open(mkv[:-4] + ".json"))
        import datetime
        start = datetime.datetime.fromisoformat(info["start"]).timestamp()
        r = subprocess.run([rec.ffmpeg, "-hide_banner", "-nostats", "-i", mkv, "-vf", "scale=320:-2,freezedetect=n=0.0005:d=0.5",
                            "-f", "null", "-"], capture_output=True, text=True)
        fr = [float(x.split(": ")[1]) for x in r.stderr.split("\n") if "freeze_start" in x or "freeze_end" in x]
        print(v, "frozen stretches (video s):", [("%.2f" % fr[i], "%.2f" % fr[i + 1] if i + 1 < len(fr) else "end")
                                                 for i in range(0, len(fr), 2)])
        length = R.probe(rec.ffmpeg, mkv)[0]
        print("   from %s, %.2f s long" % (info["start"][11:], length))
        for c, w in marks:
            t = rec.pauses.clock(w) - rec.pauses.clock(start)
            if not 0 <= t <= length:
                continue
            hit = [(s, e) for s, e in zip(fr[0::2], fr[1::2] + [1e9]) if s <= t + 0.6 and e > t]
            print("   case %s: resume at video %.2f s, %s" % (c, t, "frozen until %.2f (%d frames)" % (
                hit[0][1], round((hit[0][1] - t) * 60)) if hit else "moving"))
    os.remove(exe) if os.path.exists(exe) else None
    return 0


if __name__ == "__main__":
    sys.exit(main())
