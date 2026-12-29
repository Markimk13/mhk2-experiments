"""The traps of the challenge of two players (1.14, #45; payload/traps.py) in a sandbox game. No keyboard, focus or mouse.
usage: challenge_traps.py <build dir> <out dir> [--prepared] [prep] [boxes] [lay] [second] [turns] [start] [behind] [others] [saved] [line] [many] [full]

boxes    the first player's race has item boxes, they give only traps in place of the Turbodose; with the switch off none.
lay      traps laid on the way of the first player: at the next try they lie at the same places; a hit one never again; a try that is slower
         or is broken off changes nothing, a faster one brings its own traps.
second   the second player: no boxes, the traps at the same places, the phantom drives through them; each hit; the next tries.
turns    giving up without and with a time; a new round begins without traps, the other player has the boxes then.
start    traps where the karts start: what happens in the countdown.
behind   the computer drives behind the finish line: a trap that it hits counts as not hit.
others   with the switch on: a race with one player has no boxes; what a round with traps changes in the statistics.
saved    the traps and the switch in the file of the open round: the game closed between the turns and killed in both; damaged, cut off, old files.
line     pictures of the line "Fallen" top right for both players, on the pause page and in the rear view (--res WxH: another window).
many     ten rounds in one game with 32 traps: elements, bodies of the physics world, frame time.
full     more traps than there is room for.

Karts are not steered: a box is put onto the kart, and it is set down with set_kart. The switch is km_trapon.
"""
import collections
import os
import re
import struct
import sys
import time

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import challenge_two as CT
import kart_size_test as K
import stats_test as S

P, check, f32, i32, km, fld, shot, press = CT.P, CT.check, CT.f32, CT.i32, CT.km, CT.fld, CT.shot, CT.press
NAMES = {P.PU_HOLE: "Wurfloch", P.PU_FAKE: "Fakebox", P.PU_XFIELD: "X-Feld"}
VT = {v[1]: k for k, v in P.TRAP_KINDS.items()}
BOX_ON = 0x68                                      # an item box: 1 while it can be taken
CARS = K.cars
START = (279.34, -186.65)                          # where the kart stands on the stretch CT.STRAIGHT
RALLYE = 7                                         # the preset of every round here
LONG = 0.5                                         # a stretch that no test drives to its end


def fresh(g):
    """A new round with all presets, both players on Rallye: the plan of the drives fits it (the three offers are random)."""
    CT.fresh(g, offer=False)
    for k in range(2):
        g.write(g.gp + P.TP_PICKS + 4 * k, struct.pack("<I", P.CH_PICK_MAGIC << 16 | P.CH_PICK_OWN << 8 | RALLYE))
    CT.type_seed(g, CT.STRAIGHT)


def switch(g, on):
    """The row "Fallen": this round and the next ones."""
    g.write(fld("km_trapon"), struct.pack("<I", on))
    CT.F.put_set(g, False, traps=on)


def vec(g, a):
    return struct.unpack("<3f", g.read(a, 12))


def elements(g):
    """The traps on the road: [(element, kind)]."""
    st = g.race_state()
    a, b = struct.unpack("<II", g.read(st + P.ELEMENTS + 4, 8))
    raw = struct.unpack("<%dI" % ((b - a) // 4), g.read(a, b - a)) if b > a else ()
    return [(e, VT[g.u32(e)]) for e in raw if e and g.u32(e) in VT]


def boxes(g):
    """The item boxes of this race."""
    st = g.race_state()
    a, b = struct.unpack("<II", g.read(st + P.ELEMENTS + 4, 8))
    return [e for e in struct.unpack("<%dI" % ((b - a) // 4), g.read(a, b - a)) if e and g.u32(e) == S.BOX_VTABLE] if b > a else []


def take(g, box):
    """The box onto the player's kart until it is taken: the item in the hand."""
    home, car = g.read(box + 0x10, 12), g.car()
    t0 = time.time()
    while g.read(box + BOX_ON, 1)[0] and time.time() - t0 < 2.0:
        g.write(box + 0x10, g.read(car + 0x10, 12))
        time.sleep(0.01)
    taken = not g.read(box + BOX_ON, 1)[0]
    g.write(box + 0x10, home)
    time.sleep(0.05)
    return i32(g, car + P.CAR_HELD_POWERUP) if taken else None


def boxes_part(g):
    fresh(g)
    CT.start(g, LONG)
    check("switch off: no box in the first player's race", boxes(g) == [])
    CT.pause_leave(g, CT.pause(g)[0])
    fresh(g)
    switch(g, 1)
    CT.start(g, LONG)
    time.sleep(0.5)
    bs = boxes(g)
    check("switch on: item boxes in the first player's race", len(bs) > 10, "%d" % len(bs))
    print("   held at the start:", i32(g, g.car() + P.CAR_HELD_POWERUP))
    shot(g, "boxes_first")
    got, row = collections.Counter(), ""
    for k in range(60):
        box = bs[k % len(bs)]
        g.write(box + BOX_ON, b"\1")
        item = take(g, box)
        got[item] += 1
        row += str(item)
    check("60 boxes: only the traps, in place of the Turbodose too", set(got) == set(P.ITEM_TRAPS), "%r %s" % (dict(got), row))
    for kind in P.ITEM_TRAPS:
        n = len(elements(g))
        S.fire(g, g.car(), kind)
        time.sleep(1.5)
        el = elements(g)
        print("   fired", NAMES[kind], [(NAMES[k], [round(v, 2) for v in vec(g, e + 0x10)], g.read(e + 0x44, 1)[0]) for e, k in el], "car", [round(v, 2) for v in vec(g, g.car() + 0x10)])
        check("%s: laid on the road" % NAMES[kind], len(el) == n + 1)
    shot(g, "boxes_laid")
    take(g, bs[0])
    restart(g)
    now = boxes(g)
    check("the next try: the boxes are all there again, the Turbodose in the hand, what was laid is gone", len(now) == len(bs) and all(g.read(b + BOX_ON, 1)[0] for b in now)
          and i32(g, g.car() + P.CAR_HELD_POWERUP) == P.PU_TURBO and elements(g) == [], "%d, %d, %s" % (len(now), i32(g, g.car() + P.CAR_HELD_POWERUP), show(on_road(g))))


def held(g):
    """km_traps: [(kind, position, rotation)] of the round, None where there is none."""
    raw = g.read(fld("km_traps"), P.TRAPS_N * P.TRAP_SIZE)
    rows = [struct.unpack_from("<I7f", raw, P.TRAP_SIZE * k) for k in range(P.TRAPS_N)]
    return [(r[0], r[1:4], r[4:]) if r[0] else None for r in rows]


def on_road(g):
    """What the elements on the road are: [(kind, position, rotation)]."""
    return [(k, vec(g, e + 0x10), struct.unpack("<4f", g.read(e + 0x1C, 16))) for e, k in elements(g)]


def same(a, b):
    """The same traps at the same places. (A Fakebox turns, so its rotation does not count.)"""
    a, b = sorted(x for x in a if x), sorted(x for x in b if x)
    return len(a) == len(b) and all(x[0] == y[0] and max(abs(p - q) for p, q in zip(x[1], y[1])) < 1e-3
                                    and (x[0] == P.PU_FAKE or max(abs(p - q) for p, q in zip(x[2], y[2])) < 1e-3) for x, y in zip(a, b))


def show(rows):
    return " ".join("%s(%.1f %.2f %.1f)" % ((NAMES[r[0]],) + tuple(r[1])) for r in rows if r) or "none"


def put(g, rows):
    """These (kind, x, z) are the traps of the round: heights and rotations as the game gives them on the straight."""
    how = {P.PU_HOLE: (0.80, (0.70711, 0.70711, 0.0, 0.0)), P.PU_FAKE: (0.70, (0.0, 0.0, 1.0, 0.0)), P.PU_XFIELD: (0.0, (0.70711, -0.70711, 0.0, 0.0))}
    data = b"".join(struct.pack("<I3f4f", kind, x, how[kind][0], z, *how[kind][1]) for kind, x, z in rows)
    g.write(fld("km_traps"), data.ljust(P.TRAPS_N * P.TRAP_SIZE, b"\0"))


def ahead(m, side=0.0):
    """A place on the straight, m metres in front of the start."""
    d = (0.9846, 0.1746)
    return START[0] + m * d[0] - side * d[1], START[1] + m * d[1] + side * d[0]


def lay_run(g, plan=(), wait=0.0):
    """A try on full throttle that lays these (seconds of the race, kind), to the result list: (time, the traps at the finish)."""
    time.sleep(wait)
    t1 = g.race_time()
    best = CT.kf(g, "km_tptime", CT.turn(g)) if km(g, "km_tpphase") == P.TP_FIRST else -1.0
    stood = [h for h in held(g) if h]
    CT.throttle(g, 1.0)
    for t, kind in plan:
        t0 = time.time()
        while g.race_time() < t1 + t and time.time() - t0 < 10:
            time.sleep(0.003)
        S.fire(g, g.car(), kind)
    run = CT.cross(g)
    at_finish = on_road(g)
    set_ = sum(1 for h in held(g) if h and not any(same([h], [s]) for s in stood)) if best == 0.0 or run < best else 0
    if PICTURE:                                                          # behind the finish line
        time.sleep(0.3)
        shot(g, PICTURE + "_line")
    ok, _ = CT.F.finish_state(g)
    check("the result pages", ok)
    want = CT.says(P.TXT_TP_R_NEW_TRAPS, CT.says(P.TXT_TRAPS_SET + (set_ > 1), set_))                   # how many this try has added: with a new best time of the first player only
    said = [CT.C.untag(t) for _, t in CT.PL.items(g, g.overlay())]
    check("the result page: %s" % (repr(want) if set_ else "no line about the traps"), (want in said) if set_ else not any(re.search(CT.says(P.TXT_TRAPS_SET + k).replace("%d", r"\d+"), t) for k in (0, 1) for t in said), repr(said))
    if PICTURE:
        shot(g, PICTURE + "_result")
    g.select(0)
    time.sleep(0.8)
    return run, at_finish


def new_round(g, length=0.015):
    fresh(g)
    switch(g, 1)
    CT.start(g, length)


def restart(g):
    """"Rennen wiederholen" of the pause page."""
    CT.throttle(g, 0.0)
    CT.begin(g, lambda: g.r.call(0x004061E0, ecx=g.race_state()))


def hits(g, secs):
    """Full throttle for that long: [(race time, kind)] of the traps that go out of the round, and the animations of the kart."""
    CT.throttle(g, 1.0)
    before, gone, anims, t0 = held(g), [], [], time.time()
    while time.time() - t0 < secs and g.race_phase() == 2:
        now, anim = held(g), i32(g, g.car() + 0x29C)
        gone += [(round(g.race_time(), 2), b[0]) for b, n in zip(before, now) if b and not n]
        if not anims or anims[-1] != anim:
            anims.append(anim)
        before = now
        time.sleep(0.005)
    CT.throttle(g, 0.0)
    return gone, anims


PICTURE = ""                                                             # lay_run takes pictures with this name
PLAN = [(0.0, P.PU_FAKE), (0.4, P.PU_HOLE), (0.8, P.PU_XFIELD)]


def lay_part(g):
    global PICTURE
    new_round(g)
    PICTURE = "lay_three"
    run, end = lay_run(g, PLAN, 0.4)
    PICTURE = ""
    check("three traps laid; the round has them", same(held(g), end) and len(end) == 3, show(held(g)))
    CT.again(g)
    check("the next try: they lie there again", same(on_road(g), end), show(on_road(g)))
    shot(g, "lay_first_again")
    lay_run(g, [(0.0, P.PU_XFIELD)], 1.5)
    check("a slower try that hit some and laid one more: the round has what is left of the three", 0 < len([h for h in held(g) if h]) < 3 and all(any(same([h], [e]) for e in end) for h in held(g) if h), show(held(g)))
    left = [h for h in held(g) if h]
    CT.again(g)
    check("... and the next try only these", same(on_road(g), left), show(on_road(g)))
    S.fire(g, g.car(), P.PU_XFIELD)
    time.sleep(0.5)
    restart(g)
    check("broken off on the pause page: these again", same(on_road(g), left) and same(held(g), left), show(on_road(g)))
    CT.set_time(g, 0, 60.0)
    PICTURE = "lay_none"
    run, end = lay_run(g, (), 0.0)
    check("a new best time that adds none", same([h for h in held(g) if h], end), show(held(g)))
    left = [h for h in held(g) if h]
    CT.again(g)
    CT.set_time(g, 0, 60.0)
    PICTURE = "lay_one"
    run, end = lay_run(g, [(0.0, P.PU_XFIELD)], 0.6)
    PICTURE = ""
    now = [h for h in held(g) if h]
    check("a new best time: its own trap and all that stood before it", same(now, end) and now[-1][0] == P.PU_XFIELD and all(any(same([h], [o]) for o in left) for h in now[:-1]), show(held(g)))
    CT.again(g)
    check("... on the road too", same(on_road(g), now), show(on_road(g)))
    CT.pause_leave(g, CT.pause(g)[0])
    pile_part(g)


def pile_part(g):
    """Two traps with each new best time, beside the way: 2, 4, 6; the second player gets all of them."""
    new_round(g)
    stood = []
    for k in range(3):
        if k:
            CT.again(g)
            CT.set_time(g, 0, 60.0)
        for j in range(2):                                               # (moved behind the start by the test: no kart meets them)
            S.fire(g, g.car(), P.PU_XFIELD if j else P.PU_FAKE)
            time.sleep(0.4)
            e = elements(g)[-1][0]
            x, z = ahead(-6.0 - 4 * k, 5.0 - 10 * j)
            g.write(e + 0x10, struct.pack("<3f", x, vec(g, e + 0x10)[1], z))
        run, end = lay_run(g, (), 0.2)
        now = [h for h in held(g) if h]
        check("new best time %d: %d traps, the ones before among them" % (k + 1, len(now)), same(now, end) and all(any(same([o], [h]) for h in now) for o in stood) and len(now) == 2 * (k + 1), show(now))
        stood = now
    CT.out_of_race(g)
    CT.start(g, 0.015)
    check("the second player gets all of them", same(on_road(g), stood) and len(stood) == 6, show(on_road(g)))


def second_part(g):
    new_round(g)
    run, end = lay_run(g, PLAN, 0.4)
    CT.out_of_race(g)
    check("the second player's page", km(g, "km_tpphase") == P.TP_SECOND)
    CT.start(g, 0.015)
    check("the second player: no item boxes, the three traps at the same places", boxes(g) == [] and same(on_road(g), end), "%d boxes, %s" % (len(boxes(g)), show(on_road(g))))
    check("... and the phantom of the first one", CT.phantom(g) is not None and len(CARS(g)) > 1)
    shot(g, "second_start")
    time.sleep(4.0)
    check("the phantom has driven through: nothing is gone", same(held(g), end) and same(on_road(g), end), show(on_road(g)))
    kinds = []
    for kind in (P.PU_FAKE, P.PU_XFIELD, P.PU_HOLE):
        put(g, [(kind, *ahead(14)), (P.PU_XFIELD, *ahead(6, 6))])
        restart(g)
        check("%s in the way" % NAMES[kind], len(elements(g)) == 2, show(on_road(g)))
        gone, anims = hits(g, 2.5)
        kinds.append(kind)
        check("... hit: gone, the other one is not", [k for _, k in gone] == [kind] and [h[0] for h in held(g) if h] == [P.PU_XFIELD], "%r animations %r" % (gone, anims))
        shot(g, "second_hit_%d" % kind)
        restart(g)
        check("... not there at the next try", [r[0] for r in on_road(g)] == [P.PU_XFIELD], show(on_road(g)))
    lay_run(g, (), 4.0)
    CT.again(g)
    check("after a whole try: the one not hit is there again", [r[0] for r in on_road(g)] == [P.PU_XFIELD], show(on_road(g)))


def turns_part(g):
    new_round(g)
    S.fire(g, g.car(), P.PU_FAKE)
    time.sleep(0.5)
    CT.pause_leave(g, CT.pause(g)[0])
    CT.start(g, 0.015)
    check("the first player gave up without a time: no traps", not any(held(g)) and not elements(g) and boxes(g) == [], show(on_road(g)))
    CT.pause_leave(g, CT.pause(g)[0])
    press(g, CT.NEXT, wait=0.5)
    check("a new round: no traps, the other one begins", not any(held(g)) and km(g, "km_tpphase") == P.TP_FIRST and CT.turn(g) == 1)
    CT.type_seed(g, CT.STRAIGHT)
    CT.start(g, 0.015)
    check("... who has the boxes now", len(boxes(g)) > 10, "%d" % len(boxes(g)))
    run, end = lay_run(g, PLAN, 0.4)
    CT.again(g)
    S.fire(g, g.car(), P.PU_FAKE)
    time.sleep(0.5)
    CT.pause_leave(g, CT.pause(g)[0])
    CT.start(g, 0.015)
    check("given up with a time: the traps of the try with this time", same(on_road(g), end), show(on_road(g)))
    CT.set_time(g, 1, 60.0)
    n0 = g.init_count()
    put(g, [(P.PU_XFIELD, *ahead(6, 6))])
    CT.cross(g)
    CT.decided(g, n0)
    press(g, CT.NEXT, wait=0.5)
    check("decided, the next round: no traps", not any(held(g)) and km(g, "km_trapon") == 1)


def start_part(g):
    new_round(g)
    for m in (-2.5, -1.0, 0.0, 1.5, 3.0):
        for kind in P.ITEM_TRAPS:
            put(g, [(kind, *ahead(m))])
            CT.throttle(g, 0.0)
            g.r.call(0x004061E0, ecx=g.race_state())
            time.sleep(0.3)
            log, t0 = [], time.time()
            while time.time() - t0 < 9 and g.race_time() < 2.0:
                now = (g.race_phase(), i32(g, g.car() + 0x29C), len(elements(g)))
                if not log or log[-1][1:] != now:
                    log.append((round(g.race_time(), 2),) + now)
                time.sleep(0.005)
            print("   %s %.1f m ahead of the start: %r, left %d" % (NAMES[kind], m, log, sum(1 for h in held(g) if h)))
            check("... nobody is hit before the green light", all(n == 1 for t, ph, a, n in log if ph < 2))


def behind_part(g):
    new_round(g)
    lay_run(g, (), 0.4)
    rows = [(P.PU_FAKE, *ahead(m, side)) for m in (54, 57, 60) for side in (-2, 0, 2)]
    put(g, rows)
    CT.again(g)
    n = len(elements(g))
    time.sleep(1.0)
    CT.throttle(g, 1.0)
    log, t0 = [], time.time()
    while time.time() - t0 < 7:
        now = (g.race_phase(), len(elements(g)), sum(1 for h in held(g) if h))
        if not log or log[-1][1:] != now:
            log.append(([round(v, 1) for v in vec(g, g.car() + 0x10)],) + now)
        time.sleep(0.003)
    print("   place, phase, elements, traps of the round:", log)
    check("behind the finish line %d of %d traps were hit, the round has them all" % (n - len(elements(g)), n), n == 9 and len(elements(g)) < n and sum(1 for h in held(g) if h) == n)


def others_part(g):
    fresh(g)
    switch(g, 1)
    before = CT.own(g)
    CT.start(g, 0.015)
    take(g, boxes(g)[0])
    S.fire(g, g.car(), P.PU_FAKE)
    run, end = lay_run(g, [(0.0, P.PU_HOLE)], 0.6)
    put(g, [(P.PU_XFIELD, *ahead(14))])
    CT.out_of_race(g)
    CT.start(g, 0.015)
    gone, _ = hits(g, 1.5)
    check("(hit)", len(gone) == 1)
    CT.pause_leave(g, CT.pause(g)[0])
    after = CT.own(g)
    print("   changed:", {k: (before["stats"][k], v) for k, v in after["stats"].items() if v != before["stats"][k]}, [k for k in before if k != "stats" and before[k] != after[k]])
    press(g, CT.BACK, wait=0.6)
    CT.F.players(g, False)
    press(g, P.MODE_ITEM_CH, wait=0.6)
    CT.TB.to_tab(g, P.CH_TAB_LEVEL)
    put(g, [(P.PU_XFIELD, *ahead(14))])
    press(g, CT.TB.first(g) + CT.TB.NEXT, wait=0.2)
    CT.T.wait_racing(g)
    check("a level with the switch on: no boxes, no traps", km(g, "km_tp") == 0 and boxes(g) == [] and elements(g) == [], "%d %d" % (len(boxes(g)), len(elements(g))))


def block():
    """The traps' part of the open round's file."""
    return open(CT.ROUND, "rb").read()[4 * len(P.TPR_FIELDS):]


def in_file(g, first=0):
    """The file has what the game has, by model.trap_reopen, for the best time of the first player."""
    return CT.model.trap_reopen(block(), CT.kf(g, "km_tptime", first)) == (km(g, "km_trapon"), g.read(fld("km_traps"), P.TRAPS_N * P.TRAP_SIZE))


def next_game(g, how, data=None):
    """The game is closed or killed, its file changed (data), and the page of two is opened in a new one. Nothing is set by the test."""
    how(g)
    time.sleep(1.0)
    if data is not None:
        with open(CT.ROUND, "wb") as f:
            f.write(data)
    g = CT.G.Game(CT.C.MOUSE_EXE)
    CT.open_tab(g)
    return g


def saved_part(g):
    kill = lambda g: g.kill()
    new_round(g)
    run, end = lay_run(g, PLAN, 0.4)
    check("the file has the switch, the time and its traps", in_file(g) and len(end) == 3)
    CT.out_of_race(g)
    check("... between the turns too", in_file(g))
    g = next_game(g, CT.close)
    check("closed between the turns, started again: the second player, the switch on, the same traps", (km(g, "km_tpphase"), km(g, "km_trapon")) == (P.TP_SECOND, 1) and same(held(g), end), show(held(g)))
    CT.start(g, 0.015)
    check("... on the road at the same places, no boxes", same(on_road(g), end) and boxes(g) == [], show(on_road(g)))
    shot(g, "saved_second")
    gone, _ = hits(g, 1.0)
    left = [h for h in held(g) if h]
    check("one or more hit: gone from the file at once, the others are in it", gone and left and in_file(g), "%r, left %s" % (gone, show(left)))
    g = next_game(g, kill)
    check("killed in this turn: the round is decided", (km(g, "km_tpphase"), km(g, "km_tpwin")) == (P.TP_RESULT, P.TP_P1))
    # the first player hits an own one in a later try, the game is killed there
    new_round(g)
    run, end = lay_run(g, PLAN, 0.4)
    CT.again(g)
    S.fire(g, g.car(), P.PU_FAKE)
    gone, _ = hits(g, 1.0)
    left = [h for h in held(g) if h]
    g = next_game(g, kill)
    check("killed in a later try of the first player: the time and what is left of its traps, not the one laid last", km(g, "km_tpphase") == P.TP_SECOND and gone and left and same(held(g), left)
          and abs(CT.kf(g, "km_tptime", 0) - run) < 1e-4, "%r, %s" % (gone, show(held(g))))
    CT.start(g, 0.015)
    check("... on the road", same(on_road(g), left), show(on_road(g)))
    CT.pause_leave(g, CT.pause(g)[0])
    # files that do not fit; each one is a round between the turns
    new_round(g)
    run, end = lay_run(g, PLAN, 0.4)
    CT.out_of_race(g)
    good, head = open(CT.ROUND, "rb").read(), 4 * len(P.TPR_FIELDS)
    size = P.TRAP_SIZE * P.TRAPS_N
    table = [h for h in held(g)]
    for what, data in (("a file of the build before (no traps)", good[:head]), ("cut off in the traps", good[:head + 300]), ("a damaged place of a trap", good[:head + 30] + b"\x55" + good[head + 31:]),
                       ("the traps of another time", good[:head] + CT.model.trap_block(1, run + 1.0, table)), ("a kind that is no trap", good[:head] + CT.model.trap_block(1, run, [(7, *table[0][1:])])),
                       ("noise", good[:head] + bytes((k * 37 + 11) & 255 for k in range(P.TRAP_BLOCK)))):
        g = next_game(g, kill, data)
        check("%s: the round goes on without traps" % what, km(g, "km_tpphase") == P.TP_SECOND and not any(held(g)) and km(g, "km_trapon") == 0 and abs(CT.kf(g, "km_tptime", 0) - run) < 1e-4, show(held(g)))
    CT.start(g, 0.015)
    check("... and the race runs", elements(g) == [] and g.race_phase() == 2)
    g = next_game(g, kill, good[:head] + CT.model.trap_block(1, run, table))
    check("a block from Python is taken", km(g, "km_trapon") == 1 and same(held(g), end), show(held(g)))
    return g


def line_part(g):
    """Pictures of the line "Fallen" top right; the number is the one of held()."""
    left = lambda: sum(1 for h in held(g) if h)
    new_round(g)
    S.fire(g, g.car(), P.PU_FAKE)
    time.sleep(1.6)
    shot(g, "line_first_none")
    check("the first player without a time, one laid: 0", left() == 0)
    lay_run(g, PLAN)
    check("a finish: behind it the number of the try", left() >= 3, "%d" % left())
    CT.again(g)
    time.sleep(1.6)
    shot(g, "line_first_%d" % left())
    n = left()
    hits(g, 1.0)
    shot(g, "line_first_hit_%d" % left())
    check("an own one hit: less", 0 < left() < n)
    CT.out_of_race(g) if g.race_phase() == 5 else CT.pause_leave(g, CT.pause(g, "line_pause")[0])
    put(g, [(P.ITEM_TRAPS[k % 3], *ahead(60 + 2 * (k // 4), 2.5 * (k % 4) - 4)) for k in range(12)])
    CT.start(g, 0.015)
    time.sleep(1.6)
    shot(g, "line_second_12")
    g.write(g.car() + 0x31D, b"\1")
    g.write(g.race_state() + 0x34, struct.pack("<i", 4))
    shot(g, "line_second_rear")
    CT.set_time(g, CT.starter(g), 1.0)
    CT.drive(g, 0.0)
    CT.again(g)
    time.sleep(1.6)
    shot(g, "line_second_best_12")
    switch(g, 0)
    shot(g, "line_off")
    switch(g, 1)
    CT.pause_leave(g, CT.pause(g)[0])
    press(g, CT.NEXT, wait=0.5)
    CT.type_seed(g, CT.STRAIGHT)
    CT.start(g, 0.015)
    CT.pause_leave(g, CT.pause(g)[0])
    CT.start(g, 0.015)
    time.sleep(1.6)
    shot(g, "line_second_no_time")
    check("no time of the first player: 0", left() == 0)


def frame_ms(g, secs=2.0):
    """The race time that passes per second, and the elements."""
    a, t0 = g.race_time(), time.time()
    time.sleep(secs)
    return (g.race_time() - a) / (time.time() - t0)


def bodies(g):
    world = g.u32(g.u32(g.car() + 0x44) + 0x24)
    return g.u32(world + 0x4C), g.u32(world + 0x48)


def many_part(g):
    rows = [(P.ITEM_TRAPS[k % 3], *ahead(60 + 2 * (k // 4), 2.5 * (k % 4) - 4)) for k in range(P.TRAPS_N)]
    seen = []
    fresh(g)
    switch(g, 1)
    for n in range(10):
        if n:
            CT.type_seed(g, CT.STRAIGHT)
        CT.start(g, 0.015)
        empty = bodies(g)
        lay_run(g, PLAN, 0.4)
        put(g, rows)
        for _ in range(2):
            CT.again(g)
            lay_run(g, (), 0.8)
        CT.out_of_race(g)
        CT.start(g, 0.015)
        seen.append((len(elements(g)), empty, bodies(g), round(frame_ms(g), 2)))
        if not n:
            shot(g, "many")
        restart(g)
        CT.set_time(g, CT.starter(g), 60.0)
        n0 = g.init_count()
        CT.cross(g)
        CT.decided(g, n0)
        press(g, CT.NEXT, wait=0.5)
    print("   elements, bodies without and with them, race seconds per second:", seen)
    check("ten rounds: 32 traps each time, no body more, the game keeps its speed", all(s[0] == P.TRAPS_N and s[1] == s[2] == seen[0][1] and s[3] > 0.95 for s in seen))


def full_part(g):
    new_round(g)
    time.sleep(0.4)
    for k in range(P.TRAPS_N + 6):
        S.fire(g, g.car(), P.PU_XFIELD)
        g.write(elements(g)[-1][0] + 0x10, struct.pack("<3f", *[v for v in (lambda q: (q[0], 0.0, q[1]))(ahead(60 + k))]))
        time.sleep(0.03)
    n = len(elements(g))
    lay_run(g)
    check("%d laid: the oldest %d count" % (n, P.TRAPS_N), n == P.TRAPS_N + 6 and sum(1 for h in held(g) if h) == P.TRAPS_N and same(held(g), on_road(g)[:P.TRAPS_N]))
    CT.again(g)
    check("... and lie there", len(elements(g)) == P.TRAPS_N)


PARTS = {"boxes": boxes_part, "lay": lay_part, "second": second_part, "turns": turns_part, "start": start_part, "behind": behind_part, "others": others_part,
         "saved": saved_part, "line": line_part, "many": many_part, "full": full_part}

if __name__ == "__main__":
    CT.PARTS = PARTS
    CT.main()
