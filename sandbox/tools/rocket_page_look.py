"""The menu around "Tempo" and "Reichweite" of the Lenkrakete (1.14): pictures of its page with each row selected, of "Alle Items"
with "Tempo" selected and of the grid; and "Tempo" in the settings: keys, R, Entf, an own slot, after a restart. Sandbox only.
usage: rocket_page_look.py <out dir>      (MHK2_GAME=game_en for the English pages)"""
import os
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C          # noqa: E402
import items_gridc_look as L   # noqa: E402
import own_slots as O          # noqa: E402
import hotkeys_test as H       # noqa: E402

P, out = C.P, sys.argv[1]
os.makedirs(out, exist_ok=True)
C.restore()
g = C.G.Game(C.NEW_EXE)
speed = lambda: L.cell(g, P.ITEM_COL_SPEED, 0)
try:
    L.setup(g)
    L.open_grid(g, P.ITEMS_STD)
    for item, rows in ((0, 3), (P.ITEMX_ALL, 7)):
        L.goto(g, P.ITEMD_ITEM_STR0 + item)
        L.keys(g, ["select"])
        for k in range(rows):
            if item == 0 or k in (0, rows - 1):
                g.shot(os.path.join(out, "strengths%d_%d.png" % (item, k)))
                print([t for t in L.texts(g) if t], flush=True)
            if k + 1 < rows:
                L.keys(g, ["down"])
        L.keys(g, ["right"] * 2)
        L.check(speed() == (150 if item == 0 else 200), "right, right on Tempo: %d" % speed())
        L.keys(g, ["back"])
        time.sleep(0.4)
    g.shot(os.path.join(out, "grid_tempo.png"))
    lst = O.List("itml")
    values = lst.get(g)
    lst.fill(g, 0, values, b"Schnell")
    values[-1] = 350
    lst.fill(g, 1, values, b"Schneller")
    g.page(P.PAGE_ITML)
    time.sleep(0.5)
    for e, want in ((P.LIST_OWN0, 200), (P.LIST_OWN0 + 1, 350), (P.ITEMS_STD, 100), (5, 200), (6, 50), (7, 150), (P.LIST_OWN0 + 1, 350)):
        C.press(g, "select", lst.item(e))
        time.sleep(0.4)
        L.check((lst.preset(g), speed()) == (e, want), "entry %d: Tempo %d (chosen %d)" % (e, speed(), lst.preset(g)))
    g.start_time_trial(2, 3, mode=1)
    time.sleep(1.0)
finally:
    g.kill()
g = O.start("itml", restore=False)
try:
    lst = O.List("itml")
    O.go(g, P.PAGE_ITML)
    L.check((lst.preset(g), speed()) == (P.LIST_OWN0 + 1, 350), "after a restart: own slot 2, Tempo %d" % speed())
    L.check([lst.slot(g, s)[0][-1] for s in (0, 1)] == [200, 350], "... both slots have their Tempo")
finally:
    g.kill()
    C.restore()
print("RESULT", "ok" if L.OK[0] else "FAIL")
sys.exit(1 if not L.OK[0] else 0)
