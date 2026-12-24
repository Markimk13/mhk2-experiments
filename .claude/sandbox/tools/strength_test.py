"""The column "Stärke" of "Fahrer" (1.14, #41): a kart alone drives the same at any strength, a strong kart
pushes a weak one away (sandbox; no keyboard, focus or mouse).

usage: strength_test.py <build dir> <out dir> [part ...] [--sets S:T,S:T,...] [--hits A:B,A:B,...] [--reps N]
                        [--cls N] [--speed V] [--secs S]

sets: "Größe":"Stärke" in percent of player 1's kart, Stärke 0 = "wie Größe" (default 100:0,100:50,100:200).
A championship race of 2 karts on Ägypten, whose start straight runs along -x. Parts (default: all but mix):
- pick: the size and the mass of every kart, each character another pair: a championship race with 7 and with 50
  karts, of two players, with "Pro Fahrer" off, a time trial, a duel (there all 100)
- mix: 50 karts for --secs, each character another pair, then all 100: laps per pair, flips, resets, speeds over 150
- values: the values of the Car the size and the strength scale, and km_size / km_str
- start: full throttle without steering: the height at rest, the speed at 0.5 .. 3 s and after 90 units
- steer: full steering at 30 units/s for 0.6 s (then the kart is at the edge of the road): turn rate and path radius from 0.2 s on
- drive: the computer drives player 1 for --secs (default 45): top speed, laps, the share of samples with the
  front wheels in the air, without items (the other kart is slow, "Tempo" 0)
- crash: hits (default 100:100,200:50,50:200,200:100,50:100), the strengths of the two karts, both of "Größe"
  100: player 1 runs into the back of the standing computer kart at --speed (default 25), --reps times (3);
  the speed each of them gains or loses in the hit
The planner's address of the build (build_check prints it): E2E_PLANNERS, default 8D9000."""
import math
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K  # noqa: E402
import topspeed as TS  # noqa: E402

G, T, P, E, f32 = K.G, K.T, K.P, K.E, K.f32
INJECT = 0x00884F00                             # steer, brake, throttle (player controller of the test build)
argv = sys.argv[1:]


def opt(name, default):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


pairs = lambda s: [tuple(int(x) for x in p.split(":")) for p in s.split(",")]
SETS = pairs(opt("--sets", "100:0,100:50,100:200"))
HITS = pairs(opt("--hits", "100:100,200:50,50:200,200:100,50:100"))
REPS, CLS = int(opt("--reps", 3)), int(opt("--cls", 4))
SPEED, SECS = float(opt("--speed", 25)), float(opt("--secs", 45))
BASE = int(os.environ.setdefault("E2E_PLANNERS", "8D9000"), 16)
build, outdir = argv[0], argv[1]
PARTS = argv[2:] or ["pick", "values", "start", "steer", "drive", "crash"]
NEW = hasattr(P, "char_size_pack")
vec = lambda g, a: struct.unpack("<3f", g.read(a, 12))
norm = lambda v: math.sqrt(sum(x * x for x in v))


def pack(size, strength):
    return P.char_size_pack(size, strength) if strength else size


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def race(g, du, others=(100, 0)):
    K.set_sizes(g, 100)
    g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *[pack(*others)] * 7, pack(*du)))
    g.write(g.gp + P.CHAR_TEMPO_VALUES, struct.pack("<7i", *[0] * 7))
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", 3))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(INJECT, bytes(12))
    g.start_time_trial(CLS, 3, mode=1)
    return K.cars(g)


def leave(g):
    g.write(INJECT, bytes(12))
    g.page(0)
    time.sleep(1.5)


def name(s):
    return "Größe %d Stärke %s" % (s[0], s[1] or "wie Größe")


def pick(g, _=None):
    """Which kart gets which size and mass: every character and "Du" another pair (model.kart_size, kart_strength)."""
    from mhk2patch import model
    sizes = [pack(*v) for v in ((50, 0), (80, 200), (120, 50), (150, 0), (200, 100), (70, 60), (100, 190), (130, 90))]
    base = {}                                                   # the characters' own masses, read with "Pro Fahrer" off
    for what, mode, karts, on in (("Pro Fahrer off", 1, 7, 0), ("championship", 1, 7, 1), ("50 karts", 1, 50, 1),
                                  ("championship of two", 3, 7, 1), ("time trial", 0, 7, 1), ("duel", 2, 7, 1)):
        K.set_sizes(g, 100)
        g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *sizes))
        g.write(g.gp + P.PERCHAR_VALUE, struct.pack("<i", on))
        g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
        g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
        for i in range(4):
            g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", 3))
        g.write(g.gp + 0x48, struct.pack("<i", 0))
        g.start_time_trial(CLS, 3, mode=mode)
        cs = K.cars(g)
        got = [(a, b, round(100 * f32(g, c + 0x60) / base.setdefault(
            g.u32(c + P.CAR_CHAR), f32(g, c + 0x60)))) for a, b, c in
               zip(g.read(K.km(BASE_KM, "km_size"), len(cs)), g.read(K.km(BASE_KM, "km_str"), len(cs)), cs)]
        count = on and mode in (1, 3)
        humans = 2 if mode in (2, 3) else 1
        want = []
        for k, c in enumerate(cs):
            v = sizes[7] if k < humans else sizes[g.u32(c + P.CAR_CHAR)]
            a, b = P.char_size_split(v) if count else (100, 0)
            want.append((a, b or a, b or a))
        say("%s %s: %d karts, (Größe, Stärke, mass in %%) %s%s" % ("ok  " if got == want else "FAIL", what, len(cs),
            got[:9], "" if got == want else " want %s" % want[:9]))
        leave(g)


def mix(g, s=None):
    """A race of 50 karts for --secs, each character another pair (s: all of them this pair): flips, resets, blow-ups."""
    sizes = [pack(*v) for v in ([s] * 8 if s else [(50, 200), (200, 50), (100, 200), (100, 50), (200, 0), (50, 0), (150, 80), (100, 0)])]
    K.set_sizes(g, 100)
    g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *sizes))
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 50))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", 3))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.start_time_trial(CLS, 3, mode=1)
    cs = K.cars(g)
    E.take_over(g, 0)
    st = {c: dict(flips=0, resets=0, blow=0, up=False, anim=0, lap0=f32(g, c + 0x220)) for c in cs}
    while g.race_time() < SECS:
        for c in cs:
            q, anim = st[c], g.u32(c + P.CAR_ANIM)
            up = f32(g, g.u32(g.u32(c + 0x44) + 0x30) + 0x24) < 0
            q["flips"] += up and not q["up"]
            q["resets"] += anim == 20 and q["anim"] != 20
            q["blow"] += norm(vec(g, c + P.CAR_VELOCITY)) > 150
            q["up"], q["anim"] = up, anim
        time.sleep(0.02)
    say("50 karts, %s, %.0f s: flips %d, resets %d, samples over 150 units/s %d" % ("mixed" if not s else name(s), SECS,
        *[sum(q[k] for q in st.values()) for k in ("flips", "resets", "blow")]))
    for v in sorted(set(sizes)):
        ks = [c for k, c in enumerate(cs) if sizes[7 if k == 0 else g.u32(c + P.CAR_CHAR)] == v]
        if ks:
            say("    %s: %d karts, laps %.3f, flips %d, resets %d" % (name(P.char_size_split(v) if NEW else (v, 0)), len(ks),
                sum(f32(g, c + 0x220) - st[c]["lap0"] for c in ks) / len(ks), *[sum(st[c][k] for c in ks) for k in ("flips", "resets")]))
    g.shot(os.path.join(outdir, "mix.png"))
    leave(g)


def values(g, s):
    c = race(g, s)[0]
    got = []
    for off, *_ in P.KSIZE_SCALED:
        ind = isinstance(off, tuple)
        got.append(f32(g, g.u32(c + off[0]) + off[1]) if ind else f32(g, c + off))
    km = [g.read(K.km(BASE_KM, n), 2).hex(" ") for n in ("km_size", "km_str") if any(n == f for f, _ in P.KART_MEM)] if BASE_KM else ""
    say("%s: mass %.3f, scaled values %s %s" % (name(s), f32(g, c + 0x60), " ".join("%.6g" % v for v in got), km))
    leave(g)


def start(g, s):
    c = race(g, s)[0]
    rest = vec(g, c + 0x10)
    marks, nxt, last, far = [], 0.5, (0.0, 0.0), None
    while nxt < 3.01 or far is None:
        g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))          # (the race start takes the inputs back)
        rt, v, p = g.race_time(), norm(vec(g, c + P.CAR_VELOCITY)), vec(g, c + 0x10)
        if rt == last[0]:
            continue
        if rt >= nxt and nxt < 3.01:                            # between the two samples around the mark
            marks.append("%.2f" % (last[1] + (v - last[1]) * (nxt - last[0]) / max(rt - last[0], 1e-6)))
            nxt += 0.5
        if far is None and (abs(p[0] - rest[0]) >= 90 or rt > 8):
            far = v
        last = (rt, v)
    say("%s: height at rest %.3f, speed every 0.5 s: %s, after 90 units %.2f" % (name(s), rest[1], " ".join(marks), far))
    leave(g)


def steer(g, s):
    c = race(g, s)[0]
    t0, rows, last = None, [], None
    while t0 is None or last - t0 < 0.6:
        rt = g.race_time()
        if rt == last:
            continue
        last = rt
        vx, _, vz = vec(g, c + P.CAR_VELOCITY)
        v = math.hypot(vx, vz)
        if t0 is None and v >= 30:
            t0, first = rt, v
        g.write(INJECT, struct.pack("<3f", 0.0 if t0 is None else 1.0, 0.0, 1.0 if v < 30 else 0.0))
        if t0 is not None:
            fr = g.u32(g.u32(c + 0x44) + 0x30)
            fx, _, fz = vec(g, fr + 0x10)
            rows.append((rt, v, math.atan2(fx, fz), math.atan2(vx, vz)))
    ang = lambda d: abs((d + math.pi) % (2 * math.pi) - math.pi)
    mid = [min(rows, key=lambda r: abs(r[0] - t0 - 0.1 * k)) for k in range(7)]
    trace = " ".join("%.0f" % math.degrees(ang(q[2] - p[2]) / max(q[0] - p[0], 1e-6)) for p, q in zip(mid, mid[1:]))
    rows = [r for r in rows if r[0] - t0 >= 0.2]
    dt = rows[-1][0] - rows[0][0]
    turn = [abs((rows[-1][k] - rows[0][k] + math.pi) % (2 * math.pi) - math.pi) / dt for k in (2, 3)]
    vm = sum(r[1] for r in rows) / len(rows)
    say("%s: full lock at 30: body turns %.1f deg/s, path radius %.2f; from %.2f units/s, deg/s per 0.1 s: %s" %
        (name(s), math.degrees(turn[0]), vm / turn[1], first, trace))
    leave(g)


def drive(g, s):
    c = race(g, s)[0]
    E.take_over(g, 0)
    veh = g.u32(c + 0x44)
    top, n, up, lap0 = 0.0, 0, 0, f32(g, c + 0x220)
    marks, crashes, anim0 = {}, [], 0                           # time and speed at every 0.02 laps; crash animations, resets
    while g.race_time() < SECS:
        v = norm(vec(g, c + P.CAR_VELOCITY))
        top = max(top, v)
        lap, anim = f32(g, c + 0x220), g.u32(c + P.CAR_ANIM)
        marks.setdefault(int(lap / 0.02), "%.1f/%.0f" % (g.race_time(), v))
        if anim != anim0 and anim in (15, 16, 17, 18, 19, 20):
            crashes.append("%d at %.3f" % (anim, lap))
        anim0 = anim
        g.write(c + P.CAR_POWERUP, struct.pack("<i", -1))       # no item: a Turbodose is faster than the kart
        ct = [g.u32(veh + 0x34 + 0x84 * k + 0x18) for k in range(4)]
        n, up = n + 1, up + (not (ct[0] or ct[1]))
        time.sleep(0.01)
    say("%s: %.0f s driven by the computer: top speed %.2f, laps %.3f, front wheels off %.1f %%" %
        (name(s), SECS, top, f32(g, c + 0x220) - lap0, 100.0 * up / n))
    say("    " + " ".join("%.2f:%s" % (0.02 * k, m) for k, m in sorted(marks.items())) + " | " + ", ".join(crashes))
    leave(g)


def crash(g, a, b):
    res = []
    for rep in range(REPS):
        ca, cb = race(g, (100, a), (100, b))[:2]
        g.write(INJECT, bytes(12))
        time.sleep(0.2)
        while g.race_time() < 0.5:                              # both roll straight on
            time.sleep(0.005)
        at = {}
        for c in (ca, cb):
            body = g.u32(g.u32(g.u32(c + 0x44) + 0x10) + 4)
            for _ in range(50):
                pos = TS.find_pos(g.h, body, vec(g, c + 0x10))
                v = vec(g, c + P.CAR_VELOCITY)
                vel = TS.find_vel(g.h, pos, v) if norm(v) > 0.5 else None
                if vel:
                    break
                g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))  # it stands: some speed to find it by
                time.sleep(0.05)
            at[c] = (pos, vel)
        g.write(INJECT, bytes(12))
        z, y = vec(g, cb + 0x10)[2], 0.05 + max(vec(g, ca + 0x10)[1], vec(g, cb + 0x10)[1])
        for c, x, v in ((cb, 66.0, 0.0), (ca, 72.0, -SPEED)):
            _, yy, _ = vec(g, at[c][0])
            g.write(at[c][1], struct.pack("<3f", v, 0, 0))
            g.write(at[c][0], struct.pack("<3f", x, yy, z))
        t0, rows, last = g.race_time(), [], None
        while (last or t0) - t0 < 1.0:
            rt = g.race_time()
            if rt != last:
                last = rt
                rows.append((rt - t0, vec(g, ca + P.CAR_VELOCITY)[0], vec(g, cb + P.CAR_VELOCITY)[0],
                             vec(g, ca + 0x10), vec(g, cb + 0x10)))
        if rep == 0:
            g.shot(os.path.join(outdir, "crash_%d_%d.png" % (a, b)))
        # the hit: the first frame in which the standing kart gains 2 units/s at once
        i = next((i for i in range(3, len(rows)) if rows[i][2] - rows[i - 1][2] < -2), None)
        if i is None:
            say("  no hit: %s" % " ".join("%.2f:%.1f/%.1f (%.1f %.1f %.1f)/(%.1f %.1f %.1f)" % (r[:3] + r[3] + r[4]) for r in rows[::6]))
        else:
            j = min(i + 3, len(rows) - 1)
            res.append((rows[i - 1][1], rows[j][1] - rows[i - 1][1], rows[j][2] - rows[i - 1][2]))
        leave(g)
    if res:
        m = [sum(r[k] for r in res) / len(res) for k in range(3)]
        say("Stärke %3d hits a standing kart of Stärke %3d at %.1f: it loses %.1f, the other gains %.1f (ratio %.2f, masses %.2f) | %s" %
            (a, b, -m[0], m[1], -m[2], -m[1] / m[2], b / a, "; ".join("%.1f / %.1f" % (r[1], -r[2]) for r in res)))


os.makedirs(outdir, exist_ok=True)
out = open(os.path.join(outdir, "strength.txt"), "a", encoding="utf-8")
exe = os.path.join(T.GAME, "ks_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
from mhk2patch.pe import PE  # noqa: E402
BASE_KM = 0x400000 + next(r for n, r, *_ in PE(open(exe, "rb").read()).sections() if n.rstrip(b"\0") == P.KART_SECTION)
T.restore()
g = G.Game(exe)
say("== %s, class %d" % (os.path.basename(os.path.normpath(build)), CLS))
try:
    for part in PARTS:
        if part == "pick":
            pick(g)
        elif part == "mix":
            mix(g)
            mix(g, (100, 0))
        elif part == "crash":
            for a, b in HITS:
                crash(g, a, b)
        else:
            for s in SETS:
                globals()[part](g, s)
finally:
    g.kill()
    T.restore()
