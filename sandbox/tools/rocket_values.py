"""The values that the Lenkrakete's "Tempo" and "Reichweite" set in a race, against the model: at 100 % exactly the game's (then the patch's code
for a faster or resized rocket does nothing). usage: rocket_values.py <build dir>      (E2E_PLANNERS)"""
import os
import sys

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402

P, bad = B.P, 0
g = B.Sim(sys.argv[1], name="rv_test.exe")
f32 = lambda x: B.struct.unpack("<f", B.struct.pack("<f", x))[0]
try:
    for cls, tempo, reach in ((2, 100, 100), (4, 100, 100), (2, 0, 0), (4, 50, 25), (5, 400, 300), (2, 1200, 1200)):
        cells = {("speed", 0): tempo, ("reach", 0): reach, ("special", 0): 50}
        g.race(B.settings(track=3, cls=cls, karts=2, cells=cells))
        for v, k in ((0, 1), (1, 3)):                    # "Normal", "Spezial" (Reichweite x 3, up to 1200 %)
            gsv = [g.f(g.km("km_gsv") + P.GS_ITEMS_END * v + o) for o in (0x28, 0x3C, 0x2C, 0x30, 0x34)]
            lenx, look = g.f(g.km("km_lenx") + 32 * v), g.f(g.km("km_look") + 32 * v)
            r = min(reach * k, 1200) / 100
            want = [70 * tempo / 100, 90 * tempo / 100, 2.0, 15 * r, 100 * r]
            wl = P.ITEM_NEVER if not r else 1.94 * (r - 1)
            ok = all(abs(a - b) < 1e-3 for a, b in zip(gsv, want)) and abs(lenx - wl) < 1e-4 and abs(look - r) < 1e-5
            if tempo == reach == 100 and v == 0:
                ok = ok and gsv == want and lenx == 0.0 and look == 1.0
            bad += not ok
            print("class %d, Tempo %d, Reichweite %d, variant %d: speeds %s, reach %r, look %r: %s" % (cls, tempo, reach, v, gsv, lenx, look, "ok" if ok else "WRONG %s %s" % (want, wl)), flush=True)
        g.end()
finally:
    g.kill()
    B.T.restore()
print("RESULT", "ok" if not bad else "FAIL")
sys.exit(1 if bad else 0)
