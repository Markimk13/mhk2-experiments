"""A save of a build whose built-in item presets had other values (#43, 1.14-pre218 and before: marker ITM6), written by that
build itself, read by the new one (ghost_new.exe). Belongs in .claude/sandbox/tools/. No keyboard, focus or mouse.
usage: items_again.py <old build dir> <out dir> <case> [...]      (MHK2_GAME: the game folder)

Cases: a number: this built-in preset chosen; "changed": preset 9, then a share of 25 for the Lenkrakete ("Geändert");
"own": preset 9 saved as own slot 1 (stays chosen); "own9": the same slot, then preset 9 chosen again.
After the old build's race start (it writes settings.dat) the new one shows: a built-in preset with its own values of now
and its name; "Geändert" and an own slot with the old values. Twice: the second start changes nothing. In every case
the settings count as own ones for the highscore lists before and after (model.opp_custom)."""
import os
import struct
import subprocess
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), ".claude", "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "own_slots.py")):
        sys.path.insert(0, _p)
        break
import classtest as C          # noqa: E402
import own_slots as O          # noqa: E402
from mhk2patch import model    # noqa: E402

P = C.P
SPEED = getattr(P, "ITEM_COL_SPEED", None)      # the cell "Tempo" of the Lenkrakete: not in the older builds
OLD_CELLS = [k for k, c in enumerate(P.ITEM_CELLS) if c[0] != SPEED]


def old_cells(g):
    return list(struct.unpack("<36i", g.read(g.gp + P.ITEM_CELL_VALUES, 144)))


def as_new(cells):
    """The 36 cells of an old build as the new one has them: "Tempo" 100 %."""
    out = list(P.item_std_values())
    for k, v in zip(OLD_CELLS, cells):
        out[k] = v
    return out


def write_old(exe, texts, case):
    path = os.path.join(C.GAME, "data", "MK2", "text-20.csv")
    new = open(path, "rb").read()
    open(path, "wb").write(texts)                        # (the old exe needs its own texts)
    try:
        g = O.start("itml", exe)
        try:
            entry = int(case) if case.isdigit() else 9
            O.go(g, P.PAGE_ITML)
            choose_old(g, entry)
            if case == "changed":
                O.go(g, P.PAGE_ITEMD)
                C.press(g, "right", 0)
                time.sleep(0.3)
            if case.startswith("own"):
                w = struct.pack("<36h", *old_cells(g)).ljust(P.LIST_NAME, b"\0") + b"Meins".ljust(16, b"\0") + struct.pack("<H", 1)
                g.write(g.gp + P.ITML_SLOTS, w)
                if case == "own":
                    for off in (P.ITEM_PRESET_VALUE, P.ITML_LAST):
                        C.set_i32(g, off, P.LIST_OWN0)
            state = C.gp_i32(g, P.ITEM_PRESET_VALUE), old_cells(g)
            g.start_time_trial(2, 3, mode=1)
            time.sleep(1.0)
        finally:
            g.kill()
    finally:
        open(path, "wb").write(new)
    return state


def choose_old(g, entry):
    """Entry `entry` on the old build's list, by its name (the items' order is another one)."""
    want, start = P.C_OLD_NAMES[entry - 1], old_cells(g)
    for _ in range(3):
        its = O.texts(g)
        if want in its:
            C.press(g, "select", its.index(want))
            time.sleep(0.5)
            if C.gp_i32(g, P.ITEM_PRESET_VALUE) == entry and (old_cells(g) != start or any(P.item_preset_block(entry))):
                return
        time.sleep(0.3)
    print("  the old list:", its)
    O.check("the old build: entry %d (%s) chosen, with its values" % (entry, want), (C.gp_i32(g, P.ITEM_PRESET_VALUE), old_cells(g) != start), (entry, True))


def main(build, out, cases):
    os.makedirs(out, exist_ok=True)
    P.C_OLD_NAMES = [P.TEXTS["de"]["itml_names"][p[0]] for p in P.ITEM_PRESETS]
    exe = os.path.join(C.GAME, "again_old.exe")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"),
                    os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
    texts = open(os.path.join(build, "data", "MK2", "text-20.csv"), "rb").read()
    path = os.path.join(C.GAME, "settings.dat")
    for case in cases:
        entry, old = write_old(exe, texts, case)
        mark = struct.unpack_from("<I", open(path, "rb").read(), P.ITEMS3_MARK - 4)[0]
        print("== %s: the old save has the marker %s, entry %d" % (case, struct.pack("<I", mark).decode(), entry), flush=True)
        slot = as_new(old)
        want = list(P.item_preset_values(entry)) if 0 < entry < P.ITML_N else slot
        size = os.path.getsize(path)
        for again in range(2):
            g = O.start("itml", restore=False)
            try:
                O.go(g, P.PAGE_ITML)
                got = [C.gp_i32(g, P.ITEM_CELL_VALUES + 4 * k) for k in range(len(P.ITEM_CELLS))]
                O.check("%s, start %d: the entry" % (case, again + 1), C.gp_i32(g, P.ITEM_PRESET_VALUE), entry)
                O.check("... its values%s" % ("" if want == slot else " (%d cells other than in the old build)" % sum(
                    a != b for a, b in zip(want, slot))), got, want)
                O.check("... own settings for the highscores, before and after",
                        [model.opp_custom(peritem=1, cells=c, block=g.read(g.gp + P.var_block(0), P.VAR_BLOCK)) for c in (slot, got)], [entry != 1] * 2)
                if 0 < entry < P.ITML_N:
                    O.check("... its variants", g.read(g.gp + P.var_block(0), P.VAR_BLOCK), P.item_preset_block(entry))
                if case.startswith("own"):
                    O.check("... own slot 1", O.List("itml").slot(g, 0)[:2], (slot, b"Meins"))
                O.go(g, P.PAGE_ITEMS)
                print("  the tab:", [t for t in O.texts(g) if t][:4], flush=True)
                if not again:
                    g.shot(os.path.join(out, "again_%s.png" % case))
                    g.start_time_trial(2, 3, mode=1)
                    time.sleep(1.0)
            finally:
                g.kill()
        O.check("settings.dat keeps its size", os.path.getsize(path), size)
    C.restore()
    print("RESULT", "ok" if not O.FAILS else "FAIL: %d" % len(O.FAILS))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:] or ["8", "9", "10", "11", "changed", "own", "own9"])
