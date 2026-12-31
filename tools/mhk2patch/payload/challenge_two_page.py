"""The challenge of two players: its page (tp_build) and the input there (tp_update). The round: challenge_two.

One page for the three phases of a round (km_tpphase): who starts picks the preset, as on Zufall (of three offers none is chosen before), and a driver; the other one drives the same
preset and picks only the driver; the result. An item that a phase does not have is an empty label, so the numbers stay. The settings are on a
page of their own, "Regeln" (challenge_rules_page); one line here sums them up.
"""
from ..consts import *
from .challenge_levels import near
from .challenge_list_keys import SEL
from .challenge_rows import FRAME, NUM, PRESET, STR, TRACK, add_text
from .common import *
from .items_list import f32
from .ops import at, ins

ID = 48                                          # one more dword of the frame (44 is free)


def time_row(a, name, y):
    """The item "Spieler 1: 00:31:42", the time green when it has won the round, or that there is no time; edi = the player (0, 1)."""
    m = lambda n, off=0: at(a, n, off)
    near(a, f"lea eax,[edi+1]; mov [esp+{NUM}],eax; mov eax,[ebp+edi*4+{m('km_tptime')}]; test eax,eax; je {name}_none; lea edx,[esp+{STR}]; call tp_time_text; mov [esp+{TRACK}],eax",
         f"mov ecx,{TXT_TP_TIME}; cmp [ebp+{m('km_tpphase')}],{TP_RESULT}; jne {name}_has; cmp [ebp+{m('km_tpwin')}],edi; jne {name}_has; mov ecx,{TXT_TP_TIME_WIN}; {name}_has:")
    add_text(a, "ecx", [(NUM,), (TRACK,)], y)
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
    # 2, 3: the times
    near(a, f"xor edi,edi; cmp {phase},{TP_RESULT}; je tp_build_times; cmp {phase},{TP_SECOND}; jne tp_build_rules; mov edi,[ebx+{TP_START}]; and edi,1")
    time_row(a, "tp_build_first", TP_Y_TIMES[0])
    near(a, "jmp tp_build_one", "tp_build_times:")
    time_row(a, "tp_build_p1", TP_Y_TIMES[0])
    ins(a, "inc edi")
    time_row(a, "tp_build_p2", TP_Y_TIMES[1])
    near(a, "jmp tp_build_buttons", "tp_build_rules:")
    ins(a, empty(TP_Y_TIMES[0]), "tp_build_one:", empty(TP_Y_TIMES[1]), "tp_build_buttons:")
    ins(a, *([empty(TP_Y_TIMES[1])] * (CHL_ITEM_SEED - 4)))                     # (the other pages have CHL_ROWS rows in front of the buttons)
    # CHL_ITEM_SEED..: the four buttons, in the places they have on the other challenge pages; empty labels in place of the tabs there, the driver, the
    # button "Regeln" above its line, the offers (TP_ITEM_OFFER0..). "Seed eingeben" is grey for who drives second,
    # it and "Neue Strecke" with the result
    near(a, f"call seed_button; cmp {phase},{TP_FIRST}; je tp_build_seed_x; call grey_last; tp_build_seed_x:; mov eax,{f32(CH_X_BOTTOM[0])}; call st_last_x",
         f"mov eax,{TXT_TP_NEW}; mov ecx,{f32(TP_X_NEW)}; cmp {phase},{TP_SECOND}; jne tp_build_middle; mov eax,{TXT_TP_GIVEUP}; mov ecx,{f32(TP_X_GIVEUP)}",
         f"tp_build_middle:; push ecx; mov edx,{CH_Y_BOTTOM}; call tune_button; cmp {phase},{TP_RESULT}; jne tp_build_middle_x; call grey_last", "tp_build_middle_x:; pop eax; call st_last_x",
         f"mov eax,{TXT_NEXT}; mov edx,{CH_Y_BOTTOM}; call tune_button; mov eax,{f32(CH_X_BOTTOM[2])}; call st_last_x",
         f"mov eax,{TXT_BACK}; mov edx,{CH_Y_BACK}; call tune_button", *([empty(CH_Y_BACK)] * CH_TABS),
         f"cmp {phase},{TP_RESULT}; je tp_build_nodriver; mov eax,1; mov edx,{CH_Y_DRIVER}; call ch_row_add; jmp tp_build_regeln", f"tp_build_nodriver:; {empty(CH_Y_DRIVER)}",
         f"tp_build_regeln:; mov eax,{TXT_TR_BUTTON}; mov edx,{TP_Y_BUTTON}; call tune_button",
         # the offers, the row of the preset, or the preset that the round has
         f"cmp {phase},{TP_FIRST}; jne tp_build_preset; call ch_mode; test eax,eax; je tp_build_all; call ch_offer_row; jmp tp_build_sum", f"tp_build_all:; xor eax,eax; mov edx,{CH_Y_PRESET}; call ch_row_add; jmp tp_build_fill",
         f"tp_build_preset:; xor eax,eax; mov edx,{CH_Y_PRESET}; call ch_row_label", "tp_build_fill:", *([empty(CH_Y_PRESET)] * (CH_N_OFFERS - 1)),
         # behind the items with a number: the line about the rules, the name of the level, the lines of the challenge
         f"tp_build_sum:; call mix_chance; imul eax,eax,{CH_CHANCE_STEP}; mov [esp+{NUM}],eax; call ch_mode; add eax,eax; add eax,{TXT_TP_SUM}; add eax,[ebp+{m('km_trapon')}]; mov [esp+{ID}],eax")
    add_text(a, "[esp+%d]" % (ID + 4), [(NUM,)], TP_Y_RULES)
    near(a, f"cmp [ebp+{m('km_tplevel')}],0; je tp_build_lines; call tp_name; mov [esp+{PRESET}],eax")
    add_text(a, TXT_TP_LEVEL, [(PRESET,)], CH_Y_HEAD)
    near(a, "tp_build_lines:; call ch_lines",
         f"cmp {phase},{TP_RESULT}; jne tp_build_title; mov [ebp+{m('km_chpics', 4)}],0",           # (nobody's driver)
         f"tp_build_title:; mov eax,{TXT_CH_TITLE}; call tune_title; cmp {phase},{TP_FIRST}; jne tp_build_keys; push {TOUR_CH_SEED}; call tour_open; jae tp_build_keys; mov eax,{TXT_CHU_WHY0 + 3}; call ch_news_add", "tp_build_keys:; call hot_hint",
         f"call tp_first; mov {SEL},eax; add esp,{FRAME}; popad; ret 4")
    # eax = the item selected when the page opens: "Weiter", or the first offer while the player still has to choose one. Clobbers nothing else.
    near(a, f"tp_first:; mov eax,{CHL_ITEM_NEXT}; call tp_ask; je tp_first_out; mov eax,{TP_ITEM_OFFER0}", "tp_first_out:; ret")
    # "Not equal": the first player starts a round with three offers and has not chosen one yet (km_tpask). Keeps every register.
    near(a, f"tp_ask:; push eax; cmp [ebp+{m('km_tp')}],0; je tp_ask_no; cmp {phase},{TP_FIRST}; jne tp_ask_no; call ch_mode; test eax,eax; je tp_ask_no; cmp [ebp+{m('km_tpask')}],0; pop eax; ret", "tp_ask_no:; cmp eax,eax; pop eax; ret")

    # eax = the first thing to choose: the preset (the offer chosen), the driver, "Weiter". Clobbers ecx, edx.
    near(a, f"tp_below:; cmp {phase},{TP_FIRST}; jne tp_below_driver; call ch_mode; test eax,eax; je tp_below_preset; call ch_offer_cur", f"tp_below_preset:; add eax,{TP_ITEM_OFFER0}; ret", f"tp_below_driver:; mov eax,{CHL_ITEM_DRIVER}; cmp {phase},{TP_SECOND}; je tp_below_out; mov eax,{CHL_ITEM_NEXT}", "tp_below_out:; ret")


def emit_two_input(a):
    m = lambda name, off=0: at(a, name, off)
    prev = f"[ebp+{at(a, CHL_PREV)}]"
    phase = f"[ebp+{m('km_tpphase')}]"
    # The input of the page (ecx = menu, [esp+4] = the frame time). CHL_PREV: the item before this frame's move.
    ins(a, "tp_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base")
    nav_keys(a, "tp_update")
    ins(a, f"mov eax,{SEL}; mov {prev},eax; push [esp+20]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov(a, "ebx", GP_POINTER)
    a.call("hot_show")
    ins(a, f"mov [ebp+{m('km_tabkey')}],0")                       # Q, E: no tabs here
    t_lea(a, "eax", STR_MENU_BACK)
    # up and down by the places of the items (grid_target), round at the ends: onto the offers the one chosen, onto the row of buttons "Weiter"
    near(a, f"call tune_pressed; je ch_update_back; mov ecx,1; test edi,1; jne tp_update_down; dec ecx; test edi,2; je tp_update_side",
         f"tp_update_down:; cmp {prev},{TP_ITEM_OFFER0 + CH_N_OFFERS}; jae tp_update_lost; push ecx; mov [ebp+{m('km_gx')}],0; mov eax,{prev}; call grid_target; pop ecx",
         f"cmp eax,{TP_ITEM_OFFER0}; jb tp_update_down_button", "tp_update_lost:; call tp_below; jmp tp_update_to",
         f"tp_update_down_button:; test ecx,ecx; je tp_update_to; cmp eax,{CHL_ITEM_SEED}; jb tp_update_to; cmp eax,{CHL_ITEM_NEXT}; ja tp_update_to; mov eax,{CHL_ITEM_NEXT}; jmp tp_update_to",
         # left and right between the buttons
         f"tp_update_side:; cmp {prev},{TP_ITEM_RULES}; je tp_update_button; cmp {prev},{CHL_ITEM_BACK}; ja tp_update_way_done", "tp_update_button:")
    button_way(a, "tp_update", CHL_ITEM_SEED, "tp_update_to")
    a.label("tp_update_way_done")
    # what the item selected takes itself: the driver, the offers or the row of the preset. The round keeps it.
    near(a, f"mov eax,{SEL}; cmp eax,{TP_ITEM_OFFER0 + CH_N_OFFERS}; jae tp_update_select; mov edx,1; cmp eax,{CHL_ITEM_DRIVER}; je tp_update_row; cmp eax,{TP_ITEM_OFFER0}; jb tp_update_select",
         "call ch_mode; mov edx,0; test eax,eax; je tp_update_row; call ch_offer_input; jmp tp_update_took", "tp_update_row:; mov eax,edx; call ch_row_input", "tp_update_took:; je tp_update_select; call tp_keep",
         f"mov eax,{SEL}", "tp_update_show:; push eax")
    open_page(a, PAGE_TP)
    ins(a, "pop eax", f"tp_update_to:; mov {SEL},eax", "tp_update_out:; jmp. tune_out", "tp_update_select:")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, f"call tune_pressed; jne tp_update_out; mov eax,{SEL}",
         # Enter on the driver: "Weiter" (past "Regeln"); on the row of the preset (no offers): as "down"
         f"cmp eax,{CHL_ITEM_DRIVER}; jne tp_update_nodriver; call ch_tab_key; jne tp_update_out; mov eax,{CHL_ITEM_NEXT}; jmp tp_update_to", "tp_update_nodriver:",
         f"cmp eax,{TP_ITEM_OFFER0}; jne tp_update_nodrv; call ch_mode; test eax,eax; jne tp_update_out; call ch_tab_key; jne tp_update_out", f"mov eax,{SEL}; mov {prev},eax; mov ecx,1; jmp tp_update_down", "tp_update_nodrv:", *(f"cmp eax,{item}; je {to}" for item, to in (
            (CHL_ITEM_SEED, "chl_update_seed"), (CHL_ITEM_DELETE, "tp_update_new"), (CHL_ITEM_NEXT, "tp_update_go"), (CHL_ITEM_BACK, "ch_update_back"), (TP_ITEM_RULES, "tp_update_rules"))),
         "jmp tp_update_out",
         # "Neue Strecke" before anybody has driven, or "Aufgeben" of the second player
         f"tp_update_new:; cmp {phase},{TP_FIRST}; jne tp_update_giveup; call tp_new; call play_toggle; mov eax,{SEL}; jmp tp_update_show",
         f"tp_update_giveup:; call tp_return; call play_toggle; mov eax,{CHL_ITEM_NEXT}; jmp tp_update_show", "tp_update_rules:")
    open_page(a, PAGE_TR)
    near(a, "jmp tp_update_out", f"tp_update_go:; cmp {phase},{TP_RESULT}; jne tp_update_race; call tp_new; call play_toggle; call tp_first; jmp tp_update_show",
         f"tp_update_race:; call tp_ask; je tp_update_start; call pick_sound; call tp_first; jmp tp_update_to", f"tp_update_start:; call tp_clock; mov eax,{PAGE_TP}; call ch_start; jmp. tune_out")

    # "Herausforderung" with 2 players (from mode_update, with the registers of a page's input pushed).
    ins(a, "tp_open:; call tp_enter")
    open_page(a, PAGE_TP)
    ins(a, f"call tp_below; mov {SEL},eax; jmp. tune_out")
    # A seed typed on the name page (from seed_update; eax = the seed): a round on it.
    ins(a, "tp_seed:; call tp_round")
    open_page(a, PAGE_TP)
    ins(a, "jmp. tune_out")
