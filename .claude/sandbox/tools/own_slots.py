"""The eight own slots of the lists of "Figuren" and "Items" (#43, #41), in a test build without keys, focus
or mouse. Belongs in .claude/sandbox/tools/.

usage: own_slots.py <out dir> [figl] [itml] [mouse_figl] [mouse_itml] [look] [doc] [mig_figl:<old build dir>] [mig_itml:<old build dir>] [race]
  figl, itml  one list: save into the first free slot, the name page, rename, overwrite, delete, reset, every
              slot taken, the list with 8 slots of 15 wide characters, the keys against list_nav, the lines of
              the championship page; then the game starts again and the slots are there.
  mouse_xxxx  one list with a simulated mouse: hover and click its entries and buttons, then those of the edit page
  doc         the pictures of the docs (17, 25 to 29 in screenshots/): MHK2_GAME=game_en
  look        pictures only: both lists with 8 wide names and "Geändert", every column selected, the edit
              pages and questions, "Gegner", "Items", the championship page (MHK2_GAME=game_en for English)
  mig_xxxx    a save written by the build before (its own "Eigene", chosen and not chosen) read by this build
  race        a championship race with an own slot of each list (E2E_PLANNERS: build_check.sh prints it)"""
import os
import re
import struct
import subprocess
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), ".claude", "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break

import classtest as C   # noqa: E402

P = C.P
GREEN = "120 230 120"
WIDE = b"WWWWWWWWWWWWWWW"
FAILS = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s" % ("ok  " if ok else "FAIL", what) + ("" if ok else "\n      got  %r\n      want %r" % (got, want)), flush=True)
    if not ok:
        FAILS.append(what)


class List:
    def __init__(self, kind):
        self.kind, f = kind, kind == "figl"
        self.F = f
        self.values0, self.count = (P.CHAR_TEMPO_VALUES, P.CHARS_PRESET_ROWS) if f else (P.ITEM_CELL_VALUES, len(P.ITEM_CELLS))
        self.slots, self.last = (P.FIGL_SLOTS, P.FIGL_LAST) if f else (P.ITML_SLOTS, P.ITML_LAST)
        self.preset_off = P.CHARS_PRESET_VALUE if f else P.ITEM_PRESET_VALUE
        self.entries = P.FIGL_ENTRIES if f else P.ITML_ENTRIES
        self.page, self.edit = (P.PAGE_FIGL, P.PAGE_CHARS) if f else (P.PAGE_ITML, P.PAGE_ITEMD)
        self.item_edit, self.item_back, self.item_random = \
            (P.FIGL_ITEM_EDIT, P.FIGL_ITEM_BACK, P.FIGL_ITEM_RANDOM) if f else (P.ITML_ITEM_EDIT, P.ITML_ITEM_BACK, P.ITML_ITEM_RANDOM)
        self.info = P.FIGL_ITEM_INFO if f else P.ITML_ITEM_INFO
        self.save = P.CHARS_ITEM_SAVE if f else P.ITEMD_ITEM_SAVE
        self.std = P.CHARS_STD if f else P.ITEMS_STD
        self.n = P.FIGL_N if f else P.ITML_N
        self.preset_values = P.char_preset_values if f else P.item_preset_values
        self.nav = P.figl_nav() if f else P.itml_nav()
        self.cell = 3 * P.CHARS if f else 0              # an arrow item: Moorhuhn's size, the missile's share
        self.k = self.cell                               # ... its value's index ("An" stands first on the page,
        if f:                                            # the rows have it third)
            self.k = P.CHARS_ITEM_ROWS[self.cell] - P.ROW_CHAR_TEMPO
        self.name0 = P.TXT_FIGL_NAME0 if f else P.TXT_ITML_NAME0

    def item(self, e):
        return [x for x, _, _ in self.entries].index(e)

    def get(self, g):
        return [C.gp_i32(g, self.values0 + 4 * k) for k in range(self.count)]

    def put(self, g, values):
        for k, v in enumerate(values):
            C.set_i32(g, self.values0 + 4 * k, v)

    def preset(self, g):
        return C.gp_i32(g, self.preset_off)

    def slot(self, g, s):
        d = g.read(g.gp + self.slots + P.LIST_SLOT * s, P.LIST_SLOT)
        values = list(struct.unpack_from("<%dh" % min(self.count, P.LIST_VALUES), d))
        if self.count > P.LIST_VALUES:                   # "Items": the 37th value, "Tempo", sits apart
            values.append(struct.unpack("<H", g.read(g.gp + P.ITML_MORE + 2 * s, 2))[0] ^ P.ITML_MORE_STD)
        return (values, d[P.LIST_NAME:P.LIST_NAME + 16].split(b"\0")[0],
                struct.unpack_from("<H", d, P.LIST_FILLED)[0])

    def fill(self, g, s, values, name=b""):
        w = struct.pack("<%dh" % min(self.count, P.LIST_VALUES), *values[:P.LIST_VALUES]).ljust(P.LIST_NAME, b"\0")
        if self.count > P.LIST_VALUES:
            g.write(g.gp + P.ITML_MORE + 2 * s, struct.pack("<H", values[-1] ^ P.ITML_MORE_STD))
        g.write(g.gp + self.slots + P.LIST_SLOT * s, w + name.ljust(16, b"\0") + struct.pack("<H", 1))


def raw(g):
    return [(t, x) for t, _, x in C.items(g, raw=True)]


def clean(x):
    return re.sub(r"</?marker>", "", C.plain(x)).strip()


def texts(g):
    return [clean(x) for _, x in raw(g)]


def start(kind, exe=None, restore=True):
    if restore:
        C.restore()
    g = C.G.Game(exe or C.NEW_EXE)
    C.set_i32(g, 0x10, 2)
    C.set_i32(g, C.UNLOCKED, 5)
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    if kind in ("figl", "both"):
        C.set_i32(g, P.PERCHAR_VALUE, 1)
    if kind in ("itml", "both"):
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 1)
    return g


def lines():
    from mhk2patch.texts import text_overrides
    return {k: C.plain(v) for k, v in text_overrides("en" if "en" in os.path.basename(C.GAME) else "de", lines_only=True)}


def go(g, page):
    g.page(page)
    time.sleep(0.6)


def press(g, what, item=None):
    if what == "back":
        return C.leave(g)
    C.press(g, what, item)
    time.sleep(0.35)


def buttons(g, L):
    return [t for t, _ in raw(g)[L.save:L.save + 5]]


def test_list(kind, out):
    L, T = List(kind), lines()
    g = start(kind)
    own1, own2 = P.LIST_OWN0, P.LIST_OWN0 + 1
    eig = T[P.TXT_OWN_DEFAULT]
    shot = lambda n: g.shot(os.path.join(out, "%s_%s.png" % (kind, n)))
    try:
        go(g, L.page)
        t = raw(g)
        check("a new save: Standard chosen and green, (leer) in the own column, no own slot",
              (L.preset(g), C.sel(g), GREEN in t[L.item(L.std)][1], [x for x, _ in t[:9]], clean(t[0][1])),
              (L.std, L.item(L.std), True, [0] * 9, T[P.TXT_PICK_NONE]))
        check("the buttons at the tuning page's places", [C.item_x(g, k) for k in (L.item_random, L.item_edit, L.item_back)],
              [P.PICK_X_RANDOM, P.LIST_X_BUTTONS[0], P.LIST_X_BUTTONS[1]])
        shot("new")
        p = 5                                            # a built-in preset with other values
        press(g, "select", L.item(p))
        check("Enter on a preset: chosen, its values, the cursor on Bearbeiten", (L.preset(g), L.get(g), C.sel(g)),
              (p, list(L.preset_values(p)), L.item_edit))
        press(g, "select", L.item_edit)
        check("Bearbeiten: the edit page, the preset's name, three buttons", (g.menu_state(), texts(g)[-2], buttons(g, L)),
              (L.edit, T[L.name0 + p], [1, 0, 0, 1, 1]))
        shot("edit_preset")
        there, back = ("left", "right") if L.F else ("right", "left")
        press(g, there, L.cell)
        v = L.get(g)
        check("a change: Geändert, the title says so", (L.preset(g), v != list(L.preset_values(p)), texts(g)[-2]),
              (0, True, C.plain(T[P.TXT_EDIT_CHANGED]) % T[L.name0 + p]))
        way_out = lambda: texts(g)[L.save + 4]                  # what the button that leaves the page says
        check("... a built-in preset is not saved: Zurück", way_out(), T[P.TXT_BACK])
        shot("edit_changed")
        press(g, back, L.cell)
        check("... and back: the preset again", (L.preset(g), texts(g)[-2]), (p, T[L.name0 + p]))
        press(g, there, L.cell)
        press(g, "back")
        t = raw(g)
        check("back: the list, Geändert in the own column, green, the cursor on it",
              (g.menu_state(), t[L.item(0)][0], GREEN in t[L.item(0)][1], C.sel(g), T[L.name0] + ":" in clean(t[L.info][1])),
              (L.page, 1, True, L.item(0), True))
        shot("changed")
        press(g, "select", L.item_edit)
        press(g, "select", L.save)
        check("Speichern: slot 1 has the values, the name page", (L.slot(g, 0), g.menu_state(), L.preset(g)),
              ((v, b"", 1), P.PAGE_NAME, own1))
        shot("name")
        g.write(g.menu + 0x17C, b"")                     # (the typed name stays "Eigene 1")
        press(g, "back")
        check("back: the edit page on Umbenennen, five buttons, its title", (g.menu_state(), C.sel(g), buttons(g, L), texts(g)[-2]),
              (L.edit, L.save + 1, [1] * 5, eig % 1))
        check("... in two lines", C.edit_button_places(g, L.save), C.EDIT_PLACES[5])
        shot("edit_own")
        press(g, "select", L.save + 1)
        press(g, "select", 0)                            # "Weiter" with the name shown
        check("Umbenennen, Weiter: the name is in the slot", (L.slot(g, 0)[1].decode("cp1252"), g.menu_state(), C.sel(g)),
              (eig % 1, L.edit, L.save + 1))
        press(g, there, L.cell)
        press(g, there, L.cell + 1)
        w = L.get(g)
        check("a change on the own slot: Geändert, the title '<name> (geändert)'", (L.preset(g), texts(g)[-2]),
              (0, C.plain(T[P.TXT_EDIT_CHANGED]) % (eig % 1)))
        check("... the slot as before while the page is open", L.slot(g, 0)[0], v)
        check("... leaving saves: the button says Speichern", way_out(), T[P.TXT_EDIT_BUTTON0])
        shot("edit_own_changed")
        press(g, "select", L.save + 3)
        check("... after Zurücksetzen: Zurück", way_out(), T[P.TXT_BACK])
        check("Zurücksetzen: the slot's values at once", (L.get(g), L.preset(g), g.menu_state(), C.sel(g)), (v, own1, L.edit, L.save + 3))
        press(g, there, L.cell)
        press(g, there, L.cell + 1)
        if not L.F:                                      # the trip to an item's strengths or variants is no leaving
            press(g, "select", P.ITEMD_ITEM_STR0)
            check("the page behind a button of the grid: not stored yet", (g.menu_state() != L.edit, L.slot(g, 0)[0]), (True, v))
            press(g, "back")
        press(g, "back")
        check("Esc: stored without a question, the list, the cursor on the slot", (L.slot(g, 0)[0], L.preset(g), g.menu_state(), C.sel(g)),
              (w, own1, L.page, L.item(own1)))
        # old unsaved changes of an own slot (an older patch): "Bearbeiten" does not store them
        x = list(w)
        x[L.k + 1] = v[L.k + 1]
        L.put(g, x)
        g.write(g.gp + L.preset_off, struct.pack("<i", 0))
        go(g, L.page)
        press(g, "select", L.item_edit)
        check("changes from before: the base is Standard", texts(g)[-2], C.plain(T[P.TXT_EDIT_CHANGED]) % T[L.name0 + L.std])
        press(g, "back")
        check("... the slot stays, so do the values", (L.slot(g, 0)[0], L.get(g), L.preset(g)), (w, x, 0))
        # Kopie speichern: another slot, the first one keeps its values
        press(g, "select", L.item(own1))
        press(g, "select", L.item_edit)
        press(g, back, L.cell)
        c = L.get(g)
        press(g, "select", L.save)
        check("Kopie speichern: slot 2 has the values, slot 1 its own, the name page", (L.slot(g, 0)[0], L.slot(g, 1), g.menu_state()),
              (w, (c, b"", 1), P.PAGE_NAME))
        press(g, "back")
        press(g, "select", L.save + 2)
        press(g, "select", P.CONF_ITEM_YES)
        press(g, "select", L.item(own1))
        press(g, "select", L.item_edit)
        # a second one from a preset, then the list
        press(g, "select", L.save + 4)
        check("Zurück: the list, the cursor on the slot", (g.menu_state(), C.sel(g)), (L.page, L.item(own1)))
        press(g, "select", L.item(1))
        press(g, "select", L.item_edit)
        press(g, "select", L.save)
        press(g, "back")
        check("Speichern of an unchanged preset: slot 2, chosen", (L.slot(g, 1), L.preset(g)), ((list(L.preset_values(1)), b"", 1), own2))
        press(g, "back")
        shot("two")
        press(g, "select", L.item(own1))
        check("Enter on slot 1: its values", (L.get(g), L.preset(g)), (w, own1))
        for k in range(4):
            press(g, "select", L.item_random)
            check("Zufall: a built-in preset, the cursor on it", (1 <= L.preset(g) < L.n, C.sel(g)), (True, L.item(L.preset(g))))
        press(g, "select", L.item(own1))
        press(g, "select", L.item_edit)
        press(g, "select", L.save + 2)
        check("Löschen asks", g.menu_state(), P.PAGE_CONF)
        shot("conf_delete")
        press(g, "select", P.CONF_ITEM_YES)
        check("Ja: slot 1 empty, the values stay as Geändert, the list", (L.slot(g, 0)[2], L.get(g), L.preset(g), g.menu_state(), C.sel(g)),
              (0, w, 0, L.page, L.item(0)))
        press(g, "select", L.item_edit)
        check("... three buttons, two and one in the middle below", C.edit_button_places(g, L.save), C.EDIT_PLACES[3])
        shot("edit_three")
        check("... the base is Standard now", texts(g)[-2], C.plain(T[P.TXT_EDIT_CHANGED]) % T[L.name0 + L.std])
        # every slot taken
        base = list(L.preset_values(L.std))
        sets = []
        for s in range(8):
            x = list(base)
            x[L.k + 1] = (60 + 10 * s) if L.F else 5 * (s + 1)
            sets.append(x)
            L.fill(g, s, x, WIDE if s else b"")
        press(g, "select", L.save)
        check("all 8 taken: it says so, nothing saved", (g.menu_state(), "8" in texts(g)[L.save + 6], [L.slot(g, s)[0] for s in range(8)]),
              (L.edit, True, sets))
        shot("full")
        press(g, "back")
        t = raw(g)
        check("the list: 8 names and Geändert", [x for x, _ in t[:9]], [1] * 9)
        bad = []
        types = [x for x, _ in t]
        for item in range(len(L.entries) + 3):
            for way, key in enumerate(("up", "down", "left", "right")):
                g.write(g.menu + 0x148, struct.pack("<i", L.item(own1 + 2)))   # (the entry selected last)
                time.sleep(0.12)
                g.write(g.menu + 0x148, struct.pack("<i", item))
                time.sleep(0.12)
                want = L.nav[way * len(types[:len(L.entries) + 3]) + item]
                want = (item if item < len(L.entries) else L.item(own1 + 2)) if want == P.LIST_LAST_ITEM else want
                (C.nav if way < 2 else C.press)(g, key)
                if C.sel(g) != want:
                    bad.append((item, key, C.sel(g), want))
        check("the keys go where list_nav says", bad, [])
        press(g, "select", L.item(own1 + 7))
        shot("eight")
        press(g, "back")
        check("back: the cursor on the row with its name", (g.menu_state(), WIDE.decode() in texts(g)[C.sel(g)]),
              (C.PAGE_OPP if L.F else P.PAGE_ITEMS, True))
        shot("settings_page")
        select(g, C.tab_item(g, P.TAB_OPP if L.F else P.TAB_ITEMS))
        check("the name is on the tab once: in the row", (g.menu_state(), sum(WIDE.decode() in x for x in texts(g))), (C.PAGE_OPP if L.F else P.PAGE_ITEMS, 1))
        shot("erw")
        press(g, "back")
        check("the championship page's line has it too", WIDE.decode() in texts(g)[P.CHAMP_ITEM_ERW + 1], True)
        shot("champ")
        g.start_time_trial(2, 3, mode=1)                 # writes settings.dat
        time.sleep(1.5)
        shot("race")
    finally:
        g.kill()
    g = C.G.Game(C.NEW_EXE)
    try:
        go(g, L.page)
        check("after a restart: the 8 slots, the names, the choice", ([L.slot(g, s)[0] for s in range(8)], L.slot(g, 7)[1], L.preset(g), L.get(g)),
              (sets, WIDE, own1 + 7, sets[7]))
    finally:
        g.kill()
        C.restore()


def test_mig(kind, build, out):
    """The build before writes the saves: "Eigene" with own values chosen, then a preset chosen on it."""
    L = List(kind)
    exe = os.path.join(C.GAME, "slots_old.exe")
    tools = os.path.dirname(os.path.abspath(C.__file__))
    subprocess.run([sys.executable, os.path.join(tools, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    for chosen in (0, 3, None):                          # "Eigene", a preset, never touched
        g = start(kind, exe)
        try:
            go(g, L.page)
            mine = L.get(g)
            if chosen is not None:
                go(g, L.edit)                            # the old edit page: the same cells
                press(g, "right" if not L.F else "left", L.cell)
                press(g, "right" if not L.F else "left", L.cell + 1)
                mine = L.get(g)
                check("the old build: own values, Eigene", (L.preset(g), mine != list(L.preset_values(L.std))), (0, True))
            if chosen:
                go(g, L.page)                            # (its list: Eigene, Zufall, then the presets)
                press(g, "select", 1 + chosen)
                check("... then preset %d" % chosen, (L.preset(g), L.get(g)), (chosen, list(L.preset_values(chosen))))
            rows = L.get(g)
            g.start_time_trial(2, 3, mode=1)
            time.sleep(1.0)
        finally:
            g.kill()
        size = os.path.getsize(os.path.join(C.GAME, "settings.dat"))
        for again in range(2):                           # (once: the second start changes nothing)
            g = start(kind, restore=False)
            try:
                go(g, L.page)
                want = {0: (P.LIST_OWN0, rows, (mine, b"", 1)), None: (L.std, rows, ([0] * L.count, b"", 0)),
                        3: (3, rows, (mine, b"", 1))}[chosen]
                check("%s chosen %s, start %d: the choice, the rows, slot 1" % (kind, chosen, again + 1),
                      (L.preset(g), L.get(g), L.slot(g, 0)), want)
                check("... the other slots empty", [L.slot(g, s)[2] for s in range(1, 8)], [0] * 7)
                if not again:
                    g.shot(os.path.join(out, "mig_%s_%s.png" % (kind, chosen)))
                g.start_time_trial(2, 3, mode=1)
                time.sleep(1.0)
            finally:
                g.kill()
        check("settings.dat keeps its size", os.path.getsize(os.path.join(C.GAME, "settings.dat")), size)
    C.restore()


def select(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.4)


def test_look(out):
    g = start("both")
    try:
        for kind in ("figl", "itml"):
            L = List(kind)
            shot = lambda n: g.shot(os.path.join(out, "%s_%s.png" % (kind, n)))
            go(g, L.page)
            shot("list_new")
            for s in range(8):
                x = list(L.preset_values(L.std))
                x[L.k + 1] = (60 + 10 * s) if L.F else 5 * (s + 1)
                L.fill(g, s, x, WIDE if s != 2 else b"")
            C.set_i32(g, L.last, P.LIST_OWN0 + 1)
            x[L.k + 1], x[L.k + 2] = 70, 130
            if not L.F:
                x[:8] = [100, 0, 0, 0, 0, 0, 0, 0]
            L.put(g, x)
            C.set_i32(g, L.preset_off, 0)
            go(g, L.page)
            shot("list_full_changed")
            for c in range(4):                           # a selected cell of each column, its description
                first = next(k for k, (e, cc, _) in enumerate(L.entries) if cc == c)
                select(g, first + (1 if c == 0 else 0))
                shot("list_col%d" % c)
            for e in range(1, L.n):
                select(g, L.item(e))
                shot("list_info_%d" % e)
            select(g, L.item_random)
            shot("list_random")
            go(g, L.edit)
            cells = range(0, 4 * P.CHARS, P.CHARS) if L.F else (0, P.ITEMS_N)
            for n, c in enumerate(cells):
                select(g, c)
                shot("edit_col%d" % n)
            if L.F:
                select(g, P.CHARS_ITEM_DU)
                shot("edit_du")
            else:
                for k in (0, 3, P.ITEMX_ALL):
                    select(g, P.ITEMD_ITEM_STR0 + k)
                    shot("edit_str%d" % k)
            for n in range(5):
                select(g, L.save + n)
                shot("edit_btn%d" % n)
            press(g, "select", L.save)
            shot("conf_save")
            press(g, "back")
            press(g, "select", L.save + 3)
            shot("conf_reset")
            press(g, "back")
            C.set_i32(g, L.last, P.LIST_OWN0 + 1)
            go(g, L.page)
            press(g, "select", L.item(P.LIST_OWN0 + 1))
            press(g, "back")
            shot("settings_page")
            if not L.F:                                  # the longest explanations: every strength changed
                L.put(g, L.preset_values(5))
                go(g, L.edit)
                for k in range(P.ITEMX_ALL + 1):
                    select(g, P.ITEMD_ITEM_STR0 + k)
                    if k in (0, 4, 7, P.ITEMX_ALL):
                        shot("long_str%d" % k)
                L.put(g, x)
            go(g, C.PAGE_CHAMP)
        g.shot(os.path.join(out, "champ.png"))
    finally:
        g.kill()
        C.restore()


def test_race(out):
    import kart_size_test as K
    base = int(os.environ.get("E2E_PLANNERS", "8D5000"), 16)
    g = start("both")
    try:
        F, I = List("figl"), List("itml")
        x = list(F.preset_values(F.std))
        first = P.ROW_CHAR_SIZE - P.ROW_CHAR_TEMPO
        for c in range(P.CHARS):
            x[first + c] = 60 + 20 * c
        x[-1] = 150
        y = list(I.preset_values(I.std))
        y[:8] = [0, 0, 0, 0, 0, 0, 0, 100]               # only power cans
        F.fill(g, 2, x, WIDE)
        I.fill(g, 4, y, WIDE)
        go(g, F.page)
        press(g, "select", F.item(P.LIST_OWN0 + 2))
        go(g, I.page)
        press(g, "select", I.item(P.LIST_OWN0 + 4))
        check("both slots chosen", (F.preset(g), F.get(g), I.preset(g), I.get(g)), (P.LIST_OWN0 + 2, x, P.LIST_OWN0 + 4, y))
        g.start_time_trial(2, 3, mode=1)
        time.sleep(6)
        cs = K.cars(g)
        chars = list(g.read(K.km(base, "km_char"), len(cs)))
        sizes = list(g.read(K.km(base, "km_size"), len(cs)))
        check("the race has the slot's sizes", sizes, [150 if k == 0 else 60 + 20 * c for k, c in enumerate(chars)])
        g.shot(os.path.join(out, "race.png"))
        import pause_look as PL
        menu, _ = PL.pause(g)
        time.sleep(0.5)
        line = " ".join(clean(t) for _, t in PL.items(g, menu))
        check("the pause page names both slots", line.count(WIDE.decode()), 2)
        g.shot(os.path.join(out, "pause.png"))
    finally:
        g.kill()
        C.restore()


def test_mouse(kind):
    L = List(kind)
    cell = P.CHARS if L.F else L.cell            # (the arrows of "Größe" end past the scan)
    C.restore()
    g = C.G.Game(C.MOUSE_EXE)
    try:
        mouse, click, scan, centre, warps = C.mouse_tools(g)
        C.set_i32(g, 0x10, 2)
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        C.set_i32(g, P.PERCHAR_VALUE if L.F else P.ITEM_PERITEM_VALUE, 1)
        sets = []
        for s, name in enumerate((b"Mix", WIDE, b"")):
            x = list(L.preset_values(L.std))
            x[L.k + 1] = (60 + 10 * s) if L.F else 5 * (s + 1)
            sets.append(x)
            L.fill(g, s, x, name)
        go(g, L.page)
        own = [L.item(P.LIST_OWN0 + s) for s in range(3)]
        some = own + [L.item(5), L.item_edit, L.item_back, L.item_random]
        hits = scan(len(L.entries) + 3, only=some)
        # a wide name is drawn smaller, so its place to hover is smaller too: it ends above the scan's height
        y = (C.items(g)[own[1]][1] + 9) * 0.88
        for x in range(490, 670, 4):
            mouse(4.0, 4.0)
            if mouse(float(x), y)[0] == own[1]:
                hits.setdefault((own[1], -1), []).append((x, y))
        check("the list: own slots, a preset and the buttons can be hovered, without arrows",
              (sorted({k[0] for k in hits}), any(k[1] in (1, 2) for k in hits)), (sorted(some), False))
        check("hovering chooses nothing", L.preset(g), L.std)

        def at(item, arrow=None):
            key = next((k for k in hits if k[0] == item and arrow in (None, k[1])), None)
            if key is None:
                check("item %d is there" % item, False)
                return
            mouse(*centre(hits, key))
            click()
            time.sleep(0.4)
        for s in range(3):
            at(own[s])
            check("a click on slot %d: chosen, its values" % (s + 1), (L.preset(g), L.get(g)), (P.LIST_OWN0 + s, sets[s]))
        at(L.item_random)
        check("a click on Zufall: a built-in preset", 1 <= L.preset(g) < L.n)
        at(L.item_edit)
        page_hits, three = hits, [L.save, L.save + 3, L.save + 4]
        hits = scan(L.save + 5, only=[cell] + three)
        check("the edit page of a built-in preset: its three buttons can be hovered",
              (sorted({k[0] for k in hits}), C.edit_button_places(g, L.save)), ([cell] + three, C.EDIT_PLACES[3]))
        at(L.save + 3)
        check("a click on Zurücksetzen there: the page stays", g.menu_state(), L.edit)
        at(L.save + 4)
        check("a click on Zurück there: the list", g.menu_state(), L.page)
        hits = page_hits
        at(own[1])
        at(L.item_edit)
        check("a click on Bearbeiten: the edit page", g.menu_state(), L.edit)
        buttons = [L.save + n for n in range(5)]
        hits = scan(L.save + 5, only=[cell] + buttons)
        check("the edit page: a cell with both arrows, the five buttons without",
              (sorted({k[0] for k in hits}), (cell, 1) in hits and (cell, 2) in hits, any(k[1] in (1, 2) for k in hits if k[0] >= L.save)),
              ([cell] + buttons, True, False))
        at(cell, 2)
        changed = L.get(g)
        check("a click on the right arrow: changed", (L.preset(g), changed != sets[1]), (0, True))
        at(L.save + 4)
        check("a click on Zurück: stored", (g.menu_state(), L.slot(g, 1)[0], L.preset(g)), (L.page, changed, P.LIST_OWN0 + 1))
        edit_hits, hits = hits, page_hits
        at(L.item_edit)
        hits = edit_hits
        at(L.save + 1)
        check("a click on Umbenennen: the name page", g.menu_state(), P.PAGE_NAME)
        press(g, "back")
        check("... and back", g.menu_state(), L.edit)
        at(L.save + 3)
        check("a click on Zurücksetzen: the page stays", g.menu_state(), L.edit)
        at(L.save + 2)
        check("a click on Löschen: the question", g.menu_state(), P.PAGE_CONF)
        press(g, "back")
        at(L.save + 4)
        check("a click on Zurück: the list", g.menu_state(), L.page)
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    finally:
        g.kill()
        C.restore()


def test_doc(out):
    g = start("both")
    try:
        F, I = List("figl"), List("itml")
        x = list(F.preset_values(F.std))
        size = P.ROW_CHAR_SIZE - P.ROW_CHAR_TEMPO
        x[size], x[size + 3], x[size + 4], x[-1] = 80, 200, P.char_size_pack(100, 150), 50
        y = list(I.preset_values(5))                     # every strength 200 %
        y[:8] = [20, 15, 10, 5, 15, 0, 15, 10]
        y[8:16] = [30] * 8
        for L, v, names in ((F, x, (b"Big Pumpkin", b"Snow race")), (I, y, (b"No fake boxes", b"Missiles"))):
            v2 = list(L.preset_values(1 if L.F else 3))
            v2[0] += 10 if L.F else 5
            L.fill(g, 0, v, names[0])
            L.fill(g, 1, v2, names[1])
            go(g, L.page)
            press(g, "select", L.item(P.LIST_OWN0))
            select(g, L.item(P.LIST_OWN0))
            g.shot(os.path.join(out, "26-character-presets.png" if L.F else "28-item-presets.png"))
            press(g, "select", L.item_edit)
            select(g, P.CHARS_ITEM_DU if L.F else P.ITEMD_ITEM_STR0 + 5)
            g.shot(os.path.join(out, "25-characters.png" if L.F else "29-item-grid.png"))
        go(g, P.PAGE_ITEMS)
        select(g, P.ITEMS_ITEM_PERITEM)
        g.shot(os.path.join(out, "27-items.png"))
        C.set_i32(g, P.PERCHAR_VALUE, 1)                 # "Opponents: karts 20, Giants", "Items: Box respawn 1 s, No fake boxes"
        C.set_i32(g, P.CHARS_PRESET_VALUE, 5)
        C.set_i32(g, P.KARTS_VALUE, 21)
        C.set_i32(g, P.ITEM_RESPAWN_VALUE, 10)
        go(g, C.PAGE_CHAMP)
        g.shot(os.path.join(out, "17-championship-page.png"))
    finally:
        g.kill()
        C.restore()


def main(out, parts):
    os.makedirs(out, exist_ok=True)
    for part in parts:
        kind, _, arg = part.partition(":")
        if kind.startswith("mig_"):
            test_mig(kind[4:], arg, out)
        elif kind.startswith("mouse_"):
            test_mouse(kind[6:])
        elif kind == "doc":
            test_doc(out)
        elif kind == "look":
            test_look(out)
        elif kind == "race":
            test_race(out)
        else:
            test_list(kind, out)
    print("RESULT", "ok" if not FAILS else "FAIL: %d" % len(FAILS))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["figl", "itml"])
