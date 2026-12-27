"""The choice of Zufall between all presets and the seed's three offers (patch 1.14, issue #45) in a sandbox game (no keyboard,
focus or mouse of the user).

usage: challenge_offers.py <build dir> <out dir> [look] [seeds] [keys] [mouse] [race]     (all without a word, about 9 minutes)

<build dir>: a build of the working tree, German or English (a folder with "_en" in its name). Pictures in <out dir>.

look:   both kinds of the page, each with every row and every offer selected; the longest names. Look at the pictures.
seeds:  32 seeds of every track, a third of them with a Mix, typed in: the names on the three buttons, the preset drawn, the medals as in
        Python (challenge_random_offers, challenge_medals). challenge_seeds.py draws compares the offers of all seeds.
        seeds0, seeds1, seeds2: the same in three parts, to run side by side.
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
PRESET, DRIVER, MODE, OFFER0 = P.CH_ITEM_ROW0, P.CH_ITEM_ROW0 + 1, P.CH_ITEM_MODE, P.CH_ITEM_OFFER0
GREEN = "<color 120 230 120 255>"
NAMES = {}
MIX = P.CH_PRESET_MIX


def offers(g):
    return P.challenge_random_offers(g.u32(P.CH_SEED0))


def mode(g):
    return int(g.u32(g.gp + P.CH_MODE) == P.CH_MODE_OFFERS)


def shown(g):
    """(the names on the three buttons, which one is green), None without them."""
    its = C.items(g, raw=True)[OFFER0:OFFER0 + 3]
    if [t for t, _, _ in its] != [1, 1, 1]:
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
    for k in range(3):
        TB.put(g, OFFER0 + k)
        shot("offers_%d" % k)
    TB.put(g, DRIVER)
    shot("offers_driver")
    # the widest rows of names
    some = [(P.challenge_random_offers(s), s) for s in range(100037, 900000, 13)]
    wide = sorted(((sum(len(NAMES[p]) for p in o), s) for o, s in some), reverse=True)[:2]
    # with a Mix: the widest rows with it at each place, and the Mix with the longest lines of values
    long_ = max(range(MIX, MIX + P.CH_SET_COUNT), key=lambda k: len(P.values_list(CP.values_of(k), P.VALUES_CH, "de")))
    wide += [max((sum(len(NAMES[p]) for p in o), s) for o, s in some if o[k] >= MIX) for k in range(3)] + [next((0, s) for o, s in some if o[2] == long_)]
    for n, (_, s) in enumerate(wide):
        CP.seed_page(g, s)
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
    bad, n = [], 0
    for track in tracks:
        some = [(track + 1) * 100000 + 137 + 311 * k for k in range(200)]
        mixed = lambda s: max(P.challenge_random_offers(s)) >= MIX
        for seed in [s for s in some if not mixed(s)][:21] + [s for s in some if mixed(s)][:11]:
            CP.seed_page(g, seed)
            o = P.challenge_random_offers(seed)
            for _ in range(10):                                  # (a busy PC draws the next picture late)
                got = g.u32(P.CH_SEED0), shown(g), i32(g, P.CH_PRESET), struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
                ok = got[:3] == (seed, ([NAMES[p] for p in o], [0]), o[0]) and all(abs(a - b) < 0.0101 for a, b in zip(got[3], P.challenge_medals(seed, 0, o[0])))
                if ok:
                    break
                time.sleep(0.1)
            n += 1
            if not ok:
                bad.append((seed, o, got))
    check("%d typed seeds of the tracks %s: the offers as in Python, the first one drawn, its medals" % (n, list(tracks)), not bad, "%d wrong %r" % (len(bad), bad[:3]))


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
    way("offers, down: the first offer, the driver, the choice, Weiter", "down", (OFFER0, DRIVER, MODE, P.CH_ITEM_NEXT))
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
    check("Q from an offer: Täglich, today's challenge, labels", TB.where(g)[:3] == (P.PAGE_CH, P.CH_ITEM_DAILY, P.CH_TAB_DAILY) and shown(g) is None
          and [C.items(g, raw=True)[k][0] for k in (PRESET, DRIVER, MODE)] == [0, 0, 0], repr(TB.where(g)))
    want = P.challenge_draw(P.challenge_daily_seed(g.u32(P.CH_DAY)), g.u32(P.CH_DAY))
    check("Täglich: as in Python", CP.drawn(g)[1:] == want[3:])
    TB.key(g, "down")
    check("Täglich, down from the tab: Weiter", C.sel(g) == P.CH_ITEM_NEXT)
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
    seed = next(s for s in range(341720, 400000) if P.challenge_random_offers(s)[2] >= MIX and all(P.challenge_medals(s, 0, k)[0] for k in P.challenge_random_offers(s)))
    o = P.challenge_random_offers(seed)                        # (the last one a Mix)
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
    check("the first offer has no time", (f32(g, P.CH_BEST), i32(g, P.CH_SAVED)) == (0.0, -1))
    press(g, OFFER0 + 2, wait=0.5)
    check("offer 2: the best time, saved", abs(f32(g, P.CH_BEST) - t1) < 1e-4 and i32(g, P.CH_SAVED) == 0, "%.2f %d" % (f32(g, P.CH_BEST), i32(g, P.CH_SAVED)))
    g.shot(os.path.join(out, "race_page_offer.png"))
    set_mode(g, 0)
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
        for part in sys.argv[3:] or ("look", "seeds", "keys", "mouse", "race"):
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
