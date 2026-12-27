"""Writes or checks a snapshot of challenge draws and medals (draw version 1).

usage: draw_snapshot.py write|check|fixture|offers [file]
2000 random seeds from a fixed generator, each with a preset, and the daily challenges of eight years from 2023 on (key:
seed/day/preset, day 0 = random; the preset of a daily one is -1 here: the day fixes it).
check: a changed draw or medal is printed, to notice a change that nobody wanted; medals may change (pace tables).
fixture: writes tests/fixtures/challenge_draws_v1.json (202 random seeds, 200 days), which the unit tests compare. Version 1
was changed in place for the six-digit seeds and the free choice of preset and driver (1.14, 2026-12-24); write both again after a wanted change of the draw.
offers: writes the three presets of 416 seeds: tests/fixtures/challenge_random_offers_v1.json for Zufall, with the seed's first three
Mixes behind them (challenge_random_offers, challenge_mix_preset), and challenge_offers_v1.json for the months and two players (challenge_offers).
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import patch_200cc as p  # noqa: E402
from mhk2patch import model  # noqa: E402 - where the draw's functions live
import functools  # noqa: E402

for _name in ("challenge_sets", "challenge_pace_cum"):      # slow; the same on every call
    setattr(model, _name, functools.lru_cache(None)(getattr(model, _name)))

DEFAULT = os.path.join(HERE, "..", "work", "chdraw", "snapshot.json")


def seeds():
    rnd = random.Random(7)
    day0 = 154235                      # 2023-04-14 is far enough back; days since 1601
    out = [(rnd.randrange(p.CH_SEED_FIRST, p.CH_SEED_FIRST + p.CH_SEED_COUNT), 0, k % p.CH_N_PRESETS) for k in range(2000)]
    return out + [(p.challenge_daily_seed(d), d, -1) for d in range(day0, day0 + 365 * 8)]


def fixture():
    rnd, day0 = random.Random(7), 155492                      # 2026-09-22
    keys = [(rnd.randrange(100000, 900000), 0) for _ in range(200)] + [(100000, 0), (899999, 0)]
    keys = [(s, d, k % p.CH_N_PRESETS) for k, (s, d) in enumerate(keys)]
    keys += [(p.challenge_daily_seed(d), d, -1) for d in range(day0, day0 + 200)]
    draws = {}
    for s, d, preset in keys:
        t, start, share, char, vals = p.challenge_draw(s, d, preset)
        draws["%d/%d/%d" % (s, d, preset)] = [t, start, share, char, list(vals)]
    about = ("Draws of challenge draw version 1 (six-digit seeds, 1.14), key seed/day/preset (day 0: a random challenge; "
             "preset -1: the day fixes it). "
             "Written by draw_snapshot.py fixture.")
    path = os.path.join(HERE, "..", "..", "tests", "fixtures", "challenge_draws_v1.json")
    with open(path, "w") as f:
        json.dump({"about": about, "draws": draws}, f, separators=(",", ":"))
    print("wrote %d draws to tests/fixtures/challenge_draws_v1.json" % len(draws))


def offers():
    rnd = random.Random(45)
    seeds = sorted({t * 100000 + rnd.randrange(100000) for t in range(1, 9) for _ in range(50)} | {t * 100000 + r for t in range(1, 9) for r in (0, 99999)})
    def with_mixes(s):
        mix = [p.challenge_mix_preset(s)]
        for _ in range(2):
            mix.append(p.challenge_mix_preset(s, mix[-1]))
        return [*p.challenge_random_offers(s), *mix]
    for name, what, of in (("challenge_offers_v1", "that a seed offers as a level of a month or a round of two players", lambda s: list(p.challenge_offers(s))),
                           ("challenge_random_offers_v1", "that a seed offers on Zufall, and its first three Mixes (64 + the tuning set)", with_mixes)):
        about = "The three presets (numbers in TUNE_PRESETS) %s, draw version 1. Written by draw_snapshot.py offers." % what
        with open(os.path.join(HERE, "..", "..", "tests", "fixtures", name + ".json"), "w") as f:
            json.dump({"about": about, "offers": {s: of(s) for s in seeds}}, f, separators=(",", ":"))
        print("wrote the offers of %d seeds to tests/fixtures/%s.json" % (len(seeds), name))


def snap():
    res = {}
    for s, d, preset in seeds():
        t, start, share, char, vals = p.challenge_draw(s, d, preset)
        res["%d/%d/%d" % (s, d, preset)] = {"draw": [t, start, share, char, list(vals)], "medals": list(p.challenge_medals(s, d, preset))}
    return res


def main():
    mode = sys.argv[1]
    path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT
    if mode == "fixture":
        return fixture()
    if mode == "offers":
        return offers()
    now = snap()
    if mode == "write":
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as f:
            json.dump(now, f)
        print("wrote %d seeds to %s" % (len(now), path))
        return
    with open(path) as f:
        old = json.load(f)
    if old.keys() != now.keys():
        raise SystemExit("%s holds other seeds (an older draw): write it again" % path)
    bad_draw = [s for s in old if old[s]["draw"] != now[s]["draw"]]
    bad_med = [s for s in old if old[s]["medals"] != now[s]["medals"]]
    for s in bad_draw[:20]:
        print("draw changed: seed", s, old[s]["draw"], "->", now[s]["draw"])
    print("%d seeds: %d draws changed, %d medals changed" % (len(old), len(bad_draw), len(bad_med)))
    sys.exit(1 if bad_draw else 0)


if __name__ == "__main__":
    main()
