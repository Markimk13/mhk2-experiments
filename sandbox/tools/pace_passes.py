"""The golds of the presets against what the computer karts really drove over the same stretches (sandbox).

usage: pace_passes.py <pace dir> [more dirs]
A pass: one kart over a stretch of the draw in one go (between two marks interpolated), not in the first 8/64 behind the grid, without
a jump: no 1/64 in less than 0.6 of the pair's median for it (a reset puts a kart several marks further). A fixed limit in place of that
median drops clean passes: on Burg and Sumpf every kart crosses one 1/64 at 1.7 to 2 times the top speed (a cut against the path).
Per pair (40 seeds): gold / the best pass (median, lowest), gold / the best tenth, the highest average speed / flat top speed that gold
needs and that a pass had. Then the 5 fastest golds of 200 seeds per pair above 1.13 times the flat top speed.
Gold is 0.90 of a good kart's time, so about 0.9 to 1 is normal; far below it the karts seldom get through the stretch in one go.
"""
import functools
import glob
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pace_pairs as PP                         # (adds tools\ to the path)
from mhk2patch import consts as c, model

N = 64


def karts_of(folders, k, t):
    out = []
    for d in folders:
        for f in glob.glob(os.path.join(d, "pace_s%02d_t%d.json" % (c.CH_SET_COUNT + k, t))):
            out += [dict(map(tuple, kt["cross"])) for kt in json.load(open(f))["karts"] if kt["cross"]]
    return out


def medians(karts):
    seg = [[] for _ in range(N)]
    for cr in karts:
        for j in cr:
            if j + 1 in cr and cr[j + 1] > cr[j]:
                seg[j % N].append(cr[j + 1] - cr[j])
    return [st.median(s) for s in seg]


def passes(karts, med, start, share):
    ts = []
    for cr in karts:
        first, last = min(cr), max(cr)
        for lap in range(last // N + 2):
            a = (lap + start) * N
            b = a + share * N
            js = range(int(a), int(b) + 2)
            if a < first + 8 or b > last or any(j not in cr for j in js):
                continue
            if any(cr[j + 1] - cr[j] < 0.6 * med[j % N] for j in js[:-1]):
                continue
            at = lambda p: cr[int(p)] + (p - int(p)) * (cr[int(p) + 1] - cr[int(p)])
            ts.append(at(b) - at(a))
    return sorted(ts)


def main():
    folders, every, fast = sys.argv[1:], [], []
    print("gold / best pass: median, lowest; gold / best tenth; highest speed / flat top: gold, pass; karts")
    for t in range(8):
        for k, (name, values) in enumerate(c.TUNE_PRESETS[:c.CH_N_PRESETS]):
            karts = karts_of(folders, k, t)
            if not c.CH_PACE_PRESET[t][k] or not karts:
                continue
            med, top = medians(karts), sum(model.top_kmh(values, ch) for ch in range(7)) / 7

            def look(r):
                seed = (t + 1) * 100000 + r
                gold = model.challenge_medals(seed, 0, k)[0]
                _, start, share = model.challenge_draw(seed, 0, k)[:3]
                return seed, start, share, gold, share * c.CH_PATHS[t] / gold * 3.6 / top
            rows = []
            for r in range(0, 100000, 2503):
                seed, start, share, gold, v = look(r)
                ts = passes(karts, med, start, share)
                if len(ts) >= 6:
                    rows.append((gold / ts[0], gold / ts[len(ts) // 10], v, v * gold / ts[0]))
            if rows:
                every += [x[0] for x in rows]
                print("%-17s t%d: %.2f %.2f  %.2f  %.2f %.2f  %d" % (name, t, st.median(x[0] for x in rows), min(x[0] for x in rows),
                      st.median(x[1] for x in rows), max(x[2] for x in rows), max(x[3] for x in rows), len(karts)))
            for seed, start, share, gold, v in sorted(map(look, range(0, 100000, 499)), key=lambda x: -x[4])[:5]:
                ts = passes(karts, med, start, share) if v > 1.13 else None
                if ts:
                    fast.append(gold / ts[0])
    for lim in (1, 0.95, 0.9, 0.8):
        print("gold below %.2f of the best pass: %.1f %% of %d stretches" % (lim, 100 * sum(x < lim for x in every) / len(every), len(every)))
    print("the %d fastest golds (above 1.13 x the flat top speed): gold / best pass %.3f in the middle, lowest %.3f" % (len(fast), st.median(fast), min(fast)))


if __name__ == "__main__":
    for f in ("challenge_pace_cum", "challenge_pace_rows"):
        setattr(model, f, functools.lru_cache(None)(getattr(model, f)))
    main()
