"""The game's edge flags of a level.bsp, rebuilt in Python, and the edges it leaves active
inside flat road (issue #32: "invisible pixels").

usage: bsp_edge_flags.py <level.bsp> [--out edges.json] [--list N] [--near x z [r]]

What the exe does (RenderWare Physics, "Rwp"; traced 2026-11-28):
  0x408DBF (race setup) calls 0x4D1BE0 for the level's world: per atomic sector a bit array of
  4 bits per triangle (plugin offset [0x5D4360], all bits set), then 0x4D16C0 per sector, per
  triangle: 0x4D1A30 (normal, incircle; tolerance = 0.1 * incircle radius, query sphere 1.2 *
  incircle radius at the incentre) and RpCollisionWorldForAllIntersections with callback
  0x4D1770, which compares the triangle T with each triangle N in the sphere:
    d = nT . nN
    edge e of T (T[e] -> T[e+1]) is shared when N has the vertices T[e+1] -> T[e] (in that
    order, i.e. the same winding), each within the tolerance. Then with s = (nN x nT) . unit edge:
      s > 0                    -> edge bit e+1 cleared (no contacts from that edge)
      -0.2 < s <= 0, d > 0.5   -> cleared as well (nearly flat convex fold)
      s < 0 and d < -0.2       -> bit 0 cleared (sharp fold)
    d <= -0.99 ends the test with N; after all vertices, if d < -0.99 and N lies on or behind
    T's plane, bit 0 is cleared (double-sided pairs such as Insel's bridge deck).
  The trilist query (0x4D72C0, case at 0x4D73A4) copies the 4 bits into each triangle record
  (+48h; 0Fh when a sector has no flags).
So an edge stays active, and can push the kart, unless a neighbour has exactly the same two
corners. Not switched off: T-junctions (a corner of one piece in the middle of another's edge),
pieces whose corners do not meet, neighbours wound the other way.

Output: counts, and the "suspect" edges: active edges of road triangles (ny > 0.7) where the road
goes on at the same height and slope on the other side (0.15 beyond the edge middle: some
ground triangle within 0.03 of the extended plane, normals within 8 degrees). --out writes them
as JSON ([x1,y1,z1,x2,y2,z2,why], why: tjunction / reversed / gap / other) for loss checks.
"""
import argparse
import collections
import json
import math

import rwmesh


def tri_list(path):
    data = open(path, "rb").read()
    secs, flags = rwmesh.bsp_triangles(data)
    out = []
    for si, (_, tris) in enumerate(secs):
        for ti, (a, b, c, m) in enumerate(tris):
            out.append((a, b, c, m, si, ti))
    return out


def game_normal(a, b, c):
    """0x4D1A30's formula, normalised"""
    nx = (a[2] - b[2]) * c[1] + (b[2] - c[2]) * a[1] + (c[2] - a[2]) * b[1]
    ny = (c[0] - a[0]) * b[2] + (a[0] - b[0]) * c[2] + (b[0] - c[0]) * a[2]
    nz = (b[1] - c[1]) * a[0] + (c[1] - a[1]) * b[0] + (a[1] - b[1]) * c[0]
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln < 1e-12:
        return None
    return (nx / ln, ny / ln, nz / ln)


def inradius(a, b, c):
    la, lb, lc = math.dist(b, c), math.dist(c, a), math.dist(a, b)
    s = (la + lb + lc) / 2
    q = s * (s - la) * (s - lb) * (s - lc)
    return math.sqrt(q) / s if q > 0 and s > 0 else 0.0


def key(p, g=0.05):
    return (round(p[0] / g), round(p[1] / g), round(p[2] / g))


def build(tris, two_sided=True):
    """-> list of per-triangle flag nibbles (bit 0 face, bits 1..3 edges 0..2), normals"""
    normals = [game_normal(a, b, c) for a, b, c, *_ in tris]
    tols = [0.1 * inradius(a, b, c) for a, b, c, *_ in tris]
    # directed edges by rounded start vertex
    starts = collections.defaultdict(list)
    for i, (a, b, c, *_) in enumerate(tris):
        if normals[i] is None:
            continue
        for p in (a, b, c):
            starts[key(p)].append(i)
    flags = [0xF] * len(tris)
    for i, (a, b, c, *_) in enumerate(tris):
        nT = normals[i]
        if nT is None:
            continue
        V = (a, b, c)
        tol = tols[i]
        cand = set()
        for p in V:
            k = key(p)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        cand.update(starts.get((k[0] + dx, k[1] + dy, k[2] + dz), ()))
        cand.discard(i)
        for j in cand:
            nN = normals[j]
            W = tris[j][:3]
            d = sum(nT[k] * nN[k] for k in range(3))
            prev = 2
            for jj in range(3):
                for e in range(3):
                    if math.dist(W[jj], V[e]) <= tol and math.dist(W[prev], V[(e + 1) % 3]) <= tol:
                        cx = nN[1] * nT[2] - nT[1] * nN[2]
                        cy = nT[0] * nN[2] - nT[2] * nN[0]
                        cz = nN[0] * nT[1] - nN[1] * nT[0]
                        u = [V[(e + 1) % 3][k] - V[e][k] for k in range(3)]
                        lu = math.sqrt(sum(x * x for x in u)) or 1
                        s = (cx * u[0] + cy * u[1] + cz * u[2]) / lu
                        if s > 0 or (s > -0.2 and d > 0.5):
                            flags[i] &= ~(1 << (e + 1))
                        elif s < 0 and d < -0.2:
                            flags[i] &= ~1
                prev = jj
    if two_sided:
        _second_sides(tris, normals, flags)
    return flags, normals


def fold_off(tris, flags):
    """The one edge that the patch switches off itself (FOLD_EDGE, Sumpf), as payload/water.py does; how many it was."""
    from mhk2patch.consts import FOLD_EDGE
    n = 0
    for i, t in enumerate(tris):
        for e in range(3):
            a, b = ((v[0], v[2]) for v in (t[e], t[(e + 1) % 3]))
            if all(math.dist(p, q) < 1e-4 for p, q in zip(sorted((a, b)), sorted(FOLD_EDGE))):
                flags[i] &= ~(2 << e)
                n += 1
    return n


def _second_sides(tris, normals, flags):
    """Bit 0 (0x4D19B0): off when a triangle that looks the other way (d < -0.99) comes within 1.2 incircle
    radii of T's incentre and its first corner lies on or behind T's plane."""
    from loss_context import pt_tri
    inc, cells = [None] * len(tris), collections.defaultdict(list)
    for i, (a, b, c, *_) in enumerate(tris):
        if normals[i] is None:
            continue
        la, lb, lc = math.dist(b, c), math.dist(c, a), math.dist(a, b)
        inc[i] = tuple((la * a[k] + lb * b[k] + lc * c[k]) / (la + lb + lc) for k in range(3)), 1.2 * inradius(a, b, c)
        for x in range(int(min(a[0], b[0], c[0]) // 8), int(max(a[0], b[0], c[0]) // 8) + 1):
            for z in range(int(min(a[2], b[2], c[2]) // 8), int(max(a[2], b[2], c[2]) // 8) + 1):
                cells[x, z].append(i)
    for i, t in enumerate(tris):
        if inc[i] is None or not flags[i] & 1:
            continue
        (p, r), n = inc[i], normals[i]
        near = {j for x in range(int((p[0] - r) // 8), int((p[0] + r) // 8) + 1)
                for z in range(int((p[2] - r) // 8), int((p[2] + r) // 8) + 1) for j in cells.get((x, z), ())}
        for j in near:
            m = normals[j]
            if n[0] * m[0] + n[1] * m[1] + n[2] * m[2] < -0.99:
                q = tris[j]
                if sum((q[0][k] - t[0][k]) * n[k] for k in range(3)) <= 1e-4 and pt_tri(p, q[:3]) <= r:
                    flags[i] &= ~1
                    break


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bsp")
    ap.add_argument("--out")
    ap.add_argument("--list", type=int, default=0)
    ap.add_argument("--near", type=float, nargs="+", action="append")
    a = ap.parse_args()
    tris = tri_list(a.bsp)
    flags, normals = build(tris)
    # ground triangles by 2x2 cell for the "road goes on" test
    cells = collections.defaultdict(list)
    for i, (p, q, r, *_) in enumerate(tris):
        n = normals[i]
        if n is None or n[1] <= 0.7:
            continue
        xs, zs = (p[0], q[0], r[0]), (p[2], q[2], r[2])
        for gx in range(int(min(xs) // 2), int(max(xs) // 2) + 1):
            for gz in range(int(min(zs) // 2), int(max(zs) // 2) + 1):
                cells[(gx, gz)].append(i)

    def under(x, z):
        for i in cells.get((int(x // 2), int(z // 2)), ()):
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tris[i][:3]
            den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
            if abs(den) < 1e-12:
                continue
            l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / den
            l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / den
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) >= -1e-6:
                yield i, l1 * ay + l2 * by + l3 * cy

    # vertices for the T-junction test
    vgrid = collections.defaultdict(list)
    for i, (p, q, r, *_) in enumerate(tris):
        for v in (p, q, r):
            vgrid[(int(v[0] // 2), int(v[2] // 2))].append(v)

    cnt = collections.Counter()
    suspects = []
    for i, (p, q, r, m, si, ti) in enumerate(tris):
        n = normals[i]
        if n is None or n[1] <= 0.7:
            continue
        cnt["road tris"] += 1
        V = (p, q, r)
        for e in range(3):
            cnt["road edges"] += 1
            if not flags[i] >> (e + 1) & 1:
                cnt["off"] += 1
                continue
            A, B = V[e], V[(e + 1) % 3]
            mx, my, mz = [(A[k] + B[k]) / 2 for k in range(3)]
            C = V[(e + 2) % 3]
            # outward direction in x/z, away from the third corner
            ex, ez = B[0] - A[0], B[2] - A[2]
            le = math.hypot(ex, ez)
            if le < 0.05:
                cnt["short"] += 1
                continue
            ox, oz = -ez / le, ex / le
            if (C[0] - mx) * ox + (C[2] - mz) * oz > 0:
                ox, oz = -ox, -oz
            x, z = mx + 0.15 * ox, mz + 0.15 * oz
            # plane of T at (x, z)
            yp = my - (n[0] * (x - mx) + n[2] * (z - mz)) / n[1]
            ok = False
            for j, y in under(x, z):
                if j != i and abs(y - yp) < 0.03 and sum(n[k] * normals[j][k] for k in range(3)) > math.cos(math.radians(8)):
                    ok = True
                    break
            if not ok:
                cnt["active, real edge"] += 1
                continue
            # why was it not switched off?
            why = "other"
            W = None
            for j, y in under(x, z):
                W = tris[j][:3]
                break
            tj = False
            near_v = []
            for gx in range(int(min(A[0], B[0]) // 2), int(max(A[0], B[0]) // 2) + 1):
                for gz in range(int(min(A[2], B[2]) // 2), int(max(A[2], B[2]) // 2) + 1):
                    near_v += vgrid.get((gx, gz), [])
            for v in near_v:
                # a vertex strictly inside the edge?
                t = ((v[0] - A[0]) * (B[0] - A[0]) + (v[1] - A[1]) * (B[1] - A[1]) + (v[2] - A[2]) * (B[2] - A[2])) / (le * le + (B[1] - A[1]) ** 2)
                if 0.02 < t < 0.98:
                    px = [A[k] + t * (B[k] - A[k]) for k in range(3)]
                    if math.dist(px, v) < 0.01:
                        tj = True
                        break
            if tj:
                why = "tjunction"
            elif W is not None:
                if any(math.dist(W[jj], A) < 0.01 for jj in range(3)) and any(math.dist(W[jj], B) < 0.01 for jj in range(3)):
                    why = "reversed"
                else:
                    why = "gap"
            cnt["active, inside road: " + why] += 1
            suspects.append([*A, *B, why, m])
    print("%d triangles, flags: %s" % (len(tris), dict(cnt)))
    for near in a.near or []:
        x0, z0 = near[0], near[1]
        rr = near[2] if len(near) > 2 else 3
        print("near %.1f %.1f:" % (x0, z0))
        for s in suspects:
            d = seg_dist2(x0, z0, s)
            if d < rr:
                print("  %.2f away: (%.2f %.2f %.2f)-(%.2f %.2f %.2f) %s mat %d" % (d, *s[:6], s[6], s[7]))
    for s in suspects[:a.list]:
        print("  (%.2f %.2f %.2f)-(%.2f %.2f %.2f) %s mat %d" % (*s[:6], s[6], s[7]))
    if a.out:
        json.dump(suspects, open(a.out, "w"))


def seg_dist2(x, z, s):
    ax, az, bx, bz = s[0], s[2], s[3], s[5]
    dx, dz = bx - ax, bz - az
    L = dx * dx + dz * dz
    t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (z - az) * dz) / L))
    return math.hypot(x - ax - t * dx, z - az - t * dz)


if __name__ == "__main__":
    main()
