"""The same things in the same places on all challenge pages (1.14, issue #45): the tabs Level (levels, month), Täglich, Zufall (all presets,
offers), Gespeicherte, the page of two players in its three phases, the question before "Löschen". No keyboard, focus or mouse.
usage: challenge_layout.py <build dir> <out dir> [--res WxH] [pages] [wide] [lists] [pause]     (German or English build)

pages   a picture of each page (0_alle_seiten.png: all of them on one sheet); the driver, the seed or date, the preset or the offers, the
        values, the medals and (on the pages without a list) the best time have the heights of consts/challenges.py on each of them.
wide    the presets with three lines of values and the longest names, a player's own driver, on the pages where they can be chosen.
lists   Gespeicherte with 0, 1, 8, 9 and 128 entries with the longest names, the locked levels, the last groups.
pause   the names on the pause page: a saved level (from Level and from Gespeicherte), a saved level of the month as number 128, a saved random and a
        saved daily one, one that is not saved.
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
import pause_look as PL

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
    names = {F.preset_name(k) for k in (*P.CH_PRESETS, *range(P.CH_PRESET_MIX, P.CH_PRESET_MIX + P.CH_SET_COUNT))}
    offers = [round(y) for y, t in its if C.untag(t).replace("»", "").replace("«", "").strip() in names]
    offers = offers if len(offers) == 3 else []
    got = {"driver": ys(lambda t: t.startswith(plain(P.TXT_CH_ROW0 + 1))), "seed": small, "preset": ys(lambda t: t.startswith(plain(P.TXT_CH_ROW0))) or sorted(set(offers)),
           "values": ys(lambda t: plain(P.TXT_CH_TOP) in t), "medals": ys(lambda t: t.startswith(plain(P.TXT_CH_MEDALS)) and ":" in t)}
    want = {"driver": [P.CH_Y_DRIVER] if driver else [], "seed": [P.CH_Y_SEED], "preset": [P.CH_Y_PRESET], "values": [P.CH_Y_VALUES], "medals": [P.CH_Y_MEDALS]}
    if name.startswith(("7", "8", "9")) or g.u32(P.CH_PRESET) == P.CH_N_PRESETS:
        want["medals"] = []                                            # two players: their times stand there; Maximale Energie: none
    if g.u32(C.km_field("km_lvlock", C.MOUSE_EXE)):                    # a locked level: why, in place of the medal times
        got["medals"] = ys(lambda t: t == C.plain(F.TEXT[P.TXT_LV_WHY]) % P.challenge_level_number(g.u32(P.CH_LEVEL) - 1))
    check("%s: the common heights" % name, got == want, "%r instead of %r" % (got, want))
    xs = [C.item_x(g, n) for n, (_, _, t) in enumerate(C.items(g, raw=True)) if re.fullmatch(r"Seed \d+ \d{3}|\d\d[./]\d\d[./]\d{4}", C.untag(t).strip())]
    check("%s: the seed or the date above the track's picture" % name, xs == [P.CH_X_SEED], repr(xs))
    if best:
        check("%s: the best time" % name, P.CH_Y_BEST in [round(y) for y, _ in its], repr([round(y) for y, _ in its]))


def shot(g, name, **more):
    F.show(g, name)
    places(g, name, **more)
    W.shot(g, name)
    shots.append(os.path.join(W.OUT[0], name + ".png"))


def pages(g):
    TB.to_tab(g, P.CH_TAB_DAILY)
    shot(g, "1_taeglich", best=False)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    O.set_mode(g, 0)
    shot(g, "2_zufall_alle_vorlagen")
    O.set_mode(g, 1)
    shot(g, "3_zufall_drei_angebote")
    O.set_mode(g, 0)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    L.goto(g, 10)
    shot(g, "4_level", best=False)
    L.to_list(g, True)
    L.goto(g, 3)
    shot(g, "5_level_monat", best=False)
    L.to_list(g, False)
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.to_entry(g, 2)
    shot(g, "6_gespeicherte", best=False)
    TB.to_entry(g, 7)                                                  # a daily entry: its date in place of the seed, no arrows
    check("a saved daily entry", g.u32(P.CH_DAY) != 0)
    shot(g, "6_gespeicherte_taeglich", best=False)
    press(g, P.CHL_ITEM_DELETE, wait=0.5)
    shot(g, "6_frage")
    press(g, CONF_NO, wait=0.5)
    W.fresh(g, (3, 2), chance=0)                                        # (no Mix: TUNE_PRESETS below)
    shot(g, "7_zwei_spieler_start", best=False)
    W.rules(g)
    W.shot(g, "7_regeln")
    shots.append(os.path.join(W.OUT[0], "7_regeln.png"))
    W.home(g)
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
        W.rules(g)                                                     # (the page is built anew)
        W.home(g)
        one = [C.untag(t) for t in W.texts(g) if C.untag(F.TEXT[P.TXT_CH_TOP]).split("%")[0] in C.untag(t)]
        check("... one with the same driver", one and " / " not in one[0], repr(one))
    g.write(g.menu + 0x148, struct.pack("<i", W.BACK))
    press(g, W.BACK, wait=0.5)
    W.shot(g, "10_rennmodus")
    shots.append(os.path.join(W.OUT[0], "10_rennmodus.png"))
    sheet_file(os.path.join(W.OUT[0], "0_alle_seiten.png"), shots, 4)


def sheet_file(out, files, cols):
    subprocess.run([sys.executable, os.path.join(W.TOOLS, "sheet.py"), out, str(cols), *files], check=True, stdout=subprocess.DEVNULL)


def names(g):
    """[(text of the name, green)] of the rows shown, the texts of the other columns behind."""
    rows = {}
    for n, (typ, y, t) in enumerate(C.items(g, raw=True)):
        if t.startswith("<halign left>"):
            rows.setdefault(round(y), []).append((round(C.item_x(g, n)), C.plain(t.split("<color 0 0 0 0>")[0]), any("<color %s" % c in t for c in ("120 230 120 ", "255 255 255 "))))
    return [sorted(v) for _, v in sorted(rows.items())]


def lists(g):
    """The lists at their limits: 0, 1, 8, 9, 128 saved ones, the longest names, the locked levels, the last groups."""
    path = os.path.join(T.GAME, P.STR_CHL_FILE)
    presets = sorted(P.CH_PRESETS, key=lambda k: -len(F.TEXT[P.preset_text_id(k)]))
    tracks = sorted(range(8), key=lambda k: -len(F.TRACKS[k]))
    for n in (0, 1, 8, 9, 128):
        rows = [L.D.entry((tracks[k % 8] + 1) * 100000 + 4711 + k, (3, 0, 1, 2)[k % 4], presets[k % 5], k % 7) for k in range(n)]
        if n > 8:
            rows[n - 2] = L.D.entry(None, 1)                             # a daily one, its date behind the preset
        with open(path, "wb") as f:
            f.write(b"".join(rows))
        TB.to_tab(g, P.CH_TAB_DAILY)
        TB.to_tab(g, P.CH_TAB_LIST)
        W.shot(g, "l_%03d_open" % n)
        check("%d saved ones: opened on the newest one, its group shown" % n, (g.u32(P.CHL_COUNT), g.u32(P.CHL_SEL)) == (n, max(0, n - 1)) and len(names(g)) == (n and (n - 1) % P.CHL_ROWS + 1)
              and [c[0][2] for c in names(g)] == [k == (n - 1) % P.CHL_ROWS for k in range(len(names(g)))], repr(names(g)))
        if n > 1:
            TB.to_entry(g, n - 2)
            W.shot(g, "l_%03d_row" % n)
            TB.key(g, "left")
            W.shot(g, "l_%03d_left" % n)
            print("  ", names(g))
    TB.to_tab(g, P.CH_TAB_LEVEL)
    W.shot(g, "l_level_open")
    L.goto(g, 14)
    W.shot(g, "l_level_locked")
    L.goto(g, 48)
    W.shot(g, "l_level_last")
    L.to_list(g, 2)
    L.goto(g, 24)
    W.shot(g, "l_month_last")


def wide(g):
    from mhk2patch import model
    values = lambda k: model.values_list(model.challenge_values(k ^ P.CH_PRESET_MIX), P.VALUES_CH, "de")
    long_ = sorted(range(P.CH_N_NAMED), key=lambda k: (values(k).count("<br>"), len(P.TUNE_PRESETS[k][0])))[-3:]
    TB.to_tab(g, P.CH_TAB_RANDOM)
    O.set_mode(g, 0)
    for k in long_:
        g.write(g.gp + P.CH_PICK, struct.pack("<I", k | 5 << 8))
        TB.to_tab(g, P.CH_TAB_RANDOM)
        O.CP.choose(g, k, 5)
        check("the preset %d" % k, g.u32(P.CH_PRESET) == k)
        shot(g, "wide_%d_zufall" % k)
        press(g, P.CH_ITEM_SAVE, wait=0.4)
        TB.to_tab(g, P.CH_TAB_LIST)
        shot(g, "wide_%d_liste" % k, best=False)
        TB.to_tab(g, P.CH_TAB_RANDOM)
    for n, (_, preset) in enumerate(P.CH_LEVEL_KEYS):
        if preset in long_:
            TB.to_tab(g, P.CH_TAB_LEVEL)
            L.goto(g, n + 1)
            shot(g, "wide_level_%d" % (n + 1), best=False)
            break
    sheet_file(os.path.join(W.OUT[0], "0_wide.png"), shots, 4)


def pause(g):
    name, also, day = (F.TEXT[n] for n in (P.TXT_CHL_NAME, P.TXT_CHL_NAME_ALSO, P.TXT_CHL_NAME_DAILY))
    lang = "en" if name.startswith("Saved") else "de"
    TB.to_tab(g, P.CH_TAB_LEVEL)
    L.to_list(g, 1)
    month = L.km(g, "km_lvmonth")
    level, stretch = P.CH_LEVEL_KEYS[8], L.month_key(month, 23)
    rows = [L.entry(0, 100000 + k, 0, 0, 0.0) for k in range(128)]
    rows[1], rows[2], rows[127] = L.entry(0, *level, 0, 25.0), L.D.entry(None, 1), L.entry(0, *stretch, 0, 0.0)
    with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
        f.write(b"".join(rows))

    def look(what, want, item=None):
        L.start(g, item)
        got = PL.lines(g, PL.pause(g)[0])
        W.shot(g, "p_" + what)
        shots.append(os.path.join(W.OUT[0], "p_%s.png" % what))
        preset = g.u32(P.CH_PRESET)                                      # (below 0: the set of the day, ch_preset_text)
        preset = preset if preset < 1 << 31 else g.u32(P.CH_SET) ^ P.CH_PRESET_MIX
        check("%s: '%s' and the preset on the pause page" % (what, want), got[0] == "%s, %s %s" % (want, F.w("Vorlage") + ":", F.preset_name(preset)) and len(got) == 4, repr(got))
        g.kill()                                                       # (a new process with the same files)
        time.sleep(1.0)
        g.__init__(C.MOUSE_EXE)
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    seed = P.challenge_seed_text
    F.put_pick(g, 14, 4)                                               # Schneemann, the longest name
    TB.to_tab(g, P.CH_TAB_LEVEL)
    L.to_list(g, 0)
    L.goto(g, 9)
    look("level", P.level_name(lang, 9) + also % 2)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    L.to_list(g, 1)
    L.goto(g, 24)
    look("month", P.level_name(lang, month << 8 | 24) + also % 128)
    for n, what, want in ((1, "saved_level", P.level_name(lang, 9) + also % 2), (0, "random", name % 1), (2, "daily", day % 3 + ": " + F.date_text(L.D.TODAY))):
        TB.to_tab(g, P.CH_TAB_LIST)
        TB.to_entry(g, n)
        look(what, want)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    look("not_saved", F.w("Seed") + " " + seed(g.u32(P.CH_SEED0)), P.CH_ITEM_NEXT)
    sheet_file(os.path.join(W.OUT[0], "0_pause.png"), shots, 3)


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
    W.PARTS.update(pages=pages, wide=wide, lists=lists, pause=pause)
    W.main()


if __name__ == "__main__":
    main()
