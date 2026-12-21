"""A save of a build before the variants (1.14-pre140 or older), written by that build, raced by the new one (#43).
Belongs in .claude/sandbox/tools/. No keyboard, focus or mouse.
usage: variants_save.py <old build dir> <old tools dir> <old planners hex> <out dir> [special|chaos|traps|own ...]
(<old tools dir>: `git archive <commit> tools` unpacked, for the old build's layout of the memory; E2E_PLANNERS: the new
build's; ghost_new.exe is the new build)

Per case: "Spezial-Items" 30 % without "Pro Item", the presets Chaos (30 %) and Fallen-Chaos (70 %), own cells with
"Spezial" 30 % everywhere. The old build starts a race with it (it writes settings.dat) and every value that a normal and
a special item has there is read; the new build starts the same race on that save: the same values for "Normal" and
"Spezial", the same chance, the variants open, the cells unchanged."""
import json
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C
import mhk2patch.consts as Q
from mhk2patch import model as M
P = C.P
N = len(Q.ITEM_CELLS)
old_build, old_tools, old_base, out = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), sys.argv[4]
new_base = int(os.environ["E2E_PLANNERS"], 16)
bad = 0


def check(cond, what):
    global bad
    print(("  ok   " if cond else "  FAIL ") + what, flush=True)
    bad += not cond


OLD_MEM = json.loads(subprocess.run(
    [sys.executable, "-c", "import sys,json; sys.path.insert(0,sys.argv[1]); import mhk2patch.consts as Q; print(json.dumps(Q.KART_MEM))",
     old_tools], capture_output=True, text=True, check=True).stdout)


def km(mem, base, name):
    for n, size in mem:
        if n == name:
            return base
        base += size
    raise SystemExit("no " + name)


def f32(g, a, n=1):
    v = struct.unpack("<%df" % n, g.read(a, 4 * n))
    return v if n > 1 else v[0]


def race(g):
    C.set_i32(g, 0x10, 2)
    C.set_i32(g, C.UNLOCKED, 5)
    g.start_time_trial(2, 3, mode=1)
    cm = g.u32(0x5E8520)
    t0 = time.time()
    while f32(g, cm + 0x20) < 0.5 and time.time() - t0 < 20:
        time.sleep(0.02)


SPECIAL_GS = (0x30, 0x34, 0x48, 0x54, 0x60, 0x64)      # what a special item read x 3
OTHER_GS = (0x4C, 0x50, 0x68, 0x6C)                    # the pushes


def old_values(g):
    at = lambda name: km(OLD_MEM, old_base, name)
    gs = g.u32(0x5E8588)
    one = {"gs": [f32(g, gs + o) for o in SPECIAL_GS + OTHER_GS]}
    two = {"gs": [3 * f32(g, gs + o) for o in SPECIAL_GS] + one["gs"][len(SPECIAL_GS):]}
    for name in ("km_hit", "km_hitadd", "km_look", "km_life"):
        v = f32(g, at(name), 8)
        one[name] = two[name] = v
    two["km_look"] = [x * 3 for x in one["km_look"]]
    one["km_lenx"], two["km_lenx"] = f32(g, at("km_lenx"), 8), f32(g, at("km_lensx"), 8)
    one["km_throw"] = two["km_throw"] = [f32(g, at("km_ballk")), f32(g, at("km_holek"))]
    return one, two


def new_values(g, v):
    at = lambda name: km(Q.KART_MEM, new_base, name)
    got = {"gs": [f32(g, at("km_gsv") + Q.GS_ITEMS_END * v + o) for o in SPECIAL_GS + OTHER_GS]}
    for name in ("km_hit", "km_hitadd", "km_look", "km_life", "km_lenx", "km_throw"):
        got[name] = f32(g, at(name) + 32 * v, 8)
    got["km_throw"] = [got["km_throw"][P.PU_BALL], got["km_throw"][P.PU_HOLE]]
    return got


USED = {"km_hit": (0, 1, 4, 5, 6), "km_hitadd": (0, 1, 4, 5), "km_look": (1, 5, 6), "km_life": (4, 5, 6), "km_lenx": (1, 5, 6)}


def same(a, b):
    diff = []
    for name in a:
        for k in USED.get(name, range(len(a[name]))):
            if abs(a[name][k] - b[name][k]) > 1e-4 * max(1, abs(a[name][k])):
                diff.append((name, k, a[name][k], b[name][k]))
    return diff


def case(name):
    std = list(Q.item_std_values())
    cells, peritem, special, entry = std, 1, 0, 0
    if name == "special":
        peritem, special, entry = 0, 30, 1
    elif name in ("chaos", "traps"):
        entry = 7 if name == "chaos" else 11
        cells = list(Q.item_preset_values(entry))
    else:
        for k, c in enumerate(Q.ITEM_CELLS):
            lo, hi, step, s = Q.item_cell_table(c)
            cells[k] = 30 if c[0] == Q.ITEM_COL_SPECIAL else s * 4 if Q.ITEM_COL_SIZE <= c[0] < Q.ITEM_COL_LIFE else std[k]
    print("== " + name, flush=True)
    C.restore()
    g = C.G.Game(os.path.join(C.GAME, "vars_old.exe"))
    try:
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(0)
        time.sleep(0.6)
        w = lambda a, *v: g.write(g.gp + a, struct.pack("<%di" % len(v), *v))
        w(Q.ITEM_RESPAWN_VALUE, 30, special)
        w(Q.ITEM_PERITEM_VALUE, peritem)
        w(Q.ITEM_CELL_VALUES, *cells)
        w(Q.ITEM_PRESET_VALUE, entry)
        w(Q.ITEMS_MARK, Q.ITEMS_MAGIC)
        w(Q.ITEMS3_MARK, Q.ITEMS3_MAGIC)
        w(Q.TOUR_MARK, Q.TOUR_MAGIC2, Q.TOUR_STEPS, Q.TOUR_DONE_ALL & ~(1 << Q.TOUR_VARS), 0)
        race(g)
        one, two = old_values(g)
    finally:
        g.kill()
    d = open(os.path.join(C.GAME, "settings.dat"), "rb").read()
    check(struct.unpack_from("<2I", d, Q.TOUR_MARK - 4) == (Q.TOUR_MAGIC2, Q.TOUR_STEPS), "the old save: marker TOU2, step %d" % Q.TOUR_STEPS)
    check(struct.unpack_from("<I", d, Q.VAR_MARK - 4)[0] != Q.VAR_MAGIC, "... and no variants")
    g = C.G.Game(C.NEW_EXE)
    try:
        g.page(0)
        time.sleep(0.6)
        race(g)
        i32 = lambda a, n: list(struct.unpack("<%di" % n, g.read(g.gp + a, 4 * n)))
        mark, step, done, pend = i32(Q.TOUR_MARK, 4)
        check((mark, step, done >> Q.TOUR_VARS & 1) == (Q.TOUR_MAGIC, Q.TOUR_STEPS, 1), "the new build: TOU3, the variants open (pages waiting: %x)" % pend)
        check(i32(Q.ITEM_CELL_VALUES, N) == list(cells) and i32(Q.ITEM_PRESET_VALUE, 1) == [entry], "the cells and the chosen entry as before")
        check(g.read(g.gp + Q.VAR_MARK, 4) == bytes(4) or not any(g.read(g.gp + Q.var_block(0), Q.VAR_BLOCK)), "its variants are the default ones (marker %s): %s" % (g.read(g.gp + Q.VAR_MARK, 4), g.read(g.gp + Q.var_block(0), 42).hex()))
        chances = [struct.unpack("<I6i6i", g.read(km(Q.KART_MEM, new_base, "km_var") + Q.VAR_W * i, 52)) for i in range(8)]
        want = [special if not peritem else cells[Q.ITEM_CELLS.index((Q.ITEM_COL_SPECIAL, i))] for i in range(8)]
        check([(c[0], c[1], c[7]) for c in chances] == [(2, 100 - s, s) for s in want], "two variants with the chances %s: %s" % (want, [(c[0], c[1], c[7]) for c in chances]))
        for v, was in ((0, one), (1, two)):
            diff = same(was, new_values(g, v))
            check(not diff, "%s: every strength as in the old build (%d values)%s" % (
                ("Normal", "Spezial")[v], sum(len(USED.get(k, x)) for k, x in was.items()), "" if not diff else ": %s" % diff))
    finally:
        g.kill()


os.makedirs(out, exist_ok=True)
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(old_build, "MHK2-XXL.exe"),
                os.path.join(C.GAME, "vars_old.exe"), "60"], check=True, stdout=subprocess.DEVNULL)
for name in sys.argv[5:] or ("special", "chaos", "traps", "own"):
    case(name)
C.restore()
print("RESULT", "ok" if not bad else "FAIL %d" % bad)
