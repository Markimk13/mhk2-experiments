"""The six-digit seeds of the challenges (patch 1.14, issues #44 and #45) in a sandbox game (no keyboard, focus or mouse of the user).

usage: challenge_seeds.py <build dir> <out dir> [draws] [type] [old]     (all three without a word)

<build dir>: a patcher output with labels.json (this tool writes it when it is missing: it builds the working tree's patcher).
Pictures in <out dir>.

draws: the game's own ch_draw for all 800000 seeds and for the daily challenge of 100000 days, called in a loop by a small stub on
       the game's thread, against challenge_draw() and challenge_medals(), the random ones with every preset in turn; ch_daily_seed, ch_mix and ch_parse too.
       draws0, draws1, draws2: the same in three parts, to run side by side in three game folders.
type:  "341 720" with the space and "341720" typed with real key presses (the game's WM_KEYDOWN handler), Enter twice; the space
       leaves the field selected; bad seeds: the prompt.
old:   an old save: challenges.dat with 32-bit seeds, the best time of today under the old marker DAYC, old phantoms
       daily-<today>, chal-current and chal-341720. No old best time, no old phantom in a race, the old list file unchanged. Then a
       list file with seeds that no build writes: no crash.
"""
import functools
import math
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


def mix(values):
    """The stub's hash over 32-bit words (FNV-1a, a word at a time)."""
    h = 0x811C9DC5
    for v in values:
        h = (h ^ v) * 0x01000193 & 0xFFFFFFFF
    return h


class Batch:
    """Runs a routine of the patch for many inputs in one call of the test build's command slot. It takes no new memory in the
    game: the stub goes into the zeros at the end of the patch's own section, the rows into the buffer of the update check, which
    only the start of the game uses. A row's result overwrites its input."""
    BUF, END = P.UPD_BUF, 0x00886000

    def __init__(self, g, lab):
        self.g, self.lab = g, lab
        image, pe = open(C.MOUSE_EXE, "rb").read(), None
        pe = struct.unpack_from("<I", image, 0x3C)[0]
        n, opt = struct.unpack_from("<H", image, pe + 6)[0], struct.unpack_from("<H", image, pe + 20)[0]
        base = struct.unpack_from("<I", image, pe + 52)[0]
        for k in range(n):
            at = pe + 24 + opt + 40 * k
            if image[at:at + 7] == b".mod200":
                _, va, size, raw = struct.unpack_from("<4I", image, at + 8)
        self.room = size - len(image[raw:raw + size].rstrip(b"\0")) - 16
        self.code = base + va + size - self.room

    def run(self, func, rows, hashed=(), fields=(("eax",),), into=(P.CH_DAY, P.CH_PRESET)):
        """rows: (eax, day, CH_PRESET) per call (into: where the last two go; edx = the last one too). fields: what comes back: ("abs", address), ("eax",), ("edx",); with hashed, a list of
        ("abs", address) and ("gp", offset), mix() of those comes first."""
        L = lambda v: struct.pack("<I", v & 0xFFFFFFFF)
        n_out = len(fields) + bool(hashed)
        size = 4 * max(3, n_out)
        per = (self.END - self.BUF - 4) // size
        count = self.END - 4
        c = b"\x60\xBD" + L(self.lab["tune_T"]) + b"\x8B\x1D" + L(P.GP_POINTER) + b"\xBE" + L(self.BUF)
        loop = len(c)
        c += b"\x8B\x46\x04\xA3" + L(into[0]) + b"\x8B\x46\x08\xA3" + L(into[1]) + b"\x8B\xD0\x8B\x06\xB9" + L(self.lab[func]) + b"\xFF\xD1"
        at = 0
        if hashed:
            c += b"\xBF" + L(0x811C9DC5)                                           # mov edi, the hash
            for kind, v in hashed:
                c += (b"\x33\x3D" if kind == "abs" else b"\x33\xBB") + L(v)         # xor edi, the word
                c += b"\x69\xFF" + L(0x01000193)                                   # imul edi, edi
            c += b"\x89\x3E"
            at = 4
        for kind, *v in fields:
            if kind == "abs":
                c += b"\xA1" + L(v[0])
            c += (b"\x89\x56" if kind == "edx" else b"\x89\x46") + bytes([at])
            at += 4
        c += b"\x83\xC6" + bytes([size]) + b"\xFF\x0D" + L(count)
        c += b"\x0F\x85" + L(loop - len(c) - 6) + b"\x61\xC3"
        assert len(c) <= self.room, "%d bytes for the stub, %d free" % (len(c), self.room)
        g, res, pad = self.g, [], b"\0" * (size - 12)
        g.write(self.code, c)
        for i in range(0, len(rows), per):
            part = rows[i:i + per]
            g.write(self.BUF, b"".join(struct.pack("<3I", *(x & 0xFFFFFFFF for x in r)) + pad for r in part))
            g.write(count, L(len(part)))
            TB.slot(g, self.code, 0)
            raw = g.read(self.BUF, size * len(part))
            res += [struct.unpack_from("<%dI" % n_out, raw, size * k) for k in range(len(part))]
        return res


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def draws(g, out, build, part=None):
    """part: a third of the seeds (by track) and of the days, to run side by side in three game folders."""
    b = Batch(g, F.labels(build))
    tracks, all_days = (range(8), range(155500, 255500)) if part is None else (
        (range(0, 3), range(3, 6), range(6, 8))[part], range(155500 + part * 34000, min(155500 + (part + 1) * 34000, 255500)))
    hashed = [("gp", 0x20), ("gp", 0x58), ("abs", P.CH_START), ("abs", P.CH_LEN)] + [("gp", P.TUNE_VALUES + 4 * k) for k in range(8)]
    fields = [("abs", P.CH_SET)] + [("abs", P.CH_MEDALS + 4 * k) for k in range(3)]
    presets = (*range(P.CH_N_NAMED), *range(P.CH_PRESET_MIX, P.CH_PRESET_MIX + P.CH_SET_COUNT))
    for f in ("challenge_pace_cum", "challenge_pace_rows", "challenge_flat"):    # slow, and the same on every call
        setattr(model, f, functools.lru_cache(None)(getattr(model, f)))
    F.put_pick(g, 0, 3)                                         # the driver Pumpkin; the preset comes from CH_PRESET
    days = list(all_days)
    got = [r[0] for r in b.run("ch_daily_seed", [(d, 0, 0) for d in days])]
    check("ch_daily_seed of %d days is challenge_daily_seed()" % len(days), got == [P.challenge_daily_seed(d) for d in days])
    seeds = [P.CH_SEED_FIRST + t * P.CH_TRACK_SEEDS + r for t in tracks for r in range(P.CH_TRACK_SEEDS)]
    for what, rows in (("all %d seeds of the tracks %s" % (len(seeds), list(tracks)), [(s, 0, presets[s % len(presets)]) for s in seeds]),
                       ("the daily challenges of %d days" % len(days), [(P.challenge_daily_seed(d), d, 7) for d in days])):
        t0 = time.time()
        res = b.run("ch_draw", rows, hashed, fields)
        t1, bad, off, kinds, places = time.time(), [], [], [0, 0], set()
        for (seed, day, preset), (h, col, *medals) in zip(rows, res):
            track, start, share, char, values = model.challenge_draw(seed, day, preset, 3)
            if not (h == mix((track, char, bits(start), bits(share)) + tuple(values)) and col < P.CH_SET_COUNT + P.CH_N_NAMED and model.challenge_values(col) == values):
                bad.append((seed, day, col))
                continue
            kinds[col >= P.CH_SET_COUNT] += 1
            places.add((track, start, share))
            d = max(abs(a - m) for a, m in zip(struct.unpack("<3f", struct.pack("<3I", *medals)), model.challenge_medals(seed, day, preset)))
            if d > 1e-4:
                off.append((d, seed, day))
        check("%s: track, driver, start and length (every bit) and values as in Python (%d with a set, %d with a preset)" % (what, *kinds), not bad,
              "%d wrong %r; the game %.1f s, Python %.1f s" % (len(bad), bad[:2], t1 - t0, time.time() - t1))
        # the game rounds a sum of 24-bit floats, Python one of 53 bits: close to half a hundredth they can differ by one
        check("%s: the medal times as in Python, in at most 1 of 1000 one hundredth off (rounding)" % what,
              len(off) < len(rows) / 1000 and max(off, default=(0,))[0] < 0.0101, "%d off, at most %.4f s" % (len(off), max(off, default=(0,))[0]))
        if what[:3] == "all":
            check("... %d different stretches (track, start, length)" % len(seeds), len(places) == len(seeds), "%d" % len(places))
    offers(b, part or 0)
    if part:
        return
    ticks = [k * 700 for k in range(50000)] + [0xFFFFFFFF, 0x80000000]
    check("ch_mix is challenge_mix()", [r[0] for r in b.run("ch_mix", [(t, 0, 0) for t in ticks])] == [P.challenge_mix(t) for t in ticks])
    texts = ["341720", "341 720", " 3 4 1 7 2 0 ", "100000", "899999", "", " ", "99999", "099999", "900000", "999999", "34172", "3417200",
             "34 172", "0341720", "4294967295", "10000341720", "34172a", "341-720", "341720/", "3417:0", "999999999999999", "000000"]
    at, rows = b.BUF + 0x800, []                                # behind the few rows of this call
    for t in texts:
        g.write(at, t.encode() + b"\0")
        rows.append((at, 0, 0))
        at += len(t) + 1
    have = [(d, v) if d else None for v, d in b.run("ch_parse", rows, (), (("eax",), ("edx",)))]
    want = [P.challenge_parse_seed(t) for t in texts]
    check("ch_parse of %d texts is challenge_parse_seed()" % len(texts), have == want, repr([x for x in zip(texts, have, want) if x[1] != x[2]]))


def offers(b, part):
    """The three offers of Zufall, the game's against Python, for each chance and track; how often a Mix is among them and where."""
    at, t0 = C.km_field("km_offers", C.MOUSE_EXE), time.time()
    for chance in range(P.CH_CHANCES):
        # (the preset "drawn" is only a place for the chance: edx)
        rows = [((k % 8 + 1) * P.CH_TRACK_SEEDS + 4711, P.challenge_mix(k + 1 + part * 1000000 + chance * 200000), chance) for k in range(120000)]
        got = [tuple(r[0] >> 8 * n & 0xFF for n in range(3)) for r in b.run("offers_make", rows, (), (("abs", at),), (P.CH_SEED, P.CH_PRESET))]
        bad = [r for r, o in zip(rows, got) if o != P.challenge_roll_offers(r[0] // P.CH_TRACK_SEEDS - 1, r[2], r[1])]
        check("%d %%: %d offers as in Python" % (P.CH_CHANCE_STEP * chance, len(rows)), not bad, "%d wrong %r; %.0f s" % (len(bad), bad[:2], time.time() - t0))
        check("... always three different ones", all(len(set(o)) == 3 for o in got))
        mix = [[k >= P.CH_PRESET_MIX for k in o] for o in got]
        n = [sum(sum(m) == k for m in mix) / len(mix) for k in range(4)]
        p, cap = chance / (P.CH_CHANCES - 1), P.CH_CHANCE_CAP[chance]
        want = [math.comb(cap, k) * p ** k * (1 - p) ** (cap - k) for k in range(4)]
        check("... 0, 1, 2, 3 Mixes in %s %%, at the places %s" % (" ".join("%.2f" % (100 * x) for x in n), [sum(m[k] for m in mix) for k in range(3)]),
              all(abs(a - b_) < 0.006 for a, b_ in zip(n, want)) and all(abs(sum(m[k] for m in mix) - sum(map(sum, mix)) / 3) < 900 for k in range(3)), "wanted %r" % want)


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
    no_ghost(g, "today's challenge with an old best time and phantom", P.CHL_ITEM_NEXT)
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
    for k in range(len(JUNK)):
        TB.to_entry(g, len(JUNK) - 1 - k)
        preset = JUNK_PRESETS[-1 - k] - 1
        want = P.challenge_draw(JUNK[-1 - k], 0, preset if 0 <= preset < P.CH_N_NAMED else P.TUNE_PRESET_DEFAULT, F.pick(g)[1])
        got = F.settings_of(g)
        check("a list entry with seed %d: drawn as in Python, no crash" % JUNK[-1 - k], g.u32(P.CH_SEED0) == JUNK[-1 - k]
              and (got["track"], got["char"], got["values"]) == (want[0], want[3], want[4]), repr((got, want)))
    g.shot(os.path.join(out, "junk.png"))


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(C.__file__), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"],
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
                        if step[:5] == "draws":
                            draws(g, out, build, int(step[5:]) if step[5:] else None)
                        else:
                            {"type": typing, "old": old}[step](g, out, build, *args)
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
