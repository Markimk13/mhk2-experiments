"""Top speed spikes: a race with player 1 driven by the computer (e2e_race.take_over), the car's
speed over the ground (car+2B4h x, z, as the stats' st_frame reads it) sampled as often as the
process allows, with the car animation (car+29Ch: crashes, resets) and the race clock. Prints every
sample above --above km/h with the frames around it, and the highest speed reached.

usage: speed_spike.py <build dir> <mode:class:track> [--tune v1,..,v8] [--above 300] [--cap 60|0]
                      [--seconds 200] [--char N] [--jolt KMH:SECONDS]
Compares the counted speed of each frame (RT_VTOP) with model.counted_speed. --jolt: every 6 s, at more than 150 km/h, the
kart gets that much more speed for that time and then its old speed back; what the top speed took of it.
"""
import argparse
import math
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e2e_race as E
import ghostlib as G
import ghosttest as T
import harness as H
import patch_200cc as P
import topspeed as TS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("spec")
    ap.add_argument("--tune")
    ap.add_argument("--above", type=float, default=300.0)
    ap.add_argument("--cap", default="60")
    ap.add_argument("--seconds", type=float, default=200.0)
    ap.add_argument("--char", type=int)
    ap.add_argument("--jolt")
    a = ap.parse_args()
    a.tempo = a.improved = None
    exe = os.path.join(T.GAME, "spike_test.exe")
    cmd = [sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(a.build, "MHK2-XXL.exe"), exe]
    if a.cap != "0":
        cmd.append(a.cap)
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    T.restore()
    mode, cls, track = (int(x) for x in a.spec.split(":"))
    g = G.Game(exe)
    try:
        E.setup(g, a)
        g.start_time_trial(cls, track, mode=mode)
        E.take_over(g, 0)
        car = E.cars(g)[0]
        cm = g.u32(E.CARS)
        rows, frames, jolts, back, jolt_at = [], [], [], None, 5.0
        t0 = time.time()
        last_clock = -1.0
        while time.time() - t0 < a.seconds and H.alive():
            raw = g.read(car + 0x29C, 0x40)
            clock = E.f32(g, cm + 0x20)
            if clock == last_clock:
                continue
            last_clock = clock
            vx, vy, vz = struct.unpack_from("<3f", g.read(car + 0x2B4, 12))
            anim = struct.unpack_from("<i", raw, 0)[0]
            state = E.i32(g, car + 0x2D0)
            kmh = math.hypot(vx, vz) * 3.6
            pu = E.i32(g, car + 0x274)              # the power-up working now (-1 none)
            wait = time.time() + 0.01
            while E.f32(g, P.RT_LAST) != clock and time.time() < wait:      # st_frame runs a little after the clock moves
                pass
            last = E.f32(g, P.RT_LAST)
            fx, fz = struct.unpack("<f4xf", g.read(car + 0x2B4, 12))
            if frames is not None and (not frames or frames[-1][0] != last) and state == 2:
                vtop = E.f32(g, P.RT_VTOP)
                if E.f32(g, P.RT_LAST) == last:
                    frames.append((last, vtop, tuple(E.f32(g, q) for q in (P.RT_LOW0, P.RT_LOW1, P.RT_LOW_T)), math.hypot(fx, fz) * 3.6, bool(back)))
            if back and clock >= back[0]:
                g.write(back[1], struct.pack("<3f", *back[2]))
                back, jolt_at = None, clock + 6
            elif a.jolt and not back and clock > jolt_at and kmh > 150 and state == 2:
                add, secs = (float(q) for q in a.jolt.split(":"))
                body = E.i32(g, E.i32(g, E.i32(g, car + 0x44) + 0x10) + 4)
                try:
                    vel = TS.find_vel(g.h, TS.find_pos(g.h, body, struct.unpack("<3f", g.read(car + 0x10, 12))), (vx, vy, vz))
                except (SystemExit, OSError):
                    vel = None
                if vel:
                    before = max([f[3] for f in frames if not f[4]] or [0])
                    jolts.append((clock, kmh, before))
                    g.write(vel, struct.pack("<3f", vx * (1 + add / kmh), vy, vz * (1 + add / kmh)))
                    back = (clock + secs, vel, (vx, vy, vz))
            rows.append((clock, kmh, vy * 3.6, anim, state, pu))
            if state not in (2,) and clock > 5 and E.i32(g, car + 0x264) >= 3:
                break
        rt_top = E.f32(g, P.RT_TOP) * 3.6
        good = bad = 0
        for q, w in zip(frames, frames[1:]):                     # one frame of the model from the state of the frame before
            step, (low0, low1, run), v = w[0] - q[0], q[2], w[3] / 3.6
            if not 0 < step < 0.02 or q[1] == 0:
                continue
            run += step
            if run >= P.TOP_HOLD:
                low0, low1, run = low1, v, 0.0
            want = min(v, max(q[1] + P.TOP_RISE * step, min(low0, min(low1, v))))
            good, bad = good + (abs(want - w[1]) < 0.02), bad + (abs(want - w[1]) >= 0.02)
        print("frames with the model's counted speed: %d, others (the reading fell between two frames): %d" % (good, bad))
        if jolts:
            print("%d jolts of %s; highest speed outside them %.1f km/h" % (len(jolts), a.jolt, max(f[3] for f in frames if not f[4])))
        print("the game's top speed of this race (RT_TOP): %.1f km/h" % rt_top)
        top = max(rows, key=lambda r: r[1] if r[4] == 2 else 0)
        print("samples %d, race clock %.1f, highest while racing: %.1f km/h at %.2f s (anim %d, power-up %d)"
              % (len(rows), rows[-1][0], top[1], top[0], top[3], top[5]))
        nopu = [r for r in rows if r[4] == 2 and r[5] == -1]
        if nopu:
            t2 = max(nopu, key=lambda r: r[1])
            print("highest without a power-up working: %.1f km/h at %.2f s (anim %d)" % (t2[1], t2[0], t2[3]))
        shown = 0
        for k, r in enumerate(rows):
            if r[1] > a.above and r[4] == 2 and (k == 0 or rows[k - 1][1] <= a.above) and shown < 15:
                shown += 1
                lo = max(0, k - 4)
                print("-- %.1f km/h at %.3f s" % (r[1], r[0]))
                for q in rows[lo:k + 4]:
                    print("   t %.3f  %6.1f km/h  vy %7.1f  anim %d  state %d  power-up %d" % q)
    finally:
        g.kill()


if __name__ == "__main__":
    main()
