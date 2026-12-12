"""Does a Wurfloch thrown forward hit its own kart? (hole_box_test.py's driving setup)

usage: hole_selfhit.py <build dir> [km base hex]
Prints, for three forward throws while driving, the kart's speed and its animation (car+29Ch;
24 = hit by a power-up) for 1 s after the throw, and the PU_TAB entries of holes.
"""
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
import e2e_race as E

P = S.P


def main():
    build = sys.argv[1]
    os.environ["E2E_PLANNERS"] = sys.argv[2] if len(sys.argv) > 2 else "8D1000"
    exe = os.path.join(T.GAME, "hb_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        g.start_time_trial(2, 2, mode=0)
        car = g.car()
        E.take_over(g, 0)
        for k in range(3):
            time.sleep(6.0)
            g.write(car + 0x31D, b"\x00")
            S.fire(g, car, P.PU_HOLE)
            t0, seen = time.time(), []
            while time.time() - t0 < 1.0:
                anim = struct.unpack("<i", g.read(car + 0x29C, 4))[0]
                vx, vy, vz = struct.unpack("<3f", g.read(car + P.CAR_VELOCITY, 12))
                holes = [e for e in S.entries(g) if e[0] and e[1] == P.PU_HOLE]
                seen.append("%.2f:v%.0f a%d h%d" % (time.time() - t0, (vx * vx + vz * vz) ** 0.5, anim, len(holes)))
                time.sleep(0.05)
            print("throw %d: %s" % (k, " ".join(seen)), flush=True)
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
