"""Kart physics: the class factor and pull of the new classes, the tuning values in the kart,
gravity, grip and downforce, and the switch "60-FPS-Fahrphysik".
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def emit_engine_sound(a):
    """The engine sound of the new classes: the 150 cc sample (engine_sound)."""
    # -- engine sound: three samples (50/100/150), the new classes reuse the 150 one ---
    a.label("engine_sound")
    a.raw("83 FF 02", "cmp         edi,2")
    a.jcc_short("jbe", "engine_sound_ok")
    a.raw("BF 02 00 00 00", "mov         edi,2")
    a.label("engine_sound_ok")
    a.raw("8B 44 BC 18", "mov         eax,dword ptr [esp+edi*4+18h]")
    a.raw("53", "push        ebx")
    a.jmp(0x0042FC19)


def emit_class_factor(a):
    """The class factor of the kart physics (class_factor), the tuning values in a kart that is
    built (tune_apply) and the world's gravity at every race start (world_gravity)."""
    # -- kart physics: class factor (diff ratio /= f, torque curve *= f) -------
    a.label("class_factor")
    a.raw("DD D8", "fstp        st(0)")           # drop the stock default (1.3) loaded just before
    a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("je", "class_factor_tuning")
    a.raw("83 F8 04", "cmp         eax,4")
    a.jcc_short("jbe", "class_factor_ok")
    a.raw("B8 02 00 00 00", "mov         eax,2")
    a.label("class_factor_ok")
    a.call("class_factor_pc")                 # position independent table access
    a.label("class_factor_pc")
    a.raw("5A", "pop         edx")
    table_disp = (a.later("class_factor_table") - a.labels["class_factor_pc"]) & 0xFFFFFFFF
    a.raw("D9 84 82 " + _le(table_disp), "fld         dword ptr [edx+eax*4+%08Xh]" % table_disp)
    a.jmp(0x00437742)
    a.label("class_factor_tuning")                # the tuning class: its own "Übersetzung"
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.call("tune_defaults")
    t_mov(a, "eax", GP_POINTER)
    a.raw("DB 80 " + _le(TUNE_VALUES), "fild        dword ptr [eax+%08Xh]" % TUNE_VALUES)
    disp = tdisp(a, "hundredth")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
    a.raw("5D", "pop         ebp")
    a.jmp(0x00437742)

    # In place of the call that drops the kart's physics objects before they are built
    # again from the values just read (ecx = car): the tuning class scales some of them.
    a.label("tune_apply")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "tune_apply_done")
    t_lea(a, "edi", "tune_apply_table")
    a.label("tune_apply_next")
    a.raw("0F B6 07", "movzx       eax,byte ptr [edi]")              # value number, 0 ends the list
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "tune_apply_done")
    a.raw("DB 84 83 " + _le(TUNE_VALUES), "fild        dword ptr [ebx+eax*4+%08Xh]" % TUNE_VALUES)
    disp = tdisp(a, "hundredth")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)   # percent -> factor
    a.raw("0F B7 47 01", "movzx       eax,word ptr [edi+1]")         # offset in the car
    a.raw("D8 0C 06", "fmul        dword ptr [esi+eax]")
    a.raw("D9 1C 06", "fstp        dword ptr [esi+eax]")
    a.raw("83 C7 03", "add         edi,3")
    a.jmp_short("tune_apply_next")
    a.label("tune_apply_done")
    a.call("kart_scale")                          # the kart's size (payload/kart_size.py)
    a.raw("61", "popad")
    a.jmp(CAR_REBUILD)

    # In place of the call of RwPhysics::Init at every race start (ecx = the physics manager):
    # the new world's gravity is scaled by "Schwerkraft" of the tab "Strecke" in a championship (track_grav, every class), else
    # in the tuning class by its own "Schwerkraft". A challenge and a time trial know only the second one.
    a.label("world_gravity")
    a.call(PHYS_INIT)
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "world_gravity_done")
    a.call("item_factor")
    ins(a, "mov eax,ebx; call tune_defaults")      # a save from before 1.7 gets its gravity first
    ins(a, "xor ecx,ecx; cmp [ebx+28],1; je world_gravity_champ; cmp [ebx+28],3; jne world_gravity_class",
        "world_gravity_champ:; mov eax,ebx; call track_grav; test ecx,ecx; jne world_gravity_class; call track_var_now; mov ecx,eax; shr ecx,8",       # (the track file's own)
        f"world_gravity_class:; test ecx,ecx; jne world_gravity_set; cmp [ebx+16],5; jne world_gravity_done; mov ecx,[ebx+{TUNE_VALUES + 4 * (ROW_GRAVITY - 1)}]; world_gravity_set:; mov edi,ecx")
    t_mov(a, "eax", PHYS_MANAGER)
    for _ in range(2):                            # manager -> world handle -> world
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", "world_gravity_done")
        a.raw("8B 40 04", "mov         eax,dword ptr [eax+4]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "world_gravity_done")
    ins(a, "push edi; fild [esp]; pop edi")
    disp = tdisp(a, "hundredth")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
    disp = tdisp(a, "stock_gravity")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
    a.raw("D9 58 %02X" % WORLD_GRAVITY_Y, "fstp        dword ptr [eax+%s]" % _imm(WORLD_GRAVITY_Y))
    a.label("world_gravity_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_pull(a):
    """The pull of the class: thrust and traction limit (pull_mul, pull_human), and the engine
    speed of a computer kart above 100 % Tempo (speed_div)."""
    # -- kart physics: pull of the class ---------------------------------------
    # The force function multiplies the drive torque and the traction limit by the
    # vehicle's "accel factor" (1.0, or what a power-up sets). Both places call this
    # instead and get the class's pull on top. edi = vehicle; keeps every register.
    a.label("pull_mul")
    a.raw("D8 8F 68 02 00 00", "fmul        dword ptr [edi+00000268h]")      # displaced
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.call("pull_mul_pc")
    a.label("pull_mul_pc")
    a.raw("59", "pop         ecx")
    gp_disp = (GP_POINTER - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)   # GameParameters*
    a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")                 # class
    a.raw("83 F8 04", "cmp         eax,4")
    a.jcc_short("ja", "pull_mul_tuning")
    table_disp = (a.later("class_pull_table") - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("D8 8C 81 " + _le(table_disp), "fmul        dword ptr [ecx+eax*4+%08Xh]" % table_disp)
    a.jmp_short("pull_mul_opp")
    a.label("pull_mul_tuning")                    # the tuning class: its own "Motorkraft", in percent
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "pull_mul_done")
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)
    a.raw("DA 88 " + _le(TUNE_VALUES + 4), "fimul       dword ptr [eax+%08Xh]" % (TUNE_VALUES + 4))
    disp = (a.later("hundredth") - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("D8 89 " + _le(disp), "fmul        dword ptr [ecx+%08Xh]" % disp)
    # "Tempo" above 100 %, in any class: a computer kart pulls Tempo / 100 times as hard (its
    # own "Tempo" with "Pro Fahrer", #41: opp_tempo_veh)
    a.label("pull_mul_opp")
    a.call("opp_tempo_veh")
    a.raw("83 F8 64", "cmp         eax,64h")
    a.jcc_short("jle", "pull_mul_done")
    a.raw("52", "push        edx")
    a.call("pull_human")
    a.raw("5A", "pop         edx")
    a.jcc_short("je", "pull_mul_done")
    a.raw("50", "push        eax")
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")
    a.raw("58", "pop         eax")
    disp = (a.later("hundredth") - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("D8 89 " + _le(disp), "fmul        dword ptr [ecx+%08Xh]" % disp)
    a.label("pull_mul_done")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # Is edi the vehicle of a human player's kart? ecx = pull_mul_pc. Returns "equal" if it is.
    # Clobbers edx.
    a.label("pull_human")
    race_disp = (RACE_POINTER - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("8B 91 " + _le(race_disp), "mov         edx,dword ptr [ecx+%08Xh]" % race_disp)
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_no")
    a.raw("8B 52 10", "mov         edx,dword ptr [edx+10h]")             # the human players' cars
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_no")
    a.raw("52", "push        edx")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")                   # player 1
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_2")
    a.raw("3B 7A 44", "cmp         edi,dword ptr [edx+44h]")
    a.jcc_short("jne", "pull_human_2")
    a.raw("5A", "pop         edx")                                       # (keeps "equal")
    a.raw("C3", "ret")
    a.label("pull_human_2")
    a.raw("5A", "pop         edx")
    a.raw("8B 52 04", "mov         edx,dword ptr [edx+4]")               # player 2, if taking part
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_no")
    a.raw("80 BA 08 03 00 00 00", "cmp         byte ptr [edx+00000308h],0")
    a.jcc_short("je", "pull_human_no")
    a.raw("3B 7A 44", "cmp         edi,dword ptr [edx+44h]")
    a.raw("C3", "ret")
    a.label("pull_human_no")
    a.raw("83 CA 01", "or          edx,1")                              # "not equal"
    a.raw("C3", "ret")

    # In place of "fdiv dword ptr [edi+26Ch]" in the force function (engine speed / the vehicle's
    # top speed factor, edi = vehicle): "Tempo" above 100 % also raises the computer karts' top
    # speed, by the factor 1 + OPP_SPEED_K * (Tempo - 100) / 100 (issue #15; the kart's own "Tempo"
    # with "Pro Fahrer", #41). Keeps every register.
    a.label("speed_div")
    a.raw("D8 B7 6C 02 00 00", "fdiv        dword ptr [edi+0000026Ch]")      # displaced
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call("opp_tempo_veh")
    a.raw("83 F8 64", "cmp         eax,64h")
    a.jcc_short("jle", "speed_div_done")
    a.call("speed_div_pc")
    a.label("speed_div_pc")
    a.raw("59", "pop         ecx")
    diff = (a.labels["pull_mul_pc"] - a.labels["speed_div_pc"]) & 0xFFFFFFFF
    a.raw("81 C1 " + _le(diff), "add         ecx,%s" % _imm(diff))   # pull_human wants ecx = pull_mul_pc
    a.call("pull_human")
    a.jcc_short("je", "speed_div_done")
    a.raw("83 E8 64", "sub         eax,64h")
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mem(a, "D8", 1, "opp_speed_k", "fmul        dword ptr %s")
    t_mem(a, "D8", 0, "ch_one", "fadd        dword ptr %s")
    a.raw("5D", "pop         ebp")
    a.raw("DE F9", "fdivp       st(1),st")
    a.label("speed_div_done")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")


def emit_grip(a):
    """More grip does not lift the nose more (issue #25; drive_grip)."""
    # -- kart physics: more grip does not lift the nose more (issue #25) -------------
    # The drive is a force along the kart's forward axis at each driven wheel (0x43FB71, the
    # call of AddForceAtPosition 0x4D6A00). Its point lies below the centre of mass, so the force
    # also turns the nose up, in proportion to the force. The force is the engine's, cut at the
    # tyres' traction T (0x43FAF4: roll friction x wheel load x ...). "Haftung" above 100 %
    # raises T, so more of the engine's force got through and lifted the nose: the kart did
    # wheelies and was slower after the start than with 100 %. In place of that call, in the
    # tuning class with Haftung h > 100 %: the torque is that of a force cut at T * 100 / h,
    # the traction at 100 %. The point moves along the up axis towards the centre of mass by
    # 1 - r of its height, r = min(1, T * 100 / (h * |force|)). The push stays the same, and
    # the pull lifts the nose as before.
    # cdecl as the original: [esp+4] the body (pool, index), [esp+8] the force, [esp+0Ch] the
    # point; edi = vehicle; the caller's frame starts at [esp+10h]: its [esp+10h] is +T or -T,
    # its [esp+34h] the up axis. Clobbers eax, ecx, edx (as the original).
    NOSE_LOCAL = 0x0C
    up = 0x10 + 0x34 + NOSE_LOCAL                 # the up axis, behind the locals
    # Every class, also: the power-ups' factor a = vehicle+268h above TURBO_NOSE gives r = TURBO_NOSE / a (the
    # torque of the game's Turbodose); with both, the smaller r.
    a.label("drive_grip")
    a.call("drive_grip_pc")
    a.label("drive_grip_pc")
    a.raw("59", "pop         ecx")
    a.raw("D9 E8", "fld1")                                              # r = 1
    a.raw("D9 87 " + _le(VEH_ACCEL), "fld         dword ptr [edi+%08Xh]" % VEH_ACCEL)   # a
    disp = (a.later("turbo_nose") - a.labels["drive_grip_pc"]) & 0xFFFFFFFF
    a.raw("D9 81 " + _le(disp), "fld         dword ptr [ecx+%08Xh]" % disp)   # TURBO_NOSE
    a.raw("D8 D1", "fcom        st(1)")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("je", "drive_grip_noturbo")                             # a <= TURBO_NOSE
    a.raw("DE F1", "fdivrp      st(1),st")                              # TURBO_NOSE / a
    a.raw("DD D9", "fstp        st(1)")                                 # r
    a.jmp_short("drive_grip_class")
    a.label("drive_grip_noturbo")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DD D8", "fstp        st(0)")                                 # r = 1
    a.label("drive_grip_class")
    gp_disp = (GP_POINTER - a.labels["drive_grip_pc"]) & 0xFFFFFFFF
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)   # GameParameters*
    a.raw("83 78 10 05", "cmp         dword ptr [eax+10h],5")              # the tuning class?
    a.jcc_short("jne", "drive_grip_r")
    a.raw("8B 90 " + _le(TUNE_VALUES + 8), "mov         edx,dword ptr [eax+%08Xh]" % (TUNE_VALUES + 8))
    a.raw("83 FA 64", "cmp         edx,64h")                                # Haftung > 100 %?
    a.jcc_short("jle", "drive_grip_r")
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")              # the force
    a.raw("D9 00", "fld         dword ptr [eax]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 40 04", "fld         dword ptr [eax+4]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 40 08", "fld         dword ptr [eax+8]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")                                             # |force|
    a.raw("52", "push        edx")
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")
    a.raw("5A", "pop         edx")
    disp = (a.later("hundredth") - a.labels["drive_grip_pc"]) & 0xFFFFFFFF
    a.raw("D8 89 " + _le(disp), "fmul        dword ptr [ecx+%08Xh]" % disp)   # h / 100 * |force|
    a.raw("D9 44 24 20", "fld         dword ptr [esp+20h]")
    a.raw("D9 E1", "fabs")                                              # T
    a.raw("D8 D1", "fcom        st(1)")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("jne", "drive_grip_cut")                                # T < h / 100 * |force|
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DD D8", "fstp        st(0)")
    a.jmp_short("drive_grip_r")
    a.label("drive_grip_cut")
    a.raw("DE F1", "fdivrp      st(1),st")                              # T / (h / 100 * |force|)
    a.raw("D8 D1", "fcom        st(1)")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("je", "drive_grip_keep")                                # not smaller than the turbo's r
    a.raw("DD D9", "fstp        st(1)")
    a.jmp_short("drive_grip_r")
    a.label("drive_grip_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.label("drive_grip_r")                                             # st0 = r
    a.raw("D9 E8", "fld1")
    a.raw("D8 D9", "fcomp       st(1)")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("je", "drive_grip_k")                                   # r < 1
    a.raw("DD D8", "fstp        st(0)")
    a.jmp(0x004D6A00)
    a.label("drive_grip_k")
    a.raw("D9 E8", "fld1")
    a.raw("DE E1", "fsubrp      st(1),st")                              # k = 1 - r
    a.raw("83 EC %02X" % NOSE_LOCAL, "sub         esp,%s" % _imm(NOSE_LOCAL))   # the new point
    a.raw("8B 44 24 %02X" % (4 + NOSE_LOCAL), "mov         eax,dword ptr [esp+%s]" % _imm(4 + NOSE_LOCAL))
    a.raw("8B 08", "mov         ecx,dword ptr [eax]")
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("8B 09", "mov         ecx,dword ptr [ecx]")          # the bodies' matrices
    a.raw("8B 40 04", "mov         eax,dword ptr [eax+4]")
    a.raw("C1 E0 06", "shl         eax,6")
    a.raw("03 C8", "add         ecx,eax")                      # this body's; +30h: its centre of mass
    a.raw("8B 54 24 %02X" % (0x0C + NOSE_LOCAL), "mov         edx,dword ptr [esp+%s]" % _imm(0x0C + NOSE_LOCAL))
    for i in range(3):                                         # d = (point - centre) . up
        a.raw("D9 %s" % ("02" if i == 0 else "42 %02X" % (4 * i)),
              "fld         dword ptr [edx%s]" % ("" if i == 0 else "+%s" % _imm(4 * i)))
        a.raw("D8 61 %02X" % (0x30 + 4 * i), "fsub        dword ptr [ecx+%s]" % _imm(0x30 + 4 * i))
        a.raw("D8 4C 24 %02X" % (up + 4 * i), "fmul        dword ptr [esp+%s]" % _imm(up + 4 * i))
        if i:
            a.raw("DE C1", "faddp       st(1),st")
    a.raw("DE C9", "fmulp       st(1),st")                     # k * d
    for i in range(3):                                         # new point = point - k * d * up
        a.raw("D9 44 24 %02X" % (up + 4 * i), "fld         dword ptr [esp+%s]" % _imm(up + 4 * i))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D8 %s" % ("2A" if i == 0 else "6A %02X" % (4 * i)),
              "fsubr       dword ptr [edx%s]" % ("" if i == 0 else "+%s" % _imm(4 * i)))
        a.raw("D9 5C 24 %02X" % (4 * i) if i else "D9 1C 24",
              "fstp        dword ptr [esp%s]" % ("+%s" % _imm(4 * i) if i else ""))
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("FF 74 24 %02X" % (8 + NOSE_LOCAL + 4), "push        dword ptr [esp+%s]" % _imm(8 + NOSE_LOCAL + 4))
    a.raw("FF 74 24 %02X" % (4 + NOSE_LOCAL + 8), "push        dword ptr [esp+%s]" % _imm(4 + NOSE_LOCAL + 8))
    a.call(0x004D6A00)
    a.raw("83 C4 %02X" % (0x0C + NOSE_LOCAL), "add         esp,%s" % _imm(0x0C + NOSE_LOCAL))
    a.raw("C3", "ret")


def emit_downforce(a):
    """The tuning class limits its downforce (downforce_cap)."""
    # -- kart physics: the tuning class limits its downforce ----------------------
    # The force function pushes the chassis along its own "down" with coefficient * (forward
    # speed)^2, in the air as well. In place of loading the coefficient (st0 = forward speed,
    # edi = vehicle, the chassis' up axis in world coordinates at [esp+3Ch] of the caller):
    # in the tuning class the speed is limited to DOWNFORCE_SPEED * sqrt(Gewicht / Anpressdruck)
    # first, to DOWNFORCE_SPEED_AIR * ... while no wheel touches the ground, and to zero
    # while the kart is tilted further than DOWNFORCE_UPRIGHT allows. Only the square of the
    # speed is used afterwards, so its sign does not matter. Keeps every register.
    a.label("downforce_cap")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.call("downforce_cap_pc")
    a.label("downforce_cap_pc")
    a.raw("59", "pop         ecx")
    gp_disp = (GP_POINTER - a.labels["downforce_cap_pc"]) & 0xFFFFFFFF
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)   # GameParameters*
    a.raw("83 78 10 05", "cmp         dword ptr [eax+10h],5")
    a.jcc_short("jne", "downforce_cap_done")
    # y of the up axis (the caller's [esp+40h]) against DOWNFORCE_UPRIGHT. Compared as integers:
    # for positive floats that is the same order, and a negative one has the sign bit set.
    upright = struct.unpack("<I", struct.pack("<f", DOWNFORCE_UPRIGHT))[0]
    a.raw("81 7C 24 4C " + _le(upright), "cmp         dword ptr [esp+4Ch],%s" % _imm(upright))
    a.jcc_short("jge", "downforce_cap_upright")
    a.raw("DD D8", "fstp        st(0)")               # tilted too far: no downforce, it would shove the kart around
    a.raw("D9 EE", "fldz")
    a.jmp_short("downforce_cap_done")
    a.label("downforce_cap_upright")
    a.raw("83 B8 " + _le(TUNE_VALUES + 0x18) + " 00", "cmp         dword ptr [eax+%08Xh],0" % (TUNE_VALUES + 0x18))
    a.jcc_short("jle", "downforce_cap_done")          # no downforce: nothing to limit
    a.raw("DB 80 " + _le(TUNE_VALUES + 0x0C), "fild        dword ptr [eax+%08Xh]" % (TUNE_VALUES + 0x0C))    # Gewicht
    a.raw("DA B0 " + _le(TUNE_VALUES + 0x18), "fidiv       dword ptr [eax+%08Xh]" % (TUNE_VALUES + 0x18))    # / Anpressdruck
    a.raw("D9 FA", "fsqrt")
    a.raw("8B 47 4C", "mov         eax,dword ptr [edi+4Ch]")                 # the four wheels' "touched the ground in this step"
    a.raw("0B 87 D0 00 00 00", "or          eax,dword ptr [edi+000000D0h]")
    a.raw("0B 87 54 01 00 00", "or          eax,dword ptr [edi+00000154h]")
    a.raw("0B 87 D8 01 00 00", "or          eax,dword ptr [edi+000001D8h]")
    a.raw("83 F8 01", "cmp         eax,1")
    a.raw("1B C0", "sbb         eax,eax")
    a.raw("F7 D8", "neg         eax")                 # 1 = in the air, 0 = on the ground
    disp = (a.later("downforce_speed") - a.labels["downforce_cap_pc"]) & 0xFFFFFFFF
    a.raw("D8 8C 81 " + _le(disp), "fmul        dword ptr [ecx+eax*4+%08Xh]" % disp)   # st0 = limit, st1 = speed
    a.raw("D9 C1", "fld         st(1)")
    a.raw("D9 E1", "fabs")
    a.raw("D8 D9", "fcomp       st(1)")               # |speed| against the limit
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("jne", "downforce_cap_keep")          # not above the limit (or not a number)
    a.raw("DD D9", "fstp        st(1)")               # the limit takes the speed's place
    a.jmp_short("downforce_cap_done")
    a.label("downforce_cap_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.label("downforce_cap_done")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("D9 87 64 02 00 00", "fld         dword ptr [edi+00000264h]")          # displaced
    a.raw("C3", "ret")


def emit_phys60(a):
    """"60-FPS-Fahrphysik": the wheel springs of the 60 FPS step at every frame rate
    (suspension)."""
    # -- "60 FPS physics" switch -------------------------------------------------
    # Wheel spring/damper -> the solver's soft-contact pair, once per wheel and step.
    # Stock:  P0 = 1 / (dt * (c + k*dt))      P1 = k*dt / (c + k*dt)
    # The solver uses 1/P0 as damper and P1/(P0*dt) as spring, i.e. the spring is
    # k*dt: at 200 FPS (dt = 5 ms) it is 3.3 times softer than at 60 FPS.
    # Switched on: P0 = 1 / (h0 * (c + k*h0)), P1 = k*dt / (c + k*h0) with h0 = 1/60 s,
    # which is the 60 FPS spring and damper at any step length.
    # In: st0 = k, st1 = c, eax = &P0/P1, dt at [esp+0E8h].
    a.label("suspension")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    phys_flag(a)
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.jcc_short("je", "suspension_fixed")
    a.raw("D8 8C 24 E8 00 00 00", "fmul        dword ptr [esp+000000E8h]")   # displaced; stock path
    a.jmp(0x0043FB8F)
    a.label("suspension_fixed")
    a.raw("68 " + _le(REFERENCE_STEP), "push        %s" % _imm(REFERENCE_STEP))  # h0
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw("DE C2", "faddp       st(2),st")                               # k, s = c + k*h0
    a.raw("D8 8C 24 EC 00 00 00", "fmul        dword ptr [esp+000000ECh]")   # k*dt
    a.raw("D9 54 24 14", "fst         dword ptr [esp+14h]")              # the stock code leaves k*dt here
    a.raw("D8 F1", "fdiv        st,st(1)")
    a.raw("D9 58 04", "fstp        dword ptr [eax+4]")                   # P1
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")                     # h0 * s
    a.raw("D9 E8", "fld1")
    a.raw("DE F1", "fdivrp      st(1),st")
    a.raw("D9 18", "fstp        dword ptr [eax]")                        # P0
    a.raw("83 C4 04", "add         esp,4")
    a.raw("8B 5C 24 40", "mov         ebx,dword ptr [esp+40h]")          # what the skipped stock code sets up
    a.raw("33 ED", "xor         ebp,ebp")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B 4C 24 44", "mov         ecx,dword ptr [esp+44h]")
    a.jmp(0x0043FBCF)
