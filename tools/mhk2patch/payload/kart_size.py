"""The size of a kart (issue #41 point 4, a first step of #19): "Größe" of "Figuren" per character
and the row "Du" for the human players' karts, 50 to 200 %. It changes the drawn model (kart and
driver) and the chassis box of the collision, nothing else: mass, inertia, wheels, suspension and
handling stay. The sizes count only with "Pro Figur" on and in races with computer karts
(kart_size_on), so time trials, challenges and their phantoms stay as they were.

At the race start kart_size_pick writes each kart's size into km_size (model.kart_size). The Car
load gives the body its mass and inertia from the stock geometry, then kart_box enlarges the box
(model.kart_box) and has the aggregate's bound computed again. kart_frame and kart_lod scale the
models' root frames where the car update places them, in every frame. Addresses: consts/game.py, KSIZE_*.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *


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

    # The Car load gives the body its mass and inertia (KSIZE_MASS_SITE, in place of the call of
    # BODY_MASS with its three arguments; esi = car, ebp = the collision aggregate): first that
    # call, from the stock geometry; then for a size other than 100 % the chassis box (primitive 4)
    # gets its half extents and centre (model.kart_box) and the aggregate's bound is computed
    # again (AGG_BOUND). Returns BODY_MASS's st(0); keeps every register.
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
    a.raw("83 EC 08", "sub         esp,8")
    a.raw("DD 1C 24", "fstp        qword ptr [esp]")         # BODY_MASS's result, for later
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("C7 04 24 " + _le(100), "mov         dword ptr [esp],64h")
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")        # st0 = the factor s
    a.raw("58", "pop         eax")
    a.raw("8B 5D 00", "mov         ebx,dword ptr [ebp]")     # the aggregate's primitives
    a.raw("81 C3 " + _le(AGG_BOX), "add         ebx,%s" % _imm(AGG_BOX))
    for k in range(3):                                       # half extents * s
        a.raw("D9 86 " + _le(CAR_CHASSIS_SIZE + 4 * k), "fld         dword ptr [esi+%08Xh]" % (CAR_CHASSIS_SIZE + 4 * k))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D9 5B %02X" % (PRIM_DIMS + 4 * k), "fstp        dword ptr [ebx+%s]" % _imm(PRIM_DIMS + 4 * k))
    for k in (0, 2):                                         # centre x, z * s
        a.raw("D9 86 " + _le(CAR_CHASSIS_POS + 4 * k), "fld         dword ptr [esi+%08Xh]" % (CAR_CHASSIS_POS + 4 * k))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D9 5B %02X" % (PRIM_POS + 4 * k), "fstp        dword ptr [ebx+%s]" % _imm(PRIM_POS + 4 * k))
    hy = CAR_CHASSIS_SIZE + 4                                # centre y: the bottom stays
    a.raw("D9 86 " + _le(hy), "fld         dword ptr [esi+%08Xh]" % hy)
    a.raw("D8 C9", "fmul        st,st(1)")
    a.raw("D8 86 " + _le(CAR_CHASSIS_POS + 4), "fadd        dword ptr [esi+%08Xh]" % (CAR_CHASSIS_POS + 4))
    a.raw("D8 A6 " + _le(hy), "fsub        dword ptr [esi+%08Xh]" % hy)
    a.raw("D9 5B %02X" % (PRIM_POS + 4), "fstp        dword ptr [ebx+%s]" % _imm(PRIM_POS + 4))
    a.raw("DD D8", "fstp        st(0)")
    a.raw("55", "push        ebp")
    a.call(AGG_BOUND)
    a.raw("83 C4 04", "add         esp,4")
    a.raw("DD 04 24", "fld         qword ptr [esp]")
    a.raw("83 C4 08", "add         esp,8")
    a.label("kart_box_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")
