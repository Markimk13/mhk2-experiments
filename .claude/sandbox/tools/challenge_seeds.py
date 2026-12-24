"""The six-digit seeds of the challenges (patch 1.14, issues #44 and #45) in a sandbox game (no keyboard, focus or mouse of the user).

usage: challenge_seeds.py <build dir> <out dir> [draws] [type] [old]     (all three without a word, about 2 minutes)

<build dir>: a patcher output with labels.json (this tool writes it when it is missing: it builds the working tree's patcher).
Pictures in <out dir>.

draws: the game's own ch_draw for all 800000 seeds and for the daily challenge of 100000 days, called in a loop by a small stub on
       the game's thread, against challenge_draw() and challenge_medals(), the random ones with every preset in turn; ch_daily_seed, ch_mix and ch_parse too.
type:  "341 720" with the space and "341720" typed with real key presses (the game's WM_KEYDOWN handler), Enter twice; the space
       leaves the field selected; bad seeds: the prompt.
old:   an old save: challenges.dat with 32-bit seeds, the best time of today under the old marker DAYC, old phantoms
       daily-<today>, chal-current and chal-341720. No old best time, no old phantom in a race, the old list file unchanged. Then a
       list file with seeds that no build writes: no crash.
"""
import ctypes
import functools
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import challenge_tabs as TB
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import prep_ghost as PG
from mhk2patch import model

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
for _name in ("challenge_sets", "challenge_pace_cum"):      # slow; the same on every call
    setattr(model, _name, functools.lru_cache(None)(getattr(model, _name)))


def alloc(g, size):
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.VirtualAllocEx.restype = ctypes.c_void_p
    k32.VirtualAllocEx.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32)
    mem = k32.VirtualAllocEx(g.h, None, size, 0x3000, 0x40)
    assert mem
    return mem


class Batch:
    """Runs a routine of the patch for many inputs in one call of the test build's command slot."""
    N = 100000

    def __init__(self, g, lab):
        self.g, self.lab = g, lab
        self.code, self.inp, self.out = alloc(g, 0x1000), alloc(g, 12 * self.N), alloc(g, 64 * self.N)

    def run(self, func, rows, fields):
        """rows: (eax, day[, CH_PRESET]) per call. fields: what is read after it: ("abs", address), ("gp", offset), ("eax",), ("edx",)."""
        L = lambda v: struct.pack("<I", v & 0xFFFFFFFF)
        count = self.code + 0xF00
        c = b"\x60\xBD" + L(self.lab["tune_T"]) + b"\x8B\x1D" + L(P.GP_POINTER) + b"\xBE" + L(self.inp) + b"\xBF" + L(self.out)
        loop = len(c)
        c += b"\x8B\x46\x04\xA3" + L(P.CH_DAY) + b"\x8B\x46\x08\xA3" + L(P.CH_PRESET) + b"\x8B\x06\xB9" + L(self.lab[func]) + b"\xFF\xD1"
        for k, (kind, *v) in enumerate(fields):
            if kind == "abs":
                c += b"\xA1" + L(v[0])
            elif kind == "gp":
                c += b"\x8B\x83" + L(v[0])
            c += (b"\x89\x57" if kind == "edx" else b"\x89\x47") + bytes([4 * k])
        c += b"\x83\xC6\x0C\x83\xC7" + bytes([4 * len(fields)]) + b"\xFF\x0D" + L(count)
        c += b"\x0F\x85" + L(loop - len(c) - 6) + b"\x61\xC3"
        g, res = self.g, []
        g.write(self.code, c)
        for at in range(0, len(rows), self.N):
            part = rows[at:at + self.N]
            g.write(self.inp, struct.pack("<%dI" % (3 * len(part)), *(x & 0xFFFFFFFF for r in part for x in (r if len(r) == 3 else (*r, 0)))))
            g.write(count, L(len(part)))
            g.r.call(self.code, timeout=60.0)
            res.append(g.read(self.out, 4 * len(fields) * len(part)))
        return b"".join(res)


def draws(g, out, build):
    b = Batch(g, F.labels(build))
    fields = [("gp", 0x20), ("gp", 0x58), ("abs", P.CH_START), ("abs", P.CH_LEN), ("abs", P.CH_SET)]
    fields += [("abs", P.CH_MEDALS + 4 * k) for k in range(3)] + [("gp", P.TUNE_VALUES + 4 * k) for k in range(8)]
    days = range(155500, 255500)
    n = P.CH_N_PRESETS
    for f in ("challenge_pace_cum", "challenge_pace_rows"):    # slow, and the same on every call
        setattr(model, f, functools.lru_cache(None)(getattr(model, f)))
    F.put_pick(g, 0, 3)                                         # the driver Pumpkin; the preset comes from CH_PRESET
    got = b.run("ch_daily_seed", [(d, 0) for d in days], [("eax",)])
    check("ch_daily_seed of 100000 days is challenge_daily_seed()", list(struct.unpack("<%dI" % len(days), got)) == [P.challenge_daily_seed(d) for d in days])
    for what, rows in (("all %d seeds" % P.CH_SEED_COUNT, [(s, 0, s % n) for s in range(P.CH_SEED_FIRST, P.CH_SEED_FIRST + P.CH_SEED_COUNT)]),
                       ("the daily challenges of 100000 days", [(P.challenge_daily_seed(d), d, 7) for d in days])):
        t0 = time.time()
        raw = b.run("ch_draw", rows, fields)
        t1, bad, off, kinds = time.time(), [], [], [0, 0]
        for (seed, day, preset), v in zip(rows, struct.iter_unpack("<2i2fi3f8i", raw)):
            track, start, share, char, values = model.challenge_draw(seed, day, preset, 3)
            kinds[v[4] >= P.CH_SET_COUNT] += 1
            if not (v[:4] == (track, char, start, share) and v[8:] == values and model.challenge_values(v[4]) == values):
                bad.append((seed, day, v))
            d = max(abs(a - m) for a, m in zip(v[5:8], model.challenge_medals(seed, day, preset)))
            if d > 1e-4:
                off.append((d, seed, day))
        check("%s: track, driver, start and length (every bit) and values as in Python (%d with a set, %d with a preset)" % (what, *kinds), not bad,
              "%d wrong %r; the game %.1f s, Python %.1f s" % (len(bad), bad[:2], t1 - t0, time.time() - t1))
        # the game rounds a sum of 24-bit floats, Python one of 53 bits: close to half a hundredth they can differ by one
        check("%s: the medal times as in Python, in at most 1 of 1000 one hundredth off (rounding)" % what,
              len(off) < len(rows) / 1000 and max(off, default=(0,))[0] < 0.0101, "%d off, at most %.4f s" % (len(off), max(off, default=(0,))[0]))
        if what[:3] == "all":
            check("... %d different stretches (track, start, length)" % P.CH_SEED_COUNT,
                  len({raw[k:k + 4] + raw[k + 8:k + 16] for k in range(0, len(raw), 64)}) == P.CH_SEED_COUNT)
    ticks = [k * 700 for k in range(50000)] + [0xFFFFFFFF, 0x80000000]
    got = struct.unpack("<%dI" % len(ticks), b.run("ch_mix", [(t, 0) for t in ticks], [("eax",)]))
    check("ch_mix is challenge_mix()", list(got) == [P.challenge_mix(t) for t in ticks])
    texts = ["341720", "341 720", " 3 4 1 7 2 0 ", "100000", "899999", "", " ", "99999", "099999", "900000", "999999", "34172", "3417200",
             "34 172", "0341720", "4294967295", "10000341720", "34172a", "341-720", "341720/", "3417:0", "999999999999999", "000000"]
    mem, at, rows = alloc(g, 0x1000), 0, []
    for t in texts:
        g.write(mem + at, t.encode() + b"\0")
        rows.append((mem + at, 0))
        at += len(t) + 1
    got = struct.unpack("<%dI" % (2 * len(texts)), b.run("ch_parse", rows, [("eax",), ("edx",)]))
    want = [P.challenge_parse_seed(t) for t in texts]
    have = [(got[2 * k + 1], got[2 * k]) if got[2 * k + 1] else None for k in range(len(texts))]
    check("ch_parse of %d texts is challenge_parse_seed()" % len(texts), have == want, repr([x for x in zip(texts, have, want) if x[1] != x[2]]))


def field(g):
    n = g.u32(g.menu + 0x190)
    cap = g.u32(g.menu + 0x194)
    return g.read(g.menu + 0x180 if cap < 16 else g.u32(g.menu + 0x180), n).decode("cp1252")


def real_select(g):
    """The game's own "menu select" of the result and name pages reads the real input again (prep_ghost.py's stub)."""
    stub = PG.NAME_STUB
    g.write(stub, b"\xE9" + struct.pack("<i", TB.PC.INPUT_READ - (stub + 5)))


def typing(g, out, build):
    real_select(g)
    for text in ("341 720", "341720"):
        TB.to_tab(g, P.CH_TAB_RANDOM)
        press(g, TB.first(g) + TB.SEED, wait=0.6)
        check("the page of the seed, the field selected", (g.menu_state(), C.sel(g)) == (P.PAGE_NAME, 1), "%02X %d" % (g.menu_state(), C.sel(g)))
        seen = []
        for c in text:
            TB.real_press(g, ord(c))
            seen.append(C.sel(g))
        check("%r typed: the text, the field stays selected" % text, field(g) == text and seen == [1] * len(text), "%r %r" % (field(g), seen))
        g.shot(os.path.join(out, "type_%d.png" % len(text)))
        TB.real_press(g, 0x0D)
        time.sleep(0.4)
        check("Enter: 'Weiter' selected, the text unchanged", (g.menu_state(), C.sel(g), field(g)) == (P.PAGE_NAME, 0, text), "%02X %d %r" % (g.menu_state(), C.sel(g), field(g)))
        TB.real_press(g, 0x0D)
        time.sleep(0.6)
        lines = [s for _, _, s in C.items(g)]
        check("Enter: the challenge of 341 720 with its seed in two blocks", (g.menu_state(), g.u32(P.CH_SEED0), g.u32(P.CH_DAY)) == (P.PAGE_CH, 341720, 0)
              and any("eed 341 720" in s for s in lines), "%02X %d %r" % (g.menu_state(), g.u32(P.CH_SEED0), lines))
        g.shot(os.path.join(out, "typed_%d.png" % len(text)))
    press(g, TB.first(g) + TB.SEED, wait=0.6)
    for c in "999 999":
        TB.real_press(g, ord(c))
    TB.real_press(g, 0x0D)
    time.sleep(0.3)
    TB.real_press(g, 0x0D)
    time.sleep(0.6)
    check("999 999 is no seed: still the page, the text kept", (g.menu_state(), field(g)) == (P.PAGE_NAME, "999 999"), "%02X %r" % (g.menu_state(), field(g)))
    g.shot(os.path.join(out, "type_bad.png"))
    press(g, 0, key=0, wait=0.6)
    check("back: the challenge page, 341 720 still drawn", (g.menu_state(), g.u32(P.CH_SEED0)) == (P.PAGE_CH, 341720))


def no_ghost(g, what, item):
    """The race of the challenge drawn: no phantom, no best time."""
    check("%s: no best time on the page" % what, f32(g, P.CH_BEST) == 0.0, "%.2f" % f32(g, P.CH_BEST))
    n0 = g.init_count()
    press(g, item, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.3)
    time.sleep(3.0)
    check("%s: the race has no phantom" % what, g.read(g.gp + 0x54, 1)[0] == 0, "gp+54h %d, phantom's character %s" % (g.read(g.gp + 0x54, 1)[0], F.ghost_char(g)))


OLD_SEEDS = (1834201977, 402917355, 2900417731, 12345, 0)


def old_files():
    """What a build before the six-digit seeds left behind."""
    day = TB.today()
    lst = os.path.join(T.PH, "challenges.dat")
    with open(lst, "wb") as f:
        for k, s in enumerate(OLD_SEEDS):
            f.write(struct.pack("<IIfiiiii", 0, s, 3.21, k, 1200, 40, 250, 3 | 1 << 8))
        f.write(struct.pack("<IIfiiiii", day, (day * 0x9E3779B1 & 0xFFFFFFFF) ^ 0x5EED35, 4.56, 2, 1100, 20, 260, 2 | 1 << 8))
    ghost = next(os.path.join(T.PH, f) for f in sorted(os.listdir(T.PH)) if f.endswith(".mhk2"))
    for name in ["daily-%d" % day, "chal-current", "chal-341720"] + ["chal-%d" % s for s in OLD_SEEDS]:
        shutil.copyfile(ghost, os.path.join(T.PH, name + ".mhk2"))
    s = os.path.join(T.GAME, "settings.dat")
    d = bytearray(open(s, "rb").read())
    struct.pack_into("<IIf", d, P.DAILY_ENTRY - 4, 0x43594144, day, 5.67)
    open(s, "wb").write(d)
    return lst, open(lst, "rb").read()


def old(g, out, build, lst, raw):
    TB.to_tab(g, P.CH_TAB_DAILY)
    check("the old save's block is loaded (DAYC, today)", g.u32(g.gp + P.DAILY_ENTRY) == 0x43594144, "%08X" % g.u32(g.gp + P.DAILY_ENTRY))
    g.shot(os.path.join(out, "old_daily.png"))
    TB.to_tab(g, P.CH_TAB_LIST)
    check("the list is empty", g.u32(P.CHL_COUNT) == 0, "%d" % g.u32(P.CHL_COUNT))
    TB.to_tab(g, P.CH_TAB_DAILY)
    no_ghost(g, "today's challenge with an old best time and phantom", P.CH_ITEM_NEXT)
    g.page(0)
    G_restart(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    press(g, TB.first(g) + TB.SEED, wait=0.6)
    for c in "341720":
        TB.real_press(g, ord(c))
    press(g, 0, wait=0.6)
    check("341 720 drawn", g.u32(P.CH_SEED0) == 341720 and g.menu_state() == P.PAGE_CH)
    press(g, P.CH_ITEM_SAVE, wait=0.6)
    new = os.path.join(T.GAME, P.STR_CHL_FILE)
    check("'Speichern' writes the new list file, the old one is unchanged", os.path.getsize(new) == P.CHL_ENTRY and open(lst, "rb").read() == raw)
    no_ghost(g, "a saved challenge whose number an old phantom has", P.CH_ITEM_NEXT)


def G_restart(g):
    """A new process with the same files: the race just loaded is left behind."""
    g.kill()
    time.sleep(1.0)
    g.__init__(C.MOUSE_EXE)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))


JUNK = (0, 1, 99999, 900000, 1834201977, 0xFFFFFFFF)
JUNK_PRESETS = (0, 6, 21, 255, 20, 0)            # the entries' preset + 1: none (no build writes it for day 0), 5, one that is none, ..., 19 = Maximale Energie


def junk(g, out):
    TB.to_tab(g, P.CH_TAB_LIST)
    TB.key(g, "down")
    for k in range(len(JUNK)):
        preset = JUNK_PRESETS[-1 - k] - 1
        want = P.challenge_draw(JUNK[-1 - k], 0, preset if 0 <= preset < P.CH_N_PRESETS else P.TUNE_PRESET_DEFAULT, F.pick(g)[1])
        got = F.settings_of(g)
        check("a list entry with seed %d: drawn as in Python, no crash" % JUNK[-1 - k], g.u32(P.CH_SEED0) == JUNK[-1 - k]
              and (got["track"], got["char"], got["values"]) == (want[0], want[3], want[4]), repr((got, want)))
        TB.key(g, "down")
    g.shot(os.path.join(out, "junk.png"))


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_seeds")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    try:
        for part in sys.argv[3:] or ("draws", "type", "old"):
            for step in (("old", "junk") if part == "old" else (part,)):
                T.restore()
                args = old_files() if step == "old" else ()
                if step == "junk":
                    with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                        for s, p in zip(JUNK, JUNK_PRESETS):
                            f.write(struct.pack("<IIfiiiii", 0, s, 0.0, 1, 1200, 40, 250, 3 | P.CH_DRAW_VERSION << P.CHL_VER_SHIFT | p << P.CHL_PRESET_SHIFT))
                g = G.Game(C.MOUSE_EXE)
                try:
                    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                    if step == "junk":
                        junk(g, out)
                    else:
                        {"draws": draws, "type": typing, "old": old}[step](g, out, build, *args)
                finally:
                    g.kill()
                    time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_seeds", texts)
        os.remove(texts + ".bak_seeds")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
