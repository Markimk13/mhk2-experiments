"""Races with any item settings for the item tests (item_matrix.py, item_geo.py): start one with a
dict of settings, read karts and elements, place karts and items. Sandbox only; the game runs
without keyboard, focus or mouse. The test build has item_log's recorder.

    g = Sim(<build dir>, <planners at, hex>, fps)
    g.race(settings(track=0, karts=31, size=400, special=100, ...))
"""
import math
import os
import shutil
import struct
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
os.environ.setdefault("E2E_PLANNERS", "8D8000")
import item_log as L
import kart_size_test as K
import stats_test as S
import e2e_race as E
G, T, P, f32 = K.G, K.T, S.P, K.f32
INJECT = 0x00884F00                                  # floats: steer, brake, throttle of player 1
NAMES = ("Lenkrakete", "Glibberkugel", "Blaulicht", "Schutzschild", "Wurfloch", "Fakebox", "X-Feld", "Turbodose")
VT = {0x59AFBC: P.PU_HOLE, 0x59B0A4: P.PU_FAKE, 0x59B704: P.PU_XFIELD, 0x59B2BC: P.PU_BALL, 0x59B324: P.PU_MISSILE}
COLS = {n: k for k, n in enumerate(P.ITEM_COLS)}
TRACKS = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")


def resets(g, fall=P.RESET_STD, border=0, key=0, laps=P.LAPS_STD):
    """The laps and the three resets of "Strecke", the resets in tenths of a second (fall -5: the game's time). They count in championships."""
    g.write(g.gp + P.RESET_VALUES, struct.pack("<3i", fall, border, key))
    g.write(g.gp + P.LAPS_VALUE, struct.pack("<i", laps))
    g.write(g.gp + P.RESET_MARK, struct.pack("<I", P.RESET_MAGIC))


def fall_secs(fall, char):
    """The seconds a fall of a character takes with that value of the row "Wasser / Abgrund"."""
    from mhk2patch import model
    return model.hit_seconds(P.PU_HOLE, 1.0, char) if fall < 0 else fall / 10


def settings(**kw):
    """Every setting of a race with its value in the game; change what the case needs. cells: {(column
    name, item): value}; a strength name (size, hit, reach, push, dur, life, special, share) sets its
    whole column, in % for dur."""
    s = dict(track=3, cls=2, mode=1, karts=2, respawn=30, sizes=[100] * 8, tuning=None, cells={}, smart=0,
             block=bytes(P.VAR_BLOCK))                   # block: the variants (model.var_save); zeros: "Normal" and "Spezial"
    cells = {c: v for c, v in zip(P.ITEM_CELLS, P.item_std_values())}
    for k, v in list(kw.items()):
        if k in COLS:
            for c in cells:
                if c[0] == COLS[k]:
                    cells[c] = P.item_from_pct(c, v) if k == "dur" else v
            del kw[k]
    for (col, item), v in kw.pop("cells", {}).items():
        cells[(COLS[col], item)] = v
    if isinstance(kw.get("sizes"), int):
        kw["sizes"] = [kw["sizes"]] * 8
    assert set(kw) <= set(s), kw
    s.update(kw)
    s["cells"] = [cells[c] for c in P.ITEM_CELLS]
    return s


class Sim(G.Game):
    def __init__(self, build, fps=60, name="im_test.exe"):
        self.fps = fps
        exe = os.path.join(T.GAME, name)
        L.build(os.path.join(build, "MHK2-XXL.exe"), exe, fps)
        T.restore()
        self.texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")      # the build's own texts: the ids' formats change between builds
        if not os.path.exists(self.texts + ".bak_sim"):                       # (there: a run that broke off left it)
            shutil.copyfile(self.texts, self.texts + ".bak_sim")
        shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), self.texts)
        super().__init__(exe)
        self.log_items = L.Log(self)
        self.base = int(os.environ["E2E_PLANNERS"], 16)
        self.cs = []

    def kill(self):
        super().kill()
        if os.path.exists(self.texts + ".bak_sim"):
            os.replace(self.texts + ".bak_sim", self.texts)

    # -- reading --
    def i32(self, a):
        return struct.unpack("<i", self.read(a, 4))[0]

    def f(self, a):
        return struct.unpack("<f", self.read(a, 4))[0]

    def vec(self, a):
        return struct.unpack("<3f", self.read(a, 12))

    def km(self, name):
        return K.km(self.base, name)

    def anim(self, car):
        return self.i32(car + 0x29C)

    def hit_state(self, car):
        return self.anim(car) in (15, 24) or self.f(car + 0x268) > 0

    def speed(self, car):
        v = self.vec(car + P.CAR_VELOCITY)
        return math.hypot(v[0], v[2])

    def axes(self, car):
        """Forward and right on the ground, from the frame of the car's body."""
        fr = self.u32(self.u32(car + 0x44) + 0x30)
        x = self.vec(fr + 0x10)
        n = math.hypot(x[0], x[2]) or 1
        return (x[0] / n, x[2] / n), (-x[2] / n, x[0] / n)

    def elements(self):
        """[(address, kind)] of the race's element vector."""
        st = self.race_state()
        begin, end = struct.unpack("<II", self.read(st + 0x48, 8))
        if not begin or end < begin or end - begin > 0x40000:
            return []
        n = (end - begin) // 4
        out = []
        for e in struct.unpack("<%dI" % n, self.read(begin, 4 * n)):
            try:
                kind = VT.get(self.u32(e))
            except OSError:
                continue
            if kind is not None:
                out.append((e, kind))
        return out

    def extra(self, elem, kind):
        """factor (3.0: any variant but "Normal", 1.14-pre141), owner, birth"""
        variant, owner, birth = struct.unpack("<IIf", self.read(elem + P.ITEM_FACTOR[kind], 12))
        return (3.0 if variant else 1.0), owner, birth

    def variant(self, elem, kind):
        return self.u32(elem + P.ITEM_FACTOR[kind])

    def boxes(self):
        """Where the item boxes stand (km_boxes: every box the race updated, box_reg)."""
        size = dict(P.KART_MEM)["km_boxes"] // P.BOX_AIM_N
        raw = self.read(self.km("km_boxes"), dict(P.KART_MEM)["km_boxes"])
        return [self.vec(b + 0x10) for b in (struct.unpack_from("<I", raw, size * k)[0] for k in range(P.BOX_AIM_N)) if b]

    def phys(self):
        world = self.u32(self.u32(self.cs[0] + 0x44) + 0x24)
        return self.u32(world + 0x4C), self.u32(world + 0x48)          # used, all

    # -- a race --
    def race(self, s, drive=False):
        w = lambda a, *v: self.write(self.gp + a, struct.pack("<%di" % len(v), *v))
        K.set_sizes(self, 100)
        w(P.CHAR_SIZE_VALUES, *s["sizes"])
        w(P.CHAR_SMART_VALUES, *[s["smart"]] * 7)
        w(P.KARTS_VALUE, s["karts"])
        w(P.KARTS_MARK, P.KARTS_MAGIC)
        w(0x28, *[s["track"]] * 4)
        w(0x48, 0)
        w(P.ITEM_RESPAWN_VALUE, s["respawn"], 0)
        w(P.ITEM_PERITEM_VALUE, 1)
        w(P.ITEM_CELL_VALUES, *s["cells"])
        self.write(self.gp + P.var_block(0), s["block"])
        w(P.VAR_MARK, P.VAR_MAGIC)
        self.write(self.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))
        self.write(self.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))
        if s["tuning"]:
            S.tuning(self, s["tuning"])
        self.write(INJECT, struct.pack("<3f", 0, 0, 0))
        self.start_time_trial(s["cls"], s["track"], mode=s["mode"])
        while self.race_time() < 1.0:
            time.sleep(0.02)
        self.cs = K.cars(self)
        t0 = time.time()
        while self.anim(self.cs[0]) == 20 and time.time() - t0 < 20:
            time.sleep(0.05)
        self.log_items.take()
        if drive:
            E.take_over(self, 0)
        return self.cs

    def end(self):
        self.write(INJECT, struct.pack("<3f", 0, 0, 0))
        self.page(0)
        time.sleep(1.5)

    def wait(self, secs):
        """secs of race time"""
        t = self.race_time() + secs
        t0 = time.time()
        while self.race_time() < t and time.time() - t0 < 10 * secs + 5:
            time.sleep(0.005)

    def gas(self, steer=0.0, brake=0.0, throttle=0.0):
        self.write(INJECT, struct.pack("<3f", steer, brake, throttle))

    def fire(self, car, kind, special=0, rear=0, wait=2.0):
        """The car fires kind; the element (None: none, Blaulicht, Schild, Turbodose have none)."""
        self.log_items.take()
        self.write(self.km("km_spec") + self.i32(car + 0x304), bytes([special]))
        self.write(car + 0x31D, bytes([rear]))
        S.fire(self, car, kind)
        self.write(car + 0x31D, b"\0")
        if kind in (2, 3, 7):
            return None
        t0 = time.time()
        while time.time() - t0 < wait:
            ev = self.log_items.take()
            self.last = ev
            for e in ev:
                if e["what"] == "create" and e["car"] == car and e["kind"] == kind:
                    return e["elem"]
            time.sleep(0.002)
        return None

    def ghosts(self, karts):
        """These karts cannot be hit by any item any more (+2ACh, which every hit loop asks)."""
        for c in karts:
            self.write(c + 0x2AC, b"\1")

    def calm(self, car, limit=15):
        t0 = time.time()
        while (self.hit_state(car) or self.speed(car) > 0.5) and time.time() - t0 < limit:
            time.sleep(0.05)
        time.sleep(0.2)

    def place(self, elem, pos):
        """Put an element (and its drawn parts) at pos."""
        raw = struct.pack("<3f", *pos)
        kind = VT[self.u32(elem)]
        for off in ((0x60, 0x64) if kind == P.PU_HOLE else (0x4C,) if kind == P.PU_BALL else ()):
            m = self.u32(elem + off)
            if m:
                self.write(m + 0x10, raw)
                if kind == P.PU_HOLE:
                    self.write(m + 0x31, b"\0")
        self.write(elem + 0x10, raw)

    # -- the Wurfloch's drawing --
    def hole_tris(self, elem):
        """The triangles the hole's ProjectedTexture draws: [((x, y, z) * 3)]."""
        pt = self.u32(elem + 0x60)
        a, b = struct.unpack("<II", self.read(pt + 0x38, 8))
        n = (b - a) // 0x24
        raw = self.read(a, n * 0x24) if n else b""
        v = [struct.unpack_from("<3f", raw, 0x24 * k) for k in range(n)]
        return [v[k:k + 3] for k in range(0, n - 2, 3)]


def covered(tris, x, z):
    """Is (x, z) under one of the triangles (seen from above)? the heights there"""
    out = []
    for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in tris:
        d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(d) < 1e-9:
            continue
        u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d
        w = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d
        if u >= -1e-4 and w >= -1e-4 and u + w <= 1.0001:
            out.append(u * ay + w * by + (1 - u - w) * cy)
    return out


def steep(tri):
    """The y of the triangle's unit normal (0: a wall)."""
    a, b, c = tri
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    return abs(n[1]) / (math.sqrt(sum(x * x for x in n)) or 1)


def disc_cover(tris, centre, radius, n=24):
    """Share of the disc (points of a grid) that the drawn triangles cover, per half and whole."""
    inner = [0, 0]
    outer = [0, 0]
    for i in range(n):
        for j in range(n):
            x = (2 * (i + 0.5) / n - 1)
            z = (2 * (j + 0.5) / n - 1)
            r = math.hypot(x, z)
            if r > 1:
                continue
            got = bool(covered(tris, centre[0] + x * radius, centre[2] + z * radius))
            part = inner if r < 0.5 else outer
            part[0] += got
            part[1] += 1
    return inner[0] / inner[1], outer[0] / outer[1]
