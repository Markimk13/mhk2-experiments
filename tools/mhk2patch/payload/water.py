"""The invisible water of Sumpf, lower in a race with big karts (#41 point 4).

The water that puts a kart back on the road is a mesh of its own (collision_drop.dff), without a
picture. At the low bridge and in the shortcut it lies only 0.07 to 0.17 under the road, so the
wheels of a kart of 200 %, pressed into the road, reached it and the kart "fell" while it stood on
the bridge. When the race loads the mesh, water_low lowers it by WATER_LOW, in memory only, when a
kart above 100 % can race (model.water_low). Time trials, challenges and races without big karts
keep the game's mesh. Addresses: consts/game.py, WATER_*.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *


def emit_water(a):
    # In place of the call of EDGE_FLAGS(atomic) for each atomic of collision_drop, before the
    # collision object takes its bounds. The sizes of the race are not set yet (the karts come
    # later), so it asks kart_size_on and looks at the settings. Keeps every register but
    # eax, ecx, edx, as the call it replaces.
    a.label("water_low")
    a.raw("60", "pushad")
    a.call("tune_base")
    disp = tdisp(a, LEVEL_NUMBER)
    a.raw("83 BD %s %02X" % (_le(disp), LEVEL_SUMPF), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(LEVEL_SUMPF)))
    a.jcc_near("jne", "water_low_done")
    a.call("kart_size_on")                                # kart 0 asks it again: the same answer
    disp = tdisp(a, "km_szon")
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "water_low_done")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B 83 " + _le(SIZE_DU_VALUE), "mov         eax,dword ptr [ebx+%08Xh]" % SIZE_DU_VALUE)
    a.call("water_big")
    a.jcc_short("jb", "water_low_do")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("water_low_char")
    a.raw("81 BB %s %s" % (_le(CHARS_ON_MARK), _le(CHARS_ON_MAGIC)),    # without it every character is on
          "cmp         dword ptr [ebx+%08Xh],%s" % (CHARS_ON_MARK, _imm(CHARS_ON_MAGIC)))
    a.jcc_short("jne", "water_low_on")
    a.raw("83 BC 8B %s 00" % _le(CHAR_ON_VALUES), "cmp         dword ptr [ebx+ecx*4+%08Xh],0" % CHAR_ON_VALUES)
    a.jcc_short("je", "water_low_next")
    a.label("water_low_on")
    a.raw("8B 84 8B " + _le(CHAR_SIZE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % CHAR_SIZE_VALUES)
    a.call("water_big")
    a.jcc_short("jb", "water_low_do")
    a.label("water_low_next")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS, "cmp         ecx,%s" % _imm(CHARS))
    a.jcc_short("jb", "water_low_char")
    a.jmp_short("water_low_done")
    # every vertex of the mesh and its bounding sphere (RpMorphTarget: +4 sphere, +14h vertices)
    a.label("water_low_do")
    a.raw("8B 44 24 24", "mov         eax,dword ptr [esp+24h]")     # the atomic
    a.raw("80 48 4C 02", "or          byte ptr [eax+4Ch],2")         # its sphere is read again
    a.raw("8B 40 18", "mov         eax,dword ptr [eax+18h]")        # the geometry
    a.raw("8B 48 14", "mov         ecx,dword ptr [eax+14h]")        # its vertices
    a.raw("8B 50 5C", "mov         edx,dword ptr [eax+5Ch]")        # its morph target
    a.raw("68 " + _le(struct.unpack("<I", struct.pack("<f", WATER_LOW))[0]),
          "push        %s" % _imm(struct.unpack("<I", struct.pack("<f", WATER_LOW))[0]))
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("D9 42 08", "fld         dword ptr [edx+8]")
    a.raw("D8 E1", "fsub        st,st(1)")
    a.raw("D9 5A 08", "fstp        dword ptr [edx+8]")
    a.raw("8B 52 14", "mov         edx,dword ptr [edx+14h]")
    a.label("water_low_vertex")
    a.raw("49", "dec         ecx")
    a.jcc_short("js", "water_low_end")
    a.raw("D9 42 04", "fld         dword ptr [edx+4]")
    a.raw("D8 E1", "fsub        st,st(1)")
    a.raw("D9 5A 04", "fstp        dword ptr [edx+4]")
    a.raw("83 C2 0C", "add         edx,0Ch")
    a.jmp_short("water_low_vertex")
    a.label("water_low_end")
    a.raw("DD D8", "fstp        st(0)")
    a.label("water_low_done")
    a.raw("61", "popad")
    a.jmp(EDGE_FLAGS)
    # carry: eax is a size above SIZE_STD (and not above SIZE_ROW's highest, as kart_size_pick)
    a.label("water_big")
    a.raw("83 E8 %02X" % (SIZE_STD + 1), "sub         eax,%s" % _imm(SIZE_STD + 1))
    a.raw("83 F8 %02X" % (SIZE_ROW[1] - SIZE_STD), "cmp         eax,%s" % _imm(SIZE_ROW[1] - SIZE_STD))
    a.raw("C3", "ret")
