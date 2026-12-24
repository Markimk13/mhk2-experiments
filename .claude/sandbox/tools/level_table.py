"""The table of the 50 levels (consts/levels.py) against the recorded races of the computer karts (1.14, issue #45). No game run.
usage: level_table.py [runs folder] [--md]     (default: .claude/sandbox/runs/medals; the folders pace, rep, rep2 of pace_reach.py)

One line per level: the medal times, the average speed that bronze needs and the kart's top speed (average of the seven drivers), and
what the computer karts drove over that stretch: bronze / their best time, silver / their tenth fastest of a hundred, how many passes.
A level is marked with ! when bronze is less than 10 % slower than their best time or when there are fewer than 4 passes. --md: the
table for the note."""
import functools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pace_passes as PA
from mhk2patch import consts as c, model

for name in ("challenge_pace_cum", "challenge_pace_rows"):
    setattr(model, name, functools.lru_cache(None)(getattr(model, name)))


def main():
    md = "--md" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--md"]
    runs = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(PA.__file__)), "..", "runs", "medals")
    folders = [os.path.join(runs, d) for d in ("pace", "rep", "rep2") if os.path.isdir(os.path.join(runs, d))]
    tracks, bad = [name.rstrip() for name in TRACKS], 0
    if md:
        print("| Level | Seed | Preset | Track | Metres | Gold | Silver | Bronze | Bronze needs | Top speed | Bronze / best pass | Passes |\n" + "| --- " * 12 + "|")
    for n, (seed, k) in enumerate(c.CH_LEVEL_KEYS, 1):
        t, start, share = model.challenge_draw(seed, 0, k)[:3]
        gold, silver, bronze = model.challenge_medals(seed, 0, k)
        metres = share * c.CH_PATHS[t]
        top = sum(model.top_kmh(c.TUNE_PRESETS[k][1], ch) for ch in range(7)) / 7
        karts = PA.karts_of(folders, k, t)
        times = PA.passes(karts, PA.medians(karts), start, share) if karts else []
        reach = bronze / times[0] if times else 0
        tenth = silver / times[len(times) // 10] if times else 0
        mark = "!" if reach < 1.10 or len(times) < 4 else ""
        bad += bool(mark)
        if md:
            print("| %d%s | %d | %s | %s | %.0f | %.2f | %.2f | %.2f | %.0f km/h | %.0f km/h | %.2f | %d |" % (
                n, mark, seed, c.TUNE_PRESETS[k][0], tracks[t], metres, gold, silver, bronze, metres / bronze * 3.6, top, reach, len(times)))
        else:
            print("%2d%1s %6d %-14s %-10s %4.0f m from %2d %%  %5.2f %5.2f %5.2f s  bronze %3.0f km/h of %3.0f  bronze/best %.2f  silver/tenth %.2f  %d passes" % (
                n, mark, seed, c.TUNE_PRESETS[k][0], tracks[t], metres, round(start * 100), gold, silver, bronze, metres / bronze * 3.6, top, reach, tenth, len(times)))
    print("\n%d levels, %d to look at (!)" % (len(c.CH_LEVEL_KEYS), bad))
    sys.exit(1 if bad else 0)


TRACKS = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")

if __name__ == "__main__":
    main()
