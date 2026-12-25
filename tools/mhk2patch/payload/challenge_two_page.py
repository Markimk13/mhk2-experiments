"""The tab "Zu zweit" of the challenges: its page (tp_build) and the input there (tp_update). The round: challenge_two.

One page for the three phases of a round (km_tpphase): who starts picks one of the seed's three offers and a driver; the other one drives
the same preset and picks only the driver; the result. An item that a phase does not have is an empty label, so the numbers stay.
"""
from ..consts import *
from .challenge_level_page import FRAME, NAME, NUM, PRESET, SEL, STR, TEXT, TRACK, add_text
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins

PLAYER, ID = 44, 48                              # two more dwords of the frame


def time_row(a, name, y):
    """The item "Spieler 1: 00:31:42", or that there is no time; edi = the player (0, 1)."""
    m = lambda n, off=0: at(a, n, off)
    near(a, f"lea eax,[edi+1]; mov [esp+{NUM}],eax; mov eax,[ebp+edi*4+{m('km_tptime')}]; test eax,eax; je {name}_none; lea edx,[esp+{STR}]; call tp_time_text; mov [esp+{TRACK}],eax")
    add_text(a, TXT_TP_TIME, [(NUM,), (TRACK,)], y)
    ins(a, f"lea ecx,[esp+{STR}]")
    a.call(STR_DTOR)
    near(a, f"jmp {name}_done", f"{name}_none:")
    add_text(a, TXT_TP_TIME_NONE, [(NUM,)], y)
    a.label(f"{name}_done")


def emit_two_page(a):
    m = lambda name, off=0: at(a, name, off)
    phase = f"[ebp+{m('km_tpphase')}]"
    empty = lambda y: f"mov eax,{TXT_OPT_EMPTY}; mov edx,{y}; call tune_label"
    # The page (ecx = menu), with "Weiter" selected; whoever opens it may choose another item.
    ins(a, "tp_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    ins(a, f"sub esp,{FRAME}")
    # 0: the points, 1: who is next or who has won
    add_text(a, TXT_TP_POINTS, [f"[ebx+{TP_POINTS}]", f"[ebx+{TP_POINTS + 4}]"], TP_Y_POINTS)
    near(a, f"call tp_now; inc eax; mov ecx,{TXT_TP_STARTS}; cmp {phase},{TP_FIRST}; je tp_build_status; mov ecx,{TXT_TP_NEXT}; cmp {phase},{TP_SECOND}; je tp_build_status",
         f"mov eax,[ebp+{m('km_tpwin')}]; inc eax; mov ecx,{TXT_TP_WINS}; cmp eax,{TP_TIE + 1}; jb tp_build_status; mov ecx,{TXT_TP_TIE}; je tp_build_status; mov ecx,{TXT_TP_NOBODY}",
         f"tp_build_status:; mov [esp+{NUM}],eax; mov [esp+{ID}],ecx")
    add_text(a, "[esp+%d]" % (ID + 4), [(NUM,)], TP_Y_STATUS)
    # 2, 3: the times and the rule
    near(a, f"xor edi,edi; cmp {phase},{TP_RESULT}; je tp_build_times; cmp {phase},{TP_SECOND}; jne tp_build_rules; mov edi,[ebx+{TP_START}]; and edi,1")
    time_row(a, "tp_build_first", TP_Y_TIMES[0])
    add_text(a, TXT_TP_RULES, [], TP_Y_TIMES[1])
    near(a, "jmp tp_build_buttons", "tp_build_times:")
    time_row(a, "tp_build_p1", TP_Y_TIMES[0])
    ins(a, "inc edi")
    time_row(a, "tp_build_p2", TP_Y_TIMES[1])
    near(a, "jmp tp_build_buttons", "tp_build_rules:")
    add_text(a, TXT_TP_RULES, [], TP_Y_TIMES[0])
    near(a, f"mov eax,{TXT_OPT_EMPTY}; cmp [ebp+{m('km_tpnote')}],0; je tp_build_note; mov eax,{TXT_TP_BROKEN}", f"tp_build_note:; mov edx,{TP_Y_TIMES[1]}; call tune_label", "tp_build_buttons:")
    # 4..7: the four buttons, in the places they have on the other tabs; the tabs, the driver, the button of the reset
    near(a, f"cmp {phase},{TP_FIRST}; je tp_build_seed; {empty(CH_Y_BOTTOM)}; jmp tp_build_middle", f"tp_build_seed:; mov eax,{TXT_CHL_SEED}; mov edx,{CH_Y_BOTTOM}; call tune_button; mov eax,{f32(CH_X_BOTTOM[0])}; call st_last_x",
         f"tp_build_middle:; mov eax,{TXT_TP_NEW}; cmp {phase},{TP_SECOND}; jb tp_build_middle_add; mov eax,{TXT_TP_ABORT_PAGE}; je tp_build_middle_add; {empty(CH_Y_BOTTOM)}; jmp tp_build_next",
         f"tp_build_middle_add:; mov edx,{CH_Y_BOTTOM}; call tune_button",
         f"tp_build_next:; mov eax,{TXT_NEXT}; cmp {phase},{TP_RESULT}; jne tp_build_next_add; mov eax,{TXT_TP_ROUND}", f"tp_build_next_add:; mov edx,{CH_Y_BOTTOM}; call tune_button; mov eax,{f32(CH_X_BOTTOM[2])}; call st_last_x",
         f"mov eax,{TXT_BACK}; mov edx,{CH_Y_BACK}; call tune_button; mov eax,{CH_TAB_TWO}; call ch_tabs",
         f"cmp {phase},{TP_RESULT}; je tp_build_nodriver; mov eax,1; mov edx,{TP_Y_DRIVER}; call ch_row_add; jmp tp_build_reset", f"tp_build_nodriver:; {empty(TP_Y_DRIVER)}",
         f"tp_build_reset:; cmp {phase},{TP_SECOND}; je tp_build_noreset; mov eax,{TXT_TP_RESET}; mov edx,{CH_Y_BACK}; call tune_button; mov eax,{f32(CH_X_BOTTOM[2])}; call st_last_x; jmp tp_build_seedno", f"tp_build_noreset:; {empty(CH_Y_BACK)}", "tp_build_seedno:")
    # the seed, the offers or the preset, the lines of the challenge
    push_seed(a)
    ins(a, f"pop eax; pop edx; mov [esp+{NUM}],eax; mov [esp+{TRACK}],edx")
    add_text(a, TXT_LV_SEED, [(NUM,), (TRACK,)], TP_Y_DRIVER + 4, None, CHL_X_COUNT)
    near(a, f"cmp {phase},{TP_FIRST}; jne tp_build_preset; mov eax,[ebp+{m(CH_SEED0)}]; mov ecx,[ebp+{m(CH_PRESET)}]; mov edx,{TP_Y_OFFERS}; call ch_offer_row; jmp tp_build_lines",
         f"tp_build_preset:; mov eax,[ebp+{m(CH_PRESET)}]; lea edx,[esp+{NAME}]; call tune_preset_name; lea eax,[esp+{NAME}]; mov [esp+{PRESET}],eax")
    add_text(a, TXT_CH_ROW0 + CH_ROWS, [(PRESET,)], TP_Y_OFFERS)
    near(a, f"tp_build_lines:; mov [ebp+{m('km_chrows')}],2; mov [ebp+{m(CH_LINES_DY)}],{TP_LINES_DY}; call ch_lines; mov [ebp+{m('km_chrows')}],0; mov [ebp+{m(CH_LINES_DY)}],0",
         f"cmp {phase},{TP_RESULT}; jne tp_build_title; mov [ebp+{m('km_chpics', 4)}],0",           # (nobody's driver)
         f"tp_build_title:; mov eax,{TXT_CH_TITLE}; call tune_title; mov ecx,[esi+0x134]; add ecx,{CHL_ITEM_TAB0 * MENU_ITEM_SIZE}; mov edx,{TAB_X_KEYS[0]}; call tab_keys_label; call hot_hint",
         f"mov {SEL},{CHL_ITEM_NEXT}; add esp,{FRAME}; popad; ret 4")

    # eax = what is below the tabs: the offer chosen, the driver, "Nächste Runde". Clobbers ecx, edx.
    near(a, f"tp_below:; cmp {phase},{TP_FIRST}; jne tp_below_driver; call ch_offer_cur; add eax,{LV_ITEM_OFFER0}; ret", f"tp_below_driver:; mov eax,{CHL_ITEM_DRIVER}; cmp {phase},{TP_SECOND}; je tp_below_out; mov eax,{CHL_ITEM_NEXT}", "tp_below_out:; ret")
    # eax = what is above the buttons: the driver, or the tab. Clobbers nothing else.
    near(a, f"tp_above:; mov eax,{CHL_ITEM_DRIVER}; cmp {phase},{TP_RESULT}; jne tp_above_out; mov eax,{CHL_ITEM_TAB0 + CH_TAB_TWO}", "tp_above_out:; ret")


def emit_two_input(a):
    m = lambda name, off=0: at(a, name, off)
    prev = f"[ebp+{at(a, CHL_PREV)}]"
    phase = f"[ebp+{m('km_tpphase')}]"
    tab = CHL_ITEM_TAB0 + CH_TAB_TWO
    # The input of the page (ecx = menu, [esp+4] = the frame time). CHL_PREV: the item before this frame's move.
    ins(a, "tp_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base")
    nav_keys(a, "tp_update")
    ins(a, f"mov eax,{SEL}; mov {prev},eax; push [esp+20]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov(a, "ebx", GP_POINTER)
    a.call("hot_show")
    tab_side(a, "tp_update", CHL_ITEM_TAB0, CH_TAB_TWO)
    t_lea(a, "eax", STR_MENU_BACK)
    near(a, "call tune_pressed; je ch_update_back", f"cmp {prev},{TP_ITEM_RESET}; je tp_update_button; cmp {prev},{CHL_ITEM_BACK}; ja tp_update_way_done", "tp_update_button:")
    button_way(a, "tp_update", CHL_ITEM_SEED, "tp_update_ways")
    a.label("tp_update_way_done")
    near(a, f"mov eax,{prev}; cmp eax,{CHL_ITEM_TAB0}; jb tp_update_input; cmp eax,{TP_ITEM_RESET}; je tp_update_input",
         # down: the tabs, the offers, the driver, "Weiter"
         f"test edi,1; je tp_update_notdown; cmp eax,{CHL_ITEM_DRIVER}; je tp_update_to_next; ja tp_update_to_driver; call tp_below; jmp tp_update_to",
         f"tp_update_to_next:; mov eax,{CHL_ITEM_NEXT}; jmp tp_update_to", f"tp_update_to_driver:; mov eax,{CHL_ITEM_DRIVER}; jmp tp_update_to",
         # up
         f"tp_update_notdown:; test edi,2; je tp_update_input; cmp eax,{CHL_ITEM_DRIVER}; ja tp_update_to_tab; jb tp_update_to_back; cmp {phase},{TP_FIRST}; jne tp_update_to_tab; call tp_below; jmp tp_update_to",
         f"tp_update_to_tab:; mov eax,{tab}; jmp tp_update_to", f"tp_update_to_back:; mov eax,{CHL_ITEM_BACK}; jmp tp_update_to",
         # up or down (ecx) from a button to item eax: another button, up the driver, down the tab
         f"tp_update_ways:; cmp eax,{TP_ITEM_RESET}; je tp_update_to; cmp eax,{CHL_ITEM_SEED}; jb tp_update_ways_far; cmp eax,{CHL_ITEM_BACK}; jbe tp_update_to", "tp_update_ways_far:; test ecx,ecx; jne tp_update_to_tab; call tp_above; jmp tp_update_to",
         # what the item selected takes itself
         f"tp_update_input:; mov eax,{SEL}; cmp eax,{CHL_ITEM_DRIVER}; jb tp_update_select; jne tp_update_nodriver; mov eax,1; call ch_row_input; je tp_update_select; jmp tp_update_again",
         f"tp_update_nodriver:; cmp eax,{LV_ITEM_OFFER0}; jb tp_update_select; call ch_offer_input; je tp_update_select; mov eax,[ebp+{m(CH_PRESET)}]; mov [ebp+{m('km_tppreset')}],eax",
         f"tp_update_again:; mov eax,{SEL}", "tp_update_show:; push eax")
    ch_page(a, PAGE_TP)
    ins(a, "pop eax", f"tp_update_to:; mov {SEL},eax", "tp_update_out:; jmp. tune_out", "tp_update_select:")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, f"call tune_pressed; jne tp_update_out; mov eax,{SEL}", *(f"cmp eax,{item}; je {to}" for item, to in (
            (CHL_ITEM_SEED, "chl_update_seed"), (CHL_ITEM_DELETE, "tp_update_new"), (CHL_ITEM_NEXT, "tp_update_go"), (CHL_ITEM_BACK, "ch_update_back"), (TP_ITEM_RESET, "tp_update_reset"))),
         f"cmp eax,{tab}; jne tp_update_tab; call ch_tab_key; jne tp_update_out; call tp_below; jmp tp_update_to", f"tp_update_tab:; lea ecx,[eax-{CHL_ITEM_TAB0}]; cmp ecx,{CH_TABS}; jb ch_tab_go; jmp tp_update_out",
         # "Neue Strecke", or "Runde abbrechen" before the second player has driven
         f"tp_update_new:; xor edi,edi; cmp {phase},{TP_FIRST}; je tp_update_round; inc edi", f"tp_update_round:; call tp_new; mov [ebp+{m('km_tpnote')}],edi; call play_toggle; mov eax,{SEL}; jmp tp_update_show",
         f"tp_update_reset:; mov [ebp+{m(CONF_KIND)}],{CONF_TP_RESET}")
    ch_page(a, PAGE_CONF)
    near(a, "jmp tp_update_out", f"tp_update_go:; cmp {phase},{TP_RESULT}; jne tp_update_race; call tp_new; call play_toggle; mov eax,{CHL_ITEM_NEXT}; jmp tp_update_show",
         f"tp_update_race:; call tp_clock; mov [ebp+{m('km_tpnote')}],0; mov [ebp+{m('km_chpage')}],{PAGE_TP}; mov ecx,esi")
    a.call(START_RACE)
    ins(a, "jmp. tune_out")

    # The tab chosen (from ch_tab_go, with the registers of a page's input pushed).
    ins(a, "tp_tab:; call tp_enter")
    ch_page(a, PAGE_TP)
    ch_select(a, tab)
    ins(a, "call ch_keep; jmp. tune_out")
    # A seed typed on the name page (from seed_update; eax = the seed): a round on it.
    ins(a, "tp_seed:; call tp_round")
    ch_page(a, PAGE_TP)
    ins(a, "jmp. tune_out")
    # The question before the reset (conf_update): the points go to zero, player 1 starts. Both answers lead back to the button.
    near(a, "tp_reset:", *(f"mov [ebx+{off}],0" for off in (TP_POINTS, TP_POINTS + 4, TP_START)), "call tp_draw; call play_toggle", "tp_reset_no:")
    ch_page(a, PAGE_TP)
    ch_select(a, TP_ITEM_RESET)
    ins(a, f"mov {prev},{TP_ITEM_RESET}; jmp. tune_out")
