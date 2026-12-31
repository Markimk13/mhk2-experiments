"""The page "Regeln" of the challenge of two players (page 33h, from the button on their page): "Auswahl", "Mix-Chance", "Fallen", the reset of
the points, how long a turn is. The rows are those of challenge_pages (ch_row_add, ch_row_input), the settings one block (tp_set).

They count for a round from its start on: until the first player drives they can be changed, then they are grey labels with a line that says why.
"""
from ..consts import *
from .challenge_levels import near
from .challenge_list_keys import SEL
from .common import *
from .ops import at, ins

assert (TR_ITEM_MODE, TR_ITEM_CHANCE, TR_ITEM_TRAPS) == tuple(row - CH_ROW_MODE for row in (CH_ROW_MODE, CH_ROW_CHANCE, CH_ROW_TRAPS))      # (ch_row_input's numbers)


def emit_rules_page(a):
    m = lambda name, off=0: at(a, name, off)
    phase = f"[ebp+{m('km_tpphase')}]"
    label = lambda text, y: f"mov eax,{text}; mov edx,{y}; call tune_label"
    y_mode, y_chance, y_traps = TR_Y_ROWS
    # The page (ecx = menu): the first row is selected, without one that can be changed "Zurück".
    ins(a, "tr_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    near(a, f"cmp {phase},{TP_FIRST}; jne tr_build_fixed; mov eax,{CH_ROW_MODE}; mov edx,{y_mode}; call ch_row_add",
         f"call ch_mode; test eax,eax; mov eax,{CH_ROW_CHANCE}; mov edx,{y_chance}; je tr_build_nochance; push {TOUR_CH_RANDOM}; call tour_open; jb tr_build_nochance; call ch_row_add; jmp tr_build_traps", "tr_build_nochance:; call ch_row_label",      # (all presets: no offers, no chance; no Mix yet)
         f"tr_build_traps:; mov eax,[ebp+{m('km_trapon')}]; add eax,{TXT_TRAP_ROW}; mov edx,{y_traps}; call tune_button; mov eax,[esi+0x138]; mov [eax-{MENU_ITEM_SIZE}],3; jmp tr_build_reset",
         f"tr_build_fixed:; mov eax,{CH_ROW_MODE}; mov edx,{y_mode}; call ch_row_label; mov eax,{CH_ROW_CHANCE}; mov edx,{y_chance}; call ch_row_label; mov eax,[ebp+{m('km_trapon')}]; add eax,{TXT_TRAP_LABEL}; mov edx,{y_traps}; call tune_label",
         # between the two turns no reset
         f"tr_build_reset:; mov edx,{TR_Y_RESET}; cmp {phase},{TP_SECOND}; je tr_build_noreset; mov eax,{TXT_TP_RESET}; call tune_button; jmp tr_build_info", f"tr_build_noreset:; mov eax,{TXT_TR_RESET_OFF}; call tune_label",
         f"tr_build_info:; {label(TXT_TP_RULES, TR_Y_INFO)}; mov eax,{TXT_OPT_EMPTY}; cmp {phase},{TP_FIRST}; je tr_build_why; mov eax,{TXT_TR_FIXED}", f"tr_build_why:; mov edx,{TR_Y_FIXED}; call tune_label",
         f"mov eax,{TXT_BACK}; mov edx,{MENU_Y_BACK}; call tune_button; mov eax,{TXT_TR_TITLE}; call tune_title; call hot_hint",
         f"xor eax,eax; cmp {phase},{TP_FIRST}; je tr_build_select; mov eax,{TR_ITEM_BACK}", f"tr_build_select:; mov {SEL},eax; popad; ret 4")


def emit_rules_input(a):
    m = lambda name, off=0: at(a, name, off)
    # The input of the page (ecx = menu, [esp+4] = the frame time). A change draws the round anew with it, as the rows of Zufall do (tp_keep).
    ins(a, "tr_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base; push [esp+20]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"call hot_show; mov [ebp+{m('km_tabkey')}],0")
    t_lea(a, "eax", STR_MENU_BACK)
    near(a, f"call tune_pressed; je tr_update_back; mov eax,{SEL}; cmp eax,{TR_ITEM_TRAPS}; ja tr_update_select; add eax,{CH_ROW_MODE - TR_ITEM_MODE}; call ch_row_input; je tr_update_enter; call tp_keep; push {SEL}")
    open_page(a, PAGE_TR)
    near(a, f"pop eax; mov {SEL},eax", "tr_update_out:; jmp. tune_out", "tr_update_enter:")
    # Enter on a row: the next one, from the last one "Zurück" (past the button that resets the points)
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, f"call tune_pressed; jne tr_update_out; cmp {SEL},{TR_ITEM_TRAPS}; je tr_update_last; call enter_next; jmp tr_update_out",
         f"tr_update_last:; call ch_tab_key; jne tr_update_out; mov {SEL},{TR_ITEM_BACK}; jmp tr_update_out", "tr_update_select:")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, f"call tune_pressed; jne tr_update_out; cmp {SEL},{TR_ITEM_BACK}; je tr_update_back; cmp {SEL},{TR_ITEM_RESET}; jne tr_update_out; mov [ebp+{m(CONF_KIND)}],{CONF_TP_RESET}")
    open_page(a, PAGE_CONF)
    ins(a, "jmp. tune_out", "tr_update_back:")
    open_page(a, PAGE_TP)
    select_item(a, TP_ITEM_RULES)
    ins(a, "jmp. tune_out")
    # The question before the reset (conf_update): the points go to zero, player 1 starts. Both answers lead back to the button.
    near(a, "tp_reset:", *(f"mov [ebx+{off}],0" for off in (TP_POINTS, TP_POINTS + 4, TP_START)), f"mov eax,{TPR_NONE}; call tp_store; call tp_draw; call play_toggle", "tp_reset_no:")
    open_page(a, PAGE_TR)
    select_item(a, TR_ITEM_RESET)
    ins(a, "jmp. tune_out")
