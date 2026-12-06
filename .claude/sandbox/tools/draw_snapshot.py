"""Writes or checks a snapshot of challenge draws and medals (draw version 1).

usage: draw_snapshot.py write|check [file]
Seeds 0..999, 1000 random seeds from a fixed generator, and the daily seeds of 2026..2030.
A changed draw or medal of a seed is printed; the draw must never change, medals may (pace tables).
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import patch_200cc as p  # noqa: E402
from mhk2patch import model  # noqa: E402 - where the draw's functions live
import functools  # noqa: E402

for _name in ("challenge_sets", "challenge_pace_cum"):      # slow; the same on every call
    setattr(model, _name, functools.lru_cache(None)(getattr(model, _name)))

DEFAULT = os.path.join(HERE, "..", "work", "chdraw", "snapshot.json")


def seeds():
    rnd = random.Random(7)
    day0 = 154235                      # 2023-04-14 is far enough back; days since 1601
    out = list(range(1000)) + [rnd.getrandbits(32) for _ in range(1000)]
    out += [p.challenge_daily_seed(d) for d in range(day0, day0 + 365 * 8)]
    return out


def snap():
    res = {}
    for s in seeds():
        t, start, share, char, vals = p.challenge_draw(s)
        res[str(s)] = {"draw": [t, start, share, char, list(vals)], "medals": list(p.challenge_medals(s))}
    return res


def main():
    mode = sys.argv[1]
    path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT
    now = snap()
    if mode == "write":
        with open(path, "w") as f:
            json.dump(now, f)
        print("wrote %d seeds to %s" % (len(now), path))
        return
    with open(path) as f:
        old = json.load(f)
    bad_draw = [s for s in old if old[s]["draw"] != now[s]["draw"]]
    bad_med = [s for s in old if old[s]["medals"] != now[s]["medals"]]
    for s in bad_draw[:20]:
        print("draw changed: seed", s, old[s]["draw"], "->", now[s]["draw"])
    print("%d seeds: %d draws changed, %d medals changed" % (len(old), len(bad_draw), len(bad_med)))
    sys.exit(1 if bad_draw else 0)


if __name__ == "__main__":
    main()
