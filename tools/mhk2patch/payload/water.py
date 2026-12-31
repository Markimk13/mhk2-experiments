"""The invisible meshes of Sumpf, Ägypten, Bergwerk and Winter that put a kart back, lower under the road (#41 point 4).

The water that puts a kart back on the road is a mesh of its own (collision_drop.dff), without a
picture. At the low bridge, in the shortcut and near the start it lies only 0.07 to 0.2 under the
road. A flat catch plane (collision_border.dff, y 0.8) lies under the whole track, 0.18 under the
deck of the low bridge. The wheels reach them through the road: the springs give way until the
chassis rests on the road, the wheels then 0.1 x the kart's size under it, more on a landing. So a
kart above 100 % was put back while it stood on the bridge, and at 100 % one that much downforce,
gravity or speed presses down. When a track loads the meshes, water_low lowers the water and
plane_low the plane round the bridge by WATER_LOW, in memory only (model.water_low). On Ägypten
the same mesh lies flat over the pits and 0.27 under one piece of road: water_low lowers it too. On
Bergwerk the water beside the wooden ramp lies 0.19 under its foot, on Winter the pond 0 to 0.4 under
the road round it: lowered as well (2026-12-30). This is the same in every mode and class: a kart of 100 % must never have another track in a championship
than in a time trial (user, 2026-12-20). Addresses: consts/game.py, WATER_*, PLANE_*.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def emit_water(a):
    # ZF set on a track with lower meshes (model.water_low, WATER_LEVELS). ebp = the base of tdisp.
    a.label("water_on")
    a.call("tune_base")
    disp = tdisp(a, LEVEL_NUMBER)
    for k, level in enumerate(WATER_LEVELS):
        if k:
            a.jcc_short("je", "water_on_ret")
        a.raw("83 BD %s %02X" % (_le(disp), level), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(level)))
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


def emit_road_flags(a):
    # In place of the call that builds the edge flags of a level (cdecl, the RpWorld): hide_faces, which goes on
    # into it, then on Sumpf the edge FOLD_EDGE off, in both triangles that meet there (issue #32).
    a.label("road_flags")
    ins(a, "push dword [esp+4]")
    a.call("hide_faces")
    ins(a, "pop ecx; push ebp; push eax")
    a.call("tune_base")
    disp = tdisp(a, LEVEL_NUMBER)
    a.raw("83 BD %s %02X" % (_le(disp), LEVEL_SUMPF), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(LEVEL_SUMPF)))
    ins(a, "jne road_flags_done; push 0")
    a.raw("8D 85 " + _le(tdisp(a, "road_sector")), "lea         eax,[ebp+%08Xh]" % tdisp(a, "road_sector"))
    ins(a, "push eax; push dword [esp+0x14]")
    a.call(ALL_SECTORS)
    ins(a, "add esp,0xC")
    a.label("road_flags_done")
    ins(a, "pop eax; pop ebp; ret")

    # The callback (sector, data) -> sector. Every edge of every triangle, corner A to corner B.
    a.label("road_sector")
    ins(a, "pushad")
    a.call("tune_base")
    ins(a, "mov esi,[esp+0x24]")
    disp = tdisp(a, SECTOR_FLAGS)
    a.raw("8B 9D " + _le(disp), "mov         ebx,dword ptr [ebp+%08Xh]" % disp)
    ins(a, "mov ebx,[esi+ebx]; test ebx,ebx; je. road_sector_done; xor ecx,ecx")            # ecx: triangle * 4 + edge
    a.label("road_edge")
    ins(a, "mov eax,ecx; shr eax,2; movzx edx,word [esi+0x84]; cmp eax,edx; jae. road_sector_done")
    ins(a, "mov edi,[esi+4]; lea edi,[edi+eax*8]")
    ins(a, "mov eax,ecx; and eax,3; movzx edx,word [edi+eax*2]; inc eax; cmp eax,3; jb road_second; xor eax,eax")
    a.label("road_second")
    ins(a, "movzx eax,word [edi+eax*2]; lea eax,[eax+eax*2]; lea edx,[edx+edx*2]; mov edi,[esi+8]")
    ins(a, "lea eax,[edi+eax*4]; lea edx,[edi+edx*4]")
    (ax, az), (bx, bz) = FOLD_EDGE
    ins(a, "cmp dword [edx],%d; je road_same" % f32_bits(ax))
    ins(a, "mov edi,eax; mov eax,edx; mov edx,edi")                                       # the other triangle: from B to A
    ins(a, "cmp dword [edx],%d; jne road_next" % f32_bits(ax))
    a.label("road_same")
    ins(a, "cmp dword [edx+8],%d; jne road_next" % f32_bits(az))
    ins(a, "cmp dword [eax],%d; jne road_next" % f32_bits(bx))
    ins(a, "cmp dword [eax+8],%d; jne road_next" % f32_bits(bz))
    # bit triangle * 4 + 1 + edge off
    ins(a, "lea eax,[ecx+1]; mov edx,ecx; mov ecx,eax; shr eax,5; and ecx,0x1F; mov edi,1; shl edi,cl; not edi")
    ins(a, "and [ebx+eax*4+8],edi; mov ecx,edx")
    a.label("road_next")
    ins(a, "inc ecx; mov eax,ecx; and eax,3; cmp eax,3; jne. road_edge; inc ecx; jmp. road_edge")
    a.label("road_sector_done")
    ins(a, "popad; mov eax,[esp+4]; ret")


def emit_removed_skip(a):
    """A removed face pushes no kart any more (issue #32)."""
    # hide_faces leaves a point (three times the same corner) of a covered side face. The query that lists the level's
    # triangles for the contacts (0x4D73A4, every triangle of the leaves the box reaches) also listed those points, and
    # a chassis box that rides on the road ran into them: up to 13 km/h lost at one point on flat road (Burg x 29.9
    # z -232.2). In place of its first two instructions per triangle: cx = the triangle, edx = the number listed so
    # far, edi = the triangles (8 bytes, three corners first), esi = the list. A removed one is not listed.
    a.label("removed_skip")
    a.raw("81 E1 FF FF 00 00", "and         ecx,0FFFFh")
    a.raw("66 8B 04 CF", "mov         ax,word ptr [edi+ecx*8]")
    a.raw("66 3B 44 CF 02", "cmp         ax,word ptr [edi+ecx*8+2]")
    a.jcc_short("jne", "removed_skip_list")
    a.raw("66 3B 44 CF 04", "cmp         ax,word ptr [edi+ecx*8+4]")
    a.jcc_short("jne", "removed_skip_list")
    a.jmp(0x004D7557)                                      # on to the next triangle
    a.label("removed_skip_list")
    a.raw("8D 04 D2", "lea         eax,[edx+edx*8]")
    a.raw("8B 1E", "mov         ebx,dword ptr [esi]")
    a.jmp(0x004D74AB)
