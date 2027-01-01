r"""Compile a C source of new patcher code and print it as a Python table for the patcher, as asm2py.py does for MASM.

usage: c2py.py <source.c> <NAME> <file.py> <entry function> [<entry function> ...]

The patcher stays pure Python: it carries the generated table. cl.exe makes 32-bit code without run-time library; link.exe puts code and constants
into one section, once at each of two addresses; what differs between the two are the absolute addresses. Functions of the game are called as
X_<hex address>, routines of the patch as L_<label>; both are bound to made-up places for the link and become calls that emit_table
fills in. The listing text is dumpbin's. The table: (offset, hex bytes, listing text, target), target None (plain), ("local", offset), ("ext",
address or label), ("abs", offset: where in the table the absolute address points to, position of the 4 bytes in the instruction).
Each entry function becomes a label of its name.
"""
import os
import re
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths                                        # noqa: E402

LINE = re.compile(r"^  ([0-9A-F]{8}): ((?:[0-9A-F]{2} )+)\s*(.*)$")
CONT = re.compile(r"^\s{12}((?:[0-9A-F]{2} ?)+)\s*$")
BASES = 0x10000000, 0x11000000
LABEL_AT = 0x00700000


def run(*cmd, cwd):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    return r.stdout


def image(path):
    """-> code section (bytes), its address in memory"""
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    n, opt = struct.unpack_from("<H", d, pe + 6)[0], struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]
    secs = [struct.unpack_from("<8s4I", d, pe + 24 + opt + 40 * i) for i in range(n)]
    secs = [s for s in secs if s[0].rstrip(b"\0") not in (b".reloc",)]
    assert len(secs) == 1, ("one section expected", secs)
    _, vsize, rva, size, ptr = secs[0]
    return d[ptr:ptr + min(vsize, size)].ljust(vsize, b"\0"), base + rva


def main():
    src, name, target = os.path.abspath(sys.argv[1]), sys.argv[2], os.path.abspath(sys.argv[3])
    entries = sys.argv[4:]
    work = os.path.join(paths.ROOT if hasattr(paths, "ROOT") else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), "builds", "c2py")
    os.makedirs(work, exist_ok=True)
    ml = paths.msvc_tool("ml.exe")
    if not ml:
        raise SystemExit("needs Visual Studio with the C++ tools (MSVC x86)")
    cl, link, dumpbin = (os.path.join(os.path.dirname(ml), x) for x in ("cl.exe", "link.exe", "dumpbin.exe"))      # (Git Bash has another link.exe)
    stem = os.path.join(work, os.path.splitext(os.path.basename(src))[0])
    run(cl, "/nologo", "/c", "/W3", "/WX", "/X", "/O1", "/Oi", "/Oy", "/GS-", "/Gs999999", "/Gy-", "/GF", "/Zl", "/arch:IA32", "/fp:fast", "/wd4996", "/wd4725",
        "/Fo" + stem + ".obj", src, cwd=work)
    syms = run(dumpbin, "/nologo", "/symbols", stem + ".obj", cwd=work)
    ext = sorted(set(re.findall(r"UNDEF.*External\s+\|\s+_(X_[0-9A-F]+|L_\w+)", syms)))
    other = [x for x in re.findall(r"UNDEF.*External\s+\|\s+(\S+)", syms) if x[1:] not in ext and x != "__fltused"]
    assert not other, ("calls the run-time library", other)
    places = {x: int(x[2:], 16) if x[0] == "X" else LABEL_AT + 16 * i for i, x in enumerate(ext)}
    with open(stem + "_ext.asm", "w") as f:
        f.write(".386\n.model flat\n" + "".join("PUBLIC _%s\n_%s EQU 0%Xh\n" % (x, x, a) for x, a in places.items()) + "PUBLIC __fltused\n__fltused EQU 0\nEND\n")
    run(ml, "/nologo", "/c", "/Fo" + stem + "_ext.obj", stem + "_ext.asm", cwd=work)
    images = []
    for base in BASES:
        run(link, "/nologo", "/NODEFAULTLIB", "/MACHINE:X86", "/SUBSYSTEM:WINDOWS", "/FIXED", "/SAFESEH:NO", "/INCREMENTAL:NO", "/OPT:NOREF", "/MERGE:.rdata=.text", "/NOCOFFGRPINFO",
            "/IGNORE:4254,4210", "/BASE:0x%X" % base, "/ENTRY:" + entries[0], "/MAP:" + stem + ".map", "/OUT:" + stem + ".exe", stem + ".obj", stem + "_ext.obj", cwd=work)
        images.append(image(stem + ".exe"))
    (raw1, _), (raw, at) = images
    assert len(raw) == len(raw1)
    table = open(stem + ".map").read()
    labels = {int(m.group(2), 16) - at: m.group(1) for m in re.finditer(r"^ 0001:[0-9a-f]{8}\s+_(\w+)\s+([0-9a-f]{8})", table, re.M) if m.group(1) in entries}
    assert sorted(labels.values()) == sorted(entries), (labels, entries)
    consts = [int(m.group(1), 16) for m in re.finditer(r"^ 0001:([0-9a-f]{8}) [0-9a-f]{8}H \.rdata\S*\s", table, re.M)]
    code = re.findall(r"^ 0001:([0-9a-f]{8}) ([0-9a-f]{8})H \.text\S*\s", table, re.M)
    start, size = min(int(a, 16) for a, _ in code), max(int(a, 16) + int(b, 16) for a, b in code)
    # the four bytes of each absolute address: the two links differ in their top byte only
    diff = [i for i in range(len(raw)) if raw[i] != raw1[i]]
    absolute = {}
    calls = {}
    for i in diff:
        v = struct.unpack_from("<I", raw, i - 3)[0]
        if at <= v <= at + len(raw):
            absolute[i - 3] = v - at
        else:
            calls[i - 3] = v
    dis = run(dumpbin, "/nologo", "/disasm", "/section:.text", stem + ".exe", cwd=work)
    insns = []
    for line in dis.splitlines():
        m = LINE.match(line)
        if m:
            insns.append([int(m.group(1), 16) - at, m.group(3).strip()])
    insns = [x for x in insns if start <= x[0] < size]
    by_place = {BASES[1] + a: x for x, a in places.items()}       # (the linker counts them from the image's base)
    rows = []
    data = [(0, start)] if start else []
    for i, (off, text) in enumerate(insns):
        end = insns[i + 1][0] if i + 1 < len(insns) else size
        hx = raw[off:end].hex(" ").upper()
        target_ = None
        b = re.match(r"^(j\w+|call|loop\w*)\s+([0-9A-F]{8})$", text)
        here = [o for o in absolute if off <= o < end]
        if b:
            to = int(b.group(2), 16)
            if to in by_place:
                x = by_place[to]
                target_ = ("ext", int(x[2:], 16) if x[0] == "X" else x[2:])
                text = b.group(1)
                assert text in ("call", "jmp") and end - off == 5
            else:
                assert at <= to < at + size, text
                target_ = ("local", to - at)
                text = "%-11s %%08X" % b.group(1)
        elif here:
            assert len(here) == 1, text
            v = absolute[here[0]]
            word = "%08X" % (at + v)
            assert text.count(word) == 1, (text, word)
            target_ = ("abs", v, here[0] - off)
            text = text.replace("%", "%%").replace(word, "%08X" if re.search(r"\[[^\]]*" + word, text) else "%X")     # (dumpbin: eight digits only in brackets)
        rows.append((off, hx, text, target_))
    out = ["# generated by sandbox/tools/c2py.py from %s; do not edit by hand" % os.path.basename(src), "%s = (" % name]
    unused = [o for o in absolute if not any(r[0] <= o < r[0] + len(r[1].split()) for r in rows)]
    assert not unused, ("addresses in the data", unused)

    def blob(a, b):
        for k in range(a, b, 48):
            out.append("    (0x%04X, %r, %r, None)," % (k, raw[k:min(k + 48, b)].hex(" ").upper(), "; %s data" % name))

    blob(0, start)
    for off, hx, text, t in rows:
        if off in labels:
            out.append("    (0x%04X, '', %r, None)," % (off, ":" + labels[off]))
        out.append("    (0x%04X, %r, %r, %r)," % (off, hx, text, t))
    last = len(raw.rstrip(b"\0")) + 1
    blob(size, max(size, last))
    out.append(")")
    with open(target, encoding="utf-8") as f:
        text = f.read()
    a, b = "# >>> %s\n" % name, "# <<< %s\n" % name
    i, j = text.index(a) + len(a), text.index(b)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(text[:i] + "\n".join(out) + "\n" + text[j:])
    print("%s: %d instructions, %d bytes, %d absolute addresses, calls %s, constants at %s" % (name, len(rows), last, len(absolute), sorted(by_place.values()), [hex(c) for c in consts][:3]))


if __name__ == "__main__":
    main()
