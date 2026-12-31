"""The achievement "Entkommen" with a faster, larger or smaller Lenkrakete: another kart's rocket is locked onto player 1, who stands,
and led to a point beside the kart (+74h, its place across the road). usage: rocket_escape.py <build dir>      (E2E_PLANNERS)
It must be a hit within model.rocket_reach of the kart, else "Entkommen" up to PU_ESCAPE_M (15 m), nothing farther away."""
import math
import os
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402
from mhk2patch import model  # noqa: E402

P, bad = B.P, 0
F = lambda x: B.struct.pack("<f", x)
g = B.Sim(sys.argv[1], name="re_test.exe")
try:
    for tempo, reach, beside in ((100, 100, 6), (400, 100, 6), (1200, 50, 6), (400, 300, 10), (400, 300, 2), (400, 100, 22)):
        g.race(B.settings(track=6, karts=2, respawn=600, cells={("speed", 0): tempo, ("reach", 0): reach}))
        me, other = g.cs[:2]
        for k in ("ach", "ach2"):
            g.write(g.gp + B.S.ST[k], b"\0" * 4)
        g.wait(1.5)
        e = g.fire(other, P.PU_MISSILE)
        c, (f, r) = g.vec(me + 0x10), g.axes(me)
        g.log_items.take()
        width = 13.0                                        # of the road here (measured); +22Ch: the place across it in parts of the width
        side = g.f(me + 0x22C) + beside / width
        g.write(e + 0x74, F(side))
        g.write(e + 0x10, B.struct.pack("<3f", c[0] - f[0] * 60, c[1] + 1, c[2] - f[1] * 60))
        g.write(e + 0x6C, B.struct.pack("<I", me))
        g.write(e + 0x78, F(90 * tempo / 100))
        g.write(e + 0x80, F(-1))
        last, t0 = None, time.time()
        while time.time() - t0 < 4 and g.u32(e) == 0x59B324 and g.read(e + 0x44, 1)[0]:
            g.write(e + 0x74, F(side))
            last = g.vec(e + 0x10)
            time.sleep(0.0005)
        time.sleep(0.2)
        hit = [ev for ev in g.log_items.take() if ev["what"] == "hit" and ev["car"] == me]
        esc = B.S.has(g, "escape")
        d = math.hypot(last[0] - c[0], last[2] - c[2])
        want = "hit" if beside < model.rocket_reach(reach / 100) - 0.5 else "Entkommen" if beside < P.PU_ESCAPE_M - 2 else "nothing"
        got = "hit" if hit else "Entkommen" if esc else "nothing"
        ok = got == want and not (hit and esc)
        bad += not ok
        print("Tempo %d, Reichweite %d, led %d beside the kart (last seen %.1f away): %s%s" % (tempo, reach, beside, d, got, "" if ok else "  WRONG, wanted " + want), flush=True)
        g.end()
finally:
    g.kill()
    B.T.restore()
print("RESULT", "ok" if not bad else "FAIL")
sys.exit(1 if bad else 0)
