"""The races and the placed drives of phys_check.py: one lane = one process, one game folder, one test game at a time.
Sandbox only: no keyboard, no focus, no mouse; every start goes through gameslot.spawn.

usage: phys_race.py <plan.json> <out dir> [--until HH:MM]        (MHK2_GAME = the game folder of this lane)

The plan is a list of jobs. Lanes that run side by side with the same out dir share it: a job is taken with a file
<id>.lock (it names the lane's process; a lock whose process is gone does not count) and is done when its result
<id>.json is there, so a run goes on after a restart of the PC. A file <out dir>/stop ends every lane after its race.

A job: id, build (a folder with MHK2-XXL.exe), fps (0 = the game's own 200), phys (on / off), cls (0..5), tune (8 values
for class 5), track (0..7), kind:
  race    championship race with six computer karts, all at full pace (their throttle table 1.0, no rubber band, throttle
          sense and watch off), so that every build drives with the same computer driver, and player 1's kart along the line
          of the game's own phantom with a speed for each bend. The karts pass through each other and there are no item
          boxes ("touch": true leaves both as in the game). Keys "size", "improved", "routes", "secs", "char".
          Result: <id>.csv.gz, one row per kart and step; <id>.state.gz, player 1's body (matrix, speed, spin) per step.
  places  a time trial in which player 1's kart is put on the places of a states file ("states": id of a race), again and
          again, and drives on for "hold" seconds with the steering recorded there. Result: <id>.places.gz.
          "at": the steps to start from, or "at_prog": the shares of a lap; "follow": true steers along the line and gives full throttle all the time, for a
          longer stretch; "speed": the speed at the start in units/s; "nudge": each repeat
          starts this many units further to the side; "poke": [[what, offset, value]], floats written into the
          game before the drives ("box" = the kart's chassis box in the physics engine, "world" = its world).
"""
import argparse
import bisect
import ctypes
import gzip
import json
import math
import os
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "..", "..", "tools"))

INJECT = 0x00884F00                     # steer, brake, throttle
SET_VA = 0x00593E80                     # set(list) in the test build: list = count, then pairs (address, dword); all in one frame
SET_CODE = bytes.fromhex("56 53 8B 5C 24 0C 8B 13 83 C3 04 85 D2 74 0D 8B 33 8B 43 04 89 06 83 C3 08 4A EB EF 5B 5E C3")
CARS, AI_TABLE = 0x5E8520, 0x5E852C
COLS = ("t,kart,char,x,y,z,vx,vy,vz,fx,fy,fz,ux,uy,uz,sx,sy,sz,c0,c1,c2,c3,load,prog,pathprog,lat,thr,brk,steer,cstate,surf,route")


# -- the line of player 1 ------------------------------------------------------------------
def line_of(track, step=1.0):
    """The middle lap of the game's own 150 cc phantom as a closed line: [(x, z)] every `step` units."""
    import phantom_timing as PT
    fr, _ = PT.frames(os.path.join(SANDBOX, "fixtures", "Phantom", "phantom-3-%02d.mhk2" % (track + 1)))
    pts = [(f[1], f[3]) for f in fr]
    a = len(pts) // 3
    b = min(range(a + len(pts) // 5, len(pts)), key=lambda k: math.dist(pts[k], pts[a]) + 1e-3 * k)
    lap = pts[a:b]
    fine = []                           # a spline, so that the line has no corners at the phantom's samples
    n = len(lap)
    for k in range(n):
        p = [lap[(k + q) % n] for q in (-1, 0, 1, 2)]
        for j in range(20):
            fine.append(tuple(PT.catmull(j / 20.0, *(q[c] for q in p)) for c in (0, 1)))
    out, way = [fine[0]], 0.0
    for p, q in zip(fine, fine[1:]):
        way += math.dist(p, q)
        if way >= step:
            out.append(q)
            way = 0.0
    return out


def speeds(line, grip, top=200.0, brake=35.0):
    """The speed for each point: sqrt(grip / curvature), and early enough on the brakes."""
    n, v = len(line), []
    for i in range(n):
        a, b, c = line[i - 6], line[i], line[(i + 6) % n]
        d = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
        k = abs((d + math.pi) % (2 * math.pi) - math.pi) / max(math.dist(a, b), 1e-3)
        v.append(min(top, math.sqrt(grip / max(k, 1e-4))))
    for _ in range(2):
        for i in range(n - 1, -1, -1):
            v[i] = min(v[i], math.sqrt(v[(i + 1) % n] ** 2 + 2 * brake))
    return v


class Driver:
    """Keys for player 1: steering -1 / 0 / 1 like a key, throttle and brake 0 / 1."""

    def __init__(self, line, v):
        self.line, self.v, self.i, self.yaw, self.rate, self.off = line, v, None, None, 0.0, 0
        self.slow = self.back = 0.0         # since when it stands; until when it reverses
        self.care, self.gone = 0.0, (0.0, 0)     # until when it drives slowly; the time and place of the last look at its way

    def keys(self, t, x, z, vx, vz, fx, fz, uy=1.0):
        n = len(self.line)
        if self.i is None or self.off > 40:
            self.i, self.off = min(range(n), key=lambda q: (self.line[q][0] - x) ** 2 + (self.line[q][1] - z) ** 2), 0
        self.i = min((q % n for q in range(self.i - 5, self.i + 30)), key=lambda q: (self.line[q][0] - x) ** 2 + (self.line[q][1] - z) ** 2)
        self.off = self.off + 1 if math.dist(self.line[self.i], (x, z)) > 15 else 0
        sp = math.hypot(vx, vz)
        nose = math.atan2(fz, fx)
        wrap = lambda q: math.degrees((q + math.pi) % (2 * math.pi) - math.pi)
        if self.yaw is not None and t > self.yaw[0]:
            self.rate += 0.25 * (wrap(nose - self.yaw[1]) / (t - self.yaw[0]) - self.rate)
        self.yaw = (t, nose)
        j = self.line[(self.i + int(max(4.0, 0.3 * sp))) % n]
        way = math.atan2(vz, vx) if sp > 5 and vx * fx + vz * fz > 0 else nose
        err = wrap(math.atan2(j[1] - z, j[0] - x) - way) - 0.12 * self.rate
        steer = 0.0 if abs(err) < 1.5 else math.copysign(1.0, err)
        if t - self.gone[0] > 5:             # it gets nowhere: slowly for a while
            if self.gone[0] and ((self.i - self.gone[1]) % n < 30 or (self.gone[1] - self.i) % n < 60):
                self.care = t + 8
            self.gone = (t, self.i)
        want = min(self.v[self.i], 14.0 if t < self.care else 999.0)
        if sp > 4 or t < 3:
            self.slow = t
        if t - self.slow > 1.5 and t > self.back:            # against a wall: back for a moment, the other way
            self.back = self.slow = t + 1.3
        if t < self.back:
            return -steer, 1.0, 0.0
        return steer, float(sp > 1.12 * want), float(sp <= want and (uy > 0.8 or sp < 3))


# -- the game ------------------------------------------------------------------------------
class Lane:
    """The game of this lane; it stays open while the next job needs the same exe."""

    def __init__(self):
        import ghostlib
        import ghosttest
        self.G, self.T = ghostlib, ghosttest
        self.g, self.key, self.kept = None, None, None

    def close(self):
        import gametexts
        if self.g:
            self.g.kill()
        if self.kept:
            gametexts.restore(self.kept)
        self.g, self.key, self.kept = None, None, None
        self.T.restore()

    def open(self, build, fps, touch):
        import gametexts
        import prep_class5
        import prep_nocontact
        key = (build, fps, touch)
        if self.key == key and self.g:
            try:
                self.g.race_time()
                return self.g
            except OSError:
                pass
        if self.g:
            self.close()
        exe = os.path.join(self.T.GAME, "phys_test.exe")
        src = os.path.join(build, "MHK2-XXL.exe")
        subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), src, exe] + ([str(fps)] if fps else []),
                       check=True, stdout=subprocess.DEVNULL)
        d = bytearray(open(exe, "rb").read())
        if not touch:
            prep_nocontact.no_contact(d)
        assert not any(d[SET_VA - 0x400000:SET_VA - 0x400000 + len(SET_CODE)])
        d[SET_VA - 0x400000:SET_VA - 0x400000 + len(SET_CODE)] = SET_CODE
        open(exe, "wb").write(d)
        self.T.restore()
        for f in os.listdir(self.T.PH):                   # no phantom kart beside the test kart
            os.remove(os.path.join(self.T.PH, f))
        self.kept = gametexts.install(build, self.T.GAME) if gametexts.files(build) else {}
        self.g, self.key = self.G.Game(exe), key
        self.races = 0
        return self.g


def settings(g, job, new):
    """Everything a race takes from the game's memory, written before every race."""
    import patch_200cc as P
    i32 = lambda off, *v: g.write(g.gp + off, struct.pack("<%di" % len(v), *v))
    if new is not None:                                   # a patched exe
        g.write(g.gp + 0x4D, b"60F" if job.get("phys", "on") == "on" else b"OFF")
        if job.get("tune"):
            i32(0x2E4C, *job["tune"])
            g.write(g.gp + 0x2E7C, b"TUNE")
            g.write(g.gp + 0x2D70, b"WELT")
            g.write(g.gp + 0x2D78, b"GEGN")
    if new:                                               # today's settings: all as in the game, but what the job names
        i32(0x2E6C, 100, job.get("improved", 0))
        g.write(g.gp + 0x2D94, b"NEWG")
        g.write(g.gp + 0x2D98, b"STDG")
        i32(P.PERCHAR_VALUE, 0)
        size = P.size_code(job.get("size", 100))
        i32(P.CHAR_SIZE_VALUES, *[size] * 8)
        g.write(g.gp + P.CHARS_SIZE_MARK, struct.pack("<I", P.CHARS_SIZE_MAGIC))
        g.write(g.gp + P.SIZE_ALL_VALUE, struct.pack("<iI", size, P.SIZE_ALL_MAGIC))
        i32(P.RESET_VALUES, P.RESET_STD, 0, 0)
        i32(P.LAPS_VALUE, 3)
        g.write(g.gp + P.RESET_MARK, struct.pack("<I", P.RESET_MAGIC))
        g.write(g.gp + P.ROUTES_VALUE, struct.pack("<2I", int(bool(job.get("routes"))), P.ROUTES_MAGIC))
    i32(0x58, job.get("char", 0))
    for k in range(4):
        i32(0x28 + 4 * k, job["track"])
    i32(0x24, 2)
    i32(0x48, 0)


def is_new(build):
    """True: today's patch (sizes, improved karts); False: an old one (v1.8); None: the game's own exe."""
    d = open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()
    return None if len(d) == 0x224000 else b"THRO" in d


# what turns with the kart, beside its body: the four wheels' spin, the engine speed, the gear and the last two steering
# values (vehicle), the steering angle (car)
TURNS = [("veh", 0x40 + 0x84 * k) for k in range(4)] + [("veh", 0x244), ("veh", 0x250), ("veh", 0x274), ("veh", 0x278), ("car", 0x1E4)]


def turns_of(g, car, veh):
    at = {"veh": veh, "car": car}
    return b"".join(g.read(at[w] + off, 4) for w, off in TURNS)


def cars_of(g):
    cm = g.u32(CARS)
    b, e = g.u32(cm + 0x10), g.u32(cm + 0x14)
    return [g.u32(a) for a in range(b, e, 4)]


def body_of(g, car):
    """(vehicle, matrix, speed) of a kart: the addresses in the physics engine's pool."""
    veh = g.u32(car + 0x44)
    entry = g.u32(g.u32(veh + 0x10) + 4)
    arr, idx = g.u32(g.u32(entry) + 0x10), g.u32(entry + 4)
    return veh, g.u32(arr) + 64 * idx, g.u32(arr + 8) + 32 * idx


def quat_at(g, car):
    """Where the engine keeps the kart's turn as a quaternion; it makes the matrix from this one in every step."""
    e = g.u32(g.u32(g.u32(car + 0x44) + 0x10) + 4)
    return g.u32(g.u32(g.u32(e) + 0x10) + 0x10) + 16 * g.u32(e + 4)


def quat(m):
    """(x, y, z, w) of a 4 x 4 matrix with the axes in its rows."""
    t = [1 + m[0] - m[5] - m[10], 1 - m[0] + m[5] - m[10], 1 - m[0] - m[5] + m[10], 1 + m[0] + m[5] + m[10]]
    k = max(range(4), key=lambda i: t[i])
    a, b, c, d, e, f = m[1] + m[4], m[2] + m[8], m[6] + m[9], m[6] - m[9], m[8] - m[2], m[1] - m[4]
    q = [(t[0], a, b, d), (a, t[1], c, e), (b, c, t[2], f), (d, e, f, t[3])][k]
    return [x / (2 * math.sqrt(t[k])) for x in q]


def boxes(g):
    """The chassis boxes in the physics engine (primitives of 60h bytes; half sizes +40h, friction +54h), at 100 % size."""
    import kart_size_test as K
    half = struct.unpack("<I", struct.pack("<f", 0.625))[0]
    near = lambda a, v: abs(struct.unpack("<f", g.read(a, 4))[0] - v) < 1e-5
    return [a - 0x40 for a in K.find_values(g, half) if near(a + 8, 0.555) and near(a + 0x14, 0.5)]


def drop_contacts(g, vehs):
    """prep_nocontact.py's table: the physics objects of the karts (as ai_race.py finds them)."""
    import prep_nocontact as NC
    cand = [{4 * k: x for k, x in enumerate(struct.unpack("<192I", g.read(v, 768))) if 0x10000 < x < 0x7FFF0000 and x % 4 == 0} for v in vehs]
    for off in cand[0]:
        ps = [c.get(off) for c in cand]
        if None in ps or len(set(ps)) != len(ps):
            continue
        try:
            worlds = {g.u32(x + 0x24) for x in ps}
        except OSError:
            continue
        if len(worlds) == 1 and min(worlds) > 0x10000:
            g.write(NC.TABLE, struct.pack("<%dI" % len(ps), *ps) + bytes(4))
            return
    raise SystemExit("the karts' physics objects were not found")


def steps(g, seconds):
    """The race time of every new step until `seconds`, a moment after it changed: then the step is over and all of the
    kart's values belong together (read at once, turn and wheels are one step ahead of the place)."""
    cm, last, wall, seen = g.u32(CARS) + 0x20, None, time.time(), time.time()
    while time.time() - wall < seconds + 40:
        raw = g.read(cm, 4)
        if raw == last:
            if time.time() - seen > 5:
                raise RuntimeError("the race clock stands still")
            continue
        last, seen = raw, time.time()
        t1 = time.perf_counter() + 0.0012
        while time.perf_counter() < t1:
            pass
        t = struct.unpack("<f", raw)[0]
        if t > seconds:
            return
        yield t


def race(lane, job, out):
    import harness as H
    g = lane.open(job["build"], job.get("fps", 0), bool(job.get("touch")))
    if lane.races:
        g.page(0)
        time.sleep(1.5)
    lane.races += 1
    new = is_new(job["build"])
    settings(g, job, new)
    if new:
        import geo_params
        import thr_params
        thr_params.apply(g.write, g.exe, {} if job.get("improved") else {"on": 0})
        if not job.get("improved"):
            g.write(geo_params.watch_va(g.exe), bytes(8))
    g.start_time_trial(job["cls"], job["track"], mode=1)
    cars = cars_of(g)
    bodies = [body_of(g, c) for c in cars]
    if not job.get("touch"):
        drop_contacts(g, [b[0] for b in bodies])
    tab = g.u32(AI_TABLE)
    one = struct.pack("<f", 1.0)
    for off in (0x20, 0x2C, 0x44):
        g.write(tab + off, one * 3)
    g.write(tab + 0x54, one * 18)
    frames = [g.u32(b[0] + 0x30) for b in bodies]
    ctls = [g.u32(c + 0x1F4) for c in cars]
    chars = [g.u32(c + 0x330) for c in cars]
    line = line_of(job["track"])
    drv = Driver(line, speeds(line, 15 + 0.15 * (job.get("tune") or [0, 0, 100])[2]))
    rows, states = [], []
    f = lambda d, o, n=1: struct.unpack_from("<%df" % n, d, o)
    keys = (0.0, 0.0, 1.0)
    for t in steps(g, job["secs"]):
        for i, (c, (veh, mat, vl), fr, ctl) in enumerate(zip(cars, bodies, frames, ctls)):
            d = g.read(c + 0x10, 0x2C0)
            m = f(g.read(fr + 0x10, 48), 0, 12)
            w = g.read(veh + 0x34, 4 * 0x84)
            p, v = f(d, 0, 3), f(d, 0x2A4, 3)
            if i == 0:
                keys = drv.keys(t, p[0], p[2], v[0], v[2], m[0], m[2], m[5])
                g.write(INJECT, struct.pack("<3f", *keys))
                states.append(struct.pack("<f16f6f3f3f", t, *f(g.read(mat, 64), 0, 16), *(f(g.read(vl, 28), 0, 3) + f(g.read(vl + 16, 12), 0, 3)), *keys, *p) + turns_of(g, c, veh))
                k3 = (keys[2], keys[1], keys[0])
            else:
                k3 = f(g.read(ctl + 0x14, 12), 0, 3) if ctl else (0.0, 0.0, 0.0)
            surf = struct.unpack_from("<i", w, 0x14)[0]
            route = 0
            if job.get("routes") and ctl:
                route = int(g.u32(ctl + 0xCC) != 0)
            rows.append((t, i, chars[i], *p, *v, *m[0:3], *m[4:7], *m[8:11],
                         *(int(struct.unpack_from("<i", w, k * 0x84 + 0x18)[0] != 0) for k in range(4)),
                         sum(f(w, k * 0x84 + 0x40)[0] for k in range(4)), *f(d, 0x210), *f(d, 0x214), *f(d, 0x21C), *k3,
                         struct.unpack_from("<i", d, 0x28C)[0], surf, route))
    g.write(INJECT, bytes(12))
    base = os.path.join(out, job["id"])
    with gzip.open(base + ".csv.gz", "wt", compresslevel=3) as h:
        h.write(COLS + "\n")
        for r in rows:
            h.write(",".join("%.4f" % q if isinstance(q, float) else str(q) for q in r) + "\n")
    with gzip.open(base + ".state.gz", "wb", compresslevel=3) as h:
        h.write(b"".join(states))
    n = len(states)
    return {"steps": n, "step_ms": 1000 * (rows[-1][0] - rows[0][0]) / max(n - 1, 1), "karts": len(cars),
            "laps": [round(r[23] - q[23], 3) for r, q in zip(rows[-len(cars):], rows[:len(cars)])]}


# -- placed drives -------------------------------------------------------------------------
def read_states(path):
    d = gzip.open(path, "rb").read()
    n = struct.calcsize("<29f") + 4 * len(TURNS)
    out = []
    for o in range(0, len(d) - n + 1, n):
        q = struct.unpack_from("<29f", d, o)
        out.append({"t": q[0], "mat": q[1:17], "vel": q[17:20], "spin": q[20:23], "keys": q[23:26], "pos": q[26:29],
                    "turns": struct.unpack_from("<%dI" % len(TURNS), d, o + 116)})
    return out


def places_of(states, every, hold):
    """Steps to start from, one per `every` units of way: upright, moving, and nothing thrown about in the 60 ms before."""
    out, way = [], 0.0
    ts = [s["t"] for s in states]
    for i in range(1, len(states)):
        a, b = states[i - 1], states[i]
        d = math.dist(a["pos"], b["pos"])
        if d > 5:
            way = 0.0
            continue
        way += d
        if way < every or b["t"] < 3 or b["t"] + hold > ts[-1]:
            continue
        near = states[bisect.bisect_left(ts, b["t"] - 0.06):i]
        if near and math.hypot(b["vel"][0], b["vel"][2]) > 15 and b["mat"][5] > 0.85 and \
                all(math.dist(s["vel"], b["vel"]) < 6 for s in near):
            out.append(i)
            way = 0.0
    return out


class Stopped:
    def __init__(self, pid):
        self.h = ctypes.windll.kernel32.OpenProcess(0x0800, False, pid)

    def __enter__(self):
        ctypes.windll.ntdll.NtSuspendProcess(ctypes.c_void_p(self.h))

    def __exit__(self, *_):
        ctypes.windll.ntdll.NtResumeProcess(ctypes.c_void_p(self.h))


def places(lane, job, out):
    g = lane.open(job["build"], job.get("fps", 0), False)
    if lane.races:
        g.page(0)
        time.sleep(1.5)
    lane.races += 1
    settings(g, job, is_new(job["build"]))
    st = read_states(os.path.join(out, job["states"] + ".state.gz"))
    hold = job.get("hold", 0.4)
    ts = [s["t"] for s in st]
    todo = job.get("at") or places_of(st, job.get("every", 12.0), hold)
    if "at_prog" in job:                                  # where player 1 passes these shares of a lap
        rows = [r.split(",") for r in gzip.open(os.path.join(out, job["states"] + ".csv.gz"), "rt") if r.split(",", 2)[1] == "0"]
        todo = [min(bisect.bisect_left(ts, next(float(r[0]) for r in rows if float(r[23]) % 1 >= q > float(r[23]) % 1 - 0.1)), len(st) - 1) for q in job["at_prog"]]
    g.start_time_trial(job["cls"], job["track"])
    car = cars_of(g)[0]
    veh, mat, vl = body_of(g, car)
    turn = quat_at(g, car)
    fr = g.u32(veh + 0x30)
    o10 = g.u32(veh + 0x10)
    time.sleep(1.0)
    vec = lambda p, n: struct.unpack("<%df" % n, g.read(p, 4 * n))
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    stop = Stopped(int(open(os.path.join(lane.T.GAME, "game.pid")).read()))
    for what, off, value in job.get("poke", ()):
        for at in boxes(g) if what == "box" else [g.u32(g.u32(g.u32(o10 + 4)))]:
            print("poke %s+%X: %g -> %g" % (what, off, vec(at + off, 1)[0], value), flush=True)
            g.write(at + off, struct.pack("<f", value))
    t1, still = time.time(), vec(mat, 16)                 # the kart must stand still for the look at the copies below
    while time.time() - t1 < 8:
        time.sleep(0.5)
        last, still = still, vec(mat, 16)
        if max(abs(a - b) for a, b in zip(last, still)) < 2e-4:
            break
    copies = [g.u32(o10 + 8), g.u32(o10 + 8) + 0x40, fr + 0x10, fr + 0x50]
    with stop:                                            # each copy seen from the body's own matrix
        B, Cs, p = vec(mat, 16), [vec(c, 16) for c in copies], vec(car + 0x10, 3)
    ax = [B[0:3], B[4:7], B[8:11]]
    Q = [[[dot(M[4 * i:4 * i + 3], a) for a in ax] for i in range(3)] for M in Cs]
    D = [[dot([M[12 + k] - B[12 + k] for k in range(3)], a) for a in ax] for M in Cs]
    E = [dot([p[k] - B[12 + k] for k in range(3)], a) for a in ax]
    spare = g.gp + lane.G.PH_TABLE + 64 * lane.G.PH_SIZE   # room for the list: headers of phantoms, unused in a race
    step = 1.0 / (job.get("fps") or 200)
    line = line_of(job["track"]) if job.get("follow") else None
    res, lost, waits, wall = [], 0, 0.0, time.time()
    cm = g.u32(CARS) + 0x20
    rt = lambda: struct.unpack("<f", g.read(cm, 4))[0]
    for rep in range(job.get("reps", 1)):
        for i in todo:
            s = st[i]
            if job.get("speed"):
                s = dict(s, vel=[q * job["speed"] / math.hypot(*s["vel"]) for q in s["vel"]])
            if job.get("nudge") and rep:                  # the same drive a bit to the side: how much does the place forgive?
                m, by = s["mat"], job["nudge"] * rep
                s = dict(s, mat=(*m[:12], *(m[12 + k] + by * m[k] for k in range(3)), m[15]), pos=[x + by * m[k] for k, x in enumerate(s["pos"])])
            for attempt in range(12):
                M = s["mat"]
                a3 = [M[0:3], M[4:7], M[8:11]]
                add = lambda d: [M[12 + k] + sum(d[j] * a3[j][k] for j in range(3)) for k in range(3)]
                t1 = time.time()
                while g.u32(car + 0x29C) >= 15 and time.time() - t1 < 6:     # the game is setting the kart back
                    time.sleep(0.02)
                waits += time.time() - t1
                pairs = [(mat + 4 * q, M[q]) for q in (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14)]
                pairs += [(turn + 4 * k, x) for k, x in enumerate(quat(M))]
                for c, q, d in zip(copies, Q, D):
                    pairs += [(c + 16 * r + 4 * k, sum(q[r][j] * a3[j][k] for j in range(3))) for r in range(3) for k in range(3)]
                    pairs += [(c + 48 + 4 * k, x) for k, x in enumerate(add(d))]
                # +350h: the place one step before; the game looks from there for walls in between and puts the kart back
                pairs += [(car + off + 4 * k, x) for off in (0x10, 0x350) for k, x in enumerate(add(E))]
                pairs += [(vl + 4 * k, x) for k, x in enumerate(s["vel"])] + [(vl + 16 + 4 * k, x) for k, x in enumerate(s["spin"])]
                pairs += [(INJECT + 4 * k, x) for k, x in enumerate(s["keys"])]
                pairs = [struct.pack("<If", *q) for q in pairs]
                pairs += [struct.pack("<2I", {"veh": veh, "car": car}[w] + off, x) for (w, off), x in zip(TURNS, s["turns"])]
                g.write(spare, struct.pack("<I", len(pairs)) + b"".join(pairs))
                for again in range(4):                    # springs and road contacts still come from the place before: put
                    g.write(lane.G.CALL_VA + 4, struct.pack("<3I", 0, 1, spare))     # there a few times, the last one counts
                    g.write(lane.G.CALL_VA, struct.pack("<I", SET_VA))
                    t1 = time.time()
                    while g.u32(lane.G.CALL_VA):
                        if time.time() - t1 > 5:
                            raise RuntimeError("the game does not take the kart's place")
                    if again < 3:
                        t1 = rt()
                        while rt() < t1 + 1.5 * step:
                            pass
                t0 = rt()
                rows = []
                last = t0
                far = 1.5 + math.hypot(*s["vel"]) * 3 * step
                drv = Driver(line, [999.0] * len(line)) if line else None
                while True:
                    t = rt()
                    if t == last:
                        continue
                    last = t
                    if not line:
                        k = min(bisect.bisect_left(ts, s["t"] + t - t0), len(st) - 1)
                        g.write(INJECT, struct.pack("<3f", *st[k]["keys"]))
                    t1 = time.perf_counter() + 0.0012
                    while time.perf_counter() < t1:
                        pass
                    m, v = vec(mat, 16), vec(vl, 3)
                    w = g.read(veh + 0x34, 4 * 0x84)
                    if line:
                        n3 = vec(fr + 0x10, 3)
                        g.write(INJECT, struct.pack("<3f", drv.keys(t, m[12], m[14], v[0], v[2], n3[0], n3[2])[0], 0.0, 1.0))
                    rows.append((round(t - t0, 4), *(round(q, 3) for q in (*m[12:15], *v, *m[4:7], *m[8:11])),
                                 sum(struct.unpack_from("<i", w, q * 0x84 + 0x18)[0] != 0 for q in range(4)),
                                 round(sum(struct.unpack_from("<f", w, q * 0x84 + 0x40)[0] for q in range(4)), 1)))
                    if t - t0 >= hold or math.dist(rows[0][1:4], M[12:15]) > far:
                        break
                if math.dist(rows[0][1:4], M[12:15]) <= far:
                    res.append({"rep": rep, "i": i, "rows": rows})
                    break
                if os.environ.get("PHYS_DEBUG"):
                    print("lost: anim %d state %d, at %s instead of %s, v %s" % (g.u32(car + 0x29C), g.u32(car + 0x2D0), rows[0][1:4], M[12:15], rows[0][4:7]), flush=True)
                lost += 1                                 # the write fell into a step, or the game set the kart back
                time.sleep(0.02 * attempt)
            if time.time() - wall > job.get("limit", 600):
                break
    g.write(INJECT, bytes(12))
    with gzip.open(os.path.join(out, job["id"] + ".places.gz"), "wt", compresslevel=3) as h:
        json.dump({"places": {str(i): [*st[i]["pos"], *st[i]["vel"]] for i in todo}, "drives": res}, h)
    return {"places": len(todo), "drives": len(res), "lost": lost, "waited": round(waits, 1),
            "offsets": [[round(x, 3) for x in q] for q in (*D, E)], "turned": [[round(x, 3) for x in q[0]] for q in Q]}


# -- the lane ------------------------------------------------------------------------------
def take(path):
    """The job's lock for this process; False: another living lane has it."""
    import harness as H
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                pid = int(open(path).read() or 0)
            except (OSError, ValueError):
                return False
            h = H.kernel32.OpenProcess(0x1000, False, pid)
            if h:
                code = ctypes.c_ulong()
                H.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
                H.kernel32.CloseHandle(h)
                if code.value == 259 and pid != os.getpid():
                    return False
            try:
                os.remove(path)
            except OSError:
                return False
    return False


def past(until):
    """Is it later than HH:MM (of the day, up to noon after a start in the night)?"""
    if not until:
        return False
    h, m = map(int, until.split(":"))
    now = time.localtime()
    return 0 <= (now.tm_hour * 60 + now.tm_min) - (60 * h + m) < 720


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"), ap.add_argument("out"), ap.add_argument("--until", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    lane = Lane()
    failed = {}
    try:
        while True:
            jobs = json.load(open(a.plan))                # (read again: a plan can grow while it runs)
            jobs = [j for j in jobs if not os.path.exists(os.path.join(a.out, j["id"] + ".json"))]
            same = lambda j: lane.key == (j["build"], j.get("fps", 0), bool(j.get("touch")))     # among the next ones those
            for job in sorted(jobs[:8], key=lambda j: not same(j)) + jobs[8:]:                       # for the open game first
                base = os.path.join(a.out, job["id"])
                if os.path.exists(base + ".json") or failed.get(job["id"], 0) >= 2:
                    continue
                if job["kind"] == "places" and not os.path.isabs(job["states"]) and not os.path.exists(os.path.join(a.out, job["states"] + ".json")):   # (absolute: a fixture)
                    continue
                if os.path.exists(os.path.join(a.out, "stop")) or past(a.until):
                    print("stopped", flush=True)
                    return
                if not take(base + ".lock"):
                    continue
                if os.path.exists(base + ".json"):        # another lane has just finished it
                    os.remove(base + ".lock")
                    continue
                t0 = time.time()
                try:
                    r = (race if job["kind"] == "race" else places)(lane, job, a.out)
                    r["wall"] = round(time.time() - t0, 1)
                    with open(base + ".tmp", "w") as f:
                        json.dump({"job": job, "result": r}, f)
                    os.replace(base + ".tmp", base + ".json")
                    print(time.strftime("%H:%M:%S"), job["id"], r, flush=True)
                except (Exception, SystemExit) as e:
                    failed[job["id"]] = failed.get(job["id"], 0) + 1
                    print(time.strftime("%H:%M:%S"), job["id"], "FAILED", repr(e), flush=True)
                    lane.close()
                os.remove(base + ".lock")
                break
            else:
                print("all jobs done", flush=True)
                return
    finally:
        lane.close()


if __name__ == "__main__":
    main()
