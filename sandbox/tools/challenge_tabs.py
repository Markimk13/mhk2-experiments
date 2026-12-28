"""The tab row of the challenge pages (patch 1.14, issue #35) in a sandbox game, with the test
build's simulated mouse (no keyboard, focus or mouse of the user).

usage: challenge_tabs.py <build dir> <out dir>

<build dir>: a patcher output (German or English texts; the checks read no words). The tool makes a
test build of it with the simulated mouse (prep_class5.py --mouse) in a free game folder, puts the
build's text-20.csv there, writes the list of saved challenges of doc_shots.py, and restores the
fixtures before and after.

Steps (pictures in <out dir>):
1. "Herausforderung" opens page 22h on the tab Täglich: today's daily challenge drawn, the tab
   selected and orange (the others grey).
2. Right / left on the tab row: Täglich -> Zufall -> Gespeicherte (page 23h) -> Täglich, round
   both ways. Each time Zufall is chosen it draws a new challenge; Enter on the active Zufall goes to the choice.
3. Up / down on page 22h: down from the tab Zufall to the choice, the preset, the driver, "Weiter" (Täglich: to the choice of the week), up from the choice to the active tab, up
   from a tab to "Zurück", down from "Zurück" to the active tab; right on "Weiter" goes round
   its row to "Seed eingeben".
4. The list page: down from the tab to the entry chosen, up from the first
   entry to the tab, up from the tab to "Zurück", down from "Zurück" to the tab; "Zurück" leads
   to page 4.
5. The mouse: each tab can be hovered on both pages; hovering a tab chooses nothing (no draw, no
   page), a click chooses it (Gespeicherte, then Zufall with a new draw, then Täglich).
6. A race from each tab (Täglich and Zufall with "Weiter", Gespeicherte too), each on
   its challenge, finished on a shortened stretch, then back on the page and the challenge it was started from.
7. The buttons below the challenge: the same places on all three tabs. Q and E from every
   button of every tab, both ways, with today's challenge saved and not saved, and with an empty list: the button stays,
   "Weiter" for "Speichern" / "Löschen" that the new tab does not have, "Seed eingeben" for "Weiter" on an empty list; from a
   tab or a row the tab. "Seed eingeben" from every tab: back and an empty field lead to the same tab with the same challenge,
   a seed to Zufall. A click on every button that opens something.
8. enter, enter0 (an empty list): Enter, Space and the test build's one-shot select on the active tab do what the down key does
   (place, challenge, list, no click sound), also with the mouse resting on the tab; a click there opens the tab again (Zufall: a new
   draw). Enter, Space and the clicks go through the game's own handlers of WM_KEYDOWN and WM_LBUTTONDOWN (real_press).
Only some steps: challenge_tabs.py <build dir> <out dir> stay|pages|empty (step 7, not in the run without a word)|enter|enter0
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import optest as O
import prep_class5 as PC

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
GREY = "<color %s>" % P.CH_TAB_GREY
TAB_LIST_ITEM = P.CHL_ITEM_TAB0 + P.CH_TAB_LIST


def key(g, name):
    if name in ("up", "down"):
        g.write(C.NAV_INJ + 4 * ("up", "down").index(name), struct.pack("<f", 1.0))
    else:
        g.write(O.MENU_INJ + 4 * O.KEYS[name], struct.pack("<f", 1.0))
    time.sleep(0.8)


def tab0(g):
    return P.CHL_ITEM_TAB0 if g.menu_state() in F.LIST_PAGES else 0


def tabs(g):
    """Which tab is shown active (a heading, not grey), from the tab items' texts."""
    its = C.items(g)
    base = tab0(g)
    return [GREY not in its[base + k][2] for k in range(P.CH_TABS)] if len(its) >= base + P.CH_TABS else None


def where(g):
    """(page, selected item, the active tab, day, seed)"""
    t = tabs(g)
    return (g.menu_state(), C.sel(g), t.index(True) if t and t.count(True) == 1 else None,
            g.u32(P.CH_DAY), g.u32(P.CH_SEED0))


def today():
    return int((time.time() + 11644473600) // 86400)


CALL_VA = 0x00884F60                       # the test build's command slot
KB_PTR, KB_KEYDOWN, KB_KEYUP = 0x005E8534, 0x004601F0, 0x00460210      # the game's own WM_KEYDOWN / WM_KEYUP handlers
MOUSE_SET = 0x00460440                      # ... and that of the mouse buttons


def slot(g, func, ecx, *args):
    g.write(CALL_VA + 4, struct.pack("<II%di" % len(args), ecx, len(args), *args))
    g.write(CALL_VA, struct.pack("<I", func))
    t0 = time.time()
    while g.u32(CALL_VA):
        if time.time() - t0 > 30:
            raise SystemExit("the game's frame loop stands still: the call of %08X waits for 30 s" % func)
        time.sleep(0.001)
    return g.u32(CALL_VA + 0x24)


def real_press(g, what, hold=0.1):
    """A press through the game's own input: the patch's reads (tune_pressed) take InputController::Read again in place of the
    test build's one-shot floats, and the game's handler gets the key (a virtual key code) or the left button ("mouse")."""
    data = open(C.MOUSE_EXE, "rb").read()
    at = data.index(bytes.fromhex("D9 EE DA E9 DF E0 F6 C4 40 C3"), PC.MOD_OFF) - 5
    va = 0x400000 + PC.MOD_RVA + at - PC.MOD_OFF
    g.write(va + 1, struct.pack("<i", PC.INPUT_READ - (va + 5)))
    if what == "mouse":
        # up first, one frame long: the game never sets the state of the buttons at its start (it holds what lay in that memory), and
        # without a real mouse over the window the first click was none when "left" happened to be set
        dev = slot(g, P.MOUSE_INSTANCE, 0)
        slot(g, MOUSE_SET, dev, -1, -1, 0)
        slot(g, MOUSE_SET, dev, -1, -1, 1)
        time.sleep(hold)
        slot(g, MOUSE_SET, dev, -1, -1, 0)
    else:
        slot(g, KB_KEYDOWN, g.u32(KB_PTR), what)
        time.sleep(hold)
        slot(g, KB_KEYUP, g.u32(KB_PTR), what)
    time.sleep(0.1)
    g.write(va + 1, data[at + 1:at + 5])


def mouse_tools(g):
    def mouse(x, y):
        g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, x, y))
        time.sleep(0.05)
        return C.sel(g)

    def off():
        """The simulated mouse stops (moved 0): while it moves off every item, the menu clears
        the selection each frame, and the keys would find none."""
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        time.sleep(0.2)

    def tab_spot(k):
        """The picture spot of tab k (0.88 picture pixels per menu unit), found by hovering."""
        base = tab0(g)
        y = (P.CH_Y_TABS + 14) * 0.88
        sel = C.sel(g)
        xs = [x for x in range(40, 660, 4) if mouse(float(x), y) == base + k]
        off()
        g.write(g.menu + 0x148, struct.pack("<i", sel))     # the selection from before the scan
        return (sum(xs) / len(xs), y) if xs else None

    def click():
        real_press(g, "mouse")
        time.sleep(0.8)
    return mouse, off, tab_spot, click


def race(g, out, name, start_item, want_seed):
    """Start the race with start_item, check it is the challenge of want_seed, finish it on a
    shortened stretch and go back to the main menu."""
    track, st, share, char, values = F.python_draw(g, want_seed)
    page = g.menu_state()
    n0 = g.init_count()
    press(g, start_item, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.5)
    check("%s: the race starts" % name, g.init_count() != n0)
    drawn = F.settings_of(g)
    check("%s: the race is the challenge of seed %d" % (name, want_seed),
          (drawn["track"], drawn["char"], drawn["values"]) == (track, char, values)
          and abs(f32(g, P.CH_START) - st) < 1e-6, repr(drawn))
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    cm = g.u32(0x5E8520)
    t0 = time.time()
    while f32(g, cm + 0x20) <= 0.0 and time.time() - t0 < 60:
        time.sleep(0.05)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    time.sleep(0.5)
    g.shot(os.path.join(out, "6_race_%s.png" % name))
    ok, _ = F.finish_state(g)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    check("%s: the stretch is finished" % name, ok)
    if ok:
        g.select(0)                              # the result list
        time.sleep(1.0)
        check("%s: back on the page and the challenge it was started from" % name, F.leave(g) == (page, True), repr(where(g)))
        g.shot(os.path.join(out, "6_back_%s.png" % name))
        F.to_main(g)
    check("%s: 'Zurück': the challenge off" % name, i32(g, P.CH_ACTIVE) == 0)


def open_page(g, let_go=True):
    if let_go:
        g.write(g.menu + 0x150, struct.pack("<f", 1e-6))        # as in to_tab: a mouse moved before holds the selection for 3 s
    g.page(0)
    time.sleep(0.3)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    press(g, P.MODE_ITEM_CH)


SEED, MID, NEXT, BACK = P.CH_BTN_SEED, P.CH_BTN_MIDDLE, P.CH_BTN_NEXT, P.CH_BTN_BACK
NAMES = ("Seed eingeben", "Speichern / Löschen", "Weiter", "Zurück")


def first(g):
    return P.CHL_ITEM_SEED if g.menu_state() in F.LIST_PAGES else P.CH_ITEM_SEED


def tap(g, bits):
    g.write(P.REP_INJ, struct.pack("<I", bits))
    time.sleep(0.06)
    g.write(P.REP_INJ, struct.pack("<I", 0))
    time.sleep(0.3)


def put(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.12)


def to_entry(g, n):
    """Entry n (from 0, the oldest) of Gespeicherte by the keys, from the row chosen; its row is selected."""
    put(g, g.u32(P.CHL_SEL) - g.u32(P.CHL_TOP))
    for _ in range(40):
        d = n - g.u32(P.CHL_SEL)
        if not d:
            return
        key(g, ("right" if d > 0 else "left") if n // P.CHL_ROWS != g.u32(P.CHL_SEL) // P.CHL_ROWS else "down" if d > 0 else "up")
    raise SystemExit("FAIL entry %d of the list: %r" % (n, where(g)))


def to_tab(g, tab):
    """The tab by Enter on its name; from another page through page 4."""
    g.write(g.menu + 0x150, struct.pack("<f", 1e-6))            # a mouse moved before lets go (it is shown for 3 s)
    time.sleep(0.05)
    pages = (P.PAGE_CH, *F.LIST_PAGES)
    for _ in range(4):                                          # (a press can fall into the page change)
        if g.menu_state() not in pages:
            g.page(P.PAGE_MODE)
            time.sleep(0.3)
            F.players(g, 0)
            press(g, P.MODE_ITEM_CH, wait=0.35)
        if g.menu_state() in pages:
            if where(g)[2] == tab:                              # (Enter on the active tab goes down)
                press(g, tab0(g) + (tab + 1) % P.CH_TABS, wait=0.35)
            press(g, tab0(g) + tab, wait=0.35)
            if where(g)[1:3] == (tab0(g) + tab, tab):
                return
    raise SystemExit("FAIL tab %d does not open: %r" % (tab, where(g)))


def places(g):
    its, n = C.items(g, raw=True), first(g)
    return [(C.item_x(g, k), round(its[k][1])) for k in range(n, n + 4)]


def stays(g, out, what):
    """Q and E from every button of every tab. The list may be empty, today's challenge saved."""
    for tab in range(P.CH_TABS):
        for way, bit in ((1, 1 << 9), (-1, 1 << 8)):
            for button in (SEED, MID, NEXT, BACK, None, "row"):
                to_tab(g, tab)
                if button == "row" and (tab != P.CH_TAB_LIST or not g.u32(P.CHL_COUNT)):
                    continue
                if isinstance(button, int):
                    if C.items(g, raw=True)[first(g) + button][0] != 1:
                        continue                                  # (saved already: a label)
                    put(g, first(g) + button)
                elif button == "row":
                    to_entry(g, 0)
                before = where(g)
                tap(g, bit)
                now, to = where(g), (tab + way) % P.CH_TABS
                want = button
                if button == MID and (P.CH_TAB_LIST in (tab, to) or C.items(g, raw=True)[first(g) + MID][0] != 1):
                    want = NEXT
                if want == NEXT and to == P.CH_TAB_LIST and not g.u32(P.CHL_COUNT):
                    want = SEED
                item = first(g) + want if isinstance(want, int) else tab0(g) + to
                drawn = {P.CH_TAB_LEVEL: g.u32(P.CH_LEVEL) == 1 and now[4] == P.CH_LEVELS[0][0], P.CH_TAB_DAILY: now[4] == P.challenge_daily_seed(today()), P.CH_TAB_RANDOM: now[3] == 0 and now[4] != before[4],
                         P.CH_TAB_LIST: not g.u32(P.CHL_COUNT) or g.u32(P.CHL_SEL) == i32(g, P.CH_SAVED) == g.u32(P.CHL_COUNT) - 1}[to]
                time.sleep(0.12)
                check("%s: tab %d, %s on %s: tab %d, item %d" % (what, tab, "E" if way > 0 else "Q", NAMES[button] if isinstance(button, int) else button or "the tab", to, item),
                      now[:3] == ({P.CH_TAB_LIST: P.PAGE_CHL, P.CH_TAB_LEVEL: P.PAGE_LV, P.CH_TAB_DAILY: P.PAGE_WK}.get(to, P.PAGE_CH), item, to) and drawn and where(g) == now, "%r, %r" % (now, where(g)))
                if way > 0:
                    g.shot(os.path.join(out, "7_%s_%d_%s.png" % (what.split()[0], to, "tab" if button is None else button)))


def seed_page(g, out, what):
    """"Seed eingeben" on every tab: back, an empty field, a seed."""
    for tab in range(P.CH_TABS):
        for how in ("back", "empty", "seed"):
            to_tab(g, tab)
            row = tab == P.CH_TAB_LIST and g.u32(P.CHL_COUNT) > 1
            if row:
                to_entry(g, 1)
            before = where(g)
            press(g, first(g) + SEED, wait=0.5)
            check("%s: tab %d: 'Seed eingeben' opens the name page" % (what, tab), g.menu_state() == P.PAGE_NAME, "%02X" % g.menu_state())
            if how == "seed":
                raw = b"341 720"
                n = len(raw)
                s = bytearray(g.read(g.menu + 0x17C, 0x1C))
                s[4:5 + n] = raw + b"\0"                      # (behind a race old bytes lie there)
                struct.pack_into("<II", s, 0x14, len(raw), 15)
                g.write(g.menu + 0x17C, bytes(s))
                g.write(g.menu + 0x174, struct.pack("<i", len(raw)))
            press(g, 0, key=0 if how == "back" else 1, wait=0.5)
            now = where(g)
            if how == "seed":
                check("%s: tab %d: a seed: Zufall with it, 'Weiter' selected" % (what, tab),
                      now == (P.PAGE_CH, P.CH_ITEM_NEXT, P.CH_TAB_RANDOM, 0, 341720), repr(now))
            else:
                check("%s: tab %d, %s: the same tab and challenge, 'Seed eingeben' selected" % (what, tab, how),
                      now == (before[0], first(g) + SEED) + before[2:] and i32(g, P.CH_ACTIVE) == 1 and (not row or g.u32(P.CHL_SEL) == 1), "%r -> %r" % (before, now))
                key(g, "right")
                check("... right: the next button (or the one behind the label)", C.sel(g) in (first(g) + MID, first(g) + NEXT) and where(g)[4] == before[4], repr(where(g)))


def clicks(g, out, what):
    mouse, off, _, click = mouse_tools(g)

    def spot(k):
        x, y = places(g)[k]
        return (400 + x) * 0.86, (y + 23) * 0.88
    for tab in range(P.CH_TABS):
        for button, page in ((SEED, P.PAGE_NAME), (BACK, P.PAGE_MODE)) + (((MID, P.PAGE_CONF),) if tab == P.CH_TAB_LIST and g.u32(P.CHL_COUNT) else ()):
            off()
            to_tab(g, tab)
            mouse(*spot(button))
            end = time.time() + 1.5                                  # a busy PC draws the next picture late
            while C.sel(g) != first(g) + button and time.time() < end:
                time.sleep(0.05)
            # the menu clears the selection for a moment in each frame while the mouse moves: a read can fall into it (-1)
            seen = [C.sel(g) for _ in range(400) if not time.sleep(0.001)]
            n = seen.count(first(g) + button)
            check("%s: tab %d: the mouse finds %s" % (what, tab, NAMES[button]), n > 300 and n + seen.count(-1) == len(seen),
                  "%d of %d reads, %d none; %r" % (n, len(seen), seen.count(-1), where(g)))
            g.shot(os.path.join(out, "7_hover_%d_%d.png" % (tab, button)))
            click()
            check("... a click: page %02X" % page, g.menu_state() == page, "%02X" % g.menu_state())
        off()
        to_tab(g, tab)
        if tab in (P.CH_TAB_LEVEL, P.CH_TAB_RANDOM) and C.items(g, raw=True)[first(g) + MID][0] == 1:       # the mouse on "Speichern", E: never "Löschen"
            mouse(*spot(MID))
            time.sleep(0.2)
            g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))            # it rests there, still shown
            tap(g, 1 << (8 if tab == P.CH_TAB_LEVEL else 9))
            time.sleep(0.6)
            check("%s: the mouse on Speichern, to Gespeicherte: not on Löschen" % what,
                  where(g)[:2] == (P.PAGE_CHL, P.CHL_ITEM_NEXT if g.u32(P.CHL_COUNT) else P.CHL_ITEM_SEED), repr(where(g)))
    off()


def buttons(g, out):
    """Step 7 with the saved challenges there are; then with today's saved too."""
    at = []
    for tab in range(P.CH_TABS):
        to_tab(g, tab)
        at.append(places(g))
    check("the four buttons in the same places on all tabs", all(p == at[0] for p in at) and [x for x, _ in at[0][:3]] == list(P.CH_X_BOTTOM), repr(at))
    stays(g, out, "list")
    to_tab(g, P.CH_TAB_DAILY)
    item = F.on_page(g, P.CH_ITEM_SAVE)
    if C.items(g, raw=True)[item][0] == 1:
        press(g, item)
        check("saved: 'Gespeichert' still selected", C.sel(g) == item)
    stays(g, out, "saved")


def pages(g, out):
    seed_page(g, out, "list")
    clicks(g, out, "list")


def empty_list(g, out):
    to_tab(g, P.CH_TAB_LIST)
    check("an empty list", g.u32(P.CHL_COUNT) == 0, "%d" % g.u32(P.CHL_COUNT))
    g.shot(os.path.join(out, "8_empty.png"))
    key(g, "down")
    check("empty: down from the tab: Seed eingeben", C.sel(g) == P.CHL_ITEM_SEED, repr(where(g)))
    for item in (P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT):
        press(g, item)
        check("empty: Enter on item %d: nothing" % item, (g.menu_state(), g.u32(P.CHL_COUNT)) == (P.PAGE_CHL, 0), repr(where(g)))
    key(g, "up")
    check("empty: up from a button: the tab", C.sel(g) == TAB_LIST_ITEM, repr(where(g)))
    stays(g, out, "empty")
    seed_page(g, out, "empty")
    # one entry
    to_tab(g, P.CH_TAB_RANDOM)
    press(g, P.CH_ITEM_SAVE)
    to_tab(g, P.CH_TAB_LIST)
    g.shot(os.path.join(out, "8_one.png"))
    for _ in range(4):
        key(g, "down")
    check("one entry: down four times (the preset, the driver, the entry): Weiter", (g.u32(P.CHL_COUNT), C.sel(g)) == (1, P.CHL_ITEM_NEXT), repr(where(g)))
    key(g, "left")
    press(g, P.CHL_ITEM_DELETE)
    press(g, P.CONF_ITEM_YES)
    check("the only entry deleted: the empty list, Seed eingeben selected", (g.menu_state(), g.u32(P.CHL_COUNT), C.sel(g)) == (P.PAGE_CHL, 0, P.CHL_ITEM_SEED), repr(where(g)))


def state(g):
    """Where the menu stands once it is at rest: the same in three reads, an item selected (while the mouse is shown the menu clears
    the selection for a moment in each frame, and a busy PC draws the next picture late)."""
    end, last, same = time.time() + 3.0, None, 0
    while time.time() < end and same < 3:
        now = where(g) + (g.u32(P.CHL_TOP), g.u32(P.CHL_SEL), i32(g, P.CH_ACTIVE))
        if now[1] >= 0:
            same = same + 1 if now == last else 0
            last = now
        time.sleep(0.03)
    return last or now


def enter(g, out, what="list"):
    """Enter on the active tab = the down key (1.14): the same place, challenge and sounds; a click on it opens the tab again."""
    mouse, off, tab_spot, click = mouse_tools(g)
    sounds = lambda: (g.u32(P.CLK_N), g.u32(P.CLK_OWN))
    off()
    for tab in range(P.CH_TABS):
        to_tab(g, tab)
        name = "%s: tab %d" % (what, tab)
        before, n0 = state(g), sounds()
        key(g, "down")
        down, n1 = state(g), sounds()
        want = P.CHL_ITEM_DRIVER if tab == P.CH_TAB_LEVEL else P.LV_ITEM_LIST if tab == P.CH_TAB_DAILY else P.CH_ITEM_ROW0 if tab == P.CH_TAB_RANDOM else P.CHL_ITEM_PRESET if g.u32(P.CHL_COUNT) else P.CHL_ITEM_SEED
        check("%s: down: item %d, no click sound" % (name, want), down[1] == want and n1 == n0, "%r -> %r" % (before, down))
        for how, code in (("one-shot select", None), ("Enter", 0x0D), ("Space", 0x20)):
            put(g, tab0(g) + tab)
            check("... on the tab again", state(g)[:5] == before[:5], repr(state(g)))
            n0 = sounds()
            if code:
                real_press(g, code, 0.5)
            else:
                press(g, tab0(g) + tab, wait=0.6)
            check("%s: %s as down" % (name, how), state(g) == down and sounds() == n0, "%r, down %r; %r %r" % (state(g), down, n0, sounds()))
        g.shot(os.path.join(out, "9_%s_%d_enter.png" % (what, tab)))
        # the mouse rests on the tab, still shown; then hidden (3 s after its last move)
        put(g, tab0(g) + tab)
        at = tab_spot(tab)
        for wait, shown in ((0.2, "shown"), (3.4, "hidden")):
            mouse(*at)
            time.sleep(0.2)
            g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
            time.sleep(wait)
            check("%s: the mouse rests on the tab (%s)" % (name, shown), C.sel(g) == tab0(g) + tab and (f32(g, g.menu + 0x150) > 0) == (shown == "shown"),
                  "%r %.2f" % (where(g), f32(g, g.menu + 0x150)))
            real_press(g, 0x0D)
            time.sleep(0.8)
            check("%s: ... Enter as down, and it stays there" % name, state(g) == down, repr(state(g)))
            # a click there: the tab again, Zufall with a new draw
            mouse(*at)
            time.sleep(0.2)
            g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
            time.sleep(wait)
            old = state(g)
            click()
            now = state(g)
            check("%s: a click on it (mouse %s): the tab%s" % (name, shown, ", a new draw" if tab == P.CH_TAB_RANDOM else ""),
                  now[:4] == before[:4] and (now[4] != old[4]) == (tab == P.CH_TAB_RANDOM), "%r -> %r" % (old, now))
            down = down[:4] + now[4:5] + down[5:]
        off()
        # Enter on another tab, under the mouse: opens it
        spot = tab_spot((tab + 1) % P.CH_TABS)
        mouse(*spot)
        time.sleep(0.2)
        g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
        time.sleep(0.2)
        real_press(g, 0x0D)
        time.sleep(0.5)
        check("%s: Enter on the next tab under the mouse: opens it" % name, state(g)[1:3] == (tab0(g) + (tab + 1) % P.CH_TABS, (tab + 1) % P.CH_TABS), repr(where(g)))
        off()
    if g.u32(P.CHL_COUNT) > P.CHL_ROWS or what == "list":
        # another entry chosen, then its tab from "Zurück" and below it: the entry stays
        got = []
        for how in ("down", "enter"):
            to_tab(g, P.CH_TAB_LIST)
            to_entry(g, 5)
            put(g, P.CHL_ITEM_BACK)
            key(g, "down")
            old = state(g)
            key(g, "down") if how == "down" else real_press(g, 0x0D)
            time.sleep(0.5)
            got.append((old, state(g)))
        check("list: the tab, Enter as down: the preset, the same entry", all(old[5:7] == new[5:7] == (0, 5) and new[1] == P.CHL_ITEM_PRESET for old, new in got), repr(got))


def run(g, out):
    mouse, off, tab_spot, click = mouse_tools(g)
    off()
    day = today()
    # 1. the page opens on Level; right: Täglich
    open_page(g)
    level = (P.PAGE_LV, P.CHL_ITEM_TAB0 + P.CH_TAB_LEVEL, P.CH_TAB_LEVEL, 0, P.CH_LEVELS[0][0])
    check("'Herausforderung' opens the tab Level, selected, level 1 drawn", where(g) == level and g.u32(P.CH_LEVEL) == 1, repr(where(g)))
    xs = [C.item_x(g, P.CHL_ITEM_TAB0 + n) for n in range(P.CH_TABS)]
    key(g, "right")
    F.show(g, "the challenge page")
    g.shot(os.path.join(out, "1_open.png"))
    check("right: page 32h, the tab Täglich, selected, today's challenge drawn",
          where(g) == (P.PAGE_WK, P.CHL_ITEM_TAB0 + P.CH_TAB_DAILY, P.CH_TAB_DAILY, day, P.challenge_daily_seed(day))
          and i32(g, P.CH_ACTIVE) == 1, repr(where(g)))
    check("the tabs side by side at CH_Y_TABS, in the same places as on Level, then Seed eingeben, Speichern, Weiter, Zurück",
          xs == sorted(xs) and all(abs(C.item_x(g, P.CHL_ITEM_TAB0 + n) - x) < 1 for n, x in enumerate(xs))
          and [round(y) for _, y, _ in C.items(g, raw=True)[P.CHL_ITEM_TAB0:P.CHL_ITEM_TAB0 + P.CH_TABS]] == [P.CH_Y_TABS] * P.CH_TABS
          and [t for t, _, _ in C.items(g, raw=True)[P.CHL_ITEM_SEED:P.CHL_ITEM_TAB0 + P.CH_TABS]] == [1] * (P.CH_TABS + 4), repr(C.items(g, raw=True)[P.CHL_ITEM_SEED:P.CHL_ITEM_TAB0 + P.CH_TABS]))
    # 2. right / left on the tab row
    key(g, "right")
    a = where(g)
    check("right: Zufall, a random draw, the tab selected", a[:4] == (P.PAGE_CH, P.CH_ITEM_RANDOM, P.CH_TAB_RANDOM, 0),
          repr(a))
    g.shot(os.path.join(out, "2_random.png"))
    key(g, "right")
    check("right: Gespeicherte, the list page, its tab selected",
          where(g)[:3] == (P.PAGE_CHL, TAB_LIST_ITEM, P.CH_TAB_LIST), repr(where(g)))
    g.shot(os.path.join(out, "2_list.png"))
    key(g, "right")
    check("right on Gespeicherte: round to Level", where(g) == level, repr(where(g)))
    key(g, "left")
    check("left on Level: round to Gespeicherte", where(g)[:3] == (P.PAGE_CHL, TAB_LIST_ITEM, P.CH_TAB_LIST),
          repr(where(g)))
    key(g, "left")
    b = where(g)
    check("left: Zufall with a new draw", b[:4] == (P.PAGE_CH, P.CH_ITEM_RANDOM, P.CH_TAB_RANDOM, 0) and b[4] != a[4],
          "%r after %r" % (b, a))
    key(g, "left")
    key(g, "right")
    c = where(g)
    check("left, right: Zufall again, again a new draw", c[:4] == b[:4] and c[4] not in (a[4], b[4]), repr(c))
    press(g, P.CH_ITEM_RANDOM)
    d = where(g)
    check("Enter on the active tab Zufall: the row of the preset, the same draw", d == (P.PAGE_CH, P.CH_ITEM_ROW0) + c[2:], repr(d))
    key(g, "up")
    # 3. up / down on page 22h
    key(g, "down")
    check("down from the tab: the preset", C.sel(g) == P.CH_ITEM_ROW0, repr(where(g)))
    key(g, "up")
    check("up from it: the active tab (Zufall)", C.sel(g) == P.CH_ITEM_RANDOM, repr(where(g)))
    key(g, "up")
    check("up from the tab: Zurück", C.sel(g) == P.CH_ITEM_BACK, repr(where(g)))
    key(g, "down")
    check("down from Zurück: the active tab", C.sel(g) == P.CH_ITEM_RANDOM and where(g)[4] == d[4], repr(where(g)))
    for _ in range(4):
        key(g, "down")
    check("down four times: the preset, the driver, the choice, Weiter", C.sel(g) == P.CH_ITEM_NEXT, repr(where(g)))
    key(g, "right")
    check("right on Weiter: round to Seed eingeben, no draw", C.sel(g) == P.CH_ITEM_SEED and where(g)[4] == d[4],
          repr(where(g)))
    press(g, P.CH_ITEM_SAVE)
    check("Speichern on the Zufall tab: saved, 'Gespeichert' selected, still the Zufall tab",
          i32(g, P.CH_SAVED) >= 0 and where(g)[:3] == (P.PAGE_CH, P.CH_ITEM_SAVE, P.CH_TAB_RANDOM), repr(where(g)))
    # 4. the list page
    press(g, P.CH_ITEM_LIST, wait=1.0)
    n = len(D.SAVED) + 1
    check("Gespeicherte: the list page, its tab selected, the newest entry (the one just saved) drawn",
          where(g)[:3] == (P.PAGE_CHL, TAB_LIST_ITEM, P.CH_TAB_LIST) and g.u32(P.CHL_COUNT) == n
          and g.u32(P.CH_SEED0) == d[4], repr(where(g)))
    at = lambda: (C.sel(g), g.u32(P.CHL_TOP), g.u32(P.CHL_SEL))
    last = (n - 1) // P.CHL_ROWS * P.CHL_ROWS
    key(g, "down")
    check("down: the preset", at() == (P.CHL_ITEM_PRESET, last, n - 1), repr(at()))
    key(g, "down")
    check("down: the driver", at() == (P.CHL_ITEM_DRIVER, last, n - 1), repr(at()))
    key(g, "down")
    check("down: the entry chosen", at() == (n - 1 - last, last, n - 1), repr(at()))
    for _ in range(n - last):
        key(g, "up")
    check("up past the first row of the group: the last row of the group before", at() == (P.CHL_ROWS - 1, last - P.CHL_ROWS, last - 1), repr(at()))
    key(g, "down")
    check("down: the next group again", at() == (0, last, last), repr(at()))
    to_entry(g, 0)
    way = []
    for _ in range(4):
        key(g, "up")
        way.append(C.sel(g))
    check("up from the first entry: the driver, the preset, the tab, Zurück", way == [P.CHL_ITEM_DRIVER, P.CHL_ITEM_PRESET, TAB_LIST_ITEM, P.CHL_ITEM_BACK] and at()[1:] == (0, 0), repr(way))
    put(g, TAB_LIST_ITEM)
    steps = 0
    while steps < 30:
        key(g, "down")
        steps += 1
        if C.sel(g) == TAB_LIST_ITEM:
            break
    check("down on: the preset, the driver, all entries, Weiter, Zurück, then the tab (%d steps)" % steps, C.sel(g) == TAB_LIST_ITEM and steps == 2 + n + 2 + 1 and g.u32(P.CHL_SEL) == n - 1, repr(where(g)))
    press(g, P.CHL_ITEM_BACK)
    check("Zurück on the list page: page 4, Herausforderung selected, the challenge off",
          (g.menu_state(), C.sel(g), i32(g, P.CH_ACTIVE)) == (P.PAGE_MODE, P.MODE_ITEM_CH, 0), repr(where(g)))
    # 5. the mouse
    press(g, P.MODE_ITEM_CH)
    key(g, "right")
    key(g, "right")
    spots = [tab_spot(k) for k in range(P.CH_TABS)]
    check("page 22h: every tab can be hovered", all(spots), repr(spots))
    if all(spots):
        before = where(g)
        mouse(*spots[P.CH_TAB_DAILY])
        time.sleep(0.4)
        check("hovering Täglich selects it and chooses nothing", where(g) == (P.PAGE_CH, P.CH_ITEM_DAILY) + before[2:],
              repr(where(g)))
        g.shot(os.path.join(out, "5_hover.png"))
        mouse(*spots[P.CH_TAB_LIST])
        click()
        end = time.time() + 1.5                                          # a busy PC opens the page late
        while g.menu_state() != P.PAGE_CHL and time.time() < end:
            time.sleep(0.05)
        check("a click on Gespeicherte: the list page", where(g)[0::2][:2] == (P.PAGE_CHL, P.CH_TAB_LIST), repr(where(g)))
        off()
        spots = [tab_spot(k) for k in range(P.CH_TABS)]
        check("page 23h: every tab can be hovered", all(spots), repr(spots))
        if all(spots):
            seed = g.u32(P.CH_SEED0)
            mouse(*spots[P.CH_TAB_RANDOM])
            click()
            e = where(g)
            check("a click on Zufall: page 22h, a new draw", e[0] == P.PAGE_CH and e[2:4] == (P.CH_TAB_RANDOM, 0)
                  and e[4] != seed, repr(e))
            mouse(*spots[P.CH_TAB_RANDOM])
            click()
            check("a second click on Zufall: another draw", where(g)[4] != e[4], repr(where(g)))
            mouse(*spots[P.CH_TAB_DAILY])
            click()
            check("a click on Täglich: today's challenge", where(g)[2:] == (P.CH_TAB_DAILY, day, P.challenge_daily_seed(day)),
                  repr(where(g)))
        off()
    # 6. a race from each tab
    open_page(g)
    key(g, "right")
    race(g, out, "daily", P.CHL_ITEM_NEXT, P.challenge_daily_seed(day))
    open_page(g)
    key(g, "right")
    key(g, "right")
    race(g, out, "random", P.CH_ITEM_NEXT, g.u32(P.CH_SEED0))
    open_page(g)
    key(g, "left")
    check("left on Level: the list page", g.menu_state() == P.PAGE_CHL)
    to_entry(g, 1)                               # the second entry
    seed = g.u32(P.CH_SEED0)
    check("the second entry drawn", g.u32(P.CHL_SEL) == 1, repr(where(g)))
    race(g, out, "saved", P.CHL_ITEM_NEXT, seed)


def main():
    build, out, what = sys.argv[1], sys.argv[2], (sys.argv[3:] + [""])[0]
    os.makedirs(out, exist_ok=True)
    exe = C.MOUSE_EXE
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"),
                    os.path.join(build, "MHK2-XXL.exe"), exe, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_tabs")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
        for e in () if what in ("empty", "enter0") else D.SAVED:
            f.write(D.entry(*e))
    g = G.Game(exe)
    try:
        {"": run, "stay": buttons, "pages": pages, "empty": empty_list, "enter": enter, "enter0": lambda g, out: enter(g, out, "empty")}[what](g, out)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_tabs", texts)
        os.remove(texts + ".bak_tabs")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith("daily-") or f.startswith("chal-"):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
