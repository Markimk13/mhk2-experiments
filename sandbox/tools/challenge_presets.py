"""The preset and the driver of a random challenge (patch 1.14, issue #45) in a sandbox game (no keyboard, focus or mouse of the user).

usage: challenge_presets.py <build dir> <out dir> [look] [keys] [race] [medals] [pairs] [nomedal] [old] [gone] [days] [mix] [most]     (all without a word)

<build dir>: a build of the working tree, German or English (a folder with "_en" in its name). Pictures in <out dir>.

look:   the page with every preset and driver, the longest names; the daily challenge with a tuning set and with a preset; the list, the
        question before a delete. Look at the pictures.
keys:   up and down through tab, preset, driver, "Weiter" and back; left / right, R, Entf, a click on an arrow, a click on the text;
        the choice is kept over new draws, the other tabs, a typed seed, "Zurück", a race and the end of the game; Gespeicherte: the
        entry's preset, the row of the driver.
race:   one seed with two presets: the kart's values in the race, no phantom of the other preset, two best times, two entries, two
        files. The phantom shows who drove it, after "Rennen wiederholen" too. The medal times of the preset on the page, the pause
        page and in the race recorder's data; the result with gold.
medals: medals per preset, the same for every driver, as in Python; the list's best times in the colour of their medal.
pairs:  the medals of the pairs measured last (Schwergewicht on Fabrik, Glatteis on Bergwerk, Mondfahrt on Winter) on the page, as in Python.
nomedal: a pair of preset and track without a lap time: no medals anywhere. Since 1.14-pre260 every pair has one, so the test sets the
        lap time of Glatteis on Bergwerk to 0 in the running game.
old:    what builds before this left behind (challenges3.dat, the marker DAY3, phantoms): nothing of it shows.
gone:   a preset that no challenge has (an own one of the tuning class, a damaged number) as the kept choice and in the list: 250 cc,
        without its time and phantom; such an entry is deleted with its phantom.
days:   30 days whose daily draw skipped the place of Maximale Energie and 30 others, drawn by the game as entries of the list, against Python.
mix:    the Mix at the end of the presets: the seed's first one, R and coming back give the next ones, a typed seed and a new one start again,
        driver, Q / E, saved, opened from the list, race, result, pause page.
most:   Maximale Energie: chosen, no medals on any page, saved, raced, its time and phantom there again.
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import pause_look as PL

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
PRESET, DRIVER, MODE = P.CH_ITEM_ROW0, P.CH_ITEM_ROW0 + 1, P.CH_ITEM_MODE
NAMES = [n for n, _ in P.TUNE_PRESETS]        # the named presets that a random challenge may have
MIX = P.CH_PRESET_MIX                         # this and the 63 numbers behind it: the Mixes
MOST = P.CH_N_PRESETS                         # Maximale Energie: only on Zufall, without medals
GONE = len(NAMES)                             # the first own preset of the tuning class: has a number, but is no challenge's
LONG = NAMES.index("Schwergewicht")
DEFAULT = P.TUNE_PRESET_DEFAULT
MAXI = 0x2AC                                  # Car: the phantom's flag


def lines(g):
    return [C.plain(s) for _, _, s in C.items(g, raw=True)]


def drawn(g):
    """(preset, driver, values) as the game has them."""
    return i32(g, P.CH_PRESET), g.u32(g.gp + 0x58), F.settings_of(g)["values"]


def name_of(k):
    return "Mix %d" % (k - MIX + 1) if k >= MIX else NAMES[k]


def values_of(k):
    return P.challenge_values(k ^ MIX)


def place(k):
    """The entry of the row "Vorlage" that preset k has: one for all the Mixes."""
    return min(k, MIX)


def is_drawn(g, what, preset, char, seed=None):
    got, day = drawn(g), g.u32(P.CH_DAY)
    check("%s: %s, %s%s" % (what, name_of(preset), F.CHARS[char], ", seed %d" % seed if seed else ""),
          got == (preset, char, values_of(preset)) and seed in (None, g.u32(P.CH_SEED0)) and day == 0
          and i32(g, P.CH_SET) == preset ^ MIX, "%r, seed %d" % (got, g.u32(P.CH_SEED0)))


def side(g, key, wait=0.25):
    g.write(TB.O.MENU_INJ + 4 * TB.O.KEYS[key], struct.pack("<f", 1.0))
    time.sleep(wait)


def hot(g, bit, wait=0.3):
    g.write(P.REP_INJ, struct.pack("<I", 1 << bit))
    time.sleep(0.15)                                           # (a busy PC draws the next picture late; held: once)
    g.write(P.REP_INJ, struct.pack("<I", 0))
    time.sleep(wait)


R, DEL = 10, 11


def seed_page(g, seed):
    press(g, TB.first(g) + TB.SEED, wait=0.5)
    raw = b"%d" % seed
    s = bytearray(g.read(g.menu + 0x17C, 0x1C))
    s[4:5 + len(raw)] = raw + b"\0"
    struct.pack_into("<II", s, 0x14, len(raw), 15)
    g.write(g.menu + 0x17C, bytes(s))
    g.write(g.menu + 0x174, struct.pack("<i", len(raw)))
    press(g, 0, wait=0.5)


def after(at, was, k):
    """The preset (at 0) or the driver (at 1) k steps to the right of `was`, at most the last or first one: the presets go in the order of *Erweitert* > *Tuning*."""
    order = P.CH_PRESET_ORDER if at == 0 else tuple(range(7))
    return order[min(max(order.index(was) + k, 0), len(order) - 1)]


def choose(g, preset, char):
    """On Zufall: the preset (MIX: whichever Mix comes) and the driver with the left or right key (the rows stop at both ends)."""
    g.write(g.menu + 0x150, struct.pack("<f", 1e-6))            # a mouse moved before lets go (it is shown for 3 s)
    time.sleep(0.05)
    for item, want, n, at in ((PRESET, place(preset), len(P.CH_PRESET_ORDER), 0), (DRIVER, char, 7, 1)):
        TB.put(g, item)
        order = P.CH_PRESET_ORDER if at == 0 else tuple(range(7))
        for _ in range(n):
            now = place(drawn(g)[at])
            if now == want:
                break
            side(g, "right" if order.index(now) < order.index(want) else "left", 0.15)


def look(g, out, build):
    shot = lambda name: (time.sleep(0.25), g.shot(os.path.join(out, "look_%s.png" % name)))
    TB.to_tab(g, P.CH_TAB_DAILY)
    today = i32(g, P.CH_PRESET)
    shot("daily_preset" if today >= 0 else "daily_set")
    print("  today:", lines(g))
    # the other kind of day
    lab, day = F.labels(build), g.u32(P.CH_DAY)
    other = next(d for d in range(day + 1, day + 9)
                 if (P.challenge_day_tuning(d, P.challenge_daily_seed(d) // 100000 - 1)[1] >= P.CH_SET_COUNT) != (today >= 0))
    # what wk_load does, for another day
    b = lambda v: struct.pack("<I", v & 0xFFFFFFFF)
    code = b"\x60\xBD" + b(lab["tune_T"]) + b"\x8B\x1D" + b(P.GP_POINTER) + b"\xB8" + b(P.challenge_daily_seed(other)) + b"\xB9" + b(lab["ch_draw"]) + b"\xFF\xD1\xB9" + b(lab["chl_find"]) + b"\xFF\xD1\x61\xC3"
    import challenge_seeds as S
    mem = S.Batch(g, lab).code                                   # the zeros behind the patch's own code: no new memory in the game
    g.write(mem, code)
    g.write(P.CH_DAY, b(other))
    g.write(C.km_field("km_wktoday", C.MOUSE_EXE), b(other))         # (the page draws the day selected)
    g.write(C.km_field("km_wkday", C.MOUSE_EXE), b(other))
    g.r.call(mem)
    g.page(P.PAGE_WK)
    shot("daily_set" if today >= 0 else "daily_preset")
    print("  another day:", lines(g))
    want = P.challenge_draw(P.challenge_daily_seed(other), other)
    check("another day: drawn as in Python", (g.u32(g.gp + 0x20), g.u32(g.gp + 0x58), drawn(g)[2]) == (want[0], want[3], want[4]))
    its = C.items(g, raw=True)
    check("a daily challenge: labels, no arrows", [typ for typ, y, _ in its if round(y) in (P.CH_Y_PRESET, P.CH_Y_DRIVER)] == [0, 0], repr(its))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    check("Zufall: two rows with arrows", [C.items(g, raw=True)[k][0] for k in (PRESET, DRIVER)] == [3, 3])
    shot("random_tab")
    for preset in range(len(NAMES)):
        char = preset % 7
        choose(g, preset, char)
        is_drawn(g, "chosen", preset, char)
        TB.put(g, (PRESET, DRIVER)[preset & 1])
        time.sleep(0.4)
        text = lines(g)
        check("... on the page", F.CHARS[char] in text[DRIVER] and any(c in text[PRESET] for c in (NAMES[preset], ":")), repr(text[PRESET:DRIVER + 1]))
        shot("random_%02d" % preset)
    press(g, P.CH_ITEM_SAVE)
    shot("random_saved")
    TB.to_tab(g, P.CH_TAB_LIST)
    shot("list_tab")
    for k in range(6):
        TB.key(g, "down")
        shot("list_%d" % k)
    TB.put(g, P.CHL_ITEM_DRIVER)
    time.sleep(0.4)
    shot("list_driver")
    print("  list:", lines(g))
    press(g, P.CHL_ITEM_DELETE)
    shot("question")
    press(g, P.CONF_ITEM_NO)


def keys(g, out, build):
    own = g.u32(g.gp + 0x58)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    is_drawn(g, "the first time: 250 cc and the player's own driver", DEFAULT, own)
    seen = []
    for key in ("down",) * 6:
        TB.key(g, key)
        seen.append(C.sel(g))
    check("down: preset, driver, the choice, Weiter, Zurück, the tab", seen == [PRESET, DRIVER, MODE, P.CH_ITEM_NEXT, P.CH_ITEM_BACK, P.CH_ITEM_RANDOM], repr(seen))
    seen = []
    for key in ("up",) * 6:
        TB.key(g, key)
        seen.append(C.sel(g))
    check("up: Zurück, the button above it, the choice, driver, preset, the tab", seen[0] == P.CH_ITEM_BACK and seen[1] in (P.CH_ITEM_SEED, P.CH_ITEM_SAVE, P.CH_ITEM_NEXT)
          and seen[2:] == [MODE, DRIVER, PRESET, P.CH_ITEM_RANDOM], repr(seen))
    for item in (P.CH_ITEM_SEED, P.CH_ITEM_SAVE, P.CH_ITEM_NEXT):
        TB.put(g, item)
        TB.key(g, "up")
        check("up from button %d: the choice" % item, C.sel(g) == MODE, repr(TB.where(g)))
    press(g, P.CH_ITEM_RANDOM)
    check("Enter on the active tab: the preset", C.sel(g) == PRESET, repr(TB.where(g)))
    seed = g.u32(P.CH_SEED0)
    # left and right, to both ends and no further (menu rule 16)
    for item, n, at, start in ((PRESET, len(P.CH_PRESET_ORDER), 0, DEFAULT), (DRIVER, 7, 1, own)):
        TB.put(g, item)
        got = []
        for _ in range(n):
            side(g, "right", 0.15)
            got.append(place(drawn(g)[at]))
        check("item %d: right goes on to the last of %d and stops" % (item, n), got == [after(at, start, 1 + k) for k in range(n)], repr(got))
        got, last = [], after(at, start, n)
        for _ in range(n + 1):
            side(g, "left", 0.15)
            got.append(drawn(g)[at])
        check("item %d: left goes back to the first one and stops" % item, got == [after(at, last, -1 - k) for k in range(n + 1)], repr(got))
        check("... the item stays selected, the same stretch", (C.sel(g), g.u32(P.CH_SEED0)) == (item, seed), repr(TB.where(g)))
        got = []
        for _ in range(30):
            hot(g, R, 0.1)
            got.append(drawn(g)[at])
        check("R: %d different ones, always another" % len(set(got)), len(set(got)) > min(n, 12) * 0.6 and all(a != b for a, b in zip(got, got[1:])), repr(got))
        hot(g, DEL)
        check("Entf: the default", drawn(g)[at] == start and C.sel(g) == item, repr(drawn(g)))
    before = TB.where(g), drawn(g)
    for item in (P.CH_ITEM_RANDOM, P.CH_ITEM_SEED, P.CH_ITEM_NEXT, P.CH_ITEM_BACK):
        TB.put(g, item)
        hot(g, R)
        hot(g, DEL)
    TB.put(g, DRIVER)
    check("R and Entf do nothing on the tabs and buttons, and nothing later", (TB.where(g), drawn(g)) == before, "%r, %r" % (before, (TB.where(g), drawn(g))))
    # the mouse
    mouse, off, _, click = TB.mouse_tools(g)
    for item, at in ((PRESET, 0), (DRIVER, 1)):
        y = (C.items(g, raw=True)[item][1] + 14) * 0.88
        hits = {}
        for x in range(60, 640, 3):
            mouse(float(x), y)
            s, arrow = struct.unpack("<ii", g.read(g.menu + 0x148, 8))
            if s == item:
                hits.setdefault(arrow, []).append(float(x))
        print("  item %d: arrows at" % item, {k: (v[0], v[-1]) for k, v in hits.items()})
        check("item %d: the mouse finds both arrows" % item, 1 in hits and 2 in hits, repr(hits.keys()))
        for arrow, step in ((2, 1), (1, -1)):
            if arrow not in hits:
                continue
            was = drawn(g)[at]
            spot = sum(hits[arrow]) / len(hits[arrow])
            for _ in range(20):                                 # a busy PC draws the next picture late
                mouse(spot, y)
                time.sleep(0.05)
                if struct.unpack("<ii", g.read(g.menu + 0x148, 8)) == (item, arrow):
                    break
            click()
            check("... a click on arrow %d: %+d" % (arrow, step), drawn(g)[at] == after(at, was, step), "%d -> %d" % (was, drawn(g)[at]))
        off()
    # kept
    choose(g, 6, 3)
    is_drawn(g, "chosen", 6, 3)
    TB.to_tab(g, P.CH_TAB_DAILY)
    day = drawn(g)
    want = P.challenge_draw(P.challenge_daily_seed(g.u32(P.CH_DAY)), g.u32(P.CH_DAY))
    check("Täglich: its own driver and values", day[1:] == want[3:], repr(day))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    is_drawn(g, "Zufall again", 6, 3)
    seed_page(g, 341720)
    is_drawn(g, "a typed seed", 6, 3, 341720)
    TB.to_tab(g, P.CH_TAB_LIST)
    n = g.u32(P.CHL_COUNT)
    for k in range(n):
        TB.to_entry(g, k)
        seed_, _, preset, _ = D.SAVED[k]
        if seed_:
            is_drawn(g, "entry %d: its preset, the chosen driver" % k, preset, 3, seed_)
        else:
            check("entry %d: the daily one, a label for the driver" % k, g.u32(P.CH_DAY) == D.TODAY and C.items(g, raw=True)[P.CHL_ITEM_DRIVER][0] == 0)
    TB.to_entry(g, 0)
    TB.key(g, "up")
    check("up from the first entry: the driver", C.sel(g) == P.CHL_ITEM_DRIVER, repr(TB.where(g)))
    side(g, "right")
    is_drawn(g, "the next driver there", D.SAVED[0][2], 4, D.SAVED[0][0])
    check("... the entry and the row stay selected", (C.sel(g), g.u32(P.CHL_SEL)) == (P.CHL_ITEM_DRIVER, 0), repr(TB.where(g)))
    hot(g, R)
    check("R there: another driver", drawn(g)[1] != 4)
    hot(g, DEL)
    is_drawn(g, "Entf there: the player's own", D.SAVED[0][2], own)
    side(g, "right")
    TB.key(g, "down")
    check("down: the entry", (C.sel(g), g.u32(P.CHL_SEL)) == (0, 0), repr(TB.where(g)))
    TB.to_entry(g, n - 1)
    TB.key(g, "down")
    check("down from the last one: Weiter", C.sel(g) == P.CHL_ITEM_NEXT, repr(TB.where(g)))
    TB.key(g, "up")
    check("up from it: the entry", (C.sel(g), g.u32(P.CHL_SEL)) == ((n - 1) % P.CHL_ROWS, n - 1), repr(TB.where(g)))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    is_drawn(g, "Zufall: the preset chosen there, the driver chosen in the list", 6, (own + 1) % 7)
    press(g, P.CH_ITEM_BACK)
    check("'Zurück': the player's own driver is back", g.u32(g.gp + 0x58) == own and g.u32(P.CH_ACTIVE) == 0)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    is_drawn(g, "the challenges again", 6, (own + 1) % 7)


def start(g, item=None):
    n0 = g.init_count()
    press(g, TB.first(g) + TB.NEXT if item is None else item, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.2)
    check("the race loads", g.init_count() != n0)
    g.write(P.CH_LEN, struct.pack("<f", 0.006))


def go(g):
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) <= 0.0 and time.time() - t0 < 60:
        time.sleep(0.03)


def ghost(g):
    """(there is a phantom, its character, the name of its model's folder)"""
    cm = g.u32(0x5E8520)
    for a in range(g.u32(cm + 0x10), g.u32(cm + 0x14), 4):
        car = g.u32(a)
        if car and g.read(car + MAXI, 1)[0] == 1:
            return bool(g.read(g.gp + 0x54, 1)[0]), i32(g, car + 0x330), TB.C.O.read_str(g.h, car + 0x280)
    return bool(g.read(g.gp + 0x54, 1)[0]), None, None


def run(g, wait=0.0):
    """Drives the short stretch from the countdown to the result; returns the run's time."""
    go(g)
    time.sleep(wait)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    ok, state = F.finish_state(g)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    check("the stretch is finished", ok)
    return f32(g, g.gp + P.PHANTOM_RUN + 0x58), state


def again(g):
    """"Rennen wiederholen" on the result list; returns in the countdown."""
    g.select(0)
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) > 0.0 and time.time() - t0 < 30:
        time.sleep(0.02)
    time.sleep(1.0)
    g.write(P.CH_LEN, struct.pack("<f", 0.006))


def leave(g):
    F.leave(g)
    F.to_main(g)


KART = {"mass": 20.0, "grip": 2.2, "steering angle": 40.0, "downforce": 0.5, "gravity": -19.62}      # Moorhuhn, at 100 %
SEED = 341720


def race(g, out, build):
    shot = lambda name: g.shot(os.path.join(out, "race_%s.png" % name))
    a, b = NAMES.index("Rakete"), NAMES.index("Jupiter")
    lst = os.path.join(T.GAME, P.STR_CHL_FILE)
    phantom = lambda preset: os.path.join(T.PH, "chal-%d-%d.mhk2" % (SEED, preset))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, a, 0)
    seed_page(g, SEED)
    is_drawn(g, "typed", a, 0, SEED)
    gold = F.medals_check(g, SEED, "typed")
    check("the medals on the page, no best time", any(all(F.time_text(m) in s for m in gold) for s in lines(g)) and f32(g, P.CH_BEST) == 0, repr(lines(g)))
    start(g)
    check("no phantom", not ghost(g)[0], repr(ghost(g)))
    for name, preset in ((NAMES[a], a),):
        v, car = P.TUNE_PRESETS[preset][1], C.car_values(g)
        print("  the kart:", car)
        want = {"grip": KART["grip"] * v[2] / 100, "mass": KART["mass"] * v[3] / 100, "steering angle": KART["steering angle"] * v[5] / 100,
                "downforce": KART["downforce"] * v[6] / 100, "gravity": KART["gravity"] * v[7] / 100, "diff ratio": 6 / (v[0] / 100)}
        got = {k: car[k][0] if isinstance(car[k], tuple) else car[k] for k in want}
        check("the kart has the values of %s" % name, all(abs(got[k] - want[k]) < 0.01 for k in want), "%r, wanted %r" % (got, want))
    go(g)
    time.sleep(0.6)
    shot("hud_nobest")
    t1, state = run(g, 1.5)                                     # slow
    time.sleep(1.0)
    shot("result")
    print("  result:", F.overlay_texts(g))
    check("the result: gold (the shortened stretch)", any("Gold" in t for t in F.overlay_texts(g)), repr(F.overlay_texts(g)))
    check("the driver cheers", state == 3, repr(state))
    st = F.ch_stats(g)
    check("the stats: one challenge with gold", st == (1, 1, 0, 0, 0), repr(st))
    g.select(0)
    time.sleep(1.0)
    shot("result_list")
    again(g)
    go(g)
    time.sleep(0.5)
    check("again: the phantom, the same driver", ghost(g) == (True, 0, "moorhuhn"), repr(ghost(g)))
    shot("again")
    menu, _ = PL.pause(g)
    texts = [t for _, t in PL.items(g, menu)]
    shot("pause")
    check("the pause page: the preset, its medals", any("%s</scale>" % C.plain(preset_name(build, a)) in t for t in texts)
          and any("Gold" in t and all(F.time_text(m) in t for m in gold) for t in texts), repr(texts))
    G_kill_race(g)
    # the same seed, another preset: nothing of the first one
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, a, 0)
    seed_page(g, SEED)
    is_drawn(g, "typed again", a, 0, SEED)
    start(g)
    t1, _ = run(g, 1.5)
    g.select(0)
    time.sleep(0.6)
    save_result(g)
    check("saved: chal-<seed>-<preset>.mhk2, one entry with driver, version, preset", os.path.exists(phantom(a)) and entry(lst, 0)[7] == 0 | 1 << 8 | a + 1 << 16, "%r" % (entry(lst, 0),))
    check("the phantom's file: driver 0, its time", G.phantom_info(phantom(a))["char"] == 0 and abs(entry(lst, 0)[2] - t1) < 1e-4, repr((G.phantom_info(phantom(a)), t1)))
    leave(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, a, 0)
    seed_page(g, SEED)
    check("the page: the best time with this preset", abs(f32(g, P.CH_BEST) - t1) < 1e-4 and i32(g, P.CH_SAVED) == 0)
    g.shot(os.path.join(out, "race_page_best.png"))
    choose(g, b, 4)
    is_drawn(g, "the same seed", b, 4, SEED)
    check("another preset: no best time, the seed is saved", (f32(g, P.CH_BEST), i32(g, P.CH_SAVED)) == (0.0, 0))
    start(g)
    check("... no phantom in its race", not ghost(g)[0], repr(ghost(g)))
    check("... its gravity", abs(C.world_gravity(g) + 19.62 * 2.5) < 0.01, repr(C.world_gravity(g)))
    t2, _ = run(g, 1.0)
    g.select(0)
    time.sleep(0.6)
    check("two entries, two phantoms, without 'Speichern'", [entry(lst, k)[1:3] for k in (0, 1)] == [entry(lst, k)[1:3] for k in (0, 1)] and entry(lst, 1)[7] == 4 | 1 << 8 | b + 1 << 16
          and abs(entry(lst, 0)[2] - t1) < 1e-4 and abs(entry(lst, 1)[2] - t2) < 1e-4 and G.phantom_info(phantom(b))["char"] == 4 and G.phantom_info(phantom(a))["char"] == 0,
          repr([entry(lst, k) for k in (0, 1)]))
    leave(g)
    # the first preset again, from the list, with another driver
    TB.to_tab(g, P.CH_TAB_LIST)
    is_drawn(g, "one place, the preset driven last", b, 4, SEED)
    check("... one place", g.u32(P.CHL_COUNT) == 1)
    TB.put(g, P.CHL_ITEM_PRESET)
    for _ in range(30):
        if drawn(g)[0] == a:
            break
        side(g, "right" if P.CH_PRESET_ORDER.index(drawn(g)[0]) < P.CH_PRESET_ORDER.index(a) else "left")
    is_drawn(g, "the other one", a, 4, SEED)
    g.shot(os.path.join(out, "race_two_entries.png"))
    TB.put(g, P.CHL_ITEM_DRIVER)
    side(g, "right")
    is_drawn(g, "driver 5", a, 5, SEED)
    start(g)
    check("the phantom shows who drove it (0), the player drives 5", ghost(g) == (True, 0, "moorhuhn") and i32(g, g.car() + 0x330) == 5, repr(ghost(g)))
    m = recorded(g)
    check("the race recorder's data: preset, driver, set, medal times", (m["preset"], m["driver"], m["set"], m["seed"])
          == (a, 5, P.CH_SET_COUNT + a, SEED) and all(abs(x - y) < 0.011 for x, y in zip(m["medals"], gold)), repr(m))
    go(g)
    time.sleep(0.5)
    shot("other_driver")
    t3, _ = run(g, 0.0)
    check("faster than the first run", t3 < t1, "%.2f, %.2f" % (t3, t1))
    check("the entry has the new time and driver, the phantom's file too", abs(entry(lst, 0)[2] - t3) < 1e-4 and entry(lst, 0)[7] & 0xFF == 5
          and G.phantom_info(phantom(a))["char"] == 5 and G.phantom_info(phantom(b))["char"] == 4, repr(entry(lst, 0)))
    g.select(0)
    time.sleep(0.8)
    again(g)
    check("'Rennen wiederholen': the phantom is driver 5 now", ghost(g) == (True, 5, "turtle"), repr(ghost(g)))
    go(g)
    time.sleep(0.7)
    shot("restart_ghost")
    menu, _ = PL.pause(g)
    time.sleep(0.3)
    shot("restart_ghost_pause")
    G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 0)
    check("a new game: the choice of the driver is kept", drawn(g)[1] == 5, repr(drawn(g)))


def recorded(g):
    """The block "challenge" that the race recorder writes for the running race."""
    import importlib.util
    import harness as H
    spec = importlib.util.spec_from_file_location("recorder", os.path.join(os.path.dirname(os.path.abspath(P.__file__)), "race_recorder.py"))
    RR = importlib.util.module_from_spec(spec)                  # (tools\\race_recorder.py: the sandbox has a file of that name too)
    spec.loader.exec_module(RR)
    cm = g.u32(0x5E8520)
    return RR.meta(RR.Proc(H.get_pid()), [g.u32(x) for x in range(g.u32(cm + 0x10), g.u32(cm + 0x14), 4)])["challenge"]


def preset_name(build, k):
    """The preset's name in the build's language."""
    if k >= MIX:
        return name_of(k)
    for line in open(os.path.join(build, "data", "MK2", "text-20.csv"), encoding="cp1252"):
        n, _, t = line.rstrip("\r\n").partition(";")
        if n.strip().strip('"') == str(P.preset_text_id(k)):
            return t.strip('"')
    return NAMES[k]


def entry(path, k):
    return struct.unpack_from("<IIfiiiii", open(path, "rb").read(), k * P.CHL_ENTRY)


def save_result(g):
    menu = g.overlay()
    g.write(menu + 0x148, struct.pack("<i", 1))
    g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
    time.sleep(0.8)


def G_kill_race(g):
    """A new process with the same files."""
    g.kill()
    time.sleep(1.0)
    g.__init__(C.MOUSE_EXE)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))


def medals(g, out, build):
    TB.to_tab(g, P.CH_TAB_RANDOM)
    for preset in range(len(NAMES)):
        got = set()
        for char in (0, 3, 6)[:3 if preset in (4, 5, LONG) else 1]:
            choose(g, preset, char)
            got.add(struct.unpack("<3f", g.read(P.CH_MEDALS, 12)))
            F.medals_check(g, g.u32(P.CH_SEED0), "%s, driver %d" % (NAMES[preset], char))
        check("the same medals for every driver", len(got) == 1, repr(got))
        g.shot(os.path.join(out, "medals_%d.png" % preset))
    list_colours(g, out)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, 4, 0)
    seed_page(g, SEED)                                          # (a straight start: the test does not steer)
    start(g)
    run(g)
    time.sleep(1.0)
    check("the result: gold", any("Gold" in t for t in F.overlay_texts(g)), repr(F.overlay_texts(g)))
    g.shot(os.path.join(out, "medals_result.png"))


def list_colours(g, out):
    """The best time of each entry of the list has the colour of the medal that challenge_medals() gives it."""
    TB.to_tab(g, P.CH_TAB_LIST)
    seen = {}
    for k in range(len(D.SAVED)):
        TB.to_entry(g, k)
        for n, e in enumerate(D.SAVED):
            if n - i32(g, P.CHL_TOP) in range(P.CHL_ROWS) and e[1]:
                seen[n] = e
        texts = [t for _, _, t in C.items(g, raw=True)]
        top = i32(g, P.CHL_TOP)
        for n in range(top, min(top + P.CHL_ROWS, len(D.SAVED))):
            seed, medal, preset, char = D.SAVED[n]
            best = struct.unpack_from("<f", D.entry(seed, medal, preset, char), 8)[0]
            if best:
                want = "<color %s>%s" % (P.CH_MEDAL_COLORS[medal - 1], F.time_text(best))
                if not any(want in t for t in texts):
                    check("the list, entry %d" % n, False, "%s not in %r" % (want, texts))
                    return
    check("the list: %d best times in the colour of their medal" % len(seen), len(seen) == sum(e[1] > 0 for e in D.SAVED), repr(seen))
    g.shot(os.path.join(out, "medals_list.png"))


def pairs(g, out, build):
    TB.to_tab(g, P.CH_TAB_RANDOM)
    for name, seed in (("Schwergewicht", 512345), ("Glatteis", 620370), ("Mondfahrt", 211155)):
        choose(g, NAMES.index(name), 0)
        seed_page(g, seed)
        check("%s, seed %d" % (name, seed), drawn(g)[0] == NAMES.index(name) and g.u32(P.CH_SEED0) == seed, repr(drawn(g)))
        F.medals_check(g, seed, name)
        want = [F.time_text(t) for t in P.challenge_medals(seed, 0, NAMES.index(name))]
        check("%s: %s on the page" % (name, " / ".join(want)), any(all(w in s for w in want) for s in lines(g)), repr(lines(g)))
        g.shot(os.path.join(out, "pairs_%d.png" % seed))


def nomedal(g, out, build):
    """A pair without medals (0 in ch_pace_pair, set here): Glatteis on Bergwerk."""
    a, seed = NAMES.index("Glatteis"), 641720
    at = F.labels(build)["ch_pace_pair"] + 4 * ((seed // 100000 - 1) * P.CH_PACE_COLS + P.CH_SET_COUNT + a)
    check("the pair's lap time in the game", abs(f32(g, at) - 57.34 * 1.01) < 0.01, repr(f32(g, at)))
    g.write(at, struct.pack("<f", 0.0))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, a, 0)
    seed_page(g, seed)
    check("no medal times", struct.unpack("<3f", g.read(P.CH_MEDALS, 12)) == (0, 0, 0))
    check("no medals on the page", not any("Gold" in s for s in lines(g)), repr(lines(g)))
    g.shot(os.path.join(out, "nomedal_page.png"))
    start(g)
    check("the race recorder's data: no medal times", recorded(g)["medals"] == [0, 0, 0])
    _, state = run(g, 1.0)
    time.sleep(1.0)
    texts = F.overlay_texts(g)
    check("the result: no medal", not any("edaille" in t or "medal" in t or "Gold" in t for t in texts), repr(texts))
    g.shot(os.path.join(out, "nomedal_result.png"))
    check("the driver cheers", state == 3, repr(state))
    st = F.ch_stats(g)
    check("the stats: one challenge without a medal", st == (1, 0, 0, 0, 1), repr(st))
    g.select(0)
    time.sleep(1.0)
    again(g)
    go(g)
    time.sleep(0.5)
    texts = [t for _, t in PL.items(g, PL.pause(g)[0])]
    check("the pause page: no medals", not any("Gold" in t for t in texts), repr(texts))


def old_files():
    day = TB.today()
    lst = os.path.join(T.PH, "challenges3.dat")
    with open(lst, "wb") as f:
        f.write(struct.pack("<IIfiiiii", 0, SEED, 3.21, 2, 1200, 40, 250, 3 | 1 << 8))
        f.write(struct.pack("<IIfiiiii", day, P.challenge_daily_seed(day), 4.56, 2, 1100, 20, 260, 2 | 1 << 8))
    any_ = next(os.path.join(T.PH, f) for f in sorted(os.listdir(T.PH)) if f.endswith(".mhk2"))
    for name in ("daily-%d" % day, "chal-current", "chal-%d" % SEED):
        shutil.copyfile(any_, os.path.join(T.PH, name + ".mhk2"))
    s = os.path.join(T.GAME, "settings.dat")
    d = bytearray(open(s, "rb").read())
    struct.pack_into("<IIf", d, P.DAILY_ENTRY - 4, 0x33594144, day, 5.67)
    open(s, "wb").write(d)
    return lst, open(lst, "rb").read()


def old(g, out, build, lst, raw):
    TB.to_tab(g, P.CH_TAB_LIST)
    check("the old list is not shown", g.u32(P.CHL_COUNT) == 0)
    seed_page(g, SEED)
    check("the old entry's seed: no best time", f32(g, P.CH_BEST) == 0.0 and g.u32(P.CH_SEED0) == SEED)
    TB.to_tab(g, P.CH_TAB_DAILY)
    check("today: no best time of the old build", f32(g, P.CH_BEST) == 0.0 and g.u32(g.gp + P.DAILY_ENTRY) == 0x33594144)
    g.shot(os.path.join(out, "old_daily.png"))
    start(g)
    check("... no phantom", not ghost(g)[0], repr(ghost(g)))
    run(g)
    check("a run goes into the file of the weeks, the old entry stays", F.week_time(TB.today()) > 0 and g.u32(g.gp + P.DAILY_ENTRY) == 0x33594144, "%.2f" % F.week_time(TB.today()))
    check("the old list file is unchanged", open(lst, "rb").read() == raw)


OTHER = 402917
GONE_LIST = ((OTHER, DEFAULT, 8.88), (OTHER, GONE, 1.11), (SEED, GONE, 2.22), (511800, 40, 3.33))       # oldest first; (seed, preset, best time)


def gone_files():
    """An own preset of the tuning class kept as the choice, and in the list; an entry with a number that no preset has; their phantoms."""
    raw = b"".join(struct.pack("<IIfiiiii", 0, seed, best, seed // 100000 - 1, 1200, 40, 250, 3 | 1 << 8 | preset + 1 << 16) for seed, preset, best in GONE_LIST)
    with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
        f.write(raw)
    any_ = next(os.path.join(T.PH, f) for f in sorted(os.listdir(T.PH)) if f.endswith(".mhk2"))
    for name in ["chal-current"] + ["chal-%d-%d" % e[:2] for e in GONE_LIST]:
        shutil.copyfile(any_, os.path.join(T.PH, name + ".mhk2"))
    s = os.path.join(T.GAME, "settings.dat")
    d = bytearray(open(s, "rb").read())
    struct.pack_into("<I", d, P.CH_PICK - 4, P.CH_PICK_MAGIC << 16 | P.CH_PICK_OWN << 8 | GONE)
    open(s, "wb").write(d)
    return (raw,)


def gone(g, out, build, raw):
    own, lst = g.u32(g.gp + 0x58), os.path.join(T.GAME, P.STR_CHL_FILE)
    size, name = P.CHL_ENTRY, preset_name(build, DEFAULT)
    check("the kept choice is loaded", g.u32(g.gp + P.CH_PICK) & 0xFF == GONE, "%X" % g.u32(g.gp + P.CH_PICK))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    is_drawn(g, "kept: an own preset", DEFAULT, own)
    check("... no time", f32(g, P.CH_BEST) == 0.0)
    g.shot(os.path.join(out, "gone_random.png"))
    TB.put(g, PRESET)
    side(g, "left")
    is_drawn(g, "left from there", DEFAULT - 1, own)
    seed_page(g, SEED)
    check("a seed whose entry has it: no best time", f32(g, P.CH_BEST) == 0.0 and i32(g, P.CH_SAVED) == 1, "%r" % f32(g, P.CH_BEST))
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 2)                                          # (the newest one, the last row)
    text = [s for _, _, s in C.items(g)]
    check("three places, their rows say 250 cc", g.u32(P.CHL_COUNT) == 3 and sum("<halign left>" in s and name in s for s in text) == 3, repr(text))
    check("... only the real one has a time", [w for w in ("01:11", "02:22", "03:33") if any(w in s for s in text)] == [] and any("08:88" in s for s in text), repr(text))
    g.shot(os.path.join(out, "gone_list.png"))
    for k, seed in enumerate((511800, SEED, OTHER)):
        is_drawn(g, "row %d" % (2 - k), DEFAULT, own, seed)
        want = GONE_LIST[0][2] if seed == OTHER else 0.0
        check("... its best time: the real entry's or none", abs(f32(g, P.CH_BEST) - want) < 1e-4, "%r" % f32(g, P.CH_BEST))
        if k < 2:
            TB.key(g, "up")
    TB.key(g, "down")
    is_drawn(g, "the second row", DEFAULT, own, SEED)
    press(g, P.CHL_ITEM_DELETE)
    press(g, P.CONF_ITEM_YES, wait=1.0)
    there = lambda e: os.path.exists(os.path.join(T.PH, "chal-%d-%d.mhk2" % e[:2]))
    check("deleted: this entry and its phantom, nothing else", open(lst, "rb").read() == raw[:2 * size] + raw[3 * size:] and [there(e) for e in GONE_LIST] == [True, True, False, True],
          repr([there(e) for e in GONE_LIST]))
    TB.to_tab(g, P.CH_TAB_LIST)
    is_drawn(g, "the newest one", DEFAULT, own, 511800)
    before = open(lst, "rb").read()
    start(g, P.CHL_ITEM_NEXT)
    check("... its race: no phantom", not ghost(g)[0], repr(ghost(g)))
    t, _ = run(g)
    after_ = open(lst, "rb").read()
    check("... its time gets an entry of its own, 250 cc; the others stay", len(after_) == len(before) + size and entry(lst, 3)[1] == 511800 and entry(lst, 3)[7] >> 16 == DEFAULT + 1 and abs(entry(lst, 3)[2] - t) < 0.02
          and all(after_[k * size:k * size + 24] == before[k * size:k * size + 24] for k in range(3)), repr([entry(lst, k) for k in range(len(after_) // size)]))


def skipped_days(n=30):
    """Days whose draw met the place of CH_DAY_SLOTS that no preset has (Maximale Energie up to 1.14-pre231), and as many others."""
    from mhk2patch import model
    hit, rest = [], []
    for day in range(155586, 175586):
        track = P.challenge_daily_seed(day) // 100000 - 1
        new = P.challenge_day_tuning(day, track)
        model.CH_DAY_PRESETS = P.CH_DAY_PRESETS + (MOST,)
        (hit if P.challenge_day_tuning(day, track) != new else rest).append(day)
        model.CH_DAY_PRESETS = P.CH_DAY_PRESETS
        if len(hit) == n:
            break
    return hit + rest[:n]


def days_files():
    days = skipped_days()
    with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
        for d in reversed(days):
            f.write(struct.pack("<IIfiiiii", d, P.challenge_daily_seed(d), 0.0, 0, 1200, 40, 250, 1 << 8))
    return (days,)


def days(g, out, build, all_):
    TB.to_tab(g, P.CH_TAB_LIST)
    bad = []
    for k, d in enumerate(all_):                               # (from the newest one, the last of the list, up)
        TB.key(g, "up" if k else "down")
        seed = P.challenge_daily_seed(d)
        want, col = P.challenge_draw(seed, d), P._draw_set(seed, d)
        got = (g.u32(P.CH_DAY), g.u32(g.gp + 0x20), g.u32(g.gp + 0x58), drawn(g)[2], i32(g, P.CH_SET), drawn(g)[0])
        if got != (d, want[0], want[3], want[4], col, col - P.CH_SET_COUNT if col >= P.CH_SET_COUNT else -1):
            bad.append((d, got, want, col))
    check("%d days in the list, half of them drew the place without a preset: as in Python" % len(all_), not bad and len(all_) == 60, repr(bad[:3]))


def show(g, out, name):
    time.sleep(0.4)
    g.shot(os.path.join(out, name + ".png"))


def mix_now(g):
    """The Mix behind the last entry of the row for this stretch (mix_roll)."""
    return g.u32(C.km_field("km_mix", C.MOUSE_EXE))


def mix(g, out, build):
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, MIX, 2)
    seed, first = g.u32(P.CH_SEED0), mix_now(g)
    is_drawn(g, "right to the end: the Mix of this stretch", first, 2, seed)
    F.medals_check(g, seed, "a Mix")
    TB.put(g, PRESET)
    show(g, out, "mix_first")
    side(g, "right")
    is_drawn(g, "right again: the row stops there", first, 2, seed)
    seen = [first]
    for k in range(12):
        hot(g, R)
        seen.append(mix_now(g))
        is_drawn(g, "R: another Mix", seen[-1], 2, seed)
    check("R: always another one", all(a != b for a, b in zip(seen, seen[1:])) and len(set(seen)) > 6, repr(seen))
    show(g, out, "mix_r")
    side(g, "left")
    is_drawn(g, "left: the last one with a name", P.CH_PRESET_ORDER[-2], 2, seed)
    side(g, "right")
    is_drawn(g, "right: the same Mix as before", seen[-1], 2, seed)
    TB.put(g, DRIVER)
    side(g, "right")
    is_drawn(g, "another driver: the same Mix", seen[-1], 3, seed)
    saved = seen[-1]
    press(g, P.CH_ITEM_SAVE)
    for bit in (9, 8):
        TB.tap(g, 1 << bit)
        time.sleep(0.3)
    check("Q / E and back: a new seed with its Mix", drawn(g)[0] == mix_now(g) and g.u32(P.CH_SEED0) != seed, repr(drawn(g)))
    TB.put(g, PRESET)
    hot(g, DEL)
    is_drawn(g, "Entf: 250 cc", DEFAULT, 3)
    choose(g, MIX, 3)
    was = mix_now(g)
    seed_page(g, SEED)
    a = mix_now(g)
    is_drawn(g, "a typed seed: a Mix drawn anew", a, 3, SEED)
    check("... another one", a != was)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 0)
    is_drawn(g, "the saved Mix: seed and Mix", saved, 3, seed)
    text = lines(g)
    check("... its name in the row and beside the driver", sum(name_of(saved) in t for t in text) >= 2, repr(text))
    show(g, out, "mix_list")
    # race, result, pause page
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, MIX, 0)
    seed_page(g, SEED)
    while not P.challenge_medals(SEED, 0, mix_now(g))[0]:
        TB.put(g, PRESET)
        hot(g, R)
    a = mix_now(g)
    gold = F.medals_check(g, SEED, "the Mix")
    start(g)
    v, car = values_of(a), C.car_values(g)
    want_ = {"grip": KART["grip"] * v[2] / 100, "gravity": KART["gravity"] * v[7] / 100, "diff ratio": 6 / (v[0] / 100)}
    got = {k: car[k][0] if isinstance(car[k], tuple) else car[k] for k in want_}
    check("the race has the values of %s" % name_of(a), all(abs(got[k] - want_[k]) < 0.01 for k in want_), "%r, wanted %r" % (got, want_))
    m = recorded(g)
    check("the race recorder's data", (m["preset"], m["set"], m["seed"]) == (a, a ^ MIX, SEED), repr(m))
    t1, _ = run(g, 1.0)
    time.sleep(1.0)
    check("the result: gold", any("Gold" in t for t in F.overlay_texts(g)), repr(F.overlay_texts(g)))
    show(g, out, "mix_result")
    g.select(0)
    time.sleep(0.8)
    show(g, out, "mix_result_list")
    save_result(g)
    F.leave(g)
    time.sleep(0.5)
    is_drawn(g, "back from the race: the same Mix", a, 0, SEED)
    start(g)
    go(g)
    time.sleep(0.5)
    check("again: its phantom", ghost(g)[0], repr(ghost(g)))
    texts = [t for _, t in PL.items(g, PL.pause(g)[0])]
    check("the pause page: the Mix and its medals", any(name_of(a) + "</scale>" in t for t in texts) and any(all(F.time_text(x) in t for x in gold) for t in texts), repr(texts))
    show(g, out, "mix_pause")
    G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    check("a new game: the Mix is still the choice", drawn(g)[0] == mix_now(g) and mix_now(g) >= MIX, repr(drawn(g)))
    seed_page(g, SEED)
    TB.put(g, PRESET)
    for _ in range(600):
        if mix_now(g) == a:
            break
        hot(g, R, 0.05)
    check("the seed and the Mix again: its best time", drawn(g)[0] == a and abs(f32(g, P.CH_BEST) - t1) < 1e-4, "%r %r" % (drawn(g), f32(g, P.CH_BEST)))


def most(g, out, build):
    lst = os.path.join(T.GAME, P.STR_CHL_FILE)
    none = lambda: struct.unpack("<3f", g.read(P.CH_MEDALS, 12)) == (0, 0, 0)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    choose(g, MOST, 0)
    seed_page(g, SEED)
    is_drawn(g, "chosen", MOST, 0, SEED)
    check("no medals", none() and not any("Gold" in s for s in lines(g)), repr(lines(g)))
    TB.put(g, PRESET)
    show(g, out, "most_page")
    start(g)
    t1, state = run(g, 1.0)
    time.sleep(1.0)
    texts = F.overlay_texts(g)
    check("the result: no medal, the driver cheers", state == 3 and not any("edaille" in t or "medal" in t or "Gold" in t for t in texts), repr(texts))
    show(g, out, "most_result")
    check("the stats: one challenge without a medal", F.ch_stats(g) == (1, 0, 0, 0, 1), repr(F.ch_stats(g)))
    g.select(0)
    time.sleep(1.0)
    save_result(g)
    leave(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    seed_page(g, SEED)
    start(g)
    go(g)
    time.sleep(0.5)
    check("again: its phantom", ghost(g)[0], repr(ghost(g)))
    texts = [t for _, t in PL.items(g, PL.pause(g)[0])]
    check("the pause page: the preset, no medals", any(C.plain(preset_name(build, MOST)) in t for t in texts) and not any("Gold" in t for t in texts), repr(texts))
    show(g, out, "most_pause")
    G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    is_drawn(g, "a new game: still the choice", MOST, 0)
    seed_page(g, SEED)
    check("its best time", abs(f32(g, P.CH_BEST) - t1) < 1e-4, "%r" % f32(g, P.CH_BEST))
    press(g, P.CH_ITEM_SAVE)
    check("saved with its number", entry(lst, 0)[7] >> 16 == MOST + 1, repr(entry(lst, 0)))
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 0)
    is_drawn(g, "the entry", MOST, 0, SEED)
    show(g, out, "most_list")


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"],
                   check=True, stdout=subprocess.DEVNULL)
    F.labels(build)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_presets")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    if "_en" in os.path.basename(os.path.normpath(build)):
        F.CHARS = tuple(next(t for t in [dict(P.text_overrides("en", "1.14", lines_only=True))])[P.TXT_CH_CHAR0 + k] for k in range(7))
    try:
        for part in sys.argv[3:] or ("look", "keys", "race", "medals", "pairs", "nomedal", "old", "gone", "days", "mix", "most"):
            print("==", part)
            T.restore()
            for f in os.listdir(T.PH):
                if f.startswith("daily-") or f.startswith("chal"):
                    os.remove(os.path.join(T.PH, f))
            args = old_files() if part == "old" else gone_files() if part == "gone" else days_files() if part == "days" else ()
            if part in ("look", "keys", "medals"):
                with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                    for e in D.SAVED:
                        f.write(D.entry(*e))
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                globals()[part](g, out, build, *args)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_presets", texts)
        os.remove(texts + ".bak_presets")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith("daily-") or f.startswith("chal"):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
