"""The built-in presets of *Items* that have variants (1.14: "Wundertüte" .. "Klein, aber oho"; ITEM_PRESET_VARS)
in a test build without keys, focus or mouse (sandbox; belongs in sandbox/tools/).

usage: items_var_presets.py <out dir> [list] [locked] [race[:<entry>[:<karts>[:<seconds>]]]]
(E2E_PLANNERS: the hex address the patcher prints as "planners at"; MHK2_GAME=game_en for the English pages)

  list    each one chosen on the list: its values and variants, the description; the grid; a changed variant gives "Geändert"
          and back the preset; the tab: ← and → go through all of them; a copy as an own preset keeps the variants.
  locked  in the walkthrough before the variants are open: none of them on the list, with ← and → or with "Zufall".
  race    each one in a race: the variants of every item as the model has them (km_var), what the karts draw; the save read
          again by a new game."""
import collections
import os
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _here)
os.environ.setdefault("E2E_PLANNERS", "8DC000")
import classtest as C          # noqa: E402
import e2e_race as E           # noqa: E402
import own_slots as O          # noqa: E402
import variants_page as V      # noqa: E402
import zufall_test as Z        # noqa: E402
from mhk2patch import model    # noqa: E402

P, T, check = C.P, O.lines(), O.check
L = O.List("itml")
NEW = range(P.ITEMS_VAR0, P.ITML_N)
state = lambda g: (L.preset(g), L.get(g), V.block(g))
want = lambda e: (e, list(P.item_preset_values(e)), P.item_preset_block(e))


def varied(e):
    """The items that entry e gives, the ones with several variants first."""
    cells, block = want(e)[1:]
    given = [i for i in range(P.ITEMS_N) if cells[i] or not any(cells[:P.ITEMS_N])]
    return sorted(given, key=lambda i: len(model.var_load(cells, block, i)) < 2)


def start(tour=True, **kw):
    g = O.start("itml", **kw)
    if not kw:
        V.setup(g, tour)
    return g


def test_list(out):
    g = start()
    shot = lambda n: g.shot(os.path.join(out, n + ".png"))
    try:
        for e in NEW:
            O.go(g, L.page)
            O.press(g, "select", L.item(e))
            check("entry %d (%s): its values and variants, the cursor on Bearbeiten" % (e, T[L.name0 + e]),
                  (state(g), C.sel(g)), (want(e), L.item_edit))
            check("... its description", O.texts(g)[L.info], O.clean(T[P.TXT_ITML_INFO0 + e]))
            shot("entry%d" % e)
            O.press(g, "select", L.item_edit)
            check("... Bearbeiten: the grid with its name", (g.menu_state(), O.texts(g)[-2]), (L.edit, T[L.name0 + e]))
            shot("grid%d" % e)
            V.page(g, varied(e)[0])
            shot("vars%d" % e)
            O.go(g, P.PAGE_ITEMS)
            shot("tab%d" % e)
        e = NEW[0]
        O.go(g, L.page)
        O.press(g, "select", L.item(e))
        O.press(g, "select", L.item_edit)
        V.page(g, 5)
        O.press(g, "right", 1)                                       # a value of the first variant
        check("a changed variant: Geändert", (L.preset(g), V.block(g) != P.item_preset_block(e)), (0, True))
        O.go(g, P.PAGE_ITEMS)
        t = " | ".join((C.tab_text(g, P.TAB_ITEMS), *(x[2] for x in C.items(g))))
        check("... the tab names the preset and only that item: %r" % t, T[P.TXT_CHG_CHANGED] % T[L.name0 + e] in t and T[P.TXT_ITEM_NAME0 + 5] in t
              and T[P.TXT_ITEM_NAME0] not in t)
        shot("tab_changed")
        V.page(g, 5)
        O.press(g, "left", 1)
        check("... and back: the preset again", state(g), want(e))
        # the tab's row: through all presets and back
        page_order = [e for e in P.ITML_ORDER if e < P.LIST_OWN0]          # (the arrows go as the list shows them)
        for way, order in (("right", page_order), ("left", page_order[::-1])):
            O.go(g, L.page)
            O.press(g, "select", L.item(order[0]))
            O.go(g, P.PAGE_ITEMS)
            for n in order[1:]:
                O.press(g, way, P.ITEMS_ITEM_PERITEM)
                if state(g) != want(n):
                    check("%s on the row: entry %d" % (way, n), state(g), want(n))
            check("%s on the row: all presets, the last one %d" % (way, order[-1]), state(g), want(order[-1]))
        O.go(g, L.page)
        O.press(g, "select", L.item(e))
        O.press(g, "select", L.item_edit)
        O.press(g, "select", L.save)
        check("Speichern: an own preset with the same variants", (L.slot(g, 0)[0], g.read(g.gp + P.var_block(1), P.VAR_BLOCK)), want(e)[1:])
    finally:
        g.kill()
        C.restore()


def test_locked(out):
    g = start(tour=False)
    try:
        O.go(g, L.page)
        t = O.raw(g)
        check("locked: none of them on the list", [t[L.item(e)][0] for e in NEW], [0] * len(NEW))
        check("... the others are", all(t[L.item(e)][0] for e in range(1, P.ITEMS_VAR0)))
        g.shot(os.path.join(out, "locked.png"))
        last = P.ITEMS_VAR0 - 1
        O.press(g, "select", L.item(last))
        check("... a preset chosen", L.preset(g), last)
        V.cursor(g, L.item(last))
        C.nav(g, "down")
        check("... down from the last of its column: Bearbeiten or Zurück", C.sel(g) in (L.item_edit, L.item_back))
        O.go(g, P.PAGE_ITEMS)
        O.press(g, "right", P.ITEMS_ITEM_PERITEM)
        check("... → on the row from the last one: round to the first one", L.preset(g), P.ITEMS_STD)
        O.go(g, L.page)
        got = set()
        for _ in range(40):
            O.press(g, "select", L.item_random)
            got.add(L.preset(g))
        check("... Zufall 40 times: only the others %s" % sorted(got), got <= set(range(1, P.ITEMS_VAR0)) and len(got) > 6)
    finally:
        g.kill()
        C.restore()


def test_race(out, entries=NEW, karts=20, secs=25):
    for e in entries:
        g = start()
        try:
            O.go(g, L.page)
            O.press(g, "select", L.item(e))
            C.set_i32(g, P.ITEM_RESPAWN_VALUE, 10)
            C.set_i32(g, P.KARTS_VALUE, karts)
            g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
            cs = Z.start_race(g, 2, 1, 0)
            _, cells, block = want(e)
            check("race with %s: every item's variants as the model" % T[L.name0 + e],
                  [V.shown(g, i, "km_var") for i in range(P.ITEMS_N)], [model.var_load(cells, block, i) for i in range(P.ITEMS_N)])
            base = V.K.km(V.BASE, "km_spec")
            kno = [struct.unpack("<i", g.read(c + 0x304, 4))[0] for c in cs]
            held, got, t0, wall = [-1] * len(cs), collections.Counter(), g.race_time(), time.time()
            E.take_over(g, 0)
            most = size = 0
            while g.race_time() - t0 < secs and time.time() - wall < secs * 2 + 20:
                world = g.u32(g.u32(cs[0] + 0x44) + 0x24)
                size, used = struct.unpack("<2I", g.read(world + 0x48, 8))
                most = max(most, used)
                for k, c in enumerate(cs):
                    i = struct.unpack("<i", g.read(c + P.CAR_HELD_POWERUP, 4))[0]
                    if i != held[k] and 0 <= i < 8:
                        time.sleep(0.01)
                        got[i, g.read(base + kno[k], 1)[0]] += 1
                    held[k] = i
                time.sleep(0.01)
            n = collections.Counter(v for (_, v), c in got.items() for _ in range(c))
            print("  drawn per variant:", dict(sorted(n.items())), "items:", sorted({i for i, _ in got}))
            print("  per item and variant:", dict(sorted(got.items())))
            print("  %.0f s of race, %d karts, at most %d of %d bodies" % (g.race_time() - t0, len(cs), most, size))
            check("... the race runs to its end", g.race_time() - t0 >= secs * 0.95 and len(cs) == karts and most <= size, True)
            check("... several variants drawn", len(n) > 1 or e == P.ITEMS_VAR0 + 1 or P.ITEM_PRESETS[e - 1][0] == "ip_triple", True)
            check("... only items and variants there are",
                  [x for x in got if x[0] not in varied(e) or x[1] >= len(model.var_load(cells, block, x[0]))], [])
            g.shot(os.path.join(out, "race%d.png" % e))
        finally:
            g.kill()
        g = start(restore=False)
        try:
            check("... saved and started anew", state(g), want(e))
        finally:
            g.kill()
            C.restore()


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for part in sys.argv[2:] or ["list", "locked", "race"]:
        print("== " + part, flush=True)
        name, _, entry = part.partition(":")
        {"list": test_list, "locked": test_locked, "race": test_race}[name](sys.argv[1], *([(int(entry.split(":")[0]),), *map(int, entry.split(":")[1:])] if entry else ()))
    print("RESULT", "ok" if not O.FAILS else "FAIL: %d %s" % (len(O.FAILS), O.FAILS))
    sys.exit(1 if O.FAILS else 0)
