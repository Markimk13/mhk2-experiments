"""One place per seed on Gespeicherte, with every preset (patch 1.14, issue #45), in a sandbox game (no keyboard, focus or mouse of the user).

usage: challenge_places.py <build dir> <out dir> [list] [keys] [mouse] [race] [stay] [zufall] [delete] [many] [year] [head] [old:<build dir of 1.14-pre282>] [release:<build dir of 1.13>]
       (all without an old build, about 6 minutes)

<build dir>: a build of the working tree, German or English. Pictures in <out dir>.

list:    a file with several presets of one seed: a place per seed, numbered by the oldest, each daily one by itself; the row has the preset driven best and its time;
         the picker goes through the driven presets by their medals, the other named ones, the other Mixes of the seed and a new one, each with its time, medals and phantom;
         the choice stays while the entry is selected, another one selected and the tab opened anew bring the best one back.
keys:    the tab, the preset, the driver, the rows, up and down; R and Entf; a daily one is fixed and grey.
mouse:   the arrows of the row of the preset.
race:    a race with a preset that the entry does not have: its time and phantom are kept with the entry; the way back; a new Mix gets its number in the picker.
stay:    a preset that is not the best one of its entry, raced: it is still chosen on the way back from the pause page, the result page, after "Rennen wiederholen" (result page
         and behind the finish line), with a time, without one and as a new Mix; "Nächstes Level" and back, or the tab opened anew: the best one.
zufall:  a saved seed on Zufall says "Gespeichert" with every preset, a race with another preset is kept; "Speichern" after a run with another preset keeps both.
delete:  a seed in the middle goes with all its presets, files and drivers' times, the question says how many; the others stay.
many:    600 entries of 300 seeds: the page, a step and the deletion are quick, every row is right.
year:    saved days of 2026 and 2027 with the game's day in 2027: "200 cc (24.12.26)", the longest presets and a Mix, all with a time.
head:    the arrows of the choice of the list and of the pager: always there, orange only while left and right change that one; the medals of 300 places.
old:     a file that the game of an older build wrote (its entries have a speed in "pick"): nothing is lost, the preset driven best is shown, else the newest one.
release: a file of the release 1.13 stays as it is, the list is empty.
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
import challenge_levels as L
import challenge_next as N
import challenge_offers as CO
import challenge_presets as CP
import challenge_saved as CS
import challenge_tabs as TB
import classtest as C
import gametexts
import ghostlib as G
import ghosttest as T
from challenge_back import by_pause

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
FILE = os.path.join(T.GAME, P.STR_CHL_FILE)
MIX, PRESET, DRIVER = P.CH_PRESET_MIX, P.CHL_ITEM_PRESET, P.CHL_ITEM_DRIVER
LIST_TAB = P.CHL_ITEM_TAB0 + P.CH_TAB_LIST
A, B, D = 341720, 402917, 555123
NAMED = P.CH_PRESET_ORDER[:-1]


def phantom(seed, preset):
    return os.path.join(T.PH, "chal-%d-%d.mhk2" % (seed, preset))


def put(entries):
    """entries: (day, seed, preset, time, driver). Each with a time gets a phantom of its own."""
    raw = [bytearray(L.entry(d, s, p, P.challenge_draw(s, d, p)[0] if p >= 0 else P.challenge_draw(s, d)[0], t, c)) for d, s, p, t, c in entries]
    L.put_file(FILE, raw)
    src = open(os.path.join(T.PH, sorted(f for f in os.listdir(T.PH) if not f.startswith("chal"))[0]), "rb").read()
    for d, s, p, t, c in entries:
        if t and not d:
            open(phantom(s, p), "wb").write(src)


def recs():
    """[(day, seed, preset, time, driver)] of the file."""
    if not os.path.exists(FILE):
        return []
    d = open(FILE, "rb").read()
    check("the file has whole entries", len(d) % P.CHL_ENTRY == 0) if len(d) % P.CHL_ENTRY else None
    out = []
    for k in range(0, len(d), P.CHL_ENTRY):
        day, seed, best, _, _, _, _, char = struct.unpack_from("<IIfiiiIi", d, k)
        out.append((day, seed, (char >> P.CHL_PRESET_SHIFT & 0xFF) - 1, round(best, 2), char & 0xFF))
    return out


def medal_of(seed, preset, seconds):
    """3 gold .. 1 bronze, 0 a time without one."""
    return next((3 - k for k, m in enumerate(P.challenge_medals(seed, 0, preset)) if seconds <= m + 0.005), 0)


def order(seed, new=None):
    """The picker of a seed, as the file has it now."""
    mine = [x for x in recs() if x[:2] == (0, seed)]
    return P.challenge_saved_order({p: medal_of(seed, p, t) for _, _, p, t, _ in mine if t}, [x[2] for x in mine if not x[3]], new)


def best(seed):
    """The preset of a seed that its row shows while it is not selected: the one driven best, else the one saved last."""
    mine = [x for x in recs() if x[:2] == (0, seed)]
    return order(seed)[0] if any(x[3] for x in mine) else mine[-1][2]


def go_preset(g, p):
    """The preset p of the entry selected, with the keys."""
    TB.put(g, PRESET)
    for key in ("left", "right"):
        for _ in range(90):
            now = i32(g, P.CH_PRESET)
            if now == p:
                return
            if step(g, key) == now:
                break
    check("the picker has %s" % CP.name_of(p), False, repr(i32(g, P.CH_PRESET)))


def rows(g):
    """[(number, preset, time)] of the rows shown, the times without the stars of their medals (challenge_saved.py checks those)."""
    names = [t for t, _ in CS.names(g)]
    pre, tim = CS.cells(g, P.CHL_X_PRESET), CS.cells(g, P.CHL_X_TIME)
    return [(names[k], pre[k][1], tim[k][1].split(" ")[0]) for k in range(len(names))]


def no(n):
    return C.plain(NO % n)


def row(n, preset, seconds):
    return no(n), CP.preset_name(sys.argv[1], preset), F.time_text(seconds) if seconds else ""


def same(got, want):
    """Rows alike, their times to the hundredth that the game cuts off another way."""
    cs = lambda t: sum(int(x) * k for x, k in zip(t.split(":"), (6000, 100, 1))) if t else -10
    return len(got) == len(want) and all(a[:2] == b[:2] and abs(cs(a[2]) - cs(b[2])) < 2 for a, b in zip(got, want))


def counted(g, what):
    """The medals in the head of Gespeicherte against the file: each place with the preset that its row shows."""
    file, seen, want = recs(), [], [0, 0, 0]
    for r in file:
        key = r[:2] if r[0] == 0 else r[:3]
        if key in seen:
            continue
        seen.append(key)
        mine = [x for x in file if x[:2] == r[:2]] if r[0] == 0 else [r]
        preset = r[2] if r[0] else i32(g, P.CH_PRESET) if len(seen) - 1 == g.u32(P.CHL_SEL) else best(r[1])
        time_ = next((x[3] for x in mine if x[2] == preset), 0)
        medals = P.challenge_medals(r[1], r[0], None if r[0] else preset) if r[0] else P.challenge_medals(r[1], 0, preset)
        k = next((k for k in range(3) if time_ and medals and time_ <= medals[k] + 0.005), None)
        if k is not None:
            want[k] += 1
    check("%s: %s" % (what, want), L.counts(g) == tuple(want), repr(L.counts(g)))


def arrows(g):
    """(the choice of the list, the pager): what each has at the left end: the colour of its arrow; None: no arrow."""
    its, got = C.items(g, raw=True), []
    for n in (P.LV_ITEM_LIST, P.LV_ITEM_PAGER):
        m = re.search(r"(?:<color ([0-9 ]+)>)?\[", its[n][2]) if len(its) > n and its[n][0] == 3 else None
        got.append(m and tuple(int(v) for v in (m[1] or "255 255 255 255").split())[:3])
    return got


def head(g, out):
    """The arrows of the choice of the list and of the pager: always there, orange only while left and right change that one. The menu draws the item selected in orange by
    itself, so white is right for the one that has the cursor."""
    white, orange = (255, 255, 255), (255, 170, 0)
    def state(what, want, picture=None):
        time.sleep(0.3)
        check(what, arrows(g) == want, "%r, item %d" % (arrows(g), C.sel(g)))
        L.shot(g, out, "head_" + picture) if picture else None
    TB.to_tab(g, P.CH_TAB_LEVEL)
    state("Level, on the tab: both white", [white, white])
    TB.put(g, DRIVER)
    state("on the driver: both white", [white, white], "driver")
    TB.key(g, "down")
    check("down: the choice of the list", C.sel(g) == P.LV_ITEM_LIST)
    state("on the choice: the pager white", [white, white], "choice")
    TB.key(g, "down")
    check("down: a row", C.sel(g) < P.CHL_ROWS)
    state("on a row: the pager orange", [white, orange], "row")
    CP.side(g, "right", 0.35)
    state("right: the next group, still orange", [white, orange])
    for _ in range(10):
        CP.side(g, "right", 0.35)
    state("at the last group: the same", [white, orange], "end")
    TB.put(g, P.LV_ITEM_PAGER)
    state("the mouse on the pager: white, the menu draws it orange", [white, white], "pager")
    TB.put(g, P.CHL_ITEM_NEXT)
    state("on Weiter: both white", [white, white], "next")
    TB.put(g, P.LV_ITEM_LIST)
    CP.side(g, "right", 0.5)
    state("the month: the same", [white, white], "month_choice")
    TB.key(g, "down")
    state("... on a row", [white, orange], "month_row")
    open_list(g)
    state("Gespeicherte, on the tab", [None, white], "saved_tab")
    TB.put(g, g.u32(P.CHL_SEL) - g.u32(P.CHL_TOP))
    state("... on a row", [None, orange], "saved_row")
    counted(g, "300 places")
    TB.put(g, PRESET)
    state("... on the preset", [None, white])
    # three digits in all of them beside the widest pager, and how long the page takes with 900 entries
    seeds = [P.CH_SEED_FIRST + (k * 7919 + 29) % P.CH_SEED_COUNT for k in range(900)]
    L.put_file(FILE, [L.entry(0, s, 5, 0, P.challenge_medals(s, 0, 5)[k % 3] - 0.02, k % 7) for k, s in enumerate(seeds)])
    TB.to_tab(g, P.CH_TAB_LIST)
    time.sleep(0.5)
    TB.put(g, 0)
    gold, begun, took = C.km_field("km_svcnt", C.MOUSE_EXE) + 12, None, None
    g.write(TB.O.MENU_INJ + 4 * TB.O.KEYS["left"], struct.pack("<f", 1.0))
    t0 = time.perf_counter()
    while took is None and time.perf_counter() - t0 < 2:        # the page is built anew: the count begins at 0 again
        n, now = g.u32(gold), time.perf_counter()
        begun = now if n < 300 and begun is None else begun
        took = now - begun if begun and n == 300 else None
    print("  counting 900 entries: %s ms" % (took and round(took * 1000, 1)))
    time.sleep(0.4)
    TB.key(g, "right")
    check("900 places: gold, silver, bronze", g.u32(P.CHL_COUNT) == 900 and L.counts(g) == (300, 300, 300), repr((g.u32(P.CHL_COUNT), L.counts(g))))
    L.shot(g, out, "head_900")
    # a level with a faster time in its own file, today's challenge, one of another day, one of a day with a preset that is not the day's (no time), one without a time
    s, p = L.KEYS[0]
    m, today = P.challenge_medals(s, 0, p), int(time.time()) // 86400 + 134774
    day = lambda d, k: L.entry(d, P.challenge_daily_seed(d), max(day_preset(d), -1), 0, P.challenge_medals(P.challenge_daily_seed(d), d)[k] - 0.02)
    L.put_file(L.FILE, [L.entry(0, s, p, 0, m[0] - 1)])
    L.put_file(FILE, [L.entry(0, s, p, 0, m[2] - 0.02), day(today, 1), day(today - 9, 2), L.entry(today - 7, P.challenge_daily_seed(today - 7), 0, 0, 9.0), L.entry(0, seeds[5], 5, 0, 0.0)])
    TB.to_tab(g, P.CH_TAB_LEVEL)
    open_list(g)
    tags = [next((k for k, c in enumerate(P.CH_MEDAL_COLORS) if "<color %s>" % c in t), None) for _, y, t in C.items(g, raw=True)[P.CHL_ITEM_BACK:] if P.CH_Y_ROW0 - 3 <= y and re.search(r"\d\d:\d\d:\d\d", t) and y < P.CH_Y_MEDALS - 3]
    want = tuple(tags.count(k) for k in range(3))
    check("a level's faster time counts, days too: as the rows' colours", L.counts(g) == want and sum(want) == 3 and want[0] >= 1, repr((L.counts(g), want)))
    L.shot(g, out, "head_mixed")


def shown(g, what, seed, preset, seconds, place, driver=None):
    """The entry drawn: the seed with the preset, its time, its medals; its row in the list says so too."""
    draw = P.challenge_draw(seed, 0, preset, CP.drawn(g)[1])
    got = g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), round(f32(g, P.CH_BEST), 2), i32(g, P.CH_SAVED), CP.drawn(g)[2]
    check("%s: %d with %s, %s, place %d" % (what, seed, CP.name_of(preset), seconds or "no time", place + 1), got == (seed, preset, round(seconds, 2), place, draw[4]), repr(got))
    check("... its medals", all(abs(a - b) < 0.0101 for a, b in zip(struct.unpack("<3f", g.read(P.CH_MEDALS, 12)), P.challenge_medals(seed, 0, preset))))
    check("... who drove it", driver is None or g.u32(P.CH_BESTCHAR) == driver, repr(g.u32(P.CH_BESTCHAR)))
    if g.menu_state() == P.PAGE_CHL:
        k = place - g.u32(P.CHL_TOP)
        check("... its row", same(rows(g)[k:k + 1], [row(place + 1, preset, seconds)]), "%r, wanted %r" % (rows(g)[k], row(place + 1, preset, seconds)))
        counted(g, "... the medals in the head")


# places: A 1 (three presets, a Mix), daily 2, B 3 (two), A's daily twin 4, D 5
day_preset = lambda d: P.challenge_day_tuning(d, P.challenge_draw(P.challenge_daily_seed(d), d)[0])[1] - P.CH_SET_COUNT
DAY = next(d for d in range(TB.today() - 3, 0, -1) if day_preset(d) >= 0 and day_preset(d - 1) < 0)            # with a preset, the day before with a tuning set
at_medal = lambda s, p, k: round(P.challenge_medals(s, 0, p)[k] - 0.05, 2)                                        # a time with gold (0), silver, bronze
A4, A7, A3, B40 = at_medal(A, 4, 2), at_medal(A, 7, 0), at_medal(A, MIX + 3, 1), at_medal(B, MIX + 40, 2)
B9 = round(P.challenge_medals(B, 0, 9)[2] + 5, 2)                                                                   # ... without one
ENTRIES = [(0, A, 4, A4, 2), (0, A, MIX + 11, 0.0, 0), (DAY, P.challenge_daily_seed(DAY), day_preset(DAY), 0.0, 0), (0, B, 9, B9, 3), (0, A, 7, A7, 5),
           (DAY - 1, P.challenge_daily_seed(DAY - 1), -1, 0.0, 0), (0, B, MIX + 40, B40, 1), (0, A, MIX + 3, A3, 6), (0, D, 11, 0.0, 0)]


def year_entries():
    """Seven days with the longest presets of the daily challenge, every other one of 2027, and one with a Mix."""
    seen = {}
    for d in range(L.day_of(2026, 1, 1), L.day_of(2028, 1, 1)):
        seen.setdefault((day_preset(d) if day_preset(d) >= 0 else -1, P.challenge_date(d)[2]), d)
    names = sorted({p for p, _ in seen if p >= 0}, key=lambda p: -len(CP.preset_name(sys.argv[1], p)))
    days = [(p, seen.get((p, 2026 + k % 2)) or seen.get((p, 2027 - k % 2))) for k, p in enumerate(names[:7])] + [(-1, seen[-1, 2026])]
    return [(d, P.challenge_daily_seed(d), p, 83.45, 0) for p, d in days]


def year(g, out):
    L.set_day(g, L.day_of(2027, 1, 3))
    open_list(g)
    want = []
    for d, s, p, _, _ in year_entries():
        k = P.challenge_day_tuning(d, P.challenge_draw(s, d)[0])[1]
        day, month, y = P.challenge_date(d)
        want.append("%s (%s)" % (CP.preset_name(sys.argv[1], p if p >= 0 else MIX + k), ("%02d/%02d/%02d" if gametexts.language(T.GAME) == "en" else "%02d.%02d.%02d") % (day, month, y % 100)))
    got = rows(g)
    check("the preset, then the day with its year", [r[1] for r in got] == want, "%r, wanted %r" % (got, want))
    check("every row has its time", all(r[2] for r in got), repr(got))
    L.shot(g, out, "year")


def stay(g, out):
    top = best(A)

    def back(way, p, seconds):
        """The way back has led to the list by itself: the entry of A is selected, with the preset p."""
        check("%s: the list, the first entry" % way, (g.menu_state(), g.u32(P.CHL_SEL)) == (P.PAGE_CHL, 0), "%02X %d" % (g.menu_state(), g.u32(P.CHL_SEL)))
        check("... %s is not the best one (%s)" % (CP.name_of(p), CP.name_of(top)), best(A) == top != p)
        shown(g, way, A, p, seconds, 0)

    def race_with(p):
        go_row(g, 0)
        go_preset(g, p)
        CP.start(g, P.CHL_ITEM_NEXT)
        CP.go(g)

    def pause_out(way):
        by_pause(g, out, "stay_" + way, True)

    def result_out():
        g.select(0)
        time.sleep(0.8)
        F.leave(g)

    open_list(g)
    go_row(g, 0)
    shown(g, "the entry selected: the best one", A, top, A7, 0)
    race_with(4)
    pause_out("pause")
    back("the pause page", 4, A4)
    race_with(4)
    L.drive(g, "no medal, slower than its time", P.challenge_medals(A, 0, 4)[2] + 1)
    result_out()
    back("the result page", 4, A4)
    L.shot(g, out, "stay_result")
    race_with(4)
    N.over(g, "a faster time, still bronze", P.challenge_medals(A, 0, 4)[1] + 0.3)
    N.pair(g)
    N.repeat(g)
    CP.go(g)
    now = next(x[3] for x in recs() if x[:3] == (0, A, 4))
    check("its time is kept", now < A4 and medal_of(A, 4, now) == 1, repr(now))
    pause_out("line_repeat")
    back("'Rennen wiederholen' behind the finish line, then the pause page", 4, now)
    race_with(4)
    N.over(g, "again", P.challenge_medals(A, 0, 4)[2] + 1)
    g.select(0)
    time.sleep(0.8)
    CP.again(g)
    CP.go(g)
    pause_out("result_repeat")
    back("'Rennen wiederholen' of the result page, then the pause page", 4, now)
    race_with(12)
    pause_out("undriven")
    back("a preset without a time, the pause page", 12, 0.0)
    p = right_end(g, order(A)[0])
    check("a new Mix", p >= MIX and p not in [x[2] for x in recs()], CP.name_of(p))
    CP.start(g, P.CHL_ITEM_NEXT)
    CP.go(g)
    pause_out("mix")
    back("a new Mix, the pause page", p, 0.0)
    # from here on the entry is selected anew
    race_with(4)
    N.over(g, "again", P.challenge_medals(A, 0, 4)[2] + 1)
    N.pair(g)
    N.go_next(g, "'Nächstes Level'")
    pause_out("next")
    check("'Nächstes Level', the pause page: the second entry", (g.menu_state(), g.u32(P.CHL_SEL)) == (P.PAGE_CHL, 1), "%02X %d" % (g.menu_state(), g.u32(P.CHL_SEL)))
    go_row(g, 0)
    shown(g, "back to the first one: the best preset", A, top, A7, 0)
    race_with(4)
    pause_out("again")
    back("the pause page", 4, now)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    open_list(g)
    go_row(g, 0)
    shown(g, "the tab opened anew: the best preset", A, top, A7, 0)


def files(part):
    if part in ("many", "head"):
        put(MANY)
    elif part == "year":
        put(year_entries())
    elif part == "zufall":
        put([(0, B, 9, 31.5, 3)])
    else:
        put(ENTRIES)


def open_list(g):
    TB.to_tab(g, P.CH_TAB_LIST)
    time.sleep(0.4)


def step(g, key):
    TB.put(g, PRESET)
    CP.side(g, key, 0.35)
    return i32(g, P.CH_PRESET)


def right_end(g, first):
    """The last entry of the picker: right until its first one comes again, and one back."""
    for _ in range(90):
        if step(g, "right") == first:
            return step(g, "left")
    return None


def go_row(g, k):
    """The place k of the list chosen, with the keys."""
    TB.put(g, g.u32(P.CHL_SEL) - g.u32(P.CHL_TOP))
    for _ in range(40):
        now = g.u32(P.CHL_SEL)
        if now == k:
            return
        TB.key(g, ("right" if now < k else "left") if now // P.CHL_ROWS != k // P.CHL_ROWS else "down" if now < k else "up")


def list_(g, out):
    open_list(g)
    check("five places", g.u32(P.CHL_COUNT) == 5 and g.u32(P.CHL_SEL) == 4, repr((g.u32(P.CHL_COUNT), g.u32(P.CHL_SEL))))
    got = rows(g)
    check("their numbers, presets and times", len(got) == 5 and same(got[::2], [row(1, 7, A7), row(3, MIX + 40, B40), row(5, 11, 0)])
          and [got[k][0] for k in (1, 3)] == [no(2), no(4)] and all(re.search(r"^\S.* \(\d\d[./]\d\d[./]\d\d\)$", got[k][1]) for k in (1, 3)), repr(got))
    go_row(g, 0)
    L.shot(g, out, "list_first")
    shown(g, "the first one with the preset driven best", A, 7, A7, 0, 5)
    times = {4: A4, 7: A7, MIX + 3: A3}
    drivers = {4: 2, 7: 5, MIX + 3: 6}
    # all the way to the right, round to the one with gold
    seen = [i32(g, P.CH_PRESET)]
    for _ in range(40):
        now = step(g, "right")
        if now == seen[0]:
            break
        seen.append(now)
        if now in times or now in (5, NAMED[-1]) or now >= MIX:
            shown(g, "right", A, now, times.get(now, 0.0), 0, drivers.get(now))
            L.shot(g, out, "list_%d" % now) if now in (7, 5, MIX + 3) else None
    check("round: the one with gold again, left of it the new Mix", now == 7 and step(g, "left") == seen[-1], repr((now, seen[-1])))
    new = seen[-1]
    check("gold, silver, bronze, the other named presets, the other Mix of the seed, a new one", seen[:4] == [7, MIX + 3, 4, seen[3]] and seen[:-1] == list(order(A)) and new >= MIX and new not in (MIX + 3, MIX + 11), repr(seen))
    L.shot(g, out, "list_newmix")
    back = []
    for _ in range(3):
        back.append(step(g, "left"))
    check("left: back over them", back == list(order(A)[:-4:-1]), repr(back))
    check("right again: the same new one", [step(g, "right") for _ in range(3)] == [*order(A)[-2:], new])          # (3 steps back, 3 on)
    before = recs()
    check("no preset without a time became an entry", len(before) == len(ENTRIES) and [r[:5] for r in before] == [(d, s, p, round(t, 2), c) for d, s, p, t, c in ENTRIES], repr(before))
    TB.put(g, DRIVER)
    shown(g, "on the driver: the new Mix still", A, new, 0.0, 0)
    go_row(g, 2)
    shown(g, "down to the third", B, MIX + 40, B40, 2, 1)
    check("the first one shows its best again", same(rows(g)[:1], [row(1, 7, A7)]), repr(rows(g)))
    L.shot(g, out, "list_third")
    go_row(g, 0)
    shown(g, "back on the first: its best", A, 7, A7, 0, 5)
    step(g, "right")
    shown(g, "a Mix with a time", A, MIX + 3, A3, 0, 6)
    TB.put(g, P.CHL_ITEM_DELETE)
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    press(g, P.CONF_ITEM_NO, wait=1.0)
    shown(g, "Löschen, Abbrechen: the choice stays", A, MIX + 3, A3, 0, 6)
    open_level_and_back(g)
    go_row(g, 0)
    shown(g, "another tab and back: the best", A, 7, A7, 0, 5)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    open_list(g)
    TB.put(g, 0)
    # the choice of Zufall is another one
    TB.to_tab(g, P.CH_TAB_RANDOM)
    check("the preset of Zufall is its own", i32(g, P.CH_PRESET) != MIX + 3 or i32(g, P.CH_SEED0) != A, repr(i32(g, P.CH_PRESET)))


def open_level_and_back(g):
    TB.to_tab(g, P.CH_TAB_LEVEL)
    open_list(g)


def keys(g, out):
    open_list(g)
    go_row(g, 0)
    way = []
    for _ in range(4):
        TB.key(g, "up")
        way.append(C.sel(g))
    check("up from the first row: the driver, the preset, the tab, Zurück", way == [DRIVER, PRESET, LIST_TAB, P.CHL_ITEM_BACK], repr(way))
    way = []
    for _ in range(4):
        TB.key(g, "down")
        way.append(C.sel(g))
    check("down: the tab, the preset, the driver, the row", way == [LIST_TAB, PRESET, DRIVER, 0], repr(way))
    TB.put(g, PRESET)
    time.sleep(0.3)
    L.shot(g, out, "keys_preset")
    check("on the preset the row of the list is green", "120 230 120" in CS.raw_rows(g)[0], repr(CS.raw_rows(g)[0]))
    CP.hot(g, CP.DEL)
    shown(g, "Entf: 250 cc", A, P.TUNE_PRESET_DEFAULT, {4: A4, 7: A7}.get(P.TUNE_PRESET_DEFAULT, 0.0), 0)
    seen = set()
    for _ in range(12):
        now = i32(g, P.CH_PRESET)
        CP.hot(g, CP.R)
        seen.add(i32(g, P.CH_PRESET))
        check("R: another preset", i32(g, P.CH_PRESET) != now, repr((now, i32(g, P.CH_PRESET)))) if i32(g, P.CH_PRESET) == now else None
    check("R twelve times: different ones", len(seen) >= 5, repr(sorted(seen)))
    # on a new Mix: another new Mix, never one that the seed has
    right_end(g, order(A)[0])
    check("the right end: a Mix", i32(g, P.CH_PRESET) >= MIX)
    got = []
    for _ in range(10):
        CP.hot(g, CP.R)
        got.append(i32(g, P.CH_PRESET))
    check("R on it ten times: always a new Mix, none that the seed has", all(k >= MIX and k not in (MIX + 3, MIX + 11) for k in got) and len(set(got)) > 5, repr([CP.name_of(k) for k in got]))
    TB.put(g, PRESET)
    press(g, PRESET, wait=0.5)
    check("Enter on the preset stays on the page", g.menu_state() == P.PAGE_CHL, "%02X" % g.menu_state())
    # the driver of the entry
    TB.put(g, DRIVER)
    a = CP.drawn(g)[1]
    CP.side(g, "left" if a else "right", 0.4)
    check("the driver changes, the seed and the preset stay", CP.drawn(g)[1] != a and g.u32(P.CH_SEED0) == A and i32(g, P.CH_SAVED) == 0, repr(CP.drawn(g)))
    # a daily one
    go_row(g, 1)
    time.sleep(0.3)
    its = C.items(g, raw=True)
    check("a daily one: both rows are grey labels", its[PRESET][0] == 0 and its[DRIVER][0] == 0 and all("<color %s>" % P.CH_TAB_GREY in its[k][2] for k in (PRESET, DRIVER)), repr((its[PRESET], its[DRIVER])))
    L.shot(g, out, "keys_daily")
    was = drawn_all(g)
    CP.side(g, "right", 0.4)
    TB.key(g, "up")
    check("up from its row: the row above", C.sel(g) == 0, repr(C.sel(g)))
    go_row(g, 1)
    TB.put(g, LIST_TAB)
    TB.key(g, "down")
    check("down from the tab with a daily one: its row", C.sel(g) == 1 and drawn_all(g) == was, repr((C.sel(g), was, drawn_all(g))))
    check("nothing was written", [r[:5] for r in recs()] == [(d, s, p, round(t, 2), c) for d, s, p, t, c in ENTRIES], repr(recs()))


def drawn_all(g):
    return g.u32(P.CH_DAY), g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), CP.drawn(g)[2]


def mouse(g, out):
    open_list(g)
    go_row(g, 0)
    move, off, _, click = TB.mouse_tools(g)
    y = (P.CH_Y_PRESET + 14) * 0.88
    go_preset(g, order(A)[4])

    def scan():
        got = {}
        for x in range(150, 560, 3):
            move(float(x), y)
            s, arrow = struct.unpack("<ii", g.read(g.menu + 0x148, 8))
            if s == PRESET:
                got.setdefault(arrow, []).append(float(x))
        return got
    hits = scan()
    print("  the row of the preset: arrows at", {k: (v[0], v[-1]) for k, v in hits.items()})
    check("the mouse finds both arrows of the preset", {1, 2} <= set(hits), repr(hits.keys()))
    for arrow, k in ((1, -1), (1, -2), (2, -1), (2, 0), (2, 1)):
        v = scan().get(arrow, [0.0])                            # (the arrows stand beside the name)
        for _ in range(30):                                     # a busy PC draws the next picture late
            move(v[len(v) // 2], y)
            if C.sel(g) == PRESET:
                break
        click()
        want = order(A)[4 + k]
        check("a click on arrow %d: %s" % (arrow, CP.name_of(want)), i32(g, P.CH_PRESET) == want and g.u32(P.CH_SEED0) == A, repr(i32(g, P.CH_PRESET)))
    off()


def go_race(g, item, new=None):
    CP.start(g, item)
    t, state = CP.run(g)
    g.select(0)
    time.sleep(0.8)
    return round(t, 2)


def race(g, out):
    open_list(g)
    go_row(g, 0)
    p = next(k for k in NAMED[2:] if k not in (4, 7))
    go_preset(g, p)
    shown(g, "a preset that the entry has no time of", A, p, 0.0, 0)
    who = CP.drawn(g)[1]
    n = len(recs())
    t = go_race(g, P.CHL_ITEM_NEXT)
    r = recs()
    check("the race made one entry more, at the end, with its time and driver", len(r) == n + 1 and r[-1][:3] == (0, A, p) and abs(r[-1][3] - t) < 0.02 and r[-1][4] == who, "%r, run %r" % (r[-1], t))
    check("its phantom", os.path.exists(phantom(A, p)))
    check("the other entries are as before", [x[:5] for x in r[:n]] == [(d, s, q, round(x, 2), c) for d, s, q, x, c in ENTRIES], repr(r))
    CP.again(g)
    CP.go(g)
    time.sleep(0.5)
    check("again: the phantom of the run", CP.ghost(g)[:2] == (True, who), repr(CP.ghost(g)))
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    CP.run(g)
    g.select(0)
    time.sleep(0.8)
    best = recs()[-1][3]
    check("the second run: still one entry, the faster time", len(recs()) == n + 1 and best <= round(t, 2) + 0.01, repr(recs()[-1]))
    F.leave(g)
    time.sleep(1.0)
    if g.menu_state() != P.PAGE_CHL:
        open_list(g)
        go_row(g, 0)
    shown(g, "back on the list", A, p, best, 0, who)
    # a new Mix
    right_end(g, order(A)[0])
    new = i32(g, P.CH_PRESET)
    t = go_race(g, P.CHL_ITEM_NEXT)
    check("a new Mix: an entry of its own", recs()[-1][:3] == (0, A, new) and abs(recs()[-1][3] - t) < 0.02 and os.path.exists(phantom(A, new)), repr(recs()[-1]))
    F.leave(g)
    time.sleep(1.0)
    if g.menu_state() != P.PAGE_CHL:
        open_list(g)
        go_row(g, 0)
    shown(g, "back: the Mix with its time", A, new, recs()[-1][3], 0, who)
    go_preset(g, order(A)[0])
    got = [i32(g, P.CH_PRESET)]
    while len(got) < 90:
        got.append(step(g, "right"))
        if got[-1] == got[0]:
            break
    check("the picker in the order of the medals now, with a fourth, new Mix", got[:-2] == list(order(A)) and got[-2] >= MIX and got[-2] not in order(A), repr((got, order(A))))
    go_row(g, 2)
    check("another entry selected: the row has the best one", same(rows(g)[:1], [row(1, order(A)[0], next(x[3] for x in recs() if x[1:3] == (A, order(A)[0])))]), repr(rows(g)[:1]))


def save_item(g):
    return C.plain(C.items(g, raw=True)[P.CH_ITEM_SAVE][2])


def zufall(g, out):
    saved, save = C.plain(F.TEXT[P.TXT_CH_SAVED]), C.plain(F.TEXT[P.TXT_CH_SAVE])
    TB.to_tab(g, P.CH_TAB_RANDOM)
    for p in (9, 6):
        CP.choose(g, p, 1)
        CP.seed_page(g, B)
        check("a saved seed with %s: 'Gespeichert'" % CP.name_of(p), save_item(g) == saved and C.items(g)[P.CH_ITEM_SAVE][0] == 0, repr(save_item(g)))
        L.shot(g, out, "zufall_%d" % p)
    check("looking at it writes nothing", recs() == [(0, B, 9, 31.5, 3)], repr(recs()))
    t = go_race(g, P.CH_ITEM_NEXT)
    r = recs()
    check("a race with the other preset is kept with the entry", len(r) == 2 and r[1][:3] == (0, B, 6) and abs(r[1][3] - t) < 0.02 and r[1][4] == 1 and os.path.exists(phantom(B, 6)), repr(r))
    F.leave(g)
    time.sleep(1.0)
    open_list(g)
    check("one place in the list", g.u32(P.CHL_COUNT) == 1, repr(g.u32(P.CHL_COUNT)))
    p = best(B)
    shown(g, "Gespeicherte: the preset driven best", B, p, {6: r[1][3], 9: 31.5}[p], 0, {6: 1, 9: 3}[p])
    # a run with one preset, then "Speichern" with another
    TB.to_tab(g, P.CH_TAB_RANDOM)
    CP.choose(g, 4, 2)
    CP.seed_page(g, D)
    check("a new seed: 'Speichern'", save_item(g) == save, repr(save_item(g)))
    t = go_race(g, P.CH_ITEM_NEXT)
    check("not saved yet", len(recs()) == 2)
    F.leave(g)
    time.sleep(1.0)
    TB.to_tab(g, P.CH_TAB_RANDOM) if g.menu_state() != P.PAGE_CH else None
    if g.u32(P.CH_SEED0) != D:
        CP.seed_page(g, D)
    CP.choose(g, 11, 2)
    if g.u32(P.CH_SEED0) != D:
        CP.seed_page(g, D)
    check("the other preset of the seed drawn", (g.u32(P.CH_SEED0), i32(g, P.CH_PRESET)) == (D, 11), repr((g.u32(P.CH_SEED0), i32(g, P.CH_PRESET))))
    press(g, P.CH_ITEM_SAVE, wait=0.6)
    r = recs()
    check("'Speichern' keeps the run with the first preset too", len(r) == 4 and r[2][:3] == (0, D, 4) and abs(r[2][3] - t) < 0.02 and r[2][4] == 2 and r[3][:4] == (0, D, 11, 0.0) and os.path.exists(phantom(D, 4)), repr(r))
    check("... and stays with the one chosen", (g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), i32(g, P.CH_SAVED), save_item(g)) == (D, 11, 1, saved))
    CP.choose(g, 4, 2)
    check("the first one has its time", i32(g, P.CH_PRESET) == 4 and abs(f32(g, P.CH_BEST) - t) < 0.02 and g.u32(P.CH_BESTCHAR) == 2, repr((i32(g, P.CH_PRESET), f32(g, P.CH_BEST))))
    open_list(g)
    shown(g, "Gespeicherte: the one that was driven", D, 4, r[2][3], 1, 2)


def delete(g, out):
    drivers = os.path.join(T.GAME, P.STR_DR_FILE)
    open_list(g)
    go_row(g, 4)
    ask = lambda: next((C.plain(t) for typ, y, t in C.items(g, raw=True) if typ == 0 and round(y) == P.CONF_Y_ALL), None)
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    check("a seed with one preset: the question as before", g.menu_state() == P.PAGE_CONF and ask() is None, repr(ask()))
    L.shot(g, out, "delete_one")
    press(g, P.CONF_ITEM_NO, wait=0.8)
    go_row(g, 0)
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    want = C.plain(F.TEXT[P.TXT_CONF_CHL_ALL] % 4)
    check("a seed with four: the question says so", ask() == want, repr((ask(), want)))
    L.shot(g, out, "delete_all")
    press(g, P.CONF_ITEM_NO, wait=0.8)
    check("Abbrechen: all of them stay", len(recs()) == len(ENTRIES) and g.u32(P.CHL_COUNT) == 5)
    # the third place, in the middle
    go_row(g, 2)
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    press(g, P.CONF_ITEM_YES, wait=1.0)
    r = recs()
    left = [(d, s, p, round(t, 2), c) for d, s, p, t, c in ENTRIES if s != B]
    check("'Ja, löschen': both presets of the seed are gone, the others stay in their order", [x[:5] for x in r] == left, repr(r))
    check("their phantoms too, no other", not any(os.path.exists(phantom(B, p)) for p in (9, MIX + 40)) and all(os.path.exists(phantom(A, p)) for p in (4, 7, MIX + 3)))
    got = rows(g)
    check("four places, the numbers close up", g.u32(P.CHL_COUNT) == 4 and [x[0] for x in got] == [no(k + 1) for k in range(4)] and same(got[3:], [row(4, 11, 0)]), repr(got))
    go_row(g, 0)
    shown(g, "the first one as before", A, 7, A7, 0, 5)
    press(g, P.CHL_ITEM_DELETE, wait=1.0)
    press(g, P.CONF_ITEM_YES, wait=1.0)
    check("the first seed with its four presets", [x[1] for x in recs()] == [P.challenge_daily_seed(DAY), P.challenge_daily_seed(DAY - 1), D], repr(recs()))
    check("no phantom left of it", not [f for f in os.listdir(T.PH) if f.startswith("chal-%d" % A)])
    for _ in range(3):
        press(g, P.CHL_ITEM_DELETE, wait=1.0)
        press(g, P.CONF_ITEM_YES, wait=1.0)
    check("all deleted: the empty list", recs() == [] and g.u32(P.CHL_COUNT) == 0 and g.menu_state() == P.PAGE_CHL, repr(recs()))
    its = C.items(g, raw=True)
    check("... without rows to choose", its[PRESET][0] == 0 and its[DRIVER][0] == 0, repr((its[PRESET], its[DRIVER])))
    grey = lambda n: (0, C.plain(F.TEXT[P.TXT_GREY] % F.TEXT[n]))
    check("... 'Löschen' and 'Weiter' grey, 'Seed eingeben' selected", [(its[k][0], its[k][2]) for k in (P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT)] == [grey(P.TXT_CHL_DELETE), grey(P.TXT_NEXT)] and C.sel(g) == P.CHL_ITEM_SEED, repr((its[P.CHL_ITEM_SEED:P.CHL_ITEM_BACK + 1], C.sel(g))))
    seen = {}
    for start in (P.CHL_ITEM_SEED, P.CHL_ITEM_BACK, P.CHL_ITEM_TAB0 + P.CH_TAB_LIST):
        for way in ("left", "right", "up", "down") if start < P.CHL_ITEM_TAB0 else ("up", "down"):
            g.write(g.menu + 0x148, struct.pack("<i", start))
            time.sleep(0.15)
            seen[start, way] = TB.key(g, way) and C.sel(g) or C.sel(g)
    check("... the keys never reach the grey ones", all(its[k][0] == 1 for k in seen.values()), repr(seen))
    L.shot(g, out, "delete_empty")
    CP.G_kill_race(g)
    open_list(g)
    check("after a restart too", g.u32(P.CHL_COUNT) == 0 and g.menu_state() == P.PAGE_CHL)


SEEDS = [P.CH_SEED_FIRST + (k * 7919 + 13) % P.CH_SEED_COUNT for k in range(300)]
MANY = [(0, SEEDS[k], 5, 30.0 + k / 10, k % 7) for k in range(300)] + [(0, SEEDS[299 - k], 8, 0.0 if k % 2 else 33.0 + k / 10, k % 7) for k in range(300)]


def many(g, out):
    t0 = time.time()
    TB.to_tab(g, P.CH_TAB_LIST)
    print("  the list opened after %.2f s" % (time.time() - t0))
    check("300 places of 600 entries", g.u32(P.CHL_COUNT) == 300 and g.u32(P.CHL_SEL) == 299, repr((g.u32(P.CHL_COUNT), g.u32(P.CHL_SEL))))
    def want(k):
        one, two = MANY[k], MANY[300 + 299 - k]
        got = P.challenge_saved_order({x[2]: medal_of(x[1], x[2], x[3]) for x in (one, two) if x[3]})[0]
        return row(k + 1, got, next(x[3] for x in (one, two) if x[2] == got))
    for _ in range(5):
        top = g.u32(P.CHL_TOP)
        check("the rows from %d on" % (top + 1), same(rows(g), [want(k) for k in range(top, min(top + 8, 300))]), repr(rows(g)[:3]))
        TB.put(g, 0)
        TB.key(g, "left")
    L.shot(g, out, "many")
    TB.put(g, PRESET)
    for _ in range(2):
        step(g, "right")
    n0 = i32(g, P.CH_PRESET)
    g.write(TB.O.MENU_INJ + 4 * TB.O.KEYS["right"], struct.pack("<f", 1.0))
    t0 = time.perf_counter()
    while i32(g, P.CH_PRESET) == n0 and time.perf_counter() - t0 < 10:
        time.sleep(0.001)
    while round(f32(g, P.CH_BEST), 2) != 0 and time.perf_counter() - t0 < 1:
        time.sleep(0.001)
    print("  a step of the picker: %.0f ms" % ((time.perf_counter() - t0) * 1000))
    TB.put(g, 3)
    k = g.u32(P.CHL_SEL)
    time.sleep(0.3)
    k = g.u32(P.CHL_SEL)
    t0 = time.time()
    press(g, P.CHL_ITEM_DELETE, wait=0.8)
    press(g, P.CONF_ITEM_YES, wait=0.8)
    check("one in the middle deleted: both of its presets, no other", [x[:3] for x in recs()] == [(0, s, p) for _, s, p, _, _ in MANY if s != SEEDS[k]], repr((k, len(recs()))))
    check("299 places", g.u32(P.CHL_COUNT) == 299)
    CP.G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_LIST)
    time.sleep(0.4)
    check("after a restart", g.u32(P.CHL_COUNT) == 299 and same(rows(g)[-1:], [(no(299),) + want(299)[1:]]), repr(rows(g)))


def old_game(build, fn):
    """fn(g) in the test game of another build, on the files as they are."""
    exe = os.path.join(T.GAME, "ch_old.exe")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    g = G.Game(exe)
    try:
        fn(g)
    finally:
        g.kill()
        time.sleep(1.0)
        gametexts.restore(kept_texts)
        os.remove(exe)


def old(g, out, build):
    """g: the function that starts the new game."""
    os.remove(FILE) if os.path.exists(FILE) else None
    want = []

    def write(o):
        o.page(P.PAGE_MODE)                                     # (its pages have other numbers for their items, but not page 22h)
        time.sleep(0.4)
        press(o, P.MODE_ITEM_CH)
        o.page(P.PAGE_CH)
        time.sleep(0.6)
        press(o, P.CH_ITEM_RANDOM)
        src = os.path.join(T.PH, sorted(f for f in os.listdir(T.PH) if not f.startswith("chal"))[0])
        for seed, preset, t in ((A, 4, 0.0), (B, 9, 31.5), (A, 7, 22.22), (D, 11, 0.0), (A, 15, 0.0), (B, 3, 33.3)):
            CP.choose(o, preset, 1)
            CP.seed_page(o, seed)
            if t:
                shutil.copyfile(src, os.path.join(T.PH, "chal-current.mhk2"))
                o.write(P.CH_BEST, struct.pack("<f", t))
            press(o, P.CH_ITEM_SAVE, wait=0.6)
            want.append((0, seed, preset, t))
    old_game(build, write)
    raw = open(FILE, "rb").read()
    r = recs()
    check("the old build wrote %d entries, with a speed" % len(want), [x[:4] for x in r] == want and struct.unpack_from("<i", raw, 24)[0] > 20, repr(r))
    g = g()
    try:
        open_list(g)
        got = rows(g)
        check("three places by the oldest, each with the preset driven best", same(got, [row(1, 7, 22.22), row(2, best(B), {9: 31.5, 3: 33.3}[best(B)]), row(3, 11, 0)]), repr(got))
        L.shot(g, out, "old")
        check("opening the list does not change the file", open(FILE, "rb").read() == raw)
        go_row(g, 0)
        shown(g, "its older time", A, 7, 22.22, 0)
        go_row(g, 1)
        seen = {}
        for key in ("left", "right"):
            for _ in range(30):
                now = i32(g, P.CH_PRESET)
                seen[now] = round(f32(g, P.CH_BEST), 2)
                if step(g, key) == now:
                    break
        check("both times of the second one", {p: t for p, t in seen.items() if t} == {9: 31.5, 3: 33.3}, repr(seen))
        check("every entry is still there", [x[:4] for x in recs()] == want, repr(recs()))
    finally:
        g.kill()
        time.sleep(1.0)


def release(g, out, build):
    os.remove(FILE) if os.path.exists(FILE) else None
    path = os.path.join(T.GAME, "data", "Phantom", "challenges.dat")

    def write(o):
        o.page(P.PAGE_CH)
        time.sleep(0.8)
        for _ in range(3):
            press(o, 0, wait=0.6)         # 1.13: items 0 "Zufall", 3 "Speichern"
            press(o, 3, wait=0.6)
    try:
        old_game(build, write)
        raw = open(path, "rb").read() if os.path.exists(path) else b""
        check("the release wrote its list", len(raw) == 3 * 32, repr(len(raw)))
        g = g()
        try:
            open_list(g)
            check("the new build: an empty list, the file of the release as it was", g.u32(P.CHL_COUNT) == 0 and open(path, "rb").read() == raw, repr(g.u32(P.CHL_COUNT)))
            TB.to_tab(g, P.CH_TAB_RANDOM)
            press(g, P.CH_ITEM_SAVE, wait=0.6)
            check("a new one is saved beside it", len(recs()) == 1 and open(path, "rb").read() == raw)
        finally:
            g.kill()
            time.sleep(1.0)
    finally:
        os.remove(path) if os.path.exists(path) else None


def main():
    global NO
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    NO = re.sub(r"%s", "", re.sub(r"<[^>]*>", "", F.TEXT[P.TXT_CHL_ROW].split("<color 0 0 0 0>")[0])).strip()
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)

    def new_game():
        g = G.Game(C.MOUSE_EXE)
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        return g
    try:
        for part in sys.argv[3:] or ("list", "keys", "mouse", "race", "stay", "zufall", "delete", "many", "year", "head"):
            print("==", part, flush=True)
            part, _, arg = part.partition(":")
            T.restore(tour=True)
            if arg:
                globals()[part](new_game, out, arg)
                continue
            files(part)
            g = new_game()
            try:
                globals()[{"list": "list_"}.get(part, part)](g, out)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith(("level-", "month-", "chal")):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
