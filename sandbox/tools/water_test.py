"""The invisible water of Sumpf (payload/water.py, #41 point 4): how often a kart is put back on the
road at the low bridge and in the shortcut, with the mesh as the game has it and lowered
(sandbox; no keyboard, focus or mouse).

usage: water_test.py <build dir> <out dir> <step> [size] [--off] [--karts N] [--secs S] [--track N] [--du N] [--mode N]
  --small: every character at 50 % but Schneemann (size), so small karts meet the lowered water
  --raise X0,X1,Z0,Z1: the mesh there back to the game's height (in memory), the rest lowered
  --du N: player 1's kart at N %, the others at size
  --tune A,..,H: these eight tuning values (default: the user's race of 2026-12-17)
  --cls N: the class (default 5)
  --boost: only Turbodose and Blaulicht from the boxes, every one special, with "Schub" 400 %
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
    --track 5 (Bergwerk) and 1 (Winter) have places of their own.
  dash (--track 5): karts are set in front of the place at 100 to 500 km/h, level or landing: fell or through.
    --mode 0 (time trial) or 4 (a random challenge on the track, from the menu): player 1's kart
    alone, a new game for each race until --secs of race time are over.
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
TUNED, CLS = opt("--tune", "180,325,50,75,100,125,100,100"), opt("--cls", 5)
TRACE = "--trace" in sys.argv
BOOST = "--boost" in sys.argv
SMALL = "--small" in sys.argv
KARTS, SECS, TRACK = opt("--karts", 25), opt("--secs", 150.0), opt("--track", 7)
MODE = opt("--mode", 1)
OFF = "--off" in sys.argv
argv = [a for a in sys.argv[1:] if a not in ("--off", "--small", "--boost", "--trace")]
build, outdir, step = argv[:3]
SIZE = int(argv[3]) if len(argv) > 3 else 200
TUNE, TEMPO = [int(v) for v in TUNED.split(",")], 200
SPOTS = {"bridge": (-385, -335, -65, -10), "shortcut": (-196, -164, 180, 216)}   # x, x, z, z
# (name, x, z, the surface there with the V1.0 data, the place along the path): road where the water is 0.1 to 0.2 under it, open water
PLACES = (("road bridge", -357, -45, 0.98, 0.4136), ("road bridge 2", -355, -41, 0.99, 0.4136),
          ("road shortcut", -180, 198, 1.63, 0.617), ("road shortcut 2", -180, 202, 1.64, 0.617),
          ("road start", 174, 8, 1.94, 0.0286),
          ("water deep 1", -309, 70, 2.42, 0.50), ("water deep 2", -273, 142, 1.87, 0.54),
          ("water deep 3", -228, -68, 4.02, 0.35), ("water 0.41 deep", 150, 271, 3.05, 0.88),
          ("water 0.42 deep", -132, 175, 1.89, 0.64), ("water 0.25 deep", -135, 220, 1.81, 0.63),
          ("water 0.22 deep", -384, -47, 1.02, 0.42))
if TRACK == 5:                                          # Bergwerk: the foot of the wooden ramp, open water
    SPOTS = {"ramp": (183, 212, -75, -50)}
    PLACES = (("road ramp", 191, -63, 0.10, 0.5617), ("road ramp 2", 193, -64, 0.17, 0.5625),
              ("water 1.7 deep", 220, -53, -0.01, 0.5747), ("water 3.8 deep", 208, -53, -0.01, 0.5755),
              ("water 2.5 deep", 84, -237, 3.67, 0.4798), ("water 1.4 deep", -228, 139, 6.24, 0.0605),
              ("water 0.3 deep", 202, -55, -0.01, 0.5644))
elif TRACK == 1:                                        # Winter: the pond
    SPOTS = {"pond": (-182, -148, -10, 16)}
    PLACES = (("water 2.0 deep", -164, -1, 6.86, 0.2642), ("water 1.9 deep", -167, 5, 6.79, 0.2671),
              ("water 0.7 deep", -29, 164, 2.11, 0.0665), ("water 0.9 deep", -13, 161, 2.60, 0.0623))
DASH = {5: ((185.7, 0.0, -65.5), (0.845, 0.0, 0.535), 0.560)}    # track: on the road in front of the place, direction, path
os.makedirs(outdir, exist_ok=True)
data = bytearray(open(os.path.join(build, "MHK2-XXL.exe"), "rb").read())
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "water_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
if OFF:
    d = bytearray(open(exe, "rb").read())
    for site in (P.WATER_SITE, getattr(P, "PLANE_SITE", 0)):
        if site:
            off = site - P.IMAGE_BASE               # .text: the file offset is the rva
            assert d[off] == 0xE8 and d[off - 1] == 0x52
            d[off + 1:off + 5] = struct.pack("<i", P.EDGE_FLAGS - site - 5)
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
    cells = list(P.item_std_values())
    if BOOST:
        for k, (col, item) in enumerate(P.ITEM_CELLS):
            fast = item in (P.PU_TURBO, P.PU_BLUE)
            if col in (0, 1):                               # "Anteil", "Spezial"
                cells[k] = 100 if fast else 0
            elif col == P.ITEM_COL_PUSH and fast:
                cells[k] = P.item_from_pct((col, item), 400)
    g.write(g.gp + P.ITEM_RESPAWN_VALUE, struct.pack("<2i", 10 if BOOST else 30, 0))
    g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))
    g.write(g.gp + P.ITEM_PERITEM_VALUE, struct.pack("<i", int(BOOST)))
    g.write(g.gp + P.ITEM_CELL_VALUES, struct.pack("<%di" % len(cells), *cells))
    g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    g.write(g.gp + 0x2E6C, struct.pack("<2i", TEMPO, 0))
    g.write(g.gp + 0x2D94, b"NEWG")
    g.write(g.gp + 0x2D98, b"STDG")
    g.write(g.gp + P.CHAR_TEMPO_VALUES, struct.pack("<7i", *[TEMPO] * 7))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", TRACK))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    if mode == 4:
        challenge(g)
    else:
        g.start_time_trial(cls, TRACK, mode=mode)
    time.sleep(0.3)
    if RAISE:
        x0, x1, z0, z1 = [float(v) for v in RAISE.split(",")]
        for at, v in vertices(g):
            if x0 <= v[0] <= x1 and z0 <= v[2] <= z1:
                g.write(at + 4, struct.pack("<f", v[1] + P.WATER_LOW))
    return K.cars(g)


def challenge(g):
    """A random challenge on TRACK, from the menu as a player starts it (draws until the track fits)."""
    import challenge_flow as F
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    F.press(g, P.MODE_ITEM_CH)
    for _ in range(80):
        F.draw(g, P.CH_ITEM_RANDOM, wait=0.3)
        if F.i32(g, g.gp + 0x20) == TRACK:
            break
    else:
        raise SystemExit("no challenge on track %d in 80 draws" % TRACK)
    n0 = g.init_count()
    F.press(g, P.CH_ITEM_NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 or g.race_time() <= 0.0:
        assert time.time() - t0 < 90, "the challenge did not start"
        time.sleep(0.2)


def vertices(g, at=0x98):
    """(address, (x, y, z)) of every vertex of the meshes of collision_drop (+88h: collision_border)"""
    tr = g.u32(0x5E8500)
    for o in range(g.u32(tr + at), g.u32(tr + at + 4), 4):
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
    cs = start(g, SIZE, KARTS, cls=CLS)
    sizes = K.kart_sizes(g, BASE, len(cs))
    ys = water_ys(g)
    say("race, class %d, tuning %s," % (CLS, TUNE if CLS == 5 else "-"))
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
            n = count.setdefault(key, [0, 0, 0])
            if where != s["spot"] and where != "elsewhere":
                n[0] += 1
            s["spot"] = where
            if anim == 15 and s["anim"] != 15:
                n[1] += 1
                falls.append((now, k, sizes[k], where) + p)
            state = g.u32(c + P.CAR_ANIM)
            if state == 20 and s["anim"] not in (15, 20):       # collision_border (kind 4): no fall first
                was = s.get("p", p)
                n = count.setdefault((spot(was), sizes[k]), [0, 0, 0])
                n[2] += 1
                if spot(was) != "elsewhere" or n[2] <= 10:
                    falls.append((now, k, sizes[k], "put back at once, " + spot(was)) + was)
            s["anim"], s["p"] = anim, p
            # in the ponds of the two spots, below the road: centre under the game's water + 0.1
            wet = TRACK == 7 and where != "elsewhere" and anim not in (15, 20) and p[1] < (0.75 if where == "bridge" else 0.7)
            s["under"] = s["under"] + now - last if wet else 0.0
            if s["under"] > 1.0 and not s["wet"]:
                long_under.append((now, k, sizes[k], where) + p)
            s["wet"] = s["under"] > 1.0
        if not shot and (st[0]['spot'] in ('bridge', 'ramp', 'pond') or now - t0 > SECS - 2):
            g.shot(os.path.join(outdir, tag + ".png"))
            shot = True
        last = now
        time.sleep(0.02)
    for key in sorted(count):
        if key[0] != "elsewhere":
            say("  %-9s size %3d: %3d times a kart came there, %3d fell, %3d put back at once" % (key + tuple(count[key])))
    say("  elsewhere: %d fell, %d put back at once" % tuple(sum(n[i] for k, n in count.items() if k[0] == "elsewhere") for i in (1, 2)))
    say("  laps %s" % " ".join("%.1f" % f32(g, c + 0x220) for c in cs))
    for what, rows in (("fell", falls), ("over 1 s under the water without a fall", long_under)):
        for r in rows:
            say("  %s: %.1f s kart %d (%d %%) %s at %.1f %.2f %.1f" % ((what,) + r))


def plane(g):
    """The corners of the catch plane (collision_border) that are not at 0.8 although they lie on its grid."""
    v = {(round(p[0], 1), round(p[1], 3), round(p[2], 1)) for _, p in vertices(g, 0x88) if 0.5 < p[1] < 0.81}
    return len(v), sorted(p for p in v if abs(p[1] - 0.8) > 1e-3)


def mesh(g):
    for size, mode, cls in ((200, 1, 5), (100, 1, 2), (200, 1, 5), (100, 0, 2), (100, 0, 5), (100, 0, 4), (100, 1, 4)):
        start(g, size, 7, mode, cls)
        ys = water_ys(g)
        n, low = plane(g)
        say("mode %d class %d size %3d: water %d vertices, %.3f .. %.3f, sum %.3f; catch plane %d corners, lower %s" % (
            mode, cls, size, len(ys), min(ys), max(ys), sum(ys), n, low))
        g.page(0)
        time.sleep(1.5)


def drop(g, res, secs):
    import topspeed as TS
    cs = start(g, SIZE, KARTS, MODE, CLS)[:KARTS if MODE in (1, 3) else 1]
    sizes = K.kart_sizes(g, BASE, len(cs))
    ys = water_ys(g)
    say("drop, mode %d, class %d, karts of %s %%, water %s: mesh %.3f .. %.3f" % (MODE, g.u32(g.gp + 0x10), sorted(set(sizes)), "as in the game" if OFF else "lowered", min(ys), max(ys)))
    E.take_over(g, 0)
    anim = lambda c: struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0]
    busy, free = {}, {}
    t0, pics = g.race_time(), set()
    now = t0
    while now - t0 < secs and not (MODE not in (1, 3) and g.u32(cs[0] + 0x2D0) > 2):     # solo: until the finish
        now = g.race_time()
        for k, c in enumerate(cs):
            if k in busy:
                n, t, x, z, y = busy[k]
                p, a = vec(g, c + 0x10), anim(c)
                if TRACE: print("T", k, PLACES[n][0], round(now - t, 2), ["%.2f" % v for v in p], a, ["%.1f" % v for v in vec(g, c + P.CAR_VELOCITY)])
                if a not in (15, 20) and 0.02 < now - t < 0.1 and math.hypot(p[0] - x, p[2] - z) > 6:
                    del busy[k]                                    # the physics put it back in the same frame: try again
                    continue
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
    return now - t0


def dash(g, res, secs):
    """Karts that come near DASH are set in front of the place at a speed (100 to 500 km/h), level or landing on it."""
    import topspeed as TS
    cs = start(g, SIZE, KARTS, MODE, CLS)
    sizes = K.kart_sizes(g, BASE, len(cs))
    say("dash, class %d, karts of %s %%, water %.3f .. %.3f" % (CLS, sorted(set(sizes)), min(water_ys(g)), max(water_ys(g))))
    E.take_over(g, 0)
    at0, way, prog0 = DASH[TRACK]
    cases = [(v, land) for v in (100, 200, 300, 400, 500) for land in (0, 1)]
    busy, free, t0 = None, {}, g.race_time()
    now = t0
    while now - t0 < secs:
        now = g.race_time()
        if busy:
            k, t, case = busy
            c = cs[k]
            anim = g.u32(c + P.CAR_ANIM)
            p = vec(g, c + 0x10)
            gone = math.hypot(p[0] - at0[0], p[2] - at0[2]) > 14
            if anim in (15, 20) or gone or now - t > 1.5:
                res.setdefault((case, sizes[k]), []).append("fell" if anim == 15 else "reset" if anim == 20 else "through" if gone else "stood")
                busy, free[k] = None, now + 3.0
            else:
                continue
        for k, c in enumerate(cs):
            if now < free.get(k, 3.0) or g.u32(c + P.CAR_ANIM) in (15, 20) or not -0.02 < f32(g, c + 0x224) % 1.0 - prog0 < 0.004:
                continue
            body = g.u32(g.u32(g.u32(c + 0x44) + 0x10) + 4)
            try:
                at = TS.find_pos(g.h, body, vec(g, c + 0x10))
            except (SystemExit, OSError):
                continue
            vel = TS.find_vel(g.h, at, vec(g, c + P.CAR_VELOCITY))
            if not vel:
                continue
            case = min(cases, key=lambda q: len(res.get((q, sizes[k]), ())))
            v, s = case[0] / 3.6, sizes[k] / 100
            g.write(vel, struct.pack("<3f", way[0] * v, -0.2 * v * case[1], way[2] * v))
            g.write(at, struct.pack("<3f", at0[0], at0[1] + 0.285 * s + 0.5 * case[1], at0[2]))
            busy = (k, now, case)
            break
        time.sleep(0.002)
    return now - t0


def dash_report(res):
    for (case, size), r in sorted(res.items()):
        say("  size %3d, %3d km/h %s: %s" % (size, case[0], "landing" if case[1] else "level  ", ", ".join("%s %d" % (w, r.count(w)) for w in sorted(set(r)))))


def drop_report(res):
    for q in PLACES:
        for size in sorted({k[1] for k in res if k[0] == q[0]}):
            r = res[q[0], size]
            say("  %-16s size %3d: %s" % (q[0], size, "; ".join("%s %d (after %s s)" % (w, len(v), " ".join("%.2f" % a for a in v[:8])) for w, v in sorted(r.items()))))


g = None
T.restore()
results, left = {}, SECS
while left > 0:
    g = G.Game(exe)
    try:
        if step in ("drop", "dash"):
            left -= max(globals()[step](g, results, left), 1.0)
        else:
            globals()[step](g)
            left = 0
    finally:
        g.kill()
        T.restore()
        time.sleep(1.0)
if step in ("drop", "dash"):
    globals()[step + "_report"](results)
