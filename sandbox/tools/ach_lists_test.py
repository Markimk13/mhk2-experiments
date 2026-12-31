"""The achievements that follow from saved times and from the Mix presets (1.14, issue #45, payload/ach_lists.py) in a sandbox game: Goldsammler (48 levels),
Goldener Monat (24 levels of one month), Alle am Steuer (7 drivers in one list), Gut gemixt (10 Mix presets). No keyboard, focus or mouse.
usage: ach_lists_test.py <build dir> <out dir> [levels] [month] [first] [short] [drivers] [mix] [daily] [two] [older:<build dir>] [look]
(German or English build; each part starts its own game, so parts can run side by side as processes of their own)

levels   46 levels with gold, then a 47th (not earned) and the 48th (earned); the popup, the result page.
month    22 of this month and 23 of the one before; the 23rd (not earned), the 24th (earned).
first    a save of an older version with everything done: the three at the first main menu, no Mix; saved and loaded; "Erfolge zurücksetzen": they
         stay away on the pages, after a restart and after a level given up, and come back with one level finished slower than bronze.
short    the same save with 47, 23 and 6: only "Alle Level geschafft"; the numbers on the page of achievements.
drivers  six drivers in one list, times on another track and in another class, one driver twice (not earned), the seventh (earned); a preset's list.
mix      ten Mix presets: the same one twice, another preset, the ninth (not earned), the tenth (earned).
daily    a daily challenge with gold: the look at the levels leaves the race's settings and its draw as they were; a day with a Mix counts.
two      a round of two players with a Mix, and a duel: nothing changes.
older    a save of this build in the build given (before these achievements): it runs, and keeps the bits.
look     pictures of the page of achievements with each of the four, in the language of MHK2_LANG.
"""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_flow as F
import challenge_back as BK   # noqa: E402
import challenge_levels as L
import challenge_tabs as TB
import challenge_two as TWO
import classtest as C
import driver_trial as DT
import gametexts
import ghostlib as G
import ghosttest as T
import stats_test as S

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
KEYS4 = tuple(P.ACH_LISTS)
OUT = [""]
SETTINGS = os.path.join(T.GAME, "settings.dat")


def earned(g):
    return [k for k in KEYS4 if S.has(g, k)]


def is_earned(g, name, want):
    check("%s: %s" % (name, ", ".join(want) or "none of them"), earned(g) == list(want), repr(earned(g)))


def mix_bits(g):
    return g.u32(g.gp + P.ACH_MIX_BITS) | g.u32(g.gp + P.ACH_MIX_BITS + 4) << 32


def put_mix(g, bits):
    g.write(g.gp + P.ACH_MIX, struct.pack("<3I", P.ACH_MIX_MAGIC, bits & 0xFFFFFFFF, bits >> 32))


def month_now():
    return P.challenge_month((int(time.time()) + 11644473600) // 86400)


def month_row(m, k, medal=3):
    seed, preset = L.month_key(m, k)
    return L.entry(P.LV_MONTH_BIT | m, seed, preset, L.slot(m, k), P.challenge_medals(seed, 0, preset)[3 - medal] - 0.2)


def level_row(k, medal=3):
    return L.level_entry(k, {3: 1, 2: 2, 1: 3}[medal])


def progress(g, key):
    """What the page of achievements says of this one: its last line."""
    page(g, key)
    name, desc = P.TEXTS[F.LANG[0]]["ach"][key]
    got = [s for _, _, s in S.items(g) if s.startswith(desc.replace("<br>", ""))]
    return got[0][len(desc.replace("<br>", "")):] if got else None


def page(g, key):
    pos = P.ACH_POS[key]
    g.page(0)
    time.sleep(0.4)
    g.write(P.ACH_SEL, struct.pack("<I", pos))
    g.write(P.ACH_TOP, struct.pack("<I", min(pos, len(P.ACH_ORDER) - P.ACH_ROWS)))
    g.page(P.PAGE_ACH)
    time.sleep(0.8)


def says(g, **want):
    got = {k: progress(g, k) for k in want}
    g.page(0)
    time.sleep(0.4)
    check("the page of achievements: %s" % ", ".join("%s %d" % kv for kv in want.items()),
          got == {k: P.TEXTS[F.LANG[0]]["ach_prog"] % (n, P.ACH_LISTS[k]) for k, n in want.items()}, repr(got))


def finish(g, name):
    """The stretch of the race that runs, driven to its end with gold; a picture with the popup, then the result."""
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    t0 = time.time()
    while i32(g, g.car() + 0x264) < 3 and time.time() - t0 < 40:
        time.sleep(0.01)
    time.sleep(0.5)
    g.shot(os.path.join(OUT[0], name + "_line.png"))
    ok, _ = F.finish_state(g)
    g.write(G.INJECT, bytes(12))
    time.sleep(0.3)
    g.shot(os.path.join(OUT[0], name + "_result.png"))
    check("%s: finished with gold" % name, ok and f32(g, g.gp + P.PHANTOM_RUN + 0x58) <= f32(g, P.CH_MEDALS), "%.2f" % f32(g, g.gp + P.PHANTOM_RUN + 0x58))


def leave(g):
    """Back to the page: the challenge driven stays selected, a level also after its first medal (lv_return)."""
    old = (g.u32(P.CH_SEED0), g.u32(P.CH_PRESET))
    g.select(0)
    time.sleep(0.8)
    back, now = F.leave(g), (g.u32(P.CH_SEED0), g.u32(P.CH_PRESET))
    check("... back on its page, the same challenge", back[1] and now == old, repr((back, old, now)))


def level(g, n, name):
    L.goto(g, n)
    check("the race of level %d" % n, L.start(g))
    finish(g, name)


def levels(g):
    is_earned(g, "46 levels", ())
    says(g, lv48=46)
    L.open_level(g)
    level(g, 2, "levels_47")
    is_earned(g, "47 levels with gold, level 1 with silver", ("lvall",))
    leave(g)
    level(g, 1, "levels_48")
    is_earned(g, "48 levels", ("lv48", "lvall"))
    leave(g)
    check("the page of the levels: 48 gold", L.medals_of(g, 48) == [3] * 48, repr(L.medals_of(g, 48)))


def before_levels():
    return [level_row(0, 2)] + [level_row(k) for k in range(2, 48)]


def month(g):
    is_earned(g, "22 and 23 levels of two months", ())
    says(g, lvmonth=23, lv48=0)
    L.open_level(g)
    L.to_list(g, 1)
    level(g, 23, "month_23")
    is_earned(g, "23 levels of this month", ())
    check("... the list shown is as before the look", (L.km(g, "km_lvlist"), L.km(g, "km_lvmonth")) == (1, month_now()), "")
    leave(g)
    L.to_list(g, 1)
    level(g, 24, "month_24")
    is_earned(g, "24 levels of this month", ("lvmonth",))
    leave(g)
    check("the page: 24 gold", L.km(g, "km_lvlist") == 1 and L.medals_of(g, 24) == [3] * 24, repr(L.medals_of(g, 24)))


def before_month():
    m = month_now()
    return [month_row(m, k) for k in range(22)] + [month_row(m - 1, k) for k in range(23)]


def all_drivers(n, track=1, cls=2):
    """Files of n drivers in one list, made from the track's phantom."""
    src = T.data(os.path.join(T.PH, "phantom-%d-%02d.mhk2" % (cls + 1, track + 1)))
    for char in range(n):
        d = bytearray(src)
        struct.pack_into("<2if", d, 0x50, cls, char, 100.0 + char)
        open(os.path.join(T.PH, DT.own(char, cls, track)), "wb").write(d)


def before_first():
    all_drivers(7)
    m = month_now()
    return [level_row(k) for k in range(48)] + [month_row(m - 1, k) for k in range(24)]


def restarted(g):
    """A race start writes settings.dat; the game again."""
    g.start_time_trial(0, 0)
    g.kill()
    time.sleep(1.0)
    g = G.Game(C.MOUSE_EXE)
    g.write(C.MOUSE_INJ, bytes(12))
    return g


def first(g):
    want = ("lv48", "lvmonth", "drivers7", "lvall")
    is_earned(g, "a save from before, everything done, at the main menu", want)
    check("... their popups wait", all(g.u32(P.ST_POP_Q + 4 * (P.ACH[k] >> 5)) >> (P.ACH[k] & 31) & 1 for k in want))
    check("... the marker, no Mix", (g.u32(g.gp + P.ACH_MIX), mix_bits(g)) == (P.ACH_MIX_MAGIC, 0))
    check("... no challenge is on", i32(g, P.CH_ACTIVE) == 0)
    put_mix(g, 1 << 63 | 1 << 5)
    g = restarted(g)
    is_earned(g, "after a restart", want)
    check("... the bits of the Mix presets", mix_bits(g) == 1 << 63 | 1 << 5, "%x" % mix_bits(g))
    page(g, "lv48")
    press(g, P.ACH_ITEM_RESET)
    press(g, P.CONF_ITEM_YES)
    check("'Erfolge zurücksetzen': no achievement, no Mix", (g.menu_state(), S.ach_bits(g), mix_bits(g), g.u32(g.gp + P.ACH_MIX)) == (P.PAGE_ACH, 0, 0, P.ACH_MIX_MAGIC), "%x" % S.ach_bits(g))
    says(g, lv48=48, lvmonth=24, drivers7=7, mix10=0)
    is_earned(g, "the page and the main menu give none back", ())
    g = restarted(g)
    is_earned(g, "... nor does a restart", ())
    L.open_level(g)
    is_earned(g, "... nor does the page of the levels", ())
    L.goto(g, 5)
    check("the race of level 5", L.start(g))
    BK.by_pause(g, OUT[0], "given_up", True)
    is_earned(g, "... nor a level given up", ())
    L.open_level(g)
    L.goto(g, 5)
    check("the race of level 5 again", L.start(g))
    L.drive(g, "level 5, too slow for a medal", f32(g, P.CH_MEDALS + 8) + 1.0)
    check("... slower than bronze", f32(g, g.gp + P.PHANTOM_RUN + 0x58) > f32(g, P.CH_MEDALS + 8), "%.2f" % f32(g, g.gp + P.PHANTOM_RUN + 0x58))
    is_earned(g, "one level driven to its end does, with any time", ("lv48", "lvmonth", "lvall"))
    leave(g)
    return g


def before_short():
    all_drivers(6)
    m = month_now()
    return [level_row(k) for k in range(47)] + [level_row(47, 2)] + [month_row(m, k) for k in range(23)] + [month_row(m - 1, k) for k in range(12)]


def short(g):
    is_earned(g, "a save from before with 47, 23 and 6", ("lvall",))
    says(g, lv48=47, lvmonth=23, drivers7=6, mix10=0)


def drivers(g):
    def time_of(char, cls=2, track=0, secs=80.0):
        DT.race(g, char, cls, track)
        DT.run(g, secs + char)
        DT.back(g)
    for char in range(5):
        time_of(char)
    is_earned(g, "five drivers", ())
    time_of(5, track=1, secs=500.0)                      # (no new highscore, here and below: that page asks for a name)
    time_of(6, cls=1, secs=500.0)
    time_of(4, secs=70.0)
    is_earned(g, "... two on another track and in another class, one twice", ())
    says(g, drivers7=5)
    time_of(5)
    is_earned(g, "six drivers", ())
    says(g, drivers7=6)
    os.remove(os.path.join(T.PH, DT.own(4)))             # as an older build left it: only the track's phantom is this driver's
    time_of(6)
    is_earned(g, "seven drivers, one of them with the track's phantom only", ("drivers7",))


def before_drivers():
    for f in os.listdir(T.PH):
        if f.startswith("phantom-"):
            os.remove(os.path.join(T.PH, f))
    return []


def preset_list(g):
    """The tuning class: the list of a preset."""
    S.tuning(g, P.TUNE_PRESETS[P.HS_PRESETS[0]][1])
    for char in range(7):
        DT.race(g, char, 5, 3)
        if char == 6:
            is_earned(g, "six drivers with a preset", ())
        DT.run(g, 500.0 + char)                         # (no new highscore: that page asks for a name)
        DT.back(g)
    is_earned(g, "seven drivers with a preset", ("drivers7",))


def redraw(g, seed, preset):
    """The random challenge drawn becomes this one (ch_draw, called in the game)."""
    import hidden_rows as H
    old = g.read(H.STUBS, 64)
    g.write(P.CH_PRESET, struct.pack("<i", preset))
    call = lambda at, to: b"\xE8" + struct.pack("<i", to - at - 5)
    code = b"\x55\x53" + call(H.STUBS + 2, L.LAB["tune_base"]) + b"\xBB" + struct.pack("<I", g.gp) + b"\xB8" + struct.pack("<I", seed)
    g.write(H.STUBS, code + call(H.STUBS + len(code), L.LAB["ch_draw"]) + b"\x5B\x5D\xC3")
    g.r.call(H.STUBS)
    g.write(H.STUBS, old)


def mix(g):
    def one(n, name):
        redraw(g, TWO.STRAIGHT, n)
        check("%s: the race" % name, L.start(g, P.CH_ITEM_NEXT) and i32(g, P.CH_PRESET) == n, "%d" % i32(g, P.CH_PRESET))
        finish(g, name)
        leave(g)
    M = P.CH_PRESET_MIX
    TB.to_tab(g, P.CH_TAB_RANDOM)
    one(M + 0, "mix_first")
    check("Mix 0: its bit", mix_bits(g) == 1, "%x" % mix_bits(g))
    one(M + 63, "mix_63")
    check("Mix 63: its bit", mix_bits(g) == 1 | 1 << 63, "%x" % mix_bits(g))
    eight = sum(1 << n for n in (0, 7, 20, 31, 32, 40, 62, 63))
    put_mix(g, eight)
    one(M + 32, "mix_same")
    one(14, "mix_preset")
    check("the same Mix again, another preset: still eight", mix_bits(g) == eight, "%x" % mix_bits(g))
    one(M + 1, "mix_9")
    is_earned(g, "nine Mix presets", ())
    one(M + 1, "mix_9_again")
    is_earned(g, "... the ninth twice", ())
    one(M + 33, "mix_10")
    is_earned(g, "ten Mix presets", ("mix10",))


def before_daily():
    return [level_row(k) for k in range(47)]


def daily(g):
    today = (int(time.time()) + 11644473600) // 86400
    seen = set()
    for day in range(today, today + 40):
        L.set_day(g, day)
        TB.to_tab(g, P.CH_TAB_LEVEL)
        TB.to_tab(g, P.CH_TAB_DAILY)
        time.sleep(0.4)
        kind = i32(g, P.CH_PRESET) < 0
        if g.u32(P.CH_DAY) != day or kind in seen:
            continue
        seen.add(kind)
        put_mix(g, 0)
        n = g.u32(P.CH_SET)
        check("day %d, %s: the race" % (day, "a Mix" if kind else "a preset"), L.start(g))

        def state():
            g_ = struct.unpack("<13I", b"".join(g.read(g.gp + off, 4) for off in P.CH_SWAP))
            return g_, [g.u32(a) for a in (P.CH_DAY, P.CH_SEED0, P.CH_PRESET, P.CH_SET, P.CH_START, P.CH_VER, P.CH_SAVED, P.CH_LEVEL, *(P.CH_MEDALS + 4 * k for k in range(3)))], g.read(P.CH_SAVE, 52)
        old = state()
        finish(g, "daily_%d" % kind)
        new = state()
        check("... the settings and the draw are as before", old == new, repr((old, new)))
        check("... its Mix counts" if kind else "... no Mix", mix_bits(g) == (1 << n if kind else 0), "%x, %d" % (mix_bits(g), n))
        leave(g)
        if len(seen) == 2:
            break
    check("a day with a Mix and one with a preset", len(seen) == 2)
    is_earned(g, "47 levels, two days with gold", ())


def before_two():
    return [level_row(k) for k in range(48)]


def two(g):
    nine = sum(1 << n for n in range(9))
    g.write(g.gp + P.ST["ach"], bytes(8))                 # (Goldsammler of the first look)
    put_mix(g, nine)
    TWO.OUT[0] = OUT[0]
    for _ in range(20):                                   # a round whose offer is a Mix that is none of the nine
        TWO.fresh(g, chance=P.CH_CHANCES - 1)
        if i32(g, P.CH_PRESET) >= P.CH_PRESET_MIX + 9:
            break
    check("the round has a Mix", i32(g, P.CH_PRESET) >= P.CH_PRESET_MIX + 9, "%d" % i32(g, P.CH_PRESET))
    files = TWO.files()
    TWO.turn_of(g, 2.0)
    TWO.turn_of(g, 0.0)
    check("a round of two players: no bit, no achievement, no file of one player", (mix_bits(g), earned(g), TWO.files()) == (nine, [], files), "%x %r" % (mix_bits(g), earned(g)))
    g.page(0)
    time.sleep(0.5)
    all_drivers(6)
    DT.race(g, 6, 2, 1)
    DT.back_out(g)
    g.start_time_trial(2, 1, mode=2)
    g.force_finish([30.0, 30.0, 30.0])
    time.sleep(3.0)
    is_earned(g, "a duel in a list with six drivers", ())


def older(g):
    want = S.ach_bits(g) | 1 << P.ACH["mix10"]
    g.write(g.gp + P.ST["ach"], struct.pack("<2I", want & 0xFFFFFFFF, want >> 32))
    put_mix(g, 0x3FF)
    return want


def look(g):
    lang = gametexts.language(T.GAME) if hasattr(gametexts, "language") else "de"
    g.write(g.gp + P.ST["ach"], bytes(8))
    put_mix(g, 0x7F)
    for key in KEYS4:
        page(g, key)
        g.shot(os.path.join(OUT[0], "look_%s_%s.png" % (lang, key)))
    bits = 1 << P.ACH["lv48"] | 1 << P.ACH["drivers7"]
    g.write(g.gp + P.ST["ach"], struct.pack("<2I", bits & 0xFFFFFFFF, bits >> 32))
    page(g, "drivers7")
    g.shot(os.path.join(OUT[0], "look_%s_earned.png" % lang))


def before_look():
    return before_short()


PARTS = {"levels": levels, "month": month, "first": first, "short": short, "drivers": drivers, "preset_list": preset_list, "mix": mix, "daily": daily, "two": two, "older": older, "look": look}


def main():
    build, OUT[0] = sys.argv[1:3]
    os.makedirs(OUT[0], exist_ok=True)
    DT.OUT = OUT[0]
    F.use_words(build)
    L.LAB.update(F.labels(build))
    prep = lambda folder: subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(folder, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    words = sys.argv[3:] or ["levels", "month", "first", "short", "drivers", "mix", "daily", "two", "look"]
    words = [w for word in words for w in ((word, "preset_list") if word == "drivers" else (word,))]
    kept_texts = gametexts.install(build, T.GAME)
    print("game folder:", os.path.basename(T.GAME))
    try:
        for word in words:
            part, _, other = word.partition(":")
            prep(build)
            T.restore(tour=True)
            rows = globals().get("before_" + {"preset_list": "drivers", "older": "first"}.get(part, part), list)()
            if rows:
                L.put_file(L.FILE, rows)
            print("--", part, flush=True)
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, bytes(12))
                got = PARTS[part](g)
                if part == "older":
                    g.start_time_trial(0, 0)              # (saves)
                    g.kill()
                    time.sleep(1.0)
                    prep(other)
                    g = G.Game(C.MOUSE_EXE)
                    g.write(C.MOUSE_INJ, bytes(12))
                    g.page(P.PAGE_STATS)
                    time.sleep(0.8)
                    F.show(g, "the stats page of the older build")
                    g.shot(os.path.join(OUT[0], "older_stats.png"))
                    g.write(P.ACH_SEL, bytes(4))
                    g.write(P.ACH_TOP, bytes(4))
                    g.page(P.PAGE_ACH)
                    time.sleep(0.8)
                    g.shot(os.path.join(OUT[0], "older_page.png"))
                    check("the older build keeps the bits", (S.ach_bits(g), mix_bits(g), g.u32(g.gp + P.ACH_MIX)) == (got, 0x3FF, P.ACH_MIX_MAGIC), "%x %x" % (S.ach_bits(g), mix_bits(g)))
                    g.start_time_trial(0, 0)
                    g.kill()
                    time.sleep(1.0)
                    prep(build)
                    g = G.Game(C.MOUSE_EXE)
                    check("... and this one finds them again behind it", (S.ach_bits(g), mix_bits(g)) == (got, 0x3FF), "%x %x" % (S.ach_bits(g), mix_bits(g)))
                elif got is not None:
                    g = got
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
