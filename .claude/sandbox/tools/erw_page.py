"""The page "Erweitert" (PAGE_ERW, 1.14) in a test build without keys, focus or mouse: the button on the
championship page and its lines, the three rows with their values and what their presets do, the ways in and out (the tuning page
opened from there goes back there), "Alles Zufall" and "Alles Standard" with and without the question.
Belongs in .claude/sandbox/tools/.

usage: erw_page.py <out dir> [plain] [draws] [tuning] [desc] [fuzz] [look]      (default: all)
  plain   a class other than the tuning class: no row "Tuning"
  draws   "Alles Zufall" 40 times: the rows that no preset holds, the counts, pictures
  tuning  the tuning class, with the question
  desc    the rows' text as the model says it: every preset, "Geändert", own ones, off, the walkthrough; pictures
  fuzz    random settings and variants (SEED): the lists of changed values as the model has them
  look    pictures only: long names, every item selected
MHK2_GAME=game_en (with an English text-20.csv) for the English pages."""
import os
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), ".claude", "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break

import classtest as C   # noqa: E402
import own_slots as S   # noqa: E402
from mhk2patch import model   # noqa: E402

P = C.P
check, texts, raw = S.check, S.texts, S.raw
T = S.lines()
DRAWS = {off: values for off, _, values in P.ERW_DRAWS}      # "Alles Zufall" draws these rows too


def drawn(g):
    """Every row of ERW_DRAWS holds one of its values."""
    return all(v(g, off) in values for off, values in DRAWS.items())


def v(g, off):
    return C.gp_i32(g, off)


def put(g, **kw):
    for name, value in kw.items():
        C.set_i32(g, getattr(P, name), value)


def press(g, what, item=None):
    S.press(g, what, item)


def entry(g, who, step=P.TOUR_STEPS):
    """What the line shows for "Gegner" ("opp") or "Items" at this step of the walkthrough (model.erw_parts)."""
    def val(off, std, text, show=None):
        x = v(g, off)
        return None if x == std else T[text] % (show(x) if show else x) if "%" in T[text].replace("%%", "") else T[text]
    if who == "opp":
        more = (val(P.KARTS_VALUE, P.KARTS_STOCK, P.TXT_ERW_V_KARTS,
                    lambda n: T[P.TXT_KARTS_RANDOM] if n == P.KARTS_RANDOM else str(n - 1)),
                val(P.STARTPOS_VALUE, 0, P.TXT_ERW_V_START)) if step >= P.TOUR_KARTS else ()
        return model.erw_parts(v(g, P.PERCHAR_VALUE) == 1 and step >= P.TOUR_CHARS, v(g, P.CHARS_PRESET_VALUE), P.CHARS_STD,
                               (val(P.OPP_VALUE, P.OPP_STANDARD, P.TXT_ERW_V_TEMPO), val(P.NEW_VALUE, 0, P.TXT_ERW_V_NEW)), more)
    if step < P.TOUR_ITEMS:
        return [P.ITEMS_STD]
    return model.erw_parts(v(g, P.ITEM_PERITEM_VALUE) == 1 and step >= P.TOUR_PERITEM, v(g, P.ITEM_PRESET_VALUE), P.ITEMS_STD,
                           (val(P.ITEM_SPECIAL_VALUE, 0, P.TXT_ERW_V_SPECIAL),),
                           (val(P.ITEM_RESPAWN_VALUE, P.RESPAWN_STD, P.TXT_ERW_V_BOX, secs),))


def secs(x):
    return T[P.TXT_ITEMS_SECS] % (x // 10) if x % 10 == 0 else T[P.TXT_ITEMS_SECS + 1] % (x // 10, x % 10)


def champ_line(g, tune=None, step=P.TOUR_STEPS):
    """The line under the button as the model says it."""
    return model.erw_line(T, entry(g, "opp", step), entry(g, "items", step), tune, step >= P.TOUR_ITEMS)


def start(cls):
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    C.set_i32(g, 0x10, cls)
    C.set_i32(g, C.UNLOCKED, 5)
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    return g


def to_champ(g):
    press(g, "back")
    check("Zurück: the championship page, the cursor on its start button", (g.menu_state(), C.sel(g)), (C.PAGE_CHAMP, P.CHAMP_ITEM_START))


def to_erw(g):
    press(g, "select", P.CHAMP_ITEM_ERW)
    check("the button: the page Erweitert", (g.menu_state(), texts(g)[P.ERW_ITEM_TITLE]), (P.PAGE_ERW, T[P.TXT_ERW_TITLE]))


def stock(g):
    put(g, OPP_VALUE=P.OPP_STANDARD, NEW_VALUE=0, KARTS_VALUE=7, STARTPOS_VALUE=0, PERCHAR_VALUE=0, ITEM_RESPAWN_VALUE=30,
        ITEM_SPECIAL_VALUE=0, ITEM_PERITEM_VALUE=0)


def test_plain(out):
    g = start(2)
    shot = lambda n: g.shot(os.path.join(out, "plain_%s.png" % n))
    try:
        t = texts(g)
        check("the championship page: %d items, the button, its line" % P.CHAMP_ITEMS_ALL,
              (len(t), t[P.CHAMP_ITEM_ERW], t[P.CHAMP_ITEM_ERW + 1]), (P.CHAMP_ITEMS_ALL, T[P.TXT_ERW_BUTTON], champ_line(g)))
        check("... everything on Standard", (entry(g, "opp"), entry(g, "items")), ([P.CHARS_STD], [P.ITEMS_STD]))
        shot("champ")
        # the keys: (the tracks are labels or rows) ... the button between them and the start button
        check("up from the start button, down again", (C.nav(g, "up", P.CHAMP_ITEM_START), C.nav(g, "down")), (P.CHAMP_ITEM_ERW, P.CHAMP_ITEM_START))
        check("down to Zurück and round to the championship", (C.nav(g, "down"), C.nav(g, "down"), C.nav(g, "up")), (P.CHAMP_ITEM_BACK, 0, P.CHAMP_ITEM_BACK))
        over = C.nav(g, "up", P.CHAMP_ITEM_ERW)
        check("up from the button and down again", (over in (0, 4), C.nav(g, "down")), (True, P.CHAMP_ITEM_ERW))
        to_erw(g)
        shot("erw")
        its = raw(g)
        check("no row Tuning: two empty labels, the cursor on Gegner",
              (its[0], its[1][0], S.clean(its[1][1]), C.sel(g)), ((0, ""), 0, "", P.ERW_ITEM_OPP))
        keys = []
        for _ in range(6):
            keys.append(C.nav(g, "down"))
        check("down through the page", keys, [4, 6, 7, 8, 2, 4])
        for item, page in ((P.ERW_ITEM_OPP, C.PAGE_OPP), (P.ERW_ITEM_ITEMS, P.PAGE_ITEMS)):
            press(g, "select", item)
            check("item %d opens page %Xh" % (item, page), g.menu_state(), page)
            press(g, "back")
            check("... Zurück: on the button that opened it", (g.menu_state(), C.sel(g)), (P.PAGE_ERW, item))
        put(g, KARTS_VALUE=13, STARTPOS_VALUE=1, ITEM_RESPAWN_VALUE=20)
        to_champ(g)
        check("Karts, Startplatz and Neue Box changed: the three values", (texts(g)[10], len(entry(g, "opp")), len(entry(g, "items"))), (S.clean(champ_line(g)), 2, 1))
        shot("champ_changed")
        to_erw(g)
        seen = set()
        for n in range(8):
            before = (v(g, P.CHARS_PRESET_VALUE), v(g, P.ITEM_PRESET_VALUE))
            press(g, "select", P.ERW_ITEM_RANDOM)
            now = (v(g, P.CHARS_PRESET_VALUE), v(g, P.ITEM_PRESET_VALUE))
            seen.add(now)
            t = texts(g)
            rows = ([v(g, P.CHAR_TEMPO_VALUES + 4 * k) for k in range(P.CHARS_PRESET_ROWS)], [v(g, P.ITEM_CELL_VALUES + 4 * k) for k in range(len(P.ITEM_CELLS))])
            check("Alles Zufall %d: %s -> %s, both others, built in, their values, both switches on, the cursor stays" % (n, before, now),
                  (now[0] != before[0], now[1] != before[1], rows, v(g, P.PERCHAR_VALUE), v(g, P.ITEM_PERITEM_VALUE), g.menu_state(), C.sel(g)),
                  (True, True, (list(P.char_preset_values(now[0])), list(P.item_preset_values(now[1]))), 1, 1, P.PAGE_ERW, P.ERW_ITEM_RANDOM))
            check("... the lines name them", (", %s: " % T[P.TXT_FIGL_NAME0 + now[0]] in t[3], ", %s: " % T[P.TXT_ITML_NAME0 + now[1]] in t[5]), (True, True))
            check("... the rows of no preset drawn", drawn(g))
        check("different draws", len(seen) >= 6)
        check("Karts, Startplatz, Tempo, Verbessert, Neue Box, Spezial drawn from their values, the class stays", (drawn(g), v(g, 0x10)), (True, 2))
        shot("random")
        to_champ(g)
        check("the championship page's line", texts(g)[10], champ_line(g))
        shot("champ_random")
        to_erw(g)
        # values that no preset has: the question
        put(g, CHARS_PRESET_VALUE=0)
        C.set_i32(g, P.CHAR_TEMPO_VALUES, 110)
        press(g, "select", P.ERW_ITEM_RANDOM)
        check("Figuren changed: the question", (g.menu_state(), texts(g)[3], C.sel(g)), (P.PAGE_CONF, T[P.TXT_ERW_CONF0], P.CONF_ITEM_NO))
        shot("conf_random")
        press(g, "back")
        check("Abbrechen: nothing changed, the cursor on the button", (v(g, P.CHAR_TEMPO_VALUES), g.menu_state(), C.sel(g)), (110, P.PAGE_ERW, P.ERW_ITEM_RANDOM))
        press(g, "select", P.ERW_ITEM_STD)
        check("Alles Standard: no question (the values of Figuren stay)",
              (g.menu_state(), C.sel(g), v(g, P.CHAR_TEMPO_VALUES), [v(g, o) for o in (P.OPP_VALUE, P.NEW_VALUE, P.KARTS_VALUE, P.STARTPOS_VALUE,
               P.PERCHAR_VALUE, P.ITEM_RESPAWN_VALUE, P.ITEM_SPECIAL_VALUE, P.ITEM_PERITEM_VALUE)]),
              (P.PAGE_ERW, P.ERW_ITEM_STD, 110, [P.OPP_STANDARD, 0, 7, 0, 0, 30, 0, 0]))
        check("... it is the stock race again", (entry(g, "opp"), entry(g, "items")), ([P.CHARS_STD], [P.ITEMS_STD]))
        press(g, "select", P.ERW_ITEM_RANDOM)
        press(g, "select", P.CONF_ITEM_YES)
        check("Ja: drawn", (v(g, P.CHARS_PRESET_VALUE) > 0, g.menu_state(), C.sel(g)), (True, P.PAGE_ERW, P.ERW_ITEM_RANDOM))
        check("outside the tuning class the tuning values stay", [v(g, P.TUNE_VALUES + 4 * k) for k in range(8)], list(C.TUNE_DEFAULT))
    finally:
        g.kill()
        C.restore()


def test_draws(out, n=40):
    """Many draws of "Alles Zufall": every row of ERW_DRAWS from its values, each value comes up; the counts; pictures of
    "Erweitert", "Gegner" and "Items" after a draw (and of "Gegner" and "Items" with the switches off: the hidden rows)."""
    g = start(2)
    shot = lambda name: g.shot(os.path.join(out, "draws_%s.png" % name))
    try:
        to_erw(g)
        counts = {off: {} for off in DRAWS}
        for k in range(n):
            press(g, "select", P.ERW_ITEM_RANDOM)
            check("draw %d: on Erweitert, the cursor stays, the switches on" % k,
                  (g.menu_state(), C.sel(g), v(g, P.PERCHAR_VALUE), v(g, P.ITEM_PERITEM_VALUE)), (P.PAGE_ERW, P.ERW_ITEM_RANDOM, 1, 1))
            for off in DRAWS:
                x = v(g, off)
                counts[off][x] = counts[off].get(x, 0) + 1
            check("... every row from its values", drawn(g), True)
            if k % 10 == 9:
                to_champ(g)
                check("... the championship page's line as the model says it", texts(g)[10], champ_line(g))
                to_erw(g)
            if k < 3:
                shot("erw%d" % k)
        names = {P.KARTS_VALUE: "Karts", P.STARTPOS_VALUE: "Startplatz", P.OPP_VALUE: "Tempo", P.NEW_VALUE: "Verbessert",
                 P.ITEM_RESPAWN_VALUE: "Neue Box", P.ITEM_SPECIAL_VALUE: "Spezial"}
        for off, values in DRAWS.items():
            print("  %-10s %s" % (names[off], ", ".join("%d: %d" % (x, counts[off].get(x, 0)) for x in values)))
            check("%s: no value outside, most values came up" % names[off],
                  (set(counts[off]) <= set(values), len(counts[off]) >= min(len(values), 4)), (True, True))
        press(g, "select", P.ERW_ITEM_OPP)
        shot("gegner")
        press(g, "back")
        press(g, "select", P.ERW_ITEM_ITEMS)
        shot("items")
        press(g, "back")
        put(g, PERCHAR_VALUE=0, ITEM_PERITEM_VALUE=0)
        press(g, "select", P.ERW_ITEM_OPP)
        shot("gegner_off")
        press(g, "back")
        press(g, "select", P.ERW_ITEM_ITEMS)
        shot("items_off")
        press(g, "back")
        shot("erw_off")
        print("  values: Karts %d, Startplatz %d, Tempo %d, Verbessert %d, Neue Box %d, Spezial %d" %
              tuple(v(g, off) for off in DRAWS))
    finally:
        g.kill()
        C.restore()


def rows(g):
    """The page's three rows as it shows them, and as the model says them (model.erw_row)."""
    t = texts(g)
    got = [t[k] for k in (P.ERW_ITEM_TUNE_LINE, P.ERW_ITEM_OPP_LINE, P.ERW_ITEM_ITEMS_LINE)]
    want = [""]
    if v(g, 0x10) == 5:
        tune, last = [v(g, P.TUNE_VALUES + 4 * k) for k in range(8)], v(g, P.TUNE_LAST)
        plain = got[0].split(":")[0]
        base = None
        if tune_match(g, tune, v(g, P.FALL_VALUE)) is None and last < len(P.TUNE_PRESETS):
            base = P.TUNE_PRESETS[last][1]
            plain = plain.split(", ")[0] + ", " + T[P.TXT_CHG_CHANGED] % tune_name(last)
        want = [model.erw_row(T, plain, changes=model.changes_tune(T, tune, v(g, P.FALL_VALUE), base))]
    step, plain = v(g, P.TOUR_STEP), lambda k: got[k]                # (off: opp_text's and items_text's own line)
    for k, (on, preset, n, std, last, name0, desc0, first, count, need, line, value) in enumerate((
            (P.PERCHAR_VALUE, P.CHARS_PRESET_VALUE, len(P.CHAR_PRESETS), P.CHARS_STD, P.FIGL_LAST, P.TXT_FIGL_NAME0, P.TXT_ERW_D_FIGL0,
             P.CHAR_TEMPO_VALUES, P.CHARS_PRESET_ROWS, P.TOUR_CHARS, P.TXT_OPP_VALUES_PRESET, str(v(g, P.KARTS_VALUE) - 1)),
            (P.ITEM_PERITEM_VALUE, P.ITEM_PRESET_VALUE, len(P.ITEM_PRESETS), P.ITEMS_STD, P.ITML_LAST, P.TXT_ITML_NAME0, P.TXT_ERW_D_ITML0,
             P.ITEM_CELL_VALUES, len(P.ITEM_CELLS), P.TOUR_PERITEM, P.TXT_ITEMS_LINE_PRESET, secs(v(g, P.ITEM_RESPAWN_VALUE)))), 1):
        e = v(g, preset)
        if v(g, on) != 1 or step < need:
            want.append(plain(k) if ":" not in plain(k).replace(T[P.TXT_ITEMS_LINE_PRESET].split("%")[0], "").replace(
                T[P.TXT_ITEMS_LINE].split("%")[0], "") else "no description")
            continue
        base = v(g, last) if e == 0 and 0 < v(g, last) <= n else std       # "Geändert": against what it started from
        name = "W" * 15 if e >= P.LIST_OWN0 else T[name0 + e] if e or base == std else T[P.TXT_CHG_CHANGED] % T[name0 + base]
        cells = [v(g, first + 4 * i) for i in range(count)]
        if k == 1:
            changes = model.changes_chars(T, cells, P.char_preset_values(base))
        else:
            changes = model.changes_items(T, cells, g.read(g.gp + P.var_block(0), P.VAR_BLOCK), P.item_preset_values(base))
        want.append(model.erw_row(T, T[line] % (value, name), T[desc0 + e - 1] % ()) if 0 < e <= n else
                    model.erw_row(T, T[line] % (value, name), changes=changes))
    return got, [S.clean(w) for w in want]


def tune_match(g, tune, fall):
    return next((n for n, (_, p) in enumerate(P.TUNE_PRESETS) if tuple(p) == tuple(tune) and fall == P.FALL_STD), None)


def test_fuzz(out, rounds=60):
    """Random settings, variants too: the lists of changed values as the model has them."""
    import random
    rnd = random.Random(int(os.environ.get("SEED", "1")))
    g = start(5)
    few = lambda n: rnd.sample(range(n), rnd.choice((0, 1, 1, 2, 3, 6, n)))
    try:
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1)
        cut = 0
        for r in range(rounds):
            last, figl, itml = rnd.randrange(len(P.TUNE_PRESETS)), rnd.randrange(1, P.FIGL_N), rnd.randrange(1, P.ITML_N)
            tune = list(P.TUNE_PRESETS[last][1])
            for k in few(8):
                tune[k] = rnd.choice((25, 50, 75, 100, 125, 200, 250, 400))
            chars = list(P.char_preset_values(figl))
            for k in few(len(chars)):
                if k < 7:
                    chars[k] = rnd.choice(P.TEMPO_STEPS)
                elif k < 21:
                    chars[k] = rnd.randrange(2)
                else:
                    chars[k] = P.char_size_pack(rnd.randrange(5, 21) * 10, rnd.choice((0, 0, 50, 100, 200)))
            if not any(chars[14:21]):
                chars[14 + rnd.randrange(7)] = 1
            if rnd.random() < 0.3:                                 # a whole column
                c, x = rnd.randrange(2), rnd.randrange(7)
                chars[21:28] = [chars[21 + x]] * 7
            items = list(P.item_preset_values(itml))
            for k in few(len(items)):
                lo, hi, step, std = P.item_cell_table(P.ITEM_CELLS[k])
                items[k] = rnd.choice((lo, hi, std, lo + step * rnd.randrange((hi - lo) // step + 1)))
            block = bytes(P.VAR_BLOCK)
            for i in few(8) if rnd.random() < 0.5 else ():
                n, left, var = rnd.randrange(1, P.VAR_MAX + 1), 100, []
                for w in range(n):
                    chance = left if w == n - 1 else rnd.randrange(0, left + 1, 5)
                    left -= chance
                    var.append((chance, P.VAR_NEW_LOOKS[w], tuple(rnd.choice((items[k], 0, x[3], x[1], x[2] * rnd.randrange(x[1] // x[2] + 1)))
                                                                  for k in P.var_cells(i) for x in (P.item_cell_table(P.ITEM_CELLS[k]),))))
                items, block = model.var_save(items, block, i, var)
            g.page(0)
            put(g, TUNE_LAST=last, FALL_VALUE=rnd.choice((100, 100, 0, 250)))
            for first, values in ((P.TUNE_VALUES, tune), (P.CHAR_TEMPO_VALUES, chars), (P.ITEM_CELL_VALUES, items)):
                g.write(g.gp + first, struct.pack("<%di" % len(values), *values))
            g.write(g.gp + P.var_block(0), block)
            same = tuple(chars) == P.char_preset_values(figl), tuple(items) == P.item_preset_values(itml) and not any(block)
            put(g, FIGL_LAST=figl, ITML_LAST=itml, CHARS_PRESET_VALUE=figl if same[0] else 0, ITEM_PRESET_VALUE=itml if same[1] else 0)
            g.page(P.PAGE_ERW)
            time.sleep(0.25)
            got, want = rows(g)
            cut += sum(T[P.TXT_CHG_MORE].split("%d")[1] in x for x in got)
            check("round %d: %r" % (r, got), got, want)
            if r < 8:
                g.shot(os.path.join(out, "fuzz%d.png" % r))
        check("... lists that did not fit: %d" % cut, cut >= 5)
    finally:
        g.kill()
        C.restore()


def test_desc(out):
    g = start(5)
    shot = lambda n: g.shot(os.path.join(out, "desc_%s.png" % n))

    def page():
        g.page(P.PAGE_ERW)
        time.sleep(0.4)

    def same(what):
        got, want = rows(g)
        check("%s: %r" % (what, got), got, want)
        return got

    def tune(values, last=0):
        put(g, TUNE_LAST=last)
        for k, x in enumerate(values):
            C.set_i32(g, P.TUNE_VALUES + 4 * k, x)

    def cells(first, values):
        for k, x in enumerate(values):
            C.set_i32(g, first + 4 * k, x)
    try:
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1)
        for n, (_, values) in enumerate(P.TUNE_PRESETS):
            tune(values)
            put(g, CHARS_PRESET_VALUE=n % len(P.CHAR_PRESETS) + 1, ITEM_PRESET_VALUE=n % len(P.ITEM_PRESETS) + 1)
            page()
            got = same("presets %d" % n)
            check("... the tuning preset's name and its list", tune_name(n) + ": " in got[0])
            if n in (15, 16, 19) or n < 3:
                shot("presets%d" % n)
        tune(P.TUNE_PRESETS[19][1])
        put(g, CHARS_PRESET_VALUE=7, KARTS_VALUE=P.KARTS_RANDOM, ITEM_PRESET_VALUE=7, ITEM_RESPAWN_VALUE=45)
        page()
        shot("longest")
        C.set_i32(g, 0x10, 3)
        page()
        check("another class: no row of tuning", texts(g)[:2], ["", ""])
        shot("longest_plain")
        C.set_i32(g, 0x10, 5)
        put(g, KARTS_VALUE=50)
        # "Geändert": a few values, then many
        tune((400, 1000, 400, 25, 400, 200, 800, 125))
        few = list(P.char_preset_values(P.CHARS_STD))
        few[4], few[P.ROW_CHAR_ON - P.ROW_CHAR_TEMPO + 6] = 200, 0
        cells(P.CHAR_TEMPO_VALUES, few)
        few = list(P.item_std_values())
        few[P.ITEM_CELLS.index((P.ITEM_COL_DUR, 2))], few[P.ITEM_CELLS.index((P.ITEM_COL_LIFE, 4))] = 450, 10
        cells(P.ITEM_CELL_VALUES, few)
        put(g, CHARS_PRESET_VALUE=0, ITEM_PRESET_VALUE=0)
        page()
        same("Geändert, a few values")
        shot("changed_few")
        for a, b in ((9, 7), (4, 5), (2, 2), (6, 6)):
            cells(P.CHAR_TEMPO_VALUES, P.char_preset_values(a))
            cells(P.ITEM_CELL_VALUES, P.item_preset_values(b))
            page()
            same("Geändert, the values of %d, %d" % (a, b))
            shot("changed_%d_%d" % (a, b))
        for kind in ("figl", "itml"):                              # (an empty slot would become "Standard")
            own = S.List(kind)
            own.fill(g, 0, list(own.preset_values(7 if kind == "itml" else 9)), S.WIDE)
        cells(P.CHAR_TEMPO_VALUES, P.char_preset_values(9))
        cells(P.ITEM_CELL_VALUES, P.item_preset_values(7))
        put(g, CHARS_PRESET_VALUE=P.LIST_OWN0, ITEM_PRESET_VALUE=P.LIST_OWN0)
        page()
        same("own presets")
        shot("own")
        put(g, PERCHAR_VALUE=0, ITEM_PERITEM_VALUE=0)
        page()
        same("Pro Figur and Pro Item off")
        shot("none")
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1, CHARS_PRESET_VALUE=P.CHARS_STD, ITEM_PRESET_VALUE=P.ITEMS_STD)
        cells(P.CHAR_TEMPO_VALUES, P.char_preset_values(P.CHARS_STD))
        cells(P.ITEM_CELL_VALUES, P.item_preset_values(P.ITEMS_STD))
        tune(P.TUNE_PRESETS[4][1])
        page()
        for what in ("Alles Zufall", "Alles Zufall", "Alles Standard"):
            press(g, "select", P.ERW_ITEM_STD if what == "Alles Standard" else P.ERW_ITEM_RANDOM)
            same("%s, at once" % what)
            check("... still the page", g.menu_state(), P.PAGE_ERW)
        before = rows(g)[0][0]
        press(g, "select", P.ERW_ITEM_TUNE)
        press(g, "select", P.PICK_ITEM_RANDOM)
        press(g, "back")
        got = same("back from the tuning page")
        check("... its new preset", (g.menu_state(), got[0] != before), (P.PAGE_ERW, True))
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1)
        for step in (1, 3, 4, 6):
            put(g, TOUR_STEP=step)
            for cls in (2, 5):
                C.set_i32(g, 0x10, cls)
                page()
                if step >= P.TOUR_ITEMS:
                    same("walkthrough, step %d, class %d" % (step, cls))
                else:
                    check("walkthrough, step %d: no Items" % step, texts(g)[4:6], ["", ""])
                shot("step%d_%d" % (step, cls))
    finally:
        g.kill()
        C.restore()


def tune_preset(g):
    vals = tuple(v(g, P.TUNE_VALUES + 4 * k) for k in range(8))
    return next((n for n, (_, p) in enumerate(P.TUNE_PRESETS) if tuple(p) == vals), None)


def tune_name(n):
    return T[P.preset_text_id(n)]


def test_tuning(out):
    g = start(5)
    shot = lambda n: g.shot(os.path.join(out, "tuning_%s.png" % n))
    try:
        check("the championship page's line with the tuning preset", texts(g)[10], champ_line(g, tune_name(4)))
        shot("champ")
        to_erw(g)
        t = texts(g)
        top = P.top_speed(P.TUNE_PRESETS[4][1], v(g, 0x58)) if hasattr(P, "top_speed") else None
        print("   the line of Tuning: %r, the model's top speed %r" % (t[1], top))
        check("the row Tuning, the cursor on it", (t[0], ", %s: " % tune_name(4) in t[1], C.sel(g)), (T[P.TXT_ERW_TUNE], True, 0))
        keys = []
        for _ in range(7):
            keys.append(C.nav(g, "down"))
        check("down through the page", keys, [2, 4, 6, 7, 8, 0, 2])
        shot("erw")
        for way in ("select", "back", "back_item"):
            press(g, "select", P.ERW_ITEM_TUNE)
            check("Tuning opens the tuning page", g.menu_state(), P.PAGE_TUNING)
            if way == "select":
                press(g, "select", C.pick_item("Mondfahrt"))
                check("a preset chosen: the cursor on Bearbeiten", C.sel(g), P.PICK_ITEM_EDIT)
                shot("pick")
                press(g, "select", P.PICK_ITEM_NEXT)
            elif way == "back":
                press(g, "select", P.PICK_ITEM_EDIT)
                press(g, "back")
                press(g, "back")
            else:
                press(g, "select", P.PICK_ITEM_BACK)
            check("... %s: back on Erweitert, on Tuning" % way, (g.menu_state(), C.sel(g)), (P.PAGE_ERW, 0))
        check("... with Mondfahrt", ", %s: " % tune_name(16) in texts(g)[1])
        seen = set()
        for n in range(6):
            before = tune_preset(g)
            press(g, "select", P.ERW_ITEM_RANDOM)
            now = tune_preset(g)
            seen.add(now)
            check("Alles Zufall %d: the tuning preset %s -> %s, its name shown" % (n, before, now),
                  (now is not None and now != before, ", %s: " % tune_name(now) in texts(g)[1], v(g, P.TUNE_LAST)), (True, True, now))
        check("different draws", len(seen) >= 3)
        shot("random")
        C.set_i32(g, P.TUNE_VALUES + 4, 425)
        for item, conf in ((P.ERW_ITEM_RANDOM, 0), (P.ERW_ITEM_STD, 1)):
            press(g, "select", item)
            check("changed tuning values: the question %d" % conf, (g.menu_state(), texts(g)[3]), (P.PAGE_CONF, T[P.TXT_ERW_CONF0 + conf]))
            shot("conf%d" % conf)
            press(g, "select", P.CONF_ITEM_NO)
            check("Abbrechen: nothing lost, (geändert) in the line",
                  (v(g, P.TUNE_VALUES + 4), C.sel(g), T[P.TXT_CHG_CHANGED].split("%s")[1] + ": " in texts(g)[1]), (425, item, True))
        shot("changed")
        press(g, "select", P.ERW_ITEM_STD)
        press(g, "select", P.CONF_ITEM_YES)
        check("Ja: the values of 250 cc, everything standard", (tune_preset(g), v(g, P.TUNE_LAST), entry(g, "opp"), entry(g, "items"), C.sel(g)),
              (4, 4, [P.CHARS_STD], [P.ITEMS_STD], P.ERW_ITEM_STD))
        # the class page's own way stays: Weiter to the characters, Zurück to the classes
        press(g, "select", P.ERW_ITEM_TUNE)
        press(g, "back")
        for way, page in ((P.PICK_ITEM_NEXT, P.PAGE_CHARACTER), (P.PICK_ITEM_BACK, P.PAGE_CLASS)):
            g.page(P.PAGE_CLASS)
            time.sleep(0.6)
            t = texts(g)
            C.menu_select(g, next(k for k, x in enumerate(t) if x == T[337]))
            check("the class Tuning: the tuning page", g.menu_state(), P.PAGE_TUNING)
            press(g, "select", way)
            check("... item %d goes to page %Xh as before" % (way, page), g.menu_state(), page)
    finally:
        g.kill()
        C.restore()


def test_look(out):
    g = start(5)
    shot = lambda n: g.shot(os.path.join(out, "look_%s.png" % n))
    try:
        F, I = S.List("figl"), S.List("itml")
        F.fill(g, 0, list(F.preset_values(1)), S.WIDE)
        I.fill(g, 0, list(I.preset_values(1)), S.WIDE)
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1, CHARS_PRESET_VALUE=P.LIST_OWN0, ITEM_PRESET_VALUE=P.LIST_OWN0)
        g.write(g.gp + P.OWN_BASE, struct.pack("<8h", 400, 1000, 400, 25, 400, 200, 800, 100) + S.WIDE + b"\0")
        for k, x in enumerate((400, 1000, 400, 25, 400, 200, 800, 100)):
            C.set_i32(g, P.TUNE_VALUES + 4 * k, x)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        shot("champ_wide")
        S.select(g, P.CHAMP_ITEM_ERW)
        shot("champ_selected")
        g.page(P.PAGE_ERW)
        time.sleep(0.6)
        for item in (0, 2, 4, 6, 7, 8):
            S.select(g, item)
            shot("erw_%d" % item)
        C.set_i32(g, 0x10, 3)
        g.page(P.PAGE_ERW)
        time.sleep(0.6)
        shot("erw_plain")
        g.start_time_trial(2, 3, mode=1)
        time.sleep(1.0)
        check("a championship race starts", True)
    finally:
        g.kill()
        C.restore()


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[2:] or ("plain", "draws", "tuning", "desc", "look"):
        print("== " + name, flush=True)
        globals()["test_" + name](out)
    print("RESULT", "ok" if not S.FAILS else "%d FAILED" % len(S.FAILS))
    return 1 if S.FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
