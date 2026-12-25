"""Saved challenges (patch 1.12) in a sandbox game (no keyboard, focus or mouse).

usage: challenge_saved.py <build dir> <out dir>

<build dir>: a patcher output (MHK2-XXL.exe, data\\MK2\\text-20.csv), German or English. The tool makes a test build
of it (prep_class5.py) in a free game folder, puts the build's text-20.csv there for the run,
and restores the fixtures before and after.

Steps (pictures in <out dir>):
1. The challenge page: seven items (the tab row Täglich, Zufall, Gespeicherte, then "Seed eingeben",
   "Speichern" and "Weiter" side by side, "Zurück"); it opens on Täglich with today's challenge drawn (1.14).
2. Eight random draws and one daily draw, each saved with "Speichern": the list file grows by one
   entry each, the item becomes "Gespeichert".
3. "Gespeicherte": the list page, newest first, four rows (six before the tab row of 1.14),
   "1 von 9", the newest entry drawn, the tab row behind "Zurück".
4. "menu down" to the last row and once more scrolls the list; "menu up" on the first row
   scrolls back. Each selected row draws its challenge (seed, day). Since 1.12 the page acts as
   if all entries were visible: the tab, the entries, Weiter (the driver first; between Löschen and, round the row, Seed eingeben), Zurück,
   round (right / left as down / up on the entries, in the row on the buttons).
5. A saved entry with a best time shows it on the page, and its row is in its medal's colour
   (the others plain; drawing the rows leaves the selected challenge drawn). "Löschen" asks
   first (page 26h, issue #22): "Abbrechen" keeps the entry, "Ja, löschen" removes it and the
   phantom of a random one. Enter on a row only selects "Weiter", so "Löschen" is one step
   to the left with that entry still selected: a middle entry is deleted that way.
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


def name_char_va(build):
    """The address of name_char in the build: the last push ebp before its jump to strchr (listing.txt
    of build_check.sh)."""
    start = None
    for line in open(os.path.join(build, "listing.txt")):
        words = line[10:].split()
        if words == ["push", "ebp"]:
            start = int(line[:8], 16)
        if words in (["jne", "%08X" % P.STRCHR], ["jmp", "%08X" % P.STRCHR]):
            return start
    raise SystemExit("no name_char in %s (build it with build_check.sh)" % os.path.join(build, "listing.txt"))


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


def time_labels(g):
    """The second column: (colour tag, time) of each best-time label (<halign left>)."""
    return [(re.search(r"<color [0-9 ]+>", s).group(0) if "<color" in s else "", re.search(r"\d\d:\d\d:\d\d", s).group(0))
            for _, _, s in C.items(g) if s.startswith("<halign left>")]


def row_texts(g):
    return [t for _, _, t in items(g)[:P.CHL_ROWS]]


def run(g, out, build):
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    press(g, P.MODE_ITEM_CH)
    F.draw(g, P.CH_ITEM_DAILY)
    check("the challenge page", g.menu_state() == P.PAGE_CH, "page %02X" % g.menu_state())
    its = items(g)
    check("Täglich, today's challenge drawn, 'Speichern' offered",
          (C.sel(g), i32(g, P.CH_ACTIVE), g.u32(P.CH_DAY) > 0, its[P.CH_ITEM_SAVE][:3:2]) == (P.CH_ITEM_DAILY, 1, True, (1, w("Speichern"))),
          repr(its[:7]))
    seeds = []
    for k in range(8):
        F.draw(g, P.CH_ITEM_RANDOM, wait=0.4)
        if k == 0:
            F.show(g, "after a random draw")
            its = items(g)
            check("nine items: Level, Täglich, Zufall, Gespeicherte, Zu zweit, Seed eingeben, Speichern, Weiter, Zurück",
                  [(t, s) for t, _, s in its[:9]] == [(1, w(s)) for s in ("Level", "Täglich", "Zufall", "Gespeicherte", "Zu zweit", "Seed eingeben", "Speichern", "Weiter", "Zurück")], repr(its[:9]))
            check("side by side: x of the items 0..7", [C.item_x(g, n) for n in range(8)]
                  == list(P.CH_X_TABS + P.CH_X_BOTTOM), repr([C.item_x(g, n) for n in range(8)]))
            check("a random draw shows its seed", any("Seed " + P.challenge_seed_text(g.u32(P.CH_SEED0)) in s for _, _, s in its))
            g.shot(os.path.join(out, "1_page.png"))
        check("draw %d: not saved yet" % k, i32(g, P.CH_SAVED) == -1)
        seeds.append(g.u32(P.CH_SEED0))
        press(g, P.CH_ITEM_SAVE, wait=0.6)
        check("draw %d saved: entry %d, the item says 'Gespeichert'" % (k, k),
              i32(g, P.CH_SAVED) == k and items(g)[P.CH_ITEM_SAVE][2] == w("Gespeichert") and items(g)[P.CH_ITEM_SAVE][0] == 0,
              "saved %d, %r" % (i32(g, P.CH_SAVED), items(g)[P.CH_ITEM_SAVE]))
        time.sleep(0.05)
    F.draw(g, P.CH_ITEM_DAILY, wait=0.6)
    day = g.u32(P.CH_DAY)
    press(g, P.CH_ITEM_SAVE, wait=0.6)
    g.shot(os.path.join(out, "2_saved.png"))
    ent = entries()
    check("nine entries in the list file, in the order saved", [(d, s) for d, s, *_ in ent]
          == [(0, s) for s in seeds] + [(day, P.challenge_daily_seed(day))], repr([(d, s) for d, s, *_ in ent]))
    char = F.pick(g)[1]
    track, start, share, char, values = P.challenge_draw(seeds[0], 0, P.TUNE_PRESET_DEFAULT, char)
    e = ent[0]
    check("an entry: track, metres, start in percent, km/h, driver", e[3:6] == (track, round(share * P.CH_PATHS[track]),
          P.challenge_percent(start)) and e[7] & 0xFF == char and abs(e[6] - P.top_kmh(values, char)) <= 1,
          "%r, python %r %d %d %d %d" % (e, track, round(share * P.CH_PATHS[track]), P.challenge_percent(start),
                                         P.top_kmh(values, char), char))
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
    press(g, P.CH_ITEM_LIST, wait=1.0)
    F.show(g, "list page")
    g.shot(os.path.join(out, "3_list.png"))
    check("'Gespeicherte' opens the list page", g.menu_state() == P.PAGE_CHL, "page %02X" % g.menu_state())
    rows = row_texts(g)
    check("four rows, the newest first (the daily one with its date)", len(rows) == 4 and re.search(r"\d\d(\.|/)\d\d\b", rows[0]) is not None
          and "250 cc" in rows[1], repr(rows))
    its = items(g)
    check("'1 von 9'", any(s == "1 %s 9" % w("von") for _, _, s in its), repr([s for _, _, s in its]))
    check("the newest entry is drawn (the daily one)", g.u32(P.CH_DAY) == day and g.u32(P.CH_SAVED) == 8)
    check("its lines below the list", any(F.date_text(day) in s for _, _, s in its) and any(w("Gold") in s for _, _, s in its))
    R, T0 = P.CHL_ROWS, P.CHL_ITEM_TAB0
    check("buttons Seed eingeben, Löschen, Weiter side by side, then Zurück, the tab row",
          [s for _, _, s in its[R:R + 9]] == [w(s) for s in ("Seed eingeben", "Löschen", "Weiter", "Zurück", "Level", "Täglich", "Zufall", "Gespeicherte", "Zu zweit")]
          and [C.item_x(g, n) for n in range(R, R + 3)] == list(P.CH_X_BOTTOM), repr(its[R:R + 9]))
    check("the tab Gespeicherte selected", C.sel(g) == T0 + P.CH_TAB_LIST, "sel %d" % C.sel(g))
    nav(g, "down")
    check("down from the tab: the first entry", C.sel(g) == 0 and g.u32(P.CHL_SEL) == 0, "sel %d" % C.sel(g))
    # 4. scrolling
    for k in range(1, R):
        nav(g, "down")
        check("down: row %d selected and drawn" % k, C.sel(g) == k and g.u32(P.CHL_SEL) == k
              and g.u32(P.CH_SEED0) == seeds[7 - k + 1] and g.u32(P.CH_DAY) == 0,
              "sel %d, CHL_SEL %d, seed %d" % (C.sel(g), g.u32(P.CHL_SEL), g.u32(P.CH_SEED0)))
    before = row_texts(g)
    nav(g, "down")
    check("down on the last row scrolls: top 1, the last row selected, entry %d drawn" % R,
          g.u32(P.CHL_TOP) == 1 and C.sel(g) == R - 1 and g.u32(P.CHL_SEL) == R and g.u32(P.CH_SEED0) == seeds[8 - R]
          and row_texts(g)[:R - 1] == before[1:], "top %d sel %d CHL_SEL %d" % (g.u32(P.CHL_TOP), C.sel(g), g.u32(P.CHL_SEL)))
    for _ in range(8 - R):
        nav(g, "down")
    check("down %d times more: top %d, the oldest entry with its best time" % (8 - R, 9 - R),
          g.u32(P.CHL_TOP) == 9 - R and g.u32(P.CHL_SEL) == 8 and g.u32(P.CH_SEED0) == seeds[0]
          and abs(f32(g, P.CH_BEST) - 12.34) < 1e-4, "top %d sel %d best %.2f" % (g.u32(P.CHL_TOP), g.u32(P.CHL_SEL), f32(g, P.CH_BEST)))
    check("the page shows 'Deine Bestzeit: 00:12:34'", any(w("Deine Bestzeit") + ": 00:12:34" in s for _, _, s in items(g)),
          repr([s for _, _, s in items(g) if w("Deine Bestzeit") in s]))
    g.shot(os.path.join(out, "4_scrolled.png"))
    medals = P.challenge_medals(seeds[0])
    want = next((c for c, m in zip(P.CH_MEDAL_COLORS, medals) if 12.34 <= m), None)
    raw = raw_rows(g)
    check("the row with a best time: its time 00:12:34 in its medal's colour (%s) in the second column, "
          "the rows plain" % want, want is not None and time_labels(g) == [("<color %s>" % want, "00:12:34")]
          and not any("<color" in s for s in raw), repr((raw, time_labels(g))))
    nav(g, "up")
    g.shot(os.path.join(out, "4a_colour.png"))
    raw = raw_rows(g)
    check("up: entry 7 drawn (the coloured row was drawn for its medals, then the selected one again)",
          g.u32(P.CHL_SEL) == 7 and g.u32(P.CH_SEED0) == seeds[1] and time_labels(g) == [("<color %s>" % want, "00:12:34")]
          and abs(f32(g, P.CH_BEST)) < 1e-9 and F.settings_of(g)["track"] == P.challenge_draw(seeds[1])[0],
          "sel %d seed %d best %.2f" % (g.u32(P.CHL_SEL), g.u32(P.CH_SEED0), f32(g, P.CH_BEST)))
    nav(g, "down")
    check("down: the oldest entry again", g.u32(P.CHL_SEL) == 8 and g.u32(P.CH_SEED0) == seeds[0])
    nav(g, "down")
    check("down at the end leaves the rows (the driver)", C.sel(g) == P.CHL_ITEM_DRIVER and g.u32(P.CHL_TOP) == 9 - R)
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
          g.menu_state() == P.PAGE_CHL and C.sel(g) == P.CHL_ITEM_DELETE and len(entries()) == 9
          and g.u32(P.CHL_SEL) == 8 and g.u32(P.CH_SEED0) == seeds[0] and os.path.exists(fake),
          "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    press(g, P.CONF_ITEM_YES, wait=1.0)
    check("'Ja, löschen': back on the list page", g.menu_state() == P.PAGE_CHL, "page %02X" % g.menu_state())
    ent = entries()
    check("'Löschen' removes the oldest entry and its phantom", len(ent) == 8 and ent[0][1] == seeds[1]
          and not os.path.exists(fake), "%d entries, first seed %d" % (len(ent), ent[0][1] if ent else -1))
    check("the selection moves to the last entry left, the list shows %d rows from top %d" % (R, 8 - R),
          g.u32(P.CHL_SEL) == 7 and g.u32(P.CHL_TOP) == 8 - R and g.u32(P.CH_SEED0) == seeds[1] and g.u32(P.CH_SAVED) == 0,
          "sel %d top %d seed %d saved %d" % (g.u32(P.CHL_SEL), g.u32(P.CHL_TOP), g.u32(P.CH_SEED0), i32(g, P.CH_SAVED)))
    for _ in range(7):                     # the last row: R - 1 rows up, then 8 - R scrolls
        nav(g, "up")
    check("up to the first row and on: scrolled back to the top", g.u32(P.CHL_TOP) == 0 and g.u32(P.CHL_SEL) == 0
          and C.sel(g) == 0 and g.u32(P.CH_DAY) == day, "top %d sel %d" % (g.u32(P.CHL_TOP), g.u32(P.CHL_SEL)))
    # 5a. the list as if all entries were visible (1.12): the entries, then Weiter,
    # Zurück, the tab, round; the buttons by their places: left / right in their row, down to Zurück
    cur = lambda: (g.u32(P.CHL_TOP), g.u32(P.CHL_SEL), C.sel(g))
    nav(g, "up")
    check("up on the first entry: the tab Gespeicherte", C.sel(g) == T0 + P.CH_TAB_LIST and g.u32(P.CHL_TOP) == 0, repr(cur()))
    nav(g, "up")
    check("up on the tab: 'Zurück'", C.sel(g) == P.CHL_ITEM_BACK and g.u32(P.CHL_TOP) == 0, repr(cur()))
    nav(g, "up")
    check("up: 'Löschen', right above it", C.sel(g) == P.CHL_ITEM_DELETE, repr(cur()))
    nav(g, "up")
    check("up on a button (the daily entry is drawn, so the driver is a label): the last entry (8 entries: top %d, row %d), drawn" % (8 - R, R - 1),
          cur() == (8 - R, 7, R - 1) and g.u32(P.CH_SEED0) == ent[0][1], repr(cur()))   # (the list: newest first)
    nav(g, "down")
    nav(g, "down")
    seen = [C.sel(g)]
    for _ in range(3):
        side(g, "right")
        seen.append(C.sel(g))
    check("down twice: Weiter; right: round the row, Seed eingeben, Löschen, Weiter", seen == [P.CHL_ITEM_NEXT, P.CHL_ITEM_SEED,
                                                                     P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT], repr(seen))
    nav(g, "down")
    side(g, "right")
    check("down: Zurück, alone in its row: right leads to the last button of the row above (9a14c6d)", C.sel(g) == P.CHL_ITEM_NEXT, repr(cur()))
    nav(g, "down")
    nav(g, "down")
    check("down on 'Zurück': the tab Gespeicherte", C.sel(g) == T0 + P.CH_TAB_LIST and g.menu_state() == P.PAGE_CHL,
          repr(cur()))
    nav(g, "down")
    check("down on the tab: the first entry, the list from its top",
          cur() == (0, 0, 0) and g.u32(P.CH_SEED0) == ent[7][1], repr(cur()))
    side(g, "left")
    check("left on the first entry: the tab", C.sel(g) == T0 + P.CH_TAB_LIST, repr(cur()))
    nav(g, "up")
    for _ in range(2):
        nav(g, "up")
    check("up to 'Zurück', twice more: the last entry", cur() == (8 - R, 7, R - 1), repr(cur()))
    for _ in range(3):
        nav(g, "down")
    check("down three times: 'Zurück'", C.sel(g) == P.CHL_ITEM_BACK, repr(cur()))
    nav(g, "down")
    check("once more: the tab", C.sel(g) == T0 + P.CH_TAB_LIST, repr(cur()))
    nav(g, "down")
    check("once more: the first entry, the list from its top", cur() == (0, 0, 0), repr(cur()))
    # 5b. Enter on a row only moves to 'Weiter' (user 2026-12-01), so a middle entry can be
    # deleted with the keyboard (before, every way to 'Löschen' passed the other rows)
    for _ in range(3):
        nav(g, "down")
    mid = ent[8 - 3 - 1][1]                # CHL_SEL 3 of 8, newest first
    check("down three times: entry 3 drawn", cur() == (0, 3, 3) and g.u32(P.CH_SEED0) == mid, repr(cur()))
    press(g, 3, wait=1.0)
    check("Enter on the row: still the list page, 'Weiter' selected, entry 3 still drawn",
          g.menu_state() == P.PAGE_CHL and cur() == (0, 3, P.CHL_ITEM_NEXT) and g.u32(P.CH_SEED0) == mid,
          "page %02X %r" % (g.menu_state(), cur()))
    side(g, "left")
    check("left: 'Löschen', entry 3 still selected", cur() == (0, 3, P.CHL_ITEM_DELETE), repr(cur()))
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    press(g, P.CONF_ITEM_YES, wait=1.0)
    left = entries()
    check("'Ja, löschen' removes entry 3, the others stay", len(left) == 7 and mid not in [s for _, s, *_ in left]
          and [s for _, s, *_ in left] == [s for _, s, *_ in ent if s != mid], repr([s for _, s, *_ in left]))
    # 6. a seed typed on the name page
    press(g, P.CHL_ITEM_SEED, wait=1.0)
    check("'Seed eingeben' opens the name page, flag 2", g.menu_state() == P.PAGE_NAME
          and g.u32(g.gp + P.OWN_FLAG) == P.OWN_FLAG_SEED, "page %02X" % g.menu_state())
    F.show(g, "seed entry")
    g.shot(os.path.join(out, "5_seed.png"))
    name_char = name_char_va(build)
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

    csv = open(os.path.join(build, "data", "MK2", "text-20.csv"), encoding="cp1252").read()
    bad = re.sub(r"<[^>]*>", "", re.search(r"^%d;(.*)$" % P.TXT_CHL_SEED_BAD, csv, re.M).group(1))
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
    press(g, P.CH_ITEM_LIST, wait=1.0)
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
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_saved")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    g = G.Game(exe)
    try:
        run(g, out, build)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_saved", texts)
        os.remove(texts + ".bak_saved")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
