"""Time a build's start and close (sandbox; no keyboard, focus or mouse).

usage: startclose_time.py <build dir> [<build dir> ...] [--runs N]

For each build (a patcher output) it makes a test build (prep_class5.py) in a free game folder,
starts it N times (default 3) and measures:
  start  the process start (its pid file) to "GameMK2::Init done" in log.txt (the main menu)
  close  WM_CLOSE posted to the game's window to the end of the process
The builds take turns, so a slow phase of the PC hits all of them alike. Test builds never ask
GitHub (the update check is off in them), so a delay of the update check does not show here.
"""
import ctypes
import ctypes.wintypes as W
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gameslot     # noqa: E402
import ghosttest as T   # noqa: E402
import harness as H     # noqa: E402

u32 = ctypes.WinDLL("user32")
WM_CLOSE = 0x0010


def windows_of(pid):
    found = []
    proc = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)

    def cb(hwnd, _):
        p = W.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True
    u32.EnumWindows(proc(cb), 0)
    return found


def run_once(build, tag):
    exe = os.path.join(T.GAME, "startclose_%s.exe" % tag)
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "200"],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    pidfile = os.path.join(T.GAME, "game.pid")
    log = os.path.join(T.GAME, "log.txt")
    for f in (pidfile, log):
        if os.path.exists(f):
            os.remove(f)
    box = {}
    th = threading.Thread(target=lambda: box.setdefault("p", gameslot.spawn(exe)), daemon=True)
    th.start()
    while not os.path.exists(pidfile):
        time.sleep(0.002)
    t0 = time.perf_counter()
    while True:
        try:
            if "GameMK2::Init done" in open(log, "r", encoding="latin-1").read():
                break
        except OSError:
            pass
        if time.perf_counter() - t0 > 60:
            raise SystemExit("no menu after 60 s")
        time.sleep(0.01)
    t_start = time.perf_counter() - t0
    th.join()
    p = box["p"]
    time.sleep(2.0)                                     # the menu settles
    hw = windows_of(p.pid)
    if not hw:
        raise SystemExit("no window of pid %d" % p.pid)
    t1 = time.perf_counter()
    for h in hw:
        u32.PostMessageW(h, WM_CLOSE, 0, 0)
    try:
        p.wait(30)
        t_close = time.perf_counter() - t1
    except subprocess.TimeoutExpired:
        H.kernel32.TerminateProcess(int(p._handle), H.STOP_CODE)
        p.wait()
        t_close = None
    return t_start, t_close


def main():
    args = sys.argv[1:]
    runs = 3
    if "--runs" in args:
        i = args.index("--runs")
        runs = int(args[i + 1])
        del args[i:i + 2]
    res = {b: [] for b in args}
    for n in range(runs):
        for k, b in enumerate(args):
            r = run_once(b, "b%d" % k)
            res[b].append(r)
            print("%s run %d: start %.2f s, close %s" % (b, n + 1, r[0], "%.2f s" % r[1] if r[1] is not None else "no exit (killed)"),
                  flush=True)
    for b, rs in res.items():
        st = sorted(r[0] for r in rs)
        cl = sorted(r[1] for r in rs if r[1] is not None)
        print("%s: start median %.2f s, close median %s" % (b, st[len(st) // 2], "%.2f s" % cl[len(cl) // 2] if cl else "-"))


if __name__ == "__main__":
    main()
