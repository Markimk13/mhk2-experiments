"""Enter on the row of the driver goes to the next entry, as the down key (1.14, issue #45), on every challenge page: Level (open, locked, the
month), Zufall (all presets, offers), Gespeicherte, two players (both turns); on Täglich and a saved daily entry the row is a label.
No keyboard, focus or mouse.
usage: challenge_driver.py <build dir> <out dir> [level] [random] [saved] [two] [winter]     (German or English build)

level, random, saved, two   the down key, then Enter and Space on the row: the same place (two players: "Weiter", past "Regeln"), the same driver, no race, no click sound; Enter while
        the mouse rests on an arrow too; a click on an arrow: the next driver, a click on the text: nothing.
winter  the track's name without a space at its end: read from the game's texts and from every item of the pages that show it, with pictures
        (the race choice, the highscores, Level, Zufall, Gespeicherte, two players).
"""
import os
import struct
import sys
import time

sys.path.insert(0, os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__)))
import challenge_levels as L
import challenge_offers as O
import challenge_two as W

P, C, F, TB, T, check, press = W.P, W.C, W.F, W.TB, W.T, W.check, W.press


def item(g):
    return P.CH_ITEM_ROW0 + 1 if g.menu_state() == P.PAGE_CH else P.CHL_ITEM_DRIVER


def now(g):
    """At rest: the page, the item selected, the player's driver, the races begun, the seed."""
    return TB.state(g)[:2] + (g.u32(g.gp + 0x58), g.init_count(), g.u32(P.CH_SEED0))


def row(g, name, want, enter=None):
    """The row of the driver of the page shown; want: the item that down goes to, enter: the one of Enter (None: the same)."""
    mouse, off, _, click = TB.mouse_tools(g)
    sounds = lambda: (g.u32(P.CLK_N), g.u32(P.CLK_OWN))
    it = item(g)
    off()
    TB.put(g, it)
    old, n0 = now(g), sounds()
    TB.key(g, "down")
    down = now(g)
    check("%s: down: item %d" % (name, want), old[1] == it and down == old[:1] + (want,) + old[2:] and sounds() == n0, "%r -> %r" % (old, down))
    down = down[:1] + (want if enter is None else enter,) + down[2:]       # from here on: after Enter
    # (real presses: the row and the page both read "menu select", and the test build's one-shot is gone after the first read)
    for how, code in (("Enter", 0x0D), ("Space", 0x20)):
        TB.put(g, it)
        n0 = sounds()
        TB.real_press(g, code, 0.5)                                    # (held: it must not press "Weiter" too)
        check("%s: %s goes on" % (name, how), now(g) == down and sounds() == n0, "%r, wanted %r" % (now(g), down))
    W.shot(g, name.replace(" ", "_") + "_enter")
    # the mouse: its arrows (1, 2) and the text (0); their places change with the driver's name
    y = (P.CH_Y_DRIVER + 14) * 0.88

    def scan():
        hits = {}
        for x in range(40, 680, 6):
            mouse(float(x), y)
            s, arrow = struct.unpack("<ii", g.read(g.menu + 0x148, 8))
            if s == it:
                hits.setdefault(arrow, []).append(float(x))
        return hits
    for arrow in range(3):
        hits = scan()
        check("%s: the mouse finds the text and both arrows" % name, set(hits) == {0, 1, 2}, repr({k: (v[0], v[-1]) for k, v in hits.items()}))
        v = hits.get(arrow, [0.0])
        spot = v[len(v) // 2]

        def rest():
            for _ in range(30):                                        # (a busy PC draws the next picture late)
                mouse(spot, y)
                if C.sel(g) == it:
                    break
                time.sleep(0.05)
            g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
            time.sleep(0.2)
        rest()
        TB.real_press(g, 0x0D)
        time.sleep(0.5)
        check("%s: Enter with the mouse on %s: goes on" % (name, ("the text", "the left arrow", "the right arrow")[arrow]), now(g) == down, "%r, wanted %r" % (now(g), down))
        rest()
        click()
        got = now(g)
        char = min(max(down[2] + (0, -1, 1)[arrow], 0), 6)              # (no way on at the ends)
        # (a shorter name can move the arrow away from the resting mouse: then nothing is selected, -1, as in the builds before)
        check("%s: a click there: driver %d, the same page" % (name, char), got[1] in (it, -1) and got[:1] + got[2:] == (down[0], char) + down[3:], repr(got))
        down = down[:2] + (char,) + down[3:]
    off()
    g.write(g.menu + 0x150, struct.pack("<f", 1e-6))                   # (else the mouse holds the selection for 3 s)
    time.sleep(0.2)


def level(g):
    F.put_pick(g, 14, 4)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    L.goto(g, 3)
    row(g, "level", P.LV_ITEM_LIST)
    L.goto(g, 9)
    check("level 9 is locked", L.km(g, "km_lvlock") != 0)
    row(g, "level locked", P.LV_ITEM_LIST)
    check("the list of the month", L.to_list(g, True))
    L.goto(g, 2)
    row(g, "month", P.LV_ITEM_LIST)


def random(g):
    F.put_pick(g, 14, 4)
    TB.to_tab(g, P.CH_TAB_DAILY)
    check("Täglich: the driver is a label", C.items(g, raw=True)[P.CHL_ITEM_DRIVER][0] == 0)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    O.set_mode(g, 0)
    row(g, "random", P.CH_ITEM_MODE)
    O.set_mode(g, 1)
    row(g, "random offers", P.CH_ITEM_MODE)
    O.set_mode(g, 0)


def saved(g):
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 7)
    check("a saved daily entry: the driver is a label", g.u32(P.CH_DAY) != 0 and C.items(g, raw=True)[P.CHL_ITEM_DRIVER][0] == 0)
    TB.to_entry(g, 8)
    check("a random one, the first row of its group", g.u32(P.CH_DAY) == 0 and C.sel(g) == 0)
    row(g, "saved", 0)


def two(g):
    W.fresh(g, (3, 2))
    row(g, "two first", P.TP_ITEM_RULES, W.NEXT)
    W.turn_of(g, 0.0, 2)
    row(g, "two second", P.TP_ITEM_RULES, W.NEXT)


def winter(g):
    texts = []


    def look(name, wanted=True):
        time.sleep(0.3)
        got = [t for t in (C.untag(t) for t in W.texts(g)) if "Winter" in t]
        W.shot(g, "winter_" + name)
        check("%s: 'Winter' without a space behind it" % name, (got or not wanted) and not any("Winter " in t and not t.startswith("Winter  ") and ("Winter ," in t or t.endswith("Winter ")) for t in got), repr(got))
        texts.extend(got)
    T_WINTER = 1
    for page, name in ((7, "race_choice"), (0x17, "highscores")):
        g.write(g.gp + 0x20, struct.pack("<I", T_WINTER))
        g.page(page)
        time.sleep(0.8)
        look(name, page == 7)
        g.page(0)
        time.sleep(0.4)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    n = next(k for k, (seed, _) in enumerate(P.CH_LEVEL_KEYS) if seed // P.CH_TRACK_SEEDS == T_WINTER + 1) + 1
    L.goto(g, n)
    look("level")
    L.to_list(g, True)
    no = L.km(g, "km_lvmonth")
    L.goto(g, next(k for k in range(24) if L.month_key(no, k)[0] // P.CH_TRACK_SEEDS == T_WINTER + 1) + 1)
    look("month")
    L.to_list(g, False)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    import challenge_presets as S
    S.seed_page(g, 290042)                                   # (290041 is in the list already)
    W.shot(g, "winter_random")
    press(g, P.CH_ITEM_SAVE, wait=0.4)
    TB.to_tab(g, P.CH_TAB_LIST)
    look("saved")
    print("  " + " | ".join(sorted(set(texts))))


def main():
    keep = T.restore

    def restore(tour=False):                                           # the first five levels done, 6 open, 7 and on locked
        keep(tour=tour)
        if tour:
            L.put_file(L.FILE, [L.level_entry(k, 1 + k % 3) for k in range(5)])
        elif os.path.exists(L.FILE):
            os.remove(L.FILE)
    T.restore = restore
    W.PARTS.clear()
    W.PARTS.update(level=level, random=random, saved=saved, two=two, winter=winter)
    W.main()


if __name__ == "__main__":
    main()
