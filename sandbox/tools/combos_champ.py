"""karts_champ.py's checks of a whole championship (grid, points, result pages, standings, trophy) with random settings
of combos_rand.py: sizes, strengths, variants, tuning values, the resets. Sandbox only. Belongs in sandbox/tools/.

usage: combos_champ.py <seed> <build dir> <out dir> <karts> <planners hex> [--back] [mode:class:tracks ...]
Before a championship the settings of random.Random(seed) go into GameParameters (karts and "Startplatz" as karts_champ
says); at every race start the raced sizes, strengths and RESET_VALUES are compared, after it the settings must be unchanged."""
import os
import random
import struct
import sys

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import e2e_race as E  # noqa: E402
import karts_champ as KC  # noqa: E402
import kart_size_test as K  # noqa: E402
import combos_rand as R  # noqa: E402

Q = R.Q
seed = int(sys.argv.pop(1))
values = {}
real_setup, real_grid = E.setup, KC.grid_check


def setup(g, a):
    real_setup(g, a)
    opp = g.read(g.gp + Q.KARTS_VALUE, 8)                     # karts_champ's karts and "Startplatz"
    values.clear()
    values.update(R.settings(random.Random(seed), slots=False))
    # a playable race: no values that keep every kart from the finish
    rng = random.Random(seed)
    values[Q.TUNE_VALUES] = R.i32(*rng.choice([p for n, p in Q.TUNE_PRESETS if n not in ("Schnecke", "50 cc")]))
    v = bytearray(values[Q.OPP_VALUE])
    v[8:16] = opp
    values[Q.OPP_VALUE] = bytes(v)
    fig = list(struct.unpack("<30i", values[Q.PERCHAR_VALUE]))
    print("settings of seed %d: tuning %s, resets %s, sizes %s" % (seed, struct.unpack("<8i", values[Q.TUNE_VALUES]),
          struct.unpack("<3i", values[Q.RESET_VALUES]), [Q.char_size_split(x) for x in fig[22:]]), flush=True)
    R.apply(g, values)


def grid_check(g, km, stem):
    cl = E.cars(g)
    race = g.u32(E.CARS)
    places = struct.unpack("<%di" % len(cl), g.read(g.u32(race + 0x48), 4 * len(cl)))
    print("  place kart (x z): " + ", ".join("%d %d (%.1f %.1f)" % ((p, k) + tuple(struct.unpack("<f", g.read(cl[k] + o, 4))[0] for o in (0x10, 0x18)))
                                            for p, k in sorted((p, k) for k, p in enumerate(places))), flush=True)
    real_grid(g, km, stem)
    n = km.n
    fig = struct.unpack("<30i", values[Q.PERCHAR_VALUE])
    chars, humans = g.read(km.at["km_char"], n), km.i("km_humans")
    want = [Q.char_size_split(fig[29] if k < max(humans, 1) else fig[22 + chars[k]]) for k in range(n)]
    got = list(zip(*(map(Q.size_pct, g.read(km.at[x], n)) for x in ("km_size", "km_str"))))
    KC.check(got == [(a, b or a) for a, b in want], "%s: sizes / strengths %s, wanted %s" % (stem, got, want))
    d = R.differ(lambda o, k: g.read(g.gp + o, k), values)
    KC.check(not d, "%s: the settings changed: %s" % (stem, d[:5]))


E.setup, KC.grid_check = setup, grid_check
if __name__ == "__main__":
    sys.exit(KC.main())
