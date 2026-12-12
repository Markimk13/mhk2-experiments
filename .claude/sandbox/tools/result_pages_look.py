"""The result pages of a championship with more karts, without a race (under a minute; the full
check with races is karts_champ.py): made-up standings for N karts go into the kart fields
(KART_MEM), then a result page opens straight from the main menu. Pictures: the page, the page
number selected (one pair of arrows), and after each "menu right" / "menu left"; checks that the
page turns and stops at the first and the last page.

usage: result_pages_look.py <out dir> [karts] [page hex] [exe] [--base hex]
  karts default 13, page default 12 (final standings; 10 race result, 11 standings),
  exe default ghosttest.NEW_EXE (setup_sandbox.py builds it), base default 8D0000 (E2E_PLANNERS)
"""
import os
import re
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classtest as C
import ghostlib as G
import ghosttest as T
import optest as O
import patch_200cc as P

problems = []


def check(cond, msg):
    print("  %s %s" % ("ok  " if cond else "FAIL", msg), flush=True)
    if not cond:
        problems.append(msg)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    base = 0x8D0000
    if "--base" in sys.argv:
        base = int(sys.argv[sys.argv.index("--base") + 1], 16)
        args.remove(sys.argv[sys.argv.index("--base") + 1])
    out = args[0]
    karts = int(args[1]) if len(args) > 1 else 13
    page = int(args[2], 16) if len(args) > 2 else 0x12
    exe = args[3] if len(args) > 3 else T.NEW_EXE
    os.makedirs(out, exist_ok=True)
    at, a = {}, base
    for name, size in P.KART_MEM:
        at[name] = a
        a += size

    T.restore()
    g = G.Game(exe)
    try:
        def put(name, fmt, values):
            g.write(at[name], struct.pack("<%d%s" % (len(values), fmt), *values))

        def km(name):
            return struct.unpack("<i", g.read(at[name], 4))[0]

        order = list(range(karts))
        put("km_humans", "i", [1])
        put("km_n", "i", [karts])
        put("km_pts", "i", [10 * (karts - k) for k in range(karts)])
        put("km_tot", "f", [300.0 + 5 * k for k in range(karts)])
        put("km_order", "i", order)
        put("km_rank", "i", order)
        put("km_time", "f", [75.0 + k for k in range(karts)])
        put("km_page", "i", [0])
        put("km_sel", "i", [0])
        pages = (karts - 1 + 5) // 6
        g.page(page)
        time.sleep(0.8)
        check(g.menu_state() == page, "page %02X open (state %02X)" % (page, g.menu_state()))

        def names():
            return [re.sub(r"<[^>]*>", "", t) for _, _, t in C.items(g, raw=True)]

        def shot(tag):
            path = os.path.join(out, "p%02X_%s.png" % (page, tag))
            g.shot(path)
            print("  picture %s: %s" % (path, " | ".join(t for t in names() if t.strip())[:300]), flush=True)

        btn = km("km_btn")
        shot("1")
        if pages <= 1:
            check(not any(re.fullmatch(r"\D*\d+ / \d+\D*", t) for t in names()), "one page: no page number")
            return
        check(re.fullmatch(r"\D*1 / %d\D*" % pages, names()[btn]), "the page number at item %d" % btn)
        sel = g.u32(g.menu + 0x148)
        g.write(g.menu + 0x148, struct.pack("<i", btn))
        time.sleep(0.3)
        shot("sel")
        g.write(g.menu + 0x148, struct.pack("<i", sel))
        time.sleep(0.3)

        def press(key):
            g.write(O.MENU_INJ + 4 * O.KEYS[key], struct.pack("<f", 1.0))
            time.sleep(0.5)

        for p in range(1, pages):
            press("right")
            check(km("km_page") == p and g.u32(g.menu + 0x148) == sel,
                  "right: page %d (got %d), the selection stays (%d)" % (p, km("km_page"), g.u32(g.menu + 0x148)))
            shot("%d" % (p + 1))
        press("right")
        check(km("km_page") == pages - 1, "right on the last page: stays (page %d)" % km("km_page"))
        for _ in range(pages):
            press("left")
        check(km("km_page") == 0, "left back to the first page and once more: stays (page %d)" % km("km_page"))
        g.page(0)
        time.sleep(0.3)
    finally:
        g.kill()
        print("%d problem(s)" % len(problems))
        for p in problems:
            print("  - " + p)


if __name__ == "__main__":
    main()
