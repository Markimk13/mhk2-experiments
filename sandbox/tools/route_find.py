r"""Looks for shortcuts of a track from its files alone, without a recording (issue #41, point 9: a trial).

usage: route_find.py <track 0..7> [--cell 2.5] [--min 0.3] [--known cuts.txt] [--out found.json]
       route_find.py --routes <found.json> <track> <spec.json> [number ...]     the ways as routes for route_build.py (all, or by rank)

1. The floor: the up-facing triangles of level.bsp on a grid of `cell` units, several floors per cell, each with the
   `material resistance` of its texture (objects.txt). Steep triangles of level.bsp and collision_objects.dff are walls,
   collision_border.dff and collision_drop.dff (V1.1 of them where work\lNNv11 has one) are forbidden.
2. The road: the cells within the road's width around the centre line, with the learned speed there (geo_tables.inc).
3. From every 10th unit of the line the quickest way over the cells beside the road back to the road (Dijkstra), with a
   speed per resistance; the time on the road between the two ends minus this time, minus 0.7 s per 90 degrees of
   turn at the two ends, is the estimated gain.
4. The best way of each group of overlapping ways is printed. A way is an idea only: the game has to try it.
Needs work\lNN (datextract.py: objects.txt, level.bsp, collision*.dff).
"""
import argparse, heapq, json, math, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rwmesh
from track_line import Line, SANDBOX

SPEED = [(0.0, 56.0), (0.05, 46.0), (0.2, 33.0), (0.4, 26.0), (0.5, 24.0), (1.0, 17.0)]
CLIMB, DROP = 0.75, 8.0      # units up per unit driven, units down in one step


def speed_of(res):
    for (a, va), (b, vb) in zip(SPEED, SPEED[1:]):
        if res <= b:
            return va + (vb - va) * (res - a) / (b - a)
    return SPEED[-1][1]


def files(track):
    n = track + 1
    base = os.path.join(SANDBOX, "work", "l%02d%s", "data", "mk2", "level%02d", "objects")
    out = {}
    for v in ("", "v11"):
        d = base % (n, v, n)
        if os.path.isdir(d):
            for f in os.listdir(d):
                out[f.lower()] = os.path.join(d, f)
    return out


def bsp_textures(data):
    """texture name per material of a .bsp"""
    names = []
    _, s, _, body = next(rwmesh.chunks(data, 0, len(data)))
    for t, s2, _, b in rwmesh.chunks(data, body, body + s):
        if t != 0x08:
            continue
        for t3, s3, _, b3 in rwmesh.chunks(data, b, b + s2):
            if t3 != 0x07:
                continue
            name = ""
            for t4, s4, _, b4 in rwmesh.chunks(data, b3, b3 + s3):
                if t4 == 0x06:
                    for t5, s5, _, b5 in rwmesh.chunks(data, b4, b4 + s4):
                        if t5 == 0x02 and not name:
                            name = data[b5:b5 + s5].split(b"\0")[0].decode("cp1252")
            names.append(name)
    return names


def materials(track):
    """texture name -> resistance"""
    s = open(os.path.join(SANDBOX, "work", "l%02d" % (track + 1), "objects.txt"), encoding="cp1252").read()
    tex = dict((a.lower(), int(b)) for a, b in re.findall(r'"([^"]+)" (\d+)', s[s.index('[] "Textures"'):s.index('[] "Materials"')]))
    mats = s[s.index('[] "Materials"'):]
    order = [m for _, m in re.findall(r'"material #(\d+)" "([^"]+)"', mats)]
    res = {n: float(r) for n, r in re.findall(r'\[MaterialProperty\] "([^"]+)".*?"material resistance" ([\d.]+)', mats, re.S)}
    return {t: res.get(order[i], 0.0) for t, i in tex.items() if i < len(order)}


def sample(t, step):
    a, b, c = t[:3]
    n = max(1, int(max(math.dist(a, b), math.dist(b, c), math.dist(a, c)) / step) + 1)
    for i in range(n + 1):
        for j in range(n + 1 - i):
            u, v = i / n, j / n
            yield tuple(a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * v for k in range(3))


class Map:
    def __init__(self, track, cell, blocked=()):
        self.cell, self.line = cell, Line(track, step=2.0)
        f = files(track)
        self.floor, self.wall, self.bad = {}, {}, {}
        bsp = open(f["level.bsp"], "rb").read()
        names, res = bsp_textures(bsp), materials(track)
        xs, zs = [p[0] for p in self.line.pts], [p[2] for p in self.line.pts]
        self.box = min(xs) - 60, max(xs) + 60, min(zs) - 60, max(zs) + 60
        for _, tris in rwmesh.bsp_triangles(bsp)[0]:
            for t in tris:
                if not any(self.box[0] < p[0] < self.box[1] and self.box[2] < p[2] < self.box[3] for p in t[:3]):
                    continue
                n = rwmesh.normal(*t[:3])[1]
                if n > 0.55:
                    self.add_floor(t, res.get(names[t[3]].lower(), 0.0) if t[3] < len(names) else 0.0)
                elif abs(n) < 0.5:
                    self.add(self.wall, t)
        for name, where in (("collision_objects.dff", self.wall), ("collision.dff", self.wall),
                            ("collision_border.dff", self.bad), ("collision_drop.dff", self.bad)):
            if name in f:
                for _, tris in rwmesh.load(f[name]):
                    for t in tris:
                        if where is self.wall and rwmesh.normal(*t[:3])[1] > 0.55:
                            continue
                        self.add(where, t)
        for x, y, z in blocked:                          # places where karts got stuck or were set back (route_learn.py)
            for a in range(-3, 4):
                for b in range(-3, 4):
                    if a * a + b * b < 11:
                        self.bad.setdefault(self.key(x + a, z + b), set()).add(round(y * 2))
        self.nodes()

    def key(self, x, z):
        return int(math.floor(x / self.cell)), int(math.floor(z / self.cell))

    def add(self, where, t):
        for p in sample(t, self.cell * 0.4):            # the reset walls half a kart wide, so no step slips through between two cells
            h = round(p[1] * 2)
            for dx, dz in ((0, 0), (1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3)) if where is self.bad else ((0, 0),):
                where.setdefault(self.key(p[0] + dx, p[2] + dz), set()).add(h)

    def add_floor(self, t, res):
        a, b, c = t[:3]
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-9:
            return
        x0, z0 = self.key(min(a[0], b[0], c[0]), min(a[2], b[2], c[2]))
        x1, z1 = self.key(max(a[0], b[0], c[0]), max(a[2], b[2], c[2]))
        for i in range(x0, x1 + 1):
            for j in range(z0, z1 + 1):
                x, z = (i + 0.5) * self.cell, (j + 0.5) * self.cell
                u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
                v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
                if u > -1e-6 and v > -1e-6 and u + v < 1 + 1e-6:
                    self.floor.setdefault((i, j), []).append((u * a[1] + v * b[1] + (1 - u - v) * c[1], res))

    def nodes(self):
        self.pos, self.res, self.at = [], [], {}
        for (i, j), fl in self.floor.items():
            fl.sort(reverse=True)
            last = 1e9
            for y, r in fl:
                if last - y < 0.8:                      # the same floor (two layers of texture): the upper one
                    continue
                last = y
                if any(y - 2 < h / 2 < y + 3 for h in self.bad.get((i, j), ())):
                    continue
                if any(y + 0.8 < h / 2 < y + 2.2 for h in self.wall.get((i, j), ())):
                    continue
                self.at.setdefault((i, j), []).append(len(self.pos))
                self.pos.append(((i + 0.5) * self.cell, y, (j + 0.5) * self.cell))
                self.res.append(r)
        n = len(self.pos)
        self.road = [-1] * n
        for k, p in enumerate(self.pos):                # the road: near a piece of the line at the same height
            gx, gz = int(p[0] // 20), int(p[2] // 20)
            best = None
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for i in self.line._grid.get((gx + dx, gz + dz), ()):
                        q = self.line.pts[i]
                        if abs(q[1] - p[1]) < 4:
                            d = (q[0] - p[0]) ** 2 + (q[2] - p[2]) ** 2
                            if best is None or d < best[0]:
                                best = d, i
            if best and best[0] < (self.line.width[best[1]] / 2) ** 2:
                self.road[k] = best[1]
        self.links = [None] * n
        self.tight = [0] * n                            # how many of the 8 cells around have no floor to drive on: keep clear
        for k, p in enumerate(self.pos):
            i, j = self.key(p[0], p[2])
            for a, b in self.STEPS[:8]:
                if not any(-3 < self.pos[m][1] - p[1] < 2 for m in self.at.get((i + a, j + b), ())):
                    self.tight[k] += 1

    STEPS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1),
             (2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (1, -2), (-1, 2), (-1, -2)]

    def near(self, k):
        if self.links[k] is None:
            x, y, z = self.pos[k]
            i, j = self.key(x, z)
            out = []
            for a, b in self.STEPS:
                d = math.hypot(a, b) * self.cell
                for m in self.at.get((i + a, j + b), ()):
                    dy = self.pos[m][1] - y
                    if -DROP < dy < CLIMB * d:
                        if abs(a) + abs(b) == 3:        # a knight's step: the cell between must be free as well
                            h = (i + (a > 0) - (a < 0) if abs(a) == 2 else i, j + (b > 0) - (b < 0) if abs(b) == 2 else j)
                            if not self.at.get(h):
                                continue
                        out.append((m, math.sqrt(d * d + dy * dy)))
            self.links[k] = out
        return self.links[k]


def road_time(track, line):
    """seconds from the line's start to each point: learned speeds"""
    b = [int(x) for l in open(os.path.join(HERE, "geo_tables.inc")) if l.strip().startswith("db") for x in re.findall(r"\d+", l)]
    sp = [max(8.0, b[track * 512 + 2 * i] / 2) for i in range(256)]
    t, out = 0.0, []
    for i in range(line.n):
        out.append(t)
        t += line.step / sp[int(i * 256 / line.n) % 256]
    return out, t, sp


def angle(a, b):
    d = math.hypot(*a) * math.hypot(*b)
    return math.degrees(math.acos(max(-1, min(1, (a[0] * b[0] + a[1] * b[1]) / d)))) if d else 0.0


def find(track, cell, least, blocked=()):
    m = Map(track, cell, blocked)
    ln = m.line
    at, lap, sp = road_time(track, ln)
    byline = {}
    for k, i in enumerate(m.road):
        if i >= 0:
            byline.setdefault(i // 5, []).append(k)
    pure = [1 / speed_of(r) for r in m.res]
    near = [max([m.tight[k]] + [m.tight[n] // 2 for n, _ in m.near(k)]) for k in range(len(m.pos))]
    cost = [c * (1 + 0.3 * t) for c, t in zip(pure, near)]
    ways = []
    for g, ks in sorted(byline.items()):
        i0 = g * 5
        dist, prev, q = {}, {}, []
        for k in ks:
            dist[k] = 0.0
            q.append((0.0, k))
        heapq.heapify(q)
        ends = {}
        while q:
            t, k = heapq.heappop(q)
            if t > dist[k] or t > 12:
                continue
            if t > 0 and m.road[k] >= 0:
                ends.setdefault(m.road[k] // 5, (t, k))
                continue
            for n, d in m.near(k):
                if m.road[n] >= 0 and t == 0:
                    continue
                nt = t + d * cost[n]
                if nt < dist.get(n, 1e9):
                    dist[n], prev[n] = nt, k
                    heapq.heappush(q, (nt, n))
        for e, (t, k) in ends.items():
            i1 = m.road[k]
            di = (i1 - i0) % ln.n
            if not 10 < di < ln.n * 0.5:
                continue
            tr = (at[i1] - at[i0]) % lap
            path = [k]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            path.reverse()
            t = sum(math.dist(m.pos[a], m.pos[b]) * pure[b] for a, b in zip(path, path[1:]))
            if tr - t < least:
                continue
            P = [m.pos[c] for c in path]
            s = m.road[path[0]]
            w = min(4, len(P) - 1)
            dirs = [(ln.pts[(i + 3) % ln.n][0] - ln.pts[i - 3][0], ln.pts[(i + 3) % ln.n][2] - ln.pts[i - 3][2]) for i in (s, i1)]
            turn = (angle(dirs[0], (P[w][0] - P[0][0], P[w][2] - P[0][2])), angle(dirs[1], (P[-1][0] - P[-1 - w][0], P[-1][2] - P[-1 - w][2])))
            gain = tr - t - 0.7 * (turn[0] + turn[1]) / 90
            off = sum(math.dist(a, b) for a, b in zip(P, P[1:]))
            if gain > least and (gain > 0.3 or di * ln.step - off > 15):     # not every bend cut a little
                ways.append(dict(gain=gain, k0=s / ln.n, k1=i1 / ln.n, di=di * ln.step, off=off,
                                 t=t, road=tr, turn=turn, res=max(m.res[c] for c in path), pts=P))
    ways.sort(key=lambda w: -w["gain"])
    out = []
    for w in ways:
        def over(o):
            a, b = w["k0"], w["k0"] + (w["k1"] - w["k0"]) % 1
            c, d = o["k0"], o["k0"] + (o["k1"] - o["k0"]) % 1
            return any(min(b, d + s) - max(a, c + s) > 0.4 * (max(b, d + s) - min(a, c + s)) for s in (-1, 0, 1))
        if not any(over(o) for o in out):
            out.append(w)
    return m, out


def smooth(pts, rounds):
    for _ in range(rounds):
        pts = [pts[0]] + [tuple((a[c] + 2 * b[c] + d[c]) / 4 for c in range(3)) for a, b, d in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    return pts


def to_route(track, line, sp, way, name, lead=30.0, tail=62.0, side=55.0, brake=25.0):
    """a way -> a route: a piece of the road before and behind it, smoothed, with speeds (bends: side units/s^2)"""
    n, st = line.n, line.step
    i0, i1 = int(round(way["k0"] * n)), int(round(way["k1"] * n))
    pre = [line.pts[(i0 - k) % n] for k in range(int(lead / st), 1, -1)]
    post = [line.pts[(i1 + k) % n] for k in range(2, int(tail / st) + 1)]
    raw = pre + [tuple(p) for p in way["pts"]] + post
    dense = []
    for a, b in zip(raw, raw[1:]):                      # one point per 2 units, then the corners of the grid go
        k = max(1, int(math.dist(a, b) / 2))
        dense += [tuple(a[c] + (b[c] - a[c]) * j / k for c in range(3)) for j in range(k)]
    pts = smooth(dense + [raw[-1]], 30)
    v = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 3)], pts[min(len(pts) - 1, i + 3)]
        la, lb, lc = math.dist(a[::2], p[::2]), math.dist(p[::2], b[::2]), math.dist(a[::2], b[::2])
        cr = abs((p[0] - a[0]) * (b[2] - p[2]) - (p[2] - a[2]) * (b[0] - p[0]))
        kap = 2 * cr / (la * lb * lc) if la * lb * lc > 1e-6 else 0
        v.append(max(14.0, min(66.0, math.sqrt(side / kap) if kap > 1e-4 else 66.0)))
    for i in range(len(v) - 2, -1, -1):
        v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * brake * math.dist(pts[i], pts[i + 1])))
    length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    return dict(name=name, track=track, chance=1 / 3, vmin=0, entry=((i0 - int(lead / st)) % n) / n, tmax=round(length / 18 + 2, 1),
                points=[[*p, w] for p, w in zip(pts, v)])


def main():
    if sys.argv[1] == "--routes":
        found, track, out = json.load(open(sys.argv[2])), int(sys.argv[3]), sys.argv[4]
        ln = Line(track, step=2.0)
        sp = road_time(track, ln)[2]
        pick = [int(x) for x in sys.argv[5:]] or range(len(found))
        json.dump([to_route(track, ln, sp, found[k], "t%d-found-%d" % (track, k)) for k in pick], open(out, "w"))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("track", type=int)
    ap.add_argument("--cell", type=float, default=2.5)
    ap.add_argument("--min", type=float, default=0.3)
    ap.add_argument("--known", help="cuts_N.txt: marks the ways the recordings know")
    ap.add_argument("--out")
    a = ap.parse_args()
    m, ways = find(a.track, a.cell, a.min)
    known = []
    if a.known:
        for l in open(a.known, encoding="utf-8", errors="replace"):
            r = re.search(r"n\s+(\d+).*k ([\d.]+)->([\d.]+)", l)
            if r:
                known.append((int(r[1]), float(r[2]), float(r[3])))
    print("track %d: %d cells of floor, %d of road, %d ways" % (a.track, len(m.pos), sum(r >= 0 for r in m.road), len(ways)))
    hit = set()
    for w in ways:
        ks = [i for i, k in enumerate(known) if abs(k[1] - w["k0"]) < 0.03 and abs(k[2] - w["k1"]) < 0.03]
        hit.update(ks)
        print("  %.3f->%.3f  road %4.0f u %4.1f s  way %4.0f u %4.1f s  turns %3.0f %3.0f  resistance %.2f  y %.0f..%.0f  gain %.1f s  %s" % (
            w["k0"], w["k1"], w["di"], w["road"], w["off"], w["t"], *w["turn"], w["res"], min(p[1] for p in w["pts"]), max(p[1] for p in w["pts"]),
            w["gain"], "known, n %d" % max(known[i][0] for i in ks) if ks else ""))
    for i, k in enumerate(known):
        if i not in hit and k[0] >= 2:
            print("  not found: n %d %.3f->%.3f" % k)
    if a.out:
        json.dump(ways, open(a.out, "w"))


if __name__ == "__main__":
    main()
