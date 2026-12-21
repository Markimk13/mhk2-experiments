"""An item that hits a kart during its fall off the track ("Longer time wins", 2026-12-21): the set-back comes at the later one
of the fall's end ("Runterfall-Zeit") and the hit's ("Treffer", from the hit). Sandbox only; no keyboard, focus or mouse.

usage: fall_hit_test.py <build dir> <out dir> <track>:<fall %>:<Treffer %>[:<karts>[:<mode>[:<class>]]] ... [--secs N] [--seed N] [--twice 1] [--variants 1] [--far 1]
       (E2E_PLANNERS as the patcher prints it)
Karts are set down over the track's water (as combos_fall.py); in each fall an item of the next kind (Lenkrakete, Glibberkugel,
Wurfloch, Fakebox, X-Feld), fired by another kart, is put onto the kart, early (0.15 of its time) or late (0.75); --twice 1: a second
one 0.3 s after the first. The hits are read from the build's log (item_log); one from before the fall that still runs counts too (that order: hit_fall_test.py). Per fall: the time from its start to the set-back
(animation 20) against the rule, whether a second animation played (24, or 15 anew); how far karts rose in the fall, with and without
a hit (no check: they bob, up to 2 units without any).
mode: 1 championship, 3 two players; class 5 the tuning class. Player 1 is kart 0 (it drives by itself).
Printed per kind and time: falls, smallest and largest difference; every difference over 0.1 s ("at the reset plane": earlier than
that by the game's own reset plane, only where the game's times run). --old 1: a build before the rule. --far 1: Ägypten."""
import collections
import math
import os
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402
import topspeed as TS  # noqa: E402
from mhk2patch import model as M  # noqa: E402

P, E = B.P, B.E
KINDS = (P.PU_MISSILE, P.PU_BALL, P.PU_HOLE, P.PU_FAKE, P.PU_XFIELD)
NAMES = {0: "Lenkrakete", 1: "Glibberkugel", 4: "Wurfloch", 5: "Fakebox", 6: "X-Feld"}


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


VARIANTS = opt("--variants", 0)    # 1: every kind has three variants, Treffer as given, 25 % and 300 %
FAR = opt("--far", 0)              # 1: karts are set down over the water from anywhere (Ägypten: one place, few karts pass it)
OLD = opt("--old", 0)              # a build without km_fall
SECS, SEED, TWICE = opt("--secs", 60.0), opt("--seed", 1), opt("--twice", 0)
build, outdir = sys.argv[1:3]
os.makedirs(outdir, exist_ok=True)
rng = random.Random(SEED)


def places(g):
    """Points of the drop meshes: the middles between neighbouring vertices of one height."""
    tr = g.u32(0x5E8500)
    out = []
    for o in range(g.u32(tr + 0x98), g.u32(tr + 0x9C), 4):
        geo = g.u32(g.u32(g.u32(o) + 0x40) + 0x18)
        n, at = g.u32(geo + 0x14), g.u32(g.u32(geo + 0x5C) + 0x14)
        v = list(struct.iter_unpack("<3f", g.read(at, 12 * n)))
        for a, b, c in zip(v, v[1:], v[2:]):
            out.append(tuple(sum(q[i] for q in (a, b, c)) / 3 for i in range(3)))
    return out


def set_down(g, car, x):
    body = g.u32(g.u32(g.u32(car + 0x44) + 0x10) + 4)
    at = TS.find_pos(g.h, body, g.vec(car + 0x10))
    vel = TS.find_vel(g.h, at, g.vec(car + P.CAR_VELOCITY))
    if not vel:
        raise OSError("no velocity found")
    g.write(vel, bytes(12))
    g.write(at, struct.pack("<3f", x[0], x[1] + 1.0, x[2]))


def run(g, track, fall, hit, karts=8, mode=1, cls=5):
    g.write(g.gp + P.FALL_VALUE, struct.pack("<i", fall))
    g.write(g.gp + P.FALL_MARK, struct.pack("<I", P.FALL_MAGIC))
    s, pcts = B.settings(track=track, cls=cls, mode=mode, karts=karts, hit=hit, respawn=600, tuning=[155, 200, 100, 100, 100, 100, 100, 100]), [hit]
    if VARIANTS:
        pcts = [hit, 25, 300]
        for item in KINDS:
            at, vs = P.var_cells(item), []
            for n, pct in enumerate(pcts):
                vs.append(([40, 30, 30][n], n, tuple(pct if P.ITEM_CELLS[c][0] == P.ITEM_COL_HIT else s["cells"][c] for c in at)))
            s["cells"], s["block"] = M.var_save(s["cells"], s["block"], item, vs)
    cs = g.race(s)
    for k in range(2 if mode == 3 else 1):
        E.take_over(g, k)
    pts, char = places(g), [g.i32(c + 0x330) for c in cs]
    f_fall = fall / 100 if cls == 5 else 1.0
    no, good, bad = {c: k for k, c in enumerate(cs)}, collections.Counter(), collections.Counter()
    st = [dict(state="road", free=4 + 0.2 * k, anim=0) for k in range(len(cs))]
    todo, shots, done, stray = [(k, w) for k in KINDS for w in (0.15, 0.75)], [], [], collections.Counter()
    rng.shuffle(todo)
    turn, t0 = 0, g.race_time()
    waiting = []                                     # (kart to hit, kind) for a fired item that is not there yet
    while g.race_time() - t0 < SECS:
        now = g.race_time()
        for e in g.log_items.take():
            k = no.get(e["car"])
            if e["what"] == "create":
                w = next((w for w in waiting if w[1] == e["kind"] and w[2] == k), None)
                if w:
                    waiting.remove(w)
                    q = st[w[0]]
                    if q["state"] == "fall":
                        q["elems"].append((e["elem"], now + 1.0))       # held on the kart until it hits
            elif k is not None:
                if st[k]["state"] == "fall":
                    st[k]["elems"] = [x for x in st[k]["elems"] if x[0] != e["elem"]]
                    if g.i32(e["car"] + 0x274) in (P.PU_SIREN, P.PU_SHIELD):       # (the handler takes no hit)
                        st[k]["guarded"] = True
                        continue
                    st[k]["hits"].append((e["t"], e["kind"], pcts[e["variant"]]))
                else:
                    stray[NAMES.get(e["kind"], e["kind"])] += 1
                    if g.i32(e["car"] + 0x274) not in (P.PU_SIREN, P.PU_SHIELD):
                        st[k]["before"] = e["t"] + M.hit_seconds(e["kind"], pcts[e["variant"]] / 100, char[k])
        for k, c in enumerate(cs):
            q, a = st[k], g.anim(c)
            if q["state"] == "fall":
                y = g.vec(c + 0x10)[1]
                if a != 20:
                    for x in q["elems"]:
                        if now < x[1]:
                            try:
                                g.place(x[0], g.vec(c + 0x10))
                            except (KeyError, OSError):
                                q["elems"] = []
                                break
                    at = g.f(c + 0x2A0)
                    if g.anim(c) == a:                          # (not set back between the reads)
                        q["high"] = max(q["high"], y - q["y"])
                        q["again"] |= a == 15 and at < q["at"] - 0.05
                        q["at"] = at if a == 15 else q["at"]
                    q["seen"].add(a)
                    if q["plan"] and now >= q["plan"][0][0]:
                        _, kind, _ = q["plan"].pop(0)
                        o = next((o for o in rng.sample(range(len(cs)), len(cs)) if o != k and st[o]["state"] == "road" and not g.hit_state(cs[o])), None)
                        if o is not None:
                            g.write(cs[o] + 0x31D, b"\1")
                            g.write(g.km("km_spec") + o, bytes([rng.randrange(len(pcts))]))
                            B.S.fire(g, cs[o], kind)
                            g.write(cs[o] + 0x31D, b"\0")
                            waiting.append((k, kind, o))
                        if q["tries"] < 5:                                  # again when it missed
                            q["tries"] += 1
                            q["again_at"] = (now + 0.4, kind, len(q["hits"]))
                    x = q["again_at"]
                    if x and now >= x[0]:
                        q["again_at"] = None
                        if not any(h[1] == x[1] for h in q["hits"]):
                            q["plan"].insert(0, (now, x[1], 0))
                elif g.race_time() >= q["start"]:
                    end = g.race_time() - q["start"]
                    ends = [M.hit_seconds(P.PU_HOLE, f_fall, char[k])] + [t - q["start"] + M.hit_seconds(kd, pc / 100, char[k]) for t, kd, pc in q["hits"]]
                    if q["held"] > 0 and not (pcts == [100] and f_fall == 1.0):       # a hit from before the fall still ran
                        ends.append(q["held"])
                        stray["hit before the fall"] += 1
                    done.append((k, q["case"], end, max(ends), ends, q["seen"] - {15}, q["again"], q["high"], len(q["hits"]), q["left"], q["guarded"]))
                    waiting[:] = [w for w in waiting if w[0] != k]
                    q.update(state="road", free=now + 4)
                q["left"] = g.f(g.km("km_hitleft") + 4 * k) if a == 15 else q["left"]
            elif a == 15 and q["anim"] != 15 and q["state"] == "put" and "km_fall" in dict(P.KART_MEM) and not OLD and not g.read(g.km("km_fall") + k, 1)[0]:
                stray["dropped into a Wurfloch"] += 1
                q.update(state="road", free=now + 6)
            elif a == 15 and q["anim"] != 15 and q["state"] == "put":
                good[q["put"]] += 1
                kind, w = todo[turn % len(todo)]
                turn += 1
                d = M.hit_seconds(P.PU_HOLE, f_fall, char[k])
                plan = [(now + max(0.0, w * d - 0.05), kind, w)]
                if TWICE:
                    plan.append((plan[0][0] + 0.3, rng.choice(KINDS), w))
                q.update(state="fall", start=now, hits=[], elems=[], guarded=False, tries=0, again_at=None, held=q.pop("before", 0) - now, plan=plan, case=(kind, w), seen=set(), again=False, at=0.0, high=0.0, y=g.vec(c + 0x10)[1], left=0.0)
            elif q["state"] == "put":
                if a == 20 or now - q["t"] > 2.5:
                    bad[q["put"]] += 1
                    q.update(state="road", free=now + 3)
            elif now > q["free"] and a not in (15, 20, 24) and sum(s["state"] != "road" for s in st) < max(1, len(cs) // 2):
                p = g.vec(c + 0x10)
                near = [x for x in pts if math.hypot(x[0] - p[0], x[2] - p[2]) < (9999 if FAR else 90) and (FAR or p[1] - 25 < x[1] < p[1] + 2) and bad[x] <= good[x]]
                if near:
                    x = min(near, key=lambda x: (-min(good[x], 3), rng.random()))
                    try:
                        set_down(g, c, x)
                    except (SystemExit, OSError):
                        continue
                    q.update(state="put", put=x, t=now)
            q["anim"] = a
        time.sleep(0.001)
    stock = pcts == [100] and f_fall == 1.0
    border, wrong, table = 0, [], collections.defaultdict(list)
    rise = [[d[7] for d in done if bool(d[8]) == h] or [0] for h in (False, True)]
    say("     rose at most %.2f without a hit, %.2f with one" % (max(rise[0]), max(rise[1])))
    if stray:
        say("     beside the falls: %s" % dict(stray))
    for k, (kind, w), end, want, ends, seen, again, high, n, left, guarded in done:
        table[(kind, w) if n else ("no hit", 0)].append(end - want)
        note = []
        if abs(end - want) > 0.1:
            if end < want and left <= 0 and (stock or not n) and f_fall == 1.0:
                border += 1                                      # the game's own reset plane, with the game's time
                continue
            note.append("%.2f s, wanted %.2f of %s%s" % (end, want, ", ".join("%.2f" % x for x in ends), ", also a hit on a shield" if guarded else ""))
        if not stock and n and (seen or again):
            note.append("animations %s, drop anew %s, rose %.2f" % (sorted(seen), again, high))
        if note:
            wrong.append("     kart %d%s, char %d, %s at %.2f, %d hits: %s" % (k, " (player)" if k < (2 if mode == 3 else 1) else "", char[k], NAMES[kind], w, n, "; ".join(note)))
    say("%s %s, class %d, Runterfall-Zeit %d %%, Treffer %d %%, %d karts, mode %d: %d falls, %d of them hit (%d of players), at the reset plane %d, wrong %d" % (
        "ok  " if not wrong and (fall == 0 and cls == 5 or any(d[8] for d in done)) else "FAIL", B.TRACKS[track], cls, fall, hit, len(cs), mode, len(done),
        sum(1 for d in done if d[8]), sum(1 for d in done if d[8] and d[0] < (2 if mode == 3 else 1)), border, len(wrong)))
    say("     set down over water %d times, %d of them no fall" % (sum(good.values()) + sum(bad.values()), sum(bad.values())))
    say("     " + ", ".join("%s %s: %d (%+.2f..%+.2f)" % (NAMES.get(k, k), "early" if w < 0.5 else "late", len(v), min(v), max(v))
                            for (k, w), v in sorted(table.items(), key=str) if k != "no hit") + ("; not hit: %s" % dict(collections.Counter(NAMES[d[1][0]] for d in done if not d[8]))))
    for w in wrong[:10]:
        say(w)
    g.shot(os.path.join(outdir, "fh_%d_%d_%d.png" % (track, fall, hit)))
    g.end()
    return len(wrong)


out = open(os.path.join(outdir, "fall_hit.txt"), "a", encoding="utf-8")


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


if __name__ == "__main__":
    g, fails = B.Sim(build, 60, name="fh_test.exe"), 0
    try:
        for spec in sys.argv[3:]:
            fails += run(g, *[int(x) for x in spec.split(":")])
    finally:
        g.kill()
        B.T.restore()
    print("RESULT", "FAIL %d" % fails if fails else "ok")
