"""The challenge of two players on one PC, its round: both drive the same stretch with the same preset, one after the
other, TP_LIMIT seconds each and as many tries as fit. The better time gets a point. The page is in challenge_two_page.

km_tp is 1 while its page or race is on; then the round's times stand in for the saved ones (tp_find, tp_phantom, tp_promote), so
nothing of it goes into the lists, the medals or the player's own best times. The round itself lives in memory; the points, who
starts the next round and the driver each one picked last are in settings.dat (TP_SAVE).

The clock (km_tptaken) runs from the first green light of a turn on without a stop, over the finish, the result pages, a restart and the
next countdowns (race_tick). Only the pause page and the loading take no time. The second player's turn also ends with the first try that
beats the other one's time (tp_finish).
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_two(a):
    m = lambda name, off=0: at(a, name, off)
    # The points' place in settings.dat, empty when it has never been written (also in an old file). ebx = GameParameters. Keeps every register.
    near(a, f"tp_init:; cmp [ebx+{TP_SAVE}],{TP_MAGIC}; je tp_init_out; mov [ebx+{TP_SAVE}],{TP_MAGIC}",
         *(f"mov [ebx+{off}],0" for off in range(TP_POINTS, TP_PICKS + 8, 4)), "tp_init_out:; and [ebx+%d],1; ret" % TP_START)
    # eax = the player whose turn it is (0, 1); with the result on the page the one who starts the next round. ebx = GameParameters.
    # Clobbers nothing else.
    near(a, f"tp_now:; mov eax,[ebx+{TP_START}]; and eax,1; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; jne tp_now_out; xor eax,1", "tp_now_out:; ret")
    # eax = the seconds left (float), 0 when the time is up. Clobbers nothing else.
    near(a, f"tp_left:; push 0; fld [ebp+{m('tp_limit')}]; fsub [ebp+{m('km_tptaken')}]; fstp [esp]; pop eax; test eax,eax; jns tp_left_out; xor eax,eax", "tp_left_out:; ret")
    # eax = its minutes, edx = its seconds (rounded up, so 0:00 is the end). Clobbers ecx.
    ins(a, f"tp_left_ms:; call tp_left; push eax; fld [esp]; fadd [ebp+{m('tp_ceil')}]")
    a.call(FTOL)
    ins(a, "pop ecx; xor edx,edx; mov ecx,60; div ecx; ret")
    # eax = the best time of this turn; the other player's time to beat, edx = that player (0, 1). 0: none. Clobbers nothing else.
    near(a, "tp_own:; push ebx")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"call tp_now; mov eax,[ebp+eax*4+{m('km_tptime')}]; pop ebx; ret", "tp_beat:; push ebx")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"call tp_now; mov edx,eax; xor edx,1; pop ebx; xor eax,eax; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; jne tp_beat_out; mov eax,[ebp+edx*4+{m('km_tptime')}]", "tp_beat_out:; ret")
    # eax = a time, edx = room for a std::string (not built yet), esi = menu: eax -> its text. Clobbers ecx, edx.
    ins(a, "tp_time_text:; push eax; push edx; mov ecx,esi")
    a.call(TIME_TEXT)
    ins(a, "mov ecx,eax")
    a.call(STR_CSTR)
    ins(a, "ret")

    # The round's challenge is drawn, for the player whose turn it is. ebx = GameParameters, ebp = tune_T. Keeps every register.
    near(a, f"tp_draw:; pushad; mov [ebp+{m('km_tp')}],1; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; call ch_arm",
         f"call tp_now; shl eax,2; add eax,{TP_PICKS - CH_PICK}; mov [ebp+{m('km_tpoff')}],eax; mov eax,[ebp+{m('km_tppreset')}]; mov [ebp+{m(CH_PRESET)}],eax",
         f"mov eax,[ebp+{m('km_tpseed')}]; call ch_draw; call tp_find; popad; ret")
    # A new round on the seed eax (tp_new: a random one), with its first offer. Keeps every register.
    near(a, "tp_new:; push eax; push ecx; push edx; call ch_random_seed; call tp_round; pop edx; pop ecx; pop eax; ret",
         f"tp_round:; pushad; mov [ebp+{m('km_tpseed')}],eax; call ch_offers; movzx eax,byte [eax]; mov [ebp+{m('km_tppreset')}],eax; xor eax,eax",
         *(f"mov [ebp+{m(name, off)}],eax" for name, off in (("km_tpphase", 0), ("km_tptime", 0), ("km_tptime", 4), ("km_tpnote", 0))), "call tp_clock; call tp_draw; popad; ret")
    assert TP_FIRST == 0
    # The clock of a turn from the start. Keeps every register.
    ins(a, "tp_clock:", *(f"mov [ebp+{m(name)}],0" for name in ("km_tptaken", "km_tprun")), "ret")
    # The page opens: the round as it was left, or the first one. Keeps every register.
    near(a, f"tp_enter:; call lv_off; call ch_arm; call tp_init; mov [ebp+{m('km_tp')}],1; cmp [ebp+{m('km_tpseed')}],0; je tp_new; jmp tp_draw")

    # eax = a time (float): eax = its hundredths of a second, cut as TIME_TEXT cuts them (two_player_cents). Clobbers ecx, edx.
    ins(a, "tp_cents:; push eax; fld [esp]")
    a.call(FTOL)
    ins(a, "imul eax,eax,100; push eax; fld [esp+4]; fmul [ebp+%s]; fisub [esp]" % m("ch_hundred"))
    a.call(FTOL)
    ins(a, "pop ecx; add eax,ecx; pop ecx; ret")

    # Both have driven: km_tpwin, the points (two_player_round), who starts the next round. Keeps every register.
    near(a, "tp_score:; pushad", *(f"or eax,-1; cmp [ebp+{m('km_tptime', 4 * k)}],0; je tp_score_none{k}; mov eax,[ebp+{m('km_tptime', 4 * k)}]; call tp_cents; tp_score_none{k}:; push eax" for k in range(2)),
         f"pop ecx; pop eax; mov edx,{TP_P1}; cmp eax,ecx; jb tp_score_first; mov edx,{TP_P2}; ja tp_score_second; mov edx,{TP_NOBODY}; cmp eax,-1; je tp_score_set; mov edx,{TP_TIE}",
         *(f"{label}cmp [ebx+{TP_POINTS + 4 * k}],{TP_MAX}; jae tp_score_full{n}; inc [ebx+{TP_POINTS + 4 * k}]; tp_score_full{n}:; {rest}" for n, (label, k, rest) in enumerate((
             ("", 0, "jmp tp_score_second"), ("tp_score_first:; ", 0, "jmp tp_score_set"), ("tp_score_second:; ", 1, "tp_score_set:")))),
         f"mov [ebp+{m('km_tpwin')}],edx; xor [ebx+{TP_START}],1; mov [ebp+{m('km_tpphase')}],{TP_RESULT}; popad; ret")

    # Back from the race (from ch_return; ebx = GameParameters, ebp = tune_T). A race left on the road with time left breaks the round
    # off: it does not count, a new one begins, the same player starts. Else the turn is over. Clobbers eax.
    near(a, f"tp_return:; call tp_broken; je tp_return_turn; call tp_new; mov [ebp+{m('km_tpnote')}],1; ret",
         f"tp_return_turn:; call tp_clock; cmp [ebp+{m('km_tpphase')}],{TP_FIRST}; jne tp_return_score; mov [ebp+{m('km_tpphase')}],{TP_SECOND}; jmp tp_draw", "tp_return_score:; call tp_score; jmp tp_draw")
    # "Not equal": leaving the race now breaks the round off. Clobbers eax.
    near(a, f"tp_broken:; mov eax,[ebp+{m('km_tprun')}]; test eax,eax; je tp_broken_out; call tp_left; test eax,eax", "tp_broken_out:; ret")


def emit_two_race(a):
    m = lambda name, off=0: at(a, name, off)
    phase = f"[ebp+{m('km_tpphase')}]"
    # A race starts or starts again (from ch_grid). Keeps every register.
    near(a, f"tp_grid:; cmp [ebp+{m('km_tp')}],0; je tp_grid_out; mov [ebp+{m('km_tprun')}],1; mov [ebp+{m('km_tpwon')}],0; mov [ebp+{m('km_tprace')}],0", "tp_grid_out:; ret")
    # Through the finish (from ch_finish; eax = the time): eax = 1 for the applause, 0 for the boo (two_player_finish). To beat, in hundredths:
    # the other player's time in the second turn, else the own best one so far. The second player's applause ends the round. Clobbers ecx, edx.
    near(a, f"tp_finish:; push ebx; call tp_cents; mov ebx,eax; call tp_beat; cmp {phase},{TP_SECOND}; je tp_finish_has; call tp_own",
         f"tp_finish_has:; test eax,eax; je tp_finish_good; call tp_cents; cmp ebx,eax; jb tp_finish_good; xor eax,eax; pop ebx; ret",
         f"tp_finish_good:; xor eax,eax; inc eax; pop ebx; cmp {phase},{TP_SECOND}; jne tp_finish_out; mov [ebp+{m('km_tpwon')}],eax", "tp_finish_out:; ret")

    # Every frame of the race state but the paused ones (RACE_TICK_HOOK; edi = the state, ebp = 2, [esp+0D4h] = the frame time): the clock.
    # Phases: 0 the camera before the countdown, 1 the countdown, 2 the race, 3 the way out, 4 behind the finish, 5 the result pages.
    # The time is up before the green light: no new try, the turn ends (RACE_LEAVE).
    near(a, "race_tick:; pushad; call tune_base", f"cmp [ebp+{m('km_tp')}],0; je race_tick_out; mov [ebp+{m('km_tprace')}],edi; mov eax,[edi+{RACE_PHASE}]; cmp eax,3; je race_tick_out; cmp eax,2; jae race_tick_add",
         f"cmp [ebp+{m('km_tptaken')}],0; je race_tick_out", f"race_tick_add:; fld [ebp+{m('km_tptaken')}]; fadd [esp+{0xD4 + 0x20}]; fstp [ebp+{m('km_tptaken')}]",
         "cmp eax,2; jae race_tick_road; call tp_left; test eax,eax; jne race_tick_out", "race_tick_leave:; popad; mov esi,0x3F800000")
    a.jmp(RACE_LEAVE)
    # Enter or a click ends the wait behind the finish line; when the round is decided, the way out follows it
    near(a, f"race_tick_road:; cmp eax,4; jne race_tick_page; cmp [edi+{RACE_FINISH_WAIT}],{f32(0.01)}; jle race_tick_won")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, f"call tune_pressed; jne race_tick_won; mov [edi+{RACE_FINISH_WAIT}],{f32(0.001)}",
         f"race_tick_won:; cmp [ebp+{m('km_tpwon')}],0; je race_tick_out; mov eax,[edi+{RACE_FINISH_WAIT}]; cmp eax,[esp+{0xD4 + 0x20}]; jle race_tick_leave; jmp race_tick_out",
         "race_tick_page:; cmp eax,5; jne race_tick_out; call tp_page_left",
         "race_tick_out:; popad; cmp [edi+0x118],ebp")                       # displaced
    a.jmp(RACE_TICK_BACK)
    # The time left on the result pages (edi = the race state): the label's text, once a second; when the time is up, no other try.
    # Clobbers eax, ecx, edx, esi.
    near(a, f"tp_page_left:; cmp [ebp+{m('km_tplab')}],0; je tp_page_out; mov esi,[edi+{RACE_MENU}]; mov eax,[esi+0x140]; cmp eax,{PAGE_OVERLAY}; je tp_page_there; cmp eax,{PAGE_RLIST}; jne tp_page_out",
         f"tp_page_there:; call tp_left_ms; imul ecx,eax,60; add ecx,edx; cmp ecx,[ebp+{m('km_tpsec')}]; je tp_page_out; mov [ebp+{m('km_tpsec')}],ecx",
         f"sub esp,0x100; test ecx,ecx; je tp_page_up; push edx; push eax; push {TXT_TP_R_LEFT}; lea eax,[esp+12]; push eax; call tune_printf; add esp,16; jmp tp_page_set",
         f"tp_page_up:; push {TXT_TP_R_OVER}; lea eax,[esp+4]; push eax; call tune_printf; add esp,8; cmp [esi+0x140],{PAGE_RLIST}; jne tp_page_set; call tp_no_try",
         f"tp_page_set:; mov eax,[ebp+{m('km_tplab')}]; mov edx,esp; call item_setstr; add esp,0x100", "tp_page_out:; ret")
    # "Rennen wiederholen" of the result list goes; the selection on it moves to the way out. esi = menu. Clobbers eax, ecx, edx.
    near(a, f"tp_no_try:; xor eax,eax; call tp_no_item; cmp [esi+0x148],0; jne tp_no_try_out; mov [esi+0x148],{RESULT_ITEM_MENU}", "tp_no_try_out:; ret")

    # The time left in the race, in the middle at the top, and "Überspringen" at the bottom while Enter can end the wait behind the finish
    # line (from st_hud; ecx = the HUD's y scale, a float). Keeps every register.
    near(a, f"tp_hud:; cmp [ebp+{m('km_tp')}],0; je tp_hud_out; pushad; sub esp,0x80; mov ebx,ecx",
         f"call tp_left; test eax,eax; je tp_hud_up; call tp_left_ms; push edx; push eax; push {TXT_TP_HUD_LEFT}; lea eax,[esp+12]; push eax; call tune_printf; add esp,16; jmp tp_hud_draw",
         f"tp_hud_up:; push {TXT_TP_HUD_LAST}; lea eax,[esp+4]; push eax; call tune_printf; add esp,8", f"tp_hud_draw:; mov eax,esp; mov edx,[ebp+{m('tp_hud_y')}]; call tp_hud_text",
         f"mov eax,[ebp+{m('km_tprace')}]; test eax,eax; je tp_hud_done; cmp [eax+{RACE_PHASE}],4; jne tp_hud_done; cmp [eax+{RACE_FINISH_WAIT}],{f32(0.01)}; jle tp_hud_done")
    for mark in (STR_MARK_RIGHT, STR_MARK_LEFT):
        t_lea(a, "eax", mark)
        ins(a, "push eax")
    near(a, f"push {TXT_TP_SKIP}; lea eax,[esp+12]; push eax; call tune_printf; add esp,16; mov eax,esp; mov edx,[ebp+{m('tp_skip_y')}]; call tp_hud_text",
         "tp_hud_done:; add esp,0x80; popad", "tp_hud_out:; ret")
    # eax = a text, edx = its y (a float of 600), ebx = the y scale: drawn in the middle. Clobbers eax, ecx, edx, esi, edi.
    ins(a, "tp_hud_text:; push eax; push ebx; fld [esp]; push edx; fmul [esp]; pop edx; fstp [esp]")
    a.call(HUD_FONT)
    ins(a, "mov ecx,eax; mov edi,eax; pop edx; pop eax; mov esi,[edi+0x34]; mov [edi+0x34],2; push edx; push 0; push eax")         # +34h: 2 in the middle
    a.call(HUD_DRAW_TEXT)
    ins(a, "mov [edi+0x34],esi; ret")

    # In place of chl_find: the challenge is no entry of a list, and its best time is the phantom's: the second player sees the one who
    # started, everybody else their own best run of this turn. ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    near(a, f"tp_find:; mov [ebp+{m(CH_SAVED)}],-1; mov [ebp+{m(CH_BEST)}],0; mov [ebp+{m('km_tpghost')}],0; mov eax,[ebx+0x58]; mov [ebp+{m(CH_BESTCHAR)}],eax; call tp_now; mov ecx,eax; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; jne tp_find_have",
         f"xor ecx,1; cmp [ebp+ecx*4+{m('km_tptime')}],0; jne tp_find_have; mov ecx,eax",
         f"tp_find_have:; mov eax,[ebp+ecx*4+{m('km_tptime')}]; test eax,eax; je tp_find_out; mov [ebp+{m(CH_BEST)}],eax; mov eax,[ebp+ecx*4+{m('km_tpchar')}]; mov [ebp+{m(CH_BESTCHAR)}],eax; inc ecx; mov [ebp+{m('km_tpghost')}],ecx", "tp_find_out:; ret")
    # Its file (as ch_phantom_src): ecx = the format, eax, edx = the arguments.
    ins(a, f"tp_phantom:; lea ecx,[ebp+{m('tp_fmt')}]; mov eax,[ebp+{m('km_tpghost')}]; xor edx,edx; ret")

    # Behind the values of the result (edi = the text; ebx = GameParameters, ebp = tune_T): the top speed. It depends on the driver, so there
    # are two of them when the players' best tries had different ones (player 1 / player 2). Clobbers eax, ecx, edx.
    near(a, "tp_top_text:; push -1; push -1",
         *(f"cmp [ebp+{m('km_tptime', 4 * k)}],0; je tp_top_none{k}; mov ecx,[ebp+{m('km_tpchar', 4 * k)}]; lea edx,[ebx+{TUNE_VALUES}]; call tune_top_of; mov [esp+{4 * k}],eax; tp_top_none{k}:" for k in range(2)),
         f"pop eax; pop edx; test eax,eax; jns tp_top_first; mov eax,edx; test eax,eax; jns tp_top_one; mov ecx,[ebx+0x58]; lea edx,[ebx+{TUNE_VALUES}]; call tune_top_of; jmp tp_top_one",
         "tp_top_first:; test edx,edx; js tp_top_one; cmp eax,edx; je tp_top_one", "mov ecx,edi",
         f"tp_top_end:; cmp byte [ecx],0; je tp_top_two; inc ecx; jmp tp_top_end", f"tp_top_two:; push edx; push eax; push {TXT_CH_TOP_TWO}; push ecx; call tune_printf; add esp,16; ret",
         f"tp_top_one:; push {TXT_CH_TOP}; jmp top_text_have")

    # In place of ch_promote (ebp = tune_T, inside phantom_promote's pushad): the best time of the turn, with its phantom.
    near(a, f"tp_promote:; mov [ebp+{m(CH_NEWBEST)}],0")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"call tp_now; mov edi,eax; mov esi,[ebx+{PHANTOM_RUN + 0x58}]; mov eax,[ebp+edi*4+{m('km_tptime')}]; test eax,eax; je tp_promote_take; cmp esi,eax; jae phantom_promote_done",       # positive floats: as integers
         f"tp_promote_take:; mov [ebp+edi*4+{m('km_tptime')}],esi; mov eax,[ebx+0x58]; mov [ebp+edi*4+{m('km_tpchar')}],eax; mov [ebp+{m(CH_NEWBEST)}],1",
         f"sub esp,64; inc edi; push edi; lea eax,[ebp+{m('tp_fmt')}]; push eax; lea eax,[esp+8]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,12; mov eax,esp; push 0; push eax")
    t_lea(a, "eax", STR_NEW_PHANTOM)
    ins(a, "push eax")
    t_call_import(a, IMP_COPYFILE)
    ins(a, "add esp,64; call tp_find; jmp. phantom_promote_done")

    # edx = the text of the way out of the race (from ch_return_text): the turn ends, or the round is broken off. Keeps eax.
    near(a, f"tp_out_text:; push eax; mov edx,{TXT_TP_END}; call tp_broken; je tp_out_text_out; mov edx,{TXT_TP_ABORT}", "tp_out_text_out:; pop eax; ret")
    # Item eax becomes an empty label, which neither the keys nor the mouse select. esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"tp_no_item:; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; mov [ecx],0; mov edx,{TXT_OPT_EMPTY}; jmp. ch_item_text")
    # The pause page (from pause_ch): no new try once the time is up (item 5 of page 0Bh). Clobbers eax, ecx, edx.
    near(a, f"tp_pause_items:; cmp [ebp+{m('km_tp')}],0; je tp_pause_out; mov ecx,[esi+0x134]; cmp [ecx+{6 * MENU_ITEM_SIZE}],1; jne tp_pause_out; call tp_left; test eax,eax; jne tp_pause_out; mov eax,5; call tp_no_item", "tp_pause_out:; ret")

    # The result list (page 0Fh, from ch_list, ebp pushed): nothing to save; "Rennen wiederholen" only while there is time.
    near(a, f"tp_list:; mov eax,1; call tp_no_item; mov eax,{RESULT_ITEM_MENU}; call ch_return_text; call tp_left; test eax,eax; jne tp_list_lines; call tp_no_try",
         f"tp_list_lines:; call ch_result_lines; mov eax,{TXT_CH_TITLE}; call tune_title; pop ebp; or ebp,-1")
    a.jmp(CH_LIST_END)

    # The lines of both result pages (from ch_result_lines, inside its pushad; ebx = GameParameters, esi = menu): the time of this try,
    # the best one of the turn, the time left, for the second player the time to beat.   frame: +0 a std::string, +40h the text
    ins(a, "tp_result_lines:; sub esp,0x140")
    lines = ((TXT_TP_R_TIME, f"mov eax,[ebx+{PHANTOM_RUN + 0x58}]"), (TXT_TP_R_BEST, f"call tp_now; mov eax,[ebp+eax*4+{m('km_tptime')}]"),
             (TXT_TP_R_LEFT, ""), (TXT_TP_R_BEAT, "call tp_beat"))
    for k, (text_id, get) in enumerate(lines):
        if text_id == TXT_TP_R_LEFT:                 # its item and its second for tp_page_left
            near(a, f"call tp_left_ms; imul ecx,eax,60; add ecx,edx; mov [ebp+{m('km_tpsec')}],ecx; je tp_result_none{k}; push edx; push eax; push {text_id}; lea eax,[esp+0x4C]; push eax; call tune_printf; add esp,16; jmp tp_result_add{k}",
                 f"tp_result_none{k}:; push {TXT_TP_R_OVER}; lea eax,[esp+0x44]; push eax; call tune_printf; add esp,8", f"tp_result_add{k}:; push {TP_R_Y[k]}; lea eax,[esp+0x44]; push eax; mov ecx,esi")
            a.call(ADD_LABEL)
            ins(a, f"sub eax,[esi+0x134]; cdq; mov ecx,{MENU_ITEM_SIZE}; idiv ecx; mov [ebp+{m('km_tplab')}],eax")
            continue
        near(a, get, f"test eax,eax; je tp_result_none{k}; mov edx,esp; call tp_time_text; push eax; push {text_id}; lea eax,[esp+0x48]; push eax; call tune_printf; add esp,12; mov ecx,esp")
        a.call(STR_DTOR)
        ins(a, f"push {TP_R_Y[k]}; lea eax,[esp+0x44]; push eax; mov ecx,esi")
        a.call(ADD_LABEL)
        a.label(f"tp_result_none{k}")
    ins(a, "add esp,0x140; popad; ret")
