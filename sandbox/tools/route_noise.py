r"""How much the times of the computer karts scatter in runs of ai_race.py, and how many passes a minute gives (issue #47).

usage: route_noise.py <label>=<run.csv>[,<run.csv>...] ... [--after 5] [--parts 16]

The lap is cut into parts. Per part: the times of all passes of all computer karts that began after --after seconds.
Printed, as medians over the parts: the time, its scatter (sd of all passes; core = 1.48 x median distance from the median,
without the outliers), the share of slow passes (over 1.5 x the median: stuck or set back), passes per part and race minute,
and the error of a mean after one race minute (sd / sqrt(passes)): the smaller, the better a way can be judged.
"""
import csv, math, statistics as S, sys


def times(path, parts, after):
    ks, out = {}, {}
    for r in csv.DictReader(open(path)):
        if r["kart"] != "0":
            ks.setdefault(r["kart"], []).append((float(r["t"]), float(r["pathprog"])))
    end = 0
    for rows in ks.values():
        at = None                                       # (part, when it was entered)
        for (t0, p0), (t, p) in zip(rows, rows[1:]):
            end = max(end, t)
            a, b = int(p0 * parts) % parts, int(p * parts) % parts
            if b == (a + 1) % parts:
                if at and at[0] == a and at[1] >= after:
                    out.setdefault(a, []).append(t - at[1])
                if not at or at[0] != b:
                    at = b, t
            elif b != a and (a - b) % parts != 1:       # a jump over a part; one part back (a set-back) keeps the clock
                at = None
    return out, end - after


def main():
    a, after, parts = sys.argv[1:], 5.0, 16
    for name in ("--after", "--parts"):
        if name in a:
            k = a.index(name)
            v = float(a[k + 1])
            after, parts = (v, parts) if name == "--after" else (after, int(v))
            del a[k:k + 2]
    for x in a:
        label, files = x.split("=")
        al, sec = {}, 0
        for f in files.split(","):
            o, s = times(f, parts, after)
            sec += s
            for k, v in o.items():
                al.setdefault(k, []).extend(v)
        al = {k: v for k, v in al.items() if len(v) > 2}
        med = {k: S.median(v) for k, v in al.items()}
        q = [(med[k], S.stdev(v), 1.48 * S.median(abs(t - med[k]) for t in v), sum(t > 1.5 * med[k] for t in v) / len(v), len(v) * 60 / sec) for k, v in al.items()]
        m = [S.median(c) for c in zip(*q)]
        print("%-22s %2d parts  time %.2f s  sd %.2f  core %.3f  slow %.1f %%  passes per minute %.1f  error after a minute %.3f s" % (
            label, len(q), m[0], m[1], m[2], 100 * S.mean(r[3] for r in q), m[4], S.median(r[1] / math.sqrt(r[4]) for r in q)))


if __name__ == "__main__":
    main()
