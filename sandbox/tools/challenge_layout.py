"""The same things in the same places on all challenge pages (1.14, issue #45): the tabs Level (levels, month), Täglich, Zufall (all presets,
offers), Gespeicherte, the page of two players in its three phases, the question before "Löschen". No keyboard, focus or mouse.
usage: challenge_layout.py <build dir> <out dir> [--res WxH] [pages] [wide]     (German or English build)

pages   a picture of each page (0_alle_seiten.png: all of them on one sheet); the driver, the seed or date, the preset or the offers, the
        values, the medals and the best time have the heights of consts/challenges.py on each of them.
wide    the presets with three lines of values and the longest names, a player's own driver, on the pages where they can be chosen.
"""
import os
import re
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__)))
import challenge_levels as L
import challenge_offers as O
import challenge_two as W

P, C, F, TB, T, check, press = W.P, W.C, W.F, W.TB, W.T, W.check, W.press
CONF_NO = P.CONF_ITEM_NO
shots = []


def places(g, name, best=True, driver=True):
    """The heights of a page's parts against the constants; best: it has a best time; driver: a row of the driver."""
    time.sleep(0.3)
    its = [(y, t) for typ, y, t in C.items(g, raw=True)]
    plain = lambda n: C.untag(F.TEXT[n]).split("%")[0].replace("»", "").replace("«", "").strip()
    def ys(want):
        return sorted({round(y) for y, t in its if want(C.untag(t).replace("»", "").replace("«", "").strip())})
    small = ys(lambda t: re.fullmatch(r"Seed \d+ \d{3}|\d\d[./]\d\d[./]\d{4}", t))
    names = {F.TEXT[P.preset_text_id(k)] for k in P.CH_PRESETS}
    offers = [round(y) for y, t in its if C.untag(t).replace("»", "").replace("«", "").strip() in names]
    offers = offers if len(offers) == 3 else []
    got = {"driver": ys(lambda t: t.startswith(plain(P.TXT_CH_ROW0 + 1))), "seed": small, "preset": ys(lambda t: t.startswith(plain(P.TXT_CH_ROW0))) or sorted(set(offers)),
           "values": ys(lambda t: plain(P.TXT_CH_TOP) in t), "medals": ys(lambda t: t.startswith(plain(P.TXT_CH_MEDALS)))}
    want = {"driver": [P.CH_Y_DRIVER] if driver else [], "seed": [P.CH_Y_SEED], "preset": [P.CH_Y_PRESET], "values": [P.CH_Y_VALUES], "medals": [P.CH_Y_MEDALS]}
    if name.startswith(("7", "8", "9")):
        want["medals"] = []                                            # two players: their times stand there
    check("%s: the common heights" % name, got == want, "%r instead of %r" % (got, want))
    if best:
        check("%s: the best time" % name, P.CH_Y_BEST in [round(y) for y, _ in its], repr([round(y) for y, _ in its]))


def shot(g, name, **more):
    F.show(g, name)
    places(g, name, **more)
    W.shot(g, name)
    shots.append(os.path.join(W.OUT[0], name + ".png"))


def pages(g):
    TB.to_tab(g, P.CH_TAB_DAILY)
    shot(g, "1_taeglich")
    TB.to_tab(g, P.CH_TAB_RANDOM)
    O.set_mode(g, 0)
    shot(g, "2_zufall_alle_vorlagen")
    O.set_mode(g, 1)
    shot(g, "3_zufall_drei_angebote")
    O.set_mode(g, 0)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    L.goto(g, 10)
    shot(g, "4_level")
    L.to_list(g, True)
    L.goto(g, 3)
    shot(g, "5_level_monat")
    L.to_list(g, False)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.key(g, "down")
    shot(g, "6_gespeicherte")
    for _ in range(12):                                                # a daily entry: its date in place of the seed, no arrows
        if g.u32(P.CH_DAY):
            break
        TB.key(g, "down")
    check("a saved daily entry", g.u32(P.CH_DAY) != 0)
    shot(g, "6_gespeicherte_taeglich")
    press(g, P.CHL_ITEM_DELETE, wait=0.5)
    shot(g, "6_frage")
    press(g, CONF_NO, wait=0.5)
    W.fresh(g, (3, 2))
    shot(g, "7_zwei_spieler_start", best=False)
    W.turn_of(g, 0.0, 2)
    shot(g, "8_zwei_spieler_wechsel", best=False)
    W.turn_of(g, 1.0, 5)
    shot(g, "9_zwei_spieler_ergebnis", best=False, driver=False)
    two = [C.untag(t) for t in W.texts(g) if C.untag(F.TEXT[P.TXT_CH_TOP]).split("%")[0] in C.untag(t)]
    speeds = [P.top_kmh(P.TUNE_PRESETS[i][1], c) for i in (g.u32(P.CH_PRESET),) for c in (W.km(g, "km_tpchar", 0), W.km(g, "km_tpchar", 1))]
    check("the result: the top speeds of both drivers", two and all(str(v) in two[0] for v in speeds), "%r, %r" % (two, speeds))
    if W.turn(g) >= 0:                                                 # ... and one when both had the same
        char = W.km(g, "km_tpchar", 0)
        g.write(W.fld("km_tpchar", 1), struct.pack("<I", char))
        press(g, P.TP_ITEM_RESET, wait=0.5)
        press(g, CONF_NO, wait=0.5)
        one = [C.untag(t) for t in W.texts(g) if C.untag(F.TEXT[P.TXT_CH_TOP]).split("%")[0] in C.untag(t)]
        check("... one with the same driver", one and " / " not in one[0], repr(one))
    g.write(g.menu + 0x148, struct.pack("<i", W.BACK))
    press(g, W.BACK, wait=0.5)
    W.shot(g, "10_rennmodus")
    shots.append(os.path.join(W.OUT[0], "10_rennmodus.png"))
    sheet_file(os.path.join(W.OUT[0], "0_alle_seiten.png"), shots, 4)


def sheet_file(out, files, cols):
    subprocess.run([sys.executable, os.path.join(W.TOOLS, "sheet.py"), out, str(cols), *files], check=True, stdout=subprocess.DEVNULL)


def wide(g):
    from mhk2patch import model
    lines = lambda k: model.values_list(P.TUNE_PRESETS[k][1], P.VALUES_CH, "de").count("<br>")
    long_ = sorted(P.CH_PRESETS, key=lambda k: (lines(k), len(P.TUNE_PRESETS[k][0])))[-3:]
    TB.to_tab(g, P.CH_TAB_RANDOM)
    O.set_mode(g, 0)
    for k in long_:
        g.write(g.gp + P.CH_PICK, struct.pack("<I", k | 5 << 8))
        TB.to_tab(g, P.CH_TAB_RANDOM)
        for _ in range(25):
            if g.u32(P.CH_PRESET) == k:
                break
            g.write(g.menu + 0x148, struct.pack("<i", P.CH_ITEM_ROW0))
            TB.key(g, "right")
        check("the preset %d" % k, g.u32(P.CH_PRESET) == k)
        shot(g, "wide_%d_zufall" % k)
        press(g, P.CH_ITEM_SAVE, wait=0.4)
        TB.to_tab(g, P.CH_TAB_LIST)
        shot(g, "wide_%d_liste" % k)
        TB.to_tab(g, P.CH_TAB_RANDOM)
    for n, (_, preset) in enumerate(P.CH_LEVEL_KEYS):
        if preset in long_:
            TB.to_tab(g, P.CH_TAB_LEVEL)
            L.goto(g, n + 1)
            shot(g, "wide_level_%d" % (n + 1), best=L.km(g, "km_lvlock") == 0)
            break
    sheet_file(os.path.join(W.OUT[0], "0_wide.png"), shots, 4)


def main():
    keep = T.restore

    def restore(tour=False):                                           # with a player's times on Level: the first eleven done
        keep(tour=tour)
        if tour:
            L.put_file(L.FILE, [L.level_entry(k, 1 + k % 3) for k in range(11)])
        elif os.path.exists(L.FILE):
            os.remove(L.FILE)
    T.restore = restore
    W.PARTS.clear()
    W.PARTS.update(pages=pages, wide=wide)
    W.main()


if __name__ == "__main__":
    main()
