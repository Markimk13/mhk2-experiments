"""A kart drives slowly into a lying Glibberkugel of each *Größe* (2026-12-20, the user, video 7:33: "the small
glibberball is touched by me, but I'm not burnt").

usage: ball_touch.py <build dir> [Größe % ...]     (E2E_PLANNERS as the patcher prints it; RUNS=2 per size)

Per size: a race on Moorhuhn X, 2 karts (the other one cannot be hit), *Reichweite* of the ball 0 % so it stays near
the kart. Player 1 fires it, waits until its own grace is over and the ball lies still, then drives at it with a
quarter throttle, steered at it, for at most 6 s (the body still moves until 3 s after the throw). Prints the sphere's radius (its geometry +4Ch), the model's scale,
the ball's speed then, whether the kart was hit, the distance of the centres (on the ground) at the hit or the
nearest, and how far the ball moved while the kart was within 2 of it (pushed by the kart's body).
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P = B.P


def radius(g, e):
    try:
        return g.f(g.u32(g.u32(g.u32(g.u32(e + 0x50)) + 4)) + 0x4C) if g.u32(e + 0x50) else None
    except Exception:
        return None


def alive(g, e):
    return any(a == e for a, _ in g.elements())


def run(g, size):
    g.race(B.settings(track=0, karts=2, cells={("size", 1): size, ("reach", 1): 0}))
    me = g.cs[0]
    g.ghosts([g.cs[1]])
    g.wait(4.0)
    g.calm(me)
    e = g.fire(me, P.PU_BALL)
    if not e:
        return "no ball"
    r = radius(g, e)
    scale = g.f(g.u32(e + 0x4C) + P.MODEL_SCALE)
    g.wait(1.6)                                     # the owner's grace (1.5 s); its body stops at 3 s (move time 0 + 3)
    if not alive(g, e):
        return "radius %s, scale %.2f: gone before the kart drove (1.6 s)" % (
            "%.3f" % r if r is not None else "-", scale)
    r = radius(g, e)
    rest0 = g.vec(e + 0x10)
    g.wait(0.1)
    v0 = math.hypot(*(g.vec(e + 0x10)[i] - rest0[i] for i in (0, 2))) / 0.1
    near, push, hit, t0, last, passed = 99.0, 0.0, None, time.time(), None, None
    while time.time() - t0 < 6.0:
        if not alive(g, e):
            break
        p, b = g.vec(me + 0x10), g.vec(e + 0x10)
        d = (b[0] - p[0], b[2] - p[2])
        dist = math.hypot(*d)
        near = min(near, dist)
        if dist < 2.0:                              # moved while the kart is this near: pushed by it
            if last is not None:
                push += math.hypot(b[0] - last[0], b[2] - last[2])
            last = b
        else:
            last = None
        if g.hit_state(me):
            hit = dist
            break
        f, rt = g.axes(me)
        lat = (d[0] * rt[0] + d[1] * rt[1]) / max(dist, 0.1)
        ahead = d[0] * f[0] + d[1] * f[1]
        if ahead < 0 and dist < 3.0 and passed is None:   # went by it: how far to the side
            passed = d[0] * rt[0] + d[1] * rt[1]
        g.gas(steer=max(-1.0, min(1.0, 2.0 * lat)), throttle=0.25)
        time.sleep(0.004)
    g.gas()
    if hit is None and g.hit_state(me):
        hit = near
    out = "radius %.3f, scale %.2f, ball at %.1f u/s, %s, moved %.2f within 2 of the kart before" % (
        r if r is not None else -1, scale, v0,
        "hit at %.2f" % hit if hit is not None else "NO hit (nearest %.2f%s%s)" % (near, ", ball gone" if not alive(g, e) else "",
                                         ", passed it %.2f to the side" % passed if passed is not None else ""),
        push)
    g.end()
    return out


def main():
    build = sys.argv[1]
    sizes = [int(x) for x in sys.argv[2:]] or [0, 25, 50, 100, 200]
    runs = int(os.environ.get("RUNS", "2"))
    g = B.Sim(build)
    try:
        for size in sizes:
            for _ in range(runs):
                print("Größe %3d %%: %s" % (size, run(g, size)), flush=True)
    finally:
        g.kill()
        B.T.restore()


if __name__ == "__main__":
    main()
