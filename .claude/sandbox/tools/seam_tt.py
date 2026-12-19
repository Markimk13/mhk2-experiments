"""Issue #32: a time trial with the computer at the wheel of player 1, every step recorded (columns of
ai_race.py, kart number 1, so seam_compare.py reads it). Sandbox only; no keys, no focus.

usage: E2E_PLANNERS=<address the patcher prints> MHK2_GAME=<game folder> seam_tt.py <exe> <out.csv>
           [--track 7] [--seconds 70] [--phys on|off] [--tune a,..,h]
"""
import argparse
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phantom_timing as PT  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("out")
    ap.add_argument("--track", type=int, default=7)
    ap.add_argument("--cls", type=int, default=5)
    ap.add_argument("--seconds", type=float, default=70)
    ap.add_argument("--phys", default="on")
    ap.add_argument("--tune", default="320,375,250,125,225,175,775,125")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    G, T, exe = PT.setup(a)
    import e2e_race as E
    g = G.Game(exe)
    rows = []
    try:
        g.write(g.gp + 0x2E4C, struct.pack("<8i", *(int(x) for x in a.tune.split(","))))
        g.write(g.gp + 0x2E7C, b"TUNE")
        g.write(g.gp + 0x2D70, b"WELT")
        g.write(g.gp + 0x2D78, b"GEGN")
        g.write(g.gp + 0x2E6C, struct.pack("<2i", 100, 6))
        g.write(g.gp + 0x2D94, b"NEWG")
        g.write(g.gp + 0x2D98, b"STDG")
        PT.start(g, a)
        if not E.take_over(g, 0):
            raise SystemExit("the computer did not take over player 1 (E2E_PLANNERS?)")
        car = PT.cars(g)[0]
        pc = g.u32(car + 0x44)
        fr = g.u32(pc + 0x30)

        def row(rt):
            c = g.read(car, 0x2C0)
            m = struct.unpack("<12f", g.read(fr + 0x10, 48))
            w = g.read(pc + 0x34, 4 * 0x84)
            wheels = [struct.unpack_from("<i", w, k * 0x84 + 0x18)[0] for k in range(4)]
            rows.append((rt, 1, *struct.unpack_from("<3f", c, 0x10), *struct.unpack_from("<3f", c, 0x2B4), *m[4:7], *m[8:11],
                         *wheels, struct.unpack_from("<f", c, 0x220)[0]))
            return rows[-1]

        PT.poll(g, row, lambda r: r[0] > a.seconds, a.seconds + 40)
    finally:
        g.kill()
    with open(out, "w") as f:
        f.write("t,kart,x,y,z,vx,vy,vz,ux,uy,uz,sx,sy,sz,c0,c1,c2,c3,prog\n")
        for r in rows:
            f.write(",".join("%.5f" % v if isinstance(v, float) else str(v) for v in r) + "\n")
    print("%s: %d rows, to %.1f s, progress %.2f" % (os.path.basename(exe), len(rows), rows[-1][0], rows[-1][-1]))


if __name__ == "__main__":
    main()
