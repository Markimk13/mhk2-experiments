"""No grey button takes the focus (1.14), on every page of the menu, in test builds without keys, focus or mouse of the user.
Belongs in sandbox/tools/.

usage: grey_focus.py <build dir> <out dir> [menu] [results] [race] [two] [locked]      (default: all)

The pages are those of menu_markers.py (menu, results, race, two), and more:
  locked   a new player: classes, tracks, championships, levels, the walkthrough's settings
The result page of a level ("Speichern", which turns grey): challenge_next.py, part saving.
On each page: every item that a player can select and that is grey is listed with the text beside it (KEEP says which ones may);
"up" and "down" from every item reach only items that a player can select, never a grey one, and from each of them the way out
("Zurück") can be reached (with left and right too); the mouse on each grey item, and a click on it, select nothing.
Writes <out dir>/grey.txt: every grey entry with its page and whether it takes the focus. Ends with RESULT ok or FAIL."""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("MHK2_TOOLS") or _here)
import menu_markers as M    # noqa: E402

F, C, D, G, P, T, PL = M.F, M.C, M.D, M.G, M.P, M.T, M.PL
GREY = re.compile(r"<color (\d+) (\d+) (\d+) 255>")
# grey entries that keep the focus: what the focus shows is what the player needs
OWN_TRACKS = "a locked track of an own championship: left and right choose another one"
STD_CELL = "a value of the game in a table, grey, not locked: Enter changes it"
KEEP = {("page", P.PAGE_ACH): "the achievement not earned: what to do for it",
        ("page", P.PAGE_LV): "the locked level: what opens it"}
seen, faults = {}, []


def is_grey(text):
    """The whole text is grey: no letter outside a grey colour."""
    left, grey, stack = "", False, []
    for part in re.split(r"(<[^>]*>)", text):
        if part.startswith("<color"):
            m = GREY.match(part)
            stack.append(bool(m) and len(set(m.groups())) == 1 and 96 <= int(m.group(1)) <= 200)
        elif part == "</color>" and stack:
            stack.pop()
        elif part.strip() and not part.startswith("<"):
            if not (stack and stack[-1]):
                left += part
            else:
                grey = True
    return grey and not left.strip()


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", text)).strip()


def sel(g, menu, to=None):
    if to is not None:
        g.write(menu + 0x148, struct.pack("<i", to))
        time.sleep(0.06)
    return struct.unpack("<i", g.read(menu + 0x148, 4))[0]


def nav(g, menu, key):
    g.write(C.NAV_INJ + 4 * ("up", "down").index(key), struct.pack("<f", 1.0))
    time.sleep(0.09)
    return sel(g, menu)


def spot(g, menu, n):
    begin = g.u32(menu + 0x134)
    return struct.unpack("<ff", g.read(begin + 0x54 * n + 0x24, 8))


def bad(name, text):
    faults.append("%s: %s" % (name, text))
    print("FAIL  %s: %s" % (name, text), flush=True)


def look(g, name, want, menu=None):
    menu = menu or g.menu
    state = g.u32(menu + 0x140)
    if state != want:
        bad(name, "page %02X instead of %02X" % (state, want))
        return
    its = M.stable_items(g, menu)
    first = sel(g, menu)
    can = [n for n, (t, _) in enumerate(its) if t in M.SELECTABLE]
    grey = [n for n, (_, x) in enumerate(its) if is_grey(x)]
    takes = []
    for n in grey:
        text = plain(its[n][1])
        tab = n in can and text in TAB_NAMES
        keep = KEEP.get(("page", state)) or (OWN_TRACKS if state == P.PAGE_CHAMP and its[n][0] == 3 else
                                             STD_CELL if state == P.PAGE_ITEMD and its[n][0] == 1 else None)
        seen.setdefault((state, "a tab: grey, not locked" if tab else keep if keep and n in can else text, n in can), (name, its[n][0]))
        if n in can and not tab and not keep:
            takes.append(n)
    if takes:
        bad(name, "grey and selectable: %s" % [(n, plain(its[n][1])) for n in takes])
    if first in grey and first in takes:
        bad(name, "the page opens with a grey one selected (%d)" % first)
    if first >= len(its) or first >= 0 and first not in can:
        bad(name, "the page opens with item %d selected, no button" % first)
    # (the name page has one field; PAGE_ERW is a page of the tuning class: a player of another one gets the tab "Gegner")
    if state != P.PAGE_NAME and not (state == P.PAGE_ERW and g.u32(g.gp + 0x10) != 5):
        graph = {}
        for n in can:
            graph[n] = set()
            for key in ("up", "down"):
                sel(g, menu, n)
                to = nav(g, menu, key)
                if g.u32(menu + 0x140) != state:
                    bad(name, "%s from %d left the page" % (key, n))
                    return
                now = PL.items(g, menu)                     # (some pages change their items with the selection)
                if to < 0 or to >= len(now) or now[to][0] not in M.SELECTABLE:
                    bad(name, "%s from %d leads to %d, no button" % (key, n, to))
                    continue
                graph[n].add(to)
                if len(can) > 1 and to == n and state not in SCROLL and len({round(spot(g, menu, k)[1]) for k in can}) > 1:
                    bad(name, "%s from %d stays there" % (key, n))
        outs = [n for n in can if plain(its[n][1]) in WAY_OUT]
        for out in outs[-1:]:
            reach, more = {out}, True
            while more:
                add = {n for n, to in graph.items() if to & reach} - reach
                reach |= add
                more = bool(add)
            for n in sorted(set(graph) - reach):                  # left and right move from a button too
                for key in ("left", "right") if its[n][0] == 1 else ():
                    if n not in reach:
                        sel(g, menu, n)
                        C.press(g, key)
                        if g.u32(menu + 0x140) == state and sel(g, menu) in reach:
                            reach.add(n)
            if set(graph) - reach:
                bad(name, "no way to %s from %s" % (plain(its[out][1]), sorted(set(graph) - reach)))
    # the mouse on every grey item that is no button, and a click there
    for n in grey:
        if n in can:
            continue
        x, y = spot(g, menu, n)
        for dx in (0, 12):
            g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, (400 + x + dx) * 0.86, (y + 20) * 0.88))
            time.sleep(0.09)
            if sel(g, menu) == n:
                bad(name, "the mouse selects the grey item %d" % n)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 1.0, 4.0, 4.0))
    time.sleep(0.06)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    g.write(menu + 0x150, struct.pack("<f", 1e-6))
    if first >= 0:
        sel(g, menu, first)
    print("ok    page %02X  %-44s %2d selectable, %2d grey" % (state, name, len(can), len(grey)), flush=True)


def start(g, name, item, above, field, locked, free):
    """The start button of the page shown, for a locked choice and an open one; selected while the choice changes to a locked one."""
    def types():
        return [t for t, _ in M.stable_items(g, g.menu)]

    def enter(n):
        g.write(g.menu + 0x148, struct.pack("<i", n))
        g.write(C.O.MENU_INJ + 4 * C.O.KEYS["select"], struct.pack("<f", 1.0))
        time.sleep(0.5)
        return g.menu_state(), g.init_count()
    M.put(g, field, free)
    time.sleep(0.4)
    before = g.menu_state(), g.init_count()
    sel(g, g.menu, item)
    time.sleep(0.2)
    open_ = types()[item], sel(g, g.menu)
    M.put(g, field, locked)
    time.sleep(0.4)
    now = types()[item], sel(g, g.menu)
    if open_ != (1, item):
        bad(name, "the start button of an open one: %r" % (open_,))
    if now[0] != 0 or types()[now[1]] not in M.SELECTABLE or now[1] >= item or above is not None and now[1] != above:
        bad(name, "locked while selected: %r" % (now,))
    if enter(item) != before:
        bad(name, "Enter on the locked start button does something")
    print("ok    the start button of the %s page: open %r, locked %r" % (name, open_, now))


def part_locked(g):
    """A new player's menu."""
    C.set_i32(g, C.UNLOCKED, 0)
    C.set_i32(g, P.UNLOCK_MARK, 0)
    C.set_i32(g, 0xFD0C, 0)
    for step in (P.TOUR_STEP, P.TOUR_DONE, P.TOUR_PEND):
        C.set_i32(g, step, 0)
    g.write(C.km_field("km_tseen", M.EXE), struct.pack("<i", 1))
    shots = lambda n: g.shot(os.path.join(OUT, "locked_%s.png" % n))
    for name, number in (("main menu", 0), ("game mode", P.PAGE_MODE), ("class", P.PAGE_CLASS)):
        M.page(g, "new player: " + name, number)
        shots(name.replace(" ", "_"))
    M.put(g, 0x10, 0)
    for mode in (0, 1):
        M.put(g, 0x1C, mode)
        for track in (3, 4, 7):
            M.put(g, 0x20, track)
            M.page(g, "new player: mode %d, track %d" % (mode, track), 7, 1.0)
            shots("track%d_%d" % (mode, track))
        start(g, "track", 1, 0, 0x20, 4, 3)
    M.put(g, 0x1C, 1)
    for champ in range(4):
        M.put(g, 0x24, champ)
        M.page(g, "new player: championship %d" % champ, P.PAGE_CHAMP, 1.0)
        shots("champ%d" % champ)
    for k, n in enumerate((4, 5, 6, 7)):
        M.put(g, 0x38 + 4 * k, n)
        if champ == 3:
            start(g, "championship", P.CHAMP_ITEM_START, None, 0x24, 3, 2)
    M.put(g, 0x24, 0)
    M.page(g, "new player: an own championship of locked tracks", P.PAGE_CHAMP, 1.0)
    shots("champ_own")
    for number in (P.PAGE_HS, 0x18, 3, 5):
        M.page(g, "new player: page %d" % number, number, 1.0)
    g.page(0)
    g.page(P.PAGE_MODE)
    F.press(g, P.MODE_ITEM_CH)
    M.look(g, "new player: the levels", P.PAGE_LV)
    shots("levels")


M.look = look
PARTS = dict(M.PARTS, locked=(part_locked,))
SCROLL = (P.PAGE_ACH, P.PAGE_LV, P.PAGE_CHL)       # lists: at their edge the key moves the rows, not the selection
TAB_NAMES, WAY_OUT, OUT = set(), set(), "."


def main():
    global OUT
    build, OUT = sys.argv[1:3]
    os.makedirs(OUT, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(M.TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), M.EXE, "60", "--mouse"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    keep = texts + ".bak_grey"
    shutil.copyfile(texts, keep)
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    for line in open(texts, encoding="cp1252"):
        m = re.match(r"\s*\"?(\d+)\"?[;,\t]\s*(.*)", line)
        if m:
            n, text = int(m.group(1)), plain(m.group(2).strip('"; \r\n').split('";"')[0])
            if P.TXT_TAB0 <= n < P.TXT_TAB0 + 4 or P.TXT_CH_TAB <= n < P.TXT_CH_TAB + 4:
                TAB_NAMES.add(text)
            if n == P.TXT_BACK:
                WAY_OUT.add(text)
    print("tabs %s, way out %s" % (sorted(TAB_NAMES), sorted(WAY_OUT)))
    try:
        for part in sys.argv[3:] or list(PARTS):
            for run in PARTS[part]:
                T.restore()
                with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                    for e in D.SAVED:
                        f.write(D.entry(*e))
                g = G.Game(M.EXE)
                try:
                    run(g)
                finally:
                    g.kill()
                    time.sleep(1.0)
    finally:
        shutil.copyfile(keep, texts)
        T.restore()
    with open(os.path.join(OUT, "grey_%s.txt" % "_".join(sys.argv[3:] or ["all"])), "w", encoding="utf-8") as f:
        for (state, text, on), (name, typ) in sorted(seen.items()):
            f.write("page %02X  %-6s type %d  %s   (%s)\n" % (state, "FOCUS" if on else "-", typ, text, name))
    if len(sys.argv) < 4 or "menu" in sys.argv[3:]:
        for what in KEEP.values():
            if what not in {text for _, text, on in seen if on}:
                bad("the exceptions", "not seen: " + what)
    for x in faults + M.faults:
        print("FAULT", x)
    print("RESULT", "FAIL (%d)" % len(faults + M.faults) if faults or M.faults else "ok")


if __name__ == "__main__":
    main()
