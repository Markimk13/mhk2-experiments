"""The race recorder leaves out the time the player is tabbed out, picture and sound alike: measured on a
window that shows its time as a bar code and plays a tone each second (av_source.py), no game (sandbox).

usage: rec_pause_test.py [OUT DIR]        (default runs\\rec_pause; about 40 s; needs ffmpeg)

Runs race_recorder.Recorder itself (video, audio, merge) on the source's process; only the question "is
the game in front" is answered by this script's plan: out at the start, a short loss of the focus, two
pauses, out at the end. Then every frame's bar code and every tone of the finished .mkv is compared with
the time it should have (Pauses.clock). Prints the numbers and PASS / FAIL.
"""
import array
import ctypes
import ctypes.wintypes
import os
import shutil
import statistics
import subprocess
import sys
import threading
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "..", "..", "..", "tools"))
import race_recorder as R  # noqa: E402

# seconds after the start: out from .. to; the source draws nothing then, like the game
PLAN = [(0.0, 2.0), (6.0, 6.2), (9.0, 15.0), (19.0, 20.5), (25.0, 99.0)]
END = 27.0
SOURCE_DELAY = 80               # ms, see av_source.py


def frames(ffmpeg, path):
    """[(second in the file, time.time() in ms modulo 2^31 of the bar code or None when unreadable)] per frame"""
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", path, "-map", "0:v", "-vf", "scale=64:48:flags=area,format=gray",
                          "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True).stdout
    out = []
    for n in range(len(raw) // 3072):
        bits = [raw[n * 3072 + (8 * (k // 8) + 3) * 64 + 8 * (k % 8) + 3] > 127 for k in range(32)]
        out.append((n / 60, sum(b << k for k, b in enumerate(bits[:31])) if bits[31] != bits[0] else None))
    return out


def tones(ffmpeg, path):
    """(seconds in the file at which a tone begins, to 1 ms; length of the sound)"""
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", path, "-map", "0:a", "-ac", "1", "-ar", "48000", "-af",
                          "aresample=async=1:first_pts=0", "-f", "f32le", "-"], capture_output=True).stdout
    a = array.array("f", raw)
    env = [sum(map(abs, a[i:i + 48])) for i in range(0, len(a), 48)]
    limit = max(max(env) * 0.4, 1e-4)
    starts, last = [], -1000
    for i, e in enumerate(env):
        if e > limit:
            if i - last > 300:
                starts.append(i / 1000)
            last = i
    return starts, len(a) / 48000


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SANDBOX, "runs", "rec_pause")
    shutil.rmtree(os.path.join(out, "video"), ignore_errors=True)
    src = subprocess.Popen([sys.executable, os.path.join(TOOLS, "av_source.py"), "45"]
                           + ["%g-%g" % x for x in PLAN], stdout=subprocess.PIPE)
    begin = float(src.stdout.readline().split()[1])
    pid = src.pid
    k32 = ctypes.WinDLL("kernel32")          # "py" may start python.exe as a child: take the window's owner
    hwnd = ctypes.windll.user32.FindWindowW("mhk2_av_source", None)
    owner = ctypes.wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    pid = owner.value or pid
    t0 = [None]

    def fake(_p):
        t0[0] = begin
        return lambda: any(a <= time.time() - t0[0] < b for a, b in PLAN)
    R.tabbed_out = fake
    films = []

    class Film(R.VideoCapture):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            films.append(self)
    R.VideoCapture = Film
    rec = R.Recorder(out, {"data": False, "video": True, "audio": True, "merge": True, "quality": "small"})
    err = rec.check()
    if err:
        sys.exit(err)
    th = threading.Thread(target=rec._session, args=(pid,))
    th.start()
    while not t0[0] or time.time() < t0[0] + END:
        time.sleep(0.05)
    rec.stop_event.set()
    th.join()
    src.kill()
    files = sorted(os.listdir(os.path.join(out, "video")))
    print("files:", files)
    path = os.path.join(out, "video", files[0])
    spans = rec.pauses.spans
    print("pauses:", [[round(a - t0[0], 2), b and round(b - t0[0], 2)] for a, b in spans])
    clock = rec.pauses.clock
    base = int(t0[0] * 1000) & ~0x7FFFFFFF
    shown = [(sec, ms and (base + ms) / 1000) for sec, ms in frames(rec.ffmpeg, path)]
    length = len(shown) / 60
    print("frames %d (%.2f s), unreadable bar codes %d" % (len(shown), length, sum(w is None for _, w in shown)))
    good = [(sec, w, clock(w) - sec) for sec, w in shown if w and not any(a <= w < (b or 1e12) for a, b in spans)]
    med = statistics.median(o for _, _, o in good)          # the time of the file's second 0
    start = 1000 * (clock(films[0].started) - med)
    print("the recorder's start of the video: %+.0f ms against the bar code" % start)
    dev = sorted(1000 * (o - med) for _, _, o in good)
    print("picture against the pauses' clock: 1%%..99%% of the frames %+.0f .. %+.0f ms, worst %+.0f %+.0f" % (
        dev[len(dev) // 100], dev[-1 - len(dev) // 100], dev[0], dev[-1]))
    ts, alen = tones(rec.ffmpeg, path)
    rows = []
    ends = [b for a, b in spans if b] + [1e12]
    for lo, hi in zip(ends, ends[1:]):
        sel = [x for x in good if lo <= x[1] < hi]
        if not sel:
            continue
        seen = []
        for s in ts:                        # the wall clock the picture shows when a tone begins
            near = min(sel, key=lambda x: abs(x[0] - s))           # (file times: both streams start at 0)
            if abs(near[0] - s) < 0.02:
                w = near[1] + s - near[0]
                seen.append(1000 * (w - round(w)))
        rows.append((1000 * (statistics.median(x[2] for x in sel) - med), statistics.median(seen) if seen else None))
        print("from %5.2f s: picture %+.0f ms; %d tones, each %s ms after the full second in the picture" % (
            lo - t0[0], rows[-1][0], len(seen), ", ".join("%.0f" % x for x in seen)))
    want = clock(t0[0] + END) - clock(t0[0])
    print("(the source itself plays a tone about %d ms late: Windows' waveOut)" % SOURCE_DELAY)
    print("length: picture %.2f s, sound %.2f s; %.2f s in front" % (length, alen, want))
    tone = [r[1] for r in rows if r[1] is not None]
    ok = len(files) == 1 and len(rows) >= 3 and all(abs(r[0]) < 25 for r in rows) and len(tone) == len(rows) \
        and max(abs(x - SOURCE_DELAY) for x in tone) < 35 and abs(start) < 30 and want - 4 < length < want + 0.5 and abs(alen - length) < 0.3
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
