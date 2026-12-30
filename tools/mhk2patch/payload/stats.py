"""Stats and achievements while a race runs: the block in settings.dat, the counters of each frame,
the achievements of a race, the popup. The end of a race is in stats_finish, the pages in stats_pages.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_counters(a):
    """The stats block in settings.dat: its start and the conversions of older saves (st_init),
    the resets (st_reset_stats, st_reset_ach), a daily streak (st_streak), an achievement
    earned (st_unlock), the achievements with a threshold (st_check); a two-player race (st_two)."""
    # -- stats and achievements (1.12) ---------------------------------------------------------
    # The stats block gets its marker and zeros once. ebx = GameParameters. Keeps all registers.
    a.label("st_init")
    a.raw("81 BB %s %s" % (_le(ST["mark"]), _le(STATS_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["mark"], _imm(STATS_MAGIC)))
    a.jcc_short("je", "st_init_done")
    a.raw("60", "pushad")
    a.raw("8D BB " + _le(STATS), "lea         edi,[ebx+%08Xh]" % STATS)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le(len(ST_FIELDS)), "mov         ecx,%s" % _imm(len(ST_FIELDS)))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("C7 83 %s FF FF FF FF" % _le(ST["avg_track"]), "mov         dword ptr [ebx+%08Xh],0FFFFFFFFh" % ST["avg_track"])
    a.raw("C7 83 %s %s" % (_le(ST["mark"]), _le(STATS_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (ST["mark"], _imm(STATS_MAGIC)))
    a.raw("61", "popad")
    a.label("st_init_done")
    # the achievements' own counters (1.13): a save of 1.12 starts them from its stats; a save of
    # 1.12 or of the 1.13 work before the new list gets the new list's bits (ach_remap); a save of
    # the 1.13 work up to 2026-12-03 keeps its bits but Power-up-Meister's (ach_remap3); a_hits
    # starts from hits_given in these three. A save of 1.13 up to 1.14-pre (ACH_MAGIC_V4) keeps its
    # counters and its bits but that of the old Tempo 200 % (ach_remap4, #41 point 6)
    a.raw("81 BB %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC)))
    a.jcc_near("je", "st_init_ach")
    a.raw("60", "pushad")
    t_lea(a, "esi", "ach_remap4")
    a.raw("81 BB %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC_V4)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC_V4)))
    a.jcc_near("je", "st_init_bits")
    a.raw("8B 83 " + _le(ST["hits_given"]), "mov         eax,dword ptr [ebx+%08Xh]" % ST["hits_given"])
    a.raw("89 83 " + _le(ST["a_hits"]), "mov         dword ptr [ebx+%08Xh],eax" % ST["a_hits"])
    t_lea(a, "esi", "ach_remap3")
    a.raw("81 BB %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC_V3)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC_V3)))
    a.jcc_near("je", "st_init_bits")
    a.raw("81 BB %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC_V2)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC_V2)))
    a.jcc_short("je", "st_init_copied")
    for src, dst in ST_A_COPY:
        a.raw("8B 83 " + _le(ST[src]), "mov         eax,dword ptr [ebx+%08Xh]" % ST[src])
        a.raw("89 83 " + _le(ST[dst]), "mov         dword ptr [ebx+%08Xh],eax" % ST[dst])
    a.label("st_init_copied")
    for name in ST_A_NEW:
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    t_lea(a, "esi", "ach_remap")
    a.label("st_init_bits")                               # esi = the table of the save's version
    a.raw("FF B3 " + _le(ST["ach2"]), "push        dword ptr [ebx+%08Xh]" % ST["ach2"])
    a.raw("FF B3 " + _le(ST["ach"]), "push        dword ptr [ebx+%08Xh]" % ST["ach"])   # [esp]: the old bits
    for name in ("ach", "ach2"):
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("st_init_remap")
    a.raw("0F B6 04 31", "movzx       eax,byte ptr [ecx+esi]")
    a.raw("3D FF 00 00 00", "cmp         eax,0FFh")
    a.jcc_short("je", "st_init_next")                     # gone, or a harder rule now
    a.raw("0F A3 04 24", "bt          dword ptr [esp],eax")
    a.jcc_short("jae", "st_init_next")                    # not earned
    a.raw("0F AB 8B " + _le(ST["ach"]), "bts         dword ptr [ebx+%08Xh],ecx" % ST["ach"])
    a.label("st_init_next")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % len(ACHIEVEMENTS), "cmp         ecx,%s" % _imm(len(ACHIEVEMENTS)))
    a.jcc_short("jb", "st_init_remap")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C7 83 %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC)))
    a.raw("61", "popad")
    a.label("st_init_ach")
    # Phantomjäger's bits per list (REC, 1.13, 2026-12-06): zeros, then the old bits of the classes
    # 0..4 (rec_bits, bit class * 8 + track - 1) at their slots; the tuning class's are dropped
    a.raw("81 BB %s %s" % (_le(REC), _le(REC_MAGIC)), "cmp         dword ptr [ebx+%08Xh],%s" % (REC, _imm(REC_MAGIC)))
    a.jcc_short("je", "st_init_rec_done")
    a.raw("60", "pushad")
    a.raw("8D BB " + _le(REC_BITS), "lea         edi,[ebx+%08Xh]" % REC_BITS)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le(REC_DWORDS), "mov         ecx,%s" % _imm(REC_DWORDS))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("st_init_rec")
    a.raw("0F A3 8B " + _le(ST["rec_bits"]), "bt          dword ptr [ebx+%08Xh],ecx" % ST["rec_bits"])
    a.jcc_short("jae", "st_init_rec_next")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("C1 E8 03", "shr         eax,3")                # the class
    a.call("hs_row")                                      # 0..4: the stock rows, keeps the rest
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("83 E2 07", "and         edx,7")                # track - 1
    a.raw("03 C2", "add         eax,edx")
    a.raw("0F AB 83 " + _le(REC_BITS), "bts         dword ptr [ebx+%08Xh],eax" % REC_BITS)
    a.label("st_init_rec_next")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 28", "cmp         ecx,28h")               # 5 classes x 8 tracks
    a.jcc_short("jb", "st_init_rec")
    a.raw("C7 83 %s %s" % (_le(REC), _le(REC_MAGIC)), "mov         dword ptr [ebx+%08Xh],%s" % (REC, _imm(REC_MAGIC)))
    a.raw("61", "popad")
    a.label("st_init_rec_done")
    # the bits of the Mix presets: a save without them gets zeros, and ach_first looks at its times
    ins(a, f"cmp [ebx+{ACH_MIX}],{ACH_MIX_MAGIC}; je st_init_mix_done; cmp [ebx+{ACH_MIX}],{ACH_MIX_NEW}; je st_init_mix_done; mov [ebx+{ACH_MIX}],{ACH_MIX_NEW}",
        *(f"mov [ebx+{ACH_MIX_BITS + 4 * k}],0" for k in range(2)), "st_init_mix_done:; ret")

    # Flags "below or equal" in a two-player race (modes 2 duel, 3 championship of two): the
    # popup goes into player 1's half. ebx = GameParameters. Keeps all registers.
    a.label("st_two")
    a.raw("50", "push        eax")
    a.raw("8B 43 1C", "mov         eax,dword ptr [ebx+1Ch]")
    a.raw("83 E8 02", "sub         eax,2")
    a.raw("83 F8 01", "cmp         eax,1")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The resets (1.13, from the question page). ebx = GameParameters, ebp = tune_T. Keep all registers.
    a.label("st_reset_stats")
    for name in ST_RESET_STATS:
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    a.raw("C7 83 %s FF FF FF FF" % _le(ST["avg_track"]), "mov         dword ptr [ebx+%08Xh],0FFFFFFFFh" % ST["avg_track"])
    a.raw("C3", "ret")
    a.label("st_reset_ach")
    for name in ST_RESET_ACH:
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    for k in range(REC_DWORDS):                           # Phantomjäger's bits per list; the marker stays
        a.raw("C7 83 %s 00 00 00 00" % _le(REC_BITS + 4 * k), "mov         dword ptr [ebx+%08Xh],0" % (REC_BITS + 4 * k))
    ins(a, *(f"mov [ebx+{ACH_MIX_BITS + 4 * k}],0" for k in range(2)))       # ... and the Mix presets
    for f in (ST_POP_Q, ST_POP_Q + 4, ST_POP_CUR):      # no popup of an achievement that is gone
        t_store(a, f, 0)
    a.raw("C3", "ret")

    # One more day of a daily streak: eax = today, edi = the streak's three dwords (days in a row,
    # the last day, the longest). Clobbers edx.
    a.label("st_streak")
    a.raw("8B 57 04", "mov         edx,dword ptr [edi+4]")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "st_streak_done")                   # played today already
    a.raw("42", "inc         edx")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "st_streak_more")                   # yesterday: one more
    a.raw("C7 07 00 00 00 00", "mov         dword ptr [edi],0")
    a.label("st_streak_more")
    a.raw("FF 07", "inc         dword ptr [edi]")
    a.raw("89 47 04", "mov         dword ptr [edi+4],eax")
    a.raw("8B 17", "mov         edx,dword ptr [edi]")
    a.raw("3B 57 08", "cmp         edx,dword ptr [edi+8]")
    a.jcc_short("jbe", "st_streak_done")
    a.raw("89 57 08", "mov         dword ptr [edi+8],edx")
    a.label("st_streak_done")
    a.raw("C3", "ret")

    # How far "Eine Woche" is on the day eax (challenge_week_days): a_week = the days of this week from Monday on, each driven on its day, 0 with a gap.
    # From the achievements' own streak. ebx = GameParameters. Keeps all registers.
    ins(a, f"st_week:; pushad; mov edi,[ebx+{ST['a_lastday']}]; mov ecx,eax; sub ecx,edi; cmp ecx,1; ja st_week_none; call wk_monday; sub edi,eax; jb st_week_none; inc edi; cmp [ebx+{ST['a_streak']}],edi; jae st_week_set",
        f"st_week_none:; xor edi,edi", f"st_week_set:; mov [ebx+{ST['a_week']}],edi; popad; ret")

    # Achievement eax is earned (once): its bit, and the popup queue. ebx = GameParameters,
    # ebp = tune_T. Keeps all registers.
    a.label("st_unlock")
    a.raw("0F AB 83 " + _le(ST["ach"]), "bts         dword ptr [ebx+%08Xh],eax" % ST["ach"])
    a.jcc_short("jb", "st_unlock_done")
    t_mem(a, "0F AB", 0, ST_POP_Q, "bts         dword ptr %s,eax")
    a.label("st_unlock_done")
    a.raw("C3", "ret")

    # The achievements with a threshold (st_table). ebx = GameParameters, ebp = tune_T. Keeps all.
    a.label("st_check")
    a.raw("60", "pushad")
    a.raw("8B 83 " + _le(ST["preset_bits"]), "mov         eax,dword ptr [ebx+%08Xh]" % ST["preset_bits"])
    a.raw("25 " + _le(PRESETS_OWN_MASK), "and         eax,%s" % _imm(PRESETS_OWN_MASK))
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("st_check_count")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_check_counted")
    a.raw("8D 50 FF", "lea         edx,[eax-1]")
    a.raw("23 C2", "and         eax,edx")
    a.raw("41", "inc         ecx")
    a.jmp_short("st_check_count")
    a.label("st_check_counted")
    a.raw("89 8B " + _le(ST["presets_n"]), "mov         dword ptr [ebx+%08Xh],ecx" % ST["presets_n"])
    t_lea(a, "esi", "st_table")
    a.label("st_check_loop")
    a.raw("8B 06", "mov         eax,dword ptr [esi]")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "st_check_done")
    a.raw("0F A3 83 " + _le(ST["ach"]), "bt          dword ptr [ebx+%08Xh],eax" % ST["ach"])
    a.jcc_short("jb", "st_check_next")
    a.raw("8B 4E 04", "mov         ecx,dword ptr [esi+4]")
    a.raw("83 7E 0C 00", "cmp         dword ptr [esi+0Ch],0")
    a.jcc_short("jne", "st_check_float")
    a.raw("8B 14 0B", "mov         edx,dword ptr [ebx+ecx]")
    a.raw("3B 56 08", "cmp         edx,dword ptr [esi+8]")
    a.jcc_short("jl", "st_check_next")
    a.jmp_short("st_check_earned")
    a.label("st_check_float")
    a.raw("D9 04 0B", "fld         dword ptr [ebx+ecx]")
    a.raw("D8 5E 08", "fcomp       dword ptr [esi+8]")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "st_check_next")                  # below the threshold
    a.label("st_check_earned")
    a.raw("8B 06", "mov         eax,dword ptr [esi]")       # fnstsw took ax
    a.call("st_unlock")
    a.label("st_check_next")
    a.raw("83 C6 10", "add         esi,10h")
    a.jmp_short("st_check_loop")
    a.label("st_check_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_frame(a):
    """Every HUD frame of player 1: time, distance, top speed, crashes, power-ups (st_frame)."""
    # Every HUD frame of player 1 (edx = the car, ebp = tune_T): race time, distance, top speed,
    # crashes, power-ups fired and hits, for the stats and this race. Keeps all registers.
    a.label("st_frame")
    a.raw("60", "pushad")
    a.raw("8B FA", "mov         edi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.call("st_init")
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")                # the race clock
    t_mem(a, "3B", 7, RT_CAR, "cmp         edi,dword ptr %s")
    a.jcc_short("jne", "st_frame_new")
    t_mem(a, "D8", 2, RT_LAST, "fcom        dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_near("je", "st_frame_have")                     # the clock did not go back
    a.label("st_frame_new")                               # a new race, or a restart
    t_mem(a, "89", 7, RT_CAR, "mov         dword ptr %s,edi")
    a.raw("33 C0", "xor         eax,eax")
    for f in (RT_DIST, RT_TIME, RT_FLAGS, RT_ANIM, RT_STATE, RT_TROPHY, RT_N_CRASH, RT_TOP, RT_N_USED, RT_N_GIVEN, RT_N_HIT,
              DBG_CRASH_T, DBG_CRASH_ANIM, DBG_CRASH_PREV, DBG_USED_T, DBG_USED_ITEM, DBG_HIT_T, DBG_HIT_TYPE, DBG_GIVEN_T,
              RT_LAPS, RT_BEHIND_T, RT_CAN_T, RT_VTOP, RT_LOW0, RT_LOW1, RT_LOW_T):
        t_mem(a, "89", 0, f, "mov         dword ptr %s,eax")
    a.raw("51", "push        ecx")                     # Platz da!'s arrays of every kart (issue #16)
    a.raw("57", "push        edi")
    t_lea(a, "edi", "km_ram_t")
    n = (KM_SIZE["km_ram_t"] + KM_SIZE["km_ram_anim"]) // 4
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("5F", "pop         edi")
    a.raw("59", "pop         ecx")
    t_store(a, RT_HELD, 0xFFFFFFFF)
    # the animation the kart starts with is no crash: a restart (and a race the tests start from
    # the main menu) begins with the respawn 20 while the clock stands at 0 (fixed in 1.13)
    a.raw("8B 87 " + _le(CAR_ANIM), "mov         eax,dword ptr [edi+%08Xh]" % CAR_ANIM)
    t_mem(a, "89", 0, RT_ANIM, "mov         dword ptr %s,eax")
    t_mem(a, "D9", 2, RT_LAST, "fst         dword ptr %s")
    a.call("pu_clear")
    a.call("box_init")
    a.label("st_frame_have")
    a.raw("D9 C0", "fld         st(0)")
    t_mem(a, "D8", 4, RT_LAST, "fsub        dword ptr %s")
    a.raw("D9 C9", "fxch        st(1)")
    t_mem(a, "D9", 3, RT_LAST, "fstp        dword ptr %s")       # st0 = the step
    t_mem(a, "D8", 2, "st_quarter", "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "st_frame_step")                   # <= 0.25 s
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 EE", "fldz")
    a.label("st_frame_step")
    a.raw("8B 87 " + _le(CAR_STATE), "mov         eax,dword ptr [edi+%08Xh]" % CAR_STATE)
    t_mem(a, "89", 0, RT_STATE, "mov         dword ptr %s,eax")
    a.raw("83 F8 02", "cmp         eax,2")
    a.jcc_near("jne", "st_frame_skip")                    # only while racing
    for k, off in enumerate((CAR_VELOCITY, CAR_VELOCITY + 8)):     # the speed over the ground (x, z)
        a.raw("D9 87 " + _le(off), "fld         dword ptr [edi+%08Xh]" % off)
        a.raw("D8 C8", "fmul        st,st(0)")
        if k:
            a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")                               # v, step
    # the speed for the top speeds: min(v, max(RT_VTOP + TOP_RISE * step, the held speed)), see RT_VTOP (model.top_speed).
    # All are >= 0, so their bits compare as integers: eax = v, ecx = the held speed, edx = the limit
    ins(a, "push eax; fst [esp]; pop eax")
    a.raw("D9 C1", "fld         st(1)")                   # step, v, step
    ins(a, f"fadd [ebp+{at(a, RT_LOW_T)}]; fstp [ebp+{at(a, RT_LOW_T)}]; mov ecx,[ebp+{at(a, RT_LOW1)}]",
        f"cmp [ebp+{at(a, RT_LOW_T)}],{f32_bits(TOP_HOLD)}; jl st_frame_window")
    ins(a, f"mov [ebp+{at(a, RT_LOW0)}],ecx; mov ecx,eax; xor edx,edx; mov [ebp+{at(a, RT_LOW_T)}],edx", "st_frame_window:")
    ins(a, "cmp eax,ecx; jge st_frame_low; mov ecx,eax", f"st_frame_low:; mov [ebp+{at(a, RT_LOW1)}],ecx",
        f"cmp ecx,[ebp+{at(a, RT_LOW0)}]; jle st_frame_held_v; mov ecx,[ebp+{at(a, RT_LOW0)}]", "st_frame_held_v:")
    a.raw("D9 C1", "fld         st(1)")
    t_mem(a, "D8", 1, "st_rise", "fmul        dword ptr %s")
    t_mem(a, "D8", 0, RT_VTOP, "fadd        dword ptr %s")
    ins(a, "push eax; fstp [esp]; pop edx; cmp edx,ecx; jge st_frame_limit; mov edx,ecx", "st_frame_limit:; cmp edx,eax; jle st_frame_rise; mov edx,eax",
        f"st_frame_rise:; mov [ebp+{at(a, RT_VTOP)}],edx; fld [ebp+{at(a, RT_VTOP)}]")      # vtop, v, step
    # the stats and the achievements' copies of them (player 1 in every mode, two players too);
    # the achievements' top speed only until a Turbodose in this race (500 km/h, 1.13)
    rt_flags = tdisp(a, RT_FLAGS)
    a.raw("83 BF %s %02X" % (_le(CAR_ACTIVE_POWERUP), POWERUP_CAN),
          "cmp         dword ptr [edi+%08Xh],%s" % (CAR_ACTIVE_POWERUP, _imm(POWERUP_CAN)))
    a.jcc_short("jne", "st_frame_nocan")
    a.raw("83 8D %s %02X" % (_le(rt_flags), RT_CAN), "or          dword ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_CAN)))
    a.label("st_frame_nocan")
    a.raw("F6 85 %s %02X" % (_le(rt_flags), RT_CAN), "test        byte ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_CAN)))
    a.jcc_short("jne", "st_frame_atop")
    a.raw("D8 93 " + _le(ST["a_top"]), "fcom        dword ptr [ebx+%08Xh]" % ST["a_top"])
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "st_frame_atop")                   # not above the achievements' top speed
    a.raw("D9 93 " + _le(ST["a_top"]), "fst         dword ptr [ebx+%08Xh]" % ST["a_top"])
    a.label("st_frame_atop")
    a.raw("83 7B 10 %02X" % KMH250_CLASS, "cmp         dword ptr [ebx+10h],%s" % _imm(KMH250_CLASS))
    a.jcc_short("jne", "st_frame_k250")
    t_mem(a, "D8", 2, "st_kmh250", "fcom        dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "st_frame_k250")                   # below 250 km/h
    st_unlock_id(a, "kmh250")
    a.label("st_frame_k250")
    a.raw("D8 93 " + _le(ST["top"]), "fcom        dword ptr [ebx+%08Xh]" % ST["top"])
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "st_frame_top")                    # not above the top speed
    a.raw("D9 93 " + _le(ST["top"]), "fst         dword ptr [ebx+%08Xh]" % ST["top"])
    a.label("st_frame_top")
    t_mem(a, "D8", 2, RT_TOP, "fcom        dword ptr %s")       # ... and of this race
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "st_frame_rtop")
    t_mem(a, "D9", 2, RT_TOP, "fst         dword ptr %s")
    a.label("st_frame_rtop")
    a.raw("DD D8", "fstp        st(0)")                   # v, step
    a.raw("D8 C9", "fmul        st,st(1)")                # metres, step
    for rt, field, label in ((RT_DIST, "dist", "st_frame_dist"), (RT_TIME, "time", "st_frame_time")):
        a.raw("D9 C0", "fld         st(0)")
        t_mem(a, "D8", 0, rt, "fadd        dword ptr %s")
        t_mem(a, "D9", 3, rt, "fstp        dword ptr %s")
        for name in ("a_" + field, field):
            a.raw("D9 C0", "fld         st(0)")
            a.raw("D8 83 " + _le(ST[name]), "fadd        dword ptr [ebx+%08Xh]" % ST[name])
            a.raw("D9 9B " + _le(ST[name]), "fstp        dword ptr [ebx+%08Xh]" % ST[name])
        a.raw("DD D8", "fstp        st(0)")                # the metres, then the step
    # a crash: the driver's animation turns into one of the crash animations 16..19 (not the
    # scratch 21; a scratch just before keeps it the same crash, so grinding a wall counts once)
    a.raw("8B 87 " + _le(CAR_ANIM), "mov         eax,dword ptr [edi+%08Xh]" % CAR_ANIM)
    t_mem(a, "8B", 1, RT_ANIM, "mov         ecx,dword ptr %s")
    t_mem(a, "89", 0, RT_ANIM, "mov         dword ptr %s,eax")
    a.raw("8D 50 F0", "lea         edx,[eax-10h]")
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("ja", "st_frame_nocrash")
    a.raw("8D 51 F0", "lea         edx,[ecx-10h]")
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("jbe", "st_frame_nocrash")               # the same crash
    a.raw("83 F9 15", "cmp         ecx,15h")
    a.jcc_short("je", "st_frame_nocrash")
    st_inc(a, "crashes")
    rt_inc(a, RT_N_CRASH)
    disp = tdisp(a, RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_CRASH), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_CRASH)))
    t_mem(a, "89", 0, DBG_CRASH_ANIM, "mov         dword ptr %s,eax")
    t_mem(a, "89", 1, DBG_CRASH_PREV, "mov         dword ptr %s,ecx")
    dbg_stamp(a, DBG_CRASH_T)                                # the x87 stack is empty here
    a.label("st_frame_nocrash")
    # a reset (fallen off the track, set back): a crash too, and the rockets flying now no
    # longer count for "Entkommen"
    a.raw("83 F8 %02X" % CAR_ANIM_RESPAWN, "cmp         eax,%s" % _imm(CAR_ANIM_RESPAWN))
    a.jcc_short("jne", "st_frame_noreset")
    a.raw("83 F9 %02X" % CAR_ANIM_RESPAWN, "cmp         ecx,%s" % _imm(CAR_ANIM_RESPAWN))
    a.jcc_short("je", "st_frame_noreset")
    st_inc(a, "crashes")
    rt_inc(a, RT_N_CRASH)
    disp = tdisp(a, RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_CRASH), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_CRASH)))
    t_mem(a, "89", 0, DBG_CRASH_ANIM, "mov         dword ptr %s,eax")
    t_mem(a, "89", 1, DBG_CRASH_PREV, "mov         dword ptr %s,ecx")
    dbg_stamp(a, DBG_CRASH_T)                                # the x87 stack is empty here
    a.call("pu_reset")
    a.label("st_frame_noreset")
    # a power-up fired: the held one is gone (a hit takes it too, and starts the animation 24)
    a.raw("8B 87 " + _le(CAR_HELD_POWERUP), "mov         eax,dword ptr [edi+%08Xh]" % CAR_HELD_POWERUP)
    a.raw("83 BF %s %02X" % (_le(CAR_ANIM), CAR_ANIM_HIT), "cmp         dword ptr [edi+%08Xh],%s" % (CAR_ANIM, _imm(CAR_ANIM_HIT)))
    a.jcc_short("jne", "st_frame_held")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    t_mem(a, "89", 0, RT_HELD, "mov         dword ptr %s,eax")
    a.label("st_frame_held")
    # ... or one of several uses of it is done ("Anzahl"; edx = 1)
    ins(a, f"xor edx,edx; mov ecx,[edi+{CAR_KART}]; cmp ecx,{KARTS_MAX}; jae st_frame_more; movzx ecx,byte [ebp+ecx+{at(a, 'km_more')}]; test ecx,{MORE_USED}; jne st_frame_several; xor ecx,ecx",
        f"st_frame_several:; cmp ecx,[ebp+{at(a, RT_MORE)}]; je st_frame_more; mov [ebp+{at(a, RT_MORE)}],ecx; test ecx,ecx; je st_frame_more; inc edx", "st_frame_more:")
    t_mem(a, "8B", 1, RT_HELD, "mov         ecx,dword ptr %s")
    t_mem(a, "89", 0, RT_HELD, "mov         dword ptr %s,eax")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("js", "st_frame_nouse")
    ins(a, "test edx,edx; jne st_frame_use")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jns", "st_frame_nouse")
    a.label("st_frame_use")
    st_inc(a, "a_used")
    st_inc(a, "used")
    rt_inc(a, RT_N_USED)
    t_mem(a, "89", 1, DBG_USED_ITEM, "mov         dword ptr %s,ecx")
    dbg_stamp(a, DBG_USED_T)
    disp = tdisp(a, RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_USED), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_USED)))
    a.label("st_frame_nouse")
    a.call("st_race")
    a.call("st_check")
    a.jmp_short("st_frame_out")                           # the x87 stack is empty here
    a.label("st_frame_skip")
    a.raw("DD D8", "fstp        st(0)")
    a.label("st_frame_out")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_race_achievements(a):
    """The achievements of one race, each racing frame of player 1 (st_race)."""
    # The achievements of one race (1.13), each racing frame of player 1 after st_frame's counters:
    # a power-up picked up (Ohne Hilfe), the place at the start of the last lap (Aufholjagd), and
    # Platz da!: a kart that player 1 touched with the Blaulicht on (km_ram_t, the race clock) and
    # that crashes or is set back within RAM_S. edi = the car, ebx = GameParameters, ebp = tune_T;
    # the x87 stack is empty. Keeps all registers.
    a.label("st_race")
    a.raw("60", "pushad")
    a.raw("8B F7", "mov         esi,edi")
    a.call("box_lap")
    rt_flags = tdisp(a, RT_FLAGS)
    a.raw("83 BE %s 00" % _le(CAR_HELD_POWERUP), "cmp         dword ptr [esi+%08Xh],0" % CAR_HELD_POWERUP)
    a.jcc_short("jl", "st_race_nopick")
    a.raw("83 8D %s %02X" % (_le(rt_flags), RT_PICKED), "or          dword ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_PICKED)))
    a.label("st_race_nopick")
    a.raw("83 BE %s %02X" % (_le(CAR_ACTIVE_POWERUP), POWERUP_CAN),
          "cmp         dword ptr [esi+%08Xh],%s" % (CAR_ACTIVE_POWERUP, _imm(POWERUP_CAN)))
    a.jcc_short("jne", "st_race_nocan")
    t_mov(a, "eax", RT_LAST)
    t_mem(a, "89", 0, RT_CAN_T, "mov         dword ptr %s,eax")
    a.label("st_race_nocan")
    t_mov(a, "ecx", CAR_MANAGER)                             # the cars
    a.raw("8B 51 14", "mov         edx,dword ptr [ecx+14h]")
    a.raw("2B 51 10", "sub         edx,dword ptr [ecx+10h]")
    a.raw("C1 FA 02", "sar         edx,2")                  # the number of karts
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("jb", "st_race_first")                    # a duel or a time trial
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call(RACE_GET)
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("8B 40 48", "mov         eax,dword ptr [eax+48h]")
    a.raw("83 38 00", "cmp         dword ptr [eax],0")
    a.jcc_short("je", "st_race_first")
    t_mov(a, "eax", RT_LAST)
    t_mem(a, "89", 0, RT_BEHIND_T, "mov         dword ptr %s,eax")    # not first in this frame
    a.label("st_race_first")
    a.raw("8B 86 " + _le(CAR_LAPS), "mov         eax,dword ptr [esi+%08Xh]" % CAR_LAPS)
    t_mem(a, "3B", 0, RT_LAPS, "cmp         eax,dword ptr %s")
    a.jcc_short("je", "st_race_lap")
    t_mem(a, "89", 0, RT_LAPS, "mov         dword ptr %s,eax")
    a.raw("83 F8 %02X" % COMEBACK_LAP, "cmp         eax,%s" % _imm(COMEBACK_LAP))
    a.jcc_short("jne", "st_race_lap")                     # not the start of the last lap
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("jb", "st_race_lap")                      # a duel or a time trial
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call(RACE_GET)
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("8B 40 48", "mov         eax,dword ptr [eax+48h]")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")     # player 1's place, 0 = first
    a.raw("40", "inc         eax")
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jne", "st_race_lap")
    a.raw("83 8D %s %02X" % (_le(rt_flags), RT_LASTLAP), "or          dword ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_LASTLAP)))
    a.label("st_race_lap")
    ram_n, ram_t_at, ram_anim_at = KARTS_MAX, "km_ram_t", "km_ram_anim"
    a.raw("83 FA %02X" % ram_n, "cmp         edx,%s" % _imm(ram_n))
    a.jcc_near("ja", "st_race_done")
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("33 FF", "xor         edi,edi")
    a.label("st_race_kart")
    a.raw("3B FA", "cmp         edi,edx")
    a.jcc_near("jae", "st_race_done")
    a.raw("8B 04 B9", "mov         eax,dword ptr [ecx+edi*4]")
    a.raw("3B C6", "cmp         eax,esi")
    a.jcc_near("je", "st_race_next")
    a.raw("83 BE %s %02X" % (_le(CAR_ACTIVE_POWERUP), PU_SIREN),
          "cmp         dword ptr [esi+%08Xh],%s" % (CAR_ACTIVE_POWERUP, _imm(PU_SIREN)))
    a.jcc_short("jne", "st_race_anim")
    a.raw("D9 40 10", "fld         dword ptr [eax+10h]")
    a.raw("D8 66 10", "fsub        dword ptr [esi+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 40 18", "fld         dword ptr [eax+18h]")
    a.raw("D8 66 18", "fsub        dword ptr [esi+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    t_mem(a, "D8", 3, "ram_m2", "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "st_race_anim")                     # not this close
    t_mov(a, "eax", RT_LAST)
    ram_t = tdisp(a, ram_t_at)
    a.raw("89 84 BD " + _le(ram_t), "mov         dword ptr [ebp+edi*4+%08Xh],eax" % ram_t)
    a.label("st_race_anim")
    a.raw("8B 04 B9", "mov         eax,dword ptr [ecx+edi*4]")
    a.raw("8B 80 " + _le(CAR_ANIM), "mov         eax,dword ptr [eax+%08Xh]" % CAR_ANIM)
    a.raw("51", "push        ecx")
    ram_anim = tdisp(a, ram_anim_at)
    a.raw("0F B6 8C 3D " + _le(ram_anim), "movzx       ecx,byte ptr [ebp+edi+%08Xh]" % ram_anim)
    a.raw("88 84 3D " + _le(ram_anim), "mov         byte ptr [ebp+edi+%08Xh],al" % ram_anim)
    a.raw("83 E8 10", "sub         eax,10h")
    a.raw("83 F8 04", "cmp         eax,4")
    a.jcc_short("ja", "st_race_pop")                      # no crash (16..19) or reset (20) now
    a.raw("83 E9 10", "sub         ecx,10h")
    a.raw("83 F9 04", "cmp         ecx,4")
    a.jcc_short("jbe", "st_race_pop")                     # the same one as in the last frame
    a.raw("83 BC BD %s 00" % _le(ram_t), "cmp         dword ptr [ebp+edi*4+%08Xh],0" % ram_t)
    a.jcc_short("je", "st_race_pop")                      # never touched
    t_mem(a, "D9", 0, RT_LAST, "fld         dword ptr %s")
    a.raw("D8 A4 BD " + _le(ram_t), "fsub        dword ptr [ebp+edi*4+%08Xh]" % ram_t)
    t_mem(a, "D8", 3, "ram_s", "fcomp       dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "st_race_pop")                      # touched too long ago
    st_unlock_id(a, "ram")
    a.label("st_race_pop")
    a.raw("59", "pop         ecx")
    a.label("st_race_next")
    a.raw("47", "inc         edi")
    a.jmp("st_race_kart")
    a.label("st_race_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_popup(a):
    """The popup of an earned achievement in the race HUD (st_pop, st_pop_text, st_hud)."""
    # The popup to show now: eax = achievement or -1 (the next one from the queue after
    # ST_POP_MS). ebp = tune_T. Clobbers ecx, edx.
    a.label("st_pop")
    t_mem(a, "8B", 0, ST_POP_CUR, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_pop_take")
    t_call_import(a, IMP_TICKS)
    t_mem(a, "2B", 0, ST_POP_T, "sub         eax,dword ptr %s")
    a.raw("3D " + _le(ST_POP_MS), "cmp         eax,%s" % _imm(ST_POP_MS))
    a.jcc_short("jb", "st_pop_show")
    t_store(a, ST_POP_CUR, 0)
    a.label("st_pop_take")
    a.call("st_pop_next")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("js", "st_pop_none")
    a.raw("41", "inc         ecx")
    t_mem(a, "89", 1, ST_POP_CUR, "mov         dword ptr %s,ecx")
    t_call_import(a, IMP_TICKS)
    t_mem(a, "89", 0, ST_POP_T, "mov         dword ptr %s,eax")
    a.call("st_cheer_race")                               # a new popup: the cheer (1.14)
    a.label("st_pop_show")
    t_mem(a, "8B", 0, ST_POP_CUR, "mov         eax,dword ptr %s")
    a.raw("48", "dec         eax")
    a.raw("C3", "ret")
    a.label("st_pop_none")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.raw("C3", "ret")

    # ecx = the next achievement of the queue (taken out of it), or -1. ebp = tune_T. Clobbers eax.
    a.label("st_pop_next")
    for k in range(2):
        t_mem(a, "8B", 0, ST_POP_Q + 4 * k, "mov         eax,dword ptr %s")
        a.raw("0F BC C8", "bsf         ecx,eax")
        a.jcc_short("je", "st_pop_next%d" % k)
        a.raw("0F B3 C8", "btr         eax,ecx")
        t_mem(a, "89", 0, ST_POP_Q + 4 * k, "mov         dword ptr %s,eax")
        if k:
            a.raw("83 C1 20", "add         ecx,20h")
        a.raw("C3", "ret")
        a.label("st_pop_next%d" % k)
    a.raw("83 C9 FF", "or          ecx,0FFFFFFFFh")
    a.raw("C3", "ret")

    # The cheer of an earned achievement (1.14, #41 point 5): the shout of player 1's character,
    # through the game's sound path (the effects volume applies). st_cheer_race: from the race HUD,
    # player 1's kart (the first of the car list, as st_hud) gives the character and the place of
    # the 3D sound; nothing while that kart shouts itself (animation 22 / 23: the same sample).
    # No cheer in a menu (the trophy page): the menu's sound set has no character sounds, Find
    # would only log "AudioEvent ... not found".
    # ebp = tune_T. Keep all registers.
    a.label("st_cheer_race")
    a.raw("60", "pushad")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "st_cheer_done")
    a.raw("8B 50 10", "mov         edx,dword ptr [eax+10h]")
    a.raw("3B 50 14", "cmp         edx,dword ptr [eax+14h]")
    a.jcc_near("je", "st_cheer_done")
    a.raw("8B 32", "mov         esi,dword ptr [edx]")
    a.raw("85 F6", "test        esi,esi")
    a.jcc_near("je", "st_cheer_done")
    a.raw("8B 86 " + _le(CAR_ANIM), "mov         eax,dword ptr [esi+%08Xh]" % CAR_ANIM)
    a.raw("83 E8 %02X" % ANIM_SHOUT[0], "sub         eax,%s" % _imm(ANIM_SHOUT[0]))
    assert ANIM_SHOUT == (22, 23)
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("ja", "st_cheer_car")
    t_mem(a, "FF", 0, CHEER_SKIP, "inc         dword ptr %s")
    a.jmp("st_cheer_done")
    a.label("st_cheer_car")
    a.raw("8B 86 " + _le(CAR_CHAR), "mov         eax,dword ptr [esi+%08Xh]" % CAR_CHAR)
    a.raw("83 F8 06", "cmp         eax,6")
    a.jcc_short("ja", "st_cheer_done")
    a.raw("8D 04 80", "lea         eax,[eax+eax*4]")      # 5 sound names per character
    t_lea(a, "edx", SND_SHOUT0)
    a.raw("6A 01", "push        1")
    a.raw("FF 34 82", "push        dword ptr [edx+eax*4]")
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(FIND_SOUND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_cheer_done")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8D 46 10", "lea         eax,[esi+10h]")        # the kart's place, as the game's own shout
    a.raw("50", "push        eax")
    a.raw("8B 17", "mov         edx,dword ptr [edi]")
    a.raw("8B CF", "mov         ecx,edi")
    a.raw("FF 52 4C", "call        dword ptr [edx+4Ch]")
    a.raw("8B 17", "mov         edx,dword ptr [edi]")
    a.raw("8B CF", "mov         ecx,edi")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    t_mem(a, "FF", 0, CHEER_N, "inc         dword ptr %s")
    t_mem(a, "89", 7, CHEER_OBJ, "mov         dword ptr %s,edi")
    a.label("st_cheer_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The popup line of achievement eax into the text at edi (TXT_ST_POPUP with its name).
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("st_pop_text")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("05 " + _le(TXT_ACH_NAME0), "add         eax,%s" % _imm(TXT_ACH_NAME0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ST_POPUP), "push        %s" % _imm(TXT_ST_POPUP))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("C3", "ret")

    # From the race HUD of player 1 (eax = the x of the popup and the debug display, ecx = the HUD's y scale, both float
    # bits; ebp = tune_T): the stats of the frame, then the popup bottom left. Keeps all registers.
    a.label("st_hud")
    a.raw("60", "pushad")
    a.raw("81 EC 08 01 00 00", "sub         esp,108h")
    a.raw("89 44 24 04", "mov         dword ptr [esp+4],eax")
    a.raw("89 0C 24", "mov         dword ptr [esp],ecx")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "st_hud_done")
    a.raw("8B 50 10", "mov         edx,dword ptr [eax+10h]")
    a.raw("3B 50 14", "cmp         edx,dword ptr [eax+14h]")
    a.jcc_near("je", "st_hud_done")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "st_hud_done")
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")              # the y scale
    a.call("ch_hud_medal")
    a.call("st_frame")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")              # the x
    a.call("dbg_hud")
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")              # the y scale
    a.call("race_hud")
    a.call("st_pop")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("js", "st_hud_done")
    a.raw("8D 7C 24 08", "lea         edi,[esp+8]")
    a.call("st_pop_text")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mov(a, "ebx", GP_POINTER)
    a.call("st_two")
    a.jcc_short("jbe", "st_hud_two")
    t_mem(a, "D8", 1, "st_pop_y", "fmul        dword ptr %s")
    a.jmp_short("st_hud_y")
    a.label("st_hud_two")                                 # player 2's picture covers the lower half
    t_mem(a, "D8", 1, "st_pop_y2", "fmul        dword ptr %s")
    a.label("st_hud_y")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("FF 34 24", "push        dword ptr [esp]")                  # y
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")              # x
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call(HUD_FONT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(HUD_DRAW_TEXT)
    a.label("st_hud_done")
    a.raw("81 C4 08 01 00 00", "add         esp,108h")
    a.raw("61", "popad")
    a.raw("C3", "ret")
