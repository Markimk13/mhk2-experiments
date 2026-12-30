r"""A test build where karts neither touch nor dodge each other and no item box exists (to learn routes, issue #47).

usage: prep_nocontact.py <test exe, e.g. geo200.exe> <out exe>

- Contacts between two moving bodies are dropped in the narrowphase (fn 0x4DC870): at 0x4DC9C7 a pair is a pointer and a
  body index (word, 0FFFFh = no body, so the track) for each side. A pair of two karts gets no contact points.
  Which objects are karts stands in TABLE, a list of their physics objects that ai_race.py writes once the race runs (for an
  exe named geo200nc*). The track, the borders, the drop mesh and the moving props (boxes) stay.
- The computer karts' planner skips every other kart, not only its own (0x439910).
- The factory of the elements makes no item box, as in a time trial (0x40EA9A), so nobody fires an item.
With it up to 50 karts drive one race as if each was alone.
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prep_fps as P
import prep_opt as PO

PAIR_CALL, PAIR_FN = 0x004DC9C7, 0x004F0B50
STUB = 0x00593D00                       # unused bytes behind the code, behind prep_class5's stubs
TABLE = 0x00593D80                      # up to 50 pointers and a 0
SELF_SKIP = 0x00439910                  # je 439A15: the planner's own kart
BOX_SITE = 0x0040EA9A                   # mov ecx,[eax+1Ch] ; test ecx,ecx (the patch has a call there)


def rel(op, at, to):
    return bytes([op]) + struct.pack("<i", to - (at + 5))


def no_contact(d):
    find = 0x20                                                                   # eax = an object: ZF set if it is a kart
    code = b"\x8B\x03" + rel(0xE8, STUB + 2, STUB + find) + b"\x75\x0C"            # mov eax,[ebx] ; call find ; jne game
    code += b"\x8B\x07" + rel(0xE8, STUB + 11, STUB + find) + b"\x75\x03"           # mov eax,[edi] ; call find ; jne game
    code += b"\x33\xC0\xC3" + rel(0xE9, STUB + 21, PAIR_FN)                        # xor eax,eax ; ret ; game: jmp the game's routine
    code = code.ljust(find, b"\xCC") + b"\xB9" + struct.pack("<I", TABLE)          # mov ecx,TABLE
    code += bytes.fromhex("8B 11 85 D2 74 08 83 C1 04 3B D0 75 F3 C3 0C 01 C3")   # l: mov edx,[ecx] ; test edx,edx ; je no ; add ecx,4 ; cmp edx,eax ; jne l ; ret ; no: or al,1 ; ret
    PO.put(d, STUB, code)
    assert not any(d[TABLE - P.BASE:TABLE - P.BASE + 4 * 51])
    P.patch(d, PAIR_CALL, rel(0xE8, PAIR_CALL, PAIR_FN).hex(" "), rel(0xE8, PAIR_CALL, STUB))
    P.patch(d, SELF_SKIP, "0F 84 FF 00 00 00", bytes.fromhex("E9 00 01 00 00 90"))
    o = BOX_SITE - P.BASE
    assert d[o] in (0x8B, 0xE8), "the item box site has other bytes"
    d[o:o + 5] = bytes.fromhex("33 C9 85 C9 90")                                  # xor ecx,ecx ; test ecx,ecx


if __name__ == "__main__":
    d = bytearray(open(sys.argv[1], "rb").read())
    no_contact(d)
    open(sys.argv[2], "wb").write(d)
    print("built", sys.argv[2])
