"""The run-out after the finish (issue #16, `runout`): per kart of an ai_race.py recording, the
race time at its finish (the lines "lap: kart K lap 3 at T" of ai_race.py's output), the metres
it drove after that until it brakes with no throttle, the metres until it stands, and its top
speed between 30 and 90 m of the run-out.

usage: runout_check.py <race csv> <ai_race.py output> [--laps 3]
"""
import argparse
import csv
import math
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("log")
    ap.add_argument("--laps", type=int, default=3)
    a = ap.parse_args()
    t_lap = {}
    for line in open(a.log, encoding="latin-1"):
        w = line.split()
        if line.startswith("lap: kart") and int(w[4]) == a.laps:
            t_lap[int(w[2])] = float(w[6])
    rows = defaultdict(list)
    with open(a.csv, newline="") as f:
        for r in csv.DictReader(f):
            rows[int(r["knum"])].append(r)
    fin = {}
    for k, rs in sorted(rows.items()):
        t_fin = None
        dist = stop_d = brake_d = None
        last = None
        vmax = 0.0
        for r in rs:
            t = float(r["t"])
            v = math.sqrt(float(r["vx"]) ** 2 + float(r["vy"]) ** 2 + float(r["vz"]) ** 2)
            if t_fin is None:
                if k in t_lap and t >= t_lap[k]:
                    t_fin, dist, last = t, 0.0, t
                continue
            dist += v * (t - last)
            last = t
            vmax = max(vmax, v) if 30 < dist < 90 else vmax
            if brake_d is None and float(r["brk"]) > 0.15 and float(r["thr"]) <= 0.0:
                brake_d = dist
            if brake_d is not None and stop_d is None and v < 0.5:
                stop_d = dist
        if t_fin is None:
            print("kart %2d: no finish (progress %.3f at %.1f s)" % (k, float(rs[-1]["prog"]), float(rs[-1]["t"])))
            continue
        fin[k] = t_fin
        print("kart %2d: finish %6.1f s, brake from %s m, stands at %s m, top at 30..90 m %.0f km/h" % (
            k, t_fin, "%.0f" % brake_d if brake_d is not None else "-",
            "%.0f" % stop_d if stop_d is not None else "-", vmax * 3.6))
    print("finished: %d of %d karts" % (len(fin), len(rows)))


if __name__ == "__main__":
    main()
