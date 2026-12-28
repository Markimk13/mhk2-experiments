"""The lines of a challenge's result pages (0Eh and 0Fh), one layout for one player and for two (CH_R_*): a headline, the times in two columns, this
try's first, the others below it from fast to slow (menu rule 18), and one line below them.

One player: the medal of this try, the next one's time, the best time, how much is missing. Two players: whose turn it is, the time left, the best time
of the turn and in the second turn the other player's, what the try was good for."""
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

    # esi = menu; keeps every register. ebx = GameParameters, ebp = tune_T, edi = the y of the next line.   frame: +0 a std::string, +40h a text,
    # +140h another one
    ins(a, "ch_result_lines:; pushad; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"sub esp,0x240; mov edi,{CH_R_Y_HEAD}; cmp [ebp+{m('km_tp')}],0; jne tp_result_lines",
         f"mov {NEXT},-1; mov edx,{TXT_CH_R_NEW_HEAD}; cmp [ebp+{m(CH_MEDALS)}],0; jne ch_result_medals; cmp [ebp+{m(CH_NEWBEST)}],0; je ch_result_rows; jmp ch_result_head",       # a preset without medal times
         f"ch_result_medals:; mov eax,{RUN}; call lv_medal; mov ecx,2; sub ecx,eax; mov {NEXT},ecx; mov edx,{TXT_CH_R_NONE}; sub edx,eax", "ch_result_head:")
    put("edx")
    label()
    near(a, f"ch_result_rows:; call ch_result_try; mov eax,{NEXT}; test eax,eax; js ch_result_faster; mov ecx,[ebp+eax*4+{m(CH_MEDALS)}]; cmp [ebp+{m(CH_BEST)}],ecx; jbe ch_result_faster",      # positive floats: as integers
         "call ch_result_medal; call ch_result_best; jmp ch_result_lack",
         f"ch_result_faster:; call ch_result_best; mov eax,{NEXT}; test eax,eax; js ch_result_new; call ch_result_medal",
         # what is missing. A medal of n hundredths is n.99 (CH_MEDAL_UP), so a time that misses it shows more than n, but for the last 0.0001 s: at least 1
         f"ch_result_lack:; mov eax,{NEXT}; mov eax,[ebp+eax*4+{m(CH_MEDALS)}]; call tp_cents; push eax; mov eax,{RUN}; call tp_cents; pop ecx; sub eax,ecx; jg ch_result_missed; mov eax,1",
         f"ch_result_missed:; mov ecx,{NEXT}; add ecx,{TXT_CH_R_LACK}; jmp ch_result_gap",
         # gold, or no medal times: the headline has a new best time already without them
         f"ch_result_new:; cmp [ebp+{m(CH_MEDALS)}],0; je ch_result_out; cmp [ebp+{m(CH_NEWBEST)}],0; je ch_result_out", "ch_result_newbest:")
    put(TXT_CH_R_NEW)
    near(a, "jmp ch_result_line", "ch_result_gap:; push ecx; xor edx,edx; mov ecx,100; div ecx; pop ecx")                 # eax = hundredths, ecx = the text of the gap
    put("edx", "eax", "ecx")
    ins(a, f"ch_result_line:; add edi,{CH_R_GAP}")
    label()
    ins(a, "ch_result_out:; add esp,0x240; popad; ret")

    # Two players: whose turn it is, the time left
    ins(a, f"tp_result_lines:; mov [ebp+{m('km_tptie')}],0; call tp_now; inc eax")
    put("eax", TXT_TP_NEXT)
    label()
    near(a, f"mov edi,{CH_R_Y_LEFT}; call tp_left_ms; imul ecx,eax,60; add ecx,edx; mov [ebp+{m('km_tpsec')}],ecx; je tp_result_up")
    put("edx", "eax", TXT_TP_R_LEFT)
    near(a, "jmp tp_result_left", "tp_result_up:")
    put(TXT_TP_R_OVER)
    ins(a, "tp_result_left:")
    label(item="km_tplab")                               # (its item and its second for tp_page_left)
    near(a, f"call ch_result_try; cmp [ebp+{m('km_tpphase')}],{TP_SECOND}; je tp_result_two",
         # the first player: a new best time, with the traps it leaves
         f"call tp_result_own; cmp [ebp+{m(CH_NEWBEST)}],0; je ch_result_out; lea edx,[esp+0x140]; call traps_set; je ch_result_newbest; lea eax,[esp+0x140]")
    put("eax", TXT_TP_R_NEW_TRAPS)
    near(a, "jmp ch_result_line",
         # the second one: how much is missing (a faster time ends the round without these pages)
         "tp_result_two:; call tp_row_won; jb tp_result_won; call tp_result_beat; call tp_result_own; jmp tp_result_lack", "tp_result_won:; call tp_result_own; call tp_result_beat; jmp ch_result_out",
         f"tp_result_lack:; call tp_beat; test eax,eax; je ch_result_out; call tp_cents; push eax; call tp_own; call tp_cents; pop ecx; sub eax,ecx; mov ecx,{TXT_TP_R_LACK}; jne ch_result_gap",
         # the same time: a point for both, and with time left a call to beat it (tp_page_left takes that away when the time ends)
         f"mov eax,{TXT_TP_R_TIE}; cmp [ebp+{m('km_tpsec')}],0; jne tp_result_tie; inc eax", "tp_result_tie:")
    put("eax")
    ins(a, f"add edi,{CH_R_GAP}")
    label(item="km_tptie")
    ins(a, "jmp. ch_result_out")

    # The rows: this try; the medal eax; the best time (of the turn), green when it is new; the other player's time.
    near(a, f"ch_result_try:; mov edi,{CH_R_Y_ROWS}; mov eax,{RUN}; mov edx,{TXT_CH_R_NAME}; mov ecx,{TXT_CH_R_TIME}; jmp ch_result_row",
         f"ch_result_medal:; lea edx,[eax+{TXT_CH_R_MEDAL}]; mov eax,[ebp+eax*4+{m(CH_MEDALS)}]; mov ecx,{TXT_CH_R_TIME}; jmp ch_result_row",
         "tp_result_own:; call tp_own; jmp ch_result_green",
         f"ch_result_best:; mov eax,[ebp+{m(CH_BEST)}]", f"ch_result_green:; mov edx,{TXT_CH_R_NAME + 3}; mov ecx,{TXT_CH_R_TIME}; cmp [ebp+{m(CH_NEWBEST)}],0; je ch_result_row; mov ecx,{TXT_CH_R_TIME_NEW}; jmp ch_result_row",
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
    ins(a, f"add edi,{CH_R_STEP}; add esp,0x148; ret")
