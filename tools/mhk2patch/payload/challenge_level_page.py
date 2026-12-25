"""The tab "Level" of the challenges: its page (lv_build) and the input there (lv_update). The data: challenge_levels.

Two lists in one place, the 50 levels and the 30 stretches of the month (km_lvlist), CHL_ROWS rows at a time. The rows, the four
buttons, the tabs and the driver have the item numbers of the page of the saved challenges (CHL_ITEM_*). Then come the choice of the list,
the pager (for the mouse; the keys have left and right on a row) and, for a stretch of the month, the three offers of its seed.
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins

SEL = "[esi+0x148]"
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


def row_y(a):                                    # eax = the y of row edi
    ins(a, f"imul eax,edi,{LV_Y_ROW_STEP}; add eax,{LV_Y_ROW0}")


def emit_level_page(a):
    m = lambda name, off=0: at(a, name, off)
    cnt = lambda k: f"[ebp+{m('km_lvcnt', 4 * k)}]"
    # The page (ecx = menu). The selection is on "Weiter" (lv_next); whoever opens it may choose another item.
    ins(a, "lv_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    ins(a, f"sub esp,{FRAME}; xor edi,edi")
    # the rows: "Level 12: Winter, 250 cc", a locked one grey; "Strecke 5: Winter" for a stretch of the month
    near(a, f"lv_build_row:; mov eax,[ebp+{m('km_lvlist')}]; mov eax,[ebp+eax*4+{m('km_lvtop')}]; add eax,edi; mov [esp+{NUM}],eax; inc [esp+{NUM}]; call lv_key; mov [esp+{PRESET}],edx",
         f"xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx; add eax,{TXT_TRACK0 - 1}; lea edx,[esp+{STR}]; call ch_text; mov [esp+{TRACK}],eax",
         # (the game's "Winter " ends with a space)
         "lv_build_row_end:; inc eax; cmp byte [eax],0; jne lv_build_row_end; cmp byte [eax-1],32; jne lv_build_row_name; mov byte [eax-1],0", "lv_build_row_name:",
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
         f"mov edx,{LV_Y_DRIVER[0]}; cmp [ebp+{m('km_lvlist')}],0; je lv_build_driver; mov edx,{LV_Y_DRIVER[1]}", "lv_build_driver:; mov eax,1; call ch_row_add")
    # the choice of the list, the pager
    near(a, f"cmp [ebp+{m('km_lvlist')}],0; jne lv_build_month")
    add_text(a, TXT_LV_LIST, [], LV_Y_HEAD, 3, LV_X_LIST)
    near(a, "jmp lv_build_pager", f"lv_build_month:; mov eax,[ebp+{m('km_lvmonth')}]; xor edx,edx; mov ecx,12; div ecx; inc edx; mov [esp+{NUM}],edx; mov [esp+{TRACK}],eax")
    add_text(a, TXT_LV_LIST_MONTH, [(NUM,), (TRACK,)], LV_Y_HEAD, 3, LV_X_LIST)
    near(a, f"lv_build_pager:; call lv_count; mov [esp+{PRESET}],eax; mov eax,[ebp+{m('km_lvlist')}]; mov eax,[ebp+eax*4+{m('km_lvtop')}]; inc eax; mov [esp+{NUM}],eax; add eax,{CHL_ROWS - 1}; mov [esp+{TRACK}],eax")
    add_text(a, TXT_LV_PAGER, [(NUM,), (TRACK,), (PRESET,)], LV_Y_HEAD, 3, LV_X_PAGER)
    # the offers of a stretch of the month
    near(a, f"cmp [ebp+{m('km_lvlist')}],0; je lv_build_status; mov eax,[ebp+{m(CH_SEED0)}]; mov ecx,[ebp+{m(CH_PRESET)}]; mov edx,{LV_Y_OFFERS}; call ch_offer_row",
         f"mov eax,[esi+0x138]; mov [eax-{CH_N_OFFERS * MENU_ITEM_SIZE - 0x24}],{f32(-LV_X_OFFERS)}; mov [eax-{MENU_ITEM_SIZE - 0x24}],{f32(LV_X_OFFERS)}", "lv_build_status:")
    # how far the player is, how many medals of each kind; until when the month runs
    near(a, f"cmp [ebp+{m('km_lvlist')}],0; jne lv_build_until; mov eax,[ebp+{m('km_lvnext')}]; inc eax; cmp {cnt(0)},{LV_LEVELS}; jb lv_build_far; mov eax,{LV_LEVELS}", f"lv_build_far:; mov [esp+{NUM}],eax")
    add_text(a, TXT_LV_STATUS, [(NUM,), LV_LEVELS, cnt(3), cnt(2), cnt(1)], LV_Y_STATUS)
    near(a, f"jmp lv_build_lines", f"lv_build_until:; mov eax,[ebp+{m('km_lvmonth')}]; xor edx,edx; mov ecx,12; div ecx; inc edx; mov [esp+{NUM}],edx")
    add_text(a, TXT_LV_STATUS_MONTH, [f"[ebp+{m('km_lvlast')}]", (NUM,), cnt(3), cnt(2), cnt(1)], LV_Y_STATUS)
    # the lines of the challenge drawn; its seed stands beside the driver, as on Gespeicherte the place in the list
    near(a, "lv_build_lines:")
    push_seed(a)
    ins(a, f"pop eax; pop edx; mov [esp+{NUM}],eax; mov [esp+{TRACK}],edx; mov edx,{LV_Y_DRIVER[0] + 4}; cmp [ebp+{m('km_lvlist')}],0; je lv_build_seed; mov edx,{LV_Y_DRIVER[1] + 4}; lv_build_seed:; mov [esp+48],edx")
    add_text(a, TXT_LV_SEED, [(NUM,), (TRACK,)], "[esp+48]", None, CHL_X_COUNT)
    ins(a, f"mov [ebp+{m('km_chrows')}],2; mov eax,{LV_LINES_DY[0]}; cmp [ebp+{m('km_lvlist')}],0; je lv_build_values; mov eax,{LV_LINES_DY[1]}; lv_build_values:; mov [ebp+{m(CH_LINES_DY)}],eax; call ch_lines; mov [ebp+{m('km_chrows')}],0; mov [ebp+{m(CH_LINES_DY)}],0; xor edi,edi")
    # the second column: a level's best time in its medal's colour, "Gesperrt" or nothing; a stretch's medals, one letter per offer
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
    # eax = what is below the rows: the offer chosen, the driver for a level. Clobbers ecx, edx.
    near(a, f"lv_below:; mov eax,{CHL_ITEM_DRIVER}; cmp [ebp+{m('km_lvlist')}],0; je lv_below_out; call ch_offer_cur; add eax,{LV_ITEM_OFFER0}", "lv_below_out:; ret")


def emit_level_input(a):
    m = lambda name, off=0: at(a, name, off)
    prev = f"[ebp+{at(a, CHL_PREV)}]"
    # The input of the page (ecx = menu, [esp+4] = the frame time). CHL_PREV: the item before this frame's move.
    ins(a, "lv_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base; call ch_after_go; jne. lv_update_go")
    nav_keys(a, "lv_update")
    ins(a, f"mov eax,{SEL}; mov {prev},eax; push [esp+20]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov(a, "ebx", GP_POINTER)
    a.call("hot_show")
    tab_side(a, "lv_update", CHL_ITEM_TAB0, CH_TAB_LEVEL)
    t_lea(a, "eax", STR_MENU_BACK)
    near(a, "call tune_pressed; je ch_update_back")
    ins(a, f"cmp {prev},{CHL_ITEM_BACK}; ja. lv_update_way_done")
    button_way(a, "lv_update", CHL_ITEM_SEED, "lv_update_ways")
    a.label("lv_update_way_done")
    # down
    near(a, f"mov eax,{prev}; test edi,1; je lv_update_notdown; cmp eax,{CHL_ROWS}; jb lv_update_row_down; cmp eax,{CHL_ITEM_TAB0}; jb lv_update_moved",
         f"cmp eax,{CHL_ITEM_DRIVER}; jb lv_update_to_list; je lv_update_to_next; cmp eax,{LV_ITEM_OFFER0}; jae lv_update_to_driver", "lv_update_to_row:; call lv_row; jmp lv_update_to",
         f"lv_update_to_list:; mov eax,{LV_ITEM_LIST}; jmp lv_update_to", "lv_update_to_next:; call lv_next; jmp lv_update_to", f"lv_update_to_driver:; mov eax,{CHL_ITEM_DRIVER}; jmp lv_update_to",
         "lv_update_row_down:; call lv_cur; mov edx,eax; inc edx; call lv_count; cmp edx,eax; jae lv_update_to_below; mov eax,edx; jmp lv_update_goto", "lv_update_to_below:; call lv_below; jmp lv_update_to",
         # up
         f"lv_update_notdown:; test edi,2; je lv_update_sides; cmp eax,{CHL_ROWS}; jb lv_update_row_up; cmp eax,{CHL_ITEM_TAB0}; jb lv_update_moved; cmp eax,{CHL_ITEM_DRIVER}; jae lv_update_up_low; mov eax,{CHL_ITEM_BACK}; jmp lv_update_to",
         f"lv_update_up_low:; je lv_update_up_driver; cmp eax,{LV_ITEM_OFFER0}; jae lv_update_to_row; mov eax,{CHL_ITEM_TAB0 + CH_TAB_LEVEL}; jmp lv_update_to",
         f"lv_update_up_driver:; cmp [ebp+{m('km_lvlist')}],0; je lv_update_to_row; call lv_below; jmp lv_update_to",
         "lv_update_row_up:; call lv_cur; test eax,eax; je lv_update_to_list; dec eax; jmp lv_update_goto",
         # up or down (ecx) from a button to item eax: another button, up the driver, down the tab
         f"lv_update_ways:; cmp eax,{CHL_ITEM_SEED}; jb lv_update_ways_far; cmp eax,{CHL_ITEM_BACK}; jbe lv_update_to", f"lv_update_ways_far:; test ecx,ecx; je lv_update_to_driver; mov eax,{CHL_ITEM_TAB0 + CH_TAB_LEVEL}; jmp lv_update_to",
         # left and right on a row: four rows on
         f"lv_update_sides:; cmp eax,{CHL_ROWS}; jae lv_update_moved; mov edx,[ebp+{m(NAV_PEND)}]; test edx,edx; je lv_update_moved; mov [ebp+{m(NAV_PEND)}],0; push edx; call pick_sound; pop edx; jmp lv_update_page",
         # the mouse has gone to a row: it is selected
         f"lv_update_moved:; mov eax,{SEL}; cmp eax,{CHL_ROWS}; jae lv_update_input; mov ecx,[ebp+{m('km_lvlist')}]; add eax,[ebp+ecx*4+{m('km_lvtop')}]; cmp eax,[ebp+ecx*4+{m('km_lvsel')}]; jne lv_update_goto",
         # what the item selected takes itself
         f"lv_update_input:; mov eax,{SEL}; cmp eax,{CHL_ITEM_DRIVER}; jb lv_update_select; jne lv_update_nodriver; mov eax,1; call ch_row_input; je lv_update_select; jmp lv_update_again",
         f"lv_update_nodriver:; cmp eax,{LV_ITEM_OFFER0}; jb lv_update_arrow; call ch_offer_input; je lv_update_select", f"lv_update_again:; mov eax,{SEL}; jmp lv_update_show",
         f"lv_update_arrow:; call lv_arrow; test edx,edx; je lv_update_out; push edx; call play_toggle; pop edx; cmp {SEL},{LV_ITEM_LIST}; jne lv_update_page",
         f"xor [ebp+{m('km_lvlist')}],1; mov [ebp+{m('km_lvhad')}],0; call lv_enter; mov eax,{LV_ITEM_LIST}; jmp lv_update_show",
         # edx = -1, 1: four rows back or on, round the list only from its ends
         f"lv_update_page:; call lv_count; mov ecx,eax; call lv_cur; test edx,edx; js lv_update_page_back; add eax,{CHL_ROWS}; cmp eax,ecx; jb lv_update_page_go; sub eax,{CHL_ROWS}; inc eax; cmp eax,ecx; mov eax,0; je lv_update_page_go; lea eax,[ecx-1]; jmp lv_update_page_go",
         f"lv_update_page_back:; sub eax,{CHL_ROWS}; jns lv_update_page_go; add eax,{CHL_ROWS}; mov eax,0; jne lv_update_page_go; lea eax,[ecx-1]",
         f"lv_update_page_go:; call lv_goto; mov eax,{SEL}; cmp eax,{CHL_ROWS}; jae lv_update_show; call lv_row; jmp lv_update_show",
         "lv_update_goto:; call lv_goto; call lv_row",
         # the page anew, item eax selected
         "lv_update_show:; push eax")
    ch_page(a, PAGE_LV)
    ins(a, "pop eax", f"lv_update_to:; mov {SEL},eax", "lv_update_out:; jmp. tune_out", "lv_update_select:")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, f"call tune_pressed; jne lv_update_out; mov eax,{SEL}; cmp eax,{CHL_ROWS}; jb lv_update_enter", *(f"cmp eax,{item}; je {to}" for item, to in (
            (CHL_ITEM_SEED, "chl_update_seed"), (CHL_ITEM_DELETE, "lv_update_save"), (CHL_ITEM_NEXT, "lv_update_go"), (CHL_ITEM_BACK, "ch_update_back"))),
         f"cmp eax,{CHL_ITEM_TAB0 + CH_TAB_LEVEL}; jne lv_update_tab; call ch_tab_key; je lv_update_to_list; mov eax,{SEL}", f"lv_update_tab:; lea ecx,[eax-{CHL_ITEM_TAB0}]; cmp ecx,{CH_TABS}; jb ch_tab_go; jmp lv_update_out",
         # Enter on a row: "Weiter", for a stretch of the month its offers first
         f"lv_update_enter:; cmp [ebp+{m('km_lvlist')}],0; jne lv_update_to_below; jmp lv_update_to_next",
         f"lv_update_save:; call sel_keep; call ch_save; call play_toggle; mov eax,{CHL_ITEM_DELETE}; jmp lv_update_show",
         f"lv_update_go:; cmp [ebp+{m('km_lvlock')}],0; jne lv_update_out; mov [ebp+{m('km_chpage')}],{PAGE_LV}; call lv_cur; movzx eax,byte [ebp+eax+{m('km_lvmed')}]; and eax,3; mov [ebp+{m('km_lvhad')}],eax; mov ecx,esi")
    a.call(START_RACE)
    ins(a, "jmp. tune_out")

    # An arrow item of the page (the list, the pager): edx = -1, 1 for left, right or a click on an arrow, else 0. Clobbers eax, ecx.
    a.label("lv_arrow")
    for name, step in ((STR_MENU_LEFT, -1), (STR_MENU_RIGHT, 1)):
        t_lea(a, "eax", name)
        near(a, f"call tune_pressed; mov edx,{step}; je lv_arrow_out")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, "call tune_pressed; jne lv_arrow_none; mov edx,[esi+0x14C]; lea edx,[edx+edx-3]; cmp edx,1; je lv_arrow_click; cmp edx,-1; jne lv_arrow_none",
         "lv_arrow_click:; mov byte [esi+0x19D],1", "lv_arrow_out:; ret", "lv_arrow_none:; xor edx,edx; ret")

    # The tab "Level" chosen (from ch_tab_go, with the registers of a page's input pushed).
    ins(a, "lv_tab:; call lv_enter")
    ch_page(a, PAGE_LV)
    ch_select(a, CHL_ITEM_TAB0 + CH_TAB_LEVEL)
    ins(a, "call ch_keep; jmp. tune_out")
