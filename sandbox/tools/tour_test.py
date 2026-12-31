"""The walkthrough (1.14, payload/tour.py) in a test build without keys, focus or mouse: a new player's way
through all steps (each championship won through the trophy page), the pages it shows, what each step opens
and hides, locked settings in a race, the short tuning page, old saves, "Alles freigeschaltet", the save.
Belongs in sandbox/tools/.

usage: tour_test.py <out dir> [steps] [later] [tuning] [race] [tips] [saves] [line] [old] [random] [middle] [variants]      (default: all)
  steps   a new player to step 3       later  from there to the last step
MHK2_GAME=game_en for the English pages."""
import os
import re
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break

import classtest as C   # noqa: E402
import own_slots as S   # noqa: E402
from mhk2patch import model   # noqa: E402

P = C.P
check, texts, raw, press = S.check, S.texts, S.raw, S.press
T = S.lines()
MENU_WEITER = 0


def v(g, off):
    return C.gp_i32(g, off)


def put(g, **kw):
    for name, value in kw.items():
        C.set_i32(g, getattr(P, name), value)


def state(g):
    return tuple(v(g, o) for o in (P.TOUR_STEP, P.TOUR_DONE, P.TOUR_PEND))


def fields(g, **kw):
    for name, value in kw.items():
        g.write(C.km_field(name), struct.pack("<i", value))


def save(level, mask, **kw):
    """The sandbox's save with another progress; kw: constants of the patcher (offsets) and their values."""
    C.restore(tour=False)
    path = os.path.join(C.GAME, "settings.dat")
    d = bytearray(open(path, "rb").read())
    struct.pack_into("<iI", d, 0xFD04, level, mask)
    for name, value in kw.items():
        struct.pack_into("<i", d, getattr(P, name) - 4, value)
    open(path, "wb").write(d)


def to_main(g):
    """The main menu after a race (its start clears km_tseen)."""
    fields(g, km_tseen=0)
    g.page(0)
    time.sleep(0.6)
    return g.menu_state()


def expect_page(g, n, shot=None):
    """The main menu shows page n of the walkthrough; "Weiter" leads to the main menu."""
    st = to_main(g)
    t = texts(g)
    check("page %d of the walkthrough in place of the main menu" % n, (st, t[0], t[2]) if len(t) == 3 else (st, t),
          (P.PAGE_TOUR, T[P.TXT_NEXT], T[P.TXT_TOUR_TITLE0 + n - 1]))
    if shot:
        shot("page%d" % n)
    press(g, "select", MENU_WEITER)
    check("... Weiter: the main menu", (g.menu_state(), len(texts(g)) > 3), (0, True))


def pages_left(g):
    """Show what still waits (tips), return the numbers."""
    seen = []
    while to_main(g) == P.PAGE_TOUR and len(seen) < 12:
        seen.append(v_km(g, "km_tour"))
        press(g, "back")
    return seen


def v_km(g, name):
    return struct.unpack("<i", g.read(C.km_field(name), 4))[0]


def win(g, cls, champ=2, rank=0):
    """A championship ends with player 1 at this rank (0: won); champ 2: the first one, 3: the second."""
    level, mask = v(g, C.UNLOCKED), v(g, C.MASK)
    fields(g, km_tseen=1)                                 # (trophy_page passes the main menu: no waiting page there)
    g.write(P.RT_TROPHY, struct.pack("<i", 0))            # (a race start clears it: counted once per championship)
    C.trophy_page(g, cls, champ, level, mask, rank)


def champ(g, cls, shot=None, name="champ"):
    C.set_i32(g, 0x1C, 1)
    C.set_i32(g, 0x10, cls)
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    t = texts(g)
    if shot:
        shot(name)
    goal = model.tour_goal(v(g, P.TOUR_STEP), v(g, P.TOUR_DONE), v(g, C.UNLOCKED), cls,
                           g.u32(g.gp + P.UNLOCK_MARK) == P.UNLOCK_MAGIC)
    check("the championship page: the goal of step %d" % v(g, P.TOUR_STEP), t[P.CHAMP_ITEM_ERW + 2], T[goal])
    return t


def shown(g):
    """The items that are there: (item, type) of the ones that are no label, the empty ones left out."""
    return [k for k, (ty, x) in enumerate(raw(g)) if ty and S.clean(x)]


def tour_vals(g, step, cls=1):
    """The settings step `step` opened get a changed value."""
    put(g, STD_MARK=P.STD_MAGIC)
    if step == 1:
        put(g, OPP_VALUE=105 if cls >= 3 else 5)              # faster than the class's own
    elif step == 2:
        put(g, STARTPOS_VALUE=1)
    elif step == 3:
        put(g, PERCHAR_VALUE=1)
    elif step == 4:
        put(g, ITEM_SPECIAL_VALUE=10)
    elif step == 5:
        put(g, ITEM_PERITEM_VALUE=1)


def tabs(step, tune=False):
    """The tabs and buttons that a step has (P.TAB_*)."""
    return [P.TAB_TUNE] * tune + [P.TAB_OPP] + [P.TAB_ITEMS] * (step >= P.TOUR_ITEMS) + [P.TAB_RESET] * (step >= P.TOUR_CHARS) + [P.TAB_RANDOM, P.TAB_STD]


def look_pages(g, step, shot):
    """"Erweitert", "Gegner", "Items" and the lists in this step: what is shown, how the keys go."""
    press(g, "select", P.CHAMP_ITEM_ERW)
    first = C.tab_item(g, 0)
    check("step %d: the button opens Erweitert, on the tab Gegner" % step, (g.menu_state(), C.sel(g)), (P.PAGE_OPP, first + P.TAB_OPP))
    check("step %d: its tabs and buttons" % step, [k - first for k in shown(g) if k >= first], tabs(step))
    bottom = first + P.TAB_RANDOM
    check("... up from the tab: Zurück, then the first button", (C.nav(g, "up"), C.nav(g, "up")), (P.OPP_ITEM_CHARS + 1, bottom))
    shot("opp")
    rows = [P.OPP_ITEM_ROWS.index(r) for r in P.OPP_ITEM_ROWS
            if step >= {P.ROW_KARTS: 2, P.ROW_STARTPOS: 2, P.ROW_ROUTES: 2, P.ROW_PERCHAR: P.TOUR_CHARS, P.ROW_SIZE_ALL: P.TOUR_CHARS}.get(r, 1)]
    got = [k for k in shown(g) if k < len(P.OPP_ITEM_ROWS)]
    if step >= P.TOUR_CHARS:
        check("step %d: Pro Fahrer %d" % (step, v(g, P.PERCHAR_VALUE)), P.OPP_ITEM_PERCHAR in got)
    else:
        check("step %d: the rows of Gegner" % step, got, rows)
        check("... down from the tab: the first one", C.nav(g, "down", first + P.TAB_OPP), rows[0])
        ys = [C.items(g)[k][1] for k in rows]
        check("... one below the other", (ys == sorted(ys), min(b - a for a, b in zip(ys, ys[1:])) >= 30), (True, True))
    if step >= P.TOUR_CHARS:
        on = v(g, P.PERCHAR_VALUE)
        put(g, PERCHAR_VALUE=1)
        g.page(P.PAGE_FIGL)
        time.sleep(0.6)
        look_list(g, S.List("figl"), step >= P.TOUR_CHARS_EDIT, shot)
        put(g, PERCHAR_VALUE=on)
    if step >= P.TOUR_ITEMS:
        g.page(P.PAGE_ITEMS)
        time.sleep(0.6)
        shot("items")
        got = [k for k in shown(g) if k < len(P.ITEMS_ITEM_ROWS)]
        want = [k for k, r in enumerate(P.ITEMS_ITEM_ROWS) if step >= (5 if r == P.ROW_ITEM_PERITEM else P.TOUR_EVERYTHING if r in P.ITEMS_ALL_ROWS else 0)]
        if v(g, P.ITEM_PERITEM_VALUE) and step >= 5:
            want = [k for k in want if P.ITEMS_ITEM_ROWS[k] not in (P.ROW_ITEM_SPECIAL, *P.ITEMS_ALL_ROWS)]
        check("step %d: the rows of Items" % step, got, want)
    if step >= 5:
        on = v(g, P.ITEM_PERITEM_VALUE)
        put(g, ITEM_PERITEM_VALUE=1)
        g.page(P.PAGE_ITML)
        time.sleep(0.6)
        look_list(g, S.List("itml"), step >= 6, shot)
        put(g, ITEM_PERITEM_VALUE=on)


def go(g, key, item=None):
    """One of the four keys on a page of presets: the item it leads to."""
    if key in ("up", "down"):
        return C.nav(g, key, item)
    C.press(g, key, item)
    return C.sel(g)


def look_list(g, L, full, shot):
    shot(L.kind)
    own = P.LIST_SLOTS + 1
    got = [k for k, (_, x) in enumerate(raw(g)[:own]) if S.clean(x)]      # ("(leer)" is a label)
    items = shown(g)
    check("%s: Bearbeiten and the own column %s" % (L.kind, "there" if full else "hidden"),
          (L.item_edit in items, bool(got)), (full, full))
    start = C.sel(g)
    check("... the cursor on a shown entry", start in items)
    at, seen = start, set()
    for key in ("down",) * 8 + ("right",) * 4 + ("up",) * 4 + ("left",) * 4 + ("down",) * 3:
        at = go(g, key)
        seen.add(at)
    check("... the keys reach only what is there", sorted(seen - set(items)), [])
    # every way out of the row of buttons
    for item in (L.item_random, L.item_back):
        for key in ("left", "right", "up", "down"):
            if go(g, key, item) not in items:
                check("... %s from item %d" % (key, item), C.sel(g), items)


def test_steps(out, first=0, last=3):
    save(0, 0)
    g = C.G.Game(C.NEW_EXE)

    def shot(name):
        g.shot(os.path.join(out, "step%d_%s.png" % (v(g, P.TOUR_STEP), name)))
    try:
        g.write(g.gp + P.ST["ach"], struct.pack("<II", 0, 0))
        check("a new player: no page, step 0", (to_main(g), state(g)), (0, (0, 0, 0)))
        if first:
            put(g, TOUR_STEP=first)
            walk(g, first, last, shot)
            return
        champ(g, 1, shot)
        check("step 0: no button Erweitert", P.CHAMP_ITEM_ERW in shown(g), False)
        chosen = v(g, 0x24)                                  # Meisterschaft 2, locked: its start button is grey, no focus
        check("... the keys on a locked one: championship, back", (chosen, [C.nav(g, "down") for _ in range(2)]), (3, [P.CHAMP_ITEM_BACK, 0]))
        C.set_i32(g, 0x24, 2)
        time.sleep(0.4)
        check("... on an open one: championship, start, back", [C.nav(g, "down") for _ in range(3)], [P.CHAMP_ITEM_START, P.CHAMP_ITEM_BACK, 0])
        C.set_i32(g, 0x24, chosen)
        win(g, 1, rank=1)
        check("second place: nothing", state(g)[0], 0)
        win(g, 1)
        check("the first win: step 1, its page waits", (state(g)[0], state(g)[2] & 0x7E), (1, 2))
        expect_page(g, 1, shot)
        walk(g, 1, last, shot)
        check("the tip on the way: the first achievement", pages_left(g), [P.TOUR_TIP_ACH])
        check("nothing waits any more", (to_main(g), state(g)[2]), (0, 0))
    finally:
        g.kill()
        C.restore()


def test_later(out):
    test_steps(out, 2, P.TOUR_STEPS)                      # (from 2: the win opens "Pro Fahrer" with its preset)


def walk(g, first, last, shot):
    """From step `first` to `last`: the pages of each step, the wins that open the next one."""
    for step in range(first, last + 1):
        champ(g, 1, shot)
        check("step %d: the button Erweitert" % step, P.CHAMP_ITEM_ERW in shown(g))
        look_pages(g, step, shot)
        if step == last:
            break
        if step in (P.TOUR_CHARS, P.TOUR_PERITEM):                                    # off until the player switches it on
            off, pre = ((P.PERCHAR_VALUE, P.CHARS_PRESET_VALUE), (P.ITEM_PERITEM_VALUE, P.ITEM_PRESET_VALUE))[step != P.TOUR_CHARS]
            check("step %d: off, with a preset that shows what it does" % step, (v(g, off), v(g, pre)),
                  (0, P.CHARS_EQUAL if step == P.TOUR_CHARS else P.ITEMS_EQUAL))
        win(g, 1)
        check("step %d: a win without a change: nothing" % step, state(g)[0], step)
        if step == 1:                                         # "Tempo" has to be faster than the class's own
            for cls, tempo in ((1, 0), (1, -20), (3, 50), (4, 80)):
                put(g, STD_MARK=P.STD_MAGIC, OPP_VALUE=tempo)
                win(g, cls)
                check("... Tempo %d %% in class %d is not faster: nothing" % (tempo, cls), (state(g)[0], model.tour_faster(tempo, cls)),
                      (1, False))
            put(g, OPP_VALUE=P.OPP_STANDARD, NEW_VALUE=2)
            win(g, 4)
            check("... Verbesserte Fahrer count too", state(g)[0], 2)
            put(g, NEW_VALUE=0, TOUR_STEP=1, TOUR_PEND=v(g, P.TOUR_PEND) & ~(1 << P.TOUR_KARTS))      # (the tips stay)
        if step == 2:
            put(g, ROUTES_VALUE=1)
            win(g, 1)
            check("... Abkürzungen counts too", state(g)[0], 3)
            put(g, ROUTES_VALUE=0, TOUR_STEP=2, TOUR_PEND=v(g, P.TOUR_PEND) & ~(1 << P.TOUR_CHARS))
        tour_vals(g, step)
        win(g, 1, rank=2)
        check("step %d: changed, but third: nothing" % step, state(g)[0], step)
        win(g, 1)
        check("step %d: a win with a change: the next step" % step, state(g)[0], step + 1)
        expect_page(g, step + 1, shot)


def tune_steps(g):
    """(the second step, the third step) of the tuning class, as the save has them."""
    done = state(g)[1]
    return done >> P.TOUR_TUNE_MORE & 1, done >> P.TOUR_TUNE_ALL & 1


def middle_step(g, shot, preset):
    """The second step of the tuning class: every built-in preset, "Bearbeiten" with two rows, nothing to save. Ends
    with "Übersetzung" and "Motorkraft" changed."""
    tune = lambda: [v(g, P.TUNE_VALUES + 4 * k) for k in range(8)]
    builtin = [k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p < len(P.TUNE_PRESETS)]
    buttons = [P.PICK_ITEM_EDIT, P.PICK_ITEM_NEXT, P.PICK_ITEM_BACK, P.PICK_ITEM_RANDOM]
    check("the goal of the second step", champ(g, 5, shot, "mid_champ")[P.CHAMP_ITEM_ERW + 2], T[P.TXT_TOUR_GOAL_TUNE + 1])
    g.page(P.PAGE_TUNING)
    time.sleep(0.6)
    shot("mid")
    check("the page: every built-in preset, the four buttons, no own column", (shown(g), texts(g)[P.PICK_ITEM_HEADS]),
          (builtin + buttons, ""))
    check("... its line Am Limit is there", "km/h" in texts(g)[P.PICK_ITEM_LIMIT] and "<br>" in texts(g)[P.PICK_ITEM_LIMIT])
    def key(way):
        (C.nav if way in ("up", "down") else press)(g, way)
        return C.sel(g)
    reached = {C.sel(g)}
    for way in ["down"] * 12 + ["right"] * 5 + ["up"] * 10 + ["left"] * 8:
        reached.add(key(way))
    check("... the keys reach only what is there", reached - set(shown(g)), set())
    check("... in every column", {P.PICK_ENTRIES[k][1] for k in reached if k < P.PICK_N}, {1, 2, 3})
    seen = set()
    for _ in range(10):
        press(g, "select", P.PICK_ITEM_RANDOM)
        seen.add(preset())
    check("Zufall: also the other built-in presets", (None in seen, bool(seen - set(P.TOUR_PRESETS))), (False, True))
    rocket = next(k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p == P.PRESET_F1)
    press(g, "select", rocket)
    base = tune()
    check("Formel 1 chosen", preset(), P.PRESET_F1)
    press(g, "select", P.PICK_ITEM_EDIT)
    shot("mid_edit")
    check("Bearbeiten: two rows, Zurücksetzen, Zurück", (g.menu_state(), shown(g)), (P.PAGE_KART, [0, 1, P.EDIT_ITEM_RESET, P.EDIT_ITEM_BACK]))
    names = P.TUNE_LIMIT_ITEM["kart"] + 2
    check("... the names of the rows", [bool(re.sub("<[^>]*>", "", x)) for x in texts(g)[names:names + 8]], [True] * 2 + [False] * 6)
    check("... the line Am Limit", "km/h" in texts(g)[P.TUNE_LIMIT_ITEM["kart"]])
    check("... the keys", [C.nav(g, "down") for _ in range(3)], [1, P.EDIT_ITEM_BACK, 0])
    press(g, "left", 0)
    press(g, "left", 1)
    press(g, "left", 1)
    mine = tune()
    check("two values changed, the other six stay", (mine[0] != base[0], mine[1] != base[1], mine[2:]), (True, True, base[2:]))
    shot("mid_edit_changed")
    press(g, "select", P.EDIT_ITEM_RESET)
    check("Zurücksetzen: Formel 1 again", tune(), base)
    if g.menu_state() != P.PAGE_KART:
        g.page(P.PAGE_KART)
        time.sleep(0.4)
    press(g, "left", 0)
    press(g, "left", 1)
    mine = tune()
    press(g, "select", P.EDIT_ITEM_BACK)
    shot("mid_changed")
    check("Zurück: the page with Geändert, the cursor on it; the values stay, the page does not open",
          (shown(g), C.sel(g), tune(), tune_steps(g)), ([P.OWN_SLOTS] + builtin + buttons, P.OWN_SLOTS, mine, (1, 0)))
    reached = {key(way) for way in ["right"] * 4 + ["left"] * 5 + ["down"] * 3 + ["up"] * 3}
    check("... the keys reach only what is there", reached - set(shown(g)), set())
    g.page(0)
    time.sleep(0.4)
    champ(g, 5, shot, "mid_champ_changed")
    g.page(P.PAGE_TUNING)
    time.sleep(0.5)
    check("another visit: the same", (tune(), tune_steps(g)), (mine, (1, 0)))


def test_middle(out):
    """The second step of the tuning class in a save: the values stay over a restart; what opens the whole page at
    once (an own preset, other rows changed: only "Alles freigeschaltet" gives those); old saves; an own slot stays
    hidden."""
    base = dict(P.TUNE_PRESETS)["Formel 1"]
    mine = (base[0] - 50, base[1] - 50) + tuple(base[2:])
    path = os.path.join(C.GAME, "settings.dat")
    more, whole = 1 << P.TOUR_TUNE_MORE, 1 << P.TOUR_TUNE_ALL
    tips = 1 << P.TOUR_TUNE | 1 << P.TOUR_TIP_ACH | 1 << P.TOUR_TIP_REC
    slot = struct.pack("<8h", P.TUNE_PRESETS[0][1][0] + 5, *P.TUNE_PRESETS[0][1][1:])   # (its other six: 50 cc)

    def start(done, values, last=P.PRESET_F1, own=False):
        save(5, 0x3F, TOUR_MARK=P.TOUR_MAGIC, TOUR_STEP=6, TOUR_DONE=done | tips, TOUR_PEND=0, TUNE_LAST=last,
             TUNE_MARK=P.TUNE_MAGIC, VALUES8_MARK=P.VALUES8_MAGIC, OWN_MARK=P.OWN_MAGIC)
        d = bytearray(open(path, "rb").read())
        struct.pack_into("<8i", d, P.TUNE_VALUES - 4, *values)
        d[P.OWN_BASE - 4:P.OWN_MARK - 4] = bytes(P.OWN_MARK - P.OWN_BASE)
        if own:
            d[P.OWN_BASE - 4:P.OWN_BASE - 4 + 16] = slot
        T_write(path, d)
        g = C.G.Game(C.NEW_EXE)
        C.set_i32(g, 0x10, 5)
        g.page(P.PAGE_TUNING)
        time.sleep(0.7)
        return g
    tune = lambda g: tuple(v(g, P.TUNE_VALUES + 4 * k) for k in range(8))
    changed = tuple(base[:7]) + (base[7] + 50,)
    cases = (("edited values", more, mine, P.PRESET_F1, True, (1, 0), P.OWN_SLOTS),
             ("a built-in preset", more, tuple(base), P.PRESET_F1, True, (1, 0), None),
             ("Schwerkraft changed under Alles freigeschaltet", more, changed, P.PRESET_F1, False, (1, 1), None),
             ("an own preset", more, struct.unpack("<8h", slot), len(P.TUNE_PRESETS), True, (1, 1), None),
             ("a save of 1.14-pre98 to pre106 with the whole page", whole, mine, P.PRESET_F1, True, (0, 1), None))
    for what, done, values, last, own, want, cursor in cases:
        g = start(done, values, last, own)
        try:
            check("%s: the values stay, the steps" % what, (tune(g), tune_steps(g)), (tuple(values), want))
            rows = [k for k in shown(g) if k < P.OWN_SLOTS]
            check("... own presets on the page only in the third step", rows, [0] if own and want[1] else [])
            if cursor is not None:
                check("... the cursor on Geändert", C.sel(g), cursor)
            press(g, "select", P.PICK_ITEM_EDIT)
            check("... the rows of Bearbeiten", len([k for k in shown(g) if k < 8]), 8 if want[1] else 2)
            check("... Formel 1 and Alle Vorlagen are shown", [ach_open(k, g) for k in ("f1", "presets")], [True] * 2)
            if what == "edited values":
                g.start_time_trial(0, 0)                          # leaving the menu writes settings.dat
                time.sleep(1.0)
        finally:
            g.kill()
        if what == "edited values":
            d = open(path, "rb").read()
            check("... saved", (struct.unpack_from("<8i", d, P.TUNE_VALUES - 4), struct.unpack_from("<I", d, P.TOUR_DONE - 4)[0] & (more | whole)),
                  (mine, more))
            g = C.G.Game(C.NEW_EXE)
            try:
                C.set_i32(g, 0x10, 5)
                g.page(P.PAGE_TUNING)
                time.sleep(0.6)
                check("... the same after a restart", (tune(g), tune_steps(g)), (mine, (1, 0)))
            finally:
                g.kill()
    C.restore()


def ach_open(key, g):
    """Is the step of this achievement open in the save (model.tour_open)?"""
    step, done, _ = state(g)
    return model.tour_open(P.ACH_NEED[key], step, done, v(g, C.UNLOCKED))


def T_write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def test_tuning(out):
    """The tuning class of a player who just unlocked it: its page, the short tuning page, the way to the whole one."""
    save(4, 0x0F)
    g = C.G.Game(C.NEW_EXE)
    shot = lambda n: g.shot(os.path.join(out, "tuning_%s.png" % n))
    try:
        g.write(g.gp + P.ST["ach"], struct.pack("<II", 0, 0))
        pages_left(g)
        check("a save with championships won starts at step 1", state(g)[0], 1)
        win(g, 4, champ=3)
        shot("trophy")
        check("Meisterschaft 2 in 250 cc: the message", any(T[P.TXT_TUNING_UNLOCKED] in x for x in texts(g)), True)
        expect_page(g, P.TOUR_TUNE, shot)
        pages_left(g)
        C.set_i32(g, 0x10, 5)
        g.page(P.PAGE_TUNING)
        time.sleep(0.8)
        shot("first")
        rows = [C.pick_item(T[P.preset_text_id(p)]) for p in P.TOUR_PRESETS]
        want = sorted(rows + [P.PICK_ITEM_RANDOM, P.PICK_ITEM_NEXT, P.PICK_ITEM_BACK])
        check("the short page: five presets, Zufall, Weiter, Zurück; the cursor on Weiter", (shown(g), C.sel(g)), (want, P.PICK_ITEM_NEXT))
        preset = lambda: next((n for n, (_, p) in enumerate(P.TUNE_PRESETS)
                               if tuple(p) == tuple(v(g, P.TUNE_VALUES + 4 * k) for k in range(8))), None)
        check("300 cc is chosen", preset(), P.TOUR_PRESETS[0])
        check("... its sentence", texts(g)[P.PICK_ITEM_VALUES], T[P.TXT_TOUR_PICK0])
        at = C.nav(g, "down", rows[0])
        seen = [rows[0], at]
        while at in rows and len(seen) < 9:
            at = C.nav(g, "down")
            seen.append(at)
        check("the keys: down through the five, then Weiter", seen, rows + [P.PICK_ITEM_NEXT])
        for k, item in enumerate(rows):
            S.select(g, item)
            time.sleep(0.3)
            check("the sentence of %s" % T[P.preset_text_id(P.TOUR_PRESETS[k])], texts(g)[P.PICK_ITEM_VALUES], T[P.TXT_TOUR_PICK0 + k])
            shot("pick%d" % k)
        seen = set()
        for _ in range(8):
            before = preset()
            press(g, "select", P.PICK_ITEM_RANDOM)
            seen.add(preset())
            check("Zufall: another one of the five", (preset() in P.TOUR_PRESETS, preset() != before), (True, True))
        check("... different draws", len(seen) >= 3)
        press(g, "select", rows[3])
        check("a preset chosen", (preset(), C.sel(g)), (P.TOUR_PRESETS[3], P.PICK_ITEM_NEXT))
        g.page(P.PAGE_TUNING)
        time.sleep(0.6)
        check("the page again: the preset stays, the cursor on it", (preset(), C.sel(g)), (P.TOUR_PRESETS[3], rows[3]))
        champ(g, 5, shot)
        press(g, "select", P.CHAMP_ITEM_ERW)
        shot("erw")
        first = C.tab_item(g, 0)
        check("Erweitert: the tabs Tuning and Gegner, no Items yet", [k - first for k in shown(g) if k >= first], tabs(1, tune=True))
        press(g, "select", first + P.TAB_TUNE)
        first = C.tab_item(g, 0)
        check("the tab Tuning: Zufall and Standardwerte", [k - first for k in shown(g) if k >= first], [P.TAB_TUNE, P.TAB_OPP, P.TAB_RANDOM, P.TAB_STD])
        press(g, "select", first + P.TAB_STD)
        if g.menu_state() == P.PAGE_CONF:
            press(g, "select", P.CONF_ITEM_YES)
        check("Standardwerte: 300 cc, not 250 cc", preset(), P.TOUR_PRESETS[0])
        C.set_i32(g, P.TUNE_VALUES + 4, 425)                      # values of no preset: they do not count
        win(g, 5)
        check("a win with other values: still the short page", tune_steps(g), (0, 0))
        C.set_i32(g, P.TUNE_VALUES + 4, P.TUNE_PRESETS[P.TOUR_PRESETS[0]][1][1])
        win(g, 5, rank=1)
        check("second place with a preset: nothing", tune_steps(g), (0, 0))
        win(g, 5)
        check("a win with a preset: the second step", tune_steps(g), (1, 0))
        expect_page(g, P.TOUR_TUNE_MORE, shot)
        middle_step(g, shot, preset)
        win(g, 5)
        check("a win with a changed value: the whole page opens", tune_steps(g), (1, 1))
        expect_page(g, P.TOUR_TUNE_ALL, shot)
        C.set_i32(g, 0x10, 5)
        g.page(P.PAGE_TUNING)
        time.sleep(0.6)
        shot("whole")
        check("every preset, Bearbeiten", (P.PICK_ITEM_EDIT in shown(g), len(shown(g)) > 20), (True, True))
        press(g, "select", P.PICK_ITEM_EDIT)
        shot("whole_edit")
        check("Bearbeiten: the %d rows, Speichern, Zurücksetzen, Zurück" % P.EDIT_ROWS, shown(g),
              list(range(P.EDIT_ROWS)) + [P.EDIT_ITEM_SAVE, P.EDIT_ITEM_RESET, P.EDIT_ITEM_BACK])
        check("the goal of the tuning class is gone", champ(g, 5)[P.CHAMP_ITEM_ERW + 2], T[P.TXT_TOUR_GOAL0 + state(g)[0]])
    finally:
        g.kill()
        C.restore()


def test_variants(out):
    """The last step, the variants of the items: only a win with "Pro Item" and own values opens them; a save with
    everything open from before them (TOU2) has them, with their page; one short of that has not."""
    opened = lambda g: bool(state(g)[1] >> P.TOUR_VARS & 1)
    base = P.TOUR_DONE_ALL & ~(1 << P.TOUR_VARS) & ~(1 << P.TOUR_TUNE_ALL)
    save(3, 7, TOUR_MARK=P.TOUR_MAGIC, TOUR_STEP=P.TOUR_STEPS, TOUR_DONE=base, TOUR_PEND=0)
    g = C.G.Game(C.NEW_EXE)
    try:
        champ(g, 2, lambda n: g.shot(os.path.join(out, "goal_variants_%s.png" % n)))
        for what, peritem, entry, rank, want in (("a built-in preset", 1, 7, 0, False), ("Pro Item off", 0, 0, 0, False),
                                                 ("own values, second place", 1, 0, 1, False), ("own values", 1, 0, 0, True)):
            put(g, ITEM_PERITEM_VALUE=peritem, ITEM_PRESET_VALUE=entry, ITEMS3_MARK=P.ITEMS3_MAGIC, ITEMS_MARK=P.ITEMS_MAGIC)
            win(g, 2, rank=rank)
            check("%s: the variants open" % what, opened(g), want)
        expect_page(g, P.TOUR_VARS, lambda n: g.shot(os.path.join(out, n + ".png")))
    finally:
        g.kill()
    for what, step, done, want in (("everything open", 6, P.TOUR_DONE_OLD | 0x7E, True), ("the tuning class not", 6, 0x7E, False),
                                   ("step 5", 5, P.TOUR_DONE_OLD | 0x3E, False)):
        save(5, 0x3F, TOUR_MARK=P.TOUR_MAGIC2, TOUR_STEP=step, TOUR_DONE=done, TOUR_PEND=0)
        g = C.G.Game(C.NEW_EXE)
        try:
            to_main(g)
            check("a save of 1.14-pre140, %s: TOU3, the variants" % what, (g.u32(g.gp + P.TOUR_MARK), state(g)[0], opened(g)), (P.TOUR_MAGIC, step, want))
        finally:
            g.kill()
    C.restore()


def test_race(out):
    """Settings the walkthrough has not opened yet stay in the save and do not count in a championship."""
    import pause_look as PL
    vals = dict(KARTS_MARK=P.KARTS_MAGIC, KARTS_VALUE=20, STARTPOS_MARK=P.STARTPOS_MAGIC, STARTPOS_VALUE=1,
                STD_MARK=P.STD_MAGIC, OPP_VALUE=150, NEW_MARK=P.NEW_MAGIC, NEW_VALUE=4)
    for step in (0, 1, 2, 3, 4, 5):
        C.restore()
        g = C.G.Game(C.NEW_EXE)
        try:
            C.set_i32(g, 0x10, 2)
            g.page(C.PAGE_CHAMP)                                  # the markers and defaults
            time.sleep(0.6)
            put(g, ITEM_SPECIAL_VALUE=100, ITEM_RESPAWN_VALUE=10, PERCHAR_VALUE=1 if step in (1, 2, 5) else 0,
                ITEM_PERITEM_VALUE=1, **vals)
            put(g, TOUR_STEP=step, TOUR_DONE=0)
            g.page(0)
            time.sleep(0.3)
            g.start_time_trial(2, 3, mode=1)
            check("step %d: the race starts" % step, C.T.wait_racing(g), True)
            got = (v_km(g, "km_n"), v_km(g, "km_special") != 0, v_km(g, "km_peritem") != 0)
            check("step %d: karts, special items, settings per item" % step, got,
                  (20 if step >= 2 else 7, step >= P.TOUR_ITEMS, step >= 5))
            menu, _ = PL.pause(g)
            time.sleep(0.3)
            g.shot(os.path.join(out, "race_step%d.png" % step))
            line = " | ".join(C.plain(t) for _, t in PL.items(g, menu)[8:])
            print("   pause: %s" % line)
            check("step %d: the pause page's tempo" % step, "150 %" in line, 1 <= step < 5)
            check("step %d: the save keeps the values" % step, [v(g, getattr(P, n)) for n in ("KARTS_VALUE", "OPP_VALUE", "ITEM_SPECIAL_VALUE")],
                  [20, 150, 100])
        finally:
            g.kill()
    C.restore()


def test_line(out):
    """The line under "Erweitert": "Pro Fahrer" and "Pro Item" on, but not open (or off): the values of "Gegner" and
    "Items", not the name of a preset and not "Geändert" (user, 2026-12-20); with them open the preset."""
    import erw_page as E
    save(3, 7)
    g = C.G.Game(C.NEW_EXE)
    std = dict(STD_MARK=P.STD_MAGIC, OPP_VALUE=P.OPP_STANDARD, NEW_VALUE=0, KARTS_VALUE=P.KARTS_STOCK, STARTPOS_VALUE=0,
               PERCHAR_VALUE=0, CHARS_PRESET_VALUE=P.CHARS_STD, ITEM_SPECIAL_VALUE=0, ITEM_RESPAWN_VALUE=P.RESPAWN_STD,
               ITEM_PERITEM_VALUE=0, ITEM_PRESET_VALUE=P.ITEMS_STD)
    opp = dict(OPP_VALUE=120, KARTS_VALUE=20)
    all_opp = dict(OPP_VALUE=120, NEW_VALUE=3, KARTS_VALUE=50, STARTPOS_VALUE=1)
    on = dict(PERCHAR_VALUE=1, CHARS_PRESET_VALUE=0, ITEM_PERITEM_VALUE=1, ITEM_PRESET_VALUE=0)
    items = dict(ITEM_SPECIAL_VALUE=100, ITEM_RESPAWN_VALUE=5)
    try:
        champ(g, 2)
        for name, step, cls, vals in (("on_locked", 2, 2, dict(on, **opp)), ("on_locked_std", 2, 2, on),
                                      ("on_items_locked", 3, 2, dict(on, **opp)), ("on_peritem_locked", 4, 2, dict(on, **items)),
                                      ("on_open", 6, 2, dict(on, **opp)), ("off_open", 6, 2, dict(opp)),
                                      ("off_all", 6, 2, dict(all_opp, **items)), ("off_random", 6, 2, dict(KARTS_VALUE=P.KARTS_RANDOM)),
                                      ("locked_all", 2, 2, dict(all_opp)), ("tune_all", 6, 5, dict(all_opp, **items)),
                                      ("tune_locked_items", 2, 5, dict(all_opp)), ("tune_std", 6, 5, {}),
                                      ("goal_all", 4, 2, dict(all_opp, **items)),
                                      ("goal_tune_all", 4, 5, dict(all_opp, **items))):
            put(g, TOUR_STEP=step, **dict(std, **vals))
            C.set_i32(g, C.UNLOCKED, 5 if cls == 5 else 3)
            t = champ(g, cls, lambda n: g.shot(os.path.join(out, "line_%s.png" % name)))
            want = E.champ_line(g, t[P.CHAMP_ITEM_ERW + 1].split("Tuning: ")[-1].split("<br>")[0] if cls == 5 else None, step)
            check("the line, %s" % name, t[P.CHAMP_ITEM_ERW + 1], S.clean(want))
            print("      %s" % t[P.CHAMP_ITEM_ERW + 1])
    finally:
        g.kill()
        C.restore()


def test_old(out):
    """A save of 1.14-pre98 to pre105 (TOUR_MAGIC_OLD, "Items" before "Pro Fahrer"): nothing that was open is locked,
    the conversion runs once."""
    opened = {1: "opp", 2: "karts", 3: "items", 4: "chars", 5: "peritem edit", 6: "all"}         # the old order
    need = dict(opp=P.TOUR_OPP, karts=P.TOUR_KARTS, items=P.TOUR_ITEMS, chars=P.TOUR_CHARS, peritem=P.TOUR_PERITEM,
                edit=P.TOUR_CHARS_EDIT, all=P.TOUR_EVERYTHING)
    path = os.path.join(C.GAME, "settings.dat")
    for step in range(7):
        pend = 1 << step if step in (3, 4, 5) else 0
        want = model.tour_convert(step, pend)
        save(3, 7, TOUR_MARK=P.TOUR_MAGIC_OLD, TOUR_STEP=step, TOUR_DONE=1 << P.TOUR_TIP_ACH | 1 << P.TOUR_TIP_REC, TOUR_PEND=pend)
        g = C.G.Game(C.NEW_EXE)
        try:
            check("old step %d: now step %d" % (step, want[0]), (v(g, P.TOUR_STEP), g.u32(g.gp + P.TOUR_MARK)), (want[0], P.TOUR_MAGIC))
            check("... its pages", [v_km(g, "km_tour")] * (g.menu_state() == P.PAGE_TOUR) + pages_left(g),
                  [n for n in range(1, 11) if want[1] >> n & 1] + [P.TOUR_CH])     # (no challenge driven yet: their page too)
            lost = [x for n in range(1, step + 1) for x in opened[n].split() if v(g, P.TOUR_STEP) < need[x]]
            check("... nothing it had opened is locked", lost, [])
            if step == 3:
                check("... Pro Fahrer starts with Gleich schnell", v(g, P.CHARS_PRESET_VALUE), P.CHARS_EQUAL)
            g.start_time_trial(0, 0)                              # leaving the menu writes settings.dat
            time.sleep(1.0)
        finally:
            g.kill()
        d = open(path, "rb").read()
        check("... saved", struct.unpack_from("<2I", d, P.TOUR_MARK - 4), (P.TOUR_MAGIC, want[0]))
        if step in (3, 4):
            g = C.G.Game(C.NEW_EXE)
            try:
                check("... a second start changes nothing", (g.menu_state(), state(g)[0], state(g)[2]), (0, want[0], 0))
            finally:
                g.kill()
    C.restore()


def test_random(out):
    """"Zufall" and "Standardwerte" leave the tuning values alone outside the tuning class and while it is
    locked; on the short tuning page they choose among its five presets."""
    save(4, 0x1F)
    g = C.G.Game(C.NEW_EXE)
    values = lambda: g.read(g.gp + P.TUNE_VALUES, 32)
    free = lambda on: g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC if on else 0))

    def press_all(what, n=6):
        before, seen, opp = values(), set(), set()
        for item in (P.TAB_RANDOM,) * n + (P.TAB_STD,):
            g.page(P.PAGE_ERW)
            time.sleep(0.4)
            press(g, "select", C.tab_item(g, item))
            if g.menu_state() == P.PAGE_CONF:
                press(g, "select", 0)
            seen.add(values())
            opp.add(v(g, P.CHARS_PRESET_VALUE))
        check("%s: the values of Fahrer stay" % what, len(opp), 1)
        return seen == {before}, seen
    try:
        champ(g, 2)
        put(g, TOUR_STEP=6, TOUR_DONE=0)
        check("another class, tuning locked: the values stay", press_all("150 cc")[0])
        free(True)
        champ(g, 5)
        g.page(P.PAGE_TUNING)
        time.sleep(0.6)
        free(False)
        g.page(0)
        time.sleep(0.3)
        check("Alles freigeschaltet off behind the tuning class: class %d, level %d" % (v(g, 0x10), v(g, C.UNLOCKED)), v(g, C.UNLOCKED) < 5)
        C.set_i32(g, 0x10, 5)
        check("the tuning class still chosen, but locked: the values stay", press_all("locked tuning")[0])
        C.set_i32(g, C.UNLOCKED, 5)
        put(g, TOUR_DONE=0)
        champ(g, 5)
        starters = {struct.pack("<8i", *P.TUNE_PRESETS[k][1]) for k in P.TOUR_PRESETS}
        same, seen = press_all("the short tuning page", 8)
        check("the tuning class open, short page: only its five presets (%d seen)" % len(seen), (len(seen) > 1, seen <= starters), (True, True))
        put(g, TOUR_DONE=1 << P.TOUR_TUNE_MORE)
        champ(g, 5)
        builtin = {struct.pack("<8i", *p) for _, p in P.TUNE_PRESETS}
        same, seen = press_all("the second step", 10)
        check("... in the second step among all built-in ones (%d seen)" % len(seen), (bool(seen - starters), seen <= builtin), (True, True))
    finally:
        g.kill()
        C.restore()


def test_tips(out):
    """The first achievement and the first record (the counters that stats_test.py checks) bring one page each, once."""
    save(0, 0)
    g = C.G.Game(C.NEW_EXE)
    shot = lambda n: g.shot(os.path.join(out, "tips_%s.png" % n))
    try:
        g.write(g.gp + P.ST["ach"], struct.pack("<II", 0, 0))
        g.write(g.gp + P.ST["records"], struct.pack("<I", 0))
        put(g, TOUR_DONE=0, TOUR_PEND=0)
        check("no achievement, no record: no page", (to_main(g), state(g)), (0, (0, 0, 0)))
        for field, n in (("records", P.TOUR_TIP_REC), ("ach", P.TOUR_TIP_ACH)):
            g.write(g.gp + P.ST[field], struct.pack("<I", 1))
            expect_page(g, n, shot)
            check("the tip %d comes once" % n, (to_main(g), state(g)[2], bool(state(g)[1] >> n & 1)), (0, 0, True))
    finally:
        g.kill()
        C.restore()


def test_saves(out):
    """Old saves, the switch "Alles freigeschaltet", saving and loading."""
    for what, level, mask, want in (("the tuning class is open", 5, 0x3F, (P.TOUR_STEPS, P.TOUR_DONE_START | 1 << P.TOUR_CH, 0)),   # (this save has driven challenges: no page of them)
                                    ("championships won, no tuning class", 3, 0x07, (1, 1 << P.TOUR_CH, 0)),
                                    ("nothing won", 0, 0, (0, 0, 0))):
        save(level, mask, KARTS_MARK=P.KARTS_MAGIC, KARTS_VALUE=20)
        g = C.G.Game(C.NEW_EXE)
        try:
            check("a save from before: %s: the main menu, its state" % what, (to_main(g), state(g)), (0, want))
            check("... its values stay", v(g, P.KARTS_VALUE), 20)
            champ(g, 2)
            check("... the button Erweitert", P.CHAMP_ITEM_ERW in shown(g), want[0] > 0)
            if level == 5:
                C.set_i32(g, 0x10, 5)
                g.page(P.PAGE_TUNING)
                time.sleep(0.6)
                check("... the whole tuning page", P.PICK_ITEM_EDIT in shown(g))
            if level:
                continue
            # "Alles freigeschaltet": everything open, wins count, no page
            g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC))
            t = champ(g, 2, lambda n: g.shot(os.path.join(out, "free_%s.png" % n)))
            press(g, "select", P.CHAMP_ITEM_ERW)
            check("Alles freigeschaltet: every tab", [k - C.tab_item(g, 0) for k in shown(g) if k >= C.tab_item(g, 0)], tabs(6))
            win(g, 1)
            check("... a win counts, no page waits", (state(g)[0], state(g)[2], to_main(g)), (1, 0, 0))
            g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", 0))
            put(g, NEW_VALUE=1, STD_MARK=P.STD_MAGIC)
            win(g, 1)
            check("switched off: step 2, its page waits", (state(g)[0], bool(state(g)[2] & 4)), (2, True))
            g.start_time_trial(0, 0)                              # leaving the menu writes settings.dat
            time.sleep(1.0)
        finally:
            g.kill()
        if not level:
            d = open(os.path.join(C.GAME, "settings.dat"), "rb").read()
            check("settings.dat has the step", struct.unpack_from("<2I", d, P.TOUR_MARK - 4), (P.TOUR_MAGIC, 2))
            g = C.G.Game(C.NEW_EXE)
            try:
                st, km = g.menu_state(), v_km(g, "km_tour")
                check("a new start: step 2, its page first", (state(g)[0], st, km), (2, P.PAGE_TOUR, 2))
                g.shot(os.path.join(out, "start_page.png"))
            finally:
                g.kill()
    C.restore()


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[2:] or ("steps", "later", "tuning", "race", "tips", "saves", "line", "old", "random", "middle", "variants"):
        print("== " + name, flush=True)
        globals()["test_" + name](out)
    print("RESULT", "ok" if not S.FAILS else "%d FAILED" % len(S.FAILS))
    return 1 if S.FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
