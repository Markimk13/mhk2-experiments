"""Random settings of "Gegner", "Fahrer", "Items" with variants, the tuning class and the own slots, as bytes for
GameParameters or settings.dat (combos_save.py, combos_champ.py, combos_challenge.py). Belongs in sandbox/tools/."""
import os
import struct
import sys

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "..", "..", "tools"))
sys.path.insert(0, TOOLS)
import mhk2patch.consts as Q  # noqa: E402
from mhk2patch import model as M  # noqa: E402

i32 = lambda *v: struct.pack("<%di" % len(v), *v)


def step(rng, row):
    lo, hi, st, std = row
    return rng.choice((std, lo, hi, rng.randrange(lo, hi + 1, st)))


def variants(rng, item, n):
    cuts = sorted([0, 100] + [rng.randrange(5, 100, 5) for _ in range(n - 1)])
    out = []
    for a, b in zip(cuts, cuts[1:]):
        out.append((b - a, Q.look_num(rng.choice(Q.VAR_NEW_LOOKS), rng.randint(1, Q.NUM_MAX)), tuple(step(rng, Q.item_cell_table(Q.ITEM_CELLS[k])) for k in Q.var_cells(item))))
    return out


def items_values(rng):
    """(cells, block)"""
    cells = [step(rng, Q.item_cell_table(c)) for c in Q.ITEM_CELLS]
    block = bytes(Q.VAR_BLOCK)
    for item in range(Q.ITEMS_N):
        n = rng.randrange(6)
        if n:
            cells, block = M.var_save(cells, block, item, variants(rng, item, n))
    share = [k for k, c in enumerate(Q.ITEM_CELLS) if c[0] == Q.ITEM_COL_SHARE]
    if not any(cells[k] for k in share):
        cells[rng.choice(share)] = 10
    return cells, block


def names(rng, k, cells, block):
    """{offset: bytes}: the names of set k (0 the values now, 1.. own slot k), each only where the variant exists."""
    word = lambda: "".join(rng.choice("ABCxyz 019") for _ in range(rng.randrange(1, Q.VNAME_LEN))).strip().encode()
    out = {}
    for item in range(Q.ITEMS_N):
        n = len(M.var_load(cells, block, item))
        some = [word().ljust(Q.VNAME_LEN, b"\0") if v < n and rng.random() < 0.6 else bytes(Q.VNAME_LEN) for v in range(Q.VAR_MAX)]
        out[Q.vname0_item(k, item)], out[Q.vname_item(k, item)] = some[0], b"".join(some[1:])
    return out


def figures(rng):
    """The 29 values of "Fahrer": tempo, improved, on, size with strength, "Du"."""
    size = lambda: rng.choice(Q.SIZE_STEPS)
    pack = lambda: Q.char_size_pack(size(), rng.choice((0, 25, 100, 400, size())))
    on = [rng.randrange(2) for _ in range(7)]
    on[rng.randrange(7)] = 1
    tempo = [rng.choice((Q.OPP_STANDARD, 50, 100, 150, 200)) for _ in range(7)]
    return tempo + [rng.randrange(2) for _ in range(7)] + on + [pack() for _ in range(8)]


def tune(rng):
    return [step(rng, r) for r in Q.TUNE_ROWS[:Q.PRESET_VALUES]]


def settings(rng, karts=None, perchar=1, peritem=1, slots=True):
    """{offset in GameParameters: bytes}"""
    cells, block = items_values(rng)
    resets = rng.choice((-5, 0, 5, 20, 50)), rng.choice((0, 0, 10, 30)), rng.choice((0, 0, 15, 30))
    out = {
        Q.TUNE_VALUES: i32(*tune(rng)), Q.TUNE_MARK: i32(Q.TUNE_MAGIC), Q.VALUES8_MARK: i32(Q.VALUES8_MAGIC),
        Q.RESET_VALUES: i32(*resets), Q.LAPS_VALUE: i32(Q.LAPS_STD), Q.RESET_MARK: i32(Q.RESET_MAGIC),
        Q.OPP_VALUE: i32(rng.choice((Q.OPP_STANDARD, 50, 100, 200)), rng.randrange(7), karts or rng.randrange(7, 51), rng.randrange(2)),
        Q.OPP_MARK: i32(Q.OPP_MAGIC), Q.NEW_MARK: i32(Q.NEW_MAGIC), Q.STD_MARK: i32(Q.STD_MAGIC),
        Q.KARTS_MARK: i32(Q.KARTS_MAGIC), Q.STARTPOS_MARK: i32(Q.STARTPOS_MAGIC), Q.PRE20_MARK: i32(Q.PRE20_MAGIC),
        Q.PERCHAR_VALUE: i32(perchar, *figures(rng)), Q.CHARS_PRESET_VALUE: i32(0),
        Q.CHARS_MARK: i32(Q.CHARS_MAGIC), Q.CHARS_ON_MARK: i32(Q.CHARS_ON_MAGIC), Q.CHARS_SIZE_MARK: i32(Q.CHARS_SIZE_MAGIC),
        Q.ITEM_RESPAWN_VALUE: i32(rng.randrange(10, 51, 5), rng.randrange(0, 101, 5), peritem), Q.ITEM_CELL_VALUES: i32(*cells),
        Q.ITEM_PRESET_VALUE: i32(0), Q.ITEMS_MARK: i32(Q.ITEMS_MAGIC), Q.ITEMS3_MARK: i32(Q.ITEMS3_MAGIC),
        Q.var_block(0): block, Q.VAR_MARK: i32(Q.VAR_MAGIC), Q.VNAME_MARK: i32(Q.VNAME_MAGIC),
        Q.TOUR_MARK: i32(Q.TOUR_MAGIC, Q.TOUR_STEPS, Q.TOUR_DONE_ALL, 0),
    }
    out.update(names(rng, 0, cells, block))
    out[Q.ROUTES_VALUE] = i32(rng.randrange(2), Q.ROUTES_MAGIC)
    if slots:
        for s in range(Q.LIST_SLOTS):
            name = ("Slot %d %s" % (s, "WWWWWWWWW"[:rng.randrange(9)])).encode()[:15]
            full = rng.random() < 0.7
            v, (c, b) = figures(rng), items_values(rng)
            slot = lambda vals: (struct.pack("<%dh" % min(len(vals), Q.LIST_VALUES), *vals[:Q.LIST_VALUES]).ljust(Q.LIST_NAME, b"\0") + name.ljust(16, b"\0") + struct.pack("<H", 1)
                                 if full else bytes(Q.LIST_SLOT))
            out[Q.FIGL_SLOTS + Q.LIST_SLOT * s] = slot(v)
            out[Q.ITML_SLOTS + Q.LIST_SLOT * s] = slot(c)
            out[Q.ITML_MORE + 2 * s] = struct.pack("<H", c[-1] ^ Q.ITML_MORE_STD if full else 0)      # "Tempo", the 37th value
            out[Q.var_block(1 + s)] = b if full else bytes(Q.VAR_BLOCK)
            out.update(names(rng, 1 + s, c, b) if full else {a: bytes(n) for at in ((Q.vname0_item, Q.VNAME_LEN), (Q.vname_item, Q.VNAME_ITEM)) for a, n in ((at[0](1 + s, i), at[1]) for i in range(Q.ITEMS_N))})
            t = tune(rng)
            out[Q.OWN_BASE + Q.OWN_SLOT * s] = struct.pack("<8H", *t) + name.ljust(16, b"\0") if full else bytes(Q.OWN_SLOT)
        out[Q.OWN_MARK] = i32(Q.OWN_MAGIC)
    out[Q.LIST_MARK] = i32(Q.LIST_MAGIC, Q.CHARS_STD, Q.ITEMS_STD)          # (without it the game makes slot 1 of an old "Eigene")
    out[Q.SIZE_ALL_VALUE] = i32(rng.choice(Q.SIZE_CODES), Q.SIZE_ALL_MAGIC)          # "Größe" of "Gegner"
    out[Q.TRACK_GRAV_VALUE] = i32(rng.choice((0, 0, 50, 75, 150, 200)), Q.TRACK_GRAV_MAGIC)      # "Schwerkraft" of "Strecke"
    out[Q.ITEMS_ALL_VALUES] = i32(*(rng.randrange(0, 401, 25) for _ in Q.ITEMS_ALL_ROWS), Q.ITEMS_ALL_MAGIC)
    return out


def apply(g, values):
    for off, data in values.items():
        g.write(g.gp + off, data)


def differ(read, values, skip=()):
    """Where read(offset, n) is not what values say: [(offset, got, want)]"""
    out = []
    for off, data in sorted(values.items()):
        if off in skip:
            continue
        got = read(off, len(data))
        if got != data:
            k = next(i for i in range(len(data)) if got[i] != data[i])
            out.append(("%Xh+%Xh" % (off, k), got[k & ~3:(k & ~3) + 8].hex(), data[k & ~3:(k & ~3) + 8].hex()))
    return out
