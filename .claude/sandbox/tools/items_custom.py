"""A championship with only the page "Items" changed (#43 point 2) must land in the highscore list of
own settings ("eigene Einstellungen"), not in the usual one. Belongs in .claude/sandbox/tools/.

usage: items_custom.py <build dir> <out dir> <planners hex> [--respawn N] [--special N] [--tracks 0,1,2,3]
       [--peritem [col:item:value]]   ("Pro Item" on: the cells of "Standard", or one cell changed; a time in 1/100 s)

karts_champ.py's championship (e2e_race.py: player 1 driven by the game's computer driver, every
result page): 150 cc, 6 computer karts, every row of "Gegner" stock, "Items" with "Neue Box" N
tenths of a second (default 10 = 1 s) and "Spezial-Items" N % (default 0). At the end: the
highscore entries of player 1 ("Robo...") and the list indexes of the class (usual and custom);
the entry must be in the custom list of the championship.
"""
import os
import struct
import sys

HERE = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, "ghostlib.py")):
    HERE = os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
sys.path.insert(0, HERE)
import classtest as C
import e2e_race as E
import karts_champ as KC
import patch_200cc as P


def main():
    args = sys.argv[1:]
    respawn, special, tracks = 10, 0, "0,1,2,3"
    cells = None
    if "--peritem" in args:
        i = args.index("--peritem")
        cells = list(P.item_std_values())
        if i + 1 < len(args) and args[i + 1].count(":") == 2:
            c, k, v = (int(x) for x in args.pop(i + 1).split(":"))
            cells[P.ITEM_CELLS.index((c, k))] = v
        del args[i]
    for flag in ("--respawn", "--special", "--tracks"):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            del args[i:i + 2]
            if flag == "--respawn":
                respawn = int(v)
            elif flag == "--special":
                special = int(v)
            else:
                tracks = v
    build, out, planners = args
    cls = 2
    result = {"n": 0}
    real_setup = E.setup

    def setup(g, a):
        real_setup(g, a)
        C.set_gegner(g, karts=7)                           # every row of Gegner stock
        g.write(g.gp + P.ITEM_RESPAWN_VALUE, struct.pack("<2i", respawn, special))
        g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))
        if cells:
            g.write(g.gp + P.ITEM_PERITEM_VALUE, struct.pack("<i", 1))
            g.write(g.gp + P.ITEM_CELL_VALUES, struct.pack("<%di" % len(cells), *cells))
            g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))
        print("  Gegner stock; Items: respawn %d, special %d" % (respawn, special), flush=True)

    real_stats = E.stats

    def stats(g):
        s = real_stats(g)
        result["n"] += 1
        if result["n"] >= 2:                               # after the championship
            found = []
            for i in range(60):
                pts, ts, names = C.entry_at(g, i)
                for p, n in zip(pts, names):
                    if n.startswith("Robo"):
                        found.append((i, p, n))
            lists = {(c, cu): P.champ_index(cls, c, cu) for c in (2, 3) for cu in (False, True)}
            print("  highscore entries 'Robo' (index, points, name): %s" % found, flush=True)
            print("  150 cc lists (championship, custom) -> index: %s" % lists, flush=True)
            custom = {i for (c, cu), i in lists.items() if cu}
            usual = {i for (c, cu), i in lists.items() if not cu}
            print("RESULT entry in a custom list: %s, in a usual list: %s" % (
                any(i in custom for i, _, _ in found), any(i in usual for i, _, _ in found)), flush=True)
        return s

    E.setup, E.stats = setup, stats
    sys.argv = [sys.argv[0], build, out, "7", planners, "1:%d:%s" % (cls, tracks)]
    KC.main()


if __name__ == "__main__":
    main()
