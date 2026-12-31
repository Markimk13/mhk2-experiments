"""A championship with more karts (issue #16, the row "Karts" of "Gegner"): e2e_race.py's races
and result pages, plus checks of the championship of all karts.

usage: karts_champ.py <build dir> <out dir> <karts> <planners hex> [--back] [--chars-on=0010101] [mode:class:tracks ...]
  --chars-on: "Pro Fahrer" on, "An" of the seven characters as 0/1 digits (1.14, issue #41)

<karts> goes into the row "Karts" of the save (GameParameters, with its marker) before each spec;
1 is "Zufall": the karts are the game's draw at race 1 (km_n), which races 2.. must keep.
<planners hex> is the address patch_200cc.py prints (E2E_PLANNERS); the other km_* fields follow
it in the order of KART_MEM. Default spec 1:2:0,1,2,3 (championship, 150 cc, four tracks).
--back sets the row "Startplatz" to "ganz hinten": the grid is model.champ_grid(order, humans, True),
the human players at the back of every race.

Per race:
- the grid: the places at the start (race object +48h) must be the expected order: race 1 the
  kart numbers backwards (player 1 last), then the standings km_order. Picture *_grid.png.
- the race result page (10h): km_rank and km_time against the race object's places; each page of
  the result ("menu right", one picture each; it stays on the last page and, by "menu left", on the
  first), the rows' texts printed.
- the standings (11h / 12h): km_pts = the points before + model.champ_points by place, km_tot = the
  time before + this race's, km_order sorted by points then time, GameParameters +1E0h / +1C4h
  of slots 0..6 and +1FCh (the first 7 of the order) the same; each page again.
- the trophy page (1Bh): its picture, the place against km_order.
The pages are turned through prep_class5's one-shot "menu left" / "menu right" (MENU_INJ + 8 / + 12),
which the patch's tune_pressed reads in the test build.
"""
import os
import re
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e2e_race as E
import harness as H
import optest as O
import pause_look as PL
import patch_200cc as P
from mhk2patch import model


class Km:
    """The fields of the section .mod200d (KART_MEM) in the running game."""

    def __init__(self, g, base, karts):
        self.g, self.n = g, karts
        self.random, self.drawn = karts == P.KARTS_RANDOM, None    # "Zufall" (1.14-pre18): the game draws n
        self.at = {}
        for name, size in P.KART_MEM:
            self.at[name] = base
            base += size

    def ints(self, name, n=None):
        n = self.n if n is None else n
        return list(struct.unpack("<%di" % n, self.g.read(self.at[name], 4 * n)))

    def floats(self, name):
        return list(struct.unpack("<%df" % self.n, self.g.read(self.at[name], 4 * self.n)))

    def i(self, name):
        return self.ints(name, 1)[0]


state = {"race": 0, "pts": None, "tot": None, "order": None, "rank": None, "time": None}


def check(cond, msg):
    if not cond:
        E.problem(msg)
    return cond


def rows(g):
    texts = [re.sub(r"<[^>]*>", "", t) for _, t in PL.items(g, g.overlay())]
    return [t for t in texts if t.strip()]


def grid_check(g, km, stem):
    """At the race start: the places of the cars against the expected grid."""
    if km.random:                                # the draw of race 1, kept by the races after it
        drawn = km.i("km_n")
        if km.drawn is None:
            km.drawn = drawn
            check(km.i("km_humans") + 1 <= drawn <= P.KARTS_MAX, "%s: drawn %d karts" % (stem, drawn))
            print("  Zufall: %d karts drawn" % drawn, flush=True)
        else:
            check(drawn == km.drawn, "%s: Zufall drew %d karts again, the championship had %d" % (stem, drawn, km.drawn))
        km.n = drawn
    cl = E.cars(g)
    n = len(cl)
    check(n == km.n, "%s: %d cars, expected %d" % (stem, n, km.n))
    check(km.i("km_n") == km.n, "%s: km_n %d, expected %d" % (stem, km.i("km_n"), km.n))
    race = g.u32(E.CARS)
    places = list(struct.unpack("<%di" % n, g.read(g.u32(race + 0x48), 4 * n)))
    grid = [None] * n                                     # the kart of each place at the start
    for kart, p in enumerate(places):
        if 0 <= p < n:
            grid[p] = kart
    want = list(range(n - 1, -1, -1)) if state["race"] == 0 else state["order"]
    order = km.ints("km_order")
    print("  grid (kart per place): %s" % grid, flush=True)
    print("  km_order:              %s" % order, flush=True)
    check(order == want, "%s: km_order %s, expected %s" % (stem, order, want))
    want = model.champ_grid(want, km.i("km_humans"), state["back"])
    if state["back"]:
        print("  humans %d at the back: %s" % (km.i("km_humans"), want), flush=True)
    rot = next((r for r in range(1, n) if grid == want[r:] + want[:r]), None) if grid != want else None
    swap = [k for k in range(n - 1) if grid[k:k + 2] == want[k:k + 2][::-1] and grid[:k] + grid[k + 2:] == want[:k] + want[k + 2:]]
    if swap:
        # the check comes about 0.3 s after the start: two karts side by side may have changed places by then
        print("  note: places %d and %d changed since the start" % (swap[0] + 1, swap[0] + 2), flush=True)
    elif rot is not None:
        # a long grid reaches behind the start line: the race counts those karts as near the end
        # of a lap, so ahead, until they cross it (Ägypten with 40 karts); the order itself is right
        print("  note: the race counts the last %d karts of the grid ahead (behind the start line)" % (n - rot),
              flush=True)
    else:
        check(grid == want, "%s: grid %s, expected %s" % (stem, grid, want))
    g.shot(os.path.join(stem + "_grid.png"))


def press_key(g, key):
    """One-shot 'menu left' / 'menu right' (the test build's MENU_INJ)."""
    g.write(O.MENU_INJ + 4 * O.KEYS[key], struct.pack("<f", 1.0))
    time.sleep(0.9)


def page_through(g, km, out, stem, st, k):
    """Every page of a result page by 'menu right', one more right on the last page (it stays),
    then 'menu left' back to the first and one more left there (it stays)."""
    pages = (km.n - 1 + 5) // 6 if km.i("km_humans") <= 1 else (km.n - 2 + 4) // 5
    shown = []
    btn = km.i("km_btn")
    items = g.overlay_items()
    names = [re.sub(r"<[^>]*>", "", t) for _, t in items]
    if pages > 1:
        check(re.fullmatch(r"\D*1 / %d\D*" % pages, names[btn] if btn < len(names) else ""),
              "%s: no page number at item %d (%s)" % (stem, btn, names))
    else:
        check(not any(re.fullmatch(r"\D*\d+ / \d+\D*", t) for t in names), "%s: page number with one page" % stem)
    sel = g.u32(g.overlay() + 0x148)
    for step in range(pages):
        page = km.i("km_page")
        check(page == step, "%s: page %d, expected %d" % (stem, page, step))
        r = rows(g)
        shown.append(r)
        print("   page %02X %d/%d: %s" % (st, page + 1, pages, " | ".join(r)[:400]), flush=True)
        g.shot(os.path.join(out, "%s_r%02d_p%02X_s%d.png" % (stem, k, st, page + 1)))
        if pages == 1:
            break
        press_key(g, "right")
        check(g.overlay_state() == st, "%s: page %02X left by 'menu right'" % (stem, st))
        check(g.u32(g.overlay() + 0x148) == sel, "%s: selection %d after the turn, expected %d"
              % (stem, g.u32(g.overlay() + 0x148), sel))
    if pages > 1:
        check(km.i("km_page") == pages - 1, "%s: 'menu right' on the last page: page %d" % (stem, km.i("km_page")))
        for _ in range(pages):
            press_key(g, "left")
        check(km.i("km_page") == 0, "%s: 'menu left' on the first page: page %d" % (stem, km.i("km_page")))
    return shown


def result_check(g, km, stem):
    """Race result page: km_rank / km_time against the race object."""
    cl = E.cars(g)
    n = len(cl)
    race = g.u32(E.CARS)
    places = list(struct.unpack("<%di" % n, g.read(g.u32(race + 0x48), 4 * n)))
    rank = km.ints("km_rank")
    want = [None] * n
    for kart, p in enumerate(places):
        if 0 <= p < n:
            want[p] = kart
    check(rank == want, "%s: km_rank %s, race places give %s" % (stem, rank, want))
    times = km.floats("km_time")
    state["rank"], state["time"] = rank, times
    slow = sorted(times)[0] * 1.5                        # far back: did it stand still, or is its progress wrong?
    for k, c in enumerate(E.cars(g)):
        if times[k] > slow:
            print("  far back: kart %d time %.2f laps %d progress %.3f wraps %d at (%.1f %.1f %.1f)" % (
                k, times[k], E.i32(g, c + 0x264), E.f32(g, c + 0x220), E.i32(g, c + 0x230),
                *struct.unpack("<3f", g.read(c + 0x10, 12))), flush=True)
    if state["pts"] is None:
        state["pts"], state["tot"] = [0] * n, [0.0] * n
    pts = km.ints("km_pts")
    check(pts == state["pts"], "%s: km_pts before the points %s, expected %s" % (stem, pts, state["pts"]))
    print("  ranks %s" % rank, flush=True)
    print("  times %s" % ["%.2f" % t for t in times], flush=True)


def standings_check(g, km, stem):
    n = km.n
    pts, tot = list(state["pts"]), list(state["tot"])
    for p, kart in enumerate(state["rank"]):
        pts[kart] += model.champ_points(p, n)
        tot[kart] = struct.unpack("<f", struct.pack("<f", tot[kart] + state["time"][kart]))[0]
    got_pts, got_tot, order = km.ints("km_pts"), km.floats("km_tot"), km.ints("km_order")
    check(got_pts == pts, "%s: km_pts %s, expected %s" % (stem, got_pts, pts))
    check(all(abs(a - b) < 0.01 for a, b in zip(got_tot, tot)), "%s: km_tot %s, expected %s" % (stem, got_tot, tot))
    want = sorted(range(n), key=lambda k: (-got_pts[k], got_tot[k], k))
    check(order == want, "%s: km_order %s, expected %s" % (stem, order, want))
    gp = g.gp
    gp_pts = list(struct.unpack("<7i", g.read(gp + 0x1E0, 28)))
    gp_tot = list(struct.unpack("<7f", g.read(gp + 0x1C4, 28)))
    gp_ord = list(struct.unpack("<7i", g.read(gp + 0x1FC, 28)))
    # fewer than 7 karts (1.14-pre16): slots n..6 have no points and no time, places n..6 karts n..6
    pad = max(0, 7 - len(got_pts))
    exp_pts, exp_tot = got_pts[:7] + [0] * pad, got_tot[:7] + [0.0] * pad
    exp_ord = order[:7] + list(range(len(order), 7))
    check(gp_pts == exp_pts, "%s: GameParameters+1E0h %s, expected %s" % (stem, gp_pts, exp_pts))
    check(gp_tot == exp_tot, "%s: GameParameters+1C4h %s" % (stem, gp_tot))
    check(gp_ord == exp_ord, "%s: GameParameters+1FCh %s, expected %s" % (stem, gp_ord, exp_ord))
    print("  points %s" % got_pts, flush=True)
    print("  order  %s" % order, flush=True)
    state["pts"], state["tot"], state["order"] = got_pts, got_tot, order
    state["race"] += 1


def make_walk(km):
    def overlay_walk(g, out, stem, n0, lang_check=True, name="Robo"):
        seen = []
        t0 = time.time()
        while time.time() - t0 < 300:
            if not H.alive():
                E.problem("%s: game died on the result pages after %s" % (stem, seen))
                return None
            if g.init_count() != n0:
                time.sleep(1.0)
                return seen
            try:
                if g.race_phase() != 5:
                    time.sleep(0.3)
                    continue
                time.sleep(0.8)
                st = g.overlay_state()
                items = g.overlay_items()
            except OSError:
                time.sleep(0.3)
                continue
            seen.append(st)
            k = len(seen)
            g.shot(os.path.join(out, "%s_r%02d_p%02X.png" % (stem, k, st)))
            for t in rows(g):
                if E.BAD_TEXT.search(t):
                    E.problem("%s: page %02X text %r" % (stem, st, t[:120]))
            if st == 0x10:
                result_check(g, km, stem)
            if st in (0x11, 0x12):
                standings_check(g, km, stem)
            if st in (0x10, 0x11, 0x12):
                page_through(g, km, out, stem, st, k)
                items = g.overlay_items()
            else:
                print("   page %02X: %s" % (st, " | ".join(rows(g))[:300]), flush=True)
            if st == 0x13:
                g.set_name(name)
            if st == 0x1B and state["order"]:
                h = km.i("km_humans")
                place = min(p for p, k in enumerate(state["order"]) if k < max(h, 1))
                check(km.i("km_place") == place, "%s: trophy place %d, expected %d"
                      % (stem, km.i("km_place"), place))
                print("   trophy place %d (km_place %d)" % (place + 1, km.i("km_place") + 1), flush=True)
            pick = None
            for pat in E.FORWARD_ORDER:
                for n, (typ, text) in enumerate(items):
                    plain = re.sub(r"<[^>]*>", "", text)
                    if typ != 0 and pat.search(plain) and not E.AVOID.search(plain) and "Seite" not in plain:
                        pick = n
                        break
                if pick is not None:
                    break
            if pick is None:
                pick = 0
            after = g.select(pick)
            if after == st and g.init_count() == n0 and len(seen) > 12 and len(set(seen[-6:])) == 1:
                E.problem("%s: stuck on result page %02X" % (stem, st))
                return None
        E.problem("%s: result pages took over 300 s (%s)" % (stem, seen))
        return None
    return overlay_walk


def make_drive(km, drive, out):
    def drive_race(g, out_, stem, mode, budget):
        print("  race clock %.2f at the grid check" % E.f32(g, g.u32(E.CARS) + 0x20), flush=True)
        grid_check(g, km, os.path.join(out, stem))
        return drive(g, out_, stem, mode, budget)
    return drive_race


def main():
    back = "--back" in sys.argv
    on = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--chars-on=")), None)
    argv = [a for a in sys.argv if a != "--back" and not a.startswith("--chars-on=")]
    build, out, karts, base = argv[1:5]
    specs = argv[5:] or ["1:2:0,1,2,3"]
    karts, base = int(karts), int(base, 16)
    os.makedirs(out, exist_ok=True)
    os.environ["E2E_PLANNERS"] = "%X" % base
    km = None

    real_run = E.run_spec

    def run_spec(g, a, out_, spec, idx):
        nonlocal km
        km = Km(g, base, karts)
        g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))       # the row "Karts"
        g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
        g.write(g.gp + P.STARTPOS_VALUE, struct.pack("<i", int(back)))     # the row "Startplatz"
        g.write(g.gp + P.STARTPOS_MARK, struct.pack("<I", P.STARTPOS_MAGIC))
        if on is not None:                            # "Pro Fahrer" on with "An" as given (1.14, #41)
            g.write(g.gp + P.PERCHAR_VALUE, struct.pack("<i", 1))
            g.write(g.gp + P.CHAR_TEMPO_VALUES, struct.pack("<7i", *[P.OPP_STANDARD] * 7))
            g.write(g.gp + P.CHAR_SMART_VALUES, struct.pack("<7i", *[0] * 7))
            g.write(g.gp + P.CHAR_ON_VALUES, struct.pack("<7i", *[int(c) for c in on]))
            g.write(g.gp + P.CHARS_MARK, struct.pack("<I", P.CHARS_MAGIC))
            g.write(g.gp + P.CHARS_ON_MARK, struct.pack("<I", P.CHARS_ON_MAGIC))
        state.update(race=0, pts=None, tot=None, order=None, back=back)
        E.overlay_walk = make_walk(km)
        E.drive_race = make_drive(km, real_drive, out_)
        return real_run(g, a, out_, spec, idx)

    real_drive = E.drive_race
    E.run_spec = run_spec
    sys.argv = [sys.argv[0], build, out] + specs
    return E.main()


if __name__ == "__main__":
    sys.exit(main())
