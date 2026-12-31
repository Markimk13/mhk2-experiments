"""The lines of a challenge's result pages (0Eh and 0Fh), one layout for one player and for two (CH_R_*): a headline, the times in two columns, with
one player the stars of each one's medal in a third, this try's first, the others below it from fast to slow (menu rule 18), and one line below them.

One player: the medal of this try, below it what is new (a medal and the level that it opens, or a best time), the next medal's time, how much is missing;
the times driven in the colour of their medals with the stars, the medal's time white (only its name has the colour). Two players, seen by the one who drives: whose turn it is, or that the second one has lost; the time
left, the best time of the turn and in the second turn the other player's, what the try was good for."""
from ..asm import _le as le
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_result_lines(a):
    m = lambda name, off=0: at(a, name, off)
    RUN = f"[ebx+{PHANTOM_RUN + 0x58}]"                  # the time of this try
    NEXT = "[esp+0x140]"                                 # one player: the medal to win next (0 gold .. 2 bronze), below 0: none

    def put(*pushes):                                    # the text at +40h: its id last
        ins(a, "; ".join(f"push {p}" for p in pushes), f"lea eax,[esp+{0x40 + 4 * len(pushes)}]; push eax; call tune_printf; add esp,{4 * len(pushes) + 4}")

    def label(x=None, item=None):                        # x: moved there; item: the field that takes its number
        ins(a, "push edi; lea eax,[esp+0x44]; push eax; mov ecx,esi")
        a.call(ADD_LABEL)
        if x is not None:
            ins(a, f"mov eax,{f32(x)}; call st_last_x")
        if item:
            ins(a, f"sub eax,[esi+0x134]; cdq; mov ecx,{MENU_ITEM_SIZE}; idiv ecx; mov [ebp+{m(item)}],eax")

    # The run is a new best time of one player (from ch_promote; esi = its header, CH_BEST is still the one before; ebp = tune_T): km_chwon. The first
    # medal of a level opens the one behind it, when that one was locked (lv_scan); a medal opens nothing else. Keeps every register.
    near(a, f"ch_won:; pushad; mov eax,[esi+0x58]; call lv_medal; mov edi,eax; mov eax,[ebp+{m(CH_BEST)}]; call lv_medal; cmp edi,eax; jbe ch_won_out; mov [ebp+{m('km_chwon')}],1; test eax,eax; jne ch_won_out",
         f"mov eax,[ebp+{m(CH_LEVEL)}]; lea ecx,[eax-1]; cmp ecx,{LV_LEVELS - 1}; jae ch_won_out; cmp [ebp+{m('km_lvlist')}],0; jne ch_won_out; test byte [ebp+eax+{m('km_lvmed')}],{LV_LOCKED}; je ch_won_out; inc eax",
         # (the first level of a group opens a part of the challenges; open from now on, as lv_scan will see it)
         f"mov edi,eax; lea ecx,[eax-1]; test ecx,{CHL_ROWS - 1}; jne ch_won_level; shr ecx,{CHL_ROWS.bit_length() - 1}; add ecx,{TOUR_CH}; push ecx; call tour_open; jae ch_won_level; or eax,{CH_WON_STAGE}", f"ch_won_level:; mov [ebp+{m('km_chwon')}],eax; lea eax,[edi-1]")
    a.raw("0F AB 85 " + le(tdisp(a, "km_lvopen")), "bts         dword ptr [ebp+%08Xh],eax" % tdisp(a, "km_lvopen"))
    near(a,
         "ch_won_out:; popad; ret")
    # edx -> the text "Neue Medaille, Level 1.8 freigeschaltet" for the try just driven, else "equal". Clobbers eax, ecx.
    near(a, f"ch_won_text:; mov eax,[ebp+{m('km_chwon')}]; test eax,eax; je ch_won_text_out; movzx eax,al; call lv_nums; push ecx; push eax; mov ecx,[ebp+{m('km_chwon')}]; test ecx,{CH_WON_STAGE}; lea eax,[eax+{TXT_CHU_WON0 - 2}]; jne ch_won_text_print; mov eax,{TXT_CH_R_WON}; cmp ecx,1; je ch_won_text_print; inc eax", "ch_won_text_print:; push eax; push edx; call tune_printf; add esp,16; test esp,esp", "ch_won_text_out:; ret")

    # esi = menu; keeps every register. ebx = GameParameters, ebp = tune_T, edi = the y of the next line.   frame: +0 a std::string, +40h a text,
    # +140h another one
    ins(a, "ch_result_lines:; pushad; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"sub esp,0x240; mov edi,{CH_R_Y_HEAD}; cmp [ebp+{m('km_tp')}],0; jne tp_result_lines",
         f"mov {NEXT},-1; mov edx,{TXT_CH_R_NEW_HEAD}; cmp [ebp+{m(CH_MEDALS)}],0; jne ch_result_medals; cmp [ebp+{m(CH_NEWBEST)}],0; je ch_result_rows; jmp ch_result_head",       # a preset without medal times
         f"ch_result_medals:; mov eax,{RUN}; call lv_medal; mov ecx,2; sub ecx,eax; mov {NEXT},ecx; mov edx,{TXT_CH_R_NONE}; sub edx,eax", "ch_result_head:")
    put("edx")
    label()
    # what is new: the medal, or the best time (without medal times the headline has it)
    near(a, f"cmp [ebp+{m(CH_MEDALS)}],0; je ch_result_rows; mov edi,{CH_R_Y_LEFT}; lea edx,[esp+0x40]; call ch_won_text; jne ch_result_won; cmp [ebp+{m(CH_NEWBEST)}],0; je ch_result_rows")
    put(TXT_CH_R_NEW)
    a.label("ch_result_won")
    label()
    near(a, f"ch_result_rows:; call ch_result_try; mov eax,{NEXT}; test eax,eax; js ch_result_faster; mov ecx,[ebp+eax*4+{m(CH_MEDALS)}]; cmp [ebp+{m(CH_BEST)}],ecx; jbe ch_result_faster",      # positive floats: as integers
         "call ch_result_medal; call ch_result_best; jmp ch_result_lack",
         f"ch_result_faster:; call ch_result_best; mov eax,{NEXT}; test eax,eax; js ch_result_out; call ch_result_medal",
         # what is missing. A medal of n hundredths is n.99 (CH_MEDAL_UP), so a time that misses it shows more than n, but for the last 0.0001 s: at least 1
         f"ch_result_lack:; mov eax,{NEXT}; mov eax,[ebp+eax*4+{m(CH_MEDALS)}]; call tp_cents; push eax; mov eax,{RUN}; call tp_cents; pop ecx; sub eax,ecx; jg ch_result_missed; mov eax,1",
         f"ch_result_missed:; mov ecx,{NEXT}; add ecx,{TXT_CH_R_LACK}",
         "ch_result_gap:; push ecx; xor edx,edx; mov ecx,100; div ecx; pop ecx")                                               # eax = hundredths, ecx = the text of the gap
    put("edx", "eax", "ecx")
    ins(a, f"ch_result_line:; add edi,{CH_R_GAP}")
    label()
    ins(a, "ch_result_out:; add esp,0x240; popad; ret")

    # Two players: whose turn it is, or that the one who drives has lost, and the time left
    near(a, f"tp_result_lines:; mov [ebp+{m('km_tptie')}],0; call tp_verdict; mov ecx,{TXT_TP_R_LOST}; cmp eax,2; je tp_result_head; call tp_now; inc eax; mov ecx,{TXT_TP_NEXT}", "tp_result_head:")
    put("eax", "ecx")
    label(item="km_tphead")
    near(a, f"mov edi,{CH_R_Y_LEFT}; call tp_left_ms; imul ecx,eax,60; add ecx,edx; mov [ebp+{m('km_tpsec')}],ecx; je tp_result_up")
    put("edx", "eax", TXT_TP_R_LEFT)
    near(a, "jmp tp_result_left", "tp_result_up:")
    put(TXT_TP_R_OVER)
    ins(a, "tp_result_left:")
    label(item="km_tplab")                               # (its item and its second for tp_page_left)
    near(a, f"call ch_result_try; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; je tp_result_two",
         # the first player: a new best time, with the traps it adds
         f"call tp_result_own; cmp [ebp+{m(CH_NEWBEST)}],0; je ch_result_out; lea edx,[esp+0x140]; call traps_set; je tp_result_newbest; lea eax,[esp+0x140]")
    put("eax", TXT_TP_R_NEW_TRAPS)
    near(a, "jmp ch_result_line", "tp_result_newbest:")
    put(TXT_CH_R_NEW)
    near(a, "jmp ch_result_line",
         # the second one: how much is missing (a faster time ends the round without these pages)
         "tp_result_two:; call tp_row_won; jb tp_result_won; call tp_result_beat; call tp_result_own; jmp tp_result_lack", "tp_result_won:; call tp_result_own; call tp_result_beat; jmp ch_result_out",
         f"tp_result_lack:; call tp_beat; test eax,eax; je ch_result_out; call tp_cents; push eax; call tp_own; call tp_cents; pop ecx; sub eax,ecx; mov ecx,{TXT_TP_R_LACK}; jne ch_result_gap",
         # the same time: tied, and with time left a call to beat it (tp_page_left takes that away when the time ends)
         f"mov eax,{TXT_TP_R_TIE}; cmp [ebp+{m('km_tpsec')}],0; jne tp_result_tie; inc eax", "tp_result_tie:")
    put("eax")
    ins(a, f"add edi,{CH_R_GAP}")
    label(item="km_tptie")
    ins(a, "jmp. ch_result_out")

    # The rows: this try and the best time in the colours of their medals (ch_result_color; with two players white); the medal eax, its time white; the one of the turn, green when it is new and in the second turn
    # only when it wins; the other player's time.
    near(a, f"ch_result_try:; mov edi,{CH_R_Y_ROWS}; mov eax,{RUN}; mov edx,{TXT_CH_R_NAME}; jmp ch_result_color",
         f"ch_result_medal:; lea edx,[eax+{TXT_CH_R_MEDAL}]; mov ecx,{TXT_CH_R_TIME}; mov eax,[ebp+eax*4+{m(CH_MEDALS)}]; jmp ch_result_row",
         f"tp_result_own:; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; je tp_result_wins; cmp [ebp+{m(CH_NEWBEST)}],0; je tp_result_white; jmp tp_result_green", "tp_result_wins:; call tp_row_won; jae tp_result_white",
         f"tp_result_green:; mov ecx,{TXT_CH_R_TIME_NEW}; jmp tp_result_best", f"tp_result_white:; mov ecx,{TXT_CH_R_TIME}", f"tp_result_best:; call tp_own; mov edx,{TXT_CH_R_NAME + 3}; jmp ch_result_row",
         f"ch_result_best:; mov eax,[ebp+{m(CH_BEST)}]; mov edx,{TXT_CH_R_NAME + 3}", f"ch_result_color:; mov ecx,{TXT_CH_R_TIME}; cmp [ebp+{m('km_tp')}],0; jne ch_result_row; push eax; call lv_medal; test eax,eax; mov ecx,{TXT_CH_R_TIME}; je ch_result_white; mov ecx,{TXT_CH_R_TIME_MEDAL + 3}; sub ecx,eax", "ch_result_white:; pop eax; jmp ch_result_row",
         f"tp_result_beat:; call tp_beat; lea edx,[edx+{TXT_CH_R_NAME + 1}]; mov ecx,{TXT_CH_R_TIME}",
         # eax = a time (0: none), edx = the text of its name, ecx = the one of the time, edi = the y, which moves on. Clobbers eax, ecx, edx.
         f"ch_result_row:; test eax,eax; jne ch_result_has; mov eax,{f32(-1.0)}", "ch_result_has:; push ecx; push eax; sub esp,0x140")
    put("edx")
    label(CH_R_X_NAME)
    ins(a, "mov eax,[esp+0x140]; mov edx,esp; call tp_time_text; mov ecx,[esp+0x144]")
    put("eax", "ecx")
    ins(a, "mov ecx,esp")
    a.call(STR_DTOR)
    label(CH_R_X_TIME)
    # (the stars of a time in the colour of a medal)
    ins(a, f"mov ecx,[esp+0x144]; sub ecx,{TXT_CH_R_TIME_MEDAL}; cmp ecx,3; jae. ch_result_nostars; add ecx,{TXT_CH_R_STARS}")
    put("ecx")
    label(CH_R_X_STARS)
    ins(a, f"ch_result_nostars:; add edi,{CH_R_STEP}; add esp,0x148; ret")
