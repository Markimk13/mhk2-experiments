"""The input that the challenge pages with a list have in common (list_input): the tabs Level (lv_update), Täglich (wk_update) and Gespeicherte (chl_update).

One frame: Q / E and the tabs, "menu back", up and down through the page and round it, left and right on a row (the next group of CHL_ROWS, the same
row of it; only they change the group: up on its first row and down on its last one leave the list), the row that the mouse went to, the driver, the pager, then "menu select" on a row and on the tabs. The page from top to bottom: the tabs, the
preset of Gespeicherte, the driver, the head of the list, the rows, the buttons. Each page brings what differs as routines with its prefix p:
  p_cur, p_total    eax = the place selected in the list, its length; both keep the others
  p_goto            selects place eax, shows its group and draws it; keeps every register
  p_row             eax = the item of the row selected; clobbers ecx at most
  p_first, p_over   eax = the item below the tabs, the one above the driver
  p_under, p_lift   eax = the item below the driver, the one above the head of the list
  p_head            eax = the item above the first row
  p_above           eax = the item above the buttons
  p_next            eax = "Weiter", or what stands in for it: below the rows
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins

SEL = "[esi+0x148]"


def list_input(a, p, page, tab):
    """The routine p_update (ecx = menu, [esp+4] = the frame time) up to p_update_button: "menu select" on item eax, one of the four buttons.
    CHL_PREV: the item before this frame's move. The page jumps back to p_update_show (the page anew with item eax selected),
    p_update_to (item eax selected), p_update_enter (a row: its own way on)."""
    prev = f"[ebp+{at(a, CHL_PREV)}]"
    tab_item, saved = CHL_ITEM_TAB0 + tab, page == PAGE_CHL      # (Gespeicherte: the row of the preset between the tabs and the driver)
    # edx = -1, 1: eax = the place in the group before or behind; "equal": there is none. Clobbers ecx.
    ins(a, f"{p}_group:; call {p}_total; mov ecx,eax; call {p}_cur; push eax; call ch_group; pop ecx; cmp eax,ecx; ret", f"{p}_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"call ch_after_go; jne. {p}_update_go")
    nav_keys(a, f"{p}_update")
    ins(a, f"mov eax,{SEL}; mov {prev},eax; push [esp+20]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    a.call("hot_show")
    tab_side(a, f"{p}_update", CHL_ITEM_TAB0, tab)
    t_lea(a, "eax", STR_MENU_BACK)
    near(a, "call tune_pressed; je ch_update_back")
    ins(a, f"cmp {prev},{CHL_ITEM_BACK}; ja. {p}_update_way_done")
    button_way(a, f"{p}_update", CHL_ITEM_SEED, f"{p}_update_ways")
    a.label(f"{p}_update_way_done")
    # down: the tab, the preset, the driver, the head, the rows, the buttons
    to = lambda name: f"call {p}_{name}; jmp {p}_update_to"
    near(a, f"mov eax,{prev}; test edi,1; je {p}_update_notdown; cmp eax,{CHL_ROWS}; jb {p}_update_row_down; cmp eax,{CHL_ITEM_TAB0}; jb {p}_update_moved",
         f"cmp eax,{CHL_ITEM_DRIVER}; jb {p}_update_down_tab; je {p}_update_down_driver", *([f"cmp eax,{CHL_ITEM_PRESET}; je {p}_update_down_preset"] if saved else []), f"{p}_update_to_row:; {to('row')}",
         f"{p}_update_down_tab:; {to('first')}", f"{p}_update_down_driver:; {to('under')}", *([f"{p}_update_down_preset:; mov eax,{CHL_ITEM_DRIVER}; jmp {p}_update_to"] if saved else []),
         f"{p}_update_row_down:; call {p}_cur; mov edx,eax; inc edx; test edx,{CHL_ROWS - 1}; je {p}_update_to_next; call {p}_total; cmp edx,eax; jae {p}_update_to_next; mov eax,edx; jmp {p}_update_goto", f"{p}_update_to_next:; {to('next')}",
         # up: the same way back
         f"{p}_update_notdown:; test edi,2; je {p}_update_sides; cmp eax,{CHL_ROWS}; jb {p}_update_row_up; cmp eax,{CHL_ITEM_TAB0}; jb {p}_update_moved; cmp eax,{CHL_ITEM_DRIVER}; jae {p}_update_up_low; mov eax,{CHL_ITEM_BACK}; jmp {p}_update_to",
         f"{p}_update_up_low:; je {p}_update_up_driver", *([f"cmp eax,{CHL_ITEM_PRESET}; je {p}_update_to_tab"] if saved else []), to("lift"), f"{p}_update_to_tab:; mov eax,{tab_item}; jmp {p}_update_to",
         f"{p}_update_up_driver:; {to('over')}", f"{p}_update_row_up:; call {p}_cur; test eax,{CHL_ROWS - 1}; je {p}_update_to_head; dec eax; jmp {p}_update_goto", f"{p}_update_to_head:; {to('head')}",
         # up or down (ecx) from a button to item eax: another button, up the row, down the tab
         f"{p}_update_ways:; cmp eax,{CHL_ITEM_SEED}; jb {p}_update_ways_far; cmp eax,{CHL_ITEM_BACK}; jbe {p}_update_to",
         f"{p}_update_ways_far:; test ecx,ecx; jne {p}_update_to_tab; {to('above')}",
         # left and right on a row
         f"{p}_update_sides:; cmp eax,{CHL_ROWS}; jae {p}_update_moved; mov edx,[ebp+{at(a, NAV_PEND)}]; test edx,edx; je {p}_update_moved; mov [ebp+{at(a, NAV_PEND)}],0; call {p}_group; je {p}_update_out; push eax; call pick_sound; pop eax; jmp {p}_update_page",
         # the mouse has gone to a row: it is selected
         f"{p}_update_moved:; mov ecx,{SEL}; cmp ecx,{CHL_ROWS}; jae {p}_update_input; call {p}_cur; mov edx,eax; call {p}_row; sub edx,eax; mov eax,{SEL}; add edx,eax; call {p}_cur; cmp edx,eax; mov eax,edx; jne {p}_update_goto",
         # what the item selected takes itself
         f"{p}_update_input:; mov eax,{SEL}; cmp eax,{CHL_ITEM_DRIVER}; jb {p}_update_select; jne {p}_update_nodriver; mov eax,1; call ch_row_input; je {p}_update_select; jmp {p}_update_again",
         f"{p}_update_nodriver:", *([f"cmp eax,{CHL_ITEM_PRESET}; jne {p}_update_nopreset; xor eax,eax; call ch_row_input; je {p}_update_select; jmp {p}_update_again", f"{p}_update_nopreset:"] if saved else []), f"jmp {p}_update_arrow", f"{p}_update_again:; mov eax,{SEL}; jmp {p}_update_show",
         f"{p}_update_arrow:; call ch_arrow; test edx,edx; je {p}_update_out; cmp edx,2; je {p}_update_enter_head", *([f"cmp {SEL},{LV_ITEM_LIST}; je {p}_update_list"] if not saved else []),
         f"call {p}_group; je {p}_update_out; push eax; call play_toggle; pop eax",
         f"{p}_update_page:; call {p}_goto; mov eax,{SEL}; cmp eax,{CHL_ROWS}; jae {p}_update_show; call {p}_row; jmp {p}_update_show",
         f"{p}_update_goto:; call {p}_goto; call {p}_row", f"{p}_update_show:; push eax")
    open_page(a, page)
    ins(a, "pop eax", f"{p}_update_to:; mov {SEL},eax", f"{p}_update_out:; jmp. tune_out", f"{p}_update_select:")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, f"call tune_pressed; jne {p}_update_out; mov eax,{SEL}; cmp eax,{CHL_ROWS}; jb {p}_update_enter; cmp eax,{CHL_ITEM_BACK}; jbe {p}_update_button",
         # Enter on the preset, the driver and the active tab: as "down"
         f"cmp eax,{CHL_ITEM_DRIVER}; jne {p}_update_nodrv; call ch_tab_key; je {p}_update_down_driver; jmp {p}_update_out", f"{p}_update_nodrv:",
         *([f"cmp eax,{CHL_ITEM_PRESET}; jne {p}_update_noprs; call ch_tab_key; je {p}_update_down_preset; jmp {p}_update_out", f"{p}_update_noprs:"] if saved else []),
         f"cmp eax,{tab_item}; jne {p}_update_tab; call ch_tab_key; je {p}_update_down_tab; mov eax,{SEL}", f"{p}_update_tab:; lea ecx,[eax-{CHL_ITEM_TAB0}]; cmp ecx,{CH_TABS}; jb ch_tab_go; jmp {p}_update_out",
         f"{p}_update_enter_head:; call ch_tab_key; jmp {p}_update_to_row",             # Enter on the choice of the list or the pager: its rows
         f"{p}_update_button:; cmp eax,{CHL_ITEM_SEED}; je chl_update_seed; cmp eax,{CHL_ITEM_BACK}; je ch_update_back; cmp eax,{CHL_ITEM_NEXT}; je {p}_update_go")


def emit_list_keys(a):
    # An arrow item of a page (the choice of the list, the pager): edx = -1, 1 for left, right or a click on an arrow, 2 for Enter, else 0. Clobbers eax, ecx.
    a.label("ch_arrow")
    for name, step in ((STR_MENU_LEFT, -1), (STR_MENU_RIGHT, 1)):
        t_lea(a, "eax", name)
        near(a, f"call tune_pressed; mov edx,{step}; je ch_arrow_out")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, "call tune_pressed; jne ch_arrow_none; call ch_click; mov edx,2; je ch_arrow_out; mov edx,[esi+0x14C]; lea edx,[edx+edx-3]; cmp edx,1; je ch_arrow_click; cmp edx,-1; jne ch_arrow_none",
         "ch_arrow_click:; mov byte [esi+0x19D],1", "ch_arrow_out:; ret", "ch_arrow_none:; xor edx,edx; ret")
