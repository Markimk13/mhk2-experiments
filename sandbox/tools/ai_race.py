"""Start a championship race WITHOUT keyboard input and record all karts frame by frame.

Needs one of the auto_*.exe test builds (no pause on focus loss, intro skipped, window not activated).
The race is started by setting the game parameters in memory and calling the game's own
"start race" routine (0x004122E0) on the menu object.

usage: ai_race.py <exe> <out.csv> [--seconds 45] [--cls 2] [--mode 1] [--track 0] [--tune a,b,c,d,e,f,g]
                  [--stop-above V] [--physics60] [--ai-flat F]
--tune sets the seven or eight values of the tuning class (class 5) before the race loads
(the eighth is the gravity in percent, patch 1.7; 100 if left out). A ninth value is "Tempo"
of the page "Gegner", as --tempo gives it.
--tempo N sets "Tempo" (percent, -100..200), in any class since patch 1.10; without it the
race has "Standard", the class's own pace. --improved N makes kart numbers 1..N drive the
learned way (0 without it). Both are written in every run, so no run inherits them from the
settings.dat of the one before.
--physics60 switches the patch's "60-FPS-Fahrphysik" on for this run (matters above 60 FPS).
--stop-above ends the recording one second after any kart got faster than V (a kart whose
speed runs away numerically; saves the rest of the race time).
--ai-flat sets every throttle factor of the computer karts' table (singleton at [0x5E852C], see
.claude/notes/mhk2-computer-kart-ai.md) to F: base, ahead and behind factors of all three classes and
every kart's strength. 1.0 = full throttle for all, no rubber band.
--ai-look F multiplies the computer karts' look-ahead (controller +ACh / +B0h = 200 / F),
--ai-corner F their corner speed constant (+B4h = 250000 * F; the speed goes with its root),
--ai-steer F their cars' largest steering angle (car+18Ch); all written once the race runs.
--geo-on 0,0,0,1,1,1 switches the geometric driver (geo_driver.asm, builds from patch 1.10 work)
per class, --geo k=v,... sets its values for every kart, --geo-kart N:k=v,... for kart number N
(car+304h; repeatable). Written before the race starts.
--cans gives every computer kart a power can ("Powerdose", car+270h = 7) whenever it holds no
power-up and none is active; the computer karts fire it themselves (as in a race with item
boxes). Prints how many cans they fired. For the challenges, which give the player one can.
--can-gap S: with --cans, the next can comes S seconds after the last one ended (0 without it), so that each
can is seen on its own; the tool presses their fire flag (controller +22h), because they themselves wait up to 30 s.
--skip-box K@T adds 1 to the wrap counter car+230h of kart K at race time T (repeatable), as
if the kart had passed path progress 0 without entering the start box (issue #34). Every lap
the game counts (car+264h) is printed as "lap: kart K lap N at T".
--sink-box D lowers the start box by D units at the race start, so that every kart passes the line that much higher
over its middle, as a kart that flies over it (start_box in payload/laps.py; 16: 12 to 13 above, the box ends at 5).
--df-speed V sets the tuning class' downforce cap DOWNFORCE_SPEED (120) for this run (issue #32).
--thr off | k=v,... sets the computer karts' throttle sense (thr_params.py; builds from 1.13).
--char N sets the player's character (0 moorhuhn .. 6 hank); the computer karts get the others.
The line "characters: ..." gives every kart's character (car+330h), the player's first.
--chars-on 0010101 switches "Pro Fahrer" on (every "Tempo" Standard, "Verbessert" no) with "An" of the
seven characters as given (builds from 1.14-pre22, issue #41); --chars-on off switches it off.
--char-tempo 100 | t0,..,t6 ("std" = Standard) and --char-smart 0010000 set "Tempo" and "Verbessert" of
"Fahrer" for this run (with --chars-on; without them every "Tempo" is Standard and none improved).
--watch off switches the watch off (geo_watch in geo_driver.asm: a kart without progress for WT
seconds goes back to the road), --watch WT[,WA] sets its times and switches it on in every class.
One row per kart per game frame; the last columns are the kart number, laps + progress
(car+220h), the driver's allowed speed (controller +88h) and the controller's throttle, brake
and steering, then the surface index under each wheel (wheel+14h), the up axis and the car
state car+29Ch (10, 15, 20, 24: hit by a power-up).
"""
import argparse
import os
import struct
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
import remote_test as R


def init_count(log):
    try:
        return open(log, "r", encoding="latin-1").read().count("GameMK2::Init done")
    except OSError:
        return 0


def f32(h, a):
    return struct.unpack("<f", H.read(h, a, 4))[0]


def km_field(exe, name):
    """The address of a field of the patch's own memory (KART_MEM) in this build."""
    import patch_200cc as P2
    from mhk2patch.pe import PE
    at = 0x400000 + next(rva for n, rva, *_ in PE(open(exe, "rb").read()).sections() if n.rstrip(b"\0") == P2.KART_SECTION)
    for field, size in P2.KART_MEM:
        if field == name:
            return at
        at += size
    raise KeyError(name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=45.0)
    ap.add_argument("--cls", type=int, default=2)
    ap.add_argument("--mode", type=int, default=1)       # 1 = championship (6 computer karts), 0 = time trial
    ap.add_argument("--track", type=int, default=0)
    ap.add_argument("--tune", default="")
    ap.add_argument("--improved", type=int, default=None)
    ap.add_argument("--tempo", type=int, default=None)
    ap.add_argument("--geo-tables", default="")
    ap.add_argument("--stop-above", type=float, default=0.0)
    ap.add_argument("--physics60", action="store_true")
    ap.add_argument("--ai-flat", type=float, default=None)
    ap.add_argument("--ai-look", type=float, default=None)
    ap.add_argument("--ai-corner", type=float, default=None)
    ap.add_argument("--ai-steer", type=float, default=None)
    ap.add_argument("--geo-on", default=None)
    ap.add_argument("--geo", default="")
    ap.add_argument("--geo-kart", action="append", default=[])
    ap.add_argument("--watch", default=None)
    ap.add_argument("--thr", default=None)
    ap.add_argument("--df-speed", type=float, default=None)
    ap.add_argument("--cans", action="store_true")
    ap.add_argument("--can-gap", type=float, default=0.0)
    ap.add_argument("--char", type=int, default=None)
    ap.add_argument("--skip-box", action="append", default=[])
    ap.add_argument("--sink-box", type=float, default=None)   # lower the start box by so many units: every kart passes above it
    ap.add_argument("--chars-on", default=None)   # "Pro Fahrer" on, "An" of the 7 characters as 0/1 digits (1.14, #41)
    ap.add_argument("--char-tempo", default=None)  # "Tempo" of the 7 characters (one value or 7, "std" = Standard), with "Pro Fahrer" (#41)
    ap.add_argument("--char-smart", default=None)  # "Verbessert" of the 7 characters as 0/1 digits, with "Pro Fahrer" (#41)
    ap.add_argument("--routes", default=None)       # the routes of the computer karts (trial): one chance or 8, 0..255 (255 = the route's own); "menu" / "menu0": by the row "Abkürzungen" of "Gegner", Ja / Nein
    ap.add_argument("--routes-file", default=None)  # with --routes: another geo_routes.inc for this run (not longer than the built one)
    ap.add_argument("--built-routes", default=None)  # the geo_routes.inc that the exe was built with, when it is not today's
    ap.add_argument("--karts", type=int, default=None)  # the row "Computer-Karts": karts in the race, 7..50 (issue #16)
    ap.add_argument("--size", default=None)        # the kart size in percent: one value (the row "Größe" of "Gegner"; with --chars-on 1111111 of each driver) or 8
    ap.add_argument("--laps", type=int, default=None)
    ap.add_argument("--hz", type=float, default=0.0)   # at most so many rows per kart and second (0: every step)
    ap.add_argument("--chars-preset", type=int, default=None)  # the chosen entry of the list of "Fahrer" (1 = Gleich schnell)
    a = ap.parse_args()
    exe = os.path.abspath(a.exe)
    if a.built_routes:
        import route_build
        route_build.OUT = a.built_routes
    log = os.path.join(os.path.dirname(exe), "log.txt")
    if os.path.exists(log):
        os.remove(log)
    import optest
    import ghostlib
    ghostlib.wait_free()              # never next to another instance of the game
    p = optest.launch(exe)
    t0 = time.time()
    while init_count(log) < 1:
        if time.time() - t0 > 60 or p.poll() is not None:
            raise SystemExit("game did not reach the menu")
        time.sleep(0.5)
    time.sleep(3.0)
    r = R.Remote()
    tempo = a.tempo
    if a.tune:
        values = [int(x) for x in a.tune.split(",")]
        assert len(values) in (7, 8, 9), "--tune takes seven to nine values (the gravity defaults to 100)"
        if len(values) == 9 and tempo is None:
            tempo = values[8]
        values = (values + [100])[:8]
        r.write(r.gp + 0x2E4C, struct.pack("<8i", *values))
        r.write(r.gp + 0x2E7C, b"TUNE")
        r.write(r.gp + 0x2D70, b"WELT")                # patch 1.7: else the race start converts them as a 1.6 save
        r.write(r.gp + 0x2D78, b"GEGN")                # patch 1.9: ... or as a 1.8 save
    # "Gegner" (any class since patch 1.10): "Tempo" (-125 = "Standard") and how many karts drive the learned way
    r.write(r.gp + 0x2E6C, struct.pack("<2i", -125 if tempo is None else tempo, a.improved or 0))
    r.write(r.gp + 0x2D94, b"NEWG")                    # their markers: else the game takes them as "Standard" and 0
    r.write(r.gp + 0x2D98, b"STDG")
    if a.karts is not None:                            # builds from 1.14: the karts of a race with computer karts
        import patch_200cc as P
        r.write(r.gp + P.KARTS_VALUE, struct.pack("<i", a.karts))
        r.write(r.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
        r.write(r.gp + P.TOUR_MARK, struct.pack("<4I", P.TOUR_MAGIC, P.TOUR_STEPS, P.TOUR_DONE_ALL, 0))   # the walkthrough complete: else 7
    if a.chars_on is not None:                         # builds from 1.14-pre22: "Pro Fahrer" on, "Fahrer" Standard / no,
        import patch_200cc as P                        # and the column "An" as given
        on = [1] * 7 if a.chars_on == "off" else [int(ch) for ch in a.chars_on]
        r.write(r.gp + P.PERCHAR_VALUE, struct.pack("<i", 0 if a.chars_on == "off" else 1))
        ct = [P.OPP_STANDARD] * 7
        if a.char_tempo:
            ct = [P.OPP_STANDARD if x == "std" else int(x) for x in a.char_tempo.split(",")]
            ct = ct * 7 if len(ct) == 1 else ct
        cs = [int(ch) for ch in a.char_smart] if a.char_smart else [0] * 7
        assert len(ct) == 7 and len(cs) == 7
        r.write(r.gp + P.CHAR_TEMPO_VALUES, struct.pack("<7i", *ct))
        r.write(r.gp + P.CHAR_SMART_VALUES, struct.pack("<7i", *cs))
        if a.char_tempo or a.char_smart:
            print("char tempo %s, smart %s" % (ct, cs), flush=True)
        r.write(r.gp + P.CHAR_ON_VALUES, struct.pack("<7i", *on))
        r.write(r.gp + P.CHARS_MARK, struct.pack("<I", P.CHARS_MAGIC))
        r.write(r.gp + P.CHARS_ON_MARK, struct.pack("<I", P.CHARS_ON_MAGIC))
        print("per character: %s" % ("off" if a.chars_on == "off" else "on %s" % on), flush=True)
        if a.chars_preset is not None:
            r.write(r.gp + P.CHARS_PRESET_VALUE, struct.pack("<i", a.chars_preset))
            print("chars preset %d" % a.chars_preset, flush=True)
    # The game saves its settings: without these two, a race would have the size and the laps of the run before.
    import patch_200cc as P
    sizes = ([int(x) for x in (a.size or "100").split(",")] * 8)[:8]    # "Größe" of the 7 characters and "Du" in percent (one value or 8)
    per_driver = a.chars_on not in (None, "off")
    assert per_driver or len(set(sizes)) == 1, "--size with 8 values needs --chars-on 1111111"
    r.write(r.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *map(P.size_code, sizes)))
    r.write(r.gp + P.CHARS_SIZE_MARK, struct.pack("<I", P.CHARS_SIZE_MAGIC))
    r.write(r.gp + P.SIZE_ALL_VALUE, struct.pack("<iI", 100 if per_driver else P.size_code(sizes[0]), P.SIZE_ALL_MAGIC))
    if a.size is not None:
        print("sizes %s" % sizes, flush=True)
    r.write(r.gp + P.RESET_VALUES, struct.pack("<3i", P.RESET_STD, 0, 0))                     # "Runden" of "Strecke", the resets as in the game
    r.write(r.gp + P.LAPS_VALUE, struct.pack("<i", 3 if a.laps is None else a.laps))
    r.write(r.gp + P.RESET_MARK, struct.pack("<I", P.RESET_MAGIC))
    if a.geo_tables:                                   # a table per kart number for this race (7 * 512 bytes)
        import geo_params as G
        blob = open(a.geo_tables, "rb").read()
        assert len(blob) == 7 * 512, "--geo-tables: 7 tables of 512 bytes"
        va = G.var_va(exe)
        r.write(va + 4, blob)
        r.write(va, b"\1\0\0\0")
    if a.watch is not None:                            # the watch: "off", or WT[,WA] in seconds, for every class
        import geo_params as G
        va = G.watch_va(exe)
        if a.watch == "off":
            r.write(va, bytes(8))
        else:
            w = [float(x) for x in a.watch.split(",")]
            r.write(va, bytes([1, 1, 1, 1, 1, 1, 0, 0]) + struct.pack("<f", w[0]) + (struct.pack("<f", -w[1]) if len(w) > 1 else b""))
    if a.routes is not None:                           # the shortcuts (geo_driver.asm, "Routes"): per kart number 0..6 and 7+
        import geo_params as G
        import route_build as RB
        va = G.routes_va(exe)
        menu = a.routes in ("menu", "menu0")
        ch = [255] if menu else [int(x) for x in a.routes.split(",")]
        ch = ch * 8 if len(ch) == 1 else ch
        assert len(ch) == 8, "--routes: one chance or eight"
        built = len(RB.read_inc()) + RB.HEADER
        if a.routes_file:
            blob = RB.read_inc(a.routes_file)
            assert len(blob) + RB.HEADER <= built, "--routes-file: %d bytes, room for %d" % (len(blob) + RB.HEADER, built)
            r.write(G.routes_data_va(exe), blob + bytes(RB.HEADER))
        rt_at, at = {0: 0}, G.routes_data_va(exe)      # the header's address -> 1, 2, ... in the file's order
        for k, q in enumerate(RB.decode(RB.read_inc(a.routes_file) if a.routes_file else RB.read_inc())):
            rt_at[at] = k + 1
            at += RB.HEADER + 8 * len(q["points"])
        r.write(va + 4, bytes(ch))
        r.write(va, bytes([2 if menu else 1]))
        if menu:
            import patch_200cc as P2
            r.write(r.gp + P2.ROUTES_VALUE, struct.pack("<2I", a.routes == "menu", P2.ROUTES_MAGIC))
        print("routes: chances %s, %s" % (ch, a.routes_file or "as built"), flush=True)
    # the switch's marker bytes; always written, because the game stores them in settings.dat
    # when a race starts and the next run would inherit them
    r.write(r.gp + 0x4D, b"60F" if a.physics60 else b"OFF")     # on unless "OFF" (1.14)
    if a.geo_on is not None or a.geo or a.geo_kart:
        import geo_params as G
        per = {}
        for spec in a.geo_kart:
            n, vals = spec.split(":", 1)
            per[int(n)] = G.parse(vals)
        on = [int(x) for x in a.geo_on.split(",")] if a.geo_on is not None else None
        G.apply(r.write, lambda ad, n: H.read(r.h, ad, n), exe, on, G.parse(a.geo), per)
        print("geometric driver: on %s, all %s, karts %s" % (on, a.geo or "-", per or "-"), flush=True)
    if a.df_speed is not None:                         # the tuning class' downforce cap (DOWNFORCE_SPEED, issue #32 tests)
        import thr_params as TP
        data = open(exe, "rb").read()
        key = struct.pack("<2f", 120.0, 75.0)
        off = data.find(key)
        assert off > 0 and data.find(key, off + 1) < 0, "no single DOWNFORCE_SPEED pair in the exe"
        pe = TP.PATCH.PE(data)
        for name, rva, vsize, roff, rsize in pe.sections():
            if roff <= off < roff + rsize:
                r.write(TP.PATCH.IMAGE_BASE + rva + off - roff, struct.pack("<f", a.df_speed))
        print("downforce speed: %g" % a.df_speed, flush=True)
    if a.thr is not None:                              # the throttle sense (ai_thr, 1.13); "off" = on=0
        import thr_params as TP
        v = TP.apply(r.write, exe, TP.parse("on=0" if a.thr == "off" else a.thr))
        print("throttle sense: %s" % v, flush=True)
    if a.char is not None:                             # the player's character (the computer karts get the others)
        r.gp_i32(0x58, a.char)
    r.gp_i32(0x1C, a.mode)
    r.gp_i32(0x10, a.cls)
    # the track of the time trial menu: in a championship (mode 1) the race does not use it, so it
    # is set to another track here, as it is after a player's own menu path (the learned driver read
    # it up to 1.10-pre16 and drove the wrong track's table in real championships)
    r.gp_i32(0x20, (a.track + 3) % 8 if a.mode == 1 else a.track)
    r.gp_i32(0x24, 2)                                  # Meisterschaft 1
    for i, trk in enumerate((a.track, 1, 2, 3)):
        r.gp_i32(0x28 + 4 * i, trk)
    main_prog = H.u32(r.h, 0x5E851C)
    menu = H.u32(r.h, main_prog + 4)
    n0 = init_count(log)
    r.call(R.START_RACE, ecx=menu)
    t0 = time.time()
    while init_count(log) == n0:
        if time.time() - t0 > 90 or p.poll() is not None:
            raise SystemExit("race did not load")
        time.sleep(0.5)
    h = r.h
    cm = H.u32(h, 0x5E8520)
    t0 = time.time()
    while f32(h, cm + 0x20) < 0.2:
        if time.time() - t0 > 40 or p.poll() is not None:
            raise SystemExit("race did not start")
        time.sleep(0.005)
    if a.ai_flat is not None:
        tab = H.u32(h, 0x5E852C)
        if not tab:
            raise SystemExit("AI table not created yet")
        f = struct.pack("<f", a.ai_flat)
        for off in (0x20, 0x2C, 0x44):                 # B (ahead), C (level), E (behind), per class
            r.write(tab + off, f * 3)
        r.write(tab + 0x54, f * 18)                    # strength [3 classes][6 karts]
        print("AI table at 0x%X set to %.2f" % (tab, a.ai_flat), flush=True)
    b, e = H.u32(h, cm + 0x10), H.u32(h, cm + 0x14)
    cars = [H.u32(h, b + 4 * i) for i in range((e - b) // 4)]
    for c in cars[1:]:
        ctl = H.u32(h, c + 0x1F4)                      # the computer kart's controller (fn 0x42C240)
        if not ctl or H.u32(h, ctl + 0x10) != c:
            continue
        if a.ai_look is not None:                      # look-ahead: speed / [+ACh] + 0.1, speed / [+B0h] + 0.5
            r.write(ctl + 0xAC, struct.pack("<2f", 200.0 / a.ai_look, 200.0 / a.ai_look))
        if a.ai_corner is not None:                    # corner speed sqrt([+B4h] / curvature)
            r.write(ctl + 0xB4, struct.pack("<f", 250000.0 * a.ai_corner))
        if a.ai_steer is not None:                     # the car's largest steering angle
            r.write(c + 0x18C, struct.pack("<f", f32(h, c + 0x18C) * a.ai_steer))
    if a.ai_look is not None or a.ai_corner is not None or a.ai_steer is not None:
        print("computer karts: look %s, corner %s, steer %s" % (a.ai_look, a.ai_corner, a.ai_steer), flush=True)
    phys = [H.u32(h, c + 0x44) for c in cars]
    frames = [H.u32(h, pc + 0x30) for pc in phys]
    if os.path.basename(exe).startswith("geo200nc"):    # prep_nocontact.py: the karts' physics objects, contacts between these are dropped
        import prep_nocontact as NC
        cand = []
        for pc in phys:                                # the pointers in its physics struct whose +24h is the world of all of them
            d = struct.unpack("<192I", H.read(h, pc, 768))
            cand.append({off * 4: x for off, x in enumerate(d) if 0x10000 < x < 0x7FFF0000 and x % 4 == 0})
        good = []
        for off in cand[0]:
            ps = [c.get(off) for c in cand]
            if None in ps or len(set(ps)) != len(ps):
                continue
            try:
                worlds = {H.u32(h, x + 0x24) for x in ps}
            except Exception:
                continue
            if len(worlds) == 1 and min(worlds) > 0x10000:
                good.append((off, ps))
        print("no contact: the karts' objects at physics +%s" % ", +".join("%Xh" % o for o, _ in good), flush=True)
        assert good, "the karts' physics objects were not found"
        r.write(NC.TABLE, struct.pack("<%dI" % len(cars), *good[0][1]) + bytes(4))
    mass = [f32(h, c + 0x60) for c in cars]
    knum = [H.u32(h, c + 0x304) for c in cars]
    ctls = [H.u32(h, c + 0x1F4) for c in cars]
    print("characters: %s" % " ".join(str(H.u32(h, c + 0x330)) for c in cars), flush=True)
    try:
        print("km_eqt: %s" % " ".join(str(x) for x in struct.unpack("<7i", H.read(h, km_field(exe, "km_eqt"), 28))), flush=True)
    except Exception as e:
        print("km_eqt: ? %s" % e, flush=True)
    par =H.u32(h, phys[0] + 4)                        # the vehicle's parameter object
    print("kart 0: mass %.2f | drag: factor %.3f, coefficient %.3f | downforce: factor %.3f, coefficient %.3f" % (
        mass[0], f32(h, phys[0] + 0x260), f32(h, par + 0x1DC), f32(h, phys[0] + 0x264), f32(h, par + 0x1E0)), flush=True)
    # the track's ground materials (objects.txt, block Track): singleton [0x5E8500], records of 7Ch
    # bytes from its +44h; +2Ch lat friction, +30h roll friction, +34h material resistance (the drag
    # of the force function, 0x43FA29); a wheel's surface index is wheel+14h (negative: no ground)
    st = H.u32(h, 0x5E8500)
    if st:
        sb, se = H.u32(h, st + 0x44), H.u32(h, st + 0x48)
        n = (se - sb) // 0x7C if sb and se > sb and (se - sb) % 0x7C == 0 else 0
        for k in range(min(n, 16)):
            lat, roll, res = struct.unpack("<3f", H.read(h, sb + k * 0x7C + 0x2C, 12))
            print("surface %d: lat %.3f roll %.3f resistance %.3f" % (k, lat, roll, res), flush=True)
    rows = []
    things, things_t = [], 0.0                       # --routes: the movable things of the track each second, <out>.things
    last = None
    stop_at = None
    fired = [0] * len(cars)
    was_can = [False] * len(cars)
    can_next = [0.0] * len(cars)
    skips = [(int(k), float(t)) for k, t in (x.split("@") for x in a.skip_box)]
    laps = [H.u32(h, c + 0x264) for c in cars]
    if a.sink_box is not None:
        world = H.u32(h, main_prog + 4)
        b0, e0 = H.u32(h, world + 0x48), H.u32(h, world + 0x4C)
        boxes = [el for el in struct.unpack("<%dI" % ((e0 - b0) // 4), H.read(h, b0, e0 - b0))
                 if el and H.u32(h, el) == 0x59B59C and H.read(h, el + 0x64, 6) == b"start\0"]      # RotatedBoxArea, its message
        assert len(boxes) == 1, "start boxes: %d" % len(boxes)
        y = f32(h, boxes[0] + 0x14)
        r.write(boxes[0] + 0x14, struct.pack("<f", y - a.sink_box))
        print("sink-box: %.2f -> %.2f at %.2f" % (y, f32(h, boxes[0] + 0x14), f32(h, cm + 0x20)), flush=True)
    wall0 = time.time()
    while time.time() - wall0 < a.seconds + 30:
        rt_raw = H.read(h, cm + 0x20, 4)
        if rt_raw == last:
            continue
        last = rt_raw
        rt = struct.unpack("<f", rt_raw)[0]
        if rt > a.seconds or (stop_at is not None and rt > stop_at):
            break
        for k, t in [st for st in skips if rt >= st[1]]:
            skips.remove((k, t))
            n = H.u32(h, cars[k] + 0x230)
            r.write(cars[k] + 0x230, struct.pack("<i", n + 1))
            print("skip-box: kart %d wraps %d -> %d at %.2f" % (k, n, n + 1, rt), flush=True)
        for i, c in enumerate(cars):
            n = H.u32(h, c + 0x264)
            if n != laps[i]:
                laps[i] = n
                print("lap: kart %d lap %d at %.2f" % (i, n, rt), flush=True)
        if a.routes is not None and rt >= things_t:
            things_t = rt + 1.0
            world = H.u32(h, main_prog + 4)
            b0, e0 = H.u32(h, world + 0x48), H.u32(h, world + 0x4C)
            for el in struct.unpack("<%dI" % ((e0 - b0) // 4), H.read(h, b0, e0 - b0)):
                if el and H.u32(h, el) == 0x59B4E4:    # RigidBodyElement
                    things.append("%.2f %X %.2f %.2f %.2f" % (rt, el, *struct.unpack("<3f", H.read(h, el + 0x10, 12))))
        if a.hz and rows and rt - rows[-1][0] < 1 / a.hz - 0.001:
            continue
        for i, (c, pc, fr) in enumerate(zip(cars, phys, frames)):
            x, y, z = struct.unpack("<3f", H.read(h, c + 0x10, 12))
            vx, vy, vz = struct.unpack("<3f", H.read(h, c + 0x2B4, 12))
            if a.stop_above and stop_at is None and not (vx * vx + vy * vy + vz * vz <= a.stop_above ** 2):
                stop_at = rt + 1.0
            m = struct.unpack("<12f", H.read(h, fr + 0x10, 48))
            w = H.read(h, pc + 0x34, 4 * 0x84)
            wheels = []
            for k in range(4):
                wheels += [struct.unpack_from("<i", w, k * 0x84 + 0x18)[0], struct.unpack_from("<f", w, k * 0x84 + 0x40)[0]]
            held, active = struct.unpack("<2i", H.read(h, c + 0x270, 8))
            if a.cans and i:
                if active == 7 and not was_can[i]:
                    fired[i] += 1
                if was_can[i] and active != 7:
                    can_next[i] = rt + a.can_gap
                was_can[i] = active == 7
                if held == -1 and active == -1 and rt >= can_next[i]:
                    r.write(c + 0x270, struct.pack("<i", 7))
                if a.can_gap and held == 7 and active == -1 and ctls[i]:
                    r.write(ctls[i] + 0x22, b"\1")
            prog = f32(h, c + 0x220)
            cl = struct.unpack("<4f", H.read(h, ctls[i] + 0x14, 12) + H.read(h, ctls[i] + 0x88, 4)) if ctls[i] else (0, 0, 0, 0)
            surf = [struct.unpack_from("<i", w, k * 0x84 + 0x14)[0] for k in range(4)]
            rows.append((rt, i, mass[i], x, y, z, vx, vy, vz, m[0], m[1], m[2], m[8], m[9], m[10], *wheels,
                         knum[i], prog, cl[3], cl[0], cl[1], cl[2], f32(h, c + 0x22C), f32(h, c + 0x224),
                         *surf, m[4], m[5], m[6], H.u32(h, c + 0x29C), active)
                        + (() if a.routes is None else (rt_at.get(H.u32(h, ctls[i] + 0xCC), -1), f32(h, ctls[i] + 0xD0)) if ctls[i] else (0, 0.0)))
    else:
        raise SystemExit("race clock stopped (paused?)")
    if a.routes is not None:
        with open(a.out[:-4] + ".things", "w") as f:
            f.write("\n".join(things) + "\n")
    with open(a.out, "w") as f:
        f.write("t,kart,mass,x,y,z,vx,vy,vz,fx,fy,fz,sx,sy,sz," + ",".join(f"c{k},load{k}" for k in range(4))
                + ",knum,prog,allow,thr,brk,steer,lat,pathprog,surf0,surf1,surf2,surf3,ux,uy,uz,cstate,pu" + (",route,rts" if a.routes is not None else "") + "\n")
        for row in rows:
            f.write(",".join("%.5f" % v if isinstance(v, float) else str(v) for v in row) + "\n")
    if a.cans:
        print("cans fired: %d (%s)" % (sum(fired), " ".join(str(n) for n in fired[1:])), flush=True)
    print(f"{os.path.basename(exe)}: {len(rows)} rows, {len(cars)} karts, fps stat {f32(h, 0x0087B0CC):.1f}")
    H.stop_game()


if __name__ == "__main__":
    try:
        main()
    except BaseException as e:
        try:
            if H.alive():
                H.stop_game()
        except Exception:
            pass
        if not isinstance(e, SystemExit) or e.code not in (None, 0):
            print("FAILED:", repr(e))
            sys.exit(1)
