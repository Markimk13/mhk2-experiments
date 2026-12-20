"""From the visible touch to the hit: a Fakebox and an X-Feld come to a standing kart, from many sides.

usage: item_touch.py <build dir> <size in %> <special 0|1> <kart size in %> [fps]     (E2E_PLANNERS as the patcher prints it)

The test moves the item towards player 1 (from 5 directions, its middle aimed at the kart or past it) and reads the
item's own rotation with each step. "late" = how far it still came between the first overlap of the
two drawn outlines seen from above (the item's square, the kart's rectangle 1.28 x 1.10 x its size) and
the hit; negative: the hit came before the touch. About 70 s.
"""
import math
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P = B.P
HALF = {5: 0.35, 6: 1.38}                  # the models box.dff and x_field.dff (x 3)
KART_L, KART_W = 0.64, 0.55                # moorhuhn.dff: half its length, half its width with the wheels


def axis(q):
    """The item's x axis on the ground from its quaternion x y z w."""
    x, y, z, w = q
    v = (1 - 2 * (y * y + z * z), 2 * (x * z - w * y))
    n = math.hypot(*v) or 1
    return v[0] / n, v[1] / n


def corners(c, u, a, b):
    r = (-u[1], u[0])
    return [(c[0] + s * a * u[0] + t * b * r[0], c[1] + s * a * u[1] + t * b * r[1]) for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def overlap(p, q, axes):
    for u in axes:
        for a in (u, (-u[1], u[0])):
            x = [v[0] * a[0] + v[1] * a[1] for v in p]
            y = [v[0] * a[0] + v[1] * a[1] for v in q]
            if max(x) < min(y) or max(y) < min(x):
                return False
    return True


def main():
    build, size, special, kart = sys.argv[1], *map(int, sys.argv[2:5])
    fps = int(sys.argv[5]) if len(sys.argv) > 5 else 60
    g = B.Sim(build, fps)
    s = kart / 100
    try:
        cells = {("size", k): size for k in (5, 6)}
        cells.update({("hit", k): 25 for k in (5, 6)})
        g.race(B.settings(track=3, karts=2, sizes=kart, cells=cells))
        me, other = g.cs[0], g.cs[1]
        for kind in (5, 6):
            h = HALF[kind] * size / 100 * (3 if special else 1)
            late = []
            for deg, past in ((0, 0), (45, 0), (90, 0), (0, 0.95), (60, 0.95)):
                g.ghosts([me])                            # (the flag also stops the states of a hit: off again soon)
                e = g.fire(other, kind, special, 1)
                if not e:
                    continue
                g.place(e, (0, 500, 0))
                g.write(me + 0x2AC, b"\0")
                g.wait(0.2)
                g.calm(me)
                while g.anim(me) == 20:
                    time.sleep(0.05)
                g.wait(0.5)
                g.log_items.take()
                c = g.vec(me + 0x10)
                fwd, _ = g.axes(me)
                a = math.radians(deg) + math.atan2(fwd[1], fwd[0])
                u, r = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
                d = h * 1.42 + 1.2 * s + 0.6
                step = max(0.03, d / 220)
                touch = hit = None
                while d > 0 and hit is None:
                    at = (c[0] + u[0] * d + r[0] * h * past, c[1], c[2] + u[1] * d + r[1] * h * past)
                    g.place(e, at)
                    time.sleep(1.6 / fps)
                    q = g.read(e + 0x1C, 16)
                    for ev in g.log_items.take():
                        if ev["what"] == "hit" and ev["car"] == me:
                            hit = d
                    x = axis(struct.unpack("<4f", q))
                    if touch is None and overlap(corners((at[0], at[2]), x, h, h), corners((c[0], c[2]), fwd, KART_L * s, KART_W * s), (x, fwd)):
                        touch = d
                    d -= step
                k = hit or 0
                while touch is None and k > 0:             # hit first: where would it have touched?
                    k -= 0.02
                    at = (c[0] + u[0] * k + r[0] * h * past, c[2] + u[1] * k + r[1] * h * past)
                    if overlap(corners(at, x, h, h), corners((c[0], c[2]), fwd, KART_L * s, KART_W * s), (x, fwd)):
                        touch = k
                late.append((deg, past, None if touch is None else round(touch, 2), None if hit is None else round(hit, 2)))
                if hit is None:
                    g.place(e, (0, 500, 0))
                g.calm(me)
            diff = [t - x for _, _, t, x in late if t is not None and x is not None]
            print("%-8s size %d%s kart %d fps %d: late %s; no hit: %d of %d; (degrees, past, touch, hit) %s" % (
                B.NAMES[kind], size, " special" if special else "", kart, fps,
                "%+.2f .. %+.2f" % (min(diff), max(diff)) if diff else "-", sum(x[3] is None for x in late), len(late), late), flush=True)
    finally:
        g.kill()
        B.T.restore()


if __name__ == "__main__":
    main()
