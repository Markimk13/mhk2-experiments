"""What the lists know of a seed on Zufall, and the colours of the chosen row in the lists (patch 1.14, issue #45), in a sandbox game (no
keyboard, focus or mouse of the user).

usage: challenge_known.py <build dir> <out dir> [line] [ghosts] [rows]     (all without a word, about 3 minutes)

<build dir>: a build of the working tree, German or English (a folder with "_en" in its name). Pictures in <out dir>.

line:   seeds of levels, of stretches of both months and of saved challenges typed on Zufall, with their preset and with another one: the name, the
        time in its medal's colour, the challenge drawn stays the one chosen; without a time; a level that is still locked says nothing.
ghosts: the seed and the preset of a level and of a stretch of the month on Zufall: the race has their phantom and its driver.
rows:   Level, a month and Gespeicherte: the chosen row orange as a whole with the cursor on it, green with the cursor elsewhere, with keys
        and mouse; a time with a medal keeps its colour, one without goes with its row.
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
import challenge_levels as L
import challenge_offers as CO
import challenge_presets as CP
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
ORANGE, GREEN, WHITE = "<color %s255>" % P.CH_ROW_ORANGE, "<color 120 230 120 255>", "<color 255 255 255 255>"
MONTH = P.challenge_month((int(time.time()) + 11644473600) // 86400)
SAVED_AT = os.path.join(T.GAME, P.STR_CHL_FILE)
MIX = P.CH_PRESET_MIX
# Gespeicherte: the last one's level 9 is still locked
OWN = [(341720, 4, 2, 0), (402917, 6, 0, 1), (402917, 9, 3, 2), (402917, 11, 1, 3), (555123, MIX + 11, 0, 4), (L.KEYS[2][0], 12, 1, 5)]

PLACES = [OWN[k] for k in (0, 3, 4, 5)]             # one place per seed, with its newest preset


def best_of(seed, preset, medal):
    """A time with this medal (1 gold .. 3 bronze); 4: without one, 0: none."""
    m = P.challenge_medals(seed, 0, preset)
    return 0.0 if not medal else m[medal - 1] - 0.2 if medal < 4 else m[2] + 3


def color_of(medal):
    return "" if medal in (0, 4) else "<color %s>" % P.CH_TAB_GREY if medal == 5 else "<color %s>" % P.CH_MEDAL_COLORS[medal - 1]


def files():
    L.put_file(SAVED_AT, [L.entry(0, s, p, 0, best_of(s, p, m), c) for s, p, m, c in OWN])
    rows = [L.level_entry(k, 1 + k % 3, k % 7) for k in range(6)]
    for month, k, medal in ((MONTH, 2, 1), (MONTH - 1, 4, 4)):
        s, p = L.month_key(month, k)
        rows.append(L.entry(P.LV_MONTH_BIT | month, s, p, L.slot(month, k), best_of(s, p, medal), 3))
    L.put_file(L.FILE, rows)


def known_line(g):
    """The line of the best time as the item has it."""
    return next((t for typ, y, t in C.items(g, raw=True) if typ == 0 and round(y) == P.CH_Y_BEST), None)


def bare(text):
    """Without the tags that say nothing about the colour."""
    return re.sub(r"<(?!color )[^>]*>", "", text or "")


def text(seconds):
    return F.time_text(seconds)


def expect(g, what, seed, chosen, name, preset, medal, seconds, shot=None, out=None):
    """The line says: name[, preset]: time (in the medal's colour); seconds 0: no time yet; name None: only that there is none."""
    want = F.TEXT[P.TXT_CH_BEST_ANY_NONE] if name is None else None
    if name is not None:
        full = "%s, %s" % (name, CP.preset_name(sys.argv[1], preset)) if preset != chosen else name
        tag = color_of(medal)
        want = F.TEXT[P.TXT_CH_KNOWN] % (full, tag, text(seconds), "</color>" if tag else "") if seconds else F.TEXT[P.TXT_CH_KNOWN_NONE] % full
    got = known_line(g)
    drawn = P.challenge_draw(seed, 0, chosen, CP.drawn(g)[1])
    check("%s: %s" % (what, re.sub("<[^>]*>", "", want)), bare(got) == bare(want), repr(got))
    check("... the challenge drawn is still the one chosen, with its medals", (g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), CP.drawn(g)[2], g.u32(g.gp + 0x20)) == (seed, chosen, drawn[4], drawn[0])
          and all(abs(a - b) < 0.0101 for a, b in zip(struct.unpack("<3f", g.read(P.CH_MEDALS, 12)), P.challenge_medals(seed, 0, chosen))), repr(CP.drawn(g)))
    if shot:
        L.shot(g, out, "line_" + shot)


def line(g, out):
    TB.to_tab(g, P.CH_TAB_RANDOM)
    lang = L.LANG[0]
    also = lambda n: C.plain(F.TEXT[P.TXT_CHL_NAME_ALSO] % n)
    level, saved = lambda n: P.level_name(lang, n), lambda n: C.plain(F.TEXT[P.TXT_CHL_NAME] % n)
    t = lambda k: P.challenge_medals(L.KEYS[k][0], 0, L.KEYS[k][1])[k % 3] - 0.37

    def seed_with(seed, preset):
        CP.choose(g, preset, 1)
        CP.seed_page(g, seed)
    for k in (0, 1, 5):
        seed, preset = L.KEYS[k]
        seed_with(seed, preset)
        expect(g, "level %d with its preset" % (k + 1), seed, preset, level(k + 1), preset, 1 + k % 3, t(k), "level%d" % (k + 1), out)
        check("... its best time and its driver", abs(f32(g, P.CH_BEST) - t(k)) < 1e-3 and g.u32(P.CH_BESTCHAR) == k % 7)
        seed_with(seed, 7 if preset != 7 else 8)
        expect(g, "level %d with another preset" % (k + 1), seed, 7 if preset != 7 else 8, level(k + 1), preset, 1 + k % 3, t(k), "level%d_other" % (k + 1), out)
    # level 3 is saved too, with another preset: the faster one of the two
    seed, preset = L.KEYS[2]
    a, b = t(2), best_of(seed, 12, 1)
    seed_with(seed, 5)
    expect(g, "a level that is also saved with another preset: the faster time", seed, 5, *((level(3) + also(4), preset, 3, a) if a < b else (saved(4), 12, 1, b)))
    # level 7 is open without a time, level 8 is locked
    seed, preset = L.KEYS[6]
    seed_with(seed, 6 if preset != 6 else 7)
    expect(g, "an open level without a time", seed, 6 if preset != 6 else 7, level(7), preset, 0, 0, "open", out)
    seed_with(seed, preset)
    expect(g, "... with its preset", seed, preset, level(7), preset, 0, 0)
    for k in (7, 30, 47):
        seed, preset = L.KEYS[k]
        for p in (preset, 6 if preset != 6 else 7):
            seed_with(seed, p)
            expect(g, "level %d is locked: nothing of it" % (k + 1), seed, p, None, 0, 0, 0, "locked" if k == 7 else None, out)
    # the months
    for month, k, medal in ((MONTH, 2, 1), (MONTH - 1, 4, 4)):
        seed, preset = L.month_key(month, k)
        name = level(month << 8 | k + 1)
        seed_with(seed, preset)
        expect(g, "a stretch of a month", seed, preset, name, preset, medal, best_of(seed, preset, medal), "month_%d" % k, out)
        seed_with(seed, 19)
        expect(g, "... with another preset: the fastest", seed, 19, name, preset, medal, best_of(seed, preset, medal), "month_%d_other" % k, out) if month == MONTH - 1 else None
    # saved ones
    seed_with(402917, 9)
    expect(g, "a saved one with its preset", 402917, 9, saved(2), 9, 3, best_of(402917, 9, 3), "saved", out)
    seed_with(402917, 3)
    times = sorted((best_of(s, p, m), 2, p, m) for s, p, m, _ in OWN if s == 402917 and m)
    expect(g, "... with another: the fastest of the two with a time", 402917, 3, saved(times[0][1]), times[0][2], times[0][3], times[0][0], "saved_other", out)
    seed_with(402917, 6)
    expect(g, "a saved one that has no time, another one of the seed has: its time", 402917, 6, saved(times[0][1]), times[0][2], times[0][3], times[0][0])
    seed_with(555123, 6)
    expect(g, "a saved Mix without a time: the name of the seed", 555123, 6, saved(3), 6, 0, 0, "saved_mix", out)
    seed_with(123456, 6)
    expect(g, "a seed that no list knows", 123456, 6, None, 0, 0, 0)
    # from the offers, and right after the page of the seed
    CO.set_mode(g, 1)
    CP.seed_page(g, 341720)
    chosen = i32(g, P.CH_PRESET)
    if chosen != 4:
        expect(g, "with the offers", 341720, chosen, saved(1), 4, 2, best_of(341720, 4, 2), "offers", out)
    # Gespeicherte and Level have their line as before
    TB.to_tab(g, P.CH_TAB_LIST)
    print("  Gespeicherte:", known_line(g))


def ghosts(g, out):
    shutil.copyfile(os.path.join(T.PH, os.listdir(T.PH)[0]), os.path.join(T.PH, "level-%d-%d.mhk2" % L.KEYS[1]))
    seed, preset = L.month_key(MONTH, 2)
    shutil.copyfile(os.path.join(T.PH, "level-%d-%d.mhk2" % L.KEYS[1]), os.path.join(T.PH, L.month_file(MONTH, 2)))
    for what, s, p, char in (("level 2", *L.KEYS[1], 1), ("a stretch of the month", seed, preset, 3)):
        TB.to_tab(g, P.CH_TAB_RANDOM)
        CP.choose(g, p, 5)
        CP.seed_page(g, s)
        L.start(g, P.CH_ITEM_NEXT)
        check("%s from Zufall: its phantom with its driver" % what, CP.ghost(g)[:2] == (True, char), repr(CP.ghost(g)))
        CP.G_kill_race(g)


def row_colors(g):
    """{row: [colour of the name, of the track, of the preset, of the time]} of the rows shown (None: an empty cell)."""
    got = {}
    for n, (typ, y, s) in enumerate(C.items(g, raw=True)):
        row = (y - P.CH_Y_ROW0) / P.CH_Y_ROW_STEP
        if s.startswith("<halign left>") and -0.1 < row < P.CHL_ROWS:
            shown = re.sub("<[^>]*>", "", s.split("<color 0 0 0 0>")[0]).strip()
            got.setdefault(round(row), []).append((round(C.item_x(g, n)), (re.findall(r"<color [0-9 ]+>", s)[-1 if "%" in s else 0:][:1] or [""])[0] if shown else None))
    return {k: [c for _, c in sorted(v)] for k, v in got.items()}


def one(g, what, row, on, medal):
    """Row `row` is orange (on) or green; its time has the medal's colour, without a medal the row's; no other row has a colour of that kind."""
    time.sleep(0.12)
    got = row_colors(g)
    c = ORANGE if on else GREEN
    time_ = None if medal == 0 else color_of(medal) or c
    want = [WHITE if on else GREEN, c, c, time_]
    others = [k for k, v in got.items() if k != row and any(x in (ORANGE, GREEN) or x == WHITE for x in v)]
    check("%s: row %d %s" % (what, row, "orange" if on else "green"), got.get(row) == want and not others, "%r, wanted %r, others %r" % (got.get(row), want, others))


def rows(g, out):
    def medal_at(tab, k):
        if tab == "saved":
            return PLACES[k][2]
        return 1 + k % 3 if k < 6 else 0 if k == 6 else 5      # (5: "Gesperrt", grey)
    def walk(tab, item0_other):
        n = {"level": 8, "saved": len(PLACES)}[tab]
        TB.put(g, 0)
        for k in range(n):
            if k:
                TB.key(g, "down")
            one(g, "%s, down" % tab, k, True, medal_at(tab, k))
            L.shot(g, out, "rows_%s_on_%d" % (tab, k)) if k in (0, 2) else None
        for k in reversed(range(n - 1)):
            TB.key(g, "up")
            one(g, "%s, up" % tab, k, True, medal_at(tab, k))
        TB.key(g, "down")
        TB.key(g, "down")
        for item in item0_other:
            TB.put(g, item)
            one(g, "%s, the cursor on item %d" % (tab, item), 2, False, medal_at(tab, 2))
            L.shot(g, out, "rows_%s_off_%d" % (tab, item)) if item in (P.CHL_ITEM_DRIVER, P.CHL_ITEM_NEXT) else None
        TB.put(g, 2)
        one(g, "%s, back" % tab, 2, True, medal_at(tab, 2))
        # to the driver and back with the keys
        TB.key(g, "up")
        TB.key(g, "up")
        for _ in range(4):
            if C.sel(g) == P.CHL_ITEM_DRIVER:
                break
            TB.key(g, "up")
        one(g, "%s, up to the driver" % tab, 0, False, medal_at(tab, 0))
        for _ in range(4):
            if C.sel(g) == 0:
                break
            TB.key(g, "down")
        one(g, "%s, down to the list" % tab, 0, True, medal_at(tab, 0))
    L.open_level(g)
    walk("level", (P.CHL_ITEM_DRIVER, P.CHL_ITEM_NEXT, P.CHL_ITEM_BACK, P.CHL_ITEM_TAB0))
    TB.to_tab(g, P.CH_TAB_LIST)
    walk("saved", (P.CHL_ITEM_DRIVER, P.CHL_ITEM_NEXT, P.CHL_ITEM_BACK, P.CHL_ITEM_TAB0 + P.CH_TAB_LIST))
    # the mouse over the rows of Gespeicherte, and off them
    move, off, _, _ = TB.mouse_tools(g)
    for k in (3, 1, 2):
        move(180.0, (P.CH_Y_ROW0 + k * P.CH_Y_ROW_STEP + 8) * 0.88)
        time.sleep(0.25)
        sel = next((s for s in (C.sel(g) for _ in range(50)) if s >= 0), -1)         # (while the mouse moves, each frame begins with none selected)
        cur = g.u32(P.CHL_SEL) - g.u32(P.CHL_TOP)
        one(g, "the mouse over row %d (item %d)" % (k, sel), cur, sel == cur, medal_at("saved", cur))
    off()


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_known")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    try:
        for part in sys.argv[3:] or ("line", "ghosts", "rows"):
            print("==", part, flush=True)
            T.restore(tour=True)
            files()
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                globals()[part](g, out)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_known", texts)
        os.remove(texts + ".bak_known")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith(("level-", "month-", "chal")):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
