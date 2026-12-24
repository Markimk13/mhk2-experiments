"""The times at the top right of a challenge race (1.14, issue #35, payload/challenges.py: ch_hudlap, ch_hudrow, ch_hudbest). No
keyboard, focus or mouse. Belongs in .claude/sandbox/tools/.
usage: challenge_times.py <build dir> <out dir> [--res 512x384] [first] [medals] [saved] [line] [normal]      (all parts without a word; German or English build)

A challenge shows the total time (row 1), the next better medal than the best time (row 2; user 2026-12-23) and the best time
(row 3); with gold no medal, so the best time in row 2. No lap time. Read from the pictures: the
white letters in each row's band between the HUD's labels and its right edge, the same place in the picture of a paused race.

first   Zufall without a best time: countdown, race, finish (new best time), result pages, "Rennen wiederholen" (best time, phantom),
        a slower run, the pause page.
medals  the best time without a medal, on each medal's time and just above it: the medal in row 2; a run that wins bronze and one
        that wins silver: the row changes with the best time; the time's text is that of the pause page.
saved   Täglich and Gespeicherte.
nomedal a preset without measured times: no medal row; the total and the best time (dashes without one).
line    a stretch across the start line: no lap time appears, the total runs on.
normal  after a challenge: a time trial (3 rows, best lap after a lap), a race with computer karts, a duel (two players), each with 3 rows.
--res   the test window's size in place of 640x480."""
import os
import shutil
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F
import challenge_presets as X
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import pause_look as PL
import prep_fps as PF
import png_crop

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
PAUSE_SELECT, NAME_STUB = 0x00414BC0, 0x00593A40       # the pause page's "menu select"; prep_ghost.py's stub
HUD = 0x5E8528                              # Hud*: +8 total, +10h lap, +18h best lap, +84h the timer of a text at y 120 (player 1)
OUT = ""


def rows(name):
    """The rows 1..4 (y 20, 40, 60, 80 of 600) with letters: white pixels in the times' columns."""
    w, h, bpp, lines = png_crop.read(os.path.join(OUT, name + ".png"))
    out = []
    for n in range(4):
        top = 20 + 20 * n
        px = [min(lines[y][x * bpp:x * bpp + 3]) for y in range((top + 2) * h // 600, (top + 16) * h // 600)
              for x in range(int(w * 0.87), int(w * 0.975))]
        out.append(sum(p > 235 for p in px) / len(px))
    return out, (w, h)


def shot(g, name, want):
    g.shot(os.path.join(OUT, name + ".png"))
    r, (w, h) = rows(name)
    png_crop.crop_strip(os.path.join(OUT, "crop_" + name + ".png"), [os.path.join(OUT, name + ".png")], (int(w * 0.7), 0, w, h // 5), 2)
    check("%s: %d rows (%dx%d)" % (name, want, w, h), [x > 0.02 for x in r] == [n < want for n in range(4)], " ".join("%.3f" % x for x in r))


def want_rows(g):
    """Rows in this moment: 2 with gold, else 3."""
    best, gold = f32(g, P.CH_BEST), f32(g, P.CH_MEDALS)
    return 2 if 0 < best <= gold else 3


def hud(g):
    p = g.u32(HUD)
    return dict(total=f32(g, p + 8), lap=f32(g, p + 0x10), best=f32(g, p + 0x18), text=f32(g, p + 0x84))


def throttle(g, v):
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, v))


def load(g, start, go):
    """start() begins the race; waits for its countdown, returns before the green light."""
    n0 = g.init_count()
    start()
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.2)
    if go:
        wait_go(g)


def again(g, start):
    """start() begins the same race again, without a load; returns in its countdown."""
    start()
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) > 0.0 and time.time() - t0 < 30:
        time.sleep(0.02)
    check("the race begins again", time.time() - t0 < 30)
    time.sleep(1.0)


def restart(g):
    """"Neustart" on the pause page."""
    menu, _ = PL.pause(g)
    texts = [t for _, t in PL.items(g, menu)]
    g.shot(os.path.join(OUT, "pause.png"))
    item = next(n for n, t in enumerate(texts) if "Neustart" in t or "Restart" in t)
    g.write(PAUSE_SELECT, b"\xE8" + struct.pack("<i", NAME_STUB - PAUSE_SELECT - 5))
    g.write(menu + 0x148, struct.pack("<i", item))
    g.write(0x00884F50, struct.pack("<f", 1.0))


def wait_go(g):
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) <= 0.0 and time.time() - t0 < 60:
        time.sleep(0.05)


def finish(g, name, best):
    """Drives to the end; at the finish (before the result page) the best time is that of the best run."""
    t0 = time.time()
    while i32(g, g.car() + 0x264) < 3 and time.time() - t0 < 40:
        time.sleep(0.01)
    time.sleep(0.3)
    shot(g, name + "_finish", want_rows(g))
    ok, _ = F.finish_state(g)
    throttle(g, 0.0)
    check(name + ": finished", ok)
    run = f32(g, g.gp + P.PHANTOM_RUN + 0x58)
    now = f32(g, P.CH_BEST)
    want = run if not best else min(run, best)
    check("%s: run %.2f, best before %.2f, now %.2f" % (name, run, best, now), abs(now - want) < 1e-3)
    check(name + ": the total stays the run's time", abs(hud(g)["total"] - run) < 0.011, repr(hud(g)))
    g.shot(os.path.join(OUT, name + "_result.png"))
    return now


def drive(g, name, seconds=1.5, want=0):
    throttle(g, 1.0)
    time.sleep(seconds)
    shot(g, name, want or want_rows(g))
    h = hud(g)
    check(name + ": the lap time is the total time, no text at y 120", abs(h["lap"] - h["total"]) < 0.05 and h["text"] <= 0, repr(h))


def to_menu(g):
    g.select(0)
    time.sleep(0.8)
    n0 = g.init_count()
    g.select(2)
    g.wait_menu(n0)
    time.sleep(1.0)


def challenge(g, tab, length=0.05):
    TB.to_tab(g, tab)
    if tab == P.CH_TAB_RANDOM:
        X.seed_page(g, X.SEED)                                  # (a straight start: the test does not steer)
    load(g, lambda: press(g, TB.first(g) + TB.NEXT, wait=0.2), False)
    g.write(P.CH_LEN, struct.pack("<f", length))


def first(g):
    challenge(g, P.CH_TAB_RANDOM, 0.02)
    time.sleep(1.0)
    shot(g, "first_countdown", 3)
    check("no best time yet", f32(g, P.CH_BEST) == 0)
    wait_go(g)
    drive(g, "first_race", 0.8)
    best = finish(g, "first", 0.0)
    g.select(0)
    time.sleep(1.0)
    g.shot(os.path.join(OUT, "first_list.png"))
    again(g, lambda: g.select(0))                               # "Rennen wiederholen"
    shot(g, "again_countdown", want_rows(g))
    wait_go(g)
    time.sleep(1.5)                                             # a slower run
    drive(g, "again_race", 0.7)
    check("the phantom drives", g.read(g.gp + 0x54, 1)[0] == 1)
    now = finish(g, "again", best)
    check("the best time stays", now == best)
    g.select(0)
    time.sleep(1.0)
    again(g, lambda: g.select(0))
    wait_go(g)
    drive(g, "third_race", 0.7)
    again(g, lambda: restart(g))
    shot(g, "restart_countdown", want_rows(g))
    wait_go(g)
    drive(g, "restart_race", 0.7)


def texts_of(g, value):
    """The two functions' texts of a time: (the HUD's, the menu's)."""
    out = []
    for f in (P.HUD_TIME_TEXT, P.TIME_TEXT):
        bits = struct.unpack("<i", struct.pack("<f", value))[0]
        g.write(0x00884FA0, b"\0" * 0x1C)
        TB.slot(g, f, 0, 0x00884FA0, bits)
        out.append(g.read(0x00884FA4, 8).decode("ascii"))
    return out


def medals(g):
    challenge(g, P.CH_TAB_RANDOM, 0.02)
    time.sleep(1.0)
    m = struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
    two = [texts_of(g, v) for v in m]
    print("  medals", [t for _, t in two], "the HUD's function:", [t for t, _ in two])
    up = lambda v: struct.unpack("<f", struct.pack("<I", struct.unpack("<I", struct.pack("<f", v))[0] + 1))[0]
    wait_go(g)
    for name, best, want in (("none", 0.0, "bronze"), ("slow", m[2] + 5, "bronze"), ("over_bronze", up(m[2]), "bronze"), ("bronze", m[2], "silver"),
                             ("over_silver", up(m[1]), "silver"), ("silver", m[1], "gold"), ("over_gold", up(m[0]), "gold"), ("gold", m[0], ""),
                             ("fast", m[0] - 1, "")):
        g.write(P.CH_BEST, struct.pack("<f", best))
        time.sleep(0.15)
        shot(g, "medal_%s_next_%s" % (name, want or "no"), 3 if want else 2)
    g.write(P.CH_BEST, struct.pack("<f", 0.0))
    throttle(g, 1.0)
    # the run wins bronze, the next one (the same challenge) silver: the medals are set around them
    g.write(P.CH_MEDALS, struct.pack("<3f", 0.51, 0.77, 60.0))
    best = finish(g, "won_bronze", 0.0)
    g.select(0)
    time.sleep(1.0)
    again(g, lambda: g.select(0))
    now = struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
    print("  medals of the repeat", now)
    g.write(P.CH_MEDALS, struct.pack("<3f", 0.51, 50.0, 60.0))
    g.write(P.CH_BEST, struct.pack("<f", 55.0))
    time.sleep(0.2)
    shot(g, "again_bronze", 3)
    wait_go(g)
    drive(g, "again_silver", 0.7)
    line = [t for _, t in PL.items(g, PL.pause(g)[0]) if "Gold" in t or "Silver" in t]
    print("  pause:", line)
    check("the pause page: the same texts", bool(line) and all(texts_of(g, v)[1] in line[0] for v in (0.51, 50.0, 60.0)), repr(line))


def nomedal(g):
    challenge(g, P.CH_TAB_RANDOM, 0.02)
    g.write(P.CH_MEDALS, bytes(12))
    time.sleep(1.0)
    shot(g, "nomedal_nobest", 2)
    wait_go(g)
    drive(g, "nomedal_race", 0.7, 2)
    g.write(P.CH_BEST, struct.pack("<f", 9.0))
    time.sleep(0.2)
    shot(g, "nomedal_best", 2)


def saved(g):
    for tab, name in ((P.CH_TAB_DAILY, "daily"), (P.CH_TAB_LIST, "list")):
        challenge(g, tab, 0.02 if tab == P.CH_TAB_DAILY else 0.004)
        best = f32(g, P.CH_BEST)
        wait_go(g)
        drive(g, name + "_race", 0.7)
        finish(g, name, best)
        to_menu(g)


def line(g):
    """The start 1.5 % before the start line, the end behind it."""
    TB.to_tab(g, P.CH_TAB_RANDOM)
    g.write(P.CH_START, struct.pack("<f", 0.99))
    load(g, lambda: press(g, TB.first(g) + TB.NEXT, wait=0.2), False)
    g.write(P.CH_LEN, struct.pack("<f", 0.05))
    wait_go(g)
    throttle(g, 1.0)
    car, t0, last, crossed = g.car(), time.time(), 0.0, False
    n = 0
    while time.time() - t0 < 30 and g.race_phase() != 5:
        h, p = hud(g), f32(g, car + 0x224)
        if not crossed and p < 0.5 and h["total"] > 0.3:
            crossed = True
            print("  crossed the line at %.2f s, laps %d, %r" % (h["total"], i32(g, car + 0x264), h))
        if crossed and n < 4 and i32(g, car + 0x264) < 3:
            shot(g, "line%d" % n, 3)
            n += 1
        if i32(g, car + 0x264) < 3:
            check_quiet = h["total"] >= last and h["best"] < 0 and h["text"] <= 0
            if not check_quiet:
                check("line: the times run on", False, "%r after %.2f" % (h, last))
                break
        last = h["total"]
        time.sleep(0.05)
    check("the stretch crosses the line (pictures: %d)" % n, crossed and n > 0)
    throttle(g, 0.0)


def normal(g):
    challenge(g, P.CH_TAB_RANDOM, 0.006)
    wait_go(g)
    drive(g, "before", 0.2)
    finish(g, "before", 0.0)
    to_menu(g)
    check("the challenge is off", i32(g, P.CH_ACTIVE) == 0)
    for mode, name in ((0, "trial"), (1, "champ")):
        g.start_time_trial(2, 0, mode)
        throttle(g, 1.0)
        time.sleep(1.5)
        shot(g, name, 3)
        if mode == 0:
            g.write(g.car() + 0x254, struct.pack("<f", 61.5))     # a best lap: the third row as ever
            time.sleep(0.2)
            shot(g, "trial_best", 3)
            PL.pause(g)
            g.shot(os.path.join(OUT, "trial_pause.png"))
        g.kill()
        time.sleep(1.0)
        if mode == 0:
            g = G.Game(C.MOUSE_EXE)
            g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    g = G.Game(C.MOUSE_EXE)
    try:
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        g.start_time_trial(2, 0, 2)
        time.sleep(1.5)
        g.shot(os.path.join(OUT, "duel.png"))
    finally:
        g.kill()


def main():
    global OUT
    args = sys.argv[1:]
    res = None
    if "--res" in args:
        i = args.index("--res")
        res = [int(v) for v in args[i + 1].split("x")]
        del args[i:i + 2]
    build, OUT = args[:2]
    os.makedirs(OUT, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"),
                    os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    if res:
        d = bytearray(open(C.MOUSE_EXE, "rb").read())
        for va, size, v in ((0x0046F85C, 0x28, res[0]), (0x0046F864, 0x2C, res[1])):       # the table's first size, 640x480
            old = struct.pack("<4sI", bytes((0xC7, 0x44, 0x24, size)), {0x28: 640, 0x2C: 480}[size])
            PF.patch(d, va, old.hex(" "), old[:4] + struct.pack("<I", v))
        open(C.MOUSE_EXE, "wb").write(d)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_times")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    F.fake_pace()                               # medal times for every preset, so there is a next medal
    try:
        for part in args[2:] or ["first", "medals", "nomedal", "saved", "line", "normal"]:
            T.restore()
            with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                f.write(D.entry(X.SEED if part == "saved" else 402917, 2))
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                F.pace(g, build)
                {"first": first, "medals": medals, "nomedal": nomedal, "saved": saved, "line": line, "normal": normal}[part](g)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_times", texts)
        os.remove(texts + ".bak_times")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith("daily-") or f.startswith("chal-"):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
