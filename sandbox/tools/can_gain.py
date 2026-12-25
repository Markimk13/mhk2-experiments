"""What does one Turbodose save, per preset and track? (sandbox, no game run)

usage: can_gain.py <folder with --cans races> <pace dir> [more pace dirs]
Reads races of stretch_pace.py with --cans and compares each Turbodose with the races without: from the place where it was fired
over the distance that the kart covered in the next AFTER seconds, the usual time (the median per 1/64 lap of all karts without) minus
the time the kart took. Only Turbodosen fired at FIRED of the usual speed or more, and clean ones: no 1/64 slower than SLOW times
the usual (a crash) or faster than a reset jump allows. Per preset: the middle and the best fifth (a player picks the place), next to
the force model of can_model.py for a kart at top speed on a flat road; then the best fifth per track.
"""
import glob
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import can_model as CM
import pace_pairs as PP
import pace_passes as PA
import pace_table as PT
from mhk2patch import consts as c, model

AFTER, FIRED, SLOW, N = 9.0, 0.85, 1.6, 64


def gains(cans_dir, folders):
    """{(preset, track): [seconds saved, ...]} and the number of cans fired"""
    out, fired = {}, 0
    for f in sorted(glob.glob(os.path.join(cans_dir, "pace_s*_t*.json"))):
        run = json.load(open(f))
        k, t = run["set"] - c.CH_SET_COUNT, run["track"]
        med = PA.medians(PA.karts_of(folders, k, t))
        per = c.CH_PATHS[t] / N
        for kt in run["karts"]:
            cr = dict(map(tuple, kt["cross"]))
            for pos, at, v, top in kt.get("cans", ()):
                fired += 1
                if v < FIRED * per / med[int(pos) % N]:
                    continue
                a = int(pos) + 1
                b = a
                while b + 1 in cr and cr[b] < at + AFTER:
                    b += 1
                if a not in cr or b not in cr or cr[b] < at + AFTER or b - a < 3:
                    continue
                own = [cr[j + 1] - cr[j] for j in range(a, b) if j + 1 in cr and j in cr]
                if len(own) < b - a or any(not 0.25 < o / med[j % N] < SLOW for j, o in zip(range(a, b), own)):
                    continue
                usual = sum(med[j % N] for j in range(a, b)) + (a - pos) * med[int(pos) % N]
                out.setdefault((k, t), []).append(usual - (cr[b] - at))
    return out, fired


def main():
    g, fired = gains(sys.argv[1], sys.argv[2:])
    print("%d fired, %d clean" % (fired, sum(map(len, g.values()))))
    print("preset             clean  middle  best fifth  flat model | best fifth per track")
    for k, (name, values) in enumerate(c.TUNE_PRESETS[:c.CH_N_PRESETS]):
        xs = [x for (kk, t), v in g.items() if kk == k for x in v]
        if len(xs) < 5:
            continue
        values = tuple(values)
        top = model.top_speed(values, 0)
        fly = CM.flat_time(values, 1200, None, 0, top) - CM.flat_time(values, 1200, 1.0, 0, top)
        print("%-18s %4d   %5.2f    %5.2f      %5.2f    | %s" % (name, len(xs), st.median(xs), PT.quantile(xs, 0.8), fly, " ".join(
            "%5.2f" % PT.quantile(g[(k, t)], 0.8) if len(g.get((k, t), ())) >= 4 else "  -  " for t in range(8))))


if __name__ == "__main__":
    main()
