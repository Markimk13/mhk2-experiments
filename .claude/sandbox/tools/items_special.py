"""The item settings of #43 point 2 in races (sandbox; no keyboard, focus or mouse).
Belongs in .claude/sandbox/tools/.
usage: items_special.py <build dir> <out dir> step [step ...]
(set E2E_PLANNERS to the hex address the patcher prints as "planners at" when it is not 8D2000)

A championship race (mode 1) of 2 karts, 150 cc, track 3 (flat), player 1 standing on the grid.
The settings go into GameParameters before the race (entry 57, marker "ITEM"); items_on reads
them at the start. Steps:
  respawn   "Neue Box" 1 s, then 5 s: an item box put on player 1 until it is taken (+68h 1 -> 0),
            the race time until it is back (as items_probe.py); km_respawn and km_special.
  draw      "Spezial-Items" 100 %: the box take sets km_spec of player 1; at 0 % it stays 0.
  timers    car+278h right after Schutzschild, Turbodose, Blaulicht fire, stock and special
            (km_spec of the kart set before the fire); pictures of the special shield every 2 s
            through its whole time.
  rocket    kart 1 fires a Lenkrakete, stock and special: rocket+84h (life) and its factor; then
            player 1 fires one at the start, stock and special, with kart 1 behind it on the grid:
            the rocket's direction +7Ch, its locked car +6Ch, pictures (the backward risk).
  reach     Fakebox, X-Feld, Wurfloch dropped by player 1, stock and special, then moved to a
            distance from kart 1 (stock: 0.5, 2, 2.8 times the stock reach; special: also 3.3) and
            from player 1, its owner (special at 0.5 and 2: the owner keeps the stock reach); the
            factor field and the owner; the Glibberkugel's factor.
  look      a stock and a special Fakebox, X-Feld, Wurfloch, Glibberkugel, each dropped or thrown
            forward by player 1 in its own race: a picture after 2.5 s (the ball after 0.4 s).
  glow      "Spezial-Items" 100 %: player 1 takes a box, the roulette stops, pictures of the HUD
            icon over 1.5 s (the pulse); then km_spec of player 1 cleared: no glow; kart 1 with a
            special item and player 1 with a stock one: no glow.
  ahead     a stock and a special Fakebox and X-Feld dropped by player 1, then moved 6, 10 and 16
            units ahead of the kart (element and model +10h), AHEAD_SIDE units to the side (env,
            default 0): pictures, the model's scale (+2Ch).
  glow2p    the same in a championship of two (mode 3): both players take a box.
  many      50 karts, 100 % special, 1 s respawn, player 1 driven by the game's computer driver,
            90 s of race time: the game must stay alive (laps, items fired by kind).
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
BASE = int(os.environ.get("E2E_PLANNERS", "8D2000"), 16)   # the patch memory (KART_MEM): the patcher prints it ("planners at")
H = 0.285
build, outdir = sys.argv[1], sys.argv[2]
steps = sys.argv[3:]
os.makedirs(outdir, exist_ok=True)

out = open(os.path.join(outdir, "items_special.txt"), "a", encoding="utf-8")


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


def set_items(g, respawn, special):
    g.write(g.gp + P.ITEM_RESPAWN_VALUE, struct.pack("<i", respawn))
    g.write(g.gp + P.ITEM_SPECIAL_VALUE, struct.pack("<i", special))
    g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))


def race(g, respawn=30, special=0, karts=2, mode=1, track=3):
    K.set_sizes(g, 100)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    set_items(g, respawn, special)
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(2, track, mode=mode)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 1.0:
        time.sleep(0.02)
    cs = K.cars(g)
    t0 = time.time()
    while i32(g, cs[0] + 0x29C) == 20 and time.time() - t0 < 20:
        time.sleep(0.05)
    say("  race: respawn %d, special %d, karts %d, mode %d: km_respawn %.2f, km_special %d" % (
        respawn, special, len(cs), mode, f32(g, km("km_respawn")), i32(g, km("km_special"))))
    return cs


def next_race(g):
    g.page(0)
    time.sleep(1.5)


def on_kart(g, car, y, dx=0.0):
    c = vec(g, car + 0x10)
    return struct.pack("<3f", c[0] + dx, c[1] - H + y, c[2])


def take_box(g, car, box, home):
    g.write(box + 0x68, b"\1")
    took = None
    for _ in range(60):
        g.write(box + 0x10, on_kart(g, car, 0.755))
        time.sleep(0.02)
        if not g.read(box + 0x68, 1)[0]:
            took = g.race_time()
            break
    g.write(box + 0x10, home)
    return took


def a_box(g):
    level = i32(g, g.gp + 0x50)
    box = next(iter(S.find_boxes(g, level).values()))
    return box, g.read(box + 0x10, 12)


def step_respawn(g):
    for respawn in (10, 50):
        cs = race(g, respawn=respawn)
        box, home = a_box(g)
        for n in range(2):
            took = take_box(g, cs[0], box, home)
            back = None
            t0 = time.time()
            while took is not None and time.time() - t0 < 15:
                if g.read(box + 0x68, 1)[0]:
                    back = g.race_time() - took
                    break
                time.sleep(0.005)
            say("respawn %d: taken at %s, box timer %.3f after the take, back after %s s" % (
                respawn, took and round(took, 2), f32(g, box + 0x6C), back and round(back, 3)))
            time.sleep(0.5)
        next_race(g)


def step_draw(g):
    for special in (100, 0, 50):
        cs = race(g, special=special)
        box, home = a_box(g)
        got = []
        for n in range(6 if special == 50 else 2):
            g.write(cs[0] + P.CAR_HELD_POWERUP, struct.pack("<i", 0))
            g.write(km("km_spec") + kno(g, cs[0]), b"\0")
            take_box(g, cs[0], box, home)
            time.sleep(0.3)
            got.append((i32(g, cs[0] + P.CAR_HELD_POWERUP), g.read(km("km_spec") + kno(g, cs[0]), 1)[0]))
            time.sleep(3.2)
        say("draw at %d %%: (held item, km_spec) per take %s" % (special, got))
        next_race(g)


def fire(g, car, kind, special):
    g.write(km("km_spec") + kno(g, car), bytes([special]))
    S.fire(g, car, kind)


def step_timers(g):
    cs = race(g, special=100)
    for kind, name in ((P.PU_SHIELD, "Schutzschild"), (7, "Turbodose"), (P.PU_SIREN, "Blaulicht")):
        for special in (0, 1):
            fire(g, cs[0], kind, special)
            time.sleep(0.1)
            t = f32(g, cs[0] + 0x278)
            act = i32(g, cs[0] + 0x274)
            spact = g.read(km("km_spact") + kno(g, cs[0]), 1)[0]
            say("timer %s %s: car+274h %d, car+278h %.2f right after the fire, km_spact %d" % (
                name, "special" if special else "stock", act, t, spact))
            if kind == P.PU_SHIELD and special:
                t0 = g.race_time()
                k = 0
                while f32(g, cs[0] + 0x278) > 0 and g.race_time() - t0 < 50:
                    g.shot(os.path.join(outdir, "shield_%02d.png" % k))
                    say("  shield at %.1f s: car+278h %.2f" % (g.race_time() - t0, f32(g, cs[0] + 0x278)))
                    k += 1
                    time.sleep(2.0)
                say("  shield ended after %.1f s of race time" % (g.race_time() - t0))
            else:
                t0 = g.race_time()
                while f32(g, cs[0] + 0x278) > 0 and g.race_time() - t0 < 50:
                    time.sleep(0.1)
                say("  %s ended after %.1f s of race time" % (name, g.race_time() - t0))
            time.sleep(0.5)
    next_race(g)


def rockets(g):
    return [e[0] for e in S.entries(g) if e[0] and e[1] == P.PU_MISSILE]


def step_rocket(g):
    cs = race(g, special=100)
    for special in (0, 1):
        before = set(rockets(g))
        fire(g, cs[1], P.PU_MISSILE, special)
        new = [r for r in rockets(g) if r not in before]
        if not new:
            say("rocket of kart 1 %s: none" % special)
            continue
        r = new[0]
        say("rocket of kart 1 %s: life +84h %.2f, factor %.1f, speed +78h %.1f" % (
            "special" if special else "stock", f32(g, r + 0x84), f32(g, r + P.ITEM_FACTOR[P.PU_MISSILE]), f32(g, r + 0x78)))
        time.sleep(0.5)
    next_race(g)
    for special in (0, 1):
        # player 1 fires right at the start: kart 1 is beside or behind it on the grid
        cs = race(g, special=100)
        before = set(rockets(g))
        fire(g, cs[0], P.PU_MISSILE, special)
        new = [r for r in rockets(g) if r not in before]
        if not new:
            say("rocket of player 1 %s: none" % special)
            next_race(g)
            continue
        r = new[0]
        tag = "special" if special else "stock"
        for k in range(16):
            rp, p0, p1 = vec(g, r + 0x10), vec(g, cs[0] + 0x10), vec(g, cs[1] + 0x10)
            lock = g.u32(r + 0x6C)
            say("  rocket %s %.1f s: dir %d, locked %s, rocket-player %.1f, rocket-kart1 %.1f, life %.1f" % (
                tag, 0.5 * k, i32(g, r + 0x7C), {0: "-", cs[0]: "player", cs[1]: "kart1"}.get(lock, hex(lock)),
                math.dist(rp, p0), math.dist(rp, p1), f32(g, r + 0x84)))
            if k in (1, 4, 8):
                g.shot(os.path.join(outdir, "rocket_%s_%d.png" % (tag, k)))
            if r not in rockets(g):
                say("  rocket %s gone" % tag)
                break
            time.sleep(0.5)
        say("rocket of player 1 %s: kart 1 hit state anim %d" % (tag, i32(g, cs[1] + 0x29C)))
        next_race(g)


def drop(g, car, kind, special, rear):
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
    t0 = time.time()
    while (hit_state(g, car) or math.hypot(*vec(g, car + P.CAR_VELOCITY)[::2]) > 0.5) and time.time() - t0 < 10:
        time.sleep(0.1)
    time.sleep(0.3)


def try_hit(g, car, item, y, dx):
    for _ in range(25):
        g.write(item + 0x10, on_kart(g, car, y, dx))
        time.sleep(0.02)
        if hit_state(g, car):
            return True
    g.write(item + 0x10, on_kart(g, car, y + 50))
    return False


def step_reach(g):
    kinds = ((P.PU_FAKE, "Fakebox", 0.80, 0), (P.PU_XFIELD, "X-Feld", 0.02, 0), (P.PU_HOLE, "Wurfloch", 0.70, 1))
    for kind, name, y, rear in kinds:
        reach = P.SPEC_LEN[kind][2]
        for special, who, mults in ((0, 1, (0.5, 2.0, 2.8)), (1, 1, (0.5, 2.0, 2.8, 3.3)), (1, 0, (0.5, 2.0))):
            for mult in mults:
                cs = race(g, special=100)
                calm(g, cs[0])
                item = drop(g, cs[0], kind, special, rear)
                if item is None:
                    say("reach %s: no item" % name)
                    next_race(g)
                    continue
                fac = f32(g, item + P.ITEM_FACTOR[kind])
                owner = g.u32(item + P.ITEM_FACTOR[kind] + P.ITEM_OWNER)
                time.sleep(0.4)
                self_hit = hit_state(g, cs[0])
                hit = try_hit(g, cs[who], item, y, reach * mult)
                say("reach %s %s (factor %.1f, owner %s) on %s at %.1f x %.1f = %.2f units: %s%s" % (
                    name, "special" if special else "stock", fac, "player" if owner == cs[0] else hex(owner),
                    "kart 1" if who else "its owner", mult, reach, reach * mult, "hit" if hit else "no hit",
                    ", the owner was hit at the drop" if self_hit else ""))
                next_race(g)
    cs = race(g, special=100)
    calm(g, cs[0])
    for special in (0, 1):
        before = {e[0] for e in S.entries(g) if e[0]}
        fire(g, cs[0], P.PU_BALL, special)
        time.sleep(0.1)
        new = [e[0] for e in S.entries(g) if e[0] and e[1] == P.PU_BALL and e[0] not in before]
        say("Glibberkugel %s: factor %s" % ("special" if special else "stock",
                                             new and round(f32(g, new[0] + P.ITEM_FACTOR[P.PU_BALL]), 2)))
        time.sleep(1.0)
    next_race(g)


def step_look(g):
    """Each item with a "Größe" dropped or thrown forward by player 1 standing on the grid, stock
    and special in two races, left where the game puts it: a picture 2.5 s later (the Wurfloch's
    flight is over by then)."""
    kinds = ((P.PU_FAKE, "Fakebox"), (P.PU_XFIELD, "X-Feld"), (P.PU_HOLE, "Wurfloch"), (P.PU_BALL, "Glibberkugel"))
    for kind, name in kinds:
        for special in (0, 1):
            cs = race(g, special=100)
            calm(g, cs[0])
            fire(g, cs[0], kind, special)
            time.sleep(2.5 if kind != P.PU_BALL else 0.4)
            tag = "special" if special else "stock"
            g.shot(os.path.join(outdir, "look_%s_%s.png" % (name, tag)))
            say("look %s %s: picture" % (name, tag))
            next_race(g)


def step_ahead(g):
    """A Fakebox and an X-Feld dropped by player 1 standing on the grid, stock and special, then
    moved AHEAD dist units (the element's position +10h and its model's +10h; the height stays
    where the game's ray put it on the ground): pictures at 6, 10 and 16 units, to see the
    special one three times as large, standing on the ground."""
    for kind, name in ((P.PU_FAKE, "Fakebox"), (P.PU_XFIELD, "X-Feld")):
        for special in (0, 1):
            for dist in (6.0, 10.0, 16.0):
                cs = race(g, special=100)
                calm(g, cs[0])
                item = drop(g, cs[0], kind, special, 0)
                tag = "special" if special else "stock"
                if item is None:
                    say("ahead %s %s: no item" % (name, tag))
                    next_race(g)
                    continue
                kp, ip = vec(g, cs[0] + 0x10), vec(g, item + 0x10)
                fx, fz = kp[0] - ip[0], kp[2] - ip[2]
                n = math.hypot(fx, fz) or 1.0
                fx, fz = fx / n, fz / n
                side = float(os.environ.get("AHEAD_SIDE", "0"))    # units to the side (the driver hides the middle)
                pos = struct.pack("<3f", kp[0] + fx * dist - fz * side, ip[1], kp[2] + fz * dist + fx * side)
                mdl = g.u32(item + P.ITEM_MODEL[kind])
                scale = vec(g, mdl + P.MODEL_SCALE)
                for _ in range(20):
                    g.write(item + 0x10, pos)
                    g.write(mdl + 0x10, pos)
                    time.sleep(0.02)
                time.sleep(0.3)
                g.shot(os.path.join(outdir, "ahead_%s_%s_%02d.png" % (name, tag, dist)))
                say("ahead %s %s at %.0f units: model scale %s, the item at y %.2f, the kart at y %.2f, kart hit %s" % (
                    name, tag, dist, tuple(round(x, 2) for x in scale), ip[1], kp[1], hit_state(g, cs[0])))
                next_race(g)


def hud_shots(g, tag, n=5):
    for k in range(n):
        g.shot(os.path.join(outdir, "%s_%d.png" % (tag, k)))
        time.sleep(0.3)


def step_glow(g, mode=1):
    cs = race(g, special=100, mode=mode)
    box, home = a_box(g)
    players = cs[:2] if mode == 3 else cs[:1]
    for c in players:
        g.write(c + P.CAR_HELD_POWERUP, struct.pack("<i", 0))
        take_box(g, c, box, home)
        time.sleep(1.2)
    time.sleep(3.0)
    tag = "glow2p" if mode == 3 else "glow"
    say("%s: held %s, km_spec %s" % (tag, [i32(g, c + P.CAR_HELD_POWERUP) for c in players],
                                    [g.read(km("km_spec") + kno(g, c), 1)[0] for c in players]))
    hud_shots(g, tag)
    if mode == 3:
        g.write(km("km_spec") + kno(g, cs[1]), b"\0")
        time.sleep(0.5)
        hud_shots(g, tag + "_p2stock", 2)
    g.write(km("km_spec") + kno(g, cs[0]), b"\0")
    if mode == 1:
        g.write(cs[1] + P.CAR_HELD_POWERUP, struct.pack("<i", P.PU_SHIELD))
        g.write(km("km_spec") + kno(g, cs[1]), b"\1")
    time.sleep(0.5)
    say("%s off: player 1 km_spec %d, kart 1 held %d km_spec %d" % (
        tag, g.read(km("km_spec") + kno(g, cs[0]), 1)[0], i32(g, cs[1] + P.CAR_HELD_POWERUP),
        g.read(km("km_spec") + kno(g, cs[1]), 1)[0]))
    hud_shots(g, tag + "_off", 2)
    next_race(g)


def step_many(g):
    import e2e_race as E
    cs = race(g, respawn=10, special=100, karts=50, track=0)
    E.take_over(g, 0)
    t_end = g.race_time() + 90
    seen = {}
    last = 0
    while g.race_time() < t_end:
        for e in S.entries(g):
            if e[0]:
                seen.setdefault(e[1], set()).add(e[0])
        if time.time() - last > 15:
            last = time.time()
            cs = K.cars(g)
            g.shot(os.path.join(outdir, "many_%d.png" % int(g.race_time())))
            say("  many at %.0f s: %d cars, specials held %d, active %d, player laps %s" % (
                g.race_time(), len(cs), sum(g.read(km("km_spec"), 64)), sum(g.read(km("km_spact"), 64)),
                vec(g, cs[0] + 0x258)))
        time.sleep(0.2)
    say("many: alive after 90 s; elements seen by kind %s" % {k: len(v) for k, v in sorted(seen.items())})


exe = os.path.join(T.GAME, "is_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
try:
    for st in steps:
        say("== " + st)
        if st == "glow2p":
            step_glow(g, mode=3)
        else:
            globals()["step_" + st](g)
finally:
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.kill()
    T.restore()
