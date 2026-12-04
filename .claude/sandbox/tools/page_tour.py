"""Open many menu pages one after another in one test game, print their items and take a picture of
each (sandbox only; no keyboard, no focus, no mouse). For the look of the texts in a language: a
patcher output's text-20.csv goes into the game folder for the run.

usage: page_tour.py <build dir> <out dir> [page hex ...]

Default pages: the main menu pages the patch adds or changes. MHK2_SWITCHES (see
ghosttest.apply_switches) sets switches first. A page that ends the game is reported, and the
tour goes on in a new game.
"""
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghostlib as G
import ghosttest as T
import classtest as C

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x0C, 0x16, 0x17, 0x18, 0x1D, 0x1E, 0x1F, 0x20,
         0x21, 0x22, 0x23, 0x24, 0x25]


def main():
    build, out = sys.argv[1], sys.argv[2]
    pages = [int(p, 16) for p in sys.argv[3:]] or PAGES
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "tour.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"),
                    exe, "60"], check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    keep = texts + ".keep"
    shutil.copyfile(texts, keep)
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    g = None
    try:
        T.restore()
        for p in pages:
            if g is None:
                g = G.Game(exe)
            try:
                g.page(p)
                time.sleep(0.8)
                print("== page %02X, state %02X" % (p, g.menu_state()))
                for n, (typ, y, text) in enumerate(C.items(g)):
                    print("%2d type %d y %4d  %r" % (n, typ, y, text))
                g.shot(os.path.join(out, "page_%02X.png" % p))
                g.page(0)
                time.sleep(0.3)
            except Exception as e:      # the game died or stopped answering
                print("== page %02X: ERROR %r" % (p, e))
                try:
                    g.kill()
                except Exception:
                    pass
                g = None
    finally:
        if g is not None:
            g.kill()
        shutil.move(keep, texts)
        T.restore()


if __name__ == "__main__":
    main()
