"""The invisible water of Sumpf (payload/water.py, #41 point 4): how often a kart is put back on the
road at the low bridge and in the shortcut, with the mesh as the game has it and lowered
(sandbox; no keyboard, focus or mouse).

usage: water_test.py <build dir> <out dir> <step> [size] [--off] [--karts N] [--secs S] [--track N] [--du N]
  --small: every character at 50 % but Schneemann (size), so small karts meet the lowered water
  --raise X0,X1,Z0,Z1: the mesh there back to the game's height (in memory), the rest lowered
  --du N: player 1's kart at N %, the others at size
  --off: the call at WATER_SITE as in the game, so the same build races with the game's water.
  race: a championship race with every kart at size (0 = the sizes of kart_size_test.MIX), the
    tuning and the pace of the race where the user saw it; player 1 computer-driven. Per spot the
    karts that crossed it and those that "fell" (car state 15), every fall, and karts that
    stayed under the game's water for over 1 s without a fall.
  mesh: the heights of the mesh in the game's memory: races at 200, 100, 200, 50 % and a time trial
    (the mesh must not sink twice, and not stay low).
  drop: karts that come near a place of PLACES are set down there, standing, 0.6 above the road over
    the water or the open water beside it: how many fell (state 15) within 1.5 s (2.5 s in open water), did not
    or left it.
"""
import math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import stats_test as S
import e2e_race as E
from mhk2patch.pe import PE
G, T, P, f32 = K.G, K.T, S.P, K.f32


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


DU, RAISE = opt("--du", 0), opt("--raise", "")
SMALL = "--small" in sys.argv
KARTS, SECS, TRACK = opt("--karts", 25), opt("--secs", 150.0), opt("--track", 7)
OFF = "--off" in sys.argv
argv = [a for a in sys.argv[1:] if a not in ("--off", "--small")]
build, outdir, step = argv[:3]
SIZE = int(argv[3]) if len(argv) > 3 else 200
TUNE, TEMPO = [180, 325, 50, 75, 100, 125, 100, 100], 200
SPOTS = {"bridge": (-385, -335, -65, -10), "shortcut": (-196, -164, 180, 216)}   # x, x, z, z
# (name, x, z, the surface there with the V1.0 data, the place along the path): road where the water is 0.1 to 0.2 under it, open water
PLACES = (("road bridge", -357, -45, 0.98, 0.4136), ("road bridge 2", -355, -41, 0.99, 0.4136),
          ("road shortcut", -180, 198, 1.63, 0.617), ("road shortcut 2", -180, 202, 1.64, 0.617),
          ("road start", 174, 8, 1.94, 0.0286),
          ("water deep 1", -309, 70, 2.42, 0.50), ("water deep 2", -273, 142, 1.87, 0.54),
          ("water deep 3", -228, -68, 4.02, 0.35), ("water 0.41 deep", 150, 271, 3.05, 0.88),
          ("water 0.42 deep", -132, 175, 1.89, 0.64), ("water 0.25 deep", -135, 220, 1.81, 0.63),
          ("water 0.22 deep", -384, -47, 1.02, 0.42))
os.makedirs(outdir, exist_ok=True)
data = bytearray(open(os.path.join(build, "MHK2-XXL.exe"), "rb").read())
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "water_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
if OFF:
    d = bytearray(open(exe, "rb").read())
    off = P.WATER_SITE - P.IMAGE_BASE               # .text: the file offset is the rva
    assert d[off] == 0xE8 and d[off - 1] == 0x52
    d[off + 1:off + 5] = struct.pack("<i", P.EDGE_FLAGS - P.WATER_SITE - 5)
    open(exe, "wb").write(d)
tag = os.environ.get("TAG", "") + "%s_%s%s%s" % (step, SIZE, "_du%d" % DU if DU else "", "_off" if OFF else "_small" if SMALL else "_raise" if RAISE else "")
out = open(os.path.join(outdir, tag + ".txt"), "w", encoding="utf-8")


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def vec(g, a):
    return struct.unpack("<3f", g.read(a, 12))


def start(g, size, karts, mode=1, cls=5):
    K.set_sizes(g, size)
    if SMALL:
        g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *[size if c == 4 else 50 for c in range(8)]))
    if DU:
        g.write(g.gp + P.SIZE_DU_VALUE, struct.pack("<i", DU))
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
    g.start_time_trial(cls, TRACK, mode=mode)
    time.sleep(0.3)
    if RAISE:
        x0, x1, z0, z1 = [float(v) for v in RAISE.split(",")]
        for at, v in vertices(g):
            if x0 <= v[0] <= x1 and z0 <= v[2] <= z1:
                g.write(at + 4, struct.pack("<f", v[1] + P.WATER_LOW))
    return K.cars(g)


def vertices(g):
    """(address, (x, y, z)) of every vertex of the meshes of collision_drop"""
    tr = g.u32(0x5E8500)
    for o in range(g.u32(tr + 0x98), g.u32(tr + 0x9C), 4):
        geo = g.u32(g.u32(g.u32(o) + 0x40) + 0x18)
        n, at = g.u32(geo + 0x14), g.u32(g.u32(geo + 0x5C) + 0x14)
        for k, v in enumerate(struct.iter_unpack("<3f", g.read(at, 12 * n))):
            yield at + 12 * k, v


def water_ys(g):
    """Every vertex height of the meshes of collision_drop (the Track object's list +98h)."""
    return [v[1] for _, v in vertices(g)]


def spot(p):
    for name, (x0, x1, z0, z1) in SPOTS.items():
        if x0 <= p[0] <= x1 and z0 <= p[2] <= z1:
            return name
    return "elsewhere"


def race(g):
    cs = start(g, SIZE, KARTS)
    sizes = list(g.read(K.km(BASE, "km_size"), len(cs)))
    ys = water_ys(g)
    say("race, size %s, water %s: %d karts, sizes %s, mesh %.3f .. %.3f" % (
        SIZE or "mix", "as in the game" if OFF else "lowered", len(cs), sorted(set(sizes)), min(ys), max(ys)))
    E.take_over(g, 0)
    st = [dict(anim=0, spot="elsewhere", under=0.0, wet=False) for _ in cs]
    count = {}
    falls, long_under = [], []
    t0 = last = g.race_time()
    shot = False
    while last - t0 < SECS:
        now = g.race_time()
        for k, c in enumerate(cs):
            s = st[k]
            p = vec(g, c + 0x10)
            anim = struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0]
            where = spot(p)
            key = (where, sizes[k])
            n = count.setdefault(key, [0, 0])
            if where != s["spot"] and where != "elsewhere":
                n[0] += 1
            s["spot"] = where
            if anim == 15 and s["anim"] != 15:
                n[1] += 1
                falls.append((now, k, sizes[k], where) + p)
            s["anim"] = anim
            # in the ponds of the two spots, below the road: centre under the game's water + 0.1
            wet = where != "elsewhere" and anim not in (15, 20) and p[1] < (0.75 if where == "bridge" else 0.7)
            s["under"] = s["under"] + now - last if wet else 0.0
            if s["under"] > 1.0 and not s["wet"]:
                long_under.append((now, k, sizes[k], where) + p)
            s["wet"] = s["under"] > 1.0
        if not shot and (st[0]['spot'] == 'bridge' or now - t0 > SECS - 2):
            g.shot(os.path.join(outdir, tag + ".png"))
            shot = True
        last = now
        time.sleep(0.02)
    for key in sorted(count):
        if key[0] != "elsewhere":
            say("  %-9s size %3d: %3d times a kart came there, %3d fell" % (key + tuple(count[key])))
    say("  elsewhere: %d fell" % sum(n[1] for k, n in count.items() if k[0] == "elsewhere"))
    say("  laps %s" % " ".join("%.1f" % f32(g, c + 0x220) for c in cs))
    for what, rows in (("fell", falls), ("over 1 s under the water without a fall", long_under)):
        for r in rows:
            say("  %s: %.1f s kart %d (%d %%) %s at %.1f %.2f %.1f" % ((what,) + r))


def mesh(g):
    ys0 = None
    for size, mode, cls in ((200, 1, 5), (100, 1, 5), (200, 1, 5), (110, 1, 1), (50, 1, 5), (200, 0, 1), (200, 1, 2)):
        start(g, size, 7, mode, cls)
        ys = water_ys(g)
        say("mode %d class %d size %3d: km_szon %d, %d vertices, %.3f .. %.3f, sum %.3f" % (
            mode, cls, size, g.u32(K.km(BASE, "km_szon")), len(ys), min(ys), max(ys), sum(ys)))
        g.page(0)
        time.sleep(1.5)


def drop(g):
    import topspeed as TS
    cs = start(g, SIZE, KARTS)
    sizes = list(g.read(K.km(BASE, "km_size"), len(cs)))
    ys = water_ys(g)
    say("drop, karts of %s %%, water %s: mesh %.3f .. %.3f" % (sorted(set(sizes)), "as in the game" if OFF else "lowered", min(ys), max(ys)))
    E.take_over(g, 0)
    anim = lambda c: struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0]
    res, busy, free = {}, {}, {}
    t0, pics = g.race_time(), set()
    while g.race_time() - t0 < SECS:
        now = g.race_time()
        for k, c in enumerate(cs):
            if k in busy:
                n, t, x, z, y = busy[k]
                p, a = vec(g, c + 0x10), anim(c)
                water = PLACES[n][0].startswith("water")          # there: wait for the fall, wherever it rolls
                last = 2.5 if water else 1.5
                if a == 15 or now - t > last or a == 20 or not water and now - t > 0.1 and math.hypot(p[0] - x, p[2] - z) > 5:
                    what = "fell" if a == 15 else "reset" if a == 20 else "no fall" if now - t > last else "left"
                    r = res.setdefault((PLACES[n][0], sizes[k]), {})
                    r.setdefault(what, []).append(round(now - t, 2))
                    if k == 0 and PLACES[n][0] not in pics:
                        pics.add(PLACES[n][0])
                        g.shot(os.path.join(outdir, "%s_%s.png" % (tag, PLACES[n][0].replace(" ", "_"))))
                    del busy[k]
                    free[k] = now + 4.0
                continue
            if now < free.get(k, 3.0) or anim(c) in (15, 20):
                continue
            prog = f32(g, c + 0x224) % 1.0
            near = [n for n, q in enumerate(PLACES) if abs(q[4] - prog) < 0.012 and not any(b[0] == n for b in busy.values())]
            if not near:
                continue
            n = min(near, key=lambda n: sum(len(v) for v in res.get((PLACES[n][0], sizes[k]), {}).values()))
            _, x, z, y, _ = PLACES[n]
            body = g.u32(g.u32(g.u32(c + 0x44) + 0x10) + 4)           # as topspeed.py
            try:
                at = TS.find_pos(g.h, body, vec(g, c + 0x10))
            except (SystemExit, OSError):
                continue
            vel = TS.find_vel(g.h, at, vec(g, c + P.CAR_VELOCITY))
            if not vel:
                continue
            g.write(vel, bytes(12))
            g.write(at, struct.pack("<3f", x, y + 0.285 * sizes[k] / 100 + 0.6, z))
            busy[k] = (n, now, x, z, y)
        time.sleep(0.005)
    for n, q in enumerate(PLACES):
        for size in sorted(set(sizes)):
            r = res.get((q[0], size))
            if r:
                say("  %-16s size %3d: %s" % (q[0], size, "; ".join("%s %d (after %s s)" % (w, len(v), " ".join("%.2f" % a for a in v[:8])) for w, v in sorted(r.items()))))


g = None
T.restore()
g = G.Game(exe)
try:
    globals()[step](g)
finally:
    g.kill()
    T.restore()
