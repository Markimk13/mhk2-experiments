"""The variants of the items (1.14, issue #43) in races. Belongs in sandbox/tools/. No keyboard, focus or mouse.
usage: variants_race.py <build dir> <out dir> step [step ...]     (E2E_PLANNERS: "planners at" of the build)

  fx       every value the race start computes, for random variants of all items (km_var, the copies of the game's
           settings km_gsv, the factors per variant) against the model; "Pro Item" off with "Spezial-Items" 30 %; a time trial.
  all      "Größe", "Treffer" and "Dauer" of the page "Items" (every item, "Pro Item" off): the values of the race, a normal and
           a special Fakebox, Wurfloch and Turbodose in it; "Pro Item" on, a time trial and a save without the marker: no effect.
  draw     50 karts, only Fakeboxes, their variants with the shares 70/50/40/30/10 (draw2: 5/100/0/55/20), "Neue Box" 1 s (DRAW_BOX, 1: 0.1 s): DRAW_S (50) s: the variants the karts got.
  fake, xfield, hole   the placed items with five variants each: dropped by player 1: the size drawn, how far it hits
           kart 1 (it does just inside of model.item_reach, not just outside), how long the hit lasts.
  flying   the hits of the Lenkrakete: how long they last per variant.
  balls    30 karts with only Glibberkugeln of five variants: BALLS_S (50) s, how long every hit lasts.
  time     Blaulicht, Schutzschild, Turbodose: five times each; Lenkrakete: its life; Glibberkugel: its speed.
  life     "Liegezeit" of five variants of the Fakebox.
  mix      a Blaulicht of one variant runs while a Schutzschild and a Turbodose of others are fired.
  hud      the held item in every colour and size, one player; hud2p: two players.
  many     50 karts, every item five random variants (sizes up to 1200 %), 1 s boxes: MANY_S (60) s of racing."""
import collections
import math
import os
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "item_base.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B
import mhk2patch.consts as Q
from mhk2patch import model as M
P = B.P
bad = []


def check(cond, what, quiet=False):
    if not (cond and quiet):
        print(("  ok   " if cond else "  FAIL ") + what, flush=True)
    if not cond:
        bad.append(what)
    return bool(cond)


def near(a, b, tol=1e-4):
    return abs(a - b) <= tol * max(1.0, abs(b))


def race(g, per_item, cells=None, respawn=30, karts=2, mode=1, track=3, peritem=1, special=0, drive=False):
    """per_item: {item: variants}; the settings go into GameParameters, then the race starts."""
    s = B.settings(respawn=respawn, karts=karts, mode=mode, track=track, **(cells or {}))
    values, block = s["cells"], bytes(Q.VAR_BLOCK)
    for item, v in per_item.items():
        values, block = M.var_save(values, block, item, v)
    s["cells"], s["block"] = values, block
    g.write(g.gp + Q.var_block(0), block)
    g.write(g.gp + Q.VAR_MARK, struct.pack("<I", Q.VAR_MAGIC))
    g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, Q.TOUR_DONE_ALL, 0))
    if not peritem or special:                       # (Sim.race writes "Pro Item" on)
        w = g.write
        g.write = lambda a, d: w(a, struct.pack("<i", 0) if a == g.gp + P.ITEM_PERITEM_VALUE else
                                 struct.pack("<2i", respawn, special) if a == g.gp + P.ITEM_RESPAWN_VALUE else d)
        try:
            g.race(s, drive=drive)
        finally:
            del g.write
    else:
        g.race(s, drive=drive)
    return values, block


def got_vars(g, item):
    data = g.read(g.km("km_var") + Q.VAR_W * item, Q.VAR_W)
    return [(f[0], f[1], tuple(f[2:2 + len(Q.var_cells(item))]))
            for f in (struct.unpack_from("<6i", data, 4 + Q.VAR_V * v) for v in range(struct.unpack_from("<I", data)[0]))]


def check_fx(g, want, on=True):
    n = 0
    gs = g.u32(0x5E8588)
    for item in range(Q.ITEMS_N if on else 0):
        check(got_vars(g, item) == want[item], "km_var %d: %s, wanted %s" % (item, got_vars(g, item), want[item]), quiet=True)
    for mode, target, cell, a, b in Q.ITEM_FX:
        item, std = cell[1], Q.item_cell_table(cell)[3]
        for v in range(len(want[item]) if on else 1):
            f = want[item][v][2][Q.var_cells(item).index(Q.ITEM_CELLS.index(cell))] / std if on else 1.0
            n += 1
            if mode in (Q.FX_GS_MUL, Q.FX_GS_PUSH):
                game = g.f(g.km("km_gs0") + target)
                w = M.item_fx(mode, f, game=game, a=a, b=b)
                x = g.f(g.km("km_gsv") + Q.GS_ITEMS_END * v + target)
                check(near(x, w), "km_gsv %d +%02Xh: %.4f, wanted %.4f" % (v, target, x, w), quiet=True)
                if v == 0:
                    check(near(g.f(gs + target), w), "GameSettings +%02Xh: %.4f, wanted %.4f" % (target, g.f(gs + target), w), quiet=True)
            else:
                w = M.item_fx(mode, f, a=a, b=b)
                x = g.f(g.km(target[0]) + 4 * (Q.ITEMS_N * v + target[1]))
                check(near(x, w), "%s %d of variant %d: %.4f, wanted %.4f" % (target[0], target[1], v, x, w), quiet=True)
    return n


def rand_vars(rnd, item, n, big=1.0):
    out = []
    for _ in range(n):
        st = []
        for k in Q.var_cells(item):
            lo, hi, step, std = Q.item_cell_table(Q.ITEM_CELLS[k])
            st.append(rnd.randrange(0, int(hi * big) + 1, step))
        out.append((rnd.randrange(0, 101, 5), Q.look_num(rnd.choice(Q.VAR_NEW_LOOKS), rnd.randint(1, Q.NUM_MAX)), tuple(st)))
    return out


def step_fx(g):
    for seed in (1, 2, 3):
        rnd = random.Random(seed)
        per = {i: rand_vars(rnd, i, rnd.randint(1, 5)) for i in range(Q.ITEMS_N) if rnd.random() < 0.8}
        cells, block = race(g, per)
        n = check_fx(g, [M.var_load(cells, block, i) for i in range(Q.ITEMS_N)])
        print("  random settings %d: %d values compared" % (seed, n))
        g.end()
    cells, block = race(g, {0: rand_vars(rnd, 0, 5)}, peritem=0, special=30)
    std = Q.item_std_values()
    n = check_fx(g, [M.var_default(std, i, special=30) for i in range(Q.ITEMS_N)])
    print("  Pro Item off, Spezial-Items 30 %%: %d values" % n)
    g.end()
    race(g, {4: rand_vars(rnd, 4, 3)}, mode=0)
    print("  time trial: %d values, the game's" % check_fx(g, None, on=False))
    g.end()


def set_all(g, values, mark=Q.ITEMS_ALL_MAGIC):
    g.write(g.gp + Q.ITEMS_ALL_VALUES, struct.pack("<3iI", *values, mark))


def step_all(g):
    std = Q.item_std_values()
    for values in ((200, 50, 300), (0, 400, 25), (400, 0, 400), (75, 125, 0), (100, 100, 100)):
        for special in (0, 30):
            set_all(g, values)
            race(g, {}, peritem=0, special=special)
            n = check_fx(g, [M.var_default(M.items_all_cells(values), i, special=special) for i in range(Q.ITEMS_N)])
            print("  %s, Spezial-Items %d %%: %d values" % (values, special, n), flush=True)
            g.end()
    for what, args, mark in (("Pro Item on", dict(peritem=1), Q.ITEMS_ALL_MAGIC), ("no marker", dict(peritem=0), 0)):
        set_all(g, (200, 50, 300), mark)
        race(g, {}, **args)
        print("  %s: %d values, the game's" % (what, check_fx(g, [M.var_default(std, i) for i in range(Q.ITEMS_N)])), flush=True)
        g.end()
    set_all(g, (200, 50, 300))
    race(g, {}, peritem=0, mode=0)
    print("  time trial: %d values, the game's" % check_fx(g, None, on=False), flush=True)
    g.end()
    # what it does: the size drawn, how long a hit and the Turbodose last
    for size, hit, dur in ((200, 50, 200), (50, 200, 50)):
        for k in (0, 1):
            missed = None
            for kind, y in ((P.PU_FAKE, 0.80), (P.PU_HOLE, 0.70), (P.PU_HOLE, 0.70), (P.PU_HOLE, 0.70)):
                if kind == P.PU_HOLE and missed is False:            # (a Wurfloch put under a kart misses it now and then, own variants too)
                    continue
                set_all(g, (size, hit, dur))
                race(g, {}, peritem=0, special=50, mode=3)
                me, other = g.cs[0], g.cs[1]
                g.calm(me)
                e = g.fire(me, kind, special=k, rear=1)
                t0 = time.time()
                while g.read(e + 0x44, 1)[0] != 1 and time.time() - t0 < 4:
                    time.sleep(0.01)
                g.place(e, tuple(a + b for a, b in zip(g.vec(e + 0x10), (0, 60, 0))))
                g.ghosts([me])
                g.wait(1.5)
                scale = g.f(e + 0x5C) / 2.5 if kind == P.PU_HOLE else g.f(g.u32(e + P.ITEM_MODEL[kind]) + P.MODEL_SCALE)
                want = size / 100 * (3 if k else 1)
                g.calm(other)
                t0 = time.time()
                while not g.hit_state(other) and time.time() - t0 < 2:
                    c = g.vec(other + 0x10)
                    g.place(e, (c[0], c[1] - 0.285 + y, c[2]))
                    time.sleep(0.005)
                if kind == P.PU_HOLE:
                    tries, missed = (tries if missed else 0) + 1, not g.hit_state(other)
                    if missed and tries < 3:
                        print("  the Wurfloch missed: again")
                        g.end()
                        continue
                t1 = g.race_time()
                while g.hit_state(other) and g.race_time() - t1 < 20:
                    time.sleep(0.005)
                held, model = g.race_time() - t1, M.hit_seconds(kind, hit / 100, g.i32(other + 0x330))
                check(near(scale, want, 0.02) and abs(held - model) < 0.12, "%s %s, Größe %d %%, Treffer %d %%: drawn %.2f (%.2f), hit %.2f s (%.2f)" % (
                    B.NAMES[kind], "special" if k else "normal", size, hit, scale, want, held, model))
                g.end()
            set_all(g, (size, hit, dur))
            race(g, {}, peritem=0, special=50)
            g.fire(g.cs[0], P.PU_TURBO, special=k)
            time.sleep(0.05)
            left, want = g.f(g.cs[0] + 0x278), 5 * dur / 100 * (3 if k else 1)
            check(want - 0.25 <= left <= want, "Turbodose %s, Dauer %d %%: %.2f s on the clock (%.1f)" % ("special" if k else "normal", dur, left, want))
            g.end()


def step_draw2(g):
    step_draw(g, (5, 100, 0, 55, 20))


def step_draw(g, shares=(70, 50, 40, 30, 10)):
    chances, secs = [100 * c / sum(shares) for c in shares], float(os.environ.get("DRAW_S", "50"))
    v = [(c, look, (25, 25, 5)) for c, look in zip(shares, (0x10, 0x01, 0x22, 0x11, 0x20))]
    share = {("share", i): int(i == P.PU_FAKE) * 100 for i in range(8)}
    race(g, {P.PU_FAKE: v}, cells=dict(cells=share), respawn=int(os.environ.get("DRAW_BOX", "10")), karts=50, track=0, drive=True)
    kno = [g.i32(c + 0x304) for c in g.cs]
    held, got = {}, collections.Counter()
    others = 0
    t0 = g.race_time()
    wall = time.time()
    while g.race_time() - t0 < secs and time.time() - wall < secs + 30:
        for c, k in zip(g.cs, kno):
            item = g.i32(c + P.CAR_HELD_POWERUP)
            if item >= 0 and held.get(c, -1) < 0:
                if item == P.PU_FAKE:
                    got[g.read(g.km("km_spec") + k, 1)[0]] += 1
                else:
                    others += 1
                if c != g.cs[0]:                     # its hands empty again: more draws
                    g.write(c + P.CAR_HELD_POWERUP, struct.pack("<i", -1))
                    item = -1
            held[c] = item
        time.sleep(0.002)
    n = sum(got.values())
    chi = sum((got[k] - n * c / 100) ** 2 / (n * c / 100) for k, c in enumerate(chances) if c)
    print("  %d Fakeboxes in %.0f s: %s; set %s; chi^2 %.1f (4 degrees of freedom, 1 %%: 13.3)" % (
        n, secs, " / ".join("%.1f %%" % (100 * got[k] / n) for k in range(5)), " / ".join("%.1f %%" % c for c in chances), chi))
    check(n > 100 and chi < 13.3 and not others and max(got) < 5 and all(got[k] for k in range(5) if shares[k]) and not any(got[k] for k in range(5) if not shares[k]), "the shares fit the chances")
    g.end()


FIVE = [(20, 0x10, 100, 100), (20, 0x01, 50, 50), (20, 0x22, 300, 200), (20, 0x11, 200, 300), (20, 0x21, 600, 25)]


def step_fake(g):
    place(g, P.PU_FAKE, 0.80)


def step_xfield(g):
    place(g, P.PU_XFIELD, 0.02)


def step_hole(g):
    place(g, P.PU_HOLE, 0.70)


def place(g, kind, y, rear=1):
    if True:
        n = len(Q.var_cells(kind))
        v = [(c, look, ((size, hit, 100, 0) if n == 4 else (size, hit, 0))) for c, look, size, hit in FIVE]
        for k in range(5):
            size, hit = FIVE[k][2] / 100, FIVE[k][3] / 100
            race(g, {kind: v}, mode=3)               # two players: both stand
            me, other = g.cs[0], g.cs[1]
            g.calm(me)
            e = g.fire(me, kind, special=k, rear=rear)
            if not check(e, "%s variant %d dropped" % (B.NAMES[kind], k), quiet=True):
                g.end()
                continue
            field = g.i32(e + P.ITEM_FACTOR[kind])
            up = g.vec(e + 0x10)
            t0 = time.time()
            while g.read(e + 0x44, 1)[0] != 1 and time.time() - t0 < 4:
                time.sleep(0.01)
            g.place(e, (up[0], up[1] + 60, up[2]))
            g.ghosts([me])                            # it stands beside the other kart
            g.wait(1.5)                               # (a large Wurfloch opens for a while)
            if kind == P.PU_HOLE:
                scale, want = g.f(e + 0x5C) / 2.5, size
            else:
                scale = g.f(g.u32(e + P.ITEM_MODEL[kind]) + P.MODEL_SCALE)
                want = size * (3 if kind == P.PU_XFIELD else 1)
            g.calm(other)
            reach = P.HOLE_RADIUS * 2.5 * size if kind == P.PU_HOLE else M.item_reach(kind, size)

            far = reach + 0.9 if kind == P.PU_HOLE else M.item_reach(kind, size, corner=True) + 0.4

            def put(d, secs):
                t = time.time()
                while time.time() - t < secs:
                    c, (_, side) = g.vec(other + 0x10), g.axes(other)
                    g.place(e, (c[0] + side[0] * d, c[1] - 0.285 + y, c[2] + side[1] * d))
                    time.sleep(0.01)
                    if g.hit_state(other):
                        return True
                return False
            out = put(far, 0.4)
            t1 = g.race_time()
            inside = not out and put(max(reach - 0.35, 0.0), 1.0)
            t1 = g.race_time()
            while g.hit_state(other) and g.race_time() - t1 < 20:
                time.sleep(0.005)
            held = g.race_time() - t1
            char = g.i32(other + 0x330)
            model = P.HIT_XFIELD_S * hit if kind == P.PU_XFIELD else M.hit_seconds(kind, hit, char)
            check(field == k and near(scale, want, 0.02) and inside and not out and abs(held - model) < 0.12,
                  "%s variant %d (%d %%, Treffer %d %%): field %d, drawn %.2f (%.2f), reach %.2f: inside %s, outside %s, hit %.2f s (model %.2f)" % (
                      B.NAMES[kind], k, size * 100, hit * 100, field, scale, want, reach, inside, out, held, model))
            g.end()


def step_flying(g):
    """The hits of the Lenkrakete: how long they last per variant. (The Glibberkugel: step_balls.)"""
    kind = P.PU_MISSILE
    v = [(20, look, (hit, 100)) for _, look, _, hit in FIVE]
    for k in (1, 2, 3):
        race(g, {kind: v}, mode=3)
        me, other = g.cs[0], g.cs[1]
        e = g.fire(me, kind, special=k)
        g.ghosts([me])
        t0 = time.time()
        while e and not g.hit_state(other) and time.time() - t0 < 10:
            g.write(e + 0x6C, struct.pack("<I", other))
            c = g.vec(other + 0x10)
            g.write(e + 0x10, struct.pack("<3f", c[0], c[1] + 0.2, c[2]))
            time.sleep(0.002)
        t1, hit = g.race_time(), FIVE[k][3] / 100
        while g.hit_state(other) and g.race_time() - t1 < 20:
            time.sleep(0.005)
        held, model = g.race_time() - t1, M.hit_seconds(kind, hit, g.i32(other + 0x330))
        check(abs(held - model) < 0.12, "%s variant %d (Treffer %d %%): hit %.2f s (model %.2f)" % (B.NAMES[kind], k, hit * 100, held, model))
        g.end()


def step_balls(g):
    """A race of 30 karts with only Glibberkugeln of five variants: every hit's length against its variant's "Treffer"."""
    v = [(20, look, (100, hit, 100)) for _, look, _, hit in FIVE]
    race(g, {P.PU_BALL: v}, cells=dict(cells={("share", i): int(i == P.PU_BALL) * 100 for i in range(8)}),
         respawn=10, karts=30, track=int(os.environ.get("BALLS_TRACK", "0")), drive=True)
    secs, rnd = float(os.environ.get("BALLS_S", "50")), random.Random(1)
    t0, shot, cur, got = g.race_time(), 0, {}, {k: [] for k in range(5)}
    g.log_items.take()
    while g.race_time() - t0 < secs:
        now = g.race_time()
        if now - t0 > shot:
            shot += 0.25
            c = rnd.choice(g.cs[1:])
            g.write(g.km("km_spec") + g.i32(c + 0x304), bytes([rnd.randrange(5)]))
            B.S.fire(g, c, P.PU_BALL)
        for e in g.log_items.take():
            if e["what"] == "hit" and e["kind"] == P.PU_BALL:
                cur[e["car"]] = None if e["car"] in cur else (e["variant"], e["t"], g.i32(e["car"] + 0x330))   # (hit twice: not counted)
        for c, h in list(cur.items()):
            if g.i32(c + 0x29C) != 24 and (h is None or now - h[1] > 0.15):
                if h:
                    got[h[0]].append((now - h[1], M.hit_seconds(P.PU_BALL, FIVE[h[0]][3] / 100, h[2])))
                del cur[c]
        time.sleep(0.004)
    for k, hits in got.items():
        d = sorted(a - b for a, b in hits)
        print("  variant %d, Treffer %d %%: %d hits, %s; against the model %s" % (k, FIVE[k][3], len(hits),
              " ".join("%.2f" % a for a, _ in hits[:6]), " ".join("%+.2f" % x for x in d)))
        check(d and abs(d[len(d) // 2]) < 0.06, "the median as the model")
    g.end()


def step_time(g):
    secs = [(20, look, (d, 100)) for look, d in zip((0x10, 0x01, 0x22, 0x11, 0x21), (200, 50, 600, 300, 100))]
    per = {P.PU_BLUE: secs, P.PU_TURBO: secs, P.PU_SHIELD: [(c, l, s[:1]) for c, l, s in secs],
           P.PU_MISSILE: [(20, 0x10 + k % 3, (100, f)) for k, f in enumerate((100, 50, 300, 400, 1200))],
           P.PU_BALL: [(20, 0x10 + k % 3, (100, 100, f)) for k, f in enumerate((100, 50, 200, 25, 300))]}
    race(g, per)
    me = g.cs[0]
    for kind in (P.PU_BLUE, P.PU_SHIELD, P.PU_TURBO):
        for k in range(5):
            g.fire(me, kind, special=k)
            time.sleep(0.05)
            left, want = g.f(me + 0x278), secs[k][2][0] / 100
            t0 = g.race_time()
            while g.f(me + 0x278) > 0 and g.race_time() - t0 < 12:
                time.sleep(0.005)
            took = g.race_time() - t0
            check(want - 0.25 <= left <= want and abs(took - left) < 0.15,
                  "%s variant %d: %.2f s on the clock, over after %.2f s (set %.1f)" % (B.NAMES[kind], k, left, took, want))
            time.sleep(0.2)
    life = []
    for k in range(5):
        e = g.fire(g.cs[1], P.PU_MISSILE, special=k)
        life.append(g.f(e + 0x84) if e else 0)
        if e:
            g.place(e, (0, 500, 0))
        time.sleep(0.3)
    base = life[0]
    check(all(abs(x / base - f) < 0.08 for x, f in zip(life, (1, 0.5, 3, 4, 12))), "Lenkrakete: life %s s (100, 50, 300, 400, 1200 %%)" % [round(x, 1) for x in life])
    speeds = []
    for k in range(5):
        g.calm(me)
        e = g.fire(me, P.PU_BALL, special=k)
        p, t = [], []
        while e and len(p) < 2:
            t.append(g.race_time())
            p.append(g.vec(e + 0x10))
            g.wait(0.1)
        speeds.append(math.dist(p[0][::2], p[1][::2]) / max(t[1] - t[0], 1e-3) if e else 0)
        time.sleep(0.8)
    check(speeds[1] < speeds[0] < speeds[2] < speeds[4] and speeds[3] < speeds[1], "Glibberkugel: %s units/s (100, 50, 200, 25, 300 %%)" % [round(x, 1) for x in speeds])
    g.end()


def step_life(g):
    secs = (5, 10, 15, 0, 20)
    race(g, {P.PU_FAKE: [(20, 0x10 + k % 3, (100, 100, s)) for k, s in enumerate(secs)]})
    g.calm(g.cs[0])
    els = []
    for k in range(5):
        e = g.fire(g.cs[0], P.PU_FAKE, special=k, rear=1)
        t0 = time.time()
        while g.read(e + 0x44, 1)[0] != 1 and time.time() - t0 < 4:
            time.sleep(0.01)
        g.place(e, (0, 500 + 40 * k, 0))
        els.append((e, g.extra(e, P.PU_FAKE)[2]))
        time.sleep(0.1)
    gone = {}
    while g.race_time() - els[-1][1] < 21 and len(gone) < 5:
        now = {e for e, _ in g.elements()}
        for k, (e, birth) in enumerate(els):
            if k not in gone and e not in now:
                gone[k] = g.race_time() - birth
        time.sleep(0.01)
    check(set(gone) == {0, 1, 2, 4} and all(abs(gone[k] - secs[k]) < 0.15 for k in gone),
          "Liegezeit %s s: gone after %s" % (secs, {k: round(x, 2) for k, x in sorted(gone.items())}))
    g.end()


def step_mix(g):
    race(g, {P.PU_BLUE: [(50, 0x10, (800, 100)), (50, 0x11, (400, 300))], P.PU_SHIELD: [(40, 0x10, (300,)), (30, 0x11, (200,)), (30, 0x12, (600,))]})
    g.fire(g.cs[0], P.PU_BLUE, special=1)
    time.sleep(0.1)
    k = g.i32(g.cs[0] + 0x304)
    a = g.read(g.km("km_vact") + 8 * k, 8)
    g.fire(g.cs[0], P.PU_SHIELD, special=2)
    time.sleep(0.1)
    b = g.read(g.km("km_vact") + 8 * k, 8)
    check(a[P.PU_BLUE] == 1 and b[P.PU_BLUE] == 1 and b[P.PU_SHIELD] == 2 and not b[P.PU_TURBO], "km_vact: %s then %s" % (list(a), list(b)))
    g.end()


def hold(g, player, item, v):
    car = g.cs[player]
    g.write(car + P.CAR_HELD_POWERUP, struct.pack("<i", item))
    g.write(g.u32(0x5E8528) + P.HUD_SHOWN + 4 * player, struct.pack("<i", item))
    g.write(g.km("km_spec") + g.i32(car + 0x304), bytes([v]))


def step_hud(g, two=False):
    looks = [[c | s << 4 for c in range(3)] for s in range(3)]
    flat = [x for row in looks for x in row]
    per = {}
    for i in range(Q.ITEMS_N):                       # item i has the looks i, i + 1, ... of the nine
        n = len(Q.var_cells(i))
        per[i] = [(20, flat[(i + k) % 9], tuple([100] * n)) for k in range(5)]
    per[2] = [(20, flat[k], (800, 100)) for k in range(5)]
    per[7] = [(25, flat[5 + k], (500, 100)) for k in range(4)]
    race(g, per, mode=3 if two else 1)
    tag = "hud2p" if two else "hud"
    for k in range(5 if two else 9):
        item, v = (2, k) if k < 5 else (7, k - 5)
        hold(g, 0, item, v)
        if two:
            hold(g, 1, 7, k % 4)
        time.sleep(0.3)
        g.shot(os.path.join(sys.argv[2], "%s_%s_%s.png" % (tag, Q.VAR_COLORS[flat[k] & 15], Q.VAR_SIZES[flat[k] >> 4])))
    for item in range(Q.ITEMS_N) if not two else ():
        hold(g, 0, item, 1)
        time.sleep(0.2)
        g.shot(os.path.join(sys.argv[2], "hud_item%d_%s.png" % (item, hex(per[item][1][1]))))
    g.end()


def step_hud2p(g):
    step_hud(g, True)


def step_many(g):
    secs, rnd = float(os.environ.get("MANY_S", "60")), random.Random(int(os.environ.get("MANY_SEED", "4")))
    race(g, {i: rand_vars(rnd, i, 5) for i in range(Q.ITEMS_N)}, respawn=10, karts=50,
         track=int(os.environ.get("MANY_TRACK", "0")), drive=True)
    t0, wall, most, els, shot = g.race_time(), time.time(), 0, 0, 0
    made, hits = collections.Counter(), collections.Counter()
    while g.race_time() - t0 < secs and time.time() - wall < secs * 2:
        if time.time() > shot:                       # besides what the karts take: one kart after the other fires
            shot = time.time() + 0.15
            c, item = rnd.choice(g.cs[1:]), rnd.randrange(Q.ITEMS_N)
            g.write(g.km("km_spec") + g.i32(c + 0x304), bytes([rnd.randrange(5)]))
            B.S.fire(g, c, item)
        used, size = g.phys()
        most = max(most, used)
        els = max(els, len(g.elements()))
        for e in g.log_items.take():
            (made if e["what"] == "create" else hits)[B.NAMES[e["kind"]]] += 1
        time.sleep(0.02)
    ran = g.race_time() - t0
    print("  %.0f s of race in %.0f s; at most %d of %d bodies, %d items on the track; fired %s; hits %s" % (
        ran, time.time() - wall, most, size, els, dict(made), dict(hits)))
    check(ran >= secs * 0.95 and most <= size and sum(made.values()) > 50, "the race runs")
    g.shot(os.path.join(sys.argv[2], "many.png"))
    g.end()


if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    g = B.Sim(sys.argv[1])
    try:
        for st in sys.argv[3:]:
            print("== " + st, flush=True)
            globals()["step_" + st](g)
    finally:
        g.kill()
        B.T.restore()
    print("RESULT", "ok" if not bad else "FAIL %d" % len(bad))
    sys.exit(1 if bad else 0)
