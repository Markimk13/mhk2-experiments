"""Issue #32: which respawns of kart 0 come from the track's reset geometry (collision_border.dff).

usage (from .claude/sandbox): py tools/reset_walls.py <NN> <recording.csv> [...] [--border <file.dff>]

The game puts a kart back on the road at once when any of its shapes touches the reset mesh
(0x431B1A: per contact the mesh kind from fn 0x441150, 1 level.bsp, 2 collision_objects,
3 collision_drop, 4 collision_border; kind 4 sends "reset car"). Since 1.11 the patch always
mounts the V1.1 data (mhk2-01.dat), which replaces collision_border.dff on levels 1-4 and 6-8.
So the default mesh is the V1.1 one, extracted with
  py tools/datextract.py <v11_data of local.json> work/lNNv11 levelNN
and work/lNN's (V1.0) when that folder is missing.

Per respawn (animation 20 after the start): where, speed, lat, the distance from the kart's
position to the reset mesh one frame before (the box reaches about 0.6..0.9 from its centre),
and for contacts the floor of level.bsp (faces with |ny| > 0.8) 1.5 units on the kart's side of
the wall and 1.5 units beyond it ("-" = no floor within 3 units below).
"""
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rwmesh


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def closest(p, a, b, c):
    """Closest point on triangle abc to p (Ericson, Real-Time Collision Detection 5.1.5)."""
    ab, ac, ap = sub(b, a), sub(c, a), sub(p, a)
    d1, d2 = dot(ab, ap), dot(ac, ap)
    if d1 <= 0 and d2 <= 0:
        return a
    bp = sub(p, b)
    d3, d4 = dot(ab, bp), dot(ac, bp)
    if d3 >= 0 and d4 <= d3:
        return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3)
        return (a[0] + v * ab[0], a[1] + v * ab[1], a[2] + v * ab[2])
    cp = sub(p, c)
    d5, d6 = dot(ab, cp), dot(ac, cp)
    if d6 >= 0 and d5 <= d6:
        return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6)
        return (a[0] + w * ac[0], a[1] + w * ac[1], a[2] + w * ac[2])
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        bc = sub(c, b)
        return (b[0] + w * bc[0], b[1] + w * bc[1], b[2] + w * bc[2])
    den = 1 / (va + vb + vc)
    v, w = vb * den, vc * den
    return (a[0] + ab[0] * v + ac[0] * w, a[1] + ab[1] * v + ac[1] * w, a[2] + ab[2] * v + ac[2] * w)


class Track:
    def __init__(self, nn, border=None):
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work")
        obj = lambda d: os.path.join(here, d, "data", "mk2", "level%s" % nn, "objects")
        if border is None:
            border = os.path.join(obj("l%sv11" % nn), "collision_border.dff")
            if not os.path.exists(border):
                border = os.path.join(obj("l%s" % nn), "collision_border.dff")
        self.border_file = border
        self.border = [t for _, ts in rwmesh.load(border) for t in ts]
        self.floor = []
        for _, ts in rwmesh.load(os.path.join(obj("l%s" % nn), "level.bsp")):
            for a, b, c, m in ts:
                n = rwmesh.normal(a, b, c)
                if n and abs(n[1]) > 0.8:
                    self.floor.append((a, b, c, m))

    def nearest_border(self, p):
        best = None
        for t in self.border:
            if min(abs(v[0] - p[0]) + abs(v[2] - p[2]) for v in t[:3]) > 150:
                continue
            q = closest(p, *t[:3])
            d = math.dist(p, q)
            if best is None or d < best[0]:
                n = cross(sub(t[1], t[0]), sub(t[2], t[0]))
                ln = math.sqrt(dot(n, n)) or 1
                best = (d, q, (n[0] / ln, n[1] / ln, n[2] / ln))
        return best

    def floor_y(self, x, z, y0):
        """The highest floor at (x, z) within y0 - 3 .. y0 + 1, or None."""
        top = None
        for a, b, c, m in self.floor:
            if not (min(a[0], b[0], c[0]) <= x <= max(a[0], b[0], c[0])
                    and min(a[2], b[2], c[2]) <= z <= max(a[2], b[2], c[2])):
                continue
            d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-9:
                continue
            l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
            l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) < -1e-6:
                continue
            y = l1 * a[1] + l2 * b[1] + l3 * c[1]
            if y0 - 3 <= y <= y0 + 1 and (top is None or y > top[0]):
                top = (y, m)
        return top


def main():
    args = sys.argv[1:]
    border = None
    if "--border" in args:
        i = args.index("--border")
        border = args[i + 1]
        del args[i:i + 2]
    nn, files = args[0], args[1:]
    tr = Track(nn, border)
    print("reset mesh: %s (%d triangles)" % (tr.border_file, len(tr.border)))
    n_all = n_wall = 0
    for fn in files:
        rows = [r for r in csv.DictReader(open(fn)) if r["kart"] == "0"]
        prev, seen = None, False
        for i, r in enumerate(rows):
            cs = int(r["cstate"])
            if cs != 20:
                seen = True
            if cs == 20 and prev != 20 and seen and i > 5:
                p0 = rows[i - 1]
                p = (float(p0["x"]), float(p0["y"]), float(p0["z"]))
                v = math.sqrt(sum(float(p0[k]) ** 2 for k in ("vx", "vy", "vz")))
                d, q, n = tr.nearest_border(p)
                n_all += 1
                line = "%s t %7.2f (%7.1f %5.1f %7.1f) v %5.1f lat %5.2f wheels %s%s%s%s  reset mesh %5.2f" % (
                    os.path.basename(fn)[:-4], float(r["t"]), *p, v, float(p0["lat"]),
                    p0["c0"], p0["c1"], p0["c2"], p0["c3"], d)
                if d < 1.2:
                    n_wall += 1
                    s = 1 if dot(sub(p, q), n) < 0 else -1      # +s*n points away from the kart
                    fl = [tr.floor_y(q[0] + s * k * n[0], q[2] + s * k * n[2], p[1]) for k in (-1.5, 1.5)]
                    line += "  CONTACT  floor kart side %s, beyond %s" % tuple(
                        "%.2f" % f[0] if f else "-" for f in fl)
                print(line)
            prev = cs
    print("respawns %d, at the reset mesh %d" % (n_all, n_wall))


if __name__ == "__main__":
    main()
