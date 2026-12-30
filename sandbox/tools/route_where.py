r"""Where along a route the karts lose it: per 5 units of the way the tries still on it, their speed against the route's,
how far beside it (+ = left/right as (dz, -dx)) and above it they are, and how many ended there.

usage: route_where.py <run.csv> --routes <inc> --n <route number> [--after 5]
"""
import argparse, math, os, statistics as S, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_build as RB
import route_report as RR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--routes", default=RB.OUT)
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--after", type=float, default=5)
    a = ap.parse_args()
    q = RB.decode(RB.read_inc(a.routes))[a.n - 1]
    P, bins, ends = q["points"], {}, {}
    for k, rows in RR.karts(a.run).items():
        on, seen = False, set()
        for r, r2 in zip(rows, rows[1:]):
            if not k or r[5] != a.n:
                on = False
                continue
            if not on:
                on, seen = r[0] > a.after, set()
            if not on:
                continue
            i = min(len(P) - 2, int(r[6] // 5))
            if i not in seen:
                seen.add(i)
                ux, uz = P[i + 1][0] - P[i][0], P[i + 1][2] - P[i][2]
                n = math.hypot(ux, uz) or 1
                bins.setdefault(i, []).append((r[9], ((r[1] - P[i][0]) * uz - (r[3] - P[i][2]) * ux) / n, r[2] - P[i][1]))
            if r2[5] != a.n and r[6] < q["end"] - 1.5:
                ends[i] = ends.get(i, 0) + 1
    print("  way  place                karts  speed (route)   beside: median, 10..90 %    above  ended here")
    for i in sorted(bins):
        v, o, h = (sorted(c) for c in zip(*bins[i]))
        t = lambda c, f: c[min(len(c) - 1, int(f * len(c)))]
        print("%5d  %-20s %4d   %4.0f (%3.0f)   %5.1f  %5.1f .. %5.1f   %5.1f   %s" % (
            5 * i, "%.0f %.0f %.0f" % tuple(P[i][:3]), len(v), S.median(v), P[i][3], S.median(o), t(o, .1), t(o, .9), S.median(h), ends.get(i, "")))


if __name__ == "__main__":
    main()
