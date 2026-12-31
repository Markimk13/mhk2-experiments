"""The tab "Täglich" of the challenges (1.14, issue #45) in a sandbox game: the week as a list, the last week, what counts. No keyboard, focus or mouse.
usage: challenge_week.py <build dir> <out dir> [look] [rows] [keys] [mouse] [first] [files] [race] [next] [night] [ach] [cases] [saved] [old:<build dir>]     (German or English build)

look    pictures: a Monday, a day in the middle, a Sunday, the last week; the picker of "Level" with the month before beside two-digit medal counts.
rows    every day of a week and the last week against Python: dates, tracks, presets, "???", times, medals, the sum; nothing shows a day to come.
keys    the way of the keys, Q / E from every button, R and Entf, "Seed eingeben" and back; the last week starts no race.
mouse   clicks on rows, the picker's arrows, the tabs; a day to come and the sum take no click.
first   the last week first, once per week, also after a restart; not when nothing was driven; the clock set back and forward.
files   damaged files and files of another draw: an empty week, a race writes a good one.
race    today's race and one of an earlier day: time, phantom, medal, way back, statistics; "Rennen wiederholen"; a restart of the game.
next    "Nächster Tag" on the result page, the pause page and behind the finish line: open, grey for tomorrow, over the year's end, from Sunday to Monday; back in the
        list: down and Enter.
night   a race over midnight, over the week's end; a restart after midnight and after the week's end; the page open over both.
ach     "Eine Woche": seven days driven in a row; its page.
cases   a made-up day, a streak that began on Tuesday, a long one, who has it already.
saved   "Speichern" of a day of this week and of the last one, their times on both tabs, delete.
old     the best time and the phantom of today, driven with the build in that folder, in this build (a build of the release before 1.14: no time).
"""
import os
import random
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F
import challenge_levels as L
import challenge_next as N
import challenge_pics as X
import challenge_presets as S
import challenge_tabs as TB
import classtest as C
import gametexts
import ghostlib as G
import ghosttest as T

P, check, press, i32, f32, km = F.P, F.check, F.press, F.i32, F.f32, L.km
TAB, LIST, DRIVER = P.CHL_ITEM_TAB0 + P.CH_TAB_DAILY, P.LV_ITEM_LIST, P.CHL_ITEM_DRIVER
FILE = os.path.join(T.GAME, P.STR_WK_FILE)
MON = P.challenge_week(L.day_of(2026, 12, 23))          # Monday 2026-12-21: this week and the next go over the month's and the year's end
TEXT = F.TEXT


def text(n, *args):
    return C.untag(TEXT[n]) % args if args else C.untag(TEXT[n])


def medals(day):
    return P.challenge_medals(P.challenge_daily_seed(day), day)


def put_file(times, shown=0):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "wb") as f:
        f.write(P.challenge_week_file(times, shown))


def read_file():
    return P.challenge_week_times(open(FILE, "rb").read()) if os.path.exists(FILE) else {}


PLACES = []                                                  # the tabs' x on the page as it is opened from the menu


def tab_places(g):
    return [C.item_x(g, TAB + k - P.CH_TAB_DAILY) for k in range(P.CH_TABS)]


def open_week(g):
    if TB.where(g)[2] == P.CH_TAB_DAILY:
        TB.to_tab(g, P.CH_TAB_RANDOM)
    TB.to_tab(g, P.CH_TAB_DAILY)
    PLACES[:] = PLACES or tab_places(g)


def to_week(g, last):
    if km(g, "km_wklast") != last:
        TB.put(g, LIST)
        TB.key(g, "right")
    return km(g, "km_wklast") == last


def goto(g, day):
    """Selects a day of the week shown by the keys."""
    TB.put(g, km(g, "km_wkday") % 7)
    for _ in range(8):
        d = day - km(g, "km_wkday")
        if not d:
            return True
        TB.key(g, "down" if d > 0 else "up")
    return False


def state(g):
    """(page, selected item, last week, the day, the day drawn, seed)"""
    return g.menu_state(), C.sel(g), km(g, "km_wklast"), km(g, "km_wkday"), g.u32(P.CH_DAY), g.u32(P.CH_SEED0)


def at(day, sel, last=0):
    return P.PAGE_WK, sel, last, day, day, P.challenge_daily_seed(day)


def cells(g):
    """The eight rows on the screen: [(item type, name, track, preset, time and stars)], the texts without tags."""
    its = C.items(g, raw=True)
    first = km(g, "km_rowcell")
    clean = lambda n: C.untag(its[n][2].split("<color 0 0 0 0>")[0]).strip()
    of_row = {round((its[n][1] - P.CH_Y_ROW0) / P.CH_Y_ROW_STEP): " " + clean(n) for n in range(len(its)) if abs(C.item_x(g, n) - P.CHL_X_STARS) < 0.5}
    return [(its[k][0], clean(k), *(clean(first + 3 * k + c) for c in range(2)), clean(first + 3 * k + 2) + of_row.get(k, "")) for k in range(8)]


def stars(day, seconds):
    """Behind a time: the stars of its medal."""
    return next((P.medal_stars(k) for k, m in enumerate(medals(day)) if seconds <= m), "")


def want_cells(monday, today, times):
    """What cells() has to give."""
    out = []
    for k in range(7):
        day = monday + k
        d, m, _ = P.challenge_date(day)
        name = TEXT[P.TXT_WK_DAY0 + k] % (d, m)
        if day > today:
            out.append((0, name, "???", "???", ""))
            continue
        track = P.challenge_draw(P.challenge_daily_seed(day), day)[0]
        preset = F.preset_name(P.challenge_day_tuning(day, track)[1] ^ P.CH_PRESET_MIX)
        out.append((1, name, F.TRACKS[track], preset, F.time_text(times[day]) + stars(day, times[day]) if day in times else ""))
    week = [t for d, t in times.items() if monday <= d < monday + 7]
    n, cents = P.challenge_week_total(week)
    return out + [(0, "", "", TEXT[P.TXT_WK_DAYS] % n, "%02d:%02d:%02d" % (cents // 6000, cents // 100 % 60, cents % 100) if n else "")]


def want_counts(monday, times):
    got = [sum(t <= m for m in medals(d)) for d, t in times.items() if monday <= d < monday + 7]
    return tuple(got.count(k) for k in (3, 2, 1))


def some_times(monday, days, rnd):
    """Times on some days: each just inside a medal or behind bronze."""
    return {monday + k: rnd.choice((*medals(monday + k), medals(monday + k)[2] + 2)) - 0.125 for k in days}


def race(g, name, after=0.0, item=None):
    """Drives the challenge selected and goes back to the page."""
    check("%s: starts" % name, L.start(g, item))
    finish(g, name, after)


def finish(g, name, after=0.0):
    L.drive(g, name, after)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    if g.menu_state() == P.PAGE_WK:                          # (built before the menu's first frame: the tabs in their places all the same)
        check("%s: the tabs in their places on the way back" % name, all(abs(x - y) < 1 for x, y in zip(tab_places(g), PLACES)), repr((tab_places(g), PLACES)))


def counters(g):
    return {n: i32(g, g.gp + P.ST[n]) for n in ("ch", "a_ch", "gold", "silver", "bronze", "nomedal", "dgold", "streak", "lastday", "a_streak", "a_lastday", "a_week")}


def has_week(g):
    n = P.ACH["week"]
    return g.u32(g.gp + P.ST["ach"] + n // 32 * 4) >> n % 32 & 1


def look(g, out):
    rnd = random.Random(7)
    times = {**some_times(MON - 7, range(7), rnd), **some_times(MON, (0, 1, 3, 4, 5, 6), rnd)}
    for name, k in (("monday", 0), ("thursday", 3), ("sunday", 6)):
        put_file({d: t for d, t in times.items() if d <= MON + k}, MON)
        L.set_day(g, MON + k)
        open_week(g)
        L.shot(g, out, "look_" + name)
        TB.key(g, "down")
        TB.key(g, "down")
        L.shot(g, out, "look_%s_row" % name)
    TB.put(g, LIST)
    time.sleep(0.4)
    L.shot(g, out, "look_picker")
    to_week(g, 1)
    L.shot(g, out, "look_last")
    TB.key(g, "down")
    L.shot(g, out, "look_last_row")
    # the picker of "Level": this month and the month before, all with a medal
    no = P.challenge_month(MON)
    rows = [L.entry(P.LV_MONTH_BIT | m, *L.month_key(m, k), L.slot(m, k), P.challenge_medals(L.month_key(m, k)[0], 0, L.month_key(m, k)[1])[0 if k < 12 else 1] - 0.2) for m in (no, no - 1) for k in range(24)]
    L.put_file(L.FILE, rows)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    for which in (1, 2):
        L.to_list(g, which)
        TB.put(g, LIST)
        L.shot(g, out, "look_level_month%d" % which)
        check("Level, list %d: its name" % which, any(C.untag(t) == text(P.TXT_LV_LIST_MONTH if which == 1 else P.TXT_LV_LIST_BEFORE, (no + 1 - which) % 12 + 1, (no + 1 - which) // 12) for t in L.texts(g)),
              repr(L.texts(g)[-14:]))
        check("... 12 gold, 12 silver", L.counts(g) == (12, 12, 0), repr(L.counts(g)))


def rows(g, out):
    rnd = random.Random(45)
    for monday in (MON, MON + 7, P.challenge_week(L.day_of(2031, 7, 15))):
        for k in range(7):
            today = monday + k
            times = {**some_times(monday - 7, rnd.sample(range(7), rnd.randrange(8)), rnd), **some_times(monday, rnd.sample(range(k + 1), rnd.randrange(k + 2)), rnd)}
            put_file(times, monday)
            L.set_day(g, today)
            open_week(g)
            got, want = cells(g), want_cells(monday, today, times)
            check("day %d of the week %d: the rows, today chosen" % (k, monday), got == want and state(g) == at(today, TAB), repr((state(g), [p for p in zip(got, want) if p[0] != p[1]])))
            check("... the medals in the head", L.counts(g) == want_counts(monday, times), repr((L.counts(g), want_counts(monday, times))))
            check("... the picker says this week", any(C.untag(t) == text(P.TXT_WK_THIS) for t in L.texts(g)))
            to_week(g, 1)
            got, want = cells(g), want_cells(monday - 7, today, times)
            check("... the last week, its Monday chosen", got == want and state(g) == at(monday - 7, LIST, 1), repr((state(g), [p for p in zip(got, want) if p[0] != p[1]])))
            check("... its medals", L.counts(g) == want_counts(monday - 7, times), repr(L.counts(g)))
            check("... 'Vorbei' in place of 'Weiter', a label", (C.items(g, raw=True)[P.CHL_ITEM_NEXT][0], C.untag(C.items(g, raw=True)[P.CHL_ITEM_NEXT][2])) == (0, text(P.TXT_WK_OVER)))


def keys(g, out):
    put_file({MON - 7: 20.0, MON: 21.0}, MON)
    L.set_day(g, MON + 3)
    open_week(g)
    check("the tab opens: today, the tab selected", state(g) == at(MON + 3, TAB), repr(state(g)))
    seen = []
    for _ in range(4):
        TB.key(g, "down")
        seen.append(C.sel(g))
    check("down: the choice of the week, today, 'Weiter' (no day to come), 'Zurück'", seen == [LIST, 3, P.CHL_ITEM_NEXT, P.CHL_ITEM_BACK] and state(g)[3] == MON + 3, repr(seen))
    seen = []
    for _ in range(6):
        TB.key(g, "up")
        seen.append((C.sel(g), km(g, "km_wkday") - MON))
    check("up: the buttons, the days, the choice", seen == [(P.CHL_ITEM_DELETE, 3), (3, 3), (2, 2), (1, 1), (0, 0), (LIST, 0)] and state(g) == at(MON, LIST), repr(seen))
    TB.key(g, "up")
    check("up: the tab", C.sel(g) == TAB, repr(state(g)))
    goto(g, MON + 1)
    for way in ("left", "right"):
        TB.key(g, way)
        check("%s on a day: nothing" % way, state(g) == at(MON + 1, 1), repr(state(g)))
    for bits, name in ((1 << 10, "R"), (1 << 11, "the next key")):
        TB.tap(g, bits)
        check("%s on a day: nothing" % name, state(g) == at(MON + 1, 1), repr(state(g)))
    L.enter(g)
    check("Enter on a day: 'Weiter'", state(g) == at(MON + 1, P.CHL_ITEM_NEXT), repr(state(g)))
    TB.put(g, LIST)
    for way, last in (("left", 1), ("left", 0), ("right", 1), ("right", 0), ("right", 1)):
        TB.key(g, way)
        check("%s on the choice: %s week" % (way, "the last" if last else "this"), state(g) == at(MON - 7 if last else MON + 3, LIST, last), repr(state(g)))
    # the last week: read only
    n0 = g.init_count()
    TB.key(g, "down")
    check("down: its Monday", state(g) == at(MON - 7, 0, 1), repr(state(g)))
    L.enter(g)
    check("Enter on a day of the last week: 'Zurück'", state(g) == at(MON - 7, P.CHL_ITEM_BACK, 1), repr(state(g)))
    press(g, P.CHL_ITEM_NEXT, wait=1.5)
    check("'Vorbei' starts no race", g.init_count() == n0 and state(g)[0] == P.PAGE_WK, repr(state(g)))
    seen = []
    goto(g, MON - 7)
    for _ in range(8):
        TB.key(g, "down")
        seen.append(C.sel(g))
    check("down through all seven days to 'Zurück'", seen == [1, 2, 3, 4, 5, 6, P.CHL_ITEM_BACK, TAB], repr(seen))
    # Q and E from every button and a row
    order = [P.CH_TAB_LEVEL, P.CH_TAB_DAILY, P.CH_TAB_RANDOM, P.CH_TAB_LIST]
    for item, back in ((P.CHL_ITEM_SEED, P.CHL_ITEM_SEED), (P.CHL_ITEM_DELETE, P.CHL_ITEM_DELETE), (P.CHL_ITEM_NEXT, P.CHL_ITEM_NEXT), (P.CHL_ITEM_BACK, P.CHL_ITEM_BACK), (1, TAB)):
        for step in (-1, 1):
            open_week(g)
            TB.put(g, item)
            TB.tap(g, 1 << (9 if step > 0 else 8))
            tab = TB.where(g)[2]
            TB.tap(g, 1 << (8 if step > 0 else 9))
            check("Q / E from item %d: tab %d and back, the same button" % (item, order[1 + step]), tab == order[1 + step] and state(g) == at(MON + 3, back), repr((tab, state(g))))
    # "Seed eingeben"
    goto(g, MON + 2)
    press(g, P.CHL_ITEM_SEED, wait=0.5)
    check("'Seed eingeben' opens its page", g.menu_state() == P.PAGE_NAME)
    press(g, 0, key=0, wait=0.5)
    check("back: the same day, the button selected", state(g) == at(MON + 2, P.CHL_ITEM_SEED), repr(state(g)))
    X.type_seed(g, 341720)
    check("a seed: Zufall with it", TB.where(g) == (P.PAGE_CH, P.CH_ITEM_NEXT, P.CH_TAB_RANDOM, 0, 341720), repr(TB.where(g)))
    open_week(g)
    TB.real_press(g, 0x0D, 0.5)
    check("Enter on the open tab: as down", state(g) == at(MON + 3, LIST), repr(state(g)))
    press(g, P.CHL_ITEM_BACK, wait=0.5)
    check("'Zurück': page 4, the challenge off", (g.menu_state(), i32(g, P.CH_ACTIVE)) == (P.PAGE_MODE, 0), "%02X" % g.menu_state())


def mouse(g, out):
    put_file({MON - 7: 20.0, MON: 21.0}, MON)
    L.set_day(g, MON + 3)
    open_week(g)
    move, off, spot, click = TB.mouse_tools(g)

    def find(item):
        its = C.items(g, raw=True)
        y = (its[item][1] + 10) * 0.88
        xs = [x for x in range(20, 670, 4) if move(float(x), y) == item]
        off()
        return xs, y

    for item, name in ((5, "a day to come"), (7, "the sum")):
        check("%s is not under the mouse" % name, find(item)[0] == [])
    xs, y = find(1)
    check("Tuesday is", bool(xs))
    move(xs[len(xs) // 2], y)
    time.sleep(0.4)
    check("the mouse on it: drawn", state(g) == at(MON + 1, 1), repr(state(g)))
    L.shot(g, out, "mouse_row")
    click()
    check("a click: 'Weiter'", state(g)[3] == MON + 1 and C.sel(g) in (1, P.CHL_ITEM_NEXT), repr(state(g)))
    off()
    for side, last in ((1, 1), (2, 0), (2, 1), (1, 0)):
        xs, y = find(LIST)
        hits = []
        for x in range(xs[0] - 30, xs[-1] + 60, 3):
            if move(float(x), y) == LIST and i32(g, g.menu + 0x14C) == side:
                hits.append(x)
        check("the picker has arrow %d" % side, bool(hits), repr(xs))
        if hits:
            move(float(hits[len(hits) // 2]), y)
            click()
            check("a click on it: %s week" % ("the last" if last else "this"), km(g, "km_wklast") == last, repr(state(g)))
        off()
    for tab in (P.CH_TAB_LEVEL, P.CH_TAB_DAILY, P.CH_TAB_LIST, P.CH_TAB_DAILY, P.CH_TAB_RANDOM):
        move(*spot(tab))
        click()
        check("a click on tab %d" % tab, TB.where(g)[2] == tab, repr(TB.where(g)))
        off()


def first(g, out, again):
    if again:
        L.set_day(g, MON + 1)
        open_week(g)
        check("after a restart, on Tuesday: this week", state(g) == at(MON + 1, TAB), repr(state(g)))
        # nothing driven in the week before
        put_file({MON - 14 + 3: 30.0}, MON - 7)
        L.set_day(g, MON)
        open_week(g)
        check("nothing driven in the last week: this one", state(g) == at(MON, TAB), repr(state(g)))
        # the clock: far ahead for a moment, then back; behind
        put_file({MON - 7 + k: 20.0 + k for k in range(7)} | {MON: 31.0, MON + 1: 32.0}, MON)
        before = read_file()
        for day in (MON + 400, MON - 400, 138428, MON + 1):                # (138428: 1980, a clock without its battery)
            L.set_day(g, day)
            open_week(g)
            check("the clock on day %d: today" % day, state(g) == at(day, TAB) and cells(g) == want_cells(P.challenge_week(day), day, before), repr(state(g)))
        check("... nothing lost, nothing written", read_file() == before)
        L.set_day(g, MON + 1)
        open_week(g)
        L.set_day(g, MON)
        press(g, P.CHL_ITEM_NEXT, wait=1.0)
        check("the clock set back with the page open: no race of a day to come, the tab anew", state(g) == at(MON, TAB), repr(state(g)))
        return
    put_file({MON - 7 + k: 20.0 + k for k in (0, 2, 5)}, MON - 7)
    L.set_day(g, MON)
    open_week(g)
    check("the first time in a new week: the last one", state(g) == at(MON - 7, TAB, 1), repr(state(g)))
    L.shot(g, out, "first_last_week")
    open_week(g)
    check("the second time: this one", state(g) == at(MON, TAB), repr(state(g)))


def files(g, out):
    good = P.challenge_week_file({MON: 21.0, MON + 1: 22.0}, MON)
    other = bytearray(good)
    struct.pack_into("<I", other, 4, P.CH_DRAW_VERSION - 1)
    struct.pack_into("<I", other, P.WK_BYTES - 4, P.challenge_week_sum(bytes(other)))
    bad = (("empty", b""), ("half", good[:60]), ("zeros", bytes(P.WK_BYTES)), ("noise", random.Random(1).randbytes(4000)), ("a time changed", good[:20] + b"\x01" + good[21:]), ("of another draw", bytes(other)))
    for name, data in (("good", good), *bad):
        with open(FILE, "wb") as f:
            f.write(data)
        L.set_day(g, MON + 2)
        open_week(g)
        want = {MON: 21.0, MON + 1: 22.0} if name == "good" else {}
        check("a file %s: its times or an empty week" % name, state(g) == at(MON + 2, TAB) and cells(g) == want_cells(MON, MON + 2, want), repr((state(g), cells(g))))
    race(g, "a race with the damaged file")
    now = read_file()
    check("... writes a good one", list(now) == [MON + 2] and abs(now[MON + 2] - f32(g, P.CH_BEST)) < 1e-4, repr(now))
    os.remove(FILE)
    open_week(g)
    check("no file: an empty week", cells(g) == want_cells(MON, MON + 2, {}), repr(cells(g)))


def races(g, out, kept):
    if kept:
        L.set_day(g, MON + 2)
        open_week(g)
        check("after a restart of the game: the times", cells(g) == want_cells(MON, MON + 2, kept), repr(cells(g)))
        return None
    L.set_day(g, MON + 2)
    open_week(g)
    c0 = counters(g)
    race(g, "today", 0.0)
    c1 = counters(g)
    check("back on today, its row selected, its time", state(g) == at(MON + 2, 2) and list(read_file()) == [MON + 2], repr((state(g), read_file())))
    check("today counts: a challenge with gold, a day with gold, the streak", [c1[n] - c0[n] for n in ("ch", "a_ch", "gold", "dgold")] == [1, 1, 1, 1] and (c1["streak"], c1["lastday"], c1["a_week"]) == (1, MON + 2, 0), repr((c0, c1)))
    L.shot(g, out, "race_today")
    goto(g, MON)
    check("Monday, two days ago", state(g) == at(MON, 0) and f32(g, P.CH_BEST) == 0, repr(state(g)))
    med = medals(MON)
    race(g, "Monday, made up, silver", med[1] - 3.5 if med[1] - 3.5 > med[0] else (med[0] + med[1]) / 2)
    c2, t1 = counters(g), f32(g, P.CH_BEST)
    print("   %.2f, medals %s" % (t1, med))
    check("back on Monday with its time", state(g) == at(MON, 0) and set(read_file()) == {MON, MON + 2} and abs(read_file()[MON] - t1) < 1e-4, repr((state(g), read_file())))
    check("a made-up day: one challenge more with its medal, no streak, no day with gold", c2["ch"] - c1["ch"] == 1 and c2["a_ch"] - c1["a_ch"] == 1 and all(c2[n] == c1[n] for n in ("dgold", "streak", "lastday", "a_streak", "a_lastday", "a_week"))
          and sum(c2[n] - c1[n] for n in ("gold", "silver", "bronze", "nomedal")) == 1, repr((c1, c2)))
    check("its phantom", L.phantom_file("daily-%d.mhk2" % MON) and L.phantom_file("daily-%d.mhk2" % (MON + 2)))
    L.start(g)
    check("the next race: the phantom of the day, its driver", S.ghost(g)[:2] == (True, P.challenge_draw(P.challenge_daily_seed(MON), MON)[3]), repr(S.ghost(g)))
    menu, page = L.PL.pause(g)
    pt = [C.plain(t) for _, t in L.PL.items(g, menu)]
    check("the pause page: its date, 'Nächster Tag'", any(F.date_text(MON) in t for t in pt) and text(P.TXT_CH_NEXT + P.TXT_CH_NEXT_DAY) in pt and not any(TEXT[P.TXT_CH_NEXT] in t for t in pt), repr(pt))
    L.shot(g, out, "race_pause")
    L.press_continue(g, menu, 4 if page == 0x0B else 3)
    T.wait_racing(g)
    L.drive(g, "Monday again, gold", 0.0)
    L.shot(g, out, "race_result")
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    c3 = counters(g)
    check("a faster run: the medal moves, nothing counts twice", c3["ch"] == c2["ch"] and c3["gold"] == c1["gold"] + 1 and sum(c3[n] for n in ("gold", "silver", "bronze", "nomedal")) == sum(c2[n] for n in ("gold", "silver", "bronze", "nomedal"))
          and all(c3[n] == c1[n] for n in ("dgold", "streak")), repr((c2, c3)))
    times = read_file()
    check("the page: both times, the medals, the sum", cells(g) == want_cells(MON, MON + 2, times) and L.counts(g) == want_counts(MON, times) and times[MON] < t1, repr((cells(g), L.counts(g))))
    L.shot(g, out, "race_monday")
    return times


def next_day(g, out):
    runs = lambda day: (g.u32(P.CH_DAY), g.u32(P.CH_SEED0)) == (day, P.challenge_daily_seed(day))
    L.set_day(g, MON + 2)
    open_week(g)
    goto(g, MON)
    L.start(g)
    N.jump(g, "pause, Monday -> Tuesday", None, N.on_pause(g, out, "monday", 0))
    check("Tuesday runs, Monday has no time", runs(MON + 1) and not read_file(), repr((g.u32(P.CH_DAY), read_file())))
    L.drive(g, "Tuesday", 0.0)
    N.expect(g, out, "tuesday", 0)
    N.jump(g, "Tuesday -> Wednesday")
    check("Wednesday, today", runs(MON + 2) and list(read_file()) == [MON + 1], repr((g.u32(P.CH_DAY), read_file())))
    menu, _ = N.on_pause(g, out, "today", N.LOCKED)
    N.go_on(g, (menu, 0))
    L.drive(g, "Wednesday", 0.0)
    N.expect(g, out, "today", N.LOCKED)
    N.way_back(g)
    check("back: Wednesday, its row selected", state(g) == at(MON + 2, 2), repr(state(g)))
    # the way of the keys from the list: back from Monday, down, Enter
    goto(g, MON)
    L.start(g)
    N.over(g, "Monday", 0.0)
    check("behind the finish line: two buttons", N.pair(g) == (MON + 1, 0), repr(N.pair(g)))
    g.shot(os.path.join(out, "finish_monday.png"))
    N.go_next(g, "Monday -> Tuesday")
    check("... Tuesday", runs(MON + 1))
    L.drive(g, "Tuesday again", 0.0)
    g.select(0)
    time.sleep(0.8)
    N.way_back(g)
    L.shot(g, out, "back_tuesday")
    check("back: Tuesday", state(g) == at(MON + 1, 1), repr(state(g)))
    TB.key(g, "down")
    ok = state(g) == at(MON + 2, 2)
    TB.press(g, 2, wait=0.5)
    check("down, Enter: on 'Weiter', no race yet", ok and state(g) == at(MON + 2, P.CHL_ITEM_NEXT), repr(state(g)))
    check("Enter again: Wednesday runs", L.start(g) and runs(MON + 2), repr(g.u32(P.CH_DAY)))
    N.by_pause(g, out, "wednesday", True)
    check("back: Wednesday", state(g) == at(MON + 2, 2), repr(state(g)))
    # 2026-12-31 -> 2027-01-01
    L.set_day(g, MON + 11)
    open_week(g)
    to_week(g, 0)                                              # (the first time in a new week it opens with the last one)
    check("Thursday, New Year's Eve", goto(g, MON + 10) and state(g)[2:5] == (0, MON + 10, MON + 10), repr(state(g)))
    L.start(g)
    L.drive(g, "New Year's Eve", 0.0)
    N.expect(g, out, "year", 0)
    N.jump(g, "2026-12-31 -> 2027-01-01")
    check("the first day of the year", runs(MON + 11) and P.challenge_date(MON + 11) == (1, 1, 2027))
    N.by_pause(g, out, "newyear", True)
    # Sunday -> Monday of the new week, once it is there
    L.set_day(g, MON + 13)
    open_week(g)
    L.start(g)
    menu, _ = N.on_pause(g, out, "sunday", N.LOCKED)
    N.go_on(g, (menu, 0))
    L.set_day(g, MON + 14)
    L.drive(g, "Sunday over the week's end", 0.0)
    N.expect(g, out, "sunday", 0)
    N.jump(g, "Sunday -> Monday")
    check("Monday of the new week", runs(MON + 14))
    N.by_pause(g, out, "newweek", True)
    check("back: this week, Monday", state(g) == at(MON + 14, 0), repr(state(g)))
    # the next day is there at the result page and gone when the page opens: nothing to start
    L.start(g)
    L.set_day(g, MON + 15)
    L.drive(g, "Monday, Tuesday has come", 0.0)
    N.expect(g, out, "monday_late", 0)
    L.set_day(g, MON + 14)                                     # (the clock goes back before the page opens)
    n0 = g.init_count()
    g.write(g.overlay() + 0x148, struct.pack("<i", P.RESULT_ITEM_NEXT))
    g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
    g.wait_menu(n0)
    time.sleep(2.0)
    check("a day that is not there any more: the page, no race", g.menu_state() == P.PAGE_WK and g.init_count() == n0 + 1 and state(g)[4] == MON + 14, repr(state(g)))


def night(g, out):
    # over midnight within the week
    L.set_day(g, MON + 1)
    open_week(g)
    c0 = counters(g)
    L.start(g)
    L.set_day(g, MON + 2)
    finish(g, "Tuesday's race over midnight")
    c1 = counters(g)
    check("it is Tuesday's: selected, its time, the streak of Tuesday", state(g) == at(MON + 1, 1) and list(read_file()) == [MON + 1] and (c1["streak"], c1["lastday"], c1["dgold"] - c0["dgold"]) == (1, MON + 1, 1), repr((state(g), read_file(), c1)))
    check("... the page shows Wednesday as a day that can be driven", cells(g)[2][0] == 1 and cells(g)[3][0] == 0, repr(cells(g)))
    # the page open over midnight
    open_week(g)
    L.set_day(g, MON + 3)
    race(g, "the page of Wednesday, started on Thursday")
    c2 = counters(g)
    check("a made-up day: its time, no streak", set(read_file()) == {MON + 1, MON + 2} and c2["lastday"] == MON + 1 and c2["dgold"] == c1["dgold"] and c2["ch"] == c1["ch"] + 1, repr((read_file(), c2)))
    # over the week's end
    L.set_day(g, MON + 6)
    open_week(g)
    L.start(g)
    L.set_day(g, MON + 7)
    finish(g, "Sunday's race over the week's end")
    c3 = counters(g)
    check("back in the last week, Sunday selected, with its time", state(g)[0] == P.PAGE_WK and state(g)[2:] == at(MON + 6, 0, 1)[2:] and MON + 6 in read_file(), repr((state(g), read_file())))
    check("... it counts for Sunday", (c3["lastday"], c3["ch"], c3["dgold"]) == (MON + 6, c2["ch"] + 1, c2["dgold"] + 1), repr(c3))
    L.shot(g, out, "night_sunday")
    open_week(g)
    check("the tab again: the new week, the last one was shown", state(g) == at(MON + 7, TAB), repr(state(g)))
    # the page open over the week's end
    L.set_day(g, MON + 13)
    open_week(g)
    check("Sunday of the next week (its last week was shown already)", state(g)[2:5] == (0, MON + 13, MON + 13), repr(state(g)))
    L.set_day(g, MON + 14)
    n0 = g.init_count()
    press(g, P.CHL_ITEM_NEXT, wait=1.5)
    check("'Weiter' after the week's end: no race, the tab anew", g.init_count() == n0 and state(g) == at(MON + 14, TAB), repr(state(g)))
    # a restart after the week's end counts nowhere
    L.set_day(g, MON + 20)
    open_week(g)
    L.start(g)
    L.set_day(g, MON + 21)
    before, c4 = read_file(), counters(g)
    L.drive(g, "Sunday's race, first run", 0.0)
    mid, c5 = read_file(), counters(g)
    check("the first run counts", MON + 20 in mid and c5["ch"] == c4["ch"] + 1, repr((mid, c5)))
    if restart(g):
        t = os.path.getmtime(os.path.join(T.PH, "daily-%d.mhk2" % (MON + 20)))
        c5 = counters(g)
        g.write(P.CH_BEST, struct.pack("<f", 500.0))             # (any run would be faster)
        finish(g, "'Rennen wiederholen' in the new week")
        c6 = counters(g)
        check("... counts nowhere: time, phantom, statistics", read_file() == mid and os.path.getmtime(os.path.join(T.PH, "daily-%d.mhk2" % (MON + 20))) == t and c5 == c6, repr((read_file(), c5, c6)))
        check("back in the last week with the time of the first run", state(g)[2:4] == (1, MON + 20) and abs(f32(g, P.CH_BEST) - mid[MON + 20]) < 1e-4, repr(state(g)))
    check("nothing else changed", {d: t for d, t in read_file().items() if d != MON + 20} == {d: t for d, t in before.items() if d % 14 != (MON + 20) % 14}, repr(read_file()))


def restart(g):
    """From the result page: "Weiter", then "Rennen wiederholen" on the result list."""
    g.select(0)
    time.sleep(1.0)
    g.select(0)
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) > 0.0 and time.time() - t0 < 30:      # (the countdown)
        time.sleep(0.02)
    ok = time.time() - t0 < 30 and T.wait_racing(g)
    check("'Rennen wiederholen' starts the race again", ok)
    return ok


def ach(g, out):
    # Monday to Sunday, each on its day
    for k in range(7):
        L.set_day(g, MON + k)
        open_week(g)
        race(g, "day %d on its day" % (k + 1))
        c = counters(g)
        check("... %d of 7%s" % (k + 1, ": won" if k == 6 else ""), (c["a_week"], has_week(g)) == (k + 1, int(k == 6)), repr(c))
        if k == 2:
            ach_page(g, out, "ach_3", "3 von 7")


def ach_cases(g, out):
    def fresh(streak, lastday, has=False):
        n = P.ACH["week"]
        a = g.gp + P.ST["ach"] + n // 32 * 4
        g.write(a, struct.pack("<I", g.u32(a) & ~(1 << n % 32) | has << n % 32))
        for f, v in (("a_streak", streak), ("a_lastday", lastday), ("a_week", 0)):
            g.write(g.gp + P.ST[f], struct.pack("<I", v))
        if os.path.exists(FILE):
            os.remove(FILE)

    for name, streak, lastday, today, drive, want in (
            ("six days from Monday on, Sunday on Sunday", 6, MON + 5, MON + 6, MON + 6, (7, 1)),
            ("a streak of 30 days", 30, MON + 5, MON + 6, MON + 6, (7, 1)),
            ("seven days from Tuesday on", 6, MON + 6, MON + 7, MON + 7, (1, 0)),
            ("five days from Tuesday on, then Sunday", 5, MON + 5, MON + 6, MON + 6, (0, 0)),
            ("Saturday missed, made up on Sunday", 5, MON + 4, MON + 6, MON + 5, (0, 0))):
        fresh(streak, lastday)
        L.set_day(g, today)
        open_week(g)
        if km(g, "km_wklast"):
            to_week(g, 0)
        goto(g, drive)
        race(g, name)
        c = counters(g)
        check("%s: %s" % (name, "won" if want[1] else "not won"), (c["a_week"], has_week(g)) == want, repr(c))
    race(g, "... Sunday itself behind the made-up Saturday", 0.0) if goto(g, MON + 6) else check("Sunday", False)
    check("... not won either", (counters(g)["a_week"], has_week(g)) == (0, 0), repr(counters(g)))
    fresh(3, MON + 2, True)
    L.set_day(g, MON + 9)
    open_week(g)
    if km(g, "km_wklast"):
        to_week(g, 0)
    race(g, "who has it already")
    check("... keeps it", has_week(g) == 1, repr(counters(g)))
    fresh(9, MON + 5)
    g.write(g.gp + P.ST["a_week"], struct.pack("<I", 5))         # (the longest streak of an older save)
    L.set_day(g, MON + 8)
    ach_page(g, out, "ach_gap", "0 von 7")


def ach_page(g, out, name, want):
    F.to_main(g)
    pos = P.ACH_POS["week"]
    g.write(P.ACH_TOP, struct.pack("<I", max(0, pos - 4)))
    g.write(P.ACH_SEL, struct.pack("<I", pos))
    g.page(P.PAGE_ACH)
    time.sleep(0.8)
    got = [C.untag(t) for t in L.texts(g)]
    check("the page of the achievements: %s" % want, any(want in t for t in got), repr(got))
    L.shot(g, out, name)


def saved(g, out):
    CHL = os.path.join(T.GAME, P.STR_CHL_FILE)
    put_file({MON - 6: 25.0, MON + 1: 26.0}, MON)
    L.set_day(g, MON + 3)
    open_week(g)
    goto(g, MON + 1)
    press(g, P.CHL_ITEM_DELETE, wait=0.6)
    check("'Speichern' of Tuesday: day, seed and time", [e[:2] + e[4:5] for e in L.read_file(CHL)] == [(MON + 1, P.challenge_daily_seed(MON + 1), 26.0)], repr(L.read_file(CHL)))
    check("... 'Gespeichert', grey, still selected, the same day", state(g) == at(MON + 1, P.CHL_ITEM_DELETE) and C.untag(C.items(g, raw=True)[P.CHL_ITEM_DELETE][2]) == C.untag(TEXT[P.TXT_CH_SAVED]), repr((state(g), C.items(g, raw=True)[P.CHL_ITEM_DELETE])))
    L.shot(g, out, "saved")
    to_week(g, 1)
    goto(g, MON - 6)
    press(g, P.CHL_ITEM_DELETE, wait=0.6)
    check("'Speichern' of a day of the last week", len(L.read_file(CHL)) == 2 and L.read_file(CHL)[1][:2] == (MON - 6, P.challenge_daily_seed(MON - 6)) and state(g) == at(MON - 6, P.CHL_ITEM_DELETE, 1), repr((state(g), L.read_file(CHL))))
    # driven under Gespeicherte: the week has the time too
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 0)
    check("Tuesday under Gespeicherte", g.u32(P.CH_DAY) == MON + 1 and f32(g, P.CH_BEST) == 26.0, repr(TB.where(g)))
    race(g, "Tuesday under Gespeicherte")
    t = f32(g, P.CH_BEST)
    check("... back there, its time in both files", TB.where(g)[2] == P.CH_TAB_LIST and 0 < t < 26 and abs(read_file()[MON + 1] - t) < 1e-4 and abs(L.read_file(CHL)[0][4] - t) < 1e-4, repr((t, read_file(), L.read_file(CHL))))
    # a day of the last week driven there: the entry only
    TB.to_entry(g, 1)
    race(g, "the last week's day under Gespeicherte")
    check("... its time in the list, the week that is over keeps the old one", L.read_file(CHL)[1][4] < 25 and read_file()[MON - 6] == 25.0, repr((read_file(), L.read_file(CHL))))
    # a time that only the list has (an older build's) comes into the week
    put_file({}, MON)
    open_week(g)
    check("without the week's file: the time of the saved entry", abs(read_file().get(MON + 1, 0) - t) < 1e-4 and cells(g) == want_cells(MON, MON + 3, {MON + 1: t}), repr((read_file(), cells(g))))
    TB.to_tab(g, P.CH_TAB_LIST)
    for _ in range(2):
        press(g, P.CHL_ITEM_DELETE, wait=0.5)
        press(g, P.CONF_ITEM_YES, wait=0.6)
    open_week(g)
    check("deleted there: the day keeps its time", not L.read_file(CHL) and cells(g) == want_cells(MON, MON + 3, {MON + 1: t}), repr(cells(g)))


def old_drive(g, out):
    """Today's challenge with the build before. Its fields lie elsewhere, so only fixed addresses are read. Returns (day, best time or None)."""
    go = [P.CH_ITEM_NEXT]

    def daily():
        g.page(P.PAGE_MODE)
        time.sleep(0.4)
        press(g, P.MODE_ITEM_CH, wait=0.6)
        if g.menu_state() != P.PAGE_CH:                      # (the tab Level; Täglich is beside it)
            press(g, P.CHL_ITEM_TAB0 + P.CH_TAB_DAILY, wait=0.8)
        if not g.u32(P.CH_DAY):                              # (1.13: three buttons, Täglich the second one, "Weiter" is item 4)
            go[0] = 4
            press(g, 1, wait=0.8)
        return g.u32(P.CH_DAY)

    day = daily()
    check("the build before: today's challenge", day == TB.today(), repr((g.menu_state(), day)))
    L.start(g, go[0])
    L.drive(g, "the build before, today", 0.0)
    best = f32(g, P.CH_BEST)
    g.select(0)
    time.sleep(1.0)
    n0 = g.init_count()
    F.result_press(g, 2)                                     # (the last of its three buttons)
    g.wait_menu(n0)
    time.sleep(1.5)
    daily()
    L.start(g, go[0])                               # (the game writes settings.dat when a race starts)
    return day, best


def old_new(g, out, kept):
    day, best = kept
    mark, dday, time_ = struct.unpack("<IIf", g.read(g.gp + P.DAILY_ENTRY, 12))
    print("   the save: %08X, %d, %.3f" % (mark, dday, time_))
    open_week(g)
    if km(g, "km_wklast"):
        to_week(g, 0)
    times = {day: best} if mark == P.DAILY_MAGIC else {}
    check("this build: %s" % ("today's time is there" if times else "a time of another draw is no time of today"), state(g)[2:5] == (0, day, day) and cells(g) == want_cells(P.challenge_week(day), day, times), repr((best, cells(g))))
    L.shot(g, out, "old_%d" % bool(times))
    c0 = counters(g)
    L.start(g)
    check("... %s" % ("its phantom drives" if times else "no crash at the start"), not times or S.ghost(g)[0], repr(S.ghost(g)))
    finish(g, "again with this build")
    c1 = counters(g)
    if times:
        check("... it is the same challenge for the statistics", (c1["ch"], c1["streak"], c1["dgold"]) == (c0["ch"], c0["streak"], c0["dgold"]), repr((c0, c1)))
        g.write(P.CH_BEST, struct.pack("<f", 0.0))
    check("... the week's file has the faster time", day in read_file() or (times and f32(g, P.CH_BEST) == 0.0), repr(read_file()))


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    kept_texts = {}

    def use(folder):
        F.use_words(folder)
        if folder == build:                              # (F.labels patches the exe anew with the working tree: never an old build)
            L.LAB.update(F.labels(folder))
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(folder, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
        kept_texts.update({**gametexts.install(folder, T.GAME), **kept_texts})      # (what was there first stays)
    use(build)
    parts = {"look": look, "rows": rows, "keys": keys, "mouse": mouse, "first": first, "files": files, "race": races, "next": next_day, "night": night, "ach": ach, "cases": ach_cases, "saved": saved}
    runs = []
    for part in sys.argv[3:] or parts:
        runs += [(part, False), (part, True)] if part in ("first", "race") else [("old", part[4:]), ("old", None)] if part.startswith("old:") else [(part, None)]
    kept = None
    try:
        for part, arg in runs:
            if part == "old":
                use(arg or build)
            if not (part == "old" and arg is None or arg is True):
                T.restore(tour=True)
                kept = None
                for f in (FILE, os.path.join(T.GAME, P.STR_CHL_FILE), L.FILE):
                    if os.path.exists(f):
                        os.remove(f)
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                print("--", part, "" if arg is None else arg, flush=True)
                if part == "first":
                    first(g, out, arg)
                elif part == "race":
                    kept = races(g, out, kept)
                elif part == "old":
                    kept = old_drive(g, out) if arg else old_new(g, out, kept)
                else:
                    parts[part](g, out)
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
