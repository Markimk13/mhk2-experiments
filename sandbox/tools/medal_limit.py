"""What the medals' full-throttle limit (model.challenge_flat, CH_FLAT_MARGIN) changes, and how close gold is to such a run (sandbox, no game).

usage: medal_limit.py [--month YYYY-MM] [--days N]
The limit: gold is at least CH_FLAT_MARGIN times a run at top speed over the stretch with the standing start and one Turbodose.
Prints the 50 levels (Markdown) with the medals without and with it (* = changed), the stretches of a month that it changes, per preset and
track the share of the draw's stretches that it makes easier with the largest change, and the same for the daily challenges of
N days (default 3000) per driver. "gold / run": gold against the full-throttle run, below CH_FLAT_MARGIN never.
"""
import datetime
import functools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from mhk2patch import consts as c, model

for name in ("challenge_pace_cum", "challenge_pace_rows", "challenge_flat"):
    setattr(model, name, functools.lru_cache(None)(getattr(model, name)))
FLAT = model.challenge_flat
TRACKS = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")


def without(*args):
    """The medals without the limit."""
    model.challenge_flat = lambda *a: (0.0, 0.0)
    try:
        return model.challenge_medals(*args)
    finally:
        model.challenge_flat = FLAT


def run(track, share, col, char=0):
    """The full-throttle run in seconds."""
    pace, start = FLAT(col, char)
    return (share * c.CH_PATHS[track] * pace + start) * c.CH_MEDAL_FACTORS[0] / c.CH_FLAT_MARGIN


def summary(ratios):
    up = [x for x in ratios if x > 1.0005]
    return "%2.0f %% %.2f" % (100 * len(up) / len(ratios), max(ratios))


def main():
    args = sys.argv[1:]
    month = args[args.index("--month") + 1] if "--month" in args else "%d-%02d" % datetime.date.today().timetuple()[:2]
    days = int(args[args.index("--days") + 1]) if "--days" in args else 3000
    print("| Level | Seed | Preset | Track | Metres | Gold / silver / bronze without | with the limit | gold / run |\n" + "| --- " * 8 + "|")
    for n, (seed, k) in enumerate(c.CH_LEVEL_KEYS, 1):
        t, _, share = model.challenge_draw(seed, 0, k)[:3]
        old, new = without(seed, 0, k), model.challenge_medals(seed, 0, k)
        print("| %d%s | %d | %s | %s | %.0f | %.2f / %.2f / %.2f | %.2f / %.2f / %.2f | %.2f |" % (
            n, "*" if new[0] > old[0] else "", seed, c.TUNE_PRESETS[k][0], TRACKS[t], share * c.CH_PATHS[t], *old, *new,
            new[0] / run(t, share, c.CH_SET_COUNT + k)))
    y, m = map(int, month.split("-"))
    print("\nstretches of %s, 30 x 3 offers, changed:" % month)
    for i in range(30):
        seed = model.challenge_month_seed(y * 12 + m - 1, i)
        for k in model.challenge_offers(seed):
            old, new = without(seed, 0, k), model.challenge_medals(seed, 0, k)
            if new[0] > old[0]:
                print("  %2d: %d %s, %s: gold %.2f -> %.2f" % (i + 1, seed, c.TUNE_PRESETS[k][0], TRACKS[int(str(seed)[0]) - 1], old[0], new[0]))
    print("\nmade easier: share of the stretches, largest factor\n| Preset | " + " | ".join(TRACKS) + " |\n" + "| --- " * 9 + "|")
    every = []
    for k in c.CH_PRESETS:
        cells = []
        for t in range(8):
            seeds = range((t + 1) * 100000, (t + 2) * 100000, 997) if c.CH_PACE_PRESET[t][k] else ()
            r = [model.challenge_medals(s, 0, k)[0] / without(s, 0, k)[0] for s in seeds]
            every += r
            cells.append(summary(r) if r else "-")
        print("| %s | %s |" % (c.TUNE_PRESETS[k][0], " | ".join(cells)))
    print("all: %s, lowest %.4f" % (summary(every), min(every)))
    first = (datetime.date(y, m, 1) - datetime.date(1601, 1, 1)).days
    kinds = {}
    for day in range(first, first + days):
        seed = model.challenge_daily_seed(day)
        char, col = model.challenge_day_tuning(day, model.challenge_stretch(seed)[0])
        ratio = model.challenge_medals(seed, day)[0] / without(seed, day)[0]
        kinds.setdefault((char, "set" if col < c.CH_SET_COUNT else "preset"), []).append(ratio)
    print("\ndaily challenges, driver by driver: " + "; ".join("%d %s %s" % (*key, summary(r)) for key, r in sorted(kinds.items())))


if __name__ == "__main__":
    main()
