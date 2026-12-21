"""Karts whose place jumps outside of a reset: what the animations before and after the jump are. Sandbox only; no keyboard, focus
or mouse. Belongs in .claude/sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_jump.py <build dir> <out dir> <races> [--track 7] [--karts 31] [--size 200] [--str 200] [--preset Wahnsinn] [--secs 45] [--old 1]
Races as they are (nothing fired or moved). A jump: more than 12 units in one frame of the race clock. If the set-back (20) or the
landing (7) follows within 0.1 s, it is the game's reset, seen one frame before its animation. Also every kart faster than 150 units/s: where, how steep, how far below the track, for how long.
--old 1: a build before the variants (the walkthrough's older marker). (E2E_PLANNERS)"""
import collections
import math
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402

P, E = B.P, B.E


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


TRACK, KARTS, SIZE, STR, NAME, SECS = (opt("--track", 7), opt("--karts", 31), opt("--size", 200), opt("--str", 200), opt("--preset", "Wahnsinn"),
                                       opt("--secs", 45.0))
if opt("--old", 0):
    from mhk2patch import settings as ST
    ST.TOUR_MAGIC, ST.TOUR_DONE_ALL = P.TOUR_MAGIC2, P.TOUR_DONE_ALL & ~(1 << P.TOUR_VARS)       # (ghosttest.tour_complete)
g = B.Sim(sys.argv[1], 60, name="cj_test.exe")
try:
    for race in range(int(sys.argv[3])):
        cs = g.race(B.settings(track=TRACK, cls=5, mode=1, karts=KARTS, tuning=list(dict(P.TUNE_PRESETS)[NAME]), respawn=30,
                               sizes=[P.char_size_pack(SIZE, STR) if STR else SIZE] * 8))
        E.take_over(g, 0)
        off = P.CAR_VELOCITY
        last, watch, count, notes, fastest = {}, {}, collections.Counter(), [], 0
        t0 = g.race_time()
        low, fast = min(g.vec(c + 0x10)[1] for c in cs), {}
        while g.race_time() - t0 < SECS:
            t = g.race_time()
            for k, c in enumerate(cs):
                raw = g.read(c, 0x2C0)
                p, a = struct.unpack_from("<3f", raw, 0x10), struct.unpack_from("<i", raw, 0x29C)[0]
                sp = math.dist((0, 0, 0), struct.unpack_from("<3f", raw, off))
                fastest = max(fastest, sp)
                if sp > 150:
                    v = struct.unpack_from("<3f", raw, off)
                    e = fast.setdefault(k, dict(t=t, at=[round(x, 1) for x in p], v=[round(x) for x in v], top=0, y=p[1], end=t, a=a))
                    if t - e["end"] < 1:
                        e.update(top=max(e["top"], sp), y=min(e["y"], p[1]), end=t)
                q = last.get(k)
                w = watch.get(k)
                if w:
                    if a != w["then"][-1][1]:
                        w["then"].append((round(t - w["t"], 3), a))
                    if t - w["t"] > 0.1:
                        kind = "reset" if any(x in (20, 7) for _, x in w["then"]) else "JUMP"
                        count[kind] += 1
                        if kind == "JUMP" and len(notes) < 10:
                            notes.append("kart %d %.1f units at %.2f s, speed %.0f -> %.0f, animation %d then %s, from %s to %s" % (
                                k, w["d"], w["t"], w["v0"], w["v"], w["a"], w["then"], w["from"], w["to"]))
                        del watch[k]
                elif q and a not in (15, 20, 24) and q["a"] not in (15, 20, 24) and 0 < t - q["t"] < 0.1:
                    d = math.dist(p, q["p"])
                    if d > 12 + max(sp, q["v"]) * (t - q["t"]) * 1.5:
                        watch[k] = dict(t=t, d=d, a=q["a"], v0=q["v"], v=sp, then=[(0, a)], **{"from": [round(x, 1) for x in q["p"]], "to": [round(x, 1) for x in p]})
                if not q or t != q["t"]:
                    last[k] = dict(p=p, a=a, t=t, v=sp)
            time.sleep(0.002)
        print("race %d, %s, %s, %d karts, size %d, strength %d: %s, fastest %.0f" % (race, B.TRACKS[TRACK], NAME, len(cs), SIZE, STR, dict(count), fastest), flush=True)
        for n in notes:
            print("     " + n, flush=True)
        for k, e in sorted(fast.items()):
            print("     fast: kart %d from %.2f s for %.2f s, up to %.0f; first at %s with %s, animation %d; lowest y %.0f (the grid's %.0f)" % (
                k, e["t"], e["end"] - e["t"], e["top"], e["at"], e["v"], e["a"], e["y"], low), flush=True)
        g.end()
finally:
    g.kill()
    B.T.restore()
