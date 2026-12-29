"""A recorder of items inside a test build, and what the item tests need around it (sandbox only).

The build gets stubs in the slack of .mod200 (or, when that is too small, of the game's small code section _rwcseg) that write one record per item a kart fires
(pu_create) and per hit of an item (pu_hit, all five kinds) into a ring behind .mod200d (the last
section and the image get 4000h more bytes). So a test sees every event of every kart, also those
between two of its own reads. Nothing of the game's or the patch's behaviour changes.

    exe = build(<MHK2-XXL.exe>, <out exe>, fps)      prep_class5's test build plus the recorder
    log = Log(g); log.take()                         the new records since the last call

With build(..., draws=True) also each item a kart gets from a box ("draw", prev: the item it held, -1 none) and each
one it uses ("use"); elem is the car then.

A record: what ("create" / "hit"), kind, the race clock t, elem, car, where both are, the car's
velocity, size (Wurfloch: its size), variant (0 "Normal"), factor (3.0: any other variant, else 1.0), owner, birth, anim (the car's animation
before the hit: 20 = it is being set back).
"""
import os
import struct
import subprocess
import sys

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "..", "..", "tools"))
import patch_200cc as P

BASE = 0x400000
GROW = 0x4000
CODE = 0x300                             # room for the stubs
N = 255                                  # records (a ring: the counter counts on)
REC = 0x40
REGS = {"eax": 0, "ecx": 1, "edx": 2, "ebx": 3, "esp": 4, "ebp": 5, "esi": 6, "edi": 7}


def sections(d):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    n = struct.unpack_from("<H", d, pe + 6)[0]
    at = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    out = {}
    for i in range(n):
        o = at + 40 * i
        vs, va, rs, ro = struct.unpack_from("<4I", d, o + 8)
        out[bytes(d[o:o + 8]).rstrip(b"\0").decode()] = (o, vs, va, rs, ro)
    return pe, out


def log_va(d):
    """Where the ring is: behind the last section of the patch's build."""
    _, s = sections(d)
    _, vs, va, _, _ = s[".mod200d"]
    return BASE + va + P.KART_SECTION_SIZE


def add(d, draws=False):
    pe, s = sections(d)
    o, vs, va, rs, ro = s[".mod200d"]
    ring = log_va(d)
    struct.pack_into("<I", d, o + 8, P.KART_SECTION_SIZE + GROW)
    struct.pack_into("<I", d, pe + 24 + 56, va + P.KART_SECTION_SIZE + GROW)
    name = ".mod200"
    _, cvs, cva, crs, cro = s[name]
    at = (cvs + 15) & ~15                          # the slack of the code section
    if crs - at < CODE:
        name = "_rwcseg"
        _, cvs, cva, crs, cro = s[name]
        at = (cvs + 15) & ~15
    code = bytearray()
    org = BASE + cva + at

    def rel(op, target):
        return bytes([op]) + struct.pack("<i", target - (org + len(code) + 5))

    # rec: ecx = the element, edx = the car, esi = kind | what << 8; inside pushad
    rec = org
    code += bytes.fromhex("8B 82 9C 02 00 00 C1 E0 10 09 C6")                 # mov eax,[edx+29Ch] ; shl eax,10h ; or esi,eax
    code += bytes.fromhex("A1") + struct.pack("<I", ring)                     # mov eax,[n]
    code += bytes.fromhex("FF 05") + struct.pack("<I", ring)                  # inc [n]
    code += bytes.fromhex("53 57 89 D3 31 D2 BF") + struct.pack("<I", N)      # push ebx,edi ; mov ebx,edx ; xor edx,edx ; mov edi,N
    code += bytes.fromhex("F7 F7 C1 E2 06 8D BA") + struct.pack("<I", ring + REC)   # div edi ; shl edx,6 ; lea edi,[edx+ring+40h]
    code += bytes.fromhex("89 37 A1") + struct.pack("<I", P.CAR_MANAGER)       # mov [edi],esi ; mov eax,[CarManager]
    code += bytes.fromhex("8B 40 20 89 47 04 89 4F 08 89 5F 0C")              # clock, elem, car
    for off in range(3):
        code += bytes([0x8B, 0x41, 0x10 + 4 * off, 0x89, 0x47, 0x10 + 4 * off])
        code += bytes([0x8B, 0x43, 0x10 + 4 * off, 0x89, 0x47, 0x1C + 4 * off])
        code += bytes([0x8B, 0x83]) + struct.pack("<I", P.CAR_VELOCITY + 4 * off) + bytes([0x89, 0x47, 0x28 + 4 * off])
    for kind, off in P.ITEM_FACTOR.items():        # the factor, the owner, the birth behind the old size
        blk = b"".join(bytes([0x8B, 0x81]) + struct.pack("<I", off + 4 * k) + bytes([0x89, 0x47, 0x34 + 4 * k])
                       for k in range(3))
        if kind == P.PU_HOLE:                      # its size in place of the velocity's y
            blk += bytes([0x8B, 0x41, P.HOLE_SIZE, 0x89, 0x47, 0x2C])
        code += bytes.fromhex("89 F0 3C") + bytes([kind, 0x75, len(blk)]) + blk     # mov eax,esi ; cmp al,kind ; jne
    code += bytes.fromhex("5F 5B C3")

    def jump(va_, new, op):
        f = va_ - BASE
        assert d[f] == op, (hex(va_), bytes(d[f:f + 5]).hex())
        old = va_ + 5 + struct.unpack_from("<i", d, f + 1)[0]
        struct.pack_into("<i", d, f + 1, new - (va_ + 5))
        return old

    for va_, _, kind, orig, obj, car in P.PU_HIT_SITES:
        new = org + len(code)
        old = jump(va_, new, 0xE9)
        code += bytes([0x60, 0x8B, 0xC8 + REGS[obj]]) if obj != "ecx" else bytes([0x60])   # before edx/esi change
        reg, op, off = car[:3], car[3], int(car[4:], 16)
        if len(orig) > 1:                          # the stub runs before the site's own "add edi,2Ch"
            off = 0
        code += bytes([0x8D if op == "-" else 0x8B, 0x50 + REGS[reg], (-off if op == "-" else off) & 0xFF])
        code += b"\xBE" + struct.pack("<I", kind | 0x100)
        code += rel(0xE8, rec)
        code += b"\x61"
        code += rel(0xE9, old)
    for va_, kind in P.PU_CREATE_CALLS:
        new = org + len(code)
        old = jump(va_, new, 0xE8)
        code += bytes.fromhex("FF 74 24 0C") * 3
        code += rel(0xE8, old)
        code += bytes.fromhex("85 C0 74") + bytes([2 + 2 + 2 + 5 + 5 + 1 - 1])        # test eax,eax ; jz end
        code += bytes.fromhex("60 8B C8 8B D6 BE") + struct.pack("<I", kind)
        code += rel(0xE8, rec)
        code += b"\x61"
        code += bytes.fromhex("C2 0C 00")
    if draws:                                      # the item is drawn (item_got: ecx = the car), used (item_act: ecx = the car, [esp+4])
        new = org + len(code)
        old = jump(P.ITEM_DRAW_STORE, new, 0xE8)
        code += bytes.fromhex("8B 91 70 02 00 00 42 52")                      # mov edx,[ecx+270h] ; inc edx ; push edx
        code += rel(0xE8, old)
        code += bytes.fromhex("5A 60 89 D6 C1 E6 04 83 CE 02 C1 E6 08 0B B1 70 02 00 00 89 CA")   # pop edx ; pushad ; esi = item | (2 | prev + 1 << 4) << 8
        code += rel(0xE8, rec)
        code += bytes.fromhex("61 C3")
        new = org + len(code)
        old = jump(P.ITEM_ACTIVATE, new, 0xE9)
        code += bytes.fromhex("60 8B 74 24 24 81 CE 00 03 00 00 89 CA")       # pushad ; mov esi,[esp+24h] ; or esi,300h ; mov edx,ecx
        code += rel(0xE8, rec)
        code += b"\x61"
        code += rel(0xE9, old)
    assert at + len(code) <= crs, "no room behind %s: %d > %d" % (name, at + len(code), crs)
    f = cro + at
    assert not any(d[f:f + len(code)]), "the slack of %s is used" % name
    d[f:f + len(code)] = code
    assert len(code) <= CODE
    struct.pack_into("<I", d, s[name][0] + 8, at + len(code))
    return ring


def build(src, out, fps=60, draws=False):
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), src, out, str(fps)],
                   check=True, stdout=subprocess.DEVNULL)
    d = bytearray(open(out, "rb").read())
    add(d, draws)
    open(out, "wb").write(d)
    return out


class Log:
    def __init__(self, g):
        self.g = g
        self.ring = log_va(open(g.exe, "rb").read())      # (the section's address did not move)
        self.n = g.u32(self.ring)
        self.lost = 0

    def take(self):
        n = self.g.u32(self.ring)
        if n == self.n:
            return []
        first = max(self.n, n - N + 8)
        self.lost += first - self.n
        raw = self.g.read(self.ring + REC, N * REC)
        out = []
        for k in range(first, n):
            v = struct.unpack_from("<IfII3f3f3fIIf", raw, REC * (k % N))
            kind, what = v[0] & 0xFF, v[0] >> 8 & 0xFF
            out.append(dict(what=("create", "hit", "draw", "use")[what & 15], prev=(what >> 4) - 1, kind=kind, t=v[1], elem=v[2], car=v[3],
                            at=v[4:7], cat=v[7:10], v=(v[10], 0.0 if kind == P.PU_HOLE else v[11], v[12]),
                            size=v[11] if kind == P.PU_HOLE else None, variant=v[13], factor=3.0 if v[13] else 1.0, owner=v[14], birth=v[15], anim=v[0] >> 16))
        self.n = n
        return out
