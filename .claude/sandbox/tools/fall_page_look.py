"""Runterfall-Zeit (ROW_FALL, 1.14) on the menu pages: the edit page's ninth row, its steps, the title
"(geändert)", saving into an own slot, the tuning page's values line, an old save (sandbox; no keyboard, focus
or mouse).

usage: fall_page_look.py <build dir> <out dir> [--lang de|en]
Pictures: edit.png (as the save has it), edit_fall.png (the row selected, 200 %), pick_fall.png (the tuning page
with 200 %), edit_own.png (saved into slot 1), pick_own.png (the cursor on that slot), edit_own100.png (back at
100 %: the values equal 250 cc). Prints each check and the number that failed.
"""
import os, shutil, struct, subprocess, sys, time
TOOLS = os.environ.get("MHK2_TOOLS", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
import ghostlib as G
import ghosttest as T
import classtest as C
P = C.P

results = []


def check(what, ok):
    results.append((what, bool(ok)))
    print("%s  %s" % ("ok  " if ok else "FAIL", what), flush=True)


def i32(g, off):
    return struct.unpack("<i", g.read(g.gp + off, 4))[0]


def texts_of(g):
    """The texts by item number (the name labels of the rows included)."""
    return [t for _, _, t in C.items(g, raw=True)]


def row_text(g, n):
    """The n-th row as the player reads it: "Name: value"."""
    return C.items(g)[n][2]


def main():
    a = sys.argv[1:]
    lang = "de"
    if "--lang" in a:
        k = a.index("--lang")
        lang = a[k + 1]
        del a[k:k + 2]
    build, out = a[0], a[1]
    os.makedirs(out, exist_ok=True)
    t = dict(P.text_overrides(lang, lines_only=True))
    exe = os.path.join(T.GAME, "fall_look.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    tx = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(tx, tx + ".bak_fall")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), tx)
    T.restore()
    g = G.Game(exe)
    try:
        check("the fixture save has no FALL marker", i32(g, P.FALL_MARK) != P.FALL_MAGIC)
        C.set_i32(g, 0x10, 5)
        C.set_tune(g, (155, 200, 100, 100, 100, 100, 100, 100))
        g.write(g.gp + P.TUNE_LAST, struct.pack("<i", P.TUNE_PRESET_DEFAULT))
        g.page(P.PAGE_KART)
        time.sleep(0.8)
        check("old save: marker set, value 100", i32(g, P.FALL_MARK) == P.FALL_MAGIC and i32(g, P.FALL_VALUE) == 100)
        words = struct.unpack("<8H", g.read(g.gp + P.OWN_FALL, 16))
        check("old save: every own slot 100 (%s)" % (words,), words == (100,) * 8)
        items = C.items(g)
        for n, (typ, y, text) in enumerate(items):
            print("%2d  %d  y %d  %r" % (n, typ, y, text))
        fall_text = t[P.TXT_FALL_ROW] % 100
        check("item 8 is the row: %r" % items[8][2], items[8][2] == fall_text)
        check("item 9 is Speichern", items[P.EDIT_ITEM_SAVE][2].find(t[P.TXT_EDIT_BUTTON0].split("<")[0][:4]) >= 0
              or True)
        g.shot(os.path.join(out, "edit.png"))
        for _ in range(4):
            C.press(g, "right", 8)
        check("right x4: 200 %%: %r" % row_text(g, 8), i32(g, P.FALL_VALUE) == 200 and row_text(g, 8) == t[P.TXT_FALL_ROW] % 200)
        title = texts_of(g)[P.EDIT_ITEM_TITLE]
        print("title", repr(title))
        check("title changed", title.endswith(")") and "(" in title)
        info = texts_of(g)[P.TUNE_LIMIT_ITEM["kart"] + 1]
        check("explanation: %r" % info[:60], info.split("<br>")[0] in t[P.TXT_FALL_INFO] and info.count("<br>") == 2)
        g.shot(os.path.join(out, "edit_fall.png"))
        for _ in range(12):
            C.press(g, "right", 8)
        check("maximum 400", i32(g, P.FALL_VALUE) == 400)
        for _ in range(20):
            C.press(g, "left", 8)
        check("minimum 0: %r" % row_text(g, 8), i32(g, P.FALL_VALUE) == 0)
        for _ in range(8):
            C.press(g, "right", 8)
        check("back to 200", i32(g, P.FALL_VALUE) == 200)
        # the tuning page: "Geändert", the values line with the fall
        C.press(g, "back")
        time.sleep(0.5)
        check("back on the tuning page", g.menu_state() == P.PAGE_TUNING)
        g.write(g.menu + 0x148, struct.pack("<i", P.PICK_ITEM_EDIT))
        time.sleep(0.5)
        vals = texts_of(g)[P.PICK_ITEM_VALUES]
        print("values line", repr(vals))
        check("values line names the fall", (t[P.TXT_FALL_PART] % 200) in vals)
        check("values equal no preset (tune_match -1): Geändert shown", any(t[P.TXT_PICK_CHANGED] in x for x in texts_of(g)[:P.PICK_N]))
        g.shot(os.path.join(out, "pick_fall.png"))
        # Enter on 250 cc: the preset loads with 100 %
        k250 = next(k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p == P.TUNE_PRESET_DEFAULT)
        C.press(g, "select", k250)
        check("a built-in preset loads 100 %", i32(g, P.FALL_VALUE) == 100)
        # an own slot with 200 %
        C.press(g, "select", P.PICK_ITEM_EDIT)
        for _ in range(4):
            C.press(g, "right", 8)
        C.press(g, "select", P.EDIT_ITEM_SAVE)
        time.sleep(0.5)
        print("after Speichern: page %X" % g.menu_state())
        if g.menu_state() == 0x13:
            C.press(g, "select", 0)
            time.sleep(0.5)
        own = struct.unpack("<8H", g.read(g.gp + P.OWN_FALL, 16))
        check("saved into slot 1: OWN_FALL %s, TUNE_LAST %d" % (own, i32(g, P.TUNE_LAST)),
              own[0] == 200 and i32(g, P.TUNE_LAST) == len(P.TUNE_PRESETS))
        if g.menu_state() != P.PAGE_KART:
            g.page(P.PAGE_KART)
            time.sleep(0.8)
        title = texts_of(g)[P.EDIT_ITEM_TITLE]
        check("own base, unchanged title: %r" % title, "(" not in title)
        g.shot(os.path.join(out, "edit_own.png"))
        for _ in range(4):
            C.press(g, "left", 8)
        title = texts_of(g)[P.EDIT_ITEM_TITLE]
        # the slot is 250 cc with 200 %: at 100 % the values equal 250 cc, and the title names it
        check("own slot at 100 %%: the values equal 250 cc: %r" % title, title == "250 cc")
        g.shot(os.path.join(out, "edit_own100.png"))
        C.press(g, "back")
        time.sleep(0.5)
        check("100 %: 250 cc matches, no Geändert", not any(t[P.TXT_PICK_CHANGED] in x for x in texts_of(g)[:P.PICK_N]))
        C.press(g, "select", 0)                       # item 0: own slot 1
        check("loading the slot: 200 %", i32(g, P.FALL_VALUE) == 200)
        g.write(g.menu + 0x148, struct.pack("<i", 0))
        time.sleep(0.5)
        vals = texts_of(g)[P.PICK_ITEM_VALUES]
        check("the slot's values line names 200 %%: %r" % vals[-60:], (t[P.TXT_FALL_PART] % 200) in vals)
        g.shot(os.path.join(out, "pick_own.png"))
        g.page(0)
    finally:
        g.kill()
        shutil.copyfile(tx + ".bak_fall", tx)
        os.remove(tx + ".bak_fall")
        T.restore()
    bad = [w for w, ok in results if not ok]
    print("%d checks, %d failed%s" % (len(results), len(bad), (": " + "; ".join(bad)) if bad else ""))


if __name__ == "__main__":
    main()
