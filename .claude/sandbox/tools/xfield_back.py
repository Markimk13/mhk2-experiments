"""A kart set back while an X-Feld's brake runs (2026-12-20, the user: "komischer start mit doppel reset").

usage: xfield_back.py <build dir> [Treffer % ...]     (E2E_PLANNERS as the patcher prints it)

Per value: an X-Feld hits player 1 at 30 units/s, 1.0 s later the script posts "reset car" (as the game's
respawn helper and the reset key do). Before back_end the brake ran on: the kart fell at most 2.3 units/s,
could not land (the chooser skips a kart in animation 20 while car+268h runs) and the brake's end set it
back a second time. Prints the set-backs (entries into animation 20 after the hit), car+268h right
after the first, and how long the kart stays in animation 20 (it cannot drive in it).
About 25 s per value. SHOT=<folder>: a picture 1 s after the set-back.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
from crash_reset_test import MSG_MGR, MSG_ID, MSG_POST, RESET_CAR
P = B.P
SHOT = os.environ.get("SHOT")                       # a folder: a picture 1 s after the set-back


def reset_car(g, car):
    mgr = g.r.call(MSG_MGR)
    mid = g.r.call(MSG_ID, ecx=mgr, args=(RESET_CAR,))
    g.r.call(MSG_POST, ecx=mgr, args=(car + 0x2C, mid, 0))


def main():
    build = sys.argv[1]
    hits = [int(x) for x in sys.argv[2:]] or [400, 100]
    g = B.Sim(build)
    bad = 0
    try:
        for pct in hits:
            g.race(B.settings(track=3, karts=2, cells={("hit", 6): pct}))
            me, other = g.cs[0], g.cs[1]
            g.wait(1.0)
            g.calm(me)
            e = g.fire(other, 6, 0, 1)
            c = g.vec(me + 0x10)
            g.place(e, c)
            t0 = time.time()
            while g.f(me + P.CAR_HIT_T) <= 0 and time.time() - t0 < 3:
                g.place(e, g.vec(me + 0x10))
                time.sleep(0.005)
            hit = g.race_time()
            g.wait(1.0)
            brake = g.f(me + P.CAR_HIT_T)
            reset_car(g, me)
            backs, first, after, free, y0, shot = 0, None, None, None, None, False
            t1 = time.time()
            while time.time() - t1 < 4.0 + pct / 100 * 2:
                a = g.anim(me)
                y = g.vec(me + 0x10)[1]
                if a == 20 and (first is None or (y0 is not None and y > y0 + 0.8)):
                    backs += 1                              # a set-back lifts the kart 1.64 units
                    if first is None:
                        first = g.race_time()
                        time.sleep(0.03)
                        after = g.f(me + P.CAR_HIT_T)
                if SHOT and first is not None and not shot and g.race_time() > first + 1.0:
                    shot = g.shot(os.path.join(SHOT, "xfield_back_%d.png" % pct)) or True
                if first is not None and free is None and a != 20:
                    free = g.race_time() - first
                y0 = y
                time.sleep(0.004)
            ok = backs == 1 and after is not None and after <= 0 and free is not None and free < 1.0
            bad += not ok
            print("Treffer %3d %%: brake left at the set-back %.2f s, set-backs %d, car+268h after it %.2f, "
                  "out of animation 20 after %s s: %s" % (pct, brake, backs, after if after is not None else -1,
                                                      "%.2f" % free if free is not None else "never", "ok" if ok else "WRONG"),
                  flush=True)
    finally:
        g.kill()
        B.T.restore()
    print("bad", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
