"""An X-Feld that hits a kart during another hit: how long that hit lasts then. Sandbox only; no keyboard, focus or mouse.
Belongs in sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_brake.py <build dir> <out dir> <Treffer percent>[,...]     (E2E_PLANNERS)
Kart 0 stands on the grid of a race of 3 karts; kart 1 puts down a Fakebox or a Wurfloch, which is moved onto kart 0; 0.6 s
later (or 0.6 s before: "first") an X-Feld is moved onto it too. Prints the seconds from the hit to the reset (animation 20)
against model.hit_seconds; at 100 % the game's own shorter time is right."""
import os
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402
from mhk2patch import model as M  # noqa: E402

P = B.P
build, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
g = B.Sim(build, 60, name="cb_test.exe")
bad = 0


def drop(g, car, kind, at):
    """The car puts the item down, it goes to the place at once; the new element"""
    for _ in range(6):
        e = g.fire(car, kind)
        if e:
            try:
                g.place(e, at)
                return e
            except KeyError:                                     # used up before that
                time.sleep(0.3)
    raise RuntimeError("no element of kind %d" % kind)


try:
    for pct in [int(x) for x in sys.argv[3].split(",")]:
        for kind, anim, name in ((5, 24, "Fakebox"), (4, 15, "Wurfloch")):
            for order in ("none", "during", "first"):
                cs = g.race(B.settings(track=3, cls=5, mode=1, karts=3, tuning=[155, 200, 100, 100, 100, 100, 100, 100], hit=pct, respawn=30))
                char = g.i32(cs[0] + 0x330)
                g.wait(3)                                        # the other karts are away
                up, got = g.vec(cs[0] + 0x10), []
                for car, what in ((cs[1], kind), (cs[2], 6))[:1 if order == "none" else 2]:
                    got.append(drop(g, car, what, (up[0], up[1] + 60, up[2])))               # out of every kart's way until it is needed
                a, x = (got + [None])[:2]
                time.sleep(1.5)
                if order == "first":
                    g.place(x, g.vec(cs[0] + 0x10))
                    t = time.time()
                    while not g.read(cs[0] + P.CAR_XFIELD, 1)[0] and time.time() - t < 2:
                        time.sleep(0.005)
                    time.sleep(0.6)
                g.place(a, g.vec(cs[0] + 0x10))
                t = time.time()
                while g.anim(cs[0]) != anim and time.time() - t < 2:
                    time.sleep(0.002)
                t0, brake = g.race_time(), False
                if g.anim(cs[0]) != anim:
                    print("     %s %s %d %%: not hit" % (name, order, pct), flush=True)
                    g.end()
                    continue
                put = False
                while g.anim(cs[0]) == anim and g.race_time() - t0 < 25:
                    if order == "during" and not put and g.race_time() - t0 > 0.6:
                        g.place(x, g.vec(cs[0] + 0x10))
                        put = True
                    brake |= bool(g.read(cs[0] + P.CAR_XFIELD, 1)[0])
                    time.sleep(0.002)
                s, want = g.race_time() - t0, M.hit_seconds(kind, pct / 100, char)
                ok = pct == 100 or abs(s - want) < 0.15
                bad += not ok
                print("%s %s, X-Feld %s, Treffer %d %%, char %d: %.2f s, wanted %.2f, brake seen %s, then animation %d" % (
                    "ok  " if ok else "FAIL", name, order, pct, char, s, want, brake, g.anim(cs[0])), flush=True)
                g.end()
finally:
    g.kill()
    B.T.restore()
print("RESULT", "FAIL %d" % bad if bad else "ok")
sys.exit(1 if bad else 0)
