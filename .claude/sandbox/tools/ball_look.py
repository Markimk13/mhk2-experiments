"""The drawn Glibberkugel on the road at every *Größe* (2026-12-20, the user: "grüne kugel in der strecke
(insel z.b. wenn kugel zu gross, steckt sie halb in der strecke drin)").

usage: ball_look.py <build dir> <out folder> [track] [Größe % ...]     (E2E_PLANNERS as the patcher prints it)

Per size: a race (track 2 = Insel by default, 2 karts, *Größe* of the ball for every kart), the other kart
drives off, player 1 stands and fires a ball forward; pictures at 0.15 s and 0.3 s, and the ball's body
height and its model's height and x scale while it rolls: the model should sit (scale - 1) x 0.5 above the
body (ball_y), 0 before; below 100 % 0, the sphere's radius shrinks instead (since 2026-12-21).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P = B.P


def main():
    build, out = sys.argv[1], sys.argv[2]
    track = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    sizes = [int(x) for x in sys.argv[4:]] or [50, 100, 200, 400]
    os.makedirs(out, exist_ok=True)
    g = B.Sim(build)
    bad = 0
    try:
        for size in sizes:
            g.race(B.settings(track=track, karts=2, cells={("size", 1): size}))
            me = g.cs[0]
            g.ghosts([g.cs[1]])
            g.wait(4.0)
            g.calm(me)
            e = g.fire(me, P.PU_BALL)
            if not e:
                print("Größe %d %%: no ball" % size)
                bad += 1
                continue
            m = g.u32(e + 0x4C)
            t0, lifts, k = time.time(), [], 0
            for t in (0.15, 0.3):
                while time.time() - t0 < t:
                    lifts.append(g.f(m + 0x14) - g.f(e + 0x14))
                    time.sleep(0.003)
                g.shot(os.path.join(out, "ball_%s_%d_%d.png" % (B.TRACKS[track], size, k)))
                k += 1
            scale = g.f(m + P.MODEL_SCALE)
            want = max(scale - 1, 0) * P.BALL_RADIUS        # below 1 the sphere shrinks instead (ball_y)
            lift = sorted(lifts)[len(lifts) // 2]
            ok = abs(lift - want) < 0.02
            bad += not ok
            print("Größe %3d %%: model scale %.2f, drawn %.3f above the body (want %.3f): %s"
                  % (size, scale, lift, want, "ok" if ok else "WRONG"), flush=True)
    finally:
        g.kill()
        B.T.restore()
    print("bad", bad)


if __name__ == "__main__":
    main()
