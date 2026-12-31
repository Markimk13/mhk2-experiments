"""The tuning page of 1.13 (all presets at once) in a test build: arrow keys against the
patcher's pick_nav, hidden own slots, the values of the entry under the cursor, Enter.

usage: pick_test.py [out dir]      (sandbox only; no keyboard, focus or mouse)
"""
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
import ghostlib as G
import ghosttest as T
import classtest as C
import patch_200cc as P
from challenge_flow import check, results
from nav_test import key


def items(g):
    return C.items(g)


def fill_slot(g, n, values, name=b""):
    g.write(g.gp + P.OWN_BASE + P.OWN_SLOT * n, struct.pack("<8H16s", *values, name))
    g.write(g.gp + P.OWN_MARK, struct.pack("<I", C.OWN_MAGIC))     # else the game takes the slots for a 1.5 save


def nav_model(item, way, last, hidden):
    """Python mirror of pick_target."""
    nav = P.pick_nav()
    t = nav[way * P.PICK_NAV_N + item]
    if t == P.PICK_LAST_ITEM:
        t = last
    while t in hidden:
        if way < 2:
            t = nav[way * P.PICK_NAV_N + t]
            continue
        s = next((s for s in range(t - 1, -1, -1) if s not in hidden), None)
        if s is not None:
            return s
        t = nav[way * P.PICK_NAV_N + t]
    return t


def slot(g, n):
    return struct.unpack("<8H16s", g.read(g.gp + P.OWN_BASE + P.OWN_SLOT * n, 0x20))


def title(g):
    return items(g)[-2][2]


def edit_page(g, out, rak):
    """The edit page, from a built-in preset (Rakete, changed) and from an own one."""
    E = P
    C.set_tune(g, rak)
    g.write(g.gp + P.TUNE_LAST, struct.pack("<i", P._PRESET_NO["Rakete"]))
    g.page(P.PAGE_KART)
    time.sleep(0.8)
    its = items(g)
    check("edit page: %d rows, then 5 buttons (Umbenennen, Löschen hidden for a built-in preset)" % P.EDIT_ROWS,
          [t for t, _, _ in its[:P.EDIT_ROWS]] == [3] * P.EDIT_ROWS
          and [t for t, _, _ in its[P.EDIT_ITEM_SAVE:P.EDIT_ITEM_BACK + 1]] == [1 if b else 0 for _, _, b in P.EDIT_BUTTONS],
          str([t for t, _, _ in its[:P.EDIT_ITEM_BACK + 1]]))
    places = C.edit_button_places(g, E.EDIT_ITEM_SAVE)
    check("... the three buttons, two and one in the middle below", places == C.EDIT_PLACES[3], str(places))
    order = [E.EDIT_ITEM_SAVE, E.EDIT_ITEM_RESET, E.EDIT_ITEM_BACK]
    save, reset, back = order                            # reset alone in the lower line
    for key in ("right", "left"):
        got = []
        for item in order:
            C.press(g, key, item=item)
            got.append(C.sel(g))
        check("... '%s': round the line; from Zurücksetzen, alone in its line, to the one on that side" % key,
              got == [back, save if key == "left" else back, save], str(got))
    for key, want in (("down", [reset, 0, reset]), ("up", [P.EDIT_ROWS - 1, save, P.EDIT_ROWS - 1])):
        got = [C.nav(g, key, item=item) for item in order]
        check("... '%s': the other line, then the values" % key, got == want, str(got))
    for n, item in enumerate(order):
        g.write(g.menu + 0x148, struct.pack("<i", item))
        time.sleep(0.3)
        g.shot(os.path.join(out, "edit_three%d.png" % n))
    check("... the title names Rakete", "Rakete" in title(g) and "nder" not in title(g), title(g))
    g.shot(os.path.join(out, "edit_builtin.png"))
    C.press(g, "right", item=1)
    check("right on Motorkraft: 350", C.tune_values(g)[1] == 350, str(C.tune_values(g)))
    check("... the title says (geändert)", "nder" in title(g), title(g))
    g.shot(os.path.join(out, "edit_changed.png"))
    # Zurücksetzen: at once (1.14; before: a question)
    C.press(g, "select", item=E.EDIT_ITEM_RESET)
    check("Zurücksetzen: Rakete's values again, the cursor stays", g.menu_state() == P.PAGE_KART and C.tune_values(g) == rak
          and C.sel(g) == E.EDIT_ITEM_RESET, "%s %s %s" % (g.menu_state(), C.sel(g), C.tune_values(g)))
    # Speichern from a built-in preset: the first free slot (2: slot 1 is taken), then its name
    C.press(g, "right", item=1)
    C.press(g, "select", item=E.EDIT_ITEM_SAVE)
    check("Speichern: the name page", g.menu_state() == P.PAGE_NAME and g.u32(g.gp + P.OWN_FLAG) == 1,
          str(g.menu_state()))
    check("... into the first free slot (2)", g.u32(g.gp + P.OWN_CUR) == 1 and slot(g, 1)[:8] == tuple(C.tune_values(g)),
          str(slot(g, 1)))
    check("... TUNE_LAST = that slot", g.u32(g.gp + P.TUNE_LAST) == len(P.TUNE_PRESETS) + 1)
    C.press(g, "back")
    check("... back: the edit page on Umbenennen", g.menu_state() == P.PAGE_KART and C.sel(g) == E.EDIT_ITEM_RENAME,
          "%s %s" % (g.menu_state(), C.sel(g)))
    its = items(g)
    check("... now all five buttons", [t for t, _, _ in its[P.EDIT_ITEM_SAVE:P.EDIT_ITEM_BACK + 1]] == [1, 1, 1, 1, 1])
    places = C.edit_button_places(g, E.EDIT_ITEM_SAVE)
    check("... in two lines", places == C.EDIT_PLACES[5], str(places))
    check("... the title names the slot", "Eigene 2" in title(g), title(g))
    g.shot(os.path.join(out, "edit_own.png"))
    # an own preset: the slot keeps its values while the page is open, leaving stores them (1.14)
    old = slot(g, 1)[:8]
    C.press(g, "right", item=1)
    new = tuple(C.tune_values(g))
    check("a change of an own preset: not in the slot yet, the title says (geändert)",
          slot(g, 1)[:8] == old != new and "Eigene 2" in title(g) and "nder" in title(g), title(g))
    C.press(g, "select", item=E.EDIT_ITEM_RESET)
    check("... Zurücksetzen: the slot's values", tuple(C.tune_values(g)) == old, str(C.tune_values(g)))
    C.press(g, "right", item=1)
    C.press(g, "back")
    check("Esc: the slot has the new values, no question; the list, the cursor on it", slot(g, 1)[:8] == new
          and (g.menu_state(), C.sel(g)) == (P.PAGE_TUNING, 1), "%s %s %s" % (slot(g, 1)[:8], g.menu_state(), C.sel(g)))
    # its values as those of a built-in preset: still the own one
    C.press(g, "select", item=P.PICK_ITEM_EDIT)
    C.set_tune(g, rak)
    C.press(g, "right", item=1)
    C.press(g, "left", item=1)
    check("an own preset with Rakete's values keeps its name", "Eigene 2" in title(g), title(g))
    C.press(g, "select", item=E.EDIT_ITEM_BACK)
    check("... Zurück: stored too", slot(g, 1)[:8] == tuple(rak) and g.u32(g.gp + P.TUNE_LAST) == len(P.TUNE_PRESETS) + 1, str(slot(g, 1)))
    # values that differ from their own slot before the page opens (an older patch): the slot is safe
    C.set_tune(g, new)
    g.page(P.PAGE_TUNING)
    time.sleep(0.6)
    C.press(g, "select", item=P.PICK_ITEM_EDIT)
    check("old unsaved changes: no longer tied to the slot", "Eigene 2" not in title(g) and "nder" in title(g), title(g))
    C.press(g, "back")
    check("... the slot stays, so do the values", slot(g, 1)[:8] == tuple(rak) and tuple(C.tune_values(g)) == new, str(slot(g, 1)))
    # Kopie speichern: another slot, this one keeps its values
    C.press(g, "select", item=1)
    C.press(g, "select", item=P.PICK_ITEM_EDIT)
    C.press(g, "right", item=1)
    copy = tuple(C.tune_values(g))
    C.press(g, "select", item=E.EDIT_ITEM_SAVE)
    check("Kopie speichern: the name page, slot 4 (the first free one) has the values, slot 2 its own", (g.menu_state(), slot(g, 3)[:8], slot(g, 1)[:8])
          == (P.PAGE_NAME, copy, tuple(rak)), "%s %s %s" % (g.menu_state(), slot(g, 3), slot(g, 1)))
    C.press(g, "back")
    C.press(g, "select", item=E.EDIT_ITEM_DELETE)
    C.press(g, "select", item=P.CONF_ITEM_YES)
    C.press(g, "select", item=1)
    C.press(g, "select", item=P.PICK_ITEM_EDIT)
    # Löschen: the question, then the tuning page
    C.press(g, "select", item=E.EDIT_ITEM_DELETE)
    C.press(g, "select", item=P.CONF_ITEM_YES)
    check("Löschen: the slot is empty, the tuning page", slot(g, 1)[7] == 0 and g.menu_state() == P.PAGE_TUNING,
          "%s %s" % (slot(g, 1), g.menu_state()))
    check("... the values stay: those of Rakete, which is selected", C.sel(g) == 9 and tuple(C.tune_values(g)) == tuple(rak), "%s %s" % (C.sel(g), C.tune_values(g)))
    C.press(g, "select", item=P.PICK_ITEM_EDIT)
    places = C.edit_button_places(g, E.EDIT_ITEM_SAVE)
    check("Bearbeiten after that: the three buttons again", places == C.EDIT_PLACES[3], str(places))
    # every slot taken
    for n in range(P.OWN_SLOTS):
        fill_slot(g, n, (155, 200, 100, 100, 100, 100, 100, 100 + 25 * (n + 1)))
    g.page(P.PAGE_KART)
    time.sleep(0.8)
    C.press(g, "select", item=E.EDIT_ITEM_SAVE)
    info = items(g)[P.TUNE_LIMIT_ITEM["kart"] + 1][2]
    check("all slots taken: the explanation says so", g.menu_state() == P.PAGE_KART and "8" in info, info)
    g.shot(os.path.join(out, "edit_full.png"))
    C.press(g, "back")
    check("back from the edit page: the tuning page", g.menu_state() == P.PAGE_TUNING, str(g.menu_state()))


def main(out=None):
    out = out or (sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "runs", "pick"))
    os.makedirs(out, exist_ok=True)
    T.restore()
    g = G.Game(T.NEW_EXE)
    try:
        C.set_i32(g, 0x10, 5)
        C.set_tune(g, P.TUNE_PRESETS[P.TUNE_PRESET_DEFAULT][1])
        rak = P.TUNE_PRESETS[P._PRESET_NO["Rakete"]][1]
        for n in range(P.OWN_SLOTS):
            fill_slot(g, n, (0,) * 8)
        fill_slot(g, 0, (300, 400, 150, 75, 125, 100, 200, 50), b"Mond-Mod")
        fill_slot(g, 2, (155, 200, 100, 100, 100, 100, 100, 150))
        g.page(P.PAGE_TUNING)
        time.sleep(0.8)
        its = items(g)
        texts = [t for _, _, t in its]
        hidden = {k for k in range(P.PICK_N) if its[k][0] == 0}
        check("own column: slots 1, 3 shown, the rest and Geändert hidden",
              hidden == {1, 3, 4, 5, 6, 7, 8}, str(sorted(hidden)))
        check("own column closes up", its[0][1] == P.PICK_Y0 and its[2][1] == P.PICK_Y0 + P.PICK_Y_STEP,
              "%d %d" % (its[0][1], its[2][1]))
        check("slot names", "Mond-Mod" in texts[0] and "Eigene 3" in texts[2], texts[0] + " | " + texts[2])
        k250 = next(k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p == P.TUNE_PRESET_DEFAULT)
        check("cursor on 250 cc, shown green", C.sel(g) == k250 and "120 230 120" in texts[k250], str(C.sel(g)))
        g.shot(os.path.join(out, "pick.png"))
        # arrow keys, from every entry and button, against the model
        last = k250
        bad = []
        for item in list(range(P.PICK_NAV_N)):
            if item in hidden:
                continue
            for way, name in enumerate(("up", "down", "left", "right")):
                C.sel(g)
                g.write(g.menu + 0x148, struct.pack("<i", item))
                time.sleep(0.15)
                if item < P.PICK_N:
                    last = item
                key(g, name)
                want = nav_model(item, way, last, hidden)
                got = C.sel(g)
                if got != want:
                    bad.append((item, name, got, want))
                if got < P.PICK_N:
                    last = got
        check("arrow keys go where pick_nav says (%d items x 4)" % (P.PICK_NAV_N - len(hidden)), not bad, str(bad[:8]))
        # the values of the entry under the cursor; nothing is loaded
        krak = next(k for k, (p, _, _) in enumerate(P.PICK_ENTRIES) if p == P._PRESET_NO["Rakete"])
        g.write(g.menu + 0x148, struct.pack("<i", krak))
        time.sleep(0.5)
        line = items(g)[P.PICK_ITEM_VALUES][2]
        check("cursor on Rakete shows its values", "3.45" in line and "325" in line, line)
        check("... and loads nothing", C.tune_values(g) == P.TUNE_PRESETS[P.TUNE_PRESET_DEFAULT][1])
        g.shot(os.path.join(out, "pick_rakete.png"))
        C.press(g, "select", item=krak)
        time.sleep(0.4)
        check("Enter on Rakete loads it", C.tune_values(g) == rak, str(C.tune_values(g)))
        check("... TUNE_LAST = Rakete", g.u32(g.gp + P.TUNE_LAST) == P._PRESET_NO["Rakete"])
        check("... cursor on Weiter, Rakete green", C.sel(g) == P.PICK_ITEM_NEXT
              and "120 230 120" in items(g)[krak][2], str(C.sel(g)))
        line = items(g)[P.PICK_ITEM_VALUES][2]
        check("Weiter shows the loaded values", "3.45" in line, line)
        C.press(g, "select", item=0)
        check("Enter on an own slot loads it", C.tune_values(g) == (300, 400, 150, 75, 125, 100, 200, 50))
        check("... TUNE_LAST = slot 1", g.u32(g.gp + P.TUNE_LAST) == len(P.TUNE_PRESETS))
        # changed values: Geändert shows, green, cursor on it
        vals = list(rak)
        vals[1] = 350
        C.set_tune(g, vals)
        g.page(P.PAGE_TUNING)
        time.sleep(0.8)
        its = items(g)
        check("changed values: Geändert shown and selected", its[8][0] == 1 and C.sel(g) == 8
              and "Geändert" in its[8][2].encode("latin-1", "replace").decode("cp1252", "replace") or "Ge" in its[8][2],
              "%r sel %d" % (its[8][2], C.sel(g)))
        check("... after slot 3 (closes up)", its[8][1] == P.PICK_Y0 + 2 * P.PICK_Y_STEP, str(its[8][1]))
        g.shot(os.path.join(out, "pick_changed.png"))
        C.press(g, "select", item=P.PICK_ITEM_EDIT)
        check("Bearbeiten opens the edit page", g.menu_state() == P.PAGE_KART, str(g.menu_state()))
        edit_page(g, out, rak)
        g.page(P.PAGE_TUNING)
        time.sleep(0.6)
        C.press(g, "back")
        check("back: the class page", g.menu_state() == P.PAGE_CLASS, str(g.menu_state()))
        g.page(0)
    finally:
        g.kill()
    fails = [n for n, ok in results if not ok]
    print("%d checks, %d failed" % (len(results), len(fails)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
