"""The list of "Figuren" and its details page (2026-12-13, #41): the row "Pro Figur" An / Aus, the
button "Figuren: <preset>" of "Gegner", the list (entries, the chosen one green, the description
under the cursor, the keys, Enter chooses), "Bearbeiten" -> the details page with the preset in the
title, an edit -> "Eigene", the own values kept and back, the championship page's line, the
conversion of a save of 1.14-pre24..pre40 (the preset in "Pro Figur"). Pictures of each page.

usage: figl_test.py <out dir> [look]   (look: only the pictures; MHK2_GAME=game_en for English, with
the build's ghost_new.exe and English text-20.csv in game_en; MHK2_TOOLS = the tools folder when the
script is not in it)"""
import os
import re
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), ".claude", "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break

import classtest as C   # noqa: E402

P = C.P
FAILS = []


def check(what, got, want):
    ok = got == want
    print("%s  %s" % ("ok  " if ok else "FAIL", what) + ("" if ok else "\n      got  %r\n      want %r" % (got, want)))
    if not ok:
        FAILS.append(what)


def texts(g):
    return [re.sub(r"</?marker>", "", t).strip() for _, _, t in C.items(g, raw=True)]


def item_of(entry):
    return [e for e, _, _ in P.FIGL_ENTRIES].index(entry)


def values(g):
    return [C.gp_i32(g, P.CHAR_TEMPO_VALUES + 4 * k) for k in range(P.CHARS_PRESET_ROWS)]


def own(g):
    words = list(struct.unpack("<%dh" % P.CHARS_OWN_N, g.read(g.gp + P.CHARS_OWN_VALUES, 2 * P.CHARS_OWN_N)))
    return words + list(g.read(g.gp + P.CHARS_OWN2, P.CHARS_OWN2_N))


def preset(g):
    return C.gp_i32(g, P.CHARS_PRESET_VALUE)


def lines():
    from mhk2patch.texts import text_overrides
    lang = "en" if "en" in os.path.basename(C.GAME) else "de"
    return {k: C.plain(v) for k, v in text_overrides(lang, lines_only=True)}


def main(out, look=False):
    os.makedirs(out, exist_ok=True)
    L = lines()
    name = [L[P.TXT_FIGL_NAME0 + e] for e in range(P.FIGL_ITEMS)]      # the presets and "Zufall" (#43 point 5)
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        C.set_i32(g, 0x10, 4)                   # 250 cc
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        C.press(g, "select", C.CHAMP_ITEM_OPP)
        time.sleep(0.4)
        mine = [C.OPP_STD, 120, 80, 100, 150, 90, 70] + [1, 0, 0, 1, 0, 0, 0] + [1, 1, 0, 1, 1, 1, 1] \
            + [100, 60, 200, 100, 100, 150, 100] + [80]
        for k, v in enumerate(mine):
            C.set_i32(g, P.CHAR_TEMPO_VALUES + 4 * k, v)
        C.set_i32(g, P.PERCHAR_VALUE, 1)
        C.set_i32(g, P.CHARS_PRESET_VALUE, 0)
        g.page(C.PAGE_OPP)
        time.sleep(0.8)
        t = texts(g)
        check("Gegner: the row 'Pro Figur: An', the button 'Figuren: Eigene'",
              (C.plain(L[P.TXT_PERCHAR_ROW + 1]).split(": ")[-1] in t[P.OPP_ITEM_PERCHAR], t[P.OPP_ITEM_CHARS]),
              (True, L[P.TXT_CHARS_BUTTON_PRESET] % name[0]))
        C.press(g, "select", P.OPP_ITEM_CHARS)
        time.sleep(0.4)
        t = texts(g)
        check("Figuren opens the list, the cursor on 'Eigene' (green), its description",
              (g.menu_state(), C.sel(g), [t[k] for k in range(P.FIGL_ITEMS)][1:3], name[0] + ":" in t[P.FIGL_ITEM_INFO]),
              (P.PAGE_FIGL, item_of(0), [name[e] for e, _, _ in P.FIGL_ENTRIES[1:3]], True))
        g.shot(os.path.join(out, "list_own.png"))
        david = item_of(P.CHARS_DAVID)
        g.write(g.menu + 0x148, struct.pack("<i", david))
        time.sleep(0.6)
        check("the cursor on David: its description, the choice stays",
              (name[P.CHARS_DAVID] + ":" in texts(g)[P.FIGL_ITEM_INFO], preset(g)), (True, 0))
        g.shot(os.path.join(out, "list_david_hover.png"))
        if look:                                # each entry's description, for a look at its width
            for e in range(P.FIGL_N):
                g.write(g.menu + 0x148, struct.pack("<i", item_of(e)))
                time.sleep(0.4)
                g.shot(os.path.join(out, "info_%d.png" % e))
        if not look:
            nav = P.figl_nav()
            for key, way in (("right", 3), ("left", 2)):
                g.write(g.menu + 0x148, struct.pack("<i", item_of(0)))
                time.sleep(0.3)
                C.press(g, key)
                check("%s from 'Eigene'" % key, C.sel(g), nav[way * P.FIGL_NAV_N + item_of(0)])
            g.write(g.menu + 0x148, struct.pack("<i", item_of(P.CHARS_PROS)))
            time.sleep(0.3)
            check("down from Profis (the last of Tempo): Bearbeiten", C.nav(g, "down"), P.FIGL_ITEM_EDIT)
            check("up from Bearbeiten: back to Profis", C.nav(g, "up"), item_of(P.CHARS_PROS))
        C.press(g, "select", david)
        t = texts(g)
        dv = list(P.char_preset_values(P.CHARS_DAVID))
        check("Enter on David: chosen, its values in the rows, the own ones kept, the cursor on Zurück",
              (preset(g), values(g), own(g), C.sel(g), g.menu_state()),
              (P.CHARS_DAVID, dv, mine, P.FIGL_ITEM_BACK, P.PAGE_FIGL))
        g.shot(os.path.join(out, "list_david.png"))
        C.press(g, "select", P.FIGL_ITEM_EDIT)
        t = texts(g)
        check("Bearbeiten: the details page, title 'Figuren: David gegen Goliath'",
              (g.menu_state(), t[P.CHARS_ITEM_TITLE]),
              (P.PAGE_CHARS, C.plain(L[P.TXT_CHARS_TITLE_PRESET] % name[P.CHARS_DAVID])))
        g.shot(os.path.join(out, "details_david.png"))
        C.press(g, "right", 3 * P.CHARS)            # Moorhuhn's size: 200 is the top, no change
        check("right on a size at 200: no change, David stays", (preset(g), values(g)), (P.CHARS_DAVID, dv))
        C.press(g, "left", 3 * P.CHARS + 1)         # Lesshuhn's size 190: "Eigene"
        t = texts(g)
        edited = list(dv)
        edited[3 * P.CHARS + 1] = 190
        check("left on Lesshuhn's size: 190, the choice 'Eigene', the title follows",
              (preset(g), values(g), t[P.CHARS_ITEM_TITLE]),
              (0, edited, C.plain(L[P.TXT_CHARS_TITLE_PRESET] % name[0])))
        g.shot(os.path.join(out, "details_edited.png"))
        C.press(g, "back")
        check("back: the list, the cursor on Bearbeiten, Eigene green",
              (g.menu_state(), C.sel(g), preset(g)), (P.PAGE_FIGL, P.FIGL_ITEM_EDIT, 0))
        C.press(g, "select", item_of(P.CHARS_PROS))
        C.press(g, "select", item_of(0))
        check("Profis, then Eigene: the edited values return", (preset(g), values(g)), (0, edited))
        C.press(g, "select", item_of(P.CHARS_PROS))
        C.press(g, "back")
        t = texts(g)
        check("back: Gegner, the cursor on 'Figuren: Profis'",
              (g.menu_state(), C.sel(g), t[P.OPP_ITEM_CHARS]),
              (C.PAGE_OPP, P.OPP_ITEM_CHARS, L[P.TXT_CHARS_BUTTON_PRESET] % name[P.CHARS_PROS]))
        g.shot(os.path.join(out, "gegner_profis.png"))
        C.press(g, "left", P.OPP_ITEM_PERCHAR)
        check("Pro Figur left: Aus, the values stay", (C.gp_i32(g, P.PERCHAR_VALUE), preset(g), values(g)),
              (0, P.CHARS_PROS, list(P.char_preset_values(P.CHARS_PROS))))
        C.press(g, "left", P.OPP_ITEM_PERCHAR)
        check("left on Aus: An again (a row of two values toggles)", C.gp_i32(g, P.PERCHAR_VALUE), 1)
        C.press(g, "back")
        time.sleep(0.6)
        line = [x for x in texts(g) if (L[P.TXT_OPP_VALUES_PRESET + P.CHARS_PROS - 1] % "")[:-1] in x]
        check("the championship page's line: 'Profis, Computer-Karts 6'", len(line), 1)
        g.shot(os.path.join(out, "champ_profis.png"))
        # a save of 1.14-pre24..pre40: "Pro Figur" = 3 (Rivale), Moorfrosch off, Pumpkin 150 %
        C.set_i32(g, P.PERCHAR_VALUE, 3)
        C.set_i32(g, P.CHARS_PRESET_VALUE, 0)
        old_rows = list(P.char_preset_values(2))[:2 * P.CHARS] + [1, 1, 0, 1, 1, 1, 1] + [100, 100, 100, 150, 100, 100, 100, 100]
        for k, v in enumerate(old_rows):
            C.set_i32(g, P.CHAR_TEMPO_VALUES + 4 * k, v)
        g.write(g.gp + P.CHARS_OWN2, bytes(P.CHARS_OWN2_N))
        g.page(C.PAGE_OPP)
        time.sleep(0.8)
        check("an old save with 'Pro Figur: Rivale': An, Rivale chosen, its values, An and Größe kept as own",
              (C.gp_i32(g, P.PERCHAR_VALUE), preset(g), values(g), own(g)[P.CHARS_OWN_N:]),
              (1, 2, list(P.char_preset_values(2)), old_rows[2 * P.CHARS:]))
    finally:
        g.kill()
    print("%d failed" % len(FAILS) if FAILS else "all ok")
    return not FAILS


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1], "look" in sys.argv[2:]) else 1)
