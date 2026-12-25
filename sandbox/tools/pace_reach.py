"""Can a player reach the medals of the presets? The gold times of the draw's stretches against a limit (sandbox).

usage: pace_reach.py <pace dir> [more dirs] [--tables]
The limit of a stretch: the faster one of the flat top speed (mean of the drivers) over its whole length and the computer
karts' best pieces (per 1/64 lap the 5 % quantile of all passes). The standing start is left out: the power can, which the karts
do not have, makes up for it. A gold time below the limit is out of reach.
For full-throttle stretches that was too lenient (user, 2026-12-25): the limit with the start and the can is challenge_flat, medal_limit.py.
Per preset and track: gold / limit over the draw's stretches, the lowest and the share of stretches below 1, with the
patcher's tables as they are. --tables: without CH_PACE_REACH, and the line CH_PACE_REACH that keeps every gold
above the limit.
"""
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pace_fit as PF
import pace_pairs as PP
import pace_table as PT
from mhk2patch import consts as c, model

P = PP.P


def limit_lap(run, k, t, q=0.05, skip=8):
    """The lap that a player cannot beat by much, and the best pieces' table."""
    best = PT.analyse(run, q, skip)
    top = statistics.mean(P.top_kmh(P.TUNE_PRESETS[k][1], ch) for ch in range(7)) / 3.6
    return min(best["lap_q"], c.CH_PATHS[t] / top), best["table"], top


def main():
    args = sys.argv[1:]
    tables = "--tables" in args
    if tables:
        args.remove("--tables")
        model.CH_PACE_REACH = ((1.0,) * P.CH_N_PRESETS,) * 8
        model.challenge_flat = lambda *a: (0.0, 0.0)          # the full-throttle limit comes on top (medal_limit.py)
    runs = PP.merged(args)
    n = total = 0
    reach = [[1.0] * P.CH_N_PRESETS for _ in range(8)]
    for k, (name, _) in enumerate(P.TUNE_PRESETS[:P.CH_N_PRESETS]):
        cells = []
        for t in range(8):
            run = runs.get((P.CH_SET_COUNT + k, t))
            if not run or not c.CH_PACE_PRESET[t][k]:
                cells.append("    -     ")
                continue
            _, table, top = limit_lap(run, k, t)
            cum, lap = PF.cumulative(table), sum(table)
            lo, step = c.CH_LEN_TAB[t]
            r = []
            for s in range(0, c.CH_STARTS, 8):
                for j in range(0, c.CH_LENGTHS, 24):
                    share = lo + j * step
                    gold = 0.9 * model.challenge_ref(t, s / c.CH_STARTS, share, None, c.CH_SET_COUNT + k)
                    r.append(gold / min(PF.stretch(cum, s / c.CH_STARTS, share) * lap, share * c.CH_PATHS[t] / top))
            n += sum(x < 1 for x in r)
            total += len(r)
            reach[t][k] = max(1.0, math.ceil(100 / min(r)) / 100)
            cells.append("%.2f %3.0f %%" % (min(r), 100 * sum(x < 1 for x in r) / len(r)))
        print("%-17s %s" % (name, "  ".join(cells)))
    print("below the limit: %.1f %% of the stretches" % (100 * n / total))
    if tables:
        print("CH_PACE_REACH = (\n%s\n)" % "\n".join("    (%s)," % ", ".join("%.2f" % x for x in row) for row in reach))


if __name__ == "__main__":
    import functools
    model.challenge_pace_cum = functools.lru_cache(None)(model.challenge_pace_cum)
    model.challenge_pace_rows = functools.lru_cache(None)(model.challenge_pace_rows)
    main()
