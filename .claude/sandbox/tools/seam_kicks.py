"""Issue #32: kicks out of nothing in race_recorder.py recordings, and the seam that set them off.

usage (from .claude/sandbox): py tools/seam_kicks.py <NN> <recording.csv> [...]

A kick: for 4 steps all wheels are down and the body is steady, then within one step the body
turns more than 1.5 degrees and rises more than 0.03 (the velocity follows one step later, about
rise / step time). Printed per kick: video time (from the .json), speed, rise, the velocity
change, and "SEAM" when a bottom corner of the chassis box was 0..6 mm before a seam between two
road triangles and -2..12 mm above the road at the start of that step. The last line counts the
same condition in every 10th steady step without a kick.

In race_recorder.py files the columns fx fy fz hold the kart's SIDE axis (the velocity is at right
angles to them); forward = up x side. Kart size 100 % only: the box is the stock one.
"""
import collections
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rwmesh  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from race_recorder import media_time  # noqa: E402  (the public one in tools\)

COLS = "t x y z vx vy vz ux uy uz fx fy fz c0 c1 c2 c3".split()
CORNERS = (("FL", 1, -1), ("FR", 1, 1), ("RL", -1, -1), ("RR", -1, 1))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class Road:
    def __init__(self, nn):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "work", "l" + nn, "data", "mk2", "level" + nn, "objects", "level.bsp")
        self.tris, self.grid = [], collections.defaultdict(list)
        for _, ts in rwmesh.load(path):
            for a, b, c, m in ts:
                if a == b or b == c or a == c or rwmesh.normal(a, b, c)[1] < 0.3:
                    continue
                for gx in range(int(min(a[0], b[0], c[0]) // 4), int(max(a[0], b[0], c[0]) // 4) + 1):
                    for gz in range(int(min(a[2], b[2], c[2]) // 4), int(max(a[2], b[2], c[2]) // 4) + 1):
                        self.grid[gx, gz].append(len(self.tris))
                self.tris.append((a, b, c))

    def under(self, p):
        """(height, triangle) of the highest road under p, up to 0.15 above it, or None"""
        best, (x, y, z) = None, p
        for n in self.grid.get((int(x // 4), int(z // 4)), ()):
            a, b, c = self.tris[n]
            d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-9:
                continue
            k = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
            m = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            if min(k, m, 1 - k - m) < -1e-6:
                continue
            h = k * a[1] + m * b[1] + (1 - k - m) * c[1]
            if h < y + 0.15 and (best is None or h > best[0]):
                best = (h, n)
        return best


def corners(r, dt=0.0):
    u, s = (r["ux"], r["uy"], r["uz"]), (r["fx"], r["fy"], r["fz"])
    f = cross(u, s)
    c = [r[q] + r["v" + q] * dt for q in "xyz"]
    return [tuple(c[k] + f[k] * (0.0875 + 0.625 * a) - u[k] * 0.2 + s[k] * 0.555 * b for k in range(3))
            for _, a, b in CORNERS]


def seams(road, r, dt):
    """[(corner, distance before the seam, height above the road)] of the corners that cross one"""
    out = []
    for (name, _, _), p, q in zip(CORNERS, corners(r), corners(r, dt)):
        a, b = road.under(p), road.under(q)
        if not a or not b or a[1] == b[1]:
            continue
        t, best = road.tris[b[1]], 9.0
        for e in range(3):
            v, w = t[e], t[(e + 1) % 3]
            ln = math.hypot(w[0] - v[0], w[2] - v[2]) or 1
            best = min(best, abs((w[0] - v[0]) * (p[2] - v[2]) - (w[2] - v[2]) * (p[0] - v[0])) / ln)
        out.append((name, best, p[1] - a[0]))
    return out


def turn(a, b):
    return math.degrees(math.acos(max(-1, min(1, sum(a["u" + q] * b["u" + q] for q in "xyz")))))


def main():
    road = Road(sys.argv[1])
    n = hit = steady = same = 0
    for path in sys.argv[2:]:
        meta = json.load(open(path[:-3] + "json"))
        rows = []
        for r in csv.DictReader(open(path)):
            if r["kart"] == "0":
                try:
                    rows.append({k: float(r[k]) for k in COLS})
                except ValueError:
                    pass
        calm = [False] + [turn(a, b) < 0.6 and all(b["c%d" % q] for q in range(4)) for a, b in zip(rows, rows[1:])]
        for i in range(8, len(rows) - 4):
            a, b, c = rows[i - 1:i + 2]
            if not all(calm[i - 4:i]) or math.hypot(a["vx"], a["vz"]) < 20:
                continue
            dt = b["t"] - a["t"]
            rise = b["y"] - a["y"] - a["vy"] * dt
            kick = turn(a, b) > 1.5 and rise > 0.03
            if not kick and i % 10:
                continue
            s = [x for x in seams(road, a, dt) if x[1] < 0.006 and -0.002 < x[2] < 0.012]
            if not kick:
                steady, same = steady + 1, same + bool(s)
                continue
            n, hit = n + 1, hit + bool(s)
            v = media_time(meta, b["t"]) if "video_t" in meta else b["t"]
            dv = math.dist([b["v" + q] for q in "xyz"], [c["v" + q] for q in "xyz"])
            print("%s  %d:%05.2f  speed %3.0f  rise %.3f  kick %4.1f  (%.1f %.1f)  %s" % (
                os.path.basename(path)[:15], v // 60, v % 60, math.hypot(a["vx"], a["vz"]), rise, dv, a["x"], a["z"],
                "SEAM " + ", ".join("%s %.1f mm before, %.1f mm up" % (x[0], x[1] * 1e3, x[2] * 1e3) for x in s) if s else ""))
    print("kicks %d, at a seam %d; steady steps at a seam %.1f %%" % (n, hit, 100 * same / max(steady, 1)))


if __name__ == "__main__":
    main()
