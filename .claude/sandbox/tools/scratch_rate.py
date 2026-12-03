"""How often karts enter the game's collision animations (car+29Ch, `cstate`): 21 scratch and
16..19 crash, per minute and per kart, split into middle of the road (lat 0.2..0.8) and edge,
and how many of them came while steering (|steer| > 0.5). Each entry plays the game's collision
sound, so this counts the "crash sounds" a player hears.

usage: scratch_rate.py <recording.csv> [...] [--karts 1-6] [--min-speed 30]
Reads ai_race.py and race_recorder.py recordings. --karts picks kart numbers (default: all
karts that move).
"""
import argparse
import collections
import csv
import math

ap = argparse.ArgumentParser()
ap.add_argument("files", nargs="+")
ap.add_argument("--karts", default="")
ap.add_argument("--min-speed", type=float, default=30.0)
a = ap.parse_args()
pick = None
if a.karts:
    lo, _, hi = a.karts.partition("-")
    pick = set(range(int(lo), int(hi or lo) + 1))

for path in a.files:
    karts = collections.defaultdict(list)
    for r in csv.DictReader(open(path)):
        k = int(r["kart"])
        if pick is None or k in pick:
            karts[k].append(r)
    tot = collections.Counter()
    minutes = 0.0
    for k, rows in sorted(karts.items()):
        t0, t1 = float(rows[0]["t"]), float(rows[-1]["t"])
        if t1 - t0 < 5 or max(abs(float(r["vx"])) + abs(float(r["vz"])) for r in rows) < 10:
            continue
        minutes += (t1 - t0) / 60
        prev = None
        for r in rows:
            cs = r.get("cstate", "")
            if prev is not None and cs != prev and cs in ("16", "17", "18", "19", "21"):
                v = math.hypot(float(r["vx"]), float(r["vz"]))
                if v >= a.min_speed:
                    lat = float(r["lat"] or 0.5)
                    where = "middle" if 0.2 <= lat <= 0.8 else "edge"
                    kind = "scratch" if cs == "21" else "crash"
                    tot[kind + "/" + where] += 1
                    if abs(float(r["steer"] or 0)) > 0.5:
                        tot[kind + "/steering"] += 1
            prev = cs
    if not minutes:
        print(path, "no moving karts")
        continue
    keys = ("scratch/middle", "scratch/edge", "scratch/steering", "crash/middle", "crash/edge", "crash/steering")
    print("%-40s kart-min %5.1f  " % (path[-40:], minutes) + "  ".join("%s %5.1f" % (k, tot[k] / minutes) for k in keys) + "  (per kart-minute)")
