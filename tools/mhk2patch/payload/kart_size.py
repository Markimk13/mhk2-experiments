"""The size of a kart (issue #41 point 4, a first step of #19): "Größe" of "Fahrer" per character
and the row "Du" for the human players' karts, 25 to 400 %, and "Stärke" beside it, the kart's mass. It changes the drawn model (kart and
driver), the kart's physics (its geometry, wheels, mass and drive: KSIZE_SCALED) and the player's
camera, so a kart of any size stands on its wheels and is as quick as at 100 %. The sizes count only with "Pro Fahrer" on and in races with computer karts
(kart_size_on), so time trials, challenges and their phantoms stay as they were.

At the race start kart_size_pick writes each kart's size into km_size and its mass into km_str
(model.kart_size, model.kart_strength), both as codes (consts/tuning.py, SIZE_CODES). Before
the Car load builds the physics objects, kart_scale multiplies the kart's values
(model.kart_scaled); after the body got its mass and inertia, kart_box sets the inertia to the stock
one times the size (model.kart_inertia). kart_frame and kart_lod scale the models' root frames
where the car update places them, in every frame; cam_focus, cam_offset and cam_length move the
player's camera back and up by the size. Addresses: consts/game.py, KSIZE_*, KCAM_*.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def _f32_bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def emit_size_factor(a):
    """eax = a size in percent -> st0 = size / 100. Keeps every register."""
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("C7 04 24 " + _le(SIZE_STD), "mov         dword ptr [esp],%s" % _imm(SIZE_STD))
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")
    a.raw("58", "pop         eax")


def emit_kart_size(a):
    """The routines of kart_size_sites (sites.py)."""
    # At kart 0 of the race start (kart_char), ebp = tune_T: km_szon = 1 when the sizes count in
    # this race: a race with computer karts (the game mode GP+1Ch: 1 championship, 3 championship
    # of two players; not 0 time trial, 2 duel, 4 / 5 challenges; the race object's +1Ch, which
    # 0x40943E reads, is set again later in the setup, also in a time trial), "Pro Fahrer" on
    # (opp_perchar) and the sizes' marker in the save (without it every size is 100 %), or with it off
    # the row "Größe" of "Gegner" (size_all) not at 100 %. Keeps every register.
    a.label("kart_size_on")
    a.raw("50", "push        eax")
    t_store(a, "km_szon", 0)
    a.raw("B8 " + _le(KARTS_MAX), "mov         eax,%s" % _imm(KARTS_MAX))   # every kart SIZE_STD first, so no
    disp = tdisp(a, "km_size") - 1                         # byte of an earlier race stays (the phantom car)
    a.label("kart_size_on_std")
    a.raw("C6 84 05 %s %02X" % (_le(disp & 0xFFFFFFFF), SIZE_STD),
          "mov         byte ptr [ebp+eax+%08Xh],%s" % (disp & 0xFFFFFFFF, _imm(SIZE_STD)))
    disp = tdisp(a, "km_str") - 1
    a.raw("C6 84 05 %s %02X" % (_le(disp & 0xFFFFFFFF), SIZE_STD),
          "mov         byte ptr [ebp+eax+%08Xh],%s" % (disp & 0xFFFFFFFF, _imm(SIZE_STD)))
    a.raw("48", "dec         eax")
    a.jcc_short("jne", "kart_size_on_std")
    t_mov(a, "eax", GP_POINTER)
    a.raw("83 78 1C 01", "cmp         dword ptr [eax+1Ch],1")
    a.jcc_short("je", "kart_size_on_cpu")
    a.raw("83 78 1C 03", "cmp         dword ptr [eax+1Ch],3")
    a.jcc_short("jne", "kart_size_on_done")               # no computer karts
    a.label("kart_size_on_cpu")
    ins(a, f"call opp_perchar; je kart_size_on_chars; push ecx; call size_all; cmp ecx,{SIZE_STD}; pop ecx; je kart_size_on_done; jmp kart_size_on_yes; kart_size_on_chars:")
    a.raw("81 B8 %s %s" % (_le(CHARS_SIZE_MARK), _le(CHARS_SIZE_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_SIZE_MARK, _imm(CHARS_SIZE_MAGIC)))
    a.jcc_short("jne", "kart_size_on_done")
    a.label("kart_size_on_yes")
    t_store(a, "km_szon", 1)
    a.label("kart_size_on_done")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The size that the row "Größe" of "Gegner" gives every kart (model.size_all): eax = GameParameters -> ecx = its code;
    # SIZE_STD while "Pro Fahrer" is on or the walkthrough has the row closed, without the marker and for a value outside
    # SIZE_ROW. Keeps the other registers.
    ins(a, f"size_all:; mov ecx,{SIZE_STD}; call opp_perchar; je size_all_out; push {TOUR_CHARS}; call tour_open; jb size_all_out",
        f"cmp [eax+{SIZE_ALL_MARK}],{SIZE_ALL_MAGIC}; jne size_all_out; mov ecx,[eax+{SIZE_ALL_VALUE}]; cmp ecx,{SIZE_ROW[0]}; jl size_all_std",
        f"cmp ecx,{SIZE_ROW[1]}; jle size_all_out; size_all_std:; mov ecx,{SIZE_STD}; size_all_out:; ret")

    # The size of a kart at the race start (model.kart_size): eax = the kart number, edx = its
    # character (kart_pick), ebp = tune_T. Into km_size: SIZE_STD unless km_szon; then with "Pro Fahrer" off size_all; else a human
    # player's kart the row "Du", a computer kart the "Größe" of its character; a value outside
    # SIZE_ROW counts as SIZE_STD. "Stärke" from the same dword into km_str (model.kart_strength):
    # its value, or the size while it says "wie Größe". Both as codes. Keeps every register.
    a.label("kart_size_pick")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("53", "push        ebx")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("83 FB %02X" % KARTS_MAX, "cmp         ebx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "kart_size_pick_done")
    a.raw("B9 " + _le(SIZE_STD), "mov         ecx,%s" % _imm(SIZE_STD))
    disp = tdisp(a, "km_szon")
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "kart_size_pick_follow")
    t_mov(a, "eax", GP_POINTER)
    ins(a, "call opp_perchar; je kart_size_pick_chars; call size_all; jmp. kart_size_pick_follow; kart_size_pick_chars:")
    a.call("kart_h")                                       # eax = the human players
    a.raw("3B D8", "cmp         ebx,eax")
    t_mov(a, "eax", GP_POINTER)                            # (mov keeps the flags)
    a.jcc_short("jb", "kart_size_pick_du")
    a.raw("83 FA %02X" % (CHARS - 1), "cmp         edx,%s" % _imm(CHARS - 1))
    a.jcc_short("ja", "kart_size_pick_check")             # (no character: ecx stays SIZE_STD)
    a.raw("8B 8C 90 " + _le(CHAR_SIZE_VALUES), "mov         ecx,dword ptr [eax+edx*4+%08Xh]" % CHAR_SIZE_VALUES)
    a.jmp_short("kart_size_pick_check")
    a.label("kart_size_pick_du")
    a.raw("8B 88 " + _le(SIZE_DU_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % SIZE_DU_VALUE)
    a.label("kart_size_pick_check")
    a.raw("8B C1", "mov         eax,ecx")
    a.call("str_code")                                     # eax = the strength, 0 as the size
    a.raw("0F B6 C9", "movzx       ecx,cl")
    a.raw("83 F9 %02X" % SIZE_ROW[0], "cmp         ecx,%s" % _imm(SIZE_ROW[0]))
    a.jcc_short("jl", "kart_size_pick_std")
    a.raw("81 F9 " + _le(SIZE_ROW[1]), "cmp         ecx,%s" % _imm(SIZE_ROW[1]))
    a.jcc_short("jle", "kart_size_pick_str")
    a.label("kart_size_pick_std")
    a.raw("B9 " + _le(SIZE_STD), "mov         ecx,%s" % _imm(SIZE_STD))
    a.label("kart_size_pick_str")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_size_pick_follow")
    a.jmp_short("kart_size_pick_store")
    a.label("kart_size_pick_follow")
    a.raw("8B C1", "mov         eax,ecx")
    a.label("kart_size_pick_store")
    disp = tdisp(a, "km_str")
    a.raw("88 84 1D " + _le(disp), "mov         byte ptr [ebp+ebx+%08Xh],al" % disp)
    disp = tdisp(a, "km_size")
    a.raw("88 8C 1D " + _le(disp), "mov         byte ptr [ebp+ebx+%08Xh],cl" % disp)
    a.label("kart_size_pick_done")
    a.raw("5B", "pop         ebx")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The strength in a stored value of "Größe" (char_size_split): eax = the value, ebp = tune_T -> eax = its code
    # (str_code) or percent (str_pct), or STR_FOLLOW (0) for "wie Größe". Keeps the others.
    ins(a, f"str_code:; shr eax,8; cmp eax,{len(STR_CODES)}; jb str_code_take; xor eax,eax",
        f"str_code_take:; movzx eax,byte [ebp+eax+{at(a, 'str_codes')}]; ret")
    a.label("str_pct")
    a.call("str_code")
    # The percent of the code eax (model: size_pct) -> eax. Keeps the others.
    ins(a, f"size_pct:; cmp eax,{SIZE_FINE}; jbe size_pct_done; sub eax,{SIZE_FINE}; imul eax,eax,{SIZE_COARSE}; add eax,{SIZE_FINE}",
        "size_pct_done:; ret")

    # The size and the mass ("Stärke") of a car in percent: eax = car -> eax = km_size, km_str of its kart
    # number (SIZE_STD for a car that is no kart of the race, or one the race start did not reach). Keeps the
    # others.
    for lab, table in (("kart_size_of", "km_size"), ("kart_str_of", "km_str")):
        a.label(lab)
        a.raw("55", "push        ebp")
        a.call("tune_base")
        a.raw("8B 80 " + _le(CAR_KART_NUMBER), "mov         eax,dword ptr [eax+%08Xh]" % CAR_KART_NUMBER)
        a.raw("83 F8 %02X" % KARTS_MAX, "cmp         eax,%s" % _imm(KARTS_MAX))
        a.jcc_short("jae", lab + "_std")
        disp = tdisp(a, table)
        a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("jne", lab + "_pct")
        a.label(lab + "_std")
        a.raw("B8 " + _le(SIZE_STD), "mov         eax,%s" % _imm(SIZE_STD))
        a.raw("5D", "pop         ebp")
        a.raw("C3", "ret")
        a.label(lab + "_pct")
        a.raw("5D", "pop         ebp")
        a.jmp("size_pct")

    # The start grid (GRID_LEN_SITE; ebx = the place, from 0 on in turn, esi = its car, ecx = the track's path): st0 = the
    # length L that puts the car where it belongs. The game puts it GRID_GAP x ebx / L of a lap behind the first; for a way D
    # (model.grid_ways) L x GRID_GAP x ebx / D does it. While D is the game's, L stays as it is.
    a.label("kart_grid_len")
    a.call(TRACK_LEN)
    ins(a, "pushad; call tune_base; mov eax,esi; call kart_size_of; mov ecx,eax",
        f"xor edx,edx; test ebx,ebx; je kart_grid_len_store; add eax,[ebp+{at(a, 'km_grids')}]; imul eax,eax,{round(50 * GRID_ROOM)}; xor edx,edx; mov edi,100; div edi",
        f"cmp eax,{round(100 * GRID_GAP)}; jae kart_grid_len_gap; mov eax,{round(100 * GRID_GAP)}",
        f"kart_grid_len_gap:; mov edx,eax; add edx,[ebp+{at(a, 'km_gridd')}]",
        f"kart_grid_len_store:; mov [ebp+{at(a, 'km_grids')}],ecx; mov [ebp+{at(a, 'km_gridd')}],edx",
        f"imul eax,ebx,{round(100 * GRID_GAP)}; cmp eax,edx; je kart_grid_len_done; push eax")
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")
    ins(a, f"pop eax; fidiv [ebp+{at(a, 'km_gridd')}]", "kart_grid_len_done:; popad; ret")

    # The car update places the models' root frames (KSIZE_FRAME_SITES, KSIZE_LOD_SITE; esi = car):
    # each of these calls is made, then the frame it placed ([esp+4]) is scaled to the kart's size.
    # Clobbers eax, ecx, edx, as the calls they replace.
    a.label("kart_frame")                                   # RW_FRAME_ROTATE (frame, axis, angle, combine)
    for _ in range(4):
        a.raw("FF 74 24 10", "push        dword ptr [esp+10h]")
    a.call(RW_FRAME_ROTATE)
    a.raw("83 C4 10", "add         esp,10h")
    a.jmp_short("kart_frame_scale")
    a.label("kart_lod")                                     # FRAME_COPY (frame, from)
    for _ in range(2):
        a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(FRAME_COPY)
    a.raw("83 C4 08", "add         esp,8")
    # For a size other than 100 % the frame [esp+4] is scaled (RwFrameScale, preconcat: in the
    # model's own space, around its origin on the ground under the kart, so the wheels stay on
    # the road).
    a.label("kart_frame_scale")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_frame_done")
    a.raw("8B 4C 24 04", "mov         ecx,dword ptr [esp+4]")   # the frame
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "kart_frame_done")
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("C7 04 24 " + _le(100), "mov         dword ptr [esp],64h")
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")        # the factor
    a.raw("D9 14 24", "fst         dword ptr [esp]")
    a.raw("50", "push        eax")
    a.raw("50", "push        eax")
    a.raw("D9 54 24 04", "fst         dword ptr [esp+4]")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")         # [esp] = (factor, factor, factor)
    a.raw("8B C4", "mov         eax,esp")
    a.raw("6A 01", "push        1")                         # rwCOMBINEPRECONCAT
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.call(RW_FRAME_SCALE)
    a.raw("83 C4 18", "add         esp,18h")
    a.label("kart_frame_done")
    a.raw("C3", "ret")

    # Before the Car load builds the physics objects from the kart's values (tune_apply, esi =
    # car): for a size or a strength other than 100 % the values of KSIZE_SCALED times their factors
    # (model.kart_scaled): s, the size, and m, "Stärke".
    # The Car load reads them again from karts.txt for every race. Clobbers every register but
    # esi (tune_apply saves them).
    a.label("kart_scale")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_str_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jne", "kart_scale_go")
    a.raw("83 FB %02X" % SIZE_STD, "cmp         ebx,%s" % _imm(SIZE_STD))
    a.jcc_near("je", "kart_scale_done")
    a.label("kart_scale_go")
    emit_size_factor(a)                                     # m
    a.raw("8B C3", "mov         eax,ebx")
    emit_size_factor(a)                                     # st0 = s, st1 = m
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_lea(a, "edi", "kart_scale_table")
    a.raw("5D", "pop         ebp")
    a.label("kart_scale_next")
    a.raw("0F B7 07", "movzx       eax,word ptr [edi]")     # offset in the car, 0 ends the list
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_scale_end")
    a.raw("0F B6 4F 02", "movzx       ecx,byte ptr [edi+2]")  # number of floats
    a.raw("03 C6", "add         eax,esi")
    a.label("kart_scale_float")
    a.raw("D9 00", "fld         dword ptr [eax]")
    a.raw("80 7F 03 %02X" % KSIZE_DIV_S, "cmp         byte ptr [edi+3],%s" % _imm(KSIZE_DIV_S))
    a.jcc_short("je", "kart_scale_div")
    a.jcc_short("ja", "kart_scale_mass")
    a.raw("D8 C9", "fmul        st,st(1)")                 # KSIZE_S
    a.jmp_short("kart_scale_store")
    a.label("kart_scale_mass")
    a.raw("D8 CA", "fmul        st,st(2)")                 # KSIZE_M
    a.jmp_short("kart_scale_store")
    a.label("kart_scale_div")
    a.raw("D8 F1", "fdiv        st,st(1)")
    a.label("kart_scale_store")
    a.raw("D9 18", "fstp        dword ptr [eax]")
    a.raw("83 C0 04", "add         eax,4")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "kart_scale_float")
    a.raw("83 C7 04", "add         edi,4")
    a.jmp_short("kart_scale_next")
    a.label("kart_scale_end")
    # the box's half height less KSIZE_MARGIN x (1 - s): the solver's margin does not grow with the kart
    a.raw("68 " + _le(_f32_bits(KSIZE_MARGIN)), "push        %s" % _imm(_f32_bits(KSIZE_MARGIN)))
    a.raw("D9 E8", "fld1")
    a.raw("D8 E1", "fsub        st,st(1)")
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw("D8 6E %02X" % KSIZE_HALF_Y, "fsubr       dword ptr [esi+%s]" % _imm(KSIZE_HALF_Y))
    a.raw("D9 5E %02X" % KSIZE_HALF_Y, "fstp        dword ptr [esi+%s]" % _imm(KSIZE_HALF_Y))
    a.raw("58", "pop         eax")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DD D8", "fstp        st(0)")
    a.label("kart_scale_done")
    a.raw("C3", "ret")

    # The Car load gives the body its mass and inertia (KSIZE_MASS_SITE, in place of the call of
    # BODY_MASS with its three arguments; esi = car, edi = the body): first that call, from the
    # geometry kart_scale has made s times as big and the mass m times as heavy (inertia x m s^2);
    # then for a size other than 100 % the inertia divided by s, so it is the stock one x m s
    # (model.kart_inertia). Returns BODY_MASS's st(0); keeps every register.
    a.label("kart_box")
    for _ in range(3):
        a.raw("FF 74 24 0C", "push        dword ptr [esp+0Ch]")
    a.call(BODY_MASS)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("60", "pushad")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_box_done")
    a.raw("8B 4C 24 24", "mov         ecx,dword ptr [esp+24h]")   # the body (BODY_MASS's first argument)
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("C7 04 24 " + _le(SIZE_STD), "mov         dword ptr [esp],%s" % _imm(SIZE_STD))
    a.raw("DA 3C 24", "fidivr      dword ptr [esp]")        # st0 = 1 / s
    a.raw("58", "pop         eax")
    for k in range(3):
        a.raw("D9 41 %02X" % (BODY_INERTIA + 4 * k), "fld         dword ptr [ecx+%s]" % _imm(BODY_INERTIA + 4 * k))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D9 59 %02X" % (BODY_INERTIA + 4 * k), "fstp        dword ptr [ecx+%s]" % _imm(BODY_INERTIA + 4 * k))
    a.raw("DD D8", "fstp        st(0)")
    a.label("kart_box_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_kart_camera(a):
    """The player's camera at the kart's size (KCAM_*_SITE; esi = the camera)."""
    # eax = the camera's size: the size of the car the camera follows ([esi+CAM_TARGET], a Car by
    # its vtable), or SIZE_STD; below SIZE_STD the root of it (model.kart_camera: 50 % -> 71). At
    # 50 % times 0.5 the camera sat so low that a rise of the road hid the track ahead. Keeps the
    # other registers.
    a.label("cam_size")
    a.raw("8B 86 " + _le(CAM_TARGET), "mov         eax,dword ptr [esi+%08Xh]" % CAM_TARGET)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "cam_size_std")
    a.raw("81 38 " + _le(CAR_VTABLE), "cmp         dword ptr [eax],%s" % _imm(CAR_VTABLE))
    a.jcc_short("jne", "cam_size_std")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jae", "cam_size_ret")
    a.raw("50", "push        eax")                          # a smaller kart: 100 x sqrt(size / 100),
    a.raw("DB 04 24", "fild        dword ptr [esp]")         # so the camera stays higher and you
    a.raw("C7 04 24 " + _le(SIZE_STD), "mov         dword ptr [esp],%s" % _imm(SIZE_STD))
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")         # still see the road ahead
    a.raw("D9 FA", "fsqrt")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.label("cam_size_ret")
    a.raw("C3", "ret")
    a.label("cam_size_std")
    a.raw("B8 " + _le(SIZE_STD), "mov         eax,%s" % _imm(SIZE_STD))
    a.raw("C3", "ret")

    # The focus point: VEC_ADD (ecx = the car's position; out, b = the focus point) with b times
    # the size. ret 8, as VEC_ADD.
    a.label("cam_focus")
    a.call("cam_size")
    a.jmp_short("vec_add_sized")

    # The siren's light and the shield on a kart (KITEM_ADD_SITES, esi = the car): VEC_ADD of the
    # car's position and the rotated offset of the model, the offset times the kart's size.
    a.label("kart_add")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    # VEC_ADD (ecx = a; out, b) with b times eax / SIZE_STD. ret 8, as VEC_ADD.
    a.label("vec_add_sized")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jne", "vec_add_scaled")
    a.jmp(VEC_ADD)
    a.label("vec_add_scaled")
    a.raw("8B 54 24 08", "mov         edx,dword ptr [esp+8]")   # b
    a.raw("83 EC 0C", "sub         esp,0Ch")
    emit_size_factor(a)
    for k in range(3):
        a.raw("D9 42 %02X" % (4 * k) if k else "D9 02", "fld         dword ptr [edx%s]" % ("+" + _imm(4 * k) if k else ""))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D9 5C 24 %02X" % (4 * k) if k else "D9 1C 24", "fstp        dword ptr [esp%s]" % ("+" + _imm(4 * k) if k else ""))
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")                          # b = the scaled copy
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")   # out
    a.call(VEC_ADD)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("C2 08 00", "ret         8")

    # The offset behind the kart: VEC_COPY (ecx = destination, the source), then the copy times
    # the size. ret 4, as VEC_COPY.
    a.label("cam_offset")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(VEC_COPY)
    a.raw("59", "pop         ecx")
    a.call("cam_size")
    a.jmp_short("vec_scale_ecx")

    # The shield's scale (KITEM_SCALE_SITE, esi = the car, ecx = the model's scale vector):
    # VEC_COPY, then the copy times the kart's size.
    a.label("kart_copy")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(VEC_COPY)
    a.raw("59", "pop         ecx")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    # The vector at ecx times eax / SIZE_STD; eax = ecx. ret 4 (VEC_COPY's).
    a.label("vec_scale_ecx")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "vec_scale_ecx_done")
    emit_size_factor(a)
    for k in range(3):
        a.raw("D9 41 %02X" % (4 * k) if k else "D9 01", "fld         dword ptr [ecx%s]" % ("+" + _imm(4 * k) if k else ""))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D9 59 %02X" % (4 * k) if k else "D9 19", "fstp        dword ptr [ecx%s]" % ("+" + _imm(4 * k) if k else ""))
    a.raw("DD D8", "fstp        st(0)")
    a.label("vec_scale_ecx_done")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("C2 04 00", "ret         4")

    # The siren's flashing light of a car (KITEM_LIGHT_SITE, in place of mov [esi+314h],eax at the
    # Car load, eax = the car's copy of the model): stored, then its scale (model +2Ch) times the
    # kart's size. Keeps every register.
    a.label("kart_light")
    a.raw("89 86 " + _le(CAR_LIGHT), "mov         dword ptr [esi+%08Xh],eax" % CAR_LIGHT)
    a.raw("60", "pushad")
    a.raw("8D 48 %02X" % MODEL_SCALE, "lea         ecx,[eax+%s]" % _imm(MODEL_SCALE))
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_light_done")
    emit_size_factor(a)
    for k in range(3):
        a.raw("D9 41 %02X" % (4 * k) if k else "D9 01", "fld         dword ptr [ecx%s]" % ("+" + _imm(4 * k) if k else ""))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D9 59 %02X" % (4 * k) if k else "D9 19", "fstp        dword ptr [ecx%s]" % ("+" + _imm(4 * k) if k else ""))
    a.raw("DD D8", "fstp        st(0)")
    a.label("kart_light_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The shadow (KSHADOW_SITE, in place of mov eax,[esp+5Ch]; mov ecx,edi in the car update,
    # esi = car): the radius of the model's bounding sphere, which sets the area the projected
    # shadow covers, times the kart's size (the sphere's centre goes through the scaled frame
    # already; with the radius as it was, the shadow of a big kart was cut off).
    a.label("kart_shadow")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_shadow_done")
    emit_size_factor(a)
    a.raw("D8 4C 24 60", "fmul        dword ptr [esp+60h]")
    a.raw("D9 5C 24 60", "fstp        dword ptr [esp+60h]")
    a.label("kart_shadow_done")
    a.raw("8B 44 24 60", "mov         eax,dword ptr [esp+60h]")
    a.raw("8B CF", "mov         ecx,edi")
    a.raw("C3", "ret")

    # The computer karts' planner puts a box around every other kart to steer round it (KOBST_SITE,
    # in place of mov dword ptr [esp+5Ch],0.3 in fn 0x439740; esi = the other kart): 3 units
    # long ([esp+18h], [esp+58h], in laps), from [esp+50h], and 0.3 road widths wide from st0 = its
    # lateral - 0.15. For a kart of size s the box is s times as long and wide, round the same
    # middle. Clobbers eax (the caller loads it again).
    a.label("kart_obst")
    a.raw("C7 44 24 60 " + _le(KOBST_WIDTH_BITS), "mov         dword ptr [esp+60h],%s" % _imm(KOBST_WIDTH_BITS))
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_obst_done")
    a.raw("50", "push        eax")                           # [esp]: scratch; the caller's [esp+X] at [esp+X+8]
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("C7 04 24 " + _le(SIZE_STD), "mov         dword ptr [esp],%s" % _imm(SIZE_STD))
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")         # s, left
    a.raw("D9 44 24 64", "fld         dword ptr [esp+64h]")     # w
    a.raw("D8 C9", "fmul        st,st(1)")                  # w s
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 64 24 64", "fsub        dword ptr [esp+64h]")     # w s - w, w s, s, left
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("D9 5C 24 64", "fstp        dword ptr [esp+64h]")     # the width w s; s, left
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    a.raw("D9 E8", "fld1")
    a.raw("D8 C0", "fadd        st,st(0)")
    a.raw("DE F9", "fdivp       st(1),st")                  # d = (w s - w) / 2, s, left
    a.raw("D9 CA", "fxch        st(2)")
    a.raw("D8 E2", "fsub        st,st(2)")                  # left - d, s, d
    a.raw("D9 CA", "fxch        st(2)")
    a.raw("DD D8", "fstp        st(0)")                     # s, left
    a.raw("D9 44 24 20", "fld         dword ptr [esp+20h]")     # L
    a.raw("D8 C9", "fmul        st,st(1)")                  # L s
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 64 24 20", "fsub        dword ptr [esp+20h]")
    a.raw("D9 E8", "fld1")
    a.raw("D8 C0", "fadd        st,st(0)")
    a.raw("DE F9", "fdivp       st(1),st")                  # h = (L s - L) / 2, L s, s, left
    a.raw("D9 44 24 58", "fld         dword ptr [esp+58h]")
    a.raw("D8 E1", "fsub        st,st(1)")
    a.raw("D9 5C 24 58", "fstp        dword ptr [esp+58h]")     # the start - h
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 54 24 20", "fst         dword ptr [esp+20h]")
    a.raw("D9 5C 24 60", "fstp        dword ptr [esp+60h]")     # the length L s
    a.raw("DD D8", "fstp        st(0)")                     # left
    a.raw("58", "pop         eax")
    a.label("kart_obst_done")
    a.raw("C3", "ret")

    # Items and item boxes reach a kart by distance (KITEM_LEN_SITES): VEC_LENGTH of the vector
    # d = car - item (ecx), against a fixed reach. The reach is the item's part plus the kart's
    # part, and only the kart's part grows with the size; the car's centre sits h s above the
    # road. So for a kart of size s the length is taken to the centre at the height of a kart of
    # normal size (d's height - h f (s - 1); f = 0.25 where the site weights the height so), and
    # then shortened by KITEM_KART (s - 1): the same as a reach + KITEM_KART (s - 1). The car: edi
    # (Glibberkugel, Wurfloch), esi (Fakebox, X-Feld), the rocket's target [esi+6Ch], or car ebp
    # of the race's list (item box). Keeps every register but eax (the sites test the flags with
    # fnstsw ax next) and the vector.
    h1, hq = _f32_bits(KITEM_CENTRE_H), _f32_bits(KITEM_CENTRE_H * 0.25)
    for label, load, hf in (("item_len_edi", ("8B C7", "mov         eax,edi"), h1),
                            ("item_len_edi_q", ("8B C7", "mov         eax,edi"), hq),
                            ("item_len_esi", ("8B C6", "mov         eax,esi"), h1),
                            ("item_len_rocket", ("8B 46 %02X" % ROCKET_TARGET, "mov         eax,dword ptr [esi+%s]" % _imm(ROCKET_TARGET)), hq)):
        a.label(label)
        a.raw("68 " + _le(hf), "push        %s" % _imm(hf))
        a.raw(*load)
        a.jmp_short("item_len_sized")
    a.label("item_len_box")
    a.raw("68 " + _le(h1), "push        %s" % _imm(h1))
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call(RACE_GET)
    a.raw("8B 40 %02X" % RACE_CARS, "mov         eax,dword ptr [eax+%s]" % _imm(RACE_CARS))
    a.raw("8B 04 A8", "mov         eax,dword ptr [eax+ebp*4]")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    ins(a, f"test eax,eax; je item_len_std; call kart_size_of; cmp eax,{SIZE_BOX_MIN}; jae item_len_pct; mov eax,{SIZE_BOX_MIN}; jmp item_len_pct")
    a.label("item_len_sized")                               # eax = the car, [esp] = h f
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "item_len_std")
    a.call("kart_size_of")
    a.label("item_len_pct")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "item_len_std")
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("C7 04 24 " + _le(SIZE_STD), "mov         dword ptr [esp],%s" % _imm(SIZE_STD))
    a.raw("DA 24 24", "fisub       dword ptr [esp]")
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")         # s - 1
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 4C 24 04", "fmul        dword ptr [esp+4]")       # h f (s - 1), s - 1
    a.raw("FF 71 04", "push        dword ptr [ecx+4]")       # d's height, given back below
    a.raw("D8 69 04", "fsubr       dword ptr [ecx+4]")
    a.raw("D9 59 04", "fstp        dword ptr [ecx+4]")
    a.call(VEC_LENGTH)                                      # the length, s - 1
    a.raw("8F 41 04", "pop         dword ptr [ecx+4]")
    a.raw("D9 C9", "fxch        st(1)")
    a.raw("C7 04 24 " + _le(_f32_bits(KITEM_KART)), "mov         dword ptr [esp],%s" % _imm(_f32_bits(KITEM_KART)))
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("D8 24 24", "fsub        dword ptr [esp]")         # the length - KITEM_KART (s - 1)
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C3", "ret")
    a.label("item_len_std")
    a.raw("83 C4 04", "add         esp,4")
    a.jmp(VEC_LENGTH)

    # The offset's length (the camera's longest distance): VEC_LENGTH, times the size.
    a.label("cam_length")
    a.call(VEC_LENGTH)
    a.call("cam_size")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "cam_length_done")
    emit_size_factor(a)
    a.raw("DE C9", "fmulp       st(1),st")
    a.label("cam_length_done")
    a.raw("C3", "ret")

    # The ball that keeps the camera near while it touches something (KCAM_BALL_SITE, in place of
    # the call of CAM_BALL: position, 0, radius): for a small kart its radius times the camera's
    # size, or it touches the road under the camera and the camera never goes back
    # (model.kart_camera_ball).
    a.label("cam_ball")
    a.call("cam_size")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jae", "cam_ball_done")
    emit_size_factor(a)
    a.raw("D8 4C 24 0C", "fmul        dword ptr [esp+0Ch]")
    a.raw("D9 5C 24 0C", "fstp        dword ptr [esp+0Ch]")
    a.label("cam_ball_done")
    a.raw("8B CE", "mov         ecx,esi")
    a.jmp(CAM_BALL)

    # The way back of this frame in st(0) plus the distance (KCAM_GROW_SITE, its own instruction
    # at the end): for a big kart times its size, so its camera needs the time of a stock one
    # for the longer way. eax is free there.
    a.label("cam_grow")
    a.call("cam_size")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jbe", "cam_grow_done")
    emit_size_factor(a)
    a.raw("DE C9", "fmulp       st(1),st")
    a.label("cam_grow_done")
    a.raw("D8 86 AC 00 00 00", "fadd        dword ptr [esi+000000ACh]")
    a.raw("C3", "ret")

    # A wall pulled the camera in (KCAM_NEAR_SITE): the distance +ACh is at most 0.5, times the size of a big kart. Above
    # SIZE_FINE percent it stays where the wall lets it be: in the tunnels such a camera touches walls and the ceiling all
    # the time, and each touch put it into the driver's back (#41, user 2026-12-30).
    a.label("cam_near")
    a.call("cam_size")
    ins(a, f"cmp eax,{SIZE_FINE}; jbe cam_near_std")
    a.jmp(KCAM_NEAR_NEXT)
    a.label("cam_near_std")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jae", "cam_near_big")
    a.raw("B8 " + _le(SIZE_STD), "mov         eax,%s" % _imm(SIZE_STD))
    a.label("cam_near_big")
    a.raw("D1 E8", "shr         eax,1")
    emit_size_factor(a)
    a.raw("D8 96 AC 00 00 00", "fcom        dword ptr [esi+000000ACh]")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("je", "cam_near_keep")
    a.raw("D9 96 AC 00 00 00", "fst         dword ptr [esi+000000ACh]")
    a.label("cam_near_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.jmp(KCAM_NEAR_NEXT)

    # The surface's drag (KSIZE_DRAG_SITE, edi = the vehicle): |v|^2 x X as the 12 bytes it
    # replaces, times the strength (mass) of the car whose vehicle it is (CAR_MANAGER's list). Clobbers eax,
    # ecx, edx (the code after the site loads them again).
    a.label("kart_drag")
    a.raw("D9 44 24 28", "fld         dword ptr [esp+28h]")
    a.raw("D8 4C 24 28", "fmul        dword ptr [esp+28h]")
    a.raw("D8 4C 24 3C", "fmul        dword ptr [esp+3Ch]")
    a.raw("8B C7", "mov         eax,edi")
    a.call("kart_of_vehicle")
    a.jcc_short("je", "kart_drag_done")
    a.call("kart_str_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_drag_done")
    emit_size_factor(a)
    a.raw("DE C9", "fmulp       st(1),st")
    a.label("kart_drag_done")
    a.raw("C3", "ret")

    # The steering (KSTEER_SITE, in place of fptan; fstp st(0); fld st(0) in the vehicle's steering
    # function, esi = the vehicle, st0 = the wheel angle in radians, already smaller at speed): the
    # tangent of the angle, times the kart's size, twice on the stack. A kart s times as long follows
    # a path 1/s as curved at the same angle (tangent / wheelbase), so with s x the tangent
    # every size drives the same path at every angle and speed (model.kart_steer). Clobbers ecx, edx.
    a.label("kart_steer")
    a.raw("D9 F2", "fptan")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("50", "push        eax")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_of_vehicle")
    a.jcc_short("je", "kart_steer_done")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_steer_done")
    emit_size_factor(a)
    a.raw("DE C9", "fmulp       st(1),st")
    a.label("kart_steer_done")
    a.raw("58", "pop         eax")
    a.raw("D9 C0", "fld         st(0)")
    a.raw("C3", "ret")

    # A tiny kart (UPRIGHT_SITE): more of the upright torque F x (-up.z, 0, up.x) round its forward axis f (model.upright_roll):
    # the torque edx += f x (f . that) x ((KSIZE_LIGHT / size)^3 - 1). Clobbers eax, ecx, edx, which the game loads again.
    a.label("upright_roll")
    ins(a, "mov [edx+8],eax; fstp st(0); push edx; mov eax,edi; call kart_of_vehicle; je upright_roll_out; call kart_size_of",
        f"cmp eax,{KSIZE_LIGHT}; jae upright_roll_out; push eax; push {KSIZE_LIGHT}")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    ins(a, "pop ecx; fidiv [esp]; pop eax")
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 C9", "fmul        st,st(1)")
    a.raw("DE C9", "fmulp       st(1),st")
    ins(a, "fld1")
    a.raw("DE E9", "fsubp       st(1),st")
    ins(a, f"fmul [esi+{VEH_UPRIGHT}]; mov ecx,[edi+{VEH_FRAME}]; mov edx,[esp]")
    ins(a, "fld [ecx+0x20]; fmul [ecx+0x18]; fld [ecx+0x28]; fmul [ecx+0x10]")
    a.raw("DE E9", "fsubp       st(1),st")
    a.raw("DE C9", "fmulp       st(1),st")
    for k in (0, 4, 8):
        ins(a, f"fld st(0); fmul [ecx+{0x10 + k}]; fadd [edx+{k}]; fstp [edx+{k}]")
    ins(a, "fstp st(0); upright_roll_out:; pop edx; ret")

    # What the vehicle esi touches (CONTACT_SITES; ebp = the contacts, [esp+14h] here = the shape): eax = the length of its list, or
    # CONTACT_MAX (no more goes into it) for water or a border far below a big kart (model.contact_deep). Clobbers ecx, edx.
    a.label("contact_deep")
    ins(a, "mov eax,esi; call kart_of_vehicle; je contact_deep_list; call kart_size_of",
        f"cmp eax,{SIZE_FINE}; jbe contact_deep_list; push eax; push [esp+24]")
    a.call(TRACK_OBJECT)
    ins(a, "mov ecx,eax")
    a.call(MESH_KIND)
    ins(a, f"cmp eax,{WATER_KIND}; pop eax; jb contact_deep_list")
    emit_size_factor(a)
    ins(a, "push ebp; call tune_base")
    a.raw("D8 8D " + _le(tdisp(a, "deep_room")), "fmul        dword ptr [ebp+%08Xh]" % tdisp(a, "deep_room"))
    ins(a, f"pop ebp; mov ecx,[esi+0x10]; mov ecx,[ecx+8]; fadd [ebp+{CONTACT_Y}]; fsub [ecx+0x34]")
    ins(a, "push eax; fstp [esp]; pop ecx; test ecx,ecx; js contact_deep_far", "contact_deep_list:; mov eax,[esi+0x2BC]; ret",
        f"contact_deep_far:; mov eax,{CONTACT_MAX}; ret")

    # eax = a vehicle -> eax = its car, or 0 (the vehicle has no pointer to it: the car list of
    # CarManager is searched), also when no sizes count in this race. Flags: ZF = none. Clobbers ecx, edx.
    a.label("kart_of_vehicle")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "ecx", CAR_MANAGER)
    t_mov(a, "eax", "km_szon")
    a.raw("5D", "pop         ebp")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_of_vehicle_done")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "kart_of_vehicle_done")
    a.raw("8B 51 14", "mov         edx,dword ptr [ecx+14h]")    # end of the car list
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.label("kart_of_vehicle_next")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("3B CA", "cmp         ecx,edx")
    a.jcc_short("jae", "kart_of_vehicle_done")
    a.raw("8B 01", "mov         eax,dword ptr [ecx]")
    a.raw("83 C1 04", "add         ecx,4")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_of_vehicle_next")
    a.raw("39 78 %02X" % CAR_VEHICLE, "cmp         dword ptr [eax+%s],edi" % _imm(CAR_VEHICLE))
    a.jcc_short("jne", "kart_of_vehicle_next")
    a.label("kart_of_vehicle_done")
    a.raw("5F", "pop         edi")
    a.raw("85 C0", "test        eax,eax")
    a.raw("C3", "ret")
