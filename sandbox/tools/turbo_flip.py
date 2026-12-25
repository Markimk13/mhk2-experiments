"""The Turbodose at a high *Schub* from a slow kart (2026-12-20, the user: "kann man bei 400% turbo schub bei
z.b. formel 1 was machen? weil man überschlägt sich sonst immer sofort (ausser ich glaub wenn man schon
schnell genug ist)").

usage: [ITEM=2] [SPEC=1] turbo_flip.py <build dir> [Schub % ...]     (E2E_PLANNERS as the patcher prints it; RUNS=2 per value,
START=<units/s> fires the Turbodose once the kart is that fast, 0 on the grid)

A race on track 3 (its start straight) in the tuning class with *Formel 1*, player 1 at full throttle straight
on: first without an item, then per *Schub* of the Turbodose RUNS times with a Turbodose fired on the grid and
kept alive (car+278h; it pushes from 15 units/s on). Prints the first flip (up axis y < 0) within 3 s, the share
of frames with the nose up (forward y > 0.26) in the first second, the largest forward y, the time for 50 units,
and the speed at 0.25 / 0.5 / 0.75 / 1 / 3 s (the straight ends after about 100 units).
"""
import math
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P = B.P
S = B.S
START = float(os.environ.get("START", "0"))        # units/s: fire the Turbodose once the kart is this fast
ITEM = int(os.environ.get("ITEM", "7"))            # 7: the Turbodose, 2: the Blaulicht
SPEC = int(os.environ.get("SPEC", "0"))            # 1: the item special
F1 = [360, 300, 200, 100, 400, 200, 350, 100]


def run(g, push, turbo):
    g.race(B.settings(track=3, cls=5, tuning=F1, karts=2, cells={("push", ITEM): push}), drive=True)
    me = g.cs[0]
    g.ghosts([g.cs[1]])
    g.gas(throttle=1.0)
    t0 = time.time()
    while turbo and g.speed(me) < START and time.time() - t0 < 5:
        time.sleep(0.001)
    v0 = g.speed(me)
    if turbo:
        S.fire(g, me, 7)                           # START 0: on the grid; it pushes from 15 units/s on
        g.write(me + 0x278, struct.pack("<f", 1e6))
    t1 = g.race_time()
    fr = g.u32(g.u32(me + 0x44) + 0x30)
    p0 = g.vec(me + 0x10)
    flip, up_n, n, fmax, marks, sp, dist = None, 0, 0, -1, [0.25, 0.5, 0.75, 1.0, 3.0], {}, None
    while marks:
        t = g.race_time() - t1
        fy, uy = g.f(fr + 0x14), g.f(fr + 0x24)
        if t <= 1.0:
            n += 1
            up_n += fy > 0.26
            fmax = max(fmax, fy)
        if flip is None and uy < 0:
            flip = t
        p = g.vec(me + 0x10)
        if dist is None and math.hypot(p[0] - p0[0], p[2] - p0[2]) >= 50:
            dist = t
        if t >= marks[0]:
            sp[marks.pop(0)] = g.speed(me)
        time.sleep(0.003)
    g.write(me + 0x278, struct.pack("<f", 0.001))
    g.gas()
    print("%-22s first flip %-7s nose up %3.0f %% of the first s, forward y up to %.2f, 50 units in %s, "
          "speed at 0.25 / 0.5 / 0.75 / 1 / 3 s %s"
          % ("Schub %d %% at %4.1f:" % (push, v0) if turbo else "no turbo:", "%.2f s" % flip if flip is not None else "none",
             100.0 * up_n / max(n, 1), fmax, "%.2f s" % dist if dist else "-", " / ".join("%.1f" % sp[k] for k in sorted(sp))),
          flush=True)
    g.end()
    return flip


def main():
    build = sys.argv[1]
    pushes = [int(x) for x in sys.argv[2:]] or [100, 200, 300, 400]
    runs = int(os.environ.get("RUNS", "2"))
    g = B.Sim(build)
    try:
        run(g, 100, False)
        for push in pushes:
            for _ in range(runs):
                run(g, push, True)
    finally:
        g.kill()
        B.T.restore()


if __name__ == "__main__":
    main()
