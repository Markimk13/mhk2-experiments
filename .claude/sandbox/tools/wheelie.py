r"""Front wheels in the air at a standing start (sandbox; no keyboard, no focus, no mouse).

usage: wheelie.py <out.jsonl> <run> [<run> ...] [--exe c5_new60.exe] [--track 3] [--seconds 3]
                  [--folder game] [--char 0]
    run: a class (0..4), or "5:v1,..,v8" for the tuning class with values as on the tuning pages,
         optionally followed by "+can" (the power can from the first frame of the race) or
         "+turbo" (the car state 11 of the turbo start, held for the first 1.5 s)

A time trial on the track (3 = Aegypten, the long flat start straight); full throttle from the
moment the race clock starts. Every frame: the touch flags of the four wheels (wheel+18h; 0, 1
are the front wheels), the nose (the forward axis' height, m[1] of the frame matrix) and the
speed. Prints and appends per run: the share of frames in the first --seconds with both front
wheels off the ground ("air"), the longest such stretch in s, the largest nose angle in degrees,
the speed at 1 s and at the end.
"""
import json
import math
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import harness as H      # noqa: E402
import ghostlib as G     # noqa: E402

TUNE_VALUES, TUNE_MARK = 0x2E4C, 0x2E7C
CAN = 7


def f32(h, a):
    return struct.unpack("<f", H.read(h, a, 4))[0]


def one(exe, run, track, seconds, char):
    base, _, extra = run.partition("+")
    cls, _, vals = base.partition(":")
    cls = int(cls)
    g = G.Game(exe)
    try:
        if vals:
            v = [int(x) for x in vals.split(",")]
            v += [100] * (8 - len(v))
            g.write(g.gp + TUNE_VALUES, struct.pack("<8i", *v))
            g.write(g.gp + TUNE_MARK, b"TUNE")
            g.write(g.gp + 0x2D70, b"WELT")
        g.write(g.gp + 0x58, struct.pack("<i", char))
        g.start_time_trial(cls, track)
        h = g.h
        car = g.car()
        veh = H.u32(h, car + 0x44)
        o10 = H.u32(h, veh + 0x10)
        frame = H.u32(h, o10 + 8)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
        if extra == "can":
            g.r.call(0x0042D320, ecx=car, args=[CAN])
        rows, last = [], None
        cm = H.u32(h, 0x5E8520)
        t_end = time.time() + seconds + 20
        while time.time() < t_end:
            raw = H.read(h, cm + 0x20, 4)
            if raw == last:
                continue
            last = raw
            rt = struct.unpack("<f", raw)[0]
            if rt > seconds:
                break
            if extra == "turbo" and rt < 1.5:
                g.write(car + 0x29C, struct.pack("<i", 11))
            w = H.read(h, veh + 0x34, 4 * 0x84)
            touch = [struct.unpack_from("<i", w, k * 0x84 + 0x18)[0] for k in range(4)]
            m = struct.unpack("<3f", H.read(h, frame + 0x10, 12))
            vx, vy, vz = struct.unpack("<3f", H.read(h, car + 0x2B4, 12))
            px = f32(h, car + 0x10)
            rows.append((rt, touch, m[1], math.sqrt(vx * vx + vy * vy + vz * vz), px))
    finally:
        g.kill()
    n = len(rows)
    air = [not (r[1][0] or r[1][1]) for r in rows]
    longest = cur = 0.0
    for k in range(1, n):
        if air[k]:
            cur += rows[k][0] - rows[k - 1][0]
            longest = max(longest, cur)
        else:
            cur = 0.0
    nose = max(math.degrees(math.asin(max(-1.0, min(1.0, r[2])))) for r in rows) if rows else 0
    v1 = next((r[3] for r in rows if r[0] >= 1.0), None)
    res = {"run": run, "track": track, "exe": os.path.basename(exe), "frames": n,
           "air": round(sum(air) / n, 3) if n else None, "longest": round(longest, 3),
           "nose_deg": round(nose, 2), "v1": v1 and round(v1, 2), "v_end": rows and round(rows[-1][3], 2),
           "rear_air": round(sum(1 for r in rows if not (r[1][2] or r[1][3])) / n, 3) if n else None,
           "x_end": rows and round(rows[-1][4], 1),
           "v_max": rows and round(max(r[3] for r in rows), 2),
           "t_vmax": rows and round(max(rows, key=lambda r: r[3])[0], 2)}
    return res


def main():
    a = sys.argv[1:]

    def opt(name, default):
        if name in a:
            i = a.index(name)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return default
    exe = os.path.join(SANDBOX, opt("--folder", "game"), opt("--exe", "c5_new60.exe"))
    track = int(opt("--track", "3"))
    seconds = float(opt("--seconds", "3"))
    char = int(opt("--char", "0"))
    out = a[0]
    for run in a[1:]:
        res = one(exe, run, track, seconds, char)
        print(json.dumps(res), flush=True)
        with open(out, "a") as f:
            f.write(json.dumps(res) + "\n")


if __name__ == "__main__":
    main()
