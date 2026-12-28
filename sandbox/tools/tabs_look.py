"""Pictures of every row of tabs of the menus (1.14, issue #45) in a sandbox game: Rennmodus (one player, two), the settings (Tuning,
Gegner, Items, Strecke), the challenges (Level, Täglich, Zufall, Gespeicherte). No keyboard, focus or mouse.
usage: tabs_look.py <build dir> <out dir> [mode] [settings] [challenges] [gaps]     (a build with "_en" in its name: MHK2_GAME=game_en)

gaps: no pictures; checks that the gaps between the tabs of every row are the same.

Each picture's name says the open tab and the selection: ..._on the tab itself, ..._off another item.
A build from before the tabs of Rennmodus has the picker there; the pictures get the same names.
"""
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F
import challenge_levels as L
import challenge_tabs as TB
import challenge_two as W
import classtest as C

P = W.P


def select(g, item):
    g.write(g.menu + 0x150, struct.pack("<f", 1e-6))                   # (no mouse holds the selection)
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.2)


def both(g, name, tab, other):
    for what, item in (("on", tab), ("off", other)):
        select(g, item)
        W.shot(g, "%s_%s" % (name, what))


def mode(g):
    for n in (0, 1):
        F.players(g, n)
        g.page(0)
        time.sleep(0.3)
        g.page(P.PAGE_MODE)
        time.sleep(0.5)
        tabs = getattr(P, "MODE_ITEM_TAB2", None)
        both(g, "mode_%d" % (n + 1), tabs if n and tabs else P.MODE_ITEM_PLAYERS, P.MODE_ITEM_CH)


def settings(g):
    C.set_i32(g, 0x10, 5)
    for k, (page, name) in enumerate(((P.PAGE_ERW, "tuning"), (P.PAGE_OPP, "gegner"), (P.PAGE_ITEMS, "items"), (P.PAGE_RESET, "strecke"))):
        g.page(page)
        time.sleep(0.6)
        both(g, "settings_" + name, P.TAB_ITEM0[page] + k, 0)
    C.set_i32(g, 0x10, 3)                                              # another class: without "Tuning"
    g.page(P.PAGE_OPP)
    time.sleep(0.6)
    both(g, "settings_three", P.TAB_ITEM0[P.PAGE_OPP] + 1, 0)


def challenges(g):
    for tab, name in ((P.CH_TAB_LEVEL, "level"), (P.CH_TAB_DAILY, "daily"), (P.CH_TAB_RANDOM, "random"), (P.CH_TAB_LIST, "saved")):
        TB.to_tab(g, tab)
        if tab == P.CH_TAB_LEVEL:
            L.goto(g, 3)
        base = TB.tab0(g)
        both(g, "challenges_" + name, base + tab, P.CHL_ITEM_NEXT if base else P.CH_ITEM_NEXT)


def gaps(g):
    """Every row of tabs: the same gap between any two, around the middle of the page, as the mouse finds their edges."""
    move, off, _, _ = TB.mouse_tools(g)
    C.set_i32(g, 0x10, 5)
    for page, first, count, step, *_ in P.TAB_LOOK:
        if page in (P.PAGE_CH, P.PAGE_LV, P.PAGE_CHL, P.PAGE_WK):
            TB.to_tab(g, {P.PAGE_CH: P.CH_TAB_RANDOM, P.PAGE_WK: P.CH_TAB_DAILY, P.PAGE_LV: P.CH_TAB_LEVEL, P.PAGE_CHL: P.CH_TAB_LIST}[page])
        else:
            g.page(page)
        time.sleep(0.6)
        its, hits = C.items(g, raw=True), {first + k * step: [] for k in range(count)}
        for x in range(20, 680, 2):
            move(float(x), (its[first][1] + 16) * 0.88)
            hits.get(C.sel(g), []).append(x)
        off()
        ends = [(min(v), max(v) + 2) for v in hits.values() if v]
        between = [b[0] - a[1] for a, b in zip(ends, ends[1:])]
        W.check("page %02X: %d tabs, even gaps around the middle" % (page, count), len(ends) == count and max(between) - min(between) <= 4 < min(between)
                and abs(ends[0][0] + ends[-1][1] - 688) <= 8, repr((between, ends)))


if __name__ == "__main__":
    W.PARTS.clear()
    W.PARTS.update(mode=mode, settings=settings, challenges=challenges, gaps=gaps)
    W.main()
