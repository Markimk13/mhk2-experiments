"""The Wurfloch's hit sound with "Treffer" below 100 % (2026-12-20): does it start in the sample's silence?

usage: hole_sound.py <build dir> [Treffer % ...]     (E2E_PLANNERS as the patcher prints it)

The sample PBH_HIT is silent for its first 0.783 s; at the game's hit (1.28 s for Moorhuhn) it sounds
while the kart falls. With Treffer f the drop lasts f x 1.28 s, so hole_snd notes the sound and
snd_skip sets its buffer to 0.783 x (1 - f) s. Per value: a Wurfloch is put under player 1, and the
script prints the time of the hit, of the set-back (animation 20), what was skipped (km_sndp of the
buffer's bytes, as seconds of the sample) and when the sound now starts after the hit. Test games run
with volume 0: the check reads the patch's fields, not the speakers. About 40 s.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P = B.P
SILENT, LEN = P.HOLE_SND_SILENT, P.HOLE_SND_LEN


def main():
    build = sys.argv[1]
    hits = [int(x) for x in sys.argv[2:]] or [25, 50, 100]
    g = B.Sim(build)
    bad = 0
    try:
        for pct in hits:
            g.race(B.settings(track=3, karts=2, cells={("hit", 4): pct}))
            me, other = g.cs[0], g.cs[1]
            g.wait(1.0)
            g.calm(me)
            e = g.fire(other, 4, 0, 1)
            c = g.vec(me + 0x10)
            f, r = g.axes(me)
            g.place(e, (c[0] + r[0] * 12, c[1] + 0.5, c[2] + r[1] * 12))     # lands beside the kart, armed
            g.wait(1.5)
            g.calm(me)
            armed = g.read(e + 0x44, 1)
            for name in ("km_sndi", "km_sndp"):
                g.write(g.km(name), b"\0\0\0\0")
            c = g.vec(me + 0x10)
            g.place(e, (c[0], c[1] - 1.3, c[2]))
            t0 = time.time()
            hit = back = None
            noted = None
            while time.time() - t0 < 6 and back is None:
                a = g.anim(me)
                if hit is None and a == 15:
                    hit = g.race_time()
                if hit is not None and noted is None and g.i32(g.km("km_sndi")):
                    noted = (g.f(g.km("km_sndk")), g.f(g.km("km_sndt")))
                if hit is not None and a == 20:
                    back = g.race_time()
                time.sleep(0.002)
            pos = g.i32(g.km("km_sndp"))
            left = g.i32(g.km("km_sndi"))
            if hit is None or back is None:
                print("%3d %%: no hit / no set-back (hit %s, back %s, armed %s, anim %d)" % (pct, hit, back, armed, g.anim(me)))
                bad += 1
                continue
            drop = back - hit
            k = noted[0] if noted else 0.0
            start = SILENT - k * LEN                                  # the sound, s after the hit
            want = 0.0 if pct >= 100 else SILENT * (1 - pct / 100)
            ok = abs(k * LEN - want) < 0.01 and (pct >= 100 or (pos > 0 and not left)) and start < drop + 0.02
            bad += not ok
            print("%3d %%: drop %.2f s, skipped %.3f s of the sample (want %.3f), buffer position %d bytes, "
                  "the sound starts %.2f s after the hit: %s" % (pct, drop, k * LEN, want, pos, start, "ok" if ok else "WRONG"),
                  flush=True)
            g.wait(1.0)
    finally:
        g.kill()
        B.T.restore()
    print("bad", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
