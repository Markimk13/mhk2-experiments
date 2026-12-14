"""#43 point 4, "Liegezeit" of placed items, in races (sandbox; no keyboard, focus or mouse).
Belongs in .claude/sandbox/tools/.
usage: items_life.py <build dir> <out dir> step [step ...]
(set E2E_PLANNERS to the hex address the patcher prints as "planners at")

A championship race (mode 1) of 2 karts, 150 cc, track 3 (flat), player 1 standing on the grid,
"Pro Item" on. The cells go into GameParameters before the race (entry 57); items_on reads them.
Steps:
  life    "Liegezeit" 5 s and 10 s for each of Wurfloch, Fakebox, X-Feld: player 1 drops one, it is
          lifted 50 units (out of the computer kart's way); the race clock from its birth time
          (element +ITEM_BIRTH) to +44h = 0 and to its leaving the race's element vector; the
          Wurfloch's close timer and size on the way.
  never   "Nie": each kind lifted, 20 s later still armed and in the vector, then it still hits.
  pause   "Liegezeit" 5 s, a Fakebox: the race paused 2 s after the drop (pause_look.pause) for 10 s
          of wall time: the race clock stands, the Fakebox stays.
  close   a Wurfloch with "Liegezeit" 5 s thrown forward by player 1 (it lands in the camera's
          view): pictures before, while it closes and after.
  many    50 karts, "Nie", shares only on Wurfloch / X-Feld / Fakebox, "Neue Box" 1 s, track 0,
          player 1 driven by the computer, until player 1 finishes (at most MANY_S s): every 10 s
          the elements by kind, the physics table's count, the frames per second and the longest
          frame (race clock steps over 1 s of wall time).
  balls   50 karts, shares only on the Glibberkugel, "Neue Box" 1 s; every kart fires one at the
          same moment (twice, 3 s apart), then the race runs on: the physics table's count over time.
"""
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
G, T, f32 = K.G, K.T, K.f32
P = S.P
INJECT = 0x00884F00
BASE = int(os.environ.get("E2E_PLANNERS", "8D2000"), 16)
H = 0.285
VT = {0x59AFBC: "Wurfloch", 0x59B0A4: "Fakebox", 0x59B704: "X-Feld", 0x59B2BC: "Glibberkugel", 0x59B324: "Lenkrakete"}
NAME = {P.PU_HOLE: "Wurfloch", P.PU_FAKE: "Fakebox", P.PU_XFIELD: "X-Feld"}
KINDS = ((P.PU_HOLE, 0.70, 1), (P.PU_FAKE, 0.80, 0), (P.PU_XFIELD, 0.02, 0))     # kind, y on the kart, dropped behind
build, outdir = sys.argv[1], sys.argv[2]
steps = sys.argv[3:]
os.makedirs(outdir, exist_ok=True)
out = open(os.path.join(outdir, "items_life.txt"), "a", encoding="utf-8")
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


def speed(g, car):
    v = vec(g, car + P.CAR_VELOCITY)
    return math.hypot(v[0], v[2])


def cells_with(life=0, shares=None):
    cells = list(P.item_std_values())
    for (c, i), k in CELL.items():
        if c == P.ITEM_COL_LIFE:
            cells[k] = life
        if c == P.ITEM_COL_SHARE and shares is not None:
            cells[k] = shares.get(i, 0)
    return cells


def race(g, cells, respawn=30, karts=2, track=3, cls=2):
    K.set_sizes(g, 100)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(g.gp + P.ITEM_RESPAWN_VALUE, struct.pack("<2i", respawn, 0))
    g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))
    g.write(g.gp + P.ITEM_PERITEM_VALUE, struct.pack("<i", 1))
    g.write(g.gp + P.ITEM_CELL_VALUES, struct.pack("<%di" % len(cells), *cells))
    g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(cls, track, mode=1)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 1.0:
        time.sleep(0.02)
    cs = K.cars(g)
    t0 = time.time()
    while i32(g, cs[0] + 0x29C) == 20 and time.time() - t0 < 20:
        time.sleep(0.05)
    life = struct.unpack("<8f", g.read(km("km_life"), 32))
    say("  race: %d karts, track %d, km_peritem %d, km_life %s" % (
        len(cs), track, i32(g, km("km_peritem")), [round(life[k], 1) for k in (4, 5, 6)]))
    return cs


def next_race(g):
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.page(0)
    time.sleep(1.5)


def elements(g):
    """The race's element vector (race state +44h: begin +48h, end +4Ch)."""
    st = g.race_state()
    begin, end = struct.unpack("<II", g.read(st + 0x48, 8))
    if not begin or end < begin or end - begin > 0x40000:
        return []
    n = (end - begin) // 4
    return list(struct.unpack("<%dI" % n, g.read(begin, 4 * n)))


def by_kind(g, els):
    count = {}
    for e in els:
        name = VT.get(g.u32(e), None)
        if name:
            count[name] = count.get(name, 0) + 1
    return count


def phys(g, car):
    world = g.u32(g.u32(car + 0x44) + 0x24)
    return g.u32(world + 0x48), g.u32(world + 0x4C)


def drop(g, car, kind, rear):
    g.write(car + 0x31D, bytes([rear]))
    before = {e[0] for e in S.entries(g) if e[0]}
    S.fire(g, car, kind)
    g.write(car + 0x31D, b"\0")
    t0 = time.time()
    while time.time() - t0 < 2.0:
        e = next((x[0] for x in S.entries(g) if x[0] and x[1] == kind and x[0] not in before), None)
        if e:
            t1 = time.time()
            while g.read(e + 0x44, 1)[0] != 1 and time.time() - t1 < 3:
                time.sleep(0.01)
            return e
        time.sleep(0.01)
    return None


def birth(g, item, kind):
    return f32(g, item + P.ITEM_FACTOR[kind] + P.ITEM_BIRTH)


def lift(g, item):
    c = vec(g, item + 0x10)
    g.write(item + 0x10, struct.pack("<3f", c[0], c[1] + 50, c[2]))


def on_kart(g, car, y):
    c = vec(g, car + 0x10)
    return struct.pack("<3f", c[0], c[1] - H + y, c[2])


def hit_state(g, car):
    return i32(g, car + 0x29C) in (15, 24) or f32(g, car + 0x268) > 0


def try_hit(g, car, item, y):
    for _ in range(40):
        g.write(item + 0x10, on_kart(g, car, y))
        time.sleep(0.02)
        if hit_state(g, car):
            return True
    return False


def watch(g, item, kind, limit):
    """Poll until the element left the vector: the race clock of +44h -> 0 and of the leave."""
    t_disarm = t_gone = None
    close = []
    t0 = time.time()
    while time.time() - t0 < limit:
        t = g.race_time()
        if item not in elements(g):
            t_gone = t
            break
        if t_disarm is None and g.read(item + 0x44, 1)[0] == 0:
            t_disarm = t
        if kind == P.PU_HOLE and t_disarm is not None:
            close.append((round(t - t_disarm, 3), round(f32(g, item + 0x48), 3), round(f32(g, item + 0x5C), 3)))
        time.sleep(0.004)
    return t_disarm, t_gone, close


def step_life(g):
    for kind, y, rear in KINDS:
        for life in (5, 10):
            cs = race(g, cells_with(life))
            item = drop(g, cs[0], kind, rear)
            if item is None:
                say("life %s %d s: no item" % (NAME[kind], life))
                next_race(g)
                continue
            b = birth(g, item, kind)
            t_drop = g.race_time()
            lift(g, item)
            in_vec = item in elements(g)
            t_disarm, t_gone, close = watch(g, item, kind, life + 15)
            say("life %s %d s: birth %.3f (clock at the drop seen %.3f), in the vector %s; +44h 0 at age %s, "
                "left the vector at age %s" % (NAME[kind], life, b, t_drop, in_vec,
                                               t_disarm and round(t_disarm - b, 3), t_gone and round(t_gone - b, 3)))
            if close:
                say("  Wurfloch closing (s after +44h 0, +48h, size +5Ch): %s" % close[::max(1, len(close) // 8)])
            say("  PU_TAB still holds it: %s" % any(e[0] == item for e in S.entries(g)))
            next_race(g)


def step_never(g):
    """Each kind in its own race (a second hit in one race often fails, see the items note)."""
    for kind, y, rear in KINDS:
        cs = race(g, cells_with(0))
        item = drop(g, cs[0], kind, rear)
        if item is None:
            say("never %s: no item" % NAME[kind])
            next_race(g)
            continue
        lift(g, item)
        b = birth(g, item, kind)
        while g.race_time() < b + 20:
            time.sleep(0.2)
        armed = g.read(item + 0x44, 1)[0]
        say("never %s: age %.1f s, armed %d, in the vector %s" % (NAME[kind], g.race_time() - b, armed, item in elements(g)))
        say("never %s: hits player 1 at age %.1f s: %s" % (NAME[kind], g.race_time() - b, try_hit(g, cs[0], item, y)))
        next_race(g)


def step_pause(g):
    import pause_look as PL
    cs = race(g, cells_with(5))
    item = drop(g, cs[0], P.PU_FAKE, 0)
    lift(g, item)
    b = birth(g, item, P.PU_FAKE)
    while g.race_time() < b + 2:
        time.sleep(0.01)
    menu, page = PL.pause(g)
    t1 = g.race_time()
    time.sleep(10)
    t2 = g.race_time()
    say("pause: Fakebox with Liegezeit 5 s, paused at age %.2f for 10 s of wall time: race clock %.3f -> %.3f, "
        "armed %d, in the vector %s" % (t1 - b, t1, t2, g.read(item + 0x44, 1)[0], item in elements(g)))
    g.shot(os.path.join(outdir, "pause.png"))
    next_race(g)


def step_close(g):
    cs = race(g, cells_with(5))
    item = drop(g, cs[0], P.PU_HOLE, 0)                 # thrown forward: it lands in the camera's view
    if item is None:
        say("close: no Wurfloch")
        return
    b = birth(g, item, P.PU_HOLE)
    say("close: Wurfloch at %s, player 1 at %s" % ([round(v, 1) for v in vec(g, item + 0x10)],
                                                   [round(v, 1) for v in vec(g, cs[0] + 0x10)]))
    shots = [(3.0, "close_1_open.png"), (5.03, "close_2_closing.png"), (5.12, "close_3_closing.png"),
             (5.2, "close_4_closing.png"), (6.0, "close_5_gone.png")]
    for age, name in shots:
        while g.race_time() < b + age:
            time.sleep(0.002)
        g.shot(os.path.join(outdir, name))
        alive = item in elements(g)
        say("close: picture %s at age %.2f: armed %s, +48h %s, size %s, in the vector %s" % (
            name, g.race_time() - b, alive and g.read(item + 0x44, 1)[0], alive and round(f32(g, item + 0x48), 3),
            alive and round(f32(g, item + 0x5C), 3), alive))
    next_race(g)


def frames(g, wall=1.0):
    """Race clock steps within `wall` s: (frames per second, the longest step in ms)."""
    last = g.race_time()
    steps = []
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < wall:
        t = g.race_time()
        if t != last:
            steps.append(t - last)
            last = t
    return len(steps) / wall, 1000 * max(steps) if steps else 0.0


VOLLEYS = int(os.environ.get("VOLLEYS", "2"))            # balls: how many times every kart fires
VOLLEY_GAP = float(os.environ.get("VOLLEY_GAP", "3"))    # and how many seconds apart


def run_many(g, cells, tag, fire_all=False):
    import e2e_race as E
    cs = race(g, cells, respawn=10, karts=50, track=int(os.environ.get("MANY_TRACK", "0")))
    E.take_over(g, 0)
    limit = float(os.environ.get("MANY_S", "300"))
    t_start = g.race_time()
    peak = {}
    peak_phys = 0
    last = -99.0
    fired = 0
    while g.race_time() - t_start < limit:
        if fire_all and fired < VOLLEYS and g.race_time() - t_start > 10 + VOLLEY_GAP * fired:
            cs = K.cars(g)
            for car in cs:
                S.fire(g, car, P.PU_BALL)
            fired += 1
            say("  %s: every kart fired a Glibberkugel at %.1f s" % (tag, g.race_time()))
        els = elements(g)
        kinds = by_kind(g, els)
        for k, v in kinds.items():
            peak[k] = max(peak.get(k, 0), v)
        size, count = phys(g, K.cars(g)[0])
        peak_phys = max(peak_phys, count)
        laps = i32(g, K.cars(g)[0] + P.CAR_LAPS)
        if g.race_time() - last >= 10 or (fire_all and fired and g.race_time() - last >= 1) or laps >= 3:
            last = g.race_time()
            fps, longest = frames(g)
            say("  %s at %.0f s: elements %d %s, physics %d of %d, %.0f frames/s, longest frame %.1f ms, player 1 lap %d" % (
                tag, g.race_time() - t_start, len(els), kinds, count, size, fps, longest, laps))
        if laps >= 3:                          # player 1 finished: the race clock stands still from here
            break
        time.sleep(0.1)
    say("%s: alive after %.0f s of race; peak by kind %s, peak physics count %d" % (
        tag, g.race_time() - t_start, peak, peak_phys))
    g.shot(os.path.join(outdir, "%s.png" % tag))
    next_race(g)


def step_many(g):
    run_many(g, cells_with(0, {4: 10, 5: 10, 6: 10}), "many")


def step_flood(g):
    """FLOOD_ROUNDS rounds (default 10): every one of the 50 karts drops a Wurfloch, a Fakebox or an
    X-Feld (in turn), each new item lifted 50 units, so none is hit: "Nie" keeps them all."""
    import e2e_race as E
    cs = race(g, cells_with(0, {4: 10, 5: 10, 6: 10}), respawn=10, karts=50, track=0)
    E.take_over(g, 0)
    rounds = int(os.environ.get("FLOOD_ROUNDS", "10"))
    kinds = (P.PU_FAKE, P.PU_XFIELD, P.PU_HOLE)
    lifted = set()
    t_start = g.race_time()
    for r in range(rounds):
        cs = K.cars(g)
        for n, car in enumerate(cs):
            kind = kinds[(n + r) % 3]
            g.write(car + 0x31D, b"\1" if kind == P.PU_HOLE else b"\0")
            S.fire(g, car, kind)
            g.write(car + 0x31D, b"\0")
        time.sleep(1.0)
        els = elements(g)
        for e in els:
            if e not in lifted and VT.get(g.u32(e)) in ("Wurfloch", "Fakebox", "X-Feld"):
                lift(g, e)
                lifted.add(e)
        fps, longest = frames(g)
        size, count = phys(g, K.cars(g)[0])
        say("  flood round %d at %.0f s: elements %d %s, physics %d of %d, %.0f frames/s, longest frame %.1f ms" % (
            r + 1, g.race_time() - t_start, len(els), by_kind(g, els), count, size, fps, longest))
    t_end = g.race_time() + 30
    while g.race_time() < t_end:
        time.sleep(1)
    els = elements(g)
    fps, longest = frames(g, 3.0)
    say("flood: alive 30 s after the last round; elements %d %s, %.0f frames/s, longest frame %.1f ms" % (
        len(els), by_kind(g, els), fps, longest))
    g.shot(os.path.join(outdir, "flood.png"))
    next_race(g)


def step_ballrace(g):
    """A whole race of 50 karts with only the Glibberkugel (share 10, the rest 0) and "Neue Box" 1 s:
    the computer karts take and fire them on their own. How many fly at once in a real race?"""
    run_many(g, cells_with(0, {1: 10}), "ballrace")


def step_balls(g):
    run_many(g, cells_with(0, {1: 10}), "balls", fire_all=True)


exe = os.path.join(T.GAME, "il_test.exe")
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
