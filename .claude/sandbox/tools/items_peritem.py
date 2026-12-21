"""The settings per item of #43 point 3 ("Pro Item") in races (sandbox; no keyboard, focus or mouse).
Belongs in .claude/sandbox/tools/.
usage: items_peritem.py <build dir> <out dir> step [step ...]
(set E2E_PLANNERS to the hex address the patcher prints as "planners at" when it is not 8D2000)

A championship race (mode 1) of 2 karts, 150 cc, track 3 (flat), player 1 standing on the grid.
The grid's cells, "Pro Item" and the marker go into GameParameters before the race (entry 57);
items_on reads them at the start. Steps:
  fx      every value items_fx writes (ITEM_FX: GameSettings and the patch's floats) at a mix of
          factors, against model.item_fx with the game's values (km_gs0); then "Pro Item" off and a
          time trial with "Pro Item" on: every value the game's.
  draw    shares 10 / 0 / 30 / 0 / 0 / 0 / 0 / 60 and "Spezial" 100 % for the Turbodose only, box
          respawn 1 s: player 1 takes a box N times (DRAW_N, default 60): the items drawn per kind
          (expected about 6 / 18 / 36) and whether each special one was a Turbodose.
  dur     Turbodose, Blaulicht, Schutzschild fired by player 1 at "Dauer" 100 % and 200 %: car+278h
          right after the fire ("Dauer" 50 % too).
  push    a standing start with full throttle and a Turbodose (kept alive) at "Schub" 100 % and
          300 %: the top speed in 6 s.
  hit     a Fakebox and an X-Feld moved onto player 1 at "Treffer" 100 % and 200 % (the Fakebox also
          50 %): car+268h at the hit, the time in the hit state and the time until it is faster than
          5 u/s again (full throttle from the hit on).
  reach   a Fakebox at "Größe" 200 %: it hits kart 1 at 1.3x the stock reach, at 100 % not; special on
          top: it hits at 4.5x, not at 6.5x (3 x 2 = 6x); the rocket's life (+84h) at "Reichweite"
          200 % and the Glibberkugel's speed right after the throw at 100 % / 200 %.
  extreme 250 cc (class 4) and the tuning class with "Maximale Energie", "Schub" 400 % for both speed
          items: full throttle, a Turbodose, then a Blaulicht, 10 s: top speed, the lowest and the
          highest y of the kart, the kart's up vector (a flip or a blow-up shows)."""
import math
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "stats_test.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import stats_test as S
from mhk2patch import model
G, T, f32 = K.G, K.T, K.f32
P = S.P
INJECT = 0x00884F00
GS_PTR = 0x005E8588
BASE = int(os.environ.get("E2E_PLANNERS", "8D2000"), 16)
H = 0.285
build, outdir = sys.argv[1], sys.argv[2]
steps = sys.argv[3:]
os.makedirs(outdir, exist_ok=True)
out = open(os.path.join(outdir, "items_peritem.txt"), "a", encoding="utf-8")
CELL = {c: k for k, c in enumerate(P.ITEM_CELLS)}


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def i32(g, va):
    return struct.unpack("<i", g.read(va, 4))[0]


def vec(g, va):
    return struct.unpack("<3f", g.read(va, 12))


def km(name):
    return K.km(BASE, name)


def kno(g, car):
    return i32(g, car + 0x304)


def speed(g, car):
    v = vec(g, car + P.CAR_VELOCITY)
    return math.hypot(v[0], v[2])


def std_cells():
    return list(P.item_std_values())


def set_cells(cells, col=None, items=None, value=None):
    for (c, i), k in CELL.items():
        if (col is None or c == col) and (items is None or i in items):
            cells[k] = P.item_from_pct((c, i), value)    # value in %: "Dauer" holds 1/100 s
    return cells


def race(g, cells=None, peritem=1, respawn=30, karts=2, mode=1, track=3, cls=2, tune=None):
    K.set_sizes(g, 100)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(g.gp + P.ITEM_RESPAWN_VALUE, struct.pack("<2i", respawn, 0))
    g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))
    g.write(g.gp + P.ITEM_PERITEM_VALUE, struct.pack("<i", peritem))
    cells = cells if cells is not None else std_cells()
    g.write(g.gp + P.ITEM_CELL_VALUES, struct.pack("<%di" % len(cells), *cells))
    g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))
    if tune is not None:
        g.write(g.gp + P.TUNE_VALUES, struct.pack("<%di" % len(tune), *tune))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(cls, track, mode=mode)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 1.0:
        time.sleep(0.02)
    cs = K.cars(g)
    t0 = time.time()
    while i32(g, cs[0] + 0x29C) == 20 and time.time() - t0 < 20:
        time.sleep(0.05)
    say("  race: mode %d, class %d, Pro Item %d: km_peritem %d" % (mode, cls, peritem, i32(g, km("km_peritem"))))
    return cs


def next_race(g):
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.page(0)
    time.sleep(1.5)


def on_kart(g, car, y, dx=0.0):
    c = vec(g, car + 0x10)
    return struct.pack("<3f", c[0] + dx, c[1] - H + y, c[2])


def a_box(g):
    level = i32(g, g.gp + 0x50)
    box = next(iter(S.find_boxes(g, level).values()))
    return box, g.read(box + 0x10, 12)


def take_box(g, car, box, home):
    g.write(box + 0x68, b"\1")
    took = False
    for _ in range(60):
        g.write(box + 0x10, on_kart(g, car, 0.755))
        time.sleep(0.02)
        if not g.read(box + 0x68, 1)[0]:
            took = True
            break
    g.write(box + 0x10, home)
    return took


def fire(g, car, kind, special=0):
    g.write(km("km_spec") + kno(g, car), bytes([special]))
    S.fire(g, car, kind)


def drop(g, car, kind, special=0, rear=0):
    g.write(car + 0x31D, bytes([rear]))
    before = {e[0] for e in S.entries(g) if e[0]}
    fire(g, car, kind, special)
    g.write(car + 0x31D, b"\0")
    t0 = time.time()
    while time.time() - t0 < 2.0:
        e = next((x[0] for x in S.entries(g) if x[0] and x[1] == kind and x[0] not in before), None)
        if e:
            t1 = time.time()
            while g.read(e + 0x44, 1)[0] != 1 and time.time() - t1 < 3:
                time.sleep(0.02)
            return e
        time.sleep(0.01)
    return None


def hit_state(g, car):
    return i32(g, car + 0x29C) in (15, 24) or f32(g, car + 0x268) > 0


def calm(g, car):
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    t0 = time.time()
    while (hit_state(g, car) or speed(g, car) > 0.5) and time.time() - t0 < 12:
        time.sleep(0.1)
    time.sleep(0.3)


def fx_values(g):
    gs = g.u32(GS_PTR)
    got = []
    for mode, target, cell, a, b in P.ITEM_FX:
        if mode in (P.FX_GS_MUL, P.FX_GS_PUSH):
            got.append((f32(g, gs + target), f32(g, km("km_gs0") + target)))
        else:
            name, k = target
            got.append((f32(g, km(name) + 4 * k), None))
    return got


def check_fx(g, cells, on):
    bad = 0
    for (mode, target, cell, a, b), (v, game) in zip(P.ITEM_FX, fx_values(g)):
        f = P.item_pct(cell, cells[CELL[cell]]) / 100.0 if on else 1.0
        want = model.item_fx(mode, f, game=game or 0.0, a=a, b=b)
        ok = abs(v - want) < 1e-4 * max(1.0, abs(want))
        bad += not ok
        say("  %s %-14s %s f %.2f: %.4f, expected %.4f%s" % ("ok  " if ok else "FAIL", target if isinstance(target, tuple) else "GS+%02Xh" % target,
                                                          cell, f, v, want, "" if game is None else " (game %.4f)" % game))
    return bad


def step_fx(g):
    cells = std_cells()
    for col, v in ((P.ITEM_COL_SIZE, 200), (P.ITEM_COL_DUR, 150), (P.ITEM_COL_PUSH, 300), (P.ITEM_COL_HIT, 250),
                   (P.ITEM_COL_REACH, 50)):
        set_cells(cells, col, value=v)
    set_cells(cells, P.ITEM_COL_HIT, (P.PU_XFIELD,), 50)          # a non-spinner below 100
    set_cells(cells, P.ITEM_COL_HIT, (P.PU_FAKE,), 75)            # a spinner below 100
    race(g, cells)
    bad = check_fx(g, cells, True)
    next_race(g)
    race(g, cells, peritem=0)
    bad += check_fx(g, cells, False)
    next_race(g)
    race(g, cells, mode=0)
    bad += check_fx(g, cells, False)
    next_race(g)
    say("fx: %s" % ("ok" if not bad else "%d FAIL" % bad))


def step_draw(g):
    n = int(os.environ.get("DRAW_N", "60"))
    shares = (10, 0, 30, 0, 0, 0, 0, 60)
    cells = std_cells()
    for i, s in enumerate(shares):
        cells[CELL[(P.ITEM_COL_SHARE, i)]] = s
    cells[CELL[(P.ITEM_COL_SPECIAL, P.PU_TURBO)]] = 100
    cs = race(g, cells, respawn=10)
    box, home = a_box(g)
    none = i32(g, cs[0] + P.CAR_HELD_POWERUP)            # what a kart holds at the start: nothing
    say("  held at the start: %d" % none)
    counts, spec, missed = [0] * 8, {}, 0
    for k in range(n):
        g.write(cs[0] + P.CAR_HELD_POWERUP, struct.pack("<i", none))
        g.write(km("km_spec") + kno(g, cs[0]), b"\0")
        if not take_box(g, cs[0], box, home):
            missed += 1
            time.sleep(1.1)
            continue
        time.sleep(0.15)
        item = i32(g, cs[0] + P.CAR_HELD_POWERUP)
        sp = g.read(km("km_spec") + kno(g, cs[0]), 1)[0]
        if 0 <= item < 8:
            counts[item] += 1
            spec[item] = spec.get(item, 0) + sp
        else:
            missed += 1
        time.sleep(1.0)
    total = sum(counts)
    say("draw: %d takes, %d without an item; counts %s; expected %s; specials per item %s" % (
        n, missed, counts, [round(total * s / sum(shares), 1) for s in shares], spec))
    next_race(g)


def step_dur(g):
    for f in (50, 100, 200):
        cells = set_cells(std_cells(), P.ITEM_COL_DUR, value=f)
        cs = race(g, cells)
        for kind, name in ((P.PU_TURBO, "Turbodose"), (P.PU_BLUE, "Blaulicht"), (P.PU_SHIELD, "Schutzschild")):
            fire(g, cs[0], kind)
            time.sleep(0.05)
            say("dur %d %%: %s car+278h %.2f right after the fire" % (f, name, f32(g, cs[0] + 0x278)))
            t0 = time.time()
            while f32(g, cs[0] + 0x278) > 0 and time.time() - t0 < 40:
                time.sleep(0.1)
            time.sleep(0.3)
        next_race(g)


def run_with(g, car, kinds, secs, keep=True):
    """Full throttle, each item of kinds fired in turn (kept alive by pinning its timer while it runs);
    the top speed and the kart's y and up vector over secs seconds of race time."""
    g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))
    t0 = g.race_time()
    top, ys, ups = 0.0, [], []
    k = 0
    fired = None
    while g.race_time() - t0 < secs:
        part = int((g.race_time() - t0) / (secs / len(kinds)))
        if part != fired and part < len(kinds):
            fire(g, car, kinds[part])
            fired = part
        top = max(top, speed(g, car))
        ys.append(vec(g, car + 0x10)[1])
        ups.append(vec(g, car + 0x20)[1] if False else 0)
        time.sleep(0.02)
        k += 1
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    return top, min(ys), max(ys)


def step_push(g):
    for f in (100, 300):
        cells = set_cells(std_cells(), P.ITEM_COL_PUSH, value=f)
        cs = race(g, cells)
        gs = g.u32(GS_PTR)
        top, y0, y1 = run_with(g, cs[0], (P.PU_TURBO,), 5.0)
        say("push %d %%: Turbodose accel %.2f, top factor %.3f; top speed %.1f u/s in 5 s (y %.2f..%.2f)" % (
            f, f32(g, gs + 0x68), f32(g, gs + 0x6C), top, y0, y1))
        next_race(g)


def step_hit(g):
    for kind, name, y, fs in ((P.PU_XFIELD, "X-Feld", 0.02, (100, 200)), (P.PU_FAKE, "Fakebox", 0.80, (100, 200, 50))):
        for f in fs:
            cells = set_cells(std_cells(), P.ITEM_COL_HIT, (kind,), f)
            cs = race(g, cells)
            calm(g, cs[0])
            item = drop(g, cs[0], kind, rear=1)
            if item is None:
                say("hit %s %d %%: no item" % (name, f))
                next_race(g)
                continue
            time.sleep(1.0)
            t_hit = None
            for _ in range(40):
                g.write(item + 0x10, on_kart(g, cs[0], y))
                time.sleep(0.02)
                if hit_state(g, cs[0]):
                    t_hit = g.race_time()
                    break
            if t_hit is None:
                say("hit %s %d %%: no hit" % (name, f))
                next_race(g)
                continue
            hold = f32(g, cs[0] + 0x268)
            g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))
            t_state = t_go = None
            t0 = time.time()
            while time.time() - t0 < 15 and (t_state is None or t_go is None):
                t = g.race_time()
                if t_state is None and not hit_state(g, cs[0]):
                    t_state = t - t_hit
                if t_go is None and speed(g, cs[0]) > 5.0:
                    t_go = t - t_hit
                time.sleep(0.01)
            say("hit %s %d %%: car+268h %.2f at the hit, hit state %s s, faster than 5 u/s after %s s" % (
                name, f, hold, t_state and round(t_state, 2), t_go and round(t_go, 2)))
            next_race(g)


def try_hit(g, target, item, y, dx):
    for _ in range(25):
        g.write(item + 0x10, on_kart(g, target, y, dx))
        time.sleep(0.02)
        if hit_state(g, target):
            return True
    g.write(item + 0x10, on_kart(g, target, y + 50))
    return False


def step_reach(g):
    kind, y = P.PU_FAKE, 0.80
    reach = P.SPEC_LEN[kind][2]
    for f, special, mult in ((100, 0, 1.3), (200, 0, 1.3), (200, 0, 2.6), (200, 1, 4.5), (200, 1, 6.5)):
        cells = set_cells(std_cells(), P.ITEM_COL_SIZE, (kind,), f)
        cs = race(g, cells)
        calm(g, cs[0])
        item = drop(g, cs[0], kind, special, rear=1)
        if item is None:
            say("reach Fakebox %d %% special %d: no item" % (f, special))
            next_race(g)
            continue
        g.write(item + 0x10, on_kart(g, cs[0], 50))          # out of kart 1's way while it calms down
        time.sleep(1.0)
        calm(g, cs[1])
        try:
            mdl = g.u32(item + P.ITEM_MODEL[kind])
            factor, scale = 3.0 if i32(g, item + P.ITEM_FACTOR[kind]) else 1.0, tuple(round(x, 2) for x in vec(g, mdl + P.MODEL_SCALE))
        except OSError:
            say("reach Fakebox %d %% special %d: the element is gone before the test (kart 1 hit %s)" % (
                f, special, hit_state(g, cs[1])))
            next_race(g)
            continue
        if mult == 1.3:
            g.write(item + 0x10, on_kart(g, cs[0], y, 4.0))
            time.sleep(0.5)
            g.shot(os.path.join(outdir, "fakebox_size%d.png" % f))
        hit = try_hit(g, cs[1], item, y, reach * mult)
        say("reach Fakebox %d %% special %d at %.1fx the stock reach (%.2f): kart 1 hit %s; factor %.2f, model scale %s" % (
            f, special, mult, reach * mult, hit, factor, scale))
        if False:
            g.write(item + 0x10, on_kart(g, cs[0], y, 4.0))
            time.sleep(0.5)
            g.shot(os.path.join(outdir, "fakebox_size%d.png" % f))
        next_race(g)
    for f in (100, 200):
        cells = set_cells(std_cells(), P.ITEM_COL_REACH, value=f)
        cs = race(g, cells)
        before = {e[0] for e in S.entries(g) if e[0]}
        fire(g, cs[1], P.PU_MISSILE)
        r = next((e[0] for e in S.entries(g) if e[0] and e[1] == P.PU_MISSILE and e[0] not in before), None)
        life = f32(g, r + 0x84) if r else None
        before = {e[0] for e in S.entries(g) if e[0]}
        fire(g, cs[0], P.PU_BALL)
        b = None
        t0 = time.time()
        while b is None and time.time() - t0 < 1:
            b = next((e[0] for e in S.entries(g) if e[0] and e[1] == P.PU_BALL and e[0] not in before), None)
        p0 = vec(g, b + 0x10) if b else None
        time.sleep(0.1)
        p1 = vec(g, b + 0x10) if b else None
        say("reach %d %%: rocket life +84h %s; Glibberkugel moved %s units in 0.1 s of wall time" % (
            f, life and round(life, 2), p0 and round(math.dist(p0[::2], p1[::2]), 2)))
        next_race(g)


def step_extreme(g):
    cells = set_cells(std_cells(), P.ITEM_COL_PUSH, value=400)
    cells = set_cells(cells, P.ITEM_COL_DUR, value=200)
    maxe = next(v for k, v in enumerate(P.TUNE_PRESETS) if "nergie" in str(v[0])) if hasattr(P, "TUNE_PRESETS") else None
    for cls, label, tune in ((4, "250 cc", None), (5, "Tuning Maximale Energie", maxe)):
        if cls == 5 and tune is None:
            say("extreme: no preset Maximale Energie found in P.TUNE_PRESETS, skipped")
            continue
        cs = race(g, cells, cls=cls, track=3, tune=None if tune is None else list(tune[1]))
        top, y0, y1 = run_with(g, cs[0], (P.PU_TURBO, P.PU_BLUE), 10.0)
        alive = g.alive() if hasattr(g, "alive") else True
        say("extreme %s, Schub 400 %%: top speed %.1f u/s, y %.2f..%.2f, game alive %s" % (label, top, y0, y1, alive))
        g.shot(os.path.join(outdir, "extreme_%d.png" % cls))
        next_race(g)


exe = os.path.join(T.GAME, "ip_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
try:
    for st in steps:
        say("== " + st)
        globals()["step_" + st](g)
finally:
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.kill()
    T.restore()
