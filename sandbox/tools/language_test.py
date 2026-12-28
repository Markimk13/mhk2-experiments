"""The language of the texts (1.14, #45): the files, the row "Sprache", in a test build without keys, focus or mouse of the user.
Belongs in sandbox/tools/.

usage: language_test.py <build dir> <out dir> [first] [switch] [files] [fonts] [pages_<language>] [same]        (default: first switch files fonts)

Every check of the texts compares all of them, read out of the game's memory, with what they should be: the language file, the English
one for what it lacks, and the game's own text where its data is in the language chosen. MHK2_GAME=game_en: on the English data.
  first   a save without a language: that of Windows, English when there is no file for it; a text-20.csv of an older patch is not read
  switch  the row with left, right and Enter: the order of the languages, the texts, the page's names, the setting; what a new start has, and a race
  files   a language that a player adds, with faults (missing texts, a wrong placeholder, unknown ids), its place in the row by its name, the
          file gone; only two languages, only one
  fonts   the letters that the patch adds to the four fonts of the menu; the game's own glyphs and the width of a space are as before
  pages_de, pages_en, pages_fr ...   every page of the menu: pictures <lang>_<page>.png, texts in texts_<lang>.txt; the same again after a
          switch to the language beside it (two to three minutes each; they can run side by side)
  same    after them: after a switch the pages have the same texts as in a game started in that language"""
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
from mhk2patch import kana          # noqa: E402
from mhk2patch.game_texts import text_bytes          # noqa: E402
from mhk2patch.kana_glyphs import KANA_GLYPHS          # noqa: E402
from mhk2patch.star_glyph import STAR_GLYPH            # noqa: E402
from mhk2patch.text_check import read_texts, text_signature          # noqa: E402

P = C.P
fails = []
EXE = os.path.join(T.GAME, "lang_test.exe")
TEXTMGR = 0x5E8518
MARK = lambda lang: P.LANG_MAGIC << 16 | ord(lang[0]) << 8 | ord(lang[1])
NAME = {lang: t["language"][1] for lang, t in P.TEXTS.items()}
ORDER = ["de", "en"] + sorted(set(NAME) - {"de", "en", "ja"}, key=NAME.get) + ["ja"]          # of the row (another script comes last)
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
FILES = {lang: read_texts(text_bytes(lang))[0] for lang in NAME}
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


def shown(g, text):
    """A text of the game (read_str) as it is in the file: in Japanese a byte is a kana."""
    if g.u32(km("km_lang")) != P.LANG_JA:
        return text
    return kana.unpack(b"".join(c.encode("latin-1" if "\x80" <= c < "\xA0" else "cp1252") for c in text))


def texts_of(g):
    """Every text the game has: {id: lines}, out of its text manager's map."""
    head = g.u32(g.u32(TEXTMGR) + 8)
    out, todo = [], [g.u32(head + 4)]
    decode = kana.unpack if g.u32(km("km_lang")) == P.LANG_JA else lambda raw: raw.decode("cp1252")

    def walk(node):
        raw = g.read(node, 0x30)
        if raw[0x2D]:
            return
        left, _, right, n = struct.unpack_from("<4I", raw)
        walk(left)
        size, cap = struct.unpack_from("<2I", raw, 0x24)
        text = raw[0x14:0x14 + size] if cap < 16 else g.read(struct.unpack_from("<I", raw, 0x14)[0], size) if size else b""
        out.append((n, decode(text)))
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
    return shown(g, its[P.OPTIONS_ITEM_LANG][1]), shown(g, re.sub("<[^>]*>", "", its[P.OPTIONS_ITEM_NAMES + k][1]))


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
    windows = {7: "de", 10: "es", 12: "fr", 16: "it", 17: "ja", 29: "sv"}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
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
        for lang, code in (("de", 0x6465), ("sv", 0x7376), ("ja", P.LANG_JA), ("en", P.LANG_EN), ("en", 0x7A7A), ("en", 1)):      # Windows in another language: asked anew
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
        at, last = 0, len(ORDER) - 1
        for key in ["left"] + ["right"] * (last + 1) + ["select"] + ["left"] * 2 + ["select"] * 3 + ["left"] * (last - 1):      # (the ends stop)
            step(g, key)
            at = max(0, at - 1) if key == "left" else min(last, at + 1)
            lang = ORDER[at]
            check("%s: %s" % (key, NAME[lang]), row(g) == (NAME[lang], P.TEXTS[lang]["language"][0]), row(g))
            check("... still on the row, on the page, set", (C.sel(g), g.menu_state()) == (P.OPTIONS_ITEM_LANG, P.PAGE_OPTIONS) and g.u32(g.gp + P.LANG_MARK) in (MARK(lang), 0 if at else MARK(lang)),
                  "sel %d page %02X mark %08X" % (C.sel(g), g.menu_state(), g.u32(g.gp + P.LANG_MARK)))
            same("...", g, lang)
        g.shot(os.path.join(out, "options_%s.png" % lang))
        for n in range(40):                                   # again and again: nothing is lost
            g.write(C.O.MENU_INJ + 4 * C.O.KEYS["right" if n % 10 < 5 else "left"], struct.pack("<f", 1.0))
            time.sleep(0.15)
        time.sleep(0.3)
        same("after 40 quick steps", g, next(lang for lang in ORDER if NAME[lang] == row(g)[0]))
        while row(g)[0] != "Deutsch":
            step(g, "left")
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


ADDED = ("pt", "zz", "aa", "ru")                                      # languages that the test adds
NO_LANGUAGE = ("ptx", "f", "1a")                              # names of files that are none


def clear_added():
    for name in ADDED + NO_LANGUAGE:
        path = os.path.join(FOLDER, "text-%s.csv" % name)
        if os.path.exists(path):
            os.remove(path)
    for lang in NAME:                                         # (part_files puts them aside)
        path = os.path.join(FOLDER, "text-%s.off" % lang)
        if os.path.exists(path):
            os.replace(path, path[:-3] + "csv")


RUSSIAN = "Русский".encode("cp1251").decode("cp1252")


def part_files(out):
    third = {n: list(lines) for n, lines in FILES["en"].items()}
    third[P.TXT_LANG_NAME] = ["Português"]
    third[P.LANG_PROBE] = ["Definições"]
    third[201] = ["Modo de corrida"]
    third[100] = ["<scale 0.75>Volta %s/3</scale>"]              # a wrong placeholder: English
    third[P.TXT_OPP_TAB] = ["100 %d errado"]
    third[987] = ["desconhecido"]                               # an unknown id: dropped
    for n in (202, 204, P.TXT_LANG_NAME + 1):                   # missing: English
        del third[n]
    third[P.TXT_CREDITS] = ["Obrigado!"]
    aside = lambda *langs: [os.rename(os.path.join(FOLDER, "text-%s.csv" % x), os.path.join(FOLDER, "text-%s.off" % x)) for x in langs]
    g = None
    try:
        write_texts("pt", third)
        write_texts("zz", {**third, P.TXT_LANG_NAME: ["algo"]})           # (small letters: before Español all the same)
        write_texts("ru", {**third, P.TXT_LANG_NAME: [RUSSIAN]})          # (another script: last)
        write_texts("aa", {**third, P.TXT_LANG_NAME: ['"Zulu"']})
        g = start("pt")
        same("a language of the player's own, faulty", g, "pt", third)
        got = texts_of(g)
        check("... what is wrong or missing is English", (got[100], got[202], got.get(987)) == (FILES["en"][100], FILES["en"][202], None), (got[100], got[202], got.get(987)))
        options(g)
        g.shot(os.path.join(out, "options_pt.png"))
        names = sorted([NAME[lang] for lang in ORDER[2:-1]] + ["Português", "algo", "Zulu"], key=str.lower) + [NAME["ja"], RUSSIAN]
        order = ["Deutsch", "English"] + names
        at = order.index("Português")
        for key in ["right"] * (len(order) - at) + ["left"] * len(order):
            step(g, key)
            at = max(0, at - 1) if key == "left" else min(len(order) - 1, at + 1)
            check("by their names, %s: %s" % (key, order[at]), row(g)[0] == order[at], row(g))
        while row(g)[0] != "Português":
            step(g, "right")
        os.remove(os.path.join(FOLDER, "text-pt.csv"))
        g.write(km("km_langwin"), struct.pack("<I", P.LANG_EN))
        g.start_time_trial(0, 0)
        time.sleep(1.0)
        same("its file gone: the language of Windows (here English)", g, "en")
        g.kill()
        clear_added()
        for name in NO_LANGUAGE:
            write_texts(name, third)
        g = start("en")                                       # (first the game: gameslot.py copies a missing file from game\\)
        aside(*ORDER[2:])
        options(g)
        for key, name in (("right", "Deutsch"), ("right", "English"), ("left", "Deutsch"), ("select", "English")):
            step(g, key)
            check("two languages turn over, %s: %s" % (key, name), row(g)[0] == name, row(g))
        aside("de")
        step(g, "right")
        check("English alone: nothing to choose", row(g)[0] == "English", row(g))
        step(g, "left")
        check("... nor to the left", row(g)[0] == "English", row(g))
    finally:
        if g:
            g.kill()
        clear_added()


def memory(g):
    """The game's own readable memory: (address, bytes) of each region."""
    import ctypes
    from ctypes import wintypes as W

    class Info(ctypes.Structure):
        _fields_ = [("base", ctypes.c_ulonglong), ("alloc", ctypes.c_ulonglong), ("aprot", W.DWORD), ("part", W.DWORD), ("size", ctypes.c_ulonglong),
                    ("state", W.DWORD), ("prot", W.DWORD), ("type", W.DWORD), ("pad", W.DWORD)]
    k, info, at = ctypes.WinDLL("kernel32"), Info(), 0x10000
    k.VirtualQueryEx.argtypes = [W.HANDLE, ctypes.c_ulonglong, ctypes.c_void_p, ctypes.c_size_t]
    while at < 0x7FFF0000 and k.VirtualQueryEx(g.h, at, ctypes.byref(info), ctypes.sizeof(info)):
        if info.state == 0x1000 and info.type == 0x20000 and info.prot in (4, 0x40):        # committed, private, to read and write
            try:
                yield info.base, g.read(info.base, info.size)
            except OSError:
                pass
        at = info.base + info.size


def part_fonts(out):
    import font_accents as F
    from mhk2patch.font_letters import LETTERS_HEADING, LETTERS_TEXT
    g = start("fr")
    try:
        regions, fonts = list(memory(g)), {}
        for name in F.FONTS:
            glyphs, text = F.load("fnt30px_" + name)
            own = re.search("charset ([^\r\n]*)", text)[1]          # (with ü twice)
            new = LETTERS_HEADING if name == "redoutline" else LETTERS_TEXT
            fonts.setdefault("".join([own, *new]) + chr(P.FONT_KANA) * len(KANA_GLYPHS) + P.FONT_STAR, []).append((name, [F.width(glyphs[c]) - 1 for c in own], own.index("ü"), [w - 1 for w, _ in new.values()] + [glyph[0] - 1 for glyph in (*KANA_GLYPHS.values(), STAR_GLYPH)]))
        for chars, of in fonts.items():
            text = chars.encode("cp1252") + b"\0"
            places = [base + m.start() for base, data in regions for m in re.finditer(re.escape(text), data)]
            found = {}
            for base, data in regions:                        # the strings that own them, each in a font
                for place in places:
                    for m in re.finditer(re.escape(struct.pack("<I", place)), data):
                        font = base + m.start() - 4 - P.FONT_CHARSET
                        try:
                            size, first, end = g.u32(font + P.FONT_CHARSET + 0x14), g.u32(font + P.FONT_RECTS), g.u32(font + P.FONT_RECTS + 4)
                            if size == len(chars) and end - first == size * P.FONT_GLYPH_SIZE:
                                found[font] = [struct.unpack_from("<4f", g.read(first + k * P.FONT_GLYPH_SIZE + 4, 16)) for k in range(size)]
                        except OSError:
                            pass
            names = ", ".join(name for name, _, _, _ in of)
            check("%s: %d fonts with %d characters" % (names, len(of), len(chars)), len(found) == len(of), len(found))
            for font, rects in found.items():
                widths = [int(r[2]) for r in rects]
                fits = [name for name, own, twice, _ in of if [k for k, (a, b) in enumerate(zip(own, widths)) if a != b] in ([], [twice])]          # (load() knows only the second ü)
                check("%s: the game's own glyphs as wide as before" % names, fits, [[(own[k], a, b) for k, (a, b) in enumerate(zip(wide, widths)) if a != b] for _, wide, _, _ in of])
                check("%s: the new letters as wide as in the table" % names, all(w <= full <= w + 1 for w, full in zip(widths[P.FONT_GLYPHS:], of[0][3])), list(zip(chars[P.FONT_GLYPHS:], widths[P.FONT_GLYPHS:], of[0][3])))
                space = struct.unpack("<f", g.read(font + P.FONT_SPACE, 4))[0]
                mean = (sum(widths[:P.FONT_GLYPHS]) + P.FONT_GLYPHS) / P.FONT_GLYPHS * 0.5
                check("%s: a space as wide as before (%.3f)" % (names, mean), abs(space - mean) < 1e-4, space)
                check("%s: all glyphs as high" % names, all(r[3] <= 45 for r in rects[P.FONT_GLYPHS:]), [r[3] for r in rects])
    finally:
        g.kill()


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
            got[name] = (g.menu_state(), [(typ, y, shown(g, t)) for typ, y, t in C.items(g, raw=True)])
            if shots:
                g.shot(os.path.join(out, "%s_%s.png" % (lang, name.replace(" ", "_").lower())))
        except Exception as e:
            check("%s: page %s opens" % (lang, name), False, repr(e))
            raise
    return got


def part_pages(out, lang):
    """The pages of a game started in lang, with pictures, and those of it after a switch to the language beside it."""
    key = "right" if lang in ("de", "sv") else "left"
    other, seen = ORDER[ORDER.index(lang) + (1 if key == "right" else -1)], {}
    g = start(lang)
    try:
        M.ready(g)
        pages(g, out, lang, True)                             # (pages keep what was open: compared are second visits)
        seen["start"] = pages(g, out, lang, False)
        options(g)
        step(g, key)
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
    starts, switched = {}, []
    for lang in NAME:
        path = os.path.join(out, "pages_%s.json" % lang)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for key, seen in json.load(f).items():
                    switched.append((lang, key[1:], seen)) if key[0] == ">" else starts.update({key: seen})
    for lang, to, seen in switched:
        for name in seen if to in starts else ():
            a, b = starts[to][name], seen[name]
            check("%s after a switch from %s as after a start in it: %s" % (to, lang, name), a == b, [(x, y) for x, y in zip(a[1], b[1]) if x != y][:3] or (a, b))


PARTS = {"first": part_first, "switch": part_switch, "files": part_files, "fonts": part_fonts, "same": part_same,
         **{"pages_" + lang: lambda out, lang=lang: part_pages(out, lang) for lang in NAME}}


def main():
    build, out = sys.argv[1:3]
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), EXE, "60"], check=True, stdout=subprocess.DEVNULL)
    kept = gametexts.install(build, T.GAME)
    clear_added()                                             # (of "files" of another folder: gameslot.py copies what is new)
    print("the game's data: %s" % DATA)
    try:
        for part in sys.argv[3:] or ("first", "switch", "files", "fonts"):
            print("== " + part)
            PARTS[part](out)
    finally:
        gametexts.restore(kept)
        T.restore()
    print("RESULT", "FAIL (%d)" % len(fails) if fails else "ok")
    sys.exit(bool(fails))


if __name__ == "__main__":
    main()
