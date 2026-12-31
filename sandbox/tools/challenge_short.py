"""The short stretches of the challenges (CH_SHORT, 1.14, #35, #45) in a sandbox game: the times of before, made-up files only. No keyboard, focus or mouse.
usage: challenge_short.py <build dir> <out dir> [files] [race] [week] [two] [unlock] [drive]

files   levels1.dat, challenges4.dat and drivers1.dat as a build before the short stretches wrote them (draw version 1): the short seeds lose their times, the
        levels their medals, all others keep them; the levels behind a hit one. Level 6.6 had another seed then: its time does not count either.
race    a hit level: no phantom of the longer stretch, the metres in the race, a new time and phantom that stay after a restart of the game; a
        level that is not hit keeps its phantom.
week    week1.dat of before: the days with a short stretch lose their times; one that is driven again keeps its new time after a restart.
unlock  the level behind a hit one closes without a medal of its own, and the part of the challenges that opened with it, unless it was used; a new
        medal opens both.
drive   levels 1.7 and 2.3 and a short stretch of Fabrik driven to their real finish by the computer's driver: the place where the clock stops against the finish
        line, the time kept; "Neustart" in the middle, "Rennen wiederholen" behind the finish. Pictures of the line.
two     two-round.dat of before: a round on a short stretch is dropped, on another one it goes on.
"""
import math
import os
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_levels as L
import challenge_presets as X
import challenge_times as M
import challenge_two as W2
import challenge_unlock as U
import challenge_week as W
import e2e_race as E
import finish_line as FL
import geo_params as GEO

F, C, G, T, TB, S, P, check, km = L.F, L.C, L.G, L.T, L.TB, L.S, L.P, L.check, L.km
HIT = [k for k, (seed, _) in enumerate(P.CH_LEVELS) if P.challenge_short(seed) is not None]
SAVED = os.path.join(T.GAME, P.STR_CHL_FILE)
OLD_SEED, OLD_AT = 685685, 45                    # level 6.6 until the short stretches
DRIVERS = os.path.join(T.GAME, P.STR_DR_FILE)


def old_entry(seed, preset, best, slot=0, day=0, char=0, version=1):
    return struct.pack("<IIfiiiii", day, seed, best, slot, 0, 0, 0, char | version << P.CHL_VER_SHIFT | preset + 1 << P.CHL_PRESET_SHIFT)


def versions(path):
    data = open(path, "rb").read() if os.path.exists(path) else b""
    return {struct.unpack_from("<I", data, at + 4)[0]: (data[at + 0x1D], round(struct.unpack_from("<f", data, at + 8)[0], 2)) for at in range(0, len(data), P.CHL_ENTRY)}


def levels_before():
    """All 48 levels with 5 seconds (gold everywhere)."""
    return [old_entry(seed, preset, 5.0 - 0.01 * k, char=k % 7) for k, (seed, preset) in enumerate(L.KEYS)]


def files(g, out):
    L.open_level(g)
    want = [0 if k in HIT else 3 for k in range(48)]
    want = [P.LV_LOCKED if k and k - 1 in HIT and not m else m for k, m in enumerate(want)]
    got = L.medals_of(g, 48)
    check("levels: the %d short ones without a medal, the other %d with theirs, all open" % (len(HIT), 48 - len(HIT)), got == want, repr(got))
    check("... the first of them is the next one", km(g, "km_lvsel") == HIT[0], repr(L.state(g)))
    L.shot(g, out, "files_levels")
    for k in (HIT[0], HIT[0] + 1, HIT[-1], 47):
        L.goto(g, k + 1)
        check("level %d: %s" % (k + 1, "no time" if k in HIT else "its time"), abs(L.f32(g, P.CH_BEST) - (0 if k in HIT else 5.0 - 0.01 * k)) < 1e-3, repr(L.f32(g, P.CH_BEST)))
        check("... its length", abs(L.f32(g, P.CH_LEN) - P.challenge_draw(L.KEYS[k][0])[2]) < 1e-6, "%.0f m" % (L.f32(g, P.CH_LEN) * P.CH_PATHS[k % 8]))
    L.shot(g, out, "files_level_last")
    L.goto(g, HIT[0] + 1)
    L.shot(g, out, "files_level_short")
    TB.to_tab(g, P.CH_TAB_LIST)
    time.sleep(0.5)
    rows = L.texts(g)
    check("Gespeicherte: the time of the other one stays, that of the short one is gone", any("00:11:11" in s for s in rows) and not any("00:22:22" in s for s in rows), repr(rows[:40]))
    L.shot(g, out, "files_saved")


def race(g, out, again):
    first, hit = 0, HIT[0]
    names = ["level-%d-%d.mhk2" % L.KEYS[k] for k in (first, hit)]
    L.open_level(g)
    if again:
        L.goto(g, hit + 1)
        check("after a restart: the new time of the short level", abs(L.f32(g, P.CH_BEST) - again) < 1e-3, repr((L.f32(g, P.CH_BEST), again)))
        L.start(g)
        check("... with its phantom", S.ghost(g)[0], repr(S.ghost(g)))
        return None
    L.goto(g, first + 1)
    L.start(g)
    L.drive(g, "level 1", 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    shutil.copyfile(os.path.join(T.PH, names[0]), os.path.join(T.PH, names[1]))          # a phantom of the longer stretch
    L.goto(g, hit + 1)
    L.start(g)
    check("the short level: no phantom of the longer stretch", not S.ghost(g)[0], repr(S.ghost(g)))
    seed, preset = L.KEYS[hit]
    track, _, share, _, _ = P.challenge_draw(seed)
    metres = share * P.CH_PATHS[track]
    check("the metres in the race", abs(g.u32(P.CH_METRES) - metres) < 15, "%d, %.0f" % (g.u32(P.CH_METRES), metres))
    L.shot(g, out, "race_short")
    L.drive(g, "the short level", 0.0)
    best = L.f32(g, P.CH_BEST)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    check("its entry has the new version", versions(L.FILE).get(seed) == (P.CH_SHORT_VERSION, round(best, 2)), repr((versions(L.FILE).get(seed), best)))
    check("... gold", L.medals_of(g, hit + 1)[hit] == 3, repr(L.medals_of(g, 9)))
    other = L.KEYS[2]
    check("the others have version 1", all(v == (1 if P.challenge_short(s) is None else v) for s, (v, _) in versions(L.FILE).items()) and versions(L.FILE)[other[0]][0] == 1, repr(versions(L.FILE)))
    L.goto(g, first + 1)
    L.start(g)
    check("level 1 again: its phantom", S.ghost(g)[0], repr(S.ghost(g)))
    return best


def unlock(g, out):
    olds, k = levels_before(), next(h for h in HIT if h % 8 == 7)          # k: the last level of a group
    def put(count, done=0):
        U.put(g, level=3, medals=1, done=done | 1 << P.TOUR_CH)
        g.write(g.gp + P.ST["ch"], struct.pack("<I", 50))                  # (challenges driven: no first page of them)
        L.put_file(L.FILE, olds[:count])
        g.page(0)
        time.sleep(0.3)
        g.page(P.PAGE_MODE)
        time.sleep(0.5)
        F.press(g, P.MODE_ITEM_CH, wait=0.6)
    put(HIT[0] + 1)
    got = L.medals_of(g, 9)
    check("medals on 1.1 to 1.7 before: 1.7 open without one, 1.8 locked", got == [3] * HIT[0] + [0] + [P.LV_LOCKED] * 2, repr(got))
    olds = [L.level_entry(n, 1) if n in HIT and n != k else e for n, e in enumerate(olds)]          # so that it is the next one to do
    group = (k + 1) // 8
    for used in (True, False):
        put(k + 1, done=1 << P.CH_STAGES[group - 1] if used else 0)
        got = L.medals_of(g, k + 2)
        check("medals up to %d.8 before: %d.8 without one, %d.1 locked" % (group, group, group + 1), got[k:] == [0, P.LV_LOCKED], repr(got))
        U.tabs_are(g, "... what opened with it, %s" % ("used" if used else "not used"), P.PAGE_LV, group if used else group - 1, False)
    L.shot(g, out, "unlock_locked")
    check("... it is the next one to do", km(g, "km_lvsel") == k, repr(km(g, "km_lvsel")))
    L.start(g)
    L.drive(g, "the short level %d.8" % group, 0.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    time.sleep(0.5)
    got = L.medals_of(g, k + 2)
    check("... with its new medal %d.1 is open" % (group + 1), got[k:] == [3, 0], repr(got))
    U.tabs_are(g, "... and what belongs to it", P.PAGE_LV, group, False)
    L.shot(g, out, "unlock_open")


def fast(g):
    """The kart of player 1 is driven by the learned driver without a throttle limit, with its Turbodose."""
    X.go(g)
    g.write(g.gp + 0x2E6C, struct.pack("<2i", 100, 6))
    g.write(g.gp + 0x2D94, b"NEWGSTDG")
    GEO.apply(g.write, g.read, C.MOUSE_EXE, [1] * 6, {"on": 1})
    g.write(int(os.environ["E2E_PLANNERS"], 16), bytes(4))
    E.take_over(g, 0)


def to_line(g, out, name, metres, cut=False):
    """Drives to the real finish. Returns the time, or None. cut: a shortcut may lead past the line; the game's way jumps over it where the kart comes back to the road."""
    fast(g)
    place = (L.f32(g, P.CH_START) + L.f32(g, P.CH_LEN)) % 1.0
    long = FL.length(g)
    unit = P.CH_PATHS[g.u32(g.gp + 0x20)] / long
    a, b, mid = (FL.point(g, (place + d) % 1.0) for d in (-0.001, 0.001, 0.0))
    n = math.hypot(b[0] - a[0], b[2] - a[2])
    u = ((b[0] - a[0]) / n, (b[2] - a[2]) / n)
    car, cm, t0, near, fired = g.car(), g.u32(0x5E8520), time.time(), False, False
    while time.time() - t0 < 90:
        t = L.f32(g, cm + 0x20)
        if not fired and t >= 0.6:
            g.write(g.u32(car + 0x1F4) + 0x22, b"\1")
            fired = True
        x, y, z = struct.unpack("<3f", g.read(car + 0x10, 12))
        along = ((x - mid[0]) * u[0] + (z - mid[2]) * u[1]) * unit
        if g.race_phase() >= 4 or L.i32(g, car + 0x264) >= 3:
            v = math.hypot(*struct.unpack("<3f", g.read(car + P.CAR_VELOCITY, 12))[::2]) * unit
            g.shot(os.path.join(out, name + "_over.png"))
            ok, _ = F.finish_state(g)
            time_ = L.f32(g, g.gp + P.PHANTOM_RUN + 0x58)
            print("   %s: %.0f m in %.2f s, the clock stops %+.1f m behind the line, %.0f m/s, slope of the road there %.0f %%" % (name, metres, time_, along, v, 100 * (b[1] - a[1]) / n))
            check("%s: the race ends on the line" % name, ok and -3 < along < 3 + v * 0.1 + (100 if cut and L.f32(g, P.CH_DONE) > L.f32(g, P.CH_LEN) + 0.005 else 0), "%.1f m" % along)
            g.shot(os.path.join(out, name + "_result.png"))
            return time_
        if not near and -15 < along < -5 and abs((x - mid[0]) * u[1] - (z - mid[2]) * u[0]) < 60:
            near = True
            g.shot(os.path.join(out, name + "_line.png"))
        time.sleep(0.002)
    check("%s: reached the finish" % name, False, "%.0f m" % (L.f32(g, P.CH_DONE) * P.CH_PATHS[g.u32(g.gp + 0x20)]))
    return None


def drive(g, out):
    fabrik = 500021                                                # 358 m, the line behind a crest
    for name, k, seed in [("level%d" % (n + 1), n, L.KEYS[n][0]) for n in HIT[:2]] + [("fabrik", None, fabrik)]:
        if k is not None:
            L.open_level(g)
            L.goto(g, k + 1)
            L.start(g)
            preset = L.KEYS[k][1]
        else:
            preset = 2                                             # 150 cc
            F.put_pick(g, preset, 0)
            TB.to_tab(g, P.CH_TAB_RANDOM)
            X.seed_page(g, seed)
            check("Zufall: the short stretch of Fabrik", abs(L.f32(g, P.CH_LEN) - P.challenge_draw(seed)[2]) < 1e-6, repr(L.f32(g, P.CH_LEN)))
            L.shot(g, out, name + "_page")
            L.start(g, TB.first(g) + TB.NEXT)
        track, start, share = P.challenge_draw(seed)[:3]
        metres = share * P.CH_PATHS[track]
        fast(g)
        time.sleep(4)
        done = L.f32(g, P.CH_DONE)
        M.OUT = out
        M.again(g, lambda: M.restart(g))
        check("%s: 'Neustart' in the middle: at the start again, the same length" % name, done > 0.01 and L.f32(g, P.CH_DONE) < 0.01 and abs(L.f32(g, P.CH_LEN) - share) < 1e-6,
              repr((done, L.f32(g, P.CH_DONE))))
        g.shot(os.path.join(out, name + "_start.png"))
        one = to_line(g, out, name + "_1", metres)
        if one is None:
            continue
        medals = P.challenge_medals(seed, 0, preset)
        check("%s: the best time is that of the run" % name, abs(L.f32(g, P.CH_BEST) - one) < 0.011, repr((one, L.f32(g, P.CH_BEST), medals)))
        g.select(0)
        time.sleep(0.8)
        M.again(g, lambda: g.select(0))
        X.go(g)
        time.sleep(0.5)
        check("%s: 'Rennen wiederholen': the same stretch, with the phantom" % name, abs(L.f32(g, P.CH_LEN) - share) < 1e-6 and S.ghost(g)[0], repr((L.f32(g, P.CH_LEN), S.ghost(g))))
        two_ = to_line(g, out, name + "_2", metres)
        if two_ is not None:
            check("%s: the better one of both is the best time" % name, abs(L.f32(g, P.CH_BEST) - min(one, two_)) < 0.011, repr((one, two_, L.f32(g, P.CH_BEST))))
            g.select(0)
            time.sleep(0.8)
            F.leave(g)
            time.sleep(0.5)


def week_days():
    """(a Monday, its days with a short stretch): a week that has one on its first days"""
    for mon in range(W.MON, W.MON + 700, 7):
        short = [d for d in range(mon, mon + 7) if P.challenge_short(P.challenge_daily_seed(d)) is not None]
        if short and len(short) < 4 and short[0] < mon + 5:
            return mon, short


def week_before(mon):
    data = bytearray(P.challenge_week_file({mon + k: 20.0 + k for k in range(6)}, mon))
    for k in range(P.WK_SLOTS):
        at = P.WK_HEAD + 8 * k
        struct.pack_into("<I", data, at, struct.unpack_from("<I", data, at)[0] & ~P.WK_SHORT)
    struct.pack_into("<I", data, P.WK_BYTES - 4, P.challenge_week_sum(bytes(data)))
    return bytes(data)


def week(g, out, again):
    mon, short = week_days()
    L.set_day(g, mon + 5)
    W.open_week(g)
    if again:
        check("after a restart: the new time of the short day", W.cells(g) == W.want_cells(mon, mon + 5, again), repr(W.cells(g)))
        return None
    times = {mon + k: 20.0 + k for k in range(6) if mon + k not in short}
    check("the week: the days with a short stretch without a time, the others with theirs", W.cells(g) == W.want_cells(mon, mon + 5, times), repr((short, W.cells(g))))
    L.shot(g, out, "week")
    W.goto(g, short[0])
    check("... no best time on it", L.f32(g, P.CH_BEST) == 0)
    L.start(g)
    L.drive(g, "the short day", 0.0)
    times[short[0]] = L.f32(g, P.CH_BEST)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    check("... its new time in the file and on the page", W.cells(g) == W.want_cells(mon, mon + 5, times) and set(W.read_file()) == set(times), repr((W.cells(g), W.read_file())))
    return times


def two(g, out):
    W2.fresh(g)
    W2.turn_of(g, 0.0)
    good = open(W2.ROUND, "rb").read()
    n, at_v, at_s = 4 * len(P.TPR_FIELDS), 4 * P.TPR_FIELDS.index("version"), 4 * P.TPR_FIELDS.index("seed")
    short, long = L.KEYS[HIT[0]][0], L.KEYS[0][0]
    for name, seed, version, goes in (("a short stretch, before", short, 1, False), ("a short stretch, now", short, 2, True), ("another stretch, before", long, 1, True), ("another stretch, version 2", long, 2, False)):
        g.kill()
        time.sleep(1.0)
        data = bytearray(good[:n])
        struct.pack_into("<I", data, at_v, version)
        struct.pack_into("<I", data, at_s, seed)
        open(W2.ROUND, "wb").write(bytes(data))
        g = G.Game(C.MOUSE_EXE)
        W2.open_tab(g)
        check("an open round on %s: %s" % (name, "goes on" if goes else "a new one"), km(g, "km_tpphase") == (P.TP_SECOND if goes else P.TP_FIRST), repr(km(g, "km_tpphase")))
    W2.turn_of(g, 0.0) if goes else None
    return g


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    W2.OUT[:] = [out]
    F.use_words(build)
    L.LAB.update(F.labels(build))
    L.LAB_BUILD[:] = [build]
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    os.environ["E2E_PLANNERS"] = [l for l in open(os.path.join(build, "build.log")) if "E2E_PLANNERS" in l][0].split()[2]
    kept_texts = L.gametexts.install(build, T.GAME)
    kept = None
    try:
        for part, again in [(p, a) for p in sys.argv[3:] or ("files", "race", "week", "two", "unlock", "drive") for a in ((0, 1) if p in ("race", "week") else (0,))]:
            if not again:
                T.restore(tour=True)
                before = levels_before()
                if part == "files":
                    before[OLD_AT] = old_entry(OLD_SEED, L.KEYS[OLD_AT][1], 5.0)
                L.put_file(L.FILE, before)
                other = next(s for s in range(300000, 400000) if P.challenge_short(s) is None)
                L.put_file(SAVED, [old_entry(other, 3, 11.11), old_entry(L.KEYS[HIT[1]][0] + 0, 3, 22.22, 1)])
                L.put_file(DRIVERS, [old_entry(L.KEYS[HIT[0]][0], L.KEYS[HIT[0]][1], 6.0, char=c) for c in range(3)])
                if part == "week":
                    os.makedirs(os.path.dirname(W.FILE), exist_ok=True)
                    open(W.FILE, "wb").write(week_before(week_days()[0]))
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                print("--", part, "again" if again else "", flush=True)
                if part == "files":
                    files(g, out)
                elif part in ("unlock", "drive"):
                    {"unlock": unlock, "drive": drive}[part](g, out)
                elif part == "two":
                    g = two(g, out)
                else:
                    kept = {"race": race, "week": week}[part](g, out, kept if again else None)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        L.gametexts.restore(kept_texts)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
