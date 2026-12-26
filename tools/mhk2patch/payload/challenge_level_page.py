"""The tab "Level" of the challenges: its page (lv_build) and the input there (lv_update). The data: challenge_levels.

Three lists in one place, the 48 levels, the 24 of the month and those of the month before (km_lvlist), CHL_ROWS rows at a time. The rows, the four
buttons, the tabs and the driver have the item numbers of the page of the saved challenges (CHL_ITEM_*). Then come the choice of the list,
the pager (for the mouse; the keys have left and right on a row) and, for a level of a month, the three offers of its seed.
"""
from ..consts import *
from .challenge_levels import near
from .challenge_list_keys import SEL, list_input
from .common import *
from .items_list import f32
from .ops import at, ins

#   the frame of lv_build: a std::string, then numbers and pointers, the preset's name, the text
STR, NUM, PRESET, TRACK, NAME, TEXT, FRAME = 0, 0x20, 0x24, 0x28, 0x60, 0x80, 0x200


def add_text(a, text_id, args, y, kind=None, x=None):
    """An item with the text `text_id` (an id or a register) of the dwords `args`: a label, with `kind` an item of that kind (1 a button,
    3 an arrow item). `y`: an operand; it may not lie on the stack. Clobbers eax, ecx, edx."""
    for n, arg in enumerate(reversed(args)):
        ins(a, "push [esp+%d]" % (arg[0] + 4 * n) if isinstance(arg, tuple) else f"push {arg}")
    ins(a, f"push {text_id}; lea eax,[esp+{TEXT + 4 * len(args) + 4}]; push eax; call tune_printf; add esp,{4 * len(args) + 8}")
    ins(a, f"push {y}; lea eax,[esp+{TEXT + 4}]; push eax; mov ecx,esi")
    a.call(ADD_LABEL if kind is None else ADD_BUTTON)
    if kind == 3:
        ins(a, "mov [eax],3")
    if x is not None:
        ins(a, f"mov eax,{f32(x)}; call st_last_x")


def emit_pager(a):
    """ch_pager: the pager in the head of a list, "9-12 von 50" (Level, Gespeicherte)."""
    # eax = the first place shown (from 0), ecx = the length of the list; esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    near(a, f"ch_pager:; sub esp,{FRAME}; mov [esp+{PRESET}],ecx; inc eax; mov [esp+{NUM}],eax; add eax,{CHL_ROWS - 1}; cmp eax,ecx; jbe ch_pager_last; mov eax,ecx", f"ch_pager_last:; mov [esp+{TRACK}],eax")
    add_text(a, TXT_LV_PAGER, [(NUM,), (TRACK,), (PRESET,)], CH_Y_HEAD, 3, LV_X_PAGER)
    ins(a, f"add esp,{FRAME}; ret")


def row_y(a):                                    # eax = the y of row edi
    ins(a, f"imul eax,edi,{CH_Y_ROW_STEP}; add eax,{CH_Y_ROW0}")


def emit_level_page(a):
    m = lambda name, off=0: at(a, name, off)
    cnt = lambda k: f"[ebp+{m('km_lvcnt', 4 * k)}]"
    # The page (ecx = menu). The selection is on "Weiter" (lv_next); whoever opens it may choose another item.
    ins(a, "lv_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    ins(a, f"sub esp,{FRAME}; xor edi,edi")
    # the rows: "Level 12: Winter, 250 cc", a locked one grey; "Level 10: Winter" for one of a month
    near(a, f"lv_build_row:; mov eax,[ebp+{m('km_lvlist')}]; mov eax,[ebp+eax*4+{m('km_lvtop')}]; add eax,edi; mov [esp+{NUM}],eax; inc [esp+{NUM}]; call lv_key; mov [esp+{PRESET}],edx",
         f"xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx; add eax,{TXT_TRACK0 - 1}; lea edx,[esp+{STR}]; call ch_text; mov [esp+{TRACK}],eax",
         f"mov eax,[esp+{PRESET}]; lea edx,[esp+{NAME}]; call tune_preset_name; lea eax,[esp+{NAME}]; mov [esp+{PRESET}],eax",
         f"mov ecx,{TXT_LV_ROW_MONTH}; cmp [ebp+{m('km_lvlist')}],0; jne lv_build_row_add; mov ecx,{TXT_LV_ROW}; mov eax,[esp+{NUM}]; test byte [ebp+eax+{m('km_lvmed', -1)}],{LV_LOCKED}; je lv_build_row_add; mov ecx,{TXT_LV_ROW_LOCKED}",
         "lv_build_row_add:; mov [esp+44],ecx; push edi")
    row_y(a)
    ins(a, "pop edi; mov [esp+48],eax")
    add_text(a, "[esp+%d]" % (44 + 12), [(NUM,), (TRACK,), (PRESET,)], "[esp+48]", 1, CHL_X_ROWS)
    ins(a, f"lea ecx,[esp+{STR}]")
    a.call(STR_DTOR)
    near(a, f"inc edi; cmp edi,{CHL_ROWS}; jb lv_build_row")
    # the four buttons, in the places they have on the other tabs. A locked level has no "Speichern" and no "Weiter".
    near(a, f"mov eax,{TXT_CHL_SEED}; mov edx,{CH_Y_BOTTOM}; call tune_button; mov eax,{f32(CH_X_BOTTOM[0])}; call st_last_x",
         f"mov edx,{CH_Y_BOTTOM}; mov eax,{TXT_OPT_EMPTY}; cmp [ebp+{m('km_lvlock')}],0; jne lv_build_nosave; mov eax,{TXT_CH_SAVED}; cmp [ebp+{m(CH_SAVED)}],0; jge lv_build_nosave",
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
    # how far the player is, how many medals of each kind; until when the list of a month stays: the end of the month now, for the
    # month before too
    near(a, f"cmp [ebp+{m('km_lvlist')}],0; jne lv_build_until; mov eax,[ebp+{m('km_lvnext')}]; inc eax; cmp {cnt(0)},{LV_LEVELS}; jb lv_build_far; mov eax,{LV_LEVELS}", f"lv_build_far:; mov [esp+{NUM}],eax")
    add_text(a, TXT_LV_STATUS, [(NUM,), LV_LEVELS, cnt(3), cnt(2), cnt(1)], CH_Y_STATUS)
    near(a, f"jmp lv_build_lines", f"lv_build_until:; mov eax,[ebp+{m('km_lvmonth')}]; cmp [ebp+{m('km_lvlist')}],2; jne lv_build_until_this; inc eax", f"lv_build_until_this:; xor edx,edx; mov ecx,12; div ecx; inc edx; mov [esp+{NUM}],edx")
    add_text(a, TXT_LV_STATUS_MONTH, [f"[ebp+{m('km_lvlast')}]", (NUM,), cnt(3), cnt(2), cnt(1)], CH_Y_STATUS)
    # the lines of the challenge drawn
    ins(a, "lv_build_lines:; call ch_lines; xor edi,edi")
    # the second column: a level's best time in its medal's colour, "Gesperrt" or nothing; the medals of a month's one, one letter per offer
    near(a, f"lv_build_time:; mov eax,[ebp+{m('km_lvlist')}]; mov ecx,[ebp+eax*4+{m('km_lvtop')}]; add ecx,edi; mov [esp+{NUM}],ecx")
    row_y(a)
    near(a, f"mov [esp+48],eax; cmp [ebp+{m('km_lvlist')}],0; jne lv_build_medals; mov ecx,[esp+{NUM}]; movzx eax,byte [ebp+ecx+{m('km_lvmed')}]; cmp eax,{LV_LOCKED}; je lv_build_locked",
         f"cmp [ebp+ecx*4+{m('km_lvbest')}],0; je lv_build_time_next; call lv_tag; mov [esp+{PRESET}],eax; mov [esp+44],edx; mov ecx,[esp+{NUM}]; push [ebp+ecx*4+{m('km_lvbest')}]; lea eax,[esp+{STR + 4}]; push eax; mov ecx,esi")
    a.call(TIME_TEXT)
    ins(a, "mov ecx,eax")
    a.call(STR_CSTR)
    ins(a, f"mov [esp+{TRACK}],eax")
    add_text(a, TXT_CHL_TIME, [(PRESET,), (TRACK,), (44,)], "[esp+48]", None, CHL_X_TIME)
    ins(a, f"lea ecx,[esp+{STR}]")
    a.call(STR_DTOR)
    near(a, "jmp lv_build_time_next", "lv_build_locked:")
    add_text(a, TXT_LV_LOCKED, [], "[esp+48]", None, CHL_X_TIME)
    near(a, "jmp lv_build_time_next", f"lv_build_medals:; mov ecx,[esp+{NUM}]; lea ecx,[ecx+ecx*2]")
    for k in range(CH_N_OFFERS):                 # the medal's letter: the text TXT_LV_MEDAL0 + medal has its colour
        ins(a, f"movzx eax,byte [ebp+ecx+{m('km_lvmed', k)}]; and eax,3; lea eax,[ebp+eax*4+{m('lv_letters')}]; mov [esp+{(PRESET, TRACK, 44)[k]}],eax; movzx eax,byte [ebp+ecx+{m('km_lvmed', k)}]; push ecx; call lv_tag; pop ecx; mov [esp+{52 + 4 * k}],eax")
    ins(a, f"lea eax,[ebp+{m('ch_tag_close')}]; mov [esp+{NAME + 4}],eax")
    close = (NAME + 4,)
    add_text(a, TXT_LV_MEDALS, [(52,), (PRESET,), close, (56,), (TRACK,), close, (60,), (44,), close], "[esp+48]", None, CHL_X_TIME)
    near(a, f"lv_build_time_next:; inc edi; cmp edi,{CHL_ROWS}; jb lv_build_time",
         f"mov eax,{TXT_CH_TITLE}; call tune_title; mov ecx,[esi+0x134]; add ecx,{CHL_ITEM_TAB0 * MENU_ITEM_SIZE}; mov edx,{TAB_X_KEYS[0]}; call tab_keys_label; call hot_hint",
         f"call lv_next; mov {SEL},eax; add esp,{FRAME}; popad; ret 4")

    # eax = a medal (lv_medal; other bits: none): eax -> its opening colour tag, edx -> the closing one. Every colour closes, a grey
    # one too. Clobbers nothing else.
    near(a, f"lv_tag:; lea edx,[ebp+{m('ch_tag_close')}]", *(f"cmp eax,{3 - k}; jne lv_tag_no{k}; lea eax,[ebp+{m('ch_tag%d' % k)}]; ret; lv_tag_no{k}:" for k in range(3)),
         f"lea eax,[ebp+{m('lv_tag_grey')}]; ret")
    # eax = "Weiter", or "Zurück" while the level is locked. Clobbers nothing else.
    near(a, f"lv_next:; mov eax,{CHL_ITEM_NEXT}; cmp [ebp+{m('km_lvlock')}],0; je lv_next_out; mov eax,{CHL_ITEM_BACK}", "lv_next_out:; ret")
    # eax = the item of the row selected. Clobbers ecx.
    ins(a, f"lv_row:; mov ecx,[ebp+{m('km_lvlist')}]; mov eax,[ebp+ecx*4+{m('km_lvsel')}]; sub eax,[ebp+ecx*4+{m('km_lvtop')}]; ret")
    # What list_input asks for. Clobbers ecx, edx. Below the tabs and above the rows: the choice of the list
    ins(a, f"lv_first:; lv_head:; mov eax,{LV_ITEM_LIST}; ret", f"lv_above:; mov eax,{CHL_ITEM_DRIVER}; ret")
    # below the rows the offer chosen, for a level (its preset is a label) the driver; above the driver the offer, for a level the row
    near(a, f"lv_over:; cmp [ebp+{m('km_lvlist')}],0; je lv_row; jmp lv_offer", f"lv_below:; mov eax,{CHL_ITEM_DRIVER}; cmp [ebp+{m('km_lvlist')}],0; je lv_below_out", f"lv_offer:; call ch_offer_cur; add eax,{LV_ITEM_OFFER0}", "lv_below_out:; ret")


def emit_level_input(a):
    m = lambda name, off=0: at(a, name, off)
    list_input(a, "lv", PAGE_LV, CH_TAB_LEVEL)
    near(a, f"lv_update_save:; call sel_keep; call ch_save; call play_toggle; mov eax,{CHL_ITEM_DELETE}; jmp lv_update_show",
         # round the lists: the levels, this month, the month before (edx = -1, 1)
         f"lv_update_list:; mov eax,[ebp+{m('km_lvlist')}]; add eax,edx; jns lv_update_list_up; mov eax,{LV_LISTS - 1}", f"lv_update_list_up:; cmp eax,{LV_LISTS}; jb lv_update_list_go; xor eax,eax",
         f"lv_update_list_go:; mov [ebp+{m('km_lvlist')}],eax; mov [ebp+{m('km_lvhad')}],0; call lv_enter; mov eax,{LV_ITEM_LIST}; jmp lv_update_show",
         # Enter on a row: "Weiter", for a level of a month its offers first
         f"lv_update_enter:; cmp [ebp+{m('km_lvlist')}],0; jne lv_update_to_below; jmp lv_update_down_driver",
         f"lv_update_go:; cmp [ebp+{m('km_lvlock')}],0; jne lv_update_out; mov [ebp+{m('km_chpage')}],{PAGE_LV}; call lv_cur; movzx eax,byte [ebp+eax+{m('km_lvmed')}]; and eax,3; mov [ebp+{m('km_lvhad')}],eax; mov ecx,esi")
    a.call(START_RACE)
    ins(a, "jmp. tune_out")

    # The tab "Level" chosen (from ch_tab_go, with the registers of a page's input pushed).
    ins(a, "lv_tab:; call lv_enter")
    ch_page(a, PAGE_LV)
    ch_select(a, CHL_ITEM_TAB0 + CH_TAB_LEVEL)
    ins(a, "call ch_keep; jmp. tune_out")
