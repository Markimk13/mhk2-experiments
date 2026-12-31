"""The evaluation of phys_race.py's recordings (pure functions and the tables of phys_check.py; no game).

A race becomes a summary <id>.sum.json: the events of every kart, and its speed on every 10 units of way. Everything is read
on a grid of 1/60 s, so that 60 and 200 FPS count the same. Events (EVENTS), each with its place on the track:
  loss   more than 6 units/s (22 km/h) slower within 0.05 s without the brake
  turn   the nose turns by more than 12 degrees within 0.05 s (a full lock turns about 6)
  kick   vertical speed up by more than 6 units/s within 0.033 s
  tilt   the kart's up axis turns by more than 8 degrees within 0.033 s
  air    no wheel on the ground for more than 0.25 s
  reset  the kart is set back (a jump of more than 6 units within a step)
An event counts when the second before it was calm (at more than 15 units/s, no other event), so a crash is one event.
"""
import csv
import gzip
import json
import math
import os

EVENTS = ("loss", "turn", "kick", "tilt", "air", "reset")
CELL = 10.0                             # units of way per place
HZ = 60.0


def load(path):
    """kart -> {column: [values]} of a recording."""
    with gzip.open(path, "rt") as f:
        cols = f.readline().strip().split(",")
        out = {}
        for line in f:
            r = line.rstrip("\n").split(",")
            out.setdefault(int(r[1]), []).append(r)
    res = {}
    for k, rows in out.items():
        res[k] = {c: [float(q) for q in col] for c, col in zip(cols, zip(*rows))}
    return res


def grid(k):
    """A kart's columns on a grid of 1/60 s: for each grid time the row nearest to it."""
    t = k["t"]
    n = int((t[-1] - t[0]) * HZ)
    idx, j = [], 0
    for i in range(n + 1):
        want = t[0] + i / HZ
        while j + 1 < len(t) and abs(t[j + 1] - want) <= abs(t[j] - want):
            j += 1
        idx.append(j)
    return {c: [v[j] for j in idx] for c, v in k.items()}


def angle(a, b):
    return abs((math.degrees(a - b) + 180) % 360 - 180)


def raw_events(k):
    """[(index, kind, amount)] on the grid, unfiltered, in order of time; one entry per kind and moment."""
    n = len(k["t"])
    v = [math.sqrt(a * a + b * b + c * c) for a, b, c in zip(k["vx"], k["vy"], k["vz"])]
    nose = [math.atan2(b, a) for a, b in zip(k["fx"], k["fz"])]
    up = list(zip(k["ux"], k["uy"], k["uz"]))
    wheels = [a + b + c + d for a, b, c, d in zip(k["c0"], k["c1"], k["c2"], k["c3"])]
    out, air = [], 0
    last = dict.fromkeys(EVENTS, -99)

    def add(i, kind, amount):
        if i - last[kind] > 18:
            out.append((i, kind, round(amount, 2)))
        last[kind] = i

    for i in range(n - 3):
        jump = math.dist((k["x"][i], k["z"][i]), (k["x"][i + 1], k["z"][i + 1]))
        if jump > 6 or (jump > 3 and jump > 0.05 + 3 * max(v[i], v[i + 1]) / HZ):
            add(i, "reset", jump)
            continue
        if v[i] - v[i + 3] > 6 and max(k["brk"][i:i + 4]) <= 0:
            add(i, "loss", v[i] - v[i + 3])
        if v[i] > 5 and abs(k["uy"][i]) > 0.7 and angle(nose[i], nose[i + 3]) > 12:
            add(i, "turn", angle(nose[i], nose[i + 3]))
        if k["vy"][i + 2] - k["vy"][i] > 6:
            add(i, "kick", k["vy"][i + 2] - k["vy"][i])
        d = sum(a * b for a, b in zip(up[i], up[i + 2]))
        if d < 0.99027:
            add(i, "tilt", math.degrees(math.acos(max(-1.0, min(1.0, d)))))
        air = air + 1 if wheels[i] == 0 else 0
        if air == 15:
            add(i - 14, "air", 0.25)
    out.sort()
    return out, v


def first_ones(raw, v):
    """The events with a calm second before them; an event within a second of another belongs to it."""
    out, last = [], -999
    for i, kind, amount in raw:
        if i - last > HZ and i > 30 and min(v[max(0, i - 30):i]) > 15:
            out.append((i, kind, amount))
        elif out and i - out[-1][0] <= 6 and out[-1][1] != kind:
            out.append((i, kind, amount))           # the same moment: a hit that also turns the kart
        last = i
    return out


def summary(path, track_len):
    """The events and the speed per place of a recording."""
    ev, passes, ways = [], [], 0.0
    for kart, k in load(path).items():
        g = grid(k)
        raw, v = raw_events(g)
        for i, kind, amount in first_ones(raw, v):
            if g["t"][i] < 5:
                continue
            ev.append({"kart": kart, "char": int(g["char"][0]), "t": round(g["t"][i], 2), "kind": kind, "by": amount, "v": round(v[max(0, i - 1)], 1),
                       "prog": round(g["prog"][i], 4), "x": round(g["x"][i], 1), "y": round(g["y"][i], 1), "z": round(g["z"][i], 1),
                       "thr": g["thr"][i], "route": int(g["route"][i])})
        cell, acc = None, []
        for i, t in enumerate(g["t"]):
            if t < 5:
                continue
            ways += v[i] / HZ
            c = int(g["prog"][i] * track_len / CELL)
            if c != cell:
                if acc and cell is not None:
                    passes.append((kart, cell, round(sum(acc) / len(acc), 2), round(min(acc), 2)))
                cell, acc = c, []
            acc.append(v[i])
    return {"events": ev, "passes": passes, "way": round(ways, 1)}


# -- statistics ----------------------------------------------------------------------------
def fisher(a, n, b, m):
    """Two-sided chance of a hits in n passes and b in m when both have the same rate."""
    k, tot = a + b, n + m
    lf = math.lgamma
    p = lambda q: math.exp(lf(n + 1) - lf(q + 1) - lf(n - q + 1) + lf(m + 1) - lf(k - q + 1) - lf(m - k + q + 1)
                           - lf(tot + 1) + lf(k + 1) + lf(tot - k + 1))
    at = p(a)
    return min(1.0, sum(w for q in range(max(0, k - m), min(k, n) + 1) if (w := p(q)) <= at * (1 + 1e-9)))


def rank_z(x, y):
    """Mann-Whitney: z of the ranks of x against y (positive: x is larger)."""
    if len(x) < 4 or len(y) < 4:
        return 0.0
    s = sorted([(q, 0) for q in x] + [(q, 1) for q in y])
    r, i, ties = 0.0, 0, 0
    while i < len(s):
        j = i
        while j < len(s) and s[j][0] == s[i][0]:
            j += 1
        r += sum(1 for q in s[i:j] if q[1] == 0) * (i + j + 1) / 2.0
        ties += (j - i) ** 3 - (j - i)
        i = j
    n, m = len(x), len(y)
    var = n * m / 12.0 * ((n + m + 1) - ties / ((n + m) * (n + m - 1)))
    return (r - n * (n + 1) / 2.0 - n * m / 2.0) / math.sqrt(var) if var > 0 else 0.0


def median(v):
    v = sorted(v)
    n = len(v)
    return (v[n // 2] + v[(n - 1) // 2]) / 2 if n else float("nan")


def cached(out, jid, track_len):
    """The summary of a race in the run folder, made once."""
    dst = os.path.join(out, jid + ".sum.json")
    if os.path.exists(dst):
        with open(dst) as f:
            return json.load(f)
    s = summary(os.path.join(out, jid + ".csv.gz"), track_len)
    with open(dst + ".tmp", "w") as f:
        json.dump(s, f)
    os.replace(dst + ".tmp", dst)
    return s


# -- comparing two builds --------------------------------------------------------------------
BUMPS = ("loss", "turn", "kick", "tilt")        # what a player feels as a jolt
SPAN = 3                                        # places taken together: 30 units


class Runs:
    """All races of one variant (build, FPS) of one setup and track."""

    def __init__(self, sums, track_len):
        self.sums, self.n = sums, max(1, int(track_len / CELL))
        self.passes, self.hits = {}, {}         # cell -> {(race, kart, lap): (mean, lowest, char)}, cell -> {pass: kinds}
        self.way = sum(s["way"] for s in sums)
        for r, s in enumerate(sums):
            chars = {e["kart"]: e["char"] for e in s["events"]}
            for kart, cell, mean, low in s["passes"]:
                self.passes.setdefault(cell % self.n, {})[r, kart, cell // self.n] = (mean, low, chars.get(kart, kart))
            for e in s["events"]:
                c = int(e["prog"] * track_len / CELL)
                self.hits.setdefault(c % self.n, {}).setdefault((r, e["kart"], c // self.n), set()).add(e["kind"])

    def rate(self, kinds):
        """Events per 10,000 units of way."""
        k = sum(1 for s in self.sums for e in s["events"] if e["kind"] in kinds)
        return k, 1e4 * k / max(self.way, 1)

    def at(self, c, kinds):
        """(passes with such an event, passes) over SPAN places from c on."""
        cells = [(c + q) % self.n for q in range(SPAN)]
        n = max((len(self.passes.get(q, ())) for q in cells), default=0)
        hit = {p for q in cells for p, ks in self.hits.get(q, {}).items() if ks & set(kinds)}
        return min(len(hit), n), n

    def speed(self, c):
        """The mean speed of each pass over SPAN places from c on: [(char, speed)]."""
        acc = {}
        for q in range(SPAN):
            for p, (mean, _, char) in self.passes.get((c + q) % self.n, {}).items():
                acc.setdefault(p, [char]).append(mean)
        return [(v[0], sum(v[1:]) / (len(v) - 1)) for v in acc.values() if len(v) == SPAN + 1]


def cmh(tables):
    """Cochran-Mantel-Haenszel over [(a, n, b, m)]: z of a's surplus (positive: more events in a)."""
    num = var = 0.0
    for a, n, b, m in tables:
        k, tot = a + b, n + m
        if n and m and k and tot > 1:
            num += a - k * n / tot
            var += k * n * m * (tot - k) / (tot * tot * (tot - 1))
    return num / math.sqrt(var) if var > 0 else 0.0


def speed_z(x, y):
    """z of x's speeds against y's, each character against its own middle; and the median difference."""
    mid = {}
    for ch, v in x + y:
        mid.setdefault(ch, []).append(v)
    mid = {ch: median(v) for ch, v in mid.items()}
    a, b = [v - mid[ch] for ch, v in x], [v - mid[ch] for ch, v in y]
    return rank_z(a, b), median(a) - median(b) if a and b else 0.0


def apart(found, n, gap=4):
    """The strongest finds [(strength, cell, ...)] that lie more than `gap` places from a stronger one."""
    out = []
    for f in sorted(found, key=lambda q: -abs(q[0])):
        if all(min((f[1] - g[1]) % n, (g[1] - f[1]) % n) > gap for g in out):
            out.append(f)
    return out


# -- crashes, falls and resets -----------------------------------------------------------------
MISHAPS = ("crash", "fall", "reset")


def mishaps(k):
    """[(t, kind, prog, x, z, route)] of one kart from the driver's animation (car+29Ch): 16..19 a crash (counted when it
    also takes 5 units/s within 0.1 s), 15 a fall into water or off the track, 20 set back (without a fall before)."""
    out, st, t = [], k["cstate"], k["t"]
    last = dict.fromkeys(MISHAPS, -99.0)
    j = 0
    for i in range(1, len(t)):
        if st[i] == st[i - 1] or t[i] < 5:
            continue
        while t[j] < t[i] - 0.1:
            j += 1
        speed = lambda q: math.hypot(k["vx"][q], k["vz"][q])
        kind = "fall" if st[i] == 15 else "reset" if st[i] == 20 else "crash" if 16 <= st[i] <= 19 else None
        if kind == "crash":
            e = next((q for q in range(i, len(t)) if t[q] > t[i] + 0.05), len(t) - 1)
            if speed(j) - min(speed(i), speed(e)) < 5:
                kind = None
        if not kind or t[i] - last[kind] < 1.0:
            continue
        last[kind] = t[i]
        if kind == "reset" and t[i] - last["fall"] < 6:
            continue
        out.append((t[i], kind, k["prog"][j], k["x"][j], k["z"][j], int(k["route"][j])))
    return out


def clusters(points, n, span):
    """The densest windows of `span` places on a lap of n: [(first place, [points])], each point in one window only."""
    left, out = list(points), []
    while left:
        cells = {}
        for p in left:
            cells.setdefault(p[0] % n, []).append(p)
        best = max(range(n), key=lambda c: sum(len(cells.get((c + q) % n, ())) for q in range(span)))
        got = [p for q in range(span) for p in cells.get((best + q) % n, ())]
        if not got:
            break
        out.append((best, got))
        left = [p for p in left if p not in got]
    return out


def sudden(rows, rate=300.0):
    """What a placed drive loses in jerks, km/h: the steps in which the speed over the ground falls faster than `rate` km/h per
    second (braking with locked wheels takes about 150). rows: [t, x, y, z, vx, vy, vz, ...]."""
    v = [(r[0], 3.6 * math.hypot(r[4], r[6])) for r in rows]
    return sum(p[1] - q[1] for p, q in zip(v, v[1:]) if p[1] - q[1] > rate * (q[0] - p[0]))
