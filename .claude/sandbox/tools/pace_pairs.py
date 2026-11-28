"""Per pair (tuning set, track) of stretch_pace.py runs: lap time, average speed against the top speed (sandbox).

usage: pace_pairs.py <pace dir> [--q 0.3] [--skip 8] [--json out.json] [--tables]

For the challenges (issue #35): which pairs the computer karts drive well, which badly. Per pair:
- lap: the flying lap of pace_table.analyse (the --q quantile per 1/64 segment), or for a run
  whose karts did not cover every segment the lap from the segments they have against the
  track's mean shape ("~"), or "stuck" with fewer than 32 segments;
- share: average speed over the lap / the top speed the challenge page shows (top_kmh of the set,
  mean over the characters; it assumes full ground grip);
- vs fit: the lap / T[track] * F[set] of pace_fit's product model.
Then per track the pairs with the lowest share, and the sets' tuning values next to them.

A pair is out of the draw (CH_PAIR_OUT) when its share is below OUT_SHARE of the track's median
share (the karts crawl: the page's top speed misleads, often low grip on a low-grip road), when
its own time over a stretch differs from the track's shape by more than OUT_DEV (the karts lose
their time at one spot), or when its run has no time for every segment. Grip alone does not
predict it (2026-11-28: correlation of the share with grip * gravity / mass +0.5 on the snow
track, near 0 on Insel, Fabrik, Sumpf; steering, mass and gearing matter as much).
--tables: the patcher's lines CH_PACE_PAIR (lap per track and set), CH_PAIR_OUT (per track a
64-bit mask, bit s = set s out), CH_PACE_LOSS (standing start per set, median over the pairs in
the draw), CH_PACE_CHAR, CH_PACE_SHAPE (mean shape over the pairs in the draw).
"""
import glob
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import pace_table as PT
import pace_fit as PF
import patch_200cc as P

N = 64
OUT_SHARE, OUT_DEV = 0.8, 0.2


def pair_laps(folder, q=0.3, skip=8):
    """{(s, t): (lap or None, kind)} with kind "full", "partial" or "stuck"."""
    runs, partial = {}, []
    for path in sorted(glob.glob(os.path.join(folder, "pace_s*_t*.json"))):
        run = json.load(open(path))
        a = PT.analyse(run, q, skip)
        if a is None:
            partial.append(run)
        else:
            runs[(run["set"], run["track"])] = a
    out = {k: (a["lap_q"], "full") for k, a in runs.items()}
    for run in partial:
        s, t = run["set"], run["track"]
        tabs = [a["table"] for (ss, tt), a in runs.items() if tt == t]
        seg = PT.segments(run, skip)
        have = [j for j in range(N) if j in seg]
        if not tabs or len(have) < 32:
            out[(s, t)] = (None, "stuck")
            continue
        shape = [statistics.mean(tab[j] / sum(tab) for tab in tabs) for j in range(N)]
        part = sum(PT.quantile([x for x, _ in seg[j]], q) for j in have)
        out[(s, t)] = (part / sum(shape[j] for j in have), "partial")
    return out, runs


def shape_dev(table, shape):
    """The largest error of a track shape against a run's own segment times, over stretches of
    0.3 .. 0.7 laps from 50 starts."""
    own, sh = PF.cumulative(table), PF.cumulative(shape)
    return max(abs(PF.stretch(sh, x / 50, w / 20) / PF.stretch(own, x / 50, w / 20) - 1)
               for x in range(50) for w in range(6, 15))


def out_pairs(rows, runs):
    """The pairs out of the draw (see the module text)."""
    med = {t: statistics.median(r[2] for (s, tt), r in rows.items() if tt == t and r[2]) for t in range(8)}
    shapes = track_shapes(runs, runs)
    out = set()
    for (s, t), r in rows.items():
        if (r[2] is None or r[2] < OUT_SHARE * med[t] or (s, t) not in runs
                or shape_dev(runs[(s, t)]["table"], shapes[t]) > OUT_DEV):
            out.add((s, t))
    return out


def track_shapes(runs, keys):
    return [[statistics.mean(runs[k]["table"][j] / sum(runs[k]["table"]) for k in keys if k[1] == t)
             for j in range(N)] for t in range(8)]


def char_factors(folder, runs, keys, skip):
    ratio = {c: [] for c in range(7)}
    for path in sorted(glob.glob(os.path.join(folder, "pace_s*_t*.json"))):
        run = json.load(open(path))
        key = (run["set"], run["track"])
        if key not in keys:
            continue
        table = runs[key]["table"]
        for k in run["karts"]:
            cr = k["cross"]
            if not cr or k.get("char") is None:
                continue
            r = [(tb - ta) / table[ka % N] for (ka, ta), (kb, tb) in zip(cr, cr[1:])
                 if kb == ka + 1 and ka >= cr[0][0] + skip and tb > ta]
            if len(r) >= 16:
                ratio[k["char"]].append(statistics.median(r))
    cf = [math.exp(statistics.mean(math.log(x) for x in ratio[c])) for c in range(7)]
    g = math.exp(statistics.mean(math.log(x) for x in cf))
    return [x / g for x in cf]


def tables(folder, laps, runs, rows, skip):
    out = out_pairs(rows, runs)
    keys = [k for k in runs if k not in out]
    print("# %d pairs out of the draw, per track %s" % (len(out), [sum(1 for k in out if k[1] == t) for t in range(8)]))
    print("# out: %s" % " ".join("s%d/t%d" % k for k in sorted(out)))
    print("CH_PACE_PAIR = (")
    for t in range(8):
        print("    (%s)," % ", ".join("%.2f" % laps[(s, t)][0] for s in range(64)))
    print(")")
    print("CH_PAIR_OUT = (%s)" % ", ".join("0x%016X" % sum(1 << s for s in range(64) if (s, t) in out) for t in range(8)))
    loss = []
    for s in range(64):
        v = [runs[k]["loss"] for k in keys if k[0] == s and runs[k]["loss"] is not None]
        loss.append(max(0.0, statistics.median(v)) if v else None)
    lmed = statistics.median(x for x in loss if x is not None)
    print("CH_PACE_LOSS = (%s)" % ", ".join("%.2f" % (lmed if x is None else x) for x in loss))
    print("CH_PACE_CHAR = (%s)" % ", ".join("%.3f" % x for x in char_factors(folder, runs, set(keys), skip)))
    print("CH_PACE_SHAPE = (")
    for sh in track_shapes(runs, keys):
        print("    (%s)," % ", ".join(str(round(10000 * x / sum(sh))) for x in sh))
    print(")")


def main():
    args = sys.argv[1:]
    q, skip, js = 0.3, 8, None
    if "--q" in args:
        i = args.index("--q"); q = float(args[i + 1]); del args[i:i + 2]
    if "--skip" in args:
        i = args.index("--skip"); skip = int(args[i + 1]); del args[i:i + 2]
    if "--json" in args:
        i = args.index("--json"); js = args[i + 1]; del args[i:i + 2]
    want_tables = "--tables" in args
    if want_tables:
        args.remove("--tables")
    laps, runs = pair_laps(args[0], q, skip)
    T, F, _ = PF.fit_factors({k: v for k, (v, _) in laps.items() if v})
    sets = P.challenge_sets()
    top = [statistics.mean(P.top_kmh(sets[s], c) for c in range(7)) / 3.6 for s in range(len(sets))]
    rows = {}
    for (s, t), (lap, kind) in sorted(laps.items()):
        share = None if lap is None else P.CH_PATHS[t] / lap / top[s]
        fit = None if lap is None else lap / (T[t] * F[s])
        rows[(s, t)] = (lap, kind, share, fit)
    print("share = average speed / top speed; per track: worst 8 pairs (set: share, lap / fit)")
    for t in range(8):
        v = sorted((r[2] if r[2] is not None else -1, s) for (s, tt), r in rows.items() if tt == t)
        shares = [x for x, _ in v if x >= 0]
        print("track %d: median share %.2f, %d stuck; worst: %s" % (
            t, statistics.median(shares), sum(1 for x, _ in v if x < 0),
            ", ".join("s%d %s" % (s, "stuck" if x < 0 else "%.2f/x%.2f" % (x, rows[(s, t)][3])) for x, s in v[:8])))
    print()
    print("per set: share on each track (stuck = --)")
    for s in range(len(sets)):
        print("s%02d %s  %s" % (s, " ".join("%5s" % ("--" if rows[(s, t)][2] is None else "%.2f" % rows[(s, t)][2])
                                         for t in range(8)), sets[s]))
    if want_tables:
        print()
        tables(args[0], laps, runs, rows, skip)
    if js:
        json.dump({"%d,%d" % k: v for k, v in rows.items()}, open(js, "w"))


if __name__ == "__main__":
    main()
