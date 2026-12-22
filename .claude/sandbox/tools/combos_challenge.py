"""A challenge while the player's own settings are far from the defaults: challenge_flow.py's checks from the menu to the
menu, and the race itself. Sandbox only; no keyboard, focus or mouse. Belongs in .claude/sandbox/tools/ (MHK2_TOOLS until then).

usage: combos_challenge.py <build dir> <out dir> daily|random [seed]     (E2E_PLANNERS)
  daily, random  random settings (combos_rand.py) of "Gegner", "Figuren", "Items", variants, the resets, own slots; then
           challenge_flow.run; in its race every kart is 100 % / 100 %, the items are the game's; after it nothing changed
(the time of a fall in a challenge: combos_fall.py, mode 4)"""
import os
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F  # noqa: E402
import kart_size_test as K  # noqa: E402
import combos_rand as R  # noqa: E402

Q, M, P = R.Q, R.M, F.P
base = int(os.environ["E2E_PLANNERS"], 16)
km = lambda name: K.km(base, name)
what = sys.argv[3]
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
values = R.settings(random.Random(seed))
values[Q.RESET_VALUES] = R.i32(50, 50, 50)
flow, press = F.run, F.press


def raced(g):
    std = Q.item_std_values()
    F.check("in the challenge's race: size and strength 100 %", (g.read(km("km_size"), 2), g.read(km("km_str"), 2)) == (b"dd", b"dd"),
            "%s %s" % (g.read(km("km_size"), 2).hex(), g.read(km("km_str"), 2).hex()))
    off = []
    for item in range(Q.ITEMS_N):
        d = g.read(km("km_var") + Q.VAR_W * item, 52)
        n, ch, _ = struct.unpack_from("<3i", d)
        st = struct.unpack_from("<%di" % len(Q.var_cells(item)), d, 12)
        w = M.var_default(std, item, special=0)
        if ch != 100 or st != w[0][2]:
            off.append((item, n, ch, st, w[0]))
    F.check("... and the game's items", not off, repr(off[:3]))


def press2(g, item, key=1, wait=1.0):
    n0 = g.init_count()
    press(g, item, key, wait)
    if item == P.CH_ITEM_NEXT and g.menu_state() is not None:
        t0 = time.time()
        while g.init_count() == n0 and time.time() - t0 < 60:
            time.sleep(0.2)
        if g.init_count() != n0:
            time.sleep(0.3)
            raced(g)


def run(g, out, daily):
    g.page(0)
    time.sleep(0.5)
    R.apply(g, values)
    flow(g, out, daily)
    skip = (Q.TUNE_VALUES,)                                   # (a challenge is drawn again at the end)
    d = R.differ(lambda o, n: g.read(g.gp + o, n), values, skip)
    F.check("every setting of the player is as before", not d, repr(d[:6]))


if what in ("daily", "random"):
    F.run, F.press = run, press2
    if what == "random":
        sys.argv.append("--random")
    F.main()
