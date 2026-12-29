"""The page number of the championship's result pages with more karts (1.14, menu rule 30), without a race and without the user's keys, focus or mouse.
Made-up standings go into the kart fields (KART_MEM), then a result page opens straight from the main menu. The full check with races is karts_champ.py.

usage: result_pages_look.py <build dir> <out dir> [karts:page hex[:class] ...]      (default: 13:10 13:11 13:12 50:12 7:10 7:12; under a minute)

Pictures of each page; checks: left and right turn the pages and stop at the ends, the selection stays on its button; up and down never select the page
number; the mouse on it selects nothing, a click on an arrow turns the page (again and again), one on the number does nothing; Enter then still
presses "Weiter"; one page: no page number."""
import os
import re
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_tabs as TB
import classtest as C
import gametexts
import ghostlib as G
import ghosttest as T

P = C.P
SELECT_READ = 0x00421BDB              # page 10h: InputController::Read("menu select")
CASES = ("13:10", "13:11", "13:12", "50:12", "7:10", "7:12")
problems = []


def check(cond, msg):
    print("  %s %s" % ("ok  " if cond else "FAIL", msg), flush=True)
    if not cond:
        problems.append(msg)


def case(g, out, karts, page, cls=1):
    print("== %d karts, page %02X" % (karts, page), flush=True)
    at = {name: C.km_field(name, C.MOUSE_EXE) for name in ("km_humans", "km_n", "km_pts", "km_tot", "km_order", "km_rank", "km_time", "km_page", "km_sel", "km_btn", "km_resbtn", "km_reshover")}
    put = lambda name, fmt, values: g.write(at[name], struct.pack("<%d%s" % (len(values), fmt), *values))
    km = lambda name: struct.unpack("<i", g.read(at[name], 4))[0]
    sel = lambda: struct.unpack("<i", g.read(g.menu + 0x148, 4))[0]
    items = lambda: C.items(g, raw=True)
    plain = lambda: [re.sub(r"<[^>]*>", "", t) for _, _, t in items()]
    mouse, off, _, click = TB.mouse_tools(g)
    shot = lambda tag: g.shot(os.path.join(out, "k%d_p%02X_%s.png" % (karts, page, tag)))
    off()
    g.write(g.menu + 0x150, struct.pack("<f", 0.0))
    g.page(0)
    time.sleep(0.3)
    put("km_humans", "i", [1])
    put("km_n", "i", [karts])
    put("km_pts", "i", [10 * (karts - k) for k in range(karts)])
    put("km_tot", "f", [300.0 + 5 * k for k in range(karts)])
    put("km_order", "i", range(karts))
    put("km_rank", "i", range(karts))
    put("km_time", "f", [75.0 + k for k in range(karts)])
    put("km_page", "i", [0])
    put("km_sel", "i", [0])
    g.write(g.gp + 0x10, struct.pack("<i", cls))
    pages = (karts - 1 + 5) // 6
    g.page(page)
    time.sleep(0.6)
    check(g.menu_state() == page, "the page is open (%02X)" % g.menu_state())
    shot("1")
    number = [n for n, t in enumerate(plain()) if re.fullmatch(r"\[ *\d+ / \d+ *\]", t)]
    if pages <= 1:
        check(not number, "one page: no page number")
        return
    btn = km("km_btn")
    check(number == [btn] and plain()[btn].strip("[ ]") == "1 / %d" % pages, "the page number at item %d: %r" % (btn, plain()[btn]))
    check(items()[btn][2].count("<color %s255>" % P.CH_ROW_ORANGE) == 2, "both arrows orange: %r" % items()[btn][2])
    buttons = [n for n, (typ, _, _) in enumerate(items()) if typ in (1, 3) and n != btn]
    print("  buttons: %r" % [(n, plain()[n]) for n in buttons])
    # up and down: the buttons only
    seen = []
    for key in ("down",) * (len(buttons) + 1) + ("up",) * (len(buttons) + 1):
        TB.key(g, key)
        seen.append(sel())
    k, want = 0, []
    for step in (1,) * (len(buttons) + 1) + (-1,) * (len(buttons) + 1):
        k = (k + step) % len(buttons)
        want.append(buttons[k])
    check(seen == want, "down and up: only the buttons %r" % seen)
    # left and right, from each button: every page, no further, the selection stays
    for b in buttons:
        g.write(g.menu + 0x148, struct.pack("<i", b))
        time.sleep(0.1)
        got = []
        for key in ("right",) * pages + ("left",) * pages:
            TB.key(g, key)
            got.append((km("km_page"), sel()))
            if b == buttons[0] and key == "right" and len(got) in (1, pages - 1):
                shot("%d" % (len(got) + 1))
        check(got == [(p, b) for p in [*range(1, pages), pages - 1, *range(pages - 2, -1, -1), 0]], "from button %d: right to the last page, left to the first, no further: %r" % (b, got))
    g.write(g.menu + 0x148, struct.pack("<i", buttons[0]))
    time.sleep(0.1)
    # the mouse
    y, spots = (items()[btn][1] + 11) * 0.88, {}
    for dy in (0, -4, 4, 8):
        for x in range(280, 430, 3):
            mouse(float(x), y + dy)
            if km("km_reshover"):
                spots.setdefault(struct.unpack("<i", g.read(g.menu + 0x14C, 4))[0], []).append(float(x))
        if set(spots) == {0, 1, 2}:
            y += dy
            break
        spots = {}
    check(set(spots) == {0, 1, 2}, "the mouse finds the number and both arrows: %r" % {k: (min(v), max(v)) for k, v in spots.items()})
    if set(spots) != {0, 1, 2}:
        return
    mid = {k: sorted(v)[len(v) // 2] for k, v in spots.items()}
    mouse(mid[2], y)
    time.sleep(0.2)
    check(sel() == buttons[0], "the mouse on an arrow: the button keeps the selection (%d)" % sel())
    shot("mouse")
    got = []
    for arrow in (2,) * pages + (1,) * pages:
        mouse(mid[arrow], y)
        time.sleep(0.15)
        click()
        got.append((km("km_page"), sel(), g.menu_state()))
    check(got == [(p, buttons[0], page) for p in [*range(1, pages), pages - 1, *range(pages - 2, -1, -1), 0]], "clicks on the arrows turn the pages, no further: %r" % got)
    mouse(mid[0], y)
    click()
    check((km("km_page"), sel(), g.menu_state()) == (0, buttons[0], page), "a click on the number does nothing")
    mouse(30.0, 30.0)
    click()
    check((km("km_page"), g.menu_state()) == (0, page), "a click beside everything does nothing")
    mouse(mid[2], y)
    g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
    time.sleep(0.2)
    TB.key(g, "down")
    check(sel() in buttons, "down with the mouse on an arrow: a button (%d)" % sel())
    mouse(mid[2], y)
    g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
    time.sleep(3.6)
    check((sel(), km("km_reshover")) == (km("km_resbtn"), 0), "the mouse hides after 3 s: a button is selected (%d)" % sel())
    g.write(g.menu + 0x148, struct.pack("<i", buttons[0]))
    time.sleep(0.1)
    mouse(mid[2], y)
    g.write(C.MOUSE_INJ, struct.pack("<f", 0.0))
    time.sleep(0.2)
    if page == 0x10:                                        # (its "Weiter" gives the points and opens the standings; those of the others leave the menu)
        kept = g.read(SELECT_READ, 5)                       # the game's own read of "menu select", in place of the test build's one-shot
        g.write(SELECT_READ, b"\xE8" + struct.pack("<i", 0x0045C890 - (SELECT_READ + 5)))
        TB.real_press(g, 0x0D)
        time.sleep(0.8)
        g.write(SELECT_READ, kept)
        check(g.menu_state() in (0x11, 0x12) and km("km_page") == 0, "Enter with the mouse on an arrow: 'Weiter' (page %02X)" % g.menu_state())
        shot("enter")


def main():
    build, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    C.MOUSE_EXE = os.path.join(T.GAME, "rpl_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept = gametexts.install(build, T.GAME)
    T.restore()
    g = G.Game(C.MOUSE_EXE)
    try:
        g.write(C.MOUSE_INJ, bytes(12))
        for spec in sys.argv[3:] or CASES:
            karts, page, *cls = spec.split(":")
            case(g, out, int(karts), int(page, 16), *(int(c) for c in cls))
    finally:
        g.kill()
        time.sleep(1.0)
        gametexts.restore(kept)
        T.restore()
    print("%d problem(s)" % len(problems))
    for p in problems:
        print("  - " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
