"""Hundert gegen 49 in a real championship (1.14, #41 point 6): a 250 cc championship of four races
with one player and 49 computer karts, *Gegner* otherwise stock, driven through karts_champ.py
(e2e_race.py's races, every result page and its paging, the trophy page, the highscore entry).
Belongs in .claude/sandbox/tools/.

usage: h49_champ.py <build dir> <out dir> <planners hex> [--lose N] [--tracks 0,1,2,3] [--cap U]

Player 1 is driven by the game's computer driver. To win against 49 karts at 250 cc it gets a
test-only help that leaves the settings of *Gegner* alone: while player 1 has not finished, every
computer kart's speed limit (car+33Ch, the limit of the track's speed boxes that the controller
brakes for) is held at U units/s (default 15; player 1 drives about 50). --lose N turns it round
in race N (1..4): no help, and player 1 itself is held at 5 units/s for the first 45 s, so it
does not win that race (the negative case). Without any help player 1 won a race against the 49
karts too (2026-12-13, Fabrik), so a race without help is no negative case.

At the end the achievement bit of hundred49 is checked: set after a championship of four wins,
not set otherwise. The rest (grid, places, points, pages, trophy place) is karts_champ.py's check.
"""
import os
import struct
import sys
import threading
import time

HERE = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, "ghostlib.py")):
    HERE = os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
sys.path.insert(0, HERE)
import classtest as C
import e2e_race as E
import karts_champ as KC
import patch_200cc as P


def main():
    args = sys.argv[1:]
    lose, cap, tracks = None, 15.0, "0,1,2,3"
    for flag in ("--lose", "--cap", "--tracks"):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            del args[i:i + 2]
            if flag == "--lose":
                lose = int(v)
            elif flag == "--cap":
                cap = float(v)
            else:
                tracks = v
    build, out, planners = args
    karts = 50
    race_no = {"n": 0}
    result = {"stats": [], "places": []}

    real_setup = E.setup

    def setup(g, a):
        real_setup(g, a)
        C.set_gegner(g, karts=karts)                       # every row of Gegner stock, Karts 50
        g.write(g.gp + P.ST["ach"], struct.pack("<2i", 0, 0))   # no achievement earned before
        print("  Gegner stock, Karts 50; achievements cleared", flush=True)

    real_drive = E.drive_race

    def drive(g, out_, stem, mode, budget):
        race_no["n"] += 1
        help_on = race_no["n"] != lose
        cl = E.cars(g)
        stop = threading.Event()

        t0 = time.time()

        def hold():
            while not stop.is_set():
                try:
                    if E.i32(g, cl[0] + 0x264) >= 3:
                        break
                    if not help_on:
                        if time.time() - t0 > 45:
                            break
                        g.write(cl[0] + 0x33C, struct.pack("<f", 5.0))
                    else:
                        for c in cl[1:]:
                            g.write(c + 0x33C, struct.pack("<f", cap))
                except OSError:
                    pass
                time.sleep(0.02)

        print("  race %d: %s (%d cars)" % (race_no["n"], "help on, cap %.0f" % cap if help_on
              else "player 1 held at 5 for 45 s", len(cl)), flush=True)
        t = threading.Thread(target=hold, daemon=True)
        t.start()
        try:
            totals = real_drive(g, out_, stem, mode, budget)
        finally:
            stop.set()
            t.join()
        race = g.u32(E.CARS)
        place = E.i32(g, g.u32(race + 0x48))
        result["places"].append(place + 1)
        print("  race %d: player 1 at the finish in place %d" % (race_no["n"], place + 1), flush=True)
        return totals

    real_stats = E.stats

    def stats(g):
        s = real_stats(g)
        result["stats"].append(s)
        if len(result["stats"]) >= 2:                  # after the championship: where its entry went
            found = []
            for i in range(60):
                pts, ts, names = C.entry_at(g, i)
                for p, n in zip(pts, names):
                    if n.startswith("Robo"):
                        found.append((i, p, n))
            want = {(P.champ_index(4, c, cu), cu) for c in (2, 3) for cu in (False, True)}
            print("  highscore entries 'Robo': %s; 250 cc lists (index, custom): %s"
                  % (found, sorted(want)), flush=True)
            result["entries"] = found
        return s

    E.setup, E.drive_race, E.stats = setup, drive, stats
    sys.argv = [sys.argv[0], build, out, str(karts), planners, "1:4:" + tracks]
    KC.main()
    bit = P.ACH["hundred49"]
    word, b = ("ach", bit) if bit < 32 else ("ach2", bit - 32)
    after = result["stats"][-1] if len(result["stats"]) >= 2 else None
    got = bool(after and after[word] >> b & 1)
    won_all = result["places"] == [1, 1, 1, 1]
    print("\nplaces of player 1: %s" % result["places"])
    print("Hundert gegen 49: %s (expected %s)" % ("earned" if got else "not earned", "earned" if won_all else "not"))
    ok = after is not None and len(result["places"]) == 4 and got == won_all and not E.problems
    print("RESULT: %s" % ("ok" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
