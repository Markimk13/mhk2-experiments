"""How many times a variant of an item can be used ("Anzahl", 1 to 5; 1.14, issue #43), in races. Belongs in sandbox/tools/.
No keyboard, focus or mouse.
usage: items_number.py <build dir> <out dir> step [step ...]     (E2E_PLANNERS: "planners at" of the build)

  each     every item with 5 uses out of a real item box: each press takes one, a key held down only one, the variant stays, a
           Blaulicht, Schutzschild or Turbodose starts its time anew; the statistics count every use.
  once     the game's items: one use.
  box      a new box while some are left: its item and its number; back to one use.
  hits     a hit or a fall into the water while some are left takes them, as it takes the item in the game.
  again    a new race while some are left: none.
  two      two players: each their own number, pictures; hud: one player, pictures of every size and number.
  closed   "Pro Item" off, a time trial, the variants closed in the walkthrough: one use (a preset's numbers count there too).
  ai       two computer karts with 5 of everything: the time between two uses.
  lines    the lines beside the icon in every mode, "Position 50", pictures with the three sizes of the icon; --res WxH: another window.
  balls, holes   50 karts that use 5 Glibberkugeln or 5 Wurflöcher each as fast as they can, again and again (MANY_S seconds each): how
           many lie there at once, the bodies of the physics, the frame time.

The test build's fire_key reads the key from a byte of the controller that the game leaves alone (+23h), so the test holds and lets go
of the key of every kart, and the computer karts use nothing by themselves (not in "ai")."""
import collections
import os
import random
import struct
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B
import item_log as L
import prep_fps as patchfile
import mhk2patch.consts as Q
import topspeed as TS
import variants_race as R
from mhk2patch import model as M
P, check = B.P, R.check
KEY, TIME = 0x23, 0x278                              # the test's key in the controller; the car's time of an item in use
STD, GOLD = Q.VAR_LOOK_STD, 0x22


def test_key(g, on=True):
    site = P.ITEM_KEY_SITE
    at = site + 5 + g.i32(site + 1)                  # fire_key: mov cl,[eax+22h]
    assert g.read(at, 2) == b"\x8A\x48", g.read(at, 8).hex()
    for c in g.cs if on else ():                     # (the game never sets that byte: it starts with anything)
        key(g, c, 0)
    g.write(at + 2, bytes([KEY if on else 0x22]))


def key(g, car, down):
    g.write(g.u32(car + 0x1F4) + KEY, bytes([down]))


def press(g, car, secs=0.12):
    key(g, car, 1)
    g.wait(secs)
    key(g, car, 0)
    g.wait(0.08)


def state(g, car):
    """held item, variant, uses behind the next one, the mark that one is done"""
    k = g.i32(car + P.CAR_KART)
    more = g.read(g.km("km_more") + k, 1)[0]
    return g.i32(car + P.CAR_HELD_POWERUP), g.read(g.km("km_spec") + k, 1)[0], more & (P.MORE_USED - 1), bool(more & P.MORE_USED)


def draws(g, car):
    return [e for e in g.log_items.take() if e["what"] == "draw" and e["car"] == car]


def give(g, car, limit=6):
    """A real item box on the car, until it has an item from it."""
    size = dict(P.KART_MEM)["km_boxes"] // P.BOX_AIM_N
    raw = g.read(g.km("km_boxes"), dict(P.KART_MEM)["km_boxes"])
    boxes = [b for b in (struct.unpack_from("<I", raw, size * k)[0] for k in range(P.BOX_AIM_N)) if b]
    g.log_items.take()
    t0 = time.time()
    old = {}
    got = None
    while got is None and time.time() - t0 < limit:
        for b in boxes[:3]:
            old.setdefault(b, g.read(b + 0x10, 12))
            g.write(b + 0x10, g.read(car + 0x10, 12))
        time.sleep(0.02)
        got = draws(g, car) or None
    for b, pos in old.items():
        g.write(b + 0x10, pos)
    g.wait(0.1)
    got = (got or []) + draws(g, car)                # (up to three boxes at once: the last one counts)
    return got[-1] if got else None


def nums(item, n, look=GOLD):
    """Only the second variant comes, with n uses; times of 2 s where the item has one."""
    st = [(200 if Q.ITEM_CELLS[c][0] == Q.ITEM_COL_DUR else 100) for c in Q.var_cells(item)]
    if len(st) > 2 or item in (P.PU_HOLE, P.PU_FAKE, P.PU_XFIELD):
        st[-1] = 0                                   # "Liegezeit": without an end
    return [(0, STD, tuple(st)), (100, M.look_num(look, n), tuple(st))]


def only(item):
    return {("share", i): int(i == item) * 100 for i in range(Q.ITEMS_N)}


def uses(g, car):
    ev = g.log_items.take()
    return [e for e in ev if e["what"] == "use" and e["car"] == car], [e for e in ev if e["what"] == "create" and e["car"] == car]


def step_each(g):
    n = 5
    R.race(g, {i: nums(i, n) for i in range(Q.ITEMS_N)}, mode=3)
    test_key(g)
    me, todo = g.cs[0], set(range(Q.ITEMS_N))
    g.calm(me)
    for _ in range(80):                              # boxes until every item was there
        if not todo:
            break
        e = give(g, me)
        item = e["kind"] if e else -1
        if item not in todo:
            continue
        todo.discard(item)
        stat0 = B.S.st_i(g, "used")
        check(state(g, me) == (item, 1, n - 1, False), "%s: from the box %s" % (B.NAMES[item], state(g, me)), quiet=True)
        g.log_items.take()
        seen, made, times = [], [], []
        for k in range(n):
            press(g, me, 0.5 if k == 1 else 0.1)     # (once held down for half a second)
            u, c = uses(g, me)
            seen.append((len(u), state(g, me)))
            made += [e["variant"] for e in c]
            times.append(g.f(me + TIME))
            g.wait(0.3)
        want = [(1, (item, 1, n - 2 - k, True) if k < n - 1 else (-1, 0, 0, False)) for k in range(n)]
        press(g, me)
        rest, _ = uses(g, me)
        check(seen == want and not rest, "%s: 5 presses, 5 uses, then none%s" % (B.NAMES[item], "" if seen == want else ": %s" % seen))
        if item in (P.PU_BLUE, P.PU_SHIELD, P.PU_TURBO):
            check(all((1.2 if k == 1 else 1.6) < t <= 2.0 for k, t in enumerate(times)), "%s: its 2 s start anew, never add: %s" % (B.NAMES[item], ["%.2f" % t for t in times]))
        else:
            check(made == [1] * n, "%s: elements of its variant %s" % (B.NAMES[item], made))
        stat = B.S.st_i(g, "used") - stat0
        check(stat == n, "%s: the statistics count %d uses" % (B.NAMES[item], stat))
        g.calm(me)
    check(not todo, "every item came %s" % sorted(todo), quiet=True)
    g.end()


def step_once(g):
    R.race(g, {}, mode=3)
    test_key(g)
    me = g.cs[0]
    g.calm(me)
    e = give(g, me)
    s0 = state(g, me)
    g.log_items.take()
    press(g, me, 0.3)
    check(e and s0 == (e["kind"], 0, 0, False) and state(g, me) == (-1, 0, 0, False) and len(uses(g, me)[0]) == 1, "the game's items: once, %s" % (s0,))
    g.end()


def step_box(g):
    A, C = P.PU_FAKE, P.PU_TURBO
    R.race(g, {A: nums(A, 5), C: nums(C, 3)}, mode=3)
    test_key(g)
    for who, me in (("player 1", g.cs[0]), ("the other kart", g.cs[1])):
        g.calm(me)
        spec, more = (g.km(n) + g.i32(me + P.CAR_KART) for n in ("km_spec", "km_more"))
        seen = collections.Counter()
        for _ in range(14):
            e = give(g, me)
            if not e:
                break
            n = {A: 5, C: 3}.get(e["kind"], 1)
            v = int(n > 1)
            good = check(state(g, me) == (e["kind"], v, n - 1, False), "%s: box over %s left: %s" % (who, e["prev"], state(g, me)), quiet=True)
            seen[(e["prev"] >= 0, n, good)] += 1
            press(g, me)
            if n > 1:
                press(g, me)
                check(state(g, me) == ((e["kind"], v, n - 3, True)), "%s: two used: %s" % (who, state(g, me)), quiet=True)
        check(sum(seen.values()) == 14 and all(k[2] for k in seen) and any(k[0] for k in seen), "%s: 14 boxes, each its own item and number; (some left before, number, right): %s" % (who, dict(seen)))
    g.end()


def drops(g):
    """Points of the drop meshes (as fall_hit_test.places)."""
    tr, out = g.u32(0x5E8500), []
    for o in range(g.u32(tr + 0x98), g.u32(tr + 0x9C), 4):
        geo = g.u32(g.u32(g.u32(o) + 0x40) + 0x18)
        n, at = g.u32(geo + 0x14), g.u32(g.u32(geo + 0x5C) + 0x14)
        v = list(struct.iter_unpack("<3f", g.read(at, 12 * n)))
        out += [tuple(sum(q[i] for q in t) / 3 for i in range(3)) for t in zip(v, v[1:], v[2:])]
    return out


def step_hits(g):
    item = P.PU_FAKE
    R.race(g, {item: nums(item, 5)}, cells=dict(cells=only(item)), mode=3, track=7)       # (Sumpf has water)
    test_key(g)
    me, other = g.cs[:2]
    water = drops(g)
    g.calm(me)
    for what in ("hit", "fall"):
        give(g, me)
        press(g, me)
        before = state(g, me)
        check(before == (item, 1, 3, True), "before the %s: %s" % (what, before), quiet=True)
        t0 = time.time()
        if what == "hit":
            test_key(g, False)                       # (fire presses the game's key)
            e = g.fire(other, P.PU_XFIELD)
            test_key(g)
            while e and g.read(e + 0x44, 1)[0] != 1 and time.time() - t0 < 4:     # (armed)
                time.sleep(0.01)
            while e and not g.hit_state(me) and time.time() - t0 < 5:
                x, y, z = g.vec(me + 0x10)
                try:
                    g.place(e, (x, y - 0.265, z))
                except (KeyError, OSError):           # (it hit and is gone)
                    g.wait(0.05)
                    break
                time.sleep(0.01)
            check(g.hit_state(me), "the X-Feld hits", quiet=True)
        else:
            g.gas(throttle=1.0)                      # (a body at rest would not notice)
            g.wait(0.5)
            for at in random.Random(1).sample(water, 8):          # points of the water's drop meshes, until one takes it
                body = g.u32(g.u32(g.u32(me + 0x44) + 0x10) + 4)
                g.write(TS.find_pos(g.h, body, g.vec(me + 0x10)), struct.pack("<3f", at[0], at[1] + 1.0, at[2]))
                g.wait(1.0)
                if g.anim(me) in (15, 20):
                    break
            g.gas()
            while g.anim(me) != 20 and time.time() - t0 < 25:
                time.sleep(0.01)
            check(g.anim(me) == 20, "the kart is set back (%d, %s)" % (g.anim(me), g.vec(me + 0x10)), quiet=True)
        g.calm(me)
        g.wait(1)
        after = state(g, me)
        check(after[0] == -1, "after a %s: %s (the game takes the item then)" % (what, after))
        g.log_items.take()
        press(g, me)
        check(len(uses(g, me)[0]) == (after[0] >= 0), "... and the key uses %s" % ("nothing" if after[0] < 0 else "the next one"))
    check(give(g, me) and state(g, me) == (item, 1, 4, False), "... a new box: all five again")
    g.end()


def step_again(g):
    item = P.PU_BALL
    per, c = {item: nums(item, 5)}, dict(cells=only(item))
    for k in range(2):
        R.race(g, per, cells=c, mode=3)
        test_key(g)
        check(all(state(g, x) == (-1, 0, 0, False) for x in g.cs[:2]), "race %d starts with nothing: %s" % (k, [state(g, x) for x in g.cs[:2]]))
        for x in g.cs[:2]:
            give(g, x)
        press(g, g.cs[0])
        key(g, g.cs[0], 1)
        g.wait(0.1)
        check(state(g, g.cs[0])[3], "... and ends with some left: %s" % [state(g, x) for x in g.cs[:2]], quiet=True)
        g.end()


def step_closed(g):
    item = P.PU_FAKE
    c = dict(cells=only(item))
    for what, kw in (("Pro Item off", dict(peritem=0)), ("time trial", dict(mode=0))):
        R.race(g, {item: nums(item, 5)}, cells=c, **kw)
        test_key(g)
        me = g.cs[0]
        g.write(me + P.CAR_HELD_POWERUP, struct.pack("<i", item))
        press(g, me)
        check(state(g, me) == (-1, 0, 0, False), "%s: once %s" % (what, state(g, me)))
        g.end()


RES = None                                           # --res WxH


def hold(g, player, item, v, n):
    R.hold(g, player, item, v)
    g.write(g.km("km_more") + g.i32(g.cs[player] + P.CAR_KART), bytes([n - 1]))


def step_hud(g, two=False):
    looks = (0x10, 0x01, 0x22, 0x12, 0x20)
    per = {i: [(20, x, tuple([100] * len(Q.var_cells(i)))) for x in looks] for i in range(Q.ITEMS_N)}
    R.race(g, per, mode=3 if two else 1)
    for k in range(5):
        for p in range(2 if two else 1):
            hold(g, p, (k * 2 + p * 3) % 8, (k + p) % 5, (k + p) % 5 + 1)
        time.sleep(0.3)
        g.shot(os.path.join(sys.argv[2], "%s_%d.png" % ("two" if two else "hud", k + 1)))
    g.end()


def step_two(g):
    A, C = P.PU_BLUE, P.PU_BALL
    R.race(g, {A: nums(A, 4), C: nums(C, 5)}, mode=3)
    test_key(g)
    a, b = g.cs[:2]
    for x in (a, b):
        g.calm(x)
        for _ in range(40):                          # (until each has another of the two)
            e = give(g, x)
            if e and e["kind"] == (A if x == a else C):
                break
    s = [state(g, x) for x in g.cs[:2]]
    press(g, a)
    s.append([state(g, x) for x in g.cs[:2]])
    press(g, b)
    press(g, b)
    s.append([state(g, x) for x in g.cs[:2]])
    check(s == [(A, 1, 3, False), (C, 1, 4, False), [(A, 1, 2, True), (C, 1, 4, False)], [(A, 1, 2, True), (C, 1, 2, True)]], "each player their own number: %s" % s)
    g.end()
    step_hud(g, True)


def step_lines(g):
    """The lines beside the icon (HUD_TEXT_X) in the modes: 0 time trial, 1 race, 2 duel, 3 two players; the icon small, normal, large."""
    per = {i: [(20, x, tuple([100] * len(Q.var_cells(i)))) for x in (0x01, 0x12, 0x20)] for i in range(Q.ITEMS_N)}
    for mode in (0, 1, 2, 3):
        R.race(g, per, mode=mode, track=int(os.environ.get("LINES_TRACK", "3")), karts=2)
        hud, two = g.u32(0x5E8528), mode > 1
        for k in range(3 if mode else 1):
            t0 = time.time()
            while time.time() - t0 < 0.3:
                for p in range(2 if two else 1):
                    if mode:
                        hold(g, p, (P.PU_HOLE, P.PU_MISSILE, P.PU_BALL)[(k + p) % 3], (k + p) % 3, 5)
                    g.write(hud + 0x30 + 4 * p, struct.pack("<i", 49))          # "Position 50"
            g.shot(os.path.join(sys.argv[2], "lines%s_%d_%d.png" % (RES and "_%dx%d" % RES or "", mode, k)))
        g.end()


def step_ai(g):
    per = {i: [(s, M.look_num(x, 5), st) for s, x, st in nums(i, 1)] for i in range(Q.ITEMS_N)}
    R.race(g, per, karts=20, track=0, drive=True)
    got, t0 = collections.defaultdict(list), g.race_time()
    while g.race_time() - t0 < 60:
        for e in g.log_items.take():
            if e["what"] == "draw":
                got[e["car"]].append([])
            elif e["what"] == "use" and got[e["car"]]:
                got[e["car"]][-1].append(e["t"])
        time.sleep(0.02)
    gaps = [b - a for h in got.values() for u in h for a, b in zip(u, u[1:])]
    n = collections.Counter(len(u) for h in got.values() for u in h)
    check(len(gaps) > 40 and min(gaps) > 1.95 and max(gaps) < 4.3, "20 karts: %d gaps between two uses, %.2f to %.2f s, mean %.2f; uses per item %s" % (
        len(gaps), min(gaps), max(gaps), sum(gaps) / len(gaps), dict(sorted(n.items()))))
    g.end()


def many(g, *items):
    """All 50 karts get an item (written as item_got does) and press in turn; the frame time against the same race with one use each."""
    secs = float(os.environ.get("MANY_S", "25"))
    for item in items:
        for n in (1, 5, 0):                          # (0: five, used by the computer as ever)
            R.race(g, {item: nums(item, n or 5, STD)}, cells=dict(cells=only(item)), karts=50, track=0, respawn=30, drive=True)
            test_key(g, n > 0)
            t0, w0, f0 = g.race_time(), time.time(), g.u32(0x5E854C)
            most = bodies = made = 0
            while g.race_time() - t0 < secs and time.time() - w0 < 3 * secs:
                for c in g.cs if n else ():
                    if state(g, c)[0] < 0 and n == 5:
                        k = g.i32(c + P.CAR_KART)
                        g.write(g.km("km_spec") + k, b"\1")
                        g.write(g.km("km_more") + k, bytes([n - 1]))
                        g.write(c + P.CAR_HELD_POWERUP, struct.pack("<i", item))
                    key(g, c, 1)
                g.wait(0.05)
                for c in g.cs if n else ():
                    key(g, c, 0)
                made += sum(e["what"] == "create" for e in g.log_items.take())
                most = max(most, sum(x == item for _, x in g.elements()))
                used, size = g.phys()
                bodies = max(bodies, used)
                g.wait(0.05)
            ran, wall = g.race_time() - t0, time.time() - w0
            fps = (g.u32(0x5E854C) - f0) / wall
            check(ran >= secs * 0.95 and made and bodies <= size, "%s x %s: %d thrown in %.0f s, at most %d at once, %d of %d bodies, %.0f frames a second" % (B.NAMES[item], n or "5, the computer's way", made, ran, most, bodies, size, fps))
            g.shot(os.path.join(sys.argv[2], "many_%d_%d.png" % (item, n)))
            g.end()


def step_balls(g):
    many(g, P.PU_BALL)


def step_holes(g):
    many(g, P.PU_HOLE)


if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    make, words = L.build, sys.argv[3:]
    if "--res" in words:                             # another window: in place of the table's first size, 640 x 480
        i = words.index("--res")
        RES = tuple(int(v) for v in words[i + 1].split("x"))
        del words[i:i + 2]

    def build(src, out, fps=60):
        make(src, out, fps, draws=True)
        if RES:
            d = bytearray(open(out, "rb").read())
            for va, size, old, v in ((0x0046F85C, 0x28, 640, RES[0]), (0x0046F864, 0x2C, 480, RES[1])):
                head = bytes((0xC7, 0x44, 0x24, size))
                patchfile.patch(d, va, (head + struct.pack("<I", old)).hex(" "), head + struct.pack("<I", v))
            open(out, "wb").write(d)

    L.build = build
    g = B.Sim(sys.argv[1], name="in_test.exe")
    try:
        for st in words:
            print("== " + st, flush=True)
            globals()["step_" + st](g)
            if st not in ("ai",):
                test_key(g, False)
    finally:
        g.kill()
        B.T.restore()
    print("RESULT", "ok" if not R.bad else "FAIL %d" % len(R.bad))
