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
   both ways. Each time Zufall is chosen it draws a new challenge; Enter on Zufall draws again.
3. Up / down on page 22h: down from a tab to "Speichern", up from there to the active tab, up
   from a tab to "Zurück", down from "Zurück" to the active tab; left on "Speichern" also lands
   on the active tab.
4. The list page: down from the tab to the first entry (the list from its top), up from the first
   entry to the tab, up from the tab to "Zurück", down from "Zurück" to the tab; "Zurück" leads
   to page 4.
5. The mouse: each tab can be hovered on both pages; hovering a tab chooses nothing (no draw, no
   page), a click chooses it (Gespeicherte, then Zufall with a new draw, then Täglich).
6. A race from each tab (Täglich and Zufall with "Weiter", Gespeicherte with "Spielen"), each on
   its challenge, finished on a shortened stretch, then "Hauptmenü".
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import optest as O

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
    return P.CHL_ITEM_TAB0 if g.menu_state() == P.PAGE_CHL else 0


def tabs(g):
    """Which tab is shown active (orange, not grey), from the tab items' texts."""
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
        g.write(O.MENU_INJ + 4 * O.KEYS["select"], struct.pack("<f", 1.0))
        time.sleep(1.0)
    return mouse, off, tab_spot, click


def race(g, out, name, start_item, want_seed):
    """Start the race with start_item, check it is the challenge of want_seed, finish it on a
    shortened stretch and go back to the main menu."""
    track, st, share, char, values = P.challenge_draw(want_seed)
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
        n0 = g.init_count()
        g.select(2)                              # "Hauptmenü"
        g.wait_menu(n0)
        time.sleep(1.0)
    check("%s: back in the main menu, the challenge off" % name, g.menu_state() == 0 and i32(g, P.CH_ACTIVE) == 0,
          "page %02X active %d" % (g.menu_state(), i32(g, P.CH_ACTIVE)))


def open_page(g):
    g.page(0)
    time.sleep(0.3)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    press(g, P.MODE_ITEM_CH)


def run(g, out):
    mouse, off, tab_spot, click = mouse_tools(g)
    off()
    day = today()
    # 1. the page opens on Täglich
    open_page(g)
    F.show(g, "the challenge page")
    g.shot(os.path.join(out, "1_open.png"))
    check("'Herausforderung' opens page 22h on the tab Täglich, selected, today's challenge drawn",
          where(g) == (P.PAGE_CH, P.CH_ITEM_DAILY, P.CH_TAB_DAILY, day, P.challenge_daily_seed(day))
          and i32(g, P.CH_ACTIVE) == 1, repr(where(g)))
    check("the tabs side by side at CH_Y_TABS, then Speichern, Weiter, Zurück",
          [C.item_x(g, n) for n in range(3)] == list(P.CH_X_TABS)
          and [round(y) for _, y, _ in C.items(g)[:3]] == [P.CH_Y_TABS] * 3
          and [t for t, _, _ in C.items(g)[:6]] == [1] * 6, repr(C.items(g)[:6]))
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
    check("right on Gespeicherte: round to Täglich, today's challenge",
          where(g) == (P.PAGE_CH, P.CH_ITEM_DAILY, P.CH_TAB_DAILY, day, P.challenge_daily_seed(day)), repr(where(g)))
    key(g, "left")
    check("left on Täglich: round to Gespeicherte", where(g)[:3] == (P.PAGE_CHL, TAB_LIST_ITEM, P.CH_TAB_LIST),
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
    check("Enter on Zufall: a new draw, the tab stays selected", d[:4] == c[:4] and d[4] != c[4], repr(d))
    # 3. up / down on page 22h
    key(g, "down")
    check("down from the tab: Speichern", C.sel(g) == P.CH_ITEM_SAVE, repr(where(g)))
    key(g, "up")
    check("up from Speichern: the active tab (Zufall)", C.sel(g) == P.CH_ITEM_RANDOM, repr(where(g)))
    key(g, "up")
    check("up from the tab: Zurück", C.sel(g) == P.CH_ITEM_BACK, repr(where(g)))
    key(g, "down")
    check("down from Zurück: the active tab", C.sel(g) == P.CH_ITEM_RANDOM and where(g)[4] == d[4], repr(where(g)))
    key(g, "down")
    key(g, "left")
    check("left on Speichern: the active tab, no draw", C.sel(g) == P.CH_ITEM_RANDOM and where(g)[4] == d[4],
          repr(where(g)))
    press(g, P.CH_ITEM_SAVE)
    check("Speichern on the Zufall tab: saved, Weiter selected, still the Zufall tab",
          i32(g, P.CH_SAVED) >= 0 and where(g)[:3] == (P.PAGE_CH, P.CH_ITEM_NEXT, P.CH_TAB_RANDOM), repr(where(g)))
    # 4. the list page
    press(g, P.CH_ITEM_LIST, wait=1.0)
    n = len(D.SAVED) + 1
    check("Gespeicherte: the list page, its tab selected, the newest entry (the one just saved) drawn",
          where(g)[:3] == (P.PAGE_CHL, TAB_LIST_ITEM, P.CH_TAB_LIST) and g.u32(P.CHL_COUNT) == n
          and g.u32(P.CH_SEED0) == d[4], repr(where(g)))
    for _ in range(2):
        key(g, "down")
    key(g, "up")
    check("down twice, up once: the first entry", (C.sel(g), g.u32(P.CHL_TOP), g.u32(P.CHL_SEL)) == (0, 0, 0),
          repr(where(g)))
    key(g, "up")
    check("up on the first entry: the tab", C.sel(g) == TAB_LIST_ITEM, repr(where(g)))
    key(g, "up")
    check("up from the tab: Zurück", C.sel(g) == P.CHL_ITEM_BACK, repr(where(g)))
    key(g, "down")
    check("down from Zurück: the tab", C.sel(g) == TAB_LIST_ITEM, repr(where(g)))
    for _ in range(P.CHL_ROWS + 2):          # the rows, then two scrolls
        key(g, "down")
    check("down %d times: scrolled, top 2, entry 5" % (P.CHL_ROWS + 2),
          (g.u32(P.CHL_TOP), g.u32(P.CHL_SEL), C.sel(g)) == (2, 5, P.CHL_ROWS - 1), repr(where(g)))
    steps = 0
    while C.sel(g) != TAB_LIST_ITEM and steps < 20:
        key(g, "down")
        steps += 1
    check("down on: the last entries, Spielen, Löschen, Seed eingeben, Zurück, then the tab (%d steps)" % steps,
          C.sel(g) == TAB_LIST_ITEM and steps == (n - 1 - 5) + 4 + 1, repr(where(g)))
    key(g, "down")
    check("down from the tab: the first entry, the list from its top",
          (C.sel(g), g.u32(P.CHL_TOP), g.u32(P.CHL_SEL), g.u32(P.CH_SEED0)) == (0, 0, 0, d[4]), repr(where(g)))
    press(g, P.CHL_ITEM_BACK)
    check("Zurück on the list page: page 4, Herausforderung selected, the challenge off",
          (g.menu_state(), C.sel(g), i32(g, P.CH_ACTIVE)) == (P.PAGE_MODE, P.MODE_ITEM_CH, 0), repr(where(g)))
    # 5. the mouse
    press(g, P.MODE_ITEM_CH)
    spots = [tab_spot(k) for k in range(P.CH_TABS)]
    check("page 22h: every tab can be hovered", all(spots), repr(spots))
    if all(spots):
        before = where(g)
        mouse(*spots[P.CH_TAB_RANDOM])
        time.sleep(0.4)
        check("hovering Zufall selects it and chooses nothing", where(g) == (P.PAGE_CH, P.CH_ITEM_RANDOM) + before[2:],
              repr(where(g)))
        g.shot(os.path.join(out, "5_hover.png"))
        mouse(*spots[P.CH_TAB_LIST])
        click()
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
    race(g, out, "daily", P.CH_ITEM_NEXT, P.challenge_daily_seed(day))
    open_page(g)
    key(g, "right")
    race(g, out, "random", P.CH_ITEM_NEXT, g.u32(P.CH_SEED0))
    open_page(g)
    key(g, "left")
    check("left on Täglich: the list page", g.menu_state() == P.PAGE_CHL)
    key(g, "down")
    key(g, "down")                               # the second entry
    seed = g.u32(P.CH_SEED0)
    check("the second entry drawn", g.u32(P.CHL_SEL) == 1, repr(where(g)))
    race(g, out, "saved", P.CHL_ITEM_PLAY, seed)


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    exe = C.MOUSE_EXE
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"),
                    os.path.join(build, "MHK2-XXL.exe"), exe, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_tabs")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    with open(os.path.join(T.PH, "challenges.dat"), "wb") as f:
        for seed, medal in D.SAVED:
            f.write(D.entry(seed, medal))
    g = G.Game(exe)
    try:
        run(g, out)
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
