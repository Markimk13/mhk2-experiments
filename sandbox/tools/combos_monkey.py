"""Random clicks on all settings pages: after each one every stored value must be one the pages can set. Sandbox only; no keyboard,
focus or mouse. Belongs in sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_monkey.py <build dir> <out dir> <clicks> [seed] [tour]      (E2E_PLANNERS)
Each round of 150 clicks starts with random settings and own slots (combos_rand.py); a click: a random entry of the page, then
Enter, left or right (now and then Back). A race that starts is left again. Checked: the tuning values, the resets, "Gegner",
"Fahrer" (size, strength, at least one character on), the items' cells, the variants (1 to 5, chances 0 to 100 with the
sum 100, strengths), the same for the eight own slots of each list. A picture every 50 clicks.
tour: each round at a random step of the walkthrough, with random parts of the tuning class open."""
import os
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import item_base as B  # noqa: E402
import classtest as C  # noqa: E402
import combos_rand as R  # noqa: E402

Q, M, O = R.Q, R.M, C.O
build, out, clicks = sys.argv[1], sys.argv[2], int(sys.argv[3])
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
os.makedirs(out, exist_ok=True)
PAGES = (Q.PAGE_CHAMP, Q.PAGE_ERW, Q.PAGE_TUNING, Q.PAGE_KART, Q.PAGE_OPP, Q.PAGE_FIGL, Q.PAGE_CHARS, Q.PAGE_ITEMS, Q.PAGE_ITML,
         Q.PAGE_ITEMD, Q.PAGE_ITEMX, Q.PAGE_VARS, Q.PAGE_CONF, Q.PAGE_RESET)
START = PAGES[1:3] + (Q.PAGE_KART, Q.PAGE_OPP, Q.PAGE_FIGL, Q.PAGE_CHARS, Q.PAGE_ITML, Q.PAGE_ITEMD, Q.PAGE_RESET)


def block_errors(cells, block, name):
    bad = []
    for item in range(Q.ITEMS_N):
        n = block[Q.VAR_ITEM * item] & Q.VAR_COUNT_MASK              # (above it: the share of "Normal")
        if n > Q.VAR_MAX:
            bad.append("%s item %d: %d variants" % (name, item, n))
            continue
        vs = M.var_load(cells, block, item)
        if any(not 0 <= v[0] <= 100 for v in vs):
            bad.append("%s item %d: chances %s" % (name, item, [v[0] for v in vs]))
        for v in vs:
            for k, s in zip(Q.var_cells(item), v[2]):
                if not 0 <= s <= Q.item_cell_table(Q.ITEM_CELLS[k])[1]:
                    bad.append("%s item %d: strength %d" % (name, item, s))
    for c, x in zip(Q.ITEM_CELLS, cells):
        lo, hi = Q.item_cell_table(c)[:2]
        if not lo <= x <= hi:
            bad.append("%s cell %s: %d" % (name, c, x))
    return bad


def chars_errors(v, name):
    bad = []
    if any(x not in (0, 1) for x in v[7:21]):
        bad.append("%s switches %s" % (name, v[7:21]))
    if not any(v[14:21]):
        bad.append("%s nobody is on" % name)
    for x in v[21:29]:
        size, strength = Q.char_size_split(x)
        if not (50 <= size <= 200) or strength and not 50 <= strength <= 200:
            bad.append("%s size %X" % (name, x))
    if any(x not in Q.TEMPO_STEPS for x in v[:7]):
        bad.append("%s tempos %s" % (name, v[:7]))
    return bad


def errors(g):
    rd = lambda off, n: struct.unpack("<%di" % n, g.read(g.gp + off, 4 * n))
    bad = []
    for r, x in zip(Q.TUNE_ROWS[:Q.PRESET_VALUES], rd(Q.TUNE_VALUES, Q.PRESET_VALUES)):
        if not r[0] <= x <= r[1]:
            bad.append("tuning %d not in %s" % (x, r[:2]))
    for (lo, hi, step, _), x in zip(Q.RESET_TABLE, rd(Q.RESET_VALUES, 3)):
        if not lo <= x <= hi or x % step:
            bad.append("reset %d" % x)
    karts = rd(Q.KARTS_VALUE, 1)[0]
    if not (karts == Q.KARTS_RANDOM or 2 <= karts <= 50):
        bad.append("karts %d" % karts)
    bad += chars_errors(rd(Q.PERCHAR_VALUE + 4, 29), "now")
    bad += block_errors(rd(Q.ITEM_CELL_VALUES, len(Q.ITEM_CELLS)), g.read(g.gp + Q.var_block(0), Q.VAR_BLOCK), "now")
    for s in range(Q.LIST_SLOTS):
        raw = g.read(g.gp + Q.ITML_SLOTS + Q.LIST_SLOT * s, Q.LIST_SLOT)
        if struct.unpack_from("<H", raw, Q.LIST_NAME + 16)[0]:
            more = struct.unpack("<H", g.read(g.gp + Q.ITML_MORE + 2 * s, 2))[0] ^ Q.ITML_MORE_STD
            bad += block_errors(struct.unpack_from("<%dh" % Q.LIST_VALUES, raw) + (more,), g.read(g.gp + Q.var_block(1 + s), Q.VAR_BLOCK), "slot %d" % s)
        raw = g.read(g.gp + Q.FIGL_SLOTS + Q.LIST_SLOT * s, Q.LIST_SLOT)
        if struct.unpack_from("<H", raw, Q.LIST_NAME + 16)[0]:
            bad += chars_errors(struct.unpack_from("<21h8H", raw), "figures %d" % s)
    return bad


g = B.Sim(build, 60, name="cm_test.exe")
rng, bad, races, seen = random.Random(seed), 0, 0, {}
try:
    C.set_i32(g, C.UNLOCKED, 5)
    C.set_i32(g, 0x10, 2)
    n0, log = g.init_count(), []
    for n in range(clicks):
        if n % 150 == 0:
            R.apply(g, R.settings(rng))
            C.set_i32(g, 0x20, 5)
            if "tour" in sys.argv:
                g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, rng.randrange(Q.TOUR_STEPS + 1), rng.randrange(1 << 12) & Q.TOUR_DONE_ALL, 0))
            g.page(Q.PAGE_CHAMP)
            e = errors(g)
            if e:
                print("the random settings themselves:", e[:4])
        if g.init_count() != n0:                              # a race started: leave it
            races += 1
            t = time.time()
            while g.race_time() < 0.5 and time.time() - t < 60:
                time.sleep(0.1)
            g.end()
            n0 = g.init_count()
            g.page(Q.PAGE_CHAMP)
        page = g.menu_state()
        if page not in PAGES or rng.random() < 0.03:
            g.page(rng.choice(START))
            page = g.menu_state()
        try:
            its = [k for k, (typ, _, _) in enumerate(C.items_once(g, raw=True)) if typ in (1, 3)]
        except (OSError, struct.error):
            continue
        item = rng.choice(its) if its else 0
        key = rng.choice(("select", "select", "left", "right", "left", "right")) if rng.random() > 0.03 else "back"
        g.write(g.menu + 0x148, struct.pack("<i", item))
        g.write(O.MENU_INJ + 4 * O.KEYS[key], struct.pack("<f", 1.0))
        time.sleep(0.1)
        seen[page] = seen.get(page, 0) + 1
        log = (log + ["%02X:%d %s" % (page, item, key)])[-8:]
        e = errors(g)
        if e:
            time.sleep(0.1)
            e = errors(g)                                     # not read in the middle of a change
        if e:
            bad += 1
            print("FAIL after %s: %s" % (log, e[:5]), flush=True)
            R.apply(g, R.settings(rng))
            if bad > 15:
                break
        if n % 50 == 49:
            g.shot(os.path.join(out, "m%d_%04d_%02X.png" % (seed, n, g.menu_state())))
    print("RESULT %s: %d clicks, %d races, pages %s" % ("ok" if not bad else "FAIL %d" % bad, n + 1, races, {"%02X" % k: v for k, v in sorted(seen.items())}))
finally:
    alive = B.G.H.alive()
    g.kill()
    B.T.restore()
print("game alive at the end:", alive)
sys.exit(1 if bad or not alive else 0)
