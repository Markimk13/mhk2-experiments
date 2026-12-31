"""The same stretch driven again and again in several builds: does a build make a kart slower? (issue #32 / #45,
Burg's climb with Kröt on Federleicht; sandbox: no keyboard, focus or mouse)

usage: climb_test.py <build dir> <line.json> <out.json> [--cls 5] [--tune A,..,H] [--char 5] [--track 6] [--runs 12]
                     [--fps 0|60] [--phys on|off] [--speed KMH] [--patch VA:HEX,...] [--csv FILE]
line.json: rows [path, x, y, z, vx, vy, vz, up x3, side x3] of a drive (from a recording of race_recorder.py). In a time trial
player 1's kart drives along the line from the start with full throttle and steering like keys (-1, 0, 1), a new race for
each run; --speed sets its speed once at the path --start (0.19), the same for every build. --patch writes bytes into the test exe,
to switch a single hook off. A build dir with only the original exe works too (class 0 to 2).
Prints per run the speed at the paths 0.20 / 0.24 / 0.28, the lowest one up to 0.29, the swing of vy and of the wheel loads, and
the median and the spread of all runs.
"""
import argparse
import json
import math
import os
import statistics
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gametexts
import ghostlib as G
import ghosttest as T
import harness as H
import topspeed as TS


def unit(a):
    n = math.sqrt(sum(c * c for c in a))
    return [c / n for c in a]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build"), ap.add_argument("line"), ap.add_argument("out")
    for n, d in (("cls", 5), ("char", 5), ("track", 6), ("runs", 12), ("fps", 0)):
        ap.add_argument("--" + n, type=int, default=d)
    ap.add_argument("--tune", default="290,325,175,25,100,100,175,150")
    ap.add_argument("--phys", default="on")
    ap.add_argument("--speed", type=float)
    ap.add_argument("--patch", default="")
    ap.add_argument("--csv")
    ap.add_argument("--log", type=float, default=0.15)
    ap.add_argument("--start", type=float, default=0.19)
    a = ap.parse_args()
    line = json.load(open(a.line))
    exe = os.path.join(T.GAME, "climb_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_ghost.py"), os.path.join(a.build, "MHK2-XXL.exe"), exe] + ([str(a.fps)] if a.fps else []),
                   check=True, stdout=subprocess.DEVNULL)
    if a.patch:
        d = bytearray(open(exe, "rb").read())
        for p in a.patch.split(","):
            va, new = p.split(":")
            at, new = int(va, 16) - 0x400000, bytes.fromhex(new)
            print("patch %s: %s -> %s" % (va, d[at:at + len(new)].hex(" "), new.hex(" ")))
            d[at:at + len(new)] = new
        open(exe, "wb").write(d)
    T.restore()
    kept = gametexts.install(a.build, T.GAME) if gametexts.files(a.build) else {}
    g = G.Game(exe)
    try:
        g.write(g.gp + 0x4D, b"60F" if a.phys == "on" else b"OFF")
        if a.cls == 5:
            g.write(g.gp + 0x2E4C, struct.pack("<9i", *[int(x) for x in a.tune.split(",")], 100))
            g.write(g.gp + 0x2E7C, b"TUNE")
        g.r.gp_i32(0x58, a.char)
        g.start_time_trial(a.cls, a.track)
        car = g.car()
        veh = g.u32(car + 0x44)
        body = g.u32(g.u32(veh + 0x10) + 4)
        cm = g.u32(0x5E8520)
        vec = lambda p, n=3: struct.unpack("<%df" % n, g.read(p, 4 * n))
        print("car +138..+1B4:", " ".join("%.4g" % v for v in vec(car + 0x100, 48)))
        g.write(G.INJECT, struct.pack("<3f", 0, 0, 1))
        t0 = time.time()
        runs, table = [], []
        pts = [(r[1], r[3]) for r in line]
        for n in range(1, a.runs + 1):
            if n > 1:
                g.page(0)
                time.sleep(1.5)
                g.start_time_trial(a.cls, a.track)
                car = g.car()
                veh = g.u32(car + 0x44)
                body = g.u32(g.u32(veh + 0x10) + 4)
                g.write(G.INJECT, struct.pack("<3f", 0, 0, 1))
            vel, entered, yaw, rate = None, False, None, 0.0
            last, i, rows, start = None, 0, [], g.race_time()
            while True:
                t = g.race_time()
                if t == last:
                    continue
                last = t
                if t - start > 60:
                    break
                raw = g.read(car + 0x10, 12) + g.read(car + 0x2B4, 12)
                x, y, z, vx, vy, vz = struct.unpack("<6f", raw)
                w = g.read(veh, 0x260)
                load = [struct.unpack_from("<f", w, 0x34 + k * 0x84 + 0x40)[0] for k in range(4)]
                con = [struct.unpack_from("<i", w, 0x34 + k * 0x84 + 0x18)[0] != 0 for k in range(4)]
                i = min(range(i, min(i + 60, len(pts))), key=lambda q: (pts[q][0] - x) ** 2 + (pts[q][1] - z) ** 2)
                if line[i][0] % 1 > a.log and line[i][0] % 1 < 0.5:
                    rows.append((t, line[i][0] % 1, x, y, z, vx, vy, vz, sum(load), sum(con), math.hypot(pts[i][0] - x, pts[i][1] - z),
                                 struct.unpack_from("<f", w, 0x244)[0], struct.unpack_from("<i", w, 0x250)[0]))
                if i >= len(pts) - 5 or (rows and rows[-1][10] > 12) or (rows and rows[-1][1] > 0.30):
                    break
                sp = math.hypot(vx, vz)
                if a.speed and not entered and rows and rows[-1][1] >= a.start:      # the same speed for every run
                    try:
                        vel = TS.find_vel(g.h, TS.find_pos(g.h, body, vec(car + 0x10)), vec(car + 0x2B4))
                    except SystemExit:
                        vel = None
                    if vel:
                        now = vec(vel)
                        g.write(vel, struct.pack("<3f", *[c * a.speed / 3.6 / math.hypot(*now) for c in now]))
                        entered = True
                j, way = i, 0.0
                while j < len(pts) - 1 and way < max(4.0, AHEAD * sp):
                    way += math.hypot(pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1])
                    j += 1
                wrap = lambda q: math.degrees((q + math.pi) % (2 * math.pi) - math.pi)
                nose = vec(g.u32(veh + 0x30) + 0x10)
                nose = math.atan2(nose[2], nose[0])
                if yaw is not None and t > yaw[0]:
                    rate += 0.25 * (wrap(nose - yaw[1]) / (t - yaw[0]) - rate)
                yaw = (t, nose)
                err = wrap(math.atan2(pts[j][1] - z, pts[j][0] - x) - math.atan2(vz, vx)) - LEAD * rate      # where it will point
                g.write(G.INJECT, struct.pack("<3f", 0.0 if abs(err) < 1.5 else SIGN * math.copysign(1.0, err), 0.0, 1.0))
                rows and rows.__setitem__(-1, rows[-1] + (err,))
            table += [(n,) + q for q in rows]
            runs.append(summary(rows))
            print("run %2d: " % n + show(runs[-1]), flush=True)
        json.dump(runs, open(a.out, "w"))
        good = [q for q in runs if q]
        if not good:
            q = table[-1]
            print("ended at", q)
        for name, pick in () if not good else (("median", lambda v: statistics.median(v)), ("lowest", min), ("highest", max)):
            print("%-7s " % name + show([pick(c) for c in zip(*good)]))
        if a.csv:
            with open(a.csv, "w") as f:
                f.write("run,t,path,x,y,z,vx,vy,vz,load,contact,off,rpm,gear,err\n")
                f.writelines(",".join("%.5g" % c for c in q) + "\n" for q in table)
    finally:
        g.kill()
        gametexts.restore(kept)
        T.restore()


LEAD, AHEAD = (float(q) for q in os.environ.get("CLIMB_STEER", "0.12,0.3").split(","))
SIGN = float(os.environ.get("CLIMB_SIGN", "1"))


def summary(rows):
    """Speeds at 0.20, 0.24, 0.28, lowest, vy swing and load swing (5 % to 95 %) on 0.24 to 0.28, share with four wheels, off the line."""
    sp = lambda q: math.sqrt(q[5] ** 2 + q[6] ** 2 + q[7] ** 2) * 3.6
    at = lambda p: next((sp(q) for q in rows if q[1] >= p), None)
    mid = [q for q in rows if 0.24 <= q[1] <= 0.28]
    way = [q for q in rows if 0.20 <= q[1] <= 0.29]
    if not mid or at(0.289) is None:
        return None
    rng = lambda v: sorted(v)[int(len(v) * 0.95)] - sorted(v)[int(len(v) * 0.05)]
    return [at(0.20), at(0.24), at(0.28), min(map(sp, way)), rng([q[6] for q in mid]), rng([q[8] for q in mid]),
            100 * sum(q[9] == 4 for q in mid) / len(mid), max(q[10] for q in way)]


def show(s):
    return "left the line" if s is None else "0.20 %3.0f, 0.24 %3.0f, 0.28 %3.0f, lowest %3.0f km/h; vy swing %.1f, load swing %4.0f, four wheels %3.0f %%, off the line %.1f" % tuple(s)


if __name__ == "__main__":
    main()
