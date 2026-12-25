"""Watch a test game while ai_race.py loads a race (issue #16, more karts): every 2 s whether the
game still runs, the titles of its windows (an error box is a second window) and how long its
log.txt is. When the log stops growing for 15 s, one picture of each window. Once the race has
loaded (the second "GameMK2::Init done"), pictures of the game at 1, 4 and 10 s (race*.png).

usage: karts_probe.py <out dir> <ai_race.py arguments...>
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
import optest as O

HERE = os.path.dirname(os.path.abspath(__file__))


def pid_of(image):
    """The pid of the one running process with this exe name (each test build has its own name)."""
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s" % image, "/FO", "CSV", "/NH"],
                       capture_output=True, text=True, errors="replace")
    pids = [int(line.split('","')[1]) for line in r.stdout.splitlines() if line.startswith('"')]
    return pids[0] if len(pids) == 1 else 0


def titles(pid):
    return [(w[0], "%s [%s]" % (w[2], w[3])) for w in H.windows(pid)]


def main():
    out = sys.argv[1]
    args = sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    exe = os.path.abspath(args[0])
    log = os.path.join(os.path.dirname(exe), "log.txt")
    pidfile = os.path.join(os.path.dirname(exe), "game.pid")
    race = subprocess.Popen([sys.executable, os.path.join(HERE, "ai_race.py")] + args,
                            stdout=open(os.path.join(out, "ai_race.txt"), "w"), stderr=subprocess.STDOUT)
    last_len, still, shot = -1, 0.0, False
    loaded, pics = None, [1.0, 4.0, 10.0]
    while race.poll() is None:
        time.sleep(0.5)
        try:
            text = open(log, encoding="latin-1").read()
        except OSError:
            text = ""
        if loaded is None and text.count("GameMK2::Init done") >= 2:
            loaded = time.time()
        if loaded is not None and pics and time.time() - loaded >= pics[0]:
            try:
                gpid = pid_of(os.path.basename(exe))    # this build's game, whatever game.pid says
                w = H.windows(gpid) if gpid else []
                if not w or w[0][2] != "Moorhuhn Kart 2":     # never a picture of another window
                    raise RuntimeError("no game window: %r" % (w[:1],))
                H.set_pidfile(os.path.join(out, "probe.pid"))
                open(os.path.join(out, "probe.pid"), "w").write(str(gpid))
                O.shot(os.path.join(out, "race%02d.png" % pics[0]))    # the window's own surface
            except Exception as e:
                print("shot failed:", e)
            pics.pop(0)
        if int(time.time() * 2) % 4:
            continue
        size = os.path.getsize(log) if os.path.exists(log) else 0
        try:
            pid = int(open(pidfile).read().split()[0])
        except (OSError, ValueError, IndexError):
            pid = 0
        wins = titles(pid) if pid else []
        still = still + 2.0 if size == last_len else 0.0
        last_len = size
        print("%5.0f s log %7d pid %d windows %s" % (time.time(), size, pid, [t for _, t in wins]), flush=True)
        if still >= 15 and not shot and wins:
            for k, (hwnd, _) in enumerate(wins):
                try:
                    w, h, bgra = H.capture(hwnd)
                    rgb = bytearray(w * h * 3)
                    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
                    H.write_png(os.path.join(out, "win%d.png" % k), w, h, bytes(rgb))
                except Exception as e:
                    print("shot failed:", e)
            shot = True
    print("ai_race.py exit", race.returncode)


if __name__ == "__main__":
    main()
