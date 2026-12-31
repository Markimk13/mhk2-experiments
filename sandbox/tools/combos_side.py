"""Side hits of karts of different "Größe" and "Stärke" (1.14, #41). Sandbox only; no keyboard, focus or mouse.
Belongs in sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_side.py <build dir> <out dir> [S:T-S:T,...] [--speed V] [--angle side|back|front]     (E2E_PLANNERS)
A race of 2 karts on Ägypten: player 1's kart (the first pair) flies at V (25) units/s into the standing computer kart (the
second) from the side (default), from behind or head-on. Prints the speeds each gains, the greatest speed and height within 1.5 s and the
distance after it; FAIL: a speed over 1.5 V + 10, higher than 6 units, values that are no numbers, or the karts stuck in each other."""
import math
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402
import topspeed as TS  # noqa: E402
from mhk2patch import model as M  # noqa: E402

P = B.P


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


V, ANGLE = opt("--speed", 25.0), opt("--angle", "side")
build, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
SETS = sys.argv[3] if len(sys.argv) > 3 else (
    "100:0-100:0,50:200-200:50,200:50-50:200,200:200-50:50,50:50-200:200,50:200-50:50,200:50-200:200,200:0-50:0,50:0-200:0,130:50-70:200")
norm = lambda v: math.sqrt(sum(x * x for x in v))
g, bad = B.Sim(build, 60, name="cs_test.exe"), 0


def find(car):
    body = g.u32(g.u32(g.u32(car + 0x44) + 0x10) + 4)
    for _ in range(60):
        pos, v = TS.find_pos(g.h, body, g.vec(car + 0x10)), g.vec(car + P.CAR_VELOCITY)
        vel = TS.find_vel(g.h, pos, v) if norm(v) > 0.5 else None
        if vel:
            return pos, vel
        g.write(B.INJECT, struct.pack("<3f", 0, 0, 1.0))
        time.sleep(0.05)
    raise RuntimeError("no velocity found")


try:
    for pair in SETS.split(","):
        (sa, ta), (sb, tb) = [[int(x) for x in p.split(":")] for p in pair.split("-")]
        s = B.settings(track=3, cls=5, mode=1, karts=2, tuning=[155, 200, 100, 100, 100, 100, 100, 100], respawn=30,
                       sizes=[M.char_size_pack(sb, tb)] * 7 + [M.char_size_pack(sa, ta)])
        s["smart"] = 0
        a, b = g.race(s)[:2]
        while g.race_time() < 0.6:
            time.sleep(0.005)
        at = [find(a), find(b)]
        g.write(B.INJECT, bytes(12))
        z = g.vec(b + 0x10)[2]
        reach = 1.6 * (sa + sb) / 100 + 1.5
        off, vel = {"side": ((0, reach), (0, -V)), "back": ((reach, 0), (-V, 0)), "front": ((-reach, 0), (V, 0))}[ANGLE]
        want = ((b, 66.0, z), (a, 66.0 + off[0], z + off[1]))

        def put(speed):
            for (pos, ve), (c, x, zz), v in ((at[1], want[0], (0, 0)), (at[0], want[1], speed)):
                y = g.vec(c + 0x10)[1] + 0.05
                g.write(ve, struct.pack("<3f", v[0], 0, v[1]))
                g.write(pos, struct.pack("<3f", x, y, zz))
        for _ in range(25):                                 # until both stay there (a place found in memory can be a copy)
            put((0, 0))
            time.sleep(0.15)
            if all(math.hypot(g.vec(c + 0x10)[0] - x, g.vec(c + 0x10)[2] - zz) < 2.5 for c, x, zz in want):
                break
            at = [find(a), find(b)]
            g.write(B.INJECT, bytes(12))
        else:
            bad += 1
            print("FAIL ['not placed']: %s" % pair, flush=True)
            g.end()
            continue
        put(vel)
        time.sleep(0.02)
        t0, top, high, fails, y0 = g.race_time(), [0, 0], 0, [], (g.vec(a + 0x10)[1], g.vec(b + 0x10)[1])
        gain, nearest = [0, 0], 99
        while g.race_time() - t0 < 1.5:
            pa, pb, va, vb = g.vec(a + 0x10), g.vec(b + 0x10), g.vec(a + P.CAR_VELOCITY), g.vec(b + P.CAR_VELOCITY)
            if not all(math.isfinite(x) for x in pa + pb + va + vb):
                fails.append("no numbers")
                break
            nearest = min(nearest, math.dist(pa, pb))
            if g.race_time() - t0 < 0.6:
                gain[1] = max(gain[1], norm(vb))
            top = [max(top[0], norm(va)), max(top[1], norm(vb))]
            high = max(high, pa[1] - y0[0], pb[1] - y0[1])
            time.sleep(0.004)
        end = math.dist(g.vec(a + 0x10), g.vec(b + 0x10))
        g.shot(os.path.join(out, "side_%s.png" % pair.replace(":", "_")))
        if max(top[0], gain[1]) > 1.5 * V + 10:          # (after 0.6 s the other kart drives on by itself)
            fails.append("speed")
        if high > 6:
            fails.append("height")
        if end < 0.45 * (sa + sb) / 100:
            fails.append("in each other")
        if nearest > reach + 0.5 or gain[1] <= 2:
            fails.append("no hit")
        bad += bool(fails)
        print("%s %s, %s at %.0f: hit %s, the other kart up to %.1f, top speeds %.1f / %.1f, height %.1f, apart %.1f (nearest %.1f)" % (
            "FAIL %s:" % fails if fails else "ok  ", pair, ANGLE, V, gain[1] > 2, gain[1], *top, high, end, nearest), flush=True)
        g.end()
finally:
    g.kill()
    B.T.restore()
print("RESULT", "FAIL %d" % bad if bad else "ok")
sys.exit(1 if bad else 0)
