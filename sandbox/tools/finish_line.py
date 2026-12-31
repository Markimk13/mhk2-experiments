"""The finish line of a challenge on the road (payload/finish_line.py): pictures and the place where the clock stops (sandbox; no keyboard, focus or mouse).

usage: finish_line.py <build dir> <out dir> [--tracks 0,1,..] [--places 0.2,0.5,..[/<those of the next track>/..]] [--back 14,50] [--cls 2] [--size 100] [--drive] [--fps 60]

One game, a time trial per track (0-based). For every place on the path the race starts again as a challenge that ends there, <back> units behind it:
a picture before the green light (<track>_<place>_<back>.png) and a sheet of all of a track (sheet_<track>.png). --drive: then full throttle over the line,
the kart's reference point at the end of the race against the line (along the road: 0 = exactly on it).
"""
import argparse, math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
from drive import INJECT
import pause_look as PL
G, T, P, S, f32 = K.G, K.T, K.P, K.S, K.f32
RESTART, PATH_POINT, SCRATCH = 0x004061E0, 0x004438D0, 0x00885458


def point(g, place, across=0.5):
    path = g.u32(g.u32(0x5E8520) + 0x1C)
    bits = lambda v: struct.unpack("<I", struct.pack("<f", v))[0]
    g.r.call(PATH_POINT, ecx=path, args=(SCRATCH, bits(place), bits(across), 0))
    return struct.unpack("<3f", g.read(SCRATCH, 12))


def length(g, n=200):
    pts = [point(g, i / n) for i in range(n + 1)]
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def begin(g, place, back, long):
    d = back / long
    g.write(P.CH_DATA, struct.pack("<I2f", 1, (place - d) % 1.0, d))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.r.call(RESTART, ecx=g.race_state())
    time.sleep(1.0)


def over_line(g, place, limit=15.0):
    """Full throttle until the race is over: (metres behind the line along the road, across from its middle, race time)."""
    t0 = time.time()
    while g.race_time() <= 0 and time.time() - t0 < 20:
        time.sleep(0.02)
    g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))
    a, b, mid = point(g, place - 0.0004), point(g, place + 0.0004), point(g, place)
    n = math.hypot(b[0] - a[0], b[2] - a[2])
    u = ((b[0] - a[0]) / n, (b[2] - a[2]) / n)
    last, t0 = None, time.time()
    while time.time() - t0 < limit:
        phase, p, t = g.race_phase(), struct.unpack("<3f", g.read(g.car() + 0x10, 12)), g.race_time()
        v = struct.unpack("<3f", g.read(g.car() + 0x2B4, 12))
        if phase >= 4:
            d = (p[0] - mid[0], p[2] - mid[2])
            return d[0] * u[0] + d[1] * u[1], -d[0] * u[1] + d[1] * u[0], math.hypot(v[0], v[2]), t
        time.sleep(0.001)
    return None


def sheet(files, path, cols=3, k=2):
    """All the pictures in one, 1/k as large."""
    names = ",".join("'%s'" % os.path.abspath(f) for f in files)
    script = ("Add-Type -A System.Drawing; $f=@(%s); $i=[Drawing.Image]::FromFile($f[0]); $w=[int]($i.Width/%d); $h=[int]($i.Height/%d); $i.Dispose(); "
              "$o=New-Object Drawing.Bitmap (%d*$w),([int][Math]::Ceiling($f.Count/%d)*$h); $g=[Drawing.Graphics]::FromImage($o); "
              "for($n=0;$n -lt $f.Count;$n++){$i=[Drawing.Image]::FromFile($f[$n]); $g.DrawImage($i,($n%%%d)*$w,[Math]::Floor($n/%d)*$h,$w,$h); $i.Dispose()}; $o.Save('%s')"
              % (names, k, k, cols, cols, cols, cols, os.path.abspath(path)))
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)


def shot(g, a, name, files):
    f = os.path.join(a.out, name + ".png")
    g.shot(f); files.append(f)


def things(g, a, files):
    """On and around the line, one player: the kart's shadow, items, the pause, a restart, behind the finish; without a challenge no line; the time of a frame."""
    long = length(g)
    for back in (0.5, 5):
        begin(g, 0.45, back, long); shot(g, a, "kart_%g" % back, files)
    for n, (kind, back, rear) in enumerate(((P.PU_HOLE, 9, 0), (6, 9, 0), (P.PU_FAKE, 9, 0))):
        begin(g, 0.45, back, long)
        while g.race_time() <= 0:
            time.sleep(0.02)
        S.fire(g, g.car(), kind); time.sleep(1.2)
        shot(g, a, "item_%d" % kind, files)
    begin(g, 0.45, 9, long)
    ms = {}
    for turn in range(6):                              # with and without the picture, in turns
        raster = g.u32(P.FIN_RASTER)
        for on in (1, 0):
            g.write(P.FIN_RASTER, struct.pack("<I", raster if on else 0))
            g.frames(2); t0 = time.time(); g.frames(150)
            ms.setdefault(on, []).append((time.time() - t0) / 150 * 1000)
        g.write(P.FIN_RASTER, struct.pack("<I", raster))
    print("ms per frame, with the line %s, without %s" % tuple(" ".join("%.2f" % v for v in ms[k]) for k in (1, 0)), flush=True)
    before = g.u32(P.FIN_RASTER)
    for _ in range(5):
        begin(g, 0.45, 9, long)
    print("after 5 restarts the same raster:", g.u32(P.FIN_RASTER) == before, flush=True)
    while g.race_time() <= 0:
        time.sleep(0.02)
    menu, page = PL.pause(g); shot(g, a, "pause", files)
    g.write(g.race_state() + PL.PAUSE_FLAG, b"\0")
    begin(g, 0.45, 9, long); print("over the line:", over_line(g, 0.45)); time.sleep(2.5); shot(g, a, "result", files)
    begin(g, 0.45, 9, long)
    g.write(P.CH_ACTIVE, struct.pack("<I", 0)); time.sleep(0.2); shot(g, a, "no_challenge", files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build"); ap.add_argument("out")
    ap.add_argument("--tracks", default="0,1,2,3,4,5,6,7")
    ap.add_argument("--places", default="0.12,0.3,0.45,0.6,0.75,0.9")
    ap.add_argument("--back", default="14")
    ap.add_argument("--cls", type=int, default=2)
    ap.add_argument("--size", type=int, default=100)
    ap.add_argument("--fps", default="60")
    ap.add_argument("--things", action="store_true", help="only things(), on the first track")
    ap.add_argument("--drive", action="store_true")
    a = ap.parse_args()
    nums = lambda s: [float(x) for x in s.split(",")]
    tracks = [int(t) for t in a.tracks.split(",")]
    lists = [nums(p) for p in a.places.split("/")]
    places = {t: lists[min(n, len(lists) - 1)] for n, t in enumerate(tracks)}
    os.makedirs(a.out, exist_ok=True)
    exe = os.path.join(T.GAME, "fin_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(a.build, "MHK2-XXL.exe"), exe, a.fps], check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        if a.size != 100:
            K.set_sizes(g, a.size)
        for track in tracks:
            g.write(P.CH_DATA, struct.pack("<I2f", 1, 0.1, 0.05))
            if a.size != 100:                          # only races against others have the sizes
                for i in range(4):
                    g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
                g.write(g.gp + 0x48, struct.pack("<i", 0))
                g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
            g.start_time_trial(a.cls, track, mode=0 if a.size == 100 else 1)
            long, files = length(g), []
            if a.things:
                things(g, a, files)
                sheet(files, os.path.join(a.out, "sheet_things.png"))
                break
            print("track %d: %.0f units, raster %08X" % (track, long, g.u32(P.FIN_RASTER)), flush=True)
            for place in places[track]:
                for back in nums(a.back):
                    begin(g, place, back, long)
                    f = os.path.join(a.out, "%d_%.3f_%g.png" % (track, place, back))
                    g.shot(f); files.append(f)
                if a.drive:
                    print("  %.3f: along %s" % (place, "%+.2f, across %+.2f, speed %.1f, time %.2f" % r if (r := over_line(g, place)) else "NOT OVER"), flush=True)
            sheet(files, os.path.join(a.out, "sheet_%d.png" % track))
            g.write(P.CH_DATA, struct.pack("<I", 0))
            g.page(0); time.sleep(1.5)
    finally:
        g.kill(); T.restore()


if __name__ == "__main__":
    main()
