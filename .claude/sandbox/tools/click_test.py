"""The click of a button (patch 1.12): "menu select" on a button plays the game's "MENU_click"
once, on the patch's pages as on the game's own, in a sandbox game (no keyboard, focus or mouse).

usage: click_test.py <build dir> <out dir>

<build dir>: a patcher output. The tool makes a test build of it (prep_class5.py, whose
select_peek lets the patch's look at "menu select" see the test's one-shot key) in a free game
folder, puts the build's text-20.csv there, and restores the fixtures before and after.

The game runs muted; the checks count instead: CLK_N counts every find of "MENU_click" or
"MENU_toggle" (the game's and the patch's), CLK_OWN the clicks the patch added.

1. The tuning page (1Dh): "Kart" (a button the patch handles) -> one click, the patch's.
2. "menu back" on the page "Kart": no sound (as in the game).
3. The challenge page (22h): "Zufall" -> one click, the patch's.
4. The settings page (1): "Wählen" (the game's button and handler) -> one click, the game's
   (none added).
5. The settings page: select on the switch "Alles freigeschaltet" (arrows) -> the toggle sound
   only, no click added (a second select puts it back).
"""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import ghostlib as G
import ghosttest as T

P, check = F.P, F.check


def counts(g):
    return g.u32(P.CLK_N), g.u32(P.CLK_OWN)


def pressed(g, item, key=1, wait=0.8):
    """(sounds, clicks added) while one key is pressed on an item of the current page."""
    n0, o0 = counts(g)
    F.press(g, item, key, wait)
    n1, o1 = counts(g)
    return n1 - n0, o1 - o0


def run(g, out):
    # 1. the tuning page
    C.set_i32(g, 0x10, 5)
    g.page(C.PAGE_TUNING)
    time.sleep(0.6)
    got = pressed(g, P.PICK_ITEM_EDIT)
    check("tuning page: 'Bearbeiten' opens the edit page with one click, the patch's",
          (g.menu_state(), got) == (P.PAGE_KART, (1, 1)), "page %02X, sounds/added %r" % (g.menu_state(), got))
    # 2. back on the edit page
    got = pressed(g, 0, key=0)
    check("'menu back' on the edit page: back to the tuning page, no sound",
          (g.menu_state(), got) == (C.PAGE_TUNING, (0, 0)), "page %02X, sounds/added %r" % (g.menu_state(), got))
    g.page(0)
    time.sleep(0.4)

    # 3. the challenge page
    g.page(P.PAGE_CH)
    time.sleep(0.6)
    tab = P.CH_ITEM_DAILY if g.u32(P.CH_DAY) else P.CH_ITEM_RANDOM
    got = pressed(g, P.CH_ITEM_DAILY + P.CH_ITEM_RANDOM - tab)
    check("challenge page: the other tab draws with one click, the patch's",
          (g.menu_state(), got) == (P.PAGE_CH, (1, 1)), "page %02X, sounds/added %r" % (g.menu_state(), got))
    got = pressed(g, P.CH_ITEM_DAILY + P.CH_ITEM_RANDOM - tab)
    check("challenge page: Enter on the active tab: the row of the preset (Täglich: 'Weiter'), no click (it sounds as the down key)",
          (g.menu_state(), C.sel(g), got) == (P.PAGE_CH, P.CH_ITEM_NEXT if g.u32(P.CH_DAY) else P.CH_ITEM_ROW0, (0, 0)), "page %02X, sounds/added %r" % (g.menu_state(), got))
    g.page(0)
    time.sleep(0.4)

    # 4. the game's own button
    g.page(1)
    time.sleep(0.6)
    got = pressed(g, 4)
    check("settings: 'Wählen' (the game's handler) clicks once, nothing added",
          got == (1, 0), "page %02X, sounds/added %r" % (g.menu_state(), got))
    g.page(0)
    time.sleep(0.4)

    # 5. an arrow item
    g.page(1)
    time.sleep(0.6)
    got = pressed(g, 7)
    got2 = pressed(g, 7)
    check("settings: select on the switch 'Alles freigeschaltet' plays the toggle only, twice",
          (got, got2) == ((1, 0), (1, 0)), "%r %r" % (got, got2))
    g.page(0)
    time.sleep(0.4)


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "click_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_click")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    g = G.Game(exe)
    try:
        run(g, out)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_click", texts)
        os.remove(texts + ".bak_click")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
