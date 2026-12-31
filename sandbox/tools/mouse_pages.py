"""The menu pages of the patch with a simulated mouse, the keys Q and E, and where the arrow keys lead (1.14, #41), in test
builds without keys, focus or mouse of the user. Belongs in sandbox/tools/.

usage: mouse_pages.py <out dir> mouse|rest|rest_more|keys|ways|own|buttons [page hex ...]
  mouse  (ghost_mouse.exe) every page opened with the mouse beside its items (nothing selected) and by clicks: the names and
         texts beside the items must be there at once, not only when the mouse comes over a row; clicks through the tabs
  rest   (ghost_mouse.exe) the mouse rests on an item, shown for 3 s: left, right, Q and E win at once, and the item under it
         does not take the selection back; the mouse takes over when it moves again, and stays shown after a click
  rest_more  (ghost_mouse.exe) a click right after such a key hits the item under the mouse, as a click without it (main menu, tabs);
         after up / down it is for the item selected, as in the game; the name page and the pause page with a resting mouse
  keys   Q and E on the four tabs and on the four of the challenges: the tab before, the next one, round; held: once; from
         a row the cursor goes to the tab, a button ("Zufall", "Standardwerte", "Weiter") stays selected
  ways   every item of every page (or of those given), every arrow key: while there is an item that way, the key must lead that
         way, not back. Left and right on a button stay in its line, round its ends; from a button alone in its line they lead to the
         next line of two or more (left up, right down first: next_line). Prints each key that does not
  own    the same on the three edit pages with an own preset: five buttons in place of three
  buttons  the three edit pages with a built-in preset (two buttons above, one in the middle below) and an own one (five), the keys among
         them, a picture of each selected"""
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_tabs as TB   # noqa: E402
import classtest as C   # noqa: E402
import doc_shots as D   # noqa: E402
import ghosttest as T   # noqa: E402
import own_slots as S   # noqa: E402

P = C.P
check = S.check
OPEN = lambda: {"Tuning": P.PAGE_TUNING, "Kart": P.PAGE_KART, "Tab Tuning": P.PAGE_ERW, "Tab Gegner": P.PAGE_OPP, "Tab Items": P.PAGE_ITEMS,
                "Tab Reset": P.PAGE_RESET, "Liste Fahrer": P.PAGE_FIGL, "Fahrer": P.PAGE_CHARS, "Liste Items": P.PAGE_ITML,
                "Items": P.PAGE_ITEMD, "Varianten": P.PAGE_VARS, "Einstellungen": 1, "Herausforderung": P.PAGE_CH,
                "Gespeicherte": P.PAGE_CHL, "Level": P.PAGE_LV, "Woche": P.PAGE_WK, "Meisterschaft": C.PAGE_CHAMP, "Statistik": P.PAGE_STATS, "Erfolge": P.PAGE_ACH, "Klassen": P.PAGE_CLASS}


def ready(g):
    C.set_i32(g, 0x10, 5)
    C.set_i32(g, C.UNLOCKED, 5)
    g.write(g.gp + P.TOUR_MARK, struct.pack("<4I", P.TOUR_MAGIC, P.TOUR_STEPS, P.TOUR_DONE_ALL, 0))
    for kind in ("figl", "itml"):
        L = S.List(kind)
        L.fill(g, 0, list(L.preset_values(5)), b"Mix")
    g.write(P.ITEMX_SEL, struct.pack("<i", 5))
    g.page(C.PAGE_CHAMP)                      # (the first visit sets the defaults)
    time.sleep(0.6)
    C.set_i32(g, P.PERCHAR_VALUE, 1)
    C.set_i32(g, P.ITEM_PERITEM_VALUE, 1)


def places(g):
    """(type, x, y) of the page's items."""
    begin, end = struct.unpack("<II", g.read(g.menu + 0x134, 8))
    raw = g.read(begin, end - begin)
    return [struct.unpack_from("<i", raw, k) + struct.unpack_from("<ff", raw, k + 0x24) for k in range(0, len(raw), 0x54)]


def mouse(g, out, pages):
    move, click, _, _, _ = C.mouse_tools(g)

    def to(item):
        _, x, y = places(g)[item]
        return move((400 + x) * 0.86, (y + 23) * 0.88)

    def names(what):
        """What is there right after the page change, against what stands there once each kind of row was under the mouse."""
        early, sel = S.texts(g), C.sel(g)
        shown = [n for n, (t, _, _) in enumerate(places(g)) if t in (1, 3)]
        for item in shown[:1] + shown[-1:] + shown[:1]:
            to(item)
            time.sleep(0.12)
        move(4.0, 4.0)
        time.sleep(0.15)
        late = S.texts(g)
        missing = [(n, x) for n, x in enumerate(late) if x and not early[n]]
        check("%s (item %d selected): every name there at once" % (what, sel), missing, [])
        g.shot(os.path.join(out, "mouse_%s.png" % "".join(c for c in what if c.isalnum())))
    move(4.0, 4.0)
    for name, page in OPEN().items():
        g.page(page)
        time.sleep(0.35)
        if page == P.PAGE_CHL:                                  # a jump past the tabs has drawn no challenge yet: a player always comes
            to(0)                                               # from a tab, with one drawn
            time.sleep(0.2)
            move(4.0, 4.0)
            g.page(P.PAGE_CH)
            time.sleep(0.35)
            g.page(page)
            time.sleep(0.35)
        check("%s: nothing selected" % name, C.sel(g), -1)
        names(name)
    g.page(P.PAGE_OPP)
    time.sleep(0.4)
    for k in (P.TAB_ITEMS, P.TAB_RESET, P.TAB_TUNE, P.TAB_OPP):
        to(C.tab_item(g, k))
        click()
        check("a click on tab %d" % k, g.menu_state(), tuple(P.TAB_ITEM0)[k])
        names("click on tab %d" % k)
    # through the list to the table and back, as in the video
    for tab, button, page, edit, table, back in ((P.PAGE_OPP, P.OPP_ITEM_CHARS, P.PAGE_FIGL, P.FIGL_ITEM_EDIT, P.PAGE_CHARS, P.CHARS_ITEM_SAVE + 4),
                                                 (P.PAGE_ITEMS, P.ITEMS_ITEM_LIST, P.PAGE_ITML, P.ITML_ITEM_EDIT, P.PAGE_ITEMD, P.ITEMD_ITEM_SAVE + 4),
                                                 (P.PAGE_ERW, P.ERW_ITEM_LIST, P.PAGE_TUNING, P.PICK_ITEM_EDIT, P.PAGE_KART, P.EDIT_ITEM_BACK)):
        g.page(tab)
        time.sleep(0.4)
        for item, want in ((button, page), (edit, table), (back, page)):
            to(item)
            click()
            check("page %Xh: a click on item %d" % (tab, item), g.menu_state(), want)
            names("%Xh to %Xh" % (tab, want))
        random = {P.PAGE_FIGL: P.FIGL_ITEM_RANDOM, P.PAGE_ITML: P.ITML_ITEM_RANDOM, P.PAGE_TUNING: P.PICK_ITEM_RANDOM}[page]
        to(random)
        click()
        check("page %Xh: a click on Zufall stays" % page, g.menu_state(), page)
        to({P.PAGE_FIGL: P.FIGL_ITEM_BACK, P.PAGE_ITML: P.ITML_ITEM_BACK, P.PAGE_TUNING: P.PICK_ITEM_BACK}[page])
        click()
        check("page %Xh: a click on Zurück: the tab" % page, g.menu_state(), tab)
        names("back on %Xh" % tab)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))


def resting(g):
    """hover(item): the mouse moves onto the item and rests there; shown(): it still counts; state(): the page and the item selected."""
    move, _, _, _, _ = C.mouse_tools(g)
    shown = lambda: struct.unpack("<f", g.read(g.menu + 0x150, 4))[0] > 0
    state = lambda: (g.menu_state(), C.sel(g))

    def hover(item):
        _, x, y = places(g)[item]
        move((400 + x) * 0.86, (y + 23) * 0.88)
        g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
        time.sleep(0.08)
        return C.sel(g) == item and shown()
    return hover, shown, state


def rest_key(g, key):
    """One press: left, right (one-shot), up, down (Navigate's), Q, E (held for a moment)."""
    if key in "QE":
        g.write(P.REP_INJ, struct.pack("<I", 1 << (8 + "QE".index(key))))
        time.sleep(0.06)
        g.write(P.REP_INJ, struct.pack("<I", 0))
    elif key in ("up", "down"):
        g.write(C.NAV_INJ + 4 * ("up", "down").index(key), struct.pack("<f", 1.0))
    else:
        g.write(C.O.MENU_INJ + 4 * C.O.KEYS[key], struct.pack("<f", 1.0))
    time.sleep(0.15)


GAME_PAGES = {"Hauptmenü": 0, "Rennmodus": P.PAGE_MODE, "Fahrerwahl": P.PAGE_CHARACTER, "Strecke": 7, "Bestzeiten": P.PAGE_HS}


def rest(g, out, pages):
    _, off, _, click = TB.mouse_tools(g)
    hover, shown, state = resting(g)
    for name, page in {**OPEN(), **GAME_PAGES}.items():
        if pages and page not in pages:
            continue
        open_page(g, page)
        time.sleep(0.4)
        wrong, seen = [], 0
        for k, n in enumerate([k for k, (t, _, _) in enumerate(places(g)) if t == 1]):
            for key in ("left", "right", "Q", "E")[:4 if k % 6 == 0 else 2]:
                if g.menu_state() != page:
                    open_page(g, page)
                    time.sleep(0.3)
                if n >= len(places(g)) or places(g)[n][0] != 1 or not hover(n):          # (covered by another text, or grey by now)
                    continue
                seen += 1
                rest_key(g, key)
                after = state()
                time.sleep(0.15)
                if shown() or state() != after:
                    wrong.append((n, key, after, state(), shown()))
        check("%s (%Xh): a key wins over the resting mouse (%d tried)" % (name, page, seen), (wrong, seen > 0), ([], True))
    if pages:
        return off()
    # an arrow away from the page's tab and back, the mouse on another tab all the time; then the mouse moves
    for page in (P.PAGE_LV, P.PAGE_CHL, P.PAGE_CH):
        open_page(g, page)
        time.sleep(0.4)
        base, here = TB.tab0(g), C.sel(g)
        for other, key in ((here - 1, "right"), (here + 1, "left")):
            if not base <= other < base + P.CH_TABS or not hover(other):
                continue
            rest_key(g, key)
            time.sleep(0.2)
            check("%Xh: %s from tab %d leads back to the open one" % (page, key, other - base), state(), (page, here))
            check("... the mouse moves again: its tab is selected", hover(other), True)
    # a click is no key: the mouse stays shown
    open_page(g, P.PAGE_CH)
    time.sleep(0.4)
    check("the mouse on the tab Level", hover(TB.tab0(g) + P.CH_TAB_LEVEL), True)
    click()
    check("a click there", (g.menu_state(), shown()), (P.PAGE_LV, True))
    off()


def rest_more(g, out, pages):
    import pause_look as PL
    import preset_names as PN
    _, off, _, click = TB.mouse_tools(g)
    hover, shown, state = resting(g)
    for name, page, items in (("main menu", 0, None), ("Rennmodus", P.PAGE_MODE, None), ("Erweitert", P.PAGE_OPP, [P.TAB_ITEM0[P.PAGE_OPP] + k for k in range(P.TABS_N)])):
        g.page(page)
        time.sleep(0.4)
        items = items or [k for k, (t, _, _) in enumerate(places(g)) if t == 1][:-1]           # (the last one leaves the game)
        for n in items:
            to = []
            for key in (None, "left", "right"):
                g.page(page)
                time.sleep(0.3)
                there = hover(n)
                if key:
                    rest_key(g, key)
                click()
                to.append((there, g.menu_state()))
            check("%s, item %d: a click right after a key as one without it" % (name, n), to[1:], to[:1] * 2)
    g.page(1)                                                   # up / down, then a click without a move: the item selected, as in the game
    time.sleep(0.4)
    buttons = [k for k, (t, _, _) in enumerate(places(g)) if t == 1]
    ok = hover(buttons[-1])
    rest_key(g, "up")
    now = state()
    check("settings: up from the mouse's button", (ok, now[0], now[1] < buttons[-1], shown()), (True, 1, True, False))
    # the name page: up / down, left / right with the mouse on "Weiter"
    K = PN.Lists("figl")
    K.fill(g, 0, 1, b"Test")
    g.page(K.page)
    check("Umbenennen opens the name page", PN.rename_page(g, K, 0), True)
    ok = hover(0)
    for key in ("left", "right", "up", "down"):
        rest_key(g, key)
        ok &= g.menu_state() == P.PAGE_NAME and places(g)[C.sel(g)][0] in (1, 3)
        time.sleep(0.1)
    check("name page: the keys keep a selection there", ok, True)
    g.shot(os.path.join(out, "rest_name.png"))
    C.press(g, "back")
    check("name page: Esc leads back", g.menu_state() != P.PAGE_NAME, True)
    off()
    # the pause page: the mouse selects, up / down win (the one-shot left / right do not reach its volumes, which are muted anyway)
    g.start_time_trial(2, 0, 0)
    time.sleep(2.0)
    menu, page = PL.pause(g)
    C.G.Game.menu = property(lambda self: menu)                 # (a race has a menu of its own)
    can = [k for k, (t, _, _) in enumerate(places(g)) if t in (1, 3)]
    rows = {n: hover(n) for n in can}
    check("pause page: the mouse selects each item", rows, {n: True for n in can})
    for n in can:
        hover(n)
        rest_key(g, "down")
        time.sleep(0.2)
        check("pause page: down from %d" % n, C.sel(g), can[(can.index(n) + 1) % len(can)])
    g.shot(os.path.join(out, "rest_pause.png"))
    off()


def tap(g, bits, t=0.06):
    g.write(P.REP_INJ, struct.pack("<I", bits))
    time.sleep(t)
    g.write(P.REP_INJ, struct.pack("<I", 0))
    time.sleep(0.35)


def keys(g, out, pages):
    q, e = 1 << 8, 1 << 9
    tabs = tuple(P.TAB_ITEM0)
    at = lambda: (tabs.index(g.menu_state()) if g.menu_state() in tabs else None, C.sel(g))
    want = lambda k: (k, C.tab_item(g, k))
    g.page(P.PAGE_OPP)
    time.sleep(0.4)
    for cls, there in ((5, (0, 1, 2, 3)), (2, (1, 2, 3))):
        C.set_i32(g, 0x10, cls)
        g.page(P.PAGE_OPP)
        time.sleep(0.4)
        g.write(g.menu + 0x148, struct.pack("<i", 0))              # from a row, not the tab
        n = there.index(1)
        for key, way in ((e, 1),) * 5 + ((q, -1),) * 6:
            n = (n + way) % len(there)
            tap(g, key)
            check("class %d, %s: tab %d" % (cls, "E" if way > 0 else "Q", there[n]), at(), want(there[n]))
        g.shot(os.path.join(out, "keys_%d.png" % cls))
    # the buttons stay
    NEXT = {k: P.TAB_NEXT[page] for k, page in enumerate(tabs)}
    for cls, there in ((5, (0, 1, 2, 3)), (2, (1, 2, 3))):
        C.set_i32(g, 0x10, cls)
        for name, item in (("Zufall", lambda k: C.tab_item(g, P.TAB_RANDOM)), ("Standardwerte", lambda k: C.tab_item(g, P.TAB_STD)), ("Weiter", NEXT.get)):
            g.page(P.PAGE_OPP)
            time.sleep(0.4)
            g.write(g.menu + 0x148, struct.pack("<i", item(1)))
            time.sleep(0.1)
            n = there.index(1)
            for key, way in ((e, 1),) * (len(there) + 1) + ((q, -1),) * (len(there) + 2):
                n = (n + way) % len(there)
                tap(g, key)
                check("class %d, %s on %s: it stays, tab %d" % (cls, "E" if way > 0 else "Q", name, there[n]), at(), (there[n], item(there[n])))
            time.sleep(0.4)
            check("class %d, %s: still there" % (cls, name), at(), (there[n], item(there[n])))
            g.shot(os.path.join(out, "keys_%d_%s.png" % (cls, name)))
        g.write(C.NAV_INJ, struct.pack("<f", 1.0))          # up
        time.sleep(0.3)
        check("class %d, up from Weiter: Zufall" % cls, C.sel(g), C.tab_item(g, P.TAB_RANDOM))
    g.page(P.PAGE_OPP)
    time.sleep(0.4)
    before = at()
    tap(g, q | e)
    check("both at once: nothing", at(), before)
    g.page(P.PAGE_OPP)
    time.sleep(0.4)
    tap(g, e, 1.2)
    check("E held: one tab only", at(), want(P.TAB_ITEMS))
    g.page(P.PAGE_FIGL)
    time.sleep(0.4)
    tap(g, e)
    check("on a page without tabs: nothing", g.menu_state(), P.PAGE_FIGL)
    C.press(g, "back")
    check("... and it is not kept for later", g.menu_state(), P.PAGE_OPP)
    # the challenges
    g.page(P.PAGE_CH)
    time.sleep(0.6)
    where = lambda: (g.menu_state(), C.sel(g))
    ways = [(P.PAGE_LV, P.CHL_ITEM_TAB0 + P.CH_TAB_LEVEL), (P.PAGE_WK, P.CHL_ITEM_TAB0 + P.CH_TAB_DAILY), (P.PAGE_CH, P.CH_TAB_RANDOM), (P.PAGE_CHL, P.CHL_ITEM_TAB0 + P.CH_TAB_LIST)]
    n = [k for k, x in enumerate(ways) if x == where()] or [0]
    n = n[0]
    for key, way in ((e, 1),) * 5 + ((q, -1),) * 6:
        n = (n + way) % len(ways)
        tap(g, key)
        time.sleep(0.2)
        check("challenges, %s to %d" % ("E" if way > 0 else "Q", n), where(), ways[n])
        g.shot(os.path.join(out, "keys_ch%d.png" % n))


EDITS = (P.PAGE_KART, P.PAGE_CHARS, P.PAGE_ITEMD)
TAB_PAGES = tuple(P.TAB_ITEM0)


def own(g, out, pages):
    """ways on the three edit pages with an own preset (five buttons)."""
    for page, save in zip(EDITS, (P.EDIT_ITEM_SAVE, P.CHARS_ITEM_SAVE, P.ITEMD_ITEM_SAVE)):
        g.page(page)
        time.sleep(0.4)
        C.press(g, "select", item=save)                 # a copy in the first free slot, its name as it is
        C.press(g, "back")
        time.sleep(0.3)
    ways(g, out, pages or EDITS, True)


def buttons(g, out, pages):
    """The buttons of the edit pages: with a built-in preset two and one in the middle below them, with an own one five (user, 2026-12-23)."""
    for page, save, name in zip(EDITS, (P.EDIT_ITEM_SAVE, P.CHARS_ITEM_SAVE, P.ITEMD_ITEM_SAVE), ("Kart", "Fahrer", "Items")):
        for base, want in (("built-in", 3), ("own", 5)):
            g.page(page)
            time.sleep(0.4)
            if want == 5:                                # a copy in the first free slot
                C.press(g, "select", item=save)
                C.press(g, "back")
                time.sleep(0.4)
            check("%s, %s preset: the page is there" % (name, base), g.menu_state(), page)
            check("%s, %s preset: its buttons' places" % (name, base), C.edit_button_places(g, save), C.EDIT_PLACES[want])
            its = places(g)
            shown = [n for n in range(5) if its[save + n][0] == 1]
            for n in shown:
                g.write(g.menu + 0x148, struct.pack("<i", save + n))
                time.sleep(0.4)
                g.shot(os.path.join(out, "buttons_%s_%d_%d.png" % (name, want, n)))
            if want == 3:
                for n, way, to in ((0, "right", 4), (4, "right", 0), (0, "left", 4), (4, "left", 0), (0, "down", 3), (4, "down", 3),
                                   (3, "up", 0), (3, "left", 0), (3, "right", 4)):
                    g.write(g.menu + 0x148, struct.pack("<i", save + n))
                    time.sleep(0.1)
                    if way in ("up", "down"):
                        g.write(C.NAV_INJ + 4 * ("up", "down").index(way), struct.pack("<f", 1.0))
                    else:
                        g.write(C.O.MENU_INJ + 4 * C.O.KEYS[way], struct.pack("<f", 1.0))
                    time.sleep(0.25)
                    check("%s, built-in preset: button %d, %s: button %d" % (name, n, way, to), (g.menu_state(), C.sel(g)), (page, save + to))
            for n in (0, 6):                             # with the explanation of a row above them
                g.write(g.menu + 0x148, struct.pack("<i", n))
                time.sleep(0.4)
                g.shot(os.path.join(out, "buttons_%s_%d_row%d.png" % (name, want, n)))


def next_line(items, n, way):
    """Where left and right lead from a button alone in its line (user, 2026-12-23): the first button of the line above, the last
    one of the line below, of the other line when that one is missing or has a single button; else it stays."""
    rows = {}
    for k, (t, x, y) in enumerate(items):
        if t == 1 and y >= P.GRID_Y_BUTTONS:
            rows.setdefault(round(y), []).append((x, k))
    ys, y = sorted(rows), round(items[n][2])
    above, below = ys[:ys.index(y)][-1:], ys[ys.index(y) + 1:][:1]
    for row in (above + below if way == "left" else below + above):
        if len(rows[row]) > 1:
            return (min if way == "left" else max)(rows[row])[1]
    return n


def open_page(g, page):
    """The page as a player opens it: a tab of the challenges by its name (opened straight, the page would not know that its tab is open)."""
    tab = {P.PAGE_CH: P.CH_TAB_RANDOM, P.PAGE_CHL: P.CH_TAB_LIST, P.PAGE_LV: P.CH_TAB_LEVEL, P.PAGE_WK: P.CH_TAB_DAILY}.get(page)
    if tab is None:
        g.page(page)
    else:
        TB.to_tab(g, tab)


def ways(g, out, pages, own=False):
    for name, page in OPEN().items():
        if pages and page not in pages:
            continue
        open_page(g, page)
        time.sleep(0.4)
        items, wrong = places(g), []
        if own and page in EDITS:
            check("%s: an own preset, five buttons" % name, sum(t == 1 and y >= P.GRID_Y_BUTTONS for t, _, y in items), 5)
        shown = [n for n, (t, _, _) in enumerate(items) if t in (1, 3)]
        g.shot(os.path.join(out, "ways_%X.png" % page))
        for n in list(shown):
            t, x, y = items[n]
            cell = t == 1 and page in P.GRID_BACK and n < P.GRID_BACK[page][0]        # (written, not reached by keys: open, left / right its value)
            for way in ("up", "down") + (("left", "right") if t == 1 and not cell else ()):
                that = {"up": lambda m: m[2] < y - 9, "down": lambda m: m[2] > y + 9,
                        "left": lambda m: m[1] < x - 5 and abs(m[2] - y) < 10, "right": lambda m: m[1] > x + 5 and abs(m[2] - y) < 10}[way]
                items = places(g)                                 # ("Speichern" of the challenges comes with a draw)
                shown = [k for k, (kind, _, _) in enumerate(items) if kind in (1, 3)]
                line = [k for k in shown if abs(items[k][2] - y) < 10]
                aside = way in ("left", "right") and y >= P.GRID_Y_BUTTONS and page in EDITS + TAB_PAGES + (P.PAGE_CH, P.PAGE_CHL, P.PAGE_WK)
                if not aside and not any(that(items[k]) for k in shown):
                    continue
                g.write(g.menu + 0x148, struct.pack("<i", n))
                time.sleep(0.05)
                if way in ("up", "down"):
                    g.write(C.NAV_INJ + 4 * ("up", "down").index(way), struct.pack("<f", 1.0))
                else:
                    g.write(C.O.MENU_INJ + 4 * C.O.KEYS[way], struct.pack("<f", 1.0))
                time.sleep(0.16)
                if g.menu_state() != page:                        # (a tab opens its page)
                    if way in ("up", "down"):
                        wrong.append((n, way, "page %X" % g.menu_state()))
                    open_page(g, page)
                    time.sleep(0.4)
                    continue
                now = C.sel(g)
                if now == n and (page, way) in ((P.PAGE_CHL, "down"), (P.PAGE_LV, "down"), (P.PAGE_WK, "down"), (P.PAGE_ACH, "down")):
                    continue                                          # the last row of a list that scrolls
                if page in (P.PAGE_CHL, P.PAGE_LV, P.PAGE_WK) and (n, way, now) in ((0, "up", P.CHL_ROWS - 1), (P.CHL_ROWS - 1, "down", 0)):
                    continue                                          # the group before or behind
                if aside:                                             # in the line, round its ends
                    order = sorted(line, key=lambda k: items[k][1])
                    want = order[(order.index(n) + (1 if way == "right" else -1)) % len(order)] if len(order) > 1 else next_line(items, n, way)
                    if len(order) == 1:
                        print("     %s, item %d alone in its line, %s: item %d" % (name, n, way, now))
                    if now != want:
                        wrong.append((n, way, now))
                elif now == n or not that(items[now]):
                    wrong.append((n, way, now))
        check(("own preset, " if own else "") + "%s (%Xh), %d items: every arrow key goes that way" % (name, page, len(shown)), wrong, [])


def main():
    out, part, pages = sys.argv[1], sys.argv[2], [int(x, 16) for x in sys.argv[3:]]
    os.makedirs(out, exist_ok=True)
    C.restore()
    with open(os.path.join(T.GAME, D.P.STR_CHL_FILE), "wb") as f:        # saved challenges, so the page has its buttons
        for e in D.SAVED:
            f.write(D.entry(*e))
    g = C.G.Game(C.MOUSE_EXE if part in ("mouse", "rest", "rest_more") else C.NEW_EXE)
    try:
        ready(g)
        globals()[part](g, out, pages)
    finally:
        g.kill()
        C.restore()
    print("RESULT", "ok" if not S.FAILS else "%d FAILED" % len(S.FAILS))
    return 1 if S.FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
