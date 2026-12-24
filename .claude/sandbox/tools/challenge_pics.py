"""The pictures of the track and the driver on the challenge tabs (1.14, issue #35, payload/pics.py: ch_pics). No keyboard,
focus or mouse. Belongs in .claude/sandbox/tools/.
usage: challenge_pics.py <build dir> <out dir> [look] [ways] [race] [empty] [try]      (the first four without a word; German or English build)

look    pictures of the three tabs and the question before "Löschen": the widest and the shortest texts, the list.
ways    the right pictures (the raster of character_*.png, track_0*.png, found by name in the game's list of textures): every
        track and driver through the list, random draws, a seed typed in, today's challenge, back from the seed page, the
        question, a deleted entry, the empty list, other pages; no texture is loaded by any of it.
race    a race from each tab: the pictures and the textures before and after (title.bmp gives way to loading_menu.bmp: the game itself).
empty   an empty list, one entry, that one deleted.
try     other places: RECT_VA, RECTS (see try_)."""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import variants_page as V

P, check, press, i32 = F.P, F.check, F.press, F.i32
DRIVERS = ("moorhuhn", "lesshuhn", "moorfrosch", "pumpkin", "snowman", "turtle", "hank")
PAGES = (P.PAGE_CH, P.PAGE_CHL, P.PAGE_CONF)



def seeds_all():
    """Eight seeds: every track, every driver."""
    out, chars = [], set()
    for seed0 in range(P.CH_SEED_FIRST, P.CH_SEED_FIRST + P.CH_SEED_COUNT, P.CH_TRACK_SEEDS):
        seed = next(s for s in range(seed0, seed0 + 1000) if len(chars) == 7 or P.challenge_draw(s)[3] not in chars)
        chars.add(P.challenge_draw(seed)[3])
        out.append(seed)
    return out


def names(seed, day=0):
    track, _, _, char, _ = P.challenge_draw(seed, day)
    return ["track_%02d.png" % (track + 1), "character_%s.png" % DRIVERS[char]]


def shown(g):
    return list(struct.unpack("<2I", g.read(C.km_field("km_chpics", C.MOUSE_EXE), 8)))


def right(g, what, seed=None):
    """The pictures are those of the challenge drawn (of seed)."""
    got = g.u32(P.CH_SEED0)
    pics = names(got, g.u32(P.CH_DAY))
    want = [V.raster(g, n) for n in pics]
    check("%s: %s" % (what, pics), g.menu_state() in PAGES and shown(g) == want and all(want) and seed in (None, got),
          "page %02X, seed %s, %s, wanted %s" % (g.menu_state(), got, shown(g), want))


def none(g, what):
    check("%s: no pictures" % what, shown(g) == [0, 0], repr(shown(g)))


def widest():
    """Seeds with the widest and the shortest lines (by the letters)."""
    texts = {}
    for line in open(os.path.join(T.GAME, "data", "MK2", "text-20.csv"), encoding="cp1252"):
        k, _, t = line.rstrip("\r\n").partition(";")
        texts[k.strip().strip('"')] = t.strip('"')
    char = [len(texts.get(str(P.TXT_CH_CHAR0 + k), "x")) for k in range(7)]
    print("  drivers:", [texts.get(str(P.TXT_CH_CHAR0 + k)) for k in range(7)])

    def size(seed):
        """(the letters of the third line of the values, those of the lines of track and driver)"""
        track, start, share, c, v = P.challenge_draw(seed)
        return (sum(len(str(x)) for x in v[6:]) + len(str(P.top_kmh(v, c))),
                char[c] + {2: 9, 7: 9}.get(track, 6) + (start >= 0.1) + (share * P.CH_PATHS[track] >= 1000))
    pool = [P.CH_SEED_FIRST + 7919 * k % P.CH_SEED_COUNT for k in range(20000)]
    third = max(size(s)[0] for s in pool)
    known = seeds_all()
    return (max((s for s in pool if size(s)[0] == third), key=lambda s: size(s)[1]), max(pool, key=lambda s: size(s)[1]),
            min((s for s in pool[:40] if s not in known), key=lambda s: sum(size(s))))


def type_seed(g, seed):
    TB.press(g, TB.first(g) + TB.SEED, wait=0.5)
    raw = P.challenge_seed_text(seed).encode()
    s = bytearray(g.read(g.menu + 0x17C, 0x1C))
    s[4:5 + len(raw)] = raw + b"\0"
    struct.pack_into("<II", s, 0x14, len(raw), 15)
    g.write(g.menu + 0x17C, bytes(s))
    g.write(g.menu + 0x174, struct.pack("<i", len(raw)))
    none(g, "the page of the seed")
    press(g, 0, key=1, wait=0.5)


def look(g, out):
    shot = lambda name: (time.sleep(0.3), g.shot(os.path.join(out, name + ".png")))
    for name, seed in zip(("third", "wide", "short"), widest()):
        TB.to_tab(g, P.CH_TAB_RANDOM)
        type_seed(g, seed)
        print("  %s: seed %d:" % (name, seed), [C.plain(s) for _, _, s in C.items(g)][7:])
        shot(name + "_random")
        if i32(g, P.CH_SAVED) < 0:
            press(g, P.CH_ITEM_SAVE)
        shot(name + "_random_saved")
        TB.to_tab(g, P.CH_TAB_LIST)
        TB.key(g, "down")
        shot(name + "_list")
        press(g, P.CHL_ITEM_DELETE)
        shot(name + "_question")
        right(g, "the question", seed)
        press(g, P.CONF_ITEM_NO)
    TB.to_tab(g, P.CH_TAB_DAILY)
    shot("daily")
    TB.to_tab(g, P.CH_TAB_LIST)
    for _ in range(4):
        TB.key(g, "down")
    shot("list_row3")


def empty(g, out):
    TB.to_tab(g, P.CH_TAB_LIST)
    check("an empty list", g.u32(P.CHL_COUNT) == 0)
    none(g, "the empty list")
    g.shot(os.path.join(out, "empty.png"))
    TB.to_tab(g, P.CH_TAB_RANDOM)
    right(g, "Zufall after it")
    press(g, P.CH_ITEM_SAVE)
    right(g, "saved")
    TB.to_tab(g, P.CH_TAB_LIST)
    right(g, "one entry")
    g.shot(os.path.join(out, "one.png"))
    press(g, P.CHL_ITEM_DELETE)
    right(g, "the question")
    press(g, P.CONF_ITEM_YES)
    check("the list is empty", g.u32(P.CHL_COUNT) == 0)
    none(g, "the only entry deleted")


def ways(g, out):
    TB.to_tab(g, P.CH_TAB_DAILY)
    before = sorted(V.textures(g))
    print("  %d textures" % len(before))
    right(g, "today's challenge", P.challenge_daily_seed(TB.today()))
    all_ = seeds_all()
    TB.to_tab(g, P.CH_TAB_LIST)
    right(g, "the newest entry", all_[-1])
    for n in range(len(all_)):
        TB.key(g, "down")
        right(g, "down, entry %d" % (n + 1), all_[-1 - n])
        g.shot(os.path.join(out, "entry%d.png" % n))
    for n in range(3):
        TB.key(g, "up")
        right(g, "up", all_[n + 1])
    press(g, P.CHL_ITEM_DELETE)
    right(g, "the question", all_[3])
    press(g, P.CONF_ITEM_NO)
    right(g, "'Abbrechen'", all_[3])
    press(g, P.CHL_ITEM_DELETE)
    press(g, P.CONF_ITEM_YES)
    right(g, "'Ja, löschen': the entry in its place")
    check("... another one", g.u32(P.CH_SEED0) != all_[3])
    press(g, P.CHL_ITEM_SEED, wait=0.5)
    none(g, "the page of the seed")
    press(g, 0, key=0, wait=0.5)
    right(g, "back from it")
    for seed in all_:
        type_seed(g, seed)
        right(g, "a seed typed in", seed)
    for _ in range(20):
        F.draw(g, P.CH_ITEM_RANDOM, wait=0.25)
        right(g, "a random draw")
    for bit, what in ((9, "E"), (8, "Q"), (8, "Q")):
        TB.tap(g, 1 << bit)
        time.sleep(0.2)
        right(g, what)
    press(g, P.CH_ITEM_BACK)
    none(g, "'Zurück'")
    g.page(P.PAGE_TUNING)
    time.sleep(0.4)
    none(g, "the tuning page")
    TB.to_tab(g, P.CH_TAB_DAILY)
    right(g, "today's challenge again", P.challenge_daily_seed(TB.today()))
    for k in range(60):                                          # quickly through the tabs
        TB.tap(g, 1 << 9)
    right(g, "60 times E")
    now = sorted(V.textures(g))
    check("the same textures as before (%d)" % len(now), now == before, repr([t for t in set(now) | set(before) if now.count(t) != before.count(t)]))


def race(g, out):
    first = hud = None
    for tab in range(3):
        TB.to_tab(g, tab)
        right(g, "tab %d before the race" % tab)
        seed = g.u32(P.CH_SEED0)
        # the game itself: title.bmp only at the program's start, loading_menu.bmp in its place after a race
        now = sorted("title.bmp" if t == "loading_menu.bmp" else t for t in V.textures(g))
        first = first or now
        check("the menu's textures: %d" % len(now), now == first, repr([t for t in set(now) | set(first) if now.count(t) != first.count(t)]))
        n0 = g.init_count()
        press(g, TB.first(g) + TB.NEXT, wait=0.2)
        t0 = time.time()
        while g.init_count() == n0 and time.time() - t0 < 90:
            time.sleep(0.3)
        cm, t0 = g.u32(0x5E8520), time.time()
        g.write(P.CH_LEN, struct.pack("<f", 0.006))
        while F.f32(g, cm + 0x20) <= 0.0 and time.time() - t0 < 60:
            time.sleep(0.05)
        now = V.textures(g)
        hud = hud or len(now)
        check("tab %d: the race: no picture of a menu, %d textures" % (tab, len(now)),
              not [t for t in now if re.match(r"character_|track_0", t)], repr([t for t in now if re.match(r"character_|track_0", t)]))
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
        ok, _ = F.finish_state(g)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
        check("finished", ok)
        g.shot(os.path.join(out, "result%d.png" % tab))
        g.select(0)
        time.sleep(1.0)
        n0 = g.init_count()
        g.select(2)
        g.wait_menu(n0)
        time.sleep(1.0)
        none(g, "the main menu after the race")
        TB.to_tab(g, tab)
        right(g, "tab %d after the race" % tab, seed if tab != P.CH_TAB_RANDOM else None)
        g.shot(os.path.join(out, "after%d.png" % tab))


def main():
    build, out = sys.argv[1], sys.argv[2]
    parts = sys.argv[3:] or ["look", "ways", "race", "empty"]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"),
                    os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_pics")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    try:
        for part in parts:
            T.restore()
            with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                for n, seed in enumerate(() if part == "empty" else seeds_all()):
                    f.write(D.entry(seed, (0, 2, 1, 3)[n % 4]))
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                {"look": look, "ways": ways, "race": race, "empty": empty, "try": try_}[part](g, out)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_pics", texts)
        os.remove(texts + ".bak_pics")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith("daily-") or f.startswith("chal-"):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


def try_(g, out):
    """Other places for the pictures (RECTS="x,y,w,h x,y,w,h;..."), written over ch_pic_rects."""
    at = int(os.environ["RECT_VA"], 16)
    for n, rects in enumerate(os.environ["RECTS"].split(";")):
        g.write(at, struct.pack("<8f", *[float(x) for r in rects.split() for x in r.split(",")]))
        TB.to_tab(g, P.CH_TAB_RANDOM)
        type_seed(g, widest()[0])
        time.sleep(0.3)
        g.shot(os.path.join(out, "try%d_random.png" % n))
        TB.to_tab(g, P.CH_TAB_LIST)
        time.sleep(0.3)
        g.shot(os.path.join(out, "try%d_list.png" % n))


if __name__ == "__main__":
    main()
