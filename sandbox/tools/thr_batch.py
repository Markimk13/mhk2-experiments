"""Races for the throttle sense (ai_thr): ai_race.py runs, three games at once.

usage: thr_batch.py <out dir> <name>:<ai_race args> [...] [--tracks 0,3,7] [--seconds 90] [--reps 1]

Each variant is a name and the ai_race.py arguments it adds (quoted, e.g.
"off:--cls 5 --tune 400,1000,400,400,400,200,800,100 --thr off"). Every variant runs on every
track, reps times, with fps200.exe and --physics60, into <out dir>/<name>_t<track>_r<rep>.csv.
Runs that already have their csv are skipped, so a batch can be resumed. A file <out dir>/stop
ends it after the running races.
"""
import os
import shlex
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.dirname(HERE)
GAMES = ("game", "game2", "game3")


def main():
    args = sys.argv[1:]
    opts = {"--tracks": "0,3,7", "--seconds": "90", "--reps": "1"}
    rest = []
    k = 0
    while k < len(args):
        if args[k] in opts:
            opts[args[k]] = args[k + 1]
            k += 2
        else:
            rest.append(args[k])
            k += 1
    out, variants = rest[0], rest[1:]
    os.makedirs(out, exist_ok=True)
    jobs = []
    for rep in range(int(opts["--reps"])):
        for t in opts["--tracks"].split(","):
            for v in variants:
                name, extra = v.split(":", 1)
                jobs.append((name, int(t), rep, extra))
    lock = threading.Lock()

    def worker(game):
        while True:
            if os.path.exists(os.path.join(out, "stop")):
                return
            with lock:
                todo = [j for j in jobs if not os.path.exists(csv_of(j)) and j not in taken]
                if not todo:
                    return
                j = todo[0]
                taken.add(j)
            name, t, rep, extra = j
            csv = csv_of(j)
            cmd = [sys.executable, os.path.join(HERE, "ai_race.py"), os.path.join(SANDBOX, game, "fps200.exe"),
                   csv + ".part", "--track", str(t), "--seconds", opts["--seconds"], "--physics60"] + shlex.split(extra)
            t0 = time.time()
            with open(csv + ".log", "w") as log:
                rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=SANDBOX)
            if rc == 0 and os.path.exists(csv + ".part"):
                os.replace(csv + ".part", csv)
            print("%s %s t%d r%d rc %d %.0f s" % (game, name, t, rep, rc, time.time() - t0), flush=True)

    def csv_of(j):
        name, t, rep, _ = j
        return os.path.join(out, "%s_t%d_r%d.csv" % (name, t, rep))

    taken = set()
    threads = []
    for n, g in enumerate(GAMES):
        th = threading.Thread(target=worker, args=(g,))
        th.start()
        threads.append(th)
        time.sleep(15)
    for th in threads:
        th.join()


if __name__ == "__main__":
    main()
