"""One pair of preset and track from many races: where do the computer karts lose more than their clean parts say? (sandbox, no game)

usage: pace_spans.py <column>:<track> <pace dir> [more dirs] [--span A-B] [--own]
column: 64 + the preset's number (stretch_pace.py). Prints the lap (30 % quantile per 1/64, as pace_pairs.py), then per window of 8/64 the
sum of its parts against the whole passes of one kart (30 % quantile): a big difference = a place where the karts fall or get stuck, and
the parts miss it. Then how well the other races foretell one race.
--span A-B: the marks A to B count as one passage: its time is the 30 % quantile of the whole passes, split like the clean parts. For a
place where karts are put back on the road further on, so that single parts have hardly a clean time (Schwergewicht on Fabrik, 51-56).
--own: prints the line for CH_PACE_OWN.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pace_pairs as PP
import pace_table as PT
from mhk2patch import consts as c, model

Q, SKIP, W, N = 0.3, 8, 8, 64


def whole(run, a, n):
    """The times of the karts over the marks a .. a + n in one go, not from the grid."""
    out = []
    for k in run["karts"]:
        cr = dict(map(tuple, k["cross"]))
        first = min(cr) if cr else 0
        out += [cr[m + n] - cr[m] for m in cr if m % N == a % N and m >= first + SKIP and m + n in cr]
    return out


def main():
    args, span = sys.argv[1:], None
    if "--span" in args:
        i = args.index("--span"); span = tuple(map(int, args[i + 1].split("-"))); del args[i:i + 2]
    own = "--own" in args
    if own:
        args.remove("--own")
    key, folders = tuple(map(int, args[0].split(":"))), args[1:]
    run = PP.merged(folders)[key]
    seg = PT.segments(run, SKIP)
    tab = [PT.quantile([x for x, _ in seg.get(j, [])], Q) or 0.0 for j in range(N)]
    if span:
        a, b = span
        low = [PT.quantile([x for x, _ in seg[j]], 0.1) for j in range(a, b)]
        time = PT.quantile(whole(run, a, b - a), Q)
        tab[a:b] = [x * time / sum(low) for x in low]
        print("marks %d to %d as one passage: %.2f s (%d passes)" % (a, b, time, len(whole(run, a, b - a))))
    print("%s, track %d: %d karts, lap %.2f s" % (c.TUNE_PRESETS[key[0] - c.CH_SET_COUNT][0], key[1], len(run["karts"]), sum(tab)))
    err = sorted(abs(x) for x in PP.draw_errors(tab, key[1]))
    print("the track's shape against this one: %.1f %% in the middle, 90 %% within %.1f %%" % (100 * err[len(err) // 2], 100 * err[int(len(err) * 0.9)]))
    print("marks   parts  whole passes: 30 %, difference, middle, number")
    for a in range(0, N, W // 2):
        parts, v = sum(tab[(a + i) % N] for i in range(W)), whole(run, a, W)
        if v:
            print("%2d..%2d  %5.2f  %5.2f  %+5.2f  %5.2f  %d" % (a, a + W, parts, PT.quantile(v, Q), PT.quantile(v, Q) - parts, PT.quantile(v, 0.5), len(v)))
    for name, flag in (("own", True), ("the track's", False)):
        mid, e = PP.held_out(folders, key, flag, Q, SKIP)
        if e:
            print("one race foretold by the others, %s shape: %.1f %% in the middle, 90 %% within %.1f %%" % (name, 100 * mid, 100 * sorted(e)[int(len(e) * 0.9)]))
    if own:
        print("    (%d, %d): (%s)," % (key[1], key[0] - c.CH_SET_COUNT, ", ".join(str(round(10000 * x / sum(tab))) for x in tab)))


if __name__ == "__main__":
    main()
