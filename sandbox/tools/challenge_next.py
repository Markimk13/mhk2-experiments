"""From a challenge's result page straight to the next one (1.14, issue #45) in a sandbox game: the levels, the stretches of the
month, the saved challenges. No keyboard, focus or mouse.
usage: challenge_next.py <build dir> <out dir> [level] [last] [month] [saved] [others] [mouse] [pause] [pause_saved]     (German or English build)

level   level 1 without a medal: the button grey; "Rennen wiederholen", bronze: the button, "Rennen wiederholen" stays selected; level 2 as
        if it was chosen on the page; its time, medal and phantom are its own; on to 3 (with a phantom) and 4; the keys; the ways back.
last    level 49 -> 50, no button behind 50; "Alles freigeschaltet" without a medal.
month   level 1 of the month with its second offer -> 2; 23 -> 24, none behind it; the month ends during the race: 5 follows 4 in the list of
        the month before; in that list, two months on, none follows.
saved   the list from the top: random, a daily one of an earlier day, random ... down to the last one, none behind it.
others  Täglich, Zufall: three buttons as before.
mouse   a click on the button and one on the way out.
pause   the same button on the pause page: grey, open, level 48, the month; the try left does not count. pause_saved: the list, Täglich, Zufall.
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
import ghostlib as G
import ghosttest as T
import pause_look as PL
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
    out["had"], out["ghost"] = L.km(g, "km_lvhad"), S.ghost(g)
    return out


def on_list(g, out, name):
    """From the overlay to the result list; its buttons."""
    g.select(0)
    time.sleep(0.8)
    g.shot(os.path.join(out, name + ".png"))
    menu = g.overlay()
    begin, end = struct.unpack("<II", g.read(menu + 0x134, 8))
    its = [(i32(g, at), f32(g, at + 0x28), text) for at, (_, text) in zip(range(begin, end, 0x54), PL.items(g, menu))]
    return [(y, text) for typ, y, text in its if typ == 1], i32(g, menu + 0x148)


LOCKED = "locked"


def grey_label(g, menu, item):
    """The button for the next level is there, grey, a label."""
    typ, text = PL.items(g, menu)[item]
    return typ == 0 and text == F.TEXT[P.TXT_CH_NEXT_LOCKED]


def expect(g, out, name, kind):
    """kind: None no next one, LOCKED the next level grey, else 0 a level, 1 a stretch, 2 a saved one (the same text for all)"""
    got, sel = on_list(g, out, name)
    if kind == LOCKED:
        way = [key(g, k) for k in ("down", "down", "down", "up")]
        check("%s: the next level grey, the keys pass over it, the first one selected" % name, grey_label(g, g.overlay(), P.RESULT_ITEM_NEXT) and sel == 0 and way[2:] == [0, 4]
              and way[1] == P.RESULT_ITEM_OUT and got[-1] == (P.RESULT_Y_NEXT[-1], F.TEXT[P.TXT_CH_RETURN]), repr((got, sel, way)))
        return
    texts = [F.TEXT[P.TXT_CH_RETURN]] if kind is None else [F.TEXT[P.TXT_CH_NEXT], F.TEXT[P.TXT_CH_RETURN]]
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
    L.drive(g, "level 1, bronze", (med[0][1] + med[0][2]) / 2 - 4.4)      # (the way itself takes 3 to 5.5 s, silver to bronze are 3.1 s)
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
    L.put_file(L.FILE, [struct.pack("<IIfiiiii", d, s, b, slot, 0, 0, 0, c | P.CH_DRAW_VERSION << P.CHL_VER_SHIFT | p + 1 << P.CHL_PRESET_SHIFT) for d, s, p, slot, b, c in
                        rows + [(0,) + L.KEYS[2] + (0, med[2][2] + 2.0, 5)]])
    jump(g, "level 2 -> 3")
    s3 = snap(g)
    check("level 3: its best time, its phantom with its driver", s3["CH_LEVEL"] == 3 and abs(f32(g, P.CH_BEST) - med[2][2] - 2) < 0.01 and s3["ghost"][:2] == (True, 5), repr(s3))
    L.drive(g, "level 3, silver", med[2][0] - 1.0)                      # (the way itself: 2 to 3.5 s)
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
    check("back: level 4, the one driven last", L.state(g) == (P.CHL_ITEM_NEXT, 4) + L.KEYS[3] + (4,), repr(L.state(g)))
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
    L.drive(g, "level 4, a first medal", med[3][0] - 0.5)                   # (the way itself takes 2 s or more)
    expect(g, out, "level4_medal", 0)
    way_back(g)
    check("Herausforderungen after a first medal: as before, level 5 selected, no race", L.state(g) == (P.CHL_ITEM_NEXT, 5) + L.KEYS[4] + (5,), repr(L.state(g)))
    time.sleep(1.5)
    check("... no race starts", g.menu_state() == P.PAGE_LV)


def last(g, out):
    L.open_level(g)
    L.goto(g, 47)
    L.start(g)
    L.drive(g, "level 47", 0.0)
    expect(g, out, "level47", 0)
    jump(g, "level 47 -> 48")
    check("level 48", snap(g)["CH_LEVEL"] == 48)
    L.drive(g, "level 48", 0.0)
    expect(g, out, "level48", None)
    way_back(g)
    check("back: level 48, in the rows shown", L.state(g)[1:] == (48,) + L.KEYS[47] + (48,) and L.km(g, "km_lvtop") == 44, repr(L.state(g)))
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
    g.write(g.menu + 0x148, struct.pack("<i", P.LV_ITEM_OFFER0 + 1))
    L.enter(g)
    L.start(g)
    L.drive(g, "stretch 1", 0.0)
    expect(g, out, "stretch1", 1)
    jump(g, "stretch 1 -> 2")
    s = snap(g)
    check("stretch 2 with its first offer", (s["CH_LEVEL"], s["CH_SEED0"], s["CH_PRESET"]) == (no << 8 | 2,) + L.month_key(no, 1, 0), repr(s))
    L.drive(g, "stretch 2", 0.0)
    rows = L.read_file(L.FILE)
    check("each time at its own stretch and offer", [r[:4] for r in rows] == [(P.LV_MONTH_BIT | no,) + L.month_key(no, 0, 1) + (L.slot(no, 0, 1),), (P.LV_MONTH_BIT | no,) + L.month_key(no, 1, 0) + (L.slot(no, 1, 0),)]
          and L.phantom_file(L.month_file(no, 0, 1)) and L.phantom_file(L.month_file(no, 1, 0)), repr(rows))
    g.select(0)
    time.sleep(0.8)
    way_back(g)
    check("back: stretch 2 in the month's list", L.km(g, "km_lvlist") == 1 and L.state(g)[1:4] == (2,) + L.month_key(no, 1, 0), repr(L.state(g)))
    L.goto(g, 23)
    L.start(g)
    L.drive(g, "number 23, no medal", P.challenge_medals(L.month_key(no, 22, 0)[0], 0, L.month_key(no, 22, 0)[1])[2] + 0.5)
    expect(g, out, "month23", 1)
    jump(g, "number 23 -> 24")
    check("number 24", snap(g)["CH_LEVEL"] == no << 8 | 24)
    L.drive(g, "number 24", 0.0)
    expect(g, out, "month24", None)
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
    check("the month has ended: number 5 of the same month runs", (s["CH_LEVEL"], s["CH_SEED0"], s["CH_PRESET"], L.km(g, "km_lvlist")) == (no << 8 | 5,) + L.month_key(no, 4, 0) + (2,), repr(s))
    L.set_day(g, L.day_of((no + 2) // 12, (no + 2) % 12 + 1, 1))
    L.drive(g, "a race whose month goes meanwhile", 0.0)
    expect(g, out, "month_gone", 1)
    n0 = g.init_count()
    g.write(g.overlay() + 0x148, struct.pack("<i", P.RESULT_ITEM_NEXT))
    g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
    g.wait_menu(n0)
    time.sleep(2.0)
    check("the month is gone: the page with this month's first level, no race", g.menu_state() == P.PAGE_LV and L.state(g)[1:4] == (1,) + L.month_key(no + 2, 0, 0) and g.init_count() == n0 + 1, repr(L.state(g)))


def saved(g, out):
    rows = L.read_file(CHL)[::-1]                          # as the page shows them
    F.put_pick(g, 14, 4)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.key(g, "down")
    L.start(g)
    for k in range(len(rows)):
        s = snap(g)
        day, seed, preset = rows[k][:3]
        want = P.challenge_draw(seed, day, preset, 4)
        check("entry %d (%s): its day, seed, preset, values, driver, best time" % (k + 1, "daily" if day else "random"),
              (s["CH_DAY"], s["CH_SEED0"], s["CH_PRESET"], s["CH_LEVEL"], s["track"], s["char"], s["values"]) == (day, seed, preset, 0, want[0], want[3], want[4])
              and abs(f32(g, P.CH_BEST) - rows[k][4]) < 1e-3 and s["CH_SAVED"] == len(rows) - 1 - k, repr((s, want)))
        ph = files()
        L.drive(g, "entry %d" % (k + 1), 0.0)
        now, new = L.read_file(CHL)[::-1], files()
        name = "daily-%d.mhk2" % day if day else "chal-%d-%d.mhk2" % (seed, preset)
        changed = {f for f in new if new[f] != ph.get(f)}
        check("... its time is its own, with its phantom", [n for n in range(len(rows)) if now[n] != rows[n]] == [k] and 0 < now[k][4] < 10 and changed == {name}, repr((now[k], changed, name)))
        rows = now
        expect(g, out, "saved%d" % (k + 1), 2 if k < len(rows) - 1 else None)
        if k < len(rows) - 1:
            jump(g, "entry %d -> %d" % (k + 1, k + 2))
    way_back(g)
    sel, top = g.u32(P.CHL_SEL), g.u32(P.CHL_TOP)
    check("back: the last entry in the rows shown, Weiter selected", g.menu_state() == P.PAGE_CHL and sel == len(rows) - 1 and top == len(rows) - P.CHL_ROWS and C.sel(g) == P.CHL_ITEM_NEXT
          and g.u32(P.CH_SEED0) == rows[-1][1], repr((sel, top, C.sel(g))))
    g.shot(os.path.join(out, "saved_back.png"))


def others(g, out):
    for tab, name in ((P.CH_TAB_DAILY, "daily"), (P.CH_TAB_RANDOM, "random")):
        F.put_pick(g, 14, 2)
        TB.to_tab(g, tab)
        L.start(g, P.CH_ITEM_NEXT)
        L.drive(g, name, 0.0)
        expect(g, out, name, None)
        way_back(g)
        check("%s: back on its tab" % name, TB.where(g)[2] == tab, repr(TB.where(g)))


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
        ok = its[at + 2] == (1, F.TEXT[P.TXT_CH_RETURN]) and (grey_label(g, menu, at) if kind == LOCKED else its[at] == (1, F.TEXT[P.TXT_CH_NEXT]))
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
    med = [P.challenge_medals(s, 0, p) for s, p in L.KEYS[:4]]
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
    p = on_pause(g, out, "level48", None)
    check("level 48", snap(g)["CH_LEVEL"] == 48)
    n0 = g.init_count()
    pause_press(g, p[0], P.PAUSE_ITEM_WAY[p[1]])
    g.wait_menu(n0)
    time.sleep(1.5)
    L.to_list(g, True)
    no = L.km(g, "km_lvmonth")
    L.goto(g, 23)
    L.start(g)
    jump(g, "pause, number 23 -> 24", None, on_pause(g, out, "month23", 1))
    s = snap(g)
    check("number 24 with its first offer", (s["CH_LEVEL"], s["CH_SEED0"], s["CH_PRESET"]) == (no << 8 | 24,) + L.month_key(no, 23, 0), repr(s))
    p = on_pause(g, out, "month24", None)
    n0 = g.init_count()
    pause_press(g, p[0], P.PAUSE_ITEM_WAY[p[1]])
    g.wait_menu(n0)
    time.sleep(1.5)


def pause_saved(g, out):
    rows = L.read_file(CHL)[::-1]
    F.put_pick(g, 14, 4)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.key(g, "down")
    L.start(g)
    for k in range(len(rows) - 1):
        jump(g, "pause, entry %d -> %d" % (k + 1, k + 2), out if k == 0 else None, on_pause(g, out, "entry%d" % (k + 1), 2))
        s = snap(g)
        check("entry %d; the list as it was" % (k + 2), (s["CH_DAY"], s["CH_SEED0"], s["CH_PRESET"]) == rows[k + 1][:3] and L.read_file(CHL)[::-1] == rows, repr(s))
    p = on_pause(g, out, "entry_last", None)
    n0 = g.init_count()
    pause_press(g, p[0], P.PAUSE_ITEM_WAY[p[1]])
    g.wait_menu(n0)
    time.sleep(1.5)
    for tab, name in ((P.CH_TAB_DAILY, "daily"), (P.CH_TAB_RANDOM, "random")):
        TB.to_tab(g, tab)
        L.start(g, P.CH_ITEM_NEXT)
        by_pause(g, out, name, True)
        check("%s: no next one on the pause page" % name, i32(g, C.km_field("km_chnextk")) == 0)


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
            check("a click on it: the challenges, no race", g.init_count() == want and g.menu_state() == P.PAGE_LV and L.state(g)[1] == 3, repr(L.state(g)))


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    check("the button's text", F.TEXT[P.TXT_CH_NEXT] == {"de": "Nächstes Level", "en": "Next level"}[F.LANG[0]] and F.TEXT[P.TXT_CH_NEXT] in F.TEXT[P.TXT_CH_NEXT_LOCKED], F.TEXT[P.TXT_CH_NEXT])
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    game_texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(game_texts, game_texts + ".bak_next")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), game_texts)
    try:
        for part in sys.argv[3:] or ("level", "last", "month", "saved", "others", "mouse", "pause", "pause_saved", "saving"):
            T.restore(tour=True)
            L.put_file(CHL, [D.entry(*e) for e in D.SAVED] if part in ("saved", "pause_saved") else [])
            if part == "last":
                L.put_file(L.FILE, [L.level_entry(k, 3, 0) for k in range(48)])
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                print("--", part, flush=True)
                {"level": level, "last": last, "month": month, "saved": saved, "others": others, "mouse": mouse, "pause": pause, "pause_saved": pause_saved, "saving": saving}[part](g, out)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(game_texts + ".bak_next", game_texts)
        os.remove(game_texts + ".bak_next")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith(("daily-", "chal-", "level-", "month-")):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
