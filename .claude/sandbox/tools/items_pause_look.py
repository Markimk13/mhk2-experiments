"""The line of "Items" on the pause page and on the championship page (#43, follow-ups point 2):
checks of the texts and pictures. Belongs in .claude/sandbox/tools/.

usage: items_pause_look.py <build dir> <out dir> [--lang de|en] [step ...]

<build dir>: a patcher output (with --lang en: built with it). The tool makes a test build of it
(prep_class5.py) in a free game folder and puts the build's text-20.csv there for the run. Steps
(one race each; no argument: all), in which the pause page is built anew for each set of values:

  class    championship, 150 cc: stock values; "Spezial" 100 % with 4.5 s; "Pro Item" on with
           "Geändert" and 1 s; the longest entry; the longest line of "Gegner" at the same time;
           no marker of "Items" (an old save): the game's values
  tuning   championship in the tuning class with the longest tuning values: the same sets
  two      championship of two players (mode 3), 250 cc
  off      a time trial (mode 0) and a duel (mode 2): no line of "Gegner", none of "Items"
  champ    the page "Erweitert": the line under the button "Items", the same text
  doc      (only when named) screenshots/15-pause-info.png: the tuning class with the preset 250 cc,
           track 4, "Geändert" with 1 s; MHK2_GAME=game_en and an English build for the docs
"""
import os
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
sys.path.insert(0, TOOLS)
import classtest as C      # noqa: E402
import pause_look as PL    # noqa: E402

P, G, T = C.P, C.G, C.T
WIDE_TUNE = (390, 1000, 400, 400, 400, 200, 800, 300)      # the longest numbers of every value
results = []


def check(what, ok, got=""):
    results.append((what, ok))
    print("%s %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else ": " + got), flush=True)


def i32w(g, off, v):
    g.write(g.gp + off, struct.pack("<i", v))


def set_items(g, respawn, special=0, entry=None, mark=True):
    i32w(g, P.ITEM_RESPAWN_VALUE, respawn)
    i32w(g, P.ITEM_SPECIAL_VALUE, special)
    i32w(g, P.ITEM_PERITEM_VALUE, int(entry is not None))
    i32w(g, P.ITEM_PRESET_VALUE, entry or 0)
    for k, value in enumerate(P.item_std_values()):          # (the page "Erweitert" lists the cells' changes)
        i32w(g, P.ITEM_CELL_VALUES + 4 * k, value)
    g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC if mark else 0))
    g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC if mark else 0))


def set_opp(g, wide):
    """"Gegner" as in the game, or its longest line ("Pro Figur", own tempos, 50 karts)."""
    C.set_opp(g, C.OPP_STD)
    i32w(g, P.KARTS_VALUE, 50 if wide else 7)
    for k, std in enumerate(P.RESET_DEFAULTS):                  # the resets (1.14): a line of their own when one is changed
        i32w(g, P.RESET_VALUES + 4 * k, 95 if wide else std)
    g.write(g.gp + P.RESET_MARK, struct.pack("<I", P.RESET_MAGIC))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for off, magic in ((P.CHARS_MARK, P.CHARS_MAGIC), (P.CHARS_ON_MARK, P.CHARS_ON_MAGIC), (P.CHARS_SIZE_MARK, P.CHARS_SIZE_MAGIC)):
        g.write(g.gp + off, struct.pack("<I", magic))
    i32w(g, P.PERCHAR_VALUE, int(wide))
    i32w(g, P.CHARS_PRESET_VALUE, 0)
    for k in range(P.CHARS):
        i32w(g, P.CHAR_TEMPO_VALUES + 4 * k, -50 if k % 2 else 200)
        i32w(g, P.CHAR_SMART_VALUES + 4 * k, 1)
        i32w(g, P.CHAR_ON_VALUES + 4 * k, 1)
        i32w(g, P.CHAR_SIZE_VALUES + 4 * k, 100)


def secs(t, v):
    return t[P.TXT_ITEMS_SECS] % (v // 10) if v % 10 == 0 else t[P.TXT_ITEMS_SECS + 1] % (v // 10, v % 10)


def cases(t):
    """(name, arguments of set_items, the longest line of "Gegner", the wanted line of "Items")."""
    de = t[P.TXT_ITEMS_LINE].startswith("Spezial:")
    sp, box = ("Spezial", "Neue Box") if de else ("Special", "Box respawn")
    names = [t[P.TXT_ITML_NAME0 + e] for e in range(len(P.ITEM_PRESETS) + 1)]
    long = max(range(len(names)), key=lambda e: len(names[e]))
    return (("stock", (30,), False, "%s: 0 %%, %s: 3 s" % (sp, box)),
            ("special", (45, 100), False, "%s: 100 %%, %s: %s" % (sp, box, secs(t, 45))),
            ("own", (10, 0, P.ITEMS_CHANGED), False, "%s: 1 s, %s" % (box, "Geändert" if de else "Changed")),
            ("longest", (45, 100, long), True, "%s: %s, %s" % (box, secs(t, 45), names[long])),
            ("longest_off", (45, 100), True, "%s: 100 %%, %s: %s" % (sp, box, secs(t, 45))),
            ("nomark", (0, 0, None, False), False, "%s: 0 %%, %s: 3 s" % (sp, box)))


def rows(g, menu):
    """The y of the two volumes and the buttons (every item from the first volume on)."""
    begin, end = struct.unpack("<II", g.read(menu + 0x134, 8))
    ys = [struct.unpack("<f", g.read(e + 0x28, 4))[0] for e in range(begin, end, 0x54)]
    return sorted({round(y) for y in ys if y >= P.PAUSE_Y_NEW[0]})


def pause_page(g, t, out, step):
    menu, page = PL.pause(g)
    for name, args, wide, want in cases(t):
        set_items(g, *args)
        set_opp(g, wide)
        g.r.call(PL.PAGE_SET, ecx=menu, args=(page,))
        time.sleep(0.5)
        lines = [C.plain(x) for _, x in PL.items(g, menu) if t[P.TXT_CHAMP_OPP] + ":" in x]
        tail = lines[0].split("<br>")[-2 if wide else -1] if lines else "no line"
        check("%s, %s: 'Items: %s'" % (step, name, want), tail == "Items: " + want, repr(lines))
        resets = t[P.TXT_PAUSE_RESETS[1]].split("%s")[0].split("<br>")[1] + ", ".join(t[P.TXT_ERW_V_RESET0 + k] % secs(t, 95) for k in range(3))
        got = [x for x in lines[0].split("<br>") if x.startswith(C.plain(resets).split(":")[0])] if lines else []
        check("%s, %s: the line of the resets" % (step, name), got == ([C.plain(resets)] if wide else []), repr(got))
        down = P.PAUSE_Y_CHAMP + P.PAUSE_Y_RESETS * wide
        check("%s, %s: volumes and buttons %d lower" % (step, name, down),
              rows(g, menu) == sorted({y + down for y in P.PAUSE_Y_NEW}), repr(rows(g, menu)))
        g.shot(os.path.join(out, "%s_%s.png" % (step, name)))


def race(g, cls, mode, track=0):
    for k in range(4):
        i32w(g, 0x28 + 4 * k, track)
    i32w(g, 0x48, 0)
    set_items(g, 30)
    set_opp(g, False)
    g.start_time_trial(cls, track, mode)
    time.sleep(1.5)


def run(exe, t, out, step):
    T.restore()
    g = G.Game(exe)
    try:
        C.set_i32(g, C.UNLOCKED, 5)
        C.set_tune(g, WIDE_TUNE)
        if step == "champ":
            i32w(g, 0x10, 2)
            for name, args, wide, want in cases(t)[:-1]:         # (without the marker the page writes the stock values)
                set_items(g, *args)
                set_opp(g, wide)
                g.page(P.PAGE_ITEMS)
                time.sleep(0.6)
                its = C.items(g)
                check("champ, %s: '%s'" % (name, want), C.plain(its[P.TUNE_LIMIT_ITEM["items"] + 1][2]).startswith(want), repr(its))
                g.shot(os.path.join(out, "champ_%s.png" % name))
        elif step == "doc":
            C.set_tune(g, C.TUNE_DEFAULT)
            race(g, 5, 1, track=4)
            set_items(g, 10, 0, 5)                   # "Starke Items"
            PL.pause(g)
            g.shot(os.path.join(out, "15-pause-info.png"))
        elif step == "off":
            for mode in (0, 2):
                race(g, 2, mode)
                menu, _ = PL.pause(g)
                texts = [x for _, x in PL.items(g, menu)]
                check("mode %d: no line of 'Gegner' or 'Items'" % mode,
                      not any("Items" in x or t[P.TXT_CHAMP_OPP] + ":" in x for x in texts), repr(texts))
                check("mode %d: volumes and buttons where they were" % mode, rows(g, menu) == sorted(set(P.PAUSE_Y_NEW)),
                      repr(rows(g, menu)))
                g.shot(os.path.join(out, "off_mode%d.png" % mode))
                g.page(0)
                time.sleep(1.5)
        else:
            race(g, *{"class": (2, 1), "tuning": (5, 1), "two": (4, 3)}[step])
            pause_page(g, t, out, step)
    finally:
        g.kill()


def main():
    a = sys.argv[1:]
    lang = "de"
    if "--lang" in a:
        k = a.index("--lang")
        lang = a[k + 1]
        del a[k:k + 2]
    build, out, steps = a[0], a[1], a[2:] or ["class", "tuning", "two", "off", "champ"]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "ipl_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_ipl")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    t = dict(P.text_overrides(lang, lines_only=True))
    try:
        for step in steps:
            run(exe, t, out, step)
    finally:
        shutil.copyfile(texts + ".bak_ipl", texts)
        os.remove(texts + ".bak_ipl")
        T.restore()
    bad = [w for w, ok in results if not ok]
    print("%d checks, %d failed%s" % (len(results), len(bad), (": " + "; ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
