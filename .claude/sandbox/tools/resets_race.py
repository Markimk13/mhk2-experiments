"""The waits at the border of the track and after the reset key (rows "Streckenrand" and "Reset-Taste" of "Gegner", 1.14).
Sandbox only; no keyboard, focus or mouse. The wait after a fall: combos_fall.py; with hits: fall_hit_test.py, hit_fall_test.py.

usage: resets_race.py <build dir> <out dir> key:<tenths of a s>[:<mode>[:<class>]] border:<tenths>[:<mode>[:<class>[:<track>]]] ...
       [--secs N]     (E2E_PLANNERS as the patcher prints it)
  mode: 1 championship, 3 two players, 0 time trial (there the game's times have to run: at once)
key     the test makes the game read the key as pressed (the jump behind its value, 0x43B005), for 0.1 s in the drive, then for 3 s
        on end: the seconds from the press to the set-back (animation 20), the drop (animation 15) before it, one set-back per press
border  karts are set down onto the border meshes (surface kind 4): the seconds from there to the set-back"""
import collections
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import hit_fall_test as H  # noqa: E402

B, P, F, say = H.B, H.P, H.F, H.say
KEY_JUMP, KEY_JUMP_ORIG = 0x0043B005, b"\x7B\x33"


def key(g, want, mode=1, cls=2):
    B.resets(g, key=want)
    cs = g.race(B.settings(track=0, cls=cls, mode=mode, karts=4 if mode else 1))
    wait = want / 10 if mode in (1, 3) else 0.0
    players, bad, seen = 2 if mode == 3 else 1, [], []
    for hold in (0.1, 0.1, 3.0):
        g.gas(throttle=1.0)
        g.wait(2.5)
        while any(g.anim(c) in (15, 20) for c in cs[:players]):
            time.sleep(0.01)
        g.gas()
        log = [[(g.race_time(), g.anim(c))] for c in cs[:players]]
        speed = g.speed(cs[0])
        t0 = g.race_time()
        g.write(KEY_JUMP, b"\x90\x90")
        while g.race_time() - t0 < max(wait, hold) + 2.0:
            if hold and g.race_time() - t0 >= hold:
                g.write(KEY_JUMP, KEY_JUMP_ORIG)
                hold = 0
            for k, c in enumerate(cs[:players]):
                a = g.anim(c)
                if a != log[k][-1][1]:
                    log[k].append((g.race_time(), a))
            time.sleep(0.001)
        for k, one in enumerate(log):
            resets = [t for t, a in one[1:] if a == 20]
            drops = [t for t, a in one[1:] if a == 15]
            held = [b for (_, a), (b, _) in zip(one, one[1:]) if a == 15]
            took = resets[0] - t0 if resets else -1
            seen.append(round(took, 2))
            n = len(resets) == 1 if wait else len(resets) >= 1
            if abs(took - wait) > 0.08 or not n or len(drops) != (1 if wait else 0) or len(held) != len(drops):
                bad.append("player %d, speed %.0f: %s" % (k + 1, speed, [(round(t - t0, 2), a) for t, a in one]))
    say("%s key %d, mode %d, class %d: set back after %s s" % ("ok  " if not bad else "FAIL", want, mode, cls, seen))
    for x in bad:
        say("     " + x)
    g.end()
    return len(bad)


def border(g, want, mode=1, cls=2, track=7):
    B.resets(g, border=want)
    cs = g.race(B.settings(track=track, cls=cls, mode=mode, karts=8 if mode else 1, respawn=600), drive=True)
    char = [g.i32(c + 0x330) for c in cs]
    pts, wait = H.border_places(g), want / 10 if mode in (1, 3) else 0.0
    st = [dict(state="road", free=3 + 0.3 * k) for k in range(len(cs))]
    took, bad, none, water, plane = [], [], 0, 0, 0
    t0 = g.race_time()
    while g.race_time() - t0 < F.SECS:
        for k, c in enumerate(cs):
            q, a, now = st[k], g.anim(c), g.race_time()
            if q["state"] == "road" and now > q["free"] and a not in (15, 20, 24):
                x = F.rng.choice(pts)
                try:
                    F.set_down(g, c, (x[0], x[1] - 0.6, x[2]))
                except (SystemExit, OSError):
                    continue
                q.update(state="put", t=now, fell=None, y=x[1], low=x[1], back=0.0)
            elif q["state"] == "put":
                y = g.vec(c + 0x10)[1]
                if a != 20:
                    q["low"], q["back"] = min(q["low"], y), max(q["back"], min(g.f(g.u32(c + 0x5C) + 0x0C), 9.0))
                if a == 15 and q["fell"] is None:
                    q["fell"], q["left"] = now, g.f(g.km("km_hitleft") + 4 * k)
                if a == 20:
                    s = now - (q["fell"] or q["t"])
                    if q["fell"] is not None and q["left"] == 0 and abs(s - B.fall_secs(-5, char[k])) < 0.1:
                        water += 1                               # it fell into the water, not onto the border: the game's time
                        q.update(state="road", free=now + 5)
                        continue
                    if q["fell"] is None and s > 0.4:
                        plane += 1                               # not the border (that is at once or a drop): the reset plane, the wrong way or the stuck check of computer karts
                        q.update(state="road", free=now + 5)
                        continue
                    if wait and q["fell"] is None or not wait and q["fell"] is not None or wait and abs(s - wait) > 0.08:   # (0: it may drive on and touch it later)
                        bad.append("kart %d: %.2f s, drop %s, y %.1f to %.1f, wrong way %.2f s" % (k, s, q["fell"] and "left %.2f" % q["left"], q["y"], q["low"], q["back"]))
                    took.append(s)
                    q.update(state="road", free=now + 5)
                elif now - q["t"] > wait + 3:
                    none += 1
                    q.update(state="road", free=now + 3)
        time.sleep(0.001)
    ok = not bad and len(took) >= (3 if mode else 1)
    say("%s border %d, mode %d, class %d, %s: %d set-backs after %.2f..%.2f s, %d missed the border, %d fell, %d set back for another reason, wrong %d" % (
        "ok  " if ok else "FAIL", want, mode, cls, B.TRACKS[track], len(took), min(took or [0]), max(took or [0]), none, water, plane, len(bad)))
    for x in bad[:8]:
        say("     " + x)
    g.end()
    return not ok


if __name__ == "__main__":
    g, fails = B.Sim(F.build, 60, name="rr_test.exe"), 0
    try:
        for spec in sys.argv[3:]:
            what, *n = spec.split(":")
            fails += dict(key=key, border=border)[what](g, *map(int, n))
    finally:
        g.kill()
        B.T.restore()
    print("RESULT", "FAIL %d" % fails if fails else "ok")
