"""The race's own rules (1.14, #45): the rear view in the countdown, no control behind the finish line, "Rennen wiederholen" there. No keyboard, focus or mouse.
usage: race_state_test.py <build dir> <out dir> [--old] [--prepared] [rear] [control_tt] [control_duel] [control_ch] [repeat_page] [repeat_button] [waits] [many] [look]

rear     time trial, race against computer karts, duel and championship of two: the rear view key of each player held and let go in the countdown and over the
         green light, the camera key does nothing there, no kart moves before the green light; a finished player of the split screen keeps the view.
control_* steering, throttle, brake, the reset key and the rear view key held through the finish line, in the first try, after a repeat and after a second one:
         who has the kart, how it turns with the steering left and right. Time trial, challenge, duel.
repeat_* the button behind the finish line of a challenge: Enter and a click, not in the first half second, the result page without a press; what is booked
         (best time, its file, phantom, medal, stats, achievements) (_button) and the same tries repeated from the result page (_page): compare what both print as "booked".
waits    how long the wait there is without a press; the phantom of the first try.
many     20 repeats in a row behind the finish line.
look     only pictures: the button with one player.
--old    a build from before this change: what it does is printed, nothing is expected.
"""
import math
import os
import shutil
import struct
import subprocess
import sys
import time

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F
import challenge_tabs as TB
import challenge_two as CT
import classtest as C
import ghostlib as G
import ghosttest as T
import optest as O
import harness as H

P, check0, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
# The keys of player 1, 2. The rear view's are the two Ctrl keys, whose state the game asks Windows for: the test game gets V and B for them (keys_of).
REAR, CAMERA, RESET = (0x56, 0x42), (0xBD, 0x43), (0x2E, 0x52)
REAR_VK = ((0x0045E56B, 0xA3), (0x0045E889, 0xA2))
OLD = "--old" in sys.argv
HUMAN = 0x00598D50


def check(what, ok, got=""):
    if OLD:
        print("   old build: %s: %s  %s" % (what, "yes" if ok else "NO", got))
    else:
        check0(what, ok, got)


def state(g):
    return g.u32(g.u32(0x5E851C) + 4)


def phase(g):
    return g.u32(state(g) + 0x118)


def until(g, n, t=60):
    t0 = time.time()
    while phase(g) != n:
        if time.time() - t0 > t:
            raise SystemExit("phase %d not reached (%d)" % (n, phase(g)))
        time.sleep(0.004)


def view(g, k=0):
    return i32(g, state(g) + 0x34 + 4 * k)


def cars(g):
    cm = g.u32(0x5E8520)
    return [g.u32(a) for a in range(g.u32(cm + 0x10), g.u32(cm + 0x14), 4)]


def speed(g, car):
    return math.dist((0, 0, 0), struct.unpack("<3f", g.read(car + P.CAR_VELOCITY, 12)))


def heading(g, car):
    v = struct.unpack("<3f", g.read(car + P.CAR_VELOCITY, 12))
    return math.degrees(math.atan2(v[0], v[2]))


def key(g, vk, down):
    TB.slot(g, TB.KB_KEYDOWN if down else TB.KB_KEYUP, g.u32(TB.KB_PTR), vk)


def keys_of(g):
    for (va, old), new in zip(REAR_VK, REAR):
        assert g.u32(va) in (old, new)
        g.write(va, struct.pack("<I", new))


def inject(g, steer=0.0, brake=0.0, throttle=0.0):
    g.write(G.INJECT, struct.pack("<3f", steer, brake, throttle))


def load(g, mode, cls=2, track=0):
    inject(g)
    for off, v in ((0x1C, mode), (0x10, cls), (0x20, track)):
        g.r.gp_i32(off, v)
    n0 = g.init_count()
    g.r.call(G.R.START_RACE, ecx=g.menu)
    t0 = time.time()
    while g.init_count() == n0:
        if time.time() - t0 > 90 or not H.alive():
            raise SystemExit("the race did not load")
        time.sleep(0.05)


def restart(g):
    """As the pause page's "Rennen wiederholen"."""
    g.r.call(0x004061E0, ecx=state(g))


def level(g):
    TB.to_tab(g, P.CH_TAB_LEVEL)
    press(g, TB.first(g) + TB.NEXT, wait=0.2)
    T.wait_racing(g)
    g.write(P.CH_LEN, struct.pack("<f", 0.012))


def rear(g):
    keys_of(g)
    for name, mode, n in (("time trial", 0, 1), ("race", 1, 1), ("duel", 2, 2), ("championship of two", 3, 2)):
        load(g, mode)
        until(g, 1)
        time.sleep(0.3)
        base, back = [1, 7][:n], [4, 10][:n]
        views = lambda: [view(g, k) for k in range(n)]
        looks = lambda: [g.read(c + 0x31D, 1)[0] for c in cars(g)[:n]]
        inject(g, throttle=1.0)
        check("%s: the countdown, the view behind the kart" % name, (phase(g), views()) == (1, base), repr(views()))
        for k in range(n):
            key(g, CAMERA[k], True)
            time.sleep(0.08)
            key(g, CAMERA[k], False)
        check("... the camera key does nothing", (phase(g), views()) == (1, base), repr(views()))
        for k in range(n):
            key(g, REAR[k], True)
            time.sleep(0.15)
            check("... rear view key of player %d held" % (k + 1), (phase(g), views()) == (1, back[:k + 1] + base[k + 1:]), repr((views(), looks())))
        CT.shot(g, "%srear_%d_held" % ("old_" if OLD else "", mode))
        if n == 2:
            key(g, REAR[0], False)
            time.sleep(0.1)
            check("... player 1 lets go, player 2 holds on", (phase(g), views()) == (1, [base[0], back[1]]), repr(views()))
            key(g, REAR[0], True)
            time.sleep(0.1)
        for k in range(n):
            key(g, REAR[k], False)
        time.sleep(0.15)
        check("... let go in the countdown: behind the kart", (phase(g), views(), looks()) == (1, base, [0] * n), repr((views(), looks())))
        check("... no kart has moved", all(speed(g, c) < 0.6 for c in cars(g)), repr([round(speed(g, c), 2) for c in cars(g)]))
        until(g, 2)
        first = views()
        time.sleep(0.3)
        check("... at the green light: behind the kart", first == base == views(), repr((first, views())))
        time.sleep(1.5)
        early, stop = speed(g, cars(g)[0]), time.time() + 4      # (1.8 s after the green light: slower or faster by the track and the class)
        while speed(g, cars(g)[0]) <= 2 and time.time() < stop:
            time.sleep(0.05)
        check("... it drives", speed(g, cars(g)[0]) > 2, "%.1f, after 1.8 s %.1f" % (speed(g, cars(g)[0]), early))
        restart(g)
        time.sleep(0.2)
        until(g, 1)
        for k in range(n):
            key(g, REAR[k], True)
        time.sleep(0.2)
        held = views()
        until(g, 2)
        time.sleep(0.2)
        check("... held over the green light", (held, views(), looks()) == (back, back, [1] * n), repr((held, views(), looks())))
        for k in range(n):
            key(g, REAR[k], False)
        time.sleep(0.2)
        check("... and let go", (views(), looks()) == (base, [0] * n), repr((views(), looks())))
        key(g, CAMERA[0], True)
        time.sleep(0.1)
        key(g, CAMERA[0], False)
        time.sleep(0.1)
        check("... the camera key works in the race", view(g) == 2, repr(views()))
        if n == 2:                                       # player 1 finishes, player 2 drives on
            g.force_finish((30.0, 30.0, 30.0))
            time.sleep(1.0)
            end = views()
            key(g, REAR[0], True)
            time.sleep(0.2)
            a = views()
            key(g, REAR[0], False)
            time.sleep(0.2)
            check("... player 1 has finished, player 2 drives: the rear view key changes nothing", phase(g) == 2 and end == a == views() and looks()[0] == 0, repr((phase(g), end, a, views(), looks())))
            key(g, REAR[1], True)
            time.sleep(0.2)
            check("... player 2 still has the rear view", view(g, 1) == back[1], repr(views()))
            key(g, REAR[1], False)
        leave(g)


def out(g):
    """The pause page's way out, whatever stands above it."""
    menu, page, its = CT.pause(g)
    way = [k for k, (typ, s) in enumerate(its) if typ == 1 and s in (F.TEXT[P.TXT_CH_RETURN], F.TEXT[P.TXT_TP_END])]
    CT.pause_press(g, menu, way[0] if way else 6 if page == 0x0B else 5)


def leave(g):
    inject(g)
    n0 = g.init_count()
    out(g)
    if not g.wait_menu(n0):
        raise SystemExit("not back in the menu")
    time.sleep(0.8)


def through(g, steer, finish):
    """Everything held through the finish line; behind it 2.2 s: who has the kart, how far it turns."""
    until(g, 2)
    car = cars(g)[0]
    inject(g, throttle=1.0)
    if finish:
        time.sleep(1.2)
    else:                                                # a challenge: just before its line
        t0 = time.time()
        while f32(g, P.CH_DONE) < f32(g, P.CH_LEN) * 0.9 and time.time() - t0 < 30:
            time.sleep(0.002)
    inject(g, steer=steer, throttle=1.0)
    key(g, REAR[0], True)
    if finish:
        finish()
    t0 = time.time()
    while i32(g, car + 0x2D0) not in (3, 4):
        if time.time() - t0 > 40:
            raise SystemExit("no finish")
        time.sleep(0.002)
    key(g, RESET[0], True)                               # (before the line it would put the kart back)
    time.sleep(0.05)
    turned, last, states = 0.0, heading(g, car), set()
    look = g.read(car + 0x31D, 1)[0]
    human = g.u32(g.u32(car + 0x1F4)) == HUMAN
    v0 = view(g)
    key(g, REAR[0], False)
    time.sleep(0.05)
    key(g, REAR[0], True)
    t0 = time.time()
    while time.time() - t0 < 2.2 and phase(g) in (2, 4):
        h = heading(g, car)
        turned += (h - last + 180) % 360 - 180
        last = h
        states.add(i32(g, car + 0x2D0))
        time.sleep(0.01)
    out = human, round(turned), round(speed(g, car) * 3.6), look, (v0, view(g)), sorted(states)
    key(g, REAR[0], False)
    key(g, RESET[0], False)
    inject(g)
    return out


def control(g, which=("time trial", "duel", "challenge")):
    keys_of(g)
    def one(name, finish, again):
        for k in range(3):
            got = []
            for steer in (-1.0, 1.0):
                got.append(through(g, steer, finish))
                if steer < 0:
                    if k == 0:                          # the first try of a race of its own
                        leave_and_start()
                    else:
                        again()
            (h0, a, v0, l0, w0, s0), (h1, b, v1, l1, w1, s1) = got
            print("   %s, %s: player's controller %s; turned %d / %d degrees with the steering left / right; %d / %d km/h after 2.2 s; looks back %d / %d; view %r / %r; states %r / %r" % (
                name, ("first try", "after a repeat", "after another repeat")[k], (h0, h1), a, b, v0, v1, l0, l1, w0, w1, s0, s1))
            check("%s, try %d: the computer has the kart, no rear view" % (name, k + 1), not h0 and not h1 and l0 == l1 == 0 and w0[0] == w0[1] and w1[0] == w1[1])
            check("... no reset", not {s for s in s0 + s1} - {2, 3, 4, 5}, repr((s0, s1)))
            again()

    def leave_and_start():
        leave(g)
        begin()
    begin = lambda: load(g, 0)
    laps = lambda: g.force_finish((30.0, 30.0, 30.0))

    def again():
        restart(g)
        time.sleep(0.2)
    if "time trial" in which:
        begin()
        one("time trial", laps, again)
        leave(g)
    begin = lambda: load(g, 2)

    def both():
        g.write(cars(g)[1] + 0x258, struct.pack("<3fi", 31.0, 31.0, 31.0, 3))
        laps()
    if "duel" in which:
        begin()
        one("duel", both, again)
        leave(g)
    begin = lambda: level(g)

    if "challenge" in which:
        begin()
        one("challenge", None, again)


def booked(g):
    """What a finish leaves behind: the best time in memory and in its file, the phantom, the medal, stats and achievements."""
    path = os.path.join(T.GAME, P.STR_LV_FILE)
    data = open(path, "rb").read() if os.path.exists(path) else b""
    times = [struct.unpack_from("<%dI" % (P.CHL_ENTRY // 4), data, o) for o in range(0, len(data), P.CHL_ENTRY)]
    ghosts = {f: round(struct.unpack_from("<f", open(os.path.join(T.PH, f), "rb").read(), 0x58)[0], 3) for f in sorted(os.listdir(T.PH)) if f.startswith("level-")}
    st = {k: g.u32(g.gp + v) for k, v in P.ST.items()}
    return times, ghosts, st


def run(g, wait):
    """A try: waits, then over the line. Its time and what the frames of the finish booked, read behind the line."""
    until(g, 2)
    time.sleep(wait)
    CT.throttle(g, 1.0)
    until(g, 4)
    CT.throttle(g, 0.0)
    time.sleep(0.15)
    return f32(g, g.gp + P.PHANTOM_RUN + 0x58)


def repeat(g, hows=("page", "button")):
    wait_of = lambda: f32(g, state(g) + P.RACE_FINISH_WAIT)
    results = {}
    for how in hows:
        level(g)
        base = booked(g)
        rows = []
        for k, wait in enumerate((1.4, 0.7, 1.7, 0.0)):
            t = run(g, wait)
            now = booked(g)
            best = min([t] + [r[0] for r in rows])
            check("%s, try %d (%.2f s): the best time is in its file and in the phantom" % (how, k + 1, t), len(now[1]) == 1 and abs(list(now[1].values())[0] - best) < 0.002
                  and any(abs(struct.unpack("<f", struct.pack("<I", v))[0] - best) < 0.002 for e in now[0] for v in e), repr(now[:2]))
            diff = {n: now[2][n] - base[2][n] for n in ("races", "ach", "ach2") if n in now[2]}
            rows.append((t, F.i32(g, P.CH_NEWBEST), diff))
            if how == "page":
                until(g, 5)
                time.sleep(0.8)
                g.select(0)
                time.sleep(0.8)
                g.select(0)
            else:
                if k == 0:
                    check("the key of the items in the first half second: nothing", wait_of() > 3.55, "%.2f" % wait_of())
                    TB.real_press(g, 0x20, 0.05)
                    check("... still behind the finish line", phase(g) == 4, "%d" % phase(g))
                time.sleep(0.7)
                CT.shot(g, "repeat_button_%d" % k)
                check("the button's time", phase(g) == 4 and 0.01 < wait_of() < 3.5, "%d %.2f" % (phase(g), wait_of()))
                TB.real_press(g, "mouse" if k % 2 else 0x0D)
            t0, seen = time.time(), set()
            while phase(g) not in (0, 1) and time.time() - t0 < 8:
                seen.add(phase(g))
                time.sleep(0.003)
            check("... %s: the race starts again" % ("the result page" if how == "page" else "a click" if k % 2 else "Enter"), phase(g) in (0, 1) and (how == "page" or 5 not in seen), repr((phase(g), seen)))
            until(g, 2)                                  # (the game loads the phantom at the green light)
            time.sleep(0.2)
            check("... with the best time and its phantom", abs(f32(g, P.CH_BEST) - best) < 0.002 and CT.phantom(g) is not None, "%.3f %r" % (f32(g, P.CH_BEST), CT.phantom(g)))
            check("... the player has the kart", g.u32(g.u32(cars(g)[0] + 0x1F4)) == HUMAN)
        results[how] = rows
        if how == "button":                              # without a press: the result page, with all it has
            t = run(g, 0.3)
            t0 = time.time()
            until(g, 5)
            check("no press: the result page after the game's 4 s and its fade of 2 s", 5.4 < time.time() - t0 < 6.4, "%.2f" % (time.time() - t0))
            time.sleep(0.8)
            CT.shot(g, "repeat_overlay")
            g.select(0)
            time.sleep(0.8)
            CT.shot(g, "repeat_list")
            print("   the result list:", [C.untag(x) for _, x in CT.PL.items(g, g.overlay())])
            n0 = g.init_count()
            F.result_press(g, F.way_out(g))
        else:
            n0 = g.init_count()
            out(g)
        check("out of the race", bool(g.wait_menu(n0)))
        time.sleep(0.8)
        check("... on the tab Level", g.menu_state() == P.PAGE_LV, "%02X" % g.menu_state())
        # the same tries in both parts, each in a new game: compare the two lines (races, achievements, new best times)
        print("   booked, from %s: %r" % ("the result page" if how == "page" else "the finish line", [(round(t, 2), *rest) for t, *rest in rows]))


def waits(g):
    """How long the wait behind the finish line is without a press, and its counter."""
    for k in range(2):
        if k:
            restart(g)
            time.sleep(0.3)
        else:
            level(g)
        run(g, 0.3)
        t0, rows = time.time(), []
        while phase(g) == 4 and time.time() - t0 < 15:
            rows.append((round(time.time() - t0, 1), round(f32(g, state(g) + P.RACE_FINISH_WAIT), 2)))
            time.sleep(0.5)
        print("   wait:", rows, "phase", phase(g), "after %.1f" % (time.time() - t0))
        time.sleep(0.4)
        restart(g)
        time.sleep(0.4)
        until(g, 2)
        time.sleep(0.2)
        print("   repeated: best %.3f, phantom of driver %r, flag %d" % (f32(g, P.CH_BEST), CT.phantom(g), g.read(g.gp + 0x54, 1)[0]))
        time.sleep(0.2)


def many(g):
    level(g)
    pids = open(os.path.join(T.GAME, "game.pid")).read()
    best = 1e9
    for k in range(20):
        best = min(best, run(g, 0.2 * (k % 4)))
        time.sleep(0.5)
        TB.real_press(g, 0x0D)
        t0 = time.time()
        while phase(g) not in (0, 1) and time.time() - t0 < 8:
            time.sleep(0.005)
        if phase(g) not in (0, 1) or not H.alive():
            break
    check("20 repeats in a row, the game runs, the best time stays", k == 19 and H.alive() and abs(f32(g, P.CH_BEST) - best) < 0.002 and pids == open(os.path.join(T.GAME, "game.pid")).read(), "%d %.3f %.3f" % (k + 1, f32(g, P.CH_BEST), best))


def look(g):
    level(g)
    run(g, 0.0)
    CT.shot(g, "look_guard")
    time.sleep(0.4)
    CT.shot(g, "look_button")
    g.write(P.ST_POP_Q, struct.pack("<I", 1 << P.ACH["km100"]))
    time.sleep(0.5)
    CT.shot(g, "look_popup")


PARTS = {"rear": rear, "control_tt": lambda g: control(g, ("time trial",)), "control_duel": lambda g: control(g, ("duel",)), "control_ch": lambda g: control(g, ("challenge",)), "repeat_page": lambda g: repeat(g, ("page",)), "repeat_button": lambda g: repeat(g, ("button",)), "waits": waits, "many": many, "look": look}


def exit_code(g):
    code = CT.ctypes.c_ulong()
    CT.ctypes.windll.kernel32.GetExitCodeProcess(CT.ctypes.c_void_p(g.h if isinstance(g.h, int) else g.h.value), CT.ctypes.byref(code))
    return code.value


def guarded(part):
    def run_part(g):
        try:
            PARTS[part](g)
        except OSError:
            time.sleep(1.0)
            print("the game is gone, exit code %08X" % exit_code(g))
            raise
    return run_part


def main():
    words = [w for w in sys.argv[3:] if w != "--old"]
    CT.PARTS.clear()
    CT.PARTS.update({part: guarded(part) for part in PARTS})
    sys.argv[3:] = words
    CT.main()


if __name__ == "__main__":
    main()
