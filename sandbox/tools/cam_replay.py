"""The camera behind player 1's kart computed along a recording (no game run): when does the ball of
fn 0x42A330 touch the track's mesh, and how long does the camera stay near (cam_ball, cam_grow).

usage: cam_replay.py <recording.csv> <level.bsp> <size> <t from> <t to> [--ball R] [--grow V] [--list]
Camera 1: focus 0.6 above the kart, offset 0 0.5 -3.5, both times the camera's size (model.kart_camera),
the kart's yaw without pitch and roll. The smoothing of the angles is left out.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rwmesh


def opt(n, d):
    if n in sys.argv:
        i = sys.argv.index(n); v = float(sys.argv[i + 1]); del sys.argv[i:i + 2]; return v
    return d


def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def add(a, b, k=1.0): return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def closest(p, tris):
    """(distance, point) of the triangle nearest to p"""
    best = (9.0, p)
    for A, B, C in tris:
        ab, ac, ap = sub(B, A), sub(C, A), sub(p, A)
        n = cross(ab, ac); nn = dot(n, n)
        if nn < 1e-12: continue
        w, v = dot(cross(ab, ap), n) / nn, dot(cross(ap, ac), n) / nn
        if v >= 0 and w >= 0 and v + w <= 1:
            qs = [add(add(A, ab, v), ac, w)]
        else:
            qs = []
            for a, b in ((A, B), (B, C), (C, A)):
                e = sub(b, a); t = max(0.0, min(1.0, dot(sub(p, a), e) / (dot(e, e) or 1e-12)))
                qs.append(add(a, e, t))
        for q in qs:
            d = math.dist(p, q)
            if d < best[0]: best = (d, q)
    return best


def ray(p, q, tris):
    """the nearest hit of the segment p -> q (0..1), or None"""
    best, d = None, sub(q, p)
    for A, B, C in tris:
        e1, e2 = sub(B, A), sub(C, A)
        h = cross(d, e2); a = dot(e1, h)
        if abs(a) < 1e-9: continue
        s = sub(p, A); u = dot(s, h) / a; k = cross(s, e1); v = dot(d, k) / a; t = dot(e2, k) / a
        if u >= 0 and v >= 0 and u + v <= 1 and 0 <= t <= 1 and (best is None or t < best): best = t
    return best


def main():
    ball, grow, show = opt("--ball", 0.6), opt("--grow", 4.0), "--list" in sys.argv
    a = [x for x in sys.argv[1:] if x != "--list"]
    size, t0, t1 = float(a[2]), float(a[3]), float(a[4])
    s = math.sqrt(size / 100) if size < 100 else size / 100
    T = [tuple(tuple(v) for v in t[:3]) for part in rwmesh.load(a[1]) for t in part[1]]
    rows = []
    with open(a[0], encoding="utf-8") as f:
        ix = {c: i for i, c in enumerate(f.readline().strip().split(","))}
        for l in f:
            r = l.split(",")
            try:
                if r[1] == "0" and t0 <= float(r[0]) <= t1:
                    rows.append([float(r[ix[c]]) for c in ("t", "x", "y", "z", "fx", "fy", "fz", "cstate")])
            except (ValueError, IndexError):
                pass
    grid = {}
    for t in T:
        lo, hi = [int(min(v[k] for v in t) // 8) for k in (0, 2)], [int(max(v[k] for v in t) // 8) for k in (0, 2)]
        for i in range(lo[0], hi[0] + 1):
            for j in range(lo[1], hi[1] + 1): grid.setdefault((i, j), []).append(t)
    far = s * math.hypot(0.5, 3.5); ach, b0, last, near = far, 0.0, rows[0][0], 0.0
    n = touch = rays = small = 0
    for t, x, y, z, fx, fy, fz, cs in rows:
        dt, last = t - last, t
        if b0 > 0: b0 -= dt
        elif ach < far: ach = min(far, ach + grow * dt)
        h = math.hypot(fx, fz) or 1; l = math.hypot(0.5, 3.5)
        foc = (x, y + 0.6 * s, z); d = (-3.5 * fx / h / l, 0.5 / l, -3.5 * fz / h / l)
        pos = add(foc, d, ach)
        lo, hi = [min(p, q) - 0.8 for p, q in zip(foc, pos)], [max(p, q) + 0.8 for p, q in zip(foc, pos)]
        tris = {t for i in range(int(lo[0] // 8), int(hi[0] // 8) + 1) for j in range(int(lo[2] // 8), int(hi[2] // 8) + 1) for t in grid.get((i, j), ())}
        tris = [t for t in tris if all(min(v[k] for v in t) <= hi[k] and max(v[k] for v in t) >= lo[k] for k in range(3))]
        dist, why = closest(pos, tris)[0], ""
        if b0 <= 0 and dist < ball: b0 = 0.2; why = "ball"
        hit, p2 = ray(foc, pos, tris), pos
        if hit is not None: p2 = add(add(foc, sub(pos, foc), hit), d, -0.1)
        D, Q = closest(p2, tris)
        if 0 < D < 0.3: p2 = add(p2, sub(p2, Q), (0.3 - D) / D)
        if hit is not None or D < 0.3: ach = min(0.5, math.dist(p2, foc)); b0 = 0.2; why = "ray" if hit is not None else "small"
        n += 1; touch += b0 > 0; rays += why == "ray"; small += why == "small"; near += dt if ach < 0.95 * far else 0
        if show and n % 12 == 1: print("t %.2f ach %.2f dist %.2f %s cs %d" % (t, ach, dist, why, cs))
    print("%s %.1f..%.1f size %g ball %.2f grow %g: near for %.2f s of %.2f; frames held %d of %d (ray %d, small ball %d)" % (
        os.path.basename(a[0]), t0, t1, size, ball, grow, near, rows[-1][0] - rows[0][0], touch, n, rays, small))


main()
