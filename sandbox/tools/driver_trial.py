"""The best time of each driver in the time trial, with its phantom and the second phantom (1.14, issue #45, payload/driver_trial.py), in a sandbox game.
No keyboard, focus or mouse.
usage: driver_trial.py <build dir> <out dir> [rules] [imported] [names] [timing] [preset] [many] [list]     (German or English build; all without a word)

rules     the own file after each finish: a first run, a slower and a faster one, another driver who beats the best and one who does not; the own time and
          the cars of the next try and of the next race; the build before's own phantom goes to its driver
imported  a phantom of somebody else is raced and beaten: no time of its driver; one with the player's name (with another id) counts
names     nothing of ours begins with "phantom-", as the tracks' phantoms do; every class has a file of its own
timing    both phantoms on their own recording in time, also after restarts (the check of phantom_two.py)
many      15 races in one game, each with a second try: memory, handles, both phantoms
preset    the tuning class: the file of a preset
list      the result list: the driver chosen in green among the five best times, else in a seventh row with his best time
"""
import os
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_drivers as DR
import challenge_flow as F
import challenge_levels as L
import challenge_times as M
import classtest as C
import gametexts
import ghostlib as G
import ghosttest as T
import phantom_two as P2

P, check, i32, f32 = F.P, F.check, F.i32, F.f32
OUT = ""
CLS, TRACK = 2, 0                                  # 150 cc, the first track


def own(char, cls=CLS, track=TRACK, slug=None):
    return "own-6-%s-%02d-%d.mhk2" % (slug, track + 1, char) if slug else "own-%d-%02d-%d.mhk2" % (cls + 1, track + 1, char)


def head(name):
    """(driver, time) in a phantom file's header, None without the file."""
    p = os.path.join(T.PH, name)
    if not os.path.exists(p):
        return None
    d = open(p, "rb").read(0x6C)
    return struct.unpack_from("<i", d, 0x54)[0], round(struct.unpack_from("<f", d, 0x58)[0], 2)


def line(g):
    """The time of the driver's own run that drives as the second phantom (0: none), as dr_own gives it; the race does not show it."""
    ttent, ours, char = L.km(g, "km_ttent") & 0xFFFFFFFF, f32(g, C.km_field("km_ttown")), i32(g, g.gp + 0x58)
    if not ttent or not g.u32(ttent + 0x4C) or i32(g, ttent + 0x54) == char:
        return 0.0
    return round(ours, 2)


def race(g, char, cls=CLS, track=TRACK):
    g.write(g.gp + 0x58, struct.pack("<i", char))
    g.start_time_trial(cls, track)
    time.sleep(0.8)


def run(g, secs):
    """A finish with that time."""
    up, written = T.finish(g, [secs * 0.3, secs * 0.35, secs * 0.35])
    check("a run of %.2f s" % secs, up and written)
    time.sleep(0.3)


def again(g):
    DR.again(g)


def back(g):
    n0 = g.init_count()
    g.select(0)                                     # (the result's first page, then its list)
    time.sleep(0.8)
    g.select(2)
    g.wait_menu(n0)
    time.sleep(0.8)


def now(g, name, cars, own_time, on=None, drivers=None):
    g.shot(os.path.join(OUT, name + ".png"))
    ph = P2.phantoms(g)
    got = (sorted(ph), line(g), P2.flags(g)[1])
    check("%s: cars %r, own time %s" % (name, cars, own_time), got == (cars, own_time, bool(own_time) if on is None else on), repr(got))
    if drivers:
        d = [i32(g, ph[n] + 0x330) for n in sorted(ph)]
        check("%s: the drivers %r" % (name, drivers), d == drivers, repr(d))


def rules(g):
    best = "phantom-3-01.mhk2"
    race(g, 0)
    now(g, "rules_empty", [1], 0.0)
    check("no phantom", not P2.flags(g)[0])
    run(g, 80.0)
    check("a first run: the track's phantom and the driver's own", (head(best), head(own(0))) == ((0, 80.0), (0, 80.0)), repr((head(best), head(own(0)))))
    os.remove(os.path.join(T.PH, own(0)))              # as the build before left it: only the track's phantom
    back(g)
    race(g, 5)
    now(g, "rules_no_own", [1, 2], 0.0, drivers=[0, 5])
    run(g, 85.0)
    check("slower than the best, the first of this driver", (head(best), head(own(5)), head(own(0))) == ((0, 80.0), (5, 85.0), None), repr((head(best), head(own(5)), head(own(0)))))
    again(g)
    now(g, "rules_two", [1, 2], 85.0, drivers=[0, 5])
    run(g, 90.0)
    check("a slower one changes nothing", head(own(5)) == (5, 85.0), repr(head(own(5))))
    again(g)
    run(g, 82.0)
    check("a faster one", (head(own(5)), head(best)) == ((5, 82.0), (0, 80.0)), repr((head(own(5)), head(best))))
    again(g)
    now(g, "rules_faster", [1, 2], 82.0)
    run(g, 75.0)
    check("the best over all: the other driver's phantom moves to its own file", (head(best), head(own(5)), head(own(0))) == ((5, 75.0), (5, 75.0), (0, 80.0)),
          repr((head(best), head(own(5)), head(own(0)))))
    again(g)
    now(g, "rules_beaten", [1, 2], 0.0, drivers=[5, 5])
    back(g)
    race(g, 0)
    now(g, "rules_other_again", [1, 2], 80.0, drivers=[5, 0])
    back_out(g)
    race(g, 0, track=1)
    now(g, "rules_other_track", [1], 0.0)
    back_out(g)
    race(g, 0, cls=1)
    now(g, "rules_other_class", [1], 0.0)


def back_out(g):
    import pause_look as PL
    n0 = g.init_count()
    menu, page = PL.pause(g)
    g.write(M.PAUSE_SELECT, b"\xE8" + struct.pack("<i", M.NAME_STUB - M.PAUSE_SELECT - 5))
    g.write(menu + 0x148, struct.pack("<i", P.PAUSE_ITEM_WAY[page]))
    g.write(0x00884F50, struct.pack("<f", 1.0))
    g.wait_menu(n0)
    time.sleep(0.8)


def stamped(char, secs, name=None, cls=CLS, track=TRACK):
    """The game's own phantom of a track (another PC's id) with a driver, a time and a name."""
    p = os.path.join(T.PH, "phantom-%d-%02d.mhk2" % (cls + 1, track + 1))
    shutil.copyfile(os.path.join(T.KEEP, "Phantom", os.path.basename(p)), p)
    d = bytearray(open(p, "rb").read())
    struct.pack_into("<if", d, 0x54, char, secs)
    if name:
        d[8:20] = T.name12(name)
    open(p, "wb").write(d)


def before_imported():
    stamped(5, 80.0, "Fremd")
    stamped(5, 180.0, "Tester", track=1)


def imported(g):
    g.write(g.gp + P.NAME_OFFSET, b"Tester".ljust(16, b"\0"))
    g.write(g.gp + P.NAME_MARK_OFFSET, struct.pack("<I", P.NAME_MARK))
    race(g, 0)
    now(g, "imported", [1, 2], 0.0, drivers=[5, 0])
    run(g, 75.0)
    check("somebody else's phantom is beaten: no time of its driver", (head(own(5)), head(own(0))) == (None, (0, 75.0)), repr((head(own(5)), head(own(0)))))
    back(g)
    race(g, 0, track=1)
    run(g, 160.0)                                  # (no highscore there: the name page would come)
    check("one with the player's name counts", head(own(5, track=1)) == (5, 180.0), repr(head(own(5, track=1))))
    back(g)
    race(g, 5, track=1)
    now(g, "imported_named", [1, 2], 180.0, drivers=[0, 5])


def names(g):
    for cls in (0, 2, 4):
        race(g, 1, cls=cls, track=3)
        run(g, 500.0)                              # (no highscore: the name page would come)
        check("class %d: its own file" % cls, head(own(1, cls, 3)) == (1, 500.0), repr(sorted(f for f in os.listdir(T.PH) if f.startswith("own"))))
        back(g)
    bad = [f for f in os.listdir(T.PH) if f.startswith("phantom-") and f.count("-") != 2]
    check("no file that looks like a track's phantom", not bad, repr(bad))


def before_timing():
    stamped(5, 60.0)
    src = open(os.path.join(T.PH, "phantom-3-01.mhk2"), "rb").read()
    data, secs = P2.variant(src, 0, P2.SHIFT, P2.SLOWER)
    open(os.path.join(T.PH, own(0)), "wb").write(data)


def timing(g):
    P2.name_of = lambda k, which: "phantom-3-01.mhk2" if which == 1 else own(0)
    race(g, 0)
    P2.follow(g, 0, "time trial", 12.0)
    g.shot(os.path.join(OUT, "timing.png"))
    for k in range(3):
        M.OUT = OUT
        M.again(g, lambda: M.restart(g))
        M.wait_go(g)
        P2.follow(g, 0, "time trial, restart %d" % (k + 1), 6.0)


def before_many():
    before_timing()


def many(g):
    """Races in one game with both phantoms, each with a second try."""
    rows = []
    for k in range(15):
        race(g, 0)
        first = sorted(P2.phantoms(g)), P2.flags(g)
        M.OUT = OUT
        M.again(g, lambda: M.restart(g))
        M.wait_go(g)
        rows.append(((first, (sorted(P2.phantoms(g)), P2.flags(g))),) + P2.memory(g))
        back_out(g)
    want = ([1, 2], (True, True))
    check("15 races with a second try each: both phantoms", all(r[0] == (want, want) for r in rows), repr([k for k, r in enumerate(rows) if r[0] != (want, want)]))
    print("    memory: %s MB, handles %d -> %d" % (" ".join("%.0f" % r[1] for r in rows), rows[0][2], rows[-1][2]))
    grown = (rows[-1][1] - rows[4][1]) / 10               # MB for a race and its second try: two starts, and the limit is for one
    check("the memory grows by less than %.1f MB a race with its second try" % (2 * P2.GROWTH), grown < 2 * P2.GROWTH, "%.2f MB" % grown)


def preset(g):
    C.set_tune(g, dict(P.TUNE_PRESETS)["Rakete"])
    race(g, 2, cls=5)
    run(g, 500.0)
    back(g)
    C.set_tune(g, dict(P.TUNE_PRESETS)["Rakete"])
    race(g, 3, cls=5)
    now(g, "preset", [1, 2], 0.0)
    run(g, 510.0)
    got = head(own(2, slug="rakete")), head(own(3, slug="rakete"))
    check("a preset: its own files", got == ((2, 500.0), (3, 510.0)), repr((got, sorted(f for f in os.listdir(T.PH) if "-6-" in f))))
    again(g)
    now(g, "preset_two", [1, 2], 510.0, drivers=[2, 3])


def rows(g):
    """The rows of the result list: {y: its cells from left to right}."""
    import driver_scores as DS
    got = {}
    for typ, y, text in DS.items(g, g.overlay()):
        if typ == 0 and text and 215 <= y < 365:
            got.setdefault(y, []).append(text)
    return dict(sorted(got.items()))


def result_list(g, name, typed=False):
    """From the first page of the result to the list, with a new highscore over the page for the name."""
    g.select(0)
    time.sleep(1.0)
    if typed:
        g.select(0)
        time.sleep(1.0)
    g.shot(os.path.join(OUT, name + ".png"))
    got = rows(g)
    print("    %s: %r" % (name, got))
    return got


def before_list():
    stamped(0, 20.23, "Marki13")


def list(g):
    green = "<color 120 230 120 255>"
    g.write(g.gp + P.NAME_OFFSET, b"Marki13".ljust(16, b"\0"))              # as after the first name typed
    g.write(g.gp + P.NAME_MARK_OFFSET, struct.pack("<I", P.NAME_MARK))
    race(g, 5)
    run(g, 40.0)
    got = result_list(g, "list_new")
    ys = [*got]
    check("not among the five: seven rows, 21 apart", ys == [220 + 21 * k for k in range(7)], repr(ys))
    check("... only the last one green, with the time and as new", [green in "".join(got[y]) for y in ys] == [False] * 6 + [True] and "00:40:00" in "".join(got[ys[-1]]) and len(got[ys[-1]]) >= 4, repr(got[ys[-1]]))
    new = len(got[ys[-1]])
    g.select(0)
    T.wait_racing(g)
    run(g, 45.0)
    got = result_list(g, "list_slower")
    ys = [*got]
    check("a slower run: the best time stays, not new", "00:40:00" in "".join(got[ys[-1]]) and len(got[ys[-1]]) == new - 1, repr(got[ys[-1]]))
    g.select(0)
    T.wait_racing(g)
    run(g, 21.45)
    got = result_list(g, "list_in", typed=True)
    ys = [*got]
    check("among the five: six rows, 25 apart", ys == [220 + 25 * k for k in range(6)], repr(ys))
    check("... that row alone is green", [y for y in ys if green in "".join(got[y])] == [y for y in ys if "00:21:45" in "".join(got[y]) ], repr(got))
    g.select(0)
    T.wait_racing(g)
    run(g, 50.0)
    got = result_list(g, "list_in_slower")
    check("a slower run after it: the same", [y for y in got if green in "".join(got[y])] == [y for y in got if "00:21:45" in "".join(got[y])] and len(got) == 6, repr(got))


def main():
    global OUT
    build, OUT = sys.argv[1:3]
    os.makedirs(OUT, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    DR.OUT = P2.OUT = OUT
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    try:
        for part in sys.argv[3:] or ["rules", "imported", "names", "timing", "preset", "many", "list"]:
            T.restore(tour=True)
            for f in os.listdir(T.PH):                      # no phantom of a track: every time starts empty
                if f.startswith("phantom-"):
                    os.remove(os.path.join(T.PH, f))
            globals().get("before_" + part, lambda: None)()
            print("--", part, flush=True)
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, bytes(12))
                g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC))
                globals()[part](g)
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
