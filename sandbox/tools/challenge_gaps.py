"""Short stretches of the challenges (1.14) with the race recorder and with the shortcuts, in a sandbox game. No keyboard, focus or mouse.
usage: challenge_gaps.py <build dir> <out dir> [seed ...]

Random challenges on short stretches that contain a shortcut of the computer karts, and one that ends in the middle of one. The computer's driver drives player 1.
"road":     "Abkürzungen" is on: a challenge is the same for everybody, so the driver takes none.
"shortcut": the game's question routes_on is answered with yes and the chance is 100 % (in the memory of the test game only): the driver takes the shortcut, as a
            player could (it also takes off the mark "a human drives this kart"). The stretch still ends at its line, once, with the clock's time.
The recorder (race_recorder.Recorder, data only) runs beside it: per race the seed, start, length and preset in the .json, the way and the time in the .csv.
"""
import csv
import glob
import json
import os
import struct
import subprocess
import sys
import threading
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [TOOLS, os.path.join(os.path.dirname(os.path.dirname(TOOLS)), "tools")]
import challenge_short as CS          # noqa: E402
import race_recorder as RR            # noqa: E402

L, X, F, C, G, T, TB, P, E, check = CS.L, CS.X, CS.F, CS.C, CS.G, CS.T, CS.TB, CS.P, CS.E, CS.check
CTL, C_RT, HUMAN, PRESET = 0x1F4, 0xCC, 0x308, 2                            # 150 cc
SEEDS = (157231, 137904, 373986, 873815)                     # Moorhuhn X (whole, ends inside), Insel, Sumpf
TABLE = [0, 0]                                                 # the shortcuts' addresses: tables()
YES = bytes((0xB8, 1, 0, 0, 0, 0xC3))                          # mov eax,1; ret


def tables(g):
    """{track: [(address, points, entry)]} of the shortcuts (not the pieces of the learned way) in the game's memory"""
    head = struct.pack("<2B", 0, 82)
    a = next(a for a in range(0x8B0000, 0x930000, 0x1000) for a in [find(g, a, head)] if a)
    out, first = {}, a
    while g.read(a, 2)[1]:
        track, n = g.read(a, 2)
        if g.read(a + 22, 1)[0] != 1:
            out.setdefault(track, []).append((a, n, struct.unpack("<f", g.read(a + 4, 4))[0]))
        a += 24 + 8 * n
    TABLE[:] = first, a
    return out


def find(g, page, head):
    data = g.read(page, 0x1000 + 24)
    k = data.find(head)
    while k >= 0:
        if k + 8 <= len(data) and abs(struct.unpack_from("<f", data, k + 4)[0] - 0.52) < 0.005:
            return page + k
        k = data.find(head, k + 1)
    return 0


def watch(g, seen, stop, free):
    """Which shortcut the kart is on. free: the mark "a human drives it" is taken off while the computer's driver has the kart (it takes no shortcut with it)."""
    while not stop.is_set():
        try:
            car = g.car()
            ctl = g.u32(car + CTL)
            if free and ctl and g.u32(ctl) == RR.AI_VTABLE:
                g.write(car + HUMAN, bytes((g.race_phase() >= 4,)))
            rt = g.u32(ctl + C_RT) if ctl else 0
            if TABLE[0] <= rt < TABLE[1]:
                seen[rt] = seen.get(rt, 0) + 1
        except (OSError, struct.error):
            pass
        time.sleep(0.02)


def one(g, out, seed, way, tabs, code, recs):
    track, start, share = P.challenge_draw(seed)[:3]
    metres = share * P.CH_PATHS[track]
    name = "%d_%s" % (seed, way)
    F.put_pick(g, PRESET, 0)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    X.seed_page(g, seed)
    check("%s: drawn, short (%.0f m)" % (name, metres), g.u32(P.CH_SEED0) == seed and abs(L.f32(g, P.CH_LEN) - share) < 1e-6, repr((g.u32(P.CH_SEED0), L.f32(g, P.CH_LEN))))
    g.write(g.gp + P.ROUTES_VALUE, struct.pack("<2I", 1, P.ROUTES_MAGIC))
    at = L.LAB["routes_on"]
    if way == "shortcut":
        g.write(at, YES)
        for a, _, _ in tabs.get(track, ()):
            g.write(a + 2, b"\xff\0")                          # chance; no least speed
            g.write(a + 17, b"\0\xff\0")
    seen, stop = {}, threading.Event()
    n0 = len(glob.glob(os.path.join(recs, "*.json")))
    L.start(g, TB.first(g) + TB.NEXT)
    threading.Thread(target=watch, args=(g, seen, stop, way == "shortcut"), daemon=True).start()
    try:
        time_ = CS.to_line(g, out, name, metres, cut=way == "shortcut")
    finally:
        stop.set()
        g.write(at, code)
    print("   shortcuts entered: %s" % (["%.3f" % e for t in tabs.values() for a, _, e in t if any(a <= s < a + 24 for s in seen)] or "none"), flush=True)
    check("%s: %s" % (name, "the shortcut is taken" if way == "shortcut" else "no shortcut, with 'Abkürzungen' on"), bool(seen) == (way == "shortcut"), repr(seen))
    if time_ is None:
        g.shot(os.path.join(out, name + "_lost.png"))
        return False
    done, best = L.f32(g, P.CH_DONE), L.f32(g, P.CH_BEST)
    check("%s: done = the length, the best time = the clock or an older one" % name, share <= done < share + 0.02 or way == "shortcut" and done >= share, repr((done, share, best, time_)))
    check("%s: the best time is not slower than this run" % name, 0 < best <= time_ + 0.011, repr((best, time_)))
    time.sleep(1.0)
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    time.sleep(1.0)
    files = sorted(glob.glob(os.path.join(recs, "*.json")))
    check("%s: the recorder wrote one race" % name, len(files) == n0 + 1, repr((n0, len(files))))
    if len(files) <= n0:
        return True
    m = json.load(open(files[-1]))
    c = m.get("challenge") or {}
    check("%s: .json: seed, start, length, preset, medals" % name,
          c.get("seed") == seed and abs(c["start"] - start) < 1e-5 and abs(c["length"] - share) < 1e-6 and c["preset"] == PRESET
          and all(abs(a - b) < 0.011 for a, b in zip(c["medals"], P.challenge_medals(seed, 0, PRESET))), repr((c, start, share, P.challenge_medals(seed, 0, PRESET))))
    rows = [r for r in csv.DictReader(open(files[-1][:-4] + "csv")) if r["kart"] == "0"]
    drive = [r for r in rows if int(r["phase"]) == 2]
    last = float(drive[-1]["t"])
    check("%s: .csv: the race time is the clock's" % name, abs(last - time_) < 0.05, "%.3f, %.3f" % (last, time_))
    prog = [float(r["pathprog"]) for r in drive]
    way_ = sum((b - a + 0.5) % 1 - 0.5 for a, b in zip(prog, prog[1:]))
    check("%s: .csv: starts at the start, the way is the length" % name, abs((prog[0] - start + 0.5) % 1 - 0.5) < 0.01 and abs(way_ - done) < 0.012,
          "start %.4f, %.4f; way %.4f, length %.4f, done %.4f" % (prog[0], start, way_, share, done))
    print("   recorded: %d rows, %.1f s, %.0f m of the path" % (len(drive), last, way_ * P.CH_PATHS[track]), flush=True)
    return True


def main():
    build, out = sys.argv[1], os.path.abspath(sys.argv[2])
    seeds = [int(s) for s in sys.argv[3:]] or SEEDS
    recs = os.path.join(out, "rec")
    os.makedirs(recs, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    L.LAB_BUILD[:] = [build]
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    os.environ["E2E_PLANNERS"] = [l for l in open(os.path.join(build, "build.log")) if "E2E_PLANNERS" in l][0].split()[2]
    kept = L.gametexts.install(build, T.GAME)
    T.restore(tour=True)
    rec = RR.Recorder(out, {"data": True, "video": False, "audio": False}, exe=os.path.basename(C.MOUSE_EXE), data_dir=recs, game_dir=T.GAME, repeat=False)
    try:
        g = G.Game(C.MOUSE_EXE)
        try:
            rec.start()
            g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
            tabs = tables(g)
            code = g.read(L.LAB["routes_on"], len(YES))
            for seed in seeds:
                for way in ("road", "shortcut"):
                    print("--", seed, way, flush=True)
                    if not one(g, out, seed, way, tabs, code, recs):
                        g.kill()
                        time.sleep(2)
                        g = G.Game(C.MOUSE_EXE)
                        rec.stop()
                        rec.start()
        finally:
            g.kill()
            rec.stop()
    finally:
        L.gametexts.restore(kept)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
