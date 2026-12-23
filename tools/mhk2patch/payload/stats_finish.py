"""The end of a race for the stats and achievements: a finished race, a challenge's medal, a new
time trial record.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_finish(a):
    """The end of a race: the medal at the finish line (ch_hud_medal), the waiting popups as
    labels of a page (st_pop_labels), a finished race (st_finish), a challenge's medal and
    run (st_medal, st_challenge), a new time trial record (st_record)."""
    # In a challenge, once player 1 is through (edx = the car, car+264h = 3 from ch_finish): the
    # medal of its time big in the middle (TXT_CH_FIN_GOLD..; nothing without a medal). ecx = the
    # HUD's y scale (float bits), ebp = tune_T. Keeps all registers.
    a.label("ch_hud_medal")
    a.raw("60", "pushad")
    t_active(a)
    a.jcc_near("je", "ch_hud_medal_done")
    a.raw("83 BA 64 02 00 00 03", "cmp         dword ptr [edx+00000264h],3")
    a.jcc_near("jl", "ch_hud_medal_done")
    a.raw("BF " + _le(TXT_CH_FIN_GOLD), "mov         edi,%s" % _imm(TXT_CH_FIN_GOLD))
    a.raw("D9 82 58 02 00 00", "fld         dword ptr [edx+00000258h]")
    for k in range(3):
        t_mem(a, "D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(a, 0x41)
        a.jcc_short("jne", "ch_hud_medal_won")                                 # time <= medal
        a.raw("47", "inc         edi")
    a.raw("DD D8", "fstp        st(0)")
    a.jmp_short("ch_hud_medal_done")
    a.label("ch_hud_medal_won")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("83 EC 20", "sub         esp,20h")                  # +0 the y, +4 a std::string
    a.raw("89 0C 24", "mov         dword ptr [esp],ecx")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem(a, "D8", 1, "ch_fin_y", "fmul        dword ptr %s")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("ch_text")
    a.raw("8B D8", "mov         ebx,eax")
    a.call(HUD_FONT)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("FF 76 34", "push        dword ptr [esi+34h]")
    a.raw("FF 76 38", "push        dword ptr [esi+38h]")
    a.raw("C7 46 34 02 00 00 00", "mov         dword ptr [esi+34h],2")
    a.raw("C7 46 38 02 00 00 00", "mov         dword ptr [esi+38h],2")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")              # y
    a.raw("6A 00", "push        0")                                     # x (centred)
    a.raw("53", "push        ebx")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(HUD_DRAW_TEXT)
    a.raw("8F 46 38", "pop         dword ptr [esi+38h]")
    a.raw("8F 46 34", "pop         dword ptr [esi+34h]")
    a.raw("8D 4C 24 04", "lea         ecx,[esp+4]")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.label("ch_hud_medal_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The popups waiting in the queue as labels of a menu page (esi = menu), from y edx down.
    # ebp = tune_T. Keeps all registers.
    a.label("st_pop_labels")
    a.raw("60", "pushad")
    a.raw("8B DA", "mov         ebx,edx")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.label("st_pop_labels_next")
    a.call("st_pop_next")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("js", "st_pop_labels_done")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("8B FC", "mov         edi,esp")
    a.call("st_pop_text")
    a.raw("53", "push        ebx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("83 C3 1E", "add         ebx,1Eh")
    a.jmp_short("st_pop_labels_next")
    a.label("st_pop_labels_done")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A race of player 1 is finished (esi = the car; from ch_finish), in every mode. A duel has
    # no computer karts: it is no race against them, and no win counts there. Keeps all registers.
    a.label("st_finish")
    a.raw("60", "pushad")
    t_mov(a, "ebx", GP_POINTER)
    a.call("st_init")
    st_inc(a, "races")
    t_active(a)
    a.jcc_short("jne", "st_finish_opp")                   # a challenge: no lap race
    t_mem(a, "D9", 0, RT_TIME, "fld         dword ptr %s")
    t_mem(a, "D8", 2, "st_ten", "fcom        dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "st_finish_noavg")                 # under 10 s: forced or broken
    t_mem(a, "D9", 0, RT_DIST, "fld         dword ptr %s")
    a.raw("D8 F1", "fdiv        st,st(1)")
    a.raw("D8 93 " + _le(ST["avg"]), "fcom        dword ptr [ebx+%08Xh]" % ST["avg"])
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "st_finish_slower")                # not above the best average
    a.raw("D9 93 " + _le(ST["avg"]), "fst         dword ptr [ebx+%08Xh]" % ST["avg"])
    a.raw("8B 43 50", "mov         eax,dword ptr [ebx+50h]")   # the race's level (gp+20h: the menu's, 1.13 fix)
    a.raw("89 83 " + _le(ST["avg_track"]), "mov         dword ptr [ebx+%08Xh],eax" % ST["avg_track"])
    a.label("st_finish_slower")
    a.raw("DD D8", "fstp        st(0)")
    a.label("st_finish_noavg")
    a.raw("DD D8", "fstp        st(0)")
    a.label("st_finish_opp")
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")
    a.jcc_near("je", "st_finish_done")                    # a time trial
    a.raw("83 7B 1C 02", "cmp         dword ptr [ebx+1Ch],2")
    a.jcc_near("je", "st_finish_done")                    # a duel: no computer karts
    # Geschenkesammler: every lap with every group of item boxes (the last lap counts here if the
    # finish did not move car+264h on yet)
    t_mov(a, "esi", RT_CAR)
    a.call("box_lap")
    t_mov(a, "eax", BOX_OK)
    t_mov(a, "ecx", BOX_MASK)
    t_mem(a, "3B", 1, BOX_FULL, "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "st_finish_boxlap")
    a.raw("40", "inc         eax")
    a.label("st_finish_boxlap")
    ins(a, f"mov ecx,[ebp+{at(a, 'km_lap0')}]; test ecx,ecx; jg st_finish_boxes",      # every lap, at least three
        f"neg ecx; add ecx,{RACE_LAPS}; cmp eax,ecx")          # (eax can be BOX_FAIL: nothing is added to it)
    a.jcc_short("jl", "st_finish_boxes")                  # a lap without all, or too few laps
    disp = tdisp(a, BOX_FULL)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("je", "st_finish_boxes")                  # a track without a table
    st_unlock_id(a, "boxes")
    a.label("st_finish_boxes")
    a.call(RACE_GET)
    a.raw("8B 40 48", "mov         eax,dword ptr [eax+48h]")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")     # player 1's place, 0 = first
    st_inc(a, "opp_races")
    a.raw("8D 48 01", "lea         ecx,[eax+1]")
    a.raw("01 8B " + _le(ST["places"]), "add         dword ptr [ebx+%08Xh],ecx" % ST["places"])
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jne", "st_finish_done")
    st_inc(a, "wins")
    a.call("ach_gegner")                                  # Kopf an Kopf, Profis, David gegen Goliath (1.14)
    t_mem(a, "8B", 1, RT_FLAGS, "mov         ecx,dword ptr %s")
    a.raw("F6 C1 %02X" % RT_PICKED, "test        cl,%s" % _imm(RT_PICKED))
    a.jcc_short("jne", "st_finish_noitems")
    st_unlock_id(a, "noitems")
    a.label("st_finish_noitems")
    a.raw("F6 C1 %02X" % RT_LASTLAP, "test        cl,%s" % _imm(RT_LASTLAP))
    a.jcc_short("je", "st_finish_comeback")
    ins(a, f"cmp [ebp+{at(a, 'km_lap0')}],{RACE_LAPS - 1}; jge st_finish_comeback")      # one lap: its start is the grid
    st_unlock_id(a, "comeback")
    a.label("st_finish_comeback")
    for t in (RT_BEHIND_T, RT_CAN_T):                     # Turbofinish: both within PHOTO_S of the end
        t_mov(a, "eax", t)
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", "st_finish_photo")
        t_mem(a, "D9", 0, RT_LAST, "fld         dword ptr %s")
        t_mem(a, "D8", 4, t, "fsub        dword ptr %s")
        t_mem(a, "D8", 3, "photo_s", "fcomp       dword ptr %s")
        fpu_flags(a, 0x41)
        a.jcc_short("je", "st_finish_photo")              # longer ago
    st_unlock_id(a, "photo")
    a.label("st_finish_photo")
    assert WIN_CLASSES == tuple(range(WIN_CLASSES[0], WIN_CLASSES[-1] + 1))
    a.raw("8B 43 10", "mov         eax,dword ptr [ebx+10h]")
    a.raw("83 E8 %02X" % WIN_CLASSES[0], "sub         eax,%s" % _imm(WIN_CLASSES[0]))
    a.raw("83 F8 %02X" % (len(WIN_CLASSES) - 1), "cmp         eax,%s" % _imm(len(WIN_CLASSES) - 1))
    a.jcc_short("ja", "st_finish_class")                  # not 150 cc to 250 cc
    a.raw("F6 C1 %02X" % (RT_CRASH | RT_HIT), "test        cl,%s" % _imm(RT_CRASH | RT_HIT))
    a.jcc_short("jne", "st_finish_perfect")
    ins(a, f"cmp [ebp+{at(a, 'km_lap0')}],0; jg st_finish_perfect")      # at least three laps
    st_unlock_id(a, "perfect")
    a.label("st_finish_perfect")
    t_mem(a, "8B", 0, RT_N_CRASH, "mov         eax,dword ptr %s")
    a.raw("83 F8 %02X" % CRASHES_N, "cmp         eax,%s" % _imm(CRASHES_N))
    a.jcc_short("jl", "st_finish_class")
    st_unlock_id(a, "crashes15")
    a.label("st_finish_class")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "st_finish_done")
    a.call("tune_match")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jae", "st_finish_done")                  # an own preset, or none
    a.raw("0F AB 83 " + _le(ST["preset_bits"]), "bts         dword ptr [ebx+%08Xh],eax" % ST["preset_bits"])
    a.raw("83 F8 %02X" % PRESET_F1, "cmp         eax,%s" % _imm(PRESET_F1))
    a.jcc_short("jne", "st_finish_presets")
    st_unlock_id(a, "f1")
    a.label("st_finish_presets")
    a.label("st_finish_done")
    a.call("st_check")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # st0 = a time of the challenge drawn: ecx = its medal (0 gold .. 2 bronze, 3 none), st0 popped.
    # ebp = tune_T. Clobbers eax.
    a.label("st_medal")
    for k in range(3):
        a.raw("B9 %s" % _le(k), "mov         ecx,%s" % _imm(k))
        t_mem(a, "D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(a, 0x41)
        a.jcc_short("jne", "st_medal_done")               # time <= medal
    a.raw("B9 03 00 00 00", "mov         ecx,3")
    a.label("st_medal_done")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("C3", "ret")

    # A challenge run is finished (from ch_promote: the run's time in the run header; CH_BEST is
    # still the challenge's best before it, 0 for none). The challenges and medals count each
    # challenge once, with the medal of its best run (user, 2026-11-30): its first run counts it, a
    # faster run moves it to its new medal. Then the daily streak and the days with gold.
    # ebp = tune_T. Keeps all registers.
    a.label("st_challenge")
    a.raw("60", "pushad")
    t_mov(a, "ebx", GP_POINTER)
    a.call("st_init")
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    a.call("st_medal")
    t_mem(a, "8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "st_challenge_again")
    a.label("st_challenge_new")
    st_inc(a, "a_ch")
    st_inc(a, "ch")
    a.raw("FF 84 8B " + _le(ST["gold"]), "inc         dword ptr [ebx+ecx*4+%08Xh]" % ST["gold"])
    a.jmp_short("st_challenge_medal")
    a.label("st_challenge_again")
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    t_mem(a, "D8", 3, CH_BEST, "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "st_challenge_medal")               # not faster than its best
    a.raw("51", "push        ecx")
    t_mem(a, "D9", 0, CH_BEST, "fld         dword ptr %s")
    a.call("st_medal")
    a.raw("83 BC 8B %s 00" % _le(ST["gold"]), "cmp         dword ptr [ebx+ecx*4+%08Xh],0" % ST["gold"])
    a.raw("59", "pop         ecx")
    a.jcc_short("je", "st_challenge_new")                 # the stats were reset since its best: a new one there
    a.raw("51", "push        ecx")
    t_mem(a, "D9", 0, CH_BEST, "fld         dword ptr %s")
    a.call("st_medal")
    a.raw("FF 8C 8B " + _le(ST["gold"]), "dec         dword ptr [ebx+ecx*4+%08Xh]" % ST["gold"])
    a.raw("59", "pop         ecx")
    a.raw("FF 84 8B " + _le(ST["gold"]), "inc         dword ptr [ebx+ecx*4+%08Xh]" % ST["gold"])
    a.label("st_challenge_medal")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "st_challenge_daily")
    st_unlock_id(a, "gold")
    a.label("st_challenge_daily")
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_challenge_done")
    a.raw("51", "push        ecx")
    a.call("ch_today")
    a.raw("59", "pop         ecx")
    t_mem(a, "3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "st_challenge_done")               # an earlier day's challenge
    for name in ("streak", "a_streak"):                   # the stats' streak and the achievements' own
        a.raw("8D BB " + _le(ST[name]), "lea         edi,[ebx+%08Xh]" % ST[name])
        a.call("st_streak")
    a.label("st_challenge_gold")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "st_challenge_done")
    a.raw("3B 83 " + _le(ST["dgold_day"]), "cmp         eax,dword ptr [ebx+%08Xh]" % ST["dgold_day"])
    a.jcc_short("je", "st_challenge_done")
    st_inc(a, "dgold")
    a.raw("89 83 " + _le(ST["dgold_day"]), "mov         dword ptr [ebx+%08Xh],eax" % ST["dgold_day"])
    a.label("st_challenge_done")
    a.call("st_check")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A new time trial record (phantom_promote copied the run). Keeps all registers.
    a.label("st_record")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.call("st_init")
    st_inc(a, "records")
    # Phantomjäger (1.13): the run beat a record that this save set before in the same list
    # (REC_BITS, a bit per slot of the record table: each preset's list has its own, 2026-12-06);
    # esi = the run's header (+4Ch track from 1, +50h class)
    a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "st_record_done")
    a.raw("8B 4E 4C", "mov         ecx,dword ptr [esi+4Ch]")
    a.raw("8D 51 FF", "lea         edx,[ecx-1]")
    a.raw("83 FA 07", "cmp         edx,7")
    a.jcc_short("ja", "st_record_done")
    a.call("hs_eax_ecx")                                  # the list's row + track, as phantom_promote's table_entry
    a.raw("48", "dec         eax")
    a.raw("3D BF 00 00 00", "cmp         eax,0BFh")
    a.jcc_short("ja", "st_record_done")
    a.raw("0F AB 83 " + _le(REC_BITS), "bts         dword ptr [ebx+%08Xh],eax" % REC_BITS)
    a.jcc_short("jae", "st_record_done")                  # the first record in this list in this save
    st_inc(a, "a_beats")
    a.label("st_record_done")
    a.call("st_check")
    a.raw("61", "popad")
    a.raw("C3", "ret")
