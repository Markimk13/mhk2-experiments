"""Highscore lists per preset, the hidden tuning class and the highscore music (1.13, issue #7) in a
sandbox game (no keyboard, focus or mouse).

usage: hs_presets_test.py <build dir> <out dir> [look]

look: only step 4 (pictures); HS_LANG=en for a build with English texts.

<build dir>: a patcher output. The tool makes a test build of it (prep_class5.py) in a free game
folder, puts the build's text-20.csv there, and restores the fixtures before and after.

Steps (pictures in <out dir>):
1. A time trial of the tuning class with the values of Rakete: the record lands in Rakete's list
   (HS_BASES[0] + track), not in the class's own list; the highscore music starts on "Weiter",
   and "Rennen wiederholen" brings the track's music back. A second run with changed values goes
   to the class's own list.
2. The highscore browser: with the tuning class locked, left / right show 50 cc .. 250 cc only;
   unlocked, all of HS_ORDER with the names "Tuning: <preset>" and the record of step 1 in
   "Tuning: Rakete"; "Tuning: andere Werte" shows the class's own list also while the values equal
   a preset. The championship lists: five classes locked, twelve unlocked (#41: the lists of own Gegner settings). A class the row
   may not show (the tuning class after the switch went off) becomes 50 cc.
3. The page of achievements: the tuning class's achievements are "?" with the hint while it is
   locked, their names once it is unlocked, or with "Alles freigeschaltet", or once earned.
4. Pictures: the longest name of the class row, the trophy page's message on unlocking the tuning
   class, a hidden achievement.
5. Phantoms per preset (after step 1): Rakete's run is phantom-6-rakete-02.mhk2 (class 5, bytes
   5, 6 = "P" and the preset) and its header is in the phantom table at Rakete's row; the run with
   changed values is phantom-6-02.mhk2. A race with Rakete's values loads Rakete's phantom, one
   with changed values the class's, one with Jupiter's none; a file put in for Jupiter is read by
   the next menu init into Jupiter's row. The import (MHK2-XXL.exe file.mhk2) puts a marked file
   into its preset's file and an unmarked one into the class's.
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
import gameslot
import classtest as C
import harness as H
import ghostlib as G
import ghosttest as T

P, check, press, i32 = F.P, F.check, F.press, F.i32
ST, ACH = P.ST, P.ACH
UNLOCKED = 0xFD08
LANG = os.environ.get("HS_LANG", "de")      # the language of the build's texts (step 4 only: "look")


def items(g):
    return [(t, y, re.sub(r"<[^>]*>", "", s)) for t, y, s in C.items(g)]


def hs(g, slot):
    e = g.read(g.gp + 0x234 + slot * 0xB4, 0xB4)
    times = [round(x, 2) for x in struct.unpack_from("<5f", e, 0)]
    names = [e[0x50 + 16 * i:0x60 + 16 * i].split(b"\0")[0].decode("cp1252") for i in range(5)]
    return times, names


def preset_values(name):
    return dict(P.TUNE_PRESETS)[name]


def music(g):
    return g.u32(P.MUSIC_CUR), g.u32(P.HS_MUSIC)


def tt_run(g, track0, total, name, out, picture, retry):
    """A time trial of the class set before: finish in `total` s, name entry, result list; then
    "Rennen wiederholen" when `retry`. Returns the music objects (race, highscore, after retry)."""
    g.start_time_trial(5, track0)
    check("race started", T.wait_racing(g))
    race_music = music(g)[0]
    T.finish(g, (total / 3,) * 3)
    st = g.select(0)
    hs_music = music(g)
    check("'Weiter' -> name entry (a highscore)", st == 0x13, "page %r" % st)
    check("the highscore music plays and is noted (HS_MUSIC)", hs_music[0] not in (0, race_music)
          and hs_music[1] == hs_music[0], "race %08X, now %08X, noted %08X" % ((race_music,) + hs_music))
    g.set_name(name)
    st = g.select(0)
    check("name confirmed -> result list", st == 0x0F, "page %r" % st)
    g.shot(os.path.join(out, picture))
    if not retry:
        return race_music, hs_music, None
    g.select(0)
    check("race restarted", T.wait_racing(g))
    after = music(g)
    check("'Rennen wiederholen': the highscore music is gone, a new music object plays, HS_MUSIC = 0",
          after[0] not in (0, hs_music[0]) and after[1] == 0,
          "race %08X, highscore %08X, now %08X / %08X" % ((race_music, hs_music[0]) + after))
    return race_music, hs_music, after


def step1(g, out):
    rakete = P.HS_PRESETS.index([n for n, _ in P.TUNE_PRESETS].index("Rakete"))
    slot = P.HS_BASES[rakete] + 1                          # Winter
    own = 32 + 1
    C.set_tune(g, preset_values("Rakete"))
    before_own = hs(g, own)
    tt_run(g, 1, 150.0, "Raketenfahrer", out, "1_result_rakete.png", True)
    times, names = hs(g, slot)
    check("Rakete's record in its own list (slot %d)" % slot, 150.0 in times and "Raketenfahrer" in names,
          repr((times, names)))
    check("the tuning class's own list untouched", hs(g, own) == before_own, repr(hs(g, own)))
    # the retried race: a slower run, no highscore music now
    T.finish(g, (70.0, 70.0, 70.0))
    st = g.select(0)
    if st == 0x13:                                          # 210 s is still in the top five
        g.set_name("Zweiter")
        st = g.select(0)
    times, names = hs(g, slot)
    check("the second run goes into Rakete's list too", 210.0 in times, repr(times))
    g.select(2)                                             # Hauptmenü
    time.sleep(2.0)
    vals = list(preset_values("Rakete"))
    vals[0] += 5                                            # "Ungespeichert"
    C.set_tune(g, vals)
    before = hs(g, slot)
    tt_run(g, 1, 120.0, "Bastler", out, "1_result_own.png", False)
    times, names = hs(g, own)
    check("changed values: the record in the tuning class's own list (slot %d)" % own,
          120.0 in times and "Bastler" in names, repr((times, names)))
    check("... and Rakete's list untouched", hs(g, slot) == before, repr(hs(g, slot)))
    g.select(2)
    time.sleep(2.0)


PH_TABLE = 0xAA04


def ph_file(slug, track):
    return os.path.join(T.PH, "phantom-6-%s%02d.mhk2" % (slug + "-" if slug else "", track))


def ph_head(d):
    return struct.unpack_from("<2i", d, 0x4C) + (round(struct.unpack_from("<f", d, 0x58)[0], 2), d[5], d[6])


def ph_table(g, row, track):
    return ph_head(g.read(g.gp + PH_TABLE + (row + track - 1) * 0x6C, 0x6C))


def ph_race(g, values, track0):
    """Start a time trial of the tuning class with these values; returns the ghost flag and the
    loaded ghost's header (track, class, time, bytes 5, 6)."""
    C.set_tune(g, values)
    g.start_time_trial(5, track0)
    check("race started", T.wait_racing(g))
    return T.ghost_flag(g), ph_head(g.read(g.gp + 0xFB04, 0x6C))


def ph_to_menu(g):
    g.force_finish((70.0, 70.0, 70.0))
    g.wait_overlay(0x0E, 30)
    st = g.select(0)
    if st == 0x13:
        g.set_name("Zwischen")
        g.select(0)
    g.select(2)
    time.sleep(2.0)


def step5(g, out):
    names = [n for n, _ in P.TUNE_PRESETS]
    rakete, jupiter = names.index("Rakete"), names.index("Jupiter")
    rk = P.HS_BASES[P.HS_PRESETS.index(rakete)]
    jp = P.HS_BASES[P.HS_PRESETS.index(jupiter)]
    f = ph_file("rakete", 2)
    check("phantom-6-rakete-02.mhk2 written", os.path.exists(f))
    if not os.path.exists(f):
        return
    d = open(f, "rb").read()
    check("... its header: Winter, class 5, 150 s, marked as Rakete's", ph_head(d) == (2, 5, 150.0, P.PH_MARK, rakete),
          repr(ph_head(d)))
    check("... in the phantom table at Rakete's row", ph_table(g, rk, 2) == ph_head(d), repr(ph_table(g, rk, 2)))
    o = ph_file(None, 2)
    head = ph_head(open(o, "rb").read()) if os.path.exists(o) else None
    check("changed values: phantom-6-02.mhk2, 120 s, not marked", head == (2, 5, 120.0, 0, 0), repr(head))
    check("... in the class's row", ph_table(g, 32, 2) == head, repr(ph_table(g, 32, 2)))
    flag, head = ph_race(g, preset_values("Rakete"), 1)
    check("Rakete's values: Rakete's phantom loaded", flag == 1 and head[2] == 150.0 and head[4] == rakete,
          repr((flag, head)))
    ph_to_menu(g)
    vals = list(preset_values("Rakete"))
    vals[0] += 5
    flag, head = ph_race(g, vals, 1)
    check("changed values: the class's phantom loaded", flag == 1 and head[2] == 120.0 and head[4] == 0,
          repr((flag, head)))
    ph_to_menu(g)
    flag, head = ph_race(g, preset_values("Jupiter"), 1)
    check("Jupiter's values on Winter: no phantom", flag == 0, repr((flag, head)))
    j = bytearray(d)
    struct.pack_into("<i", j, 0x4C, 3)
    struct.pack_into("<f", j, 0x58, 99.5)
    j[6] = jupiter
    open(ph_file("jupiter", 3), "wb").write(j)
    ph_to_menu(g)                                           # the menu init reads the headers
    check("phantom-6-jupiter-03.mhk2 read into Jupiter's row", ph_table(g, jp, 3) == (3, 5, 99.5, P.PH_MARK, jupiter),
          repr(ph_table(g, jp, 3)))


def step5_import(exe):
    """After the game is closed: MHK2-XXL.exe file.mhk2 with a marked and an unmarked file."""
    src = ph_file("rakete", 2)
    if not os.path.exists(src):
        return
    f1 = [n for n, _ in P.TUNE_PRESETS].index("Formel 1")
    d = bytearray(open(src, "rb").read())
    struct.pack_into("<i", d, 0x4C, 4)
    d[6] = f1
    u = bytearray(d)
    struct.pack_into("<i", u, 0x4C, 5)
    u[5] = u[6] = 0
    for raw, target, what in ((d, ph_file("formel1", 4), "marked as Formel 1's -> phantom-6-formel1-04.mhk2"),
                              (u, ph_file(None, 5), "not marked -> phantom-6-05.mhk2")):
        src = os.path.join(T.GAME, "import-test.mhk2")
        open(src, "wb").write(raw)
        if os.path.exists(target):
            os.remove(target)
        p = gameslot.spawn(exe, [src])
        t0 = time.time()
        while not os.path.exists(target) and time.time() - t0 < 60 and p.poll() is None:
            time.sleep(0.5)
        time.sleep(2.0)
        check("import: " + what, os.path.exists(target) and open(target, "rb").read() == bytes(raw))
        if p.poll() is None:
            H.kernel32.TerminateProcess(int(p._handle), H.STOP_CODE)
        time.sleep(1.5)
        os.remove(src)


def browser_row(g):
    return items(g)[1][2]


def step_class(g, state, key, n):
    seen, shown = [], []
    for _ in range(n):
        g.write(g.menu + 0x148, struct.pack("<i", 1))       # the class row
        g.write(F.MENU_INJ + 4 * C.O.KEYS[key], struct.pack("<f", 1.0))
        time.sleep(0.7)
        seen.append(g.u32(g.menu + 0x1AC))
        shown.append(browser_row(g))
    return seen, shown


def open_browser(g, state, cls):
    g.page(state)
    time.sleep(0.5)
    g.write(g.menu + 0x1AC, struct.pack("<i", cls))
    g.page(0)
    time.sleep(0.3)
    g.page(state)
    time.sleep(0.8)


def name_of(cls, texts):
    if cls < 5:
        return ("50 cc", "100 cc", "150 cc", "200 cc", "250 cc")[cls]
    if cls == P.HS_OTHER:
        return "Tuning: andere Werte"
    return "Tuning: " + P.TUNE_PRESETS[cls - 1][0]


def step2(g, out):
    order = list(P.HS_ORDER)
    for level, n in ((4, P.HS_ORDER_LOCKED), (5, len(order))):
        g.write(g.gp + UNLOCKED, struct.pack("<i", level))
        open_browser(g, 0x17, 0)
        want = order[1:n] + [order[n - 1]]                                 # it stops at both ends (menu rule 16)
        seen, shown = step_class(g, 0x17, "right", n)
        check("time trial lists, tuning class %s: right %d times" % ("locked" if level < 5 else "open", n),
              seen == want and shown == [name_of(c, None) for c in want], repr((seen, shown)))
        want = list(reversed(order[:n - 1])) + [0]
        seen, shown = step_class(g, 0x17, "left", n)
        check("... left %d times" % n, seen == want and shown == [name_of(c, None) for c in want],
              repr((seen, shown)))
        open_browser(g, 0x19, 0)
        ch = list(P.CH_ORDER) if level == 5 else list(P.CH_ORDER[:P.CH_ORDER_LOCKED])   # with the lists of own Gegner settings (#41)
        m = len(ch)
        seen, shown = step_class(g, 0x19, "right", m)
        check("championship lists: right %d times" % m, seen == ch[1:] + ch[-1:], repr((seen, shown)))
        seen, shown = step_class(g, 0x19, "left", m)
        check("... left %d times" % m, seen == ch[-2::-1] + ch[:1], repr((seen, shown)))
    # Rakete's list with the record of step 1 (track Winter)
    rakete = [n for n, _ in P.TUNE_PRESETS].index("Rakete")
    g.write(g.gp + UNLOCKED, struct.pack("<i", 5))
    g.page(0x17)
    time.sleep(0.5)
    g.write(g.menu + 0x1A4, struct.pack("<i", 1))
    open_browser(g, 0x17, rakete + 1)
    its = items(g)
    g.shot(os.path.join(out, "2_browser_rakete.png"))
    check("browser: 'Tuning: Rakete' shows Rakete's records", its[1][2] == "Tuning: Rakete"
          and any("Raketenfahrer" in s for _, _, s in its), repr(its))
    # with Rakete's values set: the class's own list all the same; class 5 (the tuning class, as
    # the browser opens after a race of it, or from the championship lists) becomes HS_OTHER
    C.set_tune(g, preset_values("Rakete"))
    for cls in (P.HS_OTHER, 5):
        open_browser(g, 0x17, cls)
        its = items(g)
        g.shot(os.path.join(out, "2_browser_other_%d.png" % cls))
        check("browser, class %d, Rakete's values set: 'Tuning: andere Werte' shows the class's own list" % cls,
              g.u32(g.menu + 0x1AC) == P.HS_OTHER and its[1][2] == "Tuning: andere Werte"
              and any("Bastler" in s for _, _, s in its) and not any("Raketenfahrer" in s for _, _, s in its), repr(its))
    open_browser(g, 0x19, P.HS_OTHER)
    check("... the championship lists: class %d becomes 5 (Tuning)" % P.HS_OTHER, g.u32(g.menu + 0x1AC) == 5,
          repr(items(g)[:3]))
    # a championship list of own Gegner settings (#41 point 3) in the time trial lists: its class
    open_browser(g, 0x17, P.CH_CUSTOM0 + 3)
    check("time trial lists: class %d (200 cc: eigene Gegner) becomes 3" % (P.CH_CUSTOM0 + 3),
          g.u32(g.menu + 0x1AC) == 3 and browser_row(g) == "200 cc", repr(items(g)[:3]))
    open_browser(g, 0x17, P.CH_CUSTOM0 + 5)
    check("... class %d (Tuning: eigene Gegner) becomes HS_OTHER" % (P.CH_CUSTOM0 + 5),
          g.u32(g.menu + 0x1AC) == P.HS_OTHER, repr(items(g)[:3]))
    # locked again: the hidden class becomes 50 cc when the page is built
    g.write(g.gp + UNLOCKED, struct.pack("<i", 4))
    open_browser(g, 0x17, rakete + 1)
    check("a hidden list becomes 50 cc when the browser opens", g.u32(g.menu + 0x1AC) == 0 and browser_row(g) == "50 cc",
          repr(items(g)[:3]))
    open_browser(g, 0x19, 5)
    check("... in the championship lists too", g.u32(g.menu + 0x1AC) == 0, repr(items(g)[:3]))
    g.page(0)
    time.sleep(0.3)


def ach_rows(g, key):
    g.write(P.ACH_SEL, struct.pack("<I", P.ACH_POS[key]))
    g.write(P.ACH_TOP, struct.pack("<I", P.ACH_POS[key]))
    g.page(0)
    time.sleep(0.3)
    g.page(P.PAGE_ACH)
    time.sleep(0.8)
    return items(g)


def step3(g, out):
    from mhk2patch import model
    hint = P.TEXTS["de"]["ach_hidden"][1].replace("<br>", "")
    g.write(g.gp + ST["ach"], struct.pack("<II", 0, 0))
    # (since 1.14 each shows with the step of the walkthrough it needs; step, done: the save's)
    for level, unlock_all, step, done in ((2, False, 0, 0), (2, False, 2, 0), (4, False, 6, 0), (5, False, 0, 0),
                                          (5, False, 6, P.TOUR_DONE_ALL), (4, True, 0, 0)):
        g.write(g.gp + P.TOUR_MARK, struct.pack("<4I", P.TOUR_MAGIC, step, done, 0))
        g.write(g.gp + UNLOCKED, struct.pack("<i", level))
        g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC if unlock_all else 0))
        for key in P.ACH_TUNING:
            its = ach_rows(g, key)
            name = P.TEXTS["de"]["ach"][key][0]
            desc = its[P.ACH_ITEM_BACK + 1][2]
            want_hidden = not model.tour_open(P.ACH_NEED[key], step, done, level, unlock_all)
            ok = (its[0][2] == "?" and desc == hint) if want_hidden else (its[0][2] == name and desc != hint)
            check("level %d, step %d%s: %s %s" % (level, step, ", Alles freigeschaltet" if unlock_all else "", key,
                                         "hidden" if want_hidden else "shown"), ok, repr(its[:1] + its[P.ACH_ITEM_BACK + 1:]))
        if (level, step) == (2, 0):
            g.shot(os.path.join(out, "3_ach_hidden.png"))
            its = ach_rows(g, "kmh250")
            check("... the others stay: 250 km/h", its[0][2] == "250 km/h", repr(its[:1]))
    g.write(g.gp + UNLOCKED, struct.pack("<i", 4))
    g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", 0))
    g.write(g.gp + ST["ach"], struct.pack("<II", *divmod(1 << ACH["kmh500"], 1 << 32)[::-1]))
    its = ach_rows(g, "kmh500")
    check("locked, but 500 km/h earned: shown", its[0][2] == "500 km/h", repr(its[:1]))
    g.shot(os.path.join(out, "3_ach_earned.png"))
    g.page(0)
    time.sleep(0.3)


def step4(g, out):
    """The longest names of the class row, and the trophy page's message on unlocking the class."""
    t = P.TEXTS[LANG]
    title = lambda c: t["hs_tune"] % t["presets"][c - 1]
    longest = max(range(6, 6 + len(P.HS_PRESETS)), key=lambda c: len(title(c)))
    g.write(g.gp + UNLOCKED, struct.pack("<i", 5))
    open_browser(g, 0x17, longest)
    g.shot(os.path.join(out, "4_browser_longest_%s.png" % LANG))
    check("the longest name of the class row: %s" % title(longest), browser_row(g) == title(longest),
          repr(items(g)[:3]))
    texts = C.trophy_page(g, 4, 3, 4, 0x00)
    time.sleep(1.0)
    g.shot(os.path.join(out, "4_trophy_unlocked_%s.png" % LANG))
    its = items(g)
    pops = [y for _, y, s in its if s.startswith(("Erfolg:", "Achievement:"))]
    msg = [y for _, y, s in its if s.startswith(t["tuning_unlocked"].split("<br>")[0][:12])]
    check("trophy page: the unlock message above the title, the achievement's label below the cup (y %s, message %s)" % (pops, msg),
          pops == [400] and msg == [P.TROPHY_Y_MSG_LAST], repr(its))
    check("trophy page: the tuning class unlocked",
          any(t["tuning_unlocked"] in s for s in texts), repr(texts))
    g.write(g.gp + UNLOCKED, struct.pack("<i", 4))
    ach_rows(g, "mtune")
    g.shot(os.path.join(out, "4_ach_hidden_%s.png" % LANG))
    g.page(0)
    time.sleep(0.3)


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "hs_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_hs")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    g = G.Game(exe)
    try:
        if sys.argv[3:] != ["look"]:
            step1(g, out)
            step5(g, out)
            step2(g, out)
            step3(g, out)
        step4(g, out)
    finally:
        g.kill()
        time.sleep(1.0)
    try:
        if sys.argv[3:] != ["look"]:
            step5_import(exe)
    finally:
        shutil.copyfile(texts + ".bak_hs", texts)
        os.remove(texts + ".bak_hs")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
