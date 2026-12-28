"""Checks the arrows of every item a player can select, on the menu pages of the patch, in a running
game (no keyboard, focus or mouse). The menu writes the selected item's arrows (» « of a button,
type 1; ◀ ▶ of an arrow item, type 3) in place of the <marker> tags of its text. A text with a
<scale> and no <marker> tags inside it gets them at full size, outside the text (fn 0x411300).

usage: menu_markers.py <build dir> <out dir> [menu] [results] [race] [two]

<build dir>: a patcher output. The tool makes a test build of it in a free game folder and puts the
build's text files there while it runs. Parts (default all):
  menu     the pages of the main menu: the list, the grid and the strengths of "Items" (the shares
           with a sum and without one: "Platz"), "Fahrer", the tuning pages without own presets
           and with one, the challenge tabs, the questions, the name page
  results  the result pages of a championship with 13 karts (10h to 12h) and the trophy page
  race     the pause page of a time trial and of a championship race, the result overlay
  two      the pause page and the result list of a turn of two players

Prints the number of items per page that a player can select, and of those with a <scale>, and
every fault. All items go to <out dir>/items_<part>.txt. Ends with RESULT ok or FAIL.
"""
import os
import re
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.join(os.getcwd(), "sandbox", "tools")
sys.path.insert(0, TOOLS)
import challenge_flow as F      # noqa: E402
import classtest as C           # noqa: E402
import doc_shots as D           # noqa: E402
import gametexts
import ghosttest as GT          # noqa: E402
import pause_look as PL         # noqa: E402

P, G, T = C.P, C.G, C.T
EXE = os.path.join(T.GAME, "mm_test.exe")
C.NEW_EXE = EXE                      # km_field reads the section table of this build
VALUES = (200, 150, 120, 100, 100, 100, 100, 100)      # of the own tuning preset
SELECTABLE = {1: "button", 3: "arrow item"}
# its own arrows at full size; the menu's go to <marker> tags too small to see (TXT_RES_PAGE)
SPECIAL = re.compile(r"\[ \d+ / \d+ \]<scale 0\.01><marker><marker></scale>")
# the text cursor of the game's name page, a button that the game draws itself
CURSOR = "<color 255 0 0 0><scale 0.5 1.0>I</scale></color>"
faults, lines = [], []


def fault(text):
    """What is wrong with the text of a selectable item, or ""."""
    if "<scale" not in text or text == CURSOR or SPECIAL.fullmatch(text):
        return ""
    if text.count("<marker>") != 2:
        return "%d <marker> tags" % text.count("<marker>")
    inside = "((?!</scale>).)*"
    if not re.search("<scale [^>]*>" + inside + "<marker>" + inside + "<marker>" + inside + "</scale>", text, re.S):
        return "<marker> outside the <scale>"
    return ""


def stable_items(g, menu):
    """(type, text) of every item, read until two reads agree (some pages are built every frame)."""
    last = None
    for _ in range(20):
        try:
            now = PL.items(g, menu)
        except OSError:
            now = None
        if now is not None and now == last:
            return now
        last = now
        time.sleep(0.03)
    raise SystemExit("the items of the page do not stay the same")


def look(g, name, want, menu=None):
    menu = menu or g.menu
    state = g.u32(menu + 0x140)
    its = stable_items(g, menu)
    if want == P.PAGE_NAME:                         # the game's own cursor in the field, which blinks
        its = [(typ, t.replace("<color 255 0 0 255><scale 0.5 1.0>I</scale></color>", "")) for typ, t in its]
    sel = [t for typ, t in its if typ in SELECTABLE]
    good = state == want and bool(sel)
    print("%s page %02X  %-34s %2d selectable, %2d scaled" % ("ok  " if good else "FAIL", state, name, len(sel),
                                                              sum("<scale" in t for t in sel)), flush=True)
    if not good:
        faults.append("%s: page %02X instead of %02X, %d selectable items" % (name, state, want, len(sel)))
    lines.append("== %s (page %02X)" % (name, state))
    for n, (typ, t) in enumerate(its):
        why = fault(t) if typ in SELECTABLE else ""
        lines.append("%2d type %d %s%s" % (n, typ, t.replace("\n", " "), "   <-- " + why if why else ""))
        if why:
            faults.append("%s, item %d (%s): %s: %s" % (name, n, SELECTABLE[typ], why, t))


def page(g, name, number, wait=0.6):
    g.page(number)
    time.sleep(wait)
    look(g, name, number)


def put(g, off, *values):
    g.write(g.gp + off, struct.pack("<%di" % len(values), *values))


def own_slots(g, values, count, slots, preset, last):
    """An own slot with a short name (chosen) and one with a wide name (a smaller text) in a list of presets."""
    v = list(struct.unpack("<%di" % count, g.read(g.gp + values, 4 * count)))
    for n, name in enumerate((b"Mix", b"W" * 15)):
        v[0 if count == P.CHARS_PRESET_ROWS else count // 2] += 10
        g.write(g.gp + slots + P.LIST_SLOT * n, struct.pack("<%dh" % count, *v).ljust(P.LIST_NAME, b"\0")
                + name.ljust(16, b"\0") + struct.pack("<H", 1))
    put(g, values, *v)
    put(g, preset, P.LIST_OWN0 + 1)
    put(g, last, P.LIST_OWN0 + 1)


def part_menu(g):
    page(g, "main menu", 0)
    D.put_stats(g)
    C.set_i32(g, C.UNLOCKED, 5)
    for name, number in (("settings", P.PAGE_OPTIONS), ("page 3", 3), ("game mode", P.PAGE_MODE),
                         ("page 5", 5), ("character", P.PAGE_CHARACTER), ("class", P.PAGE_CLASS),
                         ("highscores", P.PAGE_HS), ("highscores of a list", 0x18),
                         ("stats", P.PAGE_STATS), ("achievements", P.PAGE_ACH)):
        page(g, name, number)
    put(g, 0x10, 2)
    page(g, "championship", P.PAGE_CHAMP, 0.8)
    page(g, "Erweitert", P.PAGE_ERW)
    # the tuning class: no own preset, then a filled one
    put(g, 0x10, 5)
    page(g, "Erweitert, tuning class", P.PAGE_ERW)
    page(g, "tuning: presets, no own one", P.PAGE_TUNING)
    page(g, "tuning: values", P.PAGE_KART)
    g.write(g.gp + P.OWN_BASE, struct.pack("<8h", *VALUES))
    page(g, "tuning: presets, an own one", P.PAGE_TUNING)
    put(g, P.TUNE_LAST, len(P.TUNE_PRESETS))
    put(g, P.TUNE_VALUES, *VALUES)
    page(g, "tuning: values of the own preset", P.PAGE_KART)
    for kind in (P.CONF_OWN_DELETE, P.CONF_ST_RESET, P.CONF_ACH_RESET,
                 P.CONF_ERW_RANDOM, P.CONF_ERW_STD):
        g.write(P.CONF_KIND, struct.pack("<I", kind))
        page(g, "question %d" % kind, P.PAGE_CONF)
    # the walkthrough: its pages, the short tuning page, the championship page and the lists before all is open
    C.set_i32(g, P.TOUR_DONE, 0)
    page(g, "walkthrough: the short tuning page", P.PAGE_TUNING)
    C.set_i32(g, P.TOUR_DONE, 1 << P.TOUR_TUNE_MORE)
    put(g, P.TUNE_LAST, P.PRESET_F1)
    put(g, P.TUNE_VALUES, *P.TUNE_PRESETS[P.PRESET_F1][1])
    page(g, "walkthrough: the tuning page, step 2", P.PAGE_TUNING)
    page(g, "walkthrough: Bearbeiten, step 2", P.PAGE_KART)
    put(g, P.TUNE_VALUES, 300)
    page(g, "walkthrough: the tuning page, step 2, changed", P.PAGE_TUNING)
    C.set_i32(g, P.TOUR_DONE, 0)
    put(g, 0x10, 2)
    for step in (0, 1, 3, 5):
        C.set_i32(g, P.TOUR_STEP, step)
        page(g, "walkthrough: championship, step %d" % step, P.PAGE_CHAMP)
        page(g, "walkthrough: Erweitert, step %d" % step, P.PAGE_ERW)
        page(g, "walkthrough: Gegner, step %d" % step, P.PAGE_OPP)
    page(g, "walkthrough: Items: presets, step 5", P.PAGE_ITML)
    C.set_i32(g, P.TOUR_STEP, P.TOUR_CHARS)
    page(g, "walkthrough: Fahrer: presets, step 3", P.PAGE_FIGL)
    C.set_i32(g, P.TOUR_STEP, P.TOUR_STEPS)
    C.set_i32(g, P.TOUR_DONE, P.TOUR_DONE_ALL)
    for n in range(1, P.TOUR_PAGES + 1):
        C.set_i32(g, P.TOUR_PEND, 1 << n)
        g.write(C.km_field("km_tseen"), struct.pack("<i", 0))
        g.page(0)
        time.sleep(0.5)
        look(g, "walkthrough: page %d" % n, P.PAGE_TOUR)
    g.page(0)
    put(g, 0x10, 5)
    # "Gegner" and "Fahrer"
    for on, name in enumerate(("off", "on")):
        put(g, P.PERCHAR_VALUE, on)
        page(g, "Gegner, Pro Fahrer " + name, P.PAGE_OPP)
    page(g, "Reset", P.PAGE_RESET)
    page(g, "Fahrer: presets", P.PAGE_FIGL)
    page(g, "Fahrer: values", P.PAGE_CHARS)
    own_slots(g, P.CHAR_TEMPO_VALUES, P.CHARS_PRESET_ROWS, P.FIGL_SLOTS, P.CHARS_PRESET_VALUE, P.FIGL_LAST)
    page(g, "Fahrer: presets, own slots", P.PAGE_FIGL)
    page(g, "Fahrer: values of an own slot", P.PAGE_CHARS)
    page(g, "Gegner, an own slot", P.PAGE_OPP)
    put(g, P.OWN_LIST, P.OWN_LIST_FIGL)
    g.write(P.CONF_KIND, struct.pack("<I", P.CONF_OWN_DELETE))
    page(g, "Fahrer: question delete", P.PAGE_CONF)
    put(g, P.OWN_LIST, 0)
    # "Items"
    for on, name in enumerate(("off", "on")):
        put(g, P.ITEM_PERITEM_VALUE, on)
        page(g, "Items, Pro Item " + name, P.PAGE_ITEMS)
    page(g, "Items: presets", P.PAGE_ITML)
    keep = g.read(g.gp + P.ITEM_CELL_VALUES, 4 * len(P.ITEM_CELLS))
    own_slots(g, P.ITEM_CELL_VALUES, len(P.ITEM_CELLS), P.ITML_SLOTS, P.ITEM_PRESET_VALUE, P.ITML_LAST)
    page(g, "Items: presets, own slots", P.PAGE_ITML)
    page(g, "Items: grid of an own slot", P.PAGE_ITEMD)
    g.write(g.gp + P.ITEM_CELL_VALUES, keep)
    for name, shares in (("Platz", [0] * P.ITEMS_N), ("shares", [100] + [0] * (P.ITEMS_N - 1))):
        put(g, P.ITEM_CELL_VALUES, *shares)
        page(g, "Items: grid, " + name, P.PAGE_ITEMD)
    for item in range(P.ITEMX_ALL + 1):
        g.write(P.ITEMX_SEL, struct.pack("<i", item))
        page(g, "Items: strengths %d" % item, P.PAGE_ITEMX)
    for n in (2, P.VAR_MAX):                       # the variants of each item (1.14): the two default ones, five
        for item in range(P.ITEMS_N):
            v = [(60, P.VAR_LOOK_STD)] + [(10, look) for look in P.VAR_NEW_LOOKS[:P.VAR_MAX - 1]]
            strong = tuple(P.item_cell_table(P.ITEM_CELLS[k])[1] for k in P.var_cells(item))
            values, block = P.var_save(list(P.item_std_values()), bytes(P.VAR_BLOCK), item, [x + (strong,) for x in v])
            g.write(g.gp + P.var_block(0), block if n > 2 else bytes(P.VAR_BLOCK))
            g.write(P.ITEMX_SEL, struct.pack("<i", item))
            for name in (b"", b"WWWWWWWW") if n > 2 else (b"",):          # a name of the player, in small letters (1.14-pre202)
                g.write(g.gp + P.vname_item(0, item), name.ljust(P.VNAME_ITEM, b"\0"))
                g.write(g.gp + P.vname0_item(0, item), name.ljust(P.VNAME_LEN, b"\0"))
                page(g, "Items: %d variants %d%s" % (n, item, ", a wide name" if name else ""), P.PAGE_VARS)
            g.write(g.gp + P.vname_item(0, item), bytes(P.VNAME_ITEM))
            g.write(g.gp + P.vname0_item(0, item), bytes(P.VNAME_LEN))
    F.press(g, P.VARS_COLS + P.VARS_COL_NAME)
    F.C.set_menu_name(g, "Loch")                    # (an empty field has only the game's own cursor)
    time.sleep(0.4)
    look(g, "name of a variant", P.PAGE_NAME)
    g.write(g.gp + P.var_block(0), bytes(P.VAR_BLOCK))
    put(g, P.ITEM_PERITEM_VALUE, 0)
    # the challenges
    for two_ in (1, 0):
        g.page(0)
        F.players(g, two_)
        look(g, "race mode: the tab %d" % (two_ + 1), P.PAGE_MODE)
    F.press(g, P.MODE_ITEM_CH)
    look(g, "challenge: the levels", P.PAGE_LV)
    g.write(g.menu + 0x148, struct.pack("<i", P.LV_ITEM_PAGER))
    C.press(g, "right")
    look(g, "challenge: the levels 9 to 16, locked ones", P.PAGE_LV)
    F.press(g, P.LV_ITEM_LIST, wait=0.5)                # (Enter: nothing; right: the month)
    C.press(g, "right")
    look(g, "challenge: the levels of the month", P.PAGE_LV)
    C.press(g, "right")
    F.draw(g, P.CH_ITEM_DAILY)
    look(g, "challenge: the week", P.PAGE_WK)
    F.press(g, P.LV_ITEM_LIST, wait=0.5)
    C.press(g, "right")
    look(g, "challenge: last week", P.PAGE_WK)
    C.press(g, "right")
    F.draw(g, P.CH_ITEM_RANDOM)
    look(g, "challenge: a random one", P.PAGE_CH)
    F.put_pick(g, 10, 5)                            # Schwergewicht, the longest name of a preset
    F.draw(g, P.CH_ITEM_RANDOM)
    look(g, "challenge: another preset and driver", P.PAGE_CH)
    g.write(g.gp + P.CH_MODE, struct.pack("<I", P.CH_MODE_OFFERS))
    F.draw(g, P.CH_ITEM_RANDOM)
    look(g, "challenge: the three offers", P.PAGE_CH)
    F.press(g, F.on_page(g, P.CH_ITEM_LIST), wait=1.0)
    look(g, "challenge: the saved ones", P.PAGE_CHL)
    two(g)
    g.write(P.CONF_KIND, struct.pack("<I", P.CONF_CHL))
    page(g, "question 1", P.PAGE_CONF)
    page(g, "name entry", P.PAGE_NAME)


def two(g):
    """The page of two players: the start of a round, the second player, the result; wide points; the question of the reset."""
    phase = C.km_field("km_tpphase", EXE)
    F.put_set(g)
    for name, n in (("the first player", P.TP_FIRST), ("the second player", P.TP_SECOND), ("the result", P.TP_RESULT)):
        F.open_two(g)
        g.write(g.gp + P.TP_POINTS, struct.pack("<2I", P.TP_MAX, P.TP_MAX))
        g.write(phase, struct.pack("<I", n))
        F.open_two(g)                                                     # (opened again it draws the round as it is)
        if g.u32(phase) != n:
            faults.append("two players: phase %d instead of %d" % (g.u32(phase), n))
        look(g, "two players: " + name, P.PAGE_TP)
        F.press(g, P.TP_ITEM_RULES, wait=0.6)
        look(g, "two players: 'Regeln', " + name, P.PAGE_TR)
        if n == P.TP_FIRST:                                               # its other choice, with "Fallen" on
            for item in (P.TR_ITEM_TRAPS, P.TR_ITEM_MODE):
                g.write(g.menu + 0x148, struct.pack("<i", item))
                C.press(g, "right")
            look(g, "two players: 'Regeln', all presets", P.PAGE_TR)
            F.press(g, P.TR_ITEM_BACK, wait=0.6)
            look(g, "two players: the first player, all presets", P.PAGE_TP)
    F.press(g, P.TR_ITEM_RESET, wait=0.6)
    look(g, "two players: the question of the reset", P.PAGE_CONF)
    F.press(g, P.CONF_ITEM_NO, wait=0.6)


def part_two(g, over):
    """The pause page and the result pages of a turn, with time left and with the time up."""
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    F.open_two(g)
    n0, t0 = g.init_count(), time.time()
    F.press(g, P.TP_ITEM_OFFER0, wait=0.4)                                # (a new round asks for one of the offers)
    F.press(g, P.CHL_ITEM_NEXT, wait=0.2)
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.2)
    GT.wait_racing(g)
    if over is not None:
        g.write(C.km_field("km_tptaken", EXE), struct.pack("<f", P.TP_LIMIT * over))
        g.write(P.CH_LEN, struct.pack("<f", 0.006))
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
        F.finish_state(g)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
        g.select(0)
        time.sleep(0.8)
        look(g, "two players: the result list, " + ("the time is up" if over else "time left"), 0x0F, g.overlay())
        return
    menu, number = PL.pause(g)
    look(g, "two players: pause", number, menu)


def part_results(g):
    karts, at, a = 13, {}, C.km_field("km_planners", EXE)
    for name, size in P.KART_MEM:
        at[name] = a
        a += size

    def km(name, fmt, values):
        g.write(at[name], struct.pack("<%d%s" % (len(values), fmt), *values))
    km("km_humans", "i", [1])
    km("km_n", "i", [karts])
    km("km_pts", "i", [10 * (karts - k) for k in range(karts)])
    km("km_tot", "f", [300.0 + 5 * k for k in range(karts)])
    km("km_order", "i", range(karts))
    km("km_rank", "i", range(karts))
    km("km_time", "f", [75.0 + k for k in range(karts)])
    for number in (0x10, 0x11, 0x12):
        km("km_page", "i", [0])
        km("km_sel", "i", [0])
        page(g, "result page of 13 karts", number, 1.0)
    g.page(0)
    put(g, 0x1C, 1)
    put(g, 0x10, 4)
    put(g, 0x24, 2)
    put(g, 0x1FC, 0, 1, 2, 3, 4, 5, 6)
    g.write(P.RT_TROPHY, struct.pack("<i", 0))
    page(g, "trophy page", 0x1B, 4.0)


def part_pause(g, mode):
    g.start_time_trial(5, 0, mode)
    time.sleep(1.5)
    menu, number = PL.pause(g)
    look(g, "pause, " + ("championship" if mode else "time trial"), number, menu)


def part_overlay(g):
    g.start_time_trial(1, 0, 1)
    time.sleep(2.0)
    g.write(g.u32(g.u32(0x5E8520) + 0x48), struct.pack("<i", 0))        # place 1, through after 30 s
    g.write(g.car() + 0x258, struct.pack("<3fi", 30.0, 30.0, 30.0, 3))
    g.wait_overlay(0x0E)
    time.sleep(1.5)
    look(g, "result overlay", 0x0E, g.overlay())


PARTS = {"menu": (part_menu,), "results": (part_results,),
         "race": (lambda g: part_pause(g, 0), lambda g: part_pause(g, 1), part_overlay),
         "two": (lambda g: part_two(g, None), lambda g: part_two(g, 0), lambda g: part_two(g, 1))}


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), EXE, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    try:
        for part in sys.argv[3:] or list(PARTS):
            lines.clear()
            for run in PARTS[part]:              # each in its own game
                T.restore()
                with open(os.path.join(T.GAME, D.P.STR_CHL_FILE), "wb") as f:
                    for e in D.SAVED:
                        f.write(D.entry(*e))
                g = G.Game(EXE)
                try:
                    run(g)
                finally:
                    g.kill()
                    time.sleep(1.0)
                    with open(os.path.join(out, "items_%s.txt" % part), "w", encoding="utf-8") as f:
                        f.write("\n".join(lines) + "\n")
    finally:
        gametexts.restore(kept_texts)
        T.restore()
    for x in faults:
        print("FAULT", x)
    print("RESULT", "FAIL (%d)" % len(faults) if faults else "ok")


if __name__ == "__main__":
    main()
