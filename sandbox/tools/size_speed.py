"""Speed and agility by kart size (sandbox; no keyboard, focus or mouse): all sizes must match 100 %.
usage: size_speed.py <build dir> <out file> <sizes, e.g. 100,50,200,200/50 (size/strength)> [--tests go,brake,turn]
  [--tune name|a,..,h] [--speed V] [--char N] [--frames csv]
  [--slide F] [--res F] [--gap D] (try: the chassis friction of the running karts, a factor of the road's
  resistance, the underside of the chassis D x (1 - s) higher)
Player 1 (2 karts on the grid, the tuning class), values written into the test build:
go: full throttle on Aegypten's start straight: speed after 0.5, 1, .. 3 s and at 20, 40, .. 100 units of way
brake: the same to V units/s and all wheels down, then full brake: way and time down to a quarter of V
turn: Moorhuhn X, to V units/s and all wheels down, then full lock with throttle for 1 s: degrees after 0.25 .. 1 s, speed left, way
flat: as go, but off the throttle while the nose is up, until 40 units/s (slow tunings 12) with all wheels down (a wheelie lands
  by chance: it hides the size); then full throttle: speed every 0.2 s, acceleration by speed
"load" = wheel loads / (weight + downforce) on the last 0.5 s: below 1 the chassis carries the rest (it drags).
"""
import math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
PRESETS = {"f1": "360,300,200,100,400,200,350,100", "c250": "215,275,125,100,100,100,100,100",
           "c150": "130,100,100,100,100,100,100,100", "grip": "260,300,300,100,200,100,100,100",
           "down": "260,300,100,100,100,100,800,100", "heavy": "215,300,100,300,200,100,100,100",
           "light": "260,200,100,40,100,100,100,100", "moon": "260,200,200,100,100,100,100,30",
           "jup": "260,300,150,100,100,100,100,250", "nodown": "260,250,200,100,100,100,0,100"}


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


import kart_size_test as K
import stats_test as S
TESTS, TUNE, SPEED = opt("--tests", "go,brake,turn").split(","), opt("--tune", "f1"), opt("--speed", 45.0)
CHAR, FRAMES = opt("--char", 0), opt("--frames", "")
GAP = opt("--gap", 0.0)
SLIDE, RES = opt("--slide", -1.0), opt("--res", -1.0)
PRESETS.update({n.replace(" ", ""): ",".join(map(str, v)) for n, v in __import__("mhk2patch.consts", fromlist=["x"]).TUNE_PRESETS})
build, outfile, sizes = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
from mhk2patch.pe import PE
G, T, P, f32 = K.G, K.T, S.P, K.f32
INJECT = 0x00884F00                     # steer, brake, throttle
VALS = [int(x) for x in PRESETS.get(TUNE, TUNE).split(",")]
FROM = 40 if VALS[0] >= 147 and VALS[1] >= 150 else 12
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "speed_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "170"], check=True, stdout=subprocess.DEVNULL)
NOTE = ""
out = open(outfile, "a")
fr_out = open(FRAMES, "a") if FRAMES else None


def say(s):
    global NOTE
    s, NOTE = s + NOTE, ""
    print(s, flush=True); print(s, file=out, flush=True)


def start(g, size, track):
    s, _, m = size.partition("/")
    v = int(s) | ((int(m) // P.STR_STEP - P.STR_BASE) << 8 if m else 0)
    K.set_sizes(g, v)
    S.tuning(g, VALS)
    g.write(g.gp + 0x58, struct.pack("<i", CHAR))
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(5, track, mode=1)
    cs = K.cars(g)
    if SLIDE >= 0 or GAP:                      # primitive (60h bytes): half sizes +40h, bounce +50h, friction +54h
        h = struct.pack("<f", 0.625 * int(s) / 100)
        n = 0
        for a in K.find_values(g, struct.unpack("<I", h)[0]):
            if abs(f32(g, a + 8) - 0.555 * int(s) / 100) < 1e-5 and abs(f32(g, a + 0x14) - 0.5) < 1e-6:
                if SLIDE >= 0: g.write(a + 0x14, struct.pack("<f", SLIDE))
                if GAP: g.write(a + 4, struct.pack("<f", 0.2 * int(s) / 100 - GAP * (1 - int(s) / 100)))
                n += 1
        if not n: say("chassis box not found")
    if RES >= 0:                        # the track's surfaces (7Ch bytes): "material resistance" +34h
        o = g.u32(0x5E8500); a, b = g.u32(o + 0x44), g.u32(o + 0x48)
        for q in range(a, b, 0x7C): g.write(q + 0x34, struct.pack("<f", f32(g, q + 0x34) * RES))
    b = g.u32(g.u32(g.u32(cs[0] + 0x44) + 0x10) + 4)       # the body: pool, index; mass record 30h bytes
    m = g.u32(g.u32(g.u32(b) + 0x10) + 0x20) + 0x30 * g.u32(b + 4)
    rec = lambda: " ".join("%.4g" % x for x in struct.unpack("<12f", g.read(m, 0x30)))
    if "--dump" in sys.argv: say("mass record %s; contact margin %.6f" % (rec(), f32(g, g.u32(g.u32(b)) + 0xC014)))
    global OTHER
    OTHER = cs[1]
    return cs[0]


def frames(g, c, secs, control, tag):
    """[(t, x, y, z, v, yaw, wheels down, load share)] per frame; control(t, v, rows) -> (steer, brake, throttle) or None to stop."""
    veh = g.u32(c + 0x44); fr = g.u32(veh + 0x30); par = g.u32(veh + 4)
    mass, dc = f32(g, c + 0x60), f32(g, par + 0x1E0)
    rows, last, w0, near, anims = [], -1, time.time(), 99, set()
    while time.time() - w0 < secs + 12:
        t = g.race_time()
        if t == last: continue
        last = t
        if t > secs: break
        x, y, z = struct.unpack("<3f", g.read(c + 0x10, 12))
        vx, vy, vz = struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))
        fx, fy, fz = struct.unpack("<3f", g.read(fr + 0x10, 12))
        w = [struct.unpack("<f", g.read(veh + 0x34 + 0x84 * k + 0x40, 4))[0] for k in range(4)]
        d = sum(struct.unpack("<i", g.read(veh + 0x34 + 0x84 * k + 0x18, 4))[0] != 0 for k in range(4))
        v = math.hypot(vx, vz)
        vf = min(vx * fx + vy * fy + vz * fz, 120 * math.sqrt(VALS[3] / VALS[6]) if VALS[6] else 1e9)
        rows.append((t, x, y, z, v, math.degrees(math.atan2(fx, fz)), d, sum(w) / (mass * 20.4 * VALS[7] / 100 + dc * vf * vf), fy))
        if fr_out: print(tag, *["%.4f" % q for q in rows[-1][:8]], *["%.1f" % q for q in w], "%.4f" % fy, sep=",", file=fr_out)
        ox, oy, oz = struct.unpack("<3f", g.read(OTHER + 0x10, 12))
        near = min(near, math.hypot(x - ox, z - oz))
        anims.add(struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0])
        hit, xf = struct.unpack("<fi", g.read(c + 0x268, 8))
        if hit > 0 and xf & 0xFF: anims.add("X-Feld at way %.0f" % dist(rows[0], rows[-1])) if not any(isinstance(q, str) for q in anims) else None
        ct = control(t, v, rows) if t >= 0.4 else (0, 0, 0)     # the same start in every run
        if ct is None: break
        g.write(INJECT, struct.pack("<3f", *ct))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    global NOTE                         # a run off the line (another kart in the way, the edge of the road) says nothing
    NOTE = " | other kart %.1f, aside %.1f" % (near, max(abs(q[3] - rows[0][3]) for q in rows)) + (
        " | hit by an item: %s" % sorted(map(str, anims)) if 24 in anims or any(isinstance(q, str) for q in anims) else "")
    return rows


def dist(a, b): return math.hypot(a[1] - b[1], a[3] - b[3])


def share(rows, t0):
    q = [r[7] for r in rows if r[0] >= t0]
    return sum(q) / max(len(q), 1)


def go(g, size):
    c = start(g, size, 3)
    r = frames(g, c, 6.0, lambda t, v, rows: (0, 0, 1.0) if dist(rows[0], rows[-1]) < 102 else None, "go,%s,%s" % (TUNE, size))
    at = lambda f: next(("%.1f" % q[4] for q in r if f(q)), "-")
    say("%-6s %-7s go    v at 0.5..3 s: %s | at 20..100 units: %s | load %.2f wheels off %.0f %%" % (
        TUNE, size, " ".join(at(lambda q: q[0] >= 0.5 * k) for k in range(1, 7)),
        " ".join(at(lambda q: dist(q, r[0]) >= 20 * k) for k in range(1, 6)), share(r, r[-1][0] - 0.5), 100 * sum(q[6] < 4 for q in r) / len(r)))


def flat(g, size):
    c = start(g, size, 3); st = {}

    def ctl(t, v, rows):
        if dist(rows[0], rows[-1]) > 98: return None
        if "t" not in st:
            if v >= FROM and rows[-1][6] == 4 and abs(rows[-1][8]) < 0.03: st["t"] = len(rows) - 1
            elif rows[-1][8] > 0.12 or v >= FROM + 5: return (0, 0, 0)
        return (0, 0, 1.0)
    r = frames(g, c, 9.0, ctl, "flat,%s,%s" % (TUNE, size))
    if "t" not in st: return say("%-6s %-7s flat  never level at the start speed" % (TUNE, size))
    q = r[st["t"]:]; marks, acc = [], []
    for x in q:
        if x[0] - q[0][0] >= 0.2 * len(marks): marks.append("%.1f" % x[4])
    for lo in range(10, 120, 10):
        z = [x for x in q if lo <= x[4] < lo + 10]
        if len(z) > 6:
            mt, mv = sum(x[0] for x in z) / len(z), sum(x[4] for x in z) / len(z)
            acc.append("%d: %.0f" % (lo + 5, sum((x[0] - mt) * (x[4] - mv) for x in z) / sum((x[0] - mt) ** 2 for x in z)))
    say("%-6s %-7s flat  every 0.2 s: %s | u/s2 at %s | load %.2f wheels off %.0f %%" % (
        TUNE, size, " ".join(marks), " ".join(acc), share(q, q[-1][0] - 0.3), 100 * sum(x[6] < 4 for x in q) / len(q)))


def level(v, rows, speed):
    """Throttle until the kart has the speed, all wheels down for 0.1 s and the nose level (then None)."""
    q = [r for r in rows if r[0] > rows[-1][0] - 0.1]
    if v >= speed and all(r[6] == 4 and abs(r[8]) < 0.05 for r in q): return None
    return (0, 0, 0) if rows[-1][8] > 0.12 or v >= speed + 2 else (0, 0, 1.0)


def brake(g, size):
    c = start(g, size, 3); st = {}

    def ctl(t, v, rows):
        if "t" not in st:
            ct = level(v, rows, SPEED)
            if ct: return ct if t < 7 else None
            st["t"] = len(rows) - 1
        return (0, 1.0, 0) if v > SPEED / 4 else None
    r = frames(g, c, 12.0, ctl, "brake,%s,%s" % (TUNE, size))
    if "t" not in st: return say("%-6s %-7s brake %.0f u/s not reached (%.1f)" % (TUNE, size, SPEED, max(q[4] for q in r)))
    a, b = r[st["t"]], r[-1]
    say("%-6s %-7s brake %.1f -> %.1f u/s in %.2f s, %.1f units" % (TUNE, size, a[4], b[4], b[0] - a[0], dist(a, b)))


def turn(g, size):
    c = start(g, size, 0); st = {}

    def ctl(t, v, rows):
        if "t" not in st:
            ct = level(v, rows, SPEED)
            if ct: return ct if t < 7 else None
            st["t"] = len(rows) - 1
        return (1.0, 0, 1.0) if t - rows[st["t"]][0] < 1.0 else None
    r = frames(g, c, 9.0, ctl, "turn,%s,%s" % (TUNE, size))
    if "t" not in st: return say("%-6s %-7s turn  %.0f u/s not reached (%.1f)" % (TUNE, size, SPEED, max(q[4] for q in r)))
    q = r[st["t"]:]; deg, marks = 0, []
    for a, b in zip(q, q[1:]):
        deg += (b[5] - a[5] + 180) % 360 - 180
        if b[0] - q[0][0] >= 0.25 * (len(marks) + 1): marks.append("%.0f" % deg)
    say("%-6s %-7s turn  from %.1f u/s: %s deg, %.1f u/s left, %.1f units off, wheels off %.0f %%" % (
        TUNE, size, q[0][4], " ".join(marks), q[-1][4], dist(q[0], q[-1]), 100 * sum(x[6] < 4 for x in q) / len(q)))


T.restore()
g = G.Game(exe)
try:
    for test in TESTS:
        for size in sizes:
            {"go": go, "flat": flat, "brake": brake, "turn": turn}[test](g, size)
            g.page(0); time.sleep(1.0)
finally:
    g.kill()
    T.restore()
