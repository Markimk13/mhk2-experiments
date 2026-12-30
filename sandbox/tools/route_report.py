r"""What the routes of the computer karts (geo_driver.asm, "Routes") did in runs of ai_race.py --routes.

usage: route_report.py <run.csv> ... [--routes geo_routes.inc] [--each] [--after 20]

Per route: tries and how they ended (done = the kart reached the route's end), the time from the route's entry to a
point 40 units behind its end for the tries and for the karts that passed on the road, resets (a jump of more than 8 units in a frame) on the
way and hits by items (state 10, 24). The gain is the difference of the medians; the mean counts the failed ones too.
"""
import csv, math, os, statistics as S, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_build as RB


WHY = {15: "FELL   ", 20: "RESET  ", 10: "HIT    ", 24: "HIT    "}


def karts(path):
    out = {}
    for r in csv.DictReader(open(path)):
        out.setdefault(int(r["kart"]), []).append((float(r["t"]), float(r["x"]), float(r["y"]), float(r["z"]), float(r["pathprog"]), int(r["route"]),
                                                   float(r["rts"]), int(r["cstate"]), float(r["lat"]), math.sqrt(sum(float(r[k]) ** 2 for k in ("vx", "vy", "vz")))))
    return out


def passes(rows, routes, track):
    """per route the passes of one kart: dict(route, tried, done, dt, resets, hits, why)"""
    out = []
    for n, q in enumerate(routes, 1):
        if q["track"] != track:
            continue
        # the clock stops 40 units behind the route's end, on the road again: a kart that falls just before the end does not
        # count as quick, it has to come there after its reset
        end = q["points"][min(len(q["points"]) - 1, int((q["end"] + 40) // 5))][:3]
        i = 1
        while i < len(rows):
            a, b = rows[i - 1], rows[i]
            started = b[5] == n and a[5] != n
            step = (b[4] - q["entry"] + 0.5) % 1 - 0.5
            crossed = 0 <= step < 0.02 and (a[4] - q["entry"] + 0.5) % 1 - 0.5 < 0 and math.dist(b[1:4], q["points"][0][:3]) < 25
            if not started and not crossed:
                i += 1
                continue
            tried, j, best, resets, hits, other = started, i, None, 0, set(), False
            why = 0
            last = b[6] if started else 0.0
            while j < len(rows) and rows[j][0] - b[0] < 45:
                r = rows[j]
                if r[5] == n:
                    tried, last, why = True, r[6], r[7]
                    if j + 1 < len(rows) and rows[j + 1][5] != n:
                        why = max((x[7] for x in rows[j:j + 6] if x[7] in (10, 15, 20, 24)), default=0)
                elif r[5]:
                    other = True                        # on another route meanwhile: no pass on the road
                if math.dist(r[1:4], rows[j - 1][1:4]) > 8:
                    resets += 1
                if r[7] in (10, 24):
                    hits.add(r[7])
                d = math.dist(r[1:4], end)
                if d < 14 and (best is None or d < best[0]):
                    best = d, r[0]
                elif best and d > best[0] + 4:
                    break
                j += 1
            if best is None and (j >= len(rows)):
                break                                   # the run ended on the way
            if other and not tried:
                i = max(j, i + 1)
                continue
            out.append(dict(i0=i, i1=j, route=n, tried=tried, done=tried and last >= q["end"] - 1.5, t0=b[0], dt=(best[1] - b[0]) if best else 45.0, resets=resets,
                            hits=len(hits), last=last, v0=b[9], why=why))
            i = max(j, i + 1)
    return out


def main():
    a = sys.argv[1:]
    inc = RB.OUT
    if "--routes" in a:
        k = a.index("--routes")
        inc = a[k + 1]
        del a[k:k + 2]
    each = "--each" in a
    after = 0.0
    if "--after" in a:                                  # only passes that began after this race time (without the crowd of the start)
        k = a.index("--after")
        after = float(a[k + 1])
        del a[k:k + 2]
    routes = RB.decode(RB.read_inc(inc))
    al = []
    for f in [x for x in a if not x.startswith("--")]:
        log = open(f[:-4] + ".txt", errors="replace").read() if os.path.exists(f[:-4] + ".txt") else ""
        ks = karts(f)
        track = int(f[:-4].rsplit("_t", 1)[1][0])       # ..._t<track>....csv
        for k, rows in ks.items():
            if k:
                for p in passes(rows, routes, track):
                    if p["t0"] < after:
                        continue
                    al.append(p)
                    if each and p["tried"]:
                        print("%-28s kart %2d route %d at %5.1f v %2.0f  %s  %5.1f s  resets %d hits %d  way %3.0f/%3.0f" % (
                            os.path.basename(f), k, p["route"], p["t0"], p["v0"], "done   " if p["done"] else WHY.get(p["why"], "gave up"), p["dt"], p["resets"], p["hits"], p["last"], routes[p["route"] - 1]["end"]))
    for n, q in enumerate(routes, 1):
        T, R = [p for p in al if p["route"] == n and p["tried"]], [p for p in al if p["route"] == n and not p["tried"]]
        if not T and not R:
            continue
        m = lambda v: (S.median(v), S.mean(v)) if v else (float("nan"),) * 2
        ok = [p["dt"] for p in T if p["done"]]
        print("route %d (track %d, entry %.3f): %d tries, %d done | done %.2f s, all tries mean %.2f s | road %d passes, median %.2f, mean %.2f s | gain done %+.2f, all %+.2f s | resets %.2f per try, %.2f on the road | hits %.2f / %.2f | failed: %s" % (
            n, q["track"], q["entry"], len(T), len(ok), m(ok)[0], m([p["dt"] for p in T])[1], len(R), *m([p["dt"] for p in R]), m([p["dt"] for p in R])[0] - m(ok)[0],
            m([p["dt"] for p in R])[1] - m([p["dt"] for p in T])[1], S.mean([p["resets"] for p in T]) if T else 0, S.mean([p["resets"] for p in R]) if R else 0,
            S.mean([p["hits"] for p in T]) if T else 0, S.mean([p["hits"] for p in R]) if R else 0,
            ", ".join("%s at %.0f" % (WHY.get(p["why"], "gave up").strip().lower(), p["last"]) for p in T if not p["done"]) or "-"))


if __name__ == "__main__":
    main()
