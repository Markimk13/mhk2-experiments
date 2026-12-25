"""Championship races with 1 to 5 laps (row "Runden" of the tab "Strecke", 1.14): every human kart's laps timed from the race clock,
against the three slots, the lines of the result overlay, the order and the times of all karts; the result pages; the next race.
Sandbox only; no keyboard, focus or mouse. The computer drives the players.

usage: laps_race.py <build dir> <out dir> <laps>[:<mode>[:<karts>[:<races>[:<first track>[:<class>]]]]] ... [--off]
  mode 1 championship, 3 of two players, 0 time trial, 2 duel (there three laps, whatever the row says)
  --off: the walkthrough has not opened the resets: three laps"""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K  # noqa: E402
import stats_test as S  # noqa: E402
import e2e_race as E  # noqa: E402
import pause_look as PL  # noqa: E402
from mhk2patch.pe import PE  # noqa: E402
G, T, P = K.G, K.T, S.P
OFF = "--off" in sys.argv
args = [a for a in sys.argv[1:] if a != "--off"]
build, out = args[:2]
os.makedirs(out, exist_ok=True)
fails = []


def check(what, ok, more=""):
    print("  %s %s %s" % ("ok  " if ok else "FAIL", what, more if not ok or more else ""), flush=True)
    if not ok:
        fails.append(what)


def secs(text):
    m = re.search(r"(\d+):(\d+)[:.,](\d+)", text)
    return int(m[1]) * 60 + int(m[2]) + int(m[3]) / 100 if m else None


def plain(t):
    return re.sub(r"<[^>]*>", "", t).strip()


def car(g, c):
    d = g.read(c + 0x220, 0xB4)
    return dict(p=struct.unpack_from("<f", d, 0)[0], t=struct.unpack_from("<3f", d, 0x38), laps=struct.unpack_from("<i", d, 0x44)[0],
                best=struct.unpack_from("<f", d, 0x34)[0], state=struct.unpack_from("<i", d, 0xB0)[0])


def race(g, stem, n, mode, karts, n0):
    nh = E.humans(g, mode)
    cs = E.cars(g)
    want = n if mode in (1, 3) and not OFF else 3
    if mode in (1, 3):
        check("karts", len(cs) == karts, len(cs))
    first = [car(g, c)["laps"] for c in cs]
    check("counter starts at 3 - laps", first == [3 - want] * len(cs), sorted(set(first)))
    for k in range(nh):
        E.take_over(g, k)
    clock = lambda: g.race_time()
    seen, marks, t0, hud = [3 - want] * nh, [[] for _ in range(nh)], time.time(), False
    last, moved, lap_at = [0.0] * nh, time.time(), [0.0] * nh
    while not all(x >= 3 for x in seen):
        if not E.H.alive() or time.time() - t0 > 120 * want + 60:
            check("race ends", False, "laps %s" % seen)
            return False
        now = clock()
        for k in range(nh):
            d = car(g, cs[k])
            if d["laps"] != seen[k]:
                marks[k].append(now)
                lap_at[k] = d["p"]
                seen[k] = d["laps"]
            if d["p"] > last[k] + 0.002:
                last[k], moved = d["p"], time.time()
        if not hud and min(seen) == 2 and now > max([m[-1] for m in marks if m] or [0]) + 4:
            hud = True
            g.shot(os.path.join(out, stem + "_hud.png"))
        if time.time() - moved > 15:
            for k in range(nh):
                if seen[k] < 3:
                    mgr = g.r.call(E.MSG_MGR)
                    g.r.call(E.MSG_POST, ecx=mgr, args=(cs[k] + 0x2C, g.r.call(E.MSG_ID, ecx=mgr, args=(E.RESET_CAR,)), 0))
            moved = time.time()
        time.sleep(0.004)
    truth = [[b - a for a, b in zip([0.0] + m, m)] for m in marks]
    for k in range(nh):
        check("player %d drove %d laps" % (k + 1, want), len(truth[k]) == want and want <= lap_at[k] < want + 1.05,
              "%s, progress %.2f" % (["%.2f" % x for x in truth[k]], lap_at[k]))
    while g.race_phase() != 5:
        time.sleep(0.1)
        if time.time() - t0 > 120 * want + 90:
            check("result overlay comes", False)
            return False
    time.sleep(1.2)
    g.shot(os.path.join(out, stem + "_result.png"))
    texts = [plain(t) for _, t in PL.items(g, g.overlay())]
    lines = [t for t in texts if re.match(r"(Runde \d|Gesamt)", t)]
    print("   ", lines, flush=True)
    each = want + 1
    slack = 0.05 + 0.03 * want       # the game's lap timer loses up to a frame a lap (0.03 s with 50 karts, the committed build too)
    check("lines of the overlay", len(lines) == each * nh and [t.split(":")[0] for t in lines[:want]] == ["Runde %d" % (i + 1) for i in range(want)], len(lines))
    for k in range(nh):
        got = [secs(t.split(":", 1)[1]) for t in lines[each * k:each * (k + 1)]]
        check("player %d: overlay = clock" % (k + 1), len(got) == each and all(abs(a - b) < slack for a, b in zip(got, truth[k] + [sum(truth[k])])),
              "%s" % [round(a - b, 3) for a, b in zip(got, truth[k] + [sum(truth[k])])])
        d = car(g, cs[k])
        check("player %d: the slots add up, best lap" % (k + 1), abs(sum(d["t"]) - sum(truth[k])) < slack and abs(d["best"] - min(truth[k])) < 0.05,
              "%s best %.2f" % (["%.2f" % x for x in d["t"]], d["best"]))
    if mode in (1, 3):
        order = list(struct.unpack("<%di" % len(cs), g.read(g.u32(g.u32(E.CARS) + 0x38), 4 * len(cs))))
        d = [car(g, cs[k]) for k in order]
        tot = [sum(x["t"]) for x in d]
        check("every kart has 3 or more on the counter", all(x["laps"] >= 3 for x in d))
        check("times grow with the places", sorted(order) == list(range(len(cs))) and all(b >= a - 0.011 for a, b in zip(tot, tot[1:])),
              "%.2f .. %.2f, player on %d" % (tot[0], tot[-1], order.index(0) + 1))
        check("times plausible", tot[0] > 15 * want and tot[-1] < 6 * tot[0] and min(min(x["t"][max(0, 3 - want):]) for x in d) > 0)
    return True


def run(g, i, spec):
    v = [int(x) for x in spec.split(":")]
    n, mode, karts, races, track, cls = v + [0, 1, 7, 1, 0, 2][len(v):]
    print("== %d laps, mode %d, %d karts, %d races, class %d" % (n, mode, karts, races, cls), flush=True)
    w = lambda a, *x: g.write(g.gp + a, struct.pack("<%di" % len(x), *x))
    w(P.KARTS_VALUE, karts)
    w(P.KARTS_MARK, P.KARTS_MAGIC)
    w(P.RESET_VALUES, *P.RESET_DEFAULTS)
    w(P.LAPS_VALUE, n)
    w(P.RESET_MARK, P.RESET_MAGIC)
    w(0x28, *[(track + k) % 8 for k in range(4)])
    w(0x48, 0)
    w(0x24, 2)
    before = E.stats(g)
    n0 = g.start_time_trial(cls, track, mode=mode)
    for r in range(races):
        stem = "%02d_l%d_m%d_k%d_r%d" % (i, n, mode, karts, r + 1)
        t0 = time.time()
        while True:
            try:
                if g.u32(g.race_state()) == E.RACE_VT and 0.0 < g.race_time() < 20:
                    break
            except OSError:
                pass
            if time.time() - t0 > 90 or not E.H.alive():
                return check("race %d starts" % (r + 1), False)
            time.sleep(0.05)
        n0 = g.init_count()
        if not race(g, stem, n, mode, karts, n0):
            return
        if r + 1 < races or races == 4 or mode not in (1, 3):
            check("result pages", E.overlay_walk(g, out, stem, n0) is not None)
        else:
            g.page(0)
    time.sleep(1.5)
    after = E.stats(g)
    print("  stats:", {k: (before[k], after[k]) for k in ("races", "wins", "champs", "ach", "ach2") if after[k] != before[k]}, flush=True)
    check("races counted", after["races"] - before["races"] == races, after["races"] - before["races"])
    check("the number of laps stays", struct.unpack("<i", g.read(g.gp + P.LAPS_VALUE, 4))[0] == n)


data = open(os.path.join(build, "MHK2-XXL.exe"), "rb").read()
os.environ["E2E_PLANNERS"] = "%X" % (P.IMAGE_BASE + next(r for n, r, *_ in PE(bytearray(data)).sections() if n.rstrip(b"\0") == P.KART_SECTION))
exe = os.path.join(T.GAME, "laps_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
keep = open(texts, "rb").read()
shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
g = None
try:
    T.restore(tour=not OFF)
    g = G.Game(exe)
    for i, spec in enumerate(args[2:]):
        run(g, i, spec)
finally:
    if g:
        g.kill()
    T.restore()
    open(texts, "wb").write(keep)
fails += E.problems
print("RESULT", "FAIL %s" % fails if fails else "ok")
