"""A setting that its page hides has no effect (1.14, user 2026-12-23): the rows "Tempo" and "Verbesserte Gegner" while "Pro
Fahrer" is on, "Spezial-Items" while "Pro Item" is on, the cell "Spezial" of an item with own variants, and whatever the walkthrough
has not opened. In a test build, no keyboard, focus or mouse. Belongs in sandbox/tools/.

usage: hidden_rows.py <build dir> <out dir> [part ...]

<build dir>: a patcher output with labels.json (challenge_flow.labels writes it: the build must be the working tree's).
Parts (default all):
  opp      races in 150 cc: the hidden rows at 200 % and 6 improved karts; what each computer kart gets (opp_tempo_car, opp_smart)
           and how far they drive in DRIVE s, against the same race with the rows as the game has them, and with "Pro Fahrer" off
  items    races of 50 karts: "Spezial-Items" 100 % behind "Pro Item"; the variants of the race (km_var), the items the karts draw
  cell     the same for a cell "Spezial" that the item's own variants hide, and own variants the walkthrough has not opened
  tour     a race at each step of the walkthrough with everything changed: only what is open counts
  lists    a championship's result with a hidden value: the page of the result, the highscore list it goes into, the line
  win      the walkthrough's win: a hidden row is no changed value
  tabs     "Zufall" and "Standardwerte" leave what the walkthrough hides, without a question; "Zufall" the rows "Pro Fahrer" hides
  fuzz     random settings and steps (SEED, ROUNDS): ch_custom as the model says, own settings always have a line, else a grey one
"""
import os
import random
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.join(os.getcwd(), "sandbox", "tools")
sys.path.insert(0, TOOLS)
import challenge_flow as F     # noqa: E402
import classtest as C          # noqa: E402
import erw_page as E           # noqa: E402
import kart_size_test as K     # noqa: E402
import own_slots as S          # noqa: E402
from mhk2patch import model    # noqa: E402

P, G, T = C.P, C.G, C.T
check, v, put = S.check, E.v, E.put
STD, CHARS = P.OPP_STANDARD, P.CHARS
DRIVE = 12.0
LAB = {}
ALL3 = tuple(P.ITEMS_ALL_VALUES + 4 * k for k in range(3))       # "Größe", "Treffer", "Dauer" of "Items"


def off(n):
    """The offset of a value: its constant's name, or itself."""
    return n if isinstance(n, int) else getattr(P, n)


STUBS = 0x00593D00              # unused zero bytes behind the game's code, 40h apart (prep_class5.py: its own stubs end below)
HID_EXE = os.path.join(C.GAME, "hidden_rows.exe")


def stub_exe():
    """The test build with three stubs in its file, for ch_custom, opp_smart and opp_tempo_car: the command slot calls
    them, so nothing is allocated or written as code in the running game (Defender)."""
    call = lambda va, name: b"\xE8" + struct.pack("<i", LAB[name] - (va + 5))
    data = bytearray(open(C.NEW_EXE, "rb").read())
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    sec = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]
    va, _, raw = struct.unpack_from("<3I", data, sec + 12)          # .text
    for k, code in enumerate((b"\xA1" + struct.pack("<I", P.GP_POINTER) + call(STUBS + 5, "ch_custom")
                              + b"\x0F\x95\xC0\x0F\xB6\xC0\xC3",                       # setne al; movzx eax,al; ret
                              b"\x8B\xC1" + call(STUBS + 0x42, "opp_smart") + b"\xC3",
                              call(STUBS + 0x80, "opp_tempo_car") + b"\xC3")):
        at = STUBS + 0x40 * k - 0x400000 - va + raw
        assert not any(data[at:at + 0x40]), "the bytes for the stubs are in use"
        data[at:at + len(code)] = code
    open(HID_EXE, "wb").write(data)


class Code:
    """Calls the patch's own routines in the game: ch_custom, opp_tempo_car, opp_smart (stub_exe)."""
    def __init__(self, g):
        self.g, self.at = g, STUBS

    def custom(self):
        return bool(self.g.r.call(self.at))

    def smart(self, car):
        return self.g.r.call(self.at + 64, ecx=car)

    def tempo(self, car):
        x = self.g.r.call(self.at + 128, ecx=car)
        return x - (1 << 32) if x >> 31 else x


def km(g, name, fmt="<i", off=0):
    return struct.unpack(fmt, g.read(C.km_field(name) + off, struct.calcsize(fmt)))


def many(g, off, values):
    g.write(g.gp + off, struct.pack("<%di" % len(values), *values))


def settings(g, step=P.TOUR_STEPS, done=P.TOUR_DONE_ALL, items=None, peritem=0, special=0, respawn=30, resets=P.RESET_DEFAULTS, laps=P.LAPS_STD, block=None,
             itml=None, routes=0, size_all=100, items_all=(100, 100, 100), **opp):
    """Every setting of the tabs, with the markers. items: the cells (None: the game's)."""
    C.set_gegner(g, **opp)
    many(g, P.CHAR_SMART_VALUES, [0] * CHARS)
    put(g, ITEM_RESPAWN_VALUE=respawn, ITEM_SPECIAL_VALUE=special, ITEM_PERITEM_VALUE=peritem, ITEMS_MARK=P.ITEMS_MAGIC,
        ITEMS3_MARK=P.ITEMS3_MAGIC, RESET_MARK=P.RESET_MAGIC, VAR_MARK=P.VAR_MAGIC,
        ITEM_PRESET_VALUE=(P.ITEMS_STD if items is None and block is None else 0) if itml is None else itml, TOUR_STEP=step, TOUR_DONE=done)
    many(g, P.ITEM_CELL_VALUES, items or P.item_std_values())
    many(g, P.RESET_VALUES, (*resets, laps))
    g.write(g.gp + P.var_block(0), bytes(block or bytes(P.VAR_BLOCK)))
    put(g, ROUTES_VALUE=routes, ROUTES_MARK=P.ROUTES_MAGIC, SIZE_ALL_VALUE=size_all, SIZE_ALL_MARK=P.SIZE_ALL_MAGIC, ITEMS_ALL_MARK=P.ITEMS_ALL_MAGIC)
    many(g, P.ITEMS_ALL_VALUES, items_all)


def game():
    C.restore()
    g = G.Game(HID_EXE)
    C.set_i32(g, C.UNLOCKED, 5)
    C.set_i32(g, 0x1C, 1)
    C.set_i32(g, 0x10, 2)
    g.page(C.PAGE_CHAMP)                                  # the markers and defaults
    time.sleep(0.6)
    g.page(0)
    time.sleep(0.3)
    return g


def race(g, cls=2, track=3):
    many(g, 0x28, [track] * 4)
    C.set_i32(g, 0x48, 0)
    g.start_time_trial(cls, track, mode=1)
    check("the race starts", T.wait_racing(g), True)
    return K.cars(g)


def test_opp(out):
    """RACES races of 20 karts per case, in turn: the karts' strength, items and crashes are drawn, so one race says little."""
    std = P.OPP_CLASS_TEMPO[2]
    cases = (("on, the rows as the game has them", dict(perchar=1), std, 0),
             ("on, Tempo 200 % and 6 improved hidden", dict(perchar=1, tempo=200, new=6), std, 0),
             ("off, Tempo 200 % and 6 improved", dict(tempo=200, new=6), 200, 19))
    far = {name: [] for name, *_ in cases}
    g = game()
    try:
        code = Code(g)
        for r in range(int(os.environ.get("RACES", "6"))):
            for name, opp, tempo, smart in cases[r % 3:] + cases[:r % 3]:
                settings(g, chars_preset=P.CHARS_STD if "perchar" in opp else 0, karts=20, **opp)
                cars = race(g)
                if not far[name]:
                    check("%s: the tempo of the computer karts" % name, [code.tempo(c) for c in cars[1:]], [tempo] * 19)
                    check("%s: ... of a car that is not known" % name, code.tempo(0), tempo)
                    check("%s: improved karts" % name, sum(code.smart(c) for c in cars[1:]), smart)
                    g.shot(os.path.join(out, "opp_%s%d.png" % (name[:2].strip(","), len(opp))))
                pos, way, t0 = [K_pos(g, c) for c in cars], [0.0] * len(cars), g.race_time()
                while g.race_time() - t0 < DRIVE:
                    time.sleep(0.05)
                    now = [K_pos(g, c) for c in cars]
                    way = [w + sum((a - b) ** 2 for a, b in zip(p, q)) ** 0.5 for w, p, q in zip(way, pos, now)]
                    pos = now
                far[name].append(sum(way[1:]) / (len(cars) - 1))
                g.page(0)
                time.sleep(1.5)
    finally:
        g.kill()
    mean = lambda x: sum(x) / len(x)
    var = lambda x: sum((y - mean(x)) ** 2 for y in x) / (len(x) - 1) / len(x)
    for name, x in far.items():
        print("      %s: %.0f units a race (%s)" % (name, mean(x), ", ".join("%.0f" % y for y in x)), flush=True)
    base, hidden, shown = far.values()
    t = lambda x: (mean(x) - mean(base)) / (var(x) + var(base)) ** 0.5
    check("the hidden rows: as far as without them (%.1f %%, %.1f standard errors)" % (100 * mean(hidden) / mean(base) - 100, t(hidden)),
          abs(mean(hidden) / mean(base) - 1) < 0.06 and abs(t(hidden)) < 3, True)
    check("... shown they make the karts faster (%.1f %%, %.1f standard errors)" % (100 * mean(shown) / mean(base) - 100, t(shown)), t(shown) > 3, True)


def K_pos(g, car):
    return struct.unpack("<3f", g.read(car + 0x10, 12))


def variants(g, item):
    """The variants of an item in this race: their shares."""
    n = km(g, "km_var", off=P.VAR_W * item)[0]
    return [km(g, "km_var", off=P.VAR_W * item + 4 + P.VAR_V * k)[0] for k in range(n)]


def strengths(g, item):
    """The strengths of "Normal" of an item in this race."""
    return list(km(g, "km_var", "<%di" % len(P.var_cells(item)), off=P.VAR_W * item + 4 + 8))


def draws(g, secs):
    """(items seen, the variants but "Normal" among them) that the karts hold within secs of the race."""
    cars, seen, special, t0 = K.cars(g), 0, set(), g.race_time()
    held = [None] * len(cars)
    while g.race_time() - t0 < secs:
        spec = g.read(C.km_field("km_spec"), len(cars))
        for k, car in enumerate(cars):
            now = struct.unpack("<i", g.read(car + 0x270, 4))[0]
            if now != held[k]:
                held[k] = now
                seen += now not in (-1, 8)
            if spec[k]:
                special.add((k, now, spec[k]))
        time.sleep(0.05)
    return seen, len(special)


def test_items(out):
    for name, args, share in (("Pro Item on, Spezial-Items 100 % hidden", dict(peritem=1, special=100), 0),
                              ("Pro Item off, Spezial-Items 100 %", dict(special=100), 100)):
        g = game()
        try:
            settings(g, karts=50, respawn=10, **args)
            race(g)
            check("%s: the variants of the race" % name, [variants(g, i) for i in range(P.ITEMS_N)], [[100 - share, share]] * P.ITEMS_N)
            seen, special = draws(g, 25)
            print("      %d items drawn, %d special" % (seen, special), flush=True)
            check("%s: the karts draw items, special ones: %s" % (name, bool(share)), (seen >= 10, special > 0), (True, bool(share)))
            g.shot(os.path.join(out, "items_%d.png" % share))
        finally:
            g.kill()


def cell_case():
    """Every item: the cell "Spezial" 100 %, and two own variants, the second without a share."""
    cells = list(P.item_std_values())
    for i in range(P.ITEMS_N):
        cells[P.ITEM_CELLS.index((P.ITEM_COL_SPECIAL, i))] = 100
    block = bytearray(P.VAR_BLOCK)
    for i in range(P.ITEMS_N):
        block[P.VAR_ITEM * i] = 2
        for s, k in enumerate(P.var_cells(i)):
            if k < len(P.ITEM_CELLS):
                struct.pack_into("<H", block, P.VAR_ITEM * i + 2 + 2 + 2 * s, cells[k])
        block[P.VAR_ITEM * i + 3] = P.VAR_LOOK_SPECIAL
    return cells, block


def test_cell(out):
    cells, block = cell_case()
    own = bytearray(block)
    for i in range(P.ITEMS_N):
        own[P.VAR_ITEM * i + 2] = 50                       # the second variant: 50 %
    locked = P.TOUR_DONE_ALL & ~(1 << P.TOUR_VARS)
    for name, args, shares in (("the cells hidden by own variants", dict(items=cells, block=block), [100, 0]),
                               ("the cells without variants", dict(items=cells), [0, 100]),
                               ("own variants, not open", dict(block=own, done=locked), [100, 0]),
                               ("own variants, open", dict(block=own), [50, 50])):
        g = game()
        try:
            code = Code(g)
            settings(g, peritem=1, karts=50, respawn=10, **args)
            custom = code_custom_items(g, code)
            check("%s: own settings: %s" % (name, shares[1] > 0), custom, shares[1] > 0)
            settings(g, peritem=1, karts=50, respawn=10, **args)
            race(g)
            check("%s: the shares of the race" % name, [variants(g, i) for i in range(P.ITEMS_N)], [shares] * P.ITEMS_N)
            seen, special = draws(g, 25)
            print("      %d items drawn, %d special" % (seen, special), flush=True)
            check("%s: special ones: %s" % (name, shares[1] > 0), (seen >= 10, special > 0), (True, shares[1] > 0))
        finally:
            g.kill()


def code_custom_items(g, code):
    """ch_custom of the items alone (7 karts, 3 s)."""
    put(g, KARTS_VALUE=7, ITEM_RESPAWN_VALUE=30)
    return code.custom()


def improved(n, karts):
    """How many of the computer karts the row "Verbesserte Gegner" improves: above six, the slots repeat."""
    return sum(bool(model.opp_smart(k, 1, n)) for k in range(1, karts + 1))


ALL = dict(karts=20, tempo=150, new=4, startpos=1, char_tempo=[50] * CHARS, sizes=[150] * (CHARS + 1), respawn=10, special=100, resets=(20, 10, 10), laps=5, routes=1, size_all=50, items_all=(200, 50, 400))


def test_tour(out):
    for step in range(0, P.TOUR_STEPS + 1):
        for perchar in ((0, 1) if step in (1, 2) else (1,) if step in (3, 5) else (0,)):
            g = game()
            try:
                code = Code(g)
                settings(g, step=step, done=0, perchar=perchar, peritem=1, **ALL)
                on = perchar and step >= P.TOUR_CHARS
                what = "step %d%s" % (step, ", Pro Fahrer on" if perchar else "")
                check("%s: own settings" % what, code.custom(), step >= P.TOUR_OPP)
                cars = race(g)
                check("%s: the karts" % what, km(g, "km_n")[0], 20 if step >= P.TOUR_KARTS else 7)
                want = 50 if on else 150 if step >= P.TOUR_OPP else P.OPP_CLASS_TEMPO[2]
                check("%s: the tempo" % what, sorted({code.tempo(c) for c in cars[1:]}), [want])
                check("%s: improved karts" % what, sum(code.smart(c) for c in cars[1:]), 0 if on or step < P.TOUR_OPP else improved(4, len(cars) - 1))
                check("%s: sizes" % what, (km(g, "km_szon")[0], sorted(set(km(g, "km_size", "<%dB" % len(cars))))),
                      (int(step >= P.TOUR_CHARS), [150 if on else 50 if step >= P.TOUR_CHARS else 100]))      # "Fahrer", else "Größe" of "Gegner"
                check("%s: new boxes after" % what, km(g, "km_respawn", "<f")[0], 1.0 if step >= P.TOUR_ITEMS else 3.0)
                check("%s: Pro Item" % what, km(g, "km_peritem")[0], int(step >= P.TOUR_PERITEM))
                check("%s: the share of special ones" % what, variants(g, 0)[1], 100 if step == P.TOUR_ITEMS else 0)
                check("%s: the strengths of a Wurfloch" % what, strengths(g, 4), [P.item_std_values()[k] for k in P.var_cells(4)])
                check("%s: the resets" % what, km(g, "km_reset", "<3f"), (2.0, 1.0, 1.0) if step >= P.TOUR_CHARS else (-1.0, 0.0, 0.0))
                check("%s: the laps" % what, km(g, "km_lap0")[0], P.LAPS_STD - 5 if step >= P.TOUR_CHARS else 0)
                got = [v(g, off(n)) for n in ("KARTS_VALUE", "OPP_VALUE", "NEW_VALUE", "STARTPOS_VALUE", "PERCHAR_VALUE",
                                                     "ITEM_RESPAWN_VALUE", "ITEM_SPECIAL_VALUE", "ITEM_PERITEM_VALUE", "RESET_VALUES", "LAPS_VALUE", "ROUTES_VALUE", "SIZE_ALL_VALUE", *ALL3)]
                check("%s: the save keeps every value" % what, got, [20, 150, 4, 1, perchar, 10, 100, 1, 20, 5, 1, 50, 200, 50, 400])
                g.shot(os.path.join(out, "tour_%d_%d.png" % (step, perchar)))
            finally:
                g.kill()


def list_cases():
    """name, settings, own settings?"""
    cells, block = cell_case()
    return (("tempo", dict(perchar=1, chars_preset=P.CHARS_STD, tempo=200), False),
            ("improved", dict(perchar=1, chars_preset=P.CHARS_STD, new=6), False),
            ("tempo_items", dict(perchar=1, chars_preset=P.CHARS_STD, tempo=-50, peritem=1, special=100), False),
            ("tempo_shown", dict(tempo=200), True),
            ("size_shown", dict(size_all=50), True),
            ("size_hidden", dict(perchar=1, chars_preset=P.CHARS_STD, size_all=50), False),
            ("tempo_karts", dict(perchar=1, chars_preset=P.CHARS_STD, tempo=200, karts=20), True),
            ("special", dict(peritem=1, special=100), False),
            ("special_shown", dict(special=100), True),
            *(("strength%d" % k, dict(items_all=tuple(125 if i == k else 100 for i in range(3))), True) for k in range(3)),
            ("strength_hidden", dict(peritem=1, items_all=(0, 400, 200)), False),
            ("cell", dict(peritem=1, items=cells, block=block), False),
            ("cell_shown", dict(peritem=1, items=cells), True),
            ("tour0", dict(ALL, step=0, done=0, perchar=1, peritem=1), False),
            ("tour1", dict(ALL, step=1, done=0, tempo=STD, perchar=1, peritem=1), False),
            ("tour2", dict(ALL, step=2, done=0, tempo=STD, karts=7, perchar=1, peritem=1), False))


def test_lists(out):
    g = game()
    try:
        code = Code(g)
        for k, (name, args, custom) in enumerate(list_cases()):
            cls = (0, 2, 4)[k % 3]
            settings(g, **args)
            check("%s: ch_custom" % name, code.custom(), custom)
            C.set_i32(g, 0x10, cls)
            g.page(C.PAGE_CHAMP)
            time.sleep(0.5)
            line = S.texts(g)[P.CHAMP_ITEM_ERW + 1]
            grey = [S.clean(S.lines()[t]) for t in (P.TXT_ERW_NONE, P.TXT_ERW_NO_COUNT)]
            print("      %s: %r" % (name, line), flush=True)
            if args.get("step") != 0:                       # (before the first win there is no button)
                check("%s: the line: %s" % (name, "the settings" if custom else "a grey one"), (line != "", line.split("<br>")[-1] in grey), (True, not custom))
                if name in ("tempo", "special", "tempo_items", "improved"):
                    check("%s: 'Keine eigenen Einstellungen'" % name, line, grey[0])
            g.shot(os.path.join(out, "line_%s.png" % name))
            # the page of a race's result
            g.page(0)
            time.sleep(0.2)
            C.trophy_page(g, cls, 2, 5, 0x3F)
            settings(g, **args)
            before = {i: C.entry_at(g, i) for i in range(60)}     # (the variants of the items lie in entries 6..8)
            g.write(g.gp + 0x1C4, struct.pack("<f", 300.0 + k))
            C.set_i32(g, 0x1E0, 60 + k)
            st = C.menu_select(g, 0)
            check("%s: the name page" % name, st, 0x13)
            C.set_menu_name(g, "Hid%d" % k)
            C.menu_select(g, 0, tries=1)
            want = P.champ_index(cls, 2, custom)
            check("%s: into the list %s" % (name, "of own settings" if custom else "of the game's race"),
                  [i for i in range(60) if C.entry_at(g, i) != before[i]], [want])
            check("%s: ... with its name" % name, ("Hid%d" % k) in C.entry_at(g, want)[2], True)
            g.page(0x10)
            time.sleep(0.5)
            text = " | ".join(S.texts(g))
            check("%s: the result page" % name, ("eigene Einstellungen" in text or "custom settings" in text), custom)
            g.shot(os.path.join(out, "result_%s.png" % name))
            g.page(0)
            time.sleep(0.2)
    finally:
        g.kill()
        C.restore()


def test_win(out):
    """With "Alles freigeschaltet" every row can be there in the first steps too."""
    g = game()
    try:
        for name, step, args, want in (
                ("Tempo and improved behind Pro Fahrer", P.TOUR_OPP, dict(tempo=200, new=6, perchar=1), 0),
                ("Tempo", P.TOUR_OPP, dict(tempo=200), 1), ("improved", P.TOUR_OPP, dict(new=1), 1),
                ("Spezial-Items behind Pro Item", P.TOUR_ITEMS, dict(special=100, peritem=1), 0),
                ("Neue Box with Pro Item", P.TOUR_ITEMS, dict(respawn=10, special=100, peritem=1), 1),
                ("Größe, Treffer, Dauer, not open", P.TOUR_ITEMS, dict(items_all=(200, 200, 200)), 0),
                ("Spezial-Items", P.TOUR_ITEMS, dict(special=100), 1)):
            settings(g, step=step, done=0, **args)
            put(g, UNLOCK_MARK=P.UNLOCK_MAGIC)
            g.write(P.RT_TROPHY, struct.pack("<i", 0))
            C.trophy_page(g, 2, 2, 5, 0x3F)
            check("a win with %s: steps further" % name, v(g, P.TOUR_STEP) - step, want)
            put(g, UNLOCK_MARK=0)
            g.page(0)
            time.sleep(0.2)
    finally:
        g.kill()
        C.restore()


def test_tabs(out):
    g = game()
    area = lambda: (g.read(g.gp + P.CHARS_MARK, 0xB4), g.read(g.gp + P.ITEMS_MARK, 0xB4), g.read(g.gp + P.var_block(0), P.VAR_BLOCK))
    try:
        for step, page, tab, hidden in ((1, P.PAGE_OPP, P.TAB_OPP, ("KARTS_VALUE", "STARTPOS_VALUE", "PERCHAR_VALUE", "ROUTES_VALUE", "SIZE_ALL_VALUE")),
                                        (2, P.PAGE_OPP, P.TAB_OPP, ("PERCHAR_VALUE", "SIZE_ALL_VALUE")), (4, P.PAGE_ITEMS, P.TAB_ITEMS, ("ITEM_PERITEM_VALUE", *ALL3))):
            for button in (P.TAB_RANDOM, P.TAB_STD):
                what = "step %d, %s" % (step, "Zufall" if button == P.TAB_RANDOM else "Standardwerte")
                settings(g, step=step, done=0, perchar=1, peritem=1, **ALL)           # own values behind a switch that is on, but not open
                g.page(page)
                time.sleep(0.4)
                keep = [v(g, off(n)) for n in hidden]
                chars, items, block = area()
                E.press(g, "select", P.TAB_ITEM0[page] + button)
                time.sleep(0.3)
                check("%s: no question" % what, g.menu_state(), page)
                check("%s: the hidden rows keep their values" % what, [v(g, off(n)) for n in hidden], keep)
                now = area()
                check("%s: ... 'Fahrer' too" % what, now[0] == chars, True)
                cells = P.ITEM_CELL_VALUES - P.ITEMS_MARK
                check("%s: ... the values per item too" % what, (now[1][cells:], now[2]) == (items[cells:], block), True)
                if button == P.TAB_STD:
                    shown = {P.TAB_OPP: ("OPP_VALUE", "NEW_VALUE"), P.TAB_ITEMS: ("ITEM_RESPAWN_VALUE", "ITEM_SPECIAL_VALUE")}[tab]
                    check("%s: the rows that are there have the game's" % what, [v(g, off(n)) for n in shown],
                          [STD, 0] if tab == P.TAB_OPP else [P.RESPAWN_STD, 0])
                if button == P.TAB_STD:
                    g.shot(os.path.join(out, "tabs_%d.png" % step))
                g.page(0)
                time.sleep(0.2)
        # "Pro Fahrer" and "Pro Item" on and open: "Zufall" leaves what they hide, "Standardwerte" switches them off
        for page, rows, switch, std in ((P.PAGE_OPP, ("OPP_VALUE", "NEW_VALUE"), "PERCHAR_VALUE", [STD, 0]), (P.PAGE_ITEMS, ("ITEM_SPECIAL_VALUE", *ALL3), "ITEM_PERITEM_VALUE", [0, 100, 100, 100])):
            settings(g, perchar=1, peritem=1, chars_preset=2, itml=2, tempo=150, new=4, special=70)
            g.page(page)
            time.sleep(0.4)
            keep = [v(g, off(n)) for n in rows]
            for _ in range(5):
                E.press(g, "select", P.TAB_ITEM0[page] + P.TAB_RANDOM)
                time.sleep(0.2)
            check("%s: 'Zufall' leaves the hidden rows" % switch, ([v(g, off(n)) for n in rows], v(g, getattr(P, switch))), (keep, 1))
            E.press(g, "select", P.TAB_ITEM0[page] + P.TAB_STD)
            time.sleep(0.3)
            check("%s: 'Standardwerte': off, the rows back with the game's values" % switch,
                  ([v(g, off(n)) for n in rows], v(g, getattr(P, switch))), (std, 0))
            # off again by hand: a hidden value is back
            settings(g, perchar=1, peritem=1, chars_preset=2, itml=2, tempo=150, new=4, special=70)
            put(g, **{switch: 0})
            g.page(0)
            time.sleep(0.2)
            g.page(page)
            time.sleep(0.4)
            text = " | ".join(S.texts(g))
            check("%s off: the row shows its value again" % switch, ("150 %" if page == P.PAGE_OPP else "70 %") in text, True)
            g.page(0)
            time.sleep(0.2)
    finally:
        g.kill()
        C.restore()


def test_fuzz(out):
    rnd = random.Random(int(os.environ.get("SEED", "1")))
    g = game()
    std = list(P.item_std_values())
    try:
        code = Code(g)
        own = grey = 0
        for r in range(int(os.environ.get("ROUNDS", "60"))):
            some = lambda values, p=0.4: rnd.choice(values) if rnd.random() < p else None
            chars = rnd.choice((P.CHARS_STD, P.CHARS_STD, rnd.randrange(1, len(P.CHAR_PRESETS) + 1), 0))
            val = list(P.char_preset_values(chars or P.CHARS_STD))
            if not chars:
                k = rnd.randrange(len(val))
                val[k] = rnd.choice(P.TEMPO_STEPS[1:]) if k < 7 else 1 - val[k] if k < 21 else 150
            itml = rnd.choice((P.ITEMS_STD, P.ITEMS_STD, rnd.randrange(1, len(P.ITEM_PRESETS) + 1), 0))
            cells = list(P.item_preset_values(itml or P.ITEMS_STD))
            block = bytearray(P.item_preset_block(itml or P.ITEMS_STD))
            if not itml:
                i = rnd.randrange(P.ITEMS_N)
                if rnd.random() < 0.6:
                    cells, b2 = model.var_save(cells, bytes(block), i, [(100 - rnd.choice((0, 50)), P.VAR_LOOK_STD, tuple(std[k] if k < len(std) else 0 for k in P.var_cells(i)))]
                                               + [(rnd.choice((0, 50)), P.VAR_NEW_LOOKS[1], tuple(std[k] if k < len(std) else 0 for k in P.var_cells(i)))])
                    cells, block = list(cells), bytearray(b2)
                if rnd.random() < 0.5:
                    cells[P.ITEM_CELLS.index((P.ITEM_COL_SPECIAL, i))] = 40
            step = rnd.choice((1, 2, 3, 4, 5, 6, 6, 6))
            done = P.TOUR_DONE_ALL if step == 6 and rnd.random() < 0.8 else 0
            settings(g, step=step, done=done, items=cells, block=bytes(block), itml=itml, peritem=rnd.randrange(2), special=some((10, 100)) or 0,
                     respawn=some((10, 45), 0.15) or 30, resets=(20, 0, 0) if rnd.random() < 0.1 else P.RESET_DEFAULTS, laps=some((1, 2, 4, 5), 0.1) or 3, karts=some((3, 20, P.KARTS_RANDOM), 0.15) or 7,
                     tempo=some((-50, 100, 200)) or STD, new=some((1, 6)) or 0, items_all=tuple(rnd.choice((0, 50, 400)) if rnd.random() < 0.1 else 100 for _ in range(3)), startpos=rnd.randrange(2), perchar=rnd.randrange(2), chars_preset=chars)
            many(g, P.CHAR_TEMPO_VALUES, val)
            want = E.custom(g, step)
            check("round %d: ch_custom" % r, code.custom(), want)
            g.page(C.PAGE_CHAMP)
            time.sleep(0.25)
            line = S.texts(g)[P.CHAMP_ITEM_ERW + 1]
            check("round %d: %r" % (r, line), line, E.champ_line(g, None, step))
            last = line.split("<br>")[-1] in [S.clean(S.lines()[t]) for t in (P.TXT_ERW_NONE, P.TXT_ERW_NO_COUNT)]
            check("round %d: own settings have a line, other ones the grey one" % r, (line != "", last), (True, not want))
            own, grey = own + want, grey + (not want)
            g.page(0)
        print("      %d with own settings, %d without" % (own, grey))
    finally:
        g.kill()
        C.restore()


PARTS = ("opp", "items", "cell", "tour", "lists", "win", "tabs", "fuzz")


def main():
    build, out, parts = sys.argv[1], sys.argv[2], sys.argv[3:] or PARTS
    os.makedirs(out, exist_ok=True)
    LAB.update(F.labels(build))
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.NEW_EXE, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    stub_exe()
    for name in parts:
        print("== " + name, flush=True)
        globals()["test_" + name](out)
    print("RESULT", "ok" if not S.FAILS else "%d FAILED" % len(S.FAILS))
    return 1 if S.FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
