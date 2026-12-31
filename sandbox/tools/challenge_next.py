"""From a challenge's result page straight to the next one (1.14, issue #45) in a sandbox game: the levels, the stretches of the
month, the saved challenges. No keyboard, focus or mouse.
usage: challenge_next.py <build dir> <out dir> [level] [last] [month] [saved] [others] [mouse] [fast] [pause] [pause_saved] [saving]
       [lines] [finish] [finish_held] [finish_many] [finish_month] [finish_month2] [finish_saved]    

level   level 1 without a medal: the button grey; "Rennen wiederholen", bronze: the button, "Rennen wiederholen" stays selected; level 2 as
        if it was chosen on the page; its time, medal and phantom are its own; on to 3 (with a phantom) and 4; the keys; the ways back.
last    level 47 -> 48, the button grey behind 48; "Alles freigeschaltet" without a medal.
month   level 1 of the month -> 2; 23 -> 24, grey behind it; the month ends during the race: 5 follows 4 in the list of
        the month before; in that list, two months on, none follows.
saved   the list from the top: random, a daily one of an earlier day, random ... down to the last one, grey behind it.
lines   what the result pages say, with pictures of both: each medal, none, a new best time or not, no medal times, a time a hair above the medal's.
others  Täglich: "Nächster Tag" grey, Zufall: three buttons.
mouse   a click on the button and one on the way out.
fast    a click on "Speichern" in the frame in which the mouse comes there.
pause   the same button on the pause page: grey, open, level 48, the month; the try left does not count. pause_saved: the list, Täglich, Zufall.
finish       the button behind the finish line, beside "Rennen wiederholen": a level that stays locked, one that opens the next; left / right, Enter, a click; the next
             race against the one that the result page starts; no press: the result page. finish_held: a direction held since before the line, and one pressed in the
             first half second. finish_many: eight levels, each one repeated and then the next. finish_month (this one), finish_month2 (the one before), finish_saved: the lists, their last ones, Täglich, Zufall.
"""
import os
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_flow as F
import challenge_levels as L
import challenge_presets as S
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import gametexts
import ghostlib as G
import ghosttest as T
import pause_look as PL
import race_state_test as R
from mhk2patch.texts import TEXTS
from challenge_back import by_pause
from challenge_two import pause_press

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
CHL = os.path.join(T.GAME, P.STR_CHL_FILE)
BUTTONS = (0, 1, P.RESULT_ITEM_NEXT, P.RESULT_ITEM_OUT)


def snap(g):
    """What a race of a challenge has: the settings, the seed, the stretch, the medals, the best time and its driver."""
    out = F.settings_of(g)
    out.update({n: i32(g, getattr(P, n)) for n in ("CH_ACTIVE", "CH_SEED0", "CH_DAY", "CH_VER", "CH_PRESET", "CH_SET", "CH_START", "CH_LEN", "CH_BEST", "CH_BESTCHAR", "CH_SAVED", "CH_LEVEL")})
    out["medals"] = struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
    out["ghost"] = S.ghost(g)
    return out


def on_list(g, out, name):
    """From the overlay to the result list; its buttons. Both pages have the same lines."""
    won = F.result_lines(g, name + ", the first page")
    g.select(0)
    time.sleep(0.8)
    check("%s: the same medal on the second one" % name, F.result_lines(g, name) == won)
    g.shot(os.path.join(out, name + ".png"))
    menu = g.overlay()
    begin, end = struct.unpack("<II", g.read(menu + 0x134, 8))
    its = [(i32(g, at), f32(g, at + 0x28), text) for at, (_, text) in zip(range(begin, end, 0x54), PL.items(g, menu))]
    return [(y, text) for typ, y, text in its if typ == 1], i32(g, menu + 0x148)


LOCKED = "locked"


def next_text(g, n=P.TXT_CH_NEXT):
    """What the button says: on Täglich "Nächster Tag"."""
    return F.TEXT[n + (P.TXT_CH_NEXT_DAY if L.km(g, "km_chpage") == P.PAGE_WK else 0)]


def grey_label(g, menu, item):
    """The button for the next level is there, grey, a label."""
    typ, text = PL.items(g, menu)[item]
    return typ == 0 and text == next_text(g, P.TXT_CH_NEXT_LOCKED)


def expect(g, out, name, kind):
    """kind: None never a next one, LOCKED the button grey (a locked level, the last one of a list), else 0 a level, 1 a stretch, 2 a saved one (the same text for all)"""
    got, sel = on_list(g, out, name)
    if kind == LOCKED:
        its = PL.items(g, g.overlay())
        use = [k for k in BUTTONS if its[k][0] == 1]                        # ("Gespeichert" is grey too)
        way = [key(g, k) for k in ("down", "down", "down", "up")]
        check("%s: the next level grey, the keys pass over it, the first one selected" % name, grey_label(g, g.overlay(), P.RESULT_ITEM_NEXT) and sel == 0 and way == [use[k % len(use)] for k in (1, 2, 3, 2)]
              and use[-1] == P.RESULT_ITEM_OUT and got[-1] == (P.RESULT_Y_NEXT[-1], F.TEXT[P.TXT_CH_RETURN]), repr((got, sel, way)))
        return
    texts = [F.TEXT[P.TXT_CH_RETURN]] if kind is None else [next_text(g), F.TEXT[P.TXT_CH_RETURN]]
    ys = (440, 490, 550) if kind is None else P.RESULT_Y_NEXT
    if PL.items(g, g.overlay())[1][1] == F.TEXT[P.TXT_CH_SAVED]:                       # saved already: a grey label
        ys = ys[:1] + ys[2:]
    check("%s: %s, the first one selected" % (name, "no button for a next one" if kind is None else "the button %r" % texts[0]),
          [t for _, t in got][len(ys) - len(texts):] == texts and tuple(y for y, _ in got) == ys and sel == 0, repr((got, sel)))


def jump(g, name, pics=None, pause=None):
    """The button of the result list, or of the pause page (pause: its menu and page); the next race. pics: pictures of the way there
    go into that folder."""
    n0, t0 = g.init_count(), time.time()
    if pause:
        pause_press(g, pause[0], P.PAUSE_ITEM_WAY[pause[1]])
    else:
        g.write(g.overlay() + 0x148, struct.pack("<i", P.RESULT_ITEM_NEXT))
        g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))        # (the patch's own look at "menu select")
    k = 0
    while g.init_count() < n0 + 2 and time.time() - t0 < 60:
        time.sleep(0.02)
        if pics:
            g.shot(os.path.join(pics, "%s_%02d_%03.0f.png" % (name.replace(" ", "").replace("->", "_"), k, 100 * (time.time() - t0))))
            k += 1
    load = time.time() - t0
    ok = g.init_count() == n0 + 2 and T.wait_racing(g)
    check("%s: the next race runs" % name, ok, "%.1f s to its loading" % load)


def again(g):
    g.select(0)
    T.wait_racing(g)


def way_back(g):
    """The way out: with a next one it is the patch's button, else the game's."""
    n0, item = g.init_count(), F.way_out(g)
    F.result_press(g, item)
    g.wait_menu(n0)
    time.sleep(1.5)


def key(g, name):
    g.write(C.NAV_INJ + 4 * ("up", "down").index(name), struct.pack("<f", 1.0))
    time.sleep(0.4)
    return i32(g, g.overlay() + 0x148)


def files():
    return {f: os.path.getmtime(os.path.join(T.PH, f)) for f in os.listdir(T.PH) if f.startswith(("level-", "month-", "chal-", "daily-"))}


def level(g, out):
    med = [P.challenge_medals(s, 0, p) for s, p in L.KEYS[:4]]
    F.put_pick(g, 14, 4)
    L.open_level(g)
    L.start(g)
    L.drive(g, "level 1, no medal", med[0][2] + 0.5)
    expect(g, out, "level1_none", LOCKED)
    again(g)
    L.drive(g, "level 1, bronze", (med[0][1] + med[0][2]) / 2 - 1.9)      # (the way itself takes 1.9 s, silver to bronze are 3.1 s)
    expect(g, out, "level1_bronze", 0)
    way = [key(g, k) for k in ("down", "down", "down", "up", "up", "up")]
    check("the keys: down through the four buttons, up again", way == [1, 2, 4, 2, 1, 0], repr(way))
    before, ph = L.read_file(L.FILE), files()
    jump(g, "level 1 -> 2", out)
    first = snap(g)
    check("level 2: its seed, preset, number, medal times, the same driver", (first["CH_SEED0"], first["CH_PRESET"], first["CH_LEVEL"], first["char"]) == L.KEYS[1] + (2, 4)
          and all(abs(a - b) < 1e-4 for a, b in zip(first["medals"], med[1])) and first["CH_BEST"] == 0 and not first["ghost"][0], repr(first))
    g.shot(os.path.join(out, "level2_race.png"))
    L.drive(g, "level 2, gold", 0.0)
    rows, now = L.read_file(L.FILE), files()
    name = lambda k: "level-%d-%d.mhk2" % L.KEYS[k]
    check("its time and phantom are level 2's; level 1 is as it was", rows[:1] == before and len(rows) == 2 and rows[1][1:3] == L.KEYS[1] and 0 < rows[1][4] < med[1][0]
          and now.get(name(0)) == ph[name(0)] and name(1) in now and set(now) - set(ph) == {name(1)}, repr((rows, now)))
    expect(g, out, "level2_gold", 0)
    # level 3 has a slow time already, driven by character 5
    shutil.copyfile(os.path.join(T.PH, name(1)), os.path.join(T.PH, name(2)))
    L.put_file(L.FILE, [struct.pack("<IIfiiiii", d, s, b, slot, 0, 0, 0, c | P.challenge_seed_version(s) << P.CHL_VER_SHIFT | p + 1 << P.CHL_PRESET_SHIFT) for d, s, p, slot, b, c in
                        rows + [(0,) + L.KEYS[2] + (0, med[2][2] + 2.0, 5)]])
    jump(g, "level 2 -> 3")
    s3 = snap(g)
    check("level 3: its best time, its phantom with its driver", s3["CH_LEVEL"] == 3 and abs(f32(g, P.CH_BEST) - med[2][2] - 2) < 0.01 and s3["ghost"][:2] == (True, 5), repr(s3))
    L.drive(g, "level 3, silver", med[2][0])                            # (the way itself: 1.3 s, gold to silver are 2.8 s)
    expect(g, out, "level3_silver", 0)
    jump(g, "level 3 -> 4")
    by_pause(g, out, "level4", True)
    check("out of level 4 by the pause page: the tab Level on 4, it stays there", L.state(g)[1:] == (4,) + L.KEYS[3] + (4,) and L.medals_of(g, 5) == [1, 3, 2, 0, 4], repr((L.state(g), L.medals_of(g, 5))))
    time.sleep(1.0)
    check("... no race starts", g.menu_state() == P.PAGE_LV)
    # the way back from the result page after a jump, and level 2 from the page: the same race as by the button
    L.goto(g, 3)
    L.start(g)
    L.drive(g, "level 3 again", 0.0)
    expect(g, out, "level3_gold", 0)
    jump(g, "level 3 -> 4 again")
    L.drive(g, "level 4, no medal", med[3][2] + 0.5)
    expect(g, out, "level4_none", LOCKED)
    way_back(g)
    check("back: level 4, the one driven last, its row selected", L.state(g) == (3, 4) + L.KEYS[3] + (4,), repr(L.state(g)))
    g.shot(os.path.join(out, "level4_back.png"))
    L.goto(g, 4)
    L.start(g)
    page = snap(g)
    L.drive(g, "level 4 again", med[3][2] + 2.5)                              # (surely slower than the time of `page`)
    g.select(0)
    time.sleep(0.8)
    way_back(g)
    L.goto(g, 3)
    L.start(g)
    L.drive(g, "level 3 once more", 0.0)
    g.select(0)
    time.sleep(0.8)
    jump(g, "level 3 -> 4 once more")
    now = snap(g)
    check("level 4 by the button is the race that the page starts", now == page, repr({k: (page[k], now[k]) for k in page if page[k] != now[k]}))
    L.drive(g, "level 4, a first medal", med[3][0] - 0.5)                   # (the way itself takes 1.6 s)
    expect(g, out, "level4_medal", 0)
    way_back(g)
    check("Herausforderungen after a first medal: level 4, its row selected, no race", L.state(g) == (3, 4) + L.KEYS[3] + (4,), repr(L.state(g)))
    time.sleep(1.5)
    check("... no race starts", g.menu_state() == P.PAGE_LV)
    TB.key(g, "down")
    check("... down: level 5", L.state(g) == (4, 5) + L.KEYS[4] + (5,), repr(L.state(g)))
    two_enters(g, "level 5")
    check("... which is level 5", snap(g)["CH_LEVEL"] == 5, repr(snap(g)))
    by_pause(g, out, "level5", True)
    TB.key(g, "down")
    check("level 6 is locked: Enter starts nothing", L.state(g)[1] == 6 and not enter_starts(g), repr(L.state(g)))
    TB.to_tab(g, P.CH_TAB_DAILY)
    L.open_level(g)
    L.goto(g, 2)
    check("the tab opened anew: Enter on a row leads to 'Weiter'", not enter_starts(g) and L.state(g)[:2] == (P.CHL_ITEM_NEXT, 2), repr(L.state(g)))


def enter_starts(g):
    n0 = g.init_count()
    press(g, C.sel(g), wait=1.5)
    return g.init_count() != n0


def two_enters(g, name):
    """Back from a race with the cursor on a row (user, 2026-12-30): the first Enter leads to "Weiter", the second one starts."""
    check("%s: the first Enter leads to 'Weiter'" % name, not enter_starts(g) and C.sel(g) == P.CHL_ITEM_NEXT, repr(C.sel(g)))
    check("%s: the second one starts" % name, L.start(g, P.CHL_ITEM_NEXT))


def last(g, out):
    L.open_level(g)
    L.goto(g, 47)
    L.start(g)
    L.drive(g, "level 47", 0.0)
    expect(g, out, "level47", 0)
    jump(g, "level 47 -> 48")
    check("level 48", snap(g)["CH_LEVEL"] == 48)
    L.drive(g, "level 48", 0.0)
    expect(g, out, "level48", LOCKED)
    way_back(g)
    check("back: level 48, in the rows shown", L.state(g)[1:] == (48,) + L.KEYS[47] + (48,) and L.km(g, "km_lvtop") == 40, repr(L.state(g)))
    L.put_file(L.FILE, [])
    g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC))
    TB.to_tab(g, P.CH_TAB_DAILY)
    L.open_level(g)
    L.goto(g, 7)
    L.start(g)
    L.drive(g, "level 7, no medal", P.challenge_medals(L.KEYS[6][0], 0, L.KEYS[6][1])[2] + 0.5)
    expect(g, out, "level7_free", 0)
    jump(g, "level 7 -> 8")
    check("level 8", snap(g)["CH_LEVEL"] == 8)


def month(g, out):
    L.open_level(g)
    L.to_list(g, True)
    no = L.km(g, "km_lvmonth")
    L.goto(g, 1)
    L.start(g)
    L.drive(g, "stretch 1", 0.0)
    expect(g, out, "stretch1", 1)
    jump(g, "stretch 1 -> 2")
    s = snap(g)
    check("stretch 2 with its preset", (s["CH_LEVEL"], s["CH_SEED0"], s["CH_PRESET"]) == (no << 8 | 2,) + L.month_key(no, 1), repr(s))
    L.drive(g, "stretch 2", 0.0)
    rows = L.read_file(L.FILE)
    check("each time at its own stretch", [r[:4] for r in rows] == [(P.LV_MONTH_BIT | no,) + L.month_key(no, 0) + (L.slot(no, 0),), (P.LV_MONTH_BIT | no,) + L.month_key(no, 1) + (L.slot(no, 1),)]
          and L.phantom_file(L.month_file(no, 0)) and L.phantom_file(L.month_file(no, 1)), repr(rows))
    g.select(0)
    time.sleep(0.8)
    way_back(g)
    check("back: stretch 2 in the month's list", L.km(g, "km_lvlist") == 1 and L.state(g)[1:4] == (2,) + L.month_key(no, 1), repr(L.state(g)))
    check("... the first Enter leads to 'Weiter'", not enter_starts(g) and C.sel(g) == P.CHL_ITEM_NEXT, repr(C.sel(g)))
    L.goto(g, 23)
    L.start(g)
    L.drive(g, "number 23, no medal", P.challenge_medals(L.month_key(no, 22)[0], 0, L.month_key(no, 22)[1])[2] + 0.5)
    expect(g, out, "month23", 1)
    jump(g, "number 23 -> 24")
    check("number 24", snap(g)["CH_LEVEL"] == no << 8 | 24)
    L.drive(g, "number 24", 0.0)
    expect(g, out, "month24", LOCKED)
    way_back(g)
    # the month ends while the race runs: its list is the month before's now, and the next one of it starts
    L.goto(g, 4)
    L.start(g)
    L.set_day(g, L.day_of(no // 12 + (no % 12 == 11), (no + 1) % 12 + 1, 1))
    L.drive(g, "a race over the end of the month", 0.0)
    expect(g, out, "month_end", 1)
    n0 = g.init_count()
    g.write(g.overlay() + 0x148, struct.pack("<i", P.RESULT_ITEM_NEXT))
    g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
    g.wait_menu(n0)
    time.sleep(2.0)
    T.wait_racing(g)
    s = snap(g)
    check("the month has ended: number 5 of the same month runs", (s["CH_LEVEL"], s["CH_SEED0"], s["CH_PRESET"], L.km(g, "km_lvlist")) == (no << 8 | 5,) + L.month_key(no, 4) + (2,), repr(s))
    L.set_day(g, L.day_of((no + 2) // 12, (no + 2) % 12 + 1, 1))
    L.drive(g, "a race whose month goes meanwhile", 0.0)
    expect(g, out, "month_gone", 1)
    n0 = g.init_count()
    g.write(g.overlay() + 0x148, struct.pack("<i", P.RESULT_ITEM_NEXT))
    g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
    g.wait_menu(n0)
    time.sleep(2.0)
    check("the month is gone: the page with this month's first level, no race", g.menu_state() == P.PAGE_LV and L.state(g)[1:4] == (1,) + L.month_key(no + 2, 0) and g.init_count() == n0 + 1, repr(L.state(g)))


def saved(g, out):
    rows = L.read_file(CHL)                          # as the page shows them
    F.put_pick(g, 14, 4)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 0)
    L.start(g)
    for k in range(len(rows)):
        s = snap(g)
        day, seed, preset = rows[k][:3]
        want = P.challenge_draw(seed, day, preset, 4)
        check("entry %d (%s): its day, seed, preset, values, driver, best time" % (k + 1, "daily" if day else "random"),
              (s["CH_DAY"], s["CH_SEED0"], s["CH_PRESET"], s["CH_LEVEL"], s["track"], s["char"], s["values"]) == (day, seed, preset, 0, want[0], want[3], want[4])
              and abs(f32(g, P.CH_BEST) - rows[k][4]) < 1e-3 and s["CH_SAVED"] == k, repr((s, want)))
        ph = files()
        L.drive(g, "entry %d" % (k + 1), 0.0)
        now, new = L.read_file(CHL), files()
        name = "daily-%d.mhk2" % day if day else "chal-%d-%d.mhk2" % (seed, preset)
        changed = {f for f in new if new[f] != ph.get(f)}
        check("... its time is its own, with its phantom", [n for n in range(len(rows)) if now[n] != rows[n]] == [k] and 0 < now[k][4] < 10 and changed == {name}, repr((now[k], changed, name)))
        rows = now
        expect(g, out, "saved%d" % (k + 1), 2 if k < len(rows) - 1 else LOCKED)
        if k < len(rows) - 1:
            jump(g, "entry %d -> %d" % (k + 1, k + 2))
    way_back(g)
    sel, top = g.u32(P.CHL_SEL), g.u32(P.CHL_TOP)
    check("back: the last entry in the rows shown, its row selected", g.menu_state() == P.PAGE_CHL and sel == len(rows) - 1 and top == sel // P.CHL_ROWS * P.CHL_ROWS and C.sel(g) == sel - top
          and g.u32(P.CH_SEED0) == rows[-1][1], repr((sel, top, C.sel(g))))
    g.shot(os.path.join(out, "saved_back.png"))
    two_enters(g, "Gespeicherte")


def others(g, out):
    for tab, name in ((P.CH_TAB_RANDOM, "random"), (P.CH_TAB_DAILY, "daily")):
        F.put_pick(g, 14, 2)
        TB.to_tab(g, tab)
        L.start(g, F.on_page(g, P.CH_ITEM_NEXT))
        L.drive(g, name, 0.0)
        expect(g, out, name, LOCKED if tab == P.CH_TAB_DAILY else None)                       # (tomorrow is not open yet)
        way_back(g)
        check("%s: back on its tab" % name, TB.where(g)[2] == tab, repr(TB.where(g)))
        g.shot(os.path.join(out, name + "_back.png"))
    two_enters(g, "daily")


def on_pause(g, out, name, kind):
    """The pause page and what it has: kind as for expect. Returns its menu and page."""
    menu, page = PL.pause(g)
    g.shot(os.path.join(out, "pause_%s.png" % name))
    at, its, sel = P.PAUSE_ITEM_WAY[page], PL.items(g, menu), i32(g, menu + 0x148)
    way = lambda *keys: [(g.write(C.NAV_INJ + 4 * ("up", "down").index(k), struct.pack("<f", 1.0)), time.sleep(0.4), i32(g, menu + 0x148))[2] for k in keys]
    if kind is None:
        ok = its[at] == (1, F.TEXT[P.TXT_CH_RETURN]) and sum(t == F.TEXT[P.TXT_CH_RETURN] for _, t in its) == 1
        got, want = way("up", "up"), None
    else:
        ok = its[at + 2] == (1, F.TEXT[P.TXT_CH_RETURN]) and (grey_label(g, menu, at) if kind == LOCKED else its[at] == (1, next_text(g)))
        got = way(*["down"] * (at - 4 + (kind != LOCKED)), "up")
        want = list(range(5, at)) + ([at + 2, at - 1] if kind == LOCKED else [at, at + 2, at])
    check("pause page %02X of %s: %s, Rennen fortsetzen selected, the keys" % (page, name, {None: "no next one", LOCKED: "the next one grey"}.get(kind, "the next one")),
          ok and sel == 4 and want in (None, got), repr((its, sel, got, want)))
    if kind in (0, 1, 2):
        spots, got = [at - 1, at, at + 2], []
        begin = g.u32(menu + 0x134)
        for n in spots:
            g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 352.0, (f32(g, begin + 0x54 * n + 0x28) + 12) * 0.88))
            time.sleep(0.12)
            got.append(max(i32(g, menu + 0x148) for _ in range(20)))        # (-1 for a moment in each frame, while the game looks for the item)
        check("... the mouse finds each of them", got == spots, repr((got, spots)))
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        g.write(menu + 0x150, struct.pack("<f", 1e-6))
    return menu, page


def go_on(g, pause):
    """Rennen fortsetzen."""
    pause_press(g, pause[0], 4)
    time.sleep(1.0)


def pause(g, out):
    F.put_pick(g, 14, 4)                                          # Schneemann: the longest name
    L.open_level(g)
    L.start(g)
    p = on_pause(g, out, "level1_locked", LOCKED)
    at = P.PAUSE_ITEM_WAY[p[1]]
    for y in range(P.PAUSE_Y_NEW[-1], P.PAUSE_Y_NEW[-1] + 30, 6):
        g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 352.0, y * 0.88))
        time.sleep(0.1)
        if i32(g, p[0] + 0x148) == at:
            check("the mouse selects the grey button", False, str(y))
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    g.write(p[0] + 0x150, struct.pack("<f", 1e-6))
    go_on(g, p)
    L.drive(g, "level 1, gold", 0.0)
    again(g)
    before, ph = L.read_file(L.FILE), files()
    jump(g, "pause, level 1 -> 2", out, on_pause(g, out, "level1", 0))
    s = snap(g)
    check("level 2, the same driver; the try left does not count", (s["CH_LEVEL"], s["CH_SEED0"], s["CH_PRESET"], s["char"]) == (2,) + L.KEYS[1] + (4,) and L.read_file(L.FILE) == before and files() == ph, repr(s))
    p = on_pause(g, out, "level2_locked", LOCKED)
    n0 = g.init_count()
    pause_press(g, p[0], P.PAUSE_ITEM_WAY[p[1]] + 2)
    g.wait_menu(n0)
    time.sleep(2.0)
    check("Herausforderungen: level 2, no race", L.state(g)[1] == 2 and g.menu_state() == P.PAGE_LV and g.init_count() == n0 + 1, repr(L.state(g)))
    L.put_file(L.FILE, [L.level_entry(k, 3, 0) for k in range(48)])
    TB.to_tab(g, P.CH_TAB_DAILY)
    L.open_level(g)
    L.goto(g, 47)
    L.start(g)
    jump(g, "pause, level 47 -> 48", None, on_pause(g, out, "level47", 0))
    p = on_pause(g, out, "level48", LOCKED)
    check("level 48", snap(g)["CH_LEVEL"] == 48)
    n0 = g.init_count()
    pause_press(g, p[0], F.pause_way(g, p[1]))
    g.wait_menu(n0)
    time.sleep(1.5)
    L.to_list(g, True)
    no = L.km(g, "km_lvmonth")
    L.goto(g, 23)
    L.start(g)
    jump(g, "pause, number 23 -> 24", None, on_pause(g, out, "month23", 1))
    s = snap(g)
    check("number 24 with its preset", (s["CH_LEVEL"], s["CH_SEED0"], s["CH_PRESET"]) == (no << 8 | 24,) + L.month_key(no, 23), repr(s))
    p = on_pause(g, out, "month24", LOCKED)
    n0 = g.init_count()
    pause_press(g, p[0], F.pause_way(g, p[1]))
    g.wait_menu(n0)
    time.sleep(1.5)


def pause_saved(g, out):
    rows = L.read_file(CHL)
    F.put_pick(g, 14, 4)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 0)
    L.start(g)
    for k in range(len(rows) - 1):
        jump(g, "pause, entry %d -> %d" % (k + 1, k + 2), out if k == 0 else None, on_pause(g, out, "entry%d" % (k + 1), 2))
        s = snap(g)
        check("entry %d; the list as it was" % (k + 2), (s["CH_DAY"], s["CH_SEED0"], s["CH_PRESET"]) == rows[k + 1][:3] and L.read_file(CHL) == rows, repr(s))
    p = on_pause(g, out, "entry_last", LOCKED)
    n0 = g.init_count()
    pause_press(g, p[0], F.pause_way(g, p[1]))
    g.wait_menu(n0)
    time.sleep(1.5)
    for tab, name in ((P.CH_TAB_DAILY, "daily"), (P.CH_TAB_RANDOM, "random")):
        TB.to_tab(g, tab)
        L.start(g, F.on_page(g, P.CH_ITEM_NEXT))
        by_pause(g, out, name, True)
        check("%s: %s" % (name, "tomorrow grey on the pause page" if tab == P.CH_TAB_DAILY else "no next one on the pause page"), (i32(g, C.km_field("km_chnextk")) != 0) == (tab == P.CH_TAB_DAILY))


def saving(g, out):
    """"Speichern" -> "Gespeichert": grey, selected until the selection leaves it, never again after that."""
    L.open_level(g)
    L.start(g)
    for n, name in enumerate(("Speichern pressed", "saved already")):
        L.drive(g, "level 1", 0.0)
        got, sel = on_list(g, out, "saving%d" % n)
        menu, races = g.overlay(), g.init_count()
        if n == 0:
            check("the result list: 'Speichern' is a button, the first one selected", len(got) == 4 and got[1][1] == F.TEXT[P.TXT_CH_SAVE] and sel == 0, repr((got, sel)))
            g.write(menu + 0x148, struct.pack("<i", 1))
            time.sleep(0.1)
            g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
            time.sleep(0.6)
            g.shot(os.path.join(out, "saving_pressed.png"))
            size = os.path.getsize(CHL)
            g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
            time.sleep(0.6)
            again_ = i32(g, menu + 0x148), g.overlay() == menu, g.init_count() == races
            g.write(F.MENU_INJ + 4, struct.pack("<f", 0.0))
            g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 352.0, (P.RESULT_Y_NEXT[1] + 12) * 0.88))
            time.sleep(0.2)
            over = i32(g, menu + 0x148)
            TB.real_press(g, "mouse")
            time.sleep(1.0)
            check("grey and still selected; Enter and a click do nothing", again_ == (1, True, True) and over == 1 and i32(g, menu + 0x148) == 1 and g.overlay() == menu
                  and g.init_count() == races and os.path.getsize(CHL) == size, repr((again_, over, i32(g, menu + 0x148))))
            g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
            g.write(menu + 0x150, struct.pack("<f", 1e-6))
            time.sleep(0.2)
        way = [i32(g, menu + 0x148)] + [key(g, k) for k in ("down", "down", "down", "up", "up")]
        check("%s: the keys lead on from where the selection is, then pass over 'Gespeichert'" % name,
              PL.items(g, menu)[1] == (0, F.TEXT[P.TXT_CH_SAVED]) and way == [1 - n, 2, 4, 0, 4, 2], repr((PL.items(g, menu)[1], way)))
        g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 352.0, (P.RESULT_Y_NEXT[1] + 12) * 0.88))
        time.sleep(0.2)
        over = i32(g, menu + 0x148)
        TB.real_press(g, "mouse")
        time.sleep(1.0)
        check("... the mouse on it selects nothing, a click does nothing", over == -1 and g.overlay() == menu and g.init_count() == races, repr((over, g.init_count() - races)))
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        g.write(menu + 0x150, struct.pack("<f", 1e-6))                                   # (the mouse lets go at once)
        time.sleep(0.2)
        if n == 0:
            again(g)
    way_back(g)


def fast(g, out):
    """A click in the frame in which the mouse comes onto "Speichern": it saves too (up to 1.14-pre457 the game opened its upload window)."""
    L.open_level(g)
    L.start(g)
    L.drive(g, "level 1", 0.0)
    got, sel = on_list(g, out, "fast")
    menu, races = g.overlay(), g.init_count()
    y = P.RESULT_Y_NEXT[1] if len(got) == 4 else None
    check("the result list with 'Speichern', another button selected", y is not None and got[1][1] == F.TEXT[P.TXT_CH_SAVE] and sel != 1, repr((got, sel)))
    size = os.path.getsize(CHL) if os.path.exists(CHL) else 0
    g.write(menu + 0x148, struct.pack("<i", -1))
    g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 352.0, (y + 12) * 0.88))
    g.write(G.NAME_INJ, struct.pack("<f", 1.0))                                            # (the game's own look at the click, behind the page's update)
    time.sleep(0.8)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    text = g.overlay_items()[1][1]
    now_ = os.path.getsize(CHL) if os.path.exists(CHL) else 0
    check("... saved, still on the page", now_ > size and F.TEXT[P.TXT_CH_SAVE] != text and g.overlay() == menu and g.init_count() == races, repr((size, now_, text)))


def mouse(g, out):
    L.open_level(g)
    L.goto(g, 1)
    L.start(g)
    for item, name in ((P.RESULT_ITEM_NEXT, "the next level"), (P.RESULT_ITEM_OUT, "the way out")):
        L.drive(g, "level %d" % (1 if item == P.RESULT_ITEM_NEXT else 2), 0.0)
        g.select(0)
        time.sleep(0.8)
        menu = g.overlay()
        spots = {}
        for k, y in zip(BUTTONS, P.RESULT_Y_NEXT):
            g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 352.0, (y + 12) * 0.88))
            time.sleep(0.1)
            spots[k] = i32(g, menu + 0x148)
        check("%s: each of the four buttons is under the mouse at its place" % name, spots == {k: k for k in BUTTONS}, repr(spots))
        g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 352.0, (P.RESULT_Y_NEXT[BUTTONS.index(item)] + 12) * 0.88))
        time.sleep(0.2)
        n0 = g.init_count()
        TB.real_press(g, "mouse")
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        t0, want = time.time(), n0 + (2 if item == P.RESULT_ITEM_NEXT else 1)
        while g.init_count() < want and time.time() - t0 < 40:
            time.sleep(0.1)
        if item == P.RESULT_ITEM_NEXT:
            check("a click on it: level 2 runs", T.wait_racing(g) and g.u32(P.CH_LEVEL) == 2)
        else:
            time.sleep(3.0)
            check("a click on it: the challenges, no race", g.init_count() == want and g.menu_state() == P.PAGE_LV and L.state(g)[1] == 2, repr(L.state(g)))


LEFT, RIGHT, ENTER = 0x25, 0x27, 0x0D


def pair(g):
    """Behind the finish line, once the buttons show: (the place that the second one starts, 0: only one button, -1: grey; 1: it is selected)."""
    t0 = time.time()
    while not (R.phase(g) == 4 and 0.01 < f32(g, R.state(g) + P.RACE_FINISH_WAIT) < P.RACE_FINISH_TIME - P.RACE_PRESS_GUARD - 0.05):
        if time.time() - t0 > 10:
            raise SystemExit("not behind the finish line: phase %d" % R.phase(g))
        time.sleep(0.004)
    return L.km(g, "km_racenext"), L.km(g, "km_racesel")


def real(g, on):
    """The patch's reads take the game's own input, as real_press does for one press."""
    if on:
        data = open(C.MOUSE_EXE, "rb").read()
        at = data.index(bytes.fromhex("D9 EE DA E9 DF E0 F6 C4 40 C3"), TB.PC.MOD_OFF) - 5
        va = 0x400000 + TB.PC.MOD_RVA + at - TB.PC.MOD_OFF
        REAL[:] = [va + 1, data[at + 1:at + 5]]
        g.write(va + 1, struct.pack("<i", TB.PC.INPUT_READ - (va + 5)))
    else:
        g.write(*REAL)


REAL = []


def repeat(g, how=ENTER):
    n0 = g.init_count()
    TB.real_press(g, how)
    t0 = time.time()
    while R.phase(g) not in (0, 1) and time.time() - t0 < 8:
        time.sleep(0.005)
    check("... the race begins again, no menu", R.phase(g) in (0, 1) and g.init_count() == n0)
    T.wait_racing(g)


def go_next(g, name, how=ENTER, pics=None):
    """Right, then Enter or a click: the next race."""
    TB.real_press(g, RIGHT)
    check("%s: right selects it" % name, L.km(g, "km_racesel") == 1)
    n0, t0, k = g.init_count(), time.time(), 0
    TB.real_press(g, how)
    while g.init_count() < n0 + 2 and time.time() - t0 < 60:
        time.sleep(0.1)
        if pics:
            g.shot(os.path.join(pics, "finish_way_%02d.png" % k))
            k += 1
    load = time.time() - t0
    check("%s: the next race runs" % name, g.init_count() == n0 + 2 and T.wait_racing(g), "%.1f s to its loading" % load)


def over(g, name, after):
    """As L.drive, but back at the moment of the finish."""
    L.hold(g, after)
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    R.inject(g, throttle=1.0)
    R.until(g, 4)
    R.inject(g)
    print("  %s: %.2f s" % (name, f32(g, g.gp + P.PHANTOM_RUN + 0x58)))


def finish(g, out):
    med = P.challenge_medals(L.KEYS[0][0], 0, L.KEYS[0][1])
    F.put_pick(g, 14, 4)
    L.open_level(g)
    L.start(g)
    over(g, "level 1, no medal", med[2] + 0.5)
    check("level 2 stays locked: the second button grey", pair(g) == (-1, 0))
    g.shot(os.path.join(out, "finish_locked.png"))
    TB.real_press(g, RIGHT)
    check("... right does nothing", pair(g) == (-1, 0))
    repeat(g)
    over(g, "level 1, gold", 0.0)
    check("this race has opened level 2: two buttons, the first one selected", pair(g) == (1, 0), repr(pair(g)))
    rows, ph = L.read_file(L.FILE), files()
    check("... its time and phantom are booked", len(rows) == 1 and rows[0][1:3] == L.KEYS[0] and 0 < rows[0][4] < med[0] and "level-%d-%d.mhk2" % L.KEYS[0] in ph, repr((rows, ph)))
    g.shot(os.path.join(out, "finish_pair0.png"))
    TB.real_press(g, RIGHT)
    g.shot(os.path.join(out, "finish_pair1.png"))
    got = [pair(g)[1]]
    for k in (RIGHT, LEFT, LEFT):
        TB.real_press(g, k, 0.05)
        got.append(pair(g)[1])
    check("right, right, left, left", got == [1, 1, 0, 0], repr(got))
    go_next(g, "level 1 -> 2", pics=out)
    first = snap(g)
    check("level 2: its seed, preset, number, driver", (first["CH_SEED0"], first["CH_PRESET"], first["CH_LEVEL"], first["char"]) == L.KEYS[1] + (2, 4) and L.read_file(L.FILE) == rows, repr(first))
    # out by the pause page: the page has level 2; then level 1 again and the result page's button: the same race
    by_pause(g, out, "finish_level2", True)
    check("out of it by the pause page: level 2", L.state(g)[1:4] == (2,) + L.KEYS[1], repr(L.state(g)))
    time.sleep(1.0)
    check("... no race starts", g.menu_state() == P.PAGE_LV)
    L.goto(g, 1)
    L.start(g)
    over(g, "level 1 again", 0.3)
    check("two buttons again, the first one selected", pair(g) == (1, 0))
    TB.real_press(g, RIGHT)                                   # (selected, but no Enter: the result page as ever)
    R.until(g, 5)
    time.sleep(0.8)
    expect(g, out, "finish_result", 0)
    jump(g, "level 1 -> 2 by the result page")
    now = snap(g)
    check("... the same race", now == first, repr({k: (first[k], now[k]) for k in now if now[k] != first[k]}))
    over(g, "level 2", 0.0)
    check("level 2: two buttons, the first one selected", pair(g) == (2, 0))
    go_next(g, "level 2 -> 3 by a click", "mouse")
    check("level 3", snap(g)["CH_LEVEL"] == 3)
    over(g, "level 3", 0.0)
    pair(g)
    repeat(g, "mouse")
    check("a click on the first one: level 3 again", snap(g)["CH_LEVEL"] == 3)
    over(g, "level 3 again", 0.4)
    pair(g)
    R.until(g, 5)
    time.sleep(0.8)
    expect(g, out, "finish_level3", 0)
    way_back(g)
    check("back by the result page after it: level 3, the one driven", L.state(g)[1:4] == (3,) + L.KEYS[2], repr(L.state(g)))


def finish_held(g, out):
    L.open_level(g)
    L.start(g)
    for vk, name, other in ((RIGHT, "right", LEFT), (LEFT, "left", RIGHT)):
        real(g, True)
        R.key(g, vk, True)
        for k in range(4):                                   # (Windows repeats a held key)
            time.sleep(0.05)
            R.key(g, vk, True)
        over(g, "%s held" % name, 0.0)
        seen = {pair(g)}
        t0 = time.time()
        while time.time() - t0 < 0.8:
            R.key(g, vk, True)
            seen.add(pair(g))
        check("%s held since before the line: nothing moves" % name, seen == {(1, 0)}, repr(seen))
        R.key(g, vk, False)
        time.sleep(0.1)
        got = [pair(g)[1]]
        for k in (RIGHT, LEFT):
            R.key(g, k, True)
            time.sleep(0.08)
            got.append(pair(g)[1])
            R.key(g, k, False)
            time.sleep(0.08)
        check("... let go: still the first one; pressed anew it moves", got == [0, 1, 0], repr(got))
        real(g, False)
        repeat(g)
    real(g, True)
    over(g, "right pressed in the first half second", 0.0)
    R.until(g, 4)
    R.key(g, RIGHT, True)
    time.sleep(0.1)
    early = f32(g, R.state(g) + P.RACE_FINISH_WAIT)
    seen = pair(g)
    R.key(g, RIGHT, False)
    check("... nothing moves", early > P.RACE_FINISH_TIME - P.RACE_PRESS_GUARD and seen == (1, 0), "%.2f %r" % (early, seen))
    time.sleep(0.1)
    R.key(g, RIGHT, True)
    time.sleep(0.1)
    R.key(g, RIGHT, False)
    check("... after it, it does", pair(g) == (1, 1))
    real(g, False)
    n0 = g.init_count()
    R.restart(g)                                              # as the pause page: the next finish begins with the first one
    T.wait_racing(g)
    over(g, "the next try", 0.0)
    check("at each finish anew: the first one", pair(g) == (1, 0) and g.init_count() == n0)


def finish_many(g, out):
    pid = open(os.path.join(T.GAME, "game.pid")).read()
    L.open_level(g)
    L.start(g)
    for k in range(8):
        over(g, "level %d" % (k + 1), 0.0)
        check("... two buttons", pair(g) == (k + 1, 0), repr(pair(g)))
        repeat(g)
        over(g, "... again", 0.0)
        pair(g)
        go_next(g, "level %d -> %d" % (k + 1, k + 2))
        check("level %d" % (k + 2), snap(g)["CH_LEVEL"] == k + 2)
    rows = L.read_file(L.FILE)
    check("eight levels with their times and phantoms, the same game", [r[1:3] for r in rows] == list(L.KEYS[:8]) and len([f for f in files() if f.startswith("level-")]) == 8
          and pid == open(os.path.join(T.GAME, "game.pid")).read(), repr(rows))


def finish_month(g, out, lists=(1,)):
    for before in lists:
        before -= 1
        L.open_level(g)
        check("the list %d" % (before + 1), L.to_list(g, before + 1))
        no, name = L.km(g, "km_lvmonth"), "the month before" if before else "the month"
        for n in (1, 23):
            L.goto(g, n)
            L.start(g)
            check("%s, level %d" % (name, n), snap(g)["CH_LEVEL"] == no << 8 | n, hex(snap(g)["CH_LEVEL"]))
            over(g, "... without a medal", P.challenge_medals(L.month_key(no, n - 1)[0], 0, L.month_key(no, n - 1)[1])[2] + 0.5)
            check("... two buttons", pair(g) == (n, 0), repr(pair(g)))
            go_next(g, "%d -> %d" % (n, n + 1))
            check("... that level of the same list", snap(g)["CH_LEVEL"] == no << 8 | n + 1)
            if n == 1:
                by_pause(g, out, "finish_month%d" % before, True)
                check("out of it: the same list, level 2", L.km(g, "km_lvmonth") == no and L.state(g)[1:4] == (2,) + L.month_key(no, 1), repr(L.state(g)))
        over(g, "number 24", 0.0)
        check("the last one: the second button grey", pair(g) == (-1, 0))
        TB.real_press(g, RIGHT)
        check("... right does nothing", pair(g) == (-1, 0))
        g.shot(os.path.join(out, "finish_month_last%d.png" % before))
        R.until(g, 5)
        time.sleep(0.8)
        g.select(0)
        time.sleep(0.8)
        way_back(g)


def finish_saved(g, out):
    rows = L.read_file(CHL)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 0)
    L.start(g)
    for k in range(len(rows)):
        s = snap(g)
        check("entry %d" % (k + 1), (s["CH_DAY"], s["CH_SEED0"], s["CH_PRESET"]) == tuple(rows[k][:3]), repr(s))
        over(g, "entry %d" % (k + 1), 0.0)
        more = k < len(rows) - 1
        check("... %s" % ("two buttons" if more else "the last one: the second one grey"), pair(g) == (k + 1 if more else -1, 0), repr(pair(g)))
        if more:
            go_next(g, "entry %d -> %d" % (k + 1, k + 2))
    R.until(g, 5)
    time.sleep(0.8)
    g.select(0)
    time.sleep(0.8)
    way_back(g)
    for tab, name in ((P.CH_TAB_DAILY, "Täglich"), (P.CH_TAB_RANDOM, "Zufall")):
        TB.to_tab(g, tab)
        L.start(g, F.on_page(g, P.CH_ITEM_NEXT))
        over(g, name, 0.0)
        want = (-1 if tab == P.CH_TAB_DAILY else 0, 0)
        check("%s: %s" % (name, "tomorrow grey" if want[0] else "one button"), pair(g) == want)
        g.shot(os.path.join(out, "finish_%s.png" % ("daily" if want[0] else "random")))
        TB.real_press(g, RIGHT)
        check("... right does nothing", pair(g) == want)
        repeat(g)
        by_pause(g, out, "finish_" + ("daily", "random")[tab == P.CH_TAB_RANDOM], True)


def lines(g, out):
    """The medal times are set for the run that has just been driven, the pages are built after that."""
    run = lambda: f32(g, g.gp + P.PHANTOM_RUN + 0x58)
    medals = lambda *t: g.write(P.CH_MEDALS, struct.pack("<3f", *t))
    won_ = lambda n: g.write(C.km_field("km_chwon"), struct.pack("<i", n))      # 1 a new medal, 8: which opens level 8 too
    at = lambda n: (int(run() * 100) + n + P.CH_MEDAL_UP) / 100                 # a medal n hundredths above the run
    def second(name, won, new=None, medal=0):
        won_(medal)
        if new is not None:
            g.write(P.CH_NEWBEST, struct.pack("<i", new))
        g.select(0)
        time.sleep(0.8)
        check("%s: the medal" % name, F.result_lines(g, name) == won)
        g.shot(os.path.join(out, "lines_%s.png" % name))
    def first(name, after, won, *t, new=None, medal=0):
        """Through the finish; the first page is there after 4 s and more."""
        g.write(P.CH_LEN, struct.pack("<f", 0.006))
        L.hold(g, after)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
        t0 = time.time()
        while R.phase(g) != 4 and time.time() - t0 < 40:
            time.sleep(0.02)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
        time.sleep(0.5)
        won_(medal)
        medals(*(t and [at(n) for n in t] or (0.0, 0.0, 0.0)))
        if new is not None:
            g.write(P.CH_NEWBEST, struct.pack("<i", new))
        if new:
            g.write(P.CH_BEST, struct.pack("<f", run()))
        while g.overlay_state() != 0x0E and time.time() - t0 < 40:
            time.sleep(0.05)
        time.sleep(0.5)
        check("%s: the medal" % name, F.result_lines(g, name) == won)
        g.shot(os.path.join(out, "lines_%s.png" % name))
    F.put_pick(g, 14, 4)
    L.open_level(g)
    L.start(g)
    first("silver", 0.0, 1, -33, 200, 400, medal=1)
    second("silver_list", 1, medal=8)
    again(g)
    first("gold_new", 0.0, 0, 0, 200, 400, new=1)
    second("gold_new_list", 0, medal=48)
    again(g)
    first("bronze_slower", 3.0, 2, -390, -1, 5)
    medals(at(-200), at(-100), at(-60))
    second("none_list", 3)
    again(g)
    best = f32(g, P.CH_BEST)                          # (from the file again)
    first("gold_slower", 2.5, 0, 5, 200, 400)
    medals(*(struct.unpack("<f", struct.pack("<I", struct.unpack("<I", struct.pack("<f", run()))[0] - 1))[0] + k for k in (0, 1, 2)))
    second("hair_list", 1)
    check("the slower run is no best time", f32(g, P.CH_BEST) == best)
    again(g)
    first("no_medals_new", 0.0, 3, new=1)
    second("no_medals_list", 3, 0)


PARTS = {"lines": lines, "level": level, "last": last, "month": month, "saved": saved, "others": others, "mouse": mouse, "fast": fast, "pause": pause, "pause_saved": pause_saved, "saving": saving,
         "finish": finish, "finish_held": finish_held, "finish_many": finish_many, "finish_month": finish_month, "finish_month2": lambda g, out: finish_month(g, out, (2,)), "finish_saved": finish_saved}


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    check("the button's text", F.TEXT[P.TXT_CH_NEXT] == TEXTS[gametexts.language(T.GAME)]["ch_next"] and F.TEXT[P.TXT_CH_NEXT] in F.TEXT[P.TXT_CH_NEXT_LOCKED], F.TEXT[P.TXT_CH_NEXT])
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    try:
        for part in sys.argv[3:] or ("level", "lines", "last", "month", "saved", "others", "mouse", "pause", "pause_saved", "saving", *(p for p in PARTS if p.startswith("finish"))):
            T.restore(tour=True)
            L.put_file(CHL, [D.entry(*e) for e in D.SAVED] if part in ("saved", "pause_saved", "finish_saved") else [])
            if part == "last":
                L.put_file(L.FILE, [L.level_entry(k, 3, 0) for k in range(48)])
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                print("--", part, flush=True)
                PARTS[part](g, out)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith(("daily-", "chal-", "level-", "month-")):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
