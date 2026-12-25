"""The menu pictures of screenshots/ (01 to 04, 06, 08, 09, 10, 13, 14, 17-championship-page, 17-options-unlock, 23, 31, 32, 33, 35) in
one language (sandbox only; no keyboard, focus or mouse).

usage: menu_shots.py <build dir> <out dir> [name ...]

<build dir>: a patcher output; its text-20.csv goes into the game folder for the run, so a build
of `--lang en` gives the English texts. MHK2_GAME=game_en takes the English game data (the
game's own texts in English too). Each picture runs in its own game, with its own switches in
settings.dat; the fixtures are restored before and after. Names: the keys of SHOTS (default all).
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classtest as C
import ghostlib as G
import ghosttest as T

P = C.P


def engine(g):                       # 01: the class menu, every class open, 50 cc selected
    g.page(8)
    time.sleep(0.8)
    g.write(g.menu + 0x148, struct.pack("<i", 1))


def options_phys(g):                 # 06: the settings, 60-FPS physics on and selected
    g.page(P.PAGE_OPTIONS)
    time.sleep(0.8)
    g.write(g.menu + 0x148, struct.pack("<i", option_item(g, ("60-FPS", "60 FPS"))))


def options_unlock(g):               # 17-options-unlock: "Alles freigeschaltet" on and selected
    g.page(P.PAGE_OPTIONS)
    time.sleep(0.8)
    g.write(g.menu + 0x148, struct.pack("<i", option_item(g, ("Alles freigeschaltet", "unlocked"))))


def option_item(g, words):
    for n, (_, _, text) in enumerate(C.items(g)):
        if any(w.lower() in text.lower() for w in words):
            return n
    raise SystemExit("no item with %r" % (words,))


def opponents(g):                    # 13: the page Gegner, the first row selected
    g.page(P.PAGE_OPP)
    time.sleep(0.8)
    g.write(g.menu + 0x148, struct.pack("<i", 0))


def reset_tab(g):                    # 35: the tab Strecke, the first row selected, two times changed
    g.page(P.PAGE_RESET)
    g.write(g.gp + P.RESET_VALUES, struct.pack("<4i", 20, 10, 0, 5))
    g.page(P.PAGE_RESET)
    time.sleep(0.8)
    g.write(g.menu + 0x148, struct.pack("<i", 0))


def champ_page(g):                   # 17-championship-page: championship 2 of 150 cc, button Erweitert
    C.set_i32(g, 0x10, 2)
    g.page(P.PAGE_CHAMP)
    time.sleep(1.0)
    for _ in range(8):               # the arrow row: step to the second championship
        title = C.plain(C.items(g)[0][2])
        if title.endswith(" 2"):
            break
        C.press(g, "right", item=0)
        time.sleep(0.4)
    print("championship row: %r" % title)


def advanced(g):                     # 31: the page Erweitert in the tuning class, presets in all three rows
    C.set_i32(g, 0x10, 5)
    g.page(P.PAGE_ERW)               # the first visit writes the defaults
    time.sleep(0.5)
    C.set_tune(g, dict((n, p) for n, p in P.TUNE_PRESETS)["Mondfahrt"])
    for name, value in (("PERCHAR_VALUE", 1), ("ITEM_PERITEM_VALUE", 1), ("KARTS_VALUE", 13), ("ITEM_RESPAWN_VALUE", 10)):
        C.set_i32(g, getattr(P, name), value)
    for first, off, values in ((P.CHARS_PRESET_VALUE, P.CHAR_TEMPO_VALUES, P.char_preset_values),
                               (P.ITEM_PRESET_VALUE, P.ITEM_CELL_VALUES, P.item_preset_values)):
        entry = 6 if first == P.CHARS_PRESET_VALUE else 5        # Zwerge, Starke Items
        C.set_i32(g, first, entry)
        for k, v in enumerate(values(entry)):
            C.set_i32(g, off + 4 * k, v)
    g.page(P.PAGE_ERW)


def unlock_tuning(g):                # 14: championship 2 won in 250 cc, the tuning class unlocked
    C.trophy_page(g, 4, 3, 4, 0x00)
    time.sleep(1.0)


SLOT_NAME = [b"Mond-Mod"]             # own slot 1; main() takes "Moon Mod" for a build with English texts


def tuning_setup(g):
    """The tuning class with the own slots of pick_test: Mond-Mod in 1, values in 3."""
    import pick_test
    C.set_i32(g, 0x10, 5)
    C.set_tune(g, P.TUNE_PRESETS[P.TUNE_PRESET_DEFAULT][1])
    for n in range(P.OWN_SLOTS):
        pick_test.fill_slot(g, n, (0,) * 8)
    pick_test.fill_slot(g, 0, (300, 400, 150, 75, 125, 100, 200, 50), SLOT_NAME[0])
    pick_test.fill_slot(g, 2, (155, 200, 100, 100, 100, 100, 100, 150))


def tuning_page(g):                  # 08: the tuning page, Rakete under the cursor
    tuning_setup(g)
    g.page(P.PAGE_TUNING)
    time.sleep(0.8)
    krak = next(k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p == P._PRESET_NO["Rakete"])
    g.write(g.menu + 0x148, struct.pack("<i", krak))


def edit_changed(g):                 # 09: the edit page of Rakete, engine power raised to 350 %
    tuning_setup(g)
    C.set_tune(g, P.TUNE_PRESETS[P._PRESET_NO["Rakete"]][1])
    g.write(g.gp + P.TUNE_LAST, struct.pack("<i", P._PRESET_NO["Rakete"]))
    g.page(P.PAGE_KART)
    time.sleep(0.8)
    C.press(g, "right", item=1)


def edit_own(g):                     # 10: the same values saved into own slot 2, on Umbenennen
    edit_changed(g)
    C.press(g, "select", item=P.EDIT_ITEM_SAVE)
    C.press(g, "back")


def popup(g):                        # 23: the popup of "100 km" in a time trial (as stats_test step 2)
    import challenge_flow as F
    g.page(P.PAGE_STATS)             # the stats block of a save without one starts here
    time.sleep(0.8)
    g.page(0)
    time.sleep(0.5)
    g.write(g.gp + P.ST["a_dist"], struct.pack("<f", 100000.0 - 150.0))
    g.start_time_trial(4, 3)         # 250 cc, Ägypten (its long start straight)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    for _ in range(60):
        time.sleep(0.25)
        if F.i32(g, P.ST_POP_CUR) == P.ACH["km100"] + 1:
            time.sleep(0.5)
            return
    raise SystemExit("no popup")


def engine_locked(g):                # 02: the class menu of a new save: 200 cc and 250 cc grey
    engine(g)


def browser(g):                      # 03: the time trial highscores of 200 cc (the browser's class row)
    import hs_presets_test as HS
    HS.open_browser(g, 0x17, 3)


def unlock_200(g):                   # 04: championship 1 won in 150 cc opens 200 cc
    C.trophy_page(g, 2, 3, 2, 0x00)
    time.sleep(1.0)


def walkthrough(g):                  # 32: the page of "Items"
    C.set_i32(g, P.TOUR_STEP, P.TOUR_ITEMS)
    C.set_i32(g, P.TOUR_PEND, 1 << P.TOUR_ITEMS)
    g.page(0)


def tuning_first(g):                 # 33: the tuning page at the first visit
    C.set_i32(g, P.TOUR_DONE, 0)
    C.set_i32(g, 0x10, 5)
    g.page(P.PAGE_TUNING)


# name: (file, switches, function)
SHOTS = {
    "engine": ("01-engine-menu.png", "unlocktuning", engine),
    "phys": ("06-options-60fps-physics.png", "physics60", options_phys),
    "opp": ("13-opponents.png", "", opponents),
    "trophy": ("14-unlock-tuning.png", "", unlock_tuning),
    "champ": ("17-championship-page.png", "unlocktuning", champ_page),
    "reset": ("35-track.png", "", reset_tab),
    "erw": ("31-advanced.png", "unlocktuning", advanced),
    "unlock": ("17-options-unlock.png", "unlockall", options_unlock),
    "tuning": ("08-tuning-page.png", "unlocktuning", tuning_page),
    "edit": ("09-tuning-edit.png", "unlocktuning", edit_changed),
    "own": ("10-own-preset.png", "unlocktuning", edit_own),
    "popup": ("23-achievement-popup.png", "", popup),
    "locked": ("02-engine-menu-locked.png", "", engine_locked),
    "browser": ("03-highscores-200cc.png", "unlock", browser),
    "walk": ("32-walkthrough.png", "", walkthrough),
    "tunefirst": ("33-tuning-first.png", "unlocktuning", tuning_first),
    "unlock200": ("04-unlock-message.png", "", unlock_200),
}


def main():
    build, out = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or list(SHOTS)
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "menu_shots.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"),
                    exe, "60"], check=True, stdout=subprocess.DEVNULL)
    C.NEW_EXE = exe                  # classtest.km_field reads the build's section table
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    keep = texts + ".keep"
    shutil.copyfile(texts, keep)
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    if "Zurück".encode("cp1252") not in open(texts, "rb").read():
        SLOT_NAME[0] = b"Moon Mod"
    try:
        for name in names:
            path, switches, fn = SHOTS[name]
            T.restore()
            T.apply_switches(os.path.join(T.GAME, "settings.dat"), switches)
            g = G.Game(exe)
            try:
                fn(g)
                time.sleep(0.8)
                if name == "popup":
                    print("== popup")
                else:
                    print("== %s, page %02X" % (name, g.menu_state()))
                    for n, (typ, y, text) in enumerate(C.items(g)):
                        print("%2d type %d y %4d  %r" % (n, typ, y, text))
                g.shot(os.path.join(out, path))
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.move(keep, texts)
        T.restore()


if __name__ == "__main__":
    main()
