"""The kart size of "Fahrer" (#41 point 4): races with every kart at one size, in the sandbox
(no keyboard, focus or mouse). Belongs in sandbox/tools/ (set TOOLS below to its folder).
Since the size scales the physics and the camera too (1.14, model.kart_scaled): per kart its mass
and wheel radius from the Car object, the speed 2 s and 4 s after the start, the camera's longest
distance (driver cameras of player 1, +A8h), a picture of the grid at the start.

usage: kart_size_test.py <build dir> <out dir> [size,size,...] [track,track,...] [--secs N] [--karts N]
                         [--cls N] [--preset NAME]   (class 0..5, default 4 = 250 cc; --preset: a tuning
                                                      preset for class 5, such as "Maximale Energie")
                         [--mix a,..,h]   (size 0: the seven characters and "Du")   [--smart] ("Verbessert")
                         [--routes] ("Abkürzungen")   [--two] (a championship of two players)   [--races] (no time trial and challenge)
                         [--all] (the row "Größe" of "Gegner" with "Pro Fahrer" off; those of "Fahrer" then at 150 %)

For each track and size (default 100, 50, 200 on Insel and Ägypten): "Pro Fahrer" on, every
character and "Du" at that size, a single championship race at 250 cc with six computer karts,
player 1 driven by the game's computer driver (e2e_race.take_over). Checks and counts per race:
- km_szon and km_size of every kart (the size, or 100 where the race does not count),
- the scale of each kart's drawn model (the length of the root frame's right axis),
- how many collision boxes with the stock half sizes times the size are in the game's memory
  (a scan of its private memory for the three floats),
- per kart, sampled every 0.05 s: the laps driven, the share of samples with all four wheels on
  the ground, flips (up axis pointing down), resets (animation 20), hard hits (the speed drops by
  25 units/s or more between two samples from above 45), speeds above 150 units/s (blow-ups),
- a picture after 12 s.
Then one time trial at the last size: km_szon must be 0 and the model at scale 1.
"""
import ctypes
import math
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import ghostlib as G
import ghosttest as T
import stats_test as S
import e2e_race as E

P, f32 = S.P, S.f32
TRACKS = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")
HALF = (0.625, 0.2, 0.555)       # karts.txt "chassis size"


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", ctypes.c_ulong), ("RegionSize", ctypes.c_size_t),
                ("State", ctypes.c_ulong), ("Protect", ctypes.c_ulong), ("Type", ctypes.c_ulong)]


def count_boxes(g, size):
    """How often the three half sizes times size / 100 stand in a row in the game's private memory."""
    f32h = struct.unpack("<3f", struct.pack("<3f", *HALF))          # the game multiplies the float32 values
    want = [h * (size / 100.0) for h in f32h]
    pat = struct.pack("<f", want[0])                                # x: 0.625 * s is exact for every size
    k32 = ctypes.windll.kernel32
    k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    addr, n, mbi = 0x10000, 0, MBI()
    while addr < 0x7FFF0000 and k32.VirtualQueryEx(g.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        base, rs = mbi.BaseAddress or 0, mbi.RegionSize
        if mbi.State == 0x1000 and mbi.Type == 0x20000 and mbi.Protect in (0x04, 0x40):   # committed, private, rw
            try:
                d = g.read(base, rs)
                i = d.find(pat)
                while 0 <= i <= len(d) - 12:                        # y, z within float rounding
                    _, y, z = struct.unpack_from("<3f", d, i)
                    n += abs(y - want[1]) < 1e-6 and abs(z - want[2]) < 1e-6
                    i = d.find(pat, i + 4)
            except OSError:
                pass
        addr = base + rs
    return n


CAM_VT = 0x597BFC                               # class DriverCameraControl


def find_values(g, val):
    """Addresses of the dword val in the game's private memory (4-aligned)."""
    k32 = ctypes.windll.kernel32
    k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    addr, mbi, hits, pat = 0x10000, MBI(), [], struct.pack("<I", val)
    while addr < 0x7FFF0000 and k32.VirtualQueryEx(g.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        base, rs = mbi.BaseAddress or 0, mbi.RegionSize
        if mbi.State == 0x1000 and mbi.Type == 0x20000 and mbi.Protect in (0x04, 0x40):
            try:
                d = g.read(base, rs)
                i = d.find(pat)
                while i >= 0:
                    if i % 4 == 0:
                        hits.append(base + i)
                    i = d.find(pat, i + 4)
            except OSError:
                pass
        addr = base + rs
    return hits


def cam_far(g, car):
    """The longest distance (+A8h) of the driver cameras that follow car and have one (0 if none)."""
    return [round(f32(g, c + 0xA8), 3) for c in find_values(g, CAM_VT) if g.u32(c + 0xA4) == car and f32(g, c + 0xA8) > 0]


def km(base, name):
    at = base
    for n, size in P.KART_MEM:
        if n == name:
            return at
        at += size
    raise SystemExit("no " + name)


def cars(g):
    cm = g.u32(0x5E8520)
    arr, end = g.u32(cm + 0x10), g.u32(cm + 0x14)
    return [g.u32(arr + 4 * k) for k in range((end - arr) // 4)]


def model_scale(g, car):
    m = g.u32(car + (P.CAR_MODEL_LOD if g.read(car + P.CAR_LOD_FLAG, 1)[0] else P.CAR_MODEL))
    clump = g.u32(m + P.MODEL_CLUMP) if m else 0
    fr = g.u32(clump + 4) if clump else 0
    if not fr:
        return float("nan")
    return math.sqrt(sum(x * x for x in struct.unpack("<3f", g.read(fr + 0x10, 12))))


MIX = [50, 80, 120, 150, 200, 70, 180, 130]     # "mix": the seven characters and "Du"


def kart_sizes(g, base, n, name="km_size"):
    """The size (or with "km_str" the mass) of the race's first n karts in percent."""
    return [P.size_pct(c) for c in g.read(km(base, name), n)]


def stored(v):
    """A percent as the game keeps it; a value of P.char_size_pack as it is."""
    return P.size_code(v) if v in P.SIZE_STEPS else v


def set_sizes(g, size):
    """"Pro Fahrer" on (own values: every character "Standard", not improved, on), every size at size."""
    g.write(g.gp + P.PERCHAR_VALUE, struct.pack("<i", P.PERCHAR_ON))
    g.write(g.gp + P.CHAR_TEMPO_VALUES, struct.pack("<7i", *[P.OPP_STANDARD] * 7))
    g.write(g.gp + P.CHAR_SMART_VALUES, struct.pack("<7i", *[0] * 7))
    g.write(g.gp + P.CHAR_ON_VALUES, struct.pack("<7i", *[1] * 7))
    g.write(g.gp + P.CHARS_MARK, struct.pack("<I", P.CHARS_MAGIC))
    g.write(g.gp + P.CHARS_ON_MARK, struct.pack("<I", P.CHARS_ON_MAGIC))
    g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *map(stored, MIX if size == 0 else [size] * 8)))
    g.write(g.gp + P.CHARS_SIZE_MARK, struct.pack("<I", P.CHARS_SIZE_MAGIC))


KARTS = 7                                       # --karts N: the karts of the race (row "Computer-Karts" + 1)
CLS = 4                                         # --cls N
PRESET = None                                   # --preset NAME (class 5)
SMART = ROUTES = TWO = ALL = False


def race(g, out, base, track, size, secs, shots):
    set_sizes(g, 150 if ALL else size)
    if ALL:
        g.write(g.gp + P.PERCHAR_VALUE, struct.pack("<i", 0))
        g.write(g.gp + P.SIZE_ALL_VALUE, struct.pack("<2I", P.size_code(size), P.SIZE_ALL_MAGIC))
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", KARTS))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    g.write(g.gp + 0x2E6C, struct.pack("<2i", -125, 0))
    g.write(g.gp + P.CHAR_SMART_VALUES, struct.pack("<7i", *[int(SMART)] * 7))
    g.write(g.gp + P.ROUTES_VALUE, struct.pack("<i", int(ROUTES)))
    g.write(g.gp + P.ROUTES_MARK, struct.pack("<I", P.ROUTES_MAGIC))
    g.write(g.gp + 0x2D94, b"NEWG")
    g.write(g.gp + 0x2D98, b"STDG")
    for i in range(4):                                  # a championship takes its track from its list
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    if PRESET:
        S.tuning(g, dict(P.TUNE_PRESETS)[PRESET])
    g.start_time_trial(CLS, track, mode=3 if TWO else 1)              # a championship race (250 cc unless --cls)
    time.sleep(0.5)
    cs = cars(g)
    szon = g.u32(km(base, "km_szon"))
    sizes = kart_sizes(g, base, len(cs))
    scales = [model_scale(g, c) for c in cs]
    if size:
        boxes = "boxes at this size in memory %d" % count_boxes(g, size)
    else:
        chars = list(g.read(km(base, "km_char"), len(cs)))
        want = [MIX[7] if k == 0 else MIX[c] for k, c in enumerate(chars)]
        boxes = "characters %s, sizes wanted %s, boxes in memory per size %s" % (
            chars, want, {v: count_boxes(g, v) for v in sorted(set(want))})
    print("%s, class %d%s, size %s: %d karts, km_szon %d, km_size %s, model scale %s, %s"
          % (TRACKS[track], CLS, " " + PRESET if PRESET else "", size or "mix", len(cs), szon, sizes, " ".join("%.2f" % s for s in scales), boxes), file=out, flush=True)
    print("  mass %s, wheel radius %s, camera of player 1: longest distance %s (3.536 at 100 %%)"
          % (" ".join("%.1f" % f32(g, c + 0x60) for c in cs), " ".join("%.2f" % f32(g, c + 0x90) for c in cs),
             cam_far(g, cs[0])), file=out, flush=True)
    tag = "%s_c%d_%s" % (TRACKS[track].replace("Ä", "Ae").replace(" ", ""), CLS, size or "mix")
    g.shot(os.path.join(shots, tag + "_grid.png"))
    pos = [struct.unpack("<3f", g.read(c + 0x10, 12)) for c in cs]
    near = sorted((round(math.dist(pos[i], pos[j]), 1), i, j) for i in range(len(cs)) for j in range(i))[:3]
    print("  on the grid: the nearest pairs %s" % near, file=out, flush=True)
    E.take_over(g, 0)
    if TWO:
        E.take_over(g, 1)
    st = {c: dict(laps0=f32(g, c + 0x220), n=0, ground=0, flips=0, resets=0, hits=0, blow=0, top=0.0,
                  v=None, anim=0, up=False, v2=None, v4=None) for c in cs}
    t0, shot = g.race_time(), False
    while g.race_time() - t0 < secs:
        for c in cs:
            s = st[c]
            v = struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))
            sp = math.sqrt(sum(x * x for x in v))
            anim = struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0]
            veh = g.u32(c + 0x44)
            contact = [struct.unpack("<i", g.read(veh + 0x34 + 0x84 * k + 0x18, 4))[0] for k in range(4)] if veh else [0] * 4
            fr = g.u32(veh + 0x30) if veh else 0
            upy = f32(g, fr + 0x24) if fr else 1.0
            s["n"] += 1
            s["ground"] += all(contact)
            if upy < 0 and not s["up"]:
                s["flips"] += 1
            s["up"] = upy < 0
            if anim == 20 and s["anim"] != 20:
                s["resets"] += 1
            s["anim"] = anim
            if s["v"] is not None and s["v"] > 45 and s["v"] - sp >= 25:
                s["hits"] += 1
            if sp > 150:
                if not s["blow"] or sp > s["top"] + 100:
                    print("  FAST kart %d (size %d) %.0f units/s at (%.1f %.1f %.1f), before it %.0f at (%.1f %.1f %.1f), animation %d, %.1f s"
                          % ((cs.index(c), sizes[cs.index(c)], sp) + struct.unpack("<3f", g.read(c + 0x10, 12)) + (s["v"] or 0,) + s.get("p", (0, 0, 0))
                             + (anim, g.race_time())), file=out, flush=True)
                s["blow"] += 1
            s["p"] = struct.unpack("<3f", g.read(c + 0x10, 12))
            s["top"] = max(s["top"], sp)
            s["v"] = sp
            rt = g.race_time()
            if s["v2"] is None and rt >= 2.0:
                s["v2"] = sp
            if s["v4"] is None and rt >= 4.0:
                s["v4"] = sp
        if not shot and g.race_time() - t0 > 12:
            g.shot(os.path.join(shots, tag + ".png"))
            shot = True
        time.sleep(0.05)
    mins = (g.race_time() - t0) / 60
    for k, c in enumerate(cs):
        s = st[c]
        print("  kart %d (size %3d): %.2f laps, wheels down %3.0f %%, flips %d, resets %d, hard hits %d (%.1f/min), "
              "samples > 150 u/s %d, top %.1f, speed at 2 s / 4 s %s / %s"
              % (k, sizes[k], f32(g, c + 0x220) - s["laps0"], 100.0 * s["ground"] / max(s["n"], 1), s["flips"],
                 s["resets"], s["hits"], s["hits"] / mins, s["blow"], s["top"],
                 "%.1f" % s["v2"] if s["v2"] is not None else "-", "%.1f" % s["v4"] if s["v4"] is not None else "-"),
              file=out, flush=True)
    tot = {key: sum(st[c][key] for c in cs) for key in ("flips", "resets", "hits", "blow")}
    print("  all karts: flips %d, resets %d, hard hits %d, blow-up samples %d"
          % (tot["flips"], tot["resets"], tot["hits"], tot["blow"]), file=out, flush=True)
    g.page(0)
    time.sleep(1.5)


def time_trial(g, out, base, size):
    set_sizes(g, size)
    g.start_time_trial(4, 3, mode=0)
    time.sleep(0.5)
    cs = cars(g)
    print("time trial, size %s set: km_szon %d, km_size %s, model scale %s"
          % (size, g.u32(km(base, "km_szon")), kart_sizes(g, base, len(cs)),
             " ".join("%.2f" % model_scale(g, c) for c in cs)), file=out, flush=True)
    g.page(0)
    time.sleep(1.5)


def challenge(g, out, base, size):
    """A random challenge started from the menu as a player does (as e2e_race.py): the sizes must not count."""
    import challenge_flow as F
    set_sizes(g, size)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    F.press(g, P.MODE_ITEM_CH)
    F.draw(g, P.CH_ITEM_RANDOM)
    n0 = g.init_count()
    F.press(g, P.CH_ITEM_NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.5)
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) <= 0.0 and time.time() - t0 < 60:
        time.sleep(0.05)
    time.sleep(0.5)
    cs = cars(g)
    print("challenge, size %s set: mode %d, km_szon %d, km_size %s, model scale %s"
          % (size or "mix", g.u32(g.gp + 0x1C), g.u32(km(base, "km_szon")), kart_sizes(g, base, len(cs)),
             " ".join("%.2f" % model_scale(g, c) for c in cs)), file=out, flush=True)
    g.page(0)
    time.sleep(1.5)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--secs" in sys.argv:
        args.remove(sys.argv[sys.argv.index("--secs") + 1])
    build, outdir = args[0], args[1]
    sizes = [int(x) for x in args[2].split(",")] if len(args) > 2 else [100, 50, 200]
    tracks = [int(x) for x in args[3].split(",")] if len(args) > 3 else [2, 3]
    secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 90.0
    global KARTS, CLS, PRESET, SMART, ROUTES, TWO, ALL, MIX
    SMART, ROUTES, TWO, ALL = ("--" + x in sys.argv for x in ("smart", "routes", "two", "all"))
    if "--mix" in sys.argv:
        x = sys.argv[sys.argv.index("--mix") + 1]
        args.remove(x)
        MIX = [int(v) for v in x.split(",")]
    if "--karts" in sys.argv:
        KARTS = int(sys.argv[sys.argv.index("--karts") + 1])
        args.remove(sys.argv[sys.argv.index("--karts") + 1])
    if "--cls" in sys.argv:
        CLS = int(sys.argv[sys.argv.index("--cls") + 1])
        args.remove(sys.argv[sys.argv.index("--cls") + 1])
    if "--preset" in sys.argv:
        PRESET = sys.argv[sys.argv.index("--preset") + 1]
        args.remove(PRESET)
    from mhk2patch.pe import PE                     # the build's own section .mod200d (it moves with the code's size)
    data = open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()
    base = P.IMAGE_BASE + next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
    os.makedirs(outdir, exist_ok=True)
    os.environ["E2E_PLANNERS"] = "%X" % base
    out = open(os.path.join(outdir, "result.txt"), "a", encoding="utf-8")

    class Tee:
        def write(self, s):
            sys.stdout.write(s)
            out.write(s)

        def flush(self):
            sys.stdout.flush()
            out.flush()
    tee = Tee()
    exe = os.path.join(T.GAME, "ks_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        for track in tracks:
            for size in sizes:
                race(g, tee, base, track, size, secs, outdir)
        if "--races" not in sys.argv:
            time_trial(g, tee, base, sizes[-1])
            challenge(g, tee, base, sizes[-1])
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
