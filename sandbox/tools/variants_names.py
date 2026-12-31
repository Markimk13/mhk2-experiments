"""The names of an item's variants (1.14-pre202, #41 point 9). Belongs in sandbox/tools/. No keyboard, focus or mouse.
usage: variants_names.py <out dir> [keys] [slots] [save] [old] [typing] [mouse] [look]     (E2E_PLANNERS: the patch memory)

keys   the way to the name and back, the name page (field, title, prompt), store, leave, empty; delete and new; R and Entf
slots  a name makes the preset "Geändert"; own slots, "Speichern", a copy, "Zurücksetzen", Entf, delete, a step to another preset and back
save   names in settings.dat: set, a race, the game again
slots0 the same with the name of "Normal"
before a save of the build before the names of "Normal" (ghost_old.exe in the game folder): its names stay
old    a save without names (whatever stands in their room): the same settings, no names; the marker
typing the characters that the name page takes: eight, none of the texts' markup
mouse  a click on the name, on "Weiter"
look   pictures: every row selected, the widest and usual names, the name page (MHK2_GAME=game_en for the English ones)"""
import os
import shutil
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C
import gametexts   # noqa: E402
import variants_page as V
import grid_test as GT
import hotkeys_test as H
import mhk2patch.consts as Q
from mhk2patch.texts import TEXTS
from mhk2patch import model as M

check, COLS, NAME = V.check, Q.VARS_COLS, Q.VARS_COL_NAME


def enc(name):
    return name.encode("cp1252").ljust(Q.VNAME_LEN, b"\0")


def names(g, k=0, item=4):
    """The five of an item in set k, that of "Normal" (a room of its own) first."""
    raw = g.read(g.gp + Q.vname0_item(k, item), Q.VNAME_LEN) + g.read(g.gp + Q.vname_item(k, item), Q.VNAME_ITEM)
    return [raw[n:n + 8].rstrip(b"\0").decode("cp1252") for n in range(0, len(raw), 8)]


def rows(g):
    """What stands in front of the rows."""
    t = [C.plain(x[2]).strip(" »«<>") for x in C.items(g, raw=True)]
    return [t[v * COLS + NAME] for v in range(struct.unpack("<i", g.read(C.km_field("km_vpage"), 4))[0])]


def hint(g):
    return C.plain(C.items(g, raw=True)[-1][2])


def usual(v, special=False):
    en = gametexts.language(C.GAME) == "en"
    return ("Special" if en else "Spezial") if special else ("Variant %d" if en else "Variante %d") % (v + 1)


def start(g, item=4, n=5):
    V.setup(g)
    values = V.preset(g, "ip_std")
    g.write(g.gp + Q.vname_item(0, 0), bytes(Q.VNAME_SET))
    g.write(g.gp + Q.vname0_item(0, 0), bytes(Q.VNAME0_SET))
    if n:
        values, blk = M.var_save(values, bytes(Q.VAR_BLOCK), item, V.FIVE[4][:n])
        V.put(g, values, blk)
    V.page(g, item)


def rename(g, v, name, how="select"):
    C.press(g, "select", v * COLS + NAME)
    ok = g.menu_state() == Q.PAGE_NAME
    if name is not None:
        C.set_menu_name(g, name)
    C.press(g, how, 0)
    return ok and g.menu_state() == Q.PAGE_VARS and C.sel(g) == v * COLS + NAME


def key(g, k):
    """R or Entf (rep_update's field of the keys of this frame)."""
    H.tap(g, {"r": H.R, "del": H.DEL}[k])
    time.sleep(0.4)


def keys(out):
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        start(g)
        base = ["Normal", usual(1), usual(2, True), usual(3), usual(4)]
        check(rows(g) == base, "no names: %s" % rows(g))
        GT.goto(g, COLS)
        C.press(g, "left")
        check(C.sel(g) == COLS + NAME, "left from the icon leads to the name (%d)" % C.sel(g))
        C.press(g, "right")
        check(C.sel(g) == COLS, "right from the name to the icon (%d)" % C.sel(g))
        C.press(g, "left")
        C.press(g, "left")
        check(C.sel(g) == COLS + Q.VARS_COL_DEL, "left from the name: round to Löschen (%d)" % C.sel(g))
        C.press(g, "right")
        check(C.sel(g) == COLS + NAME, "right from Löschen: the name (%d)" % C.sel(g))
        way = [C.nav(g, "up"), C.nav(g, "down"), C.nav(g, "down"), C.nav(g, "down"), C.nav(g, "down"), C.nav(g, "down"), C.nav(g, "up")]
        check(way == [NAME, COLS + NAME, 2 * COLS + NAME, 3 * COLS + NAME, 4 * COLS + NAME, Q.VARS_ITEM_BACK, 4 * COLS + NAME],
              "up to Normal's name, down the names to Zurück and back: %s" % way)
        GT.goto(g, 0)
        C.press(g, "left")
        check(C.sel(g) == NAME, "left from Normal's icon: its name (%d)" % C.sel(g))
        C.press(g, "left")
        check(C.sel(g) == Q.VARS_COL_STR + 3, "it has no Löschen: left from its name goes round to its last value (%d)" % C.sel(g))
        C.press(g, "right")
        check(C.sel(g) == NAME, "right from there: the name again (%d)" % C.sel(g))
        GT.walk(g, 80, 9)
        check(not GT.bad, "random keys over the page as the model")
        # the name page
        V.cursor(g, COLS + NAME)
        time.sleep(0.4)
        said = V.explained(g)
        check("8" in said and "Enter" in said, "the explanation: " + said)
        C.press(g, "select", COLS + NAME)
        t = [C.plain(x[2]) for x in C.items(g, raw=True)]
        check(g.menu_state() == Q.PAGE_NAME and C.typed_name(g) == "" and usual(1) in t[2] and "8" in t[2], "Enter: the name page, the field empty: %s" % t)
        C.set_menu_name(g, "Ölfaß-ä!")
        C.press(g, "select", 0)
        check(g.menu_state() == Q.PAGE_VARS and C.sel(g) == COLS + NAME and rows(g)[1] == "Ölfaß-ä!" and names(g) == ["", "Ölfaß-ä!", "", "", ""],
              "Weiter: the name with umlauts, eight letters: %s %s" % (rows(g), names(g)))
        C.press(g, "select", COLS + NAME)
        t = [C.plain(x[2]) for x in C.items(g, raw=True)]
        check((C.typed_name(g), g.u32(g.menu + 0x174)) == ("Ölfaß-ä!", 8) and usual(1) in t[2], "again: the field holds it, the cursor behind it")
        C.set_menu_name(g, "Anders")
        C.press(g, "back", 0)
        check(g.menu_state() == Q.PAGE_VARS and rows(g)[1] == "Ölfaß-ä!" and C.sel(g) == COLS + NAME, "Esc leaves it as it was")
        check(rename(g, 1, "zwölfBuchst.") and names(g)[1] == "zwölfBuc", "a longer one is cut to eight: %s" % names(g))
        check(rename(g, 2, "Riese") and rename(g, 4, "Q") and rows(g) == ["Normal", "zwölfBuc", "Riese", usual(3), "Q"], "more names: %s" % rows(g))
        # another look: the usual name follows it, an own one stays
        g.write(g.menu + 0x148, struct.pack("<i", -1))
        C.press(g, "right", 2 * COLS + Q.VARS_COL_LOOK)
        check(rows(g)[2] == "Riese", "another icon keeps the name")
        check(rename(g, 2, "") and rows(g)[2] == usual(2) and names(g)[2] == "", "an empty name: the usual one, %s" % rows(g)[2])
        rename(g, 2, "Riese")
        C.press(g, "select", 1 * COLS + Q.VARS_COL_DEL)
        check(rows(g) == ["Normal", "Riese", usual(2), "Q"] and names(g) == ["", "Riese", "", "Q", ""], "Löschen: the names behind it move up: %s" % rows(g))
        C.press(g, "select", Q.VARS_ITEM_NEW)
        check(rows(g) == ["Normal", "Riese", usual(2), "Q", usual(4)], "Neue Variante has none: %s" % rows(g))
        C.press(g, "select", 4 * COLS + Q.VARS_COL_DEL)
        C.press(g, "select", 3 * COLS + Q.VARS_COL_DEL)
        check(names(g) == ["", "Riese", "", "", ""], "the last ones deleted: %s" % names(g))
        # the keys
        blk, cel = V.block(g), V.cells(g)
        for item, want in ((COLS + NAME, "name"), (NAME, "name"), (COLS + Q.VARS_COL_SHARE, "share"), (COLS, "icon")):
            V.cursor(g, item)
            time.sleep(0.4)
            h = hint(g)
            check(("R:" in h) == (want != "name") and ("Entf:" in h or "Del" in h), "the hint on the %s: %r" % (want, h))
        V.cursor(g, COLS + NAME)
        time.sleep(0.3)
        key(g, "r")
        check(names(g)[1] == "Riese" and (V.block(g), V.cells(g)) == (blk, cel), "R on a name does nothing")
        key(g, "del")
        check(names(g)[1] == "" and rows(g)[1] == usual(1) and (V.block(g), V.cells(g)) == (blk, cel) and C.sel(g) == COLS + NAME, "Entf: the usual name, nothing else")
        rename(g, 1, "Riese")
        V.cursor(g, Q.VARS_ITEM_BACK)
        time.sleep(0.3)
        key(g, "del")
        check(names(g) == [""] * 5 and rows(g) == ["Normal", usual(1, True)], "Entf on Zurück: the whole item without names: %s" % rows(g))
        first(g, out)
        # the names of the other items are their own
        rename(g, 1, "Loch")
        C.press(g, "back")
        check(g.menu_state() == Q.PAGE_ITEMD, "back to the grid")
        V.page(g, 5)
        check(rows(g) == ["Normal", usual(1, True)] and names(g, 0, 4)[1] == "Loch", "another item has its own names")
        g.page(Q.PAGE_ITEMD)
        time.sleep(0.4)
        V.cursor(g, Q.ITEMD_ITEM_STR0 + 4)
        time.sleep(0.3)
        key(g, "del")
        check(names(g, 0, 4)[1] == "", "Entf on the item's button in the grid: no names")
    finally:
        g.kill()


def first(g, out):
    """The name of "Normal" (user 2026-12-23): its button, everywhere it stands, what the other rows do to it."""
    en = gametexts.language(C.GAME) == "en"
    start(g)
    item = TEXTS["en" if en else "de"]["item_names"][4]
    blk, cel = V.block(g), V.cells(g)
    V.cursor(g, NAME)
    time.sleep(0.3)
    said = V.explained(g)
    check("8" in said and "Enter" in said, "its explanation as for the others: " + said)
    C.press(g, "select", NAME)
    t = [C.plain(x[2]) for x in C.items(g, raw=True)]
    check(g.menu_state() == Q.PAGE_NAME and C.typed_name(g) == "" and "Normal" in t[2], "Enter: the name page, the field empty: %s" % t)
    C.press(g, "back", 0)
    check(rename(g, 0, "Kräftig!") and rows(g)[0] == "Kräftig!" and names(g) == ["Kräftig!", "", "", "", ""], "renamed: %s" % rows(g))
    check((V.block(g), V.cells(g)) == (blk, cel) and C.gp_i32(g, Q.ITEM_PRESET_VALUE) == 0, "nothing else changes")
    V.cursor(g, Q.VARS_COL_SHARE)
    time.sleep(0.3)
    check(V.explained(g).endswith(("always " if en else "immer ") + "Kräftig!."), "the share's explanation names it: " + V.explained(g))
    g.shot(os.path.join(out, "normal_share.png"))
    rename(g, 1, "Zwei")
    C.press(g, "select", 1 * COLS + Q.VARS_COL_DEL)
    check(names(g) == ["Kräftig!", "", "", "", ""], "Löschen in another row keeps it: %s" % names(g))
    C.press(g, "select", Q.VARS_ITEM_NEW)
    check(names(g)[0] == "Kräftig!" and rows(g)[-1] == usual(4), "Neue Variante too: %s" % rows(g))
    V.cursor(g, NAME)
    time.sleep(0.3)
    key(g, "r")
    check(names(g)[0] == "Kräftig!", "R does nothing")
    key(g, "del")
    check(names(g) == [""] * 5 and rows(g)[0] == "Normal" and C.sel(g) == NAME, "Entf: Normal again")
    rename(g, 0, "Weg")
    check(rename(g, 0, "") and rows(g)[0] == "Normal", "an empty name: Normal again")
    rename(g, 0, "Weg")
    V.cursor(g, Q.VARS_ITEM_BACK)
    time.sleep(0.3)
    key(g, "del")
    check(names(g) == [""] * 5 and rows(g)[0] == "Normal" and C.gp_i32(g, Q.ITEM_PRESET_VALUE) == 1, "Entf on Zurück: the whole item, Standard again")
    # the line in the grid: the selected item's name, not that of the page opened last
    for v, n in ((M.item_std_values(), 0), (V.FIVE[4], 5)):
        if n:
            V.put(g, *M.var_save(list(Q.item_std_values()), bytes(Q.VAR_BLOCK), 4, [(100, 0x10, (200, 100, 100, 0))]))
        V.page(g, 5)
        for name, want in (("", "Normal"), ("Kräftig!", "Kräftig!"), ("WWWWWWWW", "WWWWWWWW")):
            g.write(g.gp + Q.vname0_item(0, 4), enc(name))
            g.page(Q.PAGE_ITEMD)
            time.sleep(0.4)
            V.cursor(g, Q.ITEMD_ITEM_STR0 + 4)
            time.sleep(0.3)
            line = C.plain(C.items(g, raw=True)[Q.TUNE_LIMIT_ITEM["itemd"] + 1][2])
            check(line.startswith("%s, %s: " % (item, want)), "the grid's line: " + line)
            g.shot(os.path.join(out, "grid_%d_%s.png" % (n, want.strip("!"))))
    # more than three changed strengths: two lines, without the hint
    V.put(g, *M.var_save(list(Q.item_std_values()), bytes(Q.VAR_BLOCK), 4, [(100, 0x10, (400, 400, 400, 60))]))
    g.page(Q.PAGE_ITEMD)
    time.sleep(0.4)
    V.cursor(g, Q.ITEMD_ITEM_STR0 + 4)
    time.sleep(0.3)
    line = C.plain(C.items(g, raw=True)[Q.TUNE_LIMIT_ITEM["itemd"] + 1][2])
    check(line.startswith("%s, WWWWWWWW: " % item) and "Enter" not in line, "four strengths: " + line)
    g.shot(os.path.join(out, "grid_four.png"))
    start(g)
    V.cursor(g, Q.VARS_ITEM_BACK)
    time.sleep(0.3)
    key(g, "del")


def slots0(out):
    """The slots with the name of "Normal"."""
    slots(out, 0)


def slots(out, v=1):
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    chosen = lambda: C.gp_i32(g, Q.ITEM_PRESET_VALUE)
    own1, own2 = Q.LIST_OWN0, Q.LIST_OWN0 + 1
    shown = lambda: [C.plain(x[2]) for x in C.items(g, raw=True)]
    try:
        start(g, n=0)
        import own_slots as S
        L = S.List("itml")
        g.page(Q.PAGE_ITML)
        time.sleep(0.4)
        C.press(g, "select", L.item(1))
        C.press(g, "select", L.item_edit)
        check(chosen() == 1 and g.menu_state() == Q.PAGE_ITEMD, "Standard on the edit page")
        C.press(g, "select", Q.ITEMD_ITEM_STR0 + 4)
        check(rename(g, v, "Loch") and chosen() == 0, "only a name: Geändert (%d)" % chosen())
        check(rename(g, v, "") and chosen() == 1, "... without it Standard again (%d)" % chosen())
        rename(g, v, "Loch")
        C.press(g, "back")
        g.shot(os.path.join(out, "grid_changed.png"))
        # under Erweitert, in the row of the tab
        g.page(Q.PAGE_ITEMS)
        time.sleep(0.5)
        print("tab:", shown()[:12])
        g.shot(os.path.join(out, "tab_changed.png"))
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        print("Erweitert:", shown()[-3:])
        g.shot(os.path.join(out, "erw_changed.png"))
        g.page(Q.PAGE_ITML)
        time.sleep(0.5)
        g.shot(os.path.join(out, "list_changed.png"))
        # the tab's row: a step away from "Geändert" and back
        g.page(Q.PAGE_ITEMS)
        time.sleep(0.4)
        C.press(g, "right", Q.ITEMS_ITEM_PERITEM)
        away = chosen(), names(g)
        C.press(g, "left", Q.ITEMS_ITEM_PERITEM)
        check(away[0] != 0 and away[1] == [""] * 5 and (chosen(), names(g)[v]) == (0, "Loch"), "a step away from Geändert and back: %s, %s" % (away, names(g)))
        # an own slot
        g.page(Q.PAGE_ITML)
        time.sleep(0.4)
        C.press(g, "select", L.item_edit)
        C.press(g, "select", L.save)
        check(g.menu_state() == Q.PAGE_NAME and names(g, 1)[v] == "Loch" and chosen() == own1, "Kopie speichern: slot 1 has the name (%s)" % names(g, 1))
        C.press(g, "back")
        C.press(g, "select", Q.ITEMD_ITEM_STR0 + 4)
        check(rename(g, v, "Krater") and names(g, 1)[v] == "Loch" and chosen() == 0, "renamed: the slot as before while the page is open")
        V.cursor(g, v * COLS + NAME)
        time.sleep(0.4)
        h = hint(g)
        key(g, "del")
        check(names(g)[v] == "Loch" and chosen() == own1, "Entf (%s): the saved name" % h)
        rename(g, v, "Krater")
        C.press(g, "back")
        t = shown()
        check(t[L.save + 4] == S.lines()[Q.TXT_EDIT_BUTTON0], "the grid's button to leave: %r" % t[L.save + 4])
        C.press(g, "select", L.save + 3)
        check(names(g)[v] == "Loch", "Zurücksetzen: the saved name")
        C.press(g, "select", Q.ITEMD_ITEM_STR0 + 4)
        rename(g, v, "Krater")
        C.press(g, "back")
        C.press(g, "back")
        check(names(g, 1)[v] == "Krater" and chosen() == own1 and g.menu_state() == Q.PAGE_ITML, "leaving the page saves it: %s" % names(g, 1))
        C.press(g, "select", L.item(1))
        check(names(g) == [""] * 5 and chosen() == 1, "Standard: no names")
        C.press(g, "select", L.item(own1))
        check(names(g)[v] == "Krater" and chosen() == own1, "the slot: its names")
        C.press(g, "select", L.item_edit)
        C.press(g, "select", L.save)
        C.press(g, "back")
        check(names(g, 2)[v] == "Krater" and names(g, 1)[v] == "Krater", "a copy of the slot has them too")
        C.press(g, "select", Q.ITEMD_ITEM_STR0 + 4)
        rename(g, v, "Kopie")
        C.press(g, "back")
        C.press(g, "back")
        check((names(g, 1)[v], names(g, 2)[v], chosen()) == ("Krater", "Kopie", own2), "renamed in the copy only")
        C.press(g, "select", L.item(own1))
        C.press(g, "select", L.item_edit)
        C.press(g, "select", L.save + 2)
        C.press(g, "select", Q.CONF_ITEM_YES)
        check(names(g, 1) == [""] * 5 and names(g)[v] == "Krater" and chosen() == 0 and names(g, 2)[v] == "Kopie", "the slot deleted: its names gone, the values stay with theirs")
        everything = [n for k in range(9) for i in range(8) for n in names(g, k, i) if n]
        check(everything == ["Krater", "Kopie"], "no name anywhere else: %s" % everything)
    finally:
        g.kill()


ROOM = Q.VNAME_SPANS + Q.VNAME0_SPANS


def save(out):
    """Every set full of names, a race (which writes settings.dat), the game again."""
    rnd = random.Random(9)
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789äöüÄÖÜß-.!"
    want = b"".join(enc("".join(rnd.choice(allowed) for _ in range(rnd.randint(1, 8)))) for _ in range(9 * 40))
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        start(g)
        pos = 0
        for a, n in ROOM:
            g.write(g.gp + a, want[pos:pos + n])
            pos += n
        for page in (C.PAGE_CHAMP, Q.PAGE_ITML, Q.PAGE_TUNING, Q.PAGE_HS, 0x17, 0x18, 0x19, 0x1A, Q.PAGE_STATS, Q.PAGE_ACH, 0):
            g.page(page)
            time.sleep(0.4)
        C.set_i32(g, 0x10, 2)
        g.start_time_trial(2, 3, mode=1)
        time.sleep(1.0)
        got = b"".join(g.read(g.gp + a, n) for a, n in ROOM)
        check(got == want, "the names after the menus and in the race")
    finally:
        g.kill()
    d = open(os.path.join(C.GAME, "settings.dat"), "rb").read()
    check(b"".join(d[a - 4:a - 4 + n] for a, n in ROOM) == want, "settings.dat has all %d" % (len(want) // 8))
    g = C.G.Game(C.NEW_EXE)
    try:
        g.page(Q.PAGE_ITEMS)
        time.sleep(0.5)
        check(b"".join(g.read(g.gp + a, n) for a, n in ROOM) == want, "the game again: all of them")
        V.page(g, 4)
        check(rows(g) == names(g), "on the page: %s" % rows(g))
    finally:
        g.kill()
        C.restore()


def old(out):
    """A save of the version before (its game writes it): no marker of the names, other bytes in their room."""
    C.restore()
    path = os.path.join(C.GAME, "settings.dat")
    g = C.G.Game(C.NEW_EXE)
    try:
        start(g)
        C.set_i32(g, 0x10, 2)
        g.start_time_trial(2, 3, mode=1)
        time.sleep(1.0)
    finally:
        g.kill()
    d = bytearray(open(path, "rb").read())
    fixture = open(os.path.join(C.GAME, "..", "fixtures", "settings.dat"), "rb").read()
    d[Q.VNAME_MARK - 4:Q.VNAME_MARK] = bytes(4)
    for a, n in ROOM[:3]:
        d[a - 4:a - 4 + n] = fixture[a - 4:a - 4 + n]                # the game's own entries, as a save of before has them
    print("a save of before has %r in the room of the names" % bytes(d[ROOM[0][0] - 4:ROOM[0][0] + 60]))
    open(path, "wb").write(d)
    g = C.G.Game(C.NEW_EXE)
    try:
        g.page(Q.PAGE_ITEMS)
        time.sleep(0.5)
        now = g.read(g.gp, len(d) + 4)[4:]
        room = set(range(Q.VNAME_MARK - 4, Q.VNAME_MARK)) | {k for a, n in ROOM for k in range(a - 4, a - 4 + n)}
        diff = [k for k in range(min(len(d), len(now))) if d[k] != now[k] and k not in room]
        check(not any(now[k] for a, n in ROOM for k in range(a - 4, a - 4 + n)) and now[Q.VNAME_MARK - 4:Q.VNAME_MARK] == struct.pack("<I", Q.VNAME_MAGIC), "no names, the marker is set")
        diff = [k for k in diff if k + 4 != Q.INFO_SHOWN]                 # (which explanation is on the page now)
        check(all(k >= 0xFD0C - 4 or k < 0x234 for k in diff), "nothing else of the settings and records changed: %s" % [hex(k + 4) for k in diff[:12]])
        V.page(g, 4)
        check(rows(g) == ["Normal", usual(1), usual(2, True), usual(3), usual(4)] and V.shown(g, 4) == [tuple(x) for x in V.FIVE[4]], "the variants of before: %s" % rows(g))
    finally:
        g.kill()
        C.restore()


def before(out):
    """A save that the build before (MHK2_OLD_EXE: 1.14-pre212, names only behind "Normal") wrote with all its names: they stay, no "Normal" has one."""
    exe = os.path.join(C.GAME, "ghost_old.exe")
    shutil.copyfile(os.path.join(C.GAME, "ghost_old.csv"), os.path.join(C.GAME, "data", "MK2", "text-20.csv"))      # (an old exe reads this file, a new one does not)
    want = b"".join(enc("n%d" % k) for k in range(9 * 32))
    C.restore()
    g = C.G.Game(exe)
    try:
        start(g)
        pos = 0
        for a, n in Q.VNAME_SPANS:
            g.write(g.gp + a, want[pos:pos + n])
            pos += n
        blk = V.block(g)
        C.set_i32(g, 0x10, 2)
        g.start_time_trial(2, 3, mode=1)
        time.sleep(1.0)
    finally:
        g.kill()
    d = open(os.path.join(C.GAME, "settings.dat"), "rb").read()
    check(d[Q.VNAME_MARK - 4:Q.VNAME_MARK] == struct.pack("<I", Q.VNAME_MAGIC) and not any(any(d[a - 4:a - 4 + n]) for a, n in Q.VNAME0_SPANS), "the old build's save: zeros in the new room")
    g = C.G.Game(C.NEW_EXE)
    try:
        g.page(Q.PAGE_ITEMS)
        time.sleep(0.5)
        check(b"".join(g.read(g.gp + a, n) for a, n in Q.VNAME_SPANS) == want, "all %d names are there" % (len(want) // 8))
        check(not any(names(g, k, i)[0] for k in range(9) for i in range(8)) and V.block(g) == blk, "no Normal has a name, the variants as they were")
        V.page(g, 4)
        check(rows(g) == ["Normal"] + names(g)[1:], "on the page: %s" % rows(g))
    finally:
        g.kill()
        C.restore()


def typing(out):
    """The name page's question for a typed character (name_char, called on the game's own thread) on the names' page, with 0..9 letters."""
    import mhk2patch.payload as PAY
    build = PAY.build_payload(BASE_CODE, (1.468, 1.545), (1.5, 2.0), version="1.14-pre202")
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        start(g)
        r, args, stub = g.r, 0x885900, 0x885800
        n = build[2]["name_char"]
        got = g.read(n, 6)
        check(got == build[0][n - BASE_CODE:n - BASE_CODE + 6], "the exe has this code")
        code = b"\x60\x8B\x2D" + struct.pack("<I", args) + b"\xFF\x35" + struct.pack("<I", args + 4) + b"\x68" + struct.pack("<I", 0x597650)
        code += b"\xFF\x15" + struct.pack("<I", args + 8) + b"\x83\xC4\x08\xA3" + struct.pack("<I", args + 12) + b"\x61\xC3"
        g.write(stub, code)

        def ask(ch):
            g.write(args, struct.pack("<3I", g.menu, ch, n))
            r.call(stub)
            return g.u32(args + 12) != 0
        letters = "aZ09äöüÄÖÜß-.!"
        others = " <>%#\""
        C.press(g, "select", COLS + NAME)
        for length in range(10):
            C.set_menu_name(g, "x" * length)
            g.write(g.menu + 0x190, struct.pack("<I", length))
            want = length < Q.VNAME_LEN
            check(all(ask(c) == want for c in letters.encode("cp1252")) and not any(ask(c) for c in others.encode("cp1252")), "%d letters: another one %s, never one of %s" % (length, want, others))
        g.page(Q.PAGE_NAME)
        g.write(g.gp + Q.OWN_FLAG, struct.pack("<i", 0))
        C.set_menu_name(g, "x" * 12)
        check(all(ask(c) for c in letters.encode("cp1252")), "the page of a preset's name takes a 13th letter as before")
    finally:
        g.kill()


BASE_CODE = 0x8C0000


def mouse(out):
    C.restore()
    g = C.G.Game(C.MOUSE_EXE)
    try:
        move, click, scan, centre, warps = C.mouse_tools(g)
        start(g)
        for v, name in ((0, "Erste"), (1, "Maus"), (4, "Fünf")):
            hits = scan(Q.VARS_ITEM_INFO, only=[v * COLS + NAME], dy=12)
            k = next((k for k in hits if k[0] == v * COLS + NAME), None)
            if not check(k, "the name in row %d can be hovered" % (v + 1)):
                continue
            move(*centre(hits, k))
            click()
            time.sleep(0.4)
            check(g.menu_state() == Q.PAGE_NAME, "a click on it: the name page")
            C.set_menu_name(g, name)
            hits = scan(4, only=[0])
            k = next((k for k in hits if k[0] == 0), None)
            move(*centre(hits, k))
            click()
            time.sleep(0.4)
            check(g.menu_state() == Q.PAGE_VARS and rows(g)[v] == name, "a click on Weiter: %s" % rows(g))
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    finally:
        g.kill()


def look(out):
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    shot = lambda n: g.shot(os.path.join(out, n + ".png"))
    try:
        start(g)
        for v in range(5):
            V.cursor(g, v * COLS + NAME)
            time.sleep(0.3)
            shot("usual%d" % v)
        C.press(g, "select", COLS + NAME)
        shot("page_empty")
        C.set_menu_name(g, "WWWWWWWW")
        time.sleep(0.3)
        shot("page_wide")
        C.press(g, "select", 0)
        for v, n in ((0, "WWWWWWWW"), (2, "Ölfaß-ä!"), (3, "SCHNECKE"), (4, "ÄÖÜmwMW8")):
            rename(g, v, n)
        for v in range(5):
            V.cursor(g, v * COLS + NAME)
            time.sleep(0.3)
            shot("wide%d" % v)
        for name, col in (("share", Q.VARS_COL_SHARE), ("look", Q.VARS_COL_LOOK), ("str", Q.VARS_COL_STR)):
            V.cursor(g, col)
            time.sleep(0.3)
            shot("wide_" + name)
        for item in range(Q.ITEMS_N):
            v = [(100, 0x10, (100,) * 4), (100, 0x22, (300,) * 4), (100, 0x01, (50,) * 4), (100, 0x11, (1200,) * 4), (0, 0x21, (0,) * 4)]
            values, blk = M.var_save(V.preset(g, "ip_std"), bytes(Q.VAR_BLOCK), item, [(c, l, s[:len(Q.var_cells(item))]) for c, l, s in v])
            V.put(g, values, blk)
            g.write(g.gp + Q.vname_item(0, item), enc("WWWWWWWW") + enc("Riesig") + enc("") + enc("winzig"))
            g.write(g.gp + Q.vname0_item(0, item), enc("WWWWWWWW" if item % 2 else ""))
            V.page(g, item)
            V.cursor(g, NAME)
            time.sleep(0.3)
            shot("item%d" % item)
        # the grey line under "Erweitert" with settings that do not count (user 2026-12-23): only the tuning class has a line above it
        g.write(g.gp + Q.var_block(0), bytes(Q.VAR_BLOCK))
        V.preset(g, "ip_std")
        rename_only = Q.vname0_item(0, 4)
        g.write(g.gp + rename_only, enc("Hut"))
        C.set_i32(g, Q.ITEM_PRESET_VALUE, 0)
        for cls in (2, 5):
            C.set_i32(g, 0x10, cls)
            g.page(C.PAGE_CHAMP)
            time.sleep(0.6)
            print("Erweitert:", [C.plain(x[2]) for x in C.items(g, raw=True)][-3:])
            shot("erw_std%d" % cls)
    finally:
        g.kill()


def main(out, what):
    os.makedirs(out, exist_ok=True)
    for w in what:
        globals()[w](out)
    print("RESULT", "ok" if V.OK[0] else "FAIL")
    sys.exit(1 if not V.OK[0] else 0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["keys", "slots", "slots0", "save", "old", "typing", "mouse", "look"])
