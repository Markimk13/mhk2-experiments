"""Issue #32: the contact flags of every triangle of the track (4 bits: the face, then the three edges) as the
running game computed them, against bsp_edge_flags.py's copy of the rules (sandbox; no keys, no focus).

usage (from .claude/sandbox): py tools/edge_flags_live.py <build dir> <track index 0..7> [--save <file.json>]
--save writes {"x y z x y z x y z" (two decimals): flags}. Triangles that the patch removed (hide_faces) have no
area in the game and are left out.
"""
import collections, ctypes, json, os, struct, subprocess, sys
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import bsp_edge_flags as B
import kart_size_test as K
G, T = K.G, K.T
FLAGS_AT = 0x5D4360                     # the offset of the sector's pointer to its flags (0x4D1C10)


def memory(g):
    """The game's private memory: [(address, bytes)]"""
    k32 = ctypes.windll.kernel32
    k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(K.MBI), ctypes.c_size_t]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    addr, mbi, out = 0x10000, K.MBI(), []
    while addr < 0x7FFF0000 and k32.VirtualQueryEx(g.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        base, rs = mbi.BaseAddress or 0, mbi.RegionSize
        if mbi.State == 0x1000 and mbi.Type == 0x20000 and mbi.Protect in (0x04, 0x40):
            try:
                out.append((base, g.read(base, rs)))
            except OSError:
                pass
        addr = base + rs
    return out


def live(g):
    """[(corner, corner, corner, flags)] of the loaded level"""
    off, mem, heads = g.u32(FLAGS_AT), memory(g), []
    for base, d in mem:
        for at, (p, size) in zip(range(base, base + len(d) - 7, 8), struct.iter_unpack("<II", d[:len(d) // 8 * 8])):
            if p == at + 8 and 12 <= size < 0x10000 and size % 4 == 0:
                heads.append((at, size))
    want = {at: size for at, size in heads}
    out = []
    for base, d in mem:
        for k, (p,) in enumerate(struct.iter_unpack("<I", d[:len(d) // 4 * 4])):
            if p not in want:
                continue
            s = base + 4 * k - off
            try:
                kind, poly, vert = struct.unpack("<iII", g.read(s, 12))
                n = struct.unpack("<H", g.read(s + 0x84, 2))[0]
                faces = list(struct.iter_unpack("<4H", g.read(poly, 8 * n)))
                V = list(struct.iter_unpack("<3f", g.read(vert, 12 * (1 + max((max(f[:3]) for f in faces), default=0)))))
            except (OSError, struct.error):
                continue
            if kind >= 0 or 4 * ((n >> 3) + 1) + 8 != want[p] or not n:
                continue
            bits = struct.unpack("<%dI" % ((n >> 3) + 1), g.read(p + 8, 4 * ((n >> 3) + 1)))
            for i, (a, b, c, _) in enumerate(faces):
                out.append((V[a], V[b], V[c], bits[i >> 3] >> (4 * (i & 7)) & 15))
    return out


def key(t):
    return " ".join("%.2f" % (x + 0.0) for p in t[:3] for x in p)


def main():
    build, track = sys.argv[1], int(sys.argv[2])
    exe = os.path.join(T.GAME, "flags_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        g.start_time_trial(2, track, mode=0)
        L = {key(t): t[3] for t in live(g)}
    finally:
        g.kill()
        T.restore()
    if "--save" in sys.argv:
        json.dump(L, open(sys.argv[sys.argv.index("--save") + 1], "w"))
    lv = "%02d" % (track + 1)
    tris = B.tri_list(os.path.join(TOOLS, "..", "work", "l" + lv, "data", "mk2", "level" + lv, "objects", "level.bsp"))
    F, N = B.build(tris)
    n, same, diff, up = 0, 0, collections.Counter(), collections.Counter()
    for t, f, nn in zip(tris, F, N):
        q = L.get(key(t))
        if q is None or nn is None:
            continue
        n += 1
        same += q == f
        if q != f:
            diff["face on in the copy, off in the game" if f & 1 > q & 1 else "face off in the copy only" if q & 1 > f & 1 else "edges"] += 1
        if abs(nn[1]) > 0.7:
            up[("road side" if nn[1] > 0 else "underside") + (", face off" if not q & 1 else ", face on")] += 1
    print("track %s: %d triangles in the game, %d of them in level.bsp; flags equal %d, different %s; flat ones: %s" % (
        lv, len(L), n, same, dict(diff), dict(up)))


if __name__ == "__main__":
    main()
