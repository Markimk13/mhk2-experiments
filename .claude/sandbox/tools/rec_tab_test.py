"""The race recorder next to a real race with the game's pause page and the game out of focus (sandbox; no
keyboard, focus or mouse).

usage: rec_tab_test.py [--mode 1] [--track 0] [--out DIR]      (default runs\\rec_tab; about 70 s)

The test build keeps the game's own reaction to a lost focus (the other test builds drop it): the script
posts WM_KILLFOCUS / WM_SETFOCUS to the game's window, so the game stands still and opens its pause page
as it does when the player switches to another program, and no window of the PC changes its focus. Not the
same as the real thing: a fullscreen game also gets minimized; that part is done once with a minimized
window. The Windows key in fullscreen takes only the activation (WM_ACTIVATE, the byte 0x87B0DE): the build
keeps the fullscreen frame loop's check of that byte (windowed the loop sets it to 1), the script posts
WM_ACTIVATE inactive and returns by setting the byte and posting WM_SETFOCUS, the same code as the game's
WA_ACTIVE (a posted WA_ACTIVE would reach DefWindowProc's SetFocus). In the race: the pause page (6 s), the
focus lost (8 s), lost for 0.15 s, minimized (4 s), the Windows key (5 s), the focus lost again until the
recorder stops.

Prints what the race clock did meanwhile, the race's "shifts", the lengths, and writes clocks.png: the
picture's race clock at chosen race times, taken from the .mkv at media_time(); the number above each is
the race time it should show.
"""
import argparse
import ctypes
import json
import os
import shutil
import struct
import subprocess
import sys
import threading
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import ghostlib as G  # noqa: E402
import ghosttest as T  # noqa: E402
import harness as H  # noqa: E402
import pause_look as PL  # noqa: E402
import prep_fps  # noqa: E402
import race_recorder as R  # noqa: E402  (tools\, through patch_200cc's folder; see below)

if not hasattr(R, "Recorder"):           # the sandbox's own race_recorder.py only calls the public one
    sys.path.insert(0, os.path.join(TOOLS, "..", "..", "..", "tools"))
    del sys.modules["race_recorder"]
    import race_recorder as R
u32 = ctypes.windll.user32
KILLFOCUS, SETFOCUS, ACTIVATE = 8, 7, 6
ACTIVE = 0x87B0DE


def build(src, out):
    d = bytearray(open(src, "rb").read())
    prep_fps.patch(d, 0x00403652, "EB 76", b"\x74\x76")                            # pause page on focus loss
    prep_fps.patch(d, 0x004728F2, "C6 05 94 4F 5C 00 01", bytes.fromhex("C6 05 94 4F 5C 00 00"))
    prep_fps.patch(d, 0x00472D4D, "75 07", b"\xEB\x07")                            # ACTIVE as in fullscreen
    open(out, "wb").write(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", type=int, default=1)
    ap.add_argument("--track", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(TOOLS), "runs", "rec_tab"))
    a = ap.parse_args()
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(a.out)
    T.restore()
    exe = os.path.join(T.GAME, "tab_test.exe")
    build(T.NEW_EXE, exe)
    g = G.Game(exe)
    hwnd, inner = H.main_window(), g.u32(0x87B0C8)            # the window whose messages the game handles
    print("window %X, the game's own %X" % (hwnd, inner))
    pid = H.get_pid()
    rec = R.Recorder(a.out, {"data": True, "video": True, "audio": True, "merge": True, "quality": "normal"})
    print(rec.check() or "recorder ready")
    th = threading.Thread(target=rec._session, args=(pid,))

    def state():
        st = g.u32(g.u32(0x5E851C) + 4)
        return g.race_time(), g.read(0x5C4F94, 1)[0], g.read(st + PL.PAUSE_FLAG, 1)[0], g.read(ACTIVE, 1)[0]

    def until(t):
        while g.race_time() < t:
            time.sleep(0.002)

    def resume():
        st = g.u32(g.u32(0x5E851C) + 4)
        menu = g.u32(st + PL.PAUSE_MENU)
        t0 = time.time()
        while g.read(st + PL.PAUSE_FLAG, 1)[0]:
            g.write(menu + 0x160, struct.pack("<i", 1))          # "Weiter"
            if time.time() - t0 > 5:
                raise SystemExit("the pause page did not close")
            time.sleep(0.001)

    def away(seconds, what):
        before = state()
        what(True)
        time.sleep(0.1)
        early = state()
        time.sleep(max(0, seconds - 0.1))
        late = state()
        what(False)
        time.sleep(0.5)
        print("   race clock %.3f, after 0.1 s %.3f, at the end %.3f, 0.5 s after the return %.3f; pause page %d; "
              "focus / active at the end %d / %d" % (before[0], early[0], late[0], state()[0], state()[2], late[1], late[3]))

    def focus(out):
        u32.PostMessageW(inner, KILLFOCUS if out else SETFOCUS, 0, 0)

    def winkey(out):                                           # the Start menu in front of a fullscreen game
        if out:
            u32.PostMessageW(inner, ACTIVATE, 0, 0)            # WA_INACTIVE
        else:
            g.write(ACTIVE, b"\x01")
            u32.PostMessageW(inner, SETFOCUS, 0, 0)

    def minimize(out):
        focus(out)
        u32.ShowWindow(hwnd, 7 if out else 4)                  # SW_SHOWMINNOACTIVE, SW_SHOWNOACTIVATE
        if not out:
            u32.SetWindowPos(hwnd, 1, 0, 0, 0, 0, 0x13)        # behind all others, not activated

    try:
        g.write(ACTIVE, b"\x01")                                # a test game is never activated
        th.start()
        time.sleep(2)
        g.start_time_trial(2, a.track, a.mode)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.6))
        until(4.0)
        print("pause page, 6 s, from race clock %.3f" % state()[0])
        PL.pause(g)
        time.sleep(5.2)
        print("   at its end %.3f" % state()[0])
        resume()
        until(8.0)
        print("focus lost for 8 s:")
        away(8, focus)
        time.sleep(1)
        if state()[2]:
            resume()
        until(12.0)
        print("focus lost for 0.15 s:")
        away(0.15, focus)
        if state()[2]:
            resume()
        until(15.0)
        print("minimized for 4 s:")
        away(4, minimize)
        if state()[2]:
            resume()
        until(19.0)
        print("Windows key for 5 s:")
        away(5, winkey)
        if state()[2]:
            resume()
        until(23.0)
        print("focus lost at race clock %.3f, the recorder stops 1.5 s later" % state()[0])
        focus(True)
        time.sleep(1.5)
        print("   then at %.3f" % state()[0])
        rec.stop_event.set()
        th.join()
    finally:
        rec.stop_event.set()
        g.kill()
        if th.is_alive():
            th.join()
    pauses = [(p[0], p[1]) for p in rec.pauses.spans]
    print("recorder's pauses:", ["%.2f" % (b - x) if b else "open" for x, b in pauses])
    js = [f for f in os.listdir(a.out) if f.endswith(".json")]
    assert len(js) == 1, js
    m = json.load(open(os.path.join(a.out, js[0])))
    print("video_t %.3f  shifts %s" % (m["video_t"], m.get("shifts")))
    mkv = os.path.join(a.out, "video", m["video"])
    print("files:", os.listdir(os.path.join(a.out, "video")))
    print("length, video and audio streams:", R.probe(rec.ffmpeg, mkv))
    for s in ("v", "a"):
        r = subprocess.run([rec.ffmpeg, "-v", "info", "-nostats", "-i", mkv, "-map", "0:" + s, "-c", "copy", "-f", "null", "-",
                            "-progress", "pipe:1"], capture_output=True, text=True)
        print("   %s ends at %s" % (s, [x for x in r.stdout.split() if x.startswith("out_time=")][-1:]))
    times = [1, 3, 3.9, 4.5, 6, 7.9, 8.5, 10, 11.9, 12.5, 14, 14.9, 15.5, 17, 18.9, 19.5, 21, 22.5]
    pics = []
    for t in times:
        f = os.path.join(a.out, "c%05.2f.png" % t)
        subprocess.run([rec.ffmpeg, "-v", "error", "-y", "-ss", "%.3f" % (R.media_time(m, t) + 1 / 120), "-i", mkv, "-frames:v", "1",
                        "-vf", "crop=iw*0.27:ih*0.11:iw*0.73:0,scale=420:-2,pad=iw:ih+24:0:24:black,"
                        "drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='%.2f':fontcolor=yellow:fontsize=20:x=4:y=2" % t,
                        f], check=True)
        pics += ["-i", f] if os.path.exists(f) else []
    n = len(pics) // 2
    print("clocks.png: %d of %d pictures" % (n, len(times)))
    subprocess.run([rec.ffmpeg, "-v", "error", "-y", *pics, "-filter_complex",
                    "concat=n=%d:v=1,tile=3x%d" % (n, (n + 2) // 3), "-frames:v", "1", os.path.join(a.out, "clocks.png")], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
