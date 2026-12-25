"""Does the Wurfloch draw what it hits? In the game's own memory, on many places of a track.

usage: item_geo.py <build dir> <out dir> <track> [size of "Groesse" in %, default 400] [places, default 12]
(E2E_PLANNERS as the patcher prints it)

A special Wurfloch, hit by nobody (item_base.ghosts), is put at the item boxes, which
stand all round the track. Per place: the triangles its ProjectedTexture collected, and as
the truth the same with a collection box of 70 and without the filters (walls, ground above the hole). Every point of the disc (a grid of
24 x 24, radius 0.95 x the size) that has ground in the truth within the height the hole hits
(1.6 + half the flat distance) must lie under a drawn triangle. Printed: the share of those points
that is not drawn ("missing"), the number of walls drawn, the triangles, the longest frame while
the box is collected anew.
"""
import math
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P = B.P


# the game's "looks away from the axis", and "all corners above it" never true (PF set)
OPEN = ((0x479F52, "DF E0 F6 C4 41"), (0x479FE6, "33 C0 90 90 90"))
SLOPE, STEEP = 0.5, 0.35                           # the patch's HOLE_SLOPE, HOLE_STEEP


def look(g, hole, pos, box=None):
    pt = g.u32(hole + 0x60)
    old = g.read(pt + 0x4C, 8)
    if box:                                        # every face that looks up: the filters off
        code = [(va, g.read(va, 5)) for va, _ in OPEN]
        for va, raw in OPEN:
            g.write(va, bytes.fromhex(raw))
        g.write(pt + 0x4C, struct.pack("<2f", 0.0, box))
    g.place(hole, pos)
    t0 = time.time()
    while g.read(pt + 0x31, 1)[0] == 0 and time.time() - t0 < 2:
        time.sleep(0.002)
    time.sleep(0.03)
    tris = g.hole_tris(hole)
    if box:
        g.write(pt + 0x4C, old)
        for va, raw in code:
            g.write(va, raw)
    return tris


def missing(drawn, truth, pos, r, n=24):
    want = miss = 0
    for i in range(n):
        for j in range(n):
            x, z = (2 * (i + 0.5) / n - 1) * r, (2 * (j + 0.5) / n - 1) * r
            d = math.hypot(x, z)
            if d > r:
                continue
            hs = [h for h in B.covered(truth, pos[0] + x, pos[2] + z) if abs(h - pos[1]) < 1.5 + SLOPE * d]
            if hs:
                want += 1
                miss += not B.covered(drawn, pos[0] + x, pos[2] + z)
    return miss / max(want, 1), want


def main():
    build, out, track = sys.argv[1], sys.argv[2], int(sys.argv[3])
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    places = int(sys.argv[5]) if len(sys.argv) > 5 else 12
    os.makedirs(out, exist_ok=True)
    g = B.Sim(build)
    bad = 0
    try:
        g.race(B.settings(track=track, karts=7, cells={("size", 4): size, ("life", 4): 0}))
        g.ghosts(g.cs)
        hole = g.fire(g.cs[0], P.PU_HOLE, 1, 1)
        full = 2.5 * 3 * size / 100
        t0 = time.time()
        while g.f(hole + P.HOLE_SIZE) < full - 0.01 and time.time() - t0 < 10:
            time.sleep(0.05)
        boxes = g.boxes()
        worst = 0.0
        for k in range(places):
            b = boxes[k * len(boxes) // places]
            pos = (b[0], b[1] - 0.7, b[2])
            drawn = look(g, hole, pos)
            ground = [t for t in look(g, hole, pos, 70.0) if B.steep(t) > STEEP + 0.01]
            truth = ground
            r = P.HOLE_RADIUS * full
            over = far = 0                          # ground in the disc outside the height, drawn all the same
            for i in range(24):
                for j in range(24):
                    x, z = (2 * (i + 0.5) / 24 - 1) * r, (2 * (j + 0.5) / 24 - 1) * r
                    d = math.hypot(x, z)
                    for h in B.covered(ground, pos[0] + x, pos[2] + z) if d < r else ():
                        if abs(h - pos[1]) > 2.0 + SLOPE * d:
                            far += 1
                            over += any(abs(q - h) < 0.1 for q in B.covered(drawn, pos[0] + x, pos[2] + z))
            back = look(g, hole, pos)
            m, want = missing(drawn, truth, pos, P.HOLE_RADIUS * full)
            walls = sum(B.steep(t) < 0.3 for t in drawn)
            worst = max(worst, m)
            bad += m > 0.01 or walls > 0
            print("%s place %d at (%.0f, %.1f, %.0f): missing %.1f %% of %d points, walls %d, too high or low %d (drawn %d), triangles %d (again %d, box 70: %d)" % (
                B.TRACKS[track], k, pos[0], pos[1], pos[2], 100 * m, want, walls, far, over, len(drawn), len(back), len(truth)), flush=True)
        # the picture: the hole ahead of player 1's camera
        f, _ = g.axes(g.cs[0])
        c = g.vec(g.cs[0] + 0x10)
        look(g, hole, (c[0] + 25 * f[0], c[1], c[2] + 25 * f[1]))
        g.shot(os.path.join(out, "geo_t%d_%d.png" % (track, size)))
        print("%s size %.1f: worst missing %.1f %%, bad places %d of %d" % (B.TRACKS[track], full, 100 * worst, bad, places))
    finally:
        g.kill()
        B.T.restore()
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
