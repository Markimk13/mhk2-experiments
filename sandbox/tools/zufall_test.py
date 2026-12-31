"""#43 point 5: "Zufall" in the three preset lists, in a test build without keys, focus or mouse:
the button "Zufall" of the tuning page, of "Fahrer" and of "Items". Each
is selected several times; after each press the chosen preset must be another built-in one (never
the one chosen before), the cursor on it, its name green, its description or values shown, its
values in the rows. Then a race with the last one drawn: the race must use its values (tuning: the
gravity; "Fahrer": the size of every kart; "Items": every strength of ITEM_FX). Pictures of each
list before and after the draws. Belongs in sandbox/tools/.

usage: zufall_test.py <out dir> [tuning] [figl] [itml]   (default: all three)
MHK2_GAME=game_en (with the build's ghost_new.exe) for the English
pages. E2E_PLANNERS (hex) = the km_* memory of the build (patch_200cc.py prints "planners at ...")."""
import os
import re
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break

import classtest as C   # noqa: E402
import gametexts   # noqa: E402
import kart_size_test as K   # noqa: E402
from mhk2patch import model   # noqa: E402

P = C.P
BASE = int(os.environ.get("E2E_PLANNERS", "8D4000"), 16)
GS_PTR = 0x005E8588
GREEN = "120 230 120"
DRAWS = int(os.environ.get("ZUFALL_DRAWS", "6"))
FAILS = []


def check(what, cond, detail=""):
    print("%s  %s%s" % ("ok  " if cond else "FAIL", what, "" if cond else "   " + str(detail)), flush=True)
    if not cond:
        FAILS.append(what)


def lines():
    from mhk2patch.texts import text_overrides
    lang = gametexts.language(C.GAME)
    return {k: C.plain(v) for k, v in text_overrides(lang)}


def raw_texts(g):
    return [t for _, _, t in C.items(g, raw=True)]


def name_of(text):
    return re.sub(r"</?marker>", "", C.plain(text)).strip()


def f32(g, va):
    return struct.unpack("<f", g.read(va, 4))[0]


def km(name):
    return K.km(BASE, name)


def start_race(g, cls, mode, track=3):
    for i in range(4):
        C.set_i32(g, 0x28 + 4 * i, track)
    C.set_i32(g, 0x48, 0)
    g.start_time_trial(cls, track, mode=mode)
    cm = g.u32(0x5E8520)
    t0 = time.time()
    while f32(g, cm + 0x20) < 1.0 and time.time() - t0 < 30:
        time.sleep(0.05)
    time.sleep(0.5)
    return K.cars(g)


def back_to_menu(g):
    """From the race back to the main menu: wait until the menu exists and shows page 0."""
    g.page(0)
    t0 = time.time()
    while time.time() - t0 < 30:
        time.sleep(0.5)
        try:
            if g.menu and g.menu_state() == 0 and C.items(g):
                break
        except OSError:
            pass
    time.sleep(1.0)


def draws(g, item_random, chosen, item_of, check_one, out, stem, extra_until=None):
    """Press "select" on the item "Zufall" DRAWS times (and on until extra_until(preset), up to 25
    more); check_one(preset) checks the state after each. Returns the presets drawn."""
    got = []
    before = chosen(g)
    n = 0
    while n < DRAWS or (extra_until and not extra_until(got[-1]) and n < DRAWS + 25):
        C.press(g, "select", item_random)
        time.sleep(0.4)
        now = chosen(g)
        n += 1
        check("%s draw %d: %s -> %s, another one" % (stem, n, before, now), now != before, now)
        check("%s draw %d: the cursor on the preset drawn" % (stem, n), C.sel(g) == item_of(now), (C.sel(g), item_of(now)))
        check_one(now)
        if n <= 3:
            g.shot(os.path.join(out, "%s_draw%d.png" % (stem, n)))
        got.append(now)
        before = now
    check("%s: %d different presets in %d draws" % (stem, len(set(got)), len(got)), len(set(got)) >= min(3, len(got)), got)
    return got


def test_tuning(g, out, L):
    C.set_i32(g, 0x10, 5)
    C.set_i32(g, C.UNLOCKED, 5)
    C.set_tune(g, P.TUNE_PRESETS[P.TUNE_PRESET_DEFAULT][1])
    C.set_i32(g, P.TUNE_LAST, P.TUNE_PRESET_DEFAULT)
    g.page(P.PAGE_TUNING)
    time.sleep(0.8)
    t = raw_texts(g)
    check("tuning: the button Zufall, x %s" % C.item_x(g, P.PICK_ITEM_RANDOM),
          name_of(t[P.PICK_ITEM_RANDOM]) == L[P.TXT_PICK_RANDOM] and C.item_x(g, P.PICK_ITEM_RANDOM) == P.PICK_X_RANDOM,
          t[P.PICK_ITEM_RANDOM])
    g.shot(os.path.join(out, "tuning.png"))
    C.press(g, "left", P.PICK_ITEM_EDIT)            # (left from Bearbeiten: Zufall)
    check("tuning: left from Bearbeiten reaches Zufall", C.sel(g) == P.PICK_ITEM_RANDOM, C.sel(g))
    time.sleep(0.4)
    g.shot(os.path.join(out, "tuning_on_zufall.png"))

    def item_of(n):
        return next(k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p == n)

    def chosen(g):
        return C.gp_i32(g, P.TUNE_LAST)

    def one(n):
        vals = [C.gp_i32(g, P.TUNE_VALUES + 4 * k) for k in range(P.PRESET_VALUES)]
        check("  a built-in preset, its values in the rows (%s)" % P.TUNE_PRESETS[n][0],
              0 <= n < len(P.TUNE_PRESETS) and vals == list(P.TUNE_PRESETS[n][1]), vals)
        t = raw_texts(g)
        k = item_of(n)
        check("  its entry green, the values line filled", GREEN in t[k] and len(C.plain(t[P.PICK_ITEM_VALUES])) > 10,
              (t[k], t[P.PICK_ITEM_VALUES]))
        check("  the page stays", g.menu_state() == P.PAGE_TUNING, g.menu_state())

    got = draws(g, P.PICK_ITEM_RANDOM, chosen, item_of, one, out, "tuning",
                extra_until=lambda n: P.TUNE_PRESETS[n][1][7] != 100)
    n = got[-1]
    print("tuning: drawn %s" % [P.TUNE_PRESETS[k][0] for k in got])
    C.press(g, "select", P.PICK_ITEM_NEXT)
    time.sleep(0.6)
    cs = start_race(g, 5, 0)
    world = g.u32(g.u32(g.u32(P.PHYS_MANAGER) + 4) + 4)
    grav = f32(g, world + P.WORLD_GRAVITY_Y)
    want = P.STOCK_GRAVITY_Y * P.TUNE_PRESETS[n][1][7] / 100.0
    check("tuning race with %s: gravity %.3f, expected %.3f" % (P.TUNE_PRESETS[n][0], grav, want), abs(grav - want) < 0.01)
    g.shot(os.path.join(out, "tuning_race.png"))
    back_to_menu(g)


def test_list(g, out, L, kind):
    figl = kind == "figl"
    entries = P.FIGL_ENTRIES if figl else P.ITML_ENTRIES
    random_item, item_edit = (P.FIGL_ITEM_RANDOM, P.FIGL_ITEM_EDIT) if figl else (P.ITML_ITEM_RANDOM, P.ITML_ITEM_EDIT)
    preset_off = P.CHARS_PRESET_VALUE if figl else P.ITEM_PRESET_VALUE
    item_info = P.FIGL_ITEM_INFO if figl else P.ITML_ITEM_INFO
    name0 = P.TXT_FIGL_NAME0 if figl else P.TXT_ITML_NAME0
    nrows = P.CHARS_PRESET_ROWS if figl else len(P.ITEM_CELLS)
    rows_off = P.CHAR_TEMPO_VALUES if figl else P.ITEM_CELL_VALUES
    preset_values = P.char_preset_values if figl else P.item_preset_values

    def item_of(e):
        return [x for x, _, _ in entries].index(e)

    def rows(g):
        return [C.gp_i32(g, rows_off + 4 * k) for k in range(nrows)]

    C.set_i32(g, 0x10, 2)
    C.set_i32(g, C.UNLOCKED, 5)
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    if figl:
        mine = [C.OPP_STD, 120, 80, 100, 150, 90, 70] + [1, 0, 0, 1, 0, 0, 0] + [1, 1, 0, 1, 1, 1, 1] \
            + [100, 60, 200, 100, 100, 150, 100] + [80]
        C.set_i32(g, P.PERCHAR_VALUE, 1)
    else:
        mine = list(P.item_std_values())
        mine[0] = 35
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 1)
    for k, v in enumerate(mine):
        C.set_i32(g, rows_off + 4 * k, v)
    C.set_i32(g, preset_off, 0)
    g.page(P.PAGE_FIGL if figl else P.PAGE_ITML)
    time.sleep(0.8)
    t = raw_texts(g)
    check("%s: the button Zufall where the tuning page has it" % kind,
          name_of(t[random_item]) == L[P.TXT_PICK_RANDOM] and C.item_x(g, random_item) == P.PICK_X_RANDOM, t[random_item])
    check("%s: Geändert is green" % kind, GREEN in t[item_of(0)])
    g.shot(os.path.join(out, "%s.png" % kind))
    C.press(g, "left", item_edit)
    check("%s: left from Bearbeiten: Zufall" % kind, C.sel(g) == random_item, C.sel(g))
    time.sleep(0.5)
    g.shot(os.path.join(out, "%s_on_zufall.png" % kind))

    def chosen(g):
        return C.gp_i32(g, preset_off)

    def one(p):
        npresets = len(P.CHAR_PRESETS if figl else P.ITEM_PRESETS)
        check("  a built-in preset (%s), its values in the rows" % L[name0 + p],
              1 <= p <= npresets and rows(g) == list(preset_values(p)))
        t = raw_texts(g)
        check("  its entry green, its description", GREEN in t[item_of(p)] and (L[name0 + p] + ":") in C.plain(t[item_info]),
              (t[item_of(p)], t[item_info]))
        check("  the page stays", g.menu_state() == (P.PAGE_FIGL if figl else P.PAGE_ITML), g.menu_state())

    if figl:
        until = lambda p: any(s != 100 for s in P.CHAR_PRESETS[p - 1][5])          # a preset with sizes
    else:
        until = lambda p: P.ITEM_PRESETS[p - 1][4] != 100                       # one with other strengths
    got = draws(g, random_item, chosen, item_of, one, out, kind, extra_until=until)
    print("%s: drawn %s" % (kind, [L[name0 + p] for p in got]))
    p = got[-1]
    if figl:
        cs = start_race(g, 2, 1)
        chars = list(g.read(km("km_char"), len(cs)))
        sizes = list(g.read(km("km_size"), len(cs)))      # (as codes, like the preset's values)
        vals = P.char_preset_values(p)
        want = [vals[-1] if k == 0 else vals[3 * P.CHARS + c] for k, c in enumerate(chars)]
        strs = list(g.read(km("km_str"), len(cs)))
        want_str = [P.STR_CODES[v >> 8] for v in want]    # (the second byte of a stored size; STR_FOLLOW: nothing of its own to check)
        want = [v & 0xFF for v in want]
        check("figl race with %s: the sizes %s, expected %s" % (L[name0 + p], sizes, want), sizes == want)
        check("figl race with %s: the strengths %s, expected %s (0: as the size)" % (L[name0 + p], strs, want_str),
              all(w in (P.STR_FOLLOW, s) for s, w in zip(strs, want_str)))
    else:
        cs = start_race(g, 2, 1)
        cells = P.item_preset_values(p)
        cell = {c: k for k, c in enumerate(P.ITEM_CELLS)}
        gs = g.u32(GS_PTR)
        bad = 0
        for mode, target, cl, a, b in P.ITEM_FX:
            f = P.item_pct(cl, cells[cell[cl]]) / 100.0
            if mode in (P.FX_GS_MUL, P.FX_GS_PUSH):
                v, game = f32(g, gs + target), f32(g, km("km_gs0") + target)
            else:
                v, game = f32(g, km(target[0]) + 4 * target[1]), 0.0
            want = model.item_fx(mode, f, game=game, a=a, b=b)
            bad += abs(v - want) > 1e-4 * max(1.0, abs(want))
        check("itml race with %s: all %d strengths as the model" % (L[name0 + p], len(P.ITEM_FX)), bad == 0, bad)
    g.shot(os.path.join(out, "%s_race.png" % kind))
    back_to_menu(g)
    if not figl:
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 0)


def main(out, parts):
    os.makedirs(out, exist_ok=True)
    L = lines()
    for part in ("tuning", "figl", "itml"):         # each in a game of its own (after a race the
        if part not in parts:                       # menu's items are not always readable at once)
            continue
        C.restore()
        g = C.G.Game(C.NEW_EXE)
        try:
            if part == "tuning":
                test_tuning(g, out, L)
            else:
                test_list(g, out, L, part)
        finally:
            g.kill()
    print("RESULT", "ok" if not FAILS else "FAIL: %d" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["tuning", "figl", "itml"])
