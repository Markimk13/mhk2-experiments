"""The times of the karts that are still on the road when the race ends (payload/finish_times.py).
Sandbox only; no keyboard, focus or mouse.

usage: finish_test.py <build dir> <out dir> live|pace [size] [--track N] [--karts N] [--cls N] [--mode N]
                      [--tune A,..,H] [--tempo N] [--secs S] [--stand K,K..] [--laps N]

  live: player 1 is driven by the game's computer driver until it finishes (in mode 3 player 2 too).
        Then every kart's laps, progress and times, in race order, against model.finish_times and
        the order of the race. --stand K,..: these karts are held at the start (their place is
        written again and again), so they have no finished lap. --force (with --mode 3): a computer
        kart is put through the line just before player 1 with a time 10 s longer than the race
        time then (player 1 must move up past it), and one just after player 1 with a time 0.05 s
        shorter than player 1's (its time must be raised to player 1's); model.finish_order.
  pace: player 1 stands on the grid, so the race does not end and the others drive all three laps.
        When the first kart is through, and when a quarter and half of them are, the estimate of
        model.finish_times and the game's (mean of the finished laps, 90 s without one) are
        compared with the times the karts then really reach.
--laps N (1.14, payload/laps.py): a race of N laps; the counter starts at 3 - N, slot 0 holds the laps up to its own.
TAG= names the output file, --secs the longest wait (default 400).
"""
import os, statistics, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import stats_test as S
import e2e_race as E
from mhk2patch import model
from mhk2patch.pe import PE
G, T, P = K.G, K.T, S.P


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


TRACK, KARTS, CLS, MODE = opt("--track", 7), opt("--karts", 7), opt("--cls", 5), opt("--mode", 1)
TUNE = [int(v) for v in opt("--tune", "100,100,100,100,100,100,100,100").split(",")]
TEMPO, SECS = opt("--tempo", 100), opt("--secs", 400.0)
STAND = [int(v) for v in opt("--stand", "").split(",") if v]
LAPS = opt("--laps", 3)
FORCE = "--force" in sys.argv
if FORCE:
    sys.argv.remove("--force")
build, outdir, step = sys.argv[1:4]
SIZE = int(sys.argv[4]) if len(sys.argv) > 4 else 100
os.makedirs(outdir, exist_ok=True)
data = open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()
os.environ["E2E_PLANNERS"] = "%X" % (P.IMAGE_BASE + next(
    r for n, r, *_ in PE(bytearray(data)).sections() if n.rstrip(b"\0") == P.KART_SECTION))
exe = os.path.join(T.GAME, "finish_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
out = open(os.path.join(outdir, os.environ.get("TAG", "") + step + ".txt"), "w", encoding="utf-8")


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def start(g):
    K.set_sizes(g, SIZE)
    S.tuning(g, TUNE)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", KARTS))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    g.write(g.gp + 0x2E6C, struct.pack("<2i", TEMPO, 0))
    g.write(g.gp + 0x2D94, b"NEWG")
    g.write(g.gp + 0x2D98, b"STDG")
    g.write(g.gp + P.CHAR_TEMPO_VALUES, struct.pack("<7i", *[TEMPO] * 7))
    g.write(g.gp + P.RESET_VALUES, struct.pack("<4i", *P.RESET_DEFAULTS, LAPS))
    g.write(g.gp + P.RESET_MARK, struct.pack("<I", P.RESET_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", TRACK))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.start_time_trial(CLS, TRACK, mode=MODE)
    return E.cars(g)


def sample(g, cs):
    """[(laps, progress, [lap 1, 2, 3], state, lap timer)] per kart number"""
    r = []
    for c in cs:
        d = g.read(c + 0x220, 0xB4)
        f = lambda o: struct.unpack_from("<f", d, o - 0x220)[0]
        i = lambda o: struct.unpack_from("<i", d, o - 0x220)[0]
        r.append((i(0x264), f(0x220), [f(0x258), f(0x25C), f(0x260)], i(0x2D0), f(0x250)))
    return r


def order(g, n):
    return list(struct.unpack("<%di" % n, g.read(g.u32(g.u32(E.CARS) + 0x38), 4 * n)))


def mss(t):
    return "%d:%05.2f" % (t // 60, t % 60)


def finish_kart(g, car, total):
    """Puts a computer kart through the line: three laps of total / 3 and its lap counter 3."""
    g.write(car + 0x258, struct.pack("<3f", total / 3, total / 3, total - 2 * (total / 3)))
    g.write(car + 0x264, struct.pack("<i", 3))


def live(g, cs):
    n, humans = len(cs), 2 if MODE == 3 else 1
    for h in range(humans):
        E.take_over(g, h)
    held = {k: g.read(cs[k] + 0x10, 12) for k in STAND}
    t0, s = time.time(), sample(g, cs)
    line, forced, p1 = None, {}, None
    while time.time() - t0 < SECS:
        for k, v in held.items():
            g.write(cs[k] + 0x10, v)
        before, s = s, sample(g, cs)
        if FORCE:
            if line is None:
                line = next((b[1] for b, a in zip(before, s) if a[0] >= 3 and b[0] < 3), None)
            free = [k for k in range(humans, n) if s[k][0] < 3 and k not in forced]
            now = struct.unpack("<f", g.read(g.u32(E.CARS) + 0x20, 4))[0]
            if line is not None and "before" not in forced.values() and s[0][0] == 2 and s[0][1] > line - 0.03 and free:
                forced[free[-1]] = "before"
                finish_kart(g, cs[free[-1]], now + 10.0)
            if s[0][0] >= 3 and p1 is None:
                p1 = list(s[0][2])
                if free:
                    forced[free[-1]] = "after"
                    finish_kart(g, cs[free[-1]], sum(p1) - 0.05)
        if all(s[h][0] >= 3 for h in range(humans)) and all(x[0] >= 3 or x[3] == 4 for x in s):
            break
        time.sleep(0.03)
    else:
        return say("player 1 did not finish: %s" % (s[0],))
    # finish_times sets the laps of the others to 3: theirs are the ones of the sample before
    s = [(b[0] if b[0] < 3 and a[3] == 4 and k >= humans else a[0],) + a[1:] for k, (b, a) in enumerate(zip(before, s))]
    o = order(g, n)
    karts = [(s[k][0], s[k][1], s[k][2][:max(s[k][0], 0)] if s[k][0] != 0 or LAPS == 3 else [s[k][2][0]]) for k in o]
    want = model.finish_times(karts, LAPS)
    line = max((sum(s[k][2]), s[k][1]) for k in range(n) if s[k][0] >= 3)
    front, bad, off = 0.0, 0, []
    for place, k in enumerate(o):
        laps, p, t, st, _ = s[k]
        tot = sum(t)
        bad += tot < front - P.FINISH_SLACK or (laps < 3 and tot <= front) or min(t[max(0, 3 - LAPS):]) <= 0
        d = tot - sum(want[place])
        if laps < 3:
            off.append(d)
        say("  %2d. kart %2d laps %d progress %.3f (%.2f laps back) %s  laps %s  model %s%s" % (
            place + 1, k, laps, p, line[1] - p, mss(tot), " ".join("%.3f" % v for v in t), mss(sum(want[place])),
            "  forced " + forced[k] if FORCE and k in forced else ""))
        front = tot
    if FORCE:
        o_ = o.index
        late = [k for k, v in forced.items() if v == "after"]
        early = [k for k, v in forced.items() if v == "before"]
        say("forced: %s; player 1 kept its laps: %s; player 1 before the early kart: %s; the late kart: %s" % (
            forced, p1 == s[0][2], all(o_(0) < o_(k) for k in early),
            ", ".join("place %d, %s (player 1 %s)" % (o_(k) + 1, mss(sum(s[k][2])), mss(sum(p1))) for k in late)))
    say("order or time wrong: %d; against the model: %s" % (
        bad, "%d karts, %.2f .. %.2f s" % (len(off), min(off), max(off)) if off else "nobody on the road"))
    time.sleep(1.5)
    g.shot(os.path.join(outdir, os.environ.get("TAG", "") + "live.png"))


def pace(g, cs):
    n = len(cs)
    snaps, marks = [], [1, max(2, n // 4), max(3, n // 2)]
    t0 = time.time()
    while time.time() - t0 < SECS:
        s = sample(g, cs)
        through = sum(x[0] >= 3 for x in s)
        while marks and through >= marks[0]:
            snaps.append((through, s))
            marks.pop(0)
        if through >= n - 1:
            break
        time.sleep(0.1)
    end = s
    for through, s in snaps:
        o = sorted(range(n), key=lambda k: (s[k][0] < 3, sum(s[k][2]) if s[k][0] >= 3 else -s[k][1]))
        new = model.finish_times([(s[k][0], s[k][1], s[k][2][:s[k][0]]) for k in o])
        en, eo = [], []
        for k, t in zip(o, new):
            laps, _, times = s[k][:3]
            if laps < 3 and end[k][0] >= 3 and k:
                real = sum(end[k][2])
                mean = sum(times[:laps]) / laps if laps else 90.0
                en.append(sum(t) - real)
                eo.append(sum(times[:laps]) + (3 - laps) * mean - real)
        T_ = max(sum(x[2]) for x in s if x[0] >= 3)
        ds = lambda e: "median %+.1f, abs. median %.1f, worst %+.1f" % (
            statistics.median(e), statistics.median(map(abs, e)), max(e, key=abs))
        say("%2d through at %s, %d karts arrive later: estimate - real time [s]: new %s; the game's %s" % (
            through, mss(T_), len(en), ds(en) if en else "-", ds(eo) if eo else "-"))
        say("   standing player 1: new %s" % mss(sum(new[o.index(0)])))


T.restore()
g = G.Game(exe)
try:
    cs = start(g)
    say("%s %s: track %d class %d mode %d, %d karts of %d %%" % (os.path.basename(build), step, TRACK, CLS, MODE, len(cs), SIZE))
    (live if step == "live" else pace)(g, cs)
finally:
    g.kill()
    T.restore()
    out.close()
