"""What Enter does on every row with arrows (pickers, selectors, values) of the menu (1.14, menu rule 29), in a sandbox game without the user's keys, focus or mouse.

usage: enter_test.py <build dir> <out dir> [menu] [tabs] [challenges] [two] [--table]      (default: all, one after the other)

On each page: every arrow item is selected and gets one real press of Enter (TB.real_press). It has to lead to another item of the page, or the row is one
of OWN, whose Enter has an action of its own. chain(): from the open tab of a challenge page, only Enter reaches "Weiter".
--table: only write what happens (for a build before the rule). Writes <out dir>/enter_<part>.txt, one line per row: page, row, what Enter did."""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_tabs as TB
import gametexts
import grey_focus as GF
import menu_markers as M
from mhk2patch.payload import tabs as E

F, C, D, G, P, T = M.F, M.C, M.D, M.G, M.P, M.T
C.MOUSE_EXE = M.EXE
ROLL = 1
ENTER, TABLE = 0x0D, "--table" in sys.argv
lines, faults = [], []
# Enter with an action of its own: it opens the list or the table of the presets, turns the switch or draws new tracks (ROLL: the choice "Zufall" of a championship)
OWN = {P.PAGE_ERW: {E.TABS[0][1]}, P.PAGE_OPP: {E.TABS[1][1]}, P.PAGE_ITEMS: {E.TABS[2][1]},
       P.PAGE_OPTIONS: set(range(P.OPTIONS_ITEM_LANG, P.OPTIONS_ITEM_BACK))}


def sel(g, to=None):
    if to is not None:
        g.write(g.menu + 0x150, struct.pack("<f", 1e-6))
        g.write(g.menu + 0x148, struct.pack("<i", to))
        time.sleep(0.08)
    return C.steady(lambda: struct.unpack("<i", g.read(g.menu + 0x148, 4))[0])


def text(g, n):
    its = M.stable_items(g, g.menu)
    return GF.plain(its[n][1]) if 0 <= n < len(its) else "item %d" % n


def enter(g):
    """One press: (page, item) after it."""
    TB.real_press(g, ENTER, 0.08)
    time.sleep(0.25)
    return g.menu_state(), sel(g)


def rows(g, name, again, only=None):
    """Enter on each row with arrows; again(): the page as it was."""
    again()
    page = g.menu_state()
    for n in [n for n, (typ, _) in enumerate(M.stable_items(g, g.menu)) if typ == 3 and (only is None or n in only)]:
        before = text(g, n)
        sel(g, n)
        at, to = enter(g)
        moved = at == page and to != n
        what = "goes on to: " + text(g, to) if moved else "opens page %02X" % at if at != page else "nothing" if text(g, n) == before else "changes the value: " + text(g, n)
        own = OWN.get(page, ())
        ok = moved or n in own or page == P.PAGE_CHAMP and n == 0 and g.u32(g.gp + 0x24) == ROLL
        lines.append("%-28s %-40s %s" % (name, before[:40], what))
        print("%s  %s" % ("ok  " if ok else "----" if TABLE else "FAIL", lines[-1]), flush=True)
        if not ok:
            faults.append(lines[-1])
        again()


def chain(g, name, first, last, most=8):
    """Only Enter from item `first`: the items passed, up to `last`."""
    sel(g, first)
    page, way = g.menu_state(), [text(g, first)]
    for _ in range(most):
        at, to = enter(g)
        if at != page:
            way.append("page %02X" % at)
            break
        way.append(text(g, to))
        if to == last or to == first:
            break
    ok = at == page and to == last
    lines.append("%-28s only Enter: %s" % (name, " > ".join(way)))
    print("%s  %s" % ("ok  " if ok else "----" if TABLE else "FAIL", lines[-1]), flush=True)
    if not ok:
        faults.append(lines[-1])


def page(g, number, wait=0.5):
    def again():
        g.page(number)
        time.sleep(wait)
    return again


def part_menu(g):
    D.put_stats(g)
    C.set_i32(g, C.UNLOCKED, 5)
    for name, number in (("settings", P.PAGE_OPTIONS), ("driver", P.PAGE_CHARACTER), ("track", 7), ("highscores, time trial", 0x18), ("highscores, championship", 0x1A)):
        rows(g, name, page(g, number))
    M.put(g, 0x10, 2)
    for k in range(3):
        M.put(g, 0x24, k)
        rows(g, "championship %d" % k, lambda: (M.put(g, 0x24, k), page(g, P.PAGE_CHAMP, 0.8)()))
    page(g, P.PAGE_ACH)()
    sel(g, 2)
    at, to = enter(g)
    ok = (at, to) == (P.PAGE_ACH, P.ACH_ITEM_BACK)
    lines.append("%-28s %-40s %s" % ("achievements", "an entry", "goes on to: " + text(g, to) if to != 2 else "nothing"))
    print("%s  %s" % ("ok  " if ok else "----" if TABLE else "FAIL", lines[-1]))
    if not ok:
        faults.append(lines[-1])


def part_tabs(g):
    M.put(g, 0x10, 5)
    for name, number in (("Erweitert: Tuning", P.PAGE_ERW), ("Erweitert: Gegner", P.PAGE_OPP), ("Erweitert: Items", P.PAGE_ITEMS), ("Erweitert: Strecke", P.PAGE_RESET)):
        rows(g, name, page(g, number))
    g.page(P.PAGE_RESET)
    time.sleep(0.5)
    chain(g, "Erweitert: Strecke", P.TAB_ITEM0[P.PAGE_RESET] + P.TAB_RESET, P.TAB_NEXT[P.PAGE_RESET])


def part_challenges(g):
    def tab(k, mode=None):
        def again():
            if mode is not None:
                g.write(g.gp + P.CH_MODE, struct.pack("<I", mode))
            g.page(0)
            time.sleep(0.2)
            F.players(g, 0)
            F.press(g, P.MODE_ITEM_CH, wait=0.5)
            TB.to_tab(g, k)
            time.sleep(0.4)
        return again
    for name, k, mode in (("Level", P.CH_TAB_LEVEL, None), ("Täglich", P.CH_TAB_DAILY, None), ("Zufall, all presets", P.CH_TAB_RANDOM, 0),
                          ("Zufall, offers", P.CH_TAB_RANDOM, P.CH_MODE_OFFERS), ("Gespeicherte", P.CH_TAB_LIST, None)):
        again = tab(k, mode)
        rows(g, name, again)
        chain(g, name, TB.tab0(g) + k, P.CH_ITEM_NEXT if g.menu_state() == P.PAGE_CH else P.CHL_ITEM_NEXT)


def part_two(g):
    for mode, name in ((1, "offers"), (0, "all presets")):
        def again():
            F.put_set(g, offers=bool(mode))
            F.open_two(g)
        rows(g, "two players, " + name, again)
        if mode:
            F.press(g, P.TP_ITEM_OFFER0, wait=0.4)
        chain(g, "two players, " + name, P.TP_ITEM_OFFER0, P.CHL_ITEM_NEXT)

        def rules():
            again()
            F.press(g, P.TP_ITEM_RULES, wait=0.5)
        rows(g, "Regeln, " + name, rules)
        chain(g, "Regeln, " + name, 0, P.TR_ITEM_BACK)


PARTS = {"menu": part_menu, "tabs": part_tabs, "challenges": part_challenges, "two": part_two}


def main():
    args = [a for a in sys.argv[1:] if a != "--table"]
    build, out = args[:2]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), M.EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    try:
        for part in args[2:] or list(PARTS):
            lines.clear()
            T.restore()
            with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                for e in D.SAVED:
                    f.write(D.entry(*e))
            g = G.Game(M.EXE)
            try:
                PARTS[part](g)
            finally:
                g.kill()
                time.sleep(1.0)
                with open(os.path.join(out, "enter_%s.txt" % part), "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
    finally:
        gametexts.restore(kept_texts)
        T.restore()
    for x in faults:
        print("FAULT", x)
    print("RESULT", "table" if TABLE else "FAIL (%d)" % len(faults) if faults else "ok")
    sys.exit(1 if faults and not TABLE else 0)


if __name__ == "__main__":
    main()
