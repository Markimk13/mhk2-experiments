"""The built-in presets of the list of *Items* ("Pro Item", #43) in a test build without keys, focus or mouse
(sandbox; belongs in .claude/sandbox/tools/).

usage: items_presets.py <out dir> look | save[:<entry>...] | race:<entry>[:karts=20][:secs=60] ...
(MHK2_GAME=game_en, with the build's ghost_new.exe and an English text-20.csv, for the English pages;
E2E_PLANNERS: the hex address the patcher prints as "planners at", default 8D9000)

  look   the list with the cursor on each entry of the columns "Stärke" and "Fallen" (Enter: its values, the cursor, the
         description), up, down, left and right in them, the grid of the last one, "Erweitert"; pictures.
  save   an entry 1..N chosen and saved in settings.dat (the game writes it at a race start), the game started
         anew: the same entry, the same values.
  race   the entry chosen on the list, then a championship race (150 cc, "Neue Box" 1 s, all karts driven by the
         computer): the items every kart got (and how many were special), the factor and model scale of the placed
         ones, and how long each hit held a kart against model.hit_seconds; for the X-Feld the brake's
         time (car+268h) right after the hit."""
import collections
import os
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), ".claude", "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "own_slots.py")):
        sys.path.insert(0, _p)
        break
os.environ.setdefault("E2E_PLANNERS", "8D9000")
import classtest as C          # noqa: E402
import e2e_race as E           # noqa: E402
import kart_size_test as K     # noqa: E402
import own_slots as O          # noqa: E402
import stats_test as S         # noqa: E402
import zufall_test as Z        # noqa: E402
from mhk2patch import model    # noqa: E402

P = C.P
T = O.lines()
FAILS = []
TRAPS = (P.PU_HOLE, P.PU_FAKE, P.PU_XFIELD)


def comes(e):
    """The items a kart gets with entry e (by its shares)."""
    return tuple(i for i in range(P.ITEMS_N) if P.item_preset_values(e)[i])


def check(what, got, want=True):
    print("%s  %s%s" % ("ok  " if got == want else "FAIL", what, "" if got == want else "   got %r, want %r" % (got, want)), flush=True)
    if got != want:
        FAILS.append(what)


def select(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.5)


def look(out):
    L = O.List("itml")
    g = O.start("itml")
    try:
        O.go(g, L.page)
        its = C.items(g)
        print("list:", its)
        g.shot(os.path.join(out, "list.png"))
        strong, col = P.ITML_COLUMNS[2], P.ITML_COLUMNS[3]
        for e in strong + col:
            O.press(g, "select", L.item(e))
            check("entry %d (%s): chosen, its values, the cursor on Bearbeiten" % (e, T[L.name0 + e]),
                  (L.preset(g), L.get(g), C.sel(g)), (e, list(L.preset_values(e)), L.item_edit))
            select(g, L.item(e))
            t = O.texts(g)
            check("... its description", t[L.info], O.clean(T[P.TXT_ITML_INFO0 + e]))
            g.shot(os.path.join(out, "entry%d.png" % e))
        for c in (strong, col):
            for a, b in zip(c, c[1:]):
                select(g, L.item(a)), C.nav(g, "down")
                check("down from %d" % a, C.sel(g), L.item(b))
                select(g, L.item(b)), C.nav(g, "up")
                check("up from %d" % b, C.sel(g), L.item(a))
        nav = P.itml_nav()
        for e in strong + col:                           # left and right: the nearest one of the next column
            for way, key in ((2, "left"), (3, "right")):
                select(g, L.item(e))
                O.press(g, key)
                want = nav[way * P.ITML_NAV_N + L.item(e)]
                while want <= P.LIST_SLOTS:              # the own column is empty: the game goes on from its item
                    want = nav[way * P.ITML_NAV_N + want]
                check("%s from %d" % (key, e), C.sel(g), want)
        select(g, L.item(col[-1]))
        O.press(g, "select", L.item(col[-1]))
        O.press(g, "select", L.item_edit)
        check("Bearbeiten: the grid", (g.menu_state(), O.texts(g)[-2]), (L.edit, T[L.name0 + col[-1]]))
        g.shot(os.path.join(out, "grid.png"))
        for e in col:
            C.set_i32(g, P.ITEM_PRESET_VALUE, e)
            L.put(g, L.preset_values(e))
            C.set_i32(g, P.ITEM_PERITEM_VALUE, 1)
            O.go(g, P.PAGE_ITEMS)
            print("Items:", [x for x in O.texts(g) if T[L.name0 + e] in x])
            g.shot(os.path.join(out, "erw%d.png" % e))
        O.go(g, P.PAGE_ITEMS)
        g.shot(os.path.join(out, "items.png"))
    finally:
        g.kill()
        C.restore()


def save(out, entries):
    L = O.List("itml")
    for e in entries:
        g = O.start("itml")
        try:
            O.go(g, L.page)
            O.press(g, "select", L.item(e))
            Z.start_race(g, 2, 1)
        finally:
            g.kill()
        g = O.start("itml", restore=False)
        try:
            check("saved and started anew: entry %d" % e, (L.preset(g), L.get(g)), (e, list(L.preset_values(e))))
        finally:
            g.kill()
    C.restore()


def placed(g, car, spec_va, kind, special):
    """An item dropped behind the kart: (its factor, its model's scale), None: not found."""
    before = {x[0] for x in S.entries(g) if x[0]}
    g.write(car + 0x31D, b"\1")
    g.write(spec_va + struct.unpack("<i", g.read(car + 0x304, 4))[0], bytes([special]))
    S.fire(g, car, kind)
    t0 = time.time()
    while time.time() - t0 < 3:
        x = next((x[0] for x in S.entries(g) if x[0] and x[1] == kind and x[0] not in before), None)
        if x:
            try:
                time.sleep(0.1)                          # its model's first update
                f = 3.0 if any(g.read(x + P.ITEM_FACTOR[kind], 4)) else 1.0
                return f, round(struct.unpack("<f", g.read(g.u32(x + P.ITEM_MODEL[kind]) + P.MODEL_SCALE, 4))[0], 2) \
                    if kind in P.ITEM_MODEL else None
            except OSError:
                break
        time.sleep(0.005)
    return None, None


def race(out, e, karts=20, secs=60):
    L = O.List("itml")
    values = dict(zip(P.ITEM_CELLS, P.item_preset_values(e)))
    drawn = comes(e)
    f = {k: P.item_pct((P.ITEM_COL_HIT, k), values[(P.ITEM_COL_HIT, k)]) / 100 for k in TRAPS}
    g = O.start("itml")
    try:
        O.go(g, L.page)
        O.press(g, "select", L.item(e))
        check("race: entry %d (%s) chosen" % (e, T[L.name0 + e]), L.preset(g), e)
        C.set_i32(g, P.ITEM_RESPAWN_VALUE, 10)
        C.set_i32(g, P.KARTS_VALUE, karts)
        g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
        cs = Z.start_race(g, 2, 1, 0)
        check("%d karts" % karts, len(cs), karts)
        E.take_over(g, 0)
        n = len(cs)
        ci32 = lambda va: struct.unpack("<i", g.read(va, 4))[0]
        chars = [ci32(c + 0x330) for c in cs]
        spec_va, left_va = K.km(int(os.environ["E2E_PLANNERS"], 16), "km_spec"), K.km(int(os.environ["E2E_PLANNERS"], 16), "km_hitleft")
        held = [ci32(c + P.CAR_HELD_POWERUP) for c in cs]
        got, special = collections.Counter(), collections.Counter()
        kno, fresh = [ci32(c + 0x304) for c in cs], [None] * n
        cur, brake = [None] * n, [0.0] * n
        spins, holes, brakes, falls = [], [], [], 0
        shots, looks = 0, 0
        t0 = last = g.race_time()
        wall = time.time()
        while last - t0 < secs and time.time() - wall < secs + 40:
            t = g.race_time()
            if t == last:
                time.sleep(0.001)
                continue
            last, looks = t, looks + 1
            lefts = struct.unpack("<%df" % n, g.read(left_va, 4 * n))
            for k, c in enumerate(cs):
                blk = g.read(c, 0x2D4)
                item = struct.unpack_from("<i", blk, P.CAR_HELD_POWERUP)[0]
                if item != held[k]:
                    if 0 <= item < 8:
                        fresh[k] = item                  # (its flag: at the next look, both are written then)
                    held[k] = item
                elif fresh[k] is not None:
                    if held[k] == fresh[k]:
                        got[item] += 1
                        special[item] += g.read(spec_va + kno[k], 1)[0] != 0
                    fresh[k] = None
                b = struct.unpack_from("<f", blk, 0x268)[0]
                a, at = struct.unpack_from("<if", blk, 0x29C)
                if b > brake[k] + 0.05 and a not in (15, 24) and blk[P.CAR_XFIELD]:
                    brakes.append(b)
                brake[k] = b
                h = cur[k]
                if a in (15, 24):
                    if h is None or h[0] != a or at < h[2] - 1e-3 or lefts[k] > h[3] + 1e-3:
                        cur[k] = h = [a, t - at / (P.HOLE_ANIM_RATE if a == 15 else 1.0), at, lefts[k], lefts[k] != 0]
                    h[2], h[3] = at, lefts[k]
                elif h is not None:
                    kind = P.PU_HOLE if h[0] == 15 else P.PU_FAKE
                    if h[0] == 15 and f[kind] != 1 and not h[4]:
                        falls += 1                       # a fall off the track: the game's own time
                    else:
                        (holes if h[0] == 15 else spins).append((t - h[1], model.hit_seconds(kind, f[kind], chars[k])))
                    cur[k] = None
            if last - t0 > (shots + 1) * secs / 4 and shots < 3:
                shots += 1
                g.shot(os.path.join(out, "race%d_%d.png" % (e, shots)))
        total = sum(got.values())
        print("  %.0f s of race, %d looks/s, %d karts" % (last - t0, looks / (time.time() - wall), n))
        print("  drawn: %s" % ", ".join("%s %d (%d special)" % (T[P.TXT_ITEM_NAME0 + k], got[k], special[k]) for k in sorted(got)))
        check("only the items with a share drawn", set(got), set(drawn))
        want = values[(P.ITEM_COL_SPECIAL, P.PU_HOLE)]
        share = 100.0 * sum(special.values()) / max(total, 1)
        print("  special: %.0f %% of %d (the preset: %d %%)" % (share, total, want))
        check("the special share fits", abs(share - want) <= (0 if want == 0 else 12))
        size = values[(P.ITEM_COL_SIZE, P.PU_FAKE)] / 100
        for kind in TRAPS:
            for sp in (0, 1):
                fac = sc = None
                for _ in range(6):                       # (it can hit a kart at once and be gone)
                    fac, sc = placed(g, cs[0], spec_va, kind, sp)
                    if fac is not None:
                        break
                    time.sleep(0.5)
                print("  a %s%s dropped by player 1: factor %s, model scale %s" % (
                    "special " if sp else "", T[P.TXT_ITEM_NAME0 + kind], fac, sc))
                if kind in P.ITEM_MODEL:
                    # (the game's own: Fakebox 1, X-Feld 3)
                    check("  its model's scale", sc, round(size * (P.SPECIAL_K if sp else 1) * (3 if kind == P.PU_XFIELD else 1), 2))
        for what, hits in (("spin (Fakebox)", spins), ("Wurfloch", holes)):
            if hits:
                d = sorted(x - w for x, w in hits)
                secs_ = sorted(x for x, _ in hits)
                print("  %s: %d hits, %.2f..%.2f s, median %.2f; against the model %+.3f..%+.3f, median %+.3f" % (
                    what, len(hits), secs_[0], secs_[-1], secs_[len(hits) // 2], d[0], d[-1], d[len(d) // 2]))
                check("  %s: the median as the model" % what, abs(d[len(d) // 2]) < 0.06)
            else:
                check("  %s: some hits" % what, 0, "> 0")
        want = P.HIT_XFIELD_S * f[P.PU_XFIELD]
        print("  X-Feld: %d hits, the brake %.2f..%.2f s, model %.2f s; falls off the track: %d" % (
            len(brakes), min(brakes, default=0), max(brakes, default=0), want, falls))
        check("  X-Feld: the brake's time", bool(brakes) and abs(sorted(brakes)[len(brakes) // 2] - want) < 0.06)
        check("the game runs", K.H.alive() if hasattr(K, "H") else True)
    finally:
        g.kill()
        C.restore()


def main(out, parts):
    os.makedirs(out, exist_ok=True)
    for part in parts:
        x = part.split(":")
        print("== " + part, flush=True)
        if x[0] == "race":
            race(out, int(x[1]), **{k: int(v) for k, v in (o.split("=") for o in x[2:])})
        else:
            look(out) if x[0] == "look" else save(out, [int(e) for e in x[1:]] or [1, 3, 7, 8, 11])
    print("RESULT", "ok" if not FAILS else "FAIL: %d %s" % (len(FAILS), FAILS))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["look"])
