"""Combinations of item settings in real races, checked by themselves (#43; for hours if you like).

usage: item_matrix.py <build dir> <out dir> [--secs N] [--fps 60|200] [--seed N] [--part k/n]
                      [--random] [--case '<json of one case>'] [--race N]
(E2E_PLANNERS as the patcher prints it; up to three side by side, each takes its own game folder)

One case = one championship race of --race seconds (default 36) with one value per axis of AXES. First the
pairs: a list of cases that holds every pair of values of two axes at least once (the same list
for every process with the same --seed; --part k/n takes every n-th of it from k). Then random cases
until --secs is over (--random: only those). In the race, player 1 stands, then drives slowly,
then the computer drives; all the time player 1 and random computer karts fire random items, normal
and special, forward and behind, besides what they take from the item boxes.

Not failures, but counted: "back" (the game sets a kart back on the track), "weak" (a kart no item has hit is
set back again and again, for example 200 % with Motorkraft 25 %) and "fell" (a kart jumped out of
the track's world and falls: high speeds of extreme tunings, the game has no end for it).

The checks, on the records of item_log.py (every fire and every hit) and on samples of all karts:
  own      a special item (but no Lenkrakete: own_missile.py) hits the kart that fired it within OWNER_GRACE, or a normal Glibberkugel or
           Wurfloch thrown with "Reichweite" below 100 %
  own0     a normal one within 0.1 s (the game's rule: only the distance keeps it away)
  far      an item hits a kart farther away than what is drawn of it plus the kart
  gone     a Wurfloch, Fakebox, X-Feld or Glibberkugel is used up by a kart that is being set back (it takes no hit)
  late     a kart stands or drives deep in a drawn Fakebox or X-Feld, and for 0.1 s nothing hits it
  drawn    less than DRAWN of the points in the discs of large Wurflöcher are black (beside the road
           there can be no ground; item_geo.py compares exactly)
  stuck    a kart still in the state of a hit longer than the longest hit after its last one
  still    a computer kart stays within 3 units for STILL_S seconds outside of a hit
  active   Blaulicht, Schutzschild or Turbodose still active 1 s after their time, or longer than set
  nan      a place or a speed that is no number
  spike    a kart faster than VMAX, or its place jumps, outside of a reset
  life     a placed item older than its Liegezeit, a Glibberkugel older than 21 s
  slots    the physics world's body table is full
  slow     the race clock runs slower than SLOW of the real time
  crash    the game is gone, or does not answer
<out dir>/cases_<seed>_<part>_<fps>.jsonl has one line per case: its settings, counts and failures with the
first examples. item_matrix.py --report <out dir> sums the files up.
"""
import argparse
import glob
import itertools
import json
import math
import os
import random
import struct
import sys
import time

AXES = {
    "track": (0, 1, 2, 3, 4, 5, 6, 7),
    "karts": (7, 31, 50),
    "players": (1, 2),
    "me": (50, 100, 200),                  # "Du"
    "others": (50, 100, 200, 0),           # the characters; 0: 50, 100, 200 in turn
    "special": (0, 100, 50),
    "size": (0, 100, 400),
    "reach": (0, 100, 400),
    "speed": (100, 0, 400, 1200),                           # "Tempo" of the Lenkrakete
    "hit": (0, 100, 400),
    "push": (0, 100, 400),
    "dur": (0, 100, 400),
    "life": (0, 5, 60),
    "respawn": (10, 30, 50),
    "smart": (0, 1),
    "vars": (0, 1),                        # 1: every item has five variants with strengths of their own (variants_of)
    "tuning": ("150", "250", "g25", "g300", "w25", "w400", "m25", "m1000", "max"),
}
BASE8 = (155, 200, 100, 100, 100, 100, 100, 100)
STILL_S, VMAX, SLOW, DRAWN = 12.0, 400.0, 0.8, 0.75
LOOK = {1: 0.51, 5: 0.35 * 2 ** 0.5, 6: 1.38 * 2 ** 0.5}     # the drawn item's farthest point from its middle
KART, MARGIN = 0.6, 0.3
CUBE, DEEP = {5: 0.35, 6: 1.38}, 0.35  # the half sides; how deep in the square the kart (at half its size) is


def inside(raw, kind, k, p, s):
    """Is the kart at p deep in the drawn square of the element (raw: its bytes from +10h; half side x k)?"""
    at, (x, y, z, w) = struct.unpack_from("<3f", raw), struct.unpack_from("<4f", raw, 0x0C)
    h = CUBE[kind] * k
    ux, uz = 1 - 2 * (y * y + z * z), 2 * (x * z - w * y)
    n = math.hypot(ux, uz) or 1
    ux, uz, dx, dz = ux / n, uz / n, p[0] - at[0], p[2] - at[2]
    deep = h - DEEP * min(1, h) + 0.3 * s
    return (raw[0x34] == 1 and abs(dx * ux + dz * uz) < deep and abs(dz * ux - dx * uz) < deep
            and abs(p[1] - 0.285 * (s - 1) - at[1]) < 0.5 * h)


def tuning(name):
    """(class, the eight values or None)"""
    v = list(BASE8)
    if name in ("150", "250"):
        return {"150": 2, "250": 4}[name], None
    if name == "max":
        return 5, [300, 600, 200, 100, 100, 100, 300, 100]
    v[{"m": 1, "w": 3, "g": 7}[name[0]]] = int(name[1:])
    return 5, v


def pairs(rng):
    """Cases that hold every pair of values of two axes."""
    names = list(AXES)
    left = {(a, x, b, y) for a, b in itertools.combinations(names, 2) for x in AXES[a] for y in AXES[b]}
    out = []
    while left:
        best = None
        for _ in range(40):
            a, x, b, y = rng.choice(sorted(left, key=str))
            c = {n: rng.choice(AXES[n]) for n in names}
            c[a], c[b] = x, y
            n = sum((p, c[p], q, c[q]) in left for p, q in itertools.combinations(names, 2))
            if best is None or n > best[0]:
                best = (n, c)
        c = best[1]
        out.append(c)
        left -= {(p, c[p], q, c[q]) for p, q in itertools.combinations(names, 2)}
    return out


def variants_of(P, M, c):
    """Per item its variants (chance, look, strengths): the default ones, or with "vars" four more with strengths of
    their own, the same for the same case."""
    out = []
    rng = random.Random(json.dumps({k: v for k, v in c.items() if k != "vars"}, sort_keys=True))
    s = B_settings(c, 0)
    for item in range(P.ITEMS_N):
        v = M.var_default(s["cells"], item)
        if c.get("vars"):
            strong = [tuple(rng.choice([x for x in range(0, P.item_cell_table(P.ITEM_CELLS[k])[1] + 1, P.item_cell_table(P.ITEM_CELLS[k])[2])
                                        if x <= P.item_cell_table(P.ITEM_CELLS[k])[1] * rng.choice((0.2, 0.4, 1))])
                            for k in P.var_cells(item)) for _ in range(4)]
            v = [(40, P.VAR_LOOK_STD, v[0][2])] + [(15, P.VAR_NEW_LOOKS[k], strong[k]) for k in range(4)]
        out.append(v)
    return out


def to_settings(B, c):
    from mhk2patch import model as M
    s = B_settings(c, c.get("vars"))
    if c.get("vars"):
        for item, v in enumerate(variants_of(B.P, M, c)):
            s["cells"], s["block"] = M.var_save(s["cells"], s["block"], item, v)
    return s


def B_settings(c, _):
    import item_base as B
    cls, tune = tuning(c["tuning"])
    sizes = [c["others"] or (50, 100, 200)[k % 3] for k in range(7)] + [c["me"]]
    return B.settings(track=c["track"], cls=cls, mode=3 if c["players"] == 2 else 1, karts=c["karts"], tuning=tune,
                      sizes=sizes, respawn=c["respawn"], smart=c["smart"], share=10, special=c["special"],
                      **{k: c[k] for k in ("size", "reach", "speed", "hit", "push", "dur", "life")})


class Fails(dict):
    def add(self, what, **info):
        e = self.setdefault(what, [0, []])
        e[0] += 1
        if len(e[1]) < 4:
            e[1].append(info)


def rnd(v):
    return [round(x, 2) for x in v]


def run_case(B, g, c, rng, secs, fault=None, quiet=False):
    P = B.P
    fails, n_fire, n_hit = Fails(), {}, {}
    from mhk2patch import model as M
    g.race(to_settings(B, c))
    P_ = {n: k for k, n in enumerate(P.ITEM_COLS)}
    table = [[{P.ITEM_CELLS[k][0]: x for k, x in zip(P.var_cells(i), v[2])} for v in vs] for i, vs in enumerate(variants_of(P, M, c))]

    def val(kind, v, name):
        """The strength of variant v of an item (100 % where the item has none)."""
        return table[kind][min(v, len(table[kind]) - 1)].get(P_[name], 100)
    if g.lead:
        g.write(g.u32(0x5E8520) + 0x20, struct.pack("<f", g.lead))
    cs = g.cs
    num = {car: k for k, car in enumerate(cs)}
    sizes = [s or 100 for s in B.K.kart_sizes(g, g.base, len(cs))] if g.i32(g.km("km_szon")) else [100] * len(cs)
    dur = {2: 8.0, 3: 15.0, 7: 5.0}
    most_hit = max([25] + [val(k, v, "hit") for k in (0, 1, 4, 5, 6) for v in range(len(table[k]))])
    longest = max(5.0 * most_hit / 100, 1.0) + 2.5        # a hit, an X-Feld's brake and the set-back behind it
    humans = c["players"]
    born = {}
    st = [dict(hit=-99.0, still=None, act=None, p=None, v=0.0, t=0.0, state=False, anim=0, log=[], since=-99.0, fell=False) for _ in cs]
    t0 = g.race_time()
    w0 = time.time()
    driven, gas = False, None
    next_fire, next_el = 0.0, 0.0
    slots = most = back = weak = 0
    drawn = [0, 0]
    low, fell = min(g.vec(car + 0x10)[1] for car in cs), []
    moved = set()
    speeds = {"standing": 0, "slow": 0, "fast": 0}
    last_clock, last_wall, worst = t0, w0, 9.0
    off_v, off_a = P.CAR_VELOCITY, 0x29C
    while True:
        t = g.race_time()
        el = t - t0
        if el > secs:
            break
        now = time.time()
        if now - w0 > secs * 4 + 40:
            fails.add("slow", clock=round(el, 1), wall=round(now - w0, 1))
            break
        if now - last_wall > 3:
            worst = min(worst, (t - last_clock) / (now - last_wall))
            last_clock, last_wall = t, now
        want = 0.0 if el < secs * 0.3 else 0.4
        fresh = False
        if not driven and el > secs * 0.5:
            g.gas()
            for k in range(humans):
                if fault != "still":                     # nobody drives player 1
                    B.E.take_over(g, k)
            driven = fresh = True
        elif not driven and want != gas:
            g.gas(0, 0, want)
            gas = want
        # -- fire --
        if t >= next_fire and not quiet:
            next_fire = t + rng.uniform(0.12, 0.3)
            k = rng.randrange(humans) if rng.random() < 0.4 else rng.randrange(len(cs))
            car = cs[k]
            if g.i32(car + 0x29C) not in (15, 20, 24):
                kind = rng.choice((0, 1, 1, 2, 3, 4, 4, 5, 5, 6, 6, 7))
                rear = rng.random() < 0.5
                g.write(g.km("km_spec") + k, bytes([rng.randrange(5) if c.get("vars") else rng.randrange(100) < (c["special"] or 30)]))
                g.write(car + 0x31D, bytes([rear]))
                g.write(car + P.CAR_HELD_POWERUP, struct.pack("<i", kind))
                ctl = g.u32(car + 0x1F4)
                w = time.time()
                while time.time() - w < 0.08 and g.i32(car + P.CAR_HELD_POWERUP) == kind:
                    g.write(ctl + 0x22, b"\1")
                g.write(car + 0x31D, b"\0")
        # -- the records --
        for e in g.log_items.take():
            if e["car"] not in num:
                continue
            k = num[e["car"]]
            name = B.NAMES[e["kind"]]
            if e["what"] == "create":
                born[e["elem"]] = (e["t"], e["kind"], e["car"])
                n_fire[name] = n_fire.get(name, 0) + 1
                v = math.hypot(e["v"][0], e["v"][2])
                speeds["standing" if v < 1 else "slow" if v < 20 else "fast"] += 1
                continue
            n_hit[name] = n_hit.get(name, 0) + 1
            st[k]["hit"] = max(st[k]["hit"], e["t"])
            b = born.get(e["elem"])
            if e["anim"] == 20 and e["kind"] != P.PU_MISSILE:
                fails.add("gone", kind=name, n=k, kart=sizes[k], t=round(e["t"], 2))
            spec, var = e["factor"] > 1.5, e["variant"]
            size_ = val(e["kind"], var, "size") / 100
            s = sizes[k] / 100
            flat = math.hypot(e["at"][0] - e["cat"][0], e["at"][2] - e["cat"][2])
            info = dict(kind=name, special=spec, variant=var, age=b and round(e["t"] - b[0], 3), dist=round(flat, 2),
                        dy=round(e["at"][1] - e["cat"][1], 2), kart=sizes[k], size=e["size"] and round(e["size"], 2), n=k,
                        speed=round(math.hypot(e["v"][0], e["v"][2]), 1), t=round(e["t"], 2))
            if b and e["owner"] == e["car"]:
                if spec and e["kind"] != P.PU_MISSILE and e["t"] - b[0] < P.OWNER_GRACE - 0.01:
                    fails.add("own", **info)
                elif not spec and e["kind"] in (1, 4) and val(e["kind"], 0, "reach") < 100 and e["t"] - b[0] < P.OWNER_GRACE - 0.01:
                    fails.add("own", **info)
                elif not spec and e["t"] - b[0] < 0.1:
                    fails.add("own0", **info)
            if e["kind"] == P.PU_HOLE:
                far = P.HOLE_RADIUS * e["size"] + KART * max(0, s - 1) + 0.05
                if abs(info["dy"]) > 1.65 + 0.5 * flat + 0.6 * s:
                    fails.add("far", **info)
            elif e["kind"] == P.PU_MISSILE:
                far = M.rocket_reach(val(0, var, "reach") / 100, max(100, sizes[k])) + 0.6      # ("Reichweite" is its size too)
            else:
                far = LOOK[e["kind"]] * size_ + (P.CUBE_KART if e["kind"] in CUBE else KART) * s + MARGIN
                if not size_:
                    far = 0                              # "Größe" 0 %: hits nobody
                elif e["owner"] == e["car"] and not spec:
                    far = max(far, P.SPEC_LEN[e["kind"]][2] + KART * (s - 1) + 0.1)
            if flat > far:
                fails.add("far", limit=round(far, 2), **info)
        # -- a fault on purpose (--fault): its check has to report it --
        if fault and el > 6:
            car = cs[-1]
            if fault == "nan":
                g.write(car + off_v, struct.pack("<f", math.nan))
            elif fault == "spike":
                g.write(car + off_v, struct.pack("<3f", 900, 0, 0))
            elif fault == "stuck":
                g.write(car + 0x268, struct.pack("<f", 5.0))
            elif fault == "active":
                for car in cs:
                    if g.i32(car + 0x274) in dur:
                        g.write(car + 0x278, struct.pack("<f", 500.0))
            elif fault == "life":
                for e, kind in g.elements():
                    if kind in (5, 6):
                        g.write(e + P.ITEM_FACTOR[kind] + P.ITEM_BIRTH, struct.pack("<f", t + 100))
            elif fault == "slow":
                w = time.time()
                time.sleep(0.05)
                g.write(g.u32(0x5E8520) + 0x20, struct.pack("<f", g.race_time() - 0.4 * (time.time() - w)))
            elif fault == "corner" and not driven and g.anim(cs[0]) not in (15, 20, 24):
                for e, kind in g.elements():             # not a fault: player 1 stands in the corner of an X-Feld, again and again
                    if kind == 6 and e in born and born[e][2] != cs[0] and t - born[e][0] > 0.5 and e not in moved:
                        moved.add(e)
                        x, y, z, w = struct.unpack("<4f", g.read(e + 0x1C, 16))
                        ux, uz = 1 - 2 * (y * y + z * z), 2 * (x * z - w * y)
                        d = 0.85 * CUBE[6] * val(kind, g.variant(e, kind), "size") / 100 / (math.hypot(ux, uz) or 1)
                        p = g.vec(cs[0] + 0x10)
                        g.place(e, (p[0] + d * (ux - uz), p[1] - 0.2, p[2] + d * (uz + ux)))
                        break
            elif fault == "crash":
                g.kill()
        # -- the karts --
        t = g.race_time()
        w1 = time.time()
        for k, car in enumerate(cs):
            raw = g.read(car, 0x2C0)
            p = struct.unpack_from("<3f", raw, 0x10)
            v = struct.unpack_from("<3f", raw, off_v)
            anim = struct.unpack_from("<i", raw, off_a)[0]
            hold = struct.unpack_from("<f", raw, 0x268)[0]
            act, left = struct.unpack_from("<i", raw, 0x274)[0], struct.unpack_from("<f", raw, 0x278)[0]
            q = st[k]
            if not all(math.isfinite(x) and abs(x) < 1e6 for x in p + v):
                fails.add("nan", n=k, p=repr(p), v=repr(v), t=round(t, 2))
                continue
            sp = math.sqrt(sum(x * x for x in v))
            busy = anim in (15, 20, 24) or hold > 0
            if p[1] < low - 60:
                if not q["fell"]:
                    fell.append(dict(n=k, t=round(t, 1), kart=sizes[k], hit=round(t - q["hit"], 1)))
                q["fell"] = True
                q.update(p=p, v=sp, t=t, state=busy, anim=anim)
                continue
            if q["fell"] and anim == 20:                 # set back after the fall, its old speed for a moment
                q.update(p=p, v=0.0, t=t, state=True, since=t, anim=anim)
                continue
            q["fell"] = False
            if sp > VMAX:
                fails.add("spike", n=k, speed=round(sp, 1), v=rnd(v), at=rnd(p), act=act, anim=anim, t=round(t, 2), kart=sizes[k])
            if q["p"] and not busy and not q["state"] and 0 < t - q["t"] < 0.5 and not fresh and t - q["hit"] > longest:
                d = math.dist(p, q["p"])
                if d > max(sp, q["v"], 10) * (t - q["t"] + time.time() - w1) * 1.5 + 4:
                    if anim == 7 or q["hit"] < t0:       # the game sets it back on the track (also without items)
                        back += 1
                    else:
                        fails.add("spike", n=k, jump=round(d, 1), dt=round(t - q["t"], 3), speed=round(sp, 1), t=round(t, 2),
                                  hit=round(t - q["hit"], 1), kart=sizes[k], before=q["anim"], anim=anim, act=act, at=rnd(p), was=rnd(q["p"]))
            if busy:
                if q["state"] is False:
                    q["since"] = t
                if t - max(q["hit"], q["since"]) > longest + 2 and q["hit"] < t0:
                    weak += 1                            # never hit: too weak to drive on, the game sets it back again and again
                    q["since"] = t + 5
                elif t - max(q["hit"], q["since"]) > longest + 2:
                    fails.add("stuck", n=k, anims=q["log"][-12:], speed=round(sp, 1), at=rnd(p), kart=sizes[k], anim=anim, hold=round(hold, 2), secs=round(t - max(q["hit"], q["since"]), 1), t=round(t, 2))
                    q["since"] = t + 5
            if k < humans and not driven:
                q["still"] = None
            elif busy:                                   # the time of a hit does not count
                if q["still"]:
                    q["still"] = (q["still"][0] + t - q["t"], q["still"][1])
            elif q["still"] is None or math.dist(p, q["still"][1]) > 3:
                q["still"] = (t, p)
            elif t - q["still"][0] > STILL_S:
                fails.add("still", n=k, at=rnd(p), anim=anim, t=round(t, 2), kart=sizes[k])
                q["still"] = (t + 1000, p)
            if act in dur:
                lim = max(val(act, v, "dur") for v in range(len(table[act]))) / 100      # (hundredths of a second)
                if left > lim + 0.1:
                    fails.add("active", n=k, item=B.NAMES[act], left=round(left, 2), limit=lim)
                if left < -1.0 and not busy:
                    fails.add("active", n=k, item=B.NAMES[act], left=round(left, 2))
            if not q["log"] or q["log"][-1][1] != anim:
                q["log"].append((round(t, 1), anim))
            q.update(p=p, v=sp, t=t, state=busy, anim=anim)
        # -- the elements --
        if t >= next_el:
            next_el = t + 0.4
            els = g.elements()
            deep = []
            for e, kind in els:
                if kind not in CUBE or e not in born:
                    continue
                try:
                    factor, owner, birth = g.extra(e, kind)
                    k_size = val(kind, g.variant(e, kind), "size") / 100
                    if not k_size:
                        continue
                    raw = g.read(e + 0x10, 0x35)
                    for k, car in enumerate(cs):
                        if st[k]["p"] and (car != owner or t - birth > P.OWNER_GRACE + 0.1) \
                                and inside(raw, kind, k_size, st[k]["p"], sizes[k] / 100):
                            deep.append((e, kind, k_size, k, car))
                except (OSError, struct.error):
                    continue
            if deep:                                     # is each of them still in it 0.1 s later, and free to be hit?
                free = lambda car, k: (g.anim(car) not in (15, 20, 24) and g.i32(car + 0x274) not in (2, 3) and not g.read(car + 0x2AC, 1)[0]
                                       and g.race_time() - g.f(g.km("km_backt") + 4 * k) > 0.25)
                deep = [x for x in deep if free(x[4], x[3])]
                g.wait(0.1)
                now_els = g.elements()
                for e, kind, k_size, k, car in deep:
                    if (e, kind) in now_els and free(car, k) and inside(g.read(e + 0x10, 0x35), kind, k_size, g.vec(car + 0x10), sizes[k] / 100):
                        fails.add("late", kind=B.NAMES[kind], size=k_size, n=k, kart=sizes[k], t=round(t, 2),
                                  at=rnd(g.vec(car + 0x10)), item=rnd(g.vec(e + 0x10)))
            used, size = g.phys()
            slots = max(slots, used)
            if used >= size:
                fails.add("slots", used=used, of=size, t=round(t, 2))
            most = max(most, len(els))
            big = [e for e, kind in els if kind == P.PU_HOLE and e in born and t - born[e][0] > 0.8]
            if big:                                      # is the disc black where it hits? ten points of one hole
                e = rng.choice(big)
                try:
                    size, (x, _, z), tris = g.f(e + P.HOLE_SIZE), g.vec(e + 0x10), g.hole_tris(e)
                except (OSError, struct.error, ValueError):
                    tris = []
                if tris and size > 4:
                    for _ in range(10):
                        a, q = rng.uniform(0, math.tau), P.HOLE_RADIUS * size * math.sqrt(rng.random())
                        drawn[0] += bool(B.covered(tris, x + q * math.cos(a), z + q * math.sin(a)))
                        drawn[1] += 1
            for e, kind in els:
                try:
                    armed = g.read(e + 0x44, 1)[0]
                    b = born[e][0] if e in born and born[e][1] == kind else t
                except OSError:
                    continue
                life = val(kind, g.variant(e, kind), "life") if kind in (4, 5, 6) else 0
                if life and armed == 1 and t - b > life + 0.6:
                    fails.add("life", kind=B.NAMES[kind], age=round(t - b, 1))
                if kind == 1 and e in born and t - born[e][0] > 20 * max(1, val(1, g.variant(e, 1), "reach") / 100) + 1.5 and born[e][1] == 1:
                    fails.add("life", kind=B.NAMES[kind], age=round(t - born[e][0], 1))
    if drawn[1] >= 60 and drawn[0] < (0.25 if c["track"] == 5 else DRAWN) * drawn[1]:   # Bergwerk: chasms
        fails.add("drawn", share=round(drawn[0] / drawn[1], 2), points=drawn[1])
    if worst < SLOW:
        fails.add("slow", rate=round(worst, 2))
    g.end()
    return dict(back=back, drawn=drawn, weak=weak, fell=fell, fires=n_fire, hits=n_hit, speeds=speeds, slots=slots, elements=most, rate=round(min(worst, 9), 2),
                lost=g.log_items.lost, fails=fails)


def report(out):
    rows = []
    for f in sorted(glob.glob(os.path.join(out, "cases_*.jsonl"))):
        rows += [dict(json.loads(x), file=os.path.basename(f)) for x in open(f, encoding="utf-8")]
    print("%d cases, %d with a failure" % (len(rows), sum(bool(r["fails"]) for r in rows)))
    tot = {}
    for r in rows:
        for key in ("fires", "hits", "speeds"):
            for k, n in r.get(key, {}).items():
                tot.setdefault(key, {})[k] = tot.get(key, {}).get(k, 0) + n
    print(json.dumps(tot, ensure_ascii=False))
    if rows:
        print("most elements %d, most body slots %d, slowest clock %.2f, records lost %d" % (
            max(r.get("elements", 0) for r in rows), max(r.get("slots", 0) for r in rows),
            min(r.get("rate", 9) for r in rows), max(r.get("lost", 0) for r in rows)))
    kinds = {}
    for r in rows:
        for k, (n, ex) in r["fails"].items():
            kinds.setdefault(k, []).append((r, n, ex))
    for k, v in sorted(kinds.items()):
        print("\n%s: %d in %d cases" % (k, sum(n for _, n, _ in v), len(v)))
        for axis in AXES:
            cnt = {}
            for r, _, _ in v:
                cnt[r["case"][axis]] = cnt.get(r["case"][axis], 0) + 1
            print("   %-8s %s" % (axis, ", ".join("%s: %d/%d" % (
                x, cnt[x], sum(r["case"][axis] == x for r in rows)) for x in AXES[axis] if x in cnt)))
        for r, _, ex in v[:6]:
            print("   case %s %s" % (r["n"], json.dumps(ex[:2], ensure_ascii=False)))


def main():
    if "--report" in sys.argv:
        return report(sys.argv[sys.argv.index("--report") + 1])
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("out")
    ap.add_argument("--secs", type=float, default=60)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--part", default="0/1")
    ap.add_argument("--race", type=float, default=36)
    ap.add_argument("--random", action="store_true")
    ap.add_argument("--quiet", action="store_true", help="fire nothing (does it happen without items too?)")
    ap.add_argument("--fault", help="nan, spike, still, stuck, active, life, slow, crash: make it happen in the race; corner: late on a build without cube_len")
    ap.add_argument("--case")
    ap.add_argument("--clock", type=float, default=0, help="the race clock starts here (late in a race)")
    a = ap.parse_args()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import item_base as B
    import gameslot
    os.makedirs(a.out, exist_ok=True)
    k, n = map(int, a.part.split("/"))
    todo = [] if a.random else list(enumerate(pairs(random.Random(a.seed))))[k::n]
    if a.case:
        todo = [("own", json.loads(a.case))]
    else:
        print("%d cases of the pairs in this part" % len(todo), flush=True)
    rng = random.Random("%d %s %d" % (a.seed, a.part, a.fps))
    path = os.path.join(a.out, "cases_%d_%d_%d.jsonl" % (a.seed, k, a.fps))
    stop = os.path.join(a.out, "STOP")                   # an empty file of this name ends the runs
    t0, g, done = time.time(), None, 0
    try:
        while time.time() - t0 < a.secs and not os.path.exists(stop):
            if a.case and done:
                break
            name, c = todo.pop(0) if todo else ("r%d" % done, {x: rng.choice(v) for x, v in AXES.items()})
            seed = rng.randrange(1 << 30)
            if any(x["real"] for x in gameslot.games()):
                if g:
                    g.kill()                             # the user plays: the next start waits (gameslot)
                    g = None
            t1 = time.time()
            try:
                if g is None:
                    g = B.Sim(a.build, a.fps)
                    g.lead = a.clock
                r = run_case(B, g, c, random.Random(seed), a.race, a.fault, a.quiet)
            except (OSError, SystemExit, RuntimeError, struct.error, KeyError) as e:
                f = Fails()
                f.add("crash", error=repr(e)[:200], alive=bool(g and B.G.H.alive()))
                r = dict(fails=f)
                log = os.path.join(B.T.GAME, "log.txt")
                if os.path.exists(log):
                    r["log"] = open(log, encoding="latin-1").read()[-400:]
                if g:
                    g.kill()
                g = None
            r.update(n=name, case=c, seed=seed, fps=a.fps, build=os.path.basename(a.build.rstrip("/\\")))
            done += 1
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            print("%s in %.0f s: fires %s, hits %s, elements %s, slots %s, rate %s: %s" % (
                name, time.time() - t1, sum(r.get("fires", {}).values()), sum(r.get("hits", {}).values()), r.get("elements"),
                r.get("slots"), r.get("rate"), {q: v[0] for q, v in r["fails"].items()} or "ok"), flush=True)
    finally:
        if g:
            g.kill()
        B.T.restore()


if __name__ == "__main__":
    main()
