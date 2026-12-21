"""Falls and hits that end early, in races as they are (no kart is moved, no item placed). Sandbox only; no keyboard, focus or
mouse. Belongs in .claude/sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_early.py <build dir> <out dir> <track>[,<track>...] [--fall 400] [--treffer 400] [--karts 50] [--secs 60] [--size N]
Every animation 15 (a fall, or the Wurfloch's hit: km_hitleft of its start tells them apart) and 24 of every kart: its time against
model.hit_seconds. An early end is counted with what ran out: the respawn helper's 1.5 s of a computer kart that faces the wrong way ([car+5Ch]+0Ch), an
X-Feld's brake, another hit, or nothing known. (E2E_PLANNERS)"""
import collections
import math
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402
from mhk2patch import model as M  # noqa: E402

P, E = B.P, B.E


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


FALL, TREFFER, KARTS, SECS, SIZE = opt("--fall", 400), opt("--treffer", 400), opt("--karts", 50), opt("--secs", 60.0), opt("--size", 100)
build, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
g = B.Sim(build, 60, name="ce_test.exe")
g.up = lambda c: struct.unpack("<f", g.read(g.u32(g.u32(c + 0x44) + 0x30) + 0x24, 4))[0]        # y of the body's frame: 1 upright
try:
    for track in [int(x) for x in sys.argv[3].split(",")]:
        g.write(g.gp + P.FALL_VALUE, struct.pack("<i", FALL))
        g.write(g.gp + P.FALL_MARK, struct.pack("<I", P.FALL_MAGIC))
        cs = g.race(B.settings(track=track, cls=5, mode=1, karts=KARTS, tuning=[155, 200, 100, 100, 100, 100, 100, 100], hit=TREFFER,
                               respawn=30, sizes=[SIZE] * 8))
        E.take_over(g, 0)
        left, char = g.km("km_hitleft"), [g.i32(c + 0x330) for c in cs]
        helper = [g.u32(c + 0x5C) for c in cs]
        run, stats, notes = {}, collections.Counter(), []
        t0 = g.race_time()
        while g.race_time() - t0 < SECS:
            now, ls = g.race_time(), struct.unpack("<%df" % len(cs), g.read(left, 4 * len(cs)))
            for k, c in enumerate(cs):
                a = g.anim(c)
                r = run.get(k)
                if r and (a != r["a"] or abs(ls[k] - r["l0"]) > 0.01 and ls[k] > r["l"] + 0.01):
                    del run[k]
                    t, base = now - r["t"], (P.HIT_ANIM_LEN[24][char[k]] if r["a"] == 24 else M.hit_seconds(P.PU_HOLE, 1.0, char[k]))
                    want = base * (1 + r["l0"])
                    kind = "spin" if r["a"] == 24 else "drop"
                    if t > want - 0.15:
                        stats[kind, "whole"] += 1
                    else:
                        why = ("hit again" if a in (15, 24) else "wrong way" if r["back"] > 1.3 else "brake" if r["brake"] else "unknown (then %d)" % a)
                        stats[kind, why] += 1
                        if len(notes) < 12 and why != "hit again":
                            notes.append("%s %s: kart %d %.2f s, wanted %.2f, wrong way %.2f s, moved (%.1f %.1f %.1f) from (%.1f %.1f %.1f), next kart %.1f, up %.2f" % (
                                (kind, why, k, t, want, r["back"]) + (tuple(b - a for a, b in zip(r["p0"], r["p"])) + r["p0"] if r["p0"] else (0,) * 6) + (r["near"], r["up"])))
                if a in (15, 24):
                    r = run.setdefault(k, dict(a=a, t=now, l0=ls[k], l=ls[k], back=0.0, brake=False, p0=None, p=None, near=99))
                    p = g.vec(c + 0x10)
                    if g.anim(c) == a:                           # still in it: not the place after the reset
                        r.update(p=p, p0=r["p0"] or p, near=min([math.dist(p, g.vec(x + 0x10)) for x in cs if x != c] or [99]))
                    r.update(l=ls[k], back=max(r["back"], min(g.f(helper[k] + 0x0C), 9.0)), up=g.up(c), brake=r["brake"] or bool(g.read(c + P.CAR_XFIELD, 1)[0]))
            time.sleep(0.004)
        print("%s, %d karts, size %d, fall %d %%, Treffer %d %%: %s" % (B.TRACKS[track], len(cs), SIZE, FALL, TREFFER,
              ", ".join("%s %s %d" % (a, b, n) for (a, b), n in sorted(stats.items()))), flush=True)
        for n in notes:
            print("     " + n, flush=True)
        g.end()
finally:
    g.kill()
    B.T.restore()
