"""Saved challenges (patch 1.12) in a sandbox game (no keyboard, focus or mouse).

usage: challenge_saved.py <build dir> <out dir>

<build dir>: a patcher output (MHK2-XXL.exe, data\\MK2\\text-de.csv, ...). The tool makes a test build
of it (prep_class5.py) in a free game folder, puts the build's text files there for the run,
and restores the fixtures before and after.

Steps (pictures in <out dir>):
1. The challenge page: seven items (the tab row Täglich, Zufall, Gespeicherte, then "Seed eingeben",
   "Speichern" and "Weiter" side by side, "Zurück"); it opens on Täglich with today's challenge drawn (1.14).
2. Eight random draws and one daily draw, each saved with "Speichern": the list file grows by one
   entry each, the item becomes "Gespeichert".
3. "Gespeicherte": the list page, the oldest first, numbered from 1, in groups of eight (1-8, 9-16, ...); it opens on the newest entry,
   drawn, its name green. The other columns: track, preset (a daily one: its date in front), time; the pager.
4. "menu down" and "menu up" go through the entries of a group and leave the list at its ends (only left / right change the group); each one selected is drawn (seed, day). The page from top to
   bottom: the tab, the preset and the driver (none for a daily one), the entries, Weiter (left of it Löschen, Seed eingeben), Zurück, round. Left / right on
   an entry: the group before or behind, the same row of it, in a shorter one its last (two groups turn over, more stop).
5. A saved entry with a best time has it in its row, in its medal's colour (drawing the rows leaves the selected challenge drawn). "Löschen"
   asks first (page 26h, issue #22): "Abbrechen" keeps the entry, "Ja, löschen" removes it and the phantom of a random one; the numbers
   close up. Enter on a row only selects "Weiter", so "Löschen" is one step to the left with that entry still selected: a middle entry
   is deleted that way.
6. "Seed eingeben": the name page takes a seed, only digits and spaces (name_char, called through the test
   build's call slot); "Weiter" draws that random challenge. The long form (version + 10 digits)
   of version 1 draws the same; after a number above 2^32 - 1 or an unknown version the prompt
   says so (text 726) and the typed text stays.
   Every saved entry carries the draw version in bits 8..15 of its "char" field.
7. "Zurück" leads to page 4 with "Herausforderung" selected, the challenge off (as from the other
   tabs, 1.14).
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import gametexts
import optest as O
import ghostlib as G
import ghosttest as T

w = F.w
P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
NAV_INJ = C.NAV_INJ


def items(g):
    """(type, y, text) of every item, without the colour tags."""
    return [(t, y, re.sub(r"<[^>]*>", "", s).strip()) for t, y, s in C.items(g)]


def entries():
    p = os.path.join(T.GAME, P.STR_CHL_FILE)
    if not os.path.exists(p):
        return []
    d = open(p, "rb").read()
    return [struct.unpack_from("<IIfiiiii", d, k) for k in range(0, len(d) - len(d) % 32, 32)]


def nav(g, key):
    g.write(NAV_INJ + 4 * ("up", "down").index(key), struct.pack("<f", 1.0))
    time.sleep(0.8)


def side(g, key):
    """'menu left' / 'menu right' (the test build's one-shot floats, optest.MENU_INJ)."""
    g.write(O.MENU_INJ + 4 * O.KEYS[key], struct.pack("<f", 1.0))
    time.sleep(0.8)


def raw_rows(g):
    """The rows' texts with every tag (the colour of a row)."""
    begin = struct.unpack("<I", g.read(g.menu + 0x134, 4))[0]
    return [C.O.read_str(g.h, begin + k * 0x54 + 8) for k in range(P.CHL_ROWS)]


def cells(g, x):
    """{row: (colour tag, text)} of one column of the rows (its left edge x)."""
    got = {}
    for n, (typ, y, s) in enumerate(C.items(g)):
        if s.startswith("<halign left>") and abs(C.item_x(g, n) - x) < 0.5 and typ == 0:
            got[round((y - P.CH_Y_ROW0) / P.CH_Y_ROW_STEP)] = ("".join(re.findall(r"<color [0-9 ]+>", s)[:1]), re.sub(r"<[^>]*>", "", s).strip())
    return got


def names(g):
    """The names of the rows shown, without the letters that nobody sees behind them; with whether it
    is the one chosen: green, with the cursor on it white, which the menu draws in its orange (ch_rows_look)."""
    got = []
    for s in raw_rows(g):
        t = re.sub(r"<[^>]*>", "", s.split("<color 0 0 0 0>")[0]).strip()
        got += [(t, any("<color %s" % c in s for c in ("120 230 120 ", "255 255 255 ")))] if t else []
    return got


def run(g, out, build):
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    press(g, P.MODE_ITEM_CH)
    F.draw(g, P.CH_ITEM_DAILY)
    check("the page of the week", g.menu_state() == P.PAGE_WK, "page %02X" % g.menu_state())
    its = items(g)
    check("Täglich, today's challenge drawn, 'Speichern' offered",
          (C.sel(g), i32(g, P.CH_ACTIVE), g.u32(P.CH_DAY) > 0, its[P.CHL_ITEM_DELETE][:3:2]) == (F.on_page(g, P.CH_ITEM_DAILY), 1, True, (1, w("Speichern"))),
          repr(its[7:17]))
    seeds = []
    for k in range(8):
        F.draw(g, P.CH_ITEM_RANDOM, wait=0.4)
        if k == 0:
            F.show(g, "after a random draw")
            its = items(g)
            check("eight items: Level, Täglich, Zufall, Gespeicherte, Seed eingeben, Speichern, Weiter, Zurück",
                  [(t, s) for t, _, s in its[:8]] == [(1, w(s)) for s in ("Level", "Täglich", "Zufall", "Gespeicherte", "Seed eingeben", "Speichern", "Weiter", "Zurück")], repr(its[:8]))
            check("side by side: x of the items 0..6", sorted(xs := [C.item_x(g, n) for n in range(4)]) == xs and [C.item_x(g, n) for n in range(4, 7)]
                  == list(P.CH_X_BOTTOM), repr([C.item_x(g, n) for n in range(7)]))
            check("a random draw shows its seed", any("Seed " + P.challenge_seed_text(g.u32(P.CH_SEED0)) in s for _, _, s in its))
            g.shot(os.path.join(out, "1_page.png"))
        check("draw %d: not saved yet" % k, i32(g, P.CH_SAVED) == -1)
        seeds.append(g.u32(P.CH_SEED0))
        press(g, P.CH_ITEM_SAVE, wait=0.6)
        check("draw %d saved: entry %d, the item says 'Gespeichert'" % (k, k),
              i32(g, P.CH_SAVED) == k and items(g)[P.CH_ITEM_SAVE][2] == w("Gespeichert") and C.sel(g) == P.CH_ITEM_SAVE,
              "saved %d, %r" % (i32(g, P.CH_SAVED), items(g)[P.CH_ITEM_SAVE]))
        time.sleep(0.05)
    F.draw(g, P.CH_ITEM_DAILY, wait=0.6)
    day = g.u32(P.CH_DAY)
    press(g, F.on_page(g, P.CH_ITEM_SAVE), wait=0.6)
    g.shot(os.path.join(out, "2_saved.png"))
    ent = entries()
    check("nine entries in the list file, in the order saved", [(d, s) for d, s, *_ in ent]
          == [(0, s) for s in seeds] + [(day, P.challenge_daily_seed(day))], repr([(d, s) for d, s, *_ in ent]))
    char = F.pick(g)[1]
    track, start, share, char, values = P.challenge_draw(seeds[0], 0, P.TUNE_PRESET_DEFAULT, char)
    e = ent[0]
    check("an entry: track, driver", e[3:7] == (track, 0, 0, 0) and e[7] & 0xFF == char, "%r, python %r %d" % (e, track, char))
    check("every entry carries draw version %d" % P.CH_DRAW_VERSION,
          all(x[7] >> P.CHL_VER_SHIFT & 0xFF == P.CH_DRAW_VERSION for x in ent), repr([x[7] for x in ent]))
    # a best time for the oldest random entry, as a race would have written it
    p = os.path.join(T.GAME, P.STR_CHL_FILE)
    d = bytearray(open(p, "rb").read())
    struct.pack_into("<f", d, 8, 12.34)
    open(p, "wb").write(d)
    fake = os.path.join(T.PH, "chal-%d-%d.mhk2" % (seeds[0], P.TUNE_PRESET_DEFAULT))
    shutil.copyfile(os.path.join(T.PH, os.listdir(T.PH)[0]), fake)

    # 3. the list page
    press(g, F.on_page(g, P.CH_ITEM_LIST), wait=1.0)
    F.show(g, "list page")
    g.shot(os.path.join(out, "3_list.png"))
    check("'Gespeicherte' opens the list page", g.menu_state() == P.PAGE_CHL, "page %02X" % g.menu_state())
    R, T0 = P.CHL_ROWS, P.CHL_ITEM_TAB0
    name = re.sub(r"%s", "", re.sub(r"<[^>]*>", "", F.TEXT[P.TXT_CHL_ROW].split("<color 0 0 0 0>")[0])).strip()      # "Nr. %d"
    check("the rows are called Nr. 1", name == ("No. %d" if F.EN else "Nr. %d"), name) if hasattr(F, "EN") else None
    pager = lambda: next((s.replace("[", "").replace("]", "").strip() for _, y, s in items(g) if round(y) == P.CH_Y_HEAD and w("von") in s), None)
    cur = lambda: (g.u32(P.CHL_TOP), g.u32(P.CHL_SEL), C.sel(g))
    check("it opens on the newest one: number 9, alone in its group, green", names(g) == [(name % 9, True)] and pager() == "9-9 %s 9" % w("von") and cur() == (8, 8, T0 + P.CH_TAB_LIST), repr((names(g), pager(), cur())))
    check("a daily one: its date behind the preset, in brackets", re.search(r"^\S.* \(\d\d[./]\d\d[./]\d\d\)$", cells(g, P.CHL_X_PRESET)[0][1]) is not None, repr(cells(g, P.CHL_X_PRESET)))
    its = items(g)
    check("the newest entry is drawn (the daily one)", g.u32(P.CH_DAY) == day and g.u32(P.CH_SAVED) == 8)
    check("its lines", any(F.date_text(day) in s for _, _, s in its) and any(w("Gold") in s for _, _, s in its))
    check("buttons Seed eingeben, Löschen, Weiter side by side, then Zurück, the tab row",
          [s for _, _, s in its[R:R + 8]] == [w(s) for s in ("Seed eingeben", "Löschen", "Weiter", "Zurück", "Level", "Täglich", "Zufall", "Gespeicherte")]
          and [C.item_x(g, n) for n in range(R, R + 3)] == list(P.CH_X_BOTTOM), repr(its[R:R + 8]))
    # 4. through the list
    nav(g, "down")
    check("down from the tab: the entry (a daily one has no driver to choose)", cur() == (8, 8, 0), repr(cur()))
    nav(g, "up")
    check("up from it, the first row of its group: out of the list, the tab", cur() == (8, 8, T0 + P.CH_TAB_LIST), repr(cur()))
    nav(g, "down")
    check("down: back on it", cur() == (8, 8, 0), repr(cur()))
    side(g, "right")
    check("right in the last group: round to the first, the same row", cur() == (0, 0, 0) and g.u32(P.CH_SEED0) == seeds[0], repr(cur()))
    check("eight rows, numbered, only the one chosen green", names(g) == [(name % (k + 1), k == 0) for k in range(R)] and pager() == "1-8 %s 9" % w("von"), repr((names(g), pager())))
    check("the tracks in the second column", {k: t for k, (_, t) in cells(g, P.CHL_X_TRACK).items()} == {k: F.TRACKS[ent[k][3]] for k in range(R)}, repr(cells(g, P.CHL_X_TRACK)))
    check("the presets in the third", {t for _, t in cells(g, P.CHL_X_PRESET).values()} == {F.TEXT[P.preset_text_id(P.TUNE_PRESET_DEFAULT)]}, repr(cells(g, P.CHL_X_PRESET)))
    medals = P.challenge_medals(seeds[0])
    want, stars = next(((c, P.medal_stars(k)) for k, (c, m) in enumerate(zip(P.CH_MEDAL_COLORS, medals)) if 12.34 <= m), (None, ""))
    timed = {0: ("<color %s>" % want, "00:12:34")}
    at0 = {k: v for k, v in cells(g, P.CHL_X_TIME).items() if v[1]}
    check("the best time in its row, in its medal's colour with its stars (%s)" % want, want is not None and at0 == timed and cells(g, P.CHL_X_STARS) == {0: ("<color %s>" % want, stars.strip())} and abs(f32(g, P.CH_BEST) - 12.34) < 1e-4, repr(at0))
    g.shot(os.path.join(out, "4_first.png"))
    for k in range(1, R):
        nav(g, "down")
        check("down: number %d selected, green and drawn" % (k + 1), cur() == (0, k, k) and g.u32(P.CH_SEED0) == seeds[k] and g.u32(P.CH_DAY) == 0 and [n for n, on in names(g) if on] == [name % (k + 1)]
              and {r: v for r, v in cells(g, P.CHL_X_TIME).items() if v[1]} == timed and F.settings_of(g)["track"] == P.challenge_draw(seeds[k])[0], repr(cur()))
    nav(g, "down")
    check("down on the last row of a group: out of the list, Weiter; number 8 stays", cur() == (0, 7, P.CHL_ITEM_NEXT) and g.u32(P.CH_SEED0) == seeds[7], repr(cur()))
    nav(g, "up")
    check("up: back on number 8", cur() == (0, 7, 7), repr(cur()))
    side(g, "right")
    check("right: the next group", cur() == (8, 8, 0) and g.u32(P.CH_DAY) == day, repr(cur()))
    nav(g, "down")
    check("down on the last entry: Weiter; its name is green now, orange as the selected one before", C.sel(g) == P.CHL_ITEM_NEXT and "120 230 120" in raw_rows(g)[0], repr((cur(), raw_rows(g)[0])))
    nav(g, "up")
    check("up from it: the entry chosen", cur() == (8, 8, 0), repr(cur()))
    nav(g, "up")
    check("up on the first row of a group with a daily one: the tab", cur() == (8, 8, T0 + P.CH_TAB_LIST), repr(cur()))
    nav(g, "down")
    side(g, "left")
    for _ in range(7):
        nav(g, "down")
    got = []
    for key in ("right", "left", "up", "left", "left"):
        side(g, key) if key != "up" else nav(g, key)
        got.append(cur())
    check("right: the short group's last row; left: that row of the group before", got[:2] == [(8, 8, 0), (0, 0, 0)], repr(got))
    check("up on the first entry: the driver; left there: another driver, the same entry", got[2:] == [(0, 0, P.CHL_ITEM_DRIVER)] * 3 and g.u32(P.CH_SEED0) == seeds[0], repr(got))
    # Weiter: round the row of buttons, Zurück, the tab, the driver, the entry
    g.write(g.menu + 0x148, struct.pack("<i", P.CHL_ITEM_NEXT))
    time.sleep(0.3)
    seen = [C.sel(g)]
    for _ in range(3):
        side(g, "right")
        seen.append(C.sel(g))
    check("Weiter; right: round the row, Seed eingeben, Löschen, Weiter", seen == [P.CHL_ITEM_NEXT, P.CHL_ITEM_SEED, P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT], repr(seen))
    way = []
    for _ in range(5):
        nav(g, "down")
        way.append(C.sel(g))
    check("down from Weiter: Zurück, the tab, the preset, the driver, the entry chosen", way == [P.CHL_ITEM_BACK, T0 + P.CH_TAB_LIST, P.CHL_ITEM_PRESET, P.CHL_ITEM_DRIVER, 0] and g.u32(P.CHL_SEL) == 0, repr(way))
    # 5. delete the oldest (selected) entry: the question first (issue #22)
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    its = items(g)
    check("'Löschen' asks: page 26h, 'Ja, löschen' and 'Abbrechen' (selected), the challenge's lines, the title",
          g.menu_state() == P.PAGE_CONF and [s for _, _, s in its[:2]] == [F.TEXT[P.TXT_CONF_DELETE], w("Abbrechen")]
          and C.sel(g) == P.CONF_ITEM_NO and any(w("Gold") in s for _, _, s in its)
          and any("00:12:34" in s for _, _, s in its) and its[-1][2] == w("Herausforderung löschen?"),
          "page %02X sel %d %r" % (g.menu_state(), C.sel(g), [s for _, _, s in its]))
    g.shot(os.path.join(out, "4b_confirm.png"))
    press(g, P.CONF_ITEM_NO, wait=1.0)
    check("'Abbrechen': the list page at 'Löschen', nothing deleted, the same entry drawn",
          g.menu_state() == P.PAGE_CHL and cur() == (0, 0, P.CHL_ITEM_DELETE) and len(entries()) == 9 and g.u32(P.CH_SEED0) == seeds[0] and os.path.exists(fake), "page %02X %r" % (g.menu_state(), cur()))
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    press(g, P.CONF_ITEM_YES, wait=1.0)
    ent = entries()
    check("'Ja, löschen' removes the oldest entry and its phantom", g.menu_state() == P.PAGE_CHL and len(ent) == 8 and ent[0][1] == seeds[1]
          and not os.path.exists(fake), "%d entries, first seed %d" % (len(ent), ent[0][1] if ent else -1))
    check("the numbers close up: the next one is number 1 now and chosen; no pager's arrows with one group", cur() == (0, 0, 0) and g.u32(P.CH_SEED0) == seeds[1] and g.u32(P.CH_SAVED) == 0
          and names(g) == [(name % (k + 1), k == 0) for k in range(8)] and pager() == "1-8 %s 8" % w("von") and C.items(g)[P.LV_ITEM_PAGER][0] == 0, repr((cur(), names(g), pager())))
    side(g, "right")
    check("right with one group: nothing", cur() == (0, 0, 0), repr(cur()))
    # 5b. Enter on a row only moves to 'Weiter' (user 2026-12-01), so a middle entry can be deleted with the keyboard
    for _ in range(3):
        nav(g, "down")
    mid = ent[3][1]
    check("down three times: number 4 drawn", cur() == (0, 3, 3) and g.u32(P.CH_SEED0) == mid, repr(cur()))
    press(g, 3, wait=1.0)
    check("Enter on the row: still the list page, 'Weiter' selected, number 4 still drawn",
          g.menu_state() == P.PAGE_CHL and cur() == (0, 3, P.CHL_ITEM_NEXT) and g.u32(P.CH_SEED0) == mid, "page %02X %r" % (g.menu_state(), cur()))
    side(g, "left")
    check("left: 'Löschen', number 4 still chosen", cur() == (0, 3, P.CHL_ITEM_DELETE), repr(cur()))
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    press(g, P.CONF_ITEM_YES, wait=1.0)
    left = entries()
    check("'Ja, löschen' removes number 4, the others stay, seven rows and an empty place", len(left) == 7 and [s for _, s, *_ in left] == [s for _, s, *_ in ent if s != mid] and len(names(g)) == 7 and cur() == (0, 3, 3),
          repr(([s for _, s, *_ in left], names(g), cur())))
    g.write(g.menu + 0x148, struct.pack("<i", 6))                                     # the last entry (the daily one), deleted: the one before it
    time.sleep(0.3)
    for _ in range(4):
        nav(g, "down")
    g.shot(os.path.join(out, "4c_seven.png"))
    # 6. a seed typed on the name page
    press(g, P.CHL_ITEM_SEED, wait=1.0)
    check("'Seed eingeben' opens the name page, flag 2", g.menu_state() == P.PAGE_NAME
          and g.u32(g.gp + P.OWN_FLAG) == P.OWN_FLAG_SEED, "page %02X" % g.menu_state())
    F.show(g, "seed entry")
    g.shot(os.path.join(out, "5_seed.png"))
    name_char = F.labels(build)["name_char"]
    allowed = 0x00597650                                  # the game's own allowed characters
    took = {c: g.r.call(name_char, args=(allowed, ord(c))) != 0 for c in "0159 a/:Z-"}
    check("the seed field takes only digits and the space", took == {c: c.isdigit() or c == " " for c in took}, repr(took))
    g.write(g.gp + P.OWN_FLAG, struct.pack("<I", 0))
    took = {c: g.r.call(name_char, args=(allowed, ord(c))) != 0 for c in "0a-/"}
    check("... a name takes the game's characters", took == {"0": True, "a": True, "-": True, "/": False}, repr(took))
    g.write(g.gp + P.OWN_FLAG, struct.pack("<I", P.OWN_FLAG_SEED))

    def type_seed(raw):
        m = g.menu
        s = bytearray(0x1C)
        s[0:4] = g.read(m + 0x17C, 4)
        s[4:4 + len(raw)] = raw
        struct.pack_into("<II", s, 0x14, len(raw), 15)
        g.write(m + 0x17C, bytes(s))
        g.write(m + 0x174, struct.pack("<i", len(raw)))
        press(g, 0, wait=1.0)

    bad = re.sub(r"<[^>]*>", "", gametexts.read(build)[P.TXT_CHL_SEED_BAD])
    for k, raw in enumerate((b"99999", b"099999", b"900000", b"34172", b"3417200", b"34 172", b"4294967295", b"999999999999999")):
        type_seed(raw)
        check("'%s' is no seed: still the name page, the text kept, the prompt says so" % raw.decode(),
              g.menu_state() == P.PAGE_NAME and g.u32(g.menu + 0x190) == len(raw)
              and items(g)[2][2] == bad and P.challenge_parse_seed(raw.decode()) is None,
              "page %02X length %d prompt %r" % (g.menu_state(), g.u32(g.menu + 0x190), items(g)[2][2]))
        if k == 0:
            g.shot(os.path.join(out, "5_seed_bad.png"))
    type_seed(b"341 720")                                 # as the pages show it
    track, start, share, char, values = P.challenge_draw(341720)
    check("'Weiter': the challenge page with the random challenge of seed 341 720, version 1",
          g.menu_state() == P.PAGE_CH and g.u32(P.CH_SEED0) == 341720 and g.u32(P.CH_DAY) == 0
          and g.u32(P.CH_VER) == 1
          and F.settings_of(g)["track"] == track and abs(f32(g, P.CH_START) - start) < 1e-6,
          "page %02X seed %d version %d" % (g.menu_state(), g.u32(P.CH_SEED0), g.u32(P.CH_VER)))
    check("... not saved, 'Speichern' offered", i32(g, P.CH_SAVED) == -1 and items(g)[P.CH_ITEM_SAVE][2] == w("Speichern"))
    check("... on the tab Zufall (orange), 'Weiter' selected", C.sel(g) == P.CH_ITEM_NEXT
          and "<color %s>" % P.CH_TAB_GREY not in C.items(g)[P.CH_ITEM_RANDOM][2]
          and "<color %s>" % P.CH_TAB_GREY in C.items(g)[P.CH_ITEM_DAILY][2], repr(C.items(g)[:3]))
    # 7. back from the list page
    press(g, F.on_page(g, P.CH_ITEM_LIST), wait=1.0)
    press(g, P.CHL_ITEM_BACK, wait=1.0)
    check("'Zurück': page 4, 'Herausforderung' selected, the challenge off",
          (g.menu_state(), C.sel(g), i32(g, P.CH_ACTIVE)) == (P.PAGE_MODE, P.MODE_ITEM_CH, 0),
          "page %02X sel %d" % (g.menu_state(), C.sel(g)))


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    exe = os.path.join(T.GAME, "ch_saved.exe")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    T.restore()
    g = G.Game(exe)
    try:
        run(g, out, build)
    finally:
        g.kill()
        time.sleep(1.0)
        gametexts.restore(kept_texts)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
