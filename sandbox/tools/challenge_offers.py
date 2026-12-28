"""The choice of Zufall between all presets and three offers, the chance of a Mix among them (patch 1.14, issue #45) in a sandbox game (no keyboard,
focus or mouse of the user).

usage: challenge_offers.py <build dir> <out dir> [look] [seeds] [chance] [keys] [mouse] [race]     (all without a word, about 9 minutes)

<build dir>: a build of the working tree, German or English (a folder with "_en" in its name). Pictures in <out dir>.

look:   both kinds of the page, each with every row and every offer selected; the longest names. Look at the pictures.
seeds:  32 seeds of every track typed in, with each chance of a Mix: the names on the three buttons, the first one drawn, the medals as in
        Python (challenge_medals), as many Mixes as the chance allows. challenge_seeds.py draws compares the draw itself with Python.
        seeds0, seeds1, seeds2: the same in three parts, to run side by side.
chance: the row of the chance: both ends, R, Entf, new offers, the offers stay over a race and other rows, the value after a restart.
keys:   up and down through every item, left / right round the three, Enter, R, Entf; the choice of the mode; a typed seed, Zufall
        again, Q / E; Täglich and Gespeicherte stay as they are; the choice is there after a restart of the game.
mouse:  a click on each offer, on its arrows' places, on the row of the choice.
race:   the race with each of the three: the kart's values. One seed and preset from an offer and freely chosen: the same best
        time, phantom and entry.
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
import challenge_presets as CP
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
PRESET, DRIVER, MODE, CHANCE, OFFER0 = P.CH_ITEM_ROW0, P.CH_ITEM_ROW0 + 1, P.CH_ITEM_MODE, P.CH_ITEM_CHANCE, P.CH_ITEM_OFFER0
GREEN = "<color 120 230 120 255>"
NAMES = {}
MIX = P.CH_PRESET_MIX


def offers(g):
    return tuple(g.read(C.km_field("km_offers", C.MOUSE_EXE), 3))


def put_offers(g, three):
    """Zufall offers these three for its stretch, the first one drawn."""
    g.write(C.km_field("km_offers", C.MOUSE_EXE), bytes(three))
    press(g, OFFER0 + 1, wait=0.3)
    press(g, OFFER0, wait=0.3)


def chance_of(g):
    v = g.u32(g.gp + P.CH_MIX_SAVE)
    return v & 0xFFFF if v >> 16 == P.CH_MIX_MAGIC else P.CH_CHANCE_DEFAULT


def mode(g):
    return int(g.u32(g.gp + P.CH_MODE) == P.CH_MODE_OFFERS)


def shown(g):
    """(the names on the three buttons, which one is green), None without them."""
    its = C.items(g, raw=True)[OFFER0:OFFER0 + 3]
    if g.menu_state() != P.PAGE_CH or [t for t, _, _ in its] != [1, 1, 1]:
        return None
    return [re.sub("<[^>]*>", "", s).strip() for _, _, s in its], [k for k, (_, _, s) in enumerate(its) if GREEN in s]


def is_offer(g, what, k, sel=None):
    """The page shows the seed's three offers, number k is the one drawn."""
    o, char = offers(g), F.pick(g)[1]
    want = [NAMES[p] for p in o], [k]
    time.sleep(0.1)
    ok = shown(g) == want and CP.drawn(g) == (o[k], char, CP.values_of(o[k])) and mode(g) == 1 and g.u32(P.CH_DAY) == 0
    check("%s: offer %d (%s)%s" % (what, k, NAMES[o[k]], "" if sel is None else ", item %d selected" % sel), ok and sel in (None, C.sel(g)),
          "%r, wanted %r; drawn %r; sel %d" % (shown(g), want, CP.drawn(g), C.sel(g)))


def set_mode(g, want):
    """On Zufall: the row of the choice with the right key."""
    if mode(g) != want:
        TB.put(g, MODE)
        CP.side(g, "right")
    check("the choice: %s" % ("three offers" if want else "all presets"), mode(g) == want)


def look(g, out, build):
    shot = lambda name: (time.sleep(0.35), g.shot(os.path.join(out, "look_%s.png" % name)))
    TB.to_tab(g, P.CH_TAB_DAILY)
    shot("daily")
    TB.to_tab(g, P.CH_TAB_RANDOM)
    CP.seed_page(g, 341720)
    for name, item in (("mode", MODE), ("preset", PRESET), ("driver", DRIVER)):
        TB.put(g, item)
        shot("free_" + name)
    CP.choose(g, max(P.CH_PRESET_ORDER[:-1], key=lambda k: len(NAMES[k])), 2)
    TB.put(g, PRESET)
    shot("free_longest")
    set_mode(g, 1)
    shot("offers_mode")
    for k in range(P.CH_CHANCES):
        TB.put(g, CHANCE)
        for _ in range(P.CH_CHANCES):
            if chance_of(g) != k:
                CP.side(g, "right" if chance_of(g) < k else "left")
        shot("chance_%d" % k)
    put_offers(g, (3, MIX + 36, 11))
    for k in range(3):
        TB.put(g, OFFER0 + k)
        shot("offers_%d" % k)
    TB.put(g, DRIVER)
    shot("offers_driver")
    # the widest rows of names
    long_ = max(range(MIX, MIX + P.CH_SET_COUNT), key=lambda k: len(P.values_list(CP.values_of(k), P.VALUES_CH, "de")))
    widest = sorted(range(P.CH_N_PRESETS), key=lambda k: -len(NAMES[k]))[:3]
    for n, three in enumerate((widest, (MIX + 63, *widest[:2]), (widest[0], MIX + 63, widest[1]), (*widest[:2], long_), (MIX + 63, MIX + 62, long_))):
        put_offers(g, three)
        press(g, OFFER0 + n % 3, wait=0.4) if n % 3 else TB.put(g, OFFER0)
        shot("offers_wide_%d" % n)
        print("  ", shown(g))
    press(g, P.CH_ITEM_SAVE)
    shot("offers_saved")
    TB.to_tab(g, P.CH_TAB_LIST)
    shot("list")


def seeds(g, out, build, tracks=range(8)):
    TB.to_tab(g, P.CH_TAB_RANDOM)
    set_mode(g, 1)
    bad, n, count = [], 0, [set() for _ in range(P.CH_CHANCES)]
    for track in tracks:
        for seed in range((track + 1) * 100000 + 137, (track + 2) * 100000, 3200)[:32]:
            chance = n % P.CH_CHANCES
            g.write(g.gp + P.CH_MIX_SAVE, struct.pack("<I", P.CH_MIX_MAGIC << 16 | chance))
            CP.seed_page(g, seed)
            for _ in range(10):                                  # (a busy PC draws the next picture late)
                o = offers(g)
                got = g.u32(P.CH_SEED0), shown(g), i32(g, P.CH_PRESET), struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
                ok = got[:3] == (seed, ([NAMES[p] for p in o], [0]), o[0]) and all(abs(a - b) < 0.0101 for a, b in zip(got[3], P.challenge_medals(seed, 0, o[0])))
                if ok:
                    break
                time.sleep(0.1)
            n += 1
            count[chance].add(sum(p >= MIX for p in o))
            if not ok or len(set(o)) < 3 or any((P.CH_PAIR_OUT[track] >> p - MIX if p >= MIX else P.CH_PRESET_OUT[track] >> p) & 1 for p in o):
                bad.append((seed, o, got))
    check("%d typed seeds of the tracks %s: three offers, the first one drawn, its medals" % (n, list(tracks)), not bad, "%d wrong %r" % (len(bad), bad[:3]))
    check("... Mixes per chance: %r" % count, count[0] == {0} and count[4] == {3} and all(max(c) <= P.CH_CHANCE_CAP[k] for k, c in enumerate(count)))


def chance(g, out, build):
    TB.to_tab(g, P.CH_TAB_RANDOM)
    check("all presets: no row of the chance", mode(g) == 0 and C.items(g, raw=True)[CHANCE][0] != 3)
    set_mode(g, 1)
    TB.put(g, CHANCE)
    text = lambda: re.sub("<[^>]*>", "", C.items(g, raw=True)[CHANCE][2]).strip()
    check("the first time: 25 %", chance_of(g) == 1 and "25 %" in text() and "max. 1" in text(), text())
    seed, driver, seen = g.u32(P.CH_SEED0), CP.drawn(g)[1], []
    for key, want in (("left", 0), ("left", 0), ("right", 1), ("right", 2), ("right", 3), ("right", 4), ("right", 4), ("left", 3)):
        was, before = offers(g), chance_of(g)
        CP.side(g, key)
        o = offers(g)
        seen.append(o)
        check("%s: %d %%, %s" % (key, 25 * want, "new offers, the first one drawn" if before != want else "the row stops there, the same offers"),
              chance_of(g) == want and "%d %%" % (25 * want) in text() and C.sel(g) == CHANCE and (o == was) == (before == want) and CP.drawn(g)[:2] == (o[0], driver) and g.u32(P.CH_SEED0) == seed
              and sum(p >= MIX for p in o) <= P.CH_CHANCE_CAP[want] and (want < 4 or min(o) >= MIX), "%s, %r" % (text(), o))
    got = []
    for _ in range(10):
        CP.hot(g, CP.R, 0.15)
        got.append(chance_of(g))
    check("R: always another chance", all(a != b for a, b in zip(got, got[1:])) and len(set(got)) > 2, repr(got))
    CP.hot(g, CP.DEL)
    check("Entf: 25 %", chance_of(g) == 1)
    CP.side(g, "right")
    # the offers stay with the stretch
    o = offers(g)
    TB.put(g, OFFER0)
    CP.side(g, "right")
    TB.put(g, DRIVER)
    CP.side(g, "right")
    set_mode(g, 0)
    set_mode(g, 1)
    check("another offer, driver, the choice there and back: the same offers", offers(g) == o and g.u32(P.CH_SEED0) == seed)
    press(g, OFFER0 + 2, wait=0.4)
    CP.start(g)
    CP.run(g, 1.0)
    g.select(0)
    time.sleep(0.6)
    CP.save_result(g)
    F.leave(g)
    time.sleep(0.5)
    check("back from a race: the same offers, the one driven", offers(g) == o and g.u32(P.CH_SEED0) == seed and shown(g) == ([NAMES[p] for p in o], [2]), "%r %r" % (shown(g), o))
    CP.seed_page(g, seed)
    check("the same seed typed: new offers", offers(g) != o)
    CP.G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    TB.put(g, CHANCE)
    check("a new game: still 50 %", mode(g) == 1 and chance_of(g) == 2 and "50 %" in text(), text())


def seeds0(*args):
    seeds(*args, range(0, 3))


def seeds1(*args):
    seeds(*args, range(3, 6))


def seeds2(*args):
    seeds(*args, range(6, 8))


def keys(g, out, build):
    own = g.u32(g.gp + 0x58)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    check("the first time: all presets, 250 cc", mode(g) == 0 and CP.drawn(g)[0] == P.TUNE_PRESET_DEFAULT and shown(g) is None, repr(CP.drawn(g)))

    def way(what, key, want):
        seen = []
        for _ in want:
            TB.key(g, key)
            seen.append(C.sel(g))
        check(what, seen == list(want), "%r, wanted %r" % (seen, want))
    way("all presets, down: the preset, the driver, the choice, Weiter, Zurück, the tab", "down", (PRESET, DRIVER, MODE, P.CH_ITEM_NEXT, P.CH_ITEM_BACK, P.CH_ITEM_RANDOM))
    TB.put(g, P.CH_ITEM_NEXT)
    way("up from Weiter: the choice, the driver, the preset, the tab", "up", (MODE, DRIVER, PRESET, P.CH_ITEM_RANDOM))
    seed = g.u32(P.CH_SEED0)
    TB.put(g, MODE)
    for key, want in (("right", 1), ("right", 0), ("left", 1), ("left", 0)):
        CP.side(g, key)
        check("the choice, %s: %d, the same stretch, the row stays selected" % (key, want), (mode(g), g.u32(P.CH_SEED0), C.sel(g)) == (want, seed, MODE), repr(TB.where(g)))
    CP.hot(g, CP.R)
    check("R: the other one", mode(g) == 1 and C.sel(g) == MODE)
    CP.hot(g, CP.DEL)
    check("Entf: all presets", mode(g) == 0 and C.sel(g) == MODE and CP.drawn(g)[0] == P.TUNE_PRESET_DEFAULT)
    CP.hot(g, CP.DEL)
    check("Entf again: still", mode(g) == 0)
    CP.choose(g, 6, 3)
    set_mode(g, 1)
    is_offer(g, "the offers", 0, MODE)
    TB.put(g, P.CH_ITEM_RANDOM)
    way("offers, down: the first offer, the driver, the choice, Weiter", "down", (OFFER0, DRIVER, MODE, CHANCE, P.CH_ITEM_NEXT))
    way("up from Weiter: the chance, the choice, the driver, the offer, the tab", "up", (CHANCE, MODE, DRIVER, OFFER0, P.CH_ITEM_RANDOM))
    TB.put(g, OFFER0)
    for key, order in (("right", (1, 2, 0)), ("left", (2, 1, 0))):
        for k in order:
            CP.side(g, key)
            is_offer(g, key, k, OFFER0 + k)
    CP.side(g, "right")
    way("up from offer 1: the tab; down: offer 1 again", "up", (P.CH_ITEM_RANDOM,))
    way("... down", "down", (OFFER0 + 1, DRIVER))
    way("... up from the driver", "up", (OFFER0 + 1,))
    TB.put(g, P.CH_ITEM_RANDOM)
    TB.key(g, "down")
    check("down from the tab: offer 1", C.sel(g) == OFFER0 + 1, repr(TB.where(g)))
    for k in (2, 0, 1):
        press(g, OFFER0 + k, wait=0.4)
        is_offer(g, "Enter", k, OFFER0 + k)
    TB.put(g, OFFER0 + 1)
    TB.real_press(g, 0x0D)
    time.sleep(0.4)
    is_offer(g, "Enter on the one chosen: the driver", 1, DRIVER)
    check("the seed is still the same", g.u32(P.CH_SEED0) == seed)
    TB.put(g, OFFER0 + 1)
    got = []
    for _ in range(16):
        CP.hot(g, CP.R, 0.15)
        got.append((offers(g).index(CP.drawn(g)[0]), C.sel(g) - OFFER0))
    check("R: always another offer, selected", all(a == b for a, b in got) and all(a != b for a, b in zip(got, got[1:])) and len(set(got)) == 3, repr(got))
    CP.hot(g, CP.DEL)
    is_offer(g, "Entf: the first", 0, OFFER0)
    before = TB.where(g), CP.drawn(g)
    for item in (P.CH_ITEM_RANDOM, P.CH_ITEM_SEED, P.CH_ITEM_NEXT, P.CH_ITEM_BACK):
        TB.put(g, item)
        CP.hot(g, CP.R)
        CP.hot(g, CP.DEL)
    TB.put(g, OFFER0)
    check("R and Entf do nothing on the tabs and buttons", (TB.where(g), CP.drawn(g)) == before)
    TB.put(g, DRIVER)
    CP.side(g, "right")
    is_offer(g, "the next driver: the offer stays", 0, DRIVER)
    check("... driver 4", CP.drawn(g)[1] == 4)
    # other challenges
    TB.put(g, OFFER0)
    CP.side(g, "left")
    CP.seed_page(g, 819004)
    is_offer(g, "a typed seed: its first offer", 0, P.CH_ITEM_NEXT)
    for _ in range(3):
        was = g.u32(P.CH_SEED0)
        TB.to_tab(g, P.CH_TAB_RANDOM)
        is_offer(g, "Zufall again: a new seed, its first offer", 0, P.CH_ITEM_RANDOM)
        check("... another seed", g.u32(P.CH_SEED0) != was)
    TB.put(g, OFFER0 + 2)
    TB.tap(g, 1 << 8)
    check("Q from an offer: Täglich, today's challenge, labels", TB.where(g)[:3] == (P.PAGE_WK, P.CHL_ITEM_TAB0 + P.CH_TAB_DAILY, P.CH_TAB_DAILY) and shown(g) is None
          and [typ for typ, y, _ in C.items(g, raw=True) if round(y) in (P.CH_Y_PRESET, P.CH_Y_DRIVER)] == [0, 0], repr(TB.where(g)))
    want = P.challenge_draw(P.challenge_daily_seed(g.u32(P.CH_DAY)), g.u32(P.CH_DAY))
    check("Täglich: as in Python", CP.drawn(g)[1:] == want[3:])
    TB.key(g, "down")
    check("Täglich, down from the tab: the choice of the week", C.sel(g) == P.LV_ITEM_LIST)
    TB.key(g, "up")
    TB.tap(g, 1 << 9)
    is_offer(g, "E: Zufall", 0)
    TB.to_tab(g, P.CH_TAB_LIST)
    n = g.u32(P.CHL_COUNT)
    for k in range(n):
        TB.to_entry(g, k)
        seed_, _, preset, _ = D.SAVED[k]
        if seed_:
            CP.is_drawn(g, "entry %d: its own preset" % k, preset, 4, seed_)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    # the end of the game
    CP.G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    check("a kill without a save: nothing kept, or the choice", mode(g) in (0, 1))
    CP.choose(g, 6, 3) if mode(g) == 0 else None
    set_mode(g, 1)
    CP.start(g)                                                 # (the game writes settings.dat at the race start)
    CP.G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    is_offer(g, "a new game after a race: the offers", 0)
    set_mode(g, 0)
    check("... all presets: the preset chosen before", CP.drawn(g)[0] == 6 or F.pick(g)[0] == CP.drawn(g)[0], repr(CP.drawn(g)))
    del own


def mouse(g, out, build):
    move, off, _, click = TB.mouse_tools(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    CP.seed_page(g, 290041)

    def scan(items, y):
        hits = {}
        for x in range(40, 680, 3):
            move(float(x), y)
            s, arrow = struct.unpack("<ii", g.read(g.menu + 0x148, 8))
            if s in items:
                hits.setdefault((s, arrow), []).append(float(x))
        return hits

    def rest(spot, y, item):
        for _ in range(30):                                     # a busy PC draws the next picture late
            move(spot, y)
            time.sleep(0.05)
            if C.sel(g) == item:
                return True
        return False
    y = (P.CH_Y_CHOICE + 14) * 0.88
    hits = scan((MODE,), y)
    print("  the choice: arrows at", {k: (v[0], v[-1]) for k, v in hits.items()})
    check("the choice: the mouse finds both arrows", {(MODE, 1), (MODE, 2)} <= set(hits), repr(hits.keys()))
    for arrow, want in ((2, 1), (1, 0), (2, 1)):
        v = hits.get((MODE, arrow), [0.0])
        rest(v[len(v) // 2], y, MODE)
        click()
        check("a click on arrow %d: %d" % (arrow, want), mode(g) == want)
    y = (P.CH_Y_PRESET + 14) * 0.88
    hits = {}
    for (s, _), v in scan(range(OFFER0, OFFER0 + 3), y).items():
        hits.setdefault(s, []).extend(v)
    print("  the offers at", {k: (min(v), max(v)) for k, v in hits.items()})
    check("the mouse finds the three offers, apart", len(hits) == 3 and all(max(hits[OFFER0 + k]) < min(hits[OFFER0 + k + 1]) - 6 for k in (0, 1)), repr(hits.keys()))
    for k in (2, 1, 0, 2):
        v, was = hits.get(OFFER0 + k, [0.0]), CP.drawn(g)
        check("offer %d under the mouse: selected, nothing chosen" % k, rest(sum(v) / len(v), y, OFFER0 + k) and CP.drawn(g) == was)
        g.shot(os.path.join(out, "mouse_hover_%d.png" % k))
        click()
        is_offer(g, "a click", k)
        click()
        is_offer(g, "a click on the one chosen: it stays", k)
        check("... still there", rest(sum(v) / len(v), y, OFFER0 + k))
    # keys while the mouse rests on an offer
    g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
    time.sleep(0.2)
    CP.side(g, "right")
    time.sleep(0.3)
    is_offer(g, "the mouse rests on offer 2, the right key: the first, and it stays", 0, OFFER0)
    off()


def race(g, out, build):
    seed = 341720
    o = tuple([k for k in range(3, P.CH_N_PRESETS) if P.challenge_medals(seed, 0, k)[0]][:2]) + (next(k for k in range(MIX + 5, MIX + 64) if P.challenge_medals(seed, 0, k)[0]),)
    lst = os.path.join(T.GAME, P.STR_CHL_FILE)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    set_mode(g, 1)
    TB.put(g, DRIVER)
    while CP.drawn(g)[1] != 0:
        CP.side(g, "right")
    for k in range(3):
        if g.menu_state() != P.PAGE_CH or g.u32(P.CH_DAY):
            TB.to_tab(g, P.CH_TAB_RANDOM)
        CP.seed_page(g, seed)
        put_offers(g, o)
        press(g, OFFER0 + k, wait=0.5) if k else None
        is_offer(g, "seed %d" % seed, k)
        CP.start(g)
        v, car = CP.values_of(o[k]), C.car_values(g)
        kart = CP.KART
        want = {"grip": kart["grip"] * v[2] / 100, "mass": kart["mass"] * v[3] / 100, "steering angle": kart["steering angle"] * v[5] / 100,
                "downforce": kart["downforce"] * v[6] / 100, "gravity": kart["gravity"] * v[7] / 100, "diff ratio": 6 / (v[0] / 100)}
        got = {n: car[n][0] if isinstance(car[n], tuple) else car[n] for n in want}
        check("the race: the kart has the values of %s" % NAMES[o[k]], all(abs(got[n] - want[n]) < 0.01 for n in want), "%r, wanted %r" % (got, want))
        g.shot(os.path.join(out, "race_%d.png" % k))
        if k < 2:
            CP.G_kill_race(g)
    t1, _ = CP.run(g, 1.0)
    g.select(0)
    time.sleep(0.6)
    CP.save_result(g)
    check("saved: seed and preset", CP.entry(lst, 0)[1] == seed and CP.entry(lst, 0)[7] >> 16 == o[2] + 1, repr(CP.entry(lst, 0)))
    CP.leave(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    CP.seed_page(g, seed)
    put_offers(g, o)
    check("the first offer has no time, the seed is saved", (f32(g, P.CH_BEST), i32(g, P.CH_SAVED)) == (0.0, 0))
    press(g, OFFER0 + 2, wait=0.5)
    check("offer 2: the best time, saved", abs(f32(g, P.CH_BEST) - t1) < 1e-4 and i32(g, P.CH_SAVED) == 0, "%.2f %d" % (f32(g, P.CH_BEST), i32(g, P.CH_SAVED)))
    g.shot(os.path.join(out, "race_page_offer.png"))
    set_mode(g, 0)
    g.write(C.km_field("km_mix", C.MOUSE_EXE), struct.pack("<I", o[2]))
    CP.choose(g, o[2], 0)
    check("the same Mix freely chosen: the same best time and entry", CP.drawn(g)[0] == o[2] and abs(f32(g, P.CH_BEST) - t1) < 1e-4 and i32(g, P.CH_SAVED) == 0, "%r, %.2f, entry %d" % (CP.drawn(g), f32(g, P.CH_BEST), i32(g, P.CH_SAVED)))
    CP.start(g)
    check("... its phantom in the race", CP.ghost(g) == (True, 0, "moorhuhn"), repr(CP.ghost(g)))
    t2, _ = CP.run(g, 0.0)
    check("... a faster run", t2 < t1, "%.2f, %.2f" % (t2, t1))
    CP.G_kill_race(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    set_mode(g, 1)
    CP.seed_page(g, seed)
    put_offers(g, o)
    press(g, OFFER0 + 2, wait=0.5)
    check("back to the offers: the faster time there, one entry in the file", abs(f32(g, P.CH_BEST) - t2) < 1e-4 and os.path.getsize(lst) == P.CHL_ENTRY,
          "%.2f, %d bytes" % (f32(g, P.CH_BEST), os.path.getsize(lst)))


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(C.__file__), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"],
                   check=True, stdout=subprocess.DEVNULL)
    F.labels(build)
    NAMES.update({k: CP.preset_name(build, k) for k in (*range(P.CH_N_NAMED), *range(MIX, MIX + P.CH_SET_COUNT))})
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_offers")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)

    def clean():
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith("daily-") or f.startswith("chal"):
                os.remove(os.path.join(T.PH, f))
    try:
        for part in sys.argv[3:] or ("look", "seeds", "chance", "keys", "mouse", "race"):
            print("==", part, flush=True)
            clean()
            if part in ("look", "keys"):
                with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                    for e in D.SAVED:
                        f.write(D.entry(*e))
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                globals()[part](g, out, build)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_offers", texts)
        os.remove(texts + ".bak_offers")
        clean()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
