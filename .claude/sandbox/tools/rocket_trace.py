"""Frame-by-frame trace of the player's Lenkrakete in a time trial alone (issue #42).

usage: rocket_trace.py <build dir> <class> [preset name] [fps cap]   (RT_SECS: seconds to trace, default 1.5)

Prints race clock, position (+10h, +14h, +18h), the step since the last sample, the speed of that
step, the aim point (+54h..+5Ch) and the distance to it, for 1.5 s after the shot. Made to see
why the rocket in "Maximale Energie" measured less than ITEM_K says.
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
import item_speed as I

P, f32 = S.P, S.f32


def main():
    build, cls = sys.argv[1], int(sys.argv[2])
    preset = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
    cap = sys.argv[4] if len(sys.argv) > 4 else "60"
    exe = os.path.join(T.GAME, "rt_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, cap],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        for _ in range(2 if preset else 1):        # the first tuning race writes the defaults (item_speed.py)
            if preset:
                g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", *I.PRESET[preset]))
            g.start_time_trial(cls, 2, mode=0)
            cm = g.u32(0x5E8520)
            while f32(g, cm + 0x20) < 0.05:
                time.sleep(0.02)
            car = g.u32(g.u32(cm + 0x10))
            e = I.fire_one(g, car, P.PU_MISSILE)
            print("ITEM_K %.3f" % f32(g, P.ITEM_K))
            if not e:
                print("no rocket")
                continue
            m, last, t0 = e[0], None, time.time()
            while time.time() - t0 < float(os.environ.get("RT_SECS", "1.5")):
                x, y, z = struct.unpack("<3f", g.read(m + 0x10, 12))
                ax, ay, az = struct.unpack("<3f", g.read(m + 0x54, 12))
                c = I.clock(g)
                if last and c > last[0]:
                    d = math.dist((x, y, z), last[1:])
                    print("%.3f  pos %8.1f %6.1f %8.1f  step %5.2f  v %6.1f  aim dist %6.1f  +78h %.0f"
                          % (c, x, y, z, d, d / (c - last[0]), math.dist((x, y, z), (ax, ay, az)), f32(g, m + 0x78)))
                if not last or c > last[0]:
                    last = (c, x, y, z)
                time.sleep(0.005)
            g.page(0)
            time.sleep(1.5)
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
