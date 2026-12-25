"""Wheelies and flips of the computer karts in ai_race.py recordings.

usage: flip_report.py <race.csv> [...] [--player]

Per speed band (units/s; x 3.6 = km/h) of the computer karts (kart 0, the player, only with
--player): frames, share with the nose up (forward axis y = fy above 0.26, 15 degrees), share
with both front wheels off the ground while a rear wheel touches it (wheels 0 and 1 are the front
ones: see FRONT), share upside down (up axis y below 0) and with no wheel down, the mean throttle.
Then per kart: flips (up axis y going below 0, counted once until it is above 0.5 again).
The forward axis is the frame matrix' first row (chassis x points forward in karts.txt).
"""
import csv
import math
import sys
from collections import defaultdict

FRONT = (0, 1)           # wheel indices of the front axle (checked by check_front below)
BANDS = (0, 10, 20, 30, 45, 60, 80, 1e9)


def band(v):
    for k in range(len(BANDS) - 1):
        if v < BANDS[k + 1]:
            return k
    return len(BANDS) - 2


def main():
    files = [f for f in sys.argv[1:] if not f.startswith("--")]
    player = "--player" in sys.argv
    st = defaultdict(lambda: [0, 0, 0, 0, 0, 0.0])
    flips = defaultdict(int)
    upside = {}
    corr = [[0, 0], [0, 0]]       # nose up: [front off, rear off] counts, to check FRONT
    total_t = defaultdict(float)
    prog = {}
    for fn in files:
        last_t = {}
        for r in csv.DictReader(open(fn)):
            k = int(r["kart"])
            if k == 0 and not player:
                continue
            t = float(r["t"])
            key = (fn, k)
            v = math.sqrt(float(r["vx"]) ** 2 + float(r["vy"]) ** 2 + float(r["vz"]) ** 2)
            fy, uy = float(r["fy"]), float(r["uy"])
            c = [int(r["c%d" % w]) != 0 for w in range(4)]
            rear = [w for w in range(4) if w not in FRONT]
            s = st[band(v)]
            s[0] += 1
            nose = fy > 0.26
            s[1] += nose
            s[2] += (not any(c[w] for w in FRONT)) and any(c[w] for w in rear)
            s[3] += uy < 0
            s[4] += not any(c)
            s[5] += float(r["thr"] or 0)
            if nose and uy > 0:
                corr[0][0] += not any(c[w] for w in FRONT)
                corr[0][1] += not any(c[w] for w in rear)
            if uy < 0 and not upside.get(key):
                flips[key] += 1
                upside[key] = True
            elif uy > 0.5:
                upside[key] = False
            pr = float(r["prog"])
            if key not in prog:
                prog[key] = [pr, pr]
            prog[key][1] = max(prog[key][1], pr)
            if key in last_t:
                total_t[key] += t - last_t[key]
            last_t[key] = t
    print("speed band   frames  nose up  front off  upside down  no wheel  throttle")
    for k in range(len(BANDS) - 1):
        s = st[k]
        if not s[0]:
            continue
        hi = BANDS[k + 1]
        print("%3d..%-5s %8d  %6.1f %%  %7.1f %%  %9.1f %%  %6.1f %%  %6.2f" % (
            BANDS[k], "" if hi > 1e8 else "%d" % hi, s[0], 100 * s[1] / s[0], 100 * s[2] / s[0],
            100 * s[3] / s[0], 100 * s[4] / s[0], s[5] / s[0]))
    print("nose up and upright: front wheels off %d, rear wheels off %d (front should be the larger)" % tuple(corr[0]))
    n = sum(flips.values())
    t = sum(total_t.values())
    print("flips: %d in %.0f kart seconds (%.2f per kart minute)" % (n, t, 60 * n / t if t else 0))
    laps = [b - a for a, b in prog.values()]
    print("laps per kart race: %.3f (%d kart races)" % (sum(laps) / len(laps), len(laps)))


if __name__ == "__main__":
    main()
