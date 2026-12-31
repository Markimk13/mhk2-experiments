"""How the kart stands at the start of a challenge, for every start of the draw (payload/challenges.py, grid_point; sandbox, no keyboard, focus or mouse).

usage: challenge_grid.py <build dir> <out dir> [--tracks 0,1,..] [--starts 0,399,..] [--against <file.json of another build>]

One game, a time trial per track (0-based). For each start k / 400 the race starts again as a challenge there and the player's kart is read before the green
light: its direction against the road (from GRID_NEAR of the path before it to as much behind it) and its distance from the grid's place on the path.
Writes <out dir>/grid.json; --against: every kart that stands otherwise than in that file, by number.
"""
import argparse, json, math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import finish_line as F
G, T, P = F.G, F.T, F.P
LEFT, TURN, AWAY = 0.4, 75.0, 2.0       # the player's place across the road; the hairpins of track 3 give 65 degrees and 1.5 units (flat)


def stand(g):
    """The player's kart: (place on the path, x, y, z, direction x, z)."""
    car = g.car()
    matrix = g.u32(g.u32(g.u32(car + 0x44) + 0x10) + 8)         # the model's, turned by the message "start left"
    at = struct.unpack("<3f", g.read(matrix + 0x20, 12))        # to the kart's side
    return struct.unpack("<f", g.read(car + 0x224, 4)) + struct.unpack("<3f", g.read(car + 0x10, 12)) + (at[2], -at[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build"); ap.add_argument("out")
    ap.add_argument("--tracks", default="0,1,2,3,4,5,6,7")
    ap.add_argument("--starts", default="")
    ap.add_argument("--against")
    a = ap.parse_args()
    starts = [int(k) for k in a.starts.split(",")] if a.starts else range(P.CH_STARTS)
    os.makedirs(a.out, exist_ok=True)
    exe = os.path.join(T.GAME, "grid_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(a.build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g, res, bad = G.Game(exe), {}, 0
    try:
        for track in map(int, a.tracks.split(",")):
            g.write(P.CH_DATA, struct.pack("<I2f", 1, 0.1, 0.05))
            g.start_time_trial(2, track, mode=0)
            worst = 0
            for k in starts:
                g.write(P.CH_DATA, struct.pack("<I2f", 1, k / P.CH_STARTS, 0.05))
                g.r.call(F.RESTART, ecx=g.race_state())
                place, x, y, z, dx, dz = res["%d/%d" % (track, k)] = stand(g)
                (ax, _, az), (bx, _, bz), (mx, _, mz) = (F.point(g, place + d, LEFT) for d in (-P.GRID_NEAR, P.GRID_NEAR, 0))
                off = abs((math.degrees(math.atan2(dx, dz) - math.atan2(bx - ax, bz - az)) + 180) % 360 - 180)
                away = math.hypot(x - mx, z - mz)
                worst = max(worst, off)
                if off > TURN or away > AWAY:
                    bad += 1
                    print("  BAD track %d, k %d: %.0f degrees off the road, %.2f from its place" % (track, k, off, away), flush=True)
            print("track %d: %d starts, at most %.0f degrees off the road" % (track, len(starts), worst), flush=True)
            g.write(P.CH_DATA, struct.pack("<I", 0))
            g.page(0); time.sleep(1.5)
    finally:
        g.kill(); T.restore()
    json.dump(res, open(os.path.join(a.out, "grid.json"), "w"))
    if a.against:
        old = json.load(open(a.against))
        for name, row in res.items():
            if name in old and max(abs(row[c] - old[name][c]) for c in (1, 3, 4, 5)) > 0.02:       # not the height: the kart settles; 3/108 differs from run to run
                print("  other than before: %s  %s -> %s" % (name, *("(%s)" % ", ".join("%.3f" % v for v in r) for r in (old[name], row))))
    print("%d starts, %d wrong" % (len(res), bad))
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
