"""Power-ups: faster items above 150 cc, the hits that the stats and achievements count, and
the item box groups of the achievement Geschenkesammler.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def _f32(x):                                     # a float's bits as an int
    return struct.unpack("<I", struct.pack("<f", x))[0]


def item_k_check(a, skip):                       # ebp = tune_T; jumps to skip when ITEM_K is 0
    k_disp = tdisp(a, ITEM_K)
    a.raw("83 BD %s 00" % _le(k_disp), "cmp         dword ptr [ebp+%08Xh],0" % k_disp)
    a.jcc_short("je", skip)


def f32(x):
    return "0x%08X" % _f32(x)


def emit_rocket(a):
    """The Lenkrakete's "Tempo" and its size (ROCKET_REACH ff.): its update in short steps (rocket_step), its ends
    (rocket_aim, rocket_hit), its look above the road (rocket_y). esi = the rocket in the last three."""
    lenx = at(a, "km_lenx", 4 * PU_MISSILE)
    # On the first bytes of its update (ROCKET_UPDATE; ecx = the rocket, [esp+4] = dt).
    ins(a, "rocket_step:; push ebp; push esi; push edi; push ebx; mov esi,ecx; call tune_base",
        "call rocket_owner",
        f"mov eax,[esi+{ITEM_FACTOR[PU_MISSILE]}]; cmp eax,{VAR_MAX}; jb rocket_step_var; xor eax,eax",
        f"rocket_step_var:; mov edx,{f32(ROCKET_STEP)}; mov ecx,eax; shl ecx,5; cmp [ebp+ecx+{lenx}],0; jge rocket_step_speed; mov edx,{f32(ROCKET_STEP_SMALL)}; jmp rocket_step_count",
        # faster than the game's (without or with a target)?
        f"rocket_step_speed:; mov eax,[ebp+{at(a, 'km_gs0', GS_ROCKET_SPEED)}]; cmp [esi+{ROCKET_TARGET}],0; je rocket_step_free; mov eax,[ebp+{at(a, 'km_gs0', GS_ROCKET_LOCKED)}]",
        "rocket_step_free:; cmp [esi+0x78],eax; jle rocket_step_one",
        # ebx = how many: the way of this frame (x ITEM_K above 150 cc) / the longest step, up to the next whole number
        "rocket_step_count:; push edx; fld [esi+0x78]; fmul [esp+24]")
    item_k_check(a, "rocket_step_div")
    t_mem(a, "D8", 1, ITEM_K, "fmul        dword ptr %s")
    ins(a, "rocket_step_div:; fdiv [esp]; fistp [esp]; pop ebx; inc ebx; cmp ebx,1; jle rocket_step_one",
        f"cmp ebx,{ROCKET_STEPS_MAX}; jle rocket_step_go; mov ebx,{ROCKET_STEPS_MAX}",
        "rocket_step_go:; push ebx; fld [esp+24]; fidiv [esp]; fstp [esp]; pop edi",
        "rocket_step_next:; push edi; mov ecx,esi; call rocket_update; dec ebx; je rocket_step_out; cmp byte [esi+%d],0; jne rocket_step_next" % ITEM_ARMED,
        "rocket_step_out:; pop ebx; pop edi; pop esi; pop ebp; ret 4",
        "rocket_step_one:; mov ecx,esi; pop ebx; pop edi; pop esi; pop ebp")
    a.label("rocket_update")
    a.raw("83 EC 4C", "sub         esp,4Ch")             # displaced
    a.raw("56", "push        esi")
    a.raw("8B F1", "mov         esi,ecx")
    a.jmp(ROCKET_UPDATE_BACK)

    # A rocket faster than the game's does not take its own thrower as its target before the game's arm delay (GS+2Ch
    # / ITEM_K) is over: while the thrower is in first place, its own delay (item_arm) does not end until then.
    # esi = the rocket, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"rocket_owner:; mov eax,[esi+0x78]; cmp eax,[ebp+{at(a, 'km_gs0', GS_ROCKET_SPEED)}]; jle rocket_owner_out",
        f"cmp [esi+{ROCKET_TARGET}],0; jne rocket_owner_out")
    t_mov(a, "eax", RACE_POINTER)
    ins(a, "test eax,eax; je rocket_owner_out; mov ecx,[eax+0x38]; mov ecx,[ecx]; mov eax,[eax+0x10]; mov eax,[eax+ecx*4]",
        f"cmp eax,[esi+{ITEM_FACTOR[PU_MISSILE] + ITEM_OWNER}]; jne rocket_owner_out")
    t_mov(a, "eax", CAR_MANAGER)
    ins(a, f"fld [eax+0x20]; fsub [esi+{ITEM_FACTOR[PU_MISSILE] + ITEM_BIRTH}]")
    item_k_check(a, "rocket_owner_time")
    t_mem(a, "D8", 1, ITEM_K, "fmul        dword ptr %s")
    ins(a, f"rocket_owner_time:; fcomp [ebp+{at(a, 'km_gs0', GS_ROCKET_ARM)}]")
    fpu_flags(a, 0x01)
    ins(a, f"je rocket_owner_out; cmp [esi+0x80],{f32(ROCKET_HOLD)}; jge rocket_owner_out; mov [esi+0x80],{f32(ROCKET_HOLD)}", "rocket_owner_out:; ret")

    # In place of VEC_LENGTH at ROCKET_HIT_SITE (ecx = the vector to its target, its height x 0.25): the length for the
    # target's size, minus what the reach grows by. Keeps every register but eax, as item_len_rocket.
    var = f"mov eax,[esi+{ITEM_FACTOR[PU_MISSILE]}]; cmp eax,{VAR_MAX}; jb %s; xor eax,eax; %s:; shl eax,5"
    ins(a, "rocket_hit:; call item_len_rocket; push ebp; call tune_base", var % (("rocket_hit_var",) * 2),
        f"fld [ebp+eax+{lenx}]; cmp [ebp+eax+{lenx}],0; jge rocket_hit_sub; fmul [ebp+{at(a, 'rocket_small')}]", "rocket_hit_sub:")
    a.raw("DE E9", "fsubp       st(1),st")
    ins(a, "pop ebp; ret")

    # In place of VEC_LENGTH at ROCKET_AIM_SITE (ecx = the vector to its point): the length, which ends it below 1. A larger
    # rocket: 0 once its target is in its reach; a smaller one: twice the length.
    ins(a, "rocket_aim:")
    a.call(VEC_LENGTH)
    ins(a, "push ebp; call tune_base", var % (("rocket_aim_var",) * 2),
        f"cmp [ebp+eax+{lenx}],0; je rocket_aim_out; jg rocket_aim_large")
    a.raw("D8 C0", "fadd        st,st(0)")
    ins(a, "rocket_aim_out:; pop ebp; ret",
        f"rocket_aim_large:; push ecx; push edx; sub esp,12; mov edx,[esi+{ROCKET_TARGET}]",
        "fld [edx+0x10]; fsub [esi+0x10]; fstp [esp]; fld [edx+0x14]; fsub [esi+0x14]; fmul [ebp+%s]; fstp [esp+4]; fld [edx+0x18]; fsub [esi+0x18]; fstp [esp+8]" % at(a, "rocket_flat"),
        "mov ecx,esp; call rocket_hit; add esp,12; fcomp [ebp+%s]" % at(a, "rocket_reach"))
    fpu_flags(a, 0x01)
    ins(a, "je rocket_aim_far; fstp st(0); fldz", "rocket_aim_far:; pop edx; pop ecx; pop ebp; ret")

    # ROCKET_POS_SITE (ebp = its position): the game's copy into its model, then the model's y + (s - 1) x ROCKET_RADIUS for a
    # larger one. Clobbers eax, ecx, edx (as the call).
    ins(a, "rocket_y:; mov ecx,[esi+0x48]; mov eax,[ecx]; push ebp")
    a.raw("FF 50 18", "call        dword ptr [eax+18h]")
    ins(a, "push ebp; call tune_base; mov ecx,[esi+0x48]",
        var % (("rocket_y_var",) * 2), f"cmp [ebp+eax+{lenx}],0; jle rocket_y_out; fld [ebp+eax+{at(a, 'km_look', 4 * PU_MISSILE)}]")
    a.raw("D9 E8", "fld1")
    a.raw("DE E9", "fsubp       st(1),st")
    ins(a, f"fmul [ebp+{at(a, 'rocket_radius')}]; fadd [ecx+{MODEL_POS + 4}]; fstp [ecx+{MODEL_POS + 4}]", "rocket_y_out:; pop ebp; ret")


def emit_rocket_floor(a):
    """A Lenkrakete is never slower than the karts (model.rocket_speed)."""
    # At its start (item_arm; esi = the rocket, its speed +78h set, ebp = tune_T): +78h x ITEM_K is at least the top speed
    # of the fastest kart of this race (tune_top_v for its character, a computer kart's "Tempo" above 100 %) and the
    # speed of its thrower now. Up to 150 cc not for one of the game's speed or more: exactly as in the game.
    # Keeps every register. Locals: +0 the values at a kart's tempo, +20h the speed, +24h the end of the cars, +28h the rocket.
    gs0 = at(a, "km_gs0", GS_ROCKET_SPEED)
    ins(a, "rocket_floor:; pushad; sub esp,0x2C; mov [esp+0x28],esi")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"cmp [ebx+0x10],2; ja rocket_floor_go; mov eax,[esi+0x78]; cmp eax,[ebp+{gs0}]; jge. rocket_floor_out",
        "rocket_floor_go:; call class_vals; mov [esp+0x20],0")
    t_mov(a, "edi", RACE_POINTER)
    ins(a, "test edi,edi; je rocket_floor_thrower; mov eax,[edi+0x14]; mov [esp+0x24],eax; mov edi,[edi+0x10]",
        "rocket_floor_next:; cmp edi,[esp+0x24]; jae rocket_floor_thrower; mov ecx,[edi]; add edi,4; test ecx,ecx; je rocket_floor_next",
        f"push ecx; mov eax,100; cmp byte [ecx+{CAR_HUMAN}],0; jne rocket_floor_tempo; call opp_tempo_car; cmp eax,100; jge rocket_floor_tempo; mov eax,100",
        "rocket_floor_tempo:; lea ebx,[esp+4]; call chars_eq_vals; pop eax; call opp_car_char; mov ecx,eax; mov edx,esp; call tune_top_v; call rocket_floor_max; jmp rocket_floor_next",
        f"rocket_floor_thrower:; mov esi,[esp+0x28]; mov ecx,[esi+{ITEM_FACTOR[PU_MISSILE] + ITEM_OWNER}]; test ecx,ecx; je rocket_floor_set")
    for n, off in enumerate((0, 4, 8)):
        ins(a, f"fld [ecx+{CAR_VELOCITY + off}]")
        a.raw("D8 C8", "fmul        st,st(0)")
        if n:
            a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    ins(a, "call rocket_floor_max", "rocket_floor_set:; fld [esp+0x20]")
    item_k_check(a, "rocket_floor_slow")
    t_mem(a, "D8", 6, ITEM_K, "fdiv        dword ptr %s")
    ins(a, "rocket_floor_slow:; fstp [esp+0x20]; mov eax,[esp+0x20]; cmp eax,[esi+0x78]; jle rocket_floor_out; mov [esi+0x78],eax",
        "rocket_floor_out:; add esp,0x2C; popad; ret",
        "rocket_floor_max:; fcom [esp+0x24]")                # (behind the return address: +20h) pops st0. Clobbers eax
    fpu_flags(a, 0x01)
    ins(a, "jne rocket_floor_less; fst [esp+0x24]", "rocket_floor_less:; fstp st(0); ret")

    # ROCKET_LOCK_SITE (eax = GameSettings, esi = the rocket): it has a target now. Not slower than it was.
    ins(a, f"rocket_lock:; mov edx,[eax+{GS_ROCKET_LOCKED}]; cmp edx,[esi+0x78]; jge rocket_lock_set; mov edx,[esi+0x78]",
        "rocket_lock_set:; mov [esi+0x78],edx; ret")


def emit_faster_items(a):
    """Faster items above 150 cc (issue #42): ITEM_K for the race (item_factor) and the hooks of
    rocket and Glibberkugel (item_rocket, item_arm, item_ball); the Wurfloch
    with the thrower's speed (hole_vel)."""
    # -- faster items above 150 cc (issue #42) ---------------------------------
    # ITEM_K for this race: the top speed of the class / of 150 cc, at most ITEM_K_MAX; 0 when
    # it is not above 1 (and up to 150 cc). ebx = GameParameters, ebp = tune_T.
    # Clobbers eax, ecx, edx.
    a.label("item_factor")
    t_store(a, ITEM_K, 0)
    a.raw("8B 43 10", "mov         eax,dword ptr [ebx+10h]")
    a.raw("83 F8 02", "cmp         eax,2")
    a.jcc_near("jbe", "item_factor_done")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_near("ja", "item_factor_done")
    a.jcc_short("jb", "item_factor_class")
    a.call("tune_defaults")                       # the tuning class: its own values
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.jmp_short("item_factor_top")
    a.label("item_factor_class")                  # 200 cc, 250 cc: their row of item_vals
    a.raw("C1 E0 05", "shl         eax,5")
    disp = (tdisp(a, "item_vals") - 2 * 32) & 0xFFFFFFFF
    a.raw("8D 94 05 " + _le(disp), "lea         edx,[ebp+eax+%08Xh]" % disp)
    a.label("item_factor_top")
    a.call("tune_top")
    a.raw("50", "push        eax")
    t_lea(a, "edx", "item_vals")                     # 150 cc
    a.call("tune_top")
    a.raw("50", "push        eax")
    a.raw("DB 44 24 04", "fild        dword ptr [esp+4]")
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")
    a.raw("83 C4 08", "add         esp,8")
    t_mem(a, "D8", 2, "ch_one", "fcom        dword ptr %s")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("jne", "item_factor_drop")        # not above 1 (or not a number)
    t_mem(a, "D8", 2, "item_k_max", "fcom        dword ptr %s")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("jne", "item_factor_store")
    a.raw("DD D8", "fstp        st(0)")
    t_mem(a, "D9", 0, "item_k_max", "fld         dword ptr %s")
    a.label("item_factor_store")
    t_mem(a, "D9", 3, ITEM_K, "fstp        dword ptr %s")
    a.raw("C3", "ret")
    a.label("item_factor_drop")
    a.raw("DD D8", "fstp        st(0)")
    a.label("item_factor_done")
    a.raw("C3", "ret")

    # The rocket's speed for its step (ITEM_ROCKET_HOOK): ecx = [esi+78h] times ITEM_K
    a.label("item_rocket")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 4E 78", "mov         ecx,dword ptr [esi+78h]")      # displaced
    item_k_check(a, "item_rocket_done")
    a.raw("51", "push        ecx")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem(a, "D8", 1, ITEM_K, "fmul        dword ptr %s")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("59", "pop         ecx")
    a.label("item_rocket_done")
    a.raw("5D", "pop         ebp")
    a.raw("8B 44 24 60", "mov         eax,dword ptr [esp+60h]")    # displaced
    a.jmp(ITEM_ROCKET_BACK)

    # The rocket's arm delay (ITEM_ARM_HOOK, eax = GameSettings, esi = the rocket): divided by ITEM_K
    a.label("item_arm")
    a.raw("8B 48 2C", "mov         ecx,dword ptr [eax+2Ch]")      # displaced
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.call("rocket_floor")                                        # its speed: not slower than the karts
    item_k_check(a, "item_arm_done")
    a.raw("51", "push        ecx")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem(a, "D8", 6, ITEM_K, "fdiv        dword ptr %s")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("59", "pop         ecx")
    a.label("item_arm_done")
    # and by its own speed (x the game's speed / its +78h): not at the game's speed
    gs0 = at(a, "km_gs0", GS_ROCKET_SPEED)
    ins(a, f"push ecx; mov ecx,[esi+0x78]; cmp ecx,[ebp+{gs0}]; je item_arm_same",
        f"fld [ebp+{gs0}]; fdiv [esi+0x78]; fmul [esp]; fstp [esp]", "item_arm_same:; pop ecx")
    a.raw("5D", "pop         ebp")
    a.raw("89 8E 80 00 00 00", "mov         dword ptr [esi+00000080h],ecx")   # displaced
    a.jmp(ITEM_ARM_BACK)

    # The Wurfloch's world velocity (HOLE_VEL_HOOK, eax = the vector, esi = the car, ebp = the
    # hole, ebx = its vtable): plus the car's velocity, unless it points down (the drop behind
    # the kart, (0, -10, 0): as in the game)
    a.label("hole_vel")
    a.raw("F6 40 07 80", "test        byte ptr [eax+7],80h")
    a.jcc_short("jne", "hole_vel_set")                     # y < 0: the drop behind
    a.raw("55", "push        ebp")                        # "Reichweite" of the Wurfloch (#43 point 3): the
    a.call("tune_base")                                    # throw's x and z x km_throw of the variant
    a.call("throw_var")
    for off in (0, 8):
        a.raw("D9 40 %02X" % off if off else "D9 00", "fld         dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
        ins(a, f"fmul [ebp+ecx+{at(a, 'km_throw', 4 * PU_HOLE)}]")
        a.raw("D9 58 %02X" % off if off else "D9 18", "fstp        dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
    a.raw("5D", "pop         ebp")
    for off in (0, 4, 8):
        a.raw("D9 40 %02X" % off if off else "D9 00", "fld         dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
        a.raw("D8 86 " + _le(CAR_VELOCITY + off), "fadd        dword ptr [esi+%08Xh]" % (CAR_VELOCITY + off))
        a.raw("D9 58 %02X" % off if off else "D9 18", "fstp        dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
    a.label("hole_vel_set")
    a.raw("8B CD", "mov         ecx,ebp")                    # displaced
    a.raw("50", "push        eax")
    a.raw("FF 53 40", "call        dword ptr [ebx+40h]")
    a.jmp(HOLE_VEL_BACK)

    # The Glibberkugel's velocity (ITEM_BALL_HOOK, eax = the vector in world space) times ITEM_K
    a.label("item_ball")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    item_k_check(a, "item_ball_done")
    for off in (0, 4, 8):
        a.raw("D9 40 %02X" % off if off else "D9 00", "fld         dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
        t_mem(a, "D8", 1, ITEM_K, "fmul        dword ptr %s")
        a.raw("D9 58 %02X" % off if off else "D9 18", "fstp        dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
    a.label("item_ball_done")
    a.call("throw_var")
    for off in (0, 8):                                     # "Reichweite" (#43 point 3): x and z x km_throw
        a.raw("D9 40 %02X" % off if off else "D9 00", "fld         dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
        ins(a, f"fmul [ebp+ecx+{at(a, 'km_throw', 4 * PU_BALL)}]")
        a.raw("D9 58 %02X" % off if off else "D9 18", "fstp        dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
    a.raw("5D", "pop         ebp")
    a.raw("8B 4C 24 38", "mov         ecx,dword ptr [esp+38h]")    # displaced
    a.raw("50", "push        eax")
    a.raw("FF 55 40", "call        dword ptr [ebp+40h]")
    a.jmp(ITEM_BALL_BACK)


def emit_fired(a):
    """Power-up hits: the table of the power-ups fired (pu_find, pu_clear, pu_reset), a power-up
    is fired (pu_create), and the five hit messages (pu_hit<type>); player 1's car (st_player)."""
    # -- power-up hits (1.12) ------------------------------------------------------------------
    # eax = player 1's car, or 0. ebp = tune_T. Keeps the other registers.
    a.label("st_player")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_player_done")
    a.raw("52", "push        edx")
    a.raw("8B 50 10", "mov         edx,dword ptr [eax+10h]")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "st_player_none")
    a.raw("8B 02", "mov         eax,dword ptr [edx]")
    a.label("st_player_none")
    a.raw("5A", "pop         edx")
    a.label("st_player_done")
    a.raw("C3", "ret")

    # eax = the PU_TAB entry of object ecx (ecx = 0: a free entry), or 0. ebp = tune_T.
    a.label("pu_find")
    a.raw("52", "push        edx")
    t_lea(a, "eax", PU_TAB)
    a.raw("BA " + _le(PU_N), "mov         edx,%s" % _imm(PU_N))
    a.label("pu_find_loop")
    a.raw("39 08", "cmp         dword ptr [eax],ecx")
    a.jcc_short("je", "pu_find_done")
    a.raw("83 C0 %02X" % PU_SIZE, "add         eax,%s" % _imm(PU_SIZE))
    a.raw("4A", "dec         edx")
    a.jcc_short("jne", "pu_find_loop")
    a.raw("33 C0", "xor         eax,eax")
    a.label("pu_find_done")
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")

    # A new race: no power-ups, no hits. ebp = tune_T. Keeps all registers.
    a.label("pu_clear")
    a.raw("60", "pushad")
    t_lea(a, "edi", RT_HITMASK)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le((PU_TAB + PU_N * PU_SIZE - RT_HITMASK) // 4), "mov         ecx,%s" % _imm((PU_TAB + PU_N * PU_SIZE - RT_HITMASK) // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    t_lea(a, "edi", "km_hitmask")                         # the hit arrays of every kart (issue #16)
    n = (KM_SIZE["km_hitmask"] + KM_SIZE["km_lapmask"] + KM_SIZE["km_charmask"]) // 4
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Player 1 was reset: the rockets in the air no longer count for "Entkommen". Keeps all.
    a.label("pu_reset")
    a.raw("60", "pushad")
    t_lea(a, "eax", PU_TAB)
    a.raw("B9 " + _le(PU_N), "mov         ecx,%s" % _imm(PU_N))
    a.label("pu_reset_loop")
    a.raw("80 48 14 %02X" % PU_RESET, "or          byte ptr [eax+14h],%s" % _imm(PU_RESET))
    a.raw("83 C0 %02X" % PU_SIZE, "add         eax,%s" % _imm(PU_SIZE))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "pu_reset_loop")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # In place of "call 0040E7D0" in fn 0x4022C0 (a new game element; esi = the car that fired):
    # the element, and a PU_TAB entry when player 1 fired it (or when it is a rocket).
    for va, kind in PU_CREATE_CALLS:
        a.label("pu_create%d" % kind)
        a.raw("6A %02X" % kind, "push        %s" % _imm(kind))
        a.jmp("pu_create")
    a.label("pu_create")
    for _ in range(3):
        a.raw("FF 74 24 10", "push        dword ptr [esp+10h]")
    a.call(OBJ_CREATE)
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B 5C 24 20", "mov         ebx,dword ptr [esp+20h]")      # the kind
    a.raw("8B F8", "mov         edi,eax")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "pu_create_done")
    a.call("spec_mark")                                       # a special item ("Items", #43)
    a.call("item_born")                                       # its birth time ("Liegezeit", #43 point 4)
    a.raw("8B CF", "mov         ecx,edi")
    a.call("pu_find")                                         # an old entry of this address
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_create_new")
    a.raw("C7 00 00 00 00 00", "mov         dword ptr [eax],0")
    a.label("pu_create_new")
    a.call("st_player")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "pu_create_done")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("3B F0", "cmp         esi,eax")
    a.jcc_short("jne", "pu_create_other")
    a.raw("B2 %02X" % PU_MINE, "mov         dl,%s" % _imm(PU_MINE))
    a.jmp_short("pu_create_keep")
    a.label("pu_create_other")
    a.raw("83 FB %02X" % PU_MISSILE, "cmp         ebx,%s" % _imm(PU_MISSILE))
    a.jcc_near("jne", "pu_create_done")                   # only the rockets of the others
    a.label("pu_create_keep")
    a.raw("52", "push        edx")                                       # the flags
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")             # the race clock
    ins(a, "xor eax,eax")                                        # the oldest one so far
    t_lea(a, "edx", PU_TAB)                                      # a free entry, or one older than PU_AGE, else the oldest
    a.raw("B9 " + _le(PU_N), "mov         ecx,%s" % _imm(PU_N))
    a.label("pu_create_slot")
    a.raw("83 3A 00", "cmp         dword ptr [edx],0")
    a.jcc_short("je", "pu_create_got")
    a.raw("D9 42 08", "fld         dword ptr [edx+8]")
    t_mem(a, "D8", 0, "pu_age", "fadd        dword ptr %s")
    a.raw("D8 D9", "fcomp       st(1)")
    ins(a, "push eax")
    fpu_flags(a, 0x01)                                    # (clobbers ax)
    ins(a, "pop eax")
    a.jcc_short("jne", "pu_create_got")                   # old + PU_AGE < now
    ins(a, "test eax,eax; je pu_create_oldest; push ecx; mov ecx,[edx+8]; cmp ecx,[eax+8]; pop ecx; jae pu_create_younger",      # (positive floats)
        "pu_create_oldest:; mov eax,edx", "pu_create_younger:")
    a.raw("83 C2 %02X" % PU_SIZE, "add         edx,%s" % _imm(PU_SIZE))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "pu_create_slot")
    ins(a, "mov edx,eax")                                 # full
    a.label("pu_create_got")
    a.raw("8B C2", "mov         eax,edx")
    a.raw("5A", "pop         edx")
    a.raw("D9 58 08", "fstp        dword ptr [eax+8]")
    a.raw("89 38", "mov         dword ptr [eax],edi")
    a.raw("89 58 04", "mov         dword ptr [eax+4],ebx")
    a.raw("83 FB %02X" % PU_HOLE, "cmp         ebx,%s" % _imm(PU_HOLE))
    a.jcc_short("jne", "pu_create_front")
    a.raw("80 BE 1D 03 00 00 00", "cmp         byte ptr [esi+0000031Dh],0")   # thrown backwards
    a.jcc_short("je", "pu_create_front")
    a.raw("80 CA %02X" % PU_REAR, "or          dl,%s" % _imm(PU_REAR))
    a.label("pu_create_front")
    a.raw("89 50 14", "mov         dword ptr [eax+14h],edx")
    a.raw("8B 4E 10", "mov         ecx,dword ptr [esi+10h]")         # where it was fired (x, z)
    a.raw("89 48 0C", "mov         dword ptr [eax+0Ch],ecx")
    a.raw("8B 4E 18", "mov         ecx,dword ptr [esi+18h]")
    a.raw("89 48 10", "mov         dword ptr [eax+10h],ecx")
    a.label("pu_create_done")
    a.raw("61", "popad")
    a.raw("59", "pop         ecx")
    a.raw("C2 0C 00", "ret         0Ch")

    # The hit messages of the five power-ups: the message as the game sends it, then the hit for
    # the stats (eax = 0: the kart was hit; else a blue light, a shield or a reset held it off).
    regs = {"eax": 0, "ecx": 1, "edx": 2, "ebx": 3, "esp": 4, "ebp": 5, "esi": 6, "edi": 7}
    for va, end, kind, orig, obj, car in PU_HIT_SITES:
        a.label("pu_hit%d" % kind)
        # the variant of the item that hits, for hit_t<kind> (the message calls it). Where the game's code still has
        # to add 2Ch to the car's register (two instructions in orig), that register is the car itself.
        a.raw("60", "pushad")
        ins(a, "mov edx,%s" % car[:3] if len(orig) == 2 else
            ("lea edx,[%s]" if "-" in car else "mov edx,[%s]") % (car[:4] + "0x" + car[4:]),
            f"mov eax,[{obj}+{ITEM_FACTOR[kind]}]; call hit_var")
        a.raw("61", "popad")
        a.raw("50", "push        eax")
        for hexb, text in orig:
            a.raw(hexb, text)
        a.call(MSG_NAME)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(MSG_SEND)
        a.raw("60", "pushad")
        a.raw("8B %02X" % (0xC8 + regs[obj]), "mov         ecx,%s" % obj)
        reg, op, off = car[:3], car[3], int(car[4:], 16)
        if op == "-":
            a.raw("8D %02X %02X" % (0x50 + regs[reg], (-off) & 0xFF), "lea         edx,[%s-%Xh]" % (reg, off))
        else:
            a.raw("8B %02X %02X" % (0x50 + regs[reg], off), "mov         edx,dword ptr [%s+%Xh]" % (reg, off))
        a.raw("BE " + _le(kind), "mov         esi,%s" % _imm(kind))
        a.call("pu_hit")
        a.raw("61", "popad")
        a.jmp(end)


def emit_hit(a):
    """A power-up hit: who hit whom with what, the counters and the achievements (pu_hit)."""
    # A power-up hit: eax = the answer of the hit message (0: hit), ecx = the power-up, edx = the
    # kart (or 0), esi = the kind. Clobbers all registers but esp.
    a.label("pu_hit")
    a.call("tune_base")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "pu_hit_done")
    a.raw("8B F8", "mov         edi,eax")
    # The answer does not tell a refused message from a hit. The kart's handler (0x4305F0)
    # refuses every power-up while its Blaulicht or Schutzschild is on (car+274h 2, 3) or while
    # it is set back (car+29Ch 20); a hit sets car+274h to -1 and car+29Ch to 24.
    a.raw("8B 82 74 02 00 00", "mov         eax,dword ptr [edx+00000274h]")
    a.raw("83 F8 %02X" % PU_SIREN, "cmp         eax,%s" % _imm(PU_SIREN))
    a.jcc_short("je", "pu_hit_held")
    a.raw("83 F8 %02X" % PU_SHIELD, "cmp         eax,%s" % _imm(PU_SHIELD))
    a.jcc_short("je", "pu_hit_held")
    a.raw("83 BA 9C 02 00 00 %02X" % CAR_ANIM_RESPAWN, "cmp         dword ptr [edx+0000029Ch],%s" % _imm(CAR_ANIM_RESPAWN))
    a.jcc_short("jne", "pu_hit_answer")
    a.label("pu_hit_held")
    a.raw("BF 01 00 00 00", "mov         edi,1")
    a.label("pu_hit_answer")
    t_mov(a, "ebx", GP_POINTER)
    a.call("st_init")
    a.call("st_player")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "pu_hit_done")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("jne", "pu_hit_other")
    # player 1 is the target
    a.raw("83 FE %02X" % PU_MISSILE, "cmp         esi,%s" % _imm(PU_MISSILE))
    a.jcc_short("jne", "pu_hit_me")
    t_mem(a, "89", 1, MSL_HITOBJ, "mov         dword ptr %s,ecx")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("je", "pu_hit_me")                        # it hit
    a.raw("83 BA 74 02 00 00 %02X" % PU_SHIELD, "cmp         dword ptr [edx+00000274h],%s" % _imm(PU_SHIELD))
    a.jcc_short("jne", "pu_hit_me")                       # held off, but not by the shield
    st_unlock_id(a, "shield")
    a.label("pu_hit_me")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("jne", "pu_hit_done")
    st_inc(a, "hits")
    rt_inc(a, RT_N_HIT)
    t_store(a, RT_HELD, 0xFFFFFFFF)                       # an item that the hit takes was not used (st_frame)
    t_mem(a, "89", 6, DBG_HIT_TYPE, "mov         dword ptr %s,esi")
    dbg_stamp(a, DBG_HIT_T)
    disp = tdisp(a, RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_HIT), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_HIT)))
    a.jmp("pu_hit_done")
    a.label("pu_hit_other")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("jne", "pu_hit_done")
    a.raw("50", "push        eax")                                       # [esp] = player 1's car
    a.call("pu_find")
    a.raw("8B F8", "mov         edi,eax")                               # the entry
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "pu_hit_pop")
    a.raw("F6 47 14 %02X" % PU_MINE, "test        byte ptr [edi+14h],%s" % _imm(PU_MINE))
    a.jcc_near("je", "pu_hit_pop")
    a.raw("39 77 04", "cmp         dword ptr [edi+4],esi")
    a.jcc_near("jne", "pu_hit_pop")
    st_inc(a, "hits_given")
    st_inc(a, "a_hits")
    rt_inc(a, RT_N_GIVEN)
    dbg_stamp(a, DBG_GIVEN_T)
    t_mem(a, "89", 6, RT_LAST_TYPE, "mov         dword ptr %s,esi")
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")
    a.raw("D8 67 08", "fsub        dword ptr [edi+8]")
    t_mem(a, "D9", 3, RT_LAST_DT, "fstp        dword ptr %s")      # seconds since it was fired
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")
    a.raw("D9 42 10", "fld         dword ptr [edx+10h]")
    a.raw("D8 61 10", "fsub        dword ptr [ecx+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 42 18", "fld         dword ptr [edx+18h]")
    a.raw("D8 61 18", "fsub        dword ptr [ecx+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    t_mem(a, "D9", 3, RT_LAST_DIST, "fstp        dword ptr %s")    # metres between the kart and player 1
    a.raw("8B 4F 14", "mov         ecx,dword ptr [edi+14h]")         # the flags
    for kind, key in ((PU_BALL, "sniper"), (PU_XFIELD, "xfield"), (PU_FAKE, "fake"), (PU_HOLE, "hole")):
        a.raw("83 FE %02X" % kind, "cmp         esi,%s" % _imm(kind))
        a.jcc_short("jne", "pu_hit_not_" + key)
        if kind == PU_BALL:                       # how far the ball flew: from where it was fired
            a.raw("8B 07", "mov         eax,dword ptr [edi]")
            a.raw("D9 40 10", "fld         dword ptr [eax+10h]")
            a.raw("D8 67 0C", "fsub        dword ptr [edi+0Ch]")
            a.raw("D8 C8", "fmul        st,st(0)")
            a.raw("D9 40 18", "fld         dword ptr [eax+18h]")
            a.raw("D8 67 10", "fsub        dword ptr [edi+10h]")
            a.raw("D8 C8", "fmul        st,st(0)")
            a.raw("DE C1", "faddp       st(1),st")
            a.raw("D9 FA", "fsqrt")
            t_mem(a, "D8", 3, "pu_sniper", "fcomp       dword ptr %s")
            fpu_flags(a, 0x01)
            a.jcc_short("jne", "pu_hit_not_" + key)       # nearer
        elif kind == PU_FAKE:
            a.raw("F6 C1 %02X" % PU_NEARBOX, "test        cl,%s" % _imm(PU_NEARBOX))
            a.jcc_short("je", "pu_hit_not_" + key)
        else:
            if kind == PU_HOLE:
                a.raw("F6 C1 %02X" % PU_REAR, "test        cl,%s" % _imm(PU_REAR))
                a.jcc_short("jne", "pu_hit_not_" + key)
            t_mem(a, "D9", 0, RT_LAST_DT, "fld         dword ptr %s")
            t_mem(a, "D8", 3, "pu_%s_s" % key, "fcomp       dword ptr %s")
            fpu_flags(a, 0x41)
            a.jcc_short("je", "pu_hit_not_" + key)        # later
        st_unlock_id(a, key)
        a.label("pu_hit_not_" + key)
    for kind in (PU_BALL, PU_FAKE, PU_MISSILE):           # gone with the hit
        a.raw("83 FE %02X" % kind, "cmp         esi,%s" % _imm(kind))
        a.jcc_short("jne", "pu_hit_stays%d" % kind)
        a.raw("C7 07 00 00 00 00", "mov         dword ptr [edi],0")
        a.label("pu_hit_stays%d" % kind)
    # which kart: its index in the race
    a.raw("5E", "pop         esi")                                        # player 1's car
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("8B 48 10", "mov         ecx,dword ptr [eax+10h]")
    a.raw("8B 40 14", "mov         eax,dword ptr [eax+14h]")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("C1 F8 02", "sar         eax,2")                               # the number of karts
    hitmask, lapmask = "km_hitmask", "km_lapmask"        # every kart (issue #16; up to 1.13 arrays of 8)
    a.raw("83 F8 %02X" % KARTS_MAX, "cmp         eax,%s" % _imm(KARTS_MAX))
    a.jcc_near("ja", "pu_hit_check")
    a.raw("33 FF", "xor         edi,edi")
    a.label("pu_hit_index")
    a.raw("3B F8", "cmp         edi,eax")
    a.jcc_near("jae", "pu_hit_check")
    a.raw("39 14 B9", "cmp         dword ptr [ecx+edi*4],edx")
    a.jcc_short("je", "pu_hit_found")
    a.raw("47", "inc         edi")
    a.jmp_short("pu_hit_index")
    a.label("pu_hit_found")
    t_mem(a, "0F AB", 7, hitmask, "bts         dword ptr %s,edi")
    a.raw("83 FF 20", "cmp         edi,20h")                               # the first 32 also for the
    a.jcc_short("jae", "pu_hit_dbg")                                       # debug display ("karts hit")
    t_mem(a, "0F AB", 7, RT_HITMASK, "bts         dword ptr %s,edi")
    a.label("pu_hit_dbg")
    a.raw("8B 8E " + _le(CAR_LAPS), "mov         ecx,dword ptr [esi+%08Xh]" % CAR_LAPS)
    ins(a, f"sub ecx,[ebp+{at(a, 'km_lap0')}]")                               # the lap of this race, from 0
    a.raw("83 F9 07", "cmp         ecx,7")
    a.jcc_short("jbe", "pu_hit_lap")
    a.raw("B9 07 00 00 00", "mov         ecx,7")
    a.label("pu_hit_lap")
    a.raw("B2 01", "mov         dl,1")
    a.raw("D2 E2", "shl         dl,cl")
    disp = tdisp(a, lapmask)
    a.raw("08 94 3D " + _le(disp), "or          byte ptr [ebp+edi+%08Xh],dl" % disp)
    a.raw("8A 94 3D " + _le(disp), "mov         dl,byte ptr [ebp+edi+%08Xh]" % disp)
    ins(a, f"mov ecx,{RACE_LAPS}; sub ecx,[ebp+{at(a, 'km_lap0')}]; cmp ecx,{RACE_LAPS}; jl pu_hit_laps")
    a.raw("B6 01", "mov         dh,1")                                    # every lap of a race of at least three (one hit makes no arch enemy)
    a.raw("D2 E6", "shl         dh,cl")
    a.raw("FE CE", "dec         dh")
    a.raw("22 D6", "and         dl,dh")
    a.raw("3A D6", "cmp         dl,dh")
    a.jcc_short("jne", "pu_hit_laps")
    st_unlock_id(a, "lapshit")
    a.label("pu_hit_laps")
    a.raw("8B C8", "mov         ecx,eax")                               # every other kart hit?
    a.raw("83 F9 03", "cmp         ecx,3")
    a.jcc_near("jb", "pu_hit_check")                      # a duel: one hit is no "Jeder kriegt was"
    a.raw("83 F9 %02X" % JEDER_KARTS, "cmp         ecx,%s" % _imm(JEDER_KARTS))
    a.jcc_short("ja", "pu_hit_chars")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("42", "inc         edx")
    a.raw("D3 E2", "shl         edx,cl")
    a.raw("83 EA 02", "sub         edx,2")
    t_mem(a, "3B", 2, hitmask, "cmp         edx,dword ptr %s")
    a.jcc_near("jne", "pu_hit_check")
    a.jmp_short("pu_hit_all")
    # above JEDER_KARTS karts (issue #16, user 2026-12-06): a kart of every other character is
    # enough: the characters of karts 1.. of the race (km_omask; without "Pro Fahrer" those of slots
    # 1..6, with it the characters that are on, player 1's too when a computer kart drives it).
    # km_char = the character of each kart. edi = the kart hit.
    a.label("pu_hit_chars")
    disp = tdisp(a, "km_char")
    a.raw("0F B6 8C 3D " + _le(disp), "movzx       ecx,byte ptr [ebp+edi+%08Xh]" % disp)
    t_mem(a, "0F AB", 1, "km_charmask", "bts         dword ptr %s,ecx")
    t_mov(a, "eax", "km_omask")
    a.raw("8B C8", "mov         ecx,eax")
    t_mem(a, "23", 1, "km_charmask", "and         ecx,dword ptr %s")
    a.raw("3B C8", "cmp         ecx,eax")
    a.jcc_short("jne", "pu_hit_check")
    a.label("pu_hit_all")
    st_unlock_id(a, "allhit")
    a.label("pu_hit_check")
    a.call("st_check")
    a.jmp_short("pu_hit_done")
    a.label("pu_hit_pop")
    a.raw("58", "pop         eax")
    a.label("pu_hit_done")
    a.raw("C3", "ret")


def emit_rocket_and_boxes(a):
    """A rocket that ends without a hit (pu_rocket_end), the fake box near an item box (pu_box),
    and Geschenkesammler's item box groups (box_init, box_lap, box_take)."""
    # In place of "call 00401780" where a rocket is deleted (esi = the rocket): a rocket of the
    # others that had locked onto player 1 and did not reach the kart: "Entkommen".
    a.label("pu_rocket_near")                             # 0x457FE2: it exploded at its point
    a.raw("6A 01", "push        1")
    a.jmp_short("pu_rocket_end_go")
    a.label("pu_rocket_end")                              # 0x45807B: its time is up
    a.raw("6A 00", "push        0")
    a.label("pu_rocket_end_go")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B CE", "mov         ecx,esi")
    a.call("pu_find")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("C7 00 00 00 00 00", "mov         dword ptr [eax],0")
    a.raw("F6 40 14 %02X" % (PU_MINE | PU_RESET), "test        byte ptr [eax+14h],%s" % _imm(PU_MINE | PU_RESET))
    a.jcc_short("jne", "pu_rocket_end_done")
    a.call("st_player")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("39 46 6C", "cmp         dword ptr [esi+6Ch],eax")
    a.jcc_short("jne", "pu_rocket_end_done")             # it had not locked onto player 1
    t_mem(a, "3B", 6, MSL_HITOBJ, "cmp         esi,dword ptr %s")
    a.jcc_short("je", "pu_rocket_end_done")               # it reached the kart
    a.raw("83 7C 24 20 00", "cmp         dword ptr [esp+20h],0")
    a.jcc_short("je", "pu_rocket_end_done")               # its time ran out
    a.raw("8B 90 74 02 00 00", "mov         edx,dword ptr [eax+00000274h]")
    a.raw("83 FA %02X" % PU_SIREN, "cmp         edx,%s" % _imm(PU_SIREN))
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("83 FA %02X" % PU_SHIELD, "cmp         edx,%s" % _imm(PU_SHIELD))
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("D9 46 10", "fld         dword ptr [esi+10h]")       # it exploded close to player 1
    a.raw("D8 60 10", "fsub        dword ptr [eax+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 46 18", "fld         dword ptr [esi+18h]")
    a.raw("D8 60 18", "fsub        dword ptr [eax+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    t_mem(a, "D8", 3, "pu_escape", "fcomp       dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "pu_rocket_end_done")               # farther
    t_mov(a, "ebx", GP_POINTER)
    a.call("st_init")
    st_unlock_id(a, "escape")
    a.label("pu_rocket_end_done")
    a.raw("61", "popad")
    a.raw("83 C4 04", "add         esp,4")
    a.jmp(GAME_ELEMENTS)

    # The item box's update (BOX_HOOK, ecx = the box): a fake box of player 1 close to a box that
    # is there gets PU_NEARBOX.
    a.label("pu_box")
    a.raw("83 EC 24", "sub         esp,24h")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F9", "mov         edi,ecx")
    a.call("box_reg")                                     # the box for the improved karts (box_aim)
    a.raw("80 7F 68 00", "cmp         byte ptr [edi+68h],0")
    a.jcc_short("je", "pu_box_back")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_lea(a, "esi", PU_TAB)
    a.raw("B9 " + _le(PU_N), "mov         ecx,%s" % _imm(PU_N))
    a.label("pu_box_loop")
    a.raw("8B 06", "mov         eax,dword ptr [esi]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_box_next")
    a.raw("83 7E 04 %02X" % PU_FAKE, "cmp         dword ptr [esi+4],%s" % _imm(PU_FAKE))
    a.jcc_short("jne", "pu_box_next")
    a.raw("F6 46 14 %02X" % PU_MINE, "test        byte ptr [esi+14h],%s" % _imm(PU_MINE))
    a.jcc_short("je", "pu_box_next")
    a.raw("F6 46 14 %02X" % PU_NEARBOX, "test        byte ptr [esi+14h],%s" % _imm(PU_NEARBOX))
    a.jcc_short("jne", "pu_box_next")
    a.raw("D9 47 10", "fld         dword ptr [edi+10h]")
    a.raw("D8 60 10", "fsub        dword ptr [eax+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 47 18", "fld         dword ptr [edi+18h]")
    a.raw("D8 60 18", "fsub        dword ptr [eax+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    t_mem(a, "D8", 3, "pu_fake_m2", "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "pu_box_next")                      # not closer
    a.raw("80 4E 14 %02X" % PU_NEARBOX, "or          byte ptr [esi+14h],%s" % _imm(PU_NEARBOX))
    a.label("pu_box_next")
    a.raw("83 C6 %02X" % PU_SIZE, "add         esi,%s" % _imm(PU_SIZE))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "pu_box_loop")
    a.raw("61", "popad")
    a.label("pu_box_back")
    a.jmp(BOX_BACK)

    # Geschenkesammler (1.13). At a new race (st_frame_new; ebx = GameParameters, edi = player 1's
    # car, ebp = tune_T): the mask of all groups of the track (gp+50h), no group and no lap yet. Keeps all
    # registers.
    a.label("box_init")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8B 4B 50", "mov         ecx,dword ptr [ebx+50h]")             # the level of this race, 0..7
    a.raw("33 C0", "xor         eax,eax")
    a.raw("83 F9 %02X" % len(BOX_GROUPS), "cmp         ecx,%s" % _imm(len(BOX_GROUPS)))
    a.jcc_short("jae", "box_init_set")                    # no table: never earned
    disp = tdisp(a, "box_counts")
    a.raw("0F B6 8C 0D " + _le(disp), "movzx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.raw("D3 E0", "shl         eax,cl")
    a.raw("F7 D0", "not         eax")                    # (1 << groups) - 1
    a.label("box_init_set")
    t_mem(a, "89", 0, BOX_FULL, "mov         dword ptr %s,eax")
    t_mov(a, "eax", "km_lap0")                            # what the lap counter starts at (payload/laps.py)
    t_mem(a, "89", 0, BOX_LAP, "mov         dword ptr %s,eax")
    a.raw("33 C0", "xor         eax,eax")
    t_mem(a, "89", 0, BOX_MASK, "mov         dword ptr %s,eax")
    t_mem(a, "89", 0, BOX_OK, "mov         dword ptr %s,eax")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # A new lap of player 1 (esi = the car, ebp = tune_T): the lap before counts if it had every
    # group, else BOX_OK becomes BOX_FAIL for the rest of the race. Keeps all registers.
    a.label("box_lap")
    a.raw("50", "push        eax")
    a.raw("8B 86 " + _le(CAR_LAPS), "mov         eax,dword ptr [esi+%08Xh]" % CAR_LAPS)
    t_mem(a, "3B", 0, BOX_LAP, "cmp         eax,dword ptr %s")
    a.jcc_short("jle", "box_lap_done")
    t_mem(a, "89", 0, BOX_LAP, "mov         dword ptr %s,eax")
    t_mov(a, "eax", BOX_MASK)
    t_store(a, BOX_MASK, 0)
    t_mem(a, "3B", 0, BOX_FULL, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "box_lap_miss")
    rt_inc(a, BOX_OK)
    a.jmp_short("box_lap_done")
    a.label("box_lap_miss")
    t_store(a, BOX_OK, BOX_FAIL)
    a.label("box_lap_done")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # A kart took an item box (BOX_TAKE, edi = the box, ebp = the kart's index): if it is player 1,
    # the box's group goes into BOX_MASK.
    a.label("box_take")
    a.call("box_respawn")                                 # the box's respawn time ("Items", #43)
    a.raw("89 4F 6C", "mov         dword ptr [edi+6Ch],ecx")
    a.raw("C6 47 68 00", "mov         byte ptr [edi+68h],0")
    a.raw("60", "pushad")
    a.raw("8B F5", "mov         esi,ebp")
    a.call("tune_base")
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("8B 34 B1", "mov         esi,dword ptr [ecx+esi*4]")       # the kart
    t_mem(a, "3B", 6, RT_CAR, "cmp         esi,dword ptr %s")
    a.jcc_short("jne", "box_take_done")                   # not player 1
    a.call("box_lap")                                     # a lap counted in this frame
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B 4B 50", "mov         ecx,dword ptr [ebx+50h]")             # the level of this race, 0..7
    a.raw("83 F9 %02X" % len(BOX_GROUPS), "cmp         ecx,%s" % _imm(len(BOX_GROUPS)))
    a.jcc_short("jae", "box_take_done")
    disp = tdisp(a, "box_first")
    a.raw("0F B6 84 0D " + _le(disp), "movzx       eax,byte ptr [ebp+ecx+%08Xh]" % disp)
    disp = tdisp(a, "box_counts")
    a.raw("0F B6 8C 0D " + _le(disp), "movzx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("8D 04 40", "lea         eax,[eax+eax*2]")
    t_lea(a, "edx", "box_tab")
    a.raw("8D 14 82", "lea         edx,[edx+eax*4]")         # the track's first group: x, z, radius squared
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("box_take_loop")
    a.raw("3B D9", "cmp         ebx,ecx")
    a.jcc_short("jae", "box_take_done")                   # in no group
    a.raw("D9 47 10", "fld         dword ptr [edi+10h]")
    a.raw("D8 22", "fsub        dword ptr [edx]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 47 18", "fld         dword ptr [edi+18h]")
    a.raw("D8 62 04", "fsub        dword ptr [edx+4]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D8 5A 08", "fcomp       dword ptr [edx+8]")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "box_take_group")                  # inside its circle
    a.raw("83 C2 0C", "add         edx,0Ch")
    a.raw("43", "inc         ebx")
    a.jmp_short("box_take_loop")
    a.label("box_take_group")
    t_mem(a, "0F AB", 3, BOX_MASK, "bts         dword ptr %s,ebx")
    a.label("box_take_done")
    a.raw("61", "popad")
    a.jmp(BOX_TAKE_BACK)
