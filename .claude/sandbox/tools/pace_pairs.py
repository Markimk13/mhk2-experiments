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
--presets: the presets (columns 64.. of stretch_pace.py) in place of the sets: the shape of the track is
the patcher's CH_PACE_SHAPE (from the sets), a pair is judged against the median share of the sets
that the daily draws there, and the error is that of the draw's own stretches (every start, 25 lengths).
Prints the table preset x track, driver x track, and with --tables the lines CH_PACE_PRESET and
CH_PACE_PRESET_LOSS. More folders after the first: repeated runs, merged with the first one's.
--repeat: two folders with runs of the same pairs: how well the first foretells the second, with the track's shape
and with its own.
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
OWN_ERR = 0.07                 # presets: a pair gets its own shape when the track's is off by more on the worst tenth of its stretches
OUT_SPREAD = 0.05              # presets: laps of repeated runs further from their median (in the middle): the pace is chance
# presets, (preset, track): no medals either, because hardly a kart drives a stretch in one go: bronze is 10 to 34 % faster than the best
# unbroken pass of 18 to 24 karts, in the middle of the draw's stretches (pace_passes.py, before they were emptied): Maximale Energie.
NONE_PASS = ((19, 3), (19, 5), (19, 6), (19, 7))
NONE_ERR = 0.1                 # presets: no medals when the other runs foretell a run's stretches worse than this (in the middle)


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


def draw_errors(table, track):
    """The errors (track shape against the run's own segment times) of the draw's stretches."""
    own, sh = PF.cumulative(table), PF.cumulative(P.CH_PACE_SHAPE[track])
    lo, step = P.CH_LEN_TAB[track]
    return [PF.stretch(sh, k / P.CH_STARTS, lo + j * step) / PF.stretch(own, k / P.CH_STARTS, lo + j * step) - 1
            for k in range(0, P.CH_STARTS, 4) for j in range(0, P.CH_LENGTHS, 10)]


def merged(folders):
    """{(column, track): run}: the karts of the runs of the same pair in every folder together."""
    runs = {}
    for folder in folders:
        for path in sorted(glob.glob(os.path.join(folder, "pace_s*_t*.json"))):
            run = json.load(open(path))
            key = (run["set"], run["track"])
            if key in runs:
                runs[key]["karts"] += run["karts"]
            else:
                runs[key] = run
    return runs


def kart_ratios(run, table, skip):
    """[(character, median of the kart's segments against the table, its whole flying time against it)]"""
    out = []
    for k in run["karts"]:
        cr = [c for c in k["cross"] if c[0] >= k["cross"][0][0] + skip]
        r = [(tb - ta) / table[ka % N] for (ka, ta), (kb, tb) in zip(cr, cr[1:]) if kb == ka + 1 and tb > ta]
        if len(r) >= 32:
            whole = (cr[-1][1] - cr[0][1]) / sum(table[a % N] for a in range(cr[0][0], cr[-1][0]))
            out.append((k["char"], statistics.median(r), whole))
    return out


def repeat(first, second, q, skip):
    """Which shape foretells a second run of a pair better: the track's (CH_PACE_SHAPE) or the first run's own?"""
    a, b = merged([first]), merged([second])
    lo_hi = lambda err: "%4.1f %% %5.1f %% %5.1f %%" % tuple(100 * sorted(abs(x) for x in err)[int((len(err) - 1) * f)] for f in (0.5, 0.9, 1))
    print("pair: lap of the first run, second / first; the draw's stretches of the second run (error in the middle, 90 %, "
          "largest): track shape | the first run's own shape")
    for key in sorted(set(a) & set(b)):
        ra, rb = PT.analyse(a[key], q, skip), PT.analyse(b[key], q, skip)
        name = "%-17s t%d" % (P.TUNE_PRESETS[key[0] - 64][0] if key[0] >= 64 else "set %d" % key[0], key[1])
        if not ra or not rb:
            print("%s: segments %d and %d of 64" % (name, len(PT.segments(a[key], skip)), len(PT.segments(b[key], skip))))
            continue
        own, true = PF.cumulative(ra["table"]), PF.cumulative(rb["table"])
        lo, step = P.CH_LEN_TAB[key[1]]
        err = [PF.stretch(own, k / P.CH_STARTS, lo + j * step) * ra["lap_q"] / (PF.stretch(true, k / P.CH_STARTS, lo + j * step) * rb["lap_q"]) - 1
               for k in range(0, P.CH_STARTS, 4) for j in range(0, P.CH_LENGTHS, 10)]
        flat = [(1 + x) * ra["lap_q"] / rb["lap_q"] - 1 for x in draw_errors(rb["table"], key[1])]
        print("%s: %6.2f s  x%.3f   %s | %s" % (name, ra["lap_q"], rb["lap_q"] / ra["lap_q"], lo_hi(flat), lo_hi(err)))


def held_out(folders, key, own, q, skip):
    """(median, all) of the errors of a pair's stretches when each run is foretold by its other runs; (None, []) with one run."""
    runs = [r for r in (merged([f]).get(key) for f in folders) if r]
    lo, step = P.CH_LEN_TAB[key[1]]
    mids, errors = [], []
    for i, run in enumerate(runs):
        rest = {"karts": [k for j, r in enumerate(runs) if j != i for k in r["karts"]]}
        a, b = (PT.analyse(dict(run, **x), q, skip) if x["karts"] else None for x in (rest, {"karts": run["karts"]}))
        if a and b:
            sh, true = PF.cumulative(a["table"] if own else P.CH_PACE_SHAPE[key[1]]), PF.cumulative(b["table"])
            e = sorted(abs(PF.stretch(sh, k / P.CH_STARTS, lo + j * step) * a["lap_q"] / (PF.stretch(true, k / P.CH_STARTS, lo + j * step) * b["lap_q"]) - 1)
                       for k in range(0, P.CH_STARTS, 4) for j in range(0, P.CH_LENGTHS, 10))
            mids.append(e[len(e) // 2])
            errors += e
    return (statistics.median(mids) if mids else None), errors


def presets(folders, q, skip, want_tables, js):
    runs = merged(folders)
    n = len(P.TUNE_PRESETS)
    sets = P.challenge_sets()
    speed = lambda values: statistics.mean(P.top_kmh(values, c) for c in range(7)) / 3.6
    top = [speed(P.challenge_values(P.CH_SET_COUNT + k)) for k in range(n)]
    med = [statistics.median(P.CH_PATHS[t] / P.CH_PACE_PAIR[t][s] / speed(sets[s]) for s in range(64)
                             if not P.CH_PAIR_OUT[t] >> s & 1) for t in range(8)]
    print("median share of the sets in the draw, per track: %s" % " ".join("%.2f" % x for x in med))
    rows, ratios, errors = {}, {}, []
    print("preset, track: lap, average km/h, share of the top speed, share / the sets' median; the draw's stretches: "
          "error in the middle, 90 %, largest; standing start; fewest samples; * = out by the rule of CH_PAIR_OUT")
    for k in range(n):
        for t in range(8):
            run = runs.get((P.CH_SET_COUNT + k, t))
            a = PT.analyse(run, q, skip) if run else None
            if a is None:
                rows[(k, t)] = None
                print("%-17s t%d: %s" % (P.TUNE_PRESETS[k][0], t, "no run" if not run else "%d of 64 segments" % len(PT.segments(run, skip))))
                continue
            err = sorted(abs(x) for x in draw_errors(a["table"], t))
            share = P.CH_PATHS[t] / a["lap_q"] / top[k]
            dev = shape_dev(a["table"], P.CH_PACE_SHAPE[t])
            rows[(k, t)] = dict(lap=a["lap_q"], median=a["lap_med"], kmh=3.6 * P.CH_PATHS[t] / a["lap_q"], share=share, rel=share / med[t],
                                err50=err[len(err) // 2], err90=err[int(len(err) * 0.9)], errmax=err[-1], dev=dev, loss=a["loss"],
                                samples=a["samples"], out=share < OUT_SHARE * med[t] or dev > OUT_DEV)
            r = rows[(k, t)]
            if not r["out"]:
                errors += err
            print("%-17s t%d: %6.2f s %5.0f km/h  %.2f  x%.2f   %4.1f %% %4.1f %% %4.1f %%  dev %.2f  %.2f s  %d%s" % (
                P.TUNE_PRESETS[k][0], t, r["lap"], r["kmh"], share, r["rel"], 100 * r["err50"], 100 * r["err90"], 100 * r["errmax"],
                dev, r["loss"], r["samples"], "  *" if r["out"] else ""))
            for c, m, w in kart_ratios(run, a["table"], skip):
                ratios.setdefault((c, t), []).append((k, m, w))
    errors.sort()
    if errors:
        print("stretches of the pairs that are not out: %.1f %% in the middle, 90 %% within %.1f %%" % (
            100 * errors[len(errors) // 2], 100 * errors[int(len(errors) * 0.9)]))
    gm = lambda xs: math.exp(statistics.mean(math.log(x) for x in xs))
    for what, i in (("clean pace (median of the segments)", 1), ("whole time (falls and hits included)", 2)):
        print("driver x track, %s; rows = drivers, columns = tracks, each column's mean 1; last: all tracks, CH_PACE_CHAR" % what)
        f = {key: gm([x[i] for x in v]) for key, v in ratios.items()}
        mean = {t: gm([f[(c, t)] for c in range(7) if (c, t) in f]) for t in {t for _, t in f}}
        for c in range(7):
            v = [f[(c, t)] / mean[t] if (c, t) in f else None for t in range(8)]
            known = [x for x in v if x]
            print("  %d  %s  %s  %.3f" % (c, " ".join("%.3f" % x if x else "  -  " for x in v), "%.3f" % gm(known) if known else "-", P.CH_PACE_CHAR[c]))
    if want_tables:
        loss = [[rows[(k, t)]["loss"] for t in range(8) if rows[(k, t)] and not rows[(k, t)]["out"]] for k in range(n)]
        print("CH_PACE_PRESET_LOSS = (%s)" % ", ".join("%.2f" % max(0.0, statistics.median(v)) if v else "0.0" for v in loss))
        alone = {}
        for folder in folders:
            for key, run in merged([folder]).items():
                a = PT.analyse(run, q, skip)
                if a:
                    alone.setdefault((key[0] - P.CH_SET_COUNT, key[1]), []).append(a["lap_q"])
        spread = {key: statistics.median(abs(x / statistics.median(v) - 1) for x in v) for key, v in alone.items()}
        why, none, held = {}, {}, []
        for key, r in sorted(rows.items()):
            own = r is not None and r["err90"] > OWN_ERR
            e50, e = held_out(folders, (P.CH_SET_COUNT + key[0], key[1]), own, q, skip)
            held += e
            if r is None or r["samples"] < 2 or e50 is not None and e50 > NONE_ERR:
                none[key] = "samples %d" % (r["samples"] if r else 0) if not r or r["samples"] < 2 else "error %.0f %%" % (100 * e50)
            elif key in NONE_PASS:
                none[key] = "no kart near bronze"
        held.sort()
        print("repeated runs, each foretold by the others of its pair: %.1f %% in the middle, 90 %% within %.1f %%" % (
            100 * held[len(held) // 2], 100 * held[int(len(held) * 0.9)]))
        print("# no medals: %s" % "; ".join("%s t%d %s" % (P.TUNE_PRESETS[k][0], t, w) for (k, t), w in none.items()))
        for key, r in sorted(rows.items()):
            if key in none:
                why[key] = "no medals"
            elif r["share"] < OUT_SHARE * med[key[1]]:
                why[key] = "share x%.2f" % r["rel"]
            elif spread[key] > OUT_SPREAD:
                why[key] = "runs +-%.0f %%" % (100 * spread[key])
        print("# out: %s" % "; ".join("%s t%d %s" % (P.TUNE_PRESETS[k][0], t, w) for (k, t), w in why.items()))
        print("CH_PACE_PRESET = (")
        for t in range(8):
            print("    (%s)," % ", ".join("%.2f" % (0 if (k, t) in none else rows[(k, t)]["lap"]) for k in range(n)))
        print(")")
        print("CH_PRESET_OUT = (%s)" % ", ".join("0x%05X" % sum(1 << k for k in range(n) if (k, t) in why) for t in range(8)))
        print("CH_PACE_OWN = {")
        for key, r in sorted(rows.items(), key=lambda x: (x[0][1], x[0][0])):
            if r and key not in none and r["err90"] > OWN_ERR:
                tab = PT.analyse(runs[(P.CH_SET_COUNT + key[0], key[1])], q, skip)["table"]
                print("    (%d, %d): (%s)," % (key[1], key[0], ", ".join(str(round(10000 * x / sum(tab))) for x in tab)))
        print("}")
    if js:
        json.dump({"%d,%d" % key: r for key, r in rows.items()}, open(js, "w"))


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
    if "--repeat" in args:
        args.remove("--repeat")
        return repeat(args[0], args[1], q, skip)
    if "--presets" in args:
        args.remove("--presets")
        return presets(args, q, skip, want_tables, js)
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
