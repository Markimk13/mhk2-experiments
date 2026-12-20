"""Where a track's drivable ground lies close above its invisible meshes that put a kart back
(collision_drop, kind 3: the fall, car state 15; collision_border, kind 4: put back in the same step).

usage: mesh_gaps.py <level.bsp> <collision_drop.dff|collision_border.dff> [...] [--max 0.6] [--step 1.0]
Every point of a grid on every up-facing triangle of level.bsp (ny > 0.8) whose nearest mesh face below
is within --max: grouped in cells of 24 units, per cell the number of points, the smallest gap, the
ground's height, the share with ground below the mesh too (a deck above its bed).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rwmesh


def opt(n, d):
    if n in sys.argv:
        i = sys.argv.index(n); v = float(sys.argv[i + 1]); del sys.argv[i:i + 2]; return v
    return d


def tris(f):
    return [t[:4] for _, part in rwmesh.load(f) for t in part]


def grid(T, minny=0.0, cell=8.0):
    g = {}
    for t in T:
        a, b, c = t[:3]
        n = rwmesh.normal(a, b, c)
        if not n or abs(n[1]) < max(minny, 0.02): continue
        for i in range(int(min(a[0], b[0], c[0]) // cell), int(max(a[0], b[0], c[0]) // cell) + 1):
            for j in range(int(min(a[2], b[2], c[2]) // cell), int(max(a[2], b[2], c[2]) // cell) + 1):
                g.setdefault((i, j), []).append(t)
    return g


def heights(g, x, z, cell=8.0):
    out = []
    for a, b, c, m in g.get((int(x // cell), int(z // cell)), ()):
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-9: continue
        u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
        v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
        if u >= 0 and v >= 0 and u + v <= 1: out.append((u * a[1] + v * b[1] + (1 - u - v) * c[1], m))
    return out


def main():
    mx, step = opt("--max", 0.6), opt("--step", 1.0)
    ground = grid(tris(sys.argv[1]), 0.8)
    for f in sys.argv[2:]:
        mesh = grid(tris(f)); cells = {}
        for (i, j) in mesh:
            if (i, j) not in ground: continue
            n = int(8 / step)
            for p in range(n):
                for q in range(n):
                    x, z = i * 8 + (p + 0.5) * step, j * 8 + (q + 0.5) * step
                    M = [h for h, _ in heights(mesh, x, z)]
                    if not M: continue
                    H = [h for h, _ in heights(ground, x, z)]
                    for h in H:
                        low = [m for m in M if 0 <= h - m <= mx]
                        if low:
                            c = cells.setdefault((int(x // 24), int(z // 24)), [0, 9.0, None, 0, []])
                            c[0] += 1; c[3] += any(q < max(low) for q in H); c[4].append(h - max(low))
                            if h - max(low) < c[1]: c[1] = h - max(low); c[2] = (x, h, z)
        print("%s / %s: %d points within %.2f" % (sys.argv[1].split("/")[-3], "/".join(f.split("/")[-4:]), sum(c[0] for c in cells.values()), mx))
        for k, c in sorted(cells.items(), key=lambda e: -e[1][0])[:14]:
            g = sorted(c[4]); print("   %4d points, gap %.2f .. median %.2f, nearest (%.0f %.2f %.0f), bed below the mesh too %3.0f %%" % (c[0], c[1], g[len(g) // 2], *c[2], 100 * c[3] / c[0]))


if __name__ == "__main__":
    main()
