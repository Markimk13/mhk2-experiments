"""The tab "Level" of the challenges (1.14, issue #45) in a sandbox game: the 48 levels, the 24 of the month, those of the
month before. No keyboard, focus or mouse.
usage: challenge_levels.py <build dir> <out dir> [look] [keys] [open] [race] [saved] [month] [year] [all] [mouse] [old:<build dir>]     (German or English build)

look    pictures: a new player, a player in the middle, all done, a locked level, every level and the month (page by page).
keys    the way of the keys over the page; Q / E from every button; R / Entf; the pager and the list.
open    which levels are open, from the best times in the file, against challenge_levels_open(); "Alles freigeschaltet".
race    level 1 without a medal, then with bronze: level 2 opens, the one driven stays selected; the best time, its phantom and driver after
        a restart of the game; "Rennen wiederholen"; a level of the month and one of the month before.
saved   a level and an entry under Gespeicherte with the same seed and preset; a typed seed opens nothing; delete.
month   the levels of several months against Python, the change of the month with full files of two months, "Speichern".
year    the year's change while a race of December runs (its list moves on, the next one starts), then January's; a clock set back, a month
        skipped.
all     lv_all, lv_of, lv_name: the 96 of several months with seed, preset and name against Python.
old     levels1.dat and the phantoms of the build before 1.14-pre267 (50 levels in another order, 30 stretches), driven with that build.
mouse   clicks on a row, the pager, the list, the tabs.
"""
import math
import os
import shutil
import re
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_flow as F
import challenge_pics as X
import challenge_presets as S
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import gametexts
import ghostlib as G
import ghosttest as T
import pause_look as PL
import topspeed as TS



P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
TAB = P.CHL_ITEM_TAB0 + P.CH_TAB_LEVEL
FILE = os.path.join(T.GAME, P.STR_LV_FILE)
KEYS = P.CH_LEVEL_KEYS
LAB = {}
LAB_BUILD = []
LANG = F.LANG


def km(g, name, k=0):
    return i32(g, C.km_field(name, C.MOUSE_EXE) + 4 * k)


def medals_of(g, n):
    return list(g.read(C.km_field("km_lvmed", C.MOUSE_EXE), n))


def level_entry(k, medal, char=0, over=0.37):
    seed, preset = KEYS[k]
    return entry(0, seed, preset, 0, P.challenge_medals(seed, 0, preset)[medal - 1] - over, char)


def entry(day, seed, preset, slot, best, char=0):
    return struct.pack("<IIfiiiii", day, seed, best, slot, 0, 0, 0, char | P.challenge_seed_version(seed) << P.CHL_VER_SHIFT | preset + 1 << P.CHL_PRESET_SHIFT)


def put_file(path, entries):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"".join(entries))


def read_file(path):
    """[(day, seed, preset, slot, best, driver)]"""
    if not os.path.exists(path):
        return []
    data = open(path, "rb").read()
    out = []
    for at in range(0, len(data), P.CHL_ENTRY):
        day, seed, best, slot, _, _, _, c = struct.unpack_from("<IIfiiiii", data, at)
        out.append((day, seed, (c >> P.CHL_PRESET_SHIFT) - 1, slot, best, c & 0xFF))
    return out


def month_key(month, k):
    return P.challenge_month_seed(month, k), P.challenge_month_presets(month)[k]


def slot(month, k):
    return P.challenge_month_slot(month, k)


def month_file(month, k, offer=0):
    """The phantom of a level of a month; offer 1, 2: what a build before 1.14-pre296 had beside it."""
    return "month-%02d-%d.mhk2" % divmod_1(slot(month, k) + offer)


def divmod_1(n):
    return n // 3 + 1, n % 3 + 1


def set_day(g, day):
    """The game's ch_today gives this day from now on."""
    g.write(LAB["ch_today"], b"\xB8" + struct.pack("<I", day) + b"\xC3")


def day_of(y, m, d):
    import datetime
    return (datetime.date(y, m, d) - datetime.date(1601, 1, 1)).days


def enter(g, item=None, wait=0.35):
    press(g, C.sel(g) if item is None else item, wait=wait)


def open_level(g):
    TB.to_tab(g, P.CH_TAB_LEVEL)


def goto(g, n):
    """Level or stretch n (1..) by the keys: Enter on the tab, down, left / right and up / down on the rows."""
    if TB.where(g)[2] != P.CH_TAB_LEVEL:
        open_level(g)
    g.write(g.menu + 0x148, struct.pack("<i", km(g, "km_lvsel", km(g, "km_lvlist")) - km(g, "km_lvtop", km(g, "km_lvlist"))))
    time.sleep(0.1)
    for _ in range(60):
        cur = km(g, "km_lvsel", km(g, "km_lvlist")) + 1
        if cur == n:
            return True
        d = n - cur
        step = ("down" if d > 0 else "up") if (n - 1) // P.CHL_ROWS == (cur - 1) // P.CHL_ROWS else ("right" if d > 0 else "left")
        g.write(TB.C.NAV_INJ + 4 * ("up", "down").index(step), struct.pack("<f", 1.0)) if step in ("up", "down") else g.write(
            TB.O.MENU_INJ + 4 * TB.O.KEYS[step], struct.pack("<f", 1.0))
        time.sleep(0.15)
    return False


def to_list(g, month):
    """The list: False the levels, 1 this month, 2 the month before."""
    way = int(month) - km(g, "km_lvlist")
    for _ in range(abs(way)):
        g.write(g.menu + 0x148, struct.pack("<i", P.LV_ITEM_LIST))
        TB.key(g, "right" if way > 0 else "left")
    return km(g, "km_lvlist") == int(month)


def state(g):
    """(selected item, the level or stretch, seed, preset, CH_LEVEL)"""
    return C.sel(g), km(g, "km_lvsel", km(g, "km_lvlist")) + 1, g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), g.u32(P.CH_LEVEL)


def shot(g, out, name):
    time.sleep(0.35)
    g.shot(os.path.join(out, name + ".png"))


def texts(g):
    return [t for _, _, t in C.items(g, raw=True)]


def counts(g):
    """The medals in the head of the list on the screen: gold, silver, bronze."""
    want = re.sub(r"%d", r"(\\d+)", re.escape(C.untag(F.TEXT[P.TXT_LV_STATUS])))
    got = [m for _, y, t in C.items(g, raw=True) if round(y) == P.CH_Y_STATUS for m in [re.fullmatch(want, C.untag(t))] if m]
    return tuple(int(v) for v in got[0].groups()) if len(got) == 1 else None


def look(g, out, part):
    open_level(g)
    shot(g, out, part + "_tab")
    print("  ", [C.plain(t) for t in texts(g)])
    if part == "new":
        TB.key(g, "down")
        TB.key(g, "down")
        for _ in range(3):
            TB.key(g, "down")
        shot(g, out, "new_locked")
        check("a locked level: no 'Weiter', no 'Speichern'", [C.items(g, raw=True)[n][0] for n in (P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT)] == [0, 0])
        its = C.items(g, raw=True)
        why = C.plain(F.TEXT[P.TXT_LV_WHY]) % P.challenge_level_number(g.u32(P.CH_LEVEL) - 1)
        check("... and why, in the line of the medal times, with the level before", [C.plain(t) for _, y, t in its if round(y) == P.CH_Y_MEDALS] == [why], repr([(y, t) for _, y, t in its][-8:]))
        check("... 'Speichern' and 'Gesperrt' grey in their places", [C.untag(its[n][2]) for n in (P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT)] == [C.untag(F.TEXT[n]) for n in (P.TXT_CH_SAVE, P.TXT_LV_LOCKED_BUTTON)]
              and all(P.BUTTON_GREY in its[n][2] and round(its[n][1]) == P.CH_Y_BOTTOM for n in (P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT)), repr([its[n] for n in (P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT)]))
        goto(g, 48)
        shot(g, out, "new_locked_48")
    if part == "middle":
        for n in range(4, 49, 4):
            goto(g, n)
            shot(g, out, "middle_%02d" % n)
    to_list(g, True)
    shot(g, out, part + "_month")
    if part == "middle":
        for n in range(4, 25, 4):
            goto(g, n)
            shot(g, out, "month_%02d" % n)
    to_list(g, 2)
    shot(g, out, part + "_before")
    if part == "middle":
        goto(g, 7)
        shot(g, out, "before_07")
    to_list(g, False)


def keys(g, out):
    open_level(g)
    k = P
    first = km(g, "km_lvsel")                              # the next to do: 7 (six have a medal)
    check("the tab opens on the next level to do, in its group of eight", (first, C.sel(g), g.u32(k.CH_LEVEL), km(g, "km_lvtop")) == (6, TAB, 7, 0), repr(state(g)))
    seen = []
    for _ in range(3):
        TB.key(g, "down")
        seen.append(C.sel(g))
    check("down from the tab: the driver, the choice of the list, the level chosen", seen == [k.CHL_ITEM_DRIVER, k.LV_ITEM_LIST, 6] and state(g)[1] == 7, repr(seen))
    TB.key(g, "up")
    check("up: level 6 (not the first of the list)", state(g)[1] == 6 and state(g)[2:4] == KEYS[5], repr(state(g)))
    TB.key(g, "right")
    check("right on a row: eight on, the same row", state(g) == (5, 14) + KEYS[13] + (14,) and km(g, "km_lvtop") == 8, repr(state(g)))
    TB.key(g, "left")
    TB.key(g, "left")
    check("left twice: the first group, there it stops", state(g) == (5, 6) + KEYS[5] + (6,) and km(g, "km_lvtop") == 0, repr(state(g)))
    for _ in range(6):
        TB.key(g, "right")
    check("right six times: the last group, there it stops", state(g) == (5, 46) + KEYS[45] + (46,) and km(g, "km_lvtop") == 40, repr(state(g)))
    TB.key(g, "down")
    TB.key(g, "down")
    check("down twice: the last level", state(g)[:2] == (7, 48), repr(state(g)))
    TB.key(g, "down")
    check("down on the last, a locked level: 'Zurück'", C.sel(g) == k.CHL_ITEM_BACK, repr(state(g)))
    TB.key(g, "down")
    check("down from 'Zurück': the tab", C.sel(g) == TAB, repr(state(g)))
    TB.key(g, "down")
    old = g.u32(g.gp + 0x58)
    TB.key(g, "right")
    check("right on the driver: the next one, the same level", g.u32(g.gp + 0x58) != old and state(g)[1] == 48 and C.sel(g) == k.CHL_ITEM_DRIVER, repr(state(g)))
    TB.key(g, "up")
    TB.key(g, "up")
    check("up twice: the tab, 'Zurück'", C.sel(g) == k.CHL_ITEM_BACK, repr(state(g)))
    TB.key(g, "up")
    TB.key(g, "up")
    check("up twice: the button above it, the row", C.sel(g) == 7 and state(g)[1] == 48, repr(state(g)))
    TB.key(g, "right")
    check("right in the last group: nothing", state(g)[:2] == (7, 48), repr(state(g)))
    goto(g, 8)
    TB.key(g, "down")
    check("down on level 8, the last row shown: out of the list, the level stays", C.sel(g) == k.CHL_ITEM_BACK and state(g)[1] == 8, repr(state(g)))
    goto(g, 9)
    TB.key(g, "up")
    check("up on level 9, the first row shown: the choice of the list, the level stays", C.sel(g) == k.LV_ITEM_LIST and state(g)[1] == 9, repr(state(g)))
    TB.key(g, "down")
    check("down again: level 9", state(g)[:2] == (0, 9), repr(state(g)))
    goto(g, 1)
    seen = []
    for _ in range(3):
        TB.key(g, "up")
        seen.append(C.sel(g))
    check("up from the first level: the choice of the list, the driver, the tab", seen == [k.LV_ITEM_LIST, k.CHL_ITEM_DRIVER, TAB], repr(seen))
    goto(g, 1)
    enter(g)
    check("Enter on a row: 'Weiter'", C.sel(g) == k.CHL_ITEM_NEXT and state(g)[1] == 1, repr(state(g)))
    # the pager and the list
    g.write(g.menu + 0x148, struct.pack("<i", k.LV_ITEM_PAGER))
    TB.key(g, "right")
    check("the pager: eight on, it keeps the selection", (C.sel(g), state(g)[1]) == (k.LV_ITEM_PAGER, 9), repr(state(g)))
    TB.key(g, "left")
    check("... and back", (C.sel(g), state(g)[1]) == (k.LV_ITEM_PAGER, 1), repr(state(g)))
    check("the list: the month", to_list(g, True) and C.sel(g) == k.LV_ITEM_LIST and state(g)[4] == km(g, "km_lvmonth") << 8 | 1, repr(state(g)))
    now = km(g, "km_lvmonth")
    TB.key(g, "right")
    check("right: the month before", (km(g, "km_lvlist"), km(g, "km_lvmonth"), C.sel(g)) == (2, now - 1, k.LV_ITEM_LIST) and state(g)[1:] == (1,) + month_key(now - 1, 0) + (now - 1 << 8 | 1,), repr(state(g)))
    TB.key(g, "right")
    check("right again: nothing, the last list", (km(g, "km_lvlist"), km(g, "km_lvmonth")) == (2, now - 1), repr(state(g)))
    TB.key(g, "left")
    TB.key(g, "left")
    TB.key(g, "left")
    check("left three times: the levels, there it stops", km(g, "km_lvlist") == 0 and state(g)[4] < 256, repr(state(g)))
    TB.key(g, "right")
    TB.key(g, "right")
    TB.key(g, "left")
    check("left: this month", (km(g, "km_lvlist"), km(g, "km_lvmonth")) == (1, now), repr(state(g)))
    TB.key(g, "down")
    TB.key(g, "down")
    check("down twice: stretch 2", state(g)[1] == 2, repr(state(g)))
    seed, preset = month_key(now, 1)
    check("... with its one preset, grey, no other to choose", state(g)[2:4] == (seed, preset) and [(typ, C.untag(t), P.CH_TAB_GREY in t) for typ, y, t in C.items(g, raw=True) if round(y) == k.CH_Y_PRESET]
          == [(0, C.untag(F.TEXT[k.TXT_CH_ROW0] % S.preset_name(LAB_BUILD[0], preset)), True)], repr([(typ, t) for typ, y, t in C.items(g, raw=True) if round(y) == k.CH_Y_PRESET]))
    enter(g)
    check("Enter on a row of the month: 'Weiter'", C.sel(g) == k.CHL_ITEM_NEXT and state(g)[1] == 2, repr(state(g)))
    goto(g, 1)
    seen = []
    for _ in range(3):
        TB.key(g, "up")
        seen.append(C.sel(g))
    check("up from the month's first level: the choice of the list, the driver, the tab", seen == [k.LV_ITEM_LIST, k.CHL_ITEM_DRIVER, TAB], repr(seen))
    seen = []
    for _ in range(3):
        TB.key(g, "down")
        seen.append(C.sel(g))
    check("... and down again", seen == [k.CHL_ITEM_DRIVER, k.LV_ITEM_LIST, 0], repr(seen))
    TB.key(g, "down")
    g.write(g.menu + 0x148, struct.pack("<i", k.CHL_ITEM_DRIVER))
    TB.real_press(g, 0x0D, 0.5)                             # (the row and the page both read it)
    check("Enter on the driver: as down, the choice of the list", C.sel(g) == k.LV_ITEM_LIST and state(g)[2:4] == (seed, preset), repr(state(g)))
    # R and Entf
    g.write(g.menu + 0x148, struct.pack("<i", k.CHL_ITEM_DRIVER))
    seen = set()
    for _ in range(8):
        TB.tap(g, 1 << 10)
        seen.add(g.u32(g.gp + 0x58))
    check("R on the driver: random ones, the same challenge", len(seen) > 1 and state(g)[2:4] == (seed, preset), repr(seen))
    g.write(g.menu + 0x148, struct.pack("<i", km(g, "km_lvsel", 1) - km(g, "km_lvtop", 1)))
    time.sleep(0.1)
    before = state(g)
    TB.tap(g, 1 << 10)
    check("R on a row: nothing", state(g)[1:] == before[1:], repr(state(g)))
    # the seed: "Seed eingeben" and back
    press(g, k.CHL_ITEM_SEED, wait=0.5)
    check("'Seed eingeben' opens its page", g.menu_state() == k.PAGE_NAME)
    press(g, 0, key=0, wait=0.5)
    check("back: the same stretch, 'Seed eingeben' selected", g.menu_state() == k.PAGE_LV and state(g)[0] == k.CHL_ITEM_SEED and state(g)[1:] == before[1:], repr((before, state(g))))
    X.type_seed(g, 341720)
    check("a seed: Zufall with it, no level", TB.where(g) == (k.PAGE_CH, k.CH_ITEM_NEXT, k.CH_TAB_RANDOM, 0, 341720) and g.u32(k.CH_LEVEL) == 0, repr(TB.where(g)))
    for tab in (k.CH_TAB_DAILY, k.CH_TAB_LIST):
        open_level(g)
        TB.to_tab(g, tab)
        check("tab %d: no level drawn" % tab, g.u32(k.CH_LEVEL) == 0)
    open_level(g)
    check("back on Level: the month's list again", km(g, "km_lvlist") == 1, repr(state(g)))
    to_list(g, False)
    press(g, k.CHL_ITEM_BACK, wait=0.5)
    check("'Zurück': page 4, the challenge off", (g.menu_state(), i32(g, k.CH_ACTIVE), g.u32(k.CH_LEVEL)) == (k.PAGE_MODE, 0, 0), "%02X" % g.menu_state())


def opened(g, out):
    """The files are set while the game runs: the page reads them each time it opens."""
    import random
    rnd = random.Random(45)
    cases = [[], [1], [2], [1, 2, 3], [1, 2, 4], [5], list(range(1, 48)), list(range(1, 49)), [48]] + [sorted(rnd.sample(range(1, 49), n)) for n in (5, 12, 25, 40)]
    for case in cases:
        have = {n: rnd.randint(1, 3) for n in case}
        rows = [level_entry(n - 1, have[n], n % 7) for n in case]
        none = [n for n in range(1, 49) if n not in have and rnd.random() < 0.3]
        rows += [entry(0, *KEYS[n - 1], 0, P.challenge_medals(KEYS[n - 1][0], 0, KEYS[n - 1][1])[2] + 1, 0) for n in none]      # slower than bronze
        rnd.shuffle(rows)
        put_file(FILE, rows)
        for free in (False, True):
            g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC if free else 0))
            TB.to_tab(g, P.CH_TAB_DAILY)
            open_level(g)
            want = [4 - have[n] if n in have else 0 for n in range(1, 49)]
            is_open = P.challenge_levels_open(want, free)
            got = medals_of(g, 48)
            nxt = next((k for k in range(48) if is_open[k] and not want[k]), 0)
            cnt = [km(g, "km_lvcnt", k) for k in range(4)]
            check("%s medals%s: open, medals, the next one" % (case if len(case) < 9 else "%d.." % len(case), ", all free" if free else ""),
                  got == [m if o else P.LV_LOCKED for m, o in zip(want, is_open)] and km(g, "km_lvsel") == nxt
                  and cnt == [len(case)] + [want.count(k) for k in (1, 2, 3)], "%r, next %d want %d, %r" % (got, km(g, "km_lvsel"), nxt, cnt))
    g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", 0))


def start(g, item=None):
    n0 = g.init_count()
    press(g, P.CHL_ITEM_NEXT if item is None else item, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 60:
        time.sleep(0.2)
    return g.init_count() != n0 and T.wait_racing(g)


def hold(g, after):
    """The kart stands still until `after` seconds of the race. Once it rolls on a slope, its body in the physics is put back to its place and stopped
    all the time (the car's own velocity is only a copy: on level 1 the kart rolled 37 m back and to and fro, and sometimes off the road)."""
    cm, car = g.u32(0x5E8520), g.car()
    vec = lambda a: struct.unpack("<3f", g.read(a, 12))
    t0, place, vel = time.time(), None, None
    while f32(g, cm + 0x20) <= after and time.time() - t0 < after + 60:
        if vel is None and math.hypot(*vec(car + P.CAR_VELOCITY)[::2]) > 1.0:
            place = TS.find_pos(g.h, g.u32(g.u32(g.u32(car + 0x44) + 0x10) + 4), vec(car + 0x10))
            x, _, z = vec(place)
            vel = TS.find_vel(g.h, place, vec(car + P.CAR_VELOCITY))
        if vel is not None:
            for a, x_, z_ in ((place, x, z), (vel, 0.0, 0.0)):
                g.write(a, struct.pack("<f", x_))
                g.write(a + 8, struct.pack("<f", z_))
        time.sleep(0.005)


def drive(g, name, after):
    """Finishes the shortened stretch after `after` seconds of its time."""
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    hold(g, after)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    ok, _ = F.finish_state(g)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    check("%s: finished" % name, ok)


def phantom_file(name):
    p = os.path.join(T.PH, name)
    return os.path.exists(p) and os.path.getsize(p) > 100


def race(g, out, again):
    open_level(g)
    seed, preset = KEYS[0]
    med = P.challenge_medals(seed, 0, preset)
    print("  level 1: seed %d, preset %d, medals %s" % (seed, preset, ["%.2f" % m for m in med]))
    if again:                                        # the game was restarted: the bronze of the first run is there
        check("after a restart: level 2 is the next one, level 1 has its bronze", (km(g, "km_lvsel"), medals_of(g, 3)) == (1, [1, 0, 4]), repr((state(g), medals_of(g, 3))))
        goto(g, 1)
        check("... with its time and its driver", abs(f32(g, P.CH_BEST) - again[4]) < 1e-3 and g.u32(P.CH_BESTCHAR) == again[5], repr((f32(g, P.CH_BEST), g.u32(P.CH_BESTCHAR), again)))
        F.put_pick(g, 14, 1)
        start(g)
        check("... its phantom drives, with its driver", S.ghost(g)[:2] == (True, again[5]) and phantom_file("level-%d-%d.mhk2" % (seed, preset)), repr(S.ghost(g)))
        g.shot(os.path.join(out, "race_phantom.png"))
        drive(g, "level 1 again, gold", 0.0)
        g.select(0)
        time.sleep(0.8)
        F.leave(g)
        check("gold on a level that had bronze: it stays selected", state(g)[1] == 1 and medals_of(g, 1) == [3], repr((state(g), medals_of(g, 2))))
        shot(g, out, "race_gold")
        # a level of the month
        to_list(g, True)
        goto(g, 3)
        old = state(g)
        start(g)
        first = S.ghost(g)[0]
        menu, page = PL.pause(g)
        pt = [C.plain(t) for _, t in PL.items(g, menu)]
        check("... the pause page has its name", any(P.level_name(LANG[0], old[-1]) in t for t in pt), repr(pt))
        shot(g, out, "race_month_pause")
        press_continue(g, menu, 4 if page == 0x0B else 3)
        T.wait_racing(g)
        drive(g, "stretch 3 of the month", 0.0)
        g.select(0)
        time.sleep(0.8)
        F.leave(g)
        start(g)
        check("... no phantom in the first race of a stretch, its own in the next", not first and S.ghost(g)[:1] == (True,), repr((first, S.ghost(g))))
        drive(g, "stretch 3 again", 0.0)
        g.select(0)
        time.sleep(0.8)
        F.leave(g)
        check("a level of the month: back on it", state(g)[1:] == old[1:] and medals_of(g, 4) == [0, 0, 3, 0], repr((old, state(g), medals_of(g, 9))))
        shot(g, out, "race_month")
        month = km(g, "km_lvmonth")
        have = [e for e in read_file(FILE) if e[0]]
        check("... its entry and its phantom", len(have) == 1 and have[0][:4] == (P.LV_MONTH_BIT | month,) + month_key(month, 2) + (slot(month, 2),) and phantom_file(month_file(month, 2)), repr(have))
        # the same of the month before
        to_list(g, 2)
        goto(g, 3)
        old = state(g)
        check("level 3 of the month before, no time yet", old[2:] == month_key(month - 1, 2) + (month - 1 << 8 | 3,) and f32(g, P.CH_BEST) == 0, repr(old))
        start(g)
        first = S.ghost(g)[0]
        menu, page = PL.pause(g)
        pt = [C.plain(t) for _, t in PL.items(g, menu)]
        check("... the pause page has its name", any(P.level_name(LANG[0], month - 1 << 8 | 3) in t for t in pt), repr(pt))
        shot(g, out, "race_before_pause")
        press_continue(g, menu, 4 if page == 0x0B else 3)
        T.wait_racing(g)
        drive(g, "level 3 of the month before", 0.0)
        g.select(0)
        time.sleep(0.8)
        F.leave(g)
        check("... back on it, its medal", state(g)[1:] == old[1:] and km(g, "km_lvlist") == 2 and medals_of(g, 4) == [0, 0, 3, 0], repr((old, state(g), medals_of(g, 9))))
        shot(g, out, "race_before")
        start(g)
        check("... its phantom in the next race", not first and S.ghost(g)[0], repr(S.ghost(g)))
        menu, page = PL.pause(g)
        shot(g, out, "race_before_pause2")
        press_continue(g, menu, 4 if page == 0x0B else 3)
        T.wait_racing(g)
        drive(g, "again", 0.0)
        g.select(0)
        time.sleep(0.8)
        F.leave(g)
        rows = [e for e in read_file(FILE) if e[0]]
        check("... an entry and a phantom of its own, the one of this month unchanged", len(rows) == 2 and rows[0] == have[0] and rows[1][:4] == (P.LV_MONTH_BIT | month - 1,) + month_key(month - 1, 2) + (slot(month - 1, 2),)
              and phantom_file(month_file(month - 1, 2)), repr(rows))
        to_list(g, 1)
        check("... this month's list as before", medals_of(g, 4) == [0, 0, 3, 0], repr(medals_of(g, 9)))
        return
    F.put_pick(g, 14, 4)
    open_level(g)
    check("a new player: level 1, the others locked", medals_of(g, 48) == [0] + [4] * 47, repr(medals_of(g, 5)))
    check("level 1 starts", start(g, P.CHL_ITEM_NEXT))
    menu, page = PL.pause(g)
    pt = [C.plain(t) for _, t in PL.items(g, menu)]
    check("the pause page names the level", any(P.level_name(LANG[0], 1) in t for t in pt), repr(pt))
    shot(g, out, "race_pause")
    press_continue(g, menu, 4 if page == 0x0B else 3)
    check("the race goes on", T.wait_racing(g))
    drive(g, "slower than bronze (%.2f s)" % med[2], med[2] + 0.5)
    g.select(0)
    time.sleep(0.8)
    g.shot(os.path.join(out, "race_nomedal.png"))
    F.leave(g)
    check("no medal: the same level, level 2 stays locked", state(g)[1] == 1 and medals_of(g, 2) == [0, 4] and f32(g, P.CH_BEST) > med[2], repr((state(g), medals_of(g, 3), f32(g, P.CH_BEST))))
    shot(g, out, "race_nomedal_back")
    start(g)
    drive(g, "bronze", (med[1] + med[2]) / 2 - 1.9)            # (the way itself takes 1.9 s, silver to bronze are 3.1 s)
    got = f32(g, P.CH_BEST)
    print("   best %.3f" % got)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    check("bronze: level 2 is open, the row of level 1 selected", medals_of(g, 3) == [1, 0, 4] and state(g) == (0, 1) + KEYS[0] + (1,), repr((state(g), medals_of(g, 3))))
    shot(g, out, "race_bronze_back")
    return read_file(FILE)[0]


def press_continue(g, menu, item):
    """"Rennen fortsetzen", two above the way out."""
    stub = b"\xE8" + struct.pack("<i", 0x00593A40 - 0x00414BC0 - 5)
    old = g.read(0x00414BC0, 5)
    g.write(0x00414BC0, stub)
    g.write(menu + 0x148, struct.pack("<i", item))
    g.write(G.NAME_INJ, struct.pack("<f", 1.0))
    time.sleep(1.0)
    g.write(0x00414BC0, old)


def saved(g, out):
    """The same challenge as a level and under Gespeicherte."""
    CHL = os.path.join(T.GAME, P.STR_CHL_FILE)
    ph = lambda name, src: shutil.copyfile(os.path.join(T.PH, src), os.path.join(T.PH, name))
    any_ph = next(f for f in os.listdir(T.PH) if f.endswith(".mhk2") and os.path.getsize(os.path.join(T.PH, f)) > 1000)
    times = lambda k: P.challenge_medals(KEYS[k][0], 0, KEYS[k][1])
    name = lambda k, kind: "%s-%d-%d.mhk2" % (kind, KEYS[k][0], KEYS[k][1])
    chl = lambda k, best, char=5: entry(0, *KEYS[k], KEYS[k][0] // P.CH_TRACK_SEEDS - 1, best, char)
    # level 1: bronze, saved with gold; level 2: open then, saved with silver; level 5: locked, saved with gold
    put_file(FILE, [level_entry(0, 3, 1)])
    put_file(CHL, [chl(0, times(0)[0] - 1), chl(1, times(1)[1] - 0.1), chl(4, times(4)[0] - 1)])
    for k in (0, 1, 4):
        ph(name(k, "chal"), any_ph)
    TB.to_tab(g, P.CH_TAB_DAILY)
    open_level(g)
    check("the saved times count for the open levels, not for a locked one", medals_of(g, 6) == [3, 2, 0, 4, 4, 4], repr(medals_of(g, 6)))
    have = {e[1:3]: e for e in read_file(FILE)}
    check("... they are in the levels' file now", {k: round(e[4], 2) for k, e in have.items()} == {KEYS[0]: round(times(0)[0] - 1, 2), KEYS[1]: round(times(1)[1] - 0.1, 2)}, repr(have))
    check("... with driver and phantom", have[KEYS[0]][5] == 5 and phantom_file(name(0, "level")) and phantom_file(name(1, "level")))
    goto(g, 5)
    check("the locked level shows no time", f32(g, P.CH_BEST) == 0.0, repr(f32(g, P.CH_BEST)))
    shot(g, out, "saved_locked")
    # deleted under Gespeicherte: the level keeps its time
    TB.to_tab(g, P.CH_TAB_LIST)
    n = g.u32(P.CHL_COUNT)
    for _ in range(n):
        press(g, P.CHL_ITEM_DELETE, wait=0.5)
        press(g, 0 if P.CONF_ITEM_NO else 1, wait=0.6)
    check("the saved entries are deleted", not read_file(CHL), repr(read_file(CHL)))
    open_level(g)
    check("the levels keep their medals", medals_of(g, 6) == [3, 2, 0, 4, 4, 4], repr(medals_of(g, 6)))
    # the same challenge by its seed on Zufall: the level's time
    F.put_pick(g, KEYS[0][1], 2)
    g.write(g.gp + P.CH_MODE, struct.pack("<I", 0))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    X.type_seed(g, KEYS[0][0])
    check("its seed on Zufall: the same best time", abs(f32(g, P.CH_BEST) - times(0)[0] + 1) < 0.01 and g.u32(P.CH_LEVEL) == 0, repr(f32(g, P.CH_BEST)))
    # a typed seed of a locked level: a race with gold opens nothing
    F.put_pick(g, KEYS[9][1], 2)
    X.type_seed(g, KEYS[9][0])
    start(g, P.CH_ITEM_NEXT)
    drive(g, "level 10 by its seed", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    check("back on Zufall with the best time", TB.where(g)[2] == P.CH_TAB_RANDOM and 0 < f32(g, P.CH_BEST) < times(9)[0], repr(TB.where(g)))
    open_level(g)
    check("the level stays locked", medals_of(g, 12)[9:] == [4, 4, 4] and len(read_file(FILE)) == 2, repr(medals_of(g, 12)))
    # a level saved: an entry with its time and its phantom, the level the same
    goto(g, 1)
    press(g, P.CHL_ITEM_DELETE, wait=0.6)
    e = read_file(CHL)
    check("'Speichern' on level 1: its entry with time and phantom", len(e) == 1 and e[0][1:3] == KEYS[0] and abs(e[0][4] - times(0)[0] + 1) < 0.01 and phantom_file(name(0, "chal")), repr(e))
    check("... the page says so, grey and still selected", C.items(g, raw=True)[P.CHL_ITEM_DELETE][2] == C.plain(F.TEXT[P.TXT_CH_SAVED]) and C.sel(g) == P.CHL_ITEM_DELETE, repr(state(g)))
    shot(g, out, "saved_level")


def month(g, out):
    CHL = os.path.join(T.GAME, P.STR_CHL_FILE)
    for y, m, d in ((2026, 12, 24), (2026, 12, 31), (2027, 1, 1), (2027, 2, 28), (2028, 2, 29), (2031, 7, 15)):
        day = day_of(y, m, d)
        no = P.challenge_month(day)
        set_day(g, day)
        TB.to_tab(g, P.CH_TAB_DAILY)
        open_level(g)
        to_list(g, True)
        time.sleep(0.2)
        raw = struct.unpack("<24I", g.read(C.km_field("km_lvkey", C.MOUSE_EXE), 96))
        got = [(v & (1 << P.LV_KEY_SHIFT) - 1, v >> P.LV_KEY_SHIFT) for v in raw]
        check("%d-%02d-%02d: 24 levels and their presets as in Python" % (y, m, d), got == [month_key(no, k) for k in range(24)] and km(g, "km_lvmonth") == no, repr(got[:4]))
        check("... the medals in its head", counts(g) == (0, 0, 0), repr(counts(g)))
        to_list(g, 2)
        time.sleep(0.2)
        raw = struct.unpack("<24I", g.read(C.km_field("km_lvkey", C.MOUSE_EXE), 96))
        line = [C.plain(t) for t in texts(g)]
        check("... those of the month before", [(v & (1 << P.LV_KEY_SHIFT) - 1, v >> P.LV_KEY_SHIFT) for v in raw] == [month_key(no - 1, k) for k in range(24)]
              and km(g, "km_lvmonth") == no - 1 and any("%d/%d" % ((no - 1) % 12 + 1, (no - 1) // 12) in t for t in line), repr(line[-14:]))
    # full files of November and December 2026, then January
    dec, jan = P.challenge_month(day_of(2026, 12, 24)), P.challenge_month(day_of(2027, 1, 1))
    rows = full(dec) + full(dec - 1)
    put_file(FILE, [level_entry(0, 3, 1)] + rows)
    n_files = len([f for f in os.listdir(T.PH) if f.startswith("month-")])
    check("144 phantoms of two months", n_files == 144, str(n_files))
    for y, m, want in ((2026, 12, (3, 3)), (2027, 1, (0, 3)), (2027, 2, (0, 0))):
        set_day(g, day_of(y, m, 3))
        TB.to_tab(g, P.CH_TAB_DAILY)
        open_level(g)
        for which in (1, 2):
            to_list(g, which)
            medal = want[which - 1]
            check("%d-%02d, list %d: %s" % (y, m, which, "all gold" if medal else "no time shown"), medals_of(g, 24) == [medal] * 24 and counts(g) == (24 if medal else 0, 0, 0), repr((medals_of(g, 24)[:9], counts(g))))
            goto(g, 4)
            check("... level 4: %s" % ("time and driver" if medal else "nor a phantom"), (f32(g, P.CH_BEST) > 0 and g.u32(P.CH_BESTCHAR) == 0 and km(g, "km_lvsrc") != 0) if medal
                  else (f32(g, P.CH_BEST), km(g, "km_lvsrc")) == (0, 0), repr(f32(g, P.CH_BEST)))
            shot(g, out, "month_%d_%02d_list%d" % (y, m, which))
    # January, level 1: its race writes over November's only
    set_day(g, day_of(2027, 1, 3))
    TB.to_tab(g, P.CH_TAB_DAILY)
    open_level(g)
    to_list(g, 1)
    goto(g, 1)
    size, before = os.path.getsize(FILE), read_file(FILE)
    start(g)
    drive(g, "January, level 1", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    rows = read_file(FILE)
    at = P.challenge_month_entry(before, jan, 0)
    now = [e for e in rows if e[0] == P.LV_MONTH_BIT | jan]
    check("its entry took the place of November's with the same number, nothing else changed", len(now) == 1 and now[0][1:4] == month_key(jan, 0) + (0,) and rows[at] == now[0] and before[at][0] == P.LV_MONTH_BIT | dec - 1
          and rows[:at] + rows[at + 1:] == before[:at] + before[at + 1:] and os.path.getsize(FILE) == size, repr(now))
    check("no more files than before", len([f for f in os.listdir(T.PH) if f.startswith("month-")]) == n_files)
    press(g, P.CHL_ITEM_DELETE, wait=0.6)
    e = read_file(CHL)
    seed, preset = month_key(jan, 0)
    check("'Speichern': under Gespeicherte with time and phantom", [x[1:3] for x in e][-1:] == [(seed, preset)] and abs(e[-1][4] - now[0][4]) < 1e-3 and phantom_file("chal-%d-%d.mhk2" % (seed, preset)), repr(e))
    set_day(g, day_of(2027, 3, 1))
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.key(g, "down")
    check("in March: the saved one still has its time", g.u32(P.CH_SEED0) == seed and abs(f32(g, P.CH_BEST) - now[0][4]) < 1e-3, repr((g.u32(P.CH_SEED0), f32(g, P.CH_BEST))))


def full(no):
    """The entries of a month, all gold, with their phantom files, also those of the second and third offer that a level had before 1.14-pre296: nothing shows or counts them."""
    any_ph = next(f for f in os.listdir(T.PH) if f.endswith(".mhk2") and os.path.getsize(os.path.join(T.PH, f)) > 1000)
    rows = []
    for k in range(24):
        for o in range(3):
            s, p = month_key(no, k)
            p = (p + o) % P.CH_N_PRESETS
            rows.append(entry(P.LV_MONTH_BIT | no, s, p, slot(no, k) + o, P.challenge_medals(s, 0, p)[0] - 1, o))
            if any_ph != month_file(no, k, o):
                shutil.copyfile(os.path.join(T.PH, any_ph), os.path.join(T.PH, month_file(no, k, o)))
    return rows


def year(g, out):
    """December's race ends in January."""
    dec = P.challenge_month(day_of(2026, 12, 31))
    set_day(g, day_of(2026, 12, 31))
    open_level(g)
    to_list(g, 1)
    goto(g, 5)
    start(g)
    set_day(g, day_of(2027, 1, 1))
    drive(g, "December's level 5 over the year's end", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    check("back: the same level in the list of the month before, its medal", (km(g, "km_lvlist"), km(g, "km_lvmonth")) == (2, dec) and state(g)[1:] == (5,) + month_key(dec, 4) + (dec << 8 | 5,)
          and medals_of(g, 24)[4] == 3 and f32(g, P.CH_BEST) > 0, repr((state(g), medals_of(g, 20))))
    line = [C.plain(t) for t in texts(g)]
    check("... the page: 12/2026, one gold", any("12/2026" in t for t in line) and counts(g) == (1, 0, 0), repr(line[-14:]))
    shot(g, out, "year_dec")
    # the page stands open while the month changes: the race is still December's
    set_day(g, day_of(2026, 12, 31))
    to_list(g, 0)
    to_list(g, 1)
    goto(g, 6)
    set_day(g, day_of(2027, 1, 1))
    start(g)
    check("the page from before midnight starts what it shows", g.u32(P.CH_LEVEL) == dec << 8 | 6, hex(g.u32(P.CH_LEVEL)))
    drive(g, "December's level 6", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    check("back: December's list, level 6", (km(g, "km_lvlist"), km(g, "km_lvmonth"), state(g)[1]) == (2, dec, 6), repr(state(g)))
    to_list(g, 0)
    to_list(g, 1)
    check("January's list: no times", km(g, "km_lvmonth") == dec + 1 and medals_of(g, 24) == [0] * 24, repr(medals_of(g, 20)))
    goto(g, 5)
    start(g)
    drive(g, "January's level 5", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    rows = read_file(FILE)
    check("three entries, each with its month and phantom", [r[:4] for r in rows] == [(P.LV_MONTH_BIT | m,) + month_key(m, k) + (slot(m, k),) for m, k in ((dec, 4), (dec, 5), (dec + 1, 4))]
          and all(phantom_file(month_file(m, k)) for m, k in ((dec, 4), (dec, 5), (dec + 1, 4))), repr(rows))
    # a race of the month before that is gone when it ends
    to_list(g, 2)
    goto(g, 7)
    start(g)
    set_day(g, day_of(2027, 2, 1))
    drive(g, "December's level 7 into February", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    check("December is gone: this month's first level", (km(g, "km_lvlist"), km(g, "km_lvmonth")) == (1, dec + 2) and state(g)[1:4] == (1,) + month_key(dec + 2, 0) and medals_of(g, 24) == [0] * 24, repr(state(g)))
    # the clock back in December, then a month skipped
    for (y, m), want in (((2026, 12), ([4, 5, 6], [])), ((2027, 1), ([4], [4, 5, 6])), ((2027, 3), ([], [])), ((2027, 2), ([], [4])), ((2027, 1), ([4], [4, 5, 6]))):
        set_day(g, day_of(y, m, 9))
        TB.to_tab(g, P.CH_TAB_DAILY)
        open_level(g)
        got = []
        for which in (1, 2):
            to_list(g, which)
            got.append([k for k in range(24) if medals_of(g, 24)[k]])
        check("the clock at %d-%02d: the times of its two months" % (y, m), tuple(got) == want, repr(got))


def every(g, out):
    """lv_all, lv_of and lv_name, called in the game."""
    import hidden_rows as H
    call = lambda at, to: b"\xE8" + struct.pack("<i", to - at - 5)

    def run(n, *after):
        """eax = n, then the routines named, their eax ("edx": edx) returned."""
        code = b"\x55\x53" + call(H.STUBS + 2, LAB["tune_base"]) + b"\xB8" + struct.pack("<I", n)
        for name in after:
            code += b"\x8B\xC2" if name == "edx" else call(H.STUBS + len(code), LAB[name])
        g.write(H.STUBS, code + b"\x5B\x5D\xC3")
        return g.r.call(H.STUBS)
    old = g.read(H.STUBS, 64)
    for y, m in ((2026, 12), (2027, 1), (2031, 7)):
        set_day(g, day_of(y, m, 15))
        no = P.challenge_month(day_of(y, m, 15))
        ids = [run(n, "lv_all") for n in range(P.LV_ALL)]
        check("%d-%02d: the ids of all 96" % (y, m), ids == [P.challenge_level_id(n, no) for n in range(1, P.LV_ALL + 1)], repr(ids[46:52]))
        check("... their seeds and presets", [(run(i, "lv_of"), run(i, "lv_of", "edx")) for i in ids] == list(map(P.challenge_level_of, ids)))
        names = [g.read(run(i, "lv_name"), 40).split(b"\0")[0].decode("cp1252") for i in ids]
        check("... their names", names == [P.level_name(LANG[0], i) for i in ids], repr((names[0], names[48], names[95])))
    g.write(H.STUBS, old)


def old_drive(g, out):
    """In the build before: level 1 with bronze, 2 with gold, all open: level 12 (now gone) and 29, then a level of the month. Its fields lie
    elsewhere, so only fixed addresses are read. Returns what was driven: [(CH_LEVEL, seed, preset, driver)]."""
    done = []

    def run(name, after):
        done.append((g.u32(P.CH_LEVEL), g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), g.u32(g.gp + 0x58)))
        start(g)
        drive(g, name, after)
        g.select(0)
        time.sleep(0.8)
        F.leave(g)

    def move(n):
        TB.to_tab(g, P.CH_TAB_DAILY)
        open_level(g)
        TB.key(g, "down")
        TB.key(g, "down")
        for _ in range(80):
            d = n - (g.u32(P.CH_LEVEL) & 255)
            if not d:
                break
            TB.key(g, ("right" if d > 0 else "left") if abs(d) >= 4 else "down" if d > 0 else "up")
        check("the build before: number %d" % n, g.u32(P.CH_LEVEL) & 255 == n)
    F.put_pick(g, 14, 4)
    open_level(g)
    run("the build before, level 1", P.challenge_medals(g.u32(P.CH_SEED0), 0, i32(g, P.CH_PRESET))[1] + 0.3)
    g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC))
    for n in (2, 12, 29):
        move(n)
        run("the build before, level %d" % n, 0.0)
    g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", 0))
    g.write(g.menu + 0x148, struct.pack("<i", P.LV_ITEM_LIST))
    TB.key(g, "right")
    for n in (3, 11):
        move(n)
        run("the build before, stretch %d" % n, 0.0)
    return done


def old_new(g, out, done):
    """The same folder with the new build."""
    rows = read_file(FILE)
    check("the file of the build before: %d entries" % len(done), [r[1:3] for r in rows] == [d[1:3] for d in done] and [bool(r[0]) for r in rows] == [d[0] > 255 for d in done], repr(rows))
    files = {f: os.path.getsize(os.path.join(T.PH, f)) for f in os.listdir(T.PH) if f.startswith(("level-", "month-"))}
    print("  ", sorted(files))
    open_level(g)
    medals = medals_of(g, 48)
    at = {KEYS.index(r[1:3]): (1 if r[1:3] == done[0][1:3] else 3) for r in rows if r[1:3] in KEYS}
    want = [at.get(k, 0 if o else 4) for k, o in enumerate(P.challenge_levels_open([at.get(k, 0) for k in range(48)]))]
    check("the levels keep their medals in their new places %s" % sorted(k + 1 for k in at), medals == want and len(at) == 2, repr(medals))
    shot(g, out, "old_levels")
    for k in at:
        goto(g, k + 1)
        r = next(r for r in rows if r[1:3] == KEYS[k])
        check("level %d: its time and driver" % (k + 1), abs(f32(g, P.CH_BEST) - r[4]) < 1e-3 and g.u32(P.CH_BESTCHAR) == r[5], repr((f32(g, P.CH_BEST), r)))
    F.put_pick(g, 14, 1)
    start(g)
    check("... its phantom with its driver", S.ghost(g)[:2] == (True, done[0][3]), repr(S.ghost(g)))
    drive(g, "again", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    for which in (1, 2):
        to_list(g, which)
        check("list %d: nothing of the old stretches" % which, medals_of(g, 24) == [0] * 24 and struct.unpack("<24I", g.read(C.km_field("km_lvbest", C.MOUSE_EXE), 96)) == (0,) * 24, repr(medals_of(g, 24)))
        for n in (3, 11):
            goto(g, n)
            check("... number %d: no time, no phantom" % n, (f32(g, P.CH_BEST), km(g, "km_lvsrc")) == (0, 0), repr(f32(g, P.CH_BEST)))
    shot(g, out, "old_month")
    # the two levels that are gone keep their times: by their seed on Zufall
    g.write(g.gp + P.CH_MODE, struct.pack("<I", 0))
    for r in (r for r in rows if not r[0] and r[1:3] not in KEYS):
        F.put_pick(g, r[2], 1)
        TB.to_tab(g, P.CH_TAB_RANDOM)
        X.type_seed(g, r[1])
        check("a level that is gone, %d by its seed: its time" % r[1], abs(f32(g, P.CH_BEST) - r[4]) < 1e-3 and km(g, "km_lvsrc") != 0, repr(f32(g, P.CH_BEST)))
    # a race of this month beside the old entries
    before = read_file(FILE)
    open_level(g)
    to_list(g, 1)
    no = km(g, "km_lvmonth")
    goto(g, 3)
    start(g)
    drive(g, "this month's level 3", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    after, at = read_file(FILE), P.challenge_month_entry(before, no, 2)
    row = (P.LV_MONTH_BIT | no,) + month_key(no, 2) + (slot(no, 2),)
    check("its entry by the rule of the file, the others unchanged", (after[-1][:4] == row and after[:-1] == before) if at is None else (after[at][:4] == row and after[:at] + after[at + 1:] == before[:at] + before[at + 1:]), repr(after))
    check("... medal and phantom", medals_of(g, 4)[2] == 3 and phantom_file(month_file(no, 2)), repr(medals_of(g, 4)))


def mouse(g, out):
    move, off, spot, click = TB.mouse_tools(g)
    open_level(g)

    def find(item, dx=0):
        its = C.items(g, raw=True)
        y = (its[item][1] + 10) * 0.88
        xs = [x for x in range(20, 670, 4) if move(float(x), y) == item]
        off()
        return ((xs[0] + 3 if dx < 0 else xs[-1] - 3 if dx > 0 else sum(xs) / len(xs)), y) if xs else None

    top = km(g, "km_lvtop")
    s = find(1)
    check("a row is under the mouse", s is not None)
    move(*s)
    time.sleep(0.4)
    check("the mouse on row 1: that level drawn", state(g)[1] == top + 2 and state(g)[2:4] == KEYS[top + 1], repr(state(g)))
    click()
    check("a click on it: 'Weiter'", C.sel(g) in (P.CHL_ITEM_NEXT, 1) and state(g)[1] == top + 2, repr(state(g)))
    off()
    for item, name in ((P.LV_ITEM_PAGER, "the pager"), (P.LV_ITEM_LIST, "the list")):
        before = state(g)
        # the arrow stands beside the text: the selected item shows it, the menu's own +14Ch says which one the mouse is on
        s = find(item)
        y = s[1]
        move(*s)
        time.sleep(0.2)
        hit = None
        for x in range(int(s[0]), int(s[0]) + 110, 4):
            if move(float(x), y) == item and i32(g, g.menu + 0x14C) == 2:
                hit = x + 4
                break
        check("%s has a right arrow for the mouse" % name, hit is not None, repr(s))
        if hit:
            move(float(hit), y)
            click()
            now = state(g)
            check("a click on it: %s" % ("eight on" if item == P.LV_ITEM_PAGER else "the month"), now[1] == before[1] + 8 if item == P.LV_ITEM_PAGER else km(g, "km_lvlist") == 1, "%r -> %r" % (before, now))
            off()
    shot(g, out, "mouse_month")
    for tab in (P.CH_TAB_RANDOM, P.CH_TAB_LEVEL, P.CH_TAB_LIST, P.CH_TAB_LEVEL, P.CH_TAB_DAILY):
        move(*spot(tab))
        click()
        check("a click on tab %d" % tab, TB.where(g)[2] == tab, repr(TB.where(g)))
        off()


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    kept_texts = {}

    def use(folder):
        """The test game is this build from now on."""
        F.use_words(folder)
        if folder == build:                              # (F.labels patches the exe anew with the working tree: never an old build)
            LAB.update(F.labels(folder))
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(folder, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"],
                       check=True, stdout=subprocess.DEVNULL)
        kept_texts.update({**gametexts.install(folder, T.GAME), **kept_texts})      # (what was there first stays)
    LAB_BUILD[:] = [build]
    use(build)
    runs = []
    for part in sys.argv[3:] or ("look", "keys", "open", "race", "saved", "month", "year", "all", "mouse"):
        runs += [("look", k) for k in ("new", "middle", "done")] if part == "look" else [("race", 0), ("race", 1)] if part == "race" else [("old", part[4:]), ("old", None)] if part.startswith("old:") else [(part, None)]
    kept = None
    try:
        for part, arg in runs:
            if part == "old":
                use(arg or build)
            if (part, arg) not in (("race", 1), ("old", None)):
                T.restore(tour=True)
                put_file(os.path.join(T.GAME, P.STR_CHL_FILE), [D.entry(*e) for e in D.SAVED] if part in ("look", "keys", "mouse") else [])
                n = {"middle": 11, "done": 48}.get(arg, 6 if part in ("keys", "mouse") else 0)
                rows = [level_entry(k, 1 + k * 7 % 3, k % 7) for k in range(n)]
                if arg == "middle":
                    no = P.challenge_month((int(time.time()) + 11644473600) // 86400)
                    rows += [entry(P.LV_MONTH_BIT | m, *month_key(m, k), slot(m, k), P.challenge_medals(month_key(m, k)[0], 0, month_key(m, k)[1])[k % 3] - 0.2)
                             for m, n_ in ((no, 9), (no - 1, 24)) for k in range(n_)]
                if rows:
                    put_file(FILE, rows)
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                print("--", part, arg if arg is not None else "", flush=True)
                if part == "look":
                    look(g, out, arg)
                elif part == "race":
                    kept = race(g, out, kept if arg else None)
                elif part == "old":
                    kept = old_drive(g, out) if arg else old_new(g, out, kept)
                else:
                    {"keys": keys, "open": opened, "saved": saved, "month": month, "year": year, "all": every, "mouse": mouse}[part](g, out)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
