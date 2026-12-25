"""Variants of a thr_batch.py run side by side: per track and variant the laps per kart race, flips
per kart minute, share of time on the back (up axis y below 0) and nose up (forward axis y above
0.26); last the mean of the per-track lap ratios against a reference variant.

usage: thr_summary.py <batch dir> [--ref base] [--player]
"""
import csv
import glob
import math
import os
import re
import sys
from collections import defaultdict


def race_stats(fn, player=False):
    prog, flips, upside, n, back, nose = {}, 0, {}, 0, 0, 0
    secs = defaultdict(float)
    last = {}
    for r in csv.DictReader(open(fn)):
        k = int(r["kart"])
        if k == 0 and not player:
            continue
        t, pr = float(r["t"]), float(r["prog"])
        uy, fy = float(r["uy"]), float(r["fy"])
        if k not in prog:
            prog[k] = [pr, pr]
        prog[k][1] = max(prog[k][1], pr)
        n += 1
        back += uy < 0
        nose += fy > 0.26 and uy > 0
        if uy < 0 and not upside.get(k):
            flips += 1
            upside[k] = True
        elif uy > 0.5:
            upside[k] = False
        if k in last:
            secs[k] += t - last[k]
        last[k] = t
    laps = sum(b - a for a, b in prog.values()) / len(prog)
    return laps, 60.0 * flips / sum(secs.values()), back / n, nose / n


def main():
    d = sys.argv[1]
    ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else "base"
    player = "--player" in sys.argv
    res = defaultdict(lambda: defaultdict(list))
    for fn in sorted(glob.glob(os.path.join(d, "*.csv"))):
        m = re.match(r"(.+)_t(\d+)_r(\d+)\.csv$", os.path.basename(fn))
        if m:
            res[m.group(1)][int(m.group(2))].append(race_stats(fn, player))
    tracks = sorted({t for v in res.values() for t in v})
    print("%-10s" % "variant" + "".join("   t%d laps flips back nose" % t for t in tracks) + "   laps vs %s" % ref)
    for name in sorted(res, key=lambda x: (x != ref, x)):
        line = "%-10s" % name
        ratios = []
        for t in tracks:
            rs = res[name].get(t)
            if not rs:
                line += " " * 27
                continue
            mean = [sum(x[i] for x in rs) / len(rs) for i in range(4)]
            line += "   %7.3f %5.2f %3.0f%% %3.0f%%" % (mean[0], mean[1], 100 * mean[2], 100 * mean[3])
            rr = res[ref].get(t)
            if rr:
                ratios.append(mean[0] / (sum(x[0] for x in rr) / len(rr)))
        if ratios:
            line += "   %+6.1f %%" % (100 * (math.prod(ratios) ** (1 / len(ratios)) - 1))
        print(line)


if __name__ == "__main__":
    main()
