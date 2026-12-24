"""The lines of buttons at the bottom of every page (1.14, #41), for the rule of left and right from a button alone in its line. Belongs in .claude/sandbox/tools/.

usage: button_lines.py <out dir>     (ghost_new.exe) prints each page's buttons as lines "y: x item, ..." """
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classtest as C   # noqa: E402
import doc_shots as D   # noqa: E402
import ghosttest as T   # noqa: E402
import mouse_pages as M   # noqa: E402

P = C.P


def lines(its):
    """[(y, [(x, item), ...]), ...] of the shown buttons, from top to bottom."""
    out = []
    for n, (t, x, y) in sorted(enumerate(its), key=lambda e: (e[1][2], e[1][1])):
        if t == 1:
            if not out or abs(out[-1][0] - y) > P.GRID_ROW_TOL:
                out.append((round(y), []))
            out[-1][1].append((round(x), n))
    return [(y, sorted(row)) for y, row in out]


def main():
    os.makedirs(sys.argv[1], exist_ok=True)
    C.restore()
    with open(os.path.join(T.GAME, D.P.STR_CHL_FILE), "wb") as f:
        for seed, medal in D.SAVED:
            f.write(D.entry(seed, medal))
    g = C.G.Game(C.NEW_EXE)
    try:
        M.ready(g)
        pages = dict(M.OPEN(), **{"Stärken": P.PAGE_ITEMX, "Frage": P.PAGE_CONF, "Name": P.PAGE_NAME})
        for name, page in pages.items():
            if name != "?":
                show(g, name, page)
    finally:
        g.kill()
        C.restore()


def show(g, name, page):
    try:
        g.page(page)
        time.sleep(0.4)
        if g.menu_state() != page:
            return print("%02X %-16s not there (%X)" % (page, name, g.menu_state()))
        low = [(y, row) for y, row in lines(M.places(g))]
        print("%02X %-16s %s" % (page, name, "  |  ".join("%d: %s" % (y, " ".join("%+d(%d)" % r for r in row)) for y, row in low[-7:])), flush=True)
    except Exception as e:                       # a page that needs a race
        print("%02X %-16s %r" % (page, name, e), flush=True)


if __name__ == "__main__":
    main()
