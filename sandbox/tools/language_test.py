"""The language of the texts (1.14, #45): the files, the row "Sprache", in a test build without keys, focus or mouse of the user.
Belongs in sandbox/tools/.

usage: language_test.py <build dir> <out dir> [first] [switch] [files] [pages_de] [pages_en] [same]        (default: first switch files)

Every check of the texts compares all of them, read out of the game's memory, with what they should be: the language file, the English
one for what it lacks, and the game's own text where its data is in the language chosen. MHK2_GAME=game_en: on the English data.
  first   a save without a language: that of Windows, English when there is no file for it; a text-20.csv of an older patch is not read
  switch  the row with left, right and Enter: the texts, the page's names, the setting; what a new start has, and a race
  files   a third language, with faults (missing texts, a wrong placeholder, unknown ids), three in the row, the file gone; one language alone
  pages_de, pages_en   every page of the menu: pictures <lang>_<page>.png, texts in texts_<lang>.txt; the same again after a switch (two to
          three minutes each; they can run side by side)
  same    after both: after a switch the pages have the same texts as in a game started in that language"""
import json
import os
import re
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classtest as C          # noqa: E402
import datlist                 # noqa: E402
import gametexts               # noqa: E402
import ghostlib as G           # noqa: E402
import ghosttest as T          # noqa: E402
import mouse_pages as M        # noqa: E402
from mhk2patch.game_texts import text_file          # noqa: E402
from mhk2patch.text_check import read_texts, text_signature          # noqa: E402

P = C.P
fails = []
EXE = os.path.join(T.GAME, "lang_test.exe")
TEXTMGR = 0x5E8518
MARK = lambda lang: P.LANG_MAGIC << 16 | ord(lang[0]) << 8 | ord(lang[1])
NAME = {"de": "Deutsch", "en": "English"}
SETTINGS = os.path.join(T.GAME, "settings.dat")
FOLDER = os.path.join(T.GAME, "data", "MK2")


def check(what, ok, got=""):
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else "\n      " + str(got)), flush=True)
    if not ok:
        fails.append(what)


def stock():
    """The game's own texts, out of the data of the test folder."""
    path = os.path.join(T.GAME, "data", "mhk2-00.dat")
    off, size = next((o, n) for name, o, n, _ in datlist.read_index(path)[3] if name.lower() == "data\\mk2\\text.csv")
    with open(path, "rb") as f:
        f.seek(off)
        return read_texts(f.read(size))[0]


STOCK = stock()
FILES = {lang: read_texts(text_file(lang).encode("cp1252"))[0] for lang in NAME}
DATA = "de" if STOCK[P.LANG_PROBE] == FILES["de"][P.LANG_PROBE] else "en"


def want(lang, texts=None):
    """Every text the game should have in a language (texts: that language's file)."""
    out = dict(STOCK)
    for n, lines in FILES["en"].items():
        if not (lang == DATA and n in P.LANG_OWN):
            out[n] = lines
    for n, lines in (texts or FILES[lang]).items():
        if lang == "en" or lang == DATA and n in P.LANG_OWN or n not in out:
            continue
        have, model = text_signature(lines[0]), text_signature(out[n][0])
        if n == P.TXT_CREDITS or have[0] == model[0] and have[1] <= model[1]:
            out[n] = lines
    return out


def texts_of(g):
    """Every text the game has: {id: lines}, out of its text manager's map."""
    head = g.u32(g.u32(TEXTMGR) + 8)
    out, todo = [], [g.u32(head + 4)]

    def walk(node):
        raw = g.read(node, 0x30)
        if raw[0x2D]:
            return
        left, _, right, n = struct.unpack_from("<4I", raw)
        walk(left)
        size, cap = struct.unpack_from("<2I", raw, 0x24)
        text = raw[0x14:0x14 + size] if cap < 16 else g.read(struct.unpack_from("<I", raw, 0x14)[0], size) if size else b""
        out.append((n, text.decode("cp1252")))
        walk(right)
    sys.setrecursionlimit(5000)
    walk(todo[0])
    got = {}
    for n, text in out:
        got.setdefault(n, []).append(text)
    return got


def same(what, g, lang, texts=None):
    got, exp = texts_of(g), want(lang, texts)
    ver = P.TXT_VERSION                               # (the build's own version)
    diff = [n for n in sorted(got.keys() | exp.keys()) if n != ver and got.get(n) != exp.get(n)]
    check("%s: all %d texts" % (what, len(exp)), not diff, "; ".join("%d %r, not %r" % (n, got.get(n), exp.get(n)) for n in diff[:4]))


def start(lang=None, mark=None):
    """A new game on the fixtures, with the language set (None: none)."""
    T.restore()
    if lang is None:
        with open(SETTINGS, "r+b") as f:
            f.seek(P.LANG_MARK - 4)
            f.write(struct.pack("<I", mark or 0))
    else:
        gametexts.set_language(SETTINGS, lang)
    return G.Game(EXE)


def row(g):
    its = g.menu_items()
    k = P.OPTIONS_NAMED.index(P.OPTIONS_ITEM_LANG)
    return its[P.OPTIONS_ITEM_LANG][1], re.sub("<[^>]*>", "", its[P.OPTIONS_ITEM_NAMES + k][1])


def options(g):
    g.page(P.PAGE_OPTIONS)
    time.sleep(0.3)


def step(g, key):
    C.press(g, key, P.OPTIONS_ITEM_LANG)
    time.sleep(0.2)


def km(name):
    return C.km_field(name)


def write_texts(lang, texts):
    with open(os.path.join(FOLDER, "text-%s.csv" % lang), "wb") as f:
        f.write(b"# encoding: windows-1252\r\n" + "".join("%d;%s\r\n" % (n, t) for n, lines in texts.items() for t in lines).encode("cp1252"))


def part_first(out):
    import ctypes
    windows = "de" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 7 else "en"
    old = os.path.join(FOLDER, "text-20.csv")
    kept = open(old, "rb").read() if os.path.exists(old) else None
    with open(old, "wb") as f:
        f.write(b"203;KAPUTT\r\n222;KAPUTT\r\n")
    g = None
    try:
        for mark in (0, 0x42F00000):                          # nothing there; what an old save has in the unused entry
            g = start(mark=mark)
            same("a save without a language (%08X): that of Windows (%s), no text-20.csv" % (mark, windows), g, windows)
            check("... and the save stays without one", g.u32(g.gp + P.LANG_MARK) == mark)
            if not mark:
                g.kill()
        for lang, code in (("de", 0x6465), ("en", P.LANG_EN), ("en", 0x7A7A), ("en", 1)):      # Windows in another language: asked anew
            g.write(km("km_langwin"), struct.pack("<I", code))
            g.start_time_trial(0, 0)                          # (a race loads the texts)
            time.sleep(1.0)
            same("Windows in %04X" % code, g, lang)
    finally:
        if g:
            g.kill()
        os.remove(old)
        if kept is not None:
            with open(old, "wb") as f:
                f.write(kept)


def part_switch(out):
    g = start("de")
    try:
        same("started in German", g, "de")
        options(g)
        check("the row", row(g) == ("Deutsch", "Sprache"), row(g))
        g.shot(os.path.join(out, "options_de.png"))
        lang = "de"
        for key in ("right", "right", "left", "left", "select", "select", "right"):
            t = time.time()
            step(g, key)
            lang = "en" if lang == "de" else "de"
            check("%s: %s" % (key, NAME[lang]), row(g) == (NAME[lang], P.TEXTS[lang]["language"][0]), row(g))
            check("... still on the row, on the page, set", (C.sel(g), g.menu_state(), g.u32(g.gp + P.LANG_MARK)) == (P.OPTIONS_ITEM_LANG, P.PAGE_OPTIONS, MARK(lang)),
                  "sel %d page %02X mark %08X" % (C.sel(g), g.menu_state(), g.u32(g.gp + P.LANG_MARK)))
            same("...", g, lang)
        g.shot(os.path.join(out, "options_en.png"))
        for n in range(40):                                   # again and again: nothing is lost
            step(g, "right") if n % 10 == 0 else (g.write(C.O.MENU_INJ + 4 * C.O.KEYS["right"], struct.pack("<f", 1.0)), time.sleep(0.15))
        lang = "de" if row(g)[0] == "Deutsch" else "en"
        same("after 40 quick steps", g, lang)
        if lang == "de":
            step(g, "right")
        g.start_time_trial(1, 2)
        time.sleep(1.0)
        same("in a race", g, "en")
    finally:
        g.kill()
        time.sleep(1.0)
    g = G.Game(EXE)
    try:
        same("a new start in English", g, "en")
        options(g)
        check("... the row", row(g) == ("English", "Language"), row(g))
    finally:
        g.kill()


def part_files(out):
    third = {n: list(lines) for n, lines in FILES["en"].items()}
    third[P.TXT_LANG_NAME] = ["Français"]
    third[P.LANG_PROBE] = ["Réglages"]
    third[201] = ["Mode de course"]
    third[100] = ["<scale 0.75>Tour %s/3</scale>"]               # a wrong placeholder: English
    third[P.TXT_OPP_TAB] = ["100 %d faux"]
    third[987] = ["inconnu"]                                    # an unknown id: dropped
    for n in (202, 222, P.TXT_LANG_NAME + 1):                   # missing: English
        del third[n]
    third[P.TXT_CREDITS] = ["Merci !"]
    g = None
    try:
        write_texts("fr", third)
        g = start("fr")
        same("a third language, faulty", g, "fr", third)
        got = texts_of(g)
        check("... what is wrong or missing is English", (got[100], got[202], got.get(987)) == (FILES["en"][100], FILES["en"][202], None), (got[100], got[202], got.get(987)))
        options(g)
        g.shot(os.path.join(out, "options_fr.png"))
        for key, name in (("right", "Français"), ("left", "English"), ("left", "Deutsch"), ("left", "Deutsch"), ("right", "English"), ("select", "Français"), ("select", "Français")):
            step(g, key)
            check("three languages, %s: %s" % (key, name), row(g)[0] == name, row(g))
        os.remove(os.path.join(FOLDER, "text-fr.csv"))
        g.write(km("km_langwin"), struct.pack("<I", P.LANG_EN))
        g.start_time_trial(0, 0)
        time.sleep(1.0)
        same("its file gone: the language of Windows (here English)", g, "en")
        g.kill()
        for name in ("text-frx.csv", "text-f.csv", "text-1a.csv"):       # none of them is a language
            write_texts(name[5:-4], third)
        g = start("en")                                       # (first the game: gameslot.py copies a missing file from game\\)
        os.rename(os.path.join(FOLDER, "text-de.csv"), os.path.join(FOLDER, "text-de.off"))
        options(g)
        step(g, "right")
        check("English alone: nothing to choose", row(g)[0] == "English", row(g))
        step(g, "left")
        check("... nor to the left", row(g)[0] == "English", row(g))
    finally:
        if g:
            g.kill()
        for name in ("text-fr.csv", "text-frx.csv", "text-f.csv", "text-1a.csv"):
            if os.path.exists(os.path.join(FOLDER, name)):
                os.remove(os.path.join(FOLDER, name))
        if os.path.exists(os.path.join(FOLDER, "text-de.off")):
            os.replace(os.path.join(FOLDER, "text-de.off"), os.path.join(FOLDER, "text-de.csv"))


STOCK_PAGES = {"Hauptmenue": 0, "Credits": 2, "Ende": 3, "Rennmodus": 4, "Aufloesung": 5, "Fahrerwahl": 6, "Streckenwahl": 7,
               "Bestzeiten": 0x16, "Bestzeiten Zeitfahren": 0x18, "Bestzeiten Meisterschaft": 0x19, "Zwei Spieler": P.PAGE_TP, "Frage": P.PAGE_CONF}


def pages(g, out, lang, shots):
    got = {}
    for name, page in {**STOCK_PAGES, **M.OPEN()}.items():
        try:
            g.page(0)
            g.page(page)
            time.sleep(0.5)
            if g.u32(TEXTMGR) == 0 or g.menu_state() != page:
                check("%s: page %s stays" % (lang, name), False, "page %02X" % g.menu_state())
            got[name] = (g.menu_state(), C.items(g, raw=True))
            if shots:
                g.shot(os.path.join(out, "%s_%s.png" % (lang, name.replace(" ", "_").lower())))
        except Exception as e:
            check("%s: page %s opens" % (lang, name), False, repr(e))
            raise
    return got


def part_pages(out, lang):
    """The pages of a game started in lang, with pictures, and those of it after a switch to the other language."""
    other, seen = "en" if lang == "de" else "de", {}
    g = start(lang)
    try:
        M.ready(g)
        pages(g, out, lang, True)                             # (pages keep what was open: compared are second visits)
        seen["start"] = pages(g, out, lang, False)
        options(g)
        step(g, "right")
        seen["switch"] = pages(g, out, lang, False)
    finally:
        g.kill()
    with open(os.path.join(out, "texts_%s.txt" % lang), "w", encoding="utf-8") as f:
        for name, (state, its) in seen["start"].items():
            f.write("== %s (page %02X)\n" % (name, state) + "".join("%4d %d %s\n" % (y, typ, t) for typ, y, t in its))
    with open(os.path.join(out, "pages_%s.json" % lang), "w", encoding="utf-8") as f:
        json.dump({lang: seen["start"], ">" + other: seen["switch"]}, f)
    check("%s: no missing text" % lang, not [t for k in seen for _, its in seen[k].values() for _, _, t in its if "NOT*FOUND" in t])


def part_same(out):
    seen = {}
    for lang in NAME:
        with open(os.path.join(out, "pages_%s.json" % lang), encoding="utf-8") as f:
            seen.update(json.load(f))
    for lang in NAME:
        for name in seen[lang]:
            a, b = seen[lang][name], seen[">" + lang][name]
            check("%s after a switch as after a start in it: %s" % (lang, name), a == b, [(x, y) for x, y in zip(a[1], b[1]) if x != y][:3] or (a, b))


PARTS = {"first": part_first, "switch": part_switch, "files": part_files, "pages_de": lambda out: part_pages(out, "de"),
         "pages_en": lambda out: part_pages(out, "en"), "same": part_same}


def main():
    build, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), EXE, "60"], check=True, stdout=subprocess.DEVNULL)
    kept = gametexts.install(build, T.GAME)
    for name in os.listdir(FOLDER):                           # (a file of "files" of another folder: gameslot.py copies what is new)
        if re.fullmatch(r"text-(fr|frx|f|1a)\.csv", name):
            os.remove(os.path.join(FOLDER, name))
    print("the game's data: %s" % DATA)
    try:
        for part in sys.argv[3:] or ("first", "switch", "files"):
            print("== " + part)
            PARTS[part](out)
    finally:
        gametexts.restore(kept)
        T.restore()
    print("RESULT", "FAIL (%d)" % len(fails) if fails else "ok")
    sys.exit(bool(fails))


if __name__ == "__main__":
    main()
