"""Pictures for the docs of the pages Statistik, Erfolge and Gespeichert (patch 1.12), with
made-up numbers of a player who has raced a while (sandbox only; no keyboard, focus or mouse).

usage: doc_shots.py <build dir> <out dir> [--ach-sel KEY] [--only-ach | --only-ch | --only-race]

--only-ach: only the page of achievements with KEY selected, as ach-KEY.png (to check the
layout with a long explanation, e.g. escape or presets).
--only-ch: only the pages of the challenges (18, 36, 38, 37).
--only-race: the race of that draw for 19-challenge-race.png (pictures race-cd*.png in the
countdown, race-go*.png after the start).

<build dir>: a patcher output. The tool makes a test build of it (prep_class5.py) in a free game
folder, puts the build's text files there, writes a list of saved challenges (some with best
times, so their best-time column has medal colours) and restores the fixtures before and after.

Pictures in <out dir>: 21-stats.png, 22-achievements.png, 20-challenge-saved.png,
18-challenge-page.png (three offers, a Mix and the driver Pumpkin chosen) (the names of
the files in screenshots/), and the questions of the two resets (conf-stats.png, conf-ach.png). The stats block is written into the running game; the game's own
check then adds the achievements whose thresholds the numbers reach.
"""
import datetime
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import gametexts
import ghostlib as G
import ghosttest as T

P = F.P
ST = P.ST

# made-up numbers (fields of P.ST_FIELDS; f = float)
STATS = {
    "time": 26300.0, "dist": 1853000.0, "top": 312 / 3.6, "avg": 141 / 3.6, "avg_track": 2,
    "races": 214, "opp_races": 120, "wins": 37, "places": 288, "champs": 9,
    "ch": 41, "gold": 12, "silver": 15, "bronze": 9, "nomedal": 5,
    "streak": 0, "lastday": 0, "beststreak": 9, "used": 640, "records": 23, "dgold": 4,
    "preset_bits": 0, "hits": 158, "crashes": 402, "hits_given": 212,
}
EARNED = ("m50", "m100", "m150", "m200", "gold", "rival200", "km100", "f1", "allhit", "escape", "fake")
# saved challenges, oldest first: (seed or None for the daily one, best time as a share of the
# medal times: 0 none, 1 gold, 2 silver, 3 bronze; the preset; who drove the best time)
SAVED = ((341720, 2, 4, 0), (402917, 0, 6, 1), (290041, 1, 5, 2), (773104, 3, 13, 3), (511800, 0, 18, 4),
         (129055, 2, 7, 5), (819004, 0, 16, 6), (None, 1, -1, 0), (674126, 0, 9, 3))
TODAY = (datetime.date(2026, 11, 30) - datetime.date(1601, 1, 1)).days


def entry(seed, medal, preset=P.TUNE_PRESET_DEFAULT, char=0):
    day = 0
    if seed is None:
        day, seed = TODAY, P.challenge_daily_seed(TODAY)
        col = P._draw_set(seed, day)
        preset = -1 if col < P.CH_SET_COUNT else col - P.CH_SET_COUNT
    track, start, share, char, values = P.challenge_draw(seed, day, preset, char)
    best = 0.0
    if medal:
        best = (P.challenge_medals(seed, day, preset)[medal - 1] or 30 + 7 * medal) - 0.37     # (a preset without measured times)
    return struct.pack("<IIfiiiii", day, seed, best, track, round(share * P.CH_PATHS[track]), P.challenge_percent(start),
                       P.top_kmh(values, char), char | P.challenge_seed_version(seed) << P.CHL_VER_SHIFT | preset + 1 << P.CHL_PRESET_SHIFT)


def put_stats(g):
    for name, v in STATS.items():
        a = g.gp + ST[name]
        g.write(a, struct.pack("<f" if "%s f" % name in P.ST_FIELDS else "<i", v))
    g.write(g.gp + ST["mark"], struct.pack("<I", P.STATS_MAGIC))
    for src, dst in P.ST_A_COPY:            # the achievements' own counters (1.13): the same numbers
        g.write(g.gp + ST[dst], g.read(g.gp + ST[src], 4))
    g.write(g.gp + ST["a_mark"], struct.pack("<I", P.ACH_MAGIC))
    g.write(g.gp + ST["a_top"], struct.pack("<f", 287 / 3.6))      # the top speed before a Turbodose (1.13)
    bits = sum(1 << P.ACH[k] for k in EARNED)
    g.write(g.gp + ST["ach"], struct.pack("<II", bits & 0xFFFFFFFF, bits >> 32))


def challenge_race(g, out):
    """19-challenge-race.png: the race of that draw. Pictures every 0.4 s from the load through the
    countdown (race-cd<n>.png) and with full throttle after the start (race-go<n>.png); pick one."""
    offers_page(g, out)
    n0 = g.init_count()
    F.press(g, P.CH_ITEM_NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.2)
    cm = g.u32(0x5E8520)
    n = 0
    t0 = time.time()
    while F.f32(g, cm + 0x20) <= 0.0 and time.time() - t0 < 20:
        g.shot(os.path.join(out, "race-cd%02d.png" % n))
        n += 1
        time.sleep(0.4)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    for k in range(6):
        time.sleep(0.5)
        g.shot(os.path.join(out, "race-go%d.png" % k))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))


def run(g, out, ach_sel, only_ach=False, only_ch=False, only_race=False):
    g.page(0)
    time.sleep(0.5)
    put_stats(g)
    time.sleep(0.5)
    if only_race:
        challenge_race(g, out)
        return
    if only_ch:
        challenge_page(g, out)
        return
    if not only_ach:
        g.page(P.PAGE_STATS)
        time.sleep(1.0)
        g.shot(os.path.join(out, "21-stats.png"))
    pos = P.ACH_POS[ach_sel]
    top = max(0, pos - 4)
    g.write(P.ACH_TOP, struct.pack("<I", top))
    g.write(P.ACH_SEL, struct.pack("<I", pos))
    g.page(P.PAGE_ACH)
    time.sleep(1.0)
    print("achievements:", [s for _, _, s in C.items(g)])
    g.shot(os.path.join(out, "22-achievements.png" if not only_ach else "ach-%s.png" % ach_sel))
    if only_ach:
        return
    for kind, name in ((P.CONF_ST_RESET, "conf-stats.png"), (P.CONF_ACH_RESET, "conf-ach.png")):   # the resets' questions (1.13)
        g.write(P.CONF_KIND, struct.pack("<I", kind))
        g.page(P.PAGE_CONF)
        time.sleep(1.0)
        print(name, [s for _, _, s in C.items(g)])
        g.shot(os.path.join(out, name))
    g.page(0)
    time.sleep(0.3)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    F.press(g, P.MODE_ITEM_CH)
    F.draw(g, P.CH_ITEM_LIST, wait=1.0)
    import challenge_tabs as TB
    TB.to_entry(g, 3)
    print("saved:", [s for _, _, s in C.items(g)])
    g.shot(os.path.join(out, "20-challenge-saved.png"))
    challenge_page(g, out)


def offers_page(g, out, driver=3, preset=5):
    """18-challenge-page.png: the challenge page with a seed whose three offers have a Mix: the second one and Pumpkin chosen
    (preset: the choice of "all presets", not seen)."""
    import challenge_presets as CP
    F.put_pick(g, preset, driver)
    g.write(g.gp + P.CH_MODE, struct.pack("<I", P.CH_MODE_OFFERS))
    g.page(0)
    time.sleep(0.3)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    F.press(g, P.MODE_ITEM_CH)
    F.draw(g, P.CH_ITEM_RANDOM, wait=1.0)
    CP.seed_page(g, 341720)
    import challenge_offers as CO
    CO.put_offers(g, (3, P.CH_PRESET_MIX + 36, 11))
    F.press(g, P.CH_ITEM_OFFER0 + 1, wait=1.0)
    g.write(g.menu + 0x148, struct.pack("<i", P.CH_ITEM_NEXT))
    time.sleep(0.5)
    print("challenge page:", [s for _, _, s in C.items(g)])
    g.shot(os.path.join(out, "18-challenge-page.png"))


def challenge_page(g, out):
    """The pages of the challenges: 18, then 36, 38, 37 and 39."""
    offers_page(g, out)
    # 36-challenge-levels.png: the tab Level in the middle of the levels (their times: put_levels)
    F.draw(g, P.CH_ITEM_LEVEL, wait=1.0)
    g.write(C.NAV_INJ + 4, struct.pack("<f", 1.0))
    time.sleep(0.8)
    g.write(C.NAV_INJ + 4, struct.pack("<f", 1.0))
    time.sleep(0.8)
    g.shot(os.path.join(out, "36-challenge-levels.png"))
    # 38-challenge-week.png: the tab Täglich on a Friday, four days driven
    import challenge_levels as CL
    friday = TODAY + 4
    os.makedirs(os.path.dirname(os.path.join(T.GAME, P.STR_WK_FILE)), exist_ok=True)
    with open(os.path.join(T.GAME, P.STR_WK_FILE), "wb") as f:
        f.write(P.challenge_week_file({TODAY + k: day_time(TODAY + k, n) for k, n in ((0, 0), (1, 2), (3, 1), (4, 0))}, TODAY))
    CL.LAB = F.labels(sys.argv[1])
    CL.set_day(g, friday)
    g.write(g.gp + P.DAILY_ENTRY, bytes(4))
    F.draw(g, P.CH_ITEM_DAILY, wait=1.0)
    g.write(g.menu + 0x148, struct.pack("<i", 4))
    time.sleep(0.8)
    g.shot(os.path.join(out, "38-challenge-week.png"))
    # 37-two-players.png: the page of two players at the start of a round on level 22, 3 : 2, three offers, "Fallen" on, Weiter selected
    g.write(g.gp + P.TP_SAVE, struct.pack("<4I", P.TP_MAGIC, 3, 2, 0))
    F.put_set(g, traps=True)
    F.open_two(g, wait=1.0)
    import challenge_two as CT
    CT.type_seed(g, P.CH_LEVELS[21][0])
    g.write(CT.fld("km_tpoffers"), bytes((3, P.CH_PRESET_MIX + 36, 11)))
    g.write(CT.fld("km_tppreset"), struct.pack("<I", 3))
    g.write(CT.fld("km_tpask"), struct.pack("<I", 0))                      # (the first offer is chosen)
    F.open_two(g, wait=1.0)                                               # (opened again it draws the round as it is)
    g.write(g.menu + 0x148, struct.pack("<i", P.CHL_ITEM_NEXT))
    time.sleep(0.5)
    g.shot(os.path.join(out, "37-two-players.png"))
    CT.rules(g)                                                           # 39-two-rules.png: its page "Regeln"
    time.sleep(0.5)
    g.shot(os.path.join(out, "39-two-rules.png"))


def day_time(day, medal):
    """A best time of a day's challenge that wins medal 0 (gold) to 2."""
    return P.challenge_medals(P.challenge_daily_seed(day), day)[medal] - 0.37


def put_levels(n=11):
    """Best times for the first n levels."""
    with open(os.path.join(T.GAME, P.STR_LV_FILE), "wb") as f:
        for k, (seed, preset) in enumerate(P.CH_LEVEL_KEYS[:n]):
            best = P.challenge_medals(seed, 0, preset)[(0, 0, 1, 0, 2, 1, 0)[k % 7]] - 0.31 - 0.13 * k % 0.4
            f.write(struct.pack("<IIfiiiii", 0, seed, best, 0, 0, 0, 0, k % 7 | P.challenge_seed_version(seed) << P.CHL_VER_SHIFT | preset + 1 << P.CHL_PRESET_SHIFT))



def main():
    build, out = sys.argv[1], sys.argv[2]
    ach_sel = sys.argv[sys.argv.index("--ach-sel") + 1] if "--ach-sel" in sys.argv else "kmh500"
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "doc_shots.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    C.MOUSE_EXE = exe                # (km_field reads this build's fields, not those of an older test exe)
    kept_texts = gametexts.install(build, T.GAME)
    T.restore()
    with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
        for e in SAVED:
            f.write(entry(*e))
    put_levels()
    g = G.Game(exe)
    try:
        run(g, out, ach_sel, "--only-ach" in sys.argv, "--only-ch" in sys.argv, "--only-race" in sys.argv)
    finally:
        g.kill()
        time.sleep(1.0)
        gametexts.restore(kept_texts)
        T.restore()


if __name__ == "__main__":
    main()
