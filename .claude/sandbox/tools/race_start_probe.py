"""What player 1's kart does at the start of a race: race clock, car+2D0h (phase), car+29Ch
(animation), RT_N_CRASH and RT_TOP of the stats, from the load until --until seconds (sandbox).

usage: race_start_probe.py <exe in a game folder> [--cls 4] [--track 3] [--mode 0] [--until 2]
"""
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F   # noqa: E402
import ghostlib as G         # noqa: E402
import ghosttest as T        # noqa: E402

P, i32, f32 = F.P, F.i32, F.f32


def main():
    a = sys.argv[1:]

    def opt(name, default):
        return type(default)(a[a.index(name) + 1]) if name in a else default
    exe = a[0]
    cls, track, mode, until = opt("--cls", 4), opt("--track", 3), opt("--mode", 0), opt("--until", 2.0)
    T.restore()
    g = G.Game(exe)
    try:
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
        g.r.gp_i32(0x1C, mode)
        g.r.gp_i32(0x10, cls)
        g.r.gp_i32(0x20, track)
        n0 = g.init_count()
        g.r.call(G.R.START_RACE, ecx=g.menu)
        throttle = False
        last, t0 = None, time.time()
        while time.time() - t0 < 90:
            cm = g.u32(0x5E8520)
            b = g.u32(cm + 0x10) if cm else 0
            car = g.u32(b) if b and g.u32(cm + 0x14) > b else 0
            if not car:
                time.sleep(0.001)
                continue
            t = f32(g, cm + 0x20)
            row = (i32(g, car + P.CAR_STATE), i32(g, car + P.CAR_ANIM), i32(g, P.RT_N_CRASH),
                   round(f32(g, P.RT_TOP) * 3.6, 1), round(f32(g, P.DBG_CRASH_T), 3))
            if row != last:
                print("t %.3f  phase %d  anim %d  crashes %d  top %.1f km/h  crash_t %.3f" % ((t,) + row), flush=True)
                last = row
            if t > 0 and not throttle:
                g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
                throttle = True
            if t >= until:
                break
            time.sleep(0.001)
    finally:
        g.kill()
        time.sleep(1.0)
        T.restore()


if __name__ == "__main__":
    main()
