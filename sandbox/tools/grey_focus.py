"""No grey button takes the focus (1.14), on every page of the menu, in test builds without keys, focus or mouse of the user.
Belongs in sandbox/tools/.

usage: grey_focus.py <build dir> <out dir> [menu] [results] [race] [two] [locked] [held]      (default: all)

The pages are those of menu_markers.py (menu, results, race, two), and more:
  locked   a new player: classes, tracks, championships, levels, the walkthrough's settings
  held     "Speichern" on Level, Täglich and Zufall turns grey while selected: it stays selected and does nothing, for Enter and
           a click; once left, neither the keys nor the mouse select it; the page opened again starts elsewhere
The result page of a level ("Speichern", which turns grey): challenge_next.py, part saving.
On each page: every item that a player can select and that is grey is listed with the text beside it (KEEP says which ones may);
"up" and "down" from every item reach only items that a player can select, never a grey one, and from each of them the way out
("Zurück") can be reached (with left and right too); the mouse on each grey item, and a click on it, select nothing. A button alone in its row stands in the middle (lone).
Writes <out dir>/grey.txt: every grey entry with its page and whether it takes the focus. Ends with RESULT ok or FAIL."""
import os
import re
import struct
import subprocess
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("MHK2_TOOLS") or _here)
import gametexts
import menu_markers as M    # noqa: E402

F, C, D, G, P, T, PL = M.F, M.C, M.D, M.G, M.P, M.T, M.PL
GREY = re.compile(r"<color (\d+) (\d+) (\d+) 255>")
# grey entries that keep the focus: what the focus shows is what the player needs
OWN_TRACKS = "a locked track of an own championship: left and right choose another one"
STD_CELL = "a value of the game in a table, grey, not locked: Enter changes it"
KEEP = {("page", P.PAGE_ACH): "the achievement not earned: what to do for it",
        ("page", P.PAGE_LV): "the locked level: what opens it"}
seen, faults = {}, []


def is_grey(text):
    """The whole text is grey: no letter outside a grey colour."""
    left, grey, stack = "", False, []
    for part in re.split(r"(<[^>]*>)", text.replace(P.CHL_ROW_FILL, "")):      # (a challenge row's letters that nobody sees)
        if part.startswith("<color"):
            m = GREY.match(part)
            stack.append(bool(m) and len(set(m.groups())) == 1 and 96 <= int(m.group(1)) <= 200)
        elif part == "</color>" and stack:
            stack.pop()
        elif part.strip() and not part.startswith("<"):
            if not (stack and stack[-1]):
                left += part
            else:
                grey = True
    return grey and not left.strip()


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", text.replace(P.CHL_ROW_FILL, ""))).strip()


def sel(g, menu, to=None):
    if to is not None:
        g.write(menu + 0x148, struct.pack("<i", to))
        time.sleep(0.06)
    return C.steady(lambda: struct.unpack("<i", g.read(menu + 0x148, 4))[0])


def nav(g, menu, key):
    g.write(C.NAV_INJ + 4 * ("up", "down").index(key), struct.pack("<f", 1.0))
    time.sleep(0.09)
    return sel(g, menu)


def spot(g, menu, n):
    for _ in range(20):                       # some pages are built anew every frame: for a moment there is no list
        begin = g.u32(menu + 0x134)
        try:
            return struct.unpack("<ff", g.read(begin + 0x54 * n + 0x24, 8))
        except OSError:
            time.sleep(0.01)
    raise SystemExit("no list of items on the page")


def bad(name, text):
    faults.append("%s: %s" % (name, text))
    print("FAIL  %s: %s" % (name, text), flush=True)


def lone(g, name, menu, its, state):
    """Every button that stands alone in its row stands in the middle: elsewhere others are missing that should be grey (menu rule 27)."""
    rows = {}
    for n, (typ, x) in enumerate(its):
        if plain(x):
            rows.setdefault(round(spot(g, menu, n)[1]), []).append((typ, n))
    for row in rows.values():
        if len(row) == 1 and row[0][0] == 1 and state not in COLUMNS and abs(spot(g, menu, row[0][1])[0]) > 30:
            bad(name, "a button alone in its row, off the middle: %s" % plain(its[row[0][1]][1]))


def look(g, name, want, menu=None):
    menu = menu or g.menu
    state = g.u32(menu + 0x140)
    if state != want:
        bad(name, "page %02X instead of %02X" % (state, want))
        return
    its = M.stable_items(g, menu)
    first = sel(g, menu)
    # (the page number of the result pages is an arrow item for the mouse only, the keys pass it: menu rule 30, result_pages_look.py)
    can = [n for n, (t, x) in enumerate(its) if t in M.SELECTABLE and not (P.RES_PAGES[0] <= state <= P.RES_PAGES[1] and re.fullmatch(r"\[ *\d+ / \d+ *\]", plain(x)))]
    grey = [n for n, (_, x) in enumerate(its) if is_grey(x)]
    lone(g, name, menu, its, state)
    takes = []
    for n in grey:
        text = plain(its[n][1])
        tab = n in can and text in TAB_NAMES
        keep = KEEP.get(("page", state)) or (OWN_TRACKS if state == P.PAGE_CHAMP and its[n][0] == 3 else
                                             STD_CELL if state == P.PAGE_ITEMD and its[n][0] == 1 else None)
        seen.setdefault((state, "a tab: grey, not locked" if tab else keep if keep and n in can else text, n in can), (name, its[n][0]))
        if n in can and not tab and not keep:
            takes.append(n)
    if takes:
        bad(name, "grey and selectable: %s" % [(n, plain(its[n][1])) for n in takes])
    if first in grey and first in takes:
        bad(name, "the page opens with a grey one selected (%d)" % first)
    if first >= len(its) or first >= 0 and first not in can:
        bad(name, "the page opens with item %d selected, no button" % first)
    # (the name page has one field; PAGE_ERW is a page of the tuning class: a player of another one gets the tab "Gegner")
    if state != P.PAGE_NAME and not (state == P.PAGE_ERW and g.u32(g.gp + 0x10) != 5):
        graph = {}
        for n in can:
            graph[n] = set()
            for key in ("up", "down"):
                sel(g, menu, n)
                to = nav(g, menu, key)
                if g.u32(menu + 0x140) != state:
                    bad(name, "%s from %d left the page" % (key, n))
                    return
                now = PL.items(g, menu)                     # (some pages change their items with the selection)
                if to < 0 or to >= len(now) or now[to][0] not in M.SELECTABLE:
                    bad(name, "%s from %d leads to %d, no button" % (key, n, to))
                    continue
                graph[n].add(to)
                if len(can) > 1 and to == n and state not in SCROLL and len({round(spot(g, menu, k)[1]) for k in can}) > 1:
                    bad(name, "%s from %d stays there" % (key, n))
        outs = [n for n in can if plain(its[n][1]) in WAY_OUT]
        for out in outs[-1:]:
            reach, more = {out}, True
            while more:
                add = {n for n, to in graph.items() if to & reach} - reach
                reach |= add
                more = bool(add)
            for n in sorted(set(graph) - reach):                  # left and right move from a button too
                for key in ("left", "right") if its[n][0] == 1 else ():
                    if n not in reach:
                        sel(g, menu, n)
                        C.press(g, key)
                        if g.u32(menu + 0x140) == state and sel(g, menu) in reach:
                            reach.add(n)
            if state in (P.PAGE_LV, P.PAGE_CHL, P.PAGE_WK):                  # (down goes through all groups of the list: challenge_levels.py, challenge_saved.py)
                reach |= set(range(P.CHL_ROWS))
            if set(graph) - reach:
                bad(name, "no way to %s from %s" % (plain(its[out][1]), sorted(set(graph) - reach)))
    # the mouse on every grey item that is no button, and a click there
    for n in grey:
        if n in can:
            continue
        x, y = spot(g, menu, n)
        for dx in (0, 12):
            g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, (400 + x + dx) * 0.86, (y + 20) * 0.88))
            time.sleep(0.09)
            if sel(g, menu) == n:
                bad(name, "the mouse selects the grey item %d" % n)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 4.0, 4.0))
    time.sleep(0.06)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    g.write(menu + 0x150, struct.pack("<f", 1e-6))
    if first >= 0:
        sel(g, menu, first)
    print("ok    page %02X  %-44s %2d selectable, %2d grey" % (state, name, len(can), len(grey)), flush=True)


def start(g, name, item, above, field, locked, free):
    """The start button of the page shown, for a locked choice and an open one; selected while the choice changes to a locked one."""
    def types():
        return [t for t, _ in M.stable_items(g, g.menu)]

    def enter(n):
        g.write(g.menu + 0x148, struct.pack("<i", n))
        g.write(C.O.MENU_INJ + 4 * C.O.KEYS["select"], struct.pack("<f", 1.0))
        time.sleep(0.5)
        return g.menu_state(), g.init_count()
    M.put(g, field, free)
    time.sleep(0.4)
    before = g.menu_state(), g.init_count()
    sel(g, g.menu, item)
    time.sleep(0.2)
    open_ = types()[item], sel(g, g.menu)
    M.put(g, field, locked)
    time.sleep(0.4)
    now = types()[item], sel(g, g.menu)
    if open_ != (1, item):
        bad(name, "the start button of an open one: %r" % (open_,))
    if now != (1, item):
        bad(name, "locked while selected: %r" % (now,))
    g.shot(os.path.join(OUT, "start_%s.png" % name))
    if enter(item) != before:
        bad(name, "Enter on the locked start button does something")
    g.write(C.O.MENU_INJ + 4 * C.O.KEYS["select"], struct.pack("<f", 0.0))
    M.put(g, field, free)                                     # open again while selected: a button that works
    time.sleep(0.3)
    if (types()[item], sel(g, g.menu), g.u32(C.km_field("km_gheld", M.EXE))) != (1, item, 0):
        bad(name, "open again while selected: %r" % ((types()[item], sel(g, g.menu)),))
    M.put(g, field, locked)
    time.sleep(0.3)
    away, back = nav(g, g.menu, "up"), None
    time.sleep(0.3)
    back = nav(g, g.menu, "down")
    if types()[item] != 0 or away >= item or back == item or above is not None and away != above:
        bad(name, "left: type %d, up %d, down %d" % (types()[item], away, back))
    print("ok    the start button of the %s page: open %r, locked %r" % (name, open_, now))


def part_locked(g):
    """A new player's menu."""
    C.set_i32(g, C.UNLOCKED, 0)
    C.set_i32(g, P.UNLOCK_MARK, 0)
    C.set_i32(g, 0xFD0C, 0)
    for step in (P.TOUR_STEP, P.TOUR_DONE, P.TOUR_PEND):
        C.set_i32(g, step, 0)
    g.write(C.km_field("km_tseen", M.EXE), struct.pack("<i", 1))
    shots = lambda n: g.shot(os.path.join(OUT, "locked_%s.png" % n))
    for name, number in (("main menu", 0), ("game mode", P.PAGE_MODE), ("class", P.PAGE_CLASS)):
        M.page(g, "new player: " + name, number)
        shots(name.replace(" ", "_"))
    M.put(g, 0x10, 0)
    for mode in (0, 1):
        M.put(g, 0x1C, mode)
        for track in (3, 4, 7):
            M.put(g, 0x20, track)
            M.page(g, "new player: mode %d, track %d" % (mode, track), 7, 1.0)
            shots("track%d_%d" % (mode, track))
        start(g, "track", 1, 0, 0x20, 4, 3)
    M.put(g, 0x1C, 1)
    for champ in range(4):
        M.put(g, 0x24, champ)
        M.page(g, "new player: championship %d" % champ, P.PAGE_CHAMP, 1.0)
        shots("champ%d" % champ)
    for k, n in enumerate((4, 5, 6, 7)):
        M.put(g, 0x38 + 4 * k, n)
        if champ == 3:
            start(g, "championship", P.CHAMP_ITEM_START, None, 0x24, 3, 2)
    M.put(g, 0x24, 0)
    M.page(g, "new player: an own championship of locked tracks", P.PAGE_CHAMP, 1.0)
    shots("champ_own")
    for number in (P.PAGE_HS, 0x18, 3, 5):
        M.page(g, "new player: page %d" % number, number, 1.0)
    g.page(0)
    g.page(P.PAGE_MODE)
    F.press(g, P.MODE_ITEM_CH)
    M.look(g, "new player: the levels", P.PAGE_LV)
    shots("levels")


def pick(g, item):
    """Selected first, Enter some frames later, as a player does (both in one frame is no button that was selected before)."""
    sel(g, g.menu, item)
    time.sleep(0.1)
    F.press(g, item, wait=0.5)


def part_held(g):
    """"Speichern" on the three tabs that have it."""
    import challenge_tabs as TB
    C.MOUSE_EXE = M.EXE                          # (real_press looks up an address in the exe that runs)
    count = lambda: os.path.getsize(os.path.join(T.GAME, P.STR_CHL_FILE)) // len(D.entry(*D.SAVED[0]))
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    F.press(g, P.MODE_ITEM_CH)
    time.sleep(0.5)
    for tab, page, item, n in ((P.CH_TAB_LEVEL, P.PAGE_LV, P.CHL_ITEM_DELETE, "level"), (P.CH_TAB_DAILY, P.PAGE_WK, P.CHL_ITEM_DELETE, "daily"),
                               (P.CH_TAB_RANDOM, P.PAGE_CH, P.CH_ITEM_SAVE, "random")):
        TB.to_tab(g, tab)
        time.sleep(0.4)
        now = lambda: (g.menu_state(), sel(g, g.menu), count(), g.init_count())
        had, races = count(), g.init_count()
        sel(g, g.menu, item)
        g.shot(os.path.join(OUT, "held_%s_0.png" % n))
        pick(g, item)
        want = (page, item, had + 1, races)
        if now() != want or not is_grey(M.stable_items(g, g.menu)[item][1]):
            bad(n, "saved: %r instead of %r" % (now(), want))
        g.shot(os.path.join(OUT, "held_%s_1.png" % n))
        F.press(g, item, wait=0.5)
        g.write(C.O.MENU_INJ + 4, struct.pack("<f", 0.0))
        if now() != want:
            bad(n, "Enter again: %r" % (now(),))
        x, y = spot(g, g.menu, item)
        point = lambda dx=0.0, dy=20: (g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, (400 + x + dx) * 0.86, (y + dy) * 0.88)), time.sleep(0.15))
        point()
        over = sel(g, g.menu)
        TB.real_press(g, "mouse")
        time.sleep(0.6)
        if over != item or now() != want:
            bad(n, "a click on it: %r, %r" % (over, now()))
        point(dy=-60)                                              # the mouse leaves it and comes back
        gone = sel(g, g.menu), M.stable_items(g, g.menu)[item][0]
        point()
        TB.real_press(g, "mouse")
        time.sleep(0.5)
        if gone[0] == item or gone[1] != 0 or now()[1] == item or now()[2:] != want[2:]:
            bad(n, "the mouse left it and came back: %r, %r" % (gone, now()))
        drawn = g.u32(P.CH_SEED0), g.u32(P.CH_PRESET)              # a click beside everything takes nothing (once: offer -1)
        g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 340.0, 40.0))
        time.sleep(0.2)
        TB.real_press(g, "mouse")
        time.sleep(0.3)
        if (g.u32(P.CH_SEED0), g.u32(P.CH_PRESET)) != drawn or now()[2:] != want[2:]:
            bad(n, "a click beside everything: %r" % (now(),))
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        g.write(g.menu + 0x150, struct.pack("<f", 1e-6))
        look(g, "saved, " + n, page)                               # (the keys from every item)
        other = P.CH_TAB_LIST
        TB.to_tab(g, other)
        if tab != P.CH_TAB_RANDOM:                                 # (Zufall draws a new one)
            TB.to_tab(g, tab)
            time.sleep(0.4)
            if sel(g, g.menu) == item or M.stable_items(g, g.menu)[item][0] != 0:
                bad(n, "opened again: %r" % (now(),))
        # with the keys: another one saved, left, back
        if tab == P.CH_TAB_RANDOM:
            TB.to_tab(g, tab)
            time.sleep(0.4)
            pick(g, item)
            first, way = sel(g, g.menu), []
            for key in ("left", "right", "up", "down", "right", "left"):
                (C.press(g, key) if key in ("left", "right") else nav(g, g.menu, key))
                time.sleep(0.2)
                way.append(sel(g, g.menu))
            if first != item or way[0] != P.CH_ITEM_SEED or item in way:
                bad(n, "the keys after saving: %d, %r" % (first, way))
        print("ok    'Speichern' turned grey: %s, %d saved" % (n, count()), flush=True)


M.look = look
PARTS = dict(M.PARTS, locked=(part_locked,), held=(part_held,))
SCROLL = (P.PAGE_ACH, P.PAGE_LV, P.PAGE_CHL, P.PAGE_WK)       # lists: at their edge the key moves the rows, not the selection
COLUMNS = (P.PAGE_TUNING, P.PAGE_FIGL, P.PAGE_ITML)             # the lists of presets: columns, the last rows are not full
TAB_NAMES, WAY_OUT, OUT = set(), set(), "."


def main():
    global OUT
    build, OUT = sys.argv[1:3]
    os.makedirs(OUT, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(M.TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), M.EXE, "60", "--mouse"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    for n, text in gametexts.read(build).items():
        if P.TXT_TAB0 <= n < P.TXT_TAB0 + 4 or P.TXT_CH_TAB <= n < P.TXT_CH_TAB + 4 or P.TXT_MODE_PLAYERS_OFF <= n < P.TXT_MODE_PLAYERS_OFF + 2:
            TAB_NAMES.add(plain(text))
        if n == P.TXT_BACK:
            WAY_OUT.add(plain(text))
    print("tabs %s, way out %s" % (sorted(TAB_NAMES), sorted(WAY_OUT)))
    try:
        for part in sys.argv[3:] or list(PARTS):
            for run in PARTS[part]:
                T.restore()
                with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                    for e in D.SAVED:
                        f.write(D.entry(*e))
                g = G.Game(M.EXE)
                try:
                    run(g)
                finally:
                    g.kill()
                    time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        T.restore()
    with open(os.path.join(OUT, "grey_%s.txt" % "_".join(sys.argv[3:] or ["all"])), "w", encoding="utf-8") as f:
        for (state, text, on), (name, typ) in sorted(seen.items()):
            f.write("page %02X  %-6s type %d  %s   (%s)\n" % (state, "FOCUS" if on else "-", typ, text, name))
    if len(sys.argv) < 4 or "menu" in sys.argv[3:]:
        for what in KEEP.values():
            if what not in {text for _, text, on in seen if on}:
                bad("the exceptions", "not seen: " + what)
    for x in faults + M.faults:
        print("FAULT", x)
    print("RESULT", "FAIL (%d)" % len(faults + M.faults) if faults or M.faults else "ok")
    sys.exit(1 if faults or M.faults else 0)


if __name__ == "__main__":
    main()
