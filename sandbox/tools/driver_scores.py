"""The view "Pro Fahrer" of the time trial's highscores (1.14, issue #45, payload/driver_list.py), in a sandbox game. No keyboard, focus or mouse.
usage: driver_scores.py <build dir> <out dir> [views] [lists] [race] [ends]     (German or English build; all without a word)

views     no time, one, all seven, the driver whose run is only the track's phantom, somebody else's phantom; keys and clicks on the row; the game's list
          as before; the view stays while the game runs
ends      the rows of the track and the class stop at both ends on both pages, for keys and clicks, without a new page; the championship's own row turns over
lists     every class and preset shows its own files, "andere Werte" those of the tuning class
race      a run gives its driver the row; no line of the driver top right in the time trial, the second phantom still drives
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_flow as F
import challenge_levels as L
import challenge_drivers as DR
import challenge_tabs as TB
import classtest as C
import driver_trial as DT
import ghostlib as G
import ghosttest as T
import optest as O
import phantom_two as P2

P, check, i32 = F.P, F.check, F.i32
OUT, W = "", {}
NAMES = P.TEXTS["de"]["chars"]                       # the game's own names (text 310 ..): the sandbox has the German game
PAGE, ROW, Y0, STEP = 0x18, 2, P.HS_VIEW_Y0, P.HS_VIEW_STEP


def texts(build):
    raw = open(os.path.join(build, "data", "MK2", "text-20.csv"), encoding="cp1252").read()
    return {int(k): v for k, v in re.findall(r"^(\d+);(.*)$", raw, re.M)}


def put(char, secs, name=None):
    """A run of a driver as the file `name` (default: the driver's own on the first track of 150 cc)."""
    d = bytearray(open(os.path.join(T.KEEP, "Phantom", "phantom-3-01.mhk2"), "rb").read())
    struct.pack_into("<if", d, 0x54, char, secs)
    open(os.path.join(T.PH, name or DT.own(char)), "wb").write(d)


def go(g, cls=2, track=0):
    """The page anew with that list and track."""
    g.page(0)
    time.sleep(0.2)
    g.page(PAGE)
    time.sleep(0.2)
    g.write(g.menu + 0x1A4, struct.pack("<i", track))
    g.write(g.menu + 0x1AC, struct.pack("<i", cls))
    g.page(PAGE)
    time.sleep(0.4)


def key(g, name, item=ROW):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    g.write(O.MENU_INJ + 4 * O.KEYS[name], struct.pack("<f", 1.0))
    time.sleep(0.6)


def view(g):
    return L.km(g, "km_hsview")


def items(g):
    """(type, y, text with its tags) of every item, once two reads agree."""
    last = None
    for _ in range(20):
        try:                                            # (the page may be built anew right now)
            begin, end = struct.unpack("<II", g.read(g.menu + 0x134, 8))
            now = [(i32(g, at), round(struct.unpack("<f", g.read(at + 0x28, 4))[0]), O.read_str(g.h, at + 8)) for at in range(begin, end, 0x54)]
        except OSError:
            now = None
        if now and now == last:
            return now
        last = now
        time.sleep(0.05)
    raise SystemExit("the page does not stand still")


def plain(s):
    return re.sub(r"<[^>]*>", "", s)


def rows(g):
    """The table: [(rank, name, time, grey)] top down."""
    lines = {}
    for t, y, s in items(g):
        if t == 0 and s and Y0 <= y < Y0 + 7 * STEP:
            lines.setdefault(y, []).append(s)
    return [tuple(plain(s) for s in v) + (all("128 128 128" in s for s in v),) for _, v in sorted(lines.items())]


def want(times):
    """The rows for {driver: "mm:ss:hh"}."""
    have = sorted((t, c) for c, t in times.items())
    out = [("%02d" % (k + 1), NAMES[c], t, False) for k, (t, c) in enumerate(have)]
    return out + [("--", NAMES[c], "--", True) for c in range(P.CHARS) if c not in times]


def table(g, name, times, pic=True):
    if pic:
        g.shot(os.path.join(OUT, name + ".png"))
    got = rows(g)
    check("%s: the rows" % name, got == want(times), repr(got))


def row_text(g):
    return plain(items(g)[ROW][2])


def views(g):
    go(g)
    stock = [items(g)[k][2] for k in range(len(items(g)))]
    g.shot(os.path.join(OUT, "ranks.png"))
    check("the page opens with the game's list", view(g) == 0 and row_text(g) == W[P.TXT_HS_VIEW], row_text(g))
    key(g, "right")
    check("right: the drivers, the row stays selected", (view(g), row_text(g), i32(g, g.menu + 0x148)) == (1, W[P.TXT_HS_VIEW + 1], ROW), repr((view(g), row_text(g))))
    table(g, "none", {})
    heads = [plain(s) for t, y, s in items(g) if y == 180]
    check("three heads, the second is the driver", len(heads) == 3 and heads[1] == plain(W[P.TXT_HS_DRIVER]), repr(heads))
    key(g, "right")
    check("right again: the game's list as before", view(g) == 0 and [s for _, _, s in items(g)] == stock)
    key(g, "left")
    check("left: the drivers", view(g) == 1)
    put(3, 83.25)
    go(g)
    table(g, "one", {3: "01:23:25"})
    all7 = {0: 95.5, 1: 80.0, 2: 80.5, 3: 83.25, 4: 700.1, 5: 79.99, 6: 80.01}
    for c, s in all7.items():
        put(c, s)
    go(g)
    clock = lambda s: "%02d:%02d:%02d" % (int(s + 1e-4) // 60, int(s + 1e-4) % 60, int((s + 1e-4) * 100) % 100)
    table(g, "seven", {c: clock(s) for c, s in all7.items()})
    if not view(g):
        key(g, "right")
    key(g, "right", 0)
    check("another track: no times, the view stays", view(g) == 1 and rows(g) == want({}), repr(rows(g)))
    key(g, "left", 0)
    key(g, "left", 1)
    check("another class: no times, the view stays", view(g) == 1 and rows(g) == want({}), repr(rows(g)))
    g.page(0x19)
    time.sleep(0.4)
    go(g)
    check("the view stays while the game runs", view(g) == 1)
    mouse, off, _, click = TB.mouse_tools(g)
    y, hits = (P.HS_Y_VIEW + 14) * 0.88, {}
    for x in range(60, 640, 3):
        mouse(float(x), y)
        s, arrow = struct.unpack("<ii", g.read(g.menu + 0x148, 8))
        if s == ROW:
            hits.setdefault(arrow, []).append(float(x))
    check("the mouse finds both arrows", 1 in hits and 2 in hits, repr(hits.keys()))
    for arrow in (1, 2):
        v, spot = view(g), sum(hits.get(arrow, [0.0])) / len(hits.get(arrow, [0.0]))
        for _ in range(20):
            mouse(spot, y)
            time.sleep(0.05)
            if struct.unpack("<ii", g.read(g.menu + 0x148, 8)) == (ROW, arrow):
                break
        click()
        time.sleep(0.4)
        check("a click on arrow %d: the other view" % arrow, view(g) == 1 - v, repr(view(g)))
    off()


def lists(g):
    own = {}
    for cls in range(5):
        own[cls] = (cls % 7, 70.0 + cls, DT.own(cls % 7, cls))
    for k, slug in enumerate(P.PH_SLUGS):
        own[6 + k] = ((k + 2) % 7, 80.0 + k, DT.own((k + 2) % 7, slug=slug))
    own[P.HS_OTHER] = (6, 99.0, DT.own(6, 5))
    for char, secs, name in own.values():
        put(char, secs, name)
    L_set(g, 1)
    for cls in P.HS_ORDER:
        go(g, cls)
        char, secs, _ = own[cls]
        table(g, "list_%d" % cls, {char: "%02d:%02d:00" % (secs // 60, secs % 60)}, cls in (6, P.HS_OTHER, P.HS_ORDER[-2]))


def L_set(g, v):
    g.write(C.km_field("km_hsview"), struct.pack("<i", v))


def arrows(g, item, y):
    """{1, 2: the middle of the arrow} of a row, found with the mouse."""
    mouse, _, _, _ = TB.mouse_tools(g)
    hits = {}
    for x in range(60, 640, 3):
        mouse(float(x), y)
        s, arrow = struct.unpack("<ii", g.read(g.menu + 0x148, 8))
        if s == item and arrow:
            hits.setdefault(arrow, []).append(float(x))
    return {k: sum(v) / len(v) for k, v in hits.items()}


def ends(g):
    tracks = i32(g, g.gp + 0xFB70)
    champs = i32(g, g.gp + 0xFB74)
    check("8 tracks, 2 championships", (tracks, champs) == (8, 2), repr((tracks, champs)))
    g.write(g.gp + 0xFD08, struct.pack("<i", 5))
    pages = ((PAGE, "time trial", ((0, 0x1A4, list(range(tracks))), (1, 0x1AC, list(P.HS_ORDER)))),
             (0x1A, "championships", ((0, 0x1A8, None), (1, 0x1AC, list(P.CH_ORDER)))))
    for mouse in (False, True):                             # (the keys first: the test's mouse takes the selection back)
        for page, name, rowlist in pages:
            for item, at, order in rowlist:
                ends_row(g, page, name, item, at, order, mouse)


def ends_row(g, page, name, item, at, order, mouse):
    value = lambda: i32(g, g.menu + at)

    def begin(v):
        g.page(0)
        g.page(page)
        g.write(g.menu + at, struct.pack("<i", v))
        g.page(page)

    def step(k):
        if not mouse:
            key(g, k, item)
            return value()
        y, arrow = (items(g)[item][1] + 14) * 0.88, 2 if k == "right" else 1
        move, _, _, click = TB.mouse_tools(g)
        spot = arrows(g, item, y).get(arrow, 0.0)           # (the arrows move with the length of the name)
        for _ in range(20):
            move(spot, y)
            time.sleep(0.05)
            if struct.unpack("<ii", g.read(g.menu + 0x148, 8)) == (item, arrow):
                break
        click()
        time.sleep(0.3)
        return value()
    what = "clicks" if mouse else "keys"
    if order is None:                                       # two entries: over and over
        begin(0)
        seen = [step(k) for k in ("right", "right", "left", "left")]
        check("%s, %s: the championship turns over" % (name, what), seen == [1, 0, 1, 0], repr(seen))
        return
    for k, end, inside in (("right", order[-1], order[-2]), ("left", order[0], order[1])):
        begin(inside)
        seen = [step(k) for _ in range(3)]
        check("%s, row %d, %s %s: stops at %d" % (name, item, what, k, end), seen == [end] * 3, repr(seen))
        if not mouse:
            g.shot(os.path.join(OUT, "end_%02X_%d_%s.png" % (page, item, k)))


def before_race():
    DT.stamped(5, 80.0, "Fremd")
    DT.stamped(5, 80.0, "Tester", track=1)


def race(g):
    g.write(g.gp + P.NAME_OFFSET, b"Tester".ljust(16, b"\0"))
    g.write(g.gp + P.NAME_MARK_OFFSET, struct.pack("<I", P.NAME_MARK))
    L_set(g, 1)
    go(g)
    table(g, "imported", {})
    go(g, track=1)
    table(g, "only_the_phantom", {5: "01:20:00"})
    DT.race(g, 0, track=1)
    DT.run(g, 500.0)                                 # (no highscore: the name page would come)
    DT.back(g)
    go(g, track=1)
    table(g, "after_a_run", {5: "01:20:00", 0: "08:20:00"})
    DT.race(g, 0, track=1)
    ph = P2.phantoms(g)
    check("the second phantom drives", sorted(ph) == [1, 2] and P2.flags(g)[1], repr((sorted(ph), P2.flags(g))))
    g.shot(os.path.join(OUT, "race.png"))
    check("... and is another driver's", L.km(g, "km_ttown") != 0)


def main():
    global OUT
    build, OUT = sys.argv[1:3]
    os.makedirs(OUT, exist_ok=True)
    W.update(texts(build))
    game_texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(game_texts, game_texts + ".bak_ds")
    F.use_words(build)
    DT.OUT = DR.OUT = P2.OUT = OUT
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), game_texts)
    try:
        for part in sys.argv[3:] or ["views", "lists", "race", "ends"]:
            T.restore(tour=True)
            for f in os.listdir(T.PH):
                if f.startswith(("phantom-", "own-")):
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
        shutil.copyfile(game_texts + ".bak_ds", game_texts)
        os.remove(game_texts + ".bak_ds")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
