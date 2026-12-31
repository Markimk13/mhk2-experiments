"""What a kart that has uses of an item left ("Anzahl", #43) keeps after a fall or a reset (everything), and what a hit takes (everything).
Sandbox only; no keyboard, focus or mouse.

usage: items_fall.py <build dir> <out dir> step [step ...]     (E2E_PLANNERS: "planners at" of the build)
  water, own           falls into the water of Sumpf: with the game's time, with an own one of 4 s
  border, borderwait   the border of the track: at once, after 2 s
  key, keywait         the reset key of the player: at once, after 2 s
  hits                 each of the five items that hit, on the road
  hitsfall, hitsown    ... during a fall, with the game's time and with an own one of 4 s

Eight karts, driven by the computer, hold a Turbodose with 3 of 5 uses left; whichever passes a place is set down there. The held item, the uses
left and the variant are read all the time, then the HUD's icon, then the key: three uses, after a hit none (and none more in the stats). A picture of the player's icon each.
Environment: FALL_SECS (170) race seconds a step at most, TIMES (2) how often each case is wanted, WHO=player or computer, KINDS=0,1,4,5,6
the items that hit. A Lenkrakete and a Glibberkugel get a reach of 20, and the karts beside the one meant and the one that fires cannot be hit,
or they seldom land; in a fall they still do not always come (hitsfall, hitsown). FAIL "missing" is a case not seen, "wrong" a fault."""
import math
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import items_number as N  # noqa: E402
import topspeed as TS  # noqa: E402

B, R, P, L = N.B, N.R, N.P, N.L
check, state = N.check, N.state
ITEM = P.PU_TURBO
FULL = (ITEM, 1, 2, True)                            # item, variant, uses behind the next one, one is used
KEY_JUMP, KEY_ORIG = 0x0043B005, b"\x7B\x33"
KINDS = {P.PU_MISSILE: "Lenkrakete", P.PU_BALL: "Glibberkugel", P.PU_HOLE: "Wurfloch", P.PU_FAKE: "Fakebox", P.PU_XFIELD: "X-Feld"}


def shown(g, car):
    return g.i32(g.u32(0x5E8528) + P.HUD_SHOWN + 4 * g.cs.index(car))


def set_down(g, car, x):
    body = g.u32(g.u32(g.u32(car + 0x44) + 0x10) + 4)
    try:
        at = TS.find_pos(g.h, body, g.vec(car + 0x10))
        vel = TS.find_vel(g.h, at, g.vec(car + P.CAR_VELOCITY))
    except (SystemExit, OSError):
        return False
    if vel:
        g.write(vel, bytes(12))
    g.write(at, struct.pack("<3f", x[0], x[1] + 1.0, x[2]))
    return True


def watch(g, car, secs, miss=0, hold=None):
    """Every change of (item, uses left, variant) with the time and the animation; the events of the log."""
    was, t0, seen, ev = state(g, car), g.race_time(), [], []
    anims, end = [g.anim(car)], None
    while g.race_time() - t0 < secs:
        if hold:
            hold(ev)
        s, a = state(g, car), g.anim(car)
        if s != was:
            seen.append((round(g.race_time() - t0, 2), a, was, s))
            was = s
        if a != anims[-1]:
            anims.append(a)
        if a == 20 and end is None:
            end = g.race_time()
        if not {15, 20, 24} & set(anims) and miss and g.race_time() - t0 > miss:
            break                                        # it missed the place
        if end and g.race_time() - end > 1.0:
            break
        ev += [e for e in g.log_items.take() if e["car"] == car]
        time.sleep(0.004)
    return seen, anims, ev


def race(g, resets, karts=4, mode=1, drive=True):
    B.resets(g, laps=P.LAPS_MAX, **resets)
    R.race(g, {ITEM: N.nums(ITEM, 5)}, cells=dict(cells=N.only(ITEM)), karts=karts, mode=mode, track=7, drive=drive)
    N.test_key(g)
    size = dict(P.KART_MEM)["km_boxes"] // P.BOX_AIM_N   # no box on the road: give() puts one onto a kart
    raw = g.read(g.km("km_boxes"), dict(P.KART_MEM)["km_boxes"])
    for b in (struct.unpack_from("<I", raw, size * k)[0] for k in range(P.BOX_AIM_N)):
        if b:
            g.write(b + 0x14, struct.pack("<f", 900.0))


def after(g, car):
    """How many uses five presses of the key give."""
    g.log_items.take()
    n = []
    for _ in range(5):
        N.press(g, car)
        n += N.uses(g, car)[0]
    return len(n)


SECS = float(os.environ.get("FALL_SECS", "170"))
WHO = os.environ.get("WHO", "player,computer").split(",")
TIMES = int(os.environ.get("TIMES", "2"))


def put(g, c):
    """What a box and two uses leave: item, variant, 2 behind the next one."""
    k = g.i32(c + P.CAR_KART)
    g.write(g.km("km_spec") + k, bytes([1]))
    g.write(g.km("km_more") + k, bytes([2 | P.MORE_USED]))
    g.write(c + P.CAR_HELD_POWERUP, struct.pack("<i", ITEM))
    if c == g.cs[0]:
        g.write(g.u32(0x5E8528) + P.HUD_SHOWN, struct.pack("<i", ITEM))


def shoot(g, other, kind):
    """The other kart fires backwards, with the test's key; the element."""
    k = g.i32(other + P.CAR_KART)
    g.log_items.take()
    g.write(g.km("km_spec") + k, b"\0")
    g.write(g.km("km_more") + k, b"\0")
    g.write(other + 0x31D, b"\1")
    g.write(other + P.CAR_HELD_POWERUP, struct.pack("<i", kind))
    N.key(g, other, 1)
    t0, e = time.time(), None
    while e is None and time.time() - t0 < 0.8:
        e = next((x["elem"] for x in g.log_items.take() if x["what"] == "create" and x["car"] == other and x["kind"] == kind), None)
    N.key(g, other, 0)
    g.write(other + 0x31D, b"\0")
    return e


def aim(g, c=None, other=None):
    """Only c (and other, which fires) can be hit; without them: as in the game."""
    for o in g.cs:
        g.write(o + 0x2AC, bytes([int(c is not None and o not in (c, other))]))
    reach(g, 0.0)


def reach(g, more):
    """The two that fly hit from this much further away (km_lenx; 0: 100 %)."""
    for kind in (P.PU_MISSILE, P.PU_BALL):
        g.write(g.km("km_lenx") + 4 * kind, struct.pack("<f", more))


def busy(g, c):
    return g.anim(c) in (15, 20, 24) or g.hit_state(c) or g.i32(c + 0x274) >= 0


def loop(g, name, resets, places=None, kinds=(None,), water=True):
    """Whichever kart comes past a place is set down there; kinds: hit by one of these too."""
    race(g, resets, karts=8)
    pts = places(g) if places else None
    for c in g.cs:
        put(g, c)
    good, bad, n, t0, w0 = {}, [], dict.fromkeys(WHO, 0), g.race_time(), time.time()
    while g.race_time() - t0 < SECS and time.time() - w0 < 1.5 * SECS and any(good.get((w, k), 0) < TIMES for w in WHO for k in kinds):
        for c in g.cs:
            who = "player" if c == g.cs[0] else "computer"
            left = [k for k in kinds if good.get((who, k), 0) < TIMES]
            if busy(g, c) or not left or who not in WHO:
                continue
            if who == "computer" and not pts and "player" in WHO and any(good.get(("player", k), 0) < TIMES for k in kinds):
                continue                                 # (one kart of eight: it comes first)
            if state(g, c) != FULL:
                put(g, c)
            if pts:
                p = g.vec(c + 0x10)
                x = min(pts, key=lambda q: math.dist(q, p))
                if math.dist(x, p) > 14:
                    continue
            kind = left[n[who] % len(left)]
            n[who] += 1
            g.wait(0.05)
            before, elem = state(g, c), None
            count = g.i32(g.gp + P.ST["a_used"])
            if before != FULL:
                continue
            if kind is not None:
                other = next((o for o in g.cs[::-1] if o != c and not busy(g, o)), None)
                if other:
                    aim(g, c, other)
                late = pts and kind in (P.PU_MISSILE, P.PU_BALL)       # (these do not last until the kart falls)
                elem = other and not late and shoot(g, other, kind)
                if not other or not elem and not late:
                    aim(g)
                    continue
                if kind == P.PU_MISSILE and elem:
                    g.write(elem + 0x6C, struct.pack("<I", c))         # (the kart it flies to)
                before = state(g, c)
            if pts and not set_down(g, c, x):
                aim(g)
                continue
            fell = [not pts]

            def hold(ev):
                if g.anim(c) == 15:
                    if not fell[0] and kind is not None and not elem:
                        fell.append(shoot(g, other, kind))
                    fell[0] = True
                at = elem or fell[-1] if len(fell) > 1 or elem else None
                if at and fell[0] and not any(x["what"] == "hit" for x in ev):
                    try:
                        reach(g, 20.0)                   # (not before: a hit while it is fired would not be seen)
                        g.place(at, g.vec(c + 0x10))
                    except (KeyError, OSError):
                        pass
            g.log_items.take()
            seen, anims, ev = watch(g, c, 7 if pts else 2.5, miss=1.5 if pts else 0, hold=hold)
            if kind is not None:
                aim(g)
            hit = [KINDS.get(q["kind"], q["kind"]) for q in ev if q["what"] == "hit"]
            if (pts and (20 not in anims or water and 15 not in anims)) or (kind is not None and not hit) or before != FULL:
                continue                                 # it missed the place or the kart
            if kind is None and hit:
                continue
            t1 = time.time()
            while busy(g, c) and time.time() - t1 < 8:
                time.sleep(0.01)
            s1, icon = state(g, c), shown(g, c) if who == "player" else None
            if who == "player" and (who, kind) not in good:
                g.shot(os.path.join(sys.argv[2], "%s_%s.png" % (name, KINDS.get(kind, "fall"))))
            count = g.i32(g.gp + P.ST["a_used"]) - count if who == "player" else 0      # (what a hit takes is not used)
            used = after(g, c)
            if kind is None:
                ok = s1 == FULL and not seen and icon in (None, ITEM) and used == 3
            else:
                ok = s1[0] == -1 and icon in (None, -1) and used == 0 and not count
            good[who, kind] = good.get((who, kind), 0) + ok
            if not ok:
                bad.append("%s, %s: %s -> %s, animations %s, changes %s, hits %s, icon %s, %d uses, %d in the stats" % (who, KINDS.get(kind, "fall"), before, s1, anims, seen, hit, icon, used, count))
        time.sleep(0.005)
    want = [(w, k) for w in WHO for k in kinds]
    print("  %s: %s" % (name, ", ".join("%s%s %d" % (w, "" if k is None else " " + KINDS[k], good.get((w, k), 0)) for w, k in want)))
    check(not bad, "%s: %d wrong %s" % (name, len(bad), bad[:4]))
    check(all(good.get(w) for w in want), "... every case seen; missing: %s" % [(w, KINDS.get(k)) for w, k in want if not good.get((w, k))])
    g.end()


def key(g, name, resets):
    """The game reads the reset key as pressed for 0.1 s (resets_race.py); the player's kart stands."""
    race(g, resets, drive=False)
    for k in range(TIMES):
        c = g.cs[0]
        while busy(g, c):
            time.sleep(0.02)
        put(g, c)
        g.log_items.take()
        g.write(KEY_JUMP, b"\x90\x90")
        g.wait(0.1)
        g.write(KEY_JUMP, KEY_ORIG)
        seen, anims, _ = watch(g, c, 6)
        while busy(g, c):
            time.sleep(0.01)
        s1, icon = state(g, c), shown(g, c)
        g.shot(os.path.join(sys.argv[2], "%s_%d.png" % (name, k)))
        used = after(g, c)
        check(20 in anims and s1 == FULL and not seen and icon == ITEM and used == 3, "%s: %s, animations %s, changes %s, icon %s, %d uses" % (name, s1, anims, seen, icon, used))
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


def border_places(g):
    """As hit_fall_test.py."""
    tr, out = g.u32(0x5E8500), []
    for o in range(g.u32(tr + 0x88), g.u32(tr + 0x8C), 4):
        geo = g.u32(g.u32(g.u32(o) + 0x40) + 0x18)
        n, at = g.u32(geo + 0x14), g.u32(g.u32(geo + 0x5C) + 0x14)
        v = list(struct.iter_unpack("<3f", g.read(at, 12 * n)))
        for t in zip(v, v[1:], v[2:]):
            if max(q[1] for q in t) - min(q[1] for q in t) < 0.5 and max(math.dist(t[0], q) for q in t) > 5:
                out.append((sum(q[0] for q in t) / 3, sum(q[1] for q in t) / 3 - 0.6, sum(q[2] for q in t) / 3))
    return out


ALL = tuple(int(k) for k in os.environ["KINDS"].split(",")) if "KINDS" in os.environ else tuple(KINDS)
STEPS = {
    "water": lambda g: loop(g, "water, the game's time", dict(), drops),
    "own": lambda g: loop(g, "water, own time 4 s", dict(fall=40), drops),
    "border": lambda g: loop(g, "border, at once", dict(), border_places, water=False),
    "borderwait": lambda g: loop(g, "border, 2 s", dict(border=20), border_places),
    "key": lambda g: key(g, "reset key, at once", dict()),
    "keywait": lambda g: key(g, "reset key, 2 s", dict(key=20)),
    "hits": lambda g: loop(g, "hit on the road", dict(), None, ALL),
    "hitsfall": lambda g: loop(g, "hit in a fall, the game's time", dict(), drops, ALL),
    "hitsown": lambda g: loop(g, "hit in a fall, own time 4 s", dict(fall=40), drops, ALL),
}

if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    make = L.build
    L.build = lambda *a: make(*a, draws=True)
    sys.stdout.reconfigure(line_buffering=True)
    g = B.Sim(sys.argv[1], name="if_test.exe")
    try:
        for st in sys.argv[3:]:
            STEPS[st](g)
    finally:
        g.kill()
        B.T.restore()
    print("RESULT", "ok" if not R.bad else "FAIL %d" % len(R.bad))
    sys.exit(1 if R.bad else 0)
