"""The exe file: its sections and relocations, and patch_exe, which builds the patched exe."""
import hashlib
import struct

from .consts import *
from .sites import site_patches
from .payload import build_payload


class PE:
    def __init__(self, data):
        self.data = bytearray(data)
        self.pe = struct.unpack_from("<I", self.data, 0x3C)[0]
        assert self.data[self.pe:self.pe + 4] == b"PE\0\0"
        self.nsec = struct.unpack_from("<H", self.data, self.pe + 6)[0]
        self.optsz = struct.unpack_from("<H", self.data, self.pe + 20)[0]
        self.opt = self.pe + 24
        self.sectab = self.opt + self.optsz

    def sections(self):
        for i in range(self.nsec):
            o = self.sectab + 40 * i
            name = bytes(self.data[o:o + 8])
            vsize, rva, rsize, roff = struct.unpack_from("<IIII", self.data, o + 8)
            yield name, rva, vsize, roff, rsize

    def va_to_off(self, va):
        rva = va - IMAGE_BASE
        for name, srva, vsize, roff, rsize in self.sections():
            if srva <= rva < srva + rsize:
                return roff + (rva - srva)
        raise ValueError("VA %08X is not backed by the file" % va)

    def relocated_addresses(self):
        """VAs of all dwords the loader would fix up if the image were rebased."""
        rva, size = struct.unpack_from("<II", self.data, self.opt + 96 + 8 * 5)
        off, end, out = self.va_to_off(IMAGE_BASE + rva), 0, set()
        end = off + size
        while off < end:
            page, block = struct.unpack_from("<II", self.data, off)
            if block < 8:
                break
            for i in range((block - 8) // 2):
                entry = struct.unpack_from("<H", self.data, off + 8 + 2 * i)[0]
                if entry >> 12 == 3:   # IMAGE_REL_BASED_HIGHLOW
                    out.add(IMAGE_BASE + page + (entry & 0xFFF))
            off += block
        return out

    def add_section(self, name, rva, raw_off, size, characteristics, content, size_field=4):
        hdr = self.sectab + 40 * self.nsec
        assert not any(self.data[hdr:hdr + 40]), "no room for another section header"
        assert hdr + 40 <= struct.unpack_from("<I", self.data, self.opt + 60)[0]  # SizeOfHeaders
        assert len(self.data) == raw_off
        assert struct.unpack_from("<I", self.data, self.opt + 56)[0] == rva       # SizeOfImage
        struct.pack_into("<8sIIIIIIHHI", self.data, hdr, name, len(content), rva, size, raw_off,
                         0, 0, 0, 0, characteristics)
        self.nsec += 1
        struct.pack_into("<H", self.data, self.pe + 6, self.nsec)
        struct.pack_into("<I", self.data, self.opt + 56, rva + size)              # SizeOfImage
        old = struct.unpack_from("<I", self.data, self.opt + size_field)[0]
        struct.pack_into("<I", self.data, self.opt + size_field, old + size)      # SizeOfCode / ...InitializedData
        self.data += content.ljust(size, b"\0")


def read_file(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        raise SystemExit("cannot read %s: %s" % (path, e.strerror or e))


def patch_exe(src, factors, pulls, version=None, hsv_all=HSV_ALL, karts=KARTS_STOCK):
    data = read_file(src)
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != ORIGINAL_SIZE or not digest.startswith(ORIGINAL_SHA256):
        if SIGNATURE_PREFIX in data:
            raise SystemExit("%s already contains the 200 cc mod - start from the original exe." % src)
        raise SystemExit("%s is not the expected MHK2-XXL.exe V1.0 (German, build Mar 23 2004).\n"
                         "  this file: %d bytes, sha256 %s\n"
                         "  expected:  %d bytes, sha256 %s...\n"
                         "See 'Other versions of the exe' in the README."
                         % (src, len(data), digest, ORIGINAL_SIZE, ORIGINAL_SHA256))
    pe = PE(data)
    base = IMAGE_BASE + SECTION_RVA
    code, listing, labels = build_payload(base, factors, pulls, version=version, hsv_all=hsv_all, karts=karts)
    patches = site_patches(labels, karts)
    relocs = pe.relocated_addresses()
    for va, orig, new, what in patches:
        # the new bytes hold no absolute addresses, so they must not sit on a relocation
        clash = [r for r in range(va - 3, va + len(orig)) if r in relocs]
        assert not clash, "patch at %08X overlaps relocation %08X" % (va, clash[0])
        off = pe.va_to_off(va)
        found = bytes(pe.data[off:off + len(orig)])
        if found != orig:
            raise SystemExit("unexpected bytes at %08X (%s): %s" % (va, what, found.hex(" ")))
        assert len(new) == len(orig)
        pe.data[off:off + len(new)] = new
    # code | execute | read
    size = section_size(len(code))
    pe.add_section(SECTION_NAME, SECTION_RVA, SECTION_RAW, size, 0x60000020, code)
    if karts != KARTS_STOCK:
        # initialized data | read | write: the planners of --karts builds (labels km_*)
        assert labels["km_planners"] == base + size
        pe.add_section(KART_SECTION, SECTION_RVA + size, SECTION_RAW + size, KART_SECTION_SIZE,
                       0xC0000040, bytes(KART_SECTION_SIZE), size_field=8)
    patch_exe.labels = labels    # for the command line's report (--karts)
    return bytes(pe.data), listing, patches
