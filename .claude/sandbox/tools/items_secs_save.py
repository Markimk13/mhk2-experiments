"""A save of the build before the seconds (#43), written by that build itself, read by the new one. Belongs in
.claude/sandbox/tools/. usage: items_secs_save.py <old build dir> <out dir>
The old build ("Dauer" and "Treffer" in %, marker ITM4; or 4cacc50, both in 1/100 s, ITM5): "Starke Items", on
the Fakebox's page "Treffer" one step up (225 %, or 6.5 s), a race start (the game writes settings.dat), the game ends. The new build (ghost_new.exe) on that save:
every cell as model.items_convert says, the same values in own slot 1 (LOT8), ITM6, the pages of the Fakebox and "Alle Items"."""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C
from mhk2patch import model
P = C.P
N = len(P.ITEM_CELLS)
FAKE = 5
ok = True


def check(cond, what):
    global ok
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    ok &= bool(cond)


def cells(g, base=P.ITEM_CELL_VALUES):
    return list(struct.unpack("<%di" % N, g.read(g.gp + base, 4 * N)))


def menu(g):
    C.set_i32(g, 0x10, 2)
    C.set_i32(g, C.UNLOCKED, 5)
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)


def page_of(g, item):
    g.page(P.PAGE_ITEMD)
    time.sleep(0.5)
    C.press(g, "select", P.ITEMD_ITEM_STR0 + item)
    time.sleep(0.5)
    return [t for _, _, t in C.items(g)]


build, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
exe = os.path.join(C.GAME, "secs_old.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
TEXTS = os.path.join(C.GAME, "data", "MK2", "text-20.csv")
new_texts = open(TEXTS, "rb").read()
C.restore()
open(TEXTS, "wb").write(open(os.path.join(build, "data", "MK2", "text-20.csv"), "rb").read())      # (the old exe needs its own texts)
g = None
try:
    g = C.G.Game(exe)
    menu(g)
    C.set_i32(g, P.ITEM_PERITEM_VALUE, 1)
    g.page(P.PAGE_ITML)
    time.sleep(0.5)
    C.press(g, "select", 6)                       # "Starke Items" in the old build's list
    time.sleep(0.4)
    page_of(g, FAKE)
    C.press(g, "right", 1)
    time.sleep(0.4)
    old = cells(g)
    g.start_time_trial(2, 3, mode=1)
    time.sleep(1.0)
finally:
    if g:
        g.kill()
    open(TEXTS, "wb").write(new_texts)
d = open(os.path.join(C.GAME, "settings.dat"), "rb").read()
mark = struct.unpack_from("<I", d, P.ITEMS3_MARK - 4)[0]
check(mark in (P.ITEMS4_OLD, P.ITEMS5_OLD), "the old build's save has the marker %s" % struct.pack("<I", mark).decode())
check(list(struct.unpack_from("<%di" % N, d, P.ITEM_CELL_VALUES - 4)) == old, "with its cells: %s" % old)
g = C.G.Game(C.NEW_EXE)
try:
    menu(g)
    check(C.gp_i32(g, P.ITEMS3_MARK) & 0xFFFFFFFF == P.ITEMS3_MAGIC, "the new build: ITM6")
    check(cells(g) == model.items_convert(old, mark), "cells: %s" % cells(g))
    slot = struct.unpack("<%dH" % N, g.read(g.gp + P.ITML_SLOTS, 2 * N))
    check((list(slot), C.gp_i32(g, P.ITEM_PRESET_VALUE)) == (model.items_convert(old, mark), P.LIST_OWN0),
          "the single Eigene is own slot 1, chosen: %s" % (slot,))
    print("Fakebox:", page_of(g, FAKE)[:3])
    g.shot(os.path.join(out, "fakebox.png"))
    print("Alle Items:", page_of(g, P.ITEMX_ALL)[:6])
    g.shot(os.path.join(out, "all.png"))
finally:
    g.kill()
    C.restore()
print("RESULT", "ok" if ok else "FAIL")
