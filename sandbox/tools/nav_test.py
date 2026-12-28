"""Left / right on buttons and the wrap of the achievements list (patch 1.12), in a sandbox game
(no keyboard, focus or mouse).

usage: nav_test.py <build dir> <out dir>

<build dir>: a patcher output. The tool makes a test build of it (prep_class5.py) in a free game
folder, puts the build's text-20.csv there, and restores the fixtures before and after.

1. The challenge page (22h): right on the buttons below the tab row stays in their row, down leads to "Zurück" and
   to the active tab; left on a tab chooses the tab before it (round).
2. The settings page (1): left on "Wählen" (a button) moves to "Effekte" and leaves its volume;
   left on "Effekte" (an arrow item) still changes the volume and keeps the selection.
3. The tuning page (1Dh): left on "Kart" moves to "Vorlage" and leaves the values.
4. The page of achievements (25h): right / left move in the list, as if all entries were
   visible: "menu up" on the first one goes to "Zurück", once more to the last one; "menu down"
   on "Zurück" starts the list from the top again.
5. Held keys repeat (REP_INJ, the test's held keys; REP_COUNT counts the repeats), and the real
   keyboard's held keys are read without a crash (REP_INJ bit 31).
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
import ghostlib as G
import ghosttest as T
import optest as O

P, check = F.P, F.check


def key(g, name):
    if name in ("up", "down"):
        g.write(C.NAV_INJ + 4 * ("up", "down").index(name), struct.pack("<f", 1.0))
    else:
        g.write(O.MENU_INJ + 4 * O.KEYS[name], struct.pack("<f", 1.0))
    time.sleep(0.4)


def select(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.3)


def run(g, out):
    # 1. the challenge page (since 1.14 with its tab row: challenge_tabs.py checks it in full)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    F.press(g, P.MODE_ITEM_CH)
    check("challenges: open on the tab Level", (g.menu_state(), C.sel(g)) == (P.PAGE_LV, P.CHL_ITEM_TAB0 + P.CH_TAB_LEVEL), "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    key(g, "right")
    check("challenge page: right: the tab Täglich", (g.menu_state(), C.sel(g)) == (P.PAGE_WK, P.CHL_ITEM_TAB0 + P.CH_TAB_DAILY),
          "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    for _ in range(3):
        key(g, "down")
    seen = [C.sel(g)]
    for way in ("right", "right", "right", "down", "up", "down", "down"):
        key(g, way)
        seen.append(C.sel(g))
    check("challenge page: down three times from the tab (the choice, the day) to Weiter, right round its row, down leads to Zurück and round to the active tab",
          seen == [P.CHL_ITEM_NEXT, P.CHL_ITEM_SEED, P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT, P.CHL_ITEM_BACK, P.CHL_ITEM_DELETE, P.CHL_ITEM_BACK,
                   P.CHL_ITEM_TAB0 + P.CH_TAB_DAILY], repr(seen))
    key(g, "left")
    key(g, "left")
    check("... left twice from the tab Täglich: round to the tab Gespeicherte (the list page)",
          (g.menu_state(), C.sel(g)) == (P.PAGE_CHL, P.CHL_ITEM_TAB0 + P.CH_TAB_LIST),
          "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    g.page(0)
    time.sleep(0.4)

    # 2. the settings page
    g.page(1)
    time.sleep(0.6)
    vol = g.read(g.gp, 0x60)
    select(g, 4)
    key(g, "left")
    check("settings: left on 'Wählen' moves to 'Effekte' (item 3) and leaves the volumes",
          (C.sel(g), g.read(g.gp, 0x60) == vol) == (3, True), "sel %d" % C.sel(g))
    key(g, "right")
    check("... and right on 'Effekte' (arrows) changes its volume, the selection stays",
          C.sel(g) == 3 and g.read(g.gp, 0x60) != vol, "sel %d" % C.sel(g))
    key(g, "left")
    check("... left on it again: the volume back", C.sel(g) == 3 and g.read(g.gp, 0x60) == vol)
    g.page(0)
    time.sleep(0.4)

    # 3. the tuning page
    C.set_i32(g, 0x10, 5)
    g.page(C.PAGE_TUNING)
    time.sleep(0.6)
    values = g.read(g.gp + P.TUNE_VALUES, 0x24)
    select(g, P.PICK_ITEM_EDIT)
    key(g, "right")
    check("tuning page: right on 'Bearbeiten' moves to 'Weiter' and leaves the values",
          C.sel(g) == P.PICK_ITEM_NEXT and g.read(g.gp + P.TUNE_VALUES, 0x24) == values, "sel %d" % C.sel(g))
    key(g, "left")
    check("... left moves back to 'Bearbeiten'", C.sel(g) == P.PICK_ITEM_EDIT, "%d" % C.sel(g))
    g.page(0)
    time.sleep(0.4)

    # 4. the page of achievements
    g.page(P.PAGE_STATS)
    time.sleep(0.5)
    g.page(P.PAGE_ACH)
    time.sleep(0.6)
    n = len(P.ACHIEVEMENTS)
    state = lambda: (g.u32(P.ACH_TOP), g.u32(P.ACH_SEL), C.sel(g))
    check("achievements: the first one at the top", state() == (0, 0, 0), repr(state()))
    key(g, "right")
    key(g, "right")
    check("... right twice: the third one", state() == (0, 2, 2), repr(state()))
    key(g, "left")
    check("... left: the second one", state() == (0, 1, 1), repr(state()))
    key(g, "up")
    check("... 'menu up': the first one", state() == (0, 0, 0), repr(state()))
    key(g, "up")
    check("... 'menu up' on the first one: 'Zurück' (as if all entries were visible)",
          C.sel(g) == P.ACH_ITEM_BACK and g.u32(P.ACH_TOP) == 0, repr(state()))
    key(g, "up")
    check("... 'menu up' on 'Zurück': 'Erfolge zurücksetzen' (1.13)", C.sel(g) == P.ACH_ITEM_RESET, repr(state()))
    key(g, "up")
    check("... 'menu up' on 'Erfolge zurücksetzen': the last one, at the bottom of the list",
          state() == (n - P.ACH_ROWS, n - 1, P.ACH_ROWS - 1), repr(state()))
    g.shot(os.path.join(out, "ach_last.png"))
    key(g, "down")
    check("... 'menu down' on the last one: 'Erfolge zurücksetzen'", C.sel(g) == P.ACH_ITEM_RESET, repr(state()))
    key(g, "down")
    check("... 'menu down' again: 'Zurück'", C.sel(g) == P.ACH_ITEM_BACK, repr(state()))
    key(g, "down")
    check("... 'menu down' on 'Zurück': the first one, the list from its top", state() == (0, 0, 0), repr(state()))
    for _ in range(3):
        key(g, "left")
    check("... left three times on the first one: 'Zurück', 'Erfolge zurücksetzen', then the last one",
          state() == (n - P.ACH_ROWS, n - 1, P.ACH_ROWS - 1), repr(state()))
    for _ in range(3):
        key(g, "right")
    check("... right three times from the last one: the first one", state() == (0, 0, 0), repr(state()))

    # 5. held keys repeat: after REP_DELAY, then every REP_RATE (REP_INJ: the test's held keys)
    count = lambda: g.u32(P.REP_COUNT)
    c0 = count()
    g.write(P.REP_INJ, struct.pack("<I", 2))               # "menu down" held
    time.sleep(1.05)
    g.write(P.REP_INJ, struct.pack("<I", 0))
    time.sleep(0.2)
    n1 = count() - c0
    want = int((1.05 - P.REP_DELAY) / P.REP_RATE) + 1
    check("a key held 1.05 s repeats about %d times (after %.1f s, then every %.1f s)" % (want, P.REP_DELAY, P.REP_RATE),
          want - 1 <= n1 <= want + 1, "%d repeats" % n1)
    check("... and its time is back at 0 once it is let go", struct.unpack("<f", g.read(P.REP_T + 4, 4))[0] == 0.0)
    c1 = count()
    g.write(P.REP_INJ, struct.pack("<I", 8))               # "menu right" held shorter than the delay
    time.sleep(0.3)
    g.write(P.REP_INJ, struct.pack("<I", 0))
    time.sleep(0.2)
    check("a key held 0.3 s does not repeat", count() == c1, "%d repeats" % (count() - c1))
    # the real keyboard's held keys (REP_INJ bit 31: also without the window's focus); no key is
    # down, so nothing repeats; the game must keep running (1.12-pre17 crashed here: it read the
    # key map from the keyboard device instead of the keyboard object)
    c2 = count()
    g.write(P.REP_INJ, struct.pack("<I", 0x80000000))
    time.sleep(1.0)
    g.write(P.REP_INJ, struct.pack("<I", 0))
    time.sleep(0.2)
    check("the real keyboard's held keys are read: the game runs on, no repeat (no key is down)",
          g.menu_state() == P.PAGE_ACH and count() == c2, "page %02X, %d repeats" % (g.menu_state(), count() - c2))
    g.page(0)
    time.sleep(0.4)


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "nav_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_nav")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    g = G.Game(exe)
    try:
        run(g, out)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_nav", texts)
        os.remove(texts + ".bak_nav")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
