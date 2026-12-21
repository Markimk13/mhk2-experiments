"""A kart that falls off the track while a hit holds it ("Yes, same rule", 2026-12-21): the set-back comes at the later one of the
hit's end ("Treffer", from the hit) and the fall's ("Runterfall-Zeit", from its start). Sandbox only; no keyboard, focus or mouse.
The other order: fall_hit_test.py, whose settings, places and options (--secs, --seed, --variants 1, --far 1) this uses.

usage: hit_fall_test.py <build dir> <out dir> <track>:<fall %>:<Treffer %>[:<karts>[:<mode>[:<class>]]] ... [--border 1] [--air 1]
       (E2E_PLANNERS as the patcher prints it)
An item of the next kind (Lenkrakete, Glibberkugel, Fakebox, X-Feld; a kart in a Wurfloch's drop does not fall), fired by another
kart, is put onto a kart; early (0.15) or late (0.6) in the hit the kart is set down over the track's water, or with --border 1 onto the
track's border that sets a kart back at once (the hit's end counts); --air 1: from 6 units up (hold_y). --twice 1: another item hits it 0.3 s into the fall.
The hits are read from the build's log. Per case: the time from the first hit to the set-back (animation 20) against the rule; in a race
with the game's times (every item and the fall at 100 %) against the game's own: the fall's, 1.0 s with an X-Feld's brake, at the border
at once. Not judged: a second hit before the fall ("two hits"), a hit whose kart did not fall ("no fall"). "at the border": meant for the water, but the kart
sank onto the border below (Sumpf's plane); judged by that rule."""
import collections
import math
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
BORDER = "--border" in sys.argv and int(sys.argv.pop(sys.argv.index("--border") + 1)) * bool(sys.argv.remove("--border") is None)
AIR = "--air" in sys.argv and int(sys.argv.pop(sys.argv.index("--air") + 1)) * bool(sys.argv.remove("--air") is None)
import fall_hit_test as F  # noqa: E402

B, P, E, M, TS, rng, say = F.B, F.P, F.E, F.M, F.TS, F.rng, F.say
KINDS = (P.PU_MISSILE, P.PU_BALL, P.PU_FAKE, P.PU_XFIELD)


def border_places(g):
    """Middles of the flat triangles of the border meshes (the vector before the one of the drop meshes, 0x10 bytes each)."""
    tr = g.u32(0x5E8500)
    out = []
    for o in range(g.u32(tr + BORDER_VEC), g.u32(tr + BORDER_VEC + 4), 4):
        geo = g.u32(g.u32(g.u32(o) + 0x40) + 0x18)
        n, at = g.u32(geo + 0x14), g.u32(g.u32(geo + 0x5C) + 0x14)
        v = list(struct.iter_unpack("<3f", g.read(at, 12 * n)))
        for t in zip(v, v[1:], v[2:]):
            if max(q[1] for q in t) - min(q[1] for q in t) < 0.5 and max(math.dist(t[0], q) for q in t) > 5:
                out.append(tuple(sum(q[i] for q in t) / 3 for i in range(3)))
    return out


BORDER_VEC = int(os.environ.get("BORDER_VEC", "88"), 16)


def fire(g, o, car, kind, variant):
    g.write(car + 0x31D, b"\1")
    g.write(g.km("km_spec") + o, bytes([variant]))
    B.S.fire(g, car, kind)
    g.write(car + 0x31D, b"\0")


def run(g, track, fall, hit, karts=8, mode=1, cls=5):
    g.write(g.gp + P.FALL_VALUE, struct.pack("<i", fall))
    g.write(g.gp + P.FALL_MARK, struct.pack("<I", P.FALL_MAGIC))
    s, pcts = B.settings(track=track, cls=cls, mode=mode, karts=karts, hit=hit, respawn=600, tuning=[155, 200, 100, 100, 100, 100, 100, 100]), [hit]
    if F.VARIANTS:
        pcts = [hit, 25, 300]
        for item in F.KINDS:
            vs = [([40, 30, 30][n], n, tuple(pct if P.ITEM_CELLS[c][0] == P.ITEM_COL_HIT else s["cells"][c] for c in P.var_cells(item)))
                  for n, pct in enumerate(pcts)]
            s["cells"], s["block"] = M.var_save(s["cells"], s["block"], item, vs)
    cs = g.race(s)
    players = 2 if mode == 3 else 1
    for k in range(players):
        E.take_over(g, k)
    pts, char = (border_places if BORDER else F.places)(g), [g.i32(c + 0x330) for c in cs]
    if not pts:
        say("FAIL no places")
        return 1
    f_fall = fall / 100 if cls == 5 else 1.0
    stock = pcts == [100] and f_fall == 1.0
    no, st = {c: k for k, c in enumerate(cs)}, [dict(state="road", free=4 + 0.3 * k, anim=0) for k in range(len(cs))]
    todo = [(k, w) for k in KINDS for w in (0.15, 0.6)]
    rng.shuffle(todo)

    turn, t0, waiting, done, out, good, bad = 0, g.race_time(), [], [], collections.Counter(), collections.Counter(), collections.Counter()
    while g.race_time() - t0 < F.SECS:
        for e in g.log_items.take():
            k = no.get(e["car"])
            if e["what"] == "create":
                w = next((w for w in waiting if w[1] == e["kind"] and w[2] == k), None)
                if w:
                    waiting.remove(w)
                    st[w[0]].setdefault("elems", []).append((e["elem"], e["t"] + 1.0))
            elif k is not None and g.i32(e["car"] + 0x274) not in (P.PU_SIREN, P.PU_SHIELD):
                q = st[k]
                q["elems"] = [x for x in q.get("elems", []) if x[0] != e["elem"]]
                one = (e["t"], e["kind"], M.hit_seconds(e["kind"], pcts[e["variant"]] / 100, char[k]))
                if q["state"] in ("aim", "road", "busy") and e["kind"] in KINDS:
                    q.update(state="hit", hits=[one], late=[], w=q.get("w", 0.15), start=e["t"], put=None)
                elif q["state"] in ("hit", "put"):
                    q["hits"].append(one)
                elif q["state"] == "fall":
                    q["late"].append(one)
        for k, c in enumerate(cs):
            q, a, now = st[k], g.anim(c), g.race_time()
            for x in q.get("elems", []):
                if now < x[1] and a != 20:
                    try:
                        g.place(x[0], g.vec(c + 0x10))
                    except (KeyError, OSError):
                        q["elems"] = []
                        break
            if q["state"] in ("hit", "put") and (a == 20 or now > q["start"] + q["hits"][0][2] + 3):
                out["no fall"] += 1
                bad[q["put"]] += 1
                q.update(state="road", free=now + 3, elems=[])
            elif q["state"] == "hit" and now - q["start"] >= q["w"] * q["hits"][0][2] and not (AIR and pcts[0] <= 100):
                near = [x for x in pts if F.FAR or BORDER or math.dist((x[0], x[2]), g.vec(c + 0x10)[::2]) < 90]
                near = [x for x in near if bad[x] <= good[x]] or near
                if near:
                    x = min(near, key=lambda x: (-min(good[x], 3), rng.random()))
                    try:
                        F.set_down(g, c, (x[0], x[1] + (5.0 if AIR else 0.3) - 1.0, x[2]))
                    except (SystemExit, OSError):
                        continue
                    q.update(state="put", put=x)
                else:
                    q.update(state="put", put=None)
            elif q["state"] == "put" and a == 15 and q["anim"] != 15:
                good[q["put"]] += 1
                q.update(state="fall", fell=now, more=now + 0.3 if F.TWICE else None, own=g.read(g.km("km_fall") + k, 1)[0],
                         left=g.f(g.km("km_hitleft") + 4 * k))
            elif q["state"] == "fall" and a != 15:
                now = g.race_time()
                edge = BORDER or not stock and q["left"] < f_fall - 1 - 1e-4      # it touched the border, not the water
                out["at the border"] += edge and not BORDER
                own = 0.0 if edge else M.hit_seconds(P.PU_HOLE, f_fall, char[k])
                h = q["hits"][0]
                if stock:
                    want = q["fell"] - h[0] + 0.0 if BORDER else q["fell"] - h[0] + (min(1.0, own) if h[1] == P.PU_XFIELD else own)
                else:
                    want = max([q["fell"] - h[0] + own, h[2]] + [t - h[0] + s for t, _, s in q["late"]])
                if len(q["hits"]) > 1:
                    out["two hits"] += 1
                elif stock and (q["late"] or a != 20):              # (the hit took over in this frame)
                    out["hit in the fall"] += 1
                else:
                    done.append((k, h[1], q["w"], now - h[0], want, h[2], q["fell"] - h[0], len(q["late"]), a, q["own"]))
                q.update(state="road", free=now + 3, elems=[])
            elif q["state"] == "fall" and q["more"] and now > q["more"]:
                q["more"] = None
                kind = rng.choice(F.KINDS)
                o = next((o for o in rng.sample(range(len(cs)), len(cs)) if o != k and st[o]["state"] == "road" and not g.hit_state(cs[o])), None)
                if o is not None:
                    fire(g, o, cs[o], kind, rng.randrange(len(pcts)))
                    waiting.append((k, kind, o))
            elif q["state"] == "aim" and now > q["free"]:
                q.update(state="road", free=now + 0.5, elems=[])
            elif q["state"] == "road" and now > q["free"] and a not in (15, 20, 24) and sum(x["state"] != "road" for x in st) < max(1, len(cs) // 2):
                if not (F.FAR or BORDER) and not any(math.dist((x[0], x[2]), g.vec(c + 0x10)[::2]) < 80 for x in pts):
                    q["anim"] = a
                    continue
                o = next((o for o in rng.sample(range(len(cs)), len(cs)) if o != k and st[o]["state"] == "road" and not g.hit_state(cs[o])), None)
                if o is not None:
                    kind, w = todo[turn % len(todo)]
                    turn += 1
                    fire(g, o, cs[o], kind, rng.randrange(len(pcts)))
                    waiting.append((k, kind, o))
                    q.update(state="aim", w=w, free=now + 1.5)
            q["anim"] = a
        time.sleep(0.001)
    wrong, table = [], collections.defaultdict(list)
    for k, kind, w, end, want, whole, fell, late, a, own in done:
        table[(kind, w)].append(end - want)
        if abs(end - want) > 0.1 or a != 20 or own != (1 if stock else 3):
            wrong.append("     kart %d%s, char %d, %s: hit of %.2f s, fell at %.2f, set back at %.2f, wanted %.2f; hits in the fall %d, then animation %d, km_fall %d" % (
                k, " (player)" if k < players else "", char[k], F.NAMES[kind], whole, fell, end, want, late, a, own))
    longer = sum(1 for d in done if d[5] > d[6] + (0 if BORDER else M.hit_seconds(P.PU_HOLE, f_fall, char[d[0]])))
    say("%s %s%s, class %d, Runterfall-Zeit %d %%, Treffer %s %%, %d karts, mode %d: %d hits with a fall (%d of players; in %d the hit ends later; %d hit again), wrong %d, beside them %s" % (
        "ok  " if done and not wrong else "FAIL", B.TRACKS[track], " border" if BORDER else " from the air" if AIR else "", cls, fall, "/".join(map(str, pcts)), len(cs), mode,
        len(done), sum(d[0] < players for d in done), longer, sum(d[7] > 0 for d in done), len(wrong), dict(out)))
    say("     " + ", ".join("%s %s: %d (%+.2f..%+.2f)" % (F.NAMES[k], "early" if w < 0.5 else "late", len(v), min(v), max(v)) for (k, w), v in sorted(table.items())))
    for w in wrong[:10]:
        say(w)
    g.end()
    return len(wrong)


if __name__ == "__main__":
    g, fails = B.Sim(F.build, 60, name="hf_test.exe"), 0
    try:
        if "vec" in sys.argv[3:]:
            g.race(B.settings(track=7, cls=5, mode=1, karts=2, tuning=[155, 200, 100, 100, 100, 100, 100, 100]))
            tr = g.u32(0x5E8500)
            print(["%X:%X" % (o, g.u32(tr + o)) for o in range(0x60, 0xE0, 4)])
        else:
            for spec in sys.argv[3:]:
                fails += run(g, *[int(x) for x in spec.split(":")])
    finally:
        g.kill()
        B.T.restore()
    print("RESULT", "FAIL %d" % fails if fails else "ok")
