"""Top speed and laps of the computer karts in ai_race.py / opp_races.py recordings.

usage: opp_speed.py <folder or csv> [...]

Per recording group (the file name without _r<n>.csv): the computer karts' speed over the ground
(99th percentile of each kart, in km/h, so single frames after a reset do not count), the
fastest kart, and the mean laps (car+220h, last minus first row). Made for issue #15 (Tempo
above 100 % and the top speed of the computer karts).
"""
import collections
import csv
import glob
import math
import os
import re
import sys


def one(path):
    speeds, first, last = collections.defaultdict(list), {}, {}
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["kart"] == "0":
                continue
            k = int(r["kart"])
            speeds[k].append(math.hypot(float(r["vx"]), float(r["vz"])) * 3.6)
            first.setdefault(k, float(r["prog"]))
            last[k] = float(r["prog"])
    p99 = {k: sorted(v)[int(0.99 * (len(v) - 1))] for k, v in speeds.items()}
    laps = {k: last[k] - first[k] for k in last}
    return p99, laps


def main():
    files = []
    for a in sys.argv[1:]:
        files += sorted(glob.glob(os.path.join(a, "*.csv"))) if os.path.isdir(a) else [a]
    groups = collections.defaultdict(list)
    for f in files:
        groups[re.sub(r"_r\d+\.csv$", "", os.path.basename(f))].append(f)
    print("%-28s %5s %10s %10s %8s" % ("group", "races", "mean km/h", "max km/h", "laps"))
    for g, fs in sorted(groups.items()):
        sp, lp = [], []
        for f in fs:
            p99, laps = one(f)
            sp += p99.values()
            lp += laps.values()
        print("%-28s %5d %10.0f %10.0f %8.2f" % (g, len(fs), sum(sp) / len(sp), max(sp), sum(lp) / len(lp)))


if __name__ == "__main__":
    main()
