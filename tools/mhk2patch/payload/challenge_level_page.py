"""The tab "Level" of the challenges: its page (lv_build) and the input there (lv_update). The data: challenge_levels.

Three lists in one place, the 48 levels, the 24 of the month and those of the month before (km_lvlist), CHL_ROWS rows at a time (challenge_rows). The rows,
the four buttons, the tabs and the driver have the item numbers of the page of the saved challenges (CHL_ITEM_*). Then come the choice of the list,
the pager (for the mouse; the keys have left and right on a row) and, for a level of a month, the three offers of its seed.
"""
from ..consts import *
from .challenge_levels import near
from .challenge_list_keys import SEL, list_input
from .challenge_rows import FRAME, NUM, PRESET, REC, R_NUM, R_PRESET, R_TAG, R_TIME, R_TRACK, TRACK, add_text
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_level_page(a):
    m = lambda name, off=0: at(a, name, off)
    cnt = lambda k: f"[ebp+{m('km_lvcnt', 4 * k)}]"
    # The page (ecx = menu). The selection is on "Weiter" (lv_next); whoever opens it may choose another item.
    ins(a, "lv_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    ins(a, f"sub esp,{FRAME}; xor edi,edi")
    # the rows: the number, the one selected in green, a locked one grey; the track; a level's preset (one of a month has three offers)
    near(a, f"lv_build_row:; call ch_row_at; mov [esp+{REC}],edx; mov eax,[ebp+{m('km_lvlist')}]; mov ecx,[ebp+eax*4+{m('km_lvtop')}]; add ecx,edi; mov [esp+{NUM}],ecx; lea eax,[ecx+1]; mov [edx+{R_NUM}],eax",
         f"mov byte [edx+{R_PRESET}],0; mov byte [edx+{R_TIME}],0; call lv_cur; cmp eax,ecx; lea eax,[ebp+{m('lv_tag_on')}]; je lv_build_row_tag; xor eax,eax",
         f"cmp [ebp+{m('km_lvlist')}],0; jne lv_build_row_tag; test byte [ebp+ecx+{m('km_lvmed')}],{LV_LOCKED}; je lv_build_row_tag; lea eax,[ebp+{m('lv_tag_grey')}]",
         f"lv_build_row_tag:; mov [edx+{R_TAG}],eax; mov eax,ecx; call lv_key; mov [esp+{PRESET}],edx; xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx; dec eax; mov edx,[esp+{REC}]; mov [edx+{R_TRACK}],eax",
         f"cmp [ebp+{m('km_lvlist')}],0; jne lv_build_medals; mov eax,[esp+{PRESET}]; add edx,{R_PRESET}; call tune_preset_name",
         # a level's best time in its medal's colour, "Gesperrt" or nothing
         f"mov ecx,[esp+{NUM}]; movzx eax,byte [ebp+ecx+{m('km_lvmed')}]; cmp eax,{LV_LOCKED}; je lv_build_locked; cmp [ebp+ecx*4+{m('km_lvbest')}],0; je lv_build_row_next",
         f"call lv_tag; mov ecx,[esp+{NUM}]; push [ebp+ecx*4+{m('km_lvbest')}]; mov ecx,eax; pop eax; call ch_row_time; jmp lv_build_row_next",
         f"lv_build_locked:; mov eax,[esp+{REC}]; add eax,{R_TIME}; push {TXT_LV_LOCKED}; push eax; call tune_printf; add esp,8; jmp lv_build_row_next",
         # the medals of a month's one, one letter per offer: the text TXT_LV_MEDALS
         f"lv_build_medals:; mov ecx,[esp+{NUM}]; lea ecx,[ecx+ecx*2]; mov [esp+{NUM}],ecx")
    for n, k in enumerate(reversed(range(CH_N_OFFERS))):
        ins(a, f"mov ecx,[esp+{NUM + 12 * n}]; movzx eax,byte [ebp+ecx+{m('km_lvmed', k)}]; and eax,3; lea ecx,[ebp+eax*4+{m('lv_letters')}]; call lv_tag; push edx; push ecx; push eax")
    ins(a, f"mov eax,[esp+{REC + 12 * CH_N_OFFERS}]; add eax,{R_TIME}; push {TXT_LV_MEDALS}; push eax; call tune_printf; add esp,{4 * (3 * CH_N_OFFERS + 2)}")
    near(a, f"lv_build_row_next:; inc edi; cmp edi,{CHL_ROWS}; jb lv_build_row; mov eax,{TXT_LV_ROW}; call ch_rows")
    # the four buttons, in the places they have on the other tabs. A locked level has no "Speichern" (why it is locked stands there) and no "Weiter".
    near(a, f"mov eax,{TXT_CHL_SEED}; mov edx,{CH_Y_BOTTOM}; call tune_button; mov eax,{f32(CH_X_BOTTOM[0])}; call st_last_x",
         f"mov edx,{LV_Y_WHY}; mov eax,{TXT_LV_WHY}; cmp [ebp+{m('km_lvlock')}],0; jne lv_build_nosave; mov edx,{CH_Y_BOTTOM}; mov eax,{TXT_CH_SAVED}; cmp [ebp+{m(CH_SAVED)}],0; jge lv_build_nosave",
         f"mov eax,{TXT_CH_SAVE}; call tune_button; jmp lv_build_next", "lv_build_nosave:; call tune_label",
         f"lv_build_next:; mov eax,{f32(CH_X_BOTTOM[1])}; call st_last_x; mov edx,{CH_Y_BOTTOM}; cmp [ebp+{m('km_lvlock')}],0; jne lv_build_nonext; mov eax,{TXT_NEXT}; call tune_button; jmp lv_build_back",
         f"lv_build_nonext:; mov eax,{TXT_LV_LOCKED_BUTTON}; call tune_label", f"lv_build_back:; mov eax,{f32(CH_X_BOTTOM[2])}; call st_last_x",
         f"mov eax,{TXT_BACK}; mov edx,{CH_Y_BACK}; call tune_button; mov eax,{CH_TAB_LEVEL}; call ch_tabs",
         f"mov edx,{CH_Y_DRIVER}; mov eax,1; call ch_row_add")
    # the choice of the list, the pager
    near(a, f"cmp [ebp+{m('km_lvlist')}],0; jne lv_build_month")
    add_text(a, TXT_LV_LIST, [], CH_Y_HEAD, 3, LV_X_LIST)
    near(a, "jmp lv_build_pager", f"lv_build_month:; mov eax,[ebp+{m('km_lvmonth')}]; xor edx,edx; mov ecx,12; div ecx; inc edx; mov [esp+{NUM}],edx; mov [esp+{TRACK}],eax")
    add_text(a, TXT_LV_LIST_MONTH, [(NUM,), (TRACK,)], CH_Y_HEAD, 3, LV_X_LIST)
    near(a, f"lv_build_pager:; call lv_total; mov ecx,eax; mov eax,[ebp+{m('km_lvlist')}]; mov eax,[ebp+eax*4+{m('km_lvtop')}]; call ch_pager")
    # the offers of a level of a month, the preset of the others
    near(a, f"cmp [ebp+{m('km_lvlist')}],0; je lv_build_preset; call ch_offer_row; jmp lv_build_status", f"lv_build_preset:; xor eax,eax; mov edx,{CH_Y_PRESET}; call ch_row_label", "lv_build_status:")
    # in the middle of the head: how many medals of each kind; until when the list of a month stays: the end of the month now, for the month
    # before too
    near(a, f"cmp [ebp+{m('km_lvlist')}],0; jne lv_build_until")
    add_text(a, TXT_LV_STATUS, [cnt(3), cnt(2), cnt(1)], CH_Y_STATUS)
    near(a, f"jmp lv_build_lines", f"lv_build_until:; mov eax,[ebp+{m('km_lvmonth')}]; cmp [ebp+{m('km_lvlist')}],2; jne lv_build_until_this; inc eax", f"lv_build_until_this:; xor edx,edx; mov ecx,12; div ecx; inc edx; mov [esp+{NUM}],edx")
    add_text(a, TXT_LV_STATUS_MONTH, [f"[ebp+{m('km_lvlast')}]", (NUM,)], CH_Y_STATUS)
    # the lines of the challenge drawn, the columns of the rows
    near(a, f"lv_build_lines:; call ch_lines; call ch_row_cells; mov eax,{TXT_CH_TITLE}; call tune_title; mov eax,{PAGE_LV}; call tab_place; call hot_hint",
         f"call lv_next; mov {SEL},eax; add esp,{FRAME}; popad; ret 4")

    # eax = a medal (lv_medal; other bits: none): eax -> its opening colour tag, edx -> the closing one. Every colour closes, a grey
    # one too. Clobbers nothing else.
    near(a, f"lv_tag:; lea edx,[ebp+{m('ch_tag_close')}]", *(f"cmp eax,{3 - k}; jne lv_tag_no{k}; lea eax,[ebp+{m('ch_tag%d' % k)}]; ret; lv_tag_no{k}:" for k in range(3)),
         f"lea eax,[ebp+{m('lv_tag_grey')}]; ret")
    # eax = "Weiter", or "Zurück" while the level is locked. Clobbers nothing else.
    near(a, f"lv_next:; mov eax,{CHL_ITEM_NEXT}; cmp [ebp+{m('km_lvlock')}],0; je lv_next_out; mov eax,{CHL_ITEM_BACK}", "lv_next_out:; ret")
    # eax = the item of the row selected. Clobbers ecx.
    ins(a, f"lv_row:; mov ecx,[ebp+{m('km_lvlist')}]; mov eax,[ebp+ecx*4+{m('km_lvsel')}]; sub eax,[ebp+ecx*4+{m('km_lvtop')}]; ret")
    # What list_input asks for. Clobbers ecx, edx. The ways of the page from top to bottom: the offer chosen (of a level of a month), the driver, the
    # choice of the list, the rows, the buttons.
    near(a, f"lv_first:; cmp [ebp+{m('km_lvlist')}],0; jne lv_offer; mov eax,{CHL_ITEM_DRIVER}; ret", f"lv_offer:; call ch_offer_cur; add eax,{LV_ITEM_OFFER0}; ret",
         f"lv_over:; cmp [ebp+{m('km_lvlist')}],0; jne lv_offer; mov eax,{CHL_ITEM_TAB0 + CH_TAB_LEVEL}; ret", f"lv_under:; lv_head:; mov eax,{LV_ITEM_LIST}; ret", f"lv_lift:; mov eax,{CHL_ITEM_DRIVER}; ret", "lv_above:; jmp lv_row")


def emit_level_input(a):
    m = lambda name, off=0: at(a, name, off)
    list_input(a, "lv", PAGE_LV, CH_TAB_LEVEL)
    near(a, f"lv_update_save:; call sel_keep; call ch_save; call play_toggle; mov eax,{CHL_ITEM_DELETE}; jmp lv_update_show",
         # the choice of the list: the levels, this month, the month before (edx = -1, 1); it stops at both ends
         f"lv_update_list:; mov eax,[ebp+{m('km_lvlist')}]; add eax,edx; cmp eax,{LV_LISTS}; jae lv_update_out; push eax; call play_toggle; pop eax",
         f"mov [ebp+{m('km_lvlist')}],eax; mov [ebp+{m('km_lvhad')}],0; call lv_enter; mov eax,{LV_ITEM_LIST}; jmp lv_update_show",
         # Enter on a row: "Weiter", for a level of a month its offers first
         f"lv_update_enter:; call lv_next; cmp [ebp+{m('km_lvlist')}],0; je lv_update_to; call lv_offer; jmp lv_update_to",
         f"lv_update_go:; cmp [ebp+{m('km_lvlock')}],0; jne lv_update_out; mov [ebp+{m('km_chpage')}],{PAGE_LV}; call lv_cur; movzx eax,byte [ebp+eax+{m('km_lvmed')}]; and eax,3; mov [ebp+{m('km_lvhad')}],eax; mov ecx,esi")
    a.call(START_RACE)
    ins(a, "jmp. tune_out")

    # The tab "Level" chosen (from ch_tab_go, with the registers of a page's input pushed).
    ins(a, "lv_tab:; call lv_enter")
    ch_page(a, PAGE_LV)
    ch_select(a, CHL_ITEM_TAB0 + CH_TAB_LEVEL)
    ins(a, "call ch_keep; jmp. tune_out")
