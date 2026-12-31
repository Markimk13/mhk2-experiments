"""No two own presets of one kind with the same name (user 2026-12-30), in a test build without keys, focus or mouse. Belongs in sandbox/tools/.

usage: preset_names.py <out dir> [tune] [figl] [itml]     (needs ghost_new.exe and the build's texts in the game folder; MHK2_GAME, MHK2_LANG)

Per kind: the name page of "Umbenennen" with names that are taken and free (compared with model.own_name_taken), the message and when it goes,
Esc, a name of the other two kinds; "Kopie speichern" with a taken name and Esc, and in a save where another slot has the name "Eigene N" of the
free slot; an old save with two equal names."""
import os
import struct
import sys
import time

sys.path.insert(0, os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__)))
import classtest as C   # noqa: E402
import gametexts   # noqa: E402
import own_slots as O   # noqa: E402
from mhk2patch import kana, model   # noqa: E402
from mhk2patch.texts import text_overrides   # noqa: E402

P, check, press = C.P, O.check, O.press
TEXT = dict(text_overrides(gametexts.language(C.GAME)))


def in_game(text):
    """A text as the characters (cp1252) that the game has of it."""
    return (kana.pack(text).decode("latin-1") if any(c in kana.GLYPHS for c in text) else text)


class Tune:
    """The tuning class with the names of own_slots.List."""
    page, edit, item_edit, save = P.PAGE_TUNING, P.PAGE_KART, P.PICK_ITEM_EDIT, P.EDIT_ITEM_SAVE
    built_in = [P.preset_text_id(n) for n in range(len(P.TUNE_PRESETS))] + [P.TXT_PICK_CHANGED]

    def item(self, slot):
        return slot

    def fill(self, g, s, k, name):
        g.write(g.gp + P.OWN_BASE + P.OWN_SLOT * s, struct.pack("<8H16s", 155, 200, 100, 100, 100, 100, 100, 100 + 5 * k, name))
        g.write(g.gp + P.OWN_MARK, struct.pack("<I", C.OWN_MAGIC))

    def clear(self, g, s, name=b""):
        g.write(g.gp + P.OWN_BASE + P.OWN_SLOT * s, struct.pack("<8H16s", *(0,) * 8, name))

    def name(self, g, s):
        d = g.read(g.gp + P.OWN_BASE + P.OWN_SLOT * s, P.OWN_SLOT)
        return d[P.OWN_NAME:].split(b"\0")[0].decode("latin-1") if struct.unpack_from("<H", d, P.OWN_FILLED)[0] else None


class Lists:
    def __init__(self, kind):
        self.L = L = O.List(kind)
        self.page, self.edit, self.item_edit, self.save = L.page, L.edit, L.item_edit, L.save
        self.built_in = [L.name0 + e for e in range(L.n)]

    def item(self, slot):
        return self.L.item(P.LIST_OWN0 + slot)

    def fill(self, g, s, k, name):
        x = list(self.L.preset_values(self.L.std))
        x[self.L.k + 1] = 60 + 5 * k if self.L.F else 5 * k
        self.L.fill(g, s, x, name)

    def clear(self, g, s):
        g.write(g.gp + self.L.slots + P.LIST_SLOT * s, bytes(P.LIST_SLOT))

    def name(self, g, s):
        _, name, filled = self.L.slot(g, s)
        return name.decode("latin-1") if filled else None


def kinds():
    return {"tune": Tune(), "figl": Lists("figl"), "itml": Lists("itml")}


def put(g, K, names):
    """Own slots with these names (None: empty), then the page of the list."""
    for s, name in enumerate(names):
        K.clear(g, s)
        if name is not None:
            K.fill(g, s, s + 1, name.encode("latin-1"))
    O.go(g, K.page)


def rename_page(g, K, slot):
    press(g, "select", K.item(slot))
    press(g, "select", K.item_edit)
    press(g, "select", K.save + 1)
    return g.menu_state() == P.PAGE_NAME


def prompt(g):
    text = C.items(g)[2][2]
    return "taken" if P.LIMIT_OVER_COLOR in text else "usual" if "<color" not in text else text


def typed(g, name):
    """The name into the field, as after typing (C.set_menu_name; here the bytes of kana too)."""
    raw, s = name.encode("latin-1"), bytearray(0x1C)
    s[0:4] = g.read(g.menu + 0x17C, 4)
    s[4:4 + len(raw)] = raw
    struct.pack_into("<II", s, 0x14, len(raw), 15)
    g.write(g.menu + 0x17C, bytes(s))
    g.write(g.menu + 0x174, struct.pack("<i", len(raw)))
    time.sleep(0.25)


def field(g):
    n, cap = struct.unpack("<II", g.read(g.menu + 0x190, 8))
    return g.read(g.menu + 0x180 if cap < 16 else g.u32(g.menu + 0x180), n).decode("latin-1")


def test(kind, out):
    K, others = kinds()[kind], [k for n, k in kinds().items() if n != kind]
    default = in_game(TEXT[P.TXT_OWN_DEFAULT])
    built_in = [in_game(TEXT[n]) for n in K.built_in]
    ascii_ = [n for n in built_in if len(n) < 15 and all(ord(c) < 0x80 or c in "äöüÄÖÜß" for c in n)]
    ja = not ascii_
    names = ["Mix", "Übung", "", None, "Foo", None, None, None]
    g = O.start("both")
    shot = lambda n: g.shot(os.path.join(out, "%s_%s.png" % (kind, n)))
    try:
        for k in others:                                          # the same name in another kind counts for nothing
            put(g, k, ["Zwilling"] + [None] * 7)
        put(g, K, names)
        check("Umbenennen opens the name page, with the usual prompt", (rename_page(g, K, 1), prompt(g), field(g)), (True, "usual", "Übung"))
        if out:
            shot("usual")
        some = ascii_ if ascii_ else built_in
        tries = [n for n in some] + [some[0].swapcase() if not ja else some[0], " %s " % some[1]] + \
            ["Mix", "mIX ", "foo", "Übung", "übung", " ÜBUNG", default % 1, default % 3, (default % 4).upper() if not ja else default % 4,
             default % 8, default % 2, default % 9, "", "  ", "Mi", "Mixx", "M ix", "Zwilling", "-Mix", some[0][:-1] + "x"]
        now, bad, told = list(names), [], 0
        for name in tries:
            name = name[:15]
            before, want = now[1], model.own_name_taken(name, 1, now, built_in, default)
            typed(g, name)
            press(g, "select", 0)
            got = (g.menu_state(), prompt(g) if g.menu_state() == P.PAGE_NAME else "", K.name(g, 1))
            if want:
                told += 1
                ok = got == (P.PAGE_NAME, "taken", before) and C.sel(g) == 0 and field(g) == name
                if told == 1:
                    shot("taken")
            else:
                now[1] = name.strip(" ")
                ok = got == (K.edit, "", now[1]) and C.sel(g) == K.save + 1
            if not ok:
                bad.append((name, want, got))
            if g.menu_state() != P.PAGE_NAME:
                press(g, "select", K.save + 1)
        check("%d names, %d of them taken: as model.own_name_taken says, the page stays with the message or the name is stored" % (len(tries), told), bad, [])
        # the message goes when the name changes, also to another taken one, and comes again
        typed(g, "Mix")
        press(g, "select", 0)
        check("a taken name: the message", (g.menu_state(), prompt(g)), (P.PAGE_NAME, "taken"))
        time.sleep(0.5)
        check("... it stays while the name does", prompt(g), "taken")
        typed(g, "Foo")
        check("another name: the usual prompt", prompt(g), "usual")
        press(g, "select", 0)
        check("... taken too: the message again", (g.menu_state(), prompt(g)), (P.PAGE_NAME, "taken"))
        press(g, "back")
        check("Esc: the edit page, the name as before", (g.menu_state(), C.sel(g), K.name(g, 1)), (K.edit, K.save + 1, now[1]))
        press(g, "select", K.save + 1)
        check("the page again: the usual prompt", (g.menu_state(), prompt(g)), (P.PAGE_NAME, "usual"))
        press(g, "back")
        check("the other slots as they were", [K.name(g, s) for s in (0, 2, 3, 4)], ["Mix", "", None, "Foo"])
        # a copy
        press(g, "select", K.save)
        check("Kopie speichern: the name page with 'Eigene 4'", (g.menu_state(), field(g), K.name(g, 3)), (P.PAGE_NAME, default % 4, ""))
        typed(g, "mix")
        press(g, "select", 0)
        check("... a taken name: the message", (g.menu_state(), prompt(g), K.name(g, 3)), (P.PAGE_NAME, "taken", ""))
        press(g, "back")
        check("... Esc: it keeps 'Eigene 4'", (g.menu_state(), K.name(g, 3)), (K.edit, ""))
        # an old save: slot 1 has the name that the free slot 3 would get, two slots the same name, one the name of a built-in preset
        old = [default % 3, "Mix", None, "Mix", some[0], default % 9, None, None]
        put(g, K, old)
        check("an old save with equal names: untouched", [K.name(g, s) for s in range(8)], old)
        for slot in (3, 4):
            rename_page(g, K, slot)
            press(g, "select", 0)
            check("... slot %d keeps its present name with 'Weiter'" % (slot + 1), (g.menu_state(), K.name(g, slot)), (K.edit, old[slot]))
            press(g, "back")
        press(g, "select", K.item(1))
        press(g, "select", K.item_edit)
        press(g, "select", K.save)
        free = model.own_name_free(2, old, built_in, default)
        check("... a copy into slot 3: the first free number", (free, field(g), K.name(g, 2)), (default % 10, free, free))
        shot("free")
        press(g, "back")
        check("... Esc keeps it, the rest is untouched", [K.name(g, s) for s in range(8)], old[:2] + [free] + old[3:])
        press(g, "back")
        shot("list")
        if kind == "tune":
            put(g, K, names)
            K.clear(g, 6, b"Alt")                                 # an empty slot with a name left over (an older patch)
            rename_page(g, K, 1)
            typed(g, "Alt")
            press(g, "select", 0)
            check("the name left in an empty slot is free", (g.menu_state(), K.name(g, 1)), (K.edit, "Alt"))
    finally:
        g.kill()
        C.restore()


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for part in sys.argv[2:] or ["tune", "figl", "itml"]:
        print("== " + part, flush=True)
        test(part, sys.argv[1])
    print("RESULT", "ok" if not O.FAILS else "FAIL: %d" % len(O.FAILS))
    sys.exit(1 if O.FAILS else 0)
