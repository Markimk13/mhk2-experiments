"""The size of a kart (issue #41 point 4, a first step of #19): "Größe" of "Figuren" per character
and the row "Du" for the human players' karts, 50 to 200 %. It changes the drawn model (kart and
driver), the kart's physics (its geometry, wheels, mass and drive: KSIZE_SCALED) and the player's
camera, so a kart of any size stands on its wheels and is as quick as at 100 %. The sizes count only with "Pro Figur" on and in races with computer karts
(kart_size_on), so time trials, challenges and their phantoms stay as they were.

At the race start kart_size_pick writes each kart's size into km_size (model.kart_size). Before
the Car load builds the physics objects, kart_scale multiplies the kart's values
(model.kart_scaled); after the body got its mass and inertia, kart_box sets the inertia to the stock
one times the size (model.kart_inertia). kart_frame and kart_lod scale the models' root frames
where the car update places them, in every frame; cam_focus, cam_offset and cam_length move the
player's camera back and up by the size. Addresses: consts/game.py, KSIZE_*, KCAM_*.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *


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
    # 0x40943E reads, is set again later in the setup, also in a time trial), "Pro Figur" on
    # (opp_perchar) and the sizes' marker in the save (without it every size is 100 %).
    # Keeps every register.
    a.label("kart_size_on")
    a.raw("50", "push        eax")
    t_store(a, "km_szon", 0)
    a.raw("B8 " + _le(KARTS_MAX), "mov         eax,%s" % _imm(KARTS_MAX))   # every kart SIZE_STD first, so no
    disp = tdisp(a, "km_size") - 1                         # byte of an earlier race stays (the phantom car)
    a.label("kart_size_on_std")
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
    a.call("opp_perchar")
    a.jcc_short("jne", "kart_size_on_done")
    a.raw("81 B8 %s %s" % (_le(CHARS_SIZE_MARK), _le(CHARS_SIZE_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_SIZE_MARK, _imm(CHARS_SIZE_MAGIC)))
    a.jcc_short("jne", "kart_size_on_done")
    t_store(a, "km_szon", 1)
    a.label("kart_size_on_done")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The size of a kart at the race start (model.kart_size): eax = the kart number, edx = its
    # character (kart_pick), ebp = tune_T. Into km_size: SIZE_STD unless km_szon; then a human
    # player's kart the row "Du", a computer kart the "Größe" of its character; a value outside
    # SIZE_ROW counts as SIZE_STD. Keeps every register.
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
    a.jcc_short("je", "kart_size_pick_store")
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
    a.raw("83 F9 %02X" % SIZE_ROW[0], "cmp         ecx,%s" % _imm(SIZE_ROW[0]))
    a.jcc_short("jl", "kart_size_pick_std")
    a.raw("81 F9 " + _le(SIZE_ROW[1]), "cmp         ecx,%s" % _imm(SIZE_ROW[1]))
    a.jcc_short("jle", "kart_size_pick_store")
    a.label("kart_size_pick_std")
    a.raw("B9 " + _le(SIZE_STD), "mov         ecx,%s" % _imm(SIZE_STD))
    a.label("kart_size_pick_store")
    disp = tdisp(a, "km_size")
    a.raw("88 8C 1D " + _le(disp), "mov         byte ptr [ebp+ebx+%08Xh],cl" % disp)
    a.label("kart_size_pick_done")
    a.raw("5B", "pop         ebx")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The size of a car in percent: eax = car -> eax = km_size of its kart number (SIZE_STD for
    # a car that is no kart of the race, or one the race start did not reach). Keeps the others.
    a.label("kart_size_of")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 80 " + _le(CAR_KART_NUMBER), "mov         eax,dword ptr [eax+%08Xh]" % CAR_KART_NUMBER)
    a.raw("83 F8 %02X" % KARTS_MAX, "cmp         eax,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "kart_size_of_std")
    disp = tdisp(a, "km_size")
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "kart_size_of_done")
    a.label("kart_size_of_std")
    a.raw("B8 " + _le(SIZE_STD), "mov         eax,%s" % _imm(SIZE_STD))
    a.label("kart_size_of_done")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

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
    # car): for a size other than 100 % the values of KSIZE_SCALED times s (model.kart_scaled).
    # The Car load reads them again from karts.txt for every race. Clobbers every register but
    # esi (tune_apply saves them).
    a.label("kart_scale")
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_scale_done")
    emit_size_factor(a)                                     # st0 = s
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
    a.raw("80 7F 03 00", "cmp         byte ptr [edi+3],0")    # 0: times s, 1: divided by s
    a.jcc_short("jne", "kart_scale_div")
    a.raw("D8 C9", "fmul        st,st(1)")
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
    a.raw("DD D8", "fstp        st(0)")
    a.label("kart_scale_done")
    a.raw("C3", "ret")

    # The Car load gives the body its mass and inertia (KSIZE_MASS_SITE, in place of the call of
    # BODY_MASS with its three arguments; esi = car, edi = the body): first that call, from the
    # geometry kart_scale has made s times as big and the mass s times as heavy (inertia x s^3);
    # then for a size other than 100 % the inertia divided by s, so it is the stock one x s^2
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
    # eax = the size of the car the camera follows ([esi+CAM_TARGET], a Car by its vtable), or
    # SIZE_STD. Keeps the other registers.
    a.label("cam_size")
    a.raw("8B 86 " + _le(CAM_TARGET), "mov         eax,dword ptr [esi+%08Xh]" % CAM_TARGET)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "cam_size_std")
    a.raw("81 38 " + _le(CAR_VTABLE), "cmp         dword ptr [eax],%s" % _imm(CAR_VTABLE))
    a.jcc_short("jne", "cam_size_std")
    a.jmp("kart_size_of")
    a.label("cam_size_std")
    a.raw("B8 " + _le(SIZE_STD), "mov         eax,%s" % _imm(SIZE_STD))
    a.raw("C3", "ret")

    # The focus point: VEC_ADD (ecx = the car's position; out, b = the focus point) with b times
    # the size. ret 8, as VEC_ADD.
    a.label("cam_focus")
    a.call("cam_size")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jne", "cam_focus_scaled")
    a.jmp(VEC_ADD)
    a.label("cam_focus_scaled")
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
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "cam_offset_done")
    emit_size_factor(a)
    for k in range(3):
        a.raw("D9 41 %02X" % (4 * k) if k else "D9 01", "fld         dword ptr [ecx%s]" % ("+" + _imm(4 * k) if k else ""))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D9 59 %02X" % (4 * k) if k else "D9 19", "fstp        dword ptr [ecx%s]" % ("+" + _imm(4 * k) if k else ""))
    a.raw("DD D8", "fstp        st(0)")
    a.label("cam_offset_done")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("C2 04 00", "ret         4")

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

    # The surface's drag (KSIZE_DRAG_SITE, edi = the vehicle): |v|^2 x X as the 12 bytes it
    # replaces, times the size of the car whose vehicle it is (CAR_MANAGER's list). Clobbers eax,
    # ecx, edx (the code after the site loads them again).
    a.label("kart_drag")
    a.raw("D9 44 24 28", "fld         dword ptr [esp+28h]")
    a.raw("D8 4C 24 28", "fmul        dword ptr [esp+28h]")
    a.raw("D8 4C 24 3C", "fmul        dword ptr [esp+3Ch]")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "ecx", CAR_MANAGER)
    t_mov(a, "eax", "km_szon")                              # no sizes in this race: done
    a.raw("5D", "pop         ebp")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_drag_done")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "kart_drag_done")
    a.raw("8B 51 14", "mov         edx,dword ptr [ecx+14h]")    # end of the car list
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.label("kart_drag_next")
    a.raw("3B CA", "cmp         ecx,edx")
    a.jcc_short("jae", "kart_drag_done")
    a.raw("8B 01", "mov         eax,dword ptr [ecx]")
    a.raw("83 C1 04", "add         ecx,4")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_drag_next")
    a.raw("39 78 %02X" % CAR_VEHICLE, "cmp         dword ptr [eax+%s],edi" % _imm(CAR_VEHICLE))
    a.jcc_short("jne", "kart_drag_next")
    a.call("kart_size_of")
    a.raw("3D " + _le(SIZE_STD), "cmp         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("je", "kart_drag_done")
    emit_size_factor(a)
    a.raw("DE C9", "fmulp       st(1),st")
    a.label("kart_drag_done")
    a.raw("C3", "ret")
