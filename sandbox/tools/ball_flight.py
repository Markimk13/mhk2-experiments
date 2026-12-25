"""How far the player's Glibberkugel flies, in a sandbox time trial (no keyboard, focus or mouse).

usage: ball_flight.py <build dir> [fps cap] [track] [runs]

Makes a test build of <build dir>\\MHK2-XXL.exe (prep_class5.py; no cap: the game's 200 FPS),
starts a time trial (150 cc), fires a Glibberkugel forward from the standing kart on the grid
and follows the ball's position (object+10h, +18h) for 6 s: the farthest distance from where it
was fired (the patch's PU_TAB entry). Made for 1.12 (Scharfschütze). Result: the ball keeps
about 78 m/s at 60 and 200 FPS until it hits a wall; the 0.95 per frame of its update does not
slow it.
"""
import math
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ghostlib as G
import ghosttest as T
import stats_test as S

P, f32 = S.P, S.f32


def one(g, track):
    g.start_time_trial(track, 3)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 0.05:
        time.sleep(0.02)
    car = g.u32(g.u32(cm + 0x10))
    S.fire(g, car, P.PU_BALL)
    e = [e for e in S.entries(g) if e[0] and e[1] == P.PU_BALL]
    if not e:
        return None
    obj, _, _, x0, z0, _ = e[0]
    far, t0 = 0.0, time.time()
    while time.time() - t0 < 6.0:
        x, z = struct.unpack("<f4xf", g.read(obj + 0x10, 12))
        if x == 0.0 and z == 0.0:          # freed
            break
        far = max(far, math.hypot(x - x0, z - z0))
        time.sleep(0.05)
    g.page(0)
    time.sleep(1.0)
    return far


def main():
    build = sys.argv[1]
    cap = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "0" else None
    track = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    runs = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    exe = os.path.join(T.GAME, "bf_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe]
                   + ([cap] if cap else []), check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        for _ in range(runs):
            d = one(g, track)
            print("%s, %s FPS, track %d: %s" % (build, cap or "200", track, "no ball" if d is None else "%.1f m" % d))
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
