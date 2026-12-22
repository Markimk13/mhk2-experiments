"""The phantom of a time trial with own values and falls: phantom_timing.py's record, play and analyze with
own tuning values, and 5 s after a fall, sizes, strengths and items set (all but the tuning must not count in a time trial), and
player 1's kart set down over the water every 20 s. Sandbox only. Belongs in .claude/sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_phantom.py <build dir> <out dir> [track=7] [tenths of a s=50]     (E2E_PLANNERS)
After phantom_timing's lag: the distance between the phantom and the recorded kart at the same race time, in the falls and out of them."""
import argparse
import bisect
import math
import os
import random
import struct
import subprocess
import sys

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import phantom_timing as PT  # noqa: E402
import topspeed as TS  # noqa: E402
import ghosttest as T  # noqa: E402
import kart_size_test as K  # noqa: E402
import combos_rand as R  # noqa: E402

Q = R.Q
build, out = sys.argv[1:3]
track, pct = int(sys.argv[3]) if len(sys.argv) > 3 else 7, int(sys.argv[4]) if len(sys.argv) > 4 else 50
exe = os.path.join(T.GAME, "cp_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
real_start, real_poll = PT.start, PT.poll
falls, state = [], {}


def start(g, a):
    values = R.settings(random.Random(5), slots=False)
    values[Q.TUNE_VALUES] = R.i32(155, 210, 110, 100, 100, 100, 100, 100)
    values[Q.RESET_VALUES] = R.i32(pct, pct, pct)
    R.apply(g, values)
    res = real_start(g, a)
    base = int(os.environ["E2E_PLANNERS"], 16)
    car = PT.cars(g)[0]
    print("sizes %s" % [g.read(K.km(base, n), 2).hex() for n in ("km_size", "km_str")], "variants", g.read(K.km(base, "km_var"), 4).hex())
    tr, pts = g.u32(0x5E8500), []
    for o in range(g.u32(tr + 0x98), g.u32(tr + 0x9C), 4):
        geo = g.u32(g.u32(g.u32(o) + 0x40) + 0x18)
        v = list(struct.iter_unpack("<3f", g.read(g.u32(g.u32(geo + 0x5C) + 0x14), 12 * g.u32(geo + 0x14))))
        pts += [tuple(sum(q[i] for q in t) / 3 for i in range(3)) for t in zip(v, v[1:], v[2:])]
    state.update(g=g, car=car, pts=pts, next=8.0, anim=0, t=0)
    return res


def poll(g, fn, until, limit):
    if not state.get("record"):
        return real_poll(g, fn, until, limit)

    def row(rt):
        car, a, p = state["car"], g.i32(state["car"] + 0x29C) if hasattr(g, "i32") else PT.i32(g, state["car"] + 0x29C), None
        if a == 15 and state["anim"] != 15:
            state["t"] = rt
        if a != 15 and state["anim"] == 15:
            falls.append((state["t"], rt, a))
        state["anim"] = a
        if rt > state["next"] and a not in (15, 20, 24):
            p = struct.unpack("<3f", g.read(car + 0x10, 12))
            near = [x for x in state["pts"] if math.hypot(x[0] - p[0], x[2] - p[2]) < 60 and p[1] - 25 < x[1] < p[1] + 2]
            if near:
                body = g.u32(g.u32(g.u32(car + 0x44) + 0x10) + 4)
                try:
                    at = TS.find_pos(g.h, body, p)
                    vel = TS.find_vel(g.h, at, struct.unpack("<3f", g.read(car + K.P.CAR_VELOCITY, 12)))
                    if vel:
                        x = random.choice(near)
                        g.write(vel, bytes(12))
                        g.write(at, struct.pack("<3f", x[0], x[1] + 1.0, x[2]))
                        state["next"] = rt + 20
                except (SystemExit, OSError):
                    pass
        return fn(rt)
    return real_poll(g, row, until, limit)


PT.start, PT.poll = start, poll
a = argparse.Namespace(exe=exe, cls=5, track=track, phys="on", out=os.path.join(out, "rec"))
state["record"] = True
PT.cmd_record(a)
state["record"] = False
print("falls of the run:", ["%.2f..%.2f s = %.2f s" % (x, y, y - x) for x, y, _ in falls], flush=True)
a.out, a.file = os.path.join(out, "play"), os.path.join(out, "rec", "run.mhk2")
PT.cmd_play(a)
PT.cmd_analyze(argparse.Namespace(record=os.path.join(out, "rec"), play=os.path.join(out, "play")))
rec, play = PT.load(os.path.join(out, "rec", "rec.csv")), PT.load(os.path.join(out, "play", "play.csv"))
ts = [r["t"] for r in rec]
inside, outside = [], []
for r in play:
    i = bisect.bisect_left(ts, r["t"])
    if 0.5 < r["t"] < ts[-1] - 0.5 and i < len(rec):
        d = math.dist([r[c] for c in "xyz"], [rec[i][c] for c in "xyz"])
        (inside if any(x + 0.2 < r["t"] < y - 0.2 for x, y, _ in falls) else outside).append(d)
for name, v in (("in the falls", inside), ("else", outside)):
    v.sort()
    print("distance %s: %s" % (name, "median %.2f, 99 %% %.2f, most %.2f (%d)" % (v[len(v) // 2], v[int(0.99 * len(v))], v[-1], len(v)) if v else "none"))
print("RESULT", "ok" if inside and inside[int(0.99 * len(inside))] < 1.0 and outside[int(0.95 * len(outside))] < 3.0 else "FAIL")
T.restore()
