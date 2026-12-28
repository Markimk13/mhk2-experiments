"""The way back from a challenge's race, the order of the presets, the changed values and the minimap (1.14, issue #45) in a
sandbox game. No keyboard, focus or mouse.
usage: challenge_back.py <build dir> <out dir> [back] [order] [modes] [map0] [map1] [map2]     (German or English build)

back    a race from each tab, out of it by the result list and by the pause page: the same tab, entry, seed, preset and driver;
        "Zurück" gives the player's own settings back.
order   right / left on the row "Vorlage": the order of the tuning page, both ways up to the end; the values under it: the changed ones.
modes   a time trial and a championship race: the pause page still says "Hauptmenü" and leads to the main menu.
map0..  a third of the tracks each: the page's map against the edges and the minimap of the race on the same track.
"""
import os
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_flow as F
import challenge_levels as L
import challenge_pics as X
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import pause_look as PL
from mhk2patch import model

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
HUD = 0x5E8528
OWN = (205, 300, 125, 75, 150, 125, 250, 125)


def now(g):
    return (g.menu_state(), g.u32(P.CH_SEED0), g.u32(P.CH_DAY), i32(g, P.CH_PRESET), g.u32(g.gp + 0x58), g.u32(P.CHL_SEL) if g.menu_state() == P.PAGE_CHL else 0)


def start(g, item):
    n0 = g.init_count()
    press(g, item, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.2)
    T.wait_racing(g)


def by_result(g, out, name):
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    ok, _ = F.finish_state(g)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    check("%s: finished" % name, ok)
    g.select(0)
    time.sleep(0.8)
    texts = F.overlay_texts(g)
    check("%s: the result list's way out" % name, texts[F.way_out(g)] == F.TEXT[P.TXT_CH_RETURN], repr(texts[:5]))
    g.shot(os.path.join(out, name + "_list.png"))
    n0 = g.init_count()
    F.result_press(g, F.way_out(g))
    g.wait_menu(n0)
    time.sleep(1.0)


def by_pause(g, out, name, want):
    menu, page = PL.pause(g)
    texts = [t for _, t in PL.items(g, menu)]
    item = F.pause_way(g, page)
    check("%s: the pause page's way out (page %02X)" % (name, page), (texts[item] == F.TEXT[P.TXT_CH_RETURN]) == want, repr(texts))
    g.shot(os.path.join(out, name + "_pause.png"))
    n0 = g.init_count()
    stub = b"\xE8" + struct.pack("<i", 0x00593A40 - 0x00414BC0 - 5)      # as combos_restart.press_pause
    if g.read(0x00414BC0, 5) != stub:
        g.write(0x00414BC0, stub)
    g.write(menu + 0x148, struct.pack("<i", item))
    g.write(G.NAME_INJ, struct.pack("<f", 1.0))
    ok = g.wait_menu(n0)
    check("%s: out of the race" % name, bool(ok))
    time.sleep(1.0)


def player(g):
    """Own values with their markers, 200 cc, Insel, Kröt."""
    g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", *OWN))
    for mark, magic in ((P.TUNE_MARK, P.TUNE_MAGIC), (P.VALUES8_MARK, P.VALUES8_MAGIC), (P.OPP_MARK, P.OPP_MAGIC)):
        g.write(g.gp + mark, struct.pack("<I", magic))
    for off, v in ((0x10, 3), (0x20, 2), (0x58, 5)):
        g.r.gp_i32(off, v)


def back(g, out):
    player(g)
    own = F.settings_of(g)
    for tab in range(P.CH_TABS):
        for way in ("result", "pause"):
            name = "tab%d_%s" % (tab, way)
            F.put_pick(g, 14, 2)
            TB.to_tab(g, tab)
            if tab == P.CH_TAB_LEVEL:                    # a level with a medal: its race leads back to itself, not on to the next one
                L.goto(g, 1)
            if tab == P.CH_TAB_LIST:
                TB.to_entry(g, 1)
            old, drawn = now(g), F.settings_of(g)
            start(g, TB.first(g) + TB.NEXT)
            by_result(g, out, name) if way == "result" else by_pause(g, out, name, True)
            check("%s: the same page, entry, seed, preset, driver" % name, now(g) == old and i32(g, P.CH_ACTIVE) == 1, "%r -> %r" % (old, now(g)))
            check("%s: the same tab, with its values" % name, TB.where(g)[2] == tab and F.settings_of(g) == drawn, repr(TB.where(g)))
            X.right(g, name)
            g.shot(os.path.join(out, name + "_back.png"))
            presses = 0
            while g.menu_state() != P.PAGE_MODE and presses < 3:
                g.write(g.menu + 0x150, struct.pack("<f", 1e-6))
                press(g, TB.first(g) + TB.BACK, wait=0.8)
                presses += 1
            print("   Zurück: %d press(es)" % presses)
            check("%s: 'Zurück': page 4, the player's own settings" % name, (g.menu_state(), i32(g, P.CH_ACTIVE)) == (P.PAGE_MODE, 0) and F.settings_of(g) == own,
                  "%02X %r" % (g.menu_state(), F.settings_of(g)))


def order(g, out):
    F.put_pick(g, P.CH_PRESET_ORDER[0], 2)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    for word, seq in (("right", P.CH_PRESET_ORDER[1:] + P.CH_PRESET_ORDER[-1:]), ("left", P.CH_PRESET_ORDER[-2::-1] + P.CH_PRESET_ORDER[:1])):
        got = []
        for k in seq:
            g.write(g.menu + 0x148, struct.pack("<i", P.CH_ITEM_ROW0))
            TB.key(g, word)
            preset = i32(g, P.CH_PRESET)
            got.append(min(preset, P.CH_PRESET_MIX))
            text = [t for _, t in PL.items(g, g.menu)]
            vals = model.values_list(model.challenge_values(preset ^ P.CH_PRESET_MIX), P.VALUES_CH, "de" if F.TEXT[P.TXT_CH_RETURN] == "Herausforderungen" else "en")
            if not any(t.startswith(vals) for t in text):
                check("the values of preset %d" % k, False, "%r not in %r" % (vals, text))
            if word == "right":
                g.shot(os.path.join(out, "preset_%02d.png" % k))
        check("%s: the order of the tuning page, then the end" % word, tuple(got) == tuple(seq), repr(got))


def modes(g, out):
    for mode, name in ((0, "timetrial"), (1, "championship")):
        g.start_time_trial(2, 1, mode)
        time.sleep(1.0)
        by_pause(g, out, name, False)
        check("%s: the main menu, no challenge" % name, (g.menu_state(), i32(g, P.CH_ACTIVE)) == (0, 0), "%02X" % g.menu_state())


def norm(points):
    lo = [min(p[k] for p in points) for k in (0, 1)]
    size = [max(p[k] for p in points) - lo[k] for k in (0, 1)]
    return [((p[0] - lo[0]) / size[0], (p[1] - lo[1]) / size[1]) for p in points]


def near(a, b):
    """The largest distance of a point of a to the nearest one of b."""
    return max(min((x - u) ** 2 + (y - v) ** 2 for u, v in b) for x, y in a) ** 0.5


def maps(g, out, share):
    at = C.km_field("km_chmapp", C.MOUSE_EXE)
    for track in range(8)[share::3]:
        TB.to_tab(g, P.CH_TAB_RANDOM)
        X.type_seed(g, P.CH_SEED_FIRST + track * P.CH_TRACK_SEEDS + 4321)
        g.shot(os.path.join(out, "map%d.png" % track))
        n = P.CH_MAP_N + 1
        raw = struct.unpack("<%df" % (4 * n), g.read(at, 16 * n))
        left, right = [raw[4 * k:4 * k + 2] for k in range(n)], [raw[4 * k + 2:4 * k + 4] for k in range(n)]
        check("track %d: a map of this track is there" % track, g.u32(C.km_field("km_chmap", C.MOUSE_EXE)) == track + 1 == g.u32(g.gp + 0x20) + 1)
        start_, length = f32(g, P.CH_START), f32(g, P.CH_LEN)
        start(g, P.CH_ITEM_NEXT)
        # what the race's own minimap draws: two vertices of 28 bytes per point of the road
        a, b = struct.unpack("<II", g.read(g.u32(HUD) + 0xA4, 8))
        v = struct.unpack("<%df" % ((b - a) // 4), g.read(a, b - a))
        verts = [(v[k], v[k + 1]) for k in range(0, len(v), 7)]
        count = len(verts) // 2 - 1
        game, mine = norm(verts), norm([p for k in range(n) for p in (left[k], right[k])])
        off = sorted(((max(abs(mine[2 * k + e][x] - game[2 * ((k * count // P.CH_MAP_N) % count) + e][x]) for e in (0, 1) for x in (0, 1)), k) for k in range(n)), reverse=True)
        check("track %d: the race's minimap has the same points (%d points of the road)" % (track, count), off[0][0] < 0.02,
              "largest differences (share of the map, point): %r" % [(round(d, 4), k) for d, k in off[:4]])
        g.shot(os.path.join(out, "map%d_race.png" % track))
        kart = f32(g, g.car() + 0x224)
        check("track %d: the kart stands at the start of the stretch" % track, abs((kart - start_ + 0.5) % 1 - 0.5) < 0.004, "%.4f, %.4f + %.4f" % (kart, start_, length))
        by_pause(g, out, "map%d" % track, True)


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_back")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    try:
        for part in sys.argv[3:] or ("back", "order", "modes", "map0", "map1", "map2"):
            T.restore(tour=True)
            with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                for e in D.SAVED:
                    f.write(D.entry(*e))
            L.put_file(L.FILE, [L.level_entry(0, 3, 5)])
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                maps(g, out, int(part[3])) if part[:3] == "map" else {"back": back, "order": order, "modes": modes}[part](g, out)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_back", texts)
        os.remove(texts + ".bak_back")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith(("daily-", "chal-")):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
