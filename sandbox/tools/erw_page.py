"""The four tabs behind "Erweitert" (PAGE_ERW "Tuning", PAGE_OPP, PAGE_ITEMS, PAGE_RESET "Strecke"; 1.14) in a test build without keys, focus or
mouse: the button on the championship page and its lines, what each tab says about its settings, the keys, the rows of the presets
(left, right, Enter), the ways in and out, "Zufall" and "Standardwerte" with and without the question.
Belongs in sandbox/tools/.

usage: erw_page.py <out dir> [plain] [draws] [tuning] [steps] [desc] [desc2] [fuzz] [look]      (default: all)
  plain   a class other than the tuning class: no tab "Tuning"
  draws   "Zufall" 40 times on three tabs: the rows that no preset holds, the counts, pictures
  tuning  the tuning class, with the question
  steps   the row of a preset on each tab: left, right, Enter, the way back
  desc    the tabs' text as the model says it: every preset, "Geändert", own ones, off, the walkthrough; pictures
  fuzz    random settings and variants (SEED): the lists of changed values as the model has them
  look    pictures only: long names, every item selected
MHK2_GAME=game_en for the English pages."""
import os
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break

import classtest as C   # noqa: E402
import own_slots as S   # noqa: E402
from mhk2patch import model   # noqa: E402

P = C.P
check, texts, raw = S.check, S.texts, S.raw
T = S.lines()
DRAWS = {off: values for off, _, values in P.ERW_DRAWS}      # "Zufall" draws these rows too


# what "Standardwerte" sets on a tab
STOCK = {P.TAB_OPP: {P.OPP_VALUE: P.OPP_STANDARD, P.NEW_VALUE: 0, P.KARTS_VALUE: 7, P.STARTPOS_VALUE: 0, P.PERCHAR_VALUE: 0, P.ROUTES_VALUE: 0, P.SIZE_ALL_VALUE: 100},
         P.TAB_ITEMS: {P.ITEM_RESPAWN_VALUE: P.RESPAWN_STD, P.ITEM_SPECIAL_VALUE: 0, P.ITEM_PERITEM_VALUE: 0, **{P.ITEMS_ALL_VALUES + 4 * k: 100 for k in range(3)}},
         P.TAB_RESET: {P.RESET_VALUES + 4 * k: x for k, x in enumerate(P.RESET_DEFAULTS)}}
STOCK[P.TAB_RESET][P.LAPS_VALUE] = P.LAPS_STD
STOCK[P.TAB_RESET][P.TRACK_GRAV_VALUE] = P.TRACK_GRAV_STD


def others(g, k):
    """The values of the tabs besides k."""
    area = {P.TAB_TUNE: (P.TUNE_VALUES, 8), P.TAB_OPP: (P.CHAR_TEMPO_VALUES, P.CHARS_PRESET_ROWS), P.TAB_ITEMS: (P.ITEM_CELL_VALUES, len(P.ITEM_CELLS))}
    more = {P.TAB_OPP: (P.CHARS_PRESET_VALUE,), P.TAB_ITEMS: (P.ITEM_PRESET_VALUE,)}
    return [([v(g, o) for o in (*STOCK.get(n, ()), *more.get(n, ()))], g.read(g.gp + area[n][0], 4 * area[n][1]) if n in area else b"") for n in range(4) if n != k]


def drawn(g, tabs=None):
    """Every row of ERW_DRAWS holds one of its values."""
    return all(v(g, off) in values for off, values in DRAWS.items() if tabs is None or off in P.ERW_DRAW_ROWS[tabs])


def v(g, off):
    return C.gp_i32(g, off)


def put(g, **kw):
    for name, value in kw.items():
        C.set_i32(g, getattr(P, name), value)


def press(g, what, item=None):
    S.press(g, what, item)


def named(g, last, n, std, name0, *args):
    """model.erw_parts; "Geändert" is "Riesen (geändert)" when the values come from a preset other than "Standard"."""
    parts, base = model.erw_parts(*args), v(g, last)
    return parts[:-1] + [T[P.TXT_CHG_CHANGED] % T[name0 + base]] if parts and parts[-1] == 0 and 0 < base <= n and base != std else parts


def entry(g, who, step=P.TOUR_STEPS):
    """What the line shows for "Gegner" ("opp") or "Items" at this step of the walkthrough (model.erw_parts)."""
    def val(off, std, text, show=None):
        x = v(g, off)
        return None if x == std else T[text] % (show(x) if show else x) if "%" in T[text].replace("%%", "") else T[text]
    if who == "opp":
        more = (val(P.KARTS_VALUE, P.KARTS_STOCK, P.TXT_ERW_V_KARTS,
                    lambda n: T[P.TXT_KARTS_RANDOM] if n == P.KARTS_RANDOM else str(n - 1)),
                val(P.STARTPOS_VALUE, 0, P.TXT_ERW_V_START), val(P.ROUTES_VALUE, 0, P.TXT_ERW_V_ROUTES)) if step >= P.TOUR_KARTS else ()
        return named(g, P.FIGL_LAST, len(P.CHAR_PRESETS), P.CHARS_STD, P.TXT_FIGL_NAME0, v(g, P.PERCHAR_VALUE) == 1 and step >= P.TOUR_CHARS, v(g, P.CHARS_PRESET_VALUE), P.CHARS_STD,
                               (val(P.OPP_VALUE, P.OPP_STANDARD, P.TXT_ERW_V_TEMPO), val(P.NEW_VALUE, 0, P.TXT_ERW_V_NEW),
                                val(P.SIZE_ALL_VALUE, 100, P.TXT_ERW_V_SIZE, P.size_pct) if step >= P.TOUR_CHARS else None), more)
    if step < P.TOUR_ITEMS:
        return []
    return named(g, P.ITML_LAST, len(P.ITEM_PRESETS), P.ITEMS_STD, P.TXT_ITML_NAME0, v(g, P.ITEM_PERITEM_VALUE) == 1 and step >= P.TOUR_PERITEM, v(g, P.ITEM_PRESET_VALUE), P.ITEMS_STD,
                           (val(P.ITEM_SPECIAL_VALUE, 0, P.TXT_ERW_V_SPECIAL),
                            *(val(P.ITEMS_ALL_VALUES + 4 * k, 100, text) if step >= P.TOUR_EVERYTHING else None for k, text in enumerate(P.TXT_ITEMS_ALL_V))),
                           (val(P.ITEM_RESPAWN_VALUE, P.RESPAWN_STD, P.TXT_ERW_V_BOX, secs),))


def changed_resets(g, step=P.TOUR_STEPS):
    """The texts of the laps and the resets that are not the game's (once the walkthrough has them open)."""
    laps = v(g, P.LAPS_VALUE)
    grav = v(g, P.TRACK_GRAV_VALUE)
    tracks = sum(v(g, P.TRACK_VAR_VALUES + 4 * k) != 0 for k in range(8))
    return [T[P.TXT_ERW_V_LAPS] % laps] * (laps != P.LAPS_STD and step >= P.TOUR_CHARS) + [T[P.TXT_ERW_V_GRAV] % grav] * (grav != 0 and step >= P.TOUR_CHARS) + (
        [T[P.TXT_ERW_V_TRACKS] % tracks] * (tracks != 0 and step >= P.TOUR_CHARS)) + [T[P.TXT_ERW_V_RESET0 + k] % model.reset_text(T, v(g, P.RESET_VALUES + 4 * k))
            for k, std in enumerate(P.RESET_DEFAULTS) if v(g, P.RESET_VALUES + 4 * k) != std and step >= P.TOUR_CHARS]


def secs(x):
    return T[P.TXT_ITEMS_SECS] % (x // 10) if x % 10 == 0 else T[P.TXT_ITEMS_SECS + 1] % (x // 10, x % 10)


def custom(g, step=P.TOUR_STEPS):
    """Does the championship race with own settings (model.opp_custom, ch_custom), of what is open at this step."""
    many = lambda off, n: struct.unpack("<%di" % n, g.read(g.gp + off, 4 * n))
    val = lambda off, need, std: v(g, off) if step >= need else std
    peritem = val(P.ITEM_PERITEM_VALUE, P.TOUR_PERITEM, 0)
    block = g.read(g.gp + P.var_block(0), P.VAR_BLOCK) if v(g, P.TOUR_DONE) >> P.TOUR_VARS & 1 else None
    return (model.opp_custom(val(P.KARTS_VALUE, P.TOUR_KARTS, P.KARTS_STOCK), val(P.OPP_VALUE, P.TOUR_OPP, P.OPP_STANDARD),
                             val(P.PERCHAR_VALUE, P.TOUR_CHARS, 0), many(P.CHAR_TEMPO_VALUES, P.CHARS), many(P.CHAR_ON_VALUES, P.CHARS),
                             many(P.CHAR_SIZE_VALUES, P.CHARS + 1), val(P.ITEM_RESPAWN_VALUE, P.TOUR_ITEMS, P.RESPAWN_STD),
                             val(P.ITEM_SPECIAL_VALUE, P.TOUR_ITEMS, 0), peritem, many(P.ITEM_CELL_VALUES, len(P.ITEM_CELLS)),
                             many(P.RESET_VALUES, 3) if step >= P.TOUR_CHARS else P.RESET_DEFAULTS, block, val(P.LAPS_VALUE, P.TOUR_CHARS, P.LAPS_STD),
                             P.size_pct(val(P.SIZE_ALL_VALUE, P.TOUR_CHARS, 100)),
                             model.items_all(many(P.ITEMS_ALL_VALUES, 3), peritem, step >= P.TOUR_EVERYTHING),
                             val(P.TRACK_GRAV_VALUE, P.TOUR_CHARS, 0)))


def champ_line(g, tune=None, step=P.TOUR_STEPS):
    """The lines under the button as the model says them."""
    return S.clean(model.erw_line(T, entry(g, "opp", step), entry(g, "items", step), tune, changed_resets(g, step), custom(g, step)))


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
    k = P.TAB_OPP
    check("the button: Erweitert, the tab Gegner", where(g), (k, P.TAB_ITEM0[PAGES[k]] + k))
    check("... the title", texts(g)[P.TAB_ITEM0[PAGES[k]] - 1], T[P.TXT_ERW_TITLE])


PAGES = tuple(P.TAB_ITEM0)
tab = C.tab_item


def where(g):
    """The tab shown (None: another page) and the item selected."""
    page = g.menu_state()
    return PAGES.index(page) if page in PAGES else None, C.sel(g)


def tab_line(g, k):
    """What tab k says about its settings; "" when it is not open."""
    if k == P.TAB_TUNE and v(g, 0x10) != 5:
        return ""
    g.page(PAGES[k])
    time.sleep(0.15)
    text = texts(g)[P.TUNE_LIMIT_ITEM[("erw", "opp", "items")[k]] + 1]
    for n in (P.TXT_ERW_ROW_HINT, P.TXT_ERW_ROW_GAP):          # "Enter: Bearbeiten" above it, or its empty line
        top = S.clean(T[n].split("%s")[0])
        if text.startswith(top):
            return text[len(top):].strip()
    return text


def stock(g):
    put(g, OPP_VALUE=P.OPP_STANDARD, NEW_VALUE=0, KARTS_VALUE=7, STARTPOS_VALUE=0, ROUTES_VALUE=0, SIZE_ALL_VALUE=100, PERCHAR_VALUE=0, ITEM_RESPAWN_VALUE=30,
        ITEM_SPECIAL_VALUE=0, ITEM_PERITEM_VALUE=0)
    g.write(g.gp + P.RESET_VALUES, struct.pack("<4i", *P.RESET_DEFAULTS, P.LAPS_STD))
    put(g, TRACK_GRAV_VALUE=0)
    g.write(g.gp + P.ITEMS_ALL_VALUES, struct.pack("<3i", 100, 100, 100))


def test_plain(out):
    g = start(2)
    shot = lambda n: g.shot(os.path.join(out, "plain_%s.png" % n))
    try:
        t = texts(g)
        check("the championship page: %d items, the button, its line" % P.CHAMP_ITEMS_ALL,
              (len(t), t[P.CHAMP_ITEM_ERW], t[P.CHAMP_ITEM_ERW + 1]), (P.CHAMP_ITEMS_ALL, T[P.TXT_ERW_BUTTON], champ_line(g)))
        check("... nothing is changed: no line", (entry(g, "opp"), entry(g, "items")), ([], []))
        shot("champ")
        # the keys: (the tracks are labels or rows) ... the button between them and the start button
        check("up from the start button, down again", (C.nav(g, "up", P.CHAMP_ITEM_START), C.nav(g, "down")), (P.CHAMP_ITEM_ERW, P.CHAMP_ITEM_START))
        check("down to Zurück and round to the championship", (C.nav(g, "down"), C.nav(g, "down"), C.nav(g, "up")), (P.CHAMP_ITEM_BACK, 0, P.CHAMP_ITEM_BACK))
        over = C.nav(g, "up", P.CHAMP_ITEM_ERW)
        check("up from the button and down again", (over in (0, 4), C.nav(g, "down")), (True, P.CHAMP_ITEM_ERW))
        to_erw(g)
        shot("gegner")
        first = tab(g, 0)
        check("no tab Tuning, the others there", [x for x, _ in raw(g)[first:first + 6]], [0, 1, 1, 1, 1, 1])
        check("down through the page", [C.nav(g, "down") for _ in range(len(P.OPP_ITEM_ROWS) + 3)],
              [*range(len(P.OPP_ITEM_ROWS)), tab(g, P.TAB_RANDOM), P.OPP_ITEM_CHARS + 1, tab(g, P.TAB_OPP)])
        check("up from the tab: Zurück, then Zufall", (C.nav(g, "up"), C.nav(g, "up")), (P.OPP_ITEM_CHARS + 1, tab(g, P.TAB_RANDOM)))
        press(g, "right")
        check("right on Zufall: Standardwerte", where(g), (P.TAB_OPP, tab(g, P.TAB_STD)))
        press(g, "left")
        check("left: back", where(g), (P.TAB_OPP, tab(g, P.TAB_RANDOM)))
        for k, key, to in ((P.TAB_OPP, "right", P.TAB_ITEMS), (P.TAB_ITEMS, "right", P.TAB_RESET), (P.TAB_RESET, "right", P.TAB_OPP), (P.TAB_OPP, "left", P.TAB_RESET),
                           (P.TAB_RESET, "left", P.TAB_ITEMS), (P.TAB_ITEMS, "left", P.TAB_OPP)):
            S.select(g, tab(g, k))
            press(g, key)
            check("%s on tab %d" % (key, k), where(g), (to, tab(g, to)))
        press(g, "select", tab(g, P.TAB_RESET))
        check("Enter on the tab Strecke: its page and text", (where(g), texts(g)[P.TUNE_LIMIT_ITEM["reset"] + 1]),
              ((P.TAB_RESET, tab(g, P.TAB_RESET)), S.clean(T[P.TXT_RESET_TAB])))
        check("down through it", [C.nav(g, "down") for _ in range(9)], [0, 1, 2, 3, 4, 5, tab(g, P.TAB_RANDOM), 6, tab(g, P.TAB_RESET)])
        shot("reset")
        press(g, "select", tab(g, P.TAB_STD))
        check("Standardwerte there: the cursor stays", where(g), (P.TAB_RESET, tab(g, P.TAB_STD)))
        press(g, "select", tab(g, P.TAB_ITEMS))
        check("Enter on the tab Items: its page", where(g), (P.TAB_ITEMS, tab(g, P.TAB_ITEMS)))
        shot("items")
        press(g, "select", tab(g, P.TAB_ITEMS))
        check("Enter on the tab shown: into the page", where(g), (P.TAB_ITEMS, 0))
        press(g, "back")
        check("back from a row: the championship page", (g.menu_state(), C.sel(g)), (C.PAGE_CHAMP, P.CHAMP_ITEM_START))
        to_erw(g)
        put(g, KARTS_VALUE=13, STARTPOS_VALUE=1, ITEM_RESPAWN_VALUE=20)
        to_champ(g)
        check("Karts, Startplatz and Neue Box changed: the three values", (texts(g)[10], len(entry(g, "opp")), len(entry(g, "items"))), (S.clean(champ_line(g)), 2, 1))
        shot("champ_changed")
        # the switches off: they stay off, the hidden presets stay, the rows shown are drawn
        put(g, PERCHAR_VALUE=0, ITEM_PERITEM_VALUE=0)
        to_erw(g)
        for k, preset, switch in ((P.TAB_OPP, P.CHARS_PRESET_VALUE, P.PERCHAR_VALUE), (P.TAB_ITEMS, P.ITEM_PRESET_VALUE, P.ITEM_PERITEM_VALUE)):
            press(g, "select", tab(g, k))
            before = v(g, preset)
            for _ in range(4):
                press(g, "select", tab(g, P.TAB_RANDOM))
            check("Zufall with the switch off, tab %d: it stays off, its preset stays" % k, (v(g, switch), v(g, preset), drawn(g, k), where(g)),
                  (0, before, True, (k, tab(g, P.TAB_RANDOM))))
        press(g, "back")
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1)
        to_erw(g)
        seen, stay = set(), None
        lists = {P.TAB_OPP: (P.CHARS_PRESET_VALUE, P.PERCHAR_VALUE, P.CHAR_TEMPO_VALUES, P.char_preset_values, P.TXT_FIGL_NAME0),
                 P.TAB_ITEMS: (P.ITEM_PRESET_VALUE, P.ITEM_PERITEM_VALUE, P.ITEM_CELL_VALUES, P.item_preset_values, P.TXT_ITML_NAME0)}
        for n in range(8):
            k = (P.TAB_OPP, P.TAB_ITEMS)[n % 2]
            preset, switch, first, values, name0 = lists[k]
            press(g, "select", tab(g, k))
            before, rest = v(g, preset), others(g, k)
            press(g, "select", tab(g, P.TAB_RANDOM))
            now = v(g, preset)
            seen.add((k, now))
            check("Zufall %d on tab %d: %s -> %s, another one, built in, its values, the switch on, the cursor stays" % (n, k, before, now),
                  (now != before, [v(g, first + 4 * i) for i in range(len(values(now)))], v(g, switch), where(g)),
                  (True, list(values(now)), 1, (k, tab(g, P.TAB_RANDOM))))
            check("... the row names it", texts(g)[ROWS[k][0]], T[name0 + now])
            check("... the rows of no preset drawn", drawn(g, k))
            check("... the other tabs stay", others(g, k), rest)
        check("different draws", len(seen) >= 6)
        shot("random")
        to_champ(g)
        check("the championship page's line", texts(g)[10], champ_line(g))
        shot("champ_random")
        to_erw(g)
        # "Standardwerte": only the open tab
        for k in (P.TAB_ITEMS, P.TAB_RESET, P.TAB_OPP):
            put(g, KARTS_VALUE=13, STARTPOS_VALUE=1, ITEM_RESPAWN_VALUE=20, ITEM_SPECIAL_VALUE=10, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1, OPP_VALUE=120, NEW_VALUE=3)
            g.write(g.gp + P.RESET_VALUES, struct.pack("<4i", 20, 10, 30, 5))
            press(g, "select", tab(g, k))
            rest = others(g, k)
            press(g, "select", tab(g, P.TAB_STD))
            check("Standardwerte on tab %d: its rows, the cursor stays" % k, ([v(g, o) for o in STOCK[k]], where(g)), (list(STOCK[k].values()), (k, tab(g, P.TAB_STD))))
            check("... the other tabs stay", others(g, k), rest)
        press(g, "select", tab(g, P.TAB_OPP))
        # values that no preset has: the question, only on their tab
        put(g, CHARS_PRESET_VALUE=0, PERCHAR_VALUE=1)
        C.set_i32(g, P.CHAR_TEMPO_VALUES, 110)
        for k in (P.TAB_ITEMS, P.TAB_RESET):
            press(g, "select", tab(g, k))
            press(g, "select", tab(g, P.TAB_RANDOM))
            check("Fahrer changed, Zufall on tab %d: no question" % k, (where(g), v(g, P.CHAR_TEMPO_VALUES)), ((k, tab(g, P.TAB_RANDOM)), 110))
        press(g, "select", tab(g, P.TAB_OPP))
        press(g, "select", tab(g, P.TAB_RANDOM))
        check("... on Gegner: the question", (g.menu_state(), texts(g)[3], C.sel(g)), (P.PAGE_CONF, T[P.TXT_ERW_CONF0], P.CONF_ITEM_NO))
        shot("conf_random")
        press(g, "back")
        check("Abbrechen: nothing changed, the cursor on the button", (v(g, P.CHAR_TEMPO_VALUES), where(g)), (110, (P.TAB_OPP, tab(g, P.TAB_RANDOM))))
        press(g, "select", tab(g, P.TAB_RANDOM))
        press(g, "select", P.CONF_ITEM_YES)
        check("Ja: drawn", (v(g, P.CHARS_PRESET_VALUE) > 0, where(g)), (True, (P.TAB_OPP, tab(g, P.TAB_RANDOM))))
        put(g, CHARS_PRESET_VALUE=0)
        C.set_i32(g, P.CHAR_TEMPO_VALUES, 110)
        press(g, "select", tab(g, P.TAB_STD))
        check("Standardwerte: no question (the values of Fahrer stay)", (where(g), v(g, P.CHAR_TEMPO_VALUES)), ((P.TAB_OPP, tab(g, P.TAB_STD)), 110))
        press(g, "select", tab(g, P.TAB_RANDOM))
        check("Zufall while Pro Fahrer is off: no question either, they stay", (where(g), v(g, P.CHAR_TEMPO_VALUES)), ((P.TAB_OPP, tab(g, P.TAB_RANDOM)), 110))
        check("outside the tuning class the tuning values stay", [v(g, P.TUNE_VALUES + 4 * k) for k in range(8)], list(C.TUNE_DEFAULT))
    finally:
        g.kill()
        C.restore()


HIDDEN = (P.OPP_VALUE, P.NEW_VALUE, P.ITEM_SPECIAL_VALUE)      # the rows that "Pro Fahrer" / "Pro Item" hides


def test_draws(out, n=40):
    """Many draws of "Zufall": every row of ERW_DRAWS from its values, each value comes up; the counts; pictures of
    "Erweitert", "Gegner" and "Items" after a draw (and of "Gegner" and "Items" with the switches off: the hidden rows)."""
    g = start(2)
    shot = lambda name: g.shot(os.path.join(out, "draws_%s.png" % name))
    try:
        to_erw(g)
        counts = {off: {} for off in DRAWS}
        for k in range(n):
            on = k % 2
            put(g, PERCHAR_VALUE=on, ITEM_PERITEM_VALUE=on)
            hidden = [v(g, off) for off in HIDDEN]
            for t in (P.TAB_RESET, P.TAB_ITEMS, P.TAB_OPP):
                press(g, "select", tab(g, t))
                press(g, "select", tab(g, P.TAB_RANDOM))
                check("draw %d: on tab %d, the cursor stays" % (k, t), where(g), (t, tab(g, P.TAB_RANDOM)))
            check("... the switches stay", (v(g, P.PERCHAR_VALUE), v(g, P.ITEM_PERITEM_VALUE)), (on, on))
            check("... the hidden rows stay", not on or [v(g, off) for off in HIDDEN] == hidden)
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
        names = {P.KARTS_VALUE: "Karts", P.STARTPOS_VALUE: "Startplatz", P.OPP_VALUE: "Tempo", P.NEW_VALUE: "Verbessert", P.ROUTES_VALUE: "Abkürzungen", P.SIZE_ALL_VALUE: "Größe",
                 P.ITEM_RESPAWN_VALUE: "Neue Box", P.ITEM_SPECIAL_VALUE: "Spezial",
                 **{P.ITEMS_ALL_VALUES + 4 * k: n for k, n in enumerate(("I-Größe", "I-Treffer", "I-Dauer"))},
                 **{P.RESET_VALUES + 4 * k: n for k, n in enumerate(("Wasser", "Rand", "Taste", "Runden"))}, P.TRACK_GRAV_VALUE: "Schwerkraft"}
        for off, values in DRAWS.items():
            print("  %-10s %s" % (names[off], ", ".join("%d: %d" % (x, counts[off].get(x, 0)) for x in values)))
            check("%s: no value outside, most values came up" % names[off],
                  (set(counts[off]) <= set(values), len(counts[off]) >= min(len(values), 4)), (True, True))
        for on in (1, 0):
            put(g, PERCHAR_VALUE=on, ITEM_PERITEM_VALUE=on)
            for k, name in ((P.TAB_OPP, "gegner"), (P.TAB_ITEMS, "items")):
                g.page(PAGES[k])
                time.sleep(0.5)
                shot(name + ("" if on else "_off"))
        print("  values: %s" % {off: v(g, off) for off in DRAWS})
    finally:
        g.kill()
        C.restore()


def rows(g):
    """What the three tabs say about their settings, and as the model says them (model.erw_row)."""
    step = v(g, P.TOUR_STEP)
    got = [tab_line(g, k) if k < P.TAB_ITEMS or step >= P.TOUR_ITEMS else "" for k in range(3)]
    want = [""]
    if v(g, 0x10) == 5:
        tune, last = [v(g, P.TUNE_VALUES + 4 * k) for k in range(8)], v(g, P.TUNE_LAST)
        base = None
        if tune_match(tune) is None and last < len(P.TUNE_PRESETS):
            base = P.TUNE_PRESETS[last][1]
        want = [model.erw_row(T, changes=model.changes_tune(T, tune, base))]
    for k, (on, preset, n, std, last, desc0, first, count, need, off) in enumerate((
            (P.PERCHAR_VALUE, P.CHARS_PRESET_VALUE, len(P.CHAR_PRESETS), P.CHARS_STD, P.FIGL_LAST, P.TXT_ERW_D_FIGL0,
             P.CHAR_TEMPO_VALUES, P.CHARS_PRESET_ROWS, P.TOUR_CHARS, P.TXT_OPP_TAB),
            (P.ITEM_PERITEM_VALUE, P.ITEM_PRESET_VALUE, len(P.ITEM_PRESETS), P.ITEMS_STD, P.ITML_LAST, P.TXT_ERW_D_ITML0,
             P.ITEM_CELL_VALUES, len(P.ITEM_CELLS), P.TOUR_PERITEM, P.TXT_ITEMS_TAB)), 1):
        e = v(g, preset)
        if v(g, on) != 1 or step < need:
            want.append("" if k == 2 and step < P.TOUR_ITEMS else model.erw_wrap(T[off]))
            continue
        base = v(g, last) if e == 0 and 0 < v(g, last) <= n else std       # "Geändert": against what it started from
        cells = [v(g, first + 4 * i) for i in range(count)]
        if k == 1:
            changes = model.changes_chars(T, cells, P.char_preset_values(base))
        else:
            changes = model.changes_items(T, cells, g.read(g.gp + P.var_block(0), P.VAR_BLOCK), P.item_preset_values(base), P.item_preset_block(base))
        lines = model.erw_item_lines(T, changes) if k == 2 else model.erw_row(T, changes=changes)
        want.append(lines if not 0 < e <= n and changes else
                    model.erw_row(T, T[desc0 + (e if 0 < e <= n else std) - 1] % ()))
    return got, [S.clean(w) for w in want]


def tune_match(tune):
    return next((n for n, (_, p) in enumerate(P.TUNE_PRESETS) if tuple(p) == tuple(tune)), None)


def test_fuzz(out, rounds=20):
    """Random settings, variants too: the lists of changed values as the model has them."""
    import random
    rnd = random.Random(int(os.environ.get("SEED", "1")))
    g = start(5)
    few = lambda n: rnd.sample(range(n), n if not r else rnd.choice((0, 1, 1, 2, 3, 6, n)))      # (the first round: everything, a list that does not fit)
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
            block = P.item_preset_block(itml)
            for i in few(8) if rnd.random() < 0.5 else ():
                n, left, var = rnd.randrange(1, P.VAR_MAX + 1), 100, []
                for w in range(n):
                    chance = left if w == n - 1 else rnd.randrange(0, left + 1, 5)
                    left -= chance
                    var.append((chance, P.VAR_NEW_LOOKS[w], tuple(rnd.choice((items[k], 0, x[3], x[1], x[2] * rnd.randrange(x[1] // x[2] + 1)))
                                                                  for k in P.var_cells(i) for x in (P.item_cell_table(P.ITEM_CELLS[k]),))))
                items, block = model.var_save(items, block, i, var)
            g.page(0)
            put(g, TUNE_LAST=last)
            for first, values in ((P.TUNE_VALUES, tune), (P.CHAR_TEMPO_VALUES, chars), (P.ITEM_CELL_VALUES, items)):
                g.write(g.gp + first, struct.pack("<%di" % len(values), *values))
            g.write(g.gp + P.var_block(0), block)
            same = tuple(chars) == P.char_preset_values(figl), tuple(items) == P.item_preset_values(itml) and block == P.item_preset_block(itml)
            put(g, FIGL_LAST=figl, ITML_LAST=itml, CHARS_PRESET_VALUE=figl if same[0] else 0, ITEM_PRESET_VALUE=itml if same[1] else 0)
            got, want = rows(g)
            cut += sum(T[P.TXT_CHG_MORE].split("%d")[1] in x for x in got)
            check("round %d: %r" % (r, got), got, want)
            if r < 8:
                g.page(PAGES[r % 3])
                time.sleep(0.3)
                g.shot(os.path.join(out, "fuzz%d.png" % r))
        check("... lists that did not fit: %d" % cut, cut >= 1)
    finally:
        g.kill()
        C.restore()


def test_desc2(out):
    test_desc(out, True)


def test_desc(out, second=False):
    """The presets; second: "Geändert", own ones, off, the buttons, the walkthrough."""
    g = start(5)
    def shot(n):
        for k in range(3):
            if tab_line(g, k):
                g.shot(os.path.join(out, "desc_%s_%d.png" % (n, k)))

    def page():
        g.page(PAGES[P.TAB_TUNE if v(g, 0x10) == 5 else P.TAB_OPP])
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
        for n, (_, values) in enumerate(() if second else P.TUNE_PRESETS):
            tune(values)
            put(g, CHARS_PRESET_VALUE=n % len(P.CHAR_PRESETS) + 1, ITEM_PRESET_VALUE=n % len(P.ITEM_PRESETS) + 1)
            page()
            got = same("presets %d" % n)
            check("... the tuning preset: its list only, no name, no top speed", ": " in got[0] or "km/h" in got[0], False)
            if n in (15, 16, 19) or n < 3:
                shot("presets%d" % n)
        tune(P.TUNE_PRESETS[19][1])
        put(g, CHARS_PRESET_VALUE=7, KARTS_VALUE=P.KARTS_RANDOM, ITEM_PRESET_VALUE=7, ITEM_RESPAWN_VALUE=45)
        page()
        shot("longest")
        C.set_i32(g, 0x10, 3)
        page()
        check("another class: no tab Tuning", raw(g)[tab(g, 0)][0], 0)
        shot("longest_plain")
        C.set_i32(g, 0x10, 5)
        if not second:
            return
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
        same("Pro Fahrer and Pro Item off")
        shot("none")
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1, CHARS_PRESET_VALUE=P.CHARS_STD, ITEM_PRESET_VALUE=P.ITEMS_STD)
        cells(P.CHAR_TEMPO_VALUES, P.char_preset_values(P.CHARS_STD))
        cells(P.ITEM_CELL_VALUES, P.item_preset_values(P.ITEMS_STD))
        tune(P.TUNE_PRESETS[4][1])
        page()
        for what in ("Zufall", "Zufall", "Standardwerte"):
            page()
            press(g, "select", tab(g, P.TAB_STD if what == "Standardwerte" else P.TAB_RANDOM))
            check("%s: still the tab" % what, where(g), (P.TAB_TUNE, tab(g, P.TAB_STD if what == "Standardwerte" else P.TAB_RANDOM)))
            same("%s, at once" % what)
        page()
        before = texts(g)[0]
        press(g, "select", P.ERW_ITEM_LIST)
        press(g, "select", P.PICK_ITEM_RANDOM)
        press(g, "back")
        check("back from the tuning page: its new preset", (where(g), texts(g)[0] != before), ((P.TAB_TUNE, 0), True))
        same("... the text")
        put(g, PERCHAR_VALUE=1, ITEM_PERITEM_VALUE=1)
        for step in (1, 3, 4, 6):
            put(g, TOUR_STEP=step)
            for cls in (2, 5):
                C.set_i32(g, 0x10, cls)
                page()
                check("walkthrough, step %d: the tabs" % step, [x for x, _ in raw(g)[tab(g, 0):tab(g, 6)]],
                      [int(cls == 5), 1, int(step >= P.TOUR_ITEMS), int(step >= P.TOUR_CHARS), 1, 1])
                same("walkthrough, step %d, class %d" % (step, cls))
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
        press(g, "select", tab(g, P.TAB_TUNE))
        t = texts(g)
        check("the tab Tuning: its preset in the row", (t[0], tune_name(4) not in t[P.ERW_ITEM_INFO]), (tune_name(4), True))
        check("down through the page", [C.nav(g, "down") for _ in range(5)],
              [0, P.ERW_ITEM_LIST, tab(g, P.TAB_RANDOM), P.ERW_ITEM_BACK, tab(g, P.TAB_TUNE)])
        shot("erw")
        for way in ("select", "back", "back_item"):
            press(g, "select", P.ERW_ITEM_LIST)
            check("Alle Vorlagen opens the tuning page", g.menu_state(), P.PAGE_TUNING)
            if way == "select":
                press(g, "select", C.pick_item("Mondfahrt"))
                check("a preset chosen: the cursor on Bearbeiten", C.sel(g), P.PICK_ITEM_EDIT)
                shot("pick")
                check("... no Weiter there", raw(g)[P.PICK_ITEM_NEXT][0], 0)
                press(g, "select", P.PICK_ITEM_BACK)
            elif way == "back":
                press(g, "select", P.PICK_ITEM_EDIT)
                press(g, "back")
                check("the table opened there goes back there", g.menu_state(), P.PAGE_TUNING)
                press(g, "back")
            else:
                press(g, "select", P.PICK_ITEM_BACK)
            check("... %s: back on the tab, on its row" % way, where(g), (P.TAB_TUNE, 0))
        check("... with Mondfahrt", texts(g)[0], tune_name(16))
        seen = set()
        for n in range(6):
            before = tune_preset(g)
            press(g, "select", tab(g, P.TAB_RANDOM))
            now = tune_preset(g)
            seen.add(now)
            check("Zufall %d: the tuning preset %s -> %s, its name shown" % (n, before, now),
                  (now is not None and now != before, texts(g)[0] == tune_name(now), v(g, P.TUNE_LAST)), (True, True, now))
        check("different draws", len(seen) >= 3)
        shot("random")
        C.set_i32(g, P.TUNE_VALUES + 4, 425)
        for item, conf in ((tab(g, P.TAB_RANDOM), 0), (tab(g, P.TAB_STD), 1)):
            press(g, "select", item)
            check("changed tuning values: the question %d" % conf, (g.menu_state(), texts(g)[3]), (P.PAGE_CONF, T[P.TXT_ERW_CONF0 + conf]))
            shot("conf%d" % conf)
            press(g, "select", P.CONF_ITEM_NO)
            check("Abbrechen: nothing lost, (geändert) in the row",
                  (v(g, P.TUNE_VALUES + 4), C.sel(g), T[P.TXT_CHG_CHANGED].split("%s")[1] in texts(g)[0]), (425, item, True))
        shot("changed")
        put(g, KARTS_VALUE=13)
        rest = others(g, P.TAB_TUNE)
        press(g, "select", tab(g, P.TAB_STD))
        press(g, "select", P.CONF_ITEM_YES)
        check("Ja: the values of 250 cc, the other tabs stay", (tune_preset(g), v(g, P.TUNE_LAST), others(g, P.TAB_TUNE) == rest, where(g)),
              (4, 4, True, (P.TAB_TUNE, tab(g, P.TAB_STD))))
        # the class page's own way stays: Weiter to the characters, Zurück to the classes
        press(g, "select", P.ERW_ITEM_LIST)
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


# per tab: the row of the preset, "Alle Vorlagen", the switch, the preset, the page of the list, of the table, a cell of it
ROWS = ((0, P.ERW_ITEM_LIST, None, None, P.PAGE_TUNING, P.PAGE_KART, 1),
        (P.OPP_ITEM_PERCHAR, P.OPP_ITEM_CHARS, P.PERCHAR_VALUE, P.CHARS_PRESET_VALUE, P.PAGE_FIGL, P.PAGE_CHARS, 21),
        (P.ITEMS_ITEM_PERITEM, P.ITEMS_ITEM_LIST, P.ITEM_PERITEM_VALUE, P.ITEM_PRESET_VALUE, P.PAGE_ITML, P.PAGE_ITEMD, 1))


def test_steps(out, tabs=(0, 1, 2)):
    g = start(5)
    shot = lambda n: g.shot(os.path.join(out, "steps_%s.png" % n))
    rnd = __import__("random").Random(int(os.environ.get("SEED", "1")))
    try:
        lists = (None, S.List("figl"), S.List("itml"))
        for k, (row, button, switch, preset, page, table, cell) in enumerate(ROWS):
            if k not in tabs:
                continue
            L = lists[k]
            go = lambda: (g.page(PAGES[k]), time.sleep(0.5))
            now = lambda: (v(g, switch), v(g, preset)) if switch else tune_preset(g)
            put(g, PERCHAR_VALUE=0, ITEM_PERITEM_VALUE=0)
            if L:
                L.fill(g, 2, list(L.preset_values(1)), S.WIDE)                 # own slot 3 only
                order = [e for e in (P.FIGL_ORDER, P.ITML_ORDER)[k - 1] if e < P.LIST_OWN0 or e == P.LIST_OWN0 + 2]
                want = [(1, e) for e in order]
            else:
                g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", *P.TUNE_PRESETS[P.TUNE_ORDER[0]][1]))
                order = [e for e in P.TUNE_ORDER if e < len(P.TUNE_PRESETS)]
                want = order[1:]
            go()
            if L:
                C.set_i32(g, preset, order[0])
                before = now()
                press(g, "left", row)
                check("tab %d, off: left goes round to the last" % k, (now(), where(g)), ((1, order[-1]), (k, row)))
                press(g, "right", row)
                check("... right: off again, with the first one", (now(), where(g)), (before, (k, row)))
                press(g, "select", row)
                check("... Enter opens the list", g.menu_state(), page)
                press(g, "back")
                check("... and back on the row", (now(), where(g)), (before, (k, row)))
            seen = []
            for _ in want:
                press(g, "right", row)
                seen.append(now())
            check("tab %d: right through every preset" % k, seen, want)
            shot("%d_last" % k)
            press(g, "right", row)
            check("... round: %s" % ("off" if L else "the first"), (now(), where(g)), ((0, order[0]) if L else order[0], (k, row)))
            press(g, "left", row)
            check("... and back to the last", (now(), where(g)), (want[-1], (k, row)))
            for bit, name, to in ((7, "Ende", want[-1]), (4, "Bild auf", want[-1]), (6, "Pos1", (0, order[0])), (5, "Bild ab", (0, order[0])), (7, "Ende", want[-1])) if L else ():      # (the tab "Tuning" does not have these keys)
                g.write(g.menu + 0x148, struct.pack("<i", row))
                time.sleep(0.05)
                g.write(P.REP_INJ, struct.pack("<I", 1 << bit))
                time.sleep(0.12)
                g.write(P.REP_INJ, struct.pack("<I", 0))
                time.sleep(0.4)
                check("... %s stops at the end" % name, (now(), where(g)), (to, (k, row)))
            if L:
                check("... with its values, its name in the row", (L.get(g), S.WIDE.decode() in texts(g)[row]), (list(L.preset_values(1)), True))
            for _ in want[1:] if L else want:
                press(g, "left", row)
            check("... left back to the first", (now(), where(g)), (want[0] if L else order[0], (k, row)))
            if L:
                press(g, "left", row)
                check("... and one more: off", (now(), where(g)), ((0, order[0]), (k, row)))
            if L:
                check("... the row says so", texts(g)[row], T[P.TXT_PERCHAR_ROW].split(": ")[1])
                press(g, "right", row)
                check("... right: on again, the first preset", now(), (1, order[0]))
            press(g, "select", row)
            check("tab %d: Enter opens the table" % k, g.menu_state(), table)
            press(g, "right", cell)
            press(g, "back")
            check("... back: the row, the preset is changed", (where(g), now()), ((k, row), (1, 0) if L else None))
            check("... the row says so", ("geändert" if P.TXT_PICK_CHANGED and "ä" in T[P.TXT_PICK_CHANGED] else "changed") in texts(g)[row].lower())
            shot("%d_changed" % k)
            get = (lambda: L.get(g) + (list(g.read(g.gp + P.var_block(0), P.VAR_BLOCK)) if k == 2 else [])) if L else (
                lambda: [v(g, P.TUNE_VALUES + 4 * n) for n in range(8)])
            keep = get()
            check("... the hint while the row is selected", T[P.TXT_ERW_ROW_HINT].split("<br>")[0] in raw(g)[P.TUNE_LIMIT_ITEM[("erw", "opp", "items")[k]] + 1][1], True)
            # "Geändert" stands behind the preset it came from; random ways, the game against model.preset_steps
            last = (P.TUNE_LAST, P.FIGL_LAST, P.ITML_LAST)[k]
            entries = [0] + order if L else order
            place = lambda: ((0, False) if L and not v(g, switch) else
                             (v(g, preset), False) if L and v(g, preset) else (v(g, last), True) if L or tune_preset(g) is None else (tune_preset(g), False))
            at, kept, bad = place(), None, []
            check("... it stands behind its preset", at, (order[0], True))
            for n in range(60):
                way = rnd.choice((1, 1, -1)) if n % 20 < 8 else -rnd.choice((1, 1, -1))
                at, kept = model.preset_steps(entries, at, kept, way)
                press(g, "right" if way > 0 else "left", row)
                if (place(), where(g)) != (at, (k, row)) or at[1] and get() != keep:
                    bad.append((n, way, place(), at, kept))
                    break
            check("... 60 steps, model and game", bad, [])
            for way in [-1] * 45 + [1] * 45:                          # through everything both ways: it is met again
                if at[1]:
                    break
                at, kept = model.preset_steps(entries, at, kept, way)
                press(g, "right" if way > 0 else "left", row)
            check("... reached again, nothing lost", (place()[1], get()), (True, keep))
            shot("%d_again" % k)
            if L:
                while place()[0]:
                    press(g, "left", row)
                press(g, "select", button) if raw(g)[button][0] else g.page(page)
                time.sleep(0.4)
                press(g, "select", L.item(2))
                check("a choice in the list switches on", now(), (1, 2))
                press(g, "select", L.item_edit)
                press(g, "back")
                check("Bearbeiten there: back to the list", g.menu_state(), page)
                press(g, "back")
                check("... then the row", where(g), (k, row))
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
        for k in range(3):
            g.page(PAGES[k])
            time.sleep(0.6)
            for name, item in (("tab", tab(g, k)), ("row", ROWS[k][0]), ("list", ROWS[k][1]), ("all", tab(g, P.TAB_STD))):
                S.select(g, item)
                shot("%d_%s" % (k, name))
        g.start_time_trial(2, 3, mode=1)
        time.sleep(1.0)
        check("a championship race starts", True)
    finally:
        g.kill()
        C.restore()


def test_steps0(out):
    test_steps(out, (0,))


def test_steps1(out):
    test_steps(out, (1,))


def test_steps2(out):
    test_steps(out, (2,))


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[2:] or ("plain", "draws", "tuning", "steps", "desc", "desc2", "look"):
        print("== " + name, flush=True)
        globals()["test_" + name](out)
    print("RESULT", "ok" if not S.FAILS else "%d FAILED" % len(S.FAILS))
    return 1 if S.FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
