"""Print dwords (vtables, tables) at a virtual address of the original exe.

usage: vtab.py <va hex> [count]
"""
import os
import struct
import sys

sys.path.insert(0, os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools"))
import paths


def reader():
    exe = open(paths.original_exe(), "rb").read()
    pe = struct.unpack_from("<I", exe, 0x3C)[0]
    n = struct.unpack_from("<H", exe, pe + 6)[0]
    opt = struct.unpack_from("<H", exe, pe + 20)[0]
    base = struct.unpack_from("<I", exe, pe + 24 + 28)[0]
    secs = []
    for i in range(n):
        o = pe + 24 + opt + 40 * i
        vsize, va, rsize, raw = struct.unpack_from("<IIII", exe, o + 8)
        secs.append((base + va, max(vsize, rsize), raw))

    def at(va, size):
        for v, s, r in secs:
            if v <= va < v + s:
                return exe[va - v + r: va - v + r + size]
        raise ValueError("%X not in the exe" % va)
    return at


if __name__ == "__main__":
    va = int(sys.argv[1], 16)
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    at = reader()
    for i, x in enumerate(struct.unpack("<%dI" % count, at(va, 4 * count))):
        print("+%02Xh  %08X" % (4 * i, x))
