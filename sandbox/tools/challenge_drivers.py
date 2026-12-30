"""The best time per driver in the challenges and its line top right (1.14, issue #45, payload/challenge_drivers.py) in a sandbox game.
No keyboard, focus or mouse.
usage: challenge_drivers.py <build dir> <out dir> [random] [save] [gone] [level] [month] [names] [old:<build dir>]     (German or English build; all without a word)

random  Zufall: a first driver, a second one slower (the line with that time), faster (no line; the first one's time is the line now), a third without a time; the
        choice of the driver keeps the times, a new draw takes them away; at most one file per driver.
save    "Speichern" moves times and phantoms into the store; after a restart of the game they are there; "Löschen" takes them away; with a level of the
        same seed and preset they stay.
gone    driven, saved and deleted in one session: a driver other than Moorhuhn has no time left on Zufall.
level   a level and both lists of months: the same; a place of a month that is written over takes its drivers' times along.
names   pictures of the line with each driver, with and without gold.
old     files of the build before: the best time belongs to who drove it, the others have none; beaten by another driver it stays that one's.
"""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_flow as F
import challenge_levels as L
import challenge_presets as S
import challenge_tabs as TB
import challenge_times as M
import classtest as C
import gametexts
import ghostlib as G
import ghosttest as T

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
STORE, CHL = os.path.join(T.GAME, P.STR_DR_FILE), os.path.join(T.GAME, P.STR_CHL_FILE)
PRESET = 3
OUT = ""


def km(g, name, k=0):
    return i32(g, C.km_field(name, C.MOUSE_EXE) + 4 * k)


def times(g):
    """The own times of the seven drivers in the challenge drawn."""
    return [round(v, 4) for v in struct.unpack("<7f", g.read(C.km_field("km_drv", C.MOUSE_EXE), 28))]


def store():
    """{(seed, preset, driver): time}"""
    rows = L.read_file(STORE)
    out = {(s, p, c): round(b, 4) for _, s, p, _, b, c in rows}
    check("the store: every entry once", len(out) == len(rows), repr(rows))
    return out


def files():
    return sorted(f for f in os.listdir(T.PH) if f.startswith("driver-"))


def file_time(name):
    return round(struct.unpack_from("<f", open(os.path.join(T.PH, name), "rb").read(), 0x58)[0], 4)


def fake(src, name, char, best):
    """A phantom file `name` made of the file src: this driver, this time."""
    d = bytearray(open(src, "rb").read())
    struct.pack_into("<if", d, 0x54, char, best)
    with open(os.path.join(T.PH, name), "wb") as f:
        f.write(d)


def consistent(what):
    """Each entry has its phantom, with its time and its driver; no other file."""
    have = store()
    want = {"driver-%d-%d-%d.mhk2" % k: t for k, t in have.items()}
    got = {f: file_time(f) for f in files() if "current" not in f}
    char = {f: struct.unpack_from("<i", open(os.path.join(T.PH, f), "rb").read(), 0x54)[0] for f in got}
    check("%s: every time in the store has its phantom" % what, got == want and all(f.endswith("-%d.mhk2" % c) for f, c in char.items()), repr((want, got)))
    return have


def line(g, name, want):
    """The line top right: want = the own time, None for no line. The number of rows is read from the picture."""
    own = round(struct.unpack("<f", struct.pack("<I", own_time(g)))[0], 4)
    check("%s: the own time %s" % (name, want), own == (want or 0), repr((own, times(g), f32(g, P.CH_BEST), i32(g, P.CH_BESTCHAR), g.u32(g.gp + 0x58))))
    M.OUT = OUT
    M.shot(g, name, M.want_rows(g) + (1 if want else 0))


def own_time(g):
    """dr_own(), read from the fields it uses."""
    best, char, own = g.u32(P.CH_BEST), i32(g, P.CH_BESTCHAR), g.u32(g.gp + 0x58)
    if not best or g.u32(P.CH_DAY) or char == own or km(g, "km_tp"):
        return 0
    return g.u32(C.km_field("km_drv", C.MOUSE_EXE) + 4 * own)


def go(g):
    n0 = g.init_count()
    press(g, TB.first(g) + TB.NEXT if g.menu_state() == P.PAGE_CH else P.CHL_ITEM_NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 60:
        time.sleep(0.2)
    check("the race loads", g.init_count() != n0 and T.wait_racing(g))


def drive(g, name, after, pic=None, own=None):
    """One run that is held for `after` seconds, its time. pic: a picture at the finish line, before the result covers the times; own: is a line there?"""
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    clock = g.u32(0x5E8520) + 0x20
    t0 = time.time()
    while f32(g, clock) <= after and time.time() - t0 < after + 60:       # (on a slope it rolls away)
        v = g.car() + P.CAR_VELOCITY
        g.write(v, struct.pack("<f", 0.0))
        g.write(v + 8, struct.pack("<f", 0.0))
        time.sleep(0.005)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    t0 = time.time()
    while i32(g, g.car() + 0x264) < 3 and time.time() - t0 < 40:
        time.sleep(0.01)
    time.sleep(0.3)
    t = round(f32(g, g.gp + P.PHANTOM_RUN + 0x58), 4)
    if pic:
        line(g, pic, t if own else None)
    ok, _ = F.finish_state(g)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    check("%s: finished" % name, ok, "%.4f" % t)
    return t


def again(g):
    g.select(0)
    time.sleep(0.8)
    g.select(0)
    T.wait_racing(g)


def back(g):
    g.select(0)
    time.sleep(0.8)
    F.leave(g)


def driver(g, char):
    """The driver on any challenge page with the left or right key (never past an end)."""
    g.write(g.menu + 0x150, struct.pack("<f", 1e-6))
    TB.put(g, P.CH_ITEM_ROW0 + 1 if g.menu_state() == P.PAGE_CH else P.CHL_ITEM_DRIVER)
    for _ in range(7):
        if g.u32(g.gp + 0x58) == char:
            return
        S.side(g, "right" if g.u32(g.gp + 0x58) < char else "left", 0.15)
    check("driver %d chosen" % char, g.u32(g.gp + 0x58) == char)


def rnd(g):
    TB.to_tab(g, P.CH_TAB_RANDOM)
    S.seed_page(g, S.SEED)
    S.choose(g, PRESET, 5)


def three(g, what, home=lambda g: None):
    """Driver 5 first, 0 slower and then faster, 5 again; the times: (first of 5, best of 0).
    home(): back to the challenge on the page (the first medal of a level leads on to the next one)."""
    driver(g, 5)
    check(what + ": no time yet", times(g) == [0] * 7 and f32(g, P.CH_BEST) == 0, repr(times(g)))
    go(g)
    line(g, what + "_first", None)
    a = drive(g, what + " Kröt", 3.2, what + "_first_end")
    back(g)
    home(g)
    check(what + ": back, the time of the first driver", times(g) == [0] * 5 + [a, 0], repr(times(g)))
    driver(g, 0)
    check(what + ": another driver, the same times", times(g) == [0] * 5 + [a, 0] and abs(f32(g, P.CH_BEST) - a) < 1e-3, repr(times(g)))
    go(g)
    line(g, what + "_second_none", None)
    b = drive(g, what + " Moorhuhn, slower", 4.7, what + "_second_end", True)
    check(what + ": slower, but an own time", b > a and times(g) == [b] + [0] * 4 + [a, 0] and i32(g, P.CH_BESTCHAR) == 5, repr(times(g)))
    again(g)
    line(g, what + "_second_again", b)
    c = drive(g, what + " Moorhuhn, slower still", 6.0)
    check(what + ": a run that is not faster changes nothing", c >= b and times(g) == [b] + [0] * 4 + [a, 0], repr(times(g)))
    again(g)
    d = drive(g, what + " Moorhuhn, fastest", 0.0, what + "_best_end")
    check(what + ": the best time changes hands, the old one stays its driver's", d < a and times(g) == [d] + [0] * 4 + [a, 0] and i32(g, P.CH_BESTCHAR) == 0, repr(times(g)))
    again(g)
    line(g, what + "_best_again", None)
    drive(g, what + " Moorhuhn", 1.5)
    back(g)
    home(g)
    driver(g, 5)
    go(g)
    line(g, what + "_back_to_first", a)
    e = drive(g, what + " Kröt, better but not the best", 2.0, what + "_own_better", True)
    check(what + ": the own time gets better", d < e < a and times(g) == [d] + [0] * 4 + [e, 0] and i32(g, P.CH_BESTCHAR) == 0, repr((e, times(g))))
    back(g)
    home(g)
    return e, d


def random(g):
    rnd(g)
    a, b = three(g, "random")
    check("not saved: no store, one file per driver", not store() and files() == ["driver-current-0.mhk2", "driver-current-5.mhk2"], repr((store(), files())))
    S.seed_page(g, S.SEED + 1)
    check("another seed: no times", times(g) == [0] * 7 and f32(g, P.CH_BEST) == 0, repr(times(g)))
    S.seed_page(g, S.SEED)
    check("the first one again, while chal-current is its own: its times", times(g) == [b] + [0] * 4 + [a, 0] and i32(g, P.CH_BESTCHAR) == 0 and abs(f32(g, P.CH_BEST) - b) < 1e-3, repr(times(g)))
    S.seed_page(g, S.SEED + 1)
    go(g)
    drive(g, "another seed", 0.0)
    back(g)
    S.seed_page(g, S.SEED)
    check("after a run of another one they are gone", times(g) == [0] * 7 and f32(g, P.CH_BEST) == 0, repr(times(g)))
    check("still no store, at most one file per driver", not store() and len(files()) <= 7, repr(files()))


def save(g):
    rnd(g)
    a, b = three(g, "save")
    press(g, P.CH_ITEM_SAVE, wait=0.8)
    have = consistent("saved")
    check("'Speichern' moves both times into the store", have == {(S.SEED, PRESET, 5): a, (S.SEED, PRESET, 0): b}, repr(have))
    return a, b


def save_restart(g, kept):
    a, b = kept
    TB.to_tab(g, P.CH_TAB_LIST)
    check("after a restart the saved one has its times", times(g) == [b] + [0] * 4 + [a, 0], repr(times(g)))
    driver(g, 5)
    go(g)
    line(g, "saved_restart", a)
    c = drive(g, "saved, Kröt", 0.45)
    if c < a:
        a = c
    back(g)
    check("... and keeps the new one", consistent("saved again") == {(S.SEED, PRESET, 5): a, (S.SEED, PRESET, 0): b})
    delete(g)
    check("deleted: no times, no files", not consistent("deleted") and not [f for f in files() if "current" not in f], repr(files()))
    rnd(g)
    check("... and Zufall has none of it", times(g) == [0] * 7 and f32(g, P.CH_BEST) == 0, repr(times(g)))
    # the same seed and preset as level 1
    seed, preset = L.KEYS[0]
    L.put_file(L.FILE, [L.level_entry(0, 1, 5)])
    fake(os.path.join(T.PH, "new-phantom.mhk2"), "level-%d-%d.mhk2" % (seed, preset), 5, L.read_file(L.FILE)[0][4])
    S.seed_page(g, seed)
    S.choose(g, preset, 0)
    check("Zufall with a level's seed and preset: the level's time", i32(g, P.CH_BESTCHAR) == 5 and times(g)[5] > 0 and times(g)[0] == 0, repr(times(g)))
    go(g)
    t = drive(g, "as a level", 4.0)
    back(g)
    press(g, P.CH_ITEM_SAVE, wait=0.8)
    before = consistent("a level, saved too")
    check("the drivers' times are the level's", before.get((seed, preset, 0)) == t, repr(before))
    TB.to_tab(g, P.CH_TAB_LIST)
    delete(g)
    check("deleted under Gespeicherte: the level keeps them", consistent("the level's") == before and before)


def gone(g):
    rnd(g)
    driver(g, 5)
    go(g)
    t = drive(g, "gone", 0.5)
    back(g)
    press(g, P.CH_ITEM_SAVE, wait=0.8)
    check("saved", consistent("gone") == {(S.SEED, PRESET, 5): t}, repr(store()))
    TB.to_tab(g, P.CH_TAB_LIST)
    delete(g)
    rnd(g)
    check("driven, saved and deleted without a restart: Zufall has none of it", times(g) == [0] * 7 and f32(g, P.CH_BEST) == 0, repr(times(g)))


def delete(g):
    press(g, P.CHL_ITEM_DELETE, wait=0.6)
    items = C.items(g)
    yes = next(n for n, (typ, _, text) in enumerate(items) if typ == 1 and (F.w("Ja, löschen") in text or F.w("Yes, delete") in text))
    press(g, yes, wait=0.8)


def level(g):
    L.open_level(g)
    seed, preset = L.KEYS[0]
    a, b = three(g, "level", lambda g: L.goto(g, 1))
    check("a level: both times in the store", consistent("level") == {(seed, preset, 5): a, (seed, preset, 0): b})
    L.goto(g, 2)
    check("the next level has none", times(g) == [0] * 7)


def month(g):
    L.open_level(g)
    no = km(g, "km_lvnow") & 0xFFFFFF
    old = no - 2
    seed, preset = L.month_key(old, 0)
    keep = L.month_key(no - 1, 0)
    entries = [L.entry(P.LV_MONTH_BIT | m, *key, L.slot(m, 0), 9.5, 3) for m, key in ((old, (seed, preset)), (no - 1, keep))]
    L.put_file(L.FILE, entries)
    L.put_file(STORE, [L.entry(0, s, p, 0, 9.5 + c / 10, c) for s, p in ((seed, preset), keep) for c in (3, 6)])
    src = os.path.join(T.PH, "phantom-3-01.mhk2")
    for s, p in ((seed, preset), keep):
        for c in (3, 6):
            fake(src, "driver-%d-%d-%d.mhk2" % (s, p, c), c, 9.5 + c / 10)
    n = len(consistent("two months"))
    L.to_list(g, 1)
    now = L.month_key(no, 0)
    L.goto(g, 1)
    a, b = three(g, "month")
    have = consistent("this month")
    check("the place of two months ago is written over: its drivers' times are gone, those of the month before stay", n == 4 and have == {
        now + (5,): a, now + (0,): b, keep + (3,): 9.8, keep + (6,): 10.1}, repr(have))


def names(g):
    rnd(g)
    go(g)
    m = struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
    g.write(P.CH_BESTCHAR, struct.pack("<i", 6))
    for gold in (0, 1):
        g.write(P.CH_BEST, struct.pack("<f", m[0] - 0.1 if gold else m[2] + 3))
        for char in range(6 + gold):
            g.write(P.CH_BESTCHAR, struct.pack("<i", (char + 1) % 7))
            g.write(g.gp + 0x58, struct.pack("<i", char))
            g.write(C.km_field("km_drv", C.MOUSE_EXE) + 4 * char, struct.pack("<f", 83.45 + 71 * char))
            time.sleep(0.15)
            line(g, "names_%d_%s" % (gold, F.CHARS[char]), round(83.45 + 71 * char, 4))


def old_drive(g):
    """With the build before: a level, a saved and a random challenge with driver 5."""
    TB.to_tab(g, P.CH_TAB_RANDOM)
    S.seed_page(g, S.SEED)
    S.choose(g, PRESET, 5)
    go(g)
    a = drive(g, "old build, random", 4.0)
    back(g)
    press(g, P.CH_ITEM_SAVE, wait=0.8)
    L.open_level(g)
    driver(g, 5)
    go(g)
    b = drive(g, "old build, level 1", 4.0)
    back(g)
    return a, b


def old_new(g, kept):
    check("no store yet", not store() and not files())
    for name, t, key, page in (("saved", kept[0], (S.SEED, PRESET), P.CH_TAB_LIST), ("level", kept[1], L.KEYS[0], P.CH_TAB_LEVEL)):
        TB.to_tab(g, page)
        if page == P.CH_TAB_LEVEL:
            L.goto(g, 1)
        check("old %s: the best time is its driver's, the others have none" % name, times(g) == [0] * 5 + [t, 0], repr((t, times(g))))
        driver(g, 0)
        go(g)
        check("old %s: its phantom drives" % name, S.ghost(g)[:2] == (True, 5), repr(S.ghost(g)))
        line(g, "old_" + name, None)
        d = drive(g, "old %s, beaten by another driver" % name, 0.0)
        check("old %s: beaten, the old one stays its driver's" % name, d < t and times(g) == [d] + [0] * 4 + [t, 0], repr(times(g)))
        have = store()
        check("old %s: both in the store with their phantoms" % name, have.get(key + (5,)) == t and have.get(key + (0,)) == d and
              file_time("driver-%d-%d-5.mhk2" % key) == t, repr(have))
        back(g)
        if page == P.CH_TAB_LEVEL:
            L.goto(g, 1)
        driver(g, 5)
        go(g)
        line(g, "old_%s_first" % name, t)
        drive(g, "old %s, out" % name, 6.0)
        back(g)


def main():
    global OUT
    build, OUT = sys.argv[1:3]
    os.makedirs(OUT, exist_ok=True)
    kept_texts = {}

    def use(folder):
        F.use_words(folder)
        subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(folder, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
        kept_texts.update({**gametexts.install(folder, T.GAME), **kept_texts})      # (what was there first stays)
    use(build)
    runs = []
    for part in sys.argv[3:] or ("random", "save", "gone", "level", "month", "names"):
        runs += [("save", None), ("save_restart", 1)] if part == "save" else [("old_drive", part[4:]), ("old_new", 1)] if part.startswith("old:") else [(part, None)]
    kept = None
    try:
        for part, arg in runs:
            if part == "old_drive":
                use(arg)
            elif part == "old_new":
                use(build)
            if part not in ("save_restart", "old_new"):
                T.restore(tour=True)
                for f in os.listdir(T.PH):
                    if f.startswith(("driver", "chal", "level", "month")):
                        os.remove(os.path.join(T.PH, f))
            print("--", part, flush=True)
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                fn = globals()[part]
                kept = fn(g, kept) if arg == 1 else fn(g)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        for f in os.listdir(T.PH):
            if f.startswith(("driver", "chal", "level", "month")):
                os.remove(os.path.join(T.PH, f))
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
