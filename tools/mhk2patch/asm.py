"""The patcher's assembler: instruction bytes with their listing text, labels, branches."""
import struct


__all__ = ["Asm", "_imm", "_le", "emit_table"]


class Asm:
    """Tiny two-pass emitter: raw instruction bytes plus label-relative branches."""

    def __init__(self, base, known=None):
        self.base = base
        self.known = known or {}    # the labels of a first pass (see later)
        self.buf = bytearray()
        self.labels = {}
        self.fixups = []    # (offset, size, target)
        self.listing = []   # (va, text) - text uses dumpbin's syntax so it can be diffed

    @property
    def here(self):
        return self.base + len(self.buf)

    def label(self, name):
        assert name not in self.labels, name
        self.labels[name] = self.here
        return self.here

    def raw(self, hexbytes, text):
        self.listing.append((self.here, text))
        self.buf += bytes.fromhex(hexbytes)

    def data(self, blob, text):
        self.listing.append((self.here, "; " + text))
        self.buf += blob

    def _branch(self, opcode, size, target, text):
        self.listing.append((self.here, (text, target)))
        self.buf += opcode
        self.fixups.append((len(self.buf), size, target))
        self.buf += b"\0" * size

    def call(self, target):
        self._branch(b"\xE8", 4, target, "call")

    def jmp(self, target):
        self._branch(b"\xE9", 4, target, "jmp")

    def jmp_short(self, target):
        self._branch(b"\xEB", 1, target, "jmp")

    _CC = {"jb": 2, "jae": 3, "je": 4, "jne": 5, "jbe": 6, "ja": 7, "js": 8, "jns": 9, "jp": 0xA, "jl": 0xC, "jge": 0xD, "jle": 0xE, "jg": 0xF}

    def jcc_short(self, cc, target):
        self._branch(bytes([0x70 + self._CC[cc]]), 1, target, cc)

    def jcc_near(self, cc, target):
        self._branch(bytes([0x0F, 0x80 + self._CC[cc]]), 4, target, cc)

    def later(self, label):
        """The address of a label that may only be defined further down: the one of the first
        pass, or the base while there was none (the second pass fills it in)."""
        return self.known.get(label, self.base)

    def resolve(self, target):
        return self.labels[target] if isinstance(target, str) else target

    def finish(self):
        for off, size, target in self.fixups:
            rel = self.resolve(target) - (self.base + off + size)
            if size == 1:
                assert -128 <= rel <= 127, (target, rel)
                struct.pack_into("<b", self.buf, off, rel)
            else:
                struct.pack_into("<i", self.buf, off, rel)
        lines = []
        for va, text in self.listing:
            if isinstance(text, tuple):
                text = "%-11s %08X" % (text[0], self.resolve(text[1]))
            lines.append((va, text))
        return bytes(self.buf), lines


def _le(value):
    """Little-endian dword as spaced hex."""
    return struct.pack("<I", value & 0xFFFFFFFF).hex(" ")


def _imm(value):
    """An immediate the way dumpbin prints it (the listing is diffed against dumpbin)."""
    value &= 0xFFFFFFFF
    if value < 10:
        return "%d" % value
    text = "%X" % value
    return ("0" if text[0] in "ABCDEF" else "") + text + "h"


def emit_table(a, label, table):
    """Put a table of asm2py.py into the code: plain bytes, jumps inside it, calls and jumps out."""
    base = a.label(label)
    for off, hx, text, target in table:
        assert a.here == base + off, (label, hex(off))
        if text.startswith(":"):
            a.label(text[1:])
        elif text.startswith(";"):
            a.data(bytes.fromhex(hx), text[1:].strip())
        elif target is None:
            a.raw(hx, text)
        elif target[0] == "abs":                     # (c2py.py) an address in the table: its bytes and its text
            at = base + target[1]
            b = bytearray.fromhex(hx)
            b[target[2]:target[2] + 4] = at.to_bytes(4, "little")
            a.raw(b.hex(" ").upper(), text % at)
        elif target[0] == "local":
            a.raw(hx, text % (base + target[1]))
        elif text == "call":
            a.call(target[1])
        else:
            a.jmp(target[1])
