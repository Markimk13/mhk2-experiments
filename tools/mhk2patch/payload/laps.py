"""The number of laps of a championship race (ROW_LAPS, "Runden" of the tab "Strecke"; 1.14).

The game counts the laps of a kart in CAR_LAPS and keeps three lap times. The race ends at 3, and so do the lap timer, the total time
of the HUD, the times of the karts still on the road and the sort of the places. All of that stays as it is: for a race of N laps
the counter starts at 3 - N (km_lap0; lap_prog writes it until the start). With one or two laps the first slots stay 0. With four or
five the counter starts below 0: the times of those laps go into the first slot too (lap_store), so that the three slots always
add up to the kart's time, and km_lapx keeps each of them for the result overlay (laps_lines).
"""
from ..consts import *
from .common import *
from .ops import at, ins


def emit_laps(a):
    lap0 = f"[ebp+{at(a, 'km_lap0')}]"
    # At the race start (items_on), ebp = tune_T: km_lap0 for this race, 0 (three laps) but in a championship with another number,
    # which the walkthrough has opened. Clobbers eax, ecx, edx.
    ins(a, f"laps_on:; and {lap0},0")
    t_mov(a, "eax", GP_POINTER)
    ins(a, "test eax,eax; je laps_on_out; cmp [eax+28],1; je laps_on_champ; cmp [eax+28],3; jne laps_on_out",
        f"laps_on_champ:; call reset_custom; je laps_on_out; mov ecx,{LAPS_STD}; sub ecx,[eax+{LAPS_VALUE}]; lea edx,[ecx+{LAPS_MAX - LAPS_STD}]",
        f"cmp edx,{LAPS_MAX}; jae laps_on_out; mov {lap0},ecx; laps_on_out:; ret")

    # A lap is done (LAP_STORE_SITE; esi = car+2Ch, edi = the lap counter, below 3; st0 = the time, popped): into its slot, up to slot 0
    # added to the laps before it there. Keeps every register.
    ins(a, f"lap_store:; test edi,edi; jg lap_store_slot; push ebp; push eax; call tune_base; mov eax,[esi+{CAR_KART - 0x2C}]; cmp eax,2; jae lap_store_sum",
        f"lea eax,[eax+eax*4]; add eax,edi; sub eax,{lap0}; fst [ebp+eax*4+{at(a, 'km_lapx')}]",
        f"lap_store_sum:; cmp edi,{lap0}; pop eax; pop ebp; je lap_store_first; fadd [esi+{CAR_LAP_TIMES - 0x2C}]",
        f"lap_store_first:; fstp [esi+{CAR_LAP_TIMES - 0x2C}]; ret",
        f"lap_store_slot:; fstp [esi+edi*4+{CAR_LAP_TIMES - 0x2C}]; ret")

    # The top of a box area (START_BOX_SITE; edi = the box, st0 = half its height, popped; [esp+2Ch] = the kart's height over its middle).
    # The game goes on with "test ah,41h", 0 = below the top. The start box is open at the top: a kart that flies over the line, as with
    # "Maximale Energie" right at the start, passes it too. Before, its first lap did not count. Clobbers eax.
    ins(a, "start_box:; fcomp [esp+44]")
    a.raw("DF E0", "fnstsw      ax")
    ins(a, f"cmp [edi+{BOX_MESSAGE}],{START_MESSAGE}; jne start_box_out; xor eax,eax; start_box_out:; ret")

    # The time of lap ebx (from 0; the number of laps: the whole race) of the human kart ecx -> st0. ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"lap_time:; mov eax,{LAPS_STD}; sub eax,{lap0}; cmp ebx,eax; je lap_time_all; mov eax,ebx; add eax,{lap0}; test eax,eax; jg lap_time_slot",
        f"lea eax,[ecx+ecx*4]; add eax,ebx; fld [ebp+eax*4+{at(a, 'km_lapx')}]; ret",
        "lap_time_all:; push -1; jmp lap_time_get; lap_time_slot:; push eax",
        f"lap_time_get:; push ecx; call 0x{RACE_GET:08X}; mov ecx,eax; call 0x{RACE_KART_TIME:08X}; ret")

    # The lines of the result overlay for another number of laps than three: each lap and the total of the human kart ecx, at the
    # game's y while there is room, else closer. esi = menu, ebp = tune_T, edi = the rectangle of its column (two players) or 0.
    # Returns eax = the last item. Clobbers ecx, edx. Frame: +0 a std::string, +40h the text, +80h the kart, +84h edi.
    ins(a, "laps_lines:; push ebx; push edi; push ecx; xor ebx,ebx; sub esp,128",
        "laps_lines_next:; mov ecx,[esp+128]; call lap_time; push ecx; fstp [esp]; lea eax,[esp+4]; push eax; mov ecx,esi",
        f"call 0x{TIME_TEXT:08X}; mov ecx,eax; call 0x{STR_CSTR:08X}; push eax",
        f"mov ecx,{LAPS_STD}; sub ecx,{lap0}; cmp ebx,ecx; je laps_lines_all",
        f"lea ecx,[ebx+1]; push ecx; mov eax,{TXT_LAPS_LINE}; cmp {lap0},0; jge laps_lines_size; mov eax,{TXT_LAPS_LINE_SMALL}; laps_lines_size:; push eax; lea eax,[esp+76]; push eax; call tune_printf; add esp,16; jmp laps_lines_label",
        f"laps_lines_all:; mov eax,{TXT_LAPS_ALL}; cmp {lap0},0; jge laps_lines_size2; mov eax,{TXT_LAPS_ALL_SMALL}; laps_lines_size2:; push eax; lea eax,[esp+72]; push eax; call tune_printf; add esp,12",
        f"laps_lines_label:; mov ecx,esp; call 0x{STR_DTOR:08X}; mov eax,{lap0}; test eax,eax; mov ecx,{LAPS_Y_STEP}; jg laps_lines_y",
        f"lea ecx,[eax+eax*1]; add ecx,ecx; add ecx,{LAPS_Y_STEP - 4}",
        f"laps_lines_y:; imul ecx,ebx; add ecx,{LAPS_Y0}; push ecx; lea eax,[esp+68]; push eax; mov ecx,esi; call 0x{ADD_LABEL:08X}",
        "mov edi,[esp+132]; test edi,edi; je laps_lines_one; call laps_column",
        f"laps_lines_one:; inc ebx; mov ecx,{LAPS_STD}; sub ecx,{lap0}; cmp ebx,ecx; jle. laps_lines_next; add esp,128; pop ecx; pop edi; pop ebx; ret",
        # the item eax gets the rectangle at edi, as the game's lines of two players
        "laps_column:", *(f"mov ecx,[edi+{4 * k}]; mov [eax+{0x40 + 4 * k}],ecx" for k in range(4)), "mov byte [eax+80],1; ret")

    # One player (ch_result, in place of the game's lines): edi, ebp and ebx as the common end wants them
    ins(a, "laps_one:; push ebp; push edi; call tune_base; xor ecx,ecx; xor edi,edi; call laps_lines; pop edi; pop ebp")
    a.jmp(CH_RESULT_END)

    # Two players (LAPS_TWO_HOOK, per column behind its heading; esi = menu, edx = [esp+10h] = the player, [esp+18h] = the
    # heading's item, [esp+20h] = the total for the winner's line): the game's lines, or these and on with that line.
    ins(a, f"laps_two:; push ebp; call tune_base; cmp {lap0},0; pop ebp; mov ecx,[esp+24]; mov byte [ecx+80],1; jne laps_two_own; push ebx; push edx")
    a.jmp(LAPS_TWO_BACK)
    ins(a, "laps_two_own:; push ebp; push edi", *(f"push [ecx+{0x4C - 4 * k}]" for k in range(4)),
        "mov edi,esp; mov ecx,edx; call tune_base; call laps_lines; mov [esp+48],eax",
        f"push -1; push [esp+44]; call 0x{RACE_GET:08X}; mov ecx,eax; call 0x{RACE_KART_TIME:08X}; fstp [esp+56]",
        "add esp,16; pop edi; pop ebp; mov ecx,[esp+24]; mov edx,[esp+16]")
    a.jmp(LAPS_TWO_WINNER)
