"""The code of the track variants (track_mod.c) in this process, without the game: compiled as a library for Python on the first use.

model(data, shape, kind) changes a RenderWare file, settings(text, shape, objects) a text file, as the game's hook does. shape: Shape(...) or the
text of a track file. Used by tests and by the editor's check.
usage: track_host.py check [NN ...]      every file of the tracks (work/all) through every kind of variant, against rwmesh.py
"""
import ctypes as ct
import math
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rwmesh                                       # noqa: E402

OUT = os.path.join(HERE, "..", "builds", "track_host")
SRC = os.path.join(HERE, "track_mod.c")
ALL = os.path.join(HERE, "..", "work", "all", "data", "mk2")
EXTRA = r'''
#define HOST
#include <stdlib.h>
#include <string.h>
#include "%s"
/* as the game's heap at its worst: full of old bytes; a write behind a block counts in h_faults */
static int faults;
void *host_alloc(u32 n) { u8 *p = malloc(n + 48); *(u32 *)p = n; memset(p + 16, 0xCD, n + 32); return p + 16; }
void host_free(void *q) { u8 *p = (u8 *)q - 16; int i; if (!q) return; for (i = 0; i < 32; i++) faults += p[16 + *(u32 *)p + i] != 0xCD; free(p); }
#define API __declspec(dllexport)
API int h_faults(void) { return faults; }
API u32 h_size(void) { return sizeof(Shape); }
static void make(Shape *s, int level, int rev, int mir, float k, const char *text, int n) {
    memset(s, 0, sizeof *s); s->level = level, s->reverse = rev, s->mirror = mir, s->k = k;
    if (text) s->text = text, s->end = text + n, parse(s); else if (rev) other_way_ramps(s);
}
API u32 h_model(int level, int rev, int mir, float k, const char *text, int n, const u8 *in, u32 size, u8 *out, int kind) {
    Shape s; make(&s, level, rev, mir, k, text, n); return model(&s, in, size, out, kind);
}
API int h_settings(int level, int rev, int mir, float k, const char *text, int n, const char *in, int size, char *out, int room, int objects) {
    Shape s; make(&s, level, rev, mir, k, text, n); return settings(&s, in, size, out, room, objects);
}
API void h_point(int level, int rev, int mir, float k, const char *text, int n, float *p) { Shape s; make(&s, level, rev, mir, k, text, n); point(&s, p); }
API int h_level(const char *text, int n) { return file_level(text, text + n); }
API u32 h_hash(const char *name) { return hash(name); }
'''


def build():
    dll = os.path.join(OUT, "track_host.dll")
    if not os.path.exists(dll) or os.path.getmtime(dll) < max(os.path.getmtime(SRC), os.path.getmtime(__file__)):
        import paths
        ml = paths.msvc_tool("ml.exe")
        if not ml:
            raise SystemExit("needs Visual Studio with the C++ tools")
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "track_host.c"), "w") as f:
            f.write(EXTRA % SRC.replace("\\", "/"))
        vc = os.path.join(ml[:ml.upper().index("\\VC\\") + 4], "Auxiliary", "Build", "vcvars64.bat")
        bat = os.path.join(OUT, "build.bat")
        with open(bat, "w") as f:
            f.write('@echo off\ncall "%s" >nul\ncd /d "%%~dp0"\ncl /nologo /O2 /LD /W2 track_host.c /Fe:track_host.dll\n' % vc)
        r = subprocess.run(["cmd", "/c", bat], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)
    return ct.CDLL(dll)


class Shape:
    def __init__(s, level=1, reverse=0, mirror=0, height=100, text=None):
        s.text = text.encode("cp1252") if text is not None else None
        s.args = (level, int(reverse), int(mirror), ct.c_float(height / 100), s.text, len(s.text or b""))


LIB = None


def lib():
    global LIB
    LIB = LIB or build()
    return LIB


def model(data, shape, kind=0):
    out = ct.create_string_buffer(len(data) + len(data) // 8 + 65536)
    n = lib().h_model(*shape.args, data, len(data), out, kind)
    return out.raw[:n]


def settings(data, shape, objects=True):
    room = 2 * len(data) + 65536 + 16 * len(shape.text or b"")
    out = ct.create_string_buffer(room)
    n = lib().h_settings(*shape.args, data, len(data), out, room, int(objects))
    return out.raw[:n]


def point(shape, p):
    a = (ct.c_float * 3)(*p)
    lib().h_point(*shape.args, a)
    return tuple(a)


def kind_of(name):
    return 1 if name.startswith(("skydome", "star_pos")) else 2 if name.startswith("camera") else 4 if name.startswith(("collision_drop", "collision_border")) else 0


def sizes_ok(d, off, end):
    """every chunk fills its parent exactly"""
    while off < end:
        if off + 12 > end:
            return False
        t, s, _ = struct.unpack_from("<III", d, off)
        if off + 12 + s > end:
            return False
        if t in (0x0B, 0x0A, 0x09, 0x10, 0x1A, 0x0F, 0x14, 0x03) and not sizes_ok(d, off + 12, off + 12 + s):
            return False
        off += 12 + s
    return True


def strips(d):
    """the triangles of every bin mesh, in order of their chunks: set of (corner numbers turned so that the smallest is first)"""
    out = []
    def walk(off, end):
        for t, s, v, b in rwmesh.chunks(d, off, end):
            if t == 0x50E:
                fl, n, total = struct.unpack_from("<3I", d, b)
                p, tri, cnt = b + 12, set(), 0
                for _ in range(n):
                    k, m = struct.unpack_from("<2I", d, p)
                    ix = struct.unpack_from("<%dI" % k, d, p + 8)
                    p += 8 + 4 * k
                    cnt += k
                    for i in range(0, k - 2, 1 if fl & 1 else 3):
                        a, b2, c = ix[i:i + 3]
                        if fl & 1 and i & 1:
                            a, b2 = b2, a
                        if len({a, b2, c}) == 3:
                            j = (a, b2, c).index(min(a, b2, c))
                            tri.add((m,) + ((a, b2, c) * 2)[j:j + 3])
                assert cnt == total, "indices"
                out.append(tri)
            elif t in rwmesh.CONTAINERS:
                walk(b, b + s)
    walk(0, len(d))
    return out


def tree_ok(d):
    """every triangle lies inside the borders on its way through the sector's tree and in the sector's box"""
    bad = n = 0
    def walk(off, end):
        nonlocal bad, n
        for t, s, v, b in rwmesh.chunks(d, off, end):
            if t == 9:
                sub = list(rwmesh.chunks(d, b, b + s))
                p, sz = sub[0][3], sub[0][1]
                _, nt, nv = struct.unpack_from("<3I", d, p)
                mn, mx = struct.unpack_from("<3f", d, p + 12), struct.unpack_from("<3f", d, p + 24)
                V = [struct.unpack_from("<3f", d, p + 44 + 12 * i) for i in range(nv)]
                T = [struct.unpack_from("<3H", d, p + sz - 8 * nt + 8 * i) for i in range(nt)]
                bad += sum(any(q[k] < mn[k] - .01 or q[k] > mx[k] + .01 for k in range(3)) for q in V)
                for t2, s2, v2, b2 in rwmesh.chunks(d, sub[1][3], sub[1][3] + sub[1][1]):
                    if t2 == 0x11D:
                        cnt, ns = struct.unpack_from("<2I", d, b2 + 56)
                        mp = struct.unpack_from("<%dH" % cnt, d, b2 + 64 + 16 * ns)
                        runs = []                                   # the leaves from left to right: one run of the list

                        def leaf(i):
                            for h in (0, 1):
                                ty, c, ix, val = struct.unpack_from("<BBHf", d, b2 + 64 + 16 * i + 8 * h)
                                leaf(ix) if c == 255 else runs.append((ix, c))
                        if ns:
                            leaf(0)
                            bad += sum(a + c != (runs + [(cnt, 0)])[j + 1][0] for j, (a, c) in enumerate(runs)) + (sorted(mp) != list(range(cnt)))
                        st = [(0, [])]
                        while st:
                            i, lim = st.pop()
                            for h in (0, 1):
                                ty, c, ix, val = struct.unpack_from("<BBHf", d, b2 + 64 + 16 * i + 8 * h)
                                l2 = lim + [((ty & 12) // 4, h, val)]
                                if c == 255:
                                    st.append((ix, l2))
                                else:
                                    for k in range(ix, ix + c):
                                        n += 1
                                        for ax, hh, va in l2:
                                            for q in T[mp[k]]:
                                                bad += (V[q][ax] > va + .01) if not hh else (V[q][ax] < va - .01)
            if t in (0x0B, 0x0A):
                walk(b, b + s)
    walk(0, len(d))
    return bad, n


def check(levels):
    bad = 0
    files = [(n, f) for n in levels for f in sorted(os.listdir(os.path.join(ALL, "level%02d" % n, "objects"))) if f.endswith((".bsp", ".dff", ".spl", ".anm")) and f != "level_old.bsp"]
    hills = "mhk2 track 1\ntrack %d\nmirror\nheight 150\nhill 0 0 300 25\nhill 100 -50 120 -10\n"
    for n, f in files:
        d = open(os.path.join(ALL, "level%02d" % n, "objects", f), "rb").read()
        same = model(d, Shape(n), kind_of(f))
        big = f == "level.bsp"
        skin = b"\x16\x01\x00\x00" in d and "collision" not in f
        for name, sh in (("height 200", Shape(n, height=200)), ("mirrored", Shape(n, mirror=1)), ("hills", Shape(n, text=hills % n))):
            k = kind_of(f)
            o = model(d, sh, k)
            err = []
            if not sizes_ok(o, 0, len(o)):
                err.append("chunk sizes")
            if f.endswith((".bsp", ".dff")) and not k and not (f.endswith(".dff") and skin):
                A = [t for _, g in rwmesh.load(os.path.join(ALL, "level%02d" % n, "objects", f)) for t in g] if name == "height 200" else A0
                A0 = A
                B = [t for _, g in (rwmesh.bsp_triangles(o)[0] if f.endswith(".bsp") else rwmesh.dff_triangles(o)) for t in g]
                if len(A) != len(B):
                    err.append("triangles %d, %d" % (len(A), len(B)))
                else:
                    key = lambda tri: tuple(sorted((round(p[0], 1), round(p[1], 1), round(p[2], 1)) for p in tri[:3]))
                    flip = name != "height 200"
                    step = max(1, len(A) // 4000)
                    if not (flip and big):                 # (the mirrored world has its sectors in another order)
                        for a, b in zip(A[::step], B[::step]):
                            w = sorted(point(sh, p) for p in a[:3])
                            if max(math.dist(x, y) for x, y in zip(w, sorted(b[:3]))) > 0.02:
                                err.append("a triangle is elsewhere: %s %s" % (w, b))
                                break
                    else:
                        import collections
                        ca = collections.Counter(tuple(sorted(tuple(round(c) for c in point(sh, p)) for p in a[:3])) for a in A)
                        cb = collections.Counter(tuple(sorted(tuple(round(c) for c in p) for p in b[:3])) for b in B)
                        if sum((ca - cb).values()) > len(A) * 0.002:
                            err.append("%d triangles are elsewhere" % sum((ca - cb).values()))
                if name == "mirrored":
                    s0, s1 = strips(same), strips(o)
                    turned = lambda S: sorted(sorted((m, a, c, b) for m, a, b, c in t) for t in S)
                    if sorted(sorted(t) for t in s1) != turned(s0):
                        err.append("the meshes are not turned round")
            if big:
                w, cnt = tree_ok(o)
                if w:
                    err.append("%d points outside their boxes (of %d triangles)" % (w, cnt))
            # (the normals are made one unit long again: a byte may differ by one)
            if len(same) != len(d) or big and sum(x != y and abs((x + 128 & 255) - (y + 128 & 255)) > 1 for x, y in zip(same, d)):
                err.append("unchanged shape changes the file")
            if err:
                bad += 1
                print("FAIL level%02d %s, %s: %s" % (n, f, name, "; ".join(err)[:300]))
    print("%d files, %d faults" % (len(files), bad))
    return bad


if __name__ == "__main__":
    sys.exit(bool(check([int(x) for x in sys.argv[2:]] or range(1, 9))))
