"""Pictures of the tuning page of 1.13 (all presets at once; sandbox only, no keyboard, focus or mouse).

usage: pick_look.py <out dir> [item ...] [--tune a,b,c,d,e,f,g,h]

Opens the tuning page straight from the main menu, prints its items and saves pick.png, then
selects each given item (the values of that entry show) and saves pick_<item>.png.
"""
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghostlib as G
import ghosttest as T
import classtest as C


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = args[0]
    os.makedirs(out, exist_ok=True)
    T.restore()
    g = G.Game(T.NEW_EXE)
    try:
        C.set_i32(g, 0x10, 5)
        if "--tune" in sys.argv:
            C.set_tune(g, [int(x) for x in sys.argv[sys.argv.index("--tune") + 1].split(",")])
        g.page(C.PAGE_TUNING)
        time.sleep(0.8)
        for n, (typ, y, text) in enumerate(C.items(g)):
            print("%2d  %d  y %d  %r" % (n, typ, y, text))
        print("selected", struct.unpack("<i", g.read(g.menu + 0x148, 4))[0])
        g.shot(os.path.join(out, "pick.png"))
        for item in args[1:]:
            g.write(g.menu + 0x148, struct.pack("<i", int(item)))
            time.sleep(0.5)
            print("item %s:" % item, [t for _, _, t in C.items(g)][-3:-1])
            g.shot(os.path.join(out, "pick_%s.png" % item))
        g.page(0)
    finally:
        g.kill()


if __name__ == "__main__":
    main()
