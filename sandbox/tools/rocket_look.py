"""The drawn Lenkrakete at every "Reichweite": pictures in front of player 1's kart, beside it and flying, its model's scale and height.
usage: rocket_look.py <build dir> <out dir> [reach % ...]      (E2E_PLANNERS)
Its speed set to 0, the rocket stands where the test puts it. The model must have the scale 0.5 x reach (the game's 0.5) and stand (reach - 1)
x ROCKET_RADIUS above its element, for a smaller one at the element. Then one with "Tempo" 100 % in flight."""
import os
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402

P = B.P
build, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
g, bad = B.Sim(build, name="rl_test.exe"), 0
try:
    for reach in [int(x) for x in sys.argv[3:]] or [50, 100, 300]:
        g.race(B.settings(track=3, karts=2, cells={("reach", 0): reach}))
        me = g.cs[0]
        g.wait(3)
        g.calm(me)
        c, (f, r) = g.vec(me + 0x10), g.axes(me)
        for name, ahead, side in (("front", 4 + 2 * reach / 100, 0), ("beside", 1, 2.0 + 0.7 * reach / 100)):
            e = g.fire(me, P.PU_MISSILE)
            g.write(e + 0x78, B.struct.pack("<f", 0))
            for _ in range(40):                             # (it stands, but its life goes on)
                g.write(e + 0x10, B.struct.pack("<3f", c[0] + f[0] * ahead + r[0] * side, c[1] + 0.5, c[2] + f[1] * ahead + r[1] * side))
                time.sleep(0.01)
            m = g.u32(e + 0x48)
            scale, lift = g.f(m + P.MODEL_SCALE), g.f(m + 0x14) - g.f(e + 0x14)
            g.shot(os.path.join(out, "rocket_%d_%s.png" % (reach, name)))
            want = max(reach / 100 - 1, 0) * P.ROCKET_RADIUS
            ok = abs(lift - want) < 0.02
            bad += not ok
            print("Reichweite %d %%, %s: model scale %.2f, drawn %.2f above its element (want %.2f): %s" % (reach, name, scale, lift, want, "ok" if ok else "WRONG"), flush=True)
            g.write(e + 0x84, B.struct.pack("<f", 0.01))
            g.wait(0.3)
        g.end()
        g.race(B.settings(track=3, karts=2, cells={("reach", 0): reach}))
        g.wait(3)
        g.calm(g.cs[0])
        e = g.fire(g.cs[0], P.PU_MISSILE)
        time.sleep(0.12)
        g.shot(os.path.join(out, "rocket_%d_flying.png" % reach))
        g.end()
finally:
    g.kill()
    B.T.restore()
print("RESULT", "ok" if not bad else "FAIL")
sys.exit(1 if bad else 0)
