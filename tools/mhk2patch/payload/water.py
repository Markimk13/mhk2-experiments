"""The invisible meshes of Sumpf and Ägypten that put a kart back, lower under the road (#41 point 4).

The water that puts a kart back on the road is a mesh of its own (collision_drop.dff), without a
picture. At the low bridge, in the shortcut and near the start it lies only 0.07 to 0.2 under the
road. A flat catch plane (collision_border.dff, y 0.8) lies under the whole track, 0.18 under the
deck of the low bridge. The wheels reach them through the road: the springs give way until the
chassis rests on the road, the wheels then 0.1 x the kart's size under it, more on a landing. So a
kart above 100 % was put back while it stood on the bridge, and at 100 % one that much downforce,
gravity or speed presses down. When a race loads the meshes, water_low lowers the water and
plane_low the plane round the bridge by WATER_LOW, in memory only (model.water_low). On Ägypten
the same mesh lies flat over the pits and 0.27 under one piece of road: water_low lowers it too. Time trials,
duels and challenges outside the tuning class keep the game's meshes. Addresses: consts/game.py,
WATER_*, PLANE_*.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *


def f32_bits(v):
    return struct.unpack("<I", struct.pack("<f", v))[0]


def emit_water(a):
    # ZF set when this race has the lower meshes (model.water_low): level 8 or 4, and the tuning class
    # (GP+10h = 5) or a race with computer karts (the mode GP+1Ch 1 or 3). Clobbers eax, ebx, ebp.
    a.label("water_on")
    a.call("tune_base")
    disp = tdisp(a, LEVEL_NUMBER)
    a.raw("83 BD %s %02X" % (_le(disp), LEVEL_SUMPF), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(LEVEL_SUMPF)))
    a.jcc_short("je", "water_on_race")
    a.raw("83 BD %s %02X" % (_le(disp), LEVEL_EGYPT), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(LEVEL_EGYPT)))
    a.jcc_short("jne", "water_on_ret")
    a.label("water_on_race")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("je", "water_on_ret")
    a.raw("8B 43 1C", "mov         eax,dword ptr [ebx+1Ch]")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("je", "water_on_ret")
    a.raw("83 F8 03", "cmp         eax,3")
    a.label("water_on_ret")
    a.raw("C3", "ret")

    # The vertices of the atomic at [esp+28h] (behind this call, pushad and the site's call): ecx =
    # their number, edx = the RpMorphTarget (+4 the bounding sphere, +14h the vertices), the
    # sphere read again by the game, st0 = WATER_LOW.
    a.label("water_mesh")
    a.raw("8B 44 24 28", "mov         eax,dword ptr [esp+28h]")     # the atomic
    a.raw("80 48 4C 02", "or          byte ptr [eax+4Ch],2")
    a.raw("8B 40 18", "mov         eax,dword ptr [eax+18h]")        # the geometry
    a.raw("8B 48 14", "mov         ecx,dword ptr [eax+14h]")
    a.raw("8B 50 5C", "mov         edx,dword ptr [eax+5Ch]")
    a.raw("68 " + _le(f32_bits(WATER_LOW)), "push        %s" % _imm(f32_bits(WATER_LOW)))
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # In place of the call of EDGE_FLAGS(atomic) for each atomic of collision_drop, before the
    # collision object takes its bounds: every vertex and the bounding sphere lower. Keeps every
    # register but eax, ecx, edx, as the call it replaces.
    a.label("water_low")
    a.raw("60", "pushad")
    a.call("water_on")
    a.jcc_short("jne", "water_low_done")
    a.call("water_mesh")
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

    # The same for collision_border: only the plane's corners round the low bridge (y = PLANE_Y,
    # x in PLANE_X, z in PLANE_Z; all bounds of x and the lower one of z are negative floats, whose
    # bits compare as unsigned numbers the other way round). The mesh reaches far above and below
    # the plane, so its sphere stays.
    a.label("plane_low")
    a.raw("60", "pushad")
    a.call("water_on")
    a.jcc_short("jne", "plane_low_done")
    disp = tdisp(a, LEVEL_NUMBER)
    a.raw("83 BD %s %02X" % (_le(disp), LEVEL_SUMPF), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(LEVEL_SUMPF)))
    a.jcc_short("jne", "plane_low_done")
    a.call("water_mesh")
    a.raw("8B 52 14", "mov         edx,dword ptr [edx+14h]")
    a.label("plane_low_vertex")
    a.raw("49", "dec         ecx")
    a.jcc_short("js", "plane_low_end")
    a.raw("81 7A 04 " + _le(PLANE_Y), "cmp         dword ptr [edx+4],%s" % _imm(PLANE_Y))
    a.jcc_short("jne", "plane_low_next")
    a.raw("8B 02", "mov         eax,dword ptr [edx]")
    a.raw("3D " + _le(f32_bits(PLANE_X[0])), "cmp         eax,%s" % _imm(f32_bits(PLANE_X[0])))
    a.jcc_short("ja", "plane_low_next")                    # x below -390
    a.raw("3D " + _le(f32_bits(PLANE_X[1])), "cmp         eax,%s" % _imm(f32_bits(PLANE_X[1])))
    a.jcc_short("jb", "plane_low_next")                    # x above -320 (or positive)
    a.raw("8B 42 08", "mov         eax,dword ptr [edx+8]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("js", "plane_low_north")
    a.raw("3D " + _le(f32_bits(PLANE_Z[1])), "cmp         eax,%s" % _imm(f32_bits(PLANE_Z[1])))
    a.jcc_short("ja", "plane_low_next")                    # z above 25
    a.label("plane_low_north")
    a.raw("3D " + _le(f32_bits(PLANE_Z[0])), "cmp         eax,%s" % _imm(f32_bits(PLANE_Z[0])))
    a.jcc_short("ja", "plane_low_next")                    # z below -85 (a positive z has smaller bits)
    a.raw("D9 42 04", "fld         dword ptr [edx+4]")
    a.raw("D8 E1", "fsub        st,st(1)")
    a.raw("D9 5A 04", "fstp        dword ptr [edx+4]")
    a.label("plane_low_next")
    a.raw("83 C2 0C", "add         edx,0Ch")
    a.jmp_short("plane_low_vertex")
    a.label("plane_low_end")
    a.raw("DD D8", "fstp        st(0)")
    a.label("plane_low_done")
    a.raw("61", "popad")
    a.jmp(EDGE_FLAGS)
