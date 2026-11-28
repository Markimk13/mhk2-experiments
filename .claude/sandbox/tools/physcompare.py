"""Scripted drives of the player's kart with several test builds, side by side (issue #32: the
finer physics steps of the 60-FPS-Fahrphysik switch against the reference build).

usage (from .claude/sandbox): py tools/physcompare.py <outdir> <game dir>:<exe>[:on|off] [...] [--cls 4 2] [--track 0]

Per build and class: physruns.py's two plans (a straight launch "0.5:1:0:0,3.6" and a full-lock
turn "0.5:1:0:0,2.3:1:1:0,3.2"), driven with drive.py, and physruns.py's summary of them: median
frame length, rest height, speed after 2.0 / 3.0 / 3.5 s, the share of the load off the wheels,
the lateral acceleration and slip angle in the turn. The switch is set in the game folder's
settings.dat with the patcher before each build (default on). Builds in different game folders
run side by side (one thread per folder).
"""
import argparse
import os
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import physruns  # noqa: E402

PATCHER = os.path.join(ROOT, "tools", "patch_200cc.py")


def drive_all(outdir, game, exe, switch, classes, track, log):
    for cls in classes:
        subprocess.run([sys.executable, PATCHER, "--physics60", switch, os.path.join(game, "settings.dat")],
                       check=True, stdout=subprocess.DEVNULL)
        name = "%s_%s_c%d" % (exe.replace(".exe", ""), switch, cls)
        for plan_name, plan in physruns.PLANS.items():
            dst = os.path.join(outdir, "%s_%s.csv" % (name, plan_name))
            r = subprocess.run([sys.executable, os.path.join(HERE, "drive.py"), os.path.join(game, exe), dst,
                                "--plan", plan, "--cls", str(cls), "--track", str(track)],
                               capture_output=True, text=True, timeout=300)
            log.append("%s %s: %s" % (name, plan_name, (r.stdout or r.stderr).strip()[-120:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("builds", nargs="+")
    ap.add_argument("--cls", type=int, nargs="+", default=[4])
    ap.add_argument("--track", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    by_game = {}
    names = []
    for b in a.builds:
        parts = b.split(":")
        game, exe, switch = parts[0], parts[1], parts[2] if len(parts) > 2 else "on"
        by_game.setdefault(game, []).append((exe, switch))
        for cls in a.cls:
            names.append("%s_%s_c%d" % (exe.replace(".exe", ""), switch, cls))
    log = []
    threads = []
    for game, items in by_game.items():
        def lane(game=game, items=items):
            for exe, switch in items:
                drive_all(a.outdir, game, exe, switch, a.cls, a.track, log)
        t = threading.Thread(target=lane)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    for line in log:
        print(line)
    print("build/class          step ms  rest height  v(2.0s)  v(3.0s)  v(3.5s)  load off wheels  turn lat.acc  slip deg")
    for n in names:
        try:
            r = physruns.summarize(a.outdir, n)
        except (OSError, IndexError, ZeroDivisionError) as e:
            print("%-20s no data (%s)" % (n, e))
            continue
        print("%-20s %7.2f  %11.4f  %7.2f  %7.2f  %7.2f  %14.1f%%  %12.1f  %8.1f" % r)


if __name__ == "__main__":
    main()
