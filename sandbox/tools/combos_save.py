"""Random saves (combos_rand.py): written by a race start, read after a restart, through the menu pages, raced, written
again; also saves an older build wrote. Sandbox only; no keyboard, focus or mouse. Belongs in sandbox/tools/.

usage: combos_save.py <build dir> <out dir> <seed>[,<seed>...] [--old <old build dir>]      (E2E_PLANNERS: of the build)
Per seed: the settings go into GameParameters, a championship race starts (it writes settings.dat), the game ends;
the file and the next start of the game must hold them; the pages of the settings are opened and left; a race must have
the sizes, strengths, characters, variants of them; the second file must equal the first but for the stats.
--old: the old build writes the first file (values it does not know: at their defaults), this build reads it."""
import os
import random
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import classtest as C  # noqa: E402
import kart_size_test as K  # noqa: E402
import combos_rand as R  # noqa: E402

Q, M, T = R.Q, R.M, C.T if hasattr(C, "T") else K.T
old = None
if "--old" in sys.argv:
    k = sys.argv.index("--old")
    old = sys.argv[k + 1]
    del sys.argv[k:k + 2]
build, outdir, seeds = sys.argv[1:4]
base = int(os.environ["E2E_PLANNERS"], 16)
os.makedirs(outdir, exist_ok=True)
SAVE = os.path.join(T.GAME, "settings.dat")
bad = 0


def check(cond, what):
    global bad
    print(("  ok   " if cond else "  FAIL ") + what, flush=True)
    bad += not cond


def prep(src, name):
    exe = os.path.join(T.GAME, name)
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(src, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    return exe


def race(g, cls):
    g.write(g.gp + 0x10, struct.pack("<i", cls))
    g.write(g.gp + C.UNLOCKED, struct.pack("<i", 5))
    g.start_time_trial(cls, 3, mode=1)
    t0 = time.time()
    while g.race_time() < 0.5 and time.time() - t0 < 20:
        time.sleep(0.02)
    return K.cars(g)


VNAMES = [at(k, item) for at in (Q.vname0_item, Q.vname_item) for k in range(1 + Q.LIST_SLOTS) for item in range(Q.ITEMS_N)]


def one(seed):
    rng = random.Random(seed)
    v = R.settings(rng)
    v[Q.LAPS_VALUE] = R.i32(rng.choice((1, 2, 4, Q.LAPS_MAX)))
    cls = rng.choice((2, 4, 5, 5))
    print("== seed %d, class %d%s" % (seed, cls, ", written by the old build" if old else ""), flush=True)
    if old:                                              # what the old build does not know
        # (a build before the variants / the resets / "Stärke" leaves them out)
        for k in list(v):
            if k in [Q.var_block(n) for n in range(9)] + [Q.ITML_MORE + 2 * n for n in range(Q.LIST_SLOTS)] + [Q.VAR_MARK, Q.VNAME_MARK, Q.ITEMS_ALL_VALUES, Q.RESET_VALUES, Q.LAPS_VALUE, Q.RESET_MARK] + VNAMES:
                del v[k]
        v[Q.TOUR_MARK] = R.i32(Q.TOUR_MAGIC2, Q.TOUR_STEPS, Q.TOUR_DONE_ALL & ~(1 << Q.TOUR_VARS), 0)
        cells = list(struct.unpack("<%di" % len(Q.ITEM_CELLS), v[Q.ITEM_CELL_VALUES]))
        top = lambda k: Q.item_cell_table(Q.ITEM_CELLS[k])[3] * 4 if Q.ITEM_COL_SIZE <= Q.ITEM_CELLS[k][0] < Q.ITEM_COL_LIFE else 10 ** 6
        v[Q.ITEM_CELL_VALUES] = R.i32(*[min(x, top(k)) for k, x in enumerate(cells[:Q.ITEM_CELLS_36])])
        v[Q.ITEMS3_MARK] = R.i32(Q.ITEMS7_OLD)             # the marker of the builds without "Tempo" of the Lenkrakete (1.14-pre219)
    T.restore()
    g = C.G.Game(exe_old if old else exe)
    try:
        g.page(0)
        time.sleep(0.6)
        R.apply(g, v)
        race(g, cls)
    finally:
        g.kill()
    a = open(SAVE, "rb").read()
    d = R.differ(lambda o, n: a[o - 4:o - 4 + n], v)
    check(not d, "the file has the settings%s" % ("" if not d else ": %s" % d[:6]))
    g = C.G.Game(exe)
    try:
        g.page(0)
        time.sleep(0.8)
        skip = (Q.TOUR_MARK, Q.ITEMS3_MARK) if old else ()
        d = R.differ(lambda o, n: g.read(g.gp + o, n), v, skip)
        check(not d, "after a restart%s" % ("" if not d else ": %s" % d[:6]))
        for page in (Q.PAGE_MODE, C.PAGE_CHAMP, Q.PAGE_ERW, C.PAGE_OPP, Q.PAGE_FIGL, Q.PAGE_CHARS, Q.PAGE_ITEMS, Q.PAGE_ITML, Q.PAGE_ITEMD, C.PAGE_CHAMP, 0):
            g.page(page)
            time.sleep(0.45)
            if seed == int(seeds.split(",")[0]):
                g.shot(os.path.join(outdir, "seed%d_page%02X.png" % (seed, page)))
            texts = [C.plain(x) for _, _, x in C.items(g)]
            if any("NOT*FOUND" in x or "%d" in x or "%s" in x for x in texts):
                check(False, "page %02X: %r" % (page, [x for x in texts if "NOT*" in x or "%" in x][:3]))
        d = R.differ(lambda o, n: g.read(g.gp + o, n), v, skip)
        if old:
            speed = Q.ITEM_CELL_VALUES + 4 * Q.ITEM_CELLS_36
            check(struct.unpack("<i", g.read(g.gp + speed, 4))[0] == 100 and not any(g.read(g.gp + Q.ITML_MORE, 2 * Q.LIST_SLOTS)),
                  "... Tempo 100 %%, in the own slots too (%d, %s)" % (struct.unpack("<i", g.read(g.gp + speed, 4))[0], g.read(g.gp + Q.ITML_MORE, 2 * Q.LIST_SLOTS).hex()))
        check(not d, "the pages change nothing%s" % ("" if not d else ": %s" % d[:6]))
        cs = race(g, cls)
        raced(g, cs, v)
    finally:
        g.kill()
    b = open(SAVE, "rb").read()
    st = lambda i: any(lo <= i + 4 < hi for lo, hi in VOLATILE)
    d = [i for i in range(min(len(a), len(b))) if a[i] != b[i] and not st(i)]
    runs = []
    for i in d:
        if runs and i - runs[-1][1] <= 4:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    text = ["%Xh..%Xh: %s -> %s" % (x + 4, y + 4, a[x:y + 1][:12].hex(), b[x:y + 1][:12].hex()) for x, y in runs]
    if old:
        print("  the old build's file and the new one differ at: %s" % (text[:20] or "nothing"))
        check(all(a[SCORES - 4 + 0xB4 * k:SCORES + 0xB0 + 0xB4 * k] == b[SCORES - 4 + 0xB4 * k:SCORES + 0xB0 + 0xB4 * k] for k in range(32) if k % 16 < 8),   # (8..15 of a class: no track, 1.14 keeps markers there)
              "... the first highscore lists are the same")
    else:
        check(len(a) == len(b) and not runs, "the second file equals the first (%d bytes)%s" % (len(b), "" if not runs else ": %s" % text[:8]))


SCORES = 0x234
VOLATILE = [(0x10, 0x74), (0x100, 0x1A8), (0x214, 0x238)]   # the race chosen: class, mode, track; its grid (characters, names)


def raced(g, cs, v):
    """The race of these settings: sizes, strengths, characters on, the variants."""
    fig = struct.unpack("<30i", v[Q.PERCHAR_VALUE])[1:]
    on, sizes, du = fig[14:21], fig[21:28], fig[28]
    n = struct.unpack("<4i", v[Q.OPP_VALUE])[2]
    chars = list(g.read(K.km(base, "km_char"), len(cs)))
    got = list(zip(K.kart_sizes(g, base, len(cs)), K.kart_sizes(g, base, len(cs), "km_str")))
    want = []
    for k in range(len(cs)):
        a, b = Q.char_size_split(du if k == 0 else sizes[chars[k]])
        want.append((a, b or a))
    check(len(cs) == n and got == want, "the race: %d karts, sizes and strengths%s" % (len(cs), "" if got == want and len(cs) == n else " %s, wanted %d %s" % (got[:8], n, want[:8])))
    check(all(on[c] for c in chars[1:]), "only characters that are on")
    cells = v[Q.ITEM_CELL_VALUES]
    cells = (list(struct.unpack("<%di" % (len(cells) // 4), cells)) + [100])[:len(Q.ITEM_CELLS)]
    block = v.get(Q.var_block(0), bytes(Q.VAR_BLOCK))
    miss = []
    for item in range(Q.ITEMS_N):
        data = g.read(K.km(base, "km_var") + Q.VAR_W * item, Q.VAR_W)
        have = [(f[0], f[1], tuple(f[2:2 + len(Q.var_cells(item))])) for f in
                (struct.unpack_from("<6i", data, 4 + Q.VAR_V * k) for k in range(struct.unpack_from("<I", data)[0]))]
        if have != M.var_load(cells, block, item):
            miss.append((item, have, M.var_load(cells, block, item)))
    check(not miss, "the variants of every item%s" % ("" if not miss else ": %s" % miss[:2]))


exe = prep(build, "cs_test.exe")
exe_old = prep(old, "cs_old.exe") if old else None
try:
    for s in seeds.split(","):
        one(int(s))
finally:
    T.restore()
print("RESULT", "ok" if not bad else "FAIL %d" % bad)
sys.exit(1 if bad else 0)
