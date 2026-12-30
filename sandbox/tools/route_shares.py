r"""How often the computer karts take their shortcuts against the chance (#47): why the others stayed on the road.

usage: route_shares.py <race.csv> ... [--old] [--track N] [--each]      several races of one track or more; a line per shortcut

Races of ai_race.py --routes or recordings of race_recorder.py (these have no column of the route: a kart counts as "in" when it
drives along the shortcut's points where they are away from the road, so tries that were given up early look like the road).
Per pass at a shortcut's entry: the chance by the rule (model.route_chance, the lap and the place then), what kept a kart from it
whatever the dice: gave up another one less than a tenth of a lap ago or still on it, too large, among the first third, more than
14 units beside the entry, too slow, too fast. "meant" is the mean chance of all passes, "possible" the share of the passes that
nothing kept from it, "in" turned in, "through" came to its end (both as a share of all passes), "back" sent back by a check on the
way. --old: the rule until 1.14-pre413 (the place counts in every lap); reads geo_routes.inc of the working folder.
"""
import csv
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "tools")]
import route_build as RB
from mhk2patch.model import champ_points, route_chance, route_fits

NAMES = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")
BLOCK, OFF, JUMP = 0.1, 14.0, 0.02


def frames(path):
    """per frame (t, {kart: (x, y, z, speed, prog, path, state, route or None, way)})"""
    with open(path, newline="") as f:
        r = csv.reader(f)
        h = {n: k for k, n in enumerate(next(r))}
        ix = [h[n] for n in ("kart", "x", "y", "z", "vx", "vy", "vz", "prog", "pathprog", "cstate")]
        rt = h.get("route")
        t, now, need = None, {}, max(ix + [rt or 0]) + 1
        for row in r:
            if len(row) < need:
                continue
            if row[0] != t:
                if now:
                    yield float(t), now
                t, now = row[0], {}
            k, x, y, z, vx, vy, vz, prog, path_, state = (row[i] for i in ix)
            now[int(k)] = (float(x), float(y), float(z), math.sqrt(float(vx) ** 2 + float(vy) ** 2 + float(vz) ** 2), float(prog), float(path_),
                           int(state), None if rt is None else int(row[rt]), 0.0 if rt is None else float(row[rt + 1]))
        if now:
            yield float(t), now


def away(q, road):
    """the points of a shortcut that are at least 9 units from every place of the road"""
    out = []
    for p in q["points"][:int(q["end"] // 5) + 1]:
        if min((math.hypot(p[0] - x, p[2] - z) for x, y, z in road if abs(p[1] - y) < 6), default=99) >= 9:
            out.append(p)
    return out


def laps_left(prog, start, laps):
    """from the progress: a lap ends where the first kart of the grid stood behind the line (the counter runs there)"""
    return max(1, laps - max(0, int(prog - start)))


def race(path, routes, track, old, laps=3, humans=1):
    rows = [(n, q) for n, q in enumerate(routes) if q["track"] == track]
    out, last, block, on, dist = [], {}, {}, {}, {}
    karts, line = None, None
    for t, now in frames(path):
        if karts is None:
            karts = len(now)
            line = max(v[4] % 1 for v in now.values()) if min(v[4] for v in now.values()) > .5 else 0.0
        order = None
        for k, v in now.items():
            if k < humans:
                continue
            a = last.get(k)
            last[k] = v
            if a is None:
                continue
            if a[7] not in (None, 0) and v[7] != a[7]:          # left a route: through, or given up
                p = on.pop(k, None)
                q = routes[a[7] - 1]
                through = a[8] >= q["end"] - 6
                if not through:
                    block[k] = v[4] + BLOCK
                if p is not None:
                    p.update(through=through, way=a[8], state=v[6], checks=any(5 * c <= a[8] + 1 < 5 * c + 3 for c in q["checks"] if c))
            for p in [p for p in dist.get(k, ()) if t - p["t"] > 30]:
                dist[k].remove(p)
            for p in dist.get(k, ()):                            # a recording: near the points one after another
                while p["next"] < len(p["points"]) and math.dist(v[:3], p["points"][p["next"]][:3]) < 6:
                    p["next"] += 1
                p["in"] = p["next"] >= max(2, len(p["points"]) // 2)
                p["through"] = p["next"] >= len(p["points"]) - 1
            if v[7] and v[7] != a[7]:                            # on a route since this row; its entry is this row or one just before
                p = next((p for p in reversed(out[-3 * karts:]) if p["kart"] == k and p["route"] == v[7] - 1 and t - p["t"] < 0.3), None)
                if p:
                    p["in"], p["why"] = True, ""
                    on[k] = p
            step = v[5] - a[5]
            if not 0 < step < JUMP:
                continue
            for n, q in rows:
                if not a[5] < q["entry"] <= v[5]:
                    continue
                order = order or sorted(now, key=lambda i: -now[i][4])
                place = order.index(k)
                left = 1 if old else laps_left(v[4], line, laps)
                p = dict(route=n, kart=k, t=t, place=place, left=left, v=v[3], chance=route_chance(int(q["chance"] * 256 + .5), int(q["caution"] * 256 + .5), place, karts, left) / 256)
                p["in"] = p["through"] = False
                off = math.hypot(v[0] - q["points"][0][0], v[2] - q["points"][0][2])
                p["why"] = ("on another" if v[7] not in (None, 0, n + 1) else "gave up" if v[4] < block.get(k, -9) else
                            "third" if not route_fits(place, karts, 100, behind=q["behind"]) else "beside" if off > OFF else
                            "slow" if v[3] < q["vmin"] and not q["chance_clear"] else "fast" if q["vmax"] and v[3] > q["vmax"] else
                            "slow" if v[3] < q["vmin"] else "")
                out.append(p)
                if v[7] is None:
                    p.update(next=0, points=q.get("away") or q["points"])
                    dist.setdefault(k, []).append(p)
                elif v[7] == n + 1:
                    p["in"], p["why"] = True, ""
                    on[k] = p
    return out, karts


def main():
    a = sys.argv[1:]
    old, each = "--old" in a, "--each" in a
    track = int(a[a.index("--track") + 1]) if "--track" in a else None
    routes = RB.decode(RB.read_inc())
    al = {}
    for f in a:
        if not f.endswith(".csv"):
            continue
        tr = track if track is not None else int(re.search(r"_t(\d)", os.path.basename(f)).group(1))
        if "route" not in open(f).readline():                    # a recording: the road, from all karts of the middle lateral
            road = set()
            for i, row in enumerate(csv.DictReader(open(f, newline=""))):
                if i % 40 == 0 and row.get("lat") and 0 <= float(row["lat"]) <= 1:
                    road.add(tuple(round(float(row[c]) / 3) * 3 for c in "xyz"))
            for q in routes:
                if q["track"] == tr:
                    q["away"] = away(q, road)
        got, karts = race(f, routes, tr, old)
        for p in got:
            al.setdefault((p["route"], "7" if karts <= 12 else "50"), []).append(p)
    print("%-16s %5s %6s | %5s %8s %5s %7s %5s | kept from it whatever the chance" % ("shortcut", "karts", "passes", "meant", "possible", "in", "through", "back"))
    for (n, karts), v in sorted(al.items()):
        pc = lambda c: "%3.0f %%" % (100 * sum(map(bool, c)) / len(v))
        why = {}
        for p in v:
            why[p["why"]] = why.get(p["why"], 0) + (not p["in"])
        print("%-16s %5s %6d | %3.0f %% %8s %5s %7s %5s | %s" % (
            "%s %.2f" % (NAMES[routes[n]["track"]], routes[n]["entry"]), karts, len(v), 100 * sum(p["chance"] for p in v) / len(v),
            pc(not p["why"] for p in v), pc(p["in"] for p in v), pc(p["through"] for p in v), pc(p["in"] and not p["through"] and p.get("checks") for p in v),
            ", ".join("%s %.0f %%" % (w, 100 * c / len(v)) for w, c in sorted(why.items(), key=lambda x: -x[1]) if w and c)))
        if each:
            for p in v:
                print("   ", {k: x for k, x in p.items() if k != "points"})


if __name__ == "__main__":
    main()
