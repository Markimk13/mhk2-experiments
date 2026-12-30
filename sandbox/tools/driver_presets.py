"""The built-in presets of the list of *Fahrer* ("Pro Fahrer", #41) in a test build without keys, focus or mouse (sandbox; belongs
in sandbox/tools/).

usage: driver_presets.py <out dir> list | race[:<entry>...] ...          (E2E_PLANNERS: the hex address the patcher prints)

  list  each entry chosen on the list: its values, green, the description; *Bearbeiten* with its name;
        a picture each (MHK2_GAME=game_en for English, MHK2_LANG for another language).
  race  the entry chosen on the list, a championship race with 20 karts: who drives, the size and the mass of every kart against
        the model, "Tempo" and "Verbessert" as the preset has them; the save read again by a new game."""
import os
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _here)
os.environ.setdefault("E2E_PLANNERS", "8FA000")
import classtest as C          # noqa: E402
import kart_size_test as K     # noqa: E402
import own_slots as O          # noqa: E402
import variants_page as V      # noqa: E402
import zufall_test as Z        # noqa: E402
from mhk2patch import model    # noqa: E402

P, T, check = C.P, O.lines(), O.check
L = O.List("figl")
KARTS = 20


def start(**kw):
    g = O.start("figl", **kw)
    if not kw:
        V.setup(g)
        C.set_i32(g, P.PERCHAR_VALUE, 1)
    return g


def choose(g, e):
    O.go(g, L.page)
    O.press(g, "select", L.item(e))
    check("entry %d (%s): chosen, its values" % (e, T[L.name0 + e]), (L.preset(g), L.get(g)), (e, list(P.char_preset_values(e))))


def test_list(out, *_):
    g = start()
    try:
        for e in range(1, P.FIGL_N):
            choose(g, e)
            check("... its description", O.texts(g)[L.info], O.clean(T[P.TXT_FIGL_INFO0 + e]))
            g.shot(os.path.join(out, "figl%02d.png" % e))
            O.press(g, "select", L.item_edit)
            check("... Bearbeiten: the page with its name", (g.menu_state(), T[L.name0 + e] in " | ".join(O.texts(g))), (L.edit, True))
            g.shot(os.path.join(out, "chars%02d.png" % e))
    finally:
        g.kill()
        C.restore()


def test_race(out, *entries):
    for e in [int(x) for x in entries] or range(P.CHARS_STD + 1, P.FIGL_N):
        g = start()
        try:
            choose(g, e)
            C.set_i32(g, P.KARTS_VALUE, KARTS)
            g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
            cs = Z.start_race(g, 2, 1, 0)
            _, _, tempos, smart, on, sizes, du, strengths = P.CHAR_PRESETS[e - 1]
            table = lambda name: list(g.read(K.km(V.BASE, name), len(cs)))
            chars, got_size, got_str = table("km_char"), [P.size_pct(c) for c in table("km_size")], [P.size_pct(c) for c in table("km_str")]
            check("%d karts" % KARTS, len(cs), KARTS)
            check("... only the drivers that are on", {c for c in chars[1:]} <= {c for c in range(7) if on[c]}, True)
            want = [du if not k else sizes[c] for k, c in enumerate(chars)]
            mass = [strengths[7] if not k else strengths[c] for k, c in enumerate(chars)]
            print("  drivers %s\n  sizes %s\n  masses %s" % (chars, got_size, got_str), flush=True)
            check("... the sizes", got_size, want)
            check("... the masses", got_str, [m if m != P.STR_FOLLOW else w for m, w in zip(mass, want)])
            check("... Tempo, Verbessert during the race", L.get(g), list(P.char_preset_values(e)))
            t0, wall = g.race_time(), time.time()
            while g.race_time() - t0 < 12 and time.time() - wall < 30:
                time.sleep(0.1)
            g.shot(os.path.join(out, "race%02d.png" % e))
            check("... the race runs", g.race_time() - t0 >= 11, True)
        finally:
            g.kill()
        g = start(restore=False)
        try:
            check("... saved and started anew", (L.preset(g), L.get(g)), (e, list(P.char_preset_values(e))))
        finally:
            g.kill()
            C.restore()


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for part in sys.argv[2:] or ["list", "race"]:
        print("== " + part, flush=True)
        name, *rest = part.split(":")
        {"list": test_list, "race": test_race}[name](sys.argv[1], *rest)
    print("RESULT", "ok" if not O.FAILS else "FAIL: %d %s" % (len(O.FAILS), O.FAILS))
