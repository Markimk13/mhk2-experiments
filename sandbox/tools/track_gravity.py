"""The row "Schwerkraft" of the tab "Strecke" in races of every mode (1.14, #20): the physics world's gravity at the race start, against
model.world_gravity, and whether the karts drive sanely with it. No keyboard, focus or mouse.

usage: track_gravity.py <build dir> <out dir> [case ...]     without a case: all, side by side, each in a game of its own (about a minute)
"""
import math
import os
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

# name: mode, class, "Schwerkraft" of "Strecke", of the tuning class, step of the walkthrough, marker?
CASES = {
    "champ50_25": (1, 0, 25, 100, 99, True), "champ150_std": (1, 2, 0, 250, 99, True), "champ250_50": (1, 4, 50, 100, 99, True),
    "champ250_300": (1, 4, 300, 100, 99, True), "tune_std": (1, 5, 0, 250, 99, True), "tune_50": (1, 5, 50, 250, 99, True),
    "two_50": (3, 3, 50, 100, 99, True), "trial250": (0, 4, 50, 100, 99, True), "trial_tune": (0, 5, 50, 250, 99, True),
    "duel": (2, 4, 50, 100, 99, True), "unmarked": (1, 4, 50, 100, 99, False), "locked": (1, 2, 50, 100, 1, True), "challenge": (4, 5, 50, 250, 99, True)}
DRIVE = 12.0


def one(name, out):
    import challenge_flow as F
    import classtest as C
    import kart_size_test as K
    from mhk2patch import model
    P, G = C.P, C.G
    mode, cls, track, tune, step, marked = CASES[name]
    C.restore()
    g = G.Game(C.NEW_EXE)
    bad = 0
    try:
        C.set_i32(g, C.UNLOCKED, 5)
        C.set_i32(g, 0x1C, 1)
        C.set_i32(g, 0x10, 5)
        g.page(C.PAGE_CHAMP)                                        # the markers and defaults
        time.sleep(0.6)
        C.set_i32(g, P.row_offset(P.ROW_GRAVITY), tune)
        C.set_i32(g, P.TRACK_GRAV_VALUE, track)
        C.set_i32(g, P.TRACK_GRAV_MARK, P.TRACK_GRAV_MAGIC if marked else 0)
        step = P.TOUR_STEPS if step == 99 else step
        g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", step, P.TOUR_DONE_ALL if step == P.TOUR_STEPS else 0))
        if mode == 4:
            g.page(P.PAGE_MODE)
            time.sleep(0.5)
            F.press(g, P.MODE_ITEM_CH)
            F.draw(g, P.CH_ITEM_RANDOM)
            n = g.init_count()
            F.press(g, F.on_page(g, P.CH_ITEM_NEXT), wait=0.2)
            t0 = time.time()
            while g.init_count() == n and time.time() - t0 < 60:
                time.sleep(0.3)
            want = C.gp_i32(g, P.row_offset(P.ROW_GRAVITY))          # the set of the draw, which stands in the tuning class's values
            print("  the draw's own gravity: %d %%" % want)
        else:
            for k in range(4):
                C.set_i32(g, 0x28 + 4 * k, 3)
            C.set_i32(g, 0x48, 0)
            g.start_time_trial(cls, 3, mode=mode)
            # without the marker the race start gives the save its default, "Standard"
            want = model.world_gravity(mode, cls, track, tune, step >= P.TOUR_CHARS, marked)
        got = C.world_gravity(g) / -19.62 * 100
        ok = abs(got - want) < 0.01
        bad += not ok
        print("%s %s: %.2f %%, expected %d %%" % ("ok  " if ok else "FAIL", name, got, want))
        if mode in (1, 3):
            cars, last, top, far = K.cars(g), {}, 0.0, {}
            t0 = t = g.race_time()
            while t - t0 < DRIVE:
                time.sleep(0.05)
                now = g.race_time()
                for c in cars[2 if mode == 3 else 1:]:            # (player 2 stands still)
                    p = struct.unpack("<3f", g.read(c + 0x10, 12))
                    if c in last and now > t:
                        d = math.dist(p, last[c])
                        if d < 15:                                 # (else a reset)
                            top, far[c] = max(top, d / (now - t)), far.get(c, 0) + d
                    last[c] = p
                t = now
            fine = all(map(math.isfinite, far.values())) and far and min(far.values()) > 30
            bad += not fine
            print("%s %s: computer karts drove %s units in %.0f s" % ("ok  " if fine else "FAIL", name, sorted(round(x) for x in far.values()), DRIVE))
        g.shot(os.path.join(out, name + ".png"))
    finally:
        g.kill()
        C.restore()
    return bad


def main():
    build, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    if len(names) == 1:
        sys.exit(one(names[0], out))
    run = lambda n: subprocess.run([sys.executable, os.path.abspath(__file__), build, out, n], capture_output=True, text=True, errors="replace")
    with ThreadPoolExecutor(int(os.environ.get("MHK2_LANES", "6"))) as pool:
        rows = list(zip(names or CASES, pool.map(run, names or CASES)))
    for name, r in rows:
        print("\n".join(x for x in r.stdout.splitlines() if x.startswith(("ok", "FAIL", "  the draw"))) or "FAIL %s\n%s%s" % (name, r.stdout[-600:], r.stderr[-900:]))
    print("%d of %d cases failed" % (sum(r.returncode != 0 for _, r in rows), len(rows)))


if __name__ == "__main__":
    main()
