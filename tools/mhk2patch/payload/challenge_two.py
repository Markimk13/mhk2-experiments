"""The challenge of two players on one PC, its round: both drive the same stretch with the same preset, one after the
other, TP_LIMIT seconds each and as many tries as fit. The better time gets a point. The page is in challenge_two_page.

km_tp is 1 while its page or race is on; then the round's times stand in for the saved ones (tp_find, tp_phantom, tp_promote), so
nothing of it goes into the lists, the medals or the player's own best times. The round itself lives in memory and, from its first turn
on, in a file of its own (emit_two_file); the points, who starts the next round and the driver each one picked last are in settings.dat
(TP_SAVE). A turn that has begun counts, however it ends (tp_return).

The clock (km_tptaken) runs from the first green light of a turn on without a stop, over the finish, the result pages, a restart and the
next countdowns (race_tick in race_state). Only the pause page and the loading take no time. The second player's turn also ends with the first try that
beats the other one's time (tp_finish).
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


TP_KEPT = (("km_tppreset", CH_PRESET), ("km_tpoffers", "km_offers"), ("km_tpmix", "km_mix"))      # what a round keeps of the choice of its preset


def emit_two_names(a):
    m = lambda name, off=0: at(a, name, off)
    # The settings of the two players (TP_SET, one block). tp_set_get: eax = the block; a value that cannot be: the defaults, all of them.
    # tp_set: eax = the new block, the only way to write it; "Fallen" counts for the round too until its first race. tp_set_part: one value, eax,
    # at the shift ecx. ebx = GameParameters. Clobber eax, ecx.
    near(a, f"tp_set_get:; mov eax,[ebx+{TP_SET}]", f"tp_set_fit:; cmp al,1; ja tp_set_bad; cmp ah,{CH_CHANCES}; jae tp_set_bad; mov ecx,eax; shr ecx,16; sub ecx,{TP_SET_MAGIC << 8}; cmp ecx,1; jbe tp_set_out",
         f"tp_set_bad:; mov eax,{TP_SET_DEFAULT}", "tp_set_out:; ret",
         f"tp_set:; call tp_set_fit; mov [ebx+{TP_SET}],eax; cmp [ebp+{m('km_tpphase')}],{TP_FIRST}; jne tp_set_out; shr eax,{TP_SET_TRAPS}; and eax,1; mov [ebp+{m('km_trapon')}],eax; ret",
         "tp_set_part:; push edx; mov edx,255; shl edx,cl; shl eax,cl; push eax; not edx; call tp_set_get; and eax,edx; pop edx; or eax,edx; call tp_set; pop edx; ret")
    # km_tplevel = the id of the level with the stretch of the round (km_tpseed), 0: none. The preset does not count, nor whether it is locked.
    # Clobbers eax, ecx, edx.
    near(a, "tp_level:; push esi; xor esi,esi", f"tp_level_next:; mov eax,esi; call lv_all; push eax; call lv_of; mov ecx,eax; pop eax; cmp ecx,[ebp+{m('km_tpseed')}]; je tp_level_set; inc esi; cmp esi,{LV_ALL}; jb tp_level_next; xor eax,eax",
         f"tp_level_set:; mov [ebp+{m('km_tplevel')}],eax; pop esi; ret")
    # eax -> what the round is called: its level, or only "Herausforderung" (km_lvname). Clobbers ecx, edx.
    near(a, f"tp_name:; mov eax,[ebp+{m('km_tplevel')}]; test eax,eax; jne lv_name; push {TXT_TP_NAME}; lea eax,[ebp+{m('km_lvname')}]; push eax; call tune_printf; add esp,8; lea eax,[ebp+{m('km_lvname')}]; ret")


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
    # The rows of the race's display below the running time: eax = the time, -1.0 without one ("--:--:--"), edx = the text in front of it. The first
    # player has one, the own best time (tp_row_second: eax = 0, no row); the second one the time to beat, then the own best one, and once that one is
    # faster, behind the finish line, the other way round: from fast to slow (menu rule 18). Clobbers nothing else.
    near(a, f"tp_row_first:; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; jne tp_row_own; call tp_row_won; jb tp_row_own", f"tp_row_beat:; call tp_beat; lea edx,[edx+{TXT_TP_HUD_BEAT}]; jmp tp_row_time",
         f"tp_row_own:; call tp_own; mov edx,{TXT_HUD_BEST}", f"tp_row_time:; test eax,eax; jne tp_row_out; mov eax,{f32(-1.0)}", "tp_row_out:; ret",
         f"tp_row_second:; xor eax,eax; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; jne tp_row_out; call tp_row_won; jb tp_row_beat; jmp tp_row_own",
         # "below": both have a time, the own one is faster
         "tp_row_won:; push ecx; call tp_beat; mov ecx,eax; call tp_own; test eax,eax; je tp_row_won_out; cmp eax,ecx", "tp_row_won_out:; pop ecx; ret")
    # eax = a time, edx = room for a std::string (not built yet), esi = menu: eax -> its text. Clobbers ecx, edx.
    ins(a, "tp_time_text:; push eax; push edx; mov ecx,esi")
    a.call(TIME_TEXT)
    ins(a, "mov ecx,eax")
    a.call(STR_CSTR)
    ins(a, "ret")

    # The round's challenge is drawn, for the player whose turn it is. ebx = GameParameters, ebp = tune_T. Keeps every register.
    near(a, f"tp_draw:; pushad; mov [ebp+{m('km_tp')}],1; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; call ch_arm; call tp_off",
         *(f"mov eax,[ebp+{m(own)}]; mov [ebp+{m(shown)}],eax" for own, shown in TP_KEPT),
         f"mov eax,[ebp+{m('km_tpseed')}]; call ch_draw; call tp_find; popad; ret")
    # The preset drawn, the offers and the Mix are those of the round (Zufall draws its own in between). Clobbers eax.
    ins(a, "tp_keep:", *(f"mov eax,[ebp+{m(shown)}]; mov [ebp+{m(own)}],eax" for own, shown in TP_KEPT), "ret")
    # What ch_pick_get reads is the choice of the player whose turn it is. Clobbers eax.
    ins(a, f"tp_off:; call tp_now; shl eax,2; add eax,{TP_PICKS - CH_PICK}; mov [ebp+{m('km_tpoff')}],eax; ret")
    # A new round: tp_new on the stretch of a random level, another one than now; tp_round on the seed eax. The preset is the starter's
    # choice or the first of new offers (ch_pick_new), "Fallen" from the settings. Keeps every register.
    near(a, "tp_new:; pushad")
    t_call_import(a, IMP_TICKS)
    near(a, f"call ch_mix; xor edx,edx; mov ecx,{LV_ALL}; div ecx; mov eax,edx", f"tp_new_next:; push eax; call lv_all; call lv_of; pop ecx; cmp eax,[ebp+{m('km_tpseed')}]; jne tp_new_have; lea eax,[ecx+1]; cmp eax,{LV_ALL}; jb tp_new_next; xor eax,eax; jmp tp_new_next",
         "tp_new_have:; call tp_round; popad; ret",
         f"tp_round:; call trap_clear; pushad; mov [ebp+{m('km_tpseed')}],eax; call tp_level; xor eax,eax",
         *(f"mov [ebp+{m(name, off)}],eax" for name, off in (("km_tpphase", 0), ("km_tptime", 0), ("km_tptime", 4), ("km_tpchar", 0), ("km_tpchar", 4))),
         f"call tp_off; mov eax,[ebp+{m('km_tpseed')}]; call ch_pick_new; call tp_keep; call tp_set_get; call tp_set; call tp_clock; call tp_draw; popad; ret")
    assert TP_FIRST == 0
    # The clock of a turn from the start. Keeps every register.
    ins(a, f"tp_clock:; mov [ebp+{m('km_tptaken')}],0; ret")
    # The page opens: the round as it was left; at the first time the one that was open when the game was closed (a turn that ran then is over),
    # or a new one. Keeps every register.
    near(a, f"tp_enter:; pushad; call lv_off; call ch_arm; call tp_init; mov [ebp+{m('km_tp')}],1; cmp [ebp+{m('km_tpseed')}],0; jne tp_enter_draw; call tp_load; test eax,eax; js tp_enter_new; je tp_enter_draw; call tp_return; popad; ret",
         "tp_enter_new:; call tp_new; popad; ret", "tp_enter_draw:; call tp_draw; popad; ret")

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

    # The turn is over (ebx = GameParameters, ebp = tune_T): back from the race by whatever way (ch_return), "Aufgeben", or the game was closed
    # during it (tp_enter). What stood until then counts: the other one is next, or the round is decided. Clobbers eax.
    near(a, f"tp_return:; call tp_clock; cmp [ebp+{m('km_tpphase')}],{TP_FIRST}; jne tp_return_score; mov [ebp+{m('km_tpphase')}],{TP_SECOND}; mov eax,{TPR_WAITS}; call tp_store; jmp tp_draw",
         f"tp_return_score:; mov eax,{TPR_TURN}; call tp_store; call tp_score; jmp tp_draw")


def emit_two_file(a):
    """The open round on disk (STR_TPR_FILE, TPR_FIELDS): closing the game during a turn ends it, as leaving the race does.

    It has the points and the starter from before the round. settings.dat gets the new ones only when a race starts or the game ends, and
    every decided round changes the starter: while both are the same, this round is not booked yet (two_player_reopen). Behind it stands the
    block of the first player's traps (trap_save), in the same write, so that the time and the traps of a try stay together."""
    m = lambda name, off=0: at(a, name, off)
    field = lambda name: f"[ebp+{at(a, 'km_tpfile', 4 * TPR_FIELDS.index(name))}]"
    where = {"points1": f"[ebx+{TP_POINTS}]", "points2": f"[ebx+{TP_POINTS + 4}]", "start": f"[ebx+{TP_START}]", "phase": f"[ebp+{m('km_tpphase')}]",
             "seed": f"[ebp+{m('km_tpseed')}]", "preset": f"[ebp+{m('km_tppreset')}]", "time1": f"[ebp+{m('km_tptime')}]", "time2": f"[ebp+{m('km_tptime', 4)}]",
             "char1": f"[ebp+{m('km_tpchar')}]", "char2": f"[ebp+{m('km_tpchar', 4)}]"}
    assert tuple(where) == TPR_FIELDS[3:]
    # The round is written: eax = TPR_WAITS, TPR_TURN or TPR_NONE. Keeps every register.
    ins(a, f"tp_store:; pushad; mov {field('state')},eax; mov {field('magic')},{TPR_MAGIC}; mov {field('version')},{CH_DRAW_VERSION}")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, *(f"mov eax,{place}; mov {field(name)},eax" for name, place in where.items()), "call trap_save")
    near(a, f"lea eax,[ebp+{m('tp_file')}]; mov edx,{OPEN_ALWAYS}; call file_open; cmp eax,-1; je tp_store_out; mov edi,eax",
         f"push 0; mov ecx,esp; push 0; push ecx; push {4 * len(TPR_FIELDS) + TRAP_BLOCK}; lea eax,[ebp+{m('km_tpfile')}]; push eax; push edi")
    t_call_import(a, IMP_WRITEFILE)
    near(a, "pop ecx; mov eax,edi; call chl_close", "tp_store_out:; popad; ret")
    # The open round of the file becomes the one in memory: eax = its state, or -1 without one. ebx = GameParameters. Clobbers ecx, edx.
    near(a, f"tp_load:; push edi; lea eax,[ebp+{m('tp_file')}]; mov edx,{OPEN_EXISTING}; call file_open; cmp eax,-1; je tp_load_out; mov edi,eax",
         f"push 0; mov ecx,esp; push 0; push ecx; push {4 * len(TPR_FIELDS) + TRAP_BLOCK}; lea eax,[ebp+{m('km_tpfile')}]; push eax; push edi")
    t_call_import(a, IMP_READFILE)
    near(a, f"mov eax,edi; call chl_close; pop ecx; mov edi,ecx; cmp ecx,{4 * len(TPR_FIELDS)}; jb tp_load_none; cmp {field('magic')},{TPR_MAGIC}; jne tp_load_none; cmp {field('version')},{CH_DRAW_VERSION}; jne tp_load_none",
         f"cmp {field('state')},{TPR_TURN}; ja tp_load_none; cmp {field('phase')},{TP_SECOND}; ja tp_load_none; cmp {field('seed')},0; je tp_load_none; mov eax,{field('preset')}; call ch_known; jae tp_load_none; cmp {field('char1')},{CHARS - 1}; ja tp_load_none; cmp {field('char2')},{CHARS - 1}; ja tp_load_none",
         *(f"mov eax,{field(name)}; cmp eax,{where[name]}; jne tp_load_none" for name in ("points1", "points2", "start")),
         *(f"mov eax,{field(name)}; mov {where[name]},eax" for name in TPR_FIELDS[6:]),
         f"call trap_load; call tp_level; mov eax,{field('state')}; pop edi; ret", "tp_load_none:; or eax,-1", "tp_load_out:; pop edi; ret")


def emit_two_race(a):
    m = lambda name, off=0: at(a, name, off)
    phase = f"[ebp+{m('km_tpphase')}]"
    # A challenge's race starts or starts again (from ch_grid): with two players the turn runs, on disk too. Keeps every register.
    near(a, f"tp_grid:; mov [ebp+{m('km_tprace')}],0; mov [ebp+{m('km_tpwon')}],0; cmp [ebp+{m('km_tp')}],0; je tp_grid_out; mov [ebp+{m('km_trapset')}],0; push eax; mov eax,{TPR_TURN}; call tp_store; pop eax", "tp_grid_out:; ret")
    # Through the finish (from ch_finish; eax = the time): eax = 1 for the applause, 0 for the boo (two_player_finish). To beat, in hundredths:
    # the other player's time in the second turn, else the own best one so far. The second player's applause ends the round. Clobbers ecx, edx.
    near(a, f"tp_finish:; push ebx; call tp_cents; mov ebx,eax; call tp_beat; cmp {phase},{TP_SECOND}; je tp_finish_has; call tp_own",
         f"tp_finish_has:; test eax,eax; je tp_finish_good; call tp_cents; cmp ebx,eax; jb tp_finish_good; xor eax,eax; pop ebx; ret",
         f"tp_finish_good:; xor eax,eax; inc eax; pop ebx; cmp {phase},{TP_SECOND}; jne tp_finish_out; mov [ebp+{m('km_tpwon')}],eax", "tp_finish_out:; ret")

    # The time left on the result pages (edi = the race state): the label's text, once a second; when the time is up, no other try.
    # Clobbers eax, ecx, edx, esi.
    near(a, f"tp_page_left:; cmp [ebp+{m('km_tplab')}],0; je tp_page_out; mov esi,[edi+{RACE_MENU}]; mov eax,[esi+0x140]; cmp eax,{PAGE_OVERLAY}; je tp_page_there; cmp eax,{PAGE_RLIST}; jne tp_page_out",
         f"tp_page_there:; call tp_left_ms; imul ecx,eax,60; add ecx,edx; cmp ecx,[ebp+{m('km_tpsec')}]; je tp_page_out; mov [ebp+{m('km_tpsec')}],ecx",
         f"sub esp,0x100; test ecx,ecx; je tp_page_up; push edx; push eax; push {TXT_TP_R_LEFT}; lea eax,[esp+12]; push eax; call tune_printf; add esp,16; jmp tp_page_set",
         f"tp_page_up:; push {TXT_TP_R_OVER}; lea eax,[esp+4]; push eax; call tune_printf; add esp,8; cmp [esi+0x140],{PAGE_RLIST}; jne tp_page_tie; call tp_no_try",
         f"tp_page_tie:; cmp [ebp+{m('km_tptie')}],0; je tp_page_set; sub esp,0x100; push {TXT_TP_R_TIE + 1}; lea eax,[esp+4]; push eax; call tune_printf; add esp,8; mov eax,[ebp+{m('km_tptie')}]; mov edx,esp; call item_setstr; add esp,0x100",
         f"tp_page_set:; mov eax,[ebp+{m('km_tplab')}]; mov edx,esp; call item_setstr; add esp,0x100", "tp_page_out:; ret")
    # "Rennen wiederholen" of the result list turns grey; while it is selected it stays so, as sel_fix holds it. esi = menu. Clobbers eax, ecx, edx.
    near(a, f"tp_no_try:; xor eax,eax; call grey_item; cmp [esi+0x148],0; jne tp_no_try_out; mov eax,[esi+0x134]; mov [eax],1; mov [ebp+{m('km_gheld')}],1; call sel_keep", "tp_no_try_out:; ret")

    # In place of chl_find: the challenge is no entry of a list, and its best time is the phantom's: the second player sees the one who
    # started, everybody else their own best run of this turn. ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    near(a, f"tp_find:; mov [ebp+{m(CH_SAVED)}],-1; mov [ebp+{m('km_svrec')}],-1; mov [ebp+{m(CH_BEST)}],0; mov [ebp+{m('km_tpghost')}],0; mov eax,[ebx+0x58]; mov [ebp+{m(CH_BESTCHAR)}],eax; call tp_now; mov ecx,eax; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; jne tp_find_have",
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
         f"tp_promote_take:; mov [ebp+edi*4+{m('km_tptime')}],esi; mov eax,[ebx+0x58]; mov [ebp+edi*4+{m('km_tpchar')}],eax; mov [ebp+{m(CH_NEWBEST)}],1; call trap_store",
         f"sub esp,64; inc edi; push edi; lea eax,[ebp+{m('tp_fmt')}]; push eax; lea eax,[esp+8]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,12; mov eax,esp; push 0; push eax")
    t_lea(a, "eax", STR_NEW_PHANTOM)
    ins(a, "push eax")
    t_call_import(a, IMP_COPYFILE)
    ins(a, f"add esp,64; mov eax,{TPR_TURN}; call tp_store; call tp_find; jmp. phantom_promote_done")

    # Item eax becomes an empty label, which neither the keys nor the mouse select. esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"tp_no_item:; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; mov [ecx],0; mov edx,{TXT_OPT_EMPTY}; jmp. ch_item_text")
    # The pause page (from pause_ch): "Neustart" (item 5 of page 0Bh) is grey once the time is up. Clobbers eax, ecx, edx.
    near(a, f"tp_pause_items:; cmp [ebp+{m('km_tp')}],0; je tp_pause_out; mov ecx,[esi+0x134]; cmp [ecx+{6 * MENU_ITEM_SIZE}],1; jne tp_pause_out; call tp_left; test eax,eax; jne tp_pause_out; mov eax,5; call grey_item", "tp_pause_out:; ret")

    # The result list (page 0Fh, from ch_list, ebp pushed): nothing to save; "Rennen wiederholen" only while there is time.
    near(a, f"tp_list:; mov eax,1; call tp_no_item; mov eax,{RESULT_ITEM_MENU}; call ch_return_text; call tp_left; test eax,eax; jne tp_list_lines; call grey_item",
         f"tp_list_lines:; call ch_result_lines; mov eax,{TXT_CH_TITLE}; call tune_title; pop ebp; or ebp,-1")
    a.jmp(CH_LIST_END)

    # The lines of both result pages (from ch_result_lines, inside its pushad; ebx = GameParameters, esi = menu): whose turn it is, the time left,
    # the times (tp_result_row), what the try was good for. The time of this try comes first, then from fast to slow (menu rule 18) the best one of the
    # turn and in the second turn the other player's.   frame: +0 a std::string, +40h a text, +140h another one; edi = the y of the next line
    def label(x=None, item=None):                 # item: the field that takes its number
        ins(a, f"push edi; lea eax,[esp+0x44]; push eax; mov ecx,esi")
        a.call(ADD_LABEL)
        if x is not None:
            ins(a, f"mov eax,{f32(x)}; call st_last_x")
        if item:
            ins(a, f"sub eax,[esi+0x134]; cdq; mov ecx,{MENU_ITEM_SIZE}; idiv ecx; mov [ebp+{m(item)}],eax")

    near(a, f"tp_result_lines:; mov [ebp+{m('km_tptie')}],0; sub esp,0x240; mov edi,{TP_R_Y_HEAD}; call tp_now; inc eax; push eax; push {TXT_TP_NEXT}; lea eax,[esp+0x48]; push eax; call tune_printf; add esp,12")
    label()
    near(a, f"mov edi,{TP_R_Y_LEFT}; call tp_left_ms; imul ecx,eax,60; add ecx,edx; mov [ebp+{m('km_tpsec')}],ecx; je tp_result_up; push edx; push eax; push {TXT_TP_R_LEFT}; lea eax,[esp+0x4C]; push eax; call tune_printf; add esp,16; jmp tp_result_left",
         f"tp_result_up:; push {TXT_TP_R_OVER}; lea eax,[esp+0x44]; push eax; call tune_printf; add esp,8", "tp_result_left:")
    label(item="km_tplab")                         # (its item and its second for tp_page_left)
    near(a, f"mov edi,{TP_R_Y_ROWS}; mov eax,[ebx+{PHANTOM_RUN + 0x58}]; mov edx,{TXT_TP_R_NAME}; mov ecx,{TXT_TP_R_TIME}; call tp_result_row; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; je tp_result_two",
         # the first player: a new best time, with the traps it leaves
         f"call tp_result_own; cmp [ebp+{m(CH_NEWBEST)}],0; je tp_result_out; lea edx,[esp+0x140]; call traps_set; je tp_result_notraps",
         f"lea eax,[esp+0x140]; push eax; push {TXT_TP_R_NEW_TRAPS}; lea eax,[esp+0x48]; push eax; call tune_printf; add esp,12; jmp tp_result_line",
         f"tp_result_notraps:; push {TXT_TP_R_NEW}; lea eax,[esp+0x44]; push eax; call tune_printf; add esp,8; jmp tp_result_line",
         # the second one: how much is missing (a faster time ends the round without these pages)
         "tp_result_two:; call tp_row_won; jb tp_result_won; call tp_result_beat; call tp_result_own; jmp tp_result_lack", "tp_result_won:; call tp_result_own; call tp_result_beat; jmp tp_result_out",
         f"tp_result_lack:; call tp_beat; test eax,eax; je tp_result_out; call tp_cents; push eax; call tp_own; call tp_cents; pop ecx; sub eax,ecx; je tp_result_tie; xor edx,edx; mov ecx,100; div ecx; push edx; push eax; push {TXT_TP_R_LACK}; lea eax,[esp+0x4C]; push eax; call tune_printf; add esp,16",
         f"tp_result_line:; add edi,{TP_R_GAP}")
    label()
    near(a, "tp_result_out:; add esp,0x240; popad; ret",
         # the same time: a point for both, and with time left a call to beat it (tp_page_left takes that away when the time ends)
         f"tp_result_tie:; mov eax,{TXT_TP_R_TIE}; cmp [ebp+{m('km_tpsec')}],0; jne tp_result_tie_text; inc eax", f"tp_result_tie_text:; push eax; lea eax,[esp+0x44]; push eax; call tune_printf; add esp,8; add edi,{TP_R_GAP}")
    label(item="km_tptie")
    ins(a, "jmp. tp_result_out")
    # Its rows: the best time of the turn, green when it is new; the other player's time.
    near(a, f"tp_result_own:; call tp_own; mov edx,{TXT_TP_R_NAME + 3}; mov ecx,{TXT_TP_R_TIME}; cmp [ebp+{m(CH_NEWBEST)}],0; je tp_result_row; mov ecx,{TXT_TP_R_TIME_NEW}; jmp tp_result_row",
         f"tp_result_beat:; call tp_beat; lea edx,[edx+{TXT_TP_R_NAME + 1}]; mov ecx,{TXT_TP_R_TIME}",
         # eax = a time (0: none), edx = the text of its name, ecx = the one of the time, edi = the y, which moves on. Clobbers eax, ecx, edx.
         f"tp_result_row:; test eax,eax; jne tp_result_has; mov eax,{f32(-1.0)}", "tp_result_has:; push ecx; push eax; sub esp,0x140",
         "lea ecx,[esp+0x40]; push edx; push ecx; call tune_printf; add esp,8")
    label(TP_R_X_NAME)
    ins(a, "mov eax,[esp+0x140]; mov edx,esp; call tp_time_text; push eax; push [esp+0x148]; lea eax,[esp+0x48]; push eax; call tune_printf; add esp,12; mov ecx,esp")
    a.call(STR_DTOR)
    label(TP_R_X_TIME)
    ins(a, f"add edi,{TP_R_STEP}; add esp,0x148; ret")
