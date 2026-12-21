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
  edge      the hit distance of Fakebox, X-Feld, Wurfloch, Glibberkugel on kart 1, stock and special, by
            halving (EDGE_TRIES, default 6; EDGE_KINDS: a comma list of names), with the model scale.
  owner     player 1 drops or throws each item with a size, stock and special, standing and at
            speed (OWNER_RUN s of full throttle first, env, default 3): hit by its own item?
  mark      the marker of special items (env MARK: bubble (default), none):
            Fakebox, X-Feld put ahead, Glibberkugel, Lenkrakete fired, Turbodose at full throttle,
            kart 1's Schutzschild: pictures.
  holeedge  the Wurfloch's reach on player 1 (its owner, after the grace) or kart 1 (HOLE_WHO
            player / kart), per "size:special" of HOLE_CASES (default 100:0,100:1,50:0,200:0;
            size the "Größe" cell of "Pro Item" in %): the hole dropped, grown to its full size
            (+5Ch), then moved to the kart's side at its own height, with its models (+60h the
            black disc, +64h; their frame rebuilt: +31h = 0), by halving (EDGE_TRIES): the edge
            against the disc's radius (HOLE_RADIUS x +5Ch); a picture of it beside the kart
            (_look), at each fall and at each miss.
  hudprobe  the HUD's item fields of player 0 every few ms after a box take ([0x5E8528]).
  glow2p    the same in a championship of two (mode 3): both players take a box.
  gold      the gold layer over the icon of a special item: each of the eight items held by player 1
            (car+270h, the Hud's shown item and km_spec written), special, then stock; three items
            with the layer's alpha 0, 0.15, 0.2, 0.25, 0.3 (GOLD_PUSH: the hex address of the layer's
            `push alpha` in the build's listing, the second `push 3E4CCCCDh` there (the first is the
            tile's blue); without it only the build's own alpha); no item held with km_spec 1.
  gold2p    the same in a championship of two: both special, player 2 stock, player 1 stock, none.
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


def factor(g, va):
    """3.0 for an element of a variant but "Normal" (since the variants the field holds its number), else 1.0."""
    return 3.0 if i32(g, va) else 1.0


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
            "special" if special else "stock", f32(g, r + 0x84), factor(g, r + P.ITEM_FACTOR[P.PU_MISSILE]), f32(g, r + 0x78)))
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
                fac = factor(g, item + P.ITEM_FACTOR[kind])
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
                                             new and factor(g, new[0] + P.ITEM_FACTOR[P.PU_BALL])))
        time.sleep(1.0)
    next_race(g)


def step_edge(g):
    """The hit distance of each item on kart 1 (the item put beside its centre, EDGE_TRIES halvings
    between 0 and 4 x SPEC_LEN, a new race per try), stock and special, with the item's model
    scale (+2Ch of its model; the Wurfloch's GS+60h size is in its own field +4Ch)."""
    tries = int(os.environ.get("EDGE_TRIES", "6"))
    kinds = ((P.PU_FAKE, "Fakebox", 0.80, 0), (P.PU_XFIELD, "X-Feld", 0.02, 0), (P.PU_HOLE, "Wurfloch", 0.70, 1),
             (P.PU_BALL, "Glibberkugel", 0.60, 1))
    only = os.environ.get("EDGE_KINDS")
    for kind, name, y, rear in kinds:
        if only and name not in only.split(","):
            continue
        for special in (0, 1):
            lo, hi = 0.0, 4.0 * P.SPEC_LEN[kind][2] * (3 if special else 1)
            scale = None
            for _ in range(tries):
                mid = (lo + hi) / 2
                cs = race(g, special=100)
                calm(g, cs[0])
                item = drop(g, cs[0], kind, special, rear)
                if item is None:
                    say("edge %s: no item" % name)
                    next_race(g)
                    continue
                if kind in P.ITEM_MODEL:
                    scale = f32(g, g.u32(item + P.ITEM_MODEL[kind]) + P.MODEL_SCALE)
                elif kind == P.PU_HOLE:
                    scale = f32(g, item + 0x4C)
                time.sleep(0.4)
                if try_hit(g, cs[1], item, y, mid):
                    lo = mid
                else:
                    hi = mid
                next_race(g)
            say("edge %s %s: hit up to %.2f, not from %.2f units beside the kart's centre (model scale %s)" % (
                name, "special" if special else "stock", lo, hi, scale and round(scale, 2)))


def step_pivot(g):
    """Where each item's model is drawn against the element: the element's position, its model's
    position +10h, offset +74h and +80h (fn 0x475F30 adds the rotated offset to the position)."""
    for kind, name, rear in ((P.PU_FAKE, "Fakebox", 0), (P.PU_XFIELD, "X-Feld", 0), (P.PU_BALL, "Glibberkugel", 1)):
        for special in (0, 1):
            cs = race(g, special=100)
            calm(g, cs[0])
            item = drop(g, cs[0], kind, special, rear)
            time.sleep(0.5)
            mdl = g.u32(item + P.ITEM_MODEL[kind])
            say("pivot %s %s: element %s, model pos %s, +74h %s, +80h %s, scale %s" % (
                name, "special" if special else "stock", fmt(vec(g, item + 0x10)), fmt(vec(g, mdl + 0x10)),
                fmt(vec(g, mdl + 0x74)), fmt(vec(g, mdl + 0x80)), fmt(vec(g, mdl + 0x2C))))
            next_race(g)


def step_holescale(g):
    """The Wurfloch's two models (+60h, +64h): their scale +2Ch, stock and special, 2 s after a drop."""
    for special in (0, 1):
        cs = race(g, special=100)
        calm(g, cs[0])
        item = drop(g, cs[0], P.PU_HOLE, special, 1)
        time.sleep(2.0)
        say("holescale %s: +4Ch %.2f, model +60h scale %s, model +64h scale %s, element %s" % (
            "special" if special else "stock", f32(g, item + 0x4C), fmt(vec(g, g.u32(item + 0x60) + 0x2C)),
            fmt(vec(g, g.u32(item + 0x64) + 0x2C)), fmt(vec(g, item + 0x10))) + ", +64h model +54h %.2f, +60h model +54h %.2f" % (f32(g, g.u32(item + 0x64) + 0x54), f32(g, g.u32(item + 0x60) + 0x54)))
        next_race(g)


def step_blink(g):
    """The gold tile behind the HUD's icon with km_spec of player 1 set: with no item held (car+270h
    -1, as after the finish, the blink of 1.14-pre) and with a Fakebox held: a picture of each."""
    cs = race(g, special=100)
    calm(g, cs[0])
    k = kno(g, cs[0])
    for held, tag in ((-1, "none"), (P.PU_FAKE, "fakebox"), (-1, "none_again")):
        for _ in range(20):
            g.write(km("km_spec") + k, b"\1")
            g.write(cs[0] + 0x270, struct.pack("<i", held))
            time.sleep(0.02)
        g.shot(os.path.join(outdir, "blink_%s.png" % tag))
        say("blink: held %d, km_spec 1: picture blink_%s.png" % (held, tag))
    next_race(g)


def step_grace(g):
    """The owner's grace: player 1 drops a special Fakebox, X-Feld and Wurfloch (and a stock one);
    the tool puts it on player 1 (0.5 units beside) at 0.5 s and, in a second race, at 2.0 s after
    the drop: hit or not (P.OWNER_GRACE)."""
    for kind, name, y, rear in ((P.PU_FAKE, "Fakebox", 0.80, 0), (P.PU_XFIELD, "X-Feld", 0.02, 0), (P.PU_HOLE, "Wurfloch", 0.70, 1)):
        for special in (1, 0):
            for at in (0.5, 2.0):
                cs = race(g, special=100)
                calm(g, cs[0])
                t0 = time.time()
                item = drop(g, cs[0], kind, special, rear)
                while time.time() - t0 < at:
                    time.sleep(0.01)
                hit = try_hit(g, cs[0], item, y, 0.5)
                say("grace %s %s on its owner %.1f s after the drop: %s" % (
                    name, "special" if special else "stock", at, "hit" if hit else "no hit"))
                next_race(g)


def fmt(v):
    return "(%s)" % ", ".join("%.2f" % x for x in v)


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


def step_owner(g):
    """Does player 1 get hit by its own item? Fakebox, X-Feld, Wurfloch dropped (rear) and thrown,
    Glibberkugel rear and front, stock and special, standing and at speed (full throttle for
    OWNER_RUN s before the fire and on after it): player 1's hit state for 3 s after the fire, the
    closest distance between it and the item, and a picture 0.3 s after the fire."""
    run = float(os.environ.get("OWNER_RUN", "3"))
    kinds = ((P.PU_FAKE, "Fakebox", 0), (P.PU_XFIELD, "X-Feld", 0), (P.PU_HOLE, "Wurfloch-drop", 1),
             (P.PU_HOLE, "Wurfloch-throw", 0), (P.PU_BALL, "Glibberkugel-rear", 1), (P.PU_BALL, "Glibberkugel-front", 0))
    only = os.environ.get("OWNER_KINDS")
    for kind, name, rear in kinds:
        if only and name not in only.split(","):
            continue
        for special in (0, 1):
            for speed in (0, 1):
                cs = race(g, special=100)
                calm(g, cs[0])
                if speed:
                    g.write(INJECT, struct.pack("<3f", 0, 0, 1))
                    time.sleep(run)
                v0 = math.hypot(*vec(g, cs[0] + P.CAR_VELOCITY)[::2])
                item = drop(g, cs[0], kind, special, rear)
                hit, closest, t0, shot = False, 1e9, time.time(), False
                while time.time() - t0 < 3.0:
                    if item and g.read(item + 0x44, 1)[0]:
                        kp, ip = vec(g, cs[0] + 0x10), vec(g, item + 0x10)
                        closest = min(closest, math.dist(kp, ip))
                    hit = hit or hit_state(g, cs[0])
                    if not shot and time.time() - t0 > 0.3:
                        g.shot(os.path.join(outdir, "owner_%s_%s_%s.png" % (name, "special" if special else "stock", "speed" if speed else "stand")))
                        shot = True
                    time.sleep(0.01)
                g.write(INJECT, struct.pack("<3f", 0, 0, 0))
                say("owner %s %s %s (%.0f u/s): %s, closest %.2f" % (
                    name, "special" if special else "stock", "at speed" if speed else "standing", v0,
                    "HIT" if hit else "not hit", closest))
                next_race(g)


def place_ahead(g, car, item, kind, dist, side=0.0):
    kp, ip = vec(g, car + 0x10), vec(g, item + 0x10)
    fx, fz = kp[0] - ip[0], kp[2] - ip[2]
    n = math.hypot(fx, fz) or 1.0
    fx, fz = fx / n, fz / n
    pos = struct.pack("<3f", kp[0] + fx * dist - fz * side, ip[1], kp[2] + fz * dist + fx * side)
    mdl = g.u32(item + P.ITEM_MODEL[kind]) if kind in P.ITEM_MODEL else 0
    for _ in range(10):
        g.write(item + 0x10, pos)
        if mdl:
            g.write(mdl + 0x10, pos)
        time.sleep(0.02)


def step_mark(g):
    """The marker of special items (MARK env: "bubble" (default) and / or "none", km_mark 0):
    a special Fakebox, X-Feld and Wurfloch put 10 units ahead (5 to the side), a special
    Glibberkugel and Lenkrakete fired forward, a special Turbodose at full throttle (no bubble
    expected), kart 1 with a special Schutzschild; then at race speed: player 1 drives at full
    throttle at a special Fakebox, X-Feld, Wurfloch put 45 units ahead, 3 to the side (pictures
    every 0.25 s)."""
    names = os.environ.get("MARK", "bubble").split(",")
    for name in names:
        proto = P.MARK_PROTO if name == "bubble" else 0
        def setup():
            cs = race(g, special=100)
            g.write(km("km_mark"), struct.pack("<I", proto))
            calm(g, cs[0])
            return cs
        for kind, kname, rear in ((P.PU_FAKE, "Fakebox", 0), (P.PU_XFIELD, "X-Feld", 0), (P.PU_HOLE, "Wurfloch", 1)):
            cs = setup()
            item = drop(g, cs[0], kind, 1, rear)
            if item:
                place_ahead(g, cs[0], item, kind, 10.0, -5.0)
            for k in range(2):
                time.sleep(0.35)
                g.shot(os.path.join(outdir, "mark_%s_%s_%d.png" % (name, kname, k)))
            say("mark %s %s: pictures" % (name, kname))
            next_race(g)
        for kind, kname, waits in ((P.PU_BALL, "Glibberkugel", (0.15, 0.35, 0.6)), (P.PU_MISSILE, "Lenkrakete", (0.3, 0.7, 1.2))):
            cs = setup()
            fire(g, cs[0], kind, 1)
            t0 = time.time()
            for k, w in enumerate(waits):
                while time.time() - t0 < w:
                    time.sleep(0.005)
                g.shot(os.path.join(outdir, "mark_%s_%s_%d.png" % (name, kname, k)))
            say("mark %s %s: pictures" % (name, kname))
            next_race(g)
        cs = setup()
        g.write(INJECT, struct.pack("<3f", 0, 0, 1))
        time.sleep(2.0)
        fire(g, cs[0], 7, 1)
        time.sleep(0.4)
        g.shot(os.path.join(outdir, "mark_%s_Turbodose.png" % name))
        g.write(INJECT, struct.pack("<3f", 0, 0, 0))
        say("mark %s Turbodose: picture, speed %.0f u/s" % (name, math.hypot(*vec(g, cs[0] + P.CAR_VELOCITY)[::2])))
        next_race(g)
        cs = setup()
        fire(g, cs[1], P.PU_SHIELD, 1)
        for k in range(2):
            time.sleep(0.5)
            g.shot(os.path.join(outdir, "mark_%s_Schutzschild_%d.png" % (name, k)))
        say("mark %s Schutzschild: pictures" % name)
        next_race(g)
        for kind, kname, rear in ((P.PU_FAKE, "Fakebox", 0), (P.PU_XFIELD, "X-Feld", 0), (P.PU_HOLE, "Wurfloch", 1)):
            cs = setup()
            item = drop(g, cs[0], kind, 1, rear)
            if item:
                place_ahead(g, cs[0], item, kind, 45.0, 3.0)
            g.write(INJECT, struct.pack("<3f", 0, 0, 1))
            for k in range(6):
                time.sleep(0.25)
                g.shot(os.path.join(outdir, "mark_%s_speed_%s_%d.png" % (name, kname, k)))
            g.write(INJECT, struct.pack("<3f", 0, 0, 0))
            say("mark %s at speed %s: pictures, %.0f u/s" % (name, kname, math.hypot(*vec(g, cs[0] + P.CAR_VELOCITY)[::2])))
            next_race(g)


def hole_race(g, size, special):
    """A race with the Wurfloch's "Größe" cell at size % ("Pro Item" on) and "Spezial-Items" 100 %."""
    cells = list(P.item_std_values())
    cells[{c: k for k, c in enumerate(P.ITEM_CELLS)}[(P.ITEM_COL_SIZE, P.PU_HOLE)]] = size
    g.write(g.gp + P.ITEM_PERITEM_VALUE, struct.pack("<i", 1))
    g.write(g.gp + P.ITEM_CELL_VALUES, struct.pack("<%di" % len(cells), *cells))
    g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))
    return race(g, special=100, karts=int(os.environ.get("HOLE_KARTS", "1")))   # 1 is not a valid count: the game takes its own, player 1 near the back of the grid, so no kart behind falls in first


def step_holeedge(g):
    tries = int(os.environ.get("EDGE_TRIES", "6"))
    who = os.environ.get("HOLE_WHO", "player")
    for case in os.environ.get("HOLE_CASES", "100:0,100:1,50:0,200:0").split(","):
        size, special = (int(x) for x in case.split(":"))
        tag = "hole_%d_%s_%s" % (size, "special" if special else "stock", who)
        lo, hi, r, dy = 0.0, None, None, None
        for k in range(tries):
            cs = hole_race(g, size, special)
            calm(g, cs[0])
            target = cs[0] if who == "player" else cs[1]
            item = drop(g, cs[0], P.PU_HOLE, special, 1)
            if item is None:
                say("holeedge %s: no item" % tag)
                next_race(g)
                continue
            t0 = time.time()                                   # grown to its full size, past the owner's grace
            last = -1
            while time.time() - t0 < 4:
                cur = f32(g, item + P.HOLE_SIZE)
                if cur == last and time.time() - t0 > 1.8:
                    break
                last = cur
                time.sleep(0.1)
            r = P.HOLE_RADIUS * f32(g, item + P.HOLE_SIZE)
            if hi is None:
                hi = 2.0 * r + 1.0
            mid = (lo + hi) / 2
            calm(g, target)
            hp, cp = vec(g, item + 0x10), vec(g, target + 0x10)
            dy = hp[1] - cp[1]
            fx, fz = cp[0] - hp[0], cp[2] - hp[2]               # the hole lies behind: the kart's forward
            n = math.hypot(fx, fz) or 1.0
            sx, sz = -fz / n, fx / n                            # its side
            hit = False
            mdls = [m for m in (g.u32(item + 0x60), g.u32(item + 0x64)) if m]   # its models: the look goes along
            if k == 0:                                          # a look at it beside the kart, out of reach
                for _ in range(10):
                    cp = vec(g, target + 0x10)
                    pos = struct.pack("<3f", cp[0] + sx * (r + 2.5) + fx / n * 2, hp[1], cp[2] + sz * (r + 2.5) + fz / n * 2)
                    for m in mdls:
                        g.write(m + 0x10, pos)
                        g.write(m + 0x31, b"\0")              # its frame: rebuilt from +10h (as 0x45588B does)
                    g.write(item + 0x10, pos)
                    time.sleep(0.02)
                g.shot(os.path.join(outdir, "%s_look.png" % tag))
            for _ in range(25):
                cp = vec(g, target + 0x10)
                pos = struct.pack("<3f", cp[0] + sx * mid, hp[1], cp[2] + sz * mid)
                for m in mdls:
                    g.write(m + 0x10, pos)
                    g.write(m + 0x31, b"\0")
                g.write(item + 0x10, pos)
                time.sleep(0.02)
                if hit_state(g, target):
                    hit = True
                    g.shot(os.path.join(outdir, "%s_fall_%.2f.png" % (tag, mid)))
                    break
            if hit:
                lo = mid
            else:
                g.shot(os.path.join(outdir, "%s_miss_%.2f.png" % (tag, mid)))
                hi = mid
            say("  %s try %d: %.2f beside, height %+.2f: %s" % (tag, k, mid, dy, "fall" if hit else "no fall"))
            next_race(g)
        say("holeedge %s: falls up to %.2f, not from %.2f units beside (the disc's radius %.2f = %.2f x the size; "
            "the hole %+.2f above the kart's centre)" % (tag, lo, hi or 0, r or 0, P.HOLE_RADIUS, dy or 0))


def step_holedisc(g):
    """The black disc's size on the road: a special Wurfloch (no hit on its owner for 1.5 s) of
    "Größe" HOLE_DISC % (default 20,30) put on player 1's centre 0.6 s after the drop, with its
    models; pictures, the size +5Ch."""
    for size in (int(x) for x in os.environ.get("HOLE_DISC", "20,30").split(",")):
        cs = hole_race(g, size, 1)
        calm(g, cs[0])
        item = drop(g, cs[0], P.PU_HOLE, 1, 1)
        if item is None:
            say("holedisc %d: no item" % size)
            next_race(g)
            continue
        hp = vec(g, item + 0x10)
        mdls = [m for m in (g.u32(item + 0x60), g.u32(item + 0x64)) if m]
        for k in range(12):
            cp = vec(g, cs[0] + 0x10)
            pos = struct.pack("<3f", cp[0], hp[1], cp[2])
            for m in mdls:
                g.write(m + 0x10, pos)
                g.write(m + 0x31, b"\0")
            g.write(item + 0x10, pos)
            time.sleep(0.05)
            if k in (6, 11):
                g.shot(os.path.join(outdir, "holedisc_%d_%d.png" % (size, k)))
        say("holedisc %d %%: size %.2f, hit %s" % (size, f32(g, item + P.HOLE_SIZE), hit_state(g, cs[0])))
        next_race(g)


def step_holeside(g):
    """Where the black disc's edge is: a special Wurfloch of "Größe" HOLE_SIDE_SIZE % (default 20)
    on its owner in its grace, put beside player 1's centre at HOLE_SIDE_K x its size (default
    0.65, 0.72, 0.79, 0.86, 0.93) to the kart's side, both sides; a picture each."""
    size = int(os.environ.get("HOLE_SIDE_SIZE", "20"))
    ks = [float(x) for x in os.environ.get("HOLE_SIDE_K", "0.65,0.72,0.79,0.86,0.93").split(",")]
    ahead = float(os.environ.get("HOLE_SIDE_AHEAD", "0"))   # units ahead of the kart (the disc whole on the picture)
    for side in (1, -1):
        cs = hole_race(g, size, 1)
        calm(g, cs[0])
        item = drop(g, cs[0], P.PU_HOLE, 1, 1)
        if item is None:
            say("holeside: no item")
            next_race(g)
            continue
        hp, cp = vec(g, item + 0x10), vec(g, cs[0] + 0x10)
        fx, fz = cp[0] - hp[0], cp[2] - hp[2]
        n = math.hypot(fx, fz) or 1.0
        sx, sz = -fz / n * side, fx / n * side
        mdls = [m for m in (g.u32(item + 0x60), g.u32(item + 0x64)) if m]
        t0 = time.time()                                    # grown (10 units a second)
        while f32(g, item + P.HOLE_SIZE) < 0.01 * size * 2.5 * 3 - 0.01 and time.time() - t0 < 1.0:
            time.sleep(0.02)
        sz_now = f32(g, item + P.HOLE_SIZE)
        for k in ks:
            d = k * sz_now
            for _ in range(4):
                cp = vec(g, cs[0] + 0x10)
                pos = struct.pack("<3f", cp[0] + sx * d + fx / n * ahead, hp[1], cp[2] + sz * d + fz / n * ahead)
                for m in mdls:
                    g.write(m + 0x10, pos)
                    g.write(m + 0x31, b"\0")
                g.write(item + 0x10, pos)
                time.sleep(0.03)
            time.sleep(0.3)
            g.shot(os.path.join(outdir, "holeside_%d_%s_%.2f.png" % (size, "r" if side > 0 else "l", k)))
        say("holeside %d %% side %d: size %.2f, hit %s" % (size, side, sz_now, hit_state(g, cs[0])))
        next_race(g)


def step_holedrop(g):
    """A Wurfloch dropped behind by player 1 standing, normal and special, "Größe" HOLE_DROP_SIZES %
    (default 100,200,400): its distance from the kart (horizontal), its size, the disc's radius,
    and whether its owner falls in within 2.5 s; a picture."""
    for size in (int(x) for x in os.environ.get("HOLE_DROP_SIZES", "100,200,400").split(",")):
        for special in (0, 1):
            cs = hole_race(g, size, special)
            calm(g, cs[0])
            item = drop(g, cs[0], P.PU_HOLE, special, 1)
            if item is None:
                say("holedrop %d %% %d: no item" % (size, special))
                next_race(g)
                continue
            hit, t0 = False, time.time()
            while time.time() - t0 < 2.5 and not hit:
                hit = hit_state(g, cs[0])
                time.sleep(0.05)
            hp, cp = vec(g, item + 0x10), vec(g, cs[0] + 0x10)
            g.shot(os.path.join(outdir, "holedrop_%d_%s.png" % (size, "special" if special else "stock")))
            sz = f32(g, item + P.HOLE_SIZE)
            say("holedrop %d %% %s: %.2f units behind, size %.2f, disc radius %.2f: %s" % (
                size, "special" if special else "stock", math.hypot(hp[0] - cp[0], hp[2] - cp[2]), sz,
                P.HOLE_RADIUS * sz, "its owner fell in" if hit else "no fall"))
            next_race(g)


def step_hudprobe(g):
    """The HUD's roulette: player 1 takes a box (Spezial-Items 100 %), then for 4 s every few ms
    the Hud's fields of player 0 ([0x5E8528]: +8, +10h, +18h floats, +20h, +28h, +30h, +38h the
    shown item, +40h, +84h dwords, +48h byte), car+270h and km_spec; a line at each change."""
    cs = race(g, special=100)
    calm(g, cs[0])
    for take in range(2):
        box, home = a_box(g)
        took = take_box(g, cs[0], box, home)
        say("hudprobe take %d at race clock %s" % (take, took))
        last, t0 = None, time.time()
        while time.time() - t0 < 4.0:
            hud = g.u32(0x5E8528)
            if hud:
                fl = [round(f32(g, hud + o), 3) for o in (0x8, 0x10, 0x18)]
                dw = [i32(g, hud + o) for o in (0x20, 0x28, 0x30, 0x38, 0x40, 0x84)]
                by = g.read(hud + 0x48, 1)[0]
                cur = (fl, dw, by, i32(g, cs[0] + 0x270), g.read(km("km_spec") + kno(g, cs[0]), 1)[0])
                if cur != last:
                    say("  %.3f s: floats +8/+10/+18 %s, +20/+28/+30/+38/+40/+84 %s, +48 %d, car+270h %d, km_spec %d" % (
                        time.time() - t0, cur[0], cur[1], cur[2], cur[3], cur[4]))
                    last = cur
            time.sleep(0.003)
        S.fire(g, cs[0], i32(g, cs[0] + 0x270)) if i32(g, cs[0] + 0x270) >= 0 else None
        time.sleep(1.0)
        say("  after the fire: car+270h %d, km_spec %d, shown %d" % (
            i32(g, cs[0] + 0x270), g.read(km("km_spec") + kno(g, cs[0]), 1)[0], i32(g, g.u32(0x5E8528) + 0x38)))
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


def hold(g, player, car, kind, special):
    """Player <player> holds <kind> (-1 none): the car's item, the Hud's shown one, km_spec."""
    g.write(car + P.CAR_HELD_POWERUP, struct.pack("<i", kind))
    g.write(g.u32(0x5E8528) + P.HUD_SHOWN + 4 * player, struct.pack("<i", kind))
    g.write(km("km_spec") + kno(g, car), bytes([special]))


def step_gold(g, mode=1):
    cs = race(g, special=100, mode=mode)
    tag = "gold2p" if mode == 3 else "gold"

    def shot(name):
        time.sleep(0.25)
        g.shot(os.path.join(outdir, "%s_%s.png" % (tag, name)))
        say("%s %s: held %s, shown %s, km_spec %s" % (
            tag, name, [i32(g, c + P.CAR_HELD_POWERUP) for c in cs[:2]],
            [i32(g, g.u32(0x5E8528) + P.HUD_SHOWN + 4 * k) for k in (0, 1)],
            [g.read(km("km_spec") + kno(g, c), 1)[0] for c in cs[:2]]))
    if mode == 3:
        for name, (k1, s1), (k2, s2) in (("both", (0, 1), (5, 1)), ("p2stock", (2, 1), (3, 0)),
                                         ("p1stock", (4, 0), (6, 1)), ("p2none", (7, 1), (-1, 1)),
                                         ("none", (-1, 1), (-1, 1))):
            hold(g, 0, cs[0], k1, s1)
            hold(g, 1, cs[1], k2, s2)
            shot(name)
        return next_race(g)
    for kind in range(8):
        for special in (1, 0):
            hold(g, 0, cs[0], kind, special)
            shot("%d_%s" % (kind, "special" if special else "stock"))
    hold(g, 0, cs[0], -1, 1)
    shot("none")
    push = int(os.environ.get("GOLD_PUSH", "0"), 16)
    if push:
        code = g.read(push, 5)
        # alpha and blue are both 0.2 here: two equal pushes in a row
        assert code[0] == 0x68 and g.read(push + 5, 5) == code and abs(struct.unpack("<f", code[1:])[0] - P.GOLD_ALPHA) < 1e-6, code.hex()
        for kind in (0, 3, 5):
            hold(g, 0, cs[0], kind, 1)
            for alpha in (0.0, 0.15, 0.2, 0.25, 0.3):
                g.write(push + 1, struct.pack("<f", alpha))
                shot("a%02d_%d" % (round(alpha * 100), kind))
        g.write(push, code)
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
        elif st == "gold2p":
            step_gold(g, mode=3)
        else:
            globals()["step_" + st](g)
finally:
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.kill()
    T.restore()
