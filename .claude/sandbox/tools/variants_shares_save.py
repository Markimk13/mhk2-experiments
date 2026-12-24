"""A save of a build whose variants had chances in percent (1.14-pre141 to pre184), raced by the new one (#43 point 3 of
2026-12-23: shares). Belongs in .claude/sandbox/tools/. No keyboard, focus or mouse.
usage: variants_shares_save.py <old tools dir> <out dir> [seed ...]
(<old tools dir>: `git archive 7b5564b tools` unpacked: its model writes the blocks as that build's code did; E2E_PLANNERS:
the new build's; ghost_new.exe is the new build)

Seed 0: a built-in preset with variants; else random variants of every item. The game reads that settings.dat and races:
the same variants, the shares are the percents; after the race the bytes in settings.dat are the old ones and the
chosen preset is still that one."""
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
import variants_page as V
from mhk2patch import model as M

OLD = r"""
import json, random, sys
sys.path.insert(0, sys.argv[1])
import mhk2patch.consts as Q
from mhk2patch import model as M
seed = int(sys.argv[2])
rnd = random.Random(seed)
if not seed:
    entry, cells, block = Q.ITML_N - 1, list(Q.item_preset_values(Q.ITML_N - 1)), Q.item_preset_block(Q.ITML_N - 1)
else:
    entry, cells, block = 0, list(Q.item_std_values()), bytes(Q.VAR_BLOCK)
    for i in range(Q.ITEMS_N):
        n = rnd.randint(1, Q.VAR_MAX)
        cuts = sorted(rnd.randrange(0, 101, 5) for _ in range(n - 1))
        v = [(b - a, rnd.choice(Q.VAR_NEW_LOOKS), tuple(rnd.randrange(0, Q.item_cell_table(Q.ITEM_CELLS[k])[1] + 1) for k in Q.var_cells(i)))
             for a, b in zip([0] + cuts, cuts + [100])]
        cells, block = M.var_save(cells, block, i, v)
print(json.dumps([Q.ITEMS3_MAGIC, entry, cells, block.hex(), [M.var_load(cells, block, i) for i in range(Q.ITEMS_N)]]))
"""


def case(old, out, seed):
    mark, entry, cells, block, want = json.loads(subprocess.run([sys.executable, "-c", OLD, old, str(seed)], capture_output=True, text=True, check=True).stdout)
    block, want = bytes.fromhex(block), [[(c, look, tuple(st)) for c, look, st in v] for v in want]
    saved = cells
    if len(cells) < len(Q.ITEM_CELLS):                        # a build without "Tempo" of the Lenkrakete: 100 % in every variant
        cells = cells + [100]
        want[0] = [(c, look, tuple(st) + (100,)) for c, look, st in want[0]]
    C.restore()
    path = os.path.join(C.GAME, "settings.dat")
    d = bytearray(open(path, "rb").read())
    for off, data in ((Q.LIST_MARK, struct.pack("<I", Q.LIST_MAGIC)), (Q.ITEM_CELL_VALUES, struct.pack("<%di" % len(saved), *saved)), (Q.var_block(0), block), (Q.VAR_MARK, struct.pack("<I", Q.VAR_MAGIC)),
                      (Q.ITEM_RESPAWN_VALUE, struct.pack("<2i", 30, 0)), (Q.ITEM_PERITEM_VALUE, struct.pack("<i", 1)), (Q.ITEM_PRESET_VALUE, struct.pack("<i", entry)),
                      (Q.ITEMS_MARK, struct.pack("<I", Q.ITEMS_MAGIC)), (Q.ITEMS3_MARK, struct.pack("<I", mark))):
        d[off - 4:off - 4 + len(data)] = data
    open(path, "wb").write(d)
    g = C.G.Game(C.NEW_EXE)
    try:
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(Q.PAGE_ITEMS)
        time.sleep(0.6)
        V.check(C.gp_i32(g, Q.ITEM_PRESET_VALUE) == entry and V.cells(g) == cells and V.block(g) == block, "seed %d: the preset, the cells and the variants of the old save %s" % (
            seed, (C.gp_i32(g, Q.ITEM_PRESET_VALUE), entry, [(k, a, b) for k, (a, b) in enumerate(zip(V.cells(g), cells)) if a != b], V.block(g) == block)))
        V.page(g, 5)
        g.shot(os.path.join(out, "seed%d.png" % seed))
        C.set_i32(g, 0x10, 2)
        g.start_time_trial(2, 3, mode=1)
        time.sleep(1.0)
        got = [V.shown(g, i, "km_var") for i in range(Q.ITEMS_N)]
        V.check(got == want, "... in the race the same variants with the same odds, %d%s" % (sum(map(len, got)), "" if got == want else ": %s, wanted %s" % (got, want)))
    finally:
        g.kill()
    d = open(path, "rb").read()
    V.check(d[Q.var_block(0) - 4:Q.var_block(0) - 4 + Q.VAR_BLOCK] == block, "... and settings.dat has the old bytes")
    C.restore()


os.makedirs(sys.argv[2], exist_ok=True)
for n in sys.argv[3:] or ("0", "1", "2"):
    case(sys.argv[1], sys.argv[2], int(n))
print("RESULT", "ok" if V.OK[0] else "FAIL")
