"""Challenges in the race: the stretch, the HUD, the result pages, the pause page, the phantom
and the swap of the player's settings.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


def time_line(a, src_disp, text_id):    # the text at +40h: text_id with the time at [ebx+src_disp]
    a.raw("FF B3 " + _le(src_disp), "push        dword ptr [ebx+%08Xh]" % src_disp)
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("50", "push        eax")
    a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)


def result_label(a, y):                 # y None: it is in edx
    if y is None:
        a.raw("52", "push        edx")
    else:
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)


def div_by(a, n):                       # eax = eax / n, edx = eax % n (unsigned)
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("F7 F1", "div         eax,ecx")


def emit_race(a):
    """A challenge's race: the grid at its start (ch_grid) and the end after its length
    (ch_finish)."""
    # -- challenges (see CH_DATA) ---------------------------------------------
    # Race start, the grid (fn 0x4061E0): eax = LevelSettings; the value goes to [esp+18h].
    a.label("ch_grid")
    a.raw("55", "push        ebp")
    a.raw("51", "push        ecx")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("je", "ch_grid_stock")
    a.call("tp_grid")
    t_mem(a, "8B", 0, CH_START, "mov         eax,dword ptr %s")
    t_mem(a, "89", 0, CH_LAST, "mov         dword ptr %s,eax")
    a.raw("33 C9", "xor         ecx,ecx")
    t_mem(a, "89", 1, CH_DONE, "mov         dword ptr %s,ecx")
    t_mem(a, "89", 1, CH_CAN, "mov         dword ptr %s,ecx")              # the can comes again
    t_mem(a, "D9", 0, CH_LEN, "fld         dword ptr %s")
    a.raw("D9 C0", "fld         st(0)")
    t_mem(a, "D8", 4, "ch_band", "fsub        dword ptr %s")
    t_mem(a, "D9", 3, CH_LO, "fstp        dword ptr %s")
    t_mem(a, "D8", 0, "ch_band", "fadd        dword ptr %s")
    t_mem(a, "D9", 3, CH_HI, "fstp        dword ptr %s")
    a.jmp_short("ch_grid_store")
    a.label("ch_grid_stock")
    a.raw("8B 40 50", "mov         eax,dword ptr [eax+50h]")   # displaced: "start spline offset"
    a.label("ch_grid_store")
    t_mem(a, "89", 0, "km_front", "mov         dword ptr %s,eax")            # for lap_first
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("89 44 24 18", "mov         dword ptr [esp+18h],eax")
    a.jmp(CH_GRID_BACK)

    # Race update, per car in car state 2 (fn 0x4067B0): esi = car, ebx = its index; eax, ecx,
    # edx are free. Stock: finished at 3 laps. Challenge: car 0 sums its progress steps (each
    # taken into -0.5..0.5, so the wrap at 0 and set-backs count right) and is through at "length".
    a.label("ch_finish")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    a.jcc_near("je", "ch_finish_stock")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("jne", "ch_finish_not")
    # the power can, once per race, on the first racing frame
    t_mem(a, "8B", 0, CH_CAN, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_finish_has_can")
    a.raw("C7 86 %s %s" % (_le(CAR_HELD_POWERUP), _le(POWERUP_CAN)),
          "mov         dword ptr [esi+%08Xh],%s" % (CAR_HELD_POWERUP, _imm(POWERUP_CAN)))
    disp = tdisp(a, CH_CAN)
    a.raw("C7 85 %s 01 00 00 00" % _le(disp), "mov         dword ptr [ebp+%08Xh],1" % disp)
    a.label("ch_finish_has_can")
    a.raw("D9 86 24 02 00 00", "fld         dword ptr [esi+00000224h]")
    a.raw("D9 C0", "fld         st(0)")
    t_mem(a, "D8", 4, CH_LAST, "fsub        dword ptr %s")
    a.raw("D9 C9", "fxch        st(1)")
    t_mem(a, "D9", 3, CH_LAST, "fstp        dword ptr %s")
    t_mem(a, "D8", 2, "ch_half", "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "ch_finish_up")           # step <= 0.5
    t_mem(a, "D8", 4, "ch_one", "fsub        dword ptr %s")
    a.label("ch_finish_up")
    t_mem(a, "D8", 2, "ch_mhalf", "fcom        dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "ch_finish_sum")           # step >= -0.5
    t_mem(a, "D8", 0, "ch_one", "fadd        dword ptr %s")
    a.label("ch_finish_sum")
    t_mem(a, "D8", 0, CH_DONE, "fadd        dword ptr %s")
    t_mem(a, "D9", 2, CH_DONE, "fst         dword ptr %s")
    t_mem(a, "D8", 3, CH_LEN, "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "ch_finish_not")          # done < length
    # the time: the game sums the three lap times (fn 0x4378D0), and a challenge counts no lap,
    # so its lap timer becomes lap 1. The lap counter becomes 3: at the race end fn 0x437920
    # gives every kart with fewer laps estimated times (about 90 s) for the missing laps.
    a.raw("8B 86 50 02 00 00", "mov         eax,dword ptr [esi+00000250h]")
    a.raw("89 86 58 02 00 00", "mov         dword ptr [esi+00000258h],eax")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("89 86 5C 02 00 00", "mov         dword ptr [esi+0000025Ch],eax")
    a.raw("89 86 60 02 00 00", "mov         dword ptr [esi+00000260h],eax")
    a.raw("C7 86 64 02 00 00 03 00 00 00", "mov         dword ptr [esi+00000264h],3")
    # the cheering: the game sets [esp+17h] for a place under 3 (0x406B55), and then car state 3
    # (winner.anm, "RACE_finish") instead of 4 ("RACE_failure"). In a challenge: a medal.
    a.raw("D9 86 58 02 00 00", "fld         dword ptr [esi+00000258h]")
    t_mem(a, "D8", 3, CH_MEDALS + 8, "fcomp       dword ptr %s")
    fpu_flags(a, 0x41)
    a.raw("0F 95 44 24 1B", "setne       byte ptr [esp+1Bh]")                    # +4: ebp pushed
    ins(a, f"cmp [ebp+{at(a, CH_MEDALS)}],0; jne ch_finish_cheer; mov byte [esp+0x1B],1", "ch_finish_cheer:",     # no medals: as in a time trial
        f"cmp [ebp+{at(a, 'km_tp')}],0; je ch_finish_mine; mov eax,[esi+0x258]; call tp_finish; mov byte [esp+0x1B],al", "ch_finish_mine:")
    a.call("st_finish")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_FINISH_GO)
    a.label("ch_finish_not")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_FINISH_NOT)
    a.label("ch_finish_stock")
    a.raw("83 BE 64 02 00 00 03", "cmp         dword ptr [esi+00000264h],3")   # displaced
    a.jcc_short("jl", "ch_finish_not")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("jne", "ch_finish_go")
    a.call("st_finish")                                  # player 1's race is finished
    a.label("ch_finish_go")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_FINISH_GO)


def emit_hud(a):
    """A challenge's HUD: the metres left (ch_lapid, ch_lapnum) and the stretch on the minimap
    (ch_mapcol)."""
    # Hud::Draw, the lap line: text 100 ("Runde %d/3"), TXT_HUD_LAPS + the laps of this race or, in a challenge, TXT_CH_LEFT. edx = the string, eax =
    # the font, ecx free.
    a.label("ch_lapid")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("jne", "ch_lapid_ch")
    ins(a, f"mov ecx,[ebp+{at(a, 'km_lap0')}]; pop ebp; test ecx,ecx; je lapid_game; neg ecx; add ecx,{TXT_HUD_LAPS + LAPS_STD}; push ecx; jmp ch_lapid_rest", "lapid_game:")
    a.raw("6A 64", "push        64h")                # displaced
    a.jmp_short("ch_lapid_rest")
    a.label("ch_lapid_ch")
    a.raw("5D", "pop         ebp")
    a.raw("6A %02X" % TXT_CH_LEFT, "push        %s" % _imm(TXT_CH_LEFT))
    a.label("ch_lapid_rest")
    a.raw("52", "push        edx")                   # displaced
    a.raw("89 78 34", "mov         dword ptr [eax+34h],edi")
    a.jmp(CH_LAPID_BACK)

    # ... and its number: the lap, or (length - done) * path length in metres (1 unit = 1 m).
    # ecx = the player, eax = the text: both kept.
    a.label("ch_lapnum")
    a.raw("8B 54 8E 20", "mov         edx,dword ptr [esi+ecx*4+20h]")   # displaced
    a.raw("42", "inc         edx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    ins(a, f"sub edx,[ebp+{at(a, 'km_lap0')}]")
    t_active(a)
    a.jcc_short("je", "ch_lapnum_done")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("33 D2", "xor         edx,edx")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_lapnum_pop")
    a.raw("8B 48 1C", "mov         ecx,dword ptr [eax+1Ch]")
    a.call(PATH_LENGTH)
    t_mem(a, "D9", 0, CH_LEN, "fld         dword ptr %s")
    t_mem(a, "D8", 4, CH_DONE, "fsub        dword ptr %s")
    a.raw("DE C9", "fmulp       st(1),st")
    a.raw("52", "push        edx")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("5A", "pop         edx")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jge", "ch_lapnum_store")
    a.raw("33 D2", "xor         edx,edx")
    a.label("ch_lapnum_store")
    t_mem(a, "89", 2, CH_METRES, "mov         dword ptr %s,edx")      # for the tests
    a.label("ch_lapnum_pop")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.label("ch_lapnum_done")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_LAPNUM_BACK)

    # Hud::DisplayTrack, the colour of track-line vertex k: eax = the vertex array, ecx = 1Ch * (k + 1),
    # [esp+10h] = k / 2 (the path point), st0 = the number of points; edx is free. In a challenge
    # the point's place (k / 2) / n behind the start picks the colour: stretch, finish, rest.
    a.label("ch_mapcol")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("BA " + _le(0xFFC0C0C0), "mov         edx,%s" % _imm(0xFFC0C0C0))   # the stock colour
    t_active(a)
    a.jcc_short("je", "ch_mapcol_store")
    a.raw("50", "push        eax")
    a.raw("DB 44 24 18", "fild        dword ptr [esp+18h]")
    a.raw("D8 F1", "fdiv        st,st(1)")
    t_mem(a, "D8", 4, CH_START, "fsub        dword ptr %s")
    a.raw("D9 E4", "ftst")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "ch_mapcol_pos")
    t_mem(a, "D8", 0, "ch_one", "fadd        dword ptr %s")
    a.label("ch_mapcol_pos")
    for color, bound, mask in (("rest", CH_HI, 0x41),          # beyond the finish band
                               ("finish", CH_LO, 0x01)):       # in the finish band
        a.raw("BA " + _le(CH_COLORS[color]), "mov         edx,%s" % _imm(CH_COLORS[color]))
        t_mem(a, "D8", 2, bound, "fcom        dword ptr %s")
        fpu_flags(a, mask)
        a.jcc_short("je", "ch_mapcol_pop")
    a.raw("BA " + _le(CH_COLORS["stretch"]), "mov         edx,%s" % _imm(CH_COLORS["stretch"]))
    a.label("ch_mapcol_pop")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("58", "pop         eax")
    a.label("ch_mapcol_store")
    a.raw("89 54 01 F4", "mov         dword ptr [ecx+eax-0Ch],edx")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_MAP_BACK)


def emit_result(a):
    """The result pages: no highscore in a challenge (ch_top5), the phantom's driver
    (ch_ghostchar), "Deine Zeit", the medal and the best time of the day (ch_result,
    ch_result_lines, ch_tags), this race's line of the stats (rs_line), the result list
    (ch_list), the HUD's times top right (ch_hudbest, ch_next_medal, ch_hudlap, ch_hudmed, ch_hudtime, ch_hudrow)."""
    # The result pages' "top five?" (in place of the call): never in a challenge.
    a.label("ch_top5")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    a.raw("5D", "pop         ebp")
    a.jcc_near("je", TOP_FIVE)
    a.raw("32 C0", "xor         al,al")
    a.raw("C2 0C 00", "ret         0Ch")

    # The phantom's driver at race start (in place of "mov ebp,[edi+eax+0A9ECh]", eax =
    # GameParameters): in a challenge who drove its best time.
    a.label("ch_ghostchar")
    ins(a, f"call tune_base; cmp [ebp+{at(a, 'km_ph2make')}],0; je ch_ghostchar_first; mov ebp,[eax+0x58]; ret", "ch_ghostchar_first:")     # (the second phantom: the driver chosen)
    t_active(a)
    a.jcc_short("je", "ch_ghostchar_game")
    ins(a, f"mov ebp,[ebp+{at(a, CH_BESTCHAR)}]; ret")
    a.label("ch_ghostchar_game")
    a.raw("8B AC 07 EC A9 00 00", "mov         ebp,dword ptr [edi+eax+0000A9ECh]")   # displaced
    a.raw("C3", "ret")

    # The car reset loads each car's kart again (in place of "mov eax,[esi+330h]", esi = the car, its name is pushed):
    # the phantom in a challenge gets the driver of the best time, which a run since the race start may have set.
    # Frame after the pushes: +0 eax, +4 ebp, +8 the return address, +0Ch the name.
    a.label("ch_ghostcar")
    a.raw("8B 86 30 03 00 00", "mov         eax,dword ptr [esi+00000330h]")        # displaced
    ins(a, f"cmp byte [esi+{CAR_PHANTOM}],1; jne ch_ghostcar_out; push ebp; call tune_base")     # (the second one always has the driver chosen)
    t_active(a)
    ins(a, f"je ch_ghostcar_tt; mov eax,[ebp+{at(a, CH_BESTCHAR)}]; jmp ch_ghostcar_set",
        f"ch_ghostcar_tt:; push ecx; mov ecx,[ebp+{at(a, 'km_ttent')}]; test ecx,ecx; je ch_ghostcar_no; cmp [ecx+0x4C],0; je ch_ghostcar_no; mov ecx,[ecx+0x54]; cmp ecx,{CHARS}; jae ch_ghostcar_no; mov eax,ecx; pop ecx; jmp ch_ghostcar_set",
        "ch_ghostcar_no:; pop ecx; jmp ch_ghostcar_done",
        f"ch_ghostcar_set:; mov [esi+0x330],eax; push eax; shl eax,4; lea eax,[ebp+eax+{at(a, 'ch_car_names')}]; mov [esp+0x0C],eax; pop eax",
        "ch_ghostcar_done:; pop ebp", "ch_ghostcar_out:; ret")

    # The result overlay (esi = menu): in a challenge no lap lines, but "Deine Zeit" and, in a
    # daily one, the best time of the day or "Neue Bestzeit!". Frame: +0 a std::string, +40h the
    # text.
    a.label("ch_result")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    ins(a, f"jne ch_result_ch; cmp [ebp+{at(a, 'km_lap0')}],0; pop ebp; jne. laps_one")      # another number of laps
    a.raw("53", "push        ebx")                                               # displaced
    a.raw("53", "push        ebx")
    a.call(0x004017F0)
    a.jmp(CH_RESULT_BACK)

    a.label("ch_result_ch")
    a.raw("5D", "pop         ebp")
    a.call("ch_result_lines")
    a.jmp(CH_RESULT_END)

    # The result overlay's common end (esi = menu), in place of its first two instructions: a
    # line with this race of player 1 (TXT_RS_*: top speed, average, crashes; with computer karts
    # also the power-ups). Frame: +0 the text, +100h top speed, +104h average (km/h).
    a.label("rs_line")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B 43 1C", "mov         eax,dword ptr [ebx+1Ch]")             # the race mode
    a.raw("83 F8 02", "cmp         eax,2")
    a.jcc_near("je", "rs_line_done")
    a.raw("83 F8 03", "cmp         eax,3")
    a.jcc_near("je", "rs_line_done")
    a.raw("81 EC 08 02 00 00", "sub         esp,208h")
    t_mem(a, "D9", 0, RT_TOP, "fld         dword ptr %s")
    fc(a, "fmul", "kmh")
    a.raw("DB 9C 24 00 02 00 00", "fistp       dword ptr [esp+00000200h]")
    a.raw("C7 84 24 04 02 00 00 00 00 00 00", "mov         dword ptr [esp+00000204h],0")
    disp = tdisp(a, RT_TIME)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("je", "rs_line_text")                                     # no time: average 0
    t_mem(a, "D9", 0, RT_DIST, "fld         dword ptr %s")
    t_mem(a, "D8", 6, RT_TIME, "fdiv        dword ptr %s")
    fc(a, "fmul", "kmh")
    a.raw("DB 9C 24 04 02 00 00", "fistp       dword ptr [esp+00000204h]")
    a.label("rs_line_text")
    a.raw("BA " + _le(TXT_RS_TT), "mov         edx,%s" % _imm(TXT_RS_TT))
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")
    a.jcc_short("je", "rs_line_tt")                                       # a time trial
    a.raw("BA " + _le(TXT_RS_RACE), "mov         edx,%s" % _imm(TXT_RS_RACE))
    a.label("rs_line_tt")
    for f in (RT_N_HIT, RT_N_GIVEN, RT_N_USED, RT_N_CRASH):
        t_mem(a, "FF", 6, f, "push        dword ptr %s")
    a.raw("FF B4 24 14 02 00 00", "push        dword ptr [esp+00000214h]")   # the average
    a.raw("FF B4 24 14 02 00 00", "push        dword ptr [esp+00000214h]")   # the top speed
    a.raw("52", "push        edx")
    a.raw("8D 44 24 1C", "lea         eax,[esp+1Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("BF " + _le(RS_Y), "mov         edi,%s" % _imm(RS_Y))
    t_active(a)
    a.jcc_short("je", "rs_line_y")
    ins(a, f"mov edi,{RS_Y_TP}; cmp [ebp+{at(a, 'km_tp')}],0; jne. rs_line_y")
    ins(a, f"mov edi,{RS_Y_CH_NONE}; cmp [ebp+{at(a, CH_MEDALS)}],0; je rs_line_y")       # no medal times
    a.raw("BF " + _le(RS_Y_CH), "mov         edi,%s" % _imm(RS_Y_CH))
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    t_mem(a, "D8", 3, CH_MEDALS, "fcomp       dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "rs_line_y")                                        # slower than gold
    a.raw("BF " + _le(RS_Y_CH_GOLD), "mov         edi,%s" % _imm(RS_Y_CH_GOLD))
    a.label("rs_line_y")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 08 02 00 00", "add         esp,208h")
    a.label("rs_line_done")
    a.raw("61", "popad")
    a.raw("53", "push        ebx")                                               # displaced
    a.raw("8D 8C 24 64 07 00 00", "lea         ecx,[esp+00000764h]")
    a.jmp(RS_BACK)

    # The result list (page 0Fh, after the game added its three buttons; ebx = 0): in a
    # challenge no highscore table, but the result lines again and the challenge's title. Then
    # the page's end (0x424658: "Rennen wiederholen" selected, ebp = -1).
    a.label("ch_list")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("jne", "ch_list_ch")
    a.raw("5D", "pop         ebp")
    # outside a challenge, item 1 ("Phantom Kart übertragen", online, dead) becomes a grey label
    # (type 0: the keys skip it); a challenge makes it "Speichern"
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.raw("C7 41 %02X 00 00 00 00" % MENU_ITEM_SIZE, "mov         dword ptr [ecx+%02Xh],0" % MENU_ITEM_SIZE)
    a.raw("53", "push        ebx")                                               # displaced
    a.raw("8D 84 24 60 08 00 00", "lea         eax,[esp+00000860h]")
    a.jmp(CH_LIST_BACK)
    a.label("ch_list_ch")
    ins(a, f"mov [ebp+{at(a, 'km_chnextk')}],0; mov [ebp+{at(a, 'km_chnext')}],0; cmp [ebp+{at(a, 'km_tp')}],0; jne. tp_list")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.call("ch_save_text")
    # a next one in its list: its button above the way out, the four closer together
    ins(a, f"call ch_after; mov [ebp+{at(a, 'km_chnextk')}],eax; test eax,eax; je ch_list_way; mov eax,{RESULT_ITEM_NEXT}; call ch_after_text",
        f"mov eax,{TXT_CH_RETURN}; mov edx,{RESULT_Y_NEXT[-1]}; call tune_button; mov eax,[esi+0x134]")
    for k, y in enumerate(RESULT_Y_NEXT[:-1]):
        item_float(a, k, 0x28, y)
    ins(a, "jmp ch_list_lines", f"ch_list_way:; mov eax,{RESULT_ITEM_MENU}; call ch_return_text", "ch_list_lines:")
    a.call("ch_result_lines")
    ins(a, f"cmp [ebp+{at(a, 'km_chnextk')}],0; je ch_list_title; push {f32(-RESULT_LINES_UP)}; mov eax,[esi+0x134]; add eax,{(RESULT_ITEM_OUT + 1) * MENU_ITEM_SIZE}",
        "ch_list_up:; cmp eax,[esi+0x138]; jae ch_list_up_done; fld [eax+0x28]; fadd [esp]; fstp [eax+0x28]; add eax,%d; jmp ch_list_up" % MENU_ITEM_SIZE, "ch_list_up_done:; pop ecx", "ch_list_title:")
    a.raw("B8 " + _le(TXT_CH_TITLE), "mov         eax,%s" % _imm(TXT_CH_TITLE))
    a.call("tune_title")
    a.raw("5D", "pop         ebp")
    a.raw("83 CD FF", "or          ebp,0FFFFFFFFh")
    a.jmp(CH_LIST_END)

    # What follows the challenge just driven in its list: eax = its place (0: nothing), edx = the text of its button. A level only
    # when it is open: the one driven has a medal, or it was open before; else its text is grey (TXT_CH_NEXT_LOCKED).
    # Two players, Täglich, Zufall: nothing. ebp = tune_T. Clobbers ecx.
    near(a, f"ch_after:; mov edx,{TXT_CH_NEXT}; mov eax,[ebp+{at(a, 'km_chpage')}]; cmp eax,{PAGE_LV}; je ch_after_level; cmp eax,{PAGE_CHL}; jne ch_after_none",
         f"mov eax,[ebp+{at(a, CHL_SEL)}]; inc eax; cmp eax,[ebp+{at(a, CHL_COUNT)}]; jae ch_after_none; ret",
         f"ch_after_level:; call lv_cur; inc eax; mov ecx,eax; call lv_total; cmp ecx,eax; jae ch_after_none; mov eax,ecx; mov edx,{TXT_CH_NEXT}; cmp [ebp+{at(a, 'km_lvlist')}],0; jne ch_after_out",
         f"test byte [ebp+eax+{at(a, 'km_lvmed')}],{LV_LOCKED}; je ch_after_out",
         f"push eax; mov eax,[ebp+{at(a, CH_BEST)}]; call lv_medal; mov ecx,eax; pop eax; mov edx,{TXT_CH_NEXT}; test ecx,ecx; jne ch_after_out; mov edx,{TXT_CH_NEXT_LOCKED}; ret",
         "ch_after_none:; xor eax,eax", "ch_after_out:; ret")

    # Item eax of the page becomes the button for the next one: the text edx of ch_after, a label when it is grey (no key and no mouse
    # selects it). esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    near(a, f"ch_after_text:; cmp edx,{TXT_CH_NEXT_LOCKED}; jne ch_item_text; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; mov [ecx],0; jmp ch_item_text")
    # That button was pressed: the page of km_chpage starts the place of km_chnextk (km_chnext), the menu loads with the picture of its track.
    # ebp = tune_T. Keeps all registers.
    near(a, f"ch_after_press:; pushad; mov eax,[ebp+{at(a, 'km_chnextk')}]; mov [ebp+{at(a, 'km_chnext')}],eax; call ch_after_track; test eax,eax; js ch_after_press_out")
    t_mov(a, "ecx", GP_POINTER)
    ins(a, f"mov eax,[ecx+eax*4+{GP_TRACK_LIST}]; inc eax; push eax")
    t_lea(a, "eax", STR_LOADPIC_TRACK)
    ins(a, f"push eax; lea eax,[ebp+{at(a, 'km_chpicf')}]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, f"add esp,12; mov [ebp+{at(a, 'km_chpic')}],1", "ch_after_press_out:; popad; ret")
    # The track of place eax of the list of km_chpage: eax = its position in the track list, -1 without the file. Clobbers ecx, edx.
    near(a, f"ch_after_track:; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_LV}; jne ch_after_track_list; call lv_key; xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx; dec eax; ret",
         "ch_after_track_list:; push esi; push edi; mov edi,eax; call chl_open; mov esi,eax; cmp eax,-1; je ch_after_track_out; call chl_count; sub eax,edi; dec eax; js ch_after_track_close",
         f"mov ecx,eax; mov eax,esi; call chl_seek; sub esp,{CHL_ENTRY}; mov eax,esi; mov edx,esp; call chl_read; mov edi,[esp+{CHL_E_TRACK}]; add esp,{CHL_ENTRY}; mov eax,esi; call chl_close; mov eax,edi; jmp ch_after_track_out",
         "ch_after_track_close:; mov eax,esi; call chl_close; or eax,-1", "ch_after_track_out:; pop edi; pop esi; ret")
    # In place of the call between the path of the menu's loading picture ([esp+4]) and its read.
    a.label("load_pic")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    ins(a, f"cmp [ebp+{at(a, 'km_chpic')}],0; je load_pic_out; mov [ebp+{at(a, 'km_chpic')}],0; lea eax,[ebp+{at(a, 'km_chpicf')}]; mov [esp+8],eax", "load_pic_out:; pop ebp")
    a.jmp(LOADPIC_ORIG)

    # Item eax of the page says where the way out of a challenge's race leads (ch_return), or that it ends the turn of two players.
    # ch_item_text: it gets the text edx (an id). esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"ch_return_text:; mov edx,{TXT_CH_RETURN}; cmp [ebp+{at(a, 'km_tp')}],0; je ch_item_text; mov edx,{TXT_TP_END}",
        "ch_item_text:; push edi; mov edi,eax; sub esp,0x1C; mov eax,edx; mov edx,esp; call ch_text; mov edx,eax; mov eax,edi; call item_setstr; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, "add esp,0x1C; pop edi; ret")

    # The HUD's best time (top right; in place of "mov ecx,[esi+eax*4+18h] / push ecx", the
    # best lap of player eax): in a daily challenge the best time of the day, once there is one.
    a.label("ch_hudbest")
    a.raw("8B 4C 86 18", "mov         ecx,dword ptr [esi+eax*4+18h]")              # displaced
    a.raw("55", "push        ebp")
    a.call("tune_base")
    ins(a, f"cmp [ebp+{at(a, 'km_drhud')}],0; je ch_hudbest_best; mov ecx,[ebp+{at(a, 'km_drhud')}]; jmp ch_hudbest_done", "ch_hudbest_best:")     # the driver's own line
    t_active(a)
    a.jcc_short("je", "ch_hudbest_done")
    t_mem(a, "8B", 2, CH_BEST, "mov         edx,dword ptr %s")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "ch_hudbest_done")
    a.raw("8B CA", "mov         ecx,edx")
    a.label("ch_hudbest_done")
    a.raw("5D", "pop         ebp")
    a.raw("51", "push        ecx")                                               # displaced
    a.jmp(CH_HUDBEST_BACK)

    # eax = the next better medal than the challenge's best time (0 gold, 1 silver, 2 bronze: also without a best time),
    # -1 with gold or without medal times. The times are positive floats, so they compare like integers. ebp = tune_T. Clobbers edx.
    ins(a, f"ch_next_medal:; or eax,-1; cmp [ebp+{at(a, CH_MEDALS)}],0; je ch_next_medal_out; mov edx,[ebp+{at(a, CH_BEST)}]; mov eax,2; test edx,edx; je ch_next_medal_out",
        *(f"cmp edx,[ebp+{at(a, CH_MEDALS + 4 * k)}]; ja ch_next_medal_out; dec eax" for k in (2, 1, 0)), "ch_next_medal_out:; ret")

    # The lap line top right: in a challenge the next better medal (the lap time is the total time there), no line with gold.
    a.label("ch_hudlap")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    a.jcc_near("je", "ch_hudlap_game")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne ch_hudlap_two; call ch_next_medal; pop ebp; test eax,eax; js ch_hudlap_none",
        f"push edi; lea edx,[esp+0x28]; add eax,{TXT_CH_HUD_MEDAL}; push eax")
    a.jmp(CH_HUDLAP_BACK)
    a.label("ch_hudlap_none")
    a.jmp(CH_HUDLAP_END)
    # two players: the own best time of the turn
    ins(a, f"ch_hudlap_two:; call tp_own; pop ebp; test eax,eax; je ch_hudlap_none; push edi; lea edx,[esp+0x28]; push {TXT_HUD_BEST}")
    a.jmp(CH_HUDLAP_BACK)
    ins(a, "ch_hudlap_game:; pop ebp")
    a.raw("57", "push        edi")                                               # displaced
    a.raw("8D 54 24 28", "lea         edx,[esp+28h]")
    a.raw("6A 67", "push        67h")
    a.jmp(CH_HUDLAP_BACK)

    # Its time (in place of "mov ecx,[esi+eax*4+10h] / push ecx", the lap time of player eax): the medal's.
    a.label("ch_hudmed")
    a.raw("8B 4C 86 10", "mov         ecx,dword ptr [esi+eax*4+10h]")              # displaced
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("je", "ch_hudmed_done")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; je ch_hudmed_medal; call tp_own; mov ecx,eax; jmp ch_hudmed_done",
        f"ch_hudmed_medal:; call ch_next_medal; mov ecx,[ebp+eax*4+{at(a, CH_MEDALS)}]", "ch_hudmed_done:; pop ebp; push ecx")    # displaced
    a.jmp(CH_HUDMED_BACK)

    # ... and its text (in place of the call of HUD_TIME_TEXT): the menu's.
    a.label("ch_hudtime")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active(a)
    a.raw("5D", "pop         ebp")
    a.jcc_near("je", HUD_TIME_TEXT)
    a.jmp(TIME_TEXT)

    # The third line top right: for two players the time to beat of the other one, or no line.
    ins(a, f"ch_hudbeat:; push ebp; call tune_base; cmp [ebp+{at(a, 'km_tp')}],0; jne ch_hudbeat_two; cmp [ebp+{at(a, 'km_drhud')}],0; pop ebp; jne ch_hudbeat_own; push edi; lea ecx,[esp+0x28]; push {TXT_HUD_BEST}")    # displaced
    a.jmp(CH_HUDBEAT_BACK)
    a.label("ch_hudbeat_own")                                  # ... or the driver's own time (dr_hud)
    ins(a, "push ebp; call tune_base")
    t_mov(a, "eax", GP_POINTER)
    ins(a, f"pop ebp; mov eax,[eax+0x58]; add eax,{TXT_DR_HUD}; push edi; lea ecx,[esp+0x28]; push eax")
    a.jmp(CH_HUDBEAT_BACK)
    ins(a, f"ch_hudbeat_two:; call tp_beat; pop ebp; test eax,eax; je ch_hudbeat_none; lea eax,[edx+{TXT_TP_HUD_BEAT}]; push edi; lea ecx,[esp+0x28]; push eax")
    a.jmp(CH_HUDBEAT_BACK)
    ins(a, "ch_hudbeat_none:; mov ebp,15")
    a.jmp(CH_HUDBEAT_END)

    # The height of the best time's line: with gold in a challenge that of the lap line. st0 = the height
    # times the HUD's scale; eax = the text: kept.
    a.label("ch_hudrow")
    a.raw("D9 44 24 10", "fld         dword ptr [esp+10h]")                      # displaced
    a.raw("55", "push        ebp")
    a.call("tune_base")
    ins(a, f"cmp [ebp+{at(a, 'km_drhud')}],0; je ch_hudrow_best; cmp [ebp+{at(a, CH_ACTIVE)}],0; je ch_hudrow_own; push eax; call ch_next_medal; test eax,eax; pop eax; js ch_hudrow_stock")
    a.label("ch_hudrow_own")
    t_mem(a, "D8", 1, "dr_row", "fmul        dword ptr %s")                     # the driver's own time below the best one
    a.jmp_short("ch_hudrow_done")
    a.label("ch_hudrow_best")
    t_active(a)
    a.jcc_short("je", "ch_hudrow_stock")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne ch_hudrow_stock; push eax; call ch_next_medal; test eax,eax; pop eax; jns ch_hudrow_stock")
    t_mem(a, "D8", 1, HUD_ROW_LAP, "fmul        dword ptr %s")
    a.jmp_short("ch_hudrow_done")
    a.label("ch_hudrow_stock")
    t_mem(a, "D8", 1, HUD_ROW_BEST, "fmul        dword ptr %s")                  # displaced
    a.label("ch_hudrow_done")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_HUDROW_BACK)

    # eax = a time (float): eax = the opening colour tag of the best medal it reaches, edx = the
    # closing tag; two empty strings without a medal. ebp = tune_T. Clobbers ecx.
    a.label("ch_tags")
    a.raw("D9 00", "fld         dword ptr [eax]")
    for k in range(3):
        t_lea(a, "ecx", "ch_tag%d" % k)
        t_mem(a, "D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(a, 0x41)
        a.jcc_short("jne", "ch_tags_won")                                     # time <= medal
    a.raw("DD D8", "fstp        st(0)")
    t_lea(a, "eax", "ch_tag_none")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("C3", "ret")
    a.label("ch_tags_won")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B C1", "mov         eax,ecx")
    t_lea(a, "edx", "ch_tag_close")
    a.raw("C3", "ret")

    # The lines "Deine Zeit" and, in a daily challenge, the best time of the day or "Neue
    # Bestzeit!" (esi = menu). Keeps all registers.
    a.label("ch_result_lines")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne. tp_result_lines")
    a.raw("81 EC 40 01 00 00", "sub         esp,140h")
    time_line(a, PHANTOM_RUN + 0x58, TXT_CH_R_TIME)
    result_label(a, CH_R_Y[0])
    ins(a, f"mov edi,{TXT_CH_R_NONE}; cmp [ebp+{at(a, CH_MEDALS)}],0; je. ch_result_nomedal")       # no medal times: no such line
    # the medal won (the texts TXT_CH_R_GOLD.. follow each other), or none; silver, bronze and none
    # with the time of the next better medal
    a.raw("BF " + _le(TXT_CH_R_GOLD), "mov         edi,%s" % _imm(TXT_CH_R_GOLD))
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    for k in range(3):
        t_mem(a, "D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(a, 0x41)
        a.jcc_short("jne", "ch_result_won")                                     # time <= medal
        a.raw("47", "inc         edi")
    a.raw("DD D8", "fstp        st(0)")
    a.label("ch_result_next")
    disp = (tdisp(a, CH_MEDALS) - 4 * (TXT_CH_R_GOLD + 1)) & 0xFFFFFFFF      # the medal before edi's
    a.raw("FF B4 BD " + _le(disp), "push        dword ptr [ebp+edi*4+%08Xh]" % disp)
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.jmp_short("ch_result_medal")
    a.label("ch_result_won")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("81 FF " + _le(TXT_CH_R_GOLD), "cmp         edi,%s" % _imm(TXT_CH_R_GOLD))
    a.jcc_short("jne", "ch_result_next")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ch_result_medal")
    result_label(a, CH_R_Y[1])
    a.label("ch_result_nomedal")
    t_mem(a, "8B", 1, CH_NEWBEST, "mov         ecx,dword ptr %s")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "ch_result_best")
    a.raw("68 " + _le(TXT_CH_R_NEW), "push        %s" % _imm(TXT_CH_R_NEW))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp_short("ch_result_line")
    a.label("ch_result_best")
    t_mem(a, "8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "ch_result_done")
    # the best time in its medal's colour (TXT_CH_R_BEST: tag, time, tag)
    t_lea(a, "eax", CH_BEST)
    a.call("ch_tags")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    t_mem(a, "FF", 6, CH_BEST, "push        dword ptr %s")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("59", "pop         ecx")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_CH_R_BEST), "push        %s" % _imm(TXT_CH_R_BEST))
    a.raw("8D 44 24 50", "lea         eax,[esp+50h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.label("ch_result_line")
    ins(a, f"mov edx,{CH_R_Y_NONE}; cmp [ebp+{at(a, CH_MEDALS)}],0; je ch_result_line_y")
    a.raw("BA " + _le(CH_R_Y[2]), "mov         edx,%s" % _imm(CH_R_Y[2]))
    a.raw("81 FF " + _le(TXT_CH_R_GOLD), "cmp         edi,%s" % _imm(TXT_CH_R_GOLD))
    a.jcc_short("je", "ch_result_line_y")
    a.raw("BA " + _le(CH_R_Y_BEST2), "mov         edx,%s" % _imm(CH_R_Y_BEST2))
    a.label("ch_result_line_y")
    result_label(a, None)
    a.label("ch_result_done")
    a.raw("81 C4 40 01 00 00", "add         esp,140h")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_date(a):
    """Day, month and year of a day number (ch_date; challenge_date() is the same in Python)."""
    # eax = a day (days since 1601-01-01): eax = day of the month, ecx = month, edx = year
    # (H. Hinnant's civil_from_days; Python mirror challenge_date).
    a.label("ch_date")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("05 " + _le(CH_DAYS_1601_TO_0), "add         eax,%s" % _imm(CH_DAYS_1601_TO_0))
    div_by(a, 146097)
    a.raw("69 D8 " + _le(400), "imul        ebx,eax,%s" % _imm(400))            # era * 400
    a.raw("8B F2", "mov         esi,edx")                                     # doe
    a.raw("8B C6", "mov         eax,esi")
    div_by(a, 1460)
    a.raw("8B FE", "mov         edi,esi")
    a.raw("2B F8", "sub         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    div_by(a, 36524)
    a.raw("03 F8", "add         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    div_by(a, 146096)
    a.raw("2B F8", "sub         edi,eax")
    a.raw("8B C7", "mov         eax,edi")
    div_by(a, 365)                                                                  # yoe
    a.raw("03 D8", "add         ebx,eax")
    a.raw("69 F8 " + _le(365), "imul        edi,eax,%s" % _imm(365))
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E9 02", "shr         ecx,2")
    a.raw("03 F9", "add         edi,ecx")
    div_by(a, 100)
    a.raw("2B F8", "sub         edi,eax")
    a.raw("2B F7", "sub         esi,edi")                                     # doy
    a.raw("8D 44 B6 02", "lea         eax,[esi+esi*4+2]")
    div_by(a, 153)                                                                  # mp
    a.raw("8B F8", "mov         edi,eax")
    a.raw("69 C0 " + _le(153), "imul        eax,eax,%s" % _imm(153))
    a.raw("83 C0 02", "add         eax,2")
    div_by(a, 5)
    a.raw("2B F0", "sub         esi,eax")
    a.raw("46", "inc         esi")                                           # day
    a.raw("8D 4F 03", "lea         ecx,[edi+3]")                                 # month
    a.raw("83 FF 0A", "cmp         edi,0Ah")
    a.jcc_short("jb", "ch_date_month")
    a.raw("83 E9 0C", "sub         ecx,0Ch")
    a.label("ch_date_month")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("ja", "ch_date_year")
    a.raw("43", "inc         ebx")
    a.label("ch_date_year")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D3", "mov         edx,ebx")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_pause(a):
    """The pause page in a challenge: its line and the medal times (pause_ch)."""
    # The pause page in a challenge (from pause_info: esi = menu, ebx = GameParameters, ebp =
    # tune_T, its frame): the line with the challenge (daily: the date and the best time;
    # random: the seed), then the values, the top speed, the track and the driver.
    # Frame: +0, +20h two std::strings, +60h the line, +160h the values as words, +170h..17Fh
    # numbers, +180h the values text.
    a.label("pause_ch")
    # its way out, "Hauptmenü": item 5 of page 0Ah, item 6 of page 0Bh (where page 0Ah has its title, a label)
    ins(a, f"mov ecx,[esi+0x134]; mov eax,6; cmp [ecx+{6 * MENU_ITEM_SIZE}],1; je pause_ch_way; dec eax", "pause_ch_way:; push eax; call ch_return_text; call tp_pause_items")
    # a next one in its list: its button in place of the way out, which comes below it
    ins(a, f"call ch_after; mov [ebp+{at(a, 'km_chnextk')}],eax; mov ecx,eax; pop eax; test ecx,ecx; je pause_ch_items; push eax; call ch_after_text; pop eax; mov edx,{PAUSE_Y_WAY}; cmp eax,{PAUSE_ITEM_WAY[0x0A]}; jne pause_ch_next; mov edx,{PAUSE_Y_NEW[-1]}",
        f"pause_ch_next:; mov eax,{TXT_CH_RETURN}; call tune_button", "pause_ch_items:")
    a.raw("33 FF", "xor         edi,edi")                                     # no string at +0 yet
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "pause_ch_random")
    a.raw("C7 84 24 70 01 00 00 " + _le(TXT_CH_P_DAILY_NONE), "mov         dword ptr [esp+00000170h],%s" % _imm(TXT_CH_P_DAILY_NONE))
    a.raw("C7 84 24 74 01 00 00 00 00 00 00", "mov         dword ptr [esp+00000174h],0")
    t_mem(a, "8B", 1, CH_BEST, "mov         ecx,dword ptr %s")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "pause_ch_date")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("89 84 24 74 01 00 00", "mov         dword ptr [esp+00000174h],eax")
    t_lea(a, "eax", CH_BEST)
    a.call("ch_tags")
    a.raw("89 84 24 78 01 00 00", "mov         dword ptr [esp+00000178h],eax")   # the time's tags
    a.raw("89 94 24 7C 01 00 00", "mov         dword ptr [esp+0000017Ch],edx")
    a.raw("47", "inc         edi")
    a.raw("C7 84 24 70 01 00 00 " + _le(TXT_CH_P_DAILY), "mov         dword ptr [esp+00000170h],%s" % _imm(TXT_CH_P_DAILY))
    a.label("pause_ch_date")
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.call("ch_date")
    a.raw("FF B4 24 7C 01 00 00", "push        dword ptr [esp+0000017Ch]")    # the closing tag
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # the best time
    a.raw("FF B4 24 80 01 00 00", "push        dword ptr [esp+00000180h]")    # the opening tag
    a.raw("52", "push        edx")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    # its name, of a saved one with its number
    ins(a, f"mov ecx,[ebp+{at(a, CH_SAVED)}]; inc ecx; push ecx; mov eax,{TXT_CH_DAILY_NAME}; je pause_ch_unsaved; mov eax,{TXT_CHL_NAME_DAILY}", f"pause_ch_unsaved:; push eax; lea eax,[ebp+{at(a, 'km_lvname')}]; push eax; call tune_printf; add esp,12",
        f"lea eax,[ebp+{at(a, 'km_lvname')}]; push eax; push [esp+0x18C]; lea eax,[esp+0x80]; push eax; call tune_printf; add esp,0x24")
    a.jmp("pause_ch_head")
    a.label("pause_ch_random")
    # two players: who drives, the time left
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; je pause_ch_seed; call tp_left_ms; push edx; push eax; call tp_now; inc eax; push eax",
        f"push {TXT_TP_P_HEAD}; lea eax,[esp+0x70]; push eax; call tune_printf; add esp,20; xor edi,edi; jmp. pause_ch_head", "pause_ch_seed:")
    push_seed(a)
    # a level, a saved one: its name in front of the seed
    ins(a, f"call ch_names; test eax,eax; je pause_ch_other; push eax; push {TXT_LV_PAUSE}",
        "lea eax,[esp+0x70]; push eax; call tune_printf; add esp,20; jmp pause_ch_head", "pause_ch_other:")
    a.raw("68 " + _le(TXT_CH_P_RANDOM), "push        %s" % _imm(TXT_CH_P_RANDOM))
    a.raw("8D 44 24 6C", "lea         eax,[esp+6Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.label("pause_ch_head")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("je", "pause_ch_line")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.label("pause_ch_line")
    a.raw("68 " + _le(PAUSE_Y_HEAD), "push        %s" % _imm(PAUSE_Y_HEAD))
    a.raw("8D 44 24 64", "lea         eax,[esp+64h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    # the values and the top speed, as in the tuning class
    for k in range(PRESET_VALUES):
        a.raw("8B 83 " + _le(TUNE_VALUES + 4 * k), "mov         eax,dword ptr [ebx+%08Xh]" % (TUNE_VALUES + 4 * k))
        a.raw("66 89 84 24 %s" % _le(0x160 + 2 * k), "mov         word ptr [esp+%08Xh],ax" % (0x160 + 2 * k))
    a.raw("8D 94 24 60 01 00 00", "lea         edx,[esp+00000160h]")
    a.raw("8D 84 24 80 01 00 00", "lea         eax,[esp+00000180h]")
    a.raw("56", "push        esi")
    a.raw("BE " + _le(VALUES_PAUSE), "mov         esi,%s" % _imm(VALUES_PAUSE))
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("8D BC 24 80 01 00 00", "lea         edi,[esp+00000180h]")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("B8 " + _le(TXT_TOP_PAUSE[0]), "mov         eax,%s" % _imm(TXT_TOP_PAUSE[0]))
    a.call("top_text")
    # track, metres, start, driver behind the top speed
    a.raw("8B 43 20", "mov         eax,dword ptr [ebx+20h]")
    a.raw("05 " + _le(TXT_TRACK0), "add         eax,%s" % _imm(TXT_TRACK0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("89 84 24 70 01 00 00", "mov         dword ptr [esp+00000170h],eax")
    a.raw("8B 43 58", "mov         eax,dword ptr [ebx+58h]")
    a.raw("05 " + _le(TXT_CH_CHAR0), "add         eax,%s" % _imm(TXT_CH_CHAR0))
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("ch_text")
    a.raw("89 84 24 74 01 00 00", "mov         dword ptr [esp+00000174h],eax")
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    t_mem(a, "D9", 0, CH_LEN, "fld         dword ptr %s")
    disp = tdisp(a, "ch_paths")
    a.raw("D8 8C 8D " + _le(disp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    a.raw("DB 9C 24 78 01 00 00", "fistp       dword ptr [esp+00000178h]")
    t_mem(a, "D9", 0, CH_START, "fld         dword ptr %s")
    t_mem(a, "D8", 1, "ch_hundred", "fmul        dword ptr %s")
    a.raw("DB 9C 24 7C 01 00 00", "fistp       dword ptr [esp+0000017Ch]")
    a.raw("8B D7", "mov         edx,edi")
    a.label("pause_ch_end")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "pause_ch_print")
    a.raw("42", "inc         edx")
    a.jmp_short("pause_ch_end")
    a.label("pause_ch_print")
    a.raw("FF B4 24 74 01 00 00", "push        dword ptr [esp+00000174h]")    # driver
    a.raw("FF B4 24 80 01 00 00", "push        dword ptr [esp+00000180h]")    # start in percent
    a.raw("FF B4 24 80 01 00 00", "push        dword ptr [esp+00000180h]")    # metres
    a.raw("FF B4 24 7C 01 00 00", "push        dword ptr [esp+0000017Ch]")    # track
    a.raw("68 " + _le(TXT_CH_P_DRAW), "push        %s" % _imm(TXT_CH_P_DRAW))
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 18", "add         esp,18h")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("8D 4C 24 20", "lea         ecx,[esp+20h]")
    a.call(STR_DTOR)
    # a second line: the preset (its name at +0), unless a daily one has a tuning set, and the medals, if there are any
    ins(a, f"mov eax,[ebp+{at(a, CH_PRESET)}]; test eax,eax; js pause_ch_nopreset; mov edx,esp; call tune_preset_name; mov edx,edi",
        "pause_ch_end3:; cmp byte [edx],0; je pause_ch_preset; inc edx; jmp pause_ch_end3",
        f"pause_ch_preset:; mov eax,esp; push eax; push {TXT_CH_P_PRESET}; push edx; call tune_printf; add esp,12", "pause_ch_nopreset:",
        f"cmp [ebp+{at(a, CH_MEDALS)}],0; je. pause_ch_add")
    # (strings at +0, +20h, +40h, their texts at +170h..+178h)
    medal_times(a, 0x170)
    a.raw("8B D7", "mov         edx,edi")
    a.label("pause_ch_end2")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "pause_ch_medals")
    a.raw("42", "inc         edx")
    a.jmp_short("pause_ch_end2")
    a.label("pause_ch_medals")
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # bronze
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # silver
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # gold
    ins(a, f"mov eax,{TXT_CH_P_MEDALS}; cmp [ebp+{at(a, CH_PRESET)}],0; jl pause_ch_medals_id; mov eax,{TXT_CH_P_MEDALS_ON}", "pause_ch_medals_id:; push eax")
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    medal_strings_free(a)
    a.label("pause_ch_add")
    a.raw("68 " + _le(PAUSE_Y_VALUES), "push        %s" % _imm(PAUSE_Y_VALUES))
    a.raw("8D 84 24 84 01 00 00", "lea         eax,[esp+00000184h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.jmp("pause_info_done")


def emit_pause_next(a):
    """The pause page of a challenge with a button for the next one (pause_sel)."""
    # "Menu select" on item [esi+148h] of the pause page: eax = the item. The button for the next one stands where the game has the way
    # out: it notes the place and leaves as that. The way out below it (two behind) becomes the game's. Keeps all other registers.
    a.label("pause_sel")
    ins(a, "push ebp; push ecx; mov eax,[esi+0x148]")
    a.call("tune_base")
    t_active(a)
    ins(a, f"je pause_sel_out; cmp [ebp+{at(a, 'km_chnextk')}],0; je pause_sel_out; mov ecx,{PAUSE_ITEM_WAY[0x0A]}; cmp [esi+0x140],10; je pause_sel_item; inc ecx",
        "pause_sel_item:; cmp eax,ecx; jne pause_sel_way; call ch_after_press; jmp pause_sel_out",
        "pause_sel_way:; sub eax,2; cmp eax,ecx; mov eax,[esi+0x148]; jne pause_sel_out; mov eax,ecx; mov [esi+0x148],eax", "pause_sel_out:; pop ecx; pop ebp; ret")


def emit_ghost_and_swap(a):
    """The phantom file at a race start (ch_ghost<n>), and the player's own settings while a
    challenge is drawn (ch_swap, ch_swap_if, ch_arm, ch_disarm)."""
    # The ghost's file name at race start and restart: in a challenge, an empty name; in a race
    # of the tuning class, the phantom of its preset (ph_fmt). eax is free here: the track, the
    # format's last argument.
    for k, (va, orig, str_off) in enumerate(CH_GHOST_HOOKS):
        a.label("ch_ghost%d" % k)
        raw = bytes.fromhex(orig)
        disp, value = struct.unpack_from("<II", raw, 6)
        a.raw("8B 44 24 0C", "mov         eax,dword ptr [esp+0Ch]")
        a.raw("83 C4 10", "add         esp,10h")                                   # displaced
        a.raw(raw[3:].hex(" "), "mov         dword ptr [esp+%08Xh],%s" % (disp, _imm(value)))
        a.raw("60", "pushad")
        a.call("tune_base")
        t_active(a)
        a.jcc_short("je", "ch_ghost%d_class" % k)
        t_mem(a, "8B", 0, CH_BEST, "mov         eax,dword ptr %s")
        t_lea(a, "ecx", "ch_no_file")                    # no best time yet: no ghost
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", "ch_ghost%d_fmt" % k)
        a.call("ch_phantom_src")                      # the best run of this challenge
        a.label("ch_ghost%d_fmt" % k)
        a.raw("52", "push        edx")
        a.raw("50", "push        eax")
        a.raw("51", "push        ecx")
        a.raw("8D 84 24 " + _le(str_off + 0x2C), "lea         eax,[esp+%08Xh]" % (str_off + 0x2C))
        a.raw("50", "push        eax")
        a.call(STR_FORMAT)
        a.raw("83 C4 10", "add         esp,10h")
        a.jmp_short("ch_ghost%d_done" % k)
        a.label("ch_ghost%d_class" % k)
        a.call(GP_GET)
        a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")              # the class
        a.raw("83 F8 05", "cmp         eax,5")
        a.jcc_short("jne", "ch_ghost%d_done" % k)
        a.call("ph_fmt")
        a.raw("FF 74 24 1C", "push        dword ptr [esp+1Ch]")               # the track (eax of pushad)
        a.raw("50", "push        eax")
        a.raw("51", "push        ecx")
        a.raw("8D 84 24 " + _le(str_off + 0x2C), "lea         eax,[esp+%08Xh]" % (str_off + 0x2C))
        a.raw("50", "push        eax")
        a.call(STR_FORMAT)
        a.raw("83 C4 10", "add         esp,10h")
        a.label("ch_ghost%d_done" % k)
        a.raw("61", "popad")
        a.jmp(va + len(raw))

    # Swaps the fields CH_SWAP of GameParameters with CH_SAVE. Keeps all registers.
    a.label("ch_swap")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "ch_swap_done")
    for k, off in enumerate(CH_SWAP):
        a.raw("8B 83 " + _le(off), "mov         eax,dword ptr [ebx+%08Xh]" % off)
        t_mem(a, "8B", 1, CH_SAVE + 4 * k, "mov         ecx,dword ptr %s")
        a.raw("89 8B " + _le(off), "mov         dword ptr [ebx+%08Xh],ecx" % off)
        t_mem(a, "89", 0, CH_SAVE + 4 * k, "mov         dword ptr %s,eax")
    a.label("ch_swap_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # ... only while a challenge is drawn (around the two writes of settings.dat). Keeps all registers.
    a.label("ch_swap_if")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("je", "ch_swap_if_done")
    a.call("ch_swap")
    a.label("ch_swap_if_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A draw begins: the player's settings go to CH_SAVE (once). Keeps all registers.
    a.label("ch_arm")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("jne", "ch_arm_done")
    a.call("tune_defaults")              # the player's tuning values get their marker first: else
    a.call("ch_swap")                    # the race start would put the defaults over the challenge's
    t_store(a, CH_ACTIVE, 1)
    a.label("ch_arm_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The challenge ends (back to the race mode page or the main menu): the player's settings
    # come back. Keeps all registers.
    a.label("ch_disarm")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.call("lv_off")
    t_active(a)
    a.jcc_short("je", "ch_disarm_done")
    a.call("ch_swap")
    t_store(a, CH_ACTIVE, 0)
    a.label("ch_disarm_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")
