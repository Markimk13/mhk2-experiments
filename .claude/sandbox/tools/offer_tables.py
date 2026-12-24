"""The table CH_OFFERS of consts/presets.py: the three offers of a random challenge, ROWS trios of presets per track.

    py .claude/sandbox/tools/offer_tables.py [--tables]

Which trios: presets that a daily challenge may have on the track (CH_DAY_PRESETS, CH_PRESET_OUT) and that have medals
there; the slowest lap (CH_PACE_PRESET) at most WIDTH times the fastest; at most one step of the cc ladder and not both of
the TWINS (they feel alike). A preset that finds fewer than FEW trios so gets wider ones, up to WIDTH_MAX, and one that finds
none may have ALIKE ones. Then ROWS of them, a trio several times where a track has few, so that every preset comes up as
evenly as the trios allow. Prints per track how often each preset comes up. --tables prints the table.
The table is part of the draw: new pace measurements do not change it. Run this again only for a new draw version.
"""
import itertools
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import patch_200cc as P

ROWS, WIDTH, WIDTH_MAX, FEW = 32, 1.10, 1.15, 3
NAMES = [name for name, _ in P.TUNE_PRESETS]
LADDER = {NAMES.index(n) for n in ("150 cc", "200 cc", "250 cc", "300 cc")}
TWINS = {NAMES.index(n) for n in ("Rakete", "Formel 1")}


def suitable(track):
    return [k for k in P.CH_DAY_PRESETS if P.CH_PACE_PRESET[track][k] and not P.CH_PRESET_OUT[track] >> k & 1]


def width(track, trio):
    laps = [P.CH_PACE_PRESET[track][k] for k in trio]
    return max(laps) / min(laps)


def alike(trio):
    return len(LADDER & set(trio)) > 1 or TWINS <= set(trio)


def candidates(track):
    """The trios a track may have, and the presets that find none."""
    trios = sorted((width(track, t), t) for t in itertools.combinations(suitable(track), 3))
    trios = [(w, t) for w, t in trios if w <= WIDTH_MAX]
    out = {t for w, t in trios if w <= WIDTH and not alike(t)}
    for k in suitable(track):
        mine = [t for _, t in trios if k in t and not alike(t)] or [t for _, t in trios if k in t]
        have = sum(k in t for t in out)
        for t in mine:
            if have >= FEW:
                break
            if t not in out:
                out.add(t)
                have += 1
    return sorted(out), [k for k in suitable(track) if not any(k in t for t in out)]


def choose(track, trios):
    """ROWS trios, every preset as evenly as possible (a local search, the same on every run)."""
    rnd = random.Random(track)
    presets = sorted({k for t in trios for k in t})

    def cost(rows):
        counts = [sum(k in t for t in rows) for k in presets]
        return (10 * sum(c * c for c in counts) + 6 * sum(rows.count(t) ** 2 for t in trios)
                + sum(2000 * max(0, width(track, t) - WIDTH) for t in rows))

    rows = [trios[i % len(trios)] for i in range(ROWS)]
    best, changed = cost(rows), True
    while changed:
        changed = False
        for i in rnd.sample(range(ROWS), ROWS):
            for t in trios:
                old, rows[i] = rows[i], t
                c = cost(rows)
                if c < best - 1e-9:
                    best, changed = c, True
                else:
                    rows[i] = old
    rnd.shuffle(rows)
    # the order in a trio: every preset about as often in each place
    place, out = {k: [0, 0, 0] for k in presets}, []
    for t in rows:
        p = min(itertools.permutations(t), key=lambda p: (sum(place[k][i] for i, k in enumerate(p)), p))
        for i, k in enumerate(p):
            place[k][i] += 1
        out.append(p)
    return out


def main():
    tables = []
    for track in range(len(P.CH_PATHS)):
        trios, none = candidates(track)
        rows = choose(track, trios)
        tables.append(rows)
        print("track %d: %d trios, %d used, width up to %.3f, %d rows above %.2f; no partner: %s" % (
            track, len(trios), len({frozenset(t) for t in rows}), max(width(track, t) for t in rows),
            sum(width(track, t) > WIDTH for t in rows), WIDTH, ", ".join(NAMES[k] for k in none) or "-"))
        print("   " + ", ".join("%s %d %%" % (NAMES[k], round(100 * sum(k in t for t in rows) / ROWS))
                                for k in suitable(track) if k not in none))
    if "--tables" in sys.argv:
        print("CH_OFFERS = (")
        for rows in tables:
            texts = ["(%s)" % ", ".join(map(str, t)) for t in rows]
            for i in range(0, ROWS, 8):
                print("    " + ("(" if not i else " ") + ", ".join(texts[i:i + 8]) + ("," if i + 8 < ROWS else "),"))
        print(")")


if __name__ == "__main__":
    main()
