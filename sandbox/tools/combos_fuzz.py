"""The routines of the item variants against the model with random values, in the running game's menu: var_load, var_save, var_add,
var_delete, var_pct, str_step, vars_custom are called on the game's own thread. Sandbox only; no keyboard, focus or mouse.
Belongs in sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_fuzz.py <build dir> <rounds> [seed]      (E2E_PLANNERS; the build must be of the tools/mhk2patch in this folder)"""
import os
import random
import struct
import sys

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import item_base as B  # noqa: E402
import combos_rand as R  # noqa: E402
import mhk2patch.payload as PAY  # noqa: E402

Q, M = R.Q, R.M
ARGS, BUF, STUB = 0x885900, 0x885A00, 0x885800            # the update check's buffer (used once at the start)
BASE = 0x8C0000
build, rounds = sys.argv[1], int(sys.argv[2])
rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
code, _, L = PAY.build_payload(BASE, (1.468, 1.545), (1.5, 2.0), version="1.14-pre144")
g = B.Sim(build, 60, name="cz_test.exe")


def same_code():
    a = L["var_load"]
    n = L["str_step"] - a
    mem, new = g.read(a, n), code[a - BASE:a - BASE + n]
    return sum(x != y for x, y in zip(mem, new))


def stub():
    """pushad; eax, ecx, edx, ebx, ebp, esi, edi from ARGS; call [ARGS+1Ch]; eax and the flags to ARGS+20h; popad; ret"""
    c = b"\x60"
    for k, op in enumerate((b"\xA1", b"\x8B\x0D", b"\x8B\x15", b"\x8B\x1D", b"\x8B\x2D", b"\x8B\x35", b"\x8B\x3D")):
        c += op + struct.pack("<I", ARGS + 4 * k)
    c += b"\xFF\x15" + struct.pack("<I", ARGS + 0x1C)
    c += b"\xA3" + struct.pack("<I", ARGS + 0x20) + b"\x9C\x8F\x05" + struct.pack("<I", ARGS + 0x24)
    return c + b"\x61\xC3"


T_BASE = None


def call(name, eax=0, ecx=0, edx=0, edi=0):
    g.write(ARGS, struct.pack("<8I", eax & 0xFFFFFFFF, ecx, edx & 0xFFFFFFFF, g.gp, T_BASE, 0, edi, L[name]))
    g.r.call(STUB)
    return struct.unpack("<iI", g.read(ARGS + 0x20, 8))


def pack(vs):
    out = struct.pack("<i", len(vs))
    for c, look, st in vs:
        out += struct.pack("<ii4i", c, look, *(tuple(st) + (0, 0, 0, 0))[:4])
    return out.ljust(Q.VAR_W, b"\0")


def unpack(item):
    d = g.read(BUF, Q.VAR_W)
    n = struct.unpack_from("<i", d)[0]
    m = len(Q.var_cells(item)) if hasattr(Q, "var_cells") else len(M.var_cells(item))
    return [struct.unpack_from("<ii", d, 4 + Q.VAR_V * v) + (struct.unpack_from("<%di" % m, d, 12 + Q.VAR_V * v),) for v in range(max(0, min(n, 5)))]


def variants(item):
    n = rng.randrange(1, 6)
    ch = [rng.choice((0, rng.randrange(0, 101, 5))) for _ in range(n)]
    if rng.random() < 0.3:                                  # together 100, as the builds with chances in percent had them
        cuts = sorted(rng.choice(range(0, 101, 5)) for _ in range(n - 1))
        ch = [b - a for a, b in zip([0] + cuts, cuts + [100])]
    looks = rng.sample([k for k in Q.VAR_NEW_LOOKS], n)
    return [(c, l, tuple(rng.randrange(0, Q.item_cell_table(Q.ITEM_CELLS[k])[1] + 1) for k in M.var_cells(item))) for c, l in zip(ch, (Q.look_num(k, rng.randint(1, Q.NUM_MAX)) for k in looks))]


def cells_block():
    cells = [rng.randrange(0, Q.item_cell_table(c)[1] + 1) if c[0] != Q.ITEM_COL_SPECIAL else rng.randrange(0, 101, 5) for c in Q.ITEM_CELLS]
    block = b"".join(M.var_save(cells, bytes(Q.VAR_BLOCK), i, variants(i))[1][Q.VAR_ITEM * i:Q.VAR_ITEM * (i + 1)] if rng.random() < 0.6 else bytes(Q.VAR_ITEM)
                     for i in range(Q.ITEMS_N))
    return cells, block


bad, done = [], 0


def check(what, got, want, *info):
    global done
    done += 1
    if got != want:
        bad.append(what)
        if bad.count(what) < 4:
            print("FAIL %s: game %s, model %s (%s)" % (what, got, want, info), flush=True)


try:
    diff = same_code()
    print("bytes that differ between this build's code and the exe's: %d" % diff, flush=True)
    if diff > 60:
        raise SystemExit("not the same code: build the exe from this tools/mhk2patch")
    T_BASE = 0
    g.write(STUB, stub())
    # ebp = what tune_base gives
    g.write(STUB + 0x80, b"\x60\xE8" + struct.pack("<i", L["tune_base"] - (STUB + 0x86)) + b"\x89\x2D" + struct.pack("<I", ARGS + 0x28) + b"\x61\xC3")
    g.r.call(STUB + 0x80)
    T_BASE = g.u32(ARGS + 0x28)
    g.write(g.gp + Q.VAR_MARK, struct.pack("<I", Q.VAR_MAGIC))
    CV, BL = g.gp + Q.ITEM_CELL_VALUES, g.gp + Q.var_block(0)
    for _ in range(rounds):
        cells, block = cells_block()
        g.write(CV, struct.pack("<%di" % len(cells), *cells))
        g.write(BL, block)
        fl = call("vars_custom", eax=g.gp)[1]
        check("vars_custom", not fl & 0x40, M.vars_custom(block), block.hex())
        item = rng.randrange(Q.ITEMS_N)
        call("var_load", eax=item, edi=BUF)
        want = M.var_load(cells, block, item)
        check("var_load", unpack(item), [tuple(v) for v in want], item, cells)
        vs = variants(item)
        for _ in range(4):
            g.write(BUF, pack(vs))
            v = rng.randrange(len(vs))
            check("var_pct", call("var_pct", eax=v, edi=BUF)[0], M.var_pct([x[0] for x in vs], v), vs, v)
            if len(vs) < 5 and rng.random() < 0.5:
                g.write(BUF, pack(vs))
                call("var_add", edi=BUF)
                new = [tuple(x) for x in M.var_add(vs)]
                check("var_add", unpack(item), new, vs)
                vs = new
            elif len(vs) > 1 and rng.random() < 0.5:
                g.write(BUF, pack(vs))
                v = rng.randrange(1, len(vs))
                call("var_delete", eax=v, edi=BUF)
                new = [tuple(x) for x in M.var_delete(vs, v)]
                check("var_delete", unpack(item), new, vs, v)
                vs = new
        if rng.random() < 0.3:
            vs = M.var_default(cells, item, rng.randrange(0, 101, 5))
        g.write(BUF, pack(vs))
        call("var_save", eax=item, edi=BUF)
        c2, b2 = M.var_save(cells, block, item, vs)
        check("var_save cells", list(struct.unpack("<%di" % len(cells), g.read(CV, 4 * len(cells)))), list(c2), item, vs)
        check("var_save block", g.read(BL, Q.VAR_BLOCK), b2, item, vs)
        call("var_load", eax=item, edi=BUF)
        check("saved and loaded", unpack(item), [tuple(x) for x in vs], item)
        row = Q.ROW_ITEM_CELL0 + rng.randrange(len(Q.ITEM_CELLS))
        way = rng.choice((1, -1))
        check("str_step", call("str_step", eax=cells[row - Q.ROW_ITEM_CELL0], edx=way, edi=row)[0], M.item_step(row, cells, way), row, way)
    print("RESULT %s: %d calls compared, %d differ %s" % ("ok" if not bad else "FAIL", done, len(bad), {x: bad.count(x) for x in set(bad)}))
finally:
    g.kill()
    B.T.restore()
