r"""Start a test build again and again and look at how each start ends.

usage: start_loop.py <exe name> <starts> [--folders game,game2,...] [--race N]

Each folder has its own process that starts the exe <starts> times: to the menu, with --race N also N races (time
trial, started like the menu does), then stops it. One line per start that did not get there, with the exit code (0 = the game
quit by itself, C0000005 = a crash, see harness.exit_text). The exits are also in sandbox\gameexits.log.
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H                                               # noqa: E402
import gameslot                                                   # noqa: E402


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def worker(folder, name, n, races):
    import ghostlib as G
    bad = 0
    exe = os.path.join(gameslot.SANDBOX, folder, name)
    for k in range(n):
        g = None
        t0 = time.time()
        try:
            g = G.Game(exe)
            for r in range(races):
                g.start_time_trial(1 + r % 4, (k + r) % 8)
        except (SystemExit, OSError, AssertionError) as e:
            bad += 1
            p = list(H._own.values())[-1] if H._own else None
            code = p.poll() if p else None
            print("%s %s start %d after %.1f s: %r, exit %s" % (time.strftime("%H:%M:%S"), folder, k + 1, time.time() - t0, e,
                                                                 "none, it runs" if code is None else H.exit_text(code & 0xFFFFFFFF)), flush=True)
        H.stop_game()
        time.sleep(0.3)
    print("%s: %d starts, %d failed" % (folder, n, bad), flush=True)
    return bad


def main():
    name, n = sys.argv[1], int(sys.argv[2])
    if "--one" in sys.argv:
        raise SystemExit(1 if worker(opt("--one", ""), name, n, int(opt("--race", 0))) else 0)
    folders = opt("--folders", "game,game2,game3,game4,game5,game6").split(",")
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), name, str(n), "--one", f, "--race", opt("--race", "0")]) for f in folders]
    raise SystemExit(1 if any([p.wait() for p in ps]) else 0)


if __name__ == "__main__":
    main()
