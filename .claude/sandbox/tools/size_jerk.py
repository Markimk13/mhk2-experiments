"""Does a small kart lose speed and swing round more than others (Bergwerk, the user's video of
2026-12-17, 33:43)? Sandbox; no keyboard, focus or mouse.
usage: size_jerk.py <build dir> <out dir> race|lift <size> [--track N] [--secs S] [--karts N]

Every kart at size, the tuning and pace of that race, 60 FPS (--fps N).
race: computer karts only (player 1 taken over). Over windows of 0.1 s above 40 units/s, without
  brake, normal car state and no other kart within 5 units: the share with a loss of more than
  4 and 8 units/s, split by throttle (on / off) and steering (full lock or not), with the mean
  turn of the kart in a window; losses at the user's place.
lift: player 1 alone (2 karts): full throttle to 47 units/s, full lock with throttle for 0.3 s, then
  off the throttle for 0.5 s, as the user did there; speed and heading every 0.05 s, 4 starts.
"""
import math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import stats_test as S
import e2e_race as E
from mhk2patch.pe import PE
G, T, P, f32 = K.G, K.T, S.P, K.f32
INJECT = 0x00884F00                     # steer, brake, throttle (player controller of the test build)


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


TRACK, SECS, KARTS, FPS = opt("--track", -1), opt("--secs", 60.0), opt("--karts", 7), opt("--fps", 60)
build, outdir, step, SIZE = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
TRACK = TRACK if TRACK >= 0 else 5 if step == "race" else 0
TUNE, TEMPO = [180, 325, 50, 75, 100, 125, 100, 100], 200
PLACE = (226, 91, 14)                   # x, z, radius of the jerk in the recording
os.makedirs(outdir, exist_ok=True)
data = open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "jerk_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, str(FPS)],
               check=True, stdout=subprocess.DEVNULL)
out = open(os.path.join(outdir, "%s_%d_t%d_f%d.txt" % (step, SIZE, TRACK, FPS)), "a", encoding="utf-8")


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def start(g, karts):
    K.set_sizes(g, SIZE)
    S.tuning(g, TUNE)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    g.write(g.gp + 0x2E6C, struct.pack("<2i", TEMPO, 0))
    g.write(g.gp + 0x2D94, b"NEWG")
    g.write(g.gp + 0x2D98, b"STDG")
    g.write(g.gp + P.CHAR_TEMPO_VALUES, struct.pack("<7i", *[TEMPO] * 7))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", TRACK))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(5, TRACK, mode=1)
    return K.cars(g)


def wrap(a):
    return (a + 180) % 360 - 180


class Kart:
    def __init__(self, g, c):
        self.g, self.c = g, c
        self.fr = g.u32(g.u32(c + 0x44) + 0x30)

    def state(self):
        g, c = self.g, self.c
        x, y, z = struct.unpack("<3f", g.read(c + 0x10, 12))
        vx, vy, vz = struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))
        fx, fy, fz = struct.unpack("<3f", g.read(self.fr + 0x10, 12))
        anim = struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0]
        ctl = g.u32(c + 0x1F4)
        thr, brk, steer = struct.unpack("<3f", g.read(ctl + CTL, 12)) if ctl else (0, 0, 0)
        return x, z, math.hypot(vx, vz), math.degrees(math.atan2(fx, fz)), anim, thr, brk, steer, f32(g, c + 0x1E4)


CTL = 0x14                              # the controller: throttle, brake, steering (as ai_race.py)


def race(g):
    cs = start(g, KARTS)
    say("race, size %d (km_size %s), track %d, %d karts, %d FPS" % (SIZE, sorted(set(g.read(K.km(BASE, "km_size"), len(cs)))), TRACK, len(cs), FPS))
    E.take_over(g, 0)
    ks = [Kart(g, c) for c in cs]
    hist = [[] for _ in ks]
    n, place = {}, [0, 0, 0]
    worst = []
    t0 = last = g.race_time()
    while last - t0 < SECS:
        now = g.race_time()
        if now == last:
            continue
        last = now
        st = [k.state() for k in ks]
        for i, s in enumerate(st):
            near = min([math.hypot(s[0] - o[0], s[1] - o[1]) for j, o in enumerate(st) if j != i] + [99])
            h = hist[i]
            h.append((now,) + s + (near,))
            while h and h[0][0] < now - 0.12:
                h.pop(0)
            o = h[0]
            if now - o[0] < 0.09:
                continue
            if any(q[5] >= 10 and q[5] not in (12, 13) or q[7] > 0.05 or q[10] < 5 for q in h) or o[3] < 40:
                continue
            if math.hypot(s[0] - o[1], s[1] - o[2]) > 12:
                continue                                     # put back on the road
            dv = (o[3] - s[2]) * 0.1 / (now - o[0])
            lock = abs(s[7]) > 0.8
            turn = wrap(s[3] - o[4])
            key = ("thr" if s[5] > 0.5 else "off", "lock" if lock else "free")
            r = n.setdefault(key, [0, 0, 0, 0.0])
            r[0] += 1
            r[1] += dv > 4
            r[2] += dv > 8
            r[3] += abs(turn)
            if math.hypot(s[0] - PLACE[0], s[1] - PLACE[1]) < PLACE[2]:
                place[0] += 1
                place[1] += dv > 4
                place[2] += dv > 8
            h.clear()                                        # windows do not overlap
    tot = [sum(v[k] for v in n.values()) for k in range(3)]
    say("  windows %d, loss > 4: %.2f %%, loss > 8: %.2f %%" % (tot[0], 100.0 * tot[1] / max(tot[0], 1), 100.0 * tot[2] / max(tot[0], 1)))
    for k, v in sorted(n.items()):
        say("  %s %s: %d windows, loss > 4 %.2f %%, > 8 %.2f %%, mean turn %.1f deg" % (k + (v[0], 100.0 * v[1] / v[0], 100.0 * v[2] / v[0], v[3] / v[0])))
    say("  at the user's place: %d windows, %d with a loss > 4, %d > 8" % tuple(place))
    say("  laps %s" % " ".join("%.1f" % f32(g, c + 0x220) for c in cs))


def lift(g):
    for n in range(4):
        c = start(g, 2)[0]
        k = Kart(g, c)
        rows, t1, last = [], None, None
        side = 1.0 if n % 2 == 0 else -1.0
        t0 = time.time()
        while time.time() - t0 < 25:
            rt = g.race_time()
            if rt == last:
                continue
            last = rt
            s = k.state()
            if t1 is None and s[2] >= 47:
                t1 = rt
            dt = -1 if t1 is None else rt - t1
            g.write(INJECT, struct.pack("<3f", 0.0 if t1 is None else side, 0.0, 1.0 if dt < 0.3 else 0.0))
            if t1 is not None:
                rows.append((dt, s[2], s[3] * side))
                if dt > 0.8:
                    break
        g.write(INJECT, struct.pack("<3f", 0, 0, 0))
        if rows:
            h0, line, want = rows[0][2], [], 0.0
            for dt, v, h in rows:
                if dt >= want:
                    line.append("%.2f:%.0f/%+.0f" % (dt, v, wrap(h - h0)))
                    want += 0.1
            at = lambda t: min(rows, key=lambda r: abs(r[0] - t))
            say("lift, size %d, steer %+d: speed at the lift %.1f, 0.2 s later %.1f, 0.5 s later %.1f | t:speed/turn %s" % (
                SIZE, side, at(0.3)[1], at(0.5)[1], at(0.8)[1], " ".join(line)))
        g.page(0)
        time.sleep(1.0)


T.restore()
g = G.Game(exe)
try:
    globals()[step](g)
finally:
    g.kill()
    T.restore()
