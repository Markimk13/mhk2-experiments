"""A small assembler for new routines: ins(a, "mov eax,[ebp+ecx*8+0x1234]; jne. done") writes the bytes and
the listing text the way dumpbin prints them. Only the instructions the payload needs; the patch check compares
every one with dumpbin like the ones written as bytes. An address of eight digits (at(), for what lies behind
the code) always takes four bytes, so both passes have the same length. Jumps: "jne x" is short, "jne. x" near.
"""
import re
import struct

from ..asm import _imm

REG32 = ("eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi")
REG8 = ("al", "cl", "dl", "bl", "ah", "ch", "dh", "bh")
ALU = {"add": 0, "or": 1, "adc": 2, "sbb": 3, "and": 4, "sub": 5, "xor": 6, "cmp": 7}
SHIFTS = {"shl": 4, "shr": 5, "sar": 7}
UNARY = {"not": (0xF7, 2), "neg": (0xF7, 3), "mul": (0xF7, 4), "div": (0xF7, 6), "idiv": (0xF7, 7)}
# x87 with a memory operand: mnemonic -> {size: (opcode, reg field)}
FPU = {"fld": {4: (0xD9, 0)}, "fst": {4: (0xD9, 2)}, "fstp": {4: (0xD9, 3)}, "fistp": {4: (0xDB, 3)}, "fild": {4: (0xDB, 0)},
       "fisub": {4: (0xDA, 4)}, "fidiv": {4: (0xDA, 6), 2: (0xDE, 6)}, "fadd": {4: (0xD8, 0)}, "fmul": {4: (0xD8, 1)}, "fcom": {4: (0xD8, 2)},
       "fcomp": {4: (0xD8, 3)}, "fsub": {4: (0xD8, 4)}, "fsubr": {4: (0xD8, 5)}, "fdiv": {4: (0xD8, 6)}}
PLAIN = {"ret": "C3", "pushad": "60", "popad": "61", "fld1": "D9 E8", "fldz": "D9 EE", "fchs": "D9 E0", "ftst": "D9 E4",
         "cdq": "99", "stc": "F9", "clc": "F8"}
STRINGS = {"rep stosd": ("F3 AB", "rep stos    dword ptr es:[edi]"),
           "rep movsd": ("F3 A5", "rep movs    dword ptr es:[edi],dword ptr [esi]"),
           "rep stosb": ("F3 AA", "rep stos    byte ptr es:[edi]"),
           "repe cmpsb": ("F3 A6", "repe cmps   byte ptr [esi],byte ptr es:[edi]"),
           "fstp st(0)": ("DD D8", "fstp        st(0)"), "fld st(0)": ("D9 C0", "fld         st(0)")}
JUMPS = {"jb": "jb", "jae": "jae", "je": "je", "jne": "jne", "jbe": "jbe", "ja": "ja", "js": "js", "jns": "jns",
         "jl": "jl", "jge": "jge", "jle": "jle", "jg": "jg"}
SIZES = {"byte": 1, "word": 2, "dword": 4}
PTR = {1: "byte", 2: "word", 4: "dword"}
_CACHE = {}


def _s8(value):
    return -0x80 <= value < 0x80


def _num(text):
    value = int(text, 0)
    return value - (1 << 32) if value >= 1 << 31 else value


def _operand(text):
    """("reg", n, size), ("imm", value) or ("mem", size, bytes behind the reg field, text)."""
    text = text.strip().replace("ds:", "")
    if text in REG32:
        return "reg", REG32.index(text), 4
    if text in REG8:
        return "reg", REG8.index(text), 1
    m = re.fullmatch(r"(?:(byte|word|dword) )?\[(.*)\]", text)
    if not m:
        return "imm", _num(text)
    size = SIZES[m[1] or "dword"]
    base = index = None
    scale, disp, wide = 1, 0, False
    for sign, term in re.findall(r"([+-]?)([^+-]+)", m[2]):
        if term in REG32:
            if base is None:
                base = REG32.index(term)
            else:
                index = REG32.index(term)
        elif "*" in term:
            reg, k = term.split("*")
            index, scale = REG32.index(reg), int(k)
        else:
            disp += -int(term, 0) if sign == "-" else int(term, 0)
            wide |= len(term) == 10
    disp &= 0xFFFFFFFF
    signed = disp - (1 << 32) if disp >= 1 << 31 else disp
    if base is None:                            # an absolute address
        assert index is None
        return "mem", size, lambda reg: bytes([reg << 3 | 5]) + struct.pack("<I", disp), "%s ptr ds:[%08Xh]" % (PTR[size], disp)
    mod = 2 if wide else 0 if not disp and base != 5 else 1 if _s8(signed) else 2
    tail = b"" if not mod else struct.pack("<b", signed) if mod == 1 else struct.pack("<I", disp)
    name = REG32[base]
    if index is not None:
        assert index != 4
        name += "+" + REG32[index] + ("*%d" % scale if scale > 1 else "")
        sib = bytes([(0, 1, 0, 2, 0, 0, 0, 3)[scale - 1] << 6 | index << 3 | base])
    else:
        sib = b"\x24" if base == 4 else b""
    if mod == 1:
        name += "-" + _imm(-signed) if signed < 0 else "+" + _imm(signed)
    elif mod == 2:
        name += "+%08Xh" % disp
    rm = 4 if sib else base
    return "mem", size, lambda reg: bytes([mod << 6 | reg << 3 | rm]) + sib + tail, "%s ptr [%s]" % (PTR[size], name)


def _rm(op):
    """The ModRM part of a register or memory operand, and its text."""
    if op[0] == "reg":
        return (lambda reg: bytes([0xC0 | reg << 3 | op[1]])), (REG32 if op[2] == 4 else REG8)[op[1]]
    return op[2], op[3]


def _size(op):
    return op[2] if op[0] == "reg" else op[1]


def encode(text):
    """(bytes, the text as dumpbin prints it) of one instruction."""
    if text in STRINGS:
        return bytes.fromhex(STRINGS[text][0]), STRINGS[text][1]
    mnem, _, rest = text.partition(" ")
    if mnem == "ret" and rest:
        return b"\xC2" + struct.pack("<H", int(rest, 0)), "ret         " + _imm(int(rest, 0))
    if mnem in PLAIN and not rest:
        return bytes.fromhex(PLAIN[mnem]), mnem
    ops = [_operand(t) for t in rest.split(",")]
    dst, src = ops[0], ops[1] if len(ops) > 1 else None
    show = lambda *names: "%-11s %s" % (mnem, ",".join(names))
    if mnem in FPU:
        op, field = FPU[mnem][dst[1]]
        return bytes([op]) + dst[2](field), show(dst[3])
    if mnem in ("push", "pop"):
        if dst[0] == "imm":
            if _s8(dst[1]):
                return b"\x6A" + struct.pack("<b", dst[1]), show(_imm(dst[1]))
            return b"\x68" + struct.pack("<i", dst[1]), show(_imm(dst[1]))
        if dst[0] == "reg":
            return bytes([(0x50 if mnem == "push" else 0x58) + dst[1]]), show(REG32[dst[1]])
        assert mnem == "push"
        return b"\xFF" + dst[2](6), show(dst[3])
    if mnem in ("inc", "dec"):
        if dst[0] == "reg" and dst[2] == 4:
            return bytes([(0x40 if mnem == "inc" else 0x48) + dst[1]]), show(REG32[dst[1]])
        rm, name = _rm(dst)
        return bytes([0xFF if _size(dst) == 4 else 0xFE]) + rm(mnem == "dec"), show(name)
    if mnem in UNARY:
        op, field = UNARY[mnem]
        rm, name = _rm(dst)
        return bytes([op]) + rm(field), show("eax," + name if mnem in ("div", "idiv", "mul") else name)
    if mnem in ("movzx", "movsx"):
        rm, name = _rm(src)
        op = (0xB6 if mnem == "movzx" else 0xBE) + (_size(src) == 2)
        return bytes([0x0F, op]) + rm(dst[1]), show(REG32[dst[1]], name)
    if mnem == "lea":
        return b"\x8D" + src[2](dst[1]), show(REG32[dst[1]], src[3][len("dword ptr "):])
    if mnem == "imul":
        rm, name = _rm(src)
        if len(ops) == 2:
            return b"\x0F\xAF" + rm(dst[1]), show(REG32[dst[1]], name)
        k = ops[2][1]
        return (b"\x6B" + rm(dst[1]) + struct.pack("<b", k) if _s8(k) else b"\x69" + rm(dst[1]) + struct.pack("<i", k),
                show(REG32[dst[1]], name, _imm(k)))
    if mnem in SHIFTS:
        rm, name = _rm(dst)
        if src[0] != "imm":
            if src != _operand("cl"):
                raise ValueError("shift by %r" % (src,))
            return b"\xD3" + rm(SHIFTS[mnem]), show(name, "cl")
        return b"\xC1" + rm(SHIFTS[mnem]) + bytes([src[1]]), show(name, _imm(src[1]))
    rm, name = _rm(dst)
    wide = _size(dst) != 1
    pre = b"\x66" if _size(dst) == 2 else b""
    if src[0] == "imm":
        value = src[1]
        shown = _imm(value & (0xFF if not wide else 0xFFFFFFFF))
        full = struct.pack("<I", value & 0xFFFFFFFF)[:4 if _size(dst) == 4 else 2 if wide else 1]
        if mnem == "mov":
            if dst[0] == "reg":
                return bytes([(0xB8 if wide else 0xB0) + dst[1]]) + full, show(name, shown)
            return pre + bytes([0xC7 if wide else 0xC6]) + rm(0) + full, show(name, shown)
        if mnem == "test":
            return bytes([0xF7 if wide else 0xF6]) + rm(0) + full, show(name, shown)
        field = ALU[mnem]
        if not wide:
            return b"\x80" + rm(field) + full, show(name, shown)
        if _s8(value):
            return pre + b"\x83" + rm(field) + struct.pack("<b", value), show(name, shown)
        return pre + b"\x81" + rm(field) + full, show(name, shown)
    if dst[0] == "reg":                         # reg <- reg / mem
        srm, sname = _rm(src)
        wide = dst[2] == 4
        assert _size(src) == dst[2]
        op = 0x8B if mnem == "mov" else 0x85 if mnem == "test" else ALU[mnem] << 3 | 3
        if mnem == "test":
            return bytes([op - (not wide)]) + bytes([0xC0 | src[1] << 3 | dst[1]]), show(name, sname)
        return bytes([op - (not wide)]) + srm(dst[1]), show(name, sname)
    op = 0x89 if mnem == "mov" else ALU[mnem] << 3 | 1     # mem <- reg (a word: the low half)
    sname = (REG32 if src[2] == 4 else REG8)[src[1]]
    if _size(dst) == 2:
        sname = sname[1:]
    return pre + bytes([op - (not wide)]) + rm(src[1]), show(name, sname)


def at(a, target, off=0):
    """The displacement of an address (a label or a number) from tune_T, for [ebp+...]."""
    from .common import tdisp                   # (common.py uses this module too)
    return "0x%08X" % (tdisp(a, target) + off & 0xFFFFFFFF)


def ins(a, *lines):
    """Write the instructions, separated by ";" or as several texts; "name:" is a label, "call name" and the
    jumps take a label or an address."""
    for text in lines:
        for line in text.split(";"):
            line = line.strip()
            if not line:
                continue
            if line.endswith(":"):
                a.label(line[:-1])
                continue
            mnem, _, rest = line.partition(" ")
            near = mnem.endswith(".")
            if mnem in ("call", "jmp", "jmp.") and "[" not in rest and rest not in REG32 or mnem.rstrip(".") in JUMPS:
                target = int(rest, 0) if rest[0].isdigit() else rest
                if mnem == "call":
                    a.call(target)
                elif mnem.rstrip(".") == "jmp":
                    (a.jmp if near else a.jmp_short)(target)
                else:
                    (a.jcc_near if near else a.jcc_short)(mnem.rstrip("."), target)
                continue
            if line not in _CACHE:
                _CACHE[line] = encode(line)
            blob, shown = _CACHE[line]
            a.raw(blob.hex(" "), shown)
