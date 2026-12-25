"""An item where a kart is set back: does it stay, and when does it hit the kart?

usage: item_backon.py <build dir> [size in %] [special 0|1] [kart size in %] [fps] [--drive]     (E2E_PLANNERS as the patcher prints it)

For X-Feld, Wurfloch, Fakebox and Glibberkugel: a small Fakebox hits player 1, and as soon as the game sets the
kart back (animation 20, no item hits it), the item is put onto it. Prints per item whether it is
still there after the landing ("kept"; "used up": gone without a hit), whether it hit the kart
while the kart stayed on it, and whether it hits it again once the kart was away. About 60 s.
--drive: after the landing the computer drives player 1: how long until it has left the item, and what hit it.
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P = B.P
ONLY = int(os.environ.get("ITEM_KIND", 0))                 # only this kind


def back(g, other, me):
    """Player 1 is hit and set back: returns at the first moment of animation 20."""
    e = g.fire(other, 5, 0, 1)
    t0 = time.time()
    while g.anim(me) != 24 and time.time() - t0 < 3:
        g.place(e, g.vec(me + 0x10))
        time.sleep(0.005)
    while g.anim(me) != 20 and time.time() - t0 < 12:
        time.sleep(0.002)
    return g.anim(me) == 20


def main():
    drive = "--drive" in sys.argv
    if drive:
        sys.argv.remove("--drive")
    build = sys.argv[1]
    size, special, kart, fps = (list(map(int, sys.argv[2:])) + [100, 0, 100, 60][len(sys.argv) - 2:])[:4]
    g = B.Sim(build, fps)
    bad = 0
    try:
        cells = {("size", k): size for k in (1, 4, 6)}
        cells[("size", 5)] = size
        cells.update({("hit", k): 25 for k in (1, 4, 5, 6)})
        g.race(B.settings(track=3, karts=2, sizes=kart, cells=cells))
        me, other = g.cs[0], g.cs[1]
        for kind in ((ONLY,) if ONLY else (4, 6, 5) if drive else (6, 4, 5, 1)):
            g.ghosts([me])
            e = g.fire(other, kind, special, 1)
            g.write(me + 0x2AC, b"\0")
            if not e:
                print("no", B.NAMES[kind], flush=True)
                continue
            if kind != 1:
                g.place(e, (0, 500, 0))
                g.wait(1.5)
            g.calm(me)
            if not back(g, other, me):
                print(B.NAMES[kind], ": the kart was not set back")
                continue
            c = g.vec(me + 0x10)
            here = (c[0], c[1] - (1.3 if kind != 1 else 0.3), c[2])
            g.log_items.take()
            g.place(e, here)
            t0, ev, landed = g.race_time(), [], None
            if drive:
                half = {4: 0.95 * 2.5, 5: 0.35, 6: 1.38}[kind] * size / 100 * (3 if special else 1)
                while g.anim(me) == 20:
                    time.sleep(0.002)
                B.E.take_over(g, 0)
                out = None
                while g.race_time() < t0 + 12 and out is None:
                    p = g.vec(me + 0x10)
                    ev += [(round(x["t"] - t0, 2), B.NAMES[x["kind"]]) for x in g.log_items.take() if x["what"] == "hit" and x["car"] == me]
                    if math.hypot(p[0] - here[0], p[2] - here[2]) > half * (1 if kind == 4 else 1.42) + 1.5 or ev:
                        out = round(g.race_time() - t0, 2)
                    time.sleep(0.005)
                bad += bool(ev) or out is None
                print("%-12s size %d%s kart %d: out of it (%.1f) after %s s, hits on the way %s, the item is %s" % (
                    B.NAMES[kind], size, " special" if special else "", kart, half, out, ev, "there" if e in [x for x, _ in g.elements()] else "GONE"), flush=True)
                g.gas()
                break                                       # (one item per race: the computer drives on)
            while g.race_time() < t0 + 2.0:
                for x in g.log_items.take():
                    if x["what"] == "hit" and x["car"] == me and x["elem"] == e:
                        ev.append((round(x["t"] - t0, 2), g.anim(me)))
                if kind == 1 and not ev and landed is None:
                    g.place(e, here)                        # (it flies on otherwise)
                if landed is None and g.anim(me) != 20:
                    landed = round(g.race_time() - t0, 2)
                time.sleep(0.002)
            state = g.hit_state(me) or any(a in (15, 24) for _, a in ev)
            there = e in [x for x, _ in g.elements()] and g.read(e + 0x44, 1) == b"\1"
            hit = bool(ev) and ev[0][0] >= (landed or 9)
            again = None
            if there and kind != 1:
                g.place(e, (here[0], here[1] + 300, here[2]))
                g.wait(0.4)
                g.place(e, here)
                g.wait(0.2)
                again = any(x["what"] == "hit" and x["car"] == me for x in g.log_items.take())
            verdict = "kept" if there else "hit after the landing" if hit else "USED UP without a hit"
            bad += verdict[0] == "U"
            print("%-12s size %d%s kart %d fps %d: %s; landed at %s s, hits %s, away and back: %s" % (
                B.NAMES[kind], size, " special" if special else "", kart, fps, verdict, landed, ev,
                {None: "-", True: "hits", False: "NO HIT"}[again]), flush=True)
            if e in [x for x, _ in g.elements()]:
                g.place(e, (0, 500, 0))
            g.calm(me)
        print("%s: %d" % ("hit on the way out or stuck" if drive else "used up without a hit", bad))
    finally:
        g.kill()
        B.T.restore()


if __name__ == "__main__":
    main()
