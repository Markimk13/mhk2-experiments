"""The grid from the race's first frame to the start: does each kart stay where it was put? Sandbox only; no keyboard, focus or mouse.
Belongs in sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_grid.py <build dir> <out dir> <track:karts:sizes> ...     (E2E_PLANNERS)
sizes: one for all, or seven with commas (the characters; "Du" 100); 190/50: *Größe* 190 %, *Stärke* 50 %. The first race of a track is the
reference: the later ones print the karts that stand more than 0.5 units from its places at the start, with character, size, strength. Player 1 at the back ("Startplatz"). Per race: each kart's place in
the order of the grid at the first frame, how far it moved until the clock starts, the pairs that changed their order in the
race's places, the nearest two karts, the pairs whose boxes stand in each other (depth, kart, kart). Then at 0.1 to 1 s of the race: player 1's place (it stands), how far the others moved.
SEED=n (environment): "Fahrer" and the tuning of combos_champ.py's seed n instead of the sizes; PRESET=name: a tuning preset;
OLD=1: a build before the variants (the walkthrough's older marker)."""
import math
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import item_base as B  # noqa: E402
import kart_size_test as K  # noqa: E402

P = B.P


def inside(pos, axes, half):
    """[(depth, i, j)] of the karts whose boxes stand in each other, seen from above; `half`: each box's half extents."""
    out = []
    for i in range(len(pos)):
        for j in range(i):
            if abs(pos[i][1] - pos[j][1]) > half[i][1] + half[j][1] + 1:
                continue
            d = pos[i][0] - pos[j][0], pos[i][2] - pos[j][2]
            depth = 99.0
            for ax in axes[i] + axes[j]:
                room = sum(abs(ax[0] * a[0] + ax[1] * a[1]) * h for k in (i, j) for a, h in zip(axes[k], (max(half[k][0], half[k][2]), min(half[k][0], half[k][2]))))
                depth = min(depth, room - abs(ax[0] * d[0] + ax[1] * d[1]))
            if depth > 0:
                out.append((round(depth, 2), i, j))
    return sorted(out, reverse=True)


build, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
if os.environ.get("OLD"):
    from mhk2patch import settings as ST
    ST.TOUR_MAGIC, ST.TOUR_DONE_ALL = P.TOUR_MAGIC2, P.TOUR_DONE_ALL & ~(1 << P.TOUR_VARS)
tuning = list(dict(P.TUNE_PRESETS)[os.environ.get("PRESET", "250 cc")])
g = B.Sim(build, 60, name="cg_test.exe")
base = {}
try:
    for spec in sys.argv[3:]:
        track, karts, sizes = spec.split(":")
        split = [[int(y) for y in x.split("/")] for x in sizes.split(",")]
        sizes = [x[0] if len(x) == 1 else P.char_size_pack(*x) for x in split]
        sizes = sizes * 7 if len(sizes) == 1 else sizes
        s = B.settings(track=int(track), cls=5, mode=1, karts=int(karts), tuning=tuning, sizes=sizes[:7] + [100])
        real, seen = g.start_time_trial, {}

        def start(*a, **k):
            g.write(g.gp + P.STARTPOS_VALUE, struct.pack("<i", 1))
            g.write(g.gp + P.STARTPOS_MARK, struct.pack("<I", P.STARTPOS_MAGIC))
            if os.environ.get("SEED"):
                import random
                import combos_rand as R
                n = int(os.environ["SEED"])
                v = R.settings(random.Random(n), slots=False)
                g.write(g.gp + P.PERCHAR_VALUE, v[R.Q.PERCHAR_VALUE])
                g.write(g.gp + P.CHARS_MARK, v[R.Q.CHARS_MARK])
                g.write(g.gp + P.TUNE_VALUES, R.i32(*random.Random(n).choice([p for x, p in R.Q.TUNE_PRESETS if x not in ("Schnecke", "50 cc")])))
            r = real(*a, **k)
            t0 = time.time()
            first, last, clock = None, None, 0
            while time.time() - t0 < 30:
                try:
                    cs = B.K.cars(g)
                    t = g.race_time()
                    pos = [g.vec(c + 0x10) for c in cs]
                    race = g.u32(0x5E8520)
                    places = struct.unpack("<%di" % len(cs), g.read(g.u32(race + 0x48), 4 * len(cs)))
                except (OSError, struct.error, ZeroDivisionError):
                    continue
                if len(cs) != int(karts):
                    continue
                if first is None or t <= 0 and max(math.dist(a, b) for a, b in zip(first, pos)) > 60:
                    first, p0 = pos, places
                    t1 = time.time()
                last = pos, places, t
                axes = [g.axes(c) for c in cs]
                if t > 0.0:
                    break
                time.sleep(0.005)
            later = []
            for at in (0.1, 0.2, 0.3, 0.5, 1.0):
                while g.race_time() < at:
                    time.sleep(0.002)
                now = [g.vec(c + 0x10) for c in cs]
                pl = struct.unpack("<%di" % len(cs), g.read(g.u32(race + 0x48), 4 * len(cs)))
                far = sorted(range(len(cs)), key=lambda k: math.dist(now[k], now[0]))[1:6]
                later.append("%.1f s: place %d, moved most %.1f; next to it %s" % (
                    at, pl[0] + 1, max(math.dist(x, y) for x, y in zip(now, last[0])),
                    ", ".join("kart %d place %d %.1f away, moved %.1f, height %+.1f" % (k, pl[k] + 1, math.dist(now[k], now[0]), math.dist(now[k], last[0][k]), now[k][1] - last[0][k][1]) for k in far)))
            seen["later"] = later
            seen["inside"] = inside(last[0], axes, [g.vec(c + 0x64) for c in cs])
            seen.update(first=first, p0=p0, last=last, wait=time.time() - t1)
            return r
        g.start_time_trial = start
        cs = g.race(s)
        g.start_time_trial = real
        chars = g.read(g.km("km_char"), len(cs))
        size = K.kart_sizes(g, g.base, len(cs))
        order = struct.unpack("<%di" % len(cs), g.read(g.km("km_order"), 4 * len(cs)))
        a, (b, places, t) = seen["first"], seen["last"]
        moved = [math.dist(x, y) for x, y in zip(a, b)]
        by = sorted(range(len(cs)), key=lambda k: places[k])
        near = min((math.dist(b[i], b[j]), i, j) for i in range(len(cs)) for j in range(i))
        print("%s, %d karts, sizes %s: moved until the start (%.1f s, clock %.2f): most %.1f, over 1 unit: %s; nearest pair %.1f (karts %d, %d)" % (
            B.TRACKS[int(track)], len(cs), sizes, seen["wait"], t, max(moved),
            ["kart %d (size %d) %.1f (%.1f %.1f %.1f) -> (%.1f %.1f %.1f)" % ((k, size[k], moved[k]) + tuple(a[k]) + tuple(b[k])) for k in range(len(cs)) if moved[k] > 1][:10], *near), flush=True)
        print("     boxes in each other: %d %s" % (len(seen["inside"]), seen["inside"][:6]), flush=True)
        print("     places at the start: %s\n     the grid's order:    %s" % (by, list(order[1:] + order[:1]) if order[0] == 0 else list(order)), flush=True)
        ref = base.setdefault((track, karts), b)
        strength = K.kart_sizes(g, g.base, len(cs), "km_str") if not os.environ.get("OLD") else size
        print("     off the reference: %s" % ([("kart %d" % k, "char %d size %d strength %d" % (chars[k], size[k], strength[k]),
              "%.1f %.1f %.1f" % tuple(y - x for x, y in zip(ref[k], b[k]))) for k in range(len(cs)) if math.dist(ref[k], b[k]) > 0.5]), flush=True)
        for x in seen["later"]:
            print("     " + x, flush=True)
        g.shot(os.path.join(out, "grid_%s.png" % spec.replace(":", "_").replace(",", "-").replace("/", "s")))
        g.end()
finally:
    g.kill()
    B.T.restore()
