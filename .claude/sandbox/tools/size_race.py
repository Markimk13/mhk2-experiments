"""Pace by kart size in whole races (sandbox): 7 computer karts, each character with another size, the sizes rotated.
usage: size_race.py <build dir> <out csv> [--tune name|a,..,h] [--tracks 0,5,..] [--rot 0-6] [--secs S] [--smart 0|1]
       [--same SIZE (all karts)] [--stops file (every fall from over 30 to under 15 units/s)]
Sizes 50, 50, 100, 100, 100, 200, 200 shifted by the rotation, Staerke 100 % for all (so crashes do not favour the
heavy karts). One csv line per kart: build, tune, track, rotation, character, size, laps after S seconds, median and 90 %
speed after 4 s, share of the time below 15 units/s (crashed, stuck, set back).
size_race.py report <csv>...: per build and tune the laps of each size as a share of the 100 % karts' laps. The
characters' own pace is taken out: each kart counts against the mean of its character in all rotations.
"""
import collections, csv, math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TOOLS)
MIX = (50, 100, 200, 100, 50, 200, 100)
if sys.argv[1] == "report":
    D = collections.defaultdict(list)
    for f in sys.argv[2:]:
        for b, t, tr, rot, ch, size, laps, *_ in csv.reader(open(f)): D[b, t].append((tr, rot, ch, int(size), float(laps)))
    for k, rows in sorted(D.items()):
        race, char = collections.defaultdict(list), collections.defaultdict(list)
        for tr, rot, ch, s, l in rows: race[tr, rot].append(l)
        q = [(ch, s, l / (sum(race[tr, rot]) / len(race[tr, rot]))) for tr, rot, ch, s, l in rows]
        for ch, s, x in q: char[ch].append(x)
        by = collections.defaultdict(list)
        for ch, s, x in q: by[s].append(x / (sum(char[ch]) / len(char[ch])))
        m = {s: sum(v) / len(v) for s, v in by.items()}
        print("%-10s %-10s %2d races: " % (*k, len(race)) + " ".join("%d %%: %.3f +- %.3f (n %d)" % (
            s, m[s] / m[100], math.sqrt(sum((x - m[s]) ** 2 for x in v) / max(len(v) - 1, 1) / len(v)), len(v)) for s, v in sorted(by.items())))
    sys.exit()


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name); v = type(default)(sys.argv[i + 1]); del sys.argv[i:i + 2]
        return v
    return default


TUNE, TRACKS, ROT = opt("--tune", "Formel1"), opt("--tracks", "0,5"), opt("--rot", "0-6")
SAME, STOPS = opt("--same", 0), opt("--stops", "")
SECS, SMART = opt("--secs", 45.0), opt("--smart", 1)
build, outfile = sys.argv[1], sys.argv[2]
import kart_size_test as K
import stats_test as S
import e2e_race as E
from mhk2patch.consts import TUNE_PRESETS, char_size_pack
from mhk2patch.pe import PE
G, T, P, f32 = K.G, K.T, S.P, K.f32
vals = {n.replace(" ", ""): v for n, v in TUNE_PRESETS}.get(TUNE) or [int(x) for x in TUNE.split(",")]
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "srace_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "170"], check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
a, _, b = ROT.partition("-")
try:
    for track in map(int, TRACKS.split(",")):
        for rot in range(int(a), int(b or a) + 1):
            K.set_sizes(g, 100)
            S.tuning(g, list(vals))
            sizes = [SAME or MIX[(i + rot) % 7] for i in range(7)]
            g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *[char_size_pack(s, 100) for s in sizes + [100]]))
            g.write(g.gp + P.CHAR_SMART_VALUES, struct.pack("<7i", *[SMART] * 7))
            g.write(g.gp + 0x58, struct.pack("<i", 0))
            g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 8)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
            for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
            g.write(g.gp + 0x48, struct.pack("<i", 0))
            g.start_time_trial(5, track, mode=1)
            cs = K.cars(g); E.take_over(g, 0)
            first = [f32(g, c + 0x220) for c in cs]
            sp = [[] for _ in cs]; fast = [0] * len(cs)
            while g.race_time() < SECS:
                if g.race_time() > 4:
                    for q, c in zip(sp, cs): q.append(math.hypot(*struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))[::2]))
                    for i, (q, c) in enumerate(zip(sp, cs)):
                        if q[-1] > 30: fast[i] = 1
                        elif q[-1] < 15 and fast[i] and STOPS:      # from over 30 to under 15 units/s: where, and how
                            fast[i] = 0
                            x, y, z = struct.unpack("<3f", g.read(c + 0x10, 12)); fr = g.u32(g.u32(c + 0x44) + 0x30)
                            near = min(math.dist((x, y, z), struct.unpack("<3f", g.read(o + 0x10, 12))) for o in cs if o != c)
                            up = f32(g, fr + 0x24)
                            with open(STOPS, "a") as f: print(TUNE, track, rot, round(f32(g, c + 0x90) / 0.2 * 100), "%.2f" % g.race_time(), "%.3f" % (f32(g, c + 0x220) % 1), "%.0f %.1f %.0f" % (x, y, z), "anim", g.u32(c + P.CAR_ANIM), "near %.1f" % near, "up %.2f" % up, "v", " ".join("%.0f" % v for v in q[-8:]), file=f)
                time.sleep(0.05)
            laps = [f32(g, c + 0x220) - q for c, q in zip(cs, first)]
            with open(outfile, "a", newline="") as f:
                for i, c in enumerate(cs[1:], 1):
                    size = round(f32(g, c + 0x90) / 0.2 * 100)         # from the wheel radius
                    csv.writer(f).writerow((os.path.basename(os.path.abspath(build)), TUNE, track, rot, g.u32(c + P.CAR_CHAR), size, "%.4f" % laps[i],
                        "%.2f" % sorted(sp[i])[len(sp[i]) // 2], "%.2f" % sorted(sp[i])[len(sp[i]) * 9 // 10], "%.3f" % (sum(v < 15 for v in sp[i]) / len(sp[i]))))
            print(track, rot, ["%.2f" % x for x in laps], flush=True)
            g.page(0); time.sleep(1.5)
finally:
    g.kill(); T.restore()
