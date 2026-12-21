"""Steering taps and bumps at one kart size (sandbox; no keyboard, focus or mouse).
usage: size_tap.py <build dir> <out file> tap|hills <size> [--track N] [--tune a,..,h] [--speed V] [--secs S] [--reps N]
tap: player 1 (2 karts) on a flat start straight (track 0): full throttle to V units/s, full lock for 0.1 / 0.2 /
  0.5 s with throttle on, then straight again; the turn of the kart every 0.1 s from the start of the tap, the wheel angle.
hills: 7 karts at one size, computer drivers only, S seconds; per lap half: share of time with a wheel off the
  road (karts on the road, above 25 units/s, nobody within 6 units), jumps of the turn rate over 150 deg/s in 0.03 s,
  and the response: turn rate / steering while all wheels are down and with a wheel off.
"""
import math, os, statistics, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


TRACK, TUNE = opt("--track", -1), opt("--tune", "360,300,200,100,400,200,350,100")
SPEED, SECS, REPS = opt("--speed", 45.0), opt("--secs", 50.0), opt("--reps", 2)
build, outfile, mode, SIZE = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
import kart_size_test as K
import stats_test as S
import e2e_race as E
from mhk2patch.pe import PE
G, T, P, f32 = K.G, K.T, S.P, K.f32
INJECT, CTL = 0x00884F00, 0x14
TRACK = TRACK if TRACK >= 0 else 0 if mode == "tap" else 5
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "tap_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "170"], check=True, stdout=subprocess.DEVNULL)
out = open(outfile, "a")


def say(s):
    print(s, flush=True); print(s, file=out, flush=True)


def wrap(a): return (a + 180) % 360 - 180


def start(g, karts):
    K.set_sizes(g, SIZE)
    S.tuning(g, [int(x) for x in TUNE.split(",")])
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", TRACK))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(5, TRACK, mode=1)
    return K.cars(g)


def state(g, c):
    veh = g.u32(c + 0x44); fr = g.u32(veh + 0x30)
    x, y, z = struct.unpack("<3f", g.read(c + 0x10, 12))
    vx, vy, vz = struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))
    fx, fy, fz = struct.unpack("<3f", g.read(fr + 0x10, 12))
    wd = sum(struct.unpack("<i", g.read(veh + 0x34 + 0x84 * k + 0x18, 4))[0] != 0 for k in range(4))
    return x, y, z, math.hypot(vx, vz), math.degrees(math.atan2(fx, fz)), wd


def tap(g):
    for rep in range(REPS):
        for hold in (0.1, 0.2, 0.5):
            c = start(g, 2)[0]
            t_s = y0 = None; last = -1; turn = 0; prev = None; marks = []; top = 0; w0 = time.time(); wo = 0; n = 0
            while time.time() - w0 < 25:
                t = g.race_time()
                if t == last: continue
                last = t
                x, y, z, v, yaw, wd = state(g, c)
                if t_s is None and v >= SPEED: t_s, prev = t, yaw
                el = -1 if t_s is None else t - t_s
                g.write(INJECT, struct.pack("<3f", 1.0 if 0 <= el < hold else 0.0, 0, 1.0))
                if el >= 0:
                    turn += wrap(yaw - prev); prev = yaw
                    top = max(top, abs(f32(g, c + 0x1E4))); n += 1; wo += wd < 4
                    if el >= 0.1 * (len(marks) + 1): marks.append(turn)
                    if el > 0.85: break
            say("size %3d tap %.1f s at %.0f u/s: turn %s deg; wheel angle up to %.0f (lock %.0f), wheel off %.0f %%" % (
                SIZE, hold, SPEED, " ".join("%5.1f" % m for m in marks), top, f32(g, c + 0x18C), 100 * wo / max(n, 1)))


def hills(g):
    cs = start(g, 7)
    E.take_over(g, 0)
    r = {}
    H = [[] for _ in cs]; lastj = [-1] * len(cs)
    t0 = last = g.race_time()
    while last - t0 < SECS:
        t = g.race_time()
        if t == last: continue
        dt, last = t - last, t
        st = [state(g, c) for c in cs]
        for i, (c, s) in enumerate(zip(cs, st)):
            path = f32(g, c + 0x220) % 1.0
            anim = struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0]
            ctl = g.u32(c + 0x1F4)
            steer = f32(g, ctl + CTL + 8) if ctl else 0
            h = H[i]
            near = min(math.hypot(s[0] - o[0], s[2] - o[2]) for j, o in enumerate(st) if j != i)
            if s[3] < 25 or near < 6 or anim not in (0, 7, 12, 13, 22, 23) or h and math.hypot(s[0] - h[-1][1], s[2] - h[-1][2]) > 3:
                h.clear(); continue
            rate = None
            old = [q for q in h if t - q[0] >= 0.014]
            if old: rate = wrap(s[4] - old[-1][3]) / (t - old[-1][0])
            h.append((t, s[0], s[2], s[4], rate))
            while t - h[0][0] > 0.06: h.pop(0)
            k = r.setdefault("path %.2f-%.2f" % (int(path * 10) / 10, int(path * 10) / 10 + .1), [0.0, 0.0, 0.0, 0, [], []])
            k[0] += dt; k[1] += dt * (s[5] < 4); k[2] += dt * (s[5] == 0)
            past = [q for q in h if t - q[0] >= 0.03 and q[4] is not None]
            if rate is not None and past and abs(rate - past[-1][4]) > 150 and t - lastj[i] > 0.3: k[3] += 1; lastj[i] = t
    tot = [0, 0, 0, 0]; half = [0, 0, 0, 0]
    for name, k in sorted(r.items()):
        for q in range(4):
            tot[q] += k[q]; half[q] += k[q] if name < "path 0.50" else 0
        say("  size %3d %s: %5.1f s, wheel off %4.1f %%, all off %4.1f %%, jumps/s %.2f" % (SIZE, name, k[0], 100 * k[1] / k[0], 100 * k[2] / k[0], k[3] / k[0]))
    for n, k in (("first half", half), ("whole lap", tot)):
        say("size %3d %s: %5.1f kart-seconds, wheel off %4.1f %%, all off %4.1f %%, turn jumps/s %.2f" % (SIZE, n, k[0], 100 * k[1] / max(k[0], .01), 100 * k[2] / max(k[0], .01), k[3] / max(k[0], .01)))
    say("size %3d laps %s" % (SIZE, " ".join("%.2f" % f32(g, c + 0x220) for c in cs)))


T.restore()
g = G.Game(exe)
try:
    tap(g) if mode == "tap" else hills(g)
finally:
    g.kill()
    T.restore()
