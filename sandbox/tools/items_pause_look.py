"""The lines "Gegner", "Items" and "Reset" on the pause page, and the same with "Tuning" under the button "Erweitert" of the
championship page (each only when something is changed there), there with a grey last line (TXT_ERW_NONE..): checks of the texts and places, pictures.
Belongs in sandbox/tools/.

usage: items_pause_look.py <build dir> <out dir> [step ...]

<build dir>: a patcher output (MHK2_LANG=en: English). The tool makes a test build of it
(prep_class5.py) in a free game folder and puts the build's text files there for the run. Steps
(one race each; no argument: all but doc), in which the page is built anew for each set of values
(`cases`: no line, one, two, three, the longest ones, "Pro Fahrer" / "Pro Item" on):

  class    championship, 150 cc
  tuning   championship in the tuning class with the longest tuning values
  two      championship of two players (mode 3), 250 cc
  off      a time trial (mode 0) and a duel (mode 2) with everything changed: no line
  locked   the walkthrough before and between its steps: no line of a part that is not open
  champ    the championship page, 150 cc and the tuning class, also with the walkthrough's goal below
  doc      (only when named) screenshots/15-pause-info.png: the tuning class with the preset 250 cc,
           track 4, 20 computer karts and "Riesen", "Starke Items" with 1 s; MHK2_GAME=game_en and an English build for the docs
"""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.join(os.getcwd(), "sandbox", "tools")
sys.path.insert(0, TOOLS)
import classtest as C      # noqa: E402
import gametexts
import pause_look as PL    # noqa: E402

P, G, T = C.P, C.G, C.T
WIDE_TUNE = (390, 1000, 400, 400, 400, 200, 800, 300)      # the longest numbers of every value
WIDE = dict(karts=50, back=1, tempo=-100, improved=6)
results = []


def check(what, ok, got=""):
    results.append((what, ok))
    print("%s %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else ": " + got), flush=True)


def i32w(g, off, v):
    g.write(g.gp + off, struct.pack("<i", v))


def set_items(g, respawn, special=0, entry=None, base=0, all_=(100, 100, 100)):
    """"Items"; all_: "Größe", "Treffer", "Dauer"; entry: "Pro Item" on with this entry of the list; base: where the values of "Geändert" come from (0: unknown)."""
    i32w(g, P.ITML_LAST, base)
    i32w(g, P.ITEM_RESPAWN_VALUE, respawn)
    i32w(g, P.ITEM_SPECIAL_VALUE, special)
    i32w(g, P.ITEM_PERITEM_VALUE, int(entry is not None))
    g.write(g.gp + P.ITEMS_ALL_VALUES, struct.pack("<3iI", *all_, P.ITEMS_ALL_MAGIC))
    i32w(g, P.ITEM_PRESET_VALUE, entry or 0)
    for k, value in enumerate(P.item_std_values()):
        i32w(g, P.ITEM_CELL_VALUES + 4 * k, value)
    g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))
    g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))


def set_opp(g, karts=7, back=0, tempo=C.OPP_STD, improved=0, entry=None, resets=P.RESET_DEFAULTS, smart=0, laps=P.LAPS_STD, base=0):
    """"Gegner" and the resets; entry: "Pro Fahrer" on with this entry of "Fahrer" (its values: the game's, the first `smart` characters improved)."""
    for k, value in enumerate(P.char_preset_values(P.CHARS_STD)):
        i32w(g, P.CHAR_TEMPO_VALUES + 4 * k, value)
    for k in range(smart):
        i32w(g, P.CHAR_SMART_VALUES + 4 * k, 1)
    C.set_opp(g, tempo)
    C.set_improved(g, improved)
    i32w(g, P.KARTS_VALUE, karts)
    i32w(g, P.STARTPOS_VALUE, back)
    for k, value in enumerate((*resets, laps)):
        i32w(g, P.RESET_VALUES + 4 * k, value)
    for off, magic in ((P.KARTS_MARK, P.KARTS_MAGIC), (P.STARTPOS_MARK, P.STARTPOS_MAGIC), (P.RESET_MARK, P.RESET_MAGIC),
                       (P.CHARS_MARK, P.CHARS_MAGIC), (P.CHARS_ON_MARK, P.CHARS_ON_MAGIC), (P.CHARS_SIZE_MARK, P.CHARS_SIZE_MAGIC)):
        g.write(g.gp + off, struct.pack("<I", magic))
    i32w(g, P.PERCHAR_VALUE, int(entry is not None))
    i32w(g, P.CHARS_PRESET_VALUE, entry or 0)
    i32w(g, P.FIGL_LAST, base)


def set_tour(g, step, done=0):
    g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", step, done))


def secs(t, v):
    return t[P.TXT_ITEMS_SECS] % (v // 10) if v % 10 == 0 else t[P.TXT_ITEMS_SECS + 1] % (v // 10, v % 10)


def cases(t, humans=1):
    """(name, arguments of set_items, those of set_opp, the texts of "Gegner", "Items", "Reset"; "": no line)."""
    names = [t[P.TXT_ITML_NAME0 + e] for e in range(len(P.ITEM_PRESETS) + 1)]
    figs = [t[P.TXT_FIGL_NAME0 + e] for e in range(len(P.CHAR_PRESETS) + 1)]
    long, fig = (max(range(len(n)), key=lambda e: len(n[e])) for n in (names, figs))
    box = lambda v: t[P.TXT_ERW_V_BOX] % secs(t, v)
    karts = lambda n: t[P.TXT_ERW_V_KARTS] % str(n - humans)
    special, back = t[P.TXT_ERW_V_SPECIAL] % 100, t[P.TXT_ERW_V_START]
    reset = t[P.TXT_ERW_V_LAPS] % 5 + ", " + ", ".join(t[P.TXT_ERW_V_RESET0 + k] % secs(t, 95) for k in range(3))
    wide = ", ".join((t[P.TXT_ERW_V_TEMPO] % -100, t[P.TXT_ERW_V_NEW] % 6, karts(50), back))
    strong = ", ".join(t[n] % x for n, x in zip(P.TXT_ITEMS_ALL_V, (400, 375, 350)))
    out = dict(resets=(95,) * 3, laps=5)
    return (("none", (30,), {}, "", "", ""),
            ("none_on", (30, 100, P.ITEMS_STD, 0, (200, 50, 25)), dict(entry=P.CHARS_STD, tempo=50, improved=6), "", "", ""),        # on, but "Standard"; the hidden rows are set
            ("opp", (30,), dict(karts=20), karts(20), "", ""),
            ("items", (45, 100), {}, "", special + ", " + box(45), ""),
            ("strength", (30, 0, None, 0, (100, 200, 100)), {}, "", t[P.TXT_ITEMS_ALL_V[1]] % 200, ""),
            ("reset", (30,), dict(resets=(P.RESET_DEFAULTS[0], 10, 0)), "", "", t[P.TXT_ERW_V_RESET0 + 1] % secs(t, 10)),
            ("laps", (30,), dict(laps=2), "", "", t[P.TXT_ERW_V_LAPS] % 2),
            ("opp_items", (10, 0, P.ITEMS_CHANGED), dict(entry=fig), figs[fig], box(10) + ", " + names[0], ""),
            ("opp_items_base", (45, 0, P.ITEMS_CHANGED, long), dict(karts=50, back=1, entry=P.CHARS_CHANGED, base=fig), ", ".join((karts(50), back, t[P.TXT_CHG_CHANGED] % figs[fig])),
             box(45) + ", " + t[P.TXT_CHG_CHANGED] % names[long], ""),
            ("opp_reset", (30,), dict(WIDE, **out), wide, "", reset),
            ("items_reset", (10,), out, "", box(10), reset),
            ("all", (45, 100, long), dict(karts=50, back=1, entry=fig, **out),
             ", ".join((karts(50), back, figs[fig])), box(45) + ", " + names[long], reset),
            ("all_off", (45, 100, None, 0, (400, 375, 350)), dict(WIDE, **out), wide, ", ".join((special, strong, box(45))), reset))


CAPTIONS = P.TXT_ERW_PART0 + 1, P.TXT_ERW_PART0 + 2, P.TXT_ERW_PART_RESET


# cases of the championship page alone: something is changed, but the race counts as the game's (ch_custom)
def stock_cases(t):
    back, new = t[P.TXT_ERW_V_START], t[P.TXT_ERW_V_NEW] % 6
    changed = t[P.TXT_ITML_NAME0 + P.ITEMS_CHANGED]
    return (("back", (30,), dict(back=1), back, "", ""),
            ("improved_back", (30,), dict(back=1, improved=6), new + ", " + back, "", ""),
            ("look", (30, 0, P.ITEMS_CHANGED), {}, "", changed, ""),
            ("back_look", (30, 100, P.ITEMS_CHANGED), dict(back=1, improved=6), new + ", " + back, changed, ""),
            ("back_figures", (30,), dict(back=1, entry=P.CHARS_CHANGED, smart=3), back + ", " + t[P.TXT_FIGL_NAME0 + P.CHARS_CHANGED], "", ""))


def last_line(t, name, parts):
    """The grey line below the others, or none."""
    stock = name in ("back", "improved_back", "look", "back_look", "back_figures")
    k = P.TXT_ERW_NO_COUNT if stock else P.TXT_ERW_NONE if name in ("none", "none_on") else None      # none_on: hidden rows are set
    return [C.plain(t[k])] if k else []


def lines(t, *parts):
    """The lines without tags: the changed parts with their captions."""
    return [C.plain(t[n] % x) for n, x in zip(CAPTIONS, parts) if x]


def rows(g, menu):
    """The y of the two volumes and the buttons (every item from the first volume on)."""
    begin, end = struct.unpack("<II", g.read(menu + 0x134, 8))
    ys = [struct.unpack("<f", g.read(e + 0x28, 4))[0] for e in range(begin, end, 0x54)]
    return sorted({round(y) for y in ys if y >= P.PAUSE_Y_NEW[0]})


def pause_check(g, t, out, name, menu, page, want):
    g.r.call(PL.PAGE_SET, ecx=menu, args=(page,))
    time.sleep(0.5)
    heads = tuple(C.plain(t[n] % "") for n in CAPTIONS)
    text = "<br>".join(C.plain(x) for _, x in PL.items(g, menu))
    got = [x for x in text.split("<br>") if x.startswith(heads)]
    check("%s: %r" % (name, want), got == want and len(PL.lines(g, menu)) == 2 + len(want) and PL.gap_at(g, menu) == (2 if want else 0), text)
    check("%s: volumes and buttons in their places" % name, rows(g, menu) == sorted(set(P.PAUSE_Y_NEW)), repr(rows(g, menu)))
    g.shot(os.path.join(out, name + ".png"))


def pause_page(g, t, out, step):
    menu, page = PL.pause(g)
    for name, args, opp, *parts in cases(t, 2 if step == "two" else 1):
        set_items(g, *args)
        set_opp(g, **opp)
        pause_check(g, t, out, "%s_%s" % (step, name), menu, page, lines(t, *parts))


def closed(t, items):
    """The values of "Items" without "Größe", "Treffer", "Dauer", which the walkthrough opens last."""
    heads = tuple(t[n].split("%")[0] for n in P.TXT_ITEMS_ALL_V)
    return ", ".join(x for x in items.split(", ") if not x.startswith(heads))


def locked(g, t, out):
    menu, page = PL.pause(g)
    name, args, opp, *parts = cases(t)[-1]
    set_items(g, *args)
    set_opp(g, **opp)
    for step in range(P.TOUR_STEPS):
        set_tour(g, step)
        first = ", ".join(parts[0].split(", ")[:2])          # tempo, improved: before "Karts" is open
        want = ("" if step < P.TOUR_OPP else parts[0] if step >= P.TOUR_KARTS else first,
                parts[1] if step >= P.TOUR_EVERYTHING else closed(t, parts[1]) if step >= P.TOUR_ITEMS else "", parts[2] if step >= P.TOUR_CHARS else "")
        pause_check(g, t, out, "locked_%d" % step, menu, page, lines(t, *want))


def champ_page(g, t, out):
    for cls, tour in ((2, None), (5, None), (2, P.TOUR_PERITEM), (5, P.TOUR_PERITEM)):
        i32w(g, 0x10, cls)
        set_tour(g, *((P.TOUR_STEPS, P.TOUR_DONE_ALL) if tour is None else (tour, 0)))
        for name, args, opp, *parts in cases(t) + stock_cases(t):
            if tour is not None and name not in ("none", "opp", "opp_items", "all_off", "back", "back_look"):
                continue
            if tour is not None:
                parts = parts[0], closed(t, parts[1]), parts[2]
            g.page(0)
            set_items(g, *args)
            set_opp(g, **opp)
            g.page(C.PAGE_CHAMP)
            time.sleep(0.6)
            its = C.items(g)
            tune = [C.plain(t[P.TXT_ERW_PART0] % t[P.preset_text_id(P.TUNE_PRESET_DEFAULT)])] if cls == 5 else []
            want = tune + lines(t, *parts) + last_line(t, name, parts)
            up = P.CHAMP_Y_ERW_UP[len(want)]
            what = "champ_%d%s_%s" % (cls, "" if tour is None else "_goal", name)
            erw = its[P.CHAMP_ITEM_ERW:]
            check("%s: %r" % (what, want), erw[1][2] == "<br>".join(want), repr(erw[1]))
            check("%s: the button %d higher" % (what, up), [y for _, y, _ in erw[:2]] == [P.CHAMP_Y_ERW - up, P.CHAMP_Y_ERW_LINE - up], repr(erw))
            check("%s: the goal" % what, bool(erw[2][2]) == (tour is not None), repr(erw[2]))
            g.shot(os.path.join(out, what + ".png"))


def race(g, cls, mode, track=0):
    for k in range(4):
        i32w(g, 0x28 + 4 * k, track)
    i32w(g, 0x48, 0)
    set_items(g, 30)
    set_opp(g)
    g.start_time_trial(cls, track, mode)
    time.sleep(1.5)


def run(exe, t, out, step):
    T.restore()
    g = G.Game(exe)
    try:
        C.set_i32(g, C.UNLOCKED, 5)
        C.set_tune(g, C.TUNE_DEFAULT if step in ("champ", "doc") else WIDE_TUNE)
        i32w(g, P.TUNE_LAST, max(range(len(P.TUNE_PRESETS)), key=lambda k: len(t[P.preset_text_id(k)])) if step == "tuning" else 0)     # the longest name (geändert)
        g.write(g.gp + P.PRE20_MARK, struct.pack("<I", P.PRE20_MAGIC))
        if step == "champ":
            champ_page(g, t, out)
        elif step == "doc":
            race(g, 5, 1, track=4)
            set_items(g, 10, 0, 5)                   # "Starke Items"
            set_opp(g, karts=21, entry=5)            # "Riesen"
            PL.pause(g)
            g.shot(os.path.join(out, "15-pause-info.png"))
        elif step == "off":
            for mode in (0, 2):
                race(g, 2, mode)
                menu, page = PL.pause(g)
                _, args, opp, *_ = cases(t)[-1]
                set_items(g, *args)
                set_opp(g, **opp)
                pause_check(g, t, out, "off_mode%d" % mode, menu, page, [])
                g.page(0)
                time.sleep(1.5)
        else:
            race(g, *{"class": (2, 1), "tuning": (5, 1), "two": (4, 3), "locked": (2, 1)}[step])
            if step == "locked":
                locked(g, t, out)
            else:
                pause_page(g, t, out, step)
    finally:
        g.kill()


def main():
    a = sys.argv[1:]
    lang = gametexts.language(T.GAME)
    build, out, steps = a[0], a[1], a[2:] or ["class", "tuning", "two", "off", "locked", "champ"]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "ipl_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    t = dict(P.text_overrides(lang))
    try:
        for step in steps:
            run(exe, t, out, step)
    finally:
        gametexts.restore(kept_texts)
        T.restore()
    bad = [w for w, ok in results if not ok]
    print("%d checks, %d failed%s" % (len(results), len(bad), (": " + "; ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
