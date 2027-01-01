"""Unattended tests of the added engine classes: 200 cc, 250 cc and the tuning class
(sandbox only; no keyboard, no focus, no mouse).

usage: classtest.py <scenario> [...]
    menu      engine class menu: rows, locked / unlocked entries, selecting a class
    tt250     250 cc time trial: records, phantom-5-NN.mhk2, ghost, highscore browser
    tt200     200 cc time trial still lands in its own slots
    tttune    tuning class time trial: records, phantom-6-NN.mhk2, ghost
    champ     unlock chain and its messages, championship highscores of 250 cc and the tuning class
    oldsave   a settings.dat as patch 1.2 left it (200 cc unlocked) with the new exe
    unlockall the switch 'Alles freigeschaltet' (options page): class menu, track lock, championship page, save
    v11       the switch 'V1.1-Daten': options page, settings.dat, mhk2-01.dat mounted after a restart,
              races on all tracks with the V1.1 data
    update    the update check (1.12): the switch 'Nach Updates suchen', the main menu's button (a faked
              newer release; "menu select" calls a stub instead of the browser), and one real request
              to GitHub's API with a copy of the test build that asks (upd_net.exe)
    browser   left / right through the six classes in both highscore browsers
    tuning    the tuning page (every preset at once), the edit page and "Gegner": rows, steps, limits, Enter
              (presets), reset, the ways out, the gravity in a race
    save16    a settings.dat of patch 1.6 (seven values) is converted once
    pause     the pause page: class, 60 FPS switch, tuning preset and values
    save18    a settings.dat of patch 1.8: the number of the own slot copied last moves once
    tunelimit the green 'Am Limit' line: as the patcher computes it, on every page, while stepping
    tunekart  the values of the tuning pages arrive in the kart and the physics world
    tunemouse the tuning pages with a simulated mouse (needs game/ghost_mouse.exe, built with --mouse)
    tunepick  the tuning page's entries and keys, the edit page's buttons and own presets (pick_test.py)

Needs the sandbox next to this folder (sandbox, built by setup_sandbox.py), like
ghosttest.py: test builds made by prep_class5.py in game/ (ghost_new.exe from the patched exe)
and the pristine phantom folder and settings.dat in fixtures/.
"""
import os
import re
import shutil
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
import optest as O
import ghostlib as G
import ghosttest as T
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools"))
import patch_200cc as P

check, note, restore, data, phantom = T.check, T.note, T.restore, T.data, T.phantom
GAME, PH, SHOTS, NEW_EXE, NEWP = T.GAME, T.PH, T.SHOTS, T.NEW_EXE, T.NEWP
UNLOCKED, MASK = 0xFD08, 0xFD0C
CHAMP_TABLE, CHAMP_SIZE = 0x8934, 0x8C
HS_TABLE, HS_SIZE = 0x234, 0xB4
ROW = {0: 0, 1: 64, 2: 128, 3: 160, 4: 96, 5: 32}           # first table slot of each class
CHAMP_ROW = {0: 0, 1: 20, 2: 40, 3: 50, 4: 30, 5: 10}       # first championship slot of each class
TUNE_VALUES, TUNE_MARK, TUNE_MAGIC = 0x2E4C, 0x2E7C, 0x454E5554
TUNE_DEFAULT = (155, 200, 100, 100, 100, 100, 100, 100)
TUNE_LIMITS = ((50, 400, 5), (25, 1000, 25), (25, 400, 25), (25, 400, 25), (25, 400, 25), (25, 200, 25), (0, 800, 25),
               (25, 300, 25))
PAGE_TUNING, PAGE_KART, PAGE_OPP = 0x1D, 0x1F, 0x21     # 1.13: the page 'Welt' (20h) is part of the edit page 1Fh
OPP_STD = -125                                            # "Tempo" at "Standard": its lowest step and its default (patch 1.10)
OPP_LIMITS, OPP_DEFAULT = (OPP_STD, P.TEMPO_MAX, 10), OPP_STD     # "Gegner": "Tempo", the ninth value; for every class since 1.10; steps P.TEMPO_STEPS (1.14)
TUNE_DEFAULT9 = TUNE_DEFAULT + (OPP_DEFAULT,)
OPP_INFO = ("Standard: bis 150 cc 0 %, 200 cc 50 %, ab 250 cc 100 %"
            "<br>0 %: gebremst wie im Spiel, 100 %: Vollgas wie Du"
            "<br>über 100 %: mehr Motorkraft als Du, unter 0 %: langsamer")
TUNING_UNLOCKED = P.TEXTS["de"]["tuning_unlocked"]
INFO = ("Länge der Übersetzung, wie der Faktor einer Klasse:<br>länger: höhere Höchstgeschwindigkeit."
        "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
        "Schub des Motors, und wie viel davon die Reifen<br>auf die Straße bringen."
        "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
        "Griff der Reifen, seitlich und in Fahrtrichtung.<br>Wenig Haftung: die Räder drehen durch,"
        "<br>das Kart rutscht. 100 %: der Wert des Fahrers",
        "Masse des Karts. Leicht: schneller Antritt, aber<br>weniger Höchstgeschwindigkeit."
        "<br>100 %: der Wert des Fahrers",
        "Bremskraft.<br>100 %: der Wert des Fahrers",
        "Größter Lenkeinschlag.<br>100 %: der Wert des Fahrers",
        "Drückt das Kart mit der Geschwindigkeit auf die Straße:<br>mehr Griff in Kurven,"
        " weniger Höchstgeschwindigkeit.<br>100 %: der Wert des Fahrers",
        "Schwerkraft des ganzen Rennens: alle Karts<br>und losen Gegenstände."
        "<br>100 %: wie im Spiel. Wenig: weite Sprünge",
        OPP_INFO)                              # the explanation of rows 1..9 on the detail pages
# the presets in their order, eight values (copied from the README, not from the
# patcher; 1.9 changed six, dropped Dragster and added four; 1.13 added Maximale Energie)
TUNE_PRESETS = (
    ("50 cc", (90, 100, 100, 100, 100, 100, 100, 100)), ("100 cc", (110, 100, 100, 100, 100, 100, 100, 100)),
    ("150 cc", (130, 100, 100, 100, 100, 100, 100, 100)), ("200 cc", (147, 150, 100, 100, 100, 100, 100, 100)),
    ("250 cc", (155, 200, 100, 100, 100, 100, 100, 100)), ("Rakete", (345, 325, 250, 100, 400, 200, 250, 100)),
    ("Formel 1", (360, 300, 200, 100, 400, 200, 350, 100)), ("Rallye", (180, 325, 50, 75, 100, 125, 100, 100)),
    ("Glatteis", (155, 200, 50, 100, 75, 125, 75, 100)), ("Bremsversagen", (265, 250, 100, 100, 25, 100, 325, 100)),
    ("Schwergewicht", (155, 250, 100, 250, 250, 100, 200, 100)), ("Federgewicht", (155, 100, 100, 50, 100, 100, 100, 100)),
    ("Federleicht", (290, 325, 175, 25, 100, 100, 175, 150)), ("300 cc", (215, 275, 125, 100, 100, 100, 100, 100)),
    ("Schnecke", (50, 100, 100, 100, 100, 100, 100, 100)), ("Wahnsinn", (315, 350, 50, 25, 25, 100, 275, 300)),
    ("Mondfahrt", (155, 200, 100, 100, 100, 100, 100, 25)), ("Mondrakete", (360, 325, 175, 100, 100, 200, 350, 50)),
    ("Jupiter", (155, 200, 100, 100, 100, 100, 100, 250)),
    ("Maximale Energie", (400, 1000, 400, 400, 400, 200, 800, 100)))   # 1.13
OWN_BASE, OWN_MARK, OWN_MAGIC = 0x2C64, 0x2D64, 0x504E574F     # own presets: eight slots of 20h bytes
OWN_CUR, OWN_FLAG = OWN_MARK + 4, OWN_MARK + 8
VALUES8_MARK, VALUES8_MAGIC = OWN_MARK + 0xC, 0x544C4557         # "WELT": the save has eight values (patch 1.7)
TUNE_LAST = VALUES8_MARK + 4            # number of the preset copied last (up to 1.6 behind the seven values)
OPP_MARK, OPP_MAGIC = TUNE_LAST + 4, 0x4E474547                 # "GEGN": the save has "Gegner" (patch 1.9)
OWN_OPP, OWN_OPP_MARK, OWN_OPP_MAGIC = OPP_MARK + 8, OPP_MARK + 0x18, 0x5350504F   # the own slots' "Tempo" words
NEW_VALUE, NEW_MARK, NEW_MAGIC = TUNE_VALUES + 36, OWN_OPP_MARK + 4, 0x4757454E     # "Verbesserte Fahrer" (patch 1.10), "NEWG"
STD_MARK, STD_MAGIC = NEW_MARK + 4, 0x47445453                  # "STDG": the two values of "Gegner" count (patch 1.10)
PAGE_CHAMP = 0x0C                       # the championship page; item 9 is the button "Erweitert" (1.14; before: "Gegner", "Items")
CHAMP_ITEM_ERW = P.CHAMP_ITEM_ERW       # opens the page "Erweitert" with the buttons "Gegner" and "Items"
PAGE_ERW = P.PAGE_ERW
CHAMP_ITEM_START = P.CHAMP_ITEM_START   # selected after "Gegner" (1.14)
NAV_INJ = 0x00884FC0                    # the test build's one-shot floats "menu up", "menu down" (prep_class5.py)
NEW_INFO = ("Wie viele der sechs Fahrer nehmen die gelernte Linie?"
            "<br>Sie bremsen vor Kurven und kommen seltener von der Strecke ab.<br>0: wie im Spiel. Kopien ebenso: Hank 2 fährt wie Hank.")
PAGE_FIGL = P.PAGE_FIGL                 # the list of "Fahrer" (2026-12-13): the own slots, the presets, "Bearbeiten", "Zurück", "Zufall"
PAGE_CHARS = P.PAGE_CHARS               # "Fahrer": "An", "Tempo" and "Verbessert" per character (issue #41)
CHAR_NAMES = ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Schneemann", "Kröt", "Hank")
CHAR_ON_INFO = ("Ist dieser Fahrer als Computer-Kart dabei? Auch dein eigener.<br>Ein Fahrer bleibt immer an."
                "<br>Gilt, solange Pro Fahrer an ist.")
CHAR_SIZE_INFO = ("Kartgröße dieses Fahrers in Prozent.<br>"
                  "Gilt mit Pro Fahrer in Rennen gegen Computer-Karts.")
SIZE_DU_INFO = ("Größe deines Karts in Prozent (zu zweit: beide Karts).<br>"
                "Gilt mit Pro Fahrer in Rennen gegen Computer-Karts.")
KARTS_INFO = ("Wie viele Computer-Karts fahren mit?<br>6 (zu zweit 5): wie im Spiel. Mehr: Kopien fahren mit (Hank 2 ...)."
              "<br>Zufall: 1 bis 49, neu für jede Meisterschaft.")
KARTS_VALUE, KARTS_MARK, KARTS_MAGIC = P.KARTS_VALUE, P.KARTS_MARK, P.KARTS_MAGIC   # "Karts" (issue #16)
STARTPOS_INFO = ("Wo startest Du in einer Meisterschaft?<br>Nach Wertung: wie im Spiel."
                 "<br>Ganz hinten: in jedem Rennen vom letzten Platz.")
STARTPOS_VALUE, STARTPOS_MARK, STARTPOS_MAGIC = P.STARTPOS_VALUE, P.STARTPOS_MARK, P.STARTPOS_MAGIC   # "Startplatz"
STARTPOS_TEXT = ("Startplatz: nach Wertung", "Startplatz: ganz hinten")
PHYS_MANAGER = 0x005E84FC               # [[[it]+4]+4]+50h = the physics world's gravity, y
PAGE_CONF = 0x26                        # the question before a delete or an overwrite (issue #22)
ROW_NAMES = ("Motorkraft", "Haftung", "Gewicht", "Bremsen", "Lenkung", "Anpressdruck")
CLEAN = ("<color 200 200 200 255>", "<font 30px_redoutline>", "</font>", "<scale 0.5>", "<scale 0.55>", "<scale 0.6>", "<scale 0.7><marker> ", " <marker>", "<scale 0.7>", "<scale 0.8>", "</scale>", "<color 255 210 64 255>", "<color 255 170 0 255>", "</color>", "<marker> ")


def plain(text):
    for tag in CLEAN:
        text = text.replace(tag, "")
    return text


def items(g, raw=False):
    """(type, y, text) of every menu item; raw=False joins the names of two-column pages (join_names).
    Some pages (the championship page) are built anew in every frame, so a read can catch one half
    built: the items are read until two reads in a row agree."""
    last = None
    for _ in range(10):
        try:
            now = items_once(g, raw)
        except OSError:
            now = None
        if now is not None and now == last:
            return now
        last = now
        time.sleep(0.03)
    return items_once(g, raw)


def items_once(g, raw=False):
    m = g.menu
    begin, end = struct.unpack("<II", g.read(m + 0x134, 8))
    n = (end - begin) // 0x54 if begin else 0
    out = []
    for i in range(n):
        it = begin + i * 0x54
        typ = struct.unpack("<i", g.read(it, 4))[0]
        y = struct.unpack("<f", g.read(it + 0x28, 4))[0]
        out.append((typ, int(round(y)), plain(O.read_str(g.h, it + 8))))
    return out if raw else join_names(out)


NAME_TAG = "<halign right>"


def join_names(its):
    """Two-column pages (1.12: settings, Kart, Welt, Gegner): a name label ("<halign right>Name",
    behind the other items) joins the value item at its y as "Name: value", as one line again."""
    out = list(its)
    names = [(i, y, t[len(NAME_TAG):]) for i, (typ, y, t) in enumerate(its) if typ == 0 and t.startswith(NAME_TAG)]
    drop = set()
    for i, y, name in names:
        for k, (typ, y2, t) in enumerate(out[:i]):
            if typ in (1, 3) and y2 == y:
                out[k] = (typ, y, name + ": " + t)
                drop.add(i)
                break
    return [it for i, it in enumerate(out) if i not in drop]


def item_x(g, n):
    """An item's x, from the middle of the page (a float at +24h)."""
    begin = struct.unpack("<I", g.read(g.menu + 0x134, 4))[0]
    return round(struct.unpack("<f", g.read(begin + n * 0x54 + 0x24, 4))[0], 1)


def value_addr(g, off):
    return g.gp + off


def gp_i32(g, off):
    return struct.unpack("<i", g.read(value_addr(g, off), 4))[0]


def set_i32(g, off, value):
    g.write(value_addr(g, off), struct.pack("<i", value))


def menu_select(g, item, tries=6):
    """Press "menu select" on an item of a main menu page; returns the page state afterwards."""
    before = g.menu_state()
    for _ in range(tries):
        g.write(g.menu + 0x148, struct.pack("<i", item))
        g.write(G.NAME_INJ, struct.pack("<f", 1.0))
        time.sleep(0.7)
        if g.menu_state() != before:
            break
    time.sleep(0.5)
    return g.menu_state()


def set_menu_name(g, name):
    raw = name.encode("cp1252")
    m = g.menu
    s = bytearray(0x1C)
    s[0:4] = g.read(m + 0x17C, 4)
    s[4:4 + len(raw)] = raw
    struct.pack_into("<II", s, 0x14, len(raw), 15)
    g.write(m + 0x17C, bytes(s))
    g.write(m + 0x174, struct.pack("<i", len(raw)))      # the cursor behind it, as after typing


def hs_entry(g, cls, track0):
    e = g.read(g.gp + HS_TABLE + (ROW[cls] + track0) * HS_SIZE, HS_SIZE)
    times = [round(x, 2) for x in struct.unpack_from("<5f", e, 0)]
    names = [e[0x50 + 16 * i:0x60 + 16 * i].split(b"\0")[0].decode("cp1252") for i in range(5)]
    return times, names


def hs_raw(g, cls):
    """All eight used time trial entries of a class."""
    return g.read(g.gp + HS_TABLE + ROW[cls] * HS_SIZE, 8 * HS_SIZE)   # (the 9th of class 0 holds the stats since 1.12)


def table(g, cls, track):                 # phantom header, track 1-based
    return g.read(g.gp + G.PH_TABLE + (ROW[cls] + track - 1) * G.PH_SIZE, G.PH_SIZE)


def champ_entry(g, cls, champ):
    e = g.read(g.gp + CHAMP_TABLE + (CHAMP_ROW[cls] + champ) * CHAMP_SIZE, CHAMP_SIZE)
    times = [round(x, 2) for x in struct.unpack_from("<5f", e, 0)]
    points = list(struct.unpack_from("<5i", e, 0x14))
    names = [e[0x28 + 16 * i:0x38 + 16 * i].split(b"\0")[0].decode("cp1252") for i in range(5)]
    return points, times, names


def champ_raw(g, cls):
    return g.read(g.gp + CHAMP_TABLE + CHAMP_ROW[cls] * CHAMP_SIZE, 4 * CHAMP_SIZE)


# ---------------------------------------------------------------------------------------------
def scenario_menu():
    note("== menu: engine class menu (page 8)")
    restore()
    g = G.Game(NEW_EXE)
    try:
        for level, want in ((2, ("label", "label")), (3, ("button", "label")), (4, ("button", "button")),
                            (5, ("button", "button"))):
            set_i32(g, UNLOCKED, level)
            g.page(8)
            time.sleep(0.6)
            its = items(g)
            note("   highest unlocked class %d: %r" % (level, its))
            texts = [t for _, _, t in its]
            check("level %d: six class rows in order" % level,
                  [t.replace("<color 128 128 128 255>", "").replace("</color>", "") for t in texts[1:7]],
                  ["50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Tuning" if level >= 5 else ""])
            check("level %d: rows at" % level, [y for _, y, _ in its[1:7]], [218, 254, 290, 326, 362, 398])
            check("level %d: 'Tuning' is %s" % (level, "a button" if level >= 5 else "an empty label"),
                  its[6][0], 1 if level >= 5 else 0)
            kinds = tuple("label" if "<color" in t else "button" for t in texts[4:6])
            check("level %d: 200 cc / 250 cc are" % level, kinds, want)
            check("level %d: item 7 is 'Zurück'" % level, texts[7], "Zurück")
            check("level %d: the hint text is still there" % level, any("Leistungsklasse wählen kannst" in t for t in texts))
            g.shot(os.path.join(SHOTS, "c5_menu_level%d.png" % level))
            g.page(0)
            time.sleep(0.3)

        note("-- selecting (all unlocked)")
        for item, cls in ((5, 4), (4, 3), (1, 0)):
            set_i32(g, 0x10, 1)
            g.page(8)
            time.sleep(0.5)
            st = menu_select(g, item)
            check("item %d selects class %d and opens the next page" % (item, cls), (gp_i32(g, 0x10), st), (cls, 6))
            g.page(0)
            time.sleep(0.3)
        set_i32(g, 0x10, 1)
        g.page(8)
        time.sleep(0.5)
        st = menu_select(g, 6)
        check("item 6 ('Tuning') selects class 5 and opens the tuning page", (gp_i32(g, 0x10), st), (5, PAGE_TUNING))
        g.page(0)
        time.sleep(0.3)
        set_i32(g, 0x10, 1)
        g.page(8)
        time.sleep(0.5)
        st = menu_select(g, 7)
        check("item 7 ('Zurück') leaves the page without changing the class", (gp_i32(g, 0x10), st != 8), (1, True))
        note("   page after 'Zurück': %d" % st)

        note("-- the cursor starts on the class chosen last (1.13)")
        got = []
        for cls in range(6):
            set_i32(g, 0x10, cls)
            g.page(0)
            time.sleep(0.3)
            g.page(8)
            time.sleep(0.5)
            got.append(sel(g))
        check("class 0..5 chosen last: cursor on item class + 1", got, [1, 2, 3, 4, 5, 6])
        set_i32(g, UNLOCKED, 3)
        set_i32(g, 0x10, 4)
        g.page(0)
        time.sleep(0.3)
        g.page(8)
        time.sleep(0.5)
        check("250 cc chosen last but locked: cursor on 50 cc", sel(g), 1)
        set_i32(g, UNLOCKED, 5)

        note("-- a locked class cannot be chosen")
        set_i32(g, UNLOCKED, 3)
        set_i32(g, 0x10, 1)
        g.page(0)
        time.sleep(0.3)
        g.page(8)
        time.sleep(0.5)
        st = menu_select(g, 5, tries=3)
        note("   select on the greyed-out 250 cc row: class %d, page %d" % (gp_i32(g, 0x10), st))
    finally:
        g.kill()


def scenario_tt250():
    note("== tt250: 250 cc, Winter (track 2): no phantom-5-02.mhk2 yet")
    restore()
    p502 = phantom(4, 2)
    check("no phantom file before", os.path.exists(p502), False)
    g = G.Game(NEW_EXE)
    try:
        before = {c: hs_raw(g, c) for c in (0, 1, 2, 3, 5)}
        ph_before = {c: g.read(g.gp + G.PH_TABLE + ROW[c] * G.PH_SIZE, 8 * G.PH_SIZE) for c in (0, 1, 2, 3, 5)}
        check("100 cc row, upper half: placeholders before the first 250 cc run",
              round(struct.unpack_from("<f", table(g, 4, 2), 0x58)[0], 2), 639.99)
        g.start_time_trial(4, 1)
        check("race started", T.wait_racing(g))
        check("class in the game", gp_i32(g, 0x10), 4)
        check("no ghost (gp+54h)", T.ghost_flag(g), 0)
        up, written = T.finish(g, (50.0, 50.0, 50.0))
        check("new-phantom.mhk2 written", up and written)
        d = data(NEWP)
        check("new phantom: track/class", struct.unpack_from("<2i", d, 0x4C), (2, 4))
        check("first run creates phantom-5-02.mhk2", os.path.exists(p502) and data(p502) == d)
        check("table entry (slot 97) is the new header", table(g, 4, 2) == g.header())
        st = g.select(0)
        note("   after 'Weiter': page %s, 250 cc highscores %r" % (hex(st) if st else st, hs_entry(g, 4, 1)))
        check("'Weiter' -> name entry (first 250 cc time is a highscore)", st, 0x13)
        g.set_name("Zweifuenfzig")
        st = g.select(0)
        check("name confirmed -> result list", st, 0x0F)
        times, names = hs_entry(g, 4, 1)
        check("250 cc highscore entry", (150.0 in times, "Zweifuenfzig" in names), (True, True))
        check("phantom-5-02.mhk2 got the name", data(p502)[8:20], T.name12("Zweifuenfzig"))
        note("   result list: %r" % ([plain(t) for _, t in g.overlay_items()],))
        g.shot(os.path.join(SHOTS, "c5_result_250cc.png"))
        for c in (0, 1, 2, 3, 5):
            check("time trial records of class %d untouched" % c, hs_raw(g, c) == before[c])
            check("phantom headers of class %d untouched" % c,
                  g.read(g.gp + G.PH_TABLE + ROW[c] * G.PH_SIZE, 8 * G.PH_SIZE) == ph_before[c])

        note("-- 'Rennen wiederholen': the new ghost, then a slower run")
        g.select(0)
        check("race restarted", T.wait_racing(g))
        check("the new 250 cc ghost is loaded (gp+54h)", T.ghost_flag(g), 1)
        up, written = T.finish(g, (60.0, 60.0, 60.0))
        check("slower 250 cc run leaves the phantom alone", data(p502)[0x58:0x5C], struct.pack("<f", 150.0))
        st = g.select(0)
        if st == 0x13:
            g.set_name("Zweiter")
            st = g.select(0)
        n0 = g.init_count()
        g.select(2)
        check("back in the main menu", g.wait_menu(n0, 60))
        check("after the menu re-read the files: 250 cc header", round(struct.unpack_from("<f", table(g, 4, 2), 0x58)[0], 2), 150.0)
        check("... and its name", table(g, 4, 2)[8:20], T.name12("Zweifuenfzig"))

        note("-- highscore browser, 250 cc")
        g.page(0x17)
        time.sleep(0.5)
        g.write(g.menu + 0x1AC, struct.pack("<i", 4))
        g.page(0)
        time.sleep(0.3)
        g.page(0x17)
        time.sleep(0.8)
        rows = [plain(t) for _, t in g.menu_items()]
        note("   browser items: %r" % (rows,))
        check("browser shows the class name", any(t == "250 cc" or "250 cc" in t for t in rows))
        g.shot(os.path.join(SHOTS, "c5_browser_250cc.png"))
        g.page(0)
    finally:
        g.kill()
    s = data(os.path.join(GAME, "settings.dat"))
    e = s[HS_TABLE - 4 + 97 * HS_SIZE:HS_TABLE - 4 + 98 * HS_SIZE]
    check("settings.dat on disk: 250 cc record in slot 97 (100 cc row, track 34)",
          sorted(round(x, 2) for x in struct.unpack_from("<5f", e, 0))[:2], [150.0, 180.0])


def scenario_tt200():
    note("== tt200: 200 cc, Winter (track 2) still uses slot 161")
    restore()
    p402 = phantom(3, 2)
    g = G.Game(NEW_EXE)
    try:
        before = {c: hs_raw(g, c) for c in (0, 1, 2, 4, 5)}
        g.start_time_trial(3, 1)
        check("race started", T.wait_racing(g))
        up, written = T.finish(g, (50.0, 50.0, 50.0))
        check("new-phantom.mhk2 written", up and written)
        d = data(NEWP)
        check("new phantom: track/class", struct.unpack_from("<2i", d, 0x4C), (2, 3))
        check("first run creates phantom-4-02.mhk2", os.path.exists(p402) and data(p402) == d)
        check("table entry (slot 161) is the new header", table(g, 3, 2) == g.header())
        st = g.select(0)
        if st == 0x13:
            g.set_name("Zweihundert")
            st = g.select(0)
        times, names = hs_entry(g, 3, 1)
        check("200 cc highscore entry", (150.0 in times, "Zweihundert" in names), (True, True))
        for c in (0, 1, 2, 4, 5):
            check("time trial records of class %d untouched" % c, hs_raw(g, c) == before[c])
    finally:
        g.kill()


NAME_OFFSET, NAME_MARK_OFFSET, NAME_MARK = 0x2F10, 0x2F30, 0x454D414E   # the name typed last (patch 1.2)


def stored_name(g):
    if g.u32(g.gp + NAME_MARK_OFFSET) != NAME_MARK:
        return None
    return g.read(g.gp + NAME_OFFSET, 16).split(b"\0")[0].decode("cp1252")


def scenario_namefill():
    note("== namefill: the name page shows the name typed last; an empty name takes it")
    restore()
    g = G.Game(NEW_EXE)
    try:
        g.write(g.gp + NAME_OFFSET, b"Tester".ljust(16, b"\0"))
        g.write(g.gp + NAME_MARK_OFFSET, struct.pack("<I", NAME_MARK))
        g.start_time_trial(3, 1)
        check("race started", T.wait_racing(g))
        T.finish(g, (50.0, 50.0, 50.0))
        st = g.select(0)
        check("'Weiter' -> name page", st, 0x13)
        ov = g.overlay()                               # the result pages are the race's overlay menu
        check("the field holds the stored name, the cursor behind it",
              (O.read_str(g.h, ov + 0x17C), g.u32(ov + 0x174)), ("Tester", 6))
        g.set_name("")
        g.write(ov + 0x174, struct.pack("<i", 0))
        st = g.select(0)
        check("an empty name is confirmed -> result list", st, 0x0F)
        times, names = hs_entry(g, 3, 1)
        check("the highscore gets the stored name", ("Tester" in names, stored_name(g)), (True, "Tester"))
        n0 = g.init_count()
        g.select(2)
        check("back in the main menu", g.wait_menu(n0, 60))
        texts = [t for _, _, t in items(g)]
        check("after a race the main menu shows the patch version", any(t.startswith("Patch 1.") for t in texts), True)
        note("-- championship name entry")
        trophy_page(g, 4, 2, 4, 0x1F)
        g.write(g.gp + 0x1C4, struct.pack("<f", 500.5))
        set_i32(g, 0x1E0, 38)
        st = menu_select(g, 0)
        check("'Weiter' on the trophy page -> name page", st, 0x13)
        check("the field holds the stored name", typed_name(g), "Tester")
        set_menu_name(g, "Meisterin")
        # a real key is seen by the game's name page and by the patch's hook; the test build feeds
        # them from two slots, so both get the key
        g.write(O.MENU_INJ + 4 * O.KEYS["select"], struct.pack("<f", 1.0))
        menu_select(g, 0, tries=1)
        points, times, names = champ_entry(g, 4, 2)
        check("the championship entry has the typed name, and it is stored for next time",
              ("Meisterin" in names, stored_name(g)), (True, "Meisterin"))
        g.page(0)
        time.sleep(0.6)
        texts = [t for _, _, t in items(g)]
        check("the main menu shows the patch version", any(t.startswith("Patch 1.") for t in texts), True)
        note("   main menu: %r" % (texts,))
        g.shot(os.path.join(SHOTS, "main_menu_version.png"))
    finally:
        g.kill()


def km_field(name, exe=None):
    """The address of a field of the section .mod200d (KART_MEM) in exe, else in the exe of the game started last, else in NEW_EXE."""
    from mhk2patch.pe import PE
    data = open(exe or G.Game.last_exe or NEW_EXE, "rb").read()
    rva = next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
    at = 0x400000 + rva
    for field, size in P.KART_MEM:
        if field == name:
            return at
        at += size
    raise KeyError(name)


def trophy_page(g, cls, champ, level, mask, rank=0):
    """Open the championship trophy page as if the player had just finished a championship."""
    g.page(0)
    time.sleep(0.3)
    set_i32(g, 0x1C, 1)                    # championship, one player
    set_i32(g, 0x10, cls)
    set_i32(g, 0x24, champ)
    set_i32(g, UNLOCKED, level)
    set_i32(g, MASK, mask)
    order = [k for k in range(7)]
    order.remove(0)
    order.insert(rank, 0)                  # kart 0 (the player) at this rank
    g.write(g.gp + 0x1FC, struct.pack("<7i", *order))
    # since 1.14 the trophy page takes the place from the patch's standings of all karts
    g.write(km_field("km_order"), struct.pack("<7i", *order))
    g.write(km_field("km_n"), struct.pack("<i", 7))
    g.write(km_field("km_humans"), struct.pack("<i", 1))
    g.page(0x1B)
    time.sleep(0.8)
    return [t for _, _, t in items(g)]


def scenario_champ():
    note("== champ: unlock chain, messages, championship highscores")
    restore()
    g = G.Game(NEW_EXE)
    try:
        note("   championship id table at gp+FCB8h: %r" % (struct.unpack("<8i", g.read(g.gp + 0xFCB8, 32)),))
        msg1 = "Du hast die erste Meisterschaft<br>in der %scc-Klasse freigeschaltet!"
        msg2 = "Du hast die zweite Meisterschaft<br>in der %scc-Klasse freigeschaltet!"
        cases = (
            # class, championship, level, mask -> message, level after, mask after
            (0, 3, 0, 0x00, msg1 % "100", 1, 0x00),
            (1, 3, 1, 0x00, msg1 % "150", 2, 0x00),
            (2, 3, 2, 0x00, msg1 % "200", 3, 0x00),
            (3, 3, 3, 0x00, msg1 % "250", 4, 0x00),
            (4, 3, 4, 0x00, TUNING_UNLOCKED, 5, 0x00),
            (4, 3, 5, 0x00, None, 5, 0x00),          # the tuning class is open already
            (5, 3, 5, 0x00, None, 5, 0x00),          # nothing behind the tuning class
            (3, 3, 4, 0x00, None, 4, 0x00),          # 250 cc is open already
            (0, 2, 0, 0x00, msg2 % "50", 0, 0x01),
            (1, 2, 4, 0x01, msg2 % "100", 4, 0x03),
            (2, 2, 4, 0x03, msg2 % "150", 4, 0x07),
            (3, 2, 4, 0x07, msg2 % "200", 4, 0x0F),
            (4, 2, 4, 0x0F, msg2 % "250", 4, 0x1F),
            (4, 2, 4, 0x1F, None, 4, 0x1F),          # second win: nothing new
        )
        for cls, champ, level, mask, want, level2, mask2 in cases:
            texts = trophy_page(g, cls, champ, level, mask)
            got = [t for t in texts if "freigeschaltet" in t]
            label = "class %d, championship %d, level %d, mask %02X" % (cls, champ, level, mask)
            check(label + ": message", got, [want] if want else [])
            check(label + ": level/mask afterwards", (gp_i32(g, UNLOCKED), gp_i32(g, MASK)), (level2, mask2))
            if cls in (3, 4) and want:
                time.sleep(0.5)                    # c5_unlock_c4_m3.png: the tuning class
                g.shot(os.path.join(SHOTS, "c5_unlock_c%d_m%d.png" % (cls, champ)))
        texts = trophy_page(g, 3, 3, 3, 0x0F, rank=1)
        check("second place unlocks nothing", ([t for t in texts if "freigeschaltet" in t], gp_i32(g, UNLOCKED)), ([], 3))

        note("-- track locks follow the mask bit of the class (track menu, track 6)")
        set_i32(g, UNLOCKED, 4)
        for cls, mask, want in ((4, 0x0F, "locked"), (4, 0x1F, "open"), (3, 0x17, "locked"), (3, 0x1F, "open"), (1, 0x1D, "locked")):
            set_i32(g, MASK, mask)
            set_i32(g, 0x10, cls)
            set_i32(g, 0x1C, 0)
            set_i32(g, 0x20, 5)
            g.page(0)
            time.sleep(0.3)
            g.page(7)                      # track menu
            time.sleep(0.6)
            rows = items(g)
            grey = [t for _, _, t in rows if "<color 128 128 128 255>" in t]
            note("   class %d, mask %02X: %r" % (cls, mask, [t for _, _, t in rows]))
            check("class %d, mask %02X: track 6 is %s" % (cls, mask, want), len(grey) > 0, want == "locked")
        g.page(0)

        note("-- championship highscore of 250 cc")
        before = {c: champ_raw(g, c) for c in (0, 1, 2, 3)}
        texts = trophy_page(g, 4, 2, 4, 0x1F)
        g.write(g.gp + 0x1C4, struct.pack("<f", 512.25))     # total time of kart 0
        set_i32(g, 0x1E0, 37)                                # its points
        st = menu_select(g, 0)
        check("'Weiter' on the trophy page -> name entry (new championship highscore)", st, 0x13)
        set_menu_name(g, "Meister250")
        st = menu_select(g, 0, tries=1)
        note("   page after confirming the name: %#x, menu result code %d" % (st, struct.unpack("<i", g.read(g.menu + 0x160, 4))[0]))
        points, times, names = champ_entry(g, 4, 2)
        note("   250 cc championship 2 entry (slot 32): %r %r %r" % (points, times, names))
        check("250 cc championship entry holds the result once",
              (points.count(37), times.count(512.25), names.count("Meister250")), (1, 1, 1))
        for c in (0, 1, 2, 3):
            check("championship records of class %d untouched" % c, champ_raw(g, c) == before[c])
        g.page(0)
        time.sleep(0.3)
        g.page(0x19)
        time.sleep(0.5)
        g.write(g.menu + 0x1AC, struct.pack("<i", 4))
        g.page(0)
        time.sleep(0.3)
        g.page(0x19)
        time.sleep(0.8)
        rows = [plain(t) for _, t in g.menu_items()]
        note("   championship browser items: %r" % (rows,))
        check("championship browser shows class and name", (any("250 cc" in t for t in rows), any("Meister250" in t for t in rows)), (True, True))
        g.shot(os.path.join(SHOTS, "c5_champ_browser_250cc.png"))
        g.page(0)

        note("-- championship highscore of the tuning class")
        before = {c: champ_raw(g, c) for c in (0, 1, 2, 3, 4)}
        texts = trophy_page(g, 5, 3, 4, 0x3F)
        check("tuning class, championship 3: no unlock message, level unchanged",
              ([t for t in texts if "freigeschaltet" in t], gp_i32(g, UNLOCKED)), ([], 4))
        g.write(g.gp + 0x1C4, struct.pack("<f", 433.5))
        set_i32(g, 0x1E0, 40)
        st = menu_select(g, 0)
        check("'Weiter' on the trophy page -> name entry", st, 0x13)
        set_menu_name(g, "Tuner")
        menu_select(g, 0, tries=1)
        points, times, names = champ_entry(g, 5, 3)
        note("   tuning class championship 3 entry (slot 13): %r %r %r" % (points, times, names))
        check("tuning class championship entry holds the result once",
              (points.count(40), times.count(433.5), names.count("Tuner")), (1, 1, 1))
        for c in (0, 1, 2, 3, 4):
            check("championship records of class %d untouched" % c, champ_raw(g, c) == before[c])
        g.page(0)
        champ_custom_cases(g)
    finally:
        g.kill()


def entry_at(g, index):
    """Championship table entry `index` (0..59): points, times, names."""
    e = g.read(g.gp + CHAMP_TABLE + index * CHAMP_SIZE, CHAMP_SIZE)
    return (list(struct.unpack_from("<5i", e, 0x14)), [round(x, 2) for x in struct.unpack_from("<5f", e, 0)],
            [e[0x28 + 16 * i:0x38 + 16 * i].split(b"\0")[0].decode("cp1252", "replace") for i in range(5)])          # (settings lie in unused entries)


def set_gegner(g, karts=7, tempo=OPP_STD, new=0, startpos=0, perchar=0, char_tempo=None, char_on=None, sizes=None,
               chars_preset=0):
    """Write the settings of "Gegner" and "Fahrer" with every marker (#41 points 3 and 4; sizes:
    the seven of "Größe" and "Du"; chars_preset: the entry of the list "Fahrer", 0 = Geändert)."""
    set_i32(g, P.CHARS_PRESET_VALUE, chars_preset)
    for off, value in ((P.KARTS_VALUE, karts), (P.KARTS_MARK, P.KARTS_MAGIC), (P.OPP_VALUE, tempo),
                       (P.STD_MARK, P.STD_MAGIC), (P.NEW_VALUE, new), (P.NEW_MARK, P.NEW_MAGIC),
                       (P.STARTPOS_VALUE, startpos), (P.STARTPOS_MARK, P.STARTPOS_MAGIC),
                       (P.PERCHAR_VALUE, perchar), (P.CHARS_MARK, P.CHARS_MAGIC), (P.CHARS_ON_MARK, P.CHARS_ON_MAGIC),
                       (P.CHARS_SIZE_MARK, P.CHARS_SIZE_MAGIC)):
        set_i32(g, off, value)
    for c in range(P.CHARS):
        set_i32(g, P.CHAR_TEMPO_VALUES + 4 * c, (char_tempo or [OPP_STD] * P.CHARS)[c])
        set_i32(g, P.CHAR_ON_VALUES + 4 * c, (char_on or [1] * P.CHARS)[c])
    for c in range(P.CHARS + 1):
        set_i32(g, P.CHAR_SIZE_VALUES + 4 * c, (sizes or [P.SIZE_STD] * (P.CHARS + 1))[c])


def champ_custom_cases(g):
    note("-- championship lists of own Gegner settings (#41 point 3)")
    std = [OPP_STD] * P.CHARS
    tempo1 = list(std)
    tempo1[4] = 100
    off1 = [1] * P.CHARS
    off1[2] = 0
    big = [P.SIZE_STD] * (P.CHARS + 1)
    big[3] = 200
    du50 = [P.SIZE_STD] * P.CHARS + [50]
    cases = (
        # class, championship, settings, custom?, name, points
        (4, 2, dict(karts=13), True, "Viele13", 61),
        (4, 2, dict(new=6, startpos=1), False, "Verbess", 38),
        (2, 3, dict(tempo=100), True, "Tempo100", 39),
        (2, 3, dict(karts=P.KARTS_RANDOM), True, "Zufall", 44),
        (5, 2, dict(perchar=P.PERCHAR_ON, char_tempo=std), False, "EigenStd", 36),
        (5, 2, dict(perchar=P.PERCHAR_ON, char_tempo=tempo1), True, "EigenT", 47),
        (0, 2, dict(perchar=P.PERCHAR_ON, char_on=off1), True, "OhneFig", 45),
        (0, 2, dict(perchar=P.PERCHAR_OFF, char_tempo=tempo1, char_on=off1), False, "FigAus", 35),
        (3, 3, dict(perchar=P.PERCHAR_ON, char_tempo=list(P.CHAR_PRESETS[2][2])), True, "Umgek", 50),
        (4, 3, dict(perchar=P.PERCHAR_ON, sizes=big), True, "Riese", 52),           # #41 point 4
        (1, 2, dict(perchar=P.PERCHAR_ON, sizes=du50), True, "Klein", 41),
        (1, 2, dict(perchar=P.PERCHAR_OFF, sizes=big), False, "GrAus", 37),
        (3, 2, dict(tempo=200, new=6, perchar=P.PERCHAR_ON, char_tempo=std), False, "TempoWeg", 43),   # hidden rows do not count
    )
    for k, (cls, champ, settings, custom, name, points) in enumerate(cases):
        want = P.champ_index(cls, champ, custom)
        other = P.champ_index(cls, champ, not custom)
        check("model.opp_custom of case %s" % name,
              P.opp_custom(settings.get("karts", 7), settings.get("tempo", OPP_STD), settings.get("perchar", 0),
                           settings.get("char_tempo"), settings.get("char_on"), settings.get("sizes")), custom)
        before = {i: entry_at(g, i) for i in range(60) if i != want}
        trophy_page(g, cls, champ, 5, 0x3F)
        set_gegner(g, **settings)
        t = 400.0 + k
        g.write(g.gp + 0x1C4, struct.pack("<f", t))
        set_i32(g, 0x1E0, points)
        st = menu_select(g, 0)
        check("%s: 'Weiter' -> name entry" % name, st, 0x13)
        set_menu_name(g, name)
        menu_select(g, 0, tries=1)
        p, ts, ns = entry_at(g, want)
        note("   %s: class %d, championship %d, %s list (entry %d): %r %r" % (name, cls, champ, "custom" if custom else "stock", want, p, ns))
        check("%s goes to the %s list (entry %d) once" % (name, "custom" if custom else "stock", want),
              (p.count(points), ts.count(t), ns.count(name)), (1, 1, 1))
        check("%s: every other entry untouched (also %d)" % (name, other),
              [i for i in before if entry_at(g, i) != before[i]], [])
        g.page(0)
        time.sleep(0.3)
    set_gegner(g)

    note("-- the browser shows the custom list of 250 cc")
    g.page(0x19)
    time.sleep(0.5)
    g.write(g.menu + 0x1AC, struct.pack("<i", P.CH_CUSTOM0 + 4))
    g.write(g.menu + 0x1A8, struct.pack("<i", 0))        # Meisterschaft 1
    g.page(0)
    time.sleep(0.3)
    g.page(0x19)
    time.sleep(0.8)
    rows = [plain(t) for _, t in g.menu_items()]
    note("   items: %r" % (rows,))
    check("custom list of 250 cc: title and the result with 13 karts",
          (any("250 cc: eigene Einstellungen" in t for t in rows), any("Viele13" in t for t in rows),
           any("Verbess" in t for t in rows)), (True, True, False))
    g.shot(os.path.join(SHOTS, "c5_champ_browser_250cc_custom.png"))
    g.page(0)


def scenario_oldsave():
    note("== oldsave: settings.dat with 200 cc unlocked (as patch 1.2 left it)")
    restore()
    s = bytearray(data(os.path.join(GAME, "settings.dat")))
    note("   highest unlocked class in the pristine file: %d" % struct.unpack_from("<i", s, UNLOCKED - 4)[0])
    g = G.Game(NEW_EXE)
    try:
        check("level read from the file", gp_i32(g, UNLOCKED), 3)
        g.page(8)
        time.sleep(0.6)
        texts = [t for _, _, t in items(g)]
        check("200 cc selectable, 250 cc greyed out, tuning hidden", ["<color" in t for t in texts[4:6]] + [texts[6]],
              [False, True, ""])
        g.shot(os.path.join(SHOTS, "c5_menu_oldsave.png"))
        g.page(0)
    finally:
        g.kill()
    import subprocess
    out = subprocess.run([sys.executable, T.PATCHER, "--unlock", os.path.join(GAME, "settings.dat")], capture_output=True, text=True)
    note("   " + (out.stdout + out.stderr).strip())
    s = data(os.path.join(GAME, "settings.dat"))
    check("--unlock sets the level to 4 and opens championship 2 of 50 cc to 250 cc",
          struct.unpack_from("<iI", s, UNLOCKED - 4), (4, struct.unpack_from("<I", s, MASK - 4)[0] | 0x1F))
    check("... mask bits 0..4 set", struct.unpack_from("<I", s, MASK - 4)[0] & 0x1F, 0x1F)
    out = subprocess.run([sys.executable, T.PATCHER, "--unlock-tuning", os.path.join(GAME, "settings.dat")], capture_output=True, text=True)
    note("   " + (out.stdout + out.stderr).strip())
    s = data(os.path.join(GAME, "settings.dat"))
    check("--unlock-tuning sets the level to 5", struct.unpack_from("<i", s, UNLOCKED - 4)[0], 5)
    # "Riesen" and "Zwerge" chosen by a build before their sizes of now (150 and 50 %, up to 1.14-pre400): the values of now, still chosen
    for entry, size in ((P.CHARS_GIANTS, 150), (P.CHARS_DWARFS, 50), (0, 150)):
        restore()
        g = G.Game(NEW_EXE)
        try:
            g.page(PAGE_CHAMP)                                 # the markers first
            time.sleep(0.6)
            now = list(P.char_preset_values(entry or P.CHARS_GIANTS))
            old = [size if 21 <= k < 28 else v for k, v in enumerate(now)]
            g.write(g.gp + P.CHAR_TEMPO_VALUES, struct.pack("<29i", *old))
            set_i32(g, P.CHARS_PRESET_VALUE, entry)
            g.page(0)
            time.sleep(0.4)
            g.page(PAGE_CHAMP)
            time.sleep(0.6)
            got = [gp_i32(g, P.CHAR_TEMPO_VALUES + 4 * k) for k in range(29)]
            check("Fahrer, entry %d with the sizes %d %%: %s" % (entry, size, "the preset's values of now" if entry else "own values stay"),
                  (got, chars_preset(g)), (now if entry else old, entry))
        finally:
            g.kill()


UNLOCK_MARK, UNLOCK_MAGIC = STD_MARK + 4, 0x49455246            # "FREI": the switch "Alles freigeschaltet" (patch 1.10)


def unlock_on(g):
    return g.u32(g.gp + UNLOCK_MARK) == UNLOCK_MAGIC


def options_key(g, item, key):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.2)
    g.write(O.MENU_INJ + 4 * O.KEYS[key], struct.pack("<f", 1.0))
    time.sleep(0.5)


def class_rows(g):
    """The class menu's six rows: 'button', 'grey' or 'hidden' each."""
    g.page(0)
    time.sleep(0.3)
    g.page(8)
    time.sleep(0.6)
    its = items(g)
    return [("hidden" if not t else "grey" if "<color 128" in t else "button") if typ in (0, 1) else "?"
            for typ, _, t in its[1:7]]


def track6_open(g, cls):
    set_i32(g, 0x10, cls)
    set_i32(g, 0x1C, 0)
    set_i32(g, 0x20, 5)
    g.page(0)
    time.sleep(0.3)
    g.page(7)                              # track menu, track 6
    time.sleep(0.6)
    return not any("<color 128 128 128 255>" in t for _, _, t in items(g))


def scenario_unlockall():
    note("== unlockall: the switch 'Alles freigeschaltet' on the options page")
    restore()
    g = G.Game(NEW_EXE)
    try:
        set_i32(g, UNLOCKED, 0)            # a new player: only 50 cc, championship 1
        set_i32(g, MASK, 0)
        check("the switch is off in the fixture's save", unlock_on(g), False)
        g.page(1)
        time.sleep(0.5)
        its = items(g)
        note("   %r" % (its,))
        phys_txt = "Aus" if g.u32(g.gp + 0x4C) >> 8 == 0x46464F else "An"   # on unless "OFF" (1.14)
        check("options page (1.11): two orange headings, one white line per setting, 'Zurück' last",
              [(typ, t) for typ, _, t in its[:13]],
              [(0, "Ton und Bild"), (3, "Musik: 0 %"), (0, ""), (3, "Effekte: 0 %"),
               (1, "Auflösung: Wählen"), (0, "Spiel"), (3, "Qualität: Hoch"), (3, "Sprache: Deutsch"),
               (3, "Alles freigeschaltet: Aus"), (3, "60-FPS-Fahrphysik: " + phys_txt), (3, "V1.1-Daten: Aus"),
               (3, "Nach Updates suchen: An"), (1, "Zurück")])
        check("row positions", [y for _, y, _ in its[:13]], [112, 148, 148, 182, 216, 300, 250, 336, 370, 404, 438, 472, 524])
        g.shot(os.path.join(SHOTS, "unlock_options_off.png"))

        phys0 = g.u32(g.gp + 0x4C)
        options_key(g, P.OPTIONS_ITEM_UNLOCK, "select")
        check("select switches it on", (unlock_on(g), items(g)[P.OPTIONS_ITEM_UNLOCK][2]), (True, "Alles freigeschaltet: An"))
        check("... and leaves the physics switch alone", g.u32(g.gp + 0x4C), phys0)
        options_key(g, P.OPTIONS_ITEM_UNLOCK, "left")
        check("left switches it off", (unlock_on(g), items(g)[P.OPTIONS_ITEM_UNLOCK][2]), (False, "Alles freigeschaltet: Aus"))
        options_key(g, P.OPTIONS_ITEM_UNLOCK, "right")
        check("right switches it on", (unlock_on(g), items(g)[P.OPTIONS_ITEM_UNLOCK][2]), (True, "Alles freigeschaltet: An"))
        g.shot(os.path.join(SHOTS, "unlock_options_on.png"))
        options_key(g, P.OPTIONS_ITEM_PHYS, "select")
        check("the physics switch still flips on its own", (g.u32(g.gp + 0x4C) != phys0, unlock_on(g)), (True, True))
        check("... with its text", items(g)[P.OPTIONS_ITEM_PHYS][2], "60-FPS-Fahrphysik: " + ("An" if phys_txt == "Aus" else "Aus"))
        options_key(g, P.OPTIONS_ITEM_PHYS, "select")
        on = lambda v: v >> 8 != 0x46464F                  # on unless "OFF" (1.14): no marker and "60F" are both on
        check("... and back", (on(g.u32(g.gp + 0x4C)), g.u32(g.gp + 0x4C) & 0xFF), (on(phys0), phys0 & 0xFF))

        check("on: every class is a button", class_rows(g), ["button"] * 6)
        g.shot(os.path.join(SHOTS, "unlock_classes_on.png"))
        st = menu_select(g, 6)
        check("on: 'Tuning' opens the tuning page", (gp_i32(g, 0x10), st), (5, PAGE_TUNING))
        check("on: track 6 is open in 50 cc and 250 cc", (track6_open(g, 0), track6_open(g, 4)), (True, True))
        set_i32(g, 0x10, 2)
        g.page(0)
        time.sleep(0.3)
        g.page(PAGE_CHAMP)
        time.sleep(0.8)
        check("on: the championship page has the button 'Erweitert'", [t for _, _, t in items(g)[9:10]], ["Erweitert"])
        g.page(0)
        time.sleep(0.3)
        check("on: the progress itself is untouched", (gp_i32(g, UNLOCKED), gp_i32(g, MASK) & 0x1F), (0, 0))

        g.write(g.gp + UNLOCK_MARK, struct.pack("<I", 0))
        check("off: only 50 cc, 100 cc / 150 cc / 200 cc / 250 cc grey, tuning hidden", class_rows(g),
              ["button", "grey", "grey", "grey", "grey", "hidden"])
        check("off: track 6 is locked in 50 cc", track6_open(g, 0), False)
        set_i32(g, UNLOCKED, 3)
        set_i32(g, MASK, 0x05)
        check("off: the real progress shows again (level 3)", class_rows(g), ["button"] * 4 + ["grey", "hidden"])
        check("off: track 6 follows the mask (50 cc open, 100 cc locked)", (track6_open(g, 0), track6_open(g, 1)), (True, False))
        g.page(0)
        time.sleep(0.3)

        note("-- the switch is saved with settings.dat and loaded again")
        g.write(g.gp + UNLOCK_MARK, struct.pack("<I", UNLOCK_MAGIC))
        g.start_time_trial(0, 0)           # leaving the menu writes settings.dat
        time.sleep(1.0)
    finally:
        g.kill()
    s = data(os.path.join(GAME, "settings.dat"))
    check("settings.dat holds the switch and the real progress",
          (s[UNLOCK_MARK - 4:UNLOCK_MARK], struct.unpack_from("<i", s, UNLOCKED - 4)[0]), (b"FREI", 3))
    g = G.Game(NEW_EXE)
    try:
        check("after a restart the switch is on", unlock_on(g))
        g.page(1)
        time.sleep(0.5)
        check("... and the options page says so", items(g)[P.OPTIONS_ITEM_UNLOCK][2], "Alles freigeschaltet: An")
        check("... and every class is a button", class_rows(g), ["button"] * 6)
        g.page(0)
    finally:
        g.kill()


V11_MARK, V11_MAGIC = 0x2DA0, 0x44313156        # the switch "V1.1-Daten" (patch 1.11)
VERSION_DIGIT = 0x005C38BB                      # "V1.0" / "V1.1": version_detect writes "1" with the V1.1 data


def v11_on(g):
    return g.u32(g.gp + V11_MARK) == V11_MAGIC


def v11_loaded(g):
    return g.read(VERSION_DIGIT, 1) == b"1"


FILEMGR_PTR = 0x005E8508                        # FileManager*; its archives: vector at +8 / +0Ch, 54h bytes each


def archive_count(g):
    fm = g.u32(FILEMGR_PTR)
    return (g.u32(fm + 0xC) - g.u32(fm + 8)) // 0x54


def v11_builtin():
    """True when the game folder's mhk2-00.dat has the V1.1 files itself (the English game)."""
    import datlist
    entries = datlist.read_index(os.path.join(GAME, "data", "mhk2-00.dat"))[3]
    size = {name: sz for name, _, sz, _ in entries}
    return size.get(r"data\mk2\level01\objects\collision_border.dff") == 29772


def scenario_v11_builtin():
    """V1.1 built into mhk2-00.dat: the options line is a grey label 'An (Spieldaten)', nothing
    switches it, and mhk2-01.dat is mounted even with the switch off in settings.dat."""
    note("== v11 (built into mhk2-00.dat): always on")
    g = G.Game(NEW_EXE)
    try:
        check("the fixture's save (switch off): mhk2-01.dat mounted anyway, V1.1",
              (v11_on(g), archive_count(g), v11_loaded(g)), (False, 2, True))
        g.page(1)
        time.sleep(0.5)
        it = items(g)[P.OPTIONS_ITEM_V11]
        check("the options line: a label 'An (Spieldaten)', grey", (it[0], "An (Spieldaten)" in it[2], "<color 160 160 160 255>" in it[2]),
              (0, True, True))
        for key in ("select", "left", "right"):
            options_key(g, P.OPTIONS_ITEM_V11, key)
            check("%s: nothing switches" % key, (v11_on(g), "An (Spieldaten)" in items(g)[P.OPTIONS_ITEM_V11][2]), (False, True))
        g.shot(os.path.join(SHOTS, "v11_builtin.png"))
        g.page(0)
        time.sleep(0.3)
    finally:
        g.kill()


def scenario_v11():
    note("== v11: the switch 'V1.1-Daten' (options page) and the mount of data\\mhk2-01.dat")
    import paths
    restore()
    dst = os.path.join(GAME, "data", "mhk2-01.dat")
    shutil.copyfile(paths.v11_data(), dst)
    restart = " (Neustart)"
    if v11_builtin():
        try:
            scenario_v11_builtin()
        finally:
            os.remove(dst)
            restore()
        return
    try:
        g = G.Game(NEW_EXE)
        try:
            check("the fixture's save: the switch off, mhk2-01.dat not mounted", (v11_on(g), v11_loaded(g)), (False, False))
            g.page(1)
            time.sleep(0.5)
            check("the options page says 'Aus'", items(g)[P.OPTIONS_ITEM_V11][2], "V1.1-Daten: Aus")
            options_key(g, P.OPTIONS_ITEM_V11, "select")
            check("select: on, after a restart", (v11_on(g), items(g)[P.OPTIONS_ITEM_V11][2]), (True, "V1.1-Daten: An" + restart))
            options_key(g, P.OPTIONS_ITEM_V11, "left")
            check("left: off again, no hint", (v11_on(g), items(g)[P.OPTIONS_ITEM_V11][2]), (False, "V1.1-Daten: Aus"))
            options_key(g, P.OPTIONS_ITEM_V11, "right")
            check("right: on", (v11_on(g), items(g)[P.OPTIONS_ITEM_V11][2]), (True, "V1.1-Daten: An" + restart))
            g.shot(os.path.join(SHOTS, "v11_options_on.png"))
            g.start_time_trial(0, 0)       # leaving the menu writes settings.dat
            time.sleep(1.0)
        finally:
            g.kill()
        s = data(os.path.join(GAME, "settings.dat"))
        check("settings.dat holds the switch", s[V11_MARK - 4:V11_MARK], b"V11D")
        g = G.Game(NEW_EXE)
        try:
            check("after a restart mhk2-01.dat is mounted (phantoms say V1.1)", (v11_on(g), v11_loaded(g)), (True, True))
            g.page(1)
            time.sleep(0.5)
            check("... and the options page says 'An' without the hint", items(g)[P.OPTIONS_ITEM_V11][2], "V1.1-Daten: An")
            options_key(g, P.OPTIONS_ITEM_V11, "select")
            check("off: the hint, the data stay until the restart", (items(g)[P.OPTIONS_ITEM_V11][2], v11_loaded(g)),
                  ("V1.1-Daten: Aus" + restart, True))
            options_key(g, P.OPTIONS_ITEM_V11, "select")
            g.page(0)
            time.sleep(0.3)
        finally:
            g.kill()
        for track in range(8):             # every track loads and runs on the V1.1 data (250 cc, full throttle)
            g = G.Game(NEW_EXE)
            try:
                g.start_time_trial(4, track)
                g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
                time.sleep(8.0)
                check("track %d runs on the V1.1 data (V1.1: %s, race time %.1f s)" % (track + 1, v11_loaded(g), g.race_time()),
                      v11_loaded(g) and g.race_time() > 5.0 and H.alive())
            finally:
                g.kill()
        s = bytearray(data(os.path.join(GAME, "settings.dat")))
        s[V11_MARK - 4:V11_MARK] = b"\0\0\0\0"
        open(os.path.join(GAME, "settings.dat"), "wb").write(s)
        g = G.Game(NEW_EXE)
        try:
            check("switched off in settings.dat: mhk2-01.dat is skipped", (v11_on(g), v11_loaded(g), archive_count(g)), (False, False, 1))
        finally:
            g.kill()
    finally:
        os.remove(dst)
        restore()


def scenario_browser():
    note("== browser: left / right on the class row of the highscore browsers (tuning class open; the")
    note("   time trial lists of its presets and the hidden class: hs_presets_test.py)")
    restore()
    names = ["50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Tuning"]
    names = {**dict(enumerate(names)), **{P.CH_CUSTOM0 + c: n + ": eigene Einstellungen" for c, n in enumerate(names)}}
    order = list(P.CH_ORDER)            # 0..5, then the lists of own Gegner settings (#41 point 3)
    g = G.Game(NEW_EXE)
    try:
        set_i32(g, UNLOCKED, 5)
        for state, what in ((0x19, "championship lists"),):
            g.page(state)
            time.sleep(0.5)
            g.write(g.menu + 0x1AC, struct.pack("<i", 0))
            g.page(0)
            time.sleep(0.3)
            g.page(state)
            time.sleep(0.6)
            for key, want in (("right", order[1:] + order[-1:]), ("left", order[-2::-1] + order[:1])):     # it stops at both ends
                seen, shown = [], []
                for _ in range(len(order)):
                    g.write(g.menu + 0x148, struct.pack("<i", 1))            # the class row
                    g.write(O.MENU_INJ + 4 * O.KEYS[key], struct.pack("<f", 1.0))
                    time.sleep(0.7)
                    seen.append(struct.unpack("<i", g.read(g.menu + 0x1AC, 4))[0])
                    shown.append(plain(g.menu_items()[1][1]))
                check("%s, %d times %s: class" % (what, len(order), key), seen, want)
                check("%s, %d times %s: class name shown" % (what, len(order), key), shown, [names[c] for c in want])
            g.page(0)
            time.sleep(0.3)
    finally:
        g.kill()


def tune_values(g):
    return struct.unpack("<8i", g.read(g.gp + TUNE_VALUES, 32))


def opp(g):
    """The ninth tuning value, "Gegner"."""
    return struct.unpack("<i", g.read(g.gp + TUNE_VALUES + 32, 4))[0]


def tune_all(g):
    return tune_values(g) + (opp(g),)


def improved(g):
    """The second row of "Gegner": how many computer karts drive the learned way (patch 1.10)."""
    return struct.unpack("<i", g.read(g.gp + NEW_VALUE, 4))[0]


def set_opp(g, tempo):
    """Writes "Tempo" of "Gegner" (OPP_STD = "Standard") with the marker that makes it count."""
    g.write(g.gp + TUNE_VALUES + 32, struct.pack("<i", tempo))
    g.write(g.gp + STD_MARK, struct.pack("<I", STD_MAGIC))
    if g.u32(g.gp + NEW_MARK) != NEW_MAGIC:
        g.write(g.gp + NEW_VALUE, struct.pack("<i", 0))
        g.write(g.gp + NEW_MARK, struct.pack("<I", NEW_MAGIC))


def set_improved(g, n):
    if g.u32(g.gp + STD_MARK) != STD_MAGIC:
        set_opp(g, OPP_STD)
    g.write(g.gp + NEW_VALUE, struct.pack("<i", n))
    g.write(g.gp + NEW_MARK, struct.pack("<I", NEW_MAGIC))


def set_tune(g, values):
    """Writes the tuning values; seven values (a set from before 1.7) get gravity 100 %. A ninth
    value is "Tempo" of "Gegner"; without one it stays as it is."""
    values = tuple(values) + (100,) * (8 - len(values))
    g.write(g.gp + TUNE_VALUES, struct.pack("<8i", *values[:8]))
    if len(values) > 8:
        set_opp(g, values[8])
    g.write(g.gp + TUNE_MARK, struct.pack("<I", TUNE_MAGIC))
    g.write(g.gp + VALUES8_MARK, struct.pack("<I", VALUES8_MAGIC))     # else the game converts them as a 1.6 save
    g.write(g.gp + OPP_MARK, struct.pack("<I", OPP_MAGIC))             # ... or as a 1.8 save


# the line at the defaults (as plain() leaves it), with the top speed of the fixture's character (Moorhuhn)
LIMIT_DEFAULT = "Anspruch 0 (Am Limit ab 24), Risiko 0<br>Top speed: ca. 220 km/h"


def p9(k):
    """The eight values of preset k (up to 1.9 a preset had "Tempo" as a ninth)."""
    return TUNE_PRESETS[k][1]


def preset_name(values):
    return next((n for n, v in TUNE_PRESETS if v == tuple(values)), "Ungespeichert")


def kart_texts(values):
    """What the seven rows of the page "Kart" should read for these values."""
    return ["Übersetzung: %d.%02d" % divmod(values[0], 100)] + ["%s: %d %%" % (n, v) for n, v in zip(ROW_NAMES, values[1:7])]


def world_texts(values):
    return ["Schwerkraft: %d %%" % values[7]]


def opp_texts(values):
    return ["Tempo: Standard" if values[8] == OPP_STD else "Tempo: %d %%" % values[8]]


OPP_TAB_TEXT = "Wie viele Karts fahren gegen dich,<br>wo startest du, und wie schnell sind die Gegner?"


def opp_line(tempo=OPP_STD, new=0):
    """The changed values of "Gegner" in one line, as the championship page and the pause page show them ("": none)."""
    return ", ".join(["Tempo %d %%" % tempo] * (tempo != OPP_STD) + ["verbessert %d" % new] * (new > 0))


def chars_values(g):
    """The 14 values of "Fahrer" in the rows: "Tempo", then "Verbessert" of the seven characters."""
    return [gp_i32(g, P.CHAR_TEMPO_VALUES + 4 * c) for c in range(14)]


def preset_values(entry):
    """The 14 values of "Tempo" and "Verbessert" of an entry of the list "Fahrer" (1.. = the presets)."""
    return list(P.char_preset_values(entry))[:14]


def figl_item(entry):
    """The menu item of an entry of the list "Fahrer"."""
    return [e for e, _, _ in P.FIGL_ENTRIES].index(entry)


def chars_preset(g):
    return gp_i32(g, P.CHARS_PRESET_VALUE)


def edit_button_places(g, first):
    """The visible buttons of an edit page, (x, y) each; first = its item "Speichern"."""
    its = items(g)
    return [(item_x(g, n), its[n][1]) for n in range(first, first + 5) if its[n][0] == 1]


EDIT_PLACES = {5: [b[1] for b in P.EDIT_BUTTONS], 3: [b[2] for b in P.EDIT_BUTTONS if b[2]]}     # by their number


def erw_row_chars(g):
    """The row of "Gegner" on the page "Erweitert" with "Pro Fahrer" on: what the preset does or
    the changed values (model.erw_row)."""
    from mhk2patch import model
    texts = dict(P.text_overrides("de"))
    entry = gp_i32(g, P.CHARS_PRESET_VALUE)
    base = gp_i32(g, P.FIGL_LAST) if not entry and 0 < gp_i32(g, P.FIGL_LAST) < P.FIGL_N else P.CHARS_STD
    values = [gp_i32(g, P.CHAR_TEMPO_VALUES + 4 * k) for k in range(P.CHARS_PRESET_ROWS)]
    row = model.erw_row(texts, texts[P.TXT_ERW_D_FIGL0 + entry - 1] % () if entry else "",
                        () if entry else model.changes_chars(texts, values, P.char_preset_values(base)))
    return plain(row)


def karts(g):
    """The third row of "Gegner": the karts of a race with computer karts (issue #16)."""
    return struct.unpack("<i", g.read(g.gp + KARTS_VALUE, 4))[0]


def startpos(g):
    """The fourth row of "Gegner": 0 the grid by the standings, 1 the human players at the back."""
    return struct.unpack("<i", g.read(g.gp + STARTPOS_VALUE, 4))[0]


def nav(g, key, item=None):
    """"menu up" / "menu down" (the test build serves them to Menu::Navigate), from an item if given."""
    if item is not None:
        g.write(g.menu + 0x148, struct.pack("<i", item))
        time.sleep(0.1)
    g.write(NAV_INJ + 4 * ("up", "down").index(key), struct.pack("<f", 1.0))
    time.sleep(0.4)
    return sel(g)


def steady(read, t=0.06):
    """The selection, from read(). While the mouse counts, Menu::Navigate sets it to -1 in every frame before it looks for the item
    under the mouse (0x411AC5), and a read can fall between the two. So -1 is the answer only when it stays for t (frames of 1/60 s)."""
    t0 = time.time()
    while True:
        n = read()
        if n != -1 or time.time() - t0 > t:
            return n
        time.sleep(0.002)


def sel(g):
    return steady(lambda: struct.unpack("<i", g.read(g.menu + 0x148, 4))[0])


def press(g, key, item=None, arrow=None):
    """One of the tuning pages' actions (back, select, left, right), on an item if given. Left / right on a given item
    change its value in the tables too: another selection first, so the cell opens as under the mouse (grid_adopt)."""
    if item is not None:
        if key in ("left", "right"):
            g.write(g.menu + 0x148, struct.pack("<i", -1))
            time.sleep(0.1)
        g.write(g.menu + 0x148, struct.pack("<i", item))
    if arrow is not None:
        g.write(g.menu + 0x14C, struct.pack("<i", arrow))
    g.write(O.MENU_INJ + 4 * O.KEYS[key], struct.pack("<f", 1.0))
    time.sleep(0.6)


def leave(g):
    """Esc until the page is left: an open cell of a table takes the first one (grid_back)."""
    if struct.unpack("<i", g.read(km_field("km_gstate"), 4))[0] == P.GRID_OPEN:
        press(g, "back")
    press(g, "back")


def tab_item(g, tab):
    """The item of a tab (P.TAB_TUNE, TAB_OPP, TAB_ITEMS), of "Zufall" or "Standard" on the page shown."""
    return P.TAB_ITEM0[g.menu_state()] + tab


def open_opp(g, tab=P.TAB_OPP):
    """From the championship page through "Erweitert" to the tab "Gegner" (or another one)."""
    press(g, "select", CHAMP_ITEM_ERW)
    if g.menu_state() != tuple(P.TAB_ITEM0)[tab]:
        press(g, "select", tab_item(g, tab))


def open_items(g):
    """From the championship page through "Erweitert" to the tab "Items"."""
    open_opp(g, P.TAB_ITEMS)


def tab_text(g, tab=P.TAB_OPP):
    """What the tab's settings do: the explanation while the cursor is on the tab (which this puts there)."""
    g.write(g.menu + 0x148, struct.pack("<i", tab_item(g, tab)))
    time.sleep(0.3)
    text = items(g)[P.TUNE_LIMIT_ITEM[("erw", "opp", "items")[tab]] + 1][2]
    return re.sub(r"^(<[^>]*>)*\.(<[^>]*>)*<br>", "", text)          # (the empty line of "Enter: Bearbeiten")


def row_place(row):
    """(page, item) where a row sits: 1..8 on the edit page (1.13: Kart and Welt on one page); 9 "Tempo" on the page "Gegner"."""
    if row <= 8:
        return PAGE_KART, row - 1
    return PAGE_OPP, P.OPP_ITEM_ROWS.index(9)


def goto(g, page):
    if g.menu_state() != page:
        g.page(page)
        time.sleep(0.6)


def step_row(g, row, key):
    """left / right on a row, on its page (opened straight if it is not shown)."""
    page, item = row_place(row)
    goto(g, page)
    press(g, key, item)


def world_gravity(g):
    world = g.u32(g.u32(g.u32(PHYS_MANAGER) + 4) + 4)
    return round(struct.unpack("<f", g.read(world + 0x50, 4))[0], 3)


def pick_item(name):
    """The item of a preset on the tuning page (1.13: every preset at once, in four columns)."""
    no = [n for n, _ in TUNE_PRESETS].index(name)
    return next(k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p == no)


def pick_load(g, name):
    """Enter on a preset of the tuning page (opened if it is not shown)."""
    goto(g, PAGE_TUNING)
    press(g, "select", pick_item(name))


def scenario_tuning():
    note("== tuning: the tuning page (1Dh, every preset at once) and the edit page (1Fh)")
    restore()
    g = G.Game(NEW_EXE)
    try:
        check("an older save has no tuning values yet (marker)", g.u32(g.gp + TUNE_MARK) == TUNE_MAGIC, False)
        mask0 = gp_i32(g, MASK)
        g.page(8)
        time.sleep(0.5)
        st = menu_select(g, 6)
        check("'Tuning' sets class 5 and opens the tuning page", (gp_i32(g, 0x10), st), (5, PAGE_TUNING))
        its = items(g)
        note("   %r" % (its,))
        check("an entry per preset, the buttons, the headings, the values line, the 'Am Limit' line, the title, the hint",
              len(its), P.PICK_ITEM_LIMIT + 3)
        check("the buttons", [t for _, _, t in its[P.PICK_ITEM_EDIT:P.PICK_ITEM_BACK + 1]],
              ["Bearbeiten", "Weiter", "Zurück"])
        check("defaults stored, with the markers ('Gegner': 'Standard' and 0)",
              (tune_all(g), improved(g), g.u32(g.gp + TUNE_MARK), g.u32(g.gp + VALUES8_MARK), g.u32(g.gp + TUNE_LAST),
               g.u32(g.gp + OPP_MARK), g.u32(g.gp + NEW_MARK), g.u32(g.gp + STD_MARK)),
              (TUNE_DEFAULT9, 0, TUNE_MAGIC, VALUES8_MAGIC, 4, OPP_MAGIC, NEW_MAGIC, STD_MAGIC))
        check("tracks 5-8 are open in the tuning class (mask bit 5)", gp_i32(g, MASK), mask0 | 0x20)
        check("the cursor is on '250 cc'", sel(g), pick_item("250 cc"))
        check("... the values line shows its values", lines(g), tune_line(TUNE_DEFAULT))
        check("... the 'Am Limit' line its points", items(g)[P.PICK_ITEM_LIMIT][2], LIMIT_DEFAULT)
        g.shot(os.path.join(SHOTS, "tune_page.png"))

        note("-- every preset: the cursor shows its values, Enter loads them")
        bad = []
        for name, values in TUNE_PRESETS:
            k = pick_item(name)
            g.write(g.menu + 0x148, struct.pack("<i", k))
            time.sleep(0.4)
            if lines(g) != tune_line(values) or tune_values(g) != TUNE_DEFAULT:
                bad.append(("cursor", name, lines(g)))
        check("the cursor on each preset shows its values and loads nothing", bad, [])
        bad = []
        for k, (name, values) in enumerate(TUNE_PRESETS):
            press(g, "select", pick_item(name))
            if (tune_all(g), g.u32(g.gp + TUNE_LAST), sel(g)) != (values + (OPP_STD,), k, P.PICK_ITEM_NEXT):
                bad.append((name, tune_all(g), g.u32(g.gp + TUNE_LAST), sel(g)))
        check("Enter on each preset loads it, notes it as copied last, the cursor goes to 'Weiter'; 'Tempo' stays", bad, [])
        pick_load(g, "Jupiter")
        check("'Jupiter' sets the gravity to 250 %, its kart values are those of 250 cc",
              tune_values(g), TUNE_DEFAULT[:7] + (250,))

        note("-- 'Gegner' is no part of the tuning class (patch 1.10): presets and 'Zurücksetzen' leave its values alone")
        set_opp(g, 150)
        set_improved(g, 6)
        pick_load(g, "Rakete")
        check("loading a preset leaves them alone", (tune_values(g), opp(g), improved(g)), (TUNE_PRESETS[5][1], 150, 6))
        step_row(g, 2, "right")
        press(g, "select", P.EDIT_ITEM_RESET)
        check("'Zurücksetzen' too (back to the preset loaded last)", (tune_values(g), opp(g), improved(g)),
              (TUNE_PRESETS[5][1], 150, 6))
        set_opp(g, OPP_STD)
        set_improved(g, 0)

        note("-- the edit page")
        set_tune(g, TUNE_DEFAULT)
        g.write(g.gp + TUNE_LAST, struct.pack("<i", 4))
        goto(g, PAGE_TUNING)
        press(g, "select", P.PICK_ITEM_EDIT)
        its = items(g)
        note("   %r" % (its,))
        check("'Bearbeiten' opens page 1Fh, first row selected", (g.menu_state(), sel(g)), (PAGE_KART, 0))
        check("its rows", [t for _, _, t in its[:8]], kart_texts(TUNE_DEFAULT) + world_texts(TUNE_DEFAULT))
        check("its item types: %d rows; Speichern, (Umbenennen hidden), (Löschen hidden), Zurücksetzen, Zurück" % P.EDIT_ROWS,
              [t for t, _, _ in its[:P.EDIT_ITEM_BACK + 1]], [3] * P.EDIT_ROWS + [1 if b else 0 for _, _, b in P.EDIT_BUTTONS])
        check("its title", its[-2][2], "250 cc")
        bad = []
        for item in list(range(8)) + [P.EDIT_ITEM_BACK, 2]:
            g.write(g.menu + 0x148, struct.pack("<i", item))
            time.sleep(0.4)
            want = INFO[item] if item < 8 else ""
            if items(g)[P.TUNE_LIMIT_ITEM["kart"] + 1][2] != want:
                bad.append((item, items(g)[P.TUNE_LIMIT_ITEM["kart"] + 1][2]))
        check("the explanation follows the selected row, empty on 'Zurück'", bad, [])
        check("rows from top to bottom, then 'Am Limit', the explanation, the buttons",
              [y for _, y, _ in its[:P.EDIT_ROWS]] + [its[k][1] for k in (P.TUNE_LIMIT_ITEM["kart"], P.TUNE_LIMIT_ITEM["kart"] + 1, P.EDIT_ITEM_RESET)]
              == sorted([y for _, y, _ in its[:P.EDIT_ROWS]] + [its[k][1] for k in (P.TUNE_LIMIT_ITEM["kart"], P.TUNE_LIMIT_ITEM["kart"] + 1, P.EDIT_ITEM_RESET)]), True)
        g.shot(os.path.join(SHOTS, "tune_kart.png"))
        press(g, "select", P.EDIT_ITEM_BACK)
        check("its 'Zurück' -> tuning page, the cursor on the values' entry", (g.menu_state(), sel(g)), (PAGE_TUNING, pick_item("250 cc")))
        press(g, "select", P.PICK_ITEM_EDIT)
        press(g, "back")
        check("'menu back' there: the same", (g.menu_state(), sel(g)), (PAGE_TUNING, pick_item("250 cc")))

        note("-- every value: a step right, a step left, and its limits")
        for row, (lo, hi, step) in enumerate(TUNE_LIMITS + (OPP_LIMITS,), 1):
            v = row - 1
            d = TUNE_DEFAULT9[v]
            page, item = row_place(row)
            goto(g, page)
            first, second = ("left", "right") if d == hi else ("right", "left")
            press(g, first, item)
            one = 1 if first == "right" else -1
            check("row %d: %s" % (row, first), tune_all(g)[v], P.tempo_step(d, one) if row == 9 else d + one * step)
            texts = [t for _, _, t in items(g)]
            want = {PAGE_KART: lambda x: kart_texts(x) + world_texts(x), PAGE_OPP: opp_texts}[page](tune_all(g))
            check("row %d: its page shows the value" % row, texts[item:item + len(want)] if page == PAGE_OPP else texts[:len(want)], want)
            press(g, second, item)
            check("row %d: %s" % (row, second), tune_all(g)[v], d)
            vals = list(tune_all(g))
            vals[v] = hi
            set_tune(g, vals)
            press(g, "right", item)
            check("row %d: stops at its maximum" % row, tune_all(g)[v], hi)
            vals[v] = lo
            set_tune(g, vals)
            press(g, "left", item)
            check("row %d: stops at its minimum" % row, tune_all(g)[v], lo)
            if lo < 0:
                check("row %d: its lowest step reads 'Standard'" % row, items(g)[item][2], "Tempo: Standard")
                vals[v] = -50
                set_tune(g, vals)
                press(g, "left", item)
                press(g, "right", item)
                check("row %d: a negative value reads right" % row, (tune_all(g)[v], items(g)[item][2]), (-50, "Tempo: -50 %"))
                for old, d_, want in ((200, -1, 190), (-100, 1, -50), (-25, 1, -20), (175, 1, 180)):     # values of a save from up to 1.14-pre9
                    vals[v] = old
                    set_tune(g, vals)
                    press(g, ("left", "right")[d_ > 0], item)
                    check("row %d: an old value %d joins the steps: %d" % (row, old, want), tune_all(g)[v], want)
            vals[v] = d
            set_tune(g, vals)
        check("the other rows kept their values", tune_all(g), TUNE_DEFAULT9)

        note("-- 'select' on a row does nothing, left / right on the buttons neither; 'Geändert' follows")
        goto(g, PAGE_KART)
        press(g, "right", 0)
        press(g, "right", 1)
        press(g, "select", 2)
        check("'select' on a row itself changes nothing", (tune_values(g)[:3], g.menu_state()), ((160, 225, 100), PAGE_KART))
        check("the title says '(geändert)'", items(g)[-2][2], "250 cc (geändert)")
        press(g, "left", P.EDIT_ITEM_BACK)
        check("left on 'Zurück' changes nothing", (tune_values(g)[:3], g.menu_state()), ((160, 225, 100), PAGE_KART))
        press(g, "select", P.EDIT_ITEM_BACK)
        check("back on the tuning page: 'Geändert' shows, with the cursor on it",
              (items(g)[P.OWN_SLOTS][0], sel(g)), (1, P.OWN_SLOTS))
        check("... and its values", lines(g), tune_line(tune_values(g)))
        g.shot(os.path.join(SHOTS, "tune_page_changed.png"))
        press(g, "left", P.PICK_ITEM_EDIT)
        press(g, "right", P.PICK_ITEM_NEXT)
        check("left / right on the buttons change nothing", tune_values(g)[:3], (160, 225, 100))
        step_row(g, 1, "left")
        step_row(g, 2, "left")
        goto(g, PAGE_TUNING)
        check("stepping the values back onto a preset: 'Geändert' hidden, the cursor on '250 cc'",
              (items(g)[P.OWN_SLOTS][0], sel(g)), (0, pick_item("250 cc")))
        set_tune(g, TUNE_PRESETS[3][1])
        step_row(g, 1, "right")
        check("200 cc's 1.47 steps to 1.52 (the row's own 0.05 steps)", tune_values(g)[0], 152)

        note("-- the buttons and the ways out")
        goto(g, PAGE_TUNING)
        press(g, "select", P.PICK_ITEM_BACK)
        check("'Zurück' -> class menu", g.menu_state(), 8)
        goto(g, PAGE_TUNING)
        press(g, "back")
        check("'menu back' -> class menu", g.menu_state(), 8)
        goto(g, PAGE_TUNING)
        press(g, "select", P.PICK_ITEM_NEXT)
        check("'Weiter' -> character menu, class still 5", (g.menu_state(), gp_i32(g, 0x10)), (6, 5))

        note("-- the values survive the game's own save and load")
        set_tune(g, (210, 325, 150, 75, 250, 125, 300, 175, 30))
        g.write(g.gp + TUNE_LAST, struct.pack("<i", 11))
        g.page(0)
        time.sleep(0.3)
        g.start_time_trial(5, 0)             # leaving the menu saves settings.dat
        check("race started", T.wait_racing(g))
        check("the race has the gravity: 175 % of 19.62", world_gravity(g), round(-19.62 * 1.75, 3))
    finally:
        g.kill()
    s = data(os.path.join(GAME, "settings.dat"))
    check("settings.dat on disk holds the values, the preset copied last and the markers",
          (struct.unpack_from("<9i", s, TUNE_VALUES - 4), struct.unpack_from("<I", s, TUNE_MARK - 4)[0],
           struct.unpack_from("<3I", s, VALUES8_MARK - 4), struct.unpack_from("<I", s, STD_MARK - 4)[0]),
          ((210, 325, 150, 75, 250, 125, 300, 175, 30), TUNE_MAGIC, (VALUES8_MAGIC, 11, OPP_MAGIC), STD_MAGIC))
    g = G.Game(NEW_EXE)
    try:
        check("after a restart the game has them", tune_all(g), (210, 325, 150, 75, 250, 125, 300, 175, 30))
        goto(g, PAGE_KART)
        check("... the edit page shows them", [t for _, _, t in items(g)[:8]],
              kart_texts(tune_values(g)) + world_texts(tune_values(g)))
        goto(g, PAGE_OPP)
        check("... and 'Gegner'", items(g)[P.OPP_ITEM_ROWS.index(P.ROW_OPP)][2], "Tempo: 30 %")
        goto(g, PAGE_TUNING)
        check("... the tuning page: 'Geändert', the values line has them",
              (sel(g), lines(g)), (P.OWN_SLOTS, tune_line(tune_values(g))))
        g.page(0)
    finally:
        g.kill()


def scenario_save16():
    note("== save16: a settings.dat as patch 1.6 left it (seven values, own slots with 'filled' = 1)")
    restore()
    path = os.path.join(GAME, "settings.dat")
    s = bytearray(data(path))
    old = (250, 500, 200, 100, 200, 125, 100)
    struct.pack_into("<7i", s, TUNE_VALUES - 4, *old)
    struct.pack_into("<i", s, TUNE_VALUES - 4 + 28, 15)        # 1.6: own slot 2 copied last
    struct.pack_into("<I", s, TUNE_MARK - 4, TUNE_MAGIC)
    struct.pack_into("<i", s, TUNE_VALUES - 4 + 32, 3)         # the character of rank 1 is there up to 1.8
    for n in range(8):
        struct.pack_into("<32s", s, OWN_BASE - 4 + 0x20 * n, b"")
    struct.pack_into("<7HH", s, OWN_BASE - 4, *(300, 400, 150, 75, 125, 100, 200), 1)
    struct.pack_into("<7HH", s, OWN_BASE - 4 + 0x20, *old, 1)
    s[OWN_BASE - 4 + 0x30:OWN_BASE - 4 + 0x36] = b"Meins\0"
    struct.pack_into("<3I", s, OWN_MARK - 4, OWN_MAGIC, 1, 0)
    open(path, "wb").write(s)
    g = G.Game(NEW_EXE)
    try:
        check("loaded as it was (no 1.7 marker yet)", g.u32(g.gp + VALUES8_MARK) == VALUES8_MAGIC, False)
        g.page(PAGE_TUNING)
        time.sleep(0.6)
        check("converted: seven values kept, gravity 100 %, 'Tempo' of 'Gegner' at 'Standard' with its markers",
              (tune_all(g), g.u32(g.gp + OPP_MARK), g.u32(g.gp + STD_MARK)), (old + (100, OPP_STD), OPP_MAGIC, STD_MAGIC))
        check("... and 'Verbesserte Fahrer' 0 with its marker", (improved(g), g.u32(g.gp + NEW_MARK)), (0, NEW_MAGIC))
        check("the preset copied last moved and counts the new presets (15 -> %d), marker set" % (len(TUNE_PRESETS) + 1),
              (g.u32(g.gp + TUNE_LAST), g.u32(g.gp + VALUES8_MARK)), (len(TUNE_PRESETS) + 1, VALUES8_MAGIC))
        check("filled slots: gravity 100 % in place of the 'filled' word; empty ones stay empty",
              [own_slot(g, n)[0][7] for n in range(3)], [100, 100, 0])
        check("the cursor on the slot copied last, which still equals the values", (sel(g), "Meins" in items(g)[1][2]), (1, True))
        press(g, "select", 0)
        check("Enter on slot 1 loads it", tune_values(g), (300, 400, 150, 75, 125, 100, 200, 100))
        g.page(0)
        time.sleep(0.3)
        g.page(PAGE_TUNING)
        time.sleep(0.6)
        check("the conversion happens once", (tune_values(g)[7], g.u32(g.gp + TUNE_LAST)), (100, len(TUNE_PRESETS)))
        g.page(0)
    finally:
        g.kill()


def scenario_save18():
    note("== save18: a settings.dat as patch 1.8 left it (16 built-in presets, own slot 2 copied last)")
    restore()
    path = os.path.join(GAME, "settings.dat")
    s = bytearray(data(path))
    mine = (250, 500, 200, 100, 200, 125, 100, 75)
    struct.pack_into("<8i", s, TUNE_VALUES - 4, *mine)
    struct.pack_into("<i", s, TUNE_VALUES - 4 + 32, 3)         # the character of rank 1 is there up to 1.8
    struct.pack_into("<I", s, TUNE_MARK - 4, TUNE_MAGIC)
    for n in range(8):
        struct.pack_into("<32s", s, OWN_BASE - 4 + 0x20 * n, b"")
    struct.pack_into("<8H", s, OWN_BASE - 4, *(300, 400, 150, 75, 125, 100, 200, 100))
    struct.pack_into("<8H", s, OWN_BASE - 4 + 0x20, *mine)
    s[OWN_BASE - 4 + 0x30:OWN_BASE - 4 + 0x36] = b"Meins\0"
    struct.pack_into("<3I", s, OWN_MARK - 4, OWN_MAGIC, 1, 0)
    struct.pack_into("<I", s, VALUES8_MARK - 4, VALUES8_MAGIC)
    struct.pack_into("<i", s, TUNE_LAST - 4, 17)               # 1.8: own slot 2 (16 built-in presets)
    struct.pack_into("<I", s, OPP_MARK - 4, 0)
    struct.pack_into("<I", s, OWN_OPP_MARK - 4, 0)
    open(path, "wb").write(s)
    g = G.Game(NEW_EXE)
    try:
        g.page(PAGE_TUNING)
        time.sleep(0.6)
        check("converted: eight values kept, 'Tempo' of 'Gegner' at 'Standard' with its markers",
              (tune_all(g), g.u32(g.gp + OPP_MARK), g.u32(g.gp + STD_MARK)), (mine + (OPP_STD,), OPP_MAGIC, STD_MAGIC))
        check("... and 'Verbesserte Fahrer' 0 with its marker", (improved(g), g.u32(g.gp + NEW_MARK)), (0, NEW_MAGIC))
        check("the preset copied last counts the three more presets of 1.9 (17 -> %d)" % (len(TUNE_PRESETS) + 1),
              g.u32(g.gp + TUNE_LAST), len(TUNE_PRESETS) + 1)
        check("the cursor on the slot copied last", (sel(g), "Meins" in items(g)[1][2]), (1, True))
        press(g, "select", 0)
        check("Enter on slot 1 loads it", tune_values(g), (300, 400, 150, 75, 125, 100, 200, 100))
        g.page(0)
        time.sleep(0.3)
        g.page(PAGE_TUNING)
        time.sleep(0.6)
        check("the conversion happens once", g.u32(g.gp + TUNE_LAST), len(TUNE_PRESETS))
        g.page(0)
    finally:
        g.kill()


MOUSE_EXE = os.path.join(GAME, "ghost_mouse.exe")
MOUSE_INJ, WARP_LOG = 0x00884F30, 0x00884F40


def mouse_tools(g):
    def mouse(x, y):
        g.write(MOUSE_INJ, struct.pack("<3f", 1.0, x, y))
        time.sleep(0.04)
        return struct.unpack("<ii", g.read(g.menu + 0x148, 8))

    def click():
        g.write(O.MENU_INJ + 4 * O.KEYS["select"], struct.pack("<f", 1.0))
        time.sleep(0.3)

    def scan(count, only=None, dy=23):
        hits = {}
        for n, (typ, vy, _) in enumerate(items(g, raw=True)[:count]):
            if only is not None and n not in only:
                continue
            # The menu's mouse coordinates are those of the window's picture (688 x 528 in the
            # test window): 0.88 picture pixels per menu unit; a text's centre is 23 units below its y (dy: less for a small one).
            y = (vy + dy) * 0.88
            mouse(4.0, 4.0)                          # off every item, so a selection cannot linger
            for x in range(60, 640, 4):
                s, arrow = mouse(float(x), y)
                if s == n:
                    hits.setdefault((s, arrow), []).append((x, y))
        for key in sorted(hits):
            xs = [p[0] for p in hits[key]]
            note("   item %d arrow %d: x %d..%d at y %.0f" % (key[0], key[1], min(xs), max(xs), hits[key][0][1]))
        return hits

    def centre(hits, key):
        pts = hits[key]
        return sum(p[0] for p in pts) / len(pts), pts[0][1]

    def warps():
        return struct.unpack("<i", g.read(WARP_LOG, 4))[0]
    return mouse, click, scan, centre, warps


def scenario_tunemouse():
    note("== tunemouse: the tuning pages with a simulated mouse")
    restore()
    g = G.Game(MOUSE_EXE)
    try:
        mouse, click, scan, centre, warps = mouse_tools(g)
        g.page(PAGE_TUNING)
        time.sleep(0.6)
        some = (pick_item("Rakete"), pick_item("Jupiter"), pick_item("50 cc"),
                P.PICK_ITEM_EDIT, P.PICK_ITEM_NEXT, P.PICK_ITEM_BACK)
        hits = scan(P.PICK_NAV_N, only=some)
        check("tuning page: entries of each column and the buttons can be hovered, without arrows",
              (sorted({k[0] for k in hits}), any(k[1] in (1, 2) for k in hits)), (sorted(some), False))
        check("hovering loads nothing", tune_values(g), TUNE_DEFAULT)
        key = next((k for k in hits if k[0] == pick_item("Rakete")), None)
        if key:
            mouse(*centre(hits, key))
            click()
        check("a click on 'Rakete' loads it (the cursor stays under the mouse)", (tune_values(g), g.u32(g.gp + TUNE_LAST)),
              (TUNE_PRESETS[5][1], 5))
        set_tune(g, TUNE_DEFAULT)
        g.write(g.gp + TUNE_LAST, struct.pack("<i", 4))
        g.page(PAGE_TUNING)
        time.sleep(0.6)
        key = next((k for k in hits if k[0] == P.PICK_ITEM_EDIT), None)
        if key:
            mouse(*centre(hits, key))
            click()
            time.sleep(0.3)
        check("click on 'Bearbeiten' -> page 1Fh", g.menu_state(), PAGE_KART)
        rows = list(range(P.EDIT_ROWS))
        hits = scan(P.EDIT_ITEM_BACK + 1, only=rows + [P.EDIT_ITEM_SAVE, P.EDIT_ITEM_RESET, P.EDIT_ITEM_BACK])
        check("edit page: every row and the shown buttons can be hovered", sorted({k[0] for k in hits}),
              sorted(rows + [P.EDIT_ITEM_SAVE, P.EDIT_ITEM_RESET, P.EDIT_ITEM_BACK]))
        check("every row has both arrows, the buttons none",
              (all((r, 1) in hits and (r, 2) in hits for r in rows), any(k[1] in (1, 2) for k in hits if k[0] >= P.EDIT_ROWS)),
              (True, False))
        for item in (0, 1, 6, 7):
            v = item
            if (item, 1) not in hits or (item, 2) not in hits:
                continue
            d, step = TUNE_DEFAULT[v], TUNE_LIMITS[v][2]
            w0 = warps()
            mouse(*centre(hits, (item, 2)))
            click()
            check("row %d: click on the right arrow steps up" % item, tune_values(g)[v], d + step)
            check("row %d: the cursor is asked to stay on the arrow" % item, warps() - w0, 1)
            x, y = centre(hits, (item, 1))
            for _ in range(2):
                mouse(x, y)
                click()
            check("row %d: two clicks on the left arrow step down twice" % item, tune_values(g)[v], d - step)
            mouse(*centre(hits, (item, 2)))
            click()
        check("all rows back at the defaults", tune_values(g), TUNE_DEFAULT)
        if (2, 0) in hits:
            mouse(*centre(hits, (2, 0)))
            click()
            check("a click on the text of a row changes nothing", tune_values(g), TUNE_DEFAULT)
        key = next((k for k in hits if k[0] == P.EDIT_ITEM_BACK), None)
        if key:
            mouse(*centre(hits, key))
            click()
            time.sleep(0.3)
        check("click on 'Zurück' -> tuning page", g.menu_state(), PAGE_TUNING)
        g.page(PAGE_OPP)
        time.sleep(0.6)
        rows = range(len(P.OPP_ITEM_ROWS))
        place, tempo, better, back = (*(P.OPP_ITEM_ROWS.index(r) for r in (P.ROW_STARTPOS, P.ROW_OPP, P.ROW_NEW)), P.OPP_ITEM_CHARS + 1)
        routes = P.OPP_ITEM_ROWS.index(P.ROW_ROUTES)
        hits = scan(back + 1)
        check("'Gegner': every row has both arrows, 'Zurück' can be hovered",
              ([(r, a) for r in rows for a in (1, 2) if (r, a) not in hits], back in {k[0] for k in hits}), ([], True))
        if (place, 2) in hits and (place, 1) in hits:
            mouse(*centre(hits, (place, 2)))
            click()
            check("'Gegner': click on the right arrow of 'Startplatz': 'ganz hinten'", (startpos(g), items(g)[place][2]),
                  (1, STARTPOS_TEXT[1]))
            hits = scan(back + 1)                   # the row is longer now, its arrows moved
            if (place, 1) in hits:
                mouse(*centre(hits, (place, 1)))
                click()
            check("'Gegner': click on its left arrow: 'nach Wertung'", startpos(g), 0)
        got = []
        for arrow in (2, 1):                        # (its two texts have two widths)
            hits = scan(back + 1)
            if (routes, arrow) in hits:
                mouse(*centre(hits, (routes, arrow)))
                click()
            got.append((gp_i32(g, P.ROUTES_VALUE), items(g)[routes][2]))
        check("'Gegner': clicks on the arrows of 'Abkürzungen': on, off", got, [(1, "Abkürzungen: Auch Gegner"), (0, "Abkürzungen: Nur Du")])
        if (better, 2) in hits and (better, 1) in hits:
            mouse(*centre(hits, (better, 2)))
            click()
            check("'Gegner': click on the right arrow of 'Verbesserte Fahrer': 1", (improved(g), items(g)[better][2]), (1, "Verbesserte Fahrer: 1"))
            mouse(*centre(hits, (better, 1)))
            click()
            check("'Gegner': click on its left arrow: 0", improved(g), 0)
        if (0, 2) in hits and (0, 1) in hits:
            mouse(*centre(hits, (0, 2)))
            click()
            check("'Gegner': click on the right arrow of 'Karts': 8", (karts(g), items(g)[0][2]), (8, "Computer-Karts: 7"))
            mouse(*centre(hits, (0, 1)))
            click()
            check("'Gegner': click on its left arrow: 7", karts(g), 7)
        if (tempo, 2) in hits and (tempo, 1) in hits:
            mouse(*centre(hits, (tempo, 2)))
            click()
            check("'Gegner': click on the right arrow of 'Tempo': -50 %", (opp(g), items(g)[tempo][2]), (-50, "Tempo: -50 %"))
            hits = scan(tempo + 1)                  # the row is shorter now, its arrows moved
            if (tempo, 1) in hits:
                mouse(*centre(hits, (tempo, 1)))
                click()
            check("'Gegner': click on the left arrow: 'Standard'", (opp(g), items(g)[tempo][2]), (OPP_STD, "Tempo: Standard"))
        mouse(4.0, 4.0)
        click()
        check("a click beside every item does nothing (up to 1.10-pre it went back)", (g.menu_state(), opp(g)), (PAGE_OPP, OPP_STD))
        note("-- the championship page's button")
        g.page(0)
        time.sleep(0.3)
        set_i32(g, UNLOCKED, 5)
        set_i32(g, 0x10, 2)
        g.page(PAGE_CHAMP)
        time.sleep(0.8)
        hits = scan(CHAMP_ITEM_ERW + 2, only=(0, 5, CHAMP_ITEM_ERW, CHAMP_ITEM_ERW + 1))
        check("championship page: the championship row (with its arrows), 'Erweitert' and 'Starte Meisterschaft' "
              "can be hovered, the values line not",
              (sorted({k[0] for k in hits}), (0, 1) in hits and (0, 2) in hits), ([0, 5, CHAMP_ITEM_ERW], True))
        key = next((k for k in hits if k[0] == CHAMP_ITEM_ERW), None)
        if key:
            check("hovering the button selects it", mouse(*centre(hits, key))[0], CHAMP_ITEM_ERW)
            click()
            time.sleep(0.3)
        check("a click on it opens the tab 'Gegner'", g.menu_state(), PAGE_OPP)
        first = tab_item(g, 0)
        for tab, page in ((P.TAB_RESET, P.PAGE_RESET), (P.TAB_ITEMS, P.PAGE_ITEMS), (P.TAB_OPP, PAGE_OPP)):
            first = tab_item(g, 0)
            hits = scan(first + 6, only=tuple(range(first, first + 6)))
            check("the tabs and the two buttons can be hovered, 'Tuning' is not there", sorted({k[0] - first for k in hits}), [1, 2, 3, 4, 5])
            key = next((k for k in hits if k[0] == first + tab), None)
            if key:
                mouse(*centre(hits, key))
                click()
                time.sleep(0.3)
            check("a click on tab %d opens its page" % tab, g.menu_state(), page)
        back = len(P.OPP_ITEM_ROWS) + 1               # 'Zurück' after the rows and 'Fahrer' (issue #41)
        hits = scan(back + 1, only=(back,))
        key = next((k for k in hits if k[0] == back), None)
        if key:
            mouse(*centre(hits, key))
            click()
            time.sleep(0.3)
        check("a click on its 'Zurück' -> the championship page", g.menu_state(), PAGE_CHAMP)
        g.write(MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    finally:
        g.kill()


def own_slot(g, n):
    """(eight values, name) of own preset slot n (0..7); the last value is 0 in an empty slot."""
    raw = g.read(g.gp + OWN_BASE + 0x20 * n, 0x20)
    return struct.unpack_from("<8H", raw, 0), raw[0x10:].split(b"\0")[0].decode("cp1252")


def values_text(v):
    """The values text of the page of own presets: only what is not the default (1.14)."""
    return re.sub(r"</?scale[^>]*>", "", P.values_list(v[:8], P.VALUES_OWN))


def tune_line(v):
    """The tuning page's values line (1.13): the values of the entry under the cursor."""
    return values_text(v)


def lines(g):
    return items(g)[P.PICK_ITEM_VALUES][2]


def typed_name(g):
    return O.read_str(g.h, g.menu + 0x17C)


def scenario_tunepick():
    note("== tunepick: the tuning page's entries, keys, 'Geändert'; the edit page's buttons, own presets (pick_test.py)")
    import pick_test
    import challenge_flow
    n0 = len(challenge_flow.results)
    try:
        pick_test.main(SHOTS)
    except SystemExit:                  # it ends with its exit code; the checks are counted here
        pass
    for name, ok in challenge_flow.results[n0:]:
        T.OK[0 if ok else 1] += 1


def car_values(g):
    car = g.car()

    def f(off):
        return round(struct.unpack("<f", g.read(car + off, 4))[0], 4)
    return {"mass": f(0x60), "grip": (f(0xB8), f(0xBC)), "roll friction": (f(0xC0), f(0xC4), f(0xC8), f(0xCC)),
            "brakes": (f(0x110), f(0x114), f(0x118), f(0x11C)),
            "steering angle": f(0x18C), "downforce": f(0x180), "diff ratio": f(0x13C),
            "torque": tuple(f(0x154 + 4 * i) for i in range(4)), "gravity": world_gravity(g)}


def scenario_tunekart():
    note("== tunekart: kart values and gravity in a race (Moorhuhn: mass 20, grip 2.2, roll friction 4.4 2.2 1 0.5, brakes 1, angle 40, downforce 0.5, diff 6, torque 1.4 1 0.6 0; gravity 19.62)")
    restore()
    cases = (
        (2, None, {"mass": 20.0, "grip": (2.2, 2.2), "roll friction": (4.4, 2.2, 1.0, 0.5), "brakes": (1.0, 1.0, 1.0, 1.0),
                   "steering angle": 40.0, "downforce": 0.5, "diff ratio": round(6 / 1.3, 4), "torque": (1.82, 1.3, 0.78, 0.0),
                   "gravity": -19.62}),
        (5, (200, 300, 150, 50, 200, 75, 400, 25),
         {"mass": 10.0, "grip": (3.3, 3.3), "roll friction": (6.6, 3.3, 1.5, 0.75), "brakes": (2.0, 2.0, 2.0, 2.0),
          "steering angle": 30.0, "downforce": 2.0, "diff ratio": 3.0, "torque": (2.8, 2.0, 1.2, 0.0), "gravity": -4.905}),
        (5, (155, 200, 100, 100, 100, 100, 100, 300), {"gravity": -58.86}),
        (5, None, {"mass": 20.0, "grip": (2.2, 2.2), "roll friction": (4.4, 2.2, 1.0, 0.5), "brakes": (1.0, 1.0, 1.0, 1.0),
                   "steering angle": 40.0, "downforce": 0.5, "diff ratio": round(6 / 1.55, 4), "torque": (2.17, 1.55, 0.93, 0.0),
                   "gravity": -19.62}),
    )
    for cls, tune, want in cases:
        g = G.Game(NEW_EXE)
        try:
            if tune:
                set_tune(g, tune)
            label = "class %d%s" % (cls, ", values %r" % (tune,) if tune else (", an old save: defaults" if cls == 5 else ""))
            g.start_time_trial(cls, 0)
            check("%s: race started" % label, T.wait_racing(g))
            got = car_values(g)
            for key in want:
                near = all(abs(a - b) < 0.002 for a, b in zip(got[key], want[key])) if isinstance(want[key], tuple) \
                    else abs(got[key] - want[key]) < 0.002
                check("%s: %s %r" % (label, key, got[key]), near)
            if cls == 5 and not tune:
                check("%s: defaults were stored when the race started" % label, tune_values(g), TUNE_DEFAULT)
        finally:
            g.kill()
        restore()


def scenario_tttune():
    note("== tttune: tuning class, Winter (track 2): no phantom-6-02.mhk2 yet")
    restore()
    p602 = phantom(5, 2)
    check("no phantom file before", os.path.exists(p602), False)
    g = G.Game(NEW_EXE)
    try:
        before = {c: hs_raw(g, c) for c in (0, 1, 2, 3, 4)}
        g.start_time_trial(5, 1)
        check("race started", T.wait_racing(g))
        check("no ghost (gp+54h)", T.ghost_flag(g), 0)
        up, written = T.finish(g, (50.0, 50.0, 50.0))
        check("new-phantom.mhk2 written", up and written)
        d = data(NEWP)
        check("new phantom: track/class", struct.unpack_from("<2i", d, 0x4C), (2, 5))
        check("first run creates phantom-6-02.mhk2", os.path.exists(p602) and data(p602) == d)
        check("table entry (slot 33) is the new header", table(g, 5, 2) == g.header())
        st = g.select(0)
        check("'Weiter' -> name entry", st, 0x13)
        g.set_name("Tuner")
        st = g.select(0)
        check("name confirmed -> result list", st, 0x0F)
        times, names = hs_entry(g, 5, 1)
        check("tuning class highscore entry (slot 33)", (150.0 in times, "Tuner" in names), (True, True))
        for c in (0, 1, 2, 3, 4):
            check("time trial records of class %d untouched" % c, hs_raw(g, c) == before[c])
        raw = g.read(g.gp + HS_TABLE + 62 * HS_SIZE, 2 * HS_SIZE)
        g.select(0)
        check("race restarted", T.wait_racing(g))
        check("the new ghost is loaded (gp+54h)", T.ghost_flag(g), 1)
        check("the entries that hold the tuning values and the player name are not touched by records",
              g.read(g.gp + HS_TABLE + 62 * HS_SIZE, 2 * HS_SIZE) == raw)
    finally:
        g.kill()


def scenario_pause():
    note("== pause: the pause page shows the class or the preset, the switch only when it is off, the top speed and, with opponents, 'Gegner'")
    import pause_look as PL
    orange = "<color 255 170 0 255>%s</color>"
    # the volumes are one line each since the medals (their headings are empty)
    stock = ["", "Lautst\xe4rke Musik: 0 %", "", "Lautst\xe4rke Effekte: 0 %",
             "Rennen fortsetzen", "Neustart", "Rennen beenden", "<font 30px_redoutline>Pause</font>"]

    def head(cls, name=None):                  # the class, or in the tuning class the preset
        return "<scale 0.6>%s %s</scale>" % (orange % ("Vorlage:" if name else "Klasse:"), name or cls)

    def top(values, char, phys=True):          # the switch only when it is off
        kmh = _patcher().top_kmh_pause(values, char, phys)  # with the switch off: at 200 FPS (1.11)
        return "<scale 0.6><br>%s ca. %d km/h</scale>" % (orange % "Top speed:", kmh) + ("" if phys else "<scale 0.6>, %s Aus</scale>" % (orange % "60-FPS-Fahrphysik:"))

    def gegner(tempo, new):                    # below the top speed and the gap, when something is changed (more: items_pause_look.py)
        line = opp_line(tempo, new)
        return line and P.PAUSE_GAP + "<scale 0.6><br>%s %s</scale>" % (orange % "Gegner:", line)

    cases = (("250 cc, switch off", 4, None, False, [head("250 cc") + top(p9(4), 0, False)]),
             ("250 cc, switch on", 4, None, True, [head("250 cc") + top(p9(4), 0)]),
             ("150 cc, snowman", 2, None, False, [head("150 cc") + top(p9(2), 4, False)]),
             ("tuning, 'Mondrakete', switch on", 5, p9([n for n, _ in TUNE_PRESETS].index("Mondrakete")), True, None),
             ("tuning, values of own slot 3 'Meins'", 5, (210, 325, 150, 75, 250, 125, 300, 175, -30), True, None),
             ("tuning, values that match nothing", 5, (290, 1000, 25, 400, 25, 50, 0, 25, -100), False, None))
    for what, cls, tune, phys, want in cases:
        note("-- " + what)
        restore()
        g = G.Game(NEW_EXE)
        try:
            if tune:
                set_tune(g, tune)
                if "own slot" in what:
                    g.write(g.gp + OWN_BASE + 2 * 0x20, struct.pack("<8H", *tune[:8]) + b"Meins".ljust(16, b"\0"))
                    g.write(g.gp + OWN_MARK, struct.pack("<I", OWN_MAGIC))
            g.write(g.gp + 0x4D, b"60F" if phys else b"OFF")
            char = 4 if "snowman" in what else 0
            g.write(g.gp + 0x58, struct.pack("<i", char))
            g.start_time_trial(cls, 0)
            check("race started", T.wait_racing(g))
            time.sleep(1.0)
            menu, page = PL.pause(g)
            its = PL.items(g, menu)
            if want is None:
                name = next((n for n, v in TUNE_PRESETS if v == tuple(tune[:8])),
                            "Meins" if "own slot" in what else "50 cc (ge\xe4ndert)")      # (the save has no preset copied: 0, the first one)
                want = [head(None, name) + top(tune, char, phys)]
            check("page 0Bh: the stock items, then the new lines", (page, [t for _, t in its]), (0x0B, stock + want))
            check("the new lines are labels; 'Rennen fortsetzen' is still selected",
                  ([k for k, _ in its[len(stock):]], struct.unpack("<i", g.read(menu + 0x148, 4))[0]), ([0] * len(want), 4))
            if "Mondrakete" in what:
                g.shot(os.path.join(SHOTS, "pause_tuning.png"))
        finally:
            g.kill()
    note("-- championships: a changed 'Gegner' follows the top speed (a time trial, above, has none)")
    for what, cls, tempo, new in (("150 cc, 'Gegner' untouched (a save without its marker)", 2, None, 0),
                                  ("150 cc, Tempo 150 %, 3 improved", 2, 150, 3),
                                  ("tuning class, Tempo -100 %, 6 improved", 5, -100, 6)):
        restore()
        g = G.Game(NEW_EXE)
        try:
            if tempo is not None:
                set_opp(g, tempo)
                set_improved(g, new)
            g.write(g.gp + 0x4D, b"OFF")                 # the switch off (on by default since 1.14)
            g.write(g.gp + 0x58, struct.pack("<i", 0))
            g.start_time_trial(cls, 0, mode=1)
            check("%s: race started" % what, T.wait_racing(g))
            time.sleep(1.0)
            menu, page = PL.pause(g)
            texts = [t for _, t in PL.items(g, menu)]
            vals = p9(cls) if cls < 5 else TUNE_DEFAULT
            preset = next(n for n, v in TUNE_PRESETS if v == tuple(vals[:8]))
            want = head("150 cc", None if cls < 5 else preset) + top(vals, 0, False) + gegner(OPP_STD if tempo is None else tempo, new)
            check("%s: the last line is 'Gegner' when it is changed" % what, texts[-1], want)
            if cls == 5:
                g.shot(os.path.join(SHOTS, "pause_gegner.png"))
        finally:
            g.kill()


OPP_INFO = P.TUNE_LIMIT_ITEM["opp"] + 1                  # the explanation's item


def scenario_gegner():
    note("== gegner: the page 'Gegner' (21h) behind the championship page (0Ch), for every class (patch 1.10)")
    restore()
    g = G.Game(NEW_EXE)
    try:
        set_i32(g, 0x10, 2)                            # 150 cc
        set_i32(g, P.TOUR_STEP, 0)
        set_i32(g, P.TOUR_DONE, 0)
        g.page(PAGE_CHAMP)
        time.sleep(0.8)
        its = items(g)
        note("   %r" % (its,))
        check("the walkthrough before its first step (more: tour_test.py): no button, the goal in its place",
              (len(its), its[9:]), (12, [(0, P.CHAMP_Y_ERW, ""), (0, P.CHAMP_Y_ERW_LINE, ""),
                                         (0, P.CHAMP_Y_GOAL_FIRST, P.TEXTS["de"]["tour_goals"][0])]))
        mask0 = gp_i32(g, MASK) & ~0x20
        g.page(0)
        time.sleep(0.3)
        set_i32(g, P.TOUR_STEP, P.TOUR_STEPS)
        set_i32(g, P.TOUR_DONE, P.TOUR_DONE_ALL)
        set_i32(g, UNLOCKED, 5)
        g.page(PAGE_CHAMP)
        time.sleep(0.8)
        its = items(g)
        note("   %r" % (its,))
        check("unlocked: behind the title a button 'Erweitert' and the text that nothing is changed",
              (len(its), its[9:]), (12, [(1, P.CHAMP_Y_ERW, "Erweitert"),
                                         (0, P.CHAMP_Y_ERW_LINE, P.TEXTS["de"]["erw_last"][0]),
                                         (0, P.CHAMP_Y_GOAL, "")]))
        check("two columns: the championship row on top, the track rows beside the picture; the rest stayed",
              [y for _, y, _ in its[:9]], [P.CHAMP_Y_CHAMP, *P.CHAMP_Y_TRACKS, 510, 550, 505, 20])
        check("the track rows are 140 to the right of the middle, the other items where they were",
              [item_x(g, n) for n in range(11)], [0.0] + [140.0] * 4 + [0.0] * 3 + [30.0, 0.0, 0.0])   # (the title: 30)
        check("the button and its values sit between the last track and the line above 'Starte Meisterschaft'",
              its[4][1] + 40 <= its[9][1] < its[10][1] and its[10][1] + 40 <= its[7][1], True)
        check("the save got the markers: 'Tempo' at 'Standard', 0 improved, 7 karts, grid by the standings",
              (opp(g), improved(g), karts(g), startpos(g), g.u32(g.gp + STD_MARK), g.u32(g.gp + NEW_MARK),
               g.u32(g.gp + KARTS_MARK), g.u32(g.gp + STARTPOS_MARK)),
              (OPP_STD, 0, 7, 0, STD_MAGIC, NEW_MAGIC, KARTS_MAGIC, STARTPOS_MAGIC))
        check("... and the tuning defaults, as the tuning page would store them (mask bit 5 too)",
              (tune_values(g), gp_i32(g, MASK)), (TUNE_DEFAULT, mask0 | 0x20))
        check("the championship row is selected", sel(g), 0)
        g.shot(os.path.join(SHOTS, "champ_gegner.png"))

        note("-- up / down: the button comes between the tracks and 'Starte Meisterschaft'")
        check("down from the championship (the tracks are labels): the button", nav(g, "down", 0), CHAMP_ITEM_ERW)
        g.shot(os.path.join(SHOTS, "champ_gegner_selected.png"))
        check("down: 'Starte Meisterschaft'", nav(g, "down"), 5)
        check("down: 'Zurück'", nav(g, "down"), 6)
        check("down: round to the championship", nav(g, "down"), 0)
        check("up from the championship: 'Zurück'", nav(g, "up"), 6)
        check("up: 'Starte Meisterschaft'", nav(g, "up"), 5)
        check("up: the button", nav(g, "up"), CHAMP_ITEM_ERW)
        check("up: the championship", nav(g, "up"), 0)
        # (left / right on the button: the game's own handler reads them, from the real keyboard, and
        # acts on items 0..4 only; the test build cannot press them on this page)

        note("-- the tab 'Gegner' of 'Erweitert' (more: erw_page.py)")
        press(g, "select", CHAMP_ITEM_ERW)
        its = items(g)
        note("   %r" % (its,))
        check("'select' on the button opens page 21h, its tab selected, its line", (g.menu_state(), sel(g), its[OPP_INFO][2]),
              (PAGE_OPP, tab_item(g, P.TAB_OPP), OPP_TAB_TEXT))
        g.write(g.menu + 0x148, struct.pack("<i", 0))
        time.sleep(0.3)
        its = items(g)[:OPP_INFO + 1]
        check("its items and types", its and [(t, s) for t, _, s in its],
              [(3, "Computer-Karts: 6"), (3, STARTPOS_TEXT[0]), (3, "Abkürzungen: Nur Du"), (3, "Pro Fahrer: Aus"), (3, "Tempo: Standard"),
               (3, "Verbesserte Fahrer: 0"), (3, "Größe: 100 %"), (0, ""), (1, "Weiter"), (0, ""), (0, KARTS_INFO)])
        check("the rows (#41: 'Karts', 'Startplatz', 'Abkürzungen', a gap, 'Pro Fahrer', 'Tempo', 'Verbesserte Fahrer', 'Größe'), the explanation in this order above 'Weiter'",
              its and [its[k + 1][1] - its[k][1] for k in range(6)] == [P.TUNE_Y_STEP + P.OPP_Y_GAP * (k == 2) for k in range(6)]
              and its[6][1] < its[OPP_INFO][1] < its[OPP_INFO - 2][1], True)
        g.shot(os.path.join(SHOTS, "gegner_page.png"))
        press(g, "left", 4)
        check("left on 'Tempo' at 'Standard': stays", (opp(g), items(g)[4][2]), (OPP_STD, "Tempo: Standard"))
        press(g, "right", 4)
        check("right: -50 %", (opp(g), items(g)[4][2]), (-50, "Tempo: -50 %"))
        seen = [opp(g)]
        for _ in range(len(P.TEMPO_STEPS) - 2):
            press(g, "right", 4)
            seen.append(opp(g))
        check("%d more to the right: by 10 to 200 %% (1.14)" % (len(P.TEMPO_STEPS) - 2), (seen, items(g)[4][2]),
              (list(P.TEMPO_STEPS[1:]), "Tempo: 200 %"))
        press(g, "right", 4)
        check("stops at 200 %", opp(g), 200)
        press(g, "left", 4)
        check("left: 190 %", opp(g), 190)
        press(g, "right", 4)
        press(g, "right", 5)
        check("'Verbesserte Fahrer' right: 1, the row shows it", (improved(g), items(g)[5][2]), (1, "Verbesserte Fahrer: 1"))
        check("the explanation follows the selected row", items(g)[OPP_INFO][2], NEW_INFO)
        press(g, "left", 5)
        press(g, "left", 5)
        check("left twice: stops at 0", improved(g), 0)
        set_improved(g, 6)
        press(g, "right", 5)
        check("stops at 6", (improved(g), items(g)[5][2]), (6, "Verbesserte Fahrer: 6"))
        press(g, "right", 0)
        check("'Karts' right: 8, the row shows it", (karts(g), items(g)[0][2]), (8, "Computer-Karts: 7"))
        check("... its explanation", items(g)[OPP_INFO][2], KARTS_INFO)
        press(g, "left", 0)
        press(g, "left", 0)
        check("left twice: 6 (below the game's 7 since 1.14-pre16)", (karts(g), items(g)[0][2]), (6, "Computer-Karts: 5"))
        g.write(g.gp + KARTS_VALUE, struct.pack("<i", 3))
        press(g, "left", 0)
        check("from 3 left: 2, one computer kart", (karts(g), items(g)[0][2]), (2, "Computer-Karts: 1"))
        press(g, "left", 0)
        check("left: 'Zufall' (1.14-pre18)", (karts(g), items(g)[0][2]), (P.KARTS_RANDOM, "Computer-Karts: Zufall"))
        press(g, "left", 0)
        check("left: stays on 'Zufall'", karts(g), P.KARTS_RANDOM)
        press(g, "right", 0)
        check("right: one computer kart again", (karts(g), items(g)[0][2]), (2, "Computer-Karts: 1"))
        set_i32(g, 0x1C, 3)                            # two players: at least 3 karts
        g.page(PAGE_OPP)
        time.sleep(0.6)
        press(g, "left", 0)
        check("two players: from one computer kart left: 'Zufall'", (karts(g), items(g)[0][2]), (P.KARTS_RANDOM, "Computer-Karts: Zufall"))
        press(g, "right", 0)
        check("... right: 3 karts, one computer kart", (karts(g), items(g)[0][2]), (3, "Computer-Karts: 1"))
        set_i32(g, 0x1C, 1)
        g.page(PAGE_OPP)
        time.sleep(0.6)
        g.write(g.gp + KARTS_VALUE, struct.pack("<i", 49))
        press(g, "right", 0)
        press(g, "right", 0)
        check("from 49 right twice: stops at 50", (karts(g), items(g)[0][2]), (50, "Computer-Karts: 49"))
        g.shot(os.path.join(SHOTS, "gegner_karts.png"))
        press(g, "left", 1)
        check("'Startplatz' left: around to 'ganz hinten' (a row of two values, 1.14)", (startpos(g), items(g)[1][2]),
              (1, STARTPOS_TEXT[1]))
        check("... its explanation", items(g)[OPP_INFO][2], STARTPOS_INFO)
        g.shot(os.path.join(SHOTS, "gegner_startpos.png"))
        press(g, "right", 1)
        check("right: around to 'nach Wertung'", (startpos(g), items(g)[1][2]), (0, STARTPOS_TEXT[0]))
        press(g, "right", 1)
        check("right again: 'ganz hinten'", (startpos(g), items(g)[1][2]), (1, STARTPOS_TEXT[1]))

        check("'Abkürzungen': off, with its marker, in a save from before (#47)", (gp_i32(g, P.ROUTES_VALUE), g.u32(g.gp + P.ROUTES_MARK)), (0, P.ROUTES_MAGIC))
        check("'Abkürzungen' right: 'Auch Gegner', left: 'Nur Du' again (#47)", [(press(g, k, 2), gp_i32(g, P.ROUTES_VALUE), items(g)[2][2])[1:] for k in ("right", "left")],
              [(1, "Abkürzungen: Auch Gegner"), (0, "Abkürzungen: Nur Du")])

        check("'Größe': 100 %, with its marker, in a save from before (#41)", (gp_i32(g, P.SIZE_ALL_VALUE), g.u32(g.gp + P.SIZE_ALL_MARK)), (100, P.SIZE_ALL_MAGIC))
        check("... right: 110, left twice: 90 %", [(press(g, k, 6), gp_i32(g, P.SIZE_ALL_VALUE), items(g)[6][2])[1:] for k in ("right", "left", "left")],
              [(110, "Größe: 110 %"), (100, "Größe: 100 %"), (90, "Größe: 90 %")])
        set_i32(g, P.SIZE_ALL_VALUE, P.SIZE_FINE)
        check("... from 200 %: 225 %, at the ends it stays", [(press(g, "right", 6), gp_i32(g, P.SIZE_ALL_VALUE), items(g)[6][2])[1:] for _ in range(9)][::4],
              [(201, "Größe: 225 %"), (205, "Größe: 325 %"), (208, "Größe: 400 %")])
        set_i32(g, P.SIZE_ALL_VALUE, 30)
        check("... down to 25 %", [(press(g, "left", 6), items(g)[6][2])[1] for _ in range(2)], ["Größe: 25 %"] * 2)
        set_i32(g, P.SIZE_ALL_VALUE, P.SIZE_STD)

        note("-- 'Pro Fahrer' and the page 'Fahrer' (issue #41)")
        check("'Pro Fahrer' off by default, with the defaults of 'Fahrer' (Standard, no)",
              (gp_i32(g, P.PERCHAR_VALUE), [gp_i32(g, P.CHAR_TEMPO_VALUES + 4 * c) for c in range(7)],
               [gp_i32(g, P.CHAR_SMART_VALUES + 4 * c) for c in range(7)], g.u32(g.gp + P.CHARS_MARK)),
              (0, [OPP_STD] * 7, [0] * 7, P.CHARS_MAGIC))
        press(g, "right", 3)
        time.sleep(0.4)
        its = items(g)
        note("   %r" % (its,))
        check("'Pro Fahrer' right: on, the page built anew with the cursor on it, the text of its preset",
              (gp_i32(g, P.PERCHAR_VALUE), g.menu_state(), sel(g), its[3][2], its[OPP_INFO][2]), (1, PAGE_OPP, 3, "Pro Fahrer: Standard", "Enter: Bearbeiten<br>" + erw_row_chars(g)))
        check("... 'Tempo', 'Verbesserte Fahrer' and 'Größe' are empty labels",
              [its[k][:3:2] for k in (4, 5, 6)], [(0, "")] * 3)
        def standard():                           # the entry "Standard" with its values, the page again
            for k, v in enumerate(P.char_preset_values(P.CHARS_STD)):
                set_i32(g, P.CHAR_TEMPO_VALUES + 4 * k, v)
            set_i32(g, P.CHARS_PRESET_VALUE, P.CHARS_STD)
            g.page(PAGE_OPP)
            time.sleep(0.5)
        standard()
        raw = items(g, raw=True)                  # (joined, the empty name of 'Tempo' would read ": Fahrer")
        check("... the button 'Alle Vorlagen' right below 'Pro Fahrer' (in the place of 'Tempo')",
              (raw[P.OPP_ITEM_CHARS][0], re.sub(r"</?marker>", "", raw[P.OPP_ITEM_CHARS][2]).strip(), raw[P.OPP_ITEM_CHARS][1] - raw[3][1]), (1, "Alle Vorlagen", P.TUNE_Y_STEP))
        check("down from 'Pro Fahrer' skips the empty labels: 'Alle Vorlagen'", nav(g, "down", 3), P.OPP_ITEM_CHARS)
        check("up: 'Pro Fahrer'", nav(g, "up"), 3)
        own = chars_values(g)
        set_i32(g, P.CHARS_PRESET_VALUE, P.FIGL_ORDER[0])       # (left on the first entry: off)
        press(g, "left", 3)
        time.sleep(0.4)
        check("left: off, no 'Fahrer'", (gp_i32(g, P.PERCHAR_VALUE), items(g)[P.OPP_ITEM_CHARS][:3:2], chars_values(g)), (0, (0, ""), own))
        press(g, "left", 3)
        time.sleep(0.4)
        check("left on off: round to the last preset (47ce6e7, a row of presets: erw_page.py steps)", (gp_i32(g, P.PERCHAR_VALUE), gp_i32(g, P.CHARS_PRESET_VALUE)), (1, [k for k in P.FIGL_ORDER if k < P.FIGL_N][-1]))          # (no own slot is saved here)
        press(g, "right", 3)
        time.sleep(0.4)
        check("right: round to off", gp_i32(g, P.PERCHAR_VALUE), 0)
        press(g, "right", 3)
        time.sleep(0.4)
        check("right: on again", gp_i32(g, P.PERCHAR_VALUE), 1)
        standard()
        g.shot(os.path.join(SHOTS, "gegner_perchar.png"))
        press(g, "select", P.OPP_ITEM_CHARS)
        time.sleep(0.4)
        check("'select' on 'Fahrer' opens the list, the cursor on 'Standard' (the chosen entry)",
              (g.menu_state(), sel(g), chars_preset(g)), (PAGE_FIGL, figl_item(P.CHARS_STD), P.CHARS_STD))
        g.shot(os.path.join(SHOTS, "chars_list.png"))
        press(g, "select", P.FIGL_ITEM_EDIT)
        time.sleep(0.4)
        its = items(g)
        note("   %r" % (its,))
        check("'Bearbeiten' opens the page 'Fahrer', its first row selected", (g.menu_state(), sel(g)), (PAGE_CHARS, 0))
        n_arrows = 5 * 7 + 2
        check("50 items (the names joined to the first column): 5 x 7 arrows and twice 'Du', five buttons (two hidden), the limit, the explanation, 5 headings, the title",
              (len(its), its and [t for t, _, _ in its[:n_arrows + 5]], its and its[-2][2]), (51, [1] + [3] * (n_arrows - 1) + [1, 0, 0, 1, 1], "Standard"))          # (the closed cell: type 1, grid.py)
        check("'Stärke' of the seven and 'Du': 'wie Größe' by default (1.14, more: strength_look.py)",
              [x for _, _, x in its[P.CHARS_ITEM_STR:P.CHARS_ITEM_STR + 8]], ["wie Größe"] * 8)
        check("'Größe' and 'Du' at 100 by default (#41 point 4), with the marker; the column shows the numbers",
              ([gp_i32(g, P.CHAR_SIZE_VALUES + 4 * c) for c in range(8)], g.u32(g.gp + P.CHARS_SIZE_MARK),
               [x for _, _, x in its[21:29]]),
              ([100] * 8, P.CHARS_SIZE_MAGIC, ["100"] * 7 + ["Du: 100"]))
        check("... the row 'Du' below the seven, the explanation below it",
              (its[28][1] - its[27][1], its[P.TUNE_LIMIT_ITEM["chars"] + 1][1] > its[28][1]), (33, True))
        check("'An' of every character on by default (1.14), the column shows 'Ja'",
              ([gp_i32(g, P.CHAR_ON_VALUES + 4 * c) for c in range(7)], g.u32(g.gp + P.CHARS_ON_MARK), [x for _, _, x in its[:7]]),
              ([1] * 7, P.CHARS_ON_MAGIC, ["%s: Ja" % n for n in CHAR_NAMES]))
        check("... its explanation", its[P.TUNE_LIMIT_ITEM["chars"] + 1][2], CHAR_ON_INFO)
        g.shot(os.path.join(SHOTS, "chars_page.png"))
        for c in range(1, 7):
            press(g, "right", c)
        check("'An' right on characters 1..6: off", [gp_i32(g, P.CHAR_ON_VALUES + 4 * c) for c in range(7)], [1] + [0] * 6)
        press(g, "right", 0)
        check("... the last one that is on stays on", gp_i32(g, P.CHAR_ON_VALUES), 1)
        press(g, "left", 3)
        press(g, "right", 0)
        check("with character 3 on again, character 0 can go off", [gp_i32(g, P.CHAR_ON_VALUES + 4 * c) for c in range(7)],
              [0, 0, 0, 1, 0, 0, 0])
        g.shot(os.path.join(SHOTS, "chars_page_on.png"))
        for c in (0, 1, 2, 4, 5, 6):
            press(g, "right", c)
        check("all on again", [gp_i32(g, P.CHAR_ON_VALUES + 4 * c) for c in range(7)], [1] * 7)
        press(g, "right", 7)
        press(g, "right", 7)
        check("'Tempo' of character 0 (item 7) right twice: -40 %", gp_i32(g, P.CHAR_TEMPO_VALUES), -40)
        press(g, "right", 16)
        check("'Verbessert' of character 2 (item 16) right: yes", gp_i32(g, P.CHAR_SMART_VALUES + 8), 1)
        note("-- 'Größe' and 'Du' (#41 point 4)")
        press(g, "right", 21)
        check("'Größe' of character 0 (item 21) right: 110, the column shows it", (gp_i32(g, P.CHAR_SIZE_VALUES), items(g)[21][2]),
              (110, "110"))
        check("... its explanation", items(g)[P.TUNE_LIMIT_ITEM["chars"] + 1][2], CHAR_SIZE_INFO)
        steps = len(P.SIZE_STEPS)
        for _ in range(steps):
            press(g, "left", 21)
        check("left %d times: stops at 25" % steps, gp_i32(g, P.CHAR_SIZE_VALUES), P.size_code(25))
        for _ in range(steps):
            press(g, "right", 21)
        check("right %d times: stops at 400" % steps, gp_i32(g, P.CHAR_SIZE_VALUES), P.size_code(400))
        press(g, "left", 28)
        check("'Du' (item 28) left: 90, the row shows it, its explanation",
              (gp_i32(g, P.SIZE_DU_VALUE), items(g)[28][2], items(g)[P.TUNE_LIMIT_ITEM["chars"] + 1][2]), (90, "Du: 90", SIZE_DU_INFO))
        check("... the name 'Du' is a label of the page", any(x == NAME_TAG + "Du" for _, _, x in items(g, raw=True)), True)
        check("the sizes leave 'Pro Fahrer', 'An', 'Tempo' and 'Verbessert'",
              (gp_i32(g, P.PERCHAR_VALUE), [gp_i32(g, P.CHAR_ON_VALUES + 4 * c) for c in range(7)], gp_i32(g, P.CHAR_TEMPO_VALUES)),
              (1, [1] * 7, -40))
        g.shot(os.path.join(SHOTS, "chars_page_size.png"))
        set_i32(g, P.CHAR_SIZE_VALUES, 100)
        set_i32(g, P.SIZE_DU_VALUE, 100)
        g.shot(os.path.join(SHOTS, "chars_page_set.png"))
        note("   %r" % (items(g),))
        press(g, "select", n_arrows + 4)
        check("'Zurück' -> the list, on 'Geändert'", (g.menu_state(), sel(g)), (PAGE_FIGL, figl_item(0)))
        press(g, "select", P.FIGL_ITEM_BACK)
        check("its 'Zurück' -> 'Gegner', on 'Pro Fahrer'", (g.menu_state(), sel(g)), (PAGE_OPP, 3))
        press(g, "select", P.OPP_ITEM_CHARS)
        press(g, "back")
        check("'menu back' on 'Fahrer' -> 'Gegner', on 'Pro Fahrer'", (g.menu_state(), sel(g)), (PAGE_OPP, 3))
        check("the tab's text with 'Pro Fahrer'", tab_text(g), erw_row_chars(g))
        g.shot(os.path.join(SHOTS, "champ_gegner_perchar.png"))

        note("-- the presets of the list 'Fahrer' (#41 point 2, the list since 2026-12-13; more: figl_test.py)")
        own = chars_values(g)
        press(g, "select", P.OPP_ITEM_CHARS)
        time.sleep(0.4)
        press(g, "select", figl_item(1))
        check("Enter on 'Gleich schnell': chosen, its values, the cursor on 'Bearbeiten'",
              (chars_preset(g), chars_values(g), sel(g)), (1, preset_values(1), P.FIGL_ITEM_EDIT))
        press(g, "select", P.FIGL_ITEM_BACK)
        time.sleep(0.4)
        check("... the row on 'Gegner': 'Pro Fahrer: Gleich schnell'", items(g)[3][2], "Pro Fahrer: Gleich schnell")
        check("'Gleich schnell': the tab's text says what it does", tab_text(g), erw_row_chars(g))
        g.shot(os.path.join(SHOTS, "champ_gegner_preset.png"))
        press(g, "select", P.OPP_ITEM_CHARS)
        time.sleep(0.4)
        press(g, "select", figl_item(2))
        press(g, "select", P.FIGL_ITEM_EDIT)
        time.sleep(0.4)
        its = items(g)
        rival = ["200 %" if c == 4 else "Standard" for c in range(7)]          # (the names join the first column only)
        check("'Rivale', its page 'Fahrer': Schneemann 200 %, the others Standard; all improved (1.14-pre49), all on",
              (chars_preset(g), [x for _, _, x in its[7:21]], [gp_i32(g, P.CHAR_ON_VALUES + 4 * c) for c in range(7)]),
              (2, rival + ["Ja"] * 7, [1] * 7))
        g.shot(os.path.join(SHOTS, "chars_page_rival.png"))
        press(g, "right", 0)
        check("'An' on a preset: the choice becomes 'Geändert' with the preset's values and the change",
              (chars_preset(g), chars_values(g), gp_i32(g, P.CHAR_ON_VALUES)), (0, preset_values(2), 0))
        press(g, "left", 0)
        press(g, "back")
        time.sleep(0.4)
        press(g, "select", figl_item(2))
        press(g, "select", P.FIGL_ITEM_EDIT)
        time.sleep(0.4)
        press(g, "right", 25)
        check("'Größe' on a preset: 'Geändert' too (#41 point 4)",
              (chars_preset(g), gp_i32(g, P.CHAR_SIZE_VALUES + 16)), (0, 110))
        set_i32(g, P.CHAR_SIZE_VALUES + 16, 100)
        press(g, "back")
        time.sleep(0.4)
        press(g, "select", figl_item(2))
        press(g, "select", P.FIGL_ITEM_EDIT)
        time.sleep(0.4)
        press(g, "right", 8)
        want = preset_values(2)
        want[1] = -50
        check("'Tempo' of Lesshuhn right on 'Rivale': 'Geändert' with the preset's values and the change",
              (chars_preset(g), chars_values(g)), (0, want))
        press(g, "select", n_arrows + 4)
        press(g, "select", P.FIGL_ITEM_BACK)
        time.sleep(0.4)
        check("back on 'Gegner': 'Pro Fahrer: Rivale (geändert)'", (g.menu_state(), items(g)[3][2]),
              (PAGE_OPP, "Pro Fahrer: Rivale (geändert)"))
        for k, v in enumerate(own):                    # the own values of before, for the rest
            set_i32(g, P.CHAR_TEMPO_VALUES + 4 * k, v)
        press(g, "select", P.OPP_ITEM_CHARS)
        time.sleep(0.4)
        press(g, "select", figl_item(1))
        press(g, "select", P.FIGL_ITEM_EDIT)
        time.sleep(0.4)
        press(g, "left", 15)                          # every preset is improved (1.14-pre49): left turns it off
        check("'Verbessert' of Lesshuhn left on 'Gleich schnell': 'Geändert' too",
              (chars_preset(g), gp_i32(g, P.CHAR_SMART_VALUES + 4)), (0, 0))
        for k, v in enumerate(own):
            set_i32(g, P.CHAR_TEMPO_VALUES + 4 * k, v)
        press(g, "select", n_arrows + 4)
        press(g, "select", P.FIGL_ITEM_BACK)
        time.sleep(0.4)
        press(g, "left", 3)                           # "Geändert": first the preset it came from (1.14-pre166)
        time.sleep(0.4)
        check("'Pro Fahrer' left on 'Geändert': 'Gleich schnell'", (gp_i32(g, P.PERCHAR_VALUE), chars_preset(g)), (1, 1))
        press(g, "right", 3)
        check("... right: 'Geändert' again, its values", (chars_preset(g), chars_values(g)), (0, own))
        for _ in range(3):
            press(g, "left", 3)
        time.sleep(0.4)
        check("'Pro Fahrer' left three times: 'Gleich schnell', 'Standard', off, the values of the preset stay",
              (gp_i32(g, P.PERCHAR_VALUE), gp_i32(g, P.CHAR_TEMPO_VALUES), gp_i32(g, P.CHAR_SMART_VALUES + 8)), (0, OPP_STD, 0))
        check("... 'Tempo' and 'Verbesserte Fahrer' are back", [(t, x) for t, _, x in items(g)[4:6]],
              [(3, "Tempo: 200 %"), (3, "Verbesserte Fahrer: 6")])
        press(g, "select", 0)
        press(g, "select", 1)
        check("'select' on a row changes nothing", (opp(g), improved(g), karts(g), startpos(g), g.menu_state()),
              (200, 6, 50, 1, PAGE_OPP))
        check("the tab's text says what it sets", tab_text(g), OPP_TAB_TEXT)
        press(g, "select", P.OPP_ITEM_CHARS + 1)
        check("'Zurück' -> the championship page, on 'Starte Meisterschaft'", (g.menu_state(), sel(g)), (PAGE_CHAMP, CHAMP_ITEM_START))
        check("the tuning values are untouched", tune_values(g), TUNE_DEFAULT)
        # two players (mode 3): the row and the line count one computer kart less (5..48)
        set_i32(g, 0x1C, 3)
        g.page(PAGE_OPP)
        time.sleep(0.6)
        check("two players: the row shows 48 computer karts", items(g)[0][2], "Computer-Karts: 48")
        set_i32(g, 0x1C, 1)
        g.page(PAGE_CHAMP)
        time.sleep(0.6)
        open_opp(g)
        press(g, "back")
        check("'menu back' on the tab -> the championship page, on 'Starte Meisterschaft'", (g.menu_state(), sel(g)),
              (PAGE_CHAMP, CHAMP_ITEM_START))
        g.shot(os.path.join(SHOTS, "champ_gegner_set.png"))

        note("-- the tuning class shows the same page from its championship page")
        set_i32(g, 0x10, 5)
        g.page(0)
        time.sleep(0.3)
        g.page(PAGE_CHAMP)
        time.sleep(0.8)
        check("class 5: the same button, its line with the tuning preset", [t for _, _, t in items(g)[9:]],
              ["Erweitert", "Tuning: 250 cc<br>Gegner: Tempo 200 %, verbessert 6, Karts 49, ganz hinten", ""])
        press(g, "select", CHAMP_ITEM_ERW)
        check("... opens the tab 'Gegner'", (g.menu_state(), sel(g)), (PAGE_OPP, tab_item(g, P.TAB_OPP)))
        press(g, "left")
        check("... left: 'Tuning'", (g.menu_state(), sel(g)), (PAGE_ERW, tab_item(g, P.TAB_TUNE)))
        press(g, "right")
        check("... right: 'Gegner' with the same values", (g.menu_state(), sel(g), tab_text(g), gp_i32(g, P.OPP_VALUE), gp_i32(g, P.NEW_VALUE), karts(g)), (PAGE_OPP, tab_item(g, P.TAB_OPP), OPP_TAB_TEXT, 200, 6, 50))

        note("-- the values survive the game's own save and load")
        press(g, "right", 2)
        check("'Abkürzungen' on", (gp_i32(g, P.ROUTES_VALUE), items(g)[2][2]), (1, "Abkürzungen: Auch Gegner"))
        g.page(0)
        time.sleep(0.3)
        g.start_time_trial(2, 0)             # leaving the menu saves settings.dat
        check("race started", T.wait_racing(g))
    finally:
        g.kill()
    s = data(os.path.join(GAME, "settings.dat"))
    check("settings.dat on disk holds the four values and their markers",
          (struct.unpack_from("<4i", s, TUNE_VALUES - 4 + 32), struct.unpack_from("<2I", s, NEW_MARK - 4),
           struct.unpack_from("<2I", s, KARTS_MARK - 4)),
          ((200, 6, 50, 1), (NEW_MAGIC, STD_MAGIC), (KARTS_MAGIC, STARTPOS_MAGIC)))
    check("... and 'Abkürzungen'", struct.unpack_from("<2I", s, P.ROUTES_VALUE - 4), (1, P.ROUTES_MAGIC))
    g = G.Game(NEW_EXE)
    try:
        g.page(PAGE_OPP)
        time.sleep(0.6)
        check("the next start of the game: 'Abkürzungen: Auch Gegner'", (gp_i32(g, P.ROUTES_VALUE), items(g)[2][2]), (1, "Abkürzungen: Auch Gegner"))
    finally:
        g.kill()

    note("-- a settings.dat as patch 1.9 left it: 'Tempo' 200 % was the tuning class's")
    s = bytearray(s)
    struct.pack_into("<I", s, STD_MARK - 4, 0)
    struct.pack_into("<I", s, NEW_MARK - 4, 0)
    struct.pack_into("<i", s, NEW_VALUE - 4, 4)                # a character number was there
    struct.pack_into("<I", s, KARTS_MARK - 4, 0)               # (up to 1.13 no "Karts")
    struct.pack_into("<i", s, KARTS_VALUE - 4, 2)
    struct.pack_into("<I", s, STARTPOS_MARK - 4, 0)            # (up to 1.14-pre4 no "Startplatz")
    struct.pack_into("<i", s, STARTPOS_VALUE - 4, 5)
    struct.pack_into("<2I", s, P.ROUTES_VALUE - 4, 9, 0)       # (then no "Abkürzungen")
    struct.pack_into("<i", s, P.PERCHAR_VALUE - 4, 1)         # "Pro Fahrer: An" of 1.14-pre6..pre23
    struct.pack_into("<7i", s, P.CHAR_TEMPO_VALUES - 4, -40, 120, OPP_STD, 80, 200, 50, 100)
    open(os.path.join(GAME, "settings.dat"), "wb").write(s)
    g = G.Game(NEW_EXE)
    try:
        check("loaded as it was", (opp(g), improved(g), g.u32(g.gp + STD_MARK) == STD_MAGIC), (200, 4, False))
        set_i32(g, 0x10, 2)
        g.page(PAGE_CHAMP)
        time.sleep(0.8)
        check("'Pro Fahrer' on of a save before the presets: its values, the list as before",
              (gp_i32(g, P.PERCHAR_VALUE), chars_values(g)[:7]), (1, [-40, 120, OPP_STD, 80, 200, 50, 100]))
        g.write(g.gp + P.PERCHAR_VALUE, struct.pack("<i", 0))
        time.sleep(0.4)
        check("converted once: 'Standard', 0, 7 karts and the grid by the standings, nothing changed under the button",
              (opp(g), improved(g), karts(g), startpos(g), g.u32(g.gp + STD_MARK), g.u32(g.gp + KARTS_MARK),
               g.u32(g.gp + STARTPOS_MARK), items(g)[CHAMP_ITEM_ERW + 1][2]),
              (OPP_STD, 0, 7, 0, STD_MAGIC, KARTS_MAGIC, STARTPOS_MAGIC, P.TEXTS["de"]["erw_last"][0]))
        check("... no shortcuts", (gp_i32(g, P.ROUTES_VALUE), g.u32(g.gp + P.ROUTES_MARK)), (0, P.ROUTES_MAGIC))
        set_opp(g, 50)
        g.page(0)
        time.sleep(0.3)
        g.page(PAGE_TUNING)
        time.sleep(0.6)
        check("a value set afterwards stays", opp(g), 50)
        g.page(0)
    finally:
        g.kill()


LIMIT_ITEM = {PAGE_TUNING: P.PICK_ITEM_LIMIT, PAGE_KART: P.TUNE_LIMIT_ITEM["kart"], PAGE_OPP: P.TUNE_LIMIT_ITEM["opp"]}


def limit_line(g):
    """The text of the "Am Limit" line on the current page, without its tags."""
    text = items(g)[LIMIT_ITEM[g.menu_state()]][2]
    return re.sub(r"<[^>]*>", "", text)


def _patcher():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools"))
    import patch_200cc as P
    return P


def limit_want(values):
    """What the line should say (with the points), from the patcher's own copy of the computation."""
    return re.sub(r"<[^>]*>", "", _patcher().limit_line(list(values)))


def limit_level(values):
    return _patcher().tune_limit(list(values))[0]


def scenario_tunelimit():
    note("== tunelimit: the green 'Am Limit' line of the tuning pages")
    import random
    restore()
    g = G.Game(NEW_EXE)
    try:
        shown = {}
        for k, (name, _) in enumerate(TUNE_PRESETS):
            set_tune(g, p9(k))
            g.page(PAGE_TUNING)
            time.sleep(0.5)
            shown[name] = limit_line(g)
            check("preset %s: %r" % (name, limit_want(p9(k))[:13]), shown[name], limit_want(p9(k)))
        check("the defaults show the points only, both 0, and the top speed", shown["250 cc"],
              "Anspruch 0 (Am Limit ab 24), Risiko 0Top speed: ca. 220 km/h")
        note("   presets with the line: %r" % {n: t for n, t in shown.items() if "Limit:" in t})
        # random sets: the game's line must match the patcher's computation on every page
        rnd = random.Random(7)
        rows = ((50, 400, 5), (25, 1000, 25), (25, 400, 25), (25, 400, 25), (25, 400, 25), (25, 200, 25),
                (0, 800, 25), (25, 300, 25))
        sets, levels = [], {0: 0, 1: 0, 2: 0}
        while len(sets) < 24:
            v = [155, 200, 100, 100, 100, 100, 100, 100]
            for k in rnd.sample(range(8), rnd.choice((1, 2, 3, 4))):
                lo, hi, st = rows[k]
                v[k] = rnd.randrange(lo, hi + 1, st)
            lvl = limit_level(v)
            if levels[lvl] < 8:                 # eight of each: nothing, "Am Limit", "Hart am Limit"
                levels[lvl] += 1
                sets.append(v)
        bad = []
        for v in sets:
            set_tune(g, v)
            for page in (PAGE_TUNING, PAGE_KART):
                g.page(page)
                time.sleep(0.4)
                if limit_line(g) != limit_want(v):
                    bad.append((v, page, limit_line(g)))
        check("24 random sets (eight of each level) on both pages: the line as computed", bad, [])
        want = limit_want(sets[-1])
        set_opp(g, 200)
        g.page(PAGE_OPP)
        time.sleep(0.4)
        check("the page 'Gegner' has no such line", limit_line(g), "")
        g.page(PAGE_TUNING)
        time.sleep(0.4)
        check("'Tempo' 200 % of 'Gegner' does not count (up to 1.9 it did)", limit_line(g), want)
        set_opp(g, OPP_STD)
        g.shot(os.path.join(SHOTS, "tune_limit_world.png"))

        note("-- the line follows the values while stepping")
        # Übersetzung upwards from the defaults until the line appears, on the page "Kart"
        set_tune(g, (155, 200, 100, 100, 100, 100, 100, 100))
        g.page(PAGE_KART)
        time.sleep(0.5)
        seen = []
        for _ in range(49):
            press(g, "right", 0)
            v = tune_all(g)
            seen.append((v[0], limit_line(g), limit_want(v)))
        check("Übersetzung 1.60 .. 4.00 step by step: the line as computed at every step",
              [s for s in seen if s[1] != s[2]], [])
        first = next((s for s in seen if "Limit:" in s[1]), None)
        note("   first step with the line: %r" % (first,))
        check("the line appears somewhere on the way", first is not None, True)
        check("... below the rows and above the buttons",
              items(g)[P.EDIT_ROWS - 1][1] < items(g)[P.TUNE_LIMIT_ITEM["kart"]][1] < items(g)[P.EDIT_ITEM_RESET][1], True)
        g.shot(os.path.join(SHOTS, "tune_limit_kart.png"))
        press(g, "select", P.EDIT_ITEM_BACK)
        check("back on the tuning page it shows the same", (g.menu_state(), limit_line(g)), (PAGE_TUNING, seen[-1][1]))
        g.shot(os.path.join(SHOTS, "tune_limit_page.png"))
        press(g, "select", pick_item("Rakete"))
        check("loading a preset changes it as computed", limit_line(g), limit_want(tune_all(g)))
        g.page(0)
    finally:
        g.kill()


def read_png(path):
    """(width, height, pixel(x, y) -> rgb bytes) of a picture harness.shot wrote (filter 0 rows)."""
    import zlib
    d = open(path, "rb").read()
    i, idat = 8, b""
    while i < len(d):
        n, = struct.unpack(">I", d[i:i + 4])
        tag, body = d[i + 4:i + 8], d[i + 8:i + 8 + n]
        if tag == b"IHDR":
            w, h = struct.unpack(">II", body[:8])
        elif tag == b"IDAT":
            idat += body
        i += 12 + n
    raw = zlib.decompress(idat)
    stride = 3 * w + 1
    return w, h, lambda x, y: raw[y * stride + 1 + 3 * x:y * stride + 4 + 3 * x]


def hud_lines(path, ys=(32, 58, 84, 110, 296, 322, 348, 374)):
    """Which HUD text lines (left column, 688 x 528 picture) hold white text: y -> True. A line of
    text has about 400 near-white pixels in its band, an empty band (sky, track) 0."""
    w, h, px = read_png(path)
    return {y: sum(1 for yy in range(y - 9, y + 9) for x in range(85, 200) if min(px(x, yy)) > 225) > 150 for y in ys}


def scenario_hud():
    note("== hud: the speed below lap and position while racing (time trial, race, two players)")
    import hud_look as HL
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools"))
    import patch_200cc as P
    exe = os.path.join(GAME, "c5_new60.exe")
    # mode, class, what the left column should hold (y of each line in the picture)
    cases = (("time trial", 0, 4, {32: True, 58: True, 84: False}),
             ("race with computer karts", 1, 4, {32: True, 58: True, 84: True, 110: False}),
             ("two players", 2, 2, {32: True, 58: True, 84: True, 110: False, 296: True, 322: True, 348: True, 374: False}))
    for what, mode, cls, want in cases:
        note("-- " + what)
        restore()
        g = G.Game(exe)
        try:
            check("the hook is in place (jmp at 0x41920D)", g.read(P.HUD_SPEED_HOOK, 1), b"\xE9")
            path = os.path.join(SHOTS, "hud_mode%d.png" % mode)
            before, after = HL.drive_and_shoot(g, path, cls, 0, mode, 3.0)
            check("the kart drives (%.0f km/h)" % before, before > 40)
            got = hud_lines(path, tuple(want))
            check("lap, position and speed lines where expected", got, want)
            if mode == 2:
                check("the second player's kart drives too (%.0f km/h)" % HL.car_speed(g, 1), HL.car_speed(g, 1) > 40)
        finally:
            g.kill()


UPD_MARK, UPD_OFF_MAGIC = V11_MARK + 4, 0x50554F4E            # the switch "Nach Updates suchen" (patch 1.12): the magic = off
UPD_STATE, UPD_ITEM, UPD_SHOWN, UPD_TAG = 0x885200, 0x885204, 0x885208, 0x885210
SHELLEXECUTE_IAT = 0x00595334
UPD_BUTTON = "Update auf %s verfügbar"


def untag(text):
    return re.sub(r"<[^>]*>", "", text).strip()      # (.strip: the spaces at "<marker>", 1.12)


def upd_state(g):
    return g.u32(UPD_STATE)


def upd_tag(g):
    return g.read(UPD_TAG, 16).split(b"\0")[0].decode()


UPD_STUB = 0x00593D00                                    # zero bytes behind the game's code (hidden_rows.py uses them in its own exe)


def upd_stub(g):
    """ShellExecuteA -> a stub that counts its calls (the test must not open a browser). It takes no memory in the game:
    the stub goes into unused zero bytes behind the code, the counter to the end of the buffer of the update check, which
    a test build does not use. Returns the counter's address."""
    import ctypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)     # its own instance: harness sets other argtypes
    counter = P.UPD_BUF + P.UPD_BUF_SIZE - 0x10
    stub = b"\xFF\x05" + struct.pack("<I", counter) + b"\xC2\x18\x00"        # inc dword ptr [counter] / ret 18h
    assert g.read(UPD_STUB, len(stub)) in (bytes(len(stub)), stub)
    g.write(UPD_STUB, stub)
    g.write(counter, struct.pack("<I", 0))
    k32.VirtualProtectEx.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32,
                                     ctypes.POINTER(ctypes.c_uint32))
    old = ctypes.c_uint32()
    assert k32.VirtualProtectEx(g.h, SHELLEXECUTE_IAT, 4, 0x04, ctypes.byref(old))   # the import table is read-only
    g.write(SHELLEXECUTE_IAT, struct.pack("<I", UPD_STUB))
    return counter


def scenario_update():
    note("== update: the switch 'Nach Updates suchen', the main menu's button, a real request")
    import pu_noinst
    restore()
    g = G.Game(NEW_EXE)
    try:
        g.page(0)
        time.sleep(0.5)
        check("a test build does not ask GitHub (state 6)", upd_state(g), 6)
        stock = items(g)
        note("   %r" % (stock,))
        check("no button without a newer release", [t for _, _, t in stock if t.startswith("Update")], [])
        g.page(1)
        time.sleep(0.5)
        check("options page: the switch is on in the fixture's save", items(g)[P.OPTIONS_ITEM_UPD][1:], (472, "Nach Updates suchen: An"))
        options_key(g, P.OPTIONS_ITEM_UPD, "select")
        check("select: off, the marker in the save", (items(g)[P.OPTIONS_ITEM_UPD][2], g.u32(g.gp + UPD_MARK)),
              ("Nach Updates suchen: Aus", UPD_OFF_MAGIC))
        options_key(g, P.OPTIONS_ITEM_UPD, "left")
        check("left: on again", (items(g)[P.OPTIONS_ITEM_UPD][2], g.u32(g.gp + UPD_MARK)), ("Nach Updates suchen: An", 0))
        options_key(g, P.OPTIONS_ITEM_BACK, "select")
        check("'Zurück' leaves the page", g.menu_state(), 0)

        note("-- a newer release, faked: the button comes while the main menu is open")
        counter = upd_stub(g)
        g.write(UPD_TAG, b"1.99\0")
        g.write(g.menu + 0x148, struct.pack("<i", 2))
        g.write(UPD_STATE, struct.pack("<I", 3))
        time.sleep(0.8)
        its = items(g)
        note("   %r" % (its,))
        check("the button behind the game's items", [(typ, y, untag(t)) for typ, y, t in its[len(stock):]],
              [(1, 515, UPD_BUTTON % "1.99")])
        check("its item number is kept, the selection stays", (g.u32(UPD_ITEM), g.u32(UPD_SHOWN), sel(g)),
              (len(stock), 1, 2))
        g.shot(os.path.join(SHOTS, "update_button.png"))
        last_button = max(n for n, (typ, _, _) in enumerate(stock) if typ == 1)
        check("'menu down' from the last stock button reaches it", nav(g, "down", last_button), len(stock))
        g.write(O.MENU_INJ + 4 * O.KEYS["select"], struct.pack("<f", 1.0))
        time.sleep(0.6)
        check("'menu select' on it calls ShellExecuteA once, the menu stays", (g.u32(counter), g.menu_state()), (1, 0))
        g.page(1)
        time.sleep(0.4)
        g.page(0)
        time.sleep(0.5)
        check("built again with the main menu", [untag(t) for _, _, t in items(g)[len(stock):]], [UPD_BUTTON % "1.99"])
    finally:
        g.kill()

    note("-- one real request to api.github.com (upd_net.exe: the test build with the check on)")
    net = os.path.join(GAME, "upd_net.exe")
    d = bytearray(open(NEW_EXE, "rb").read())
    pu_noinst.update_check(d, True)
    open(net, "wb").write(d)
    restore()
    g = G.Game(net)
    try:
        g.page(0)
        t0 = time.time()
        while upd_state(g) in (0, 1) and time.time() - t0 < 30:
            time.sleep(0.5)
        note("   state %d, tag %r after %.1f s" % (upd_state(g), upd_tag(g), time.time() - t0))
        check("the answer is read: the latest release is not newer than this build (state 2)", upd_state(g), 2)
        check("its tag looks like a release", bool(re.fullmatch(r"\d+\.\d+", upd_tag(g))), True)
        check("no button", [t for _, _, t in items(g) if t.startswith("Update")], [])
    finally:
        g.kill()
    s = bytearray(data(os.path.join(GAME, "settings.dat")))
    struct.pack_into("<I", s, UPD_MARK - 4, UPD_OFF_MAGIC)
    open(os.path.join(GAME, "settings.dat"), "wb").write(s)
    g = G.Game(net)
    try:
        g.page(0)
        time.sleep(1.0)
        check("switched off in the save: no request (state 5)", upd_state(g), 5)
        g.page(1)
        time.sleep(0.5)
        options_key(g, P.OPTIONS_ITEM_UPD, "select")
        g.page(0)
        time.sleep(0.5)
        t0 = time.time()
        while upd_state(g) in (0, 1) and time.time() - t0 < 30:
            time.sleep(0.5)
        check("switched on: the next main menu asks", upd_state(g), 2)
    finally:
        g.kill()
    os.remove(net)


SCENARIOS = {"v11": scenario_v11, "hud": scenario_hud, "browser": scenario_browser, "tuning": scenario_tuning, "gegner": scenario_gegner, "save16": scenario_save16, "save18": scenario_save18, "pause": scenario_pause, "tunelimit": scenario_tunelimit, "tunekart": scenario_tunekart,
             "tunemouse": scenario_tunemouse, "tunepick": scenario_tunepick,
             "tttune": scenario_tttune, "menu": scenario_menu, "tt250": scenario_tt250, "namefill": scenario_namefill, "tt200": scenario_tt200, "champ": scenario_champ,
             "oldsave": scenario_oldsave, "unlockall": scenario_unlockall, "update": scenario_update}


def main():
    os.makedirs(SHOTS, exist_ok=True)
    for name in sys.argv[1:]:
        try:
            SCENARIOS[name]()
        except SystemExit as e:
            T.OK[1] += 1
            print("  FAIL scenario %s stopped: %s" % (name, e), flush=True)
        except Exception as e:                       # a broken scenario must not take the others with it
            T.OK[1] += 1
            print("  FAIL scenario %s broke: %r" % (name, e), flush=True)
        finally:
            try:
                if H.alive():
                    H.stop_game()
            except BaseException:
                pass
    print("%d checks ok, %d failed" % tuple(T.OK), flush=True)
    sys.exit(1 if T.OK[1] else 0)


if __name__ == "__main__":
    main()
