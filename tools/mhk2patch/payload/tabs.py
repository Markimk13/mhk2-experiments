"""The four tabs behind "Erweitert" (user 2026-12-21): "Tuning" (PAGE_ERW, only in the tuning class), "Gegner"
(PAGE_OPP) "Items" (PAGE_ITEMS) and "Strecke" (PAGE_RESET). Each is a page of its own (sub_build) that gets the same tab row, "Zufall"
and "Standard" (tabs_build). The row of a preset (row 0 "Vorlage", "Pro Fahrer", "Pro Item") steps through
the presets with left and right (tab_step) and opens its table with Enter (tab_enter). While no other row is
selected, the explanation says what the tab's settings do (tab_info, changes.py).
"""
import struct

from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins

SEL, PAGE, ITEMS = "[esi+0x148]", "[esi+0x140]", "[esi+0x134]"
# per tab: its page, the item of the row with the preset, the one of "Alle Vorlagen" ("Strecke" has none), the explanation
TABS = ((PAGE_ERW, 0, ERW_ITEM_LIST, "erw"), (PAGE_OPP, OPP_ITEM_PERCHAR, OPP_ITEM_CHARS, "opp"),
        (PAGE_ITEMS, ITEMS_ITEM_PERITEM, ITEMS_ITEM_LIST, "items"), (PAGE_RESET, None, None, "reset"))
assert len(TABS) == TABS_N == TAB_RANDOM
YES, NO = "cmp eax,eax; ret", "test esp,esp; ret"           # "equal", "not equal" (esp is never 0)


def f32(x):
    return "0x%X" % struct.unpack("<I", struct.pack("<f", x))[0]


# the lists of presets whose changed values a step keeps: prefix, the values (dwords), how many, the preset copied last
KEPT = (("tune", TUNE_VALUES, PRESET_VALUES, TUNE_LAST), ("figl", CHAR_TEMPO_VALUES, CHARS_PRESET_ROWS, FIGL_LAST),
        ("itml", ITEM_CELL_VALUES, len(ITEM_CELLS), ITML_LAST))
ITEM_BLOCKS = ((var_block(0), VAR_BLOCK), (vname_item(0, 0), VNAME_SET), (vname0_item(0, 0), VNAME0_SET))      # ... behind those of "Items": the variants, their names


def step_loop(a, p, own, tour):
    """tab_step's way through one list (model.preset_steps): from entry eax (ecx = 1: behind it) to the next one there is,
    for each step left. The entries in the order of the page with all of them (step_order_..., FFh at both ends); from `own` on
    they are own slots (there from `tour` on). One step goes round at the ends (a list through "Aus"), several at once (km_steps) stop there.
    {s}_last: the way down begins behind the last entry ([esp] as below)."""
    s, order, once = "tab_step_" + p, at(a, "step_order_" + p), f"cmp [ebp+{at(a, 'km_steps')}],0"
    first = f"movzx eax,byte [ebp+{at(a, 'step_order_' + p, 1)}]"
    size = {"tune": len(TUNE_ORDER), "figl": len(FIGL_ORDER), "itml": len(ITML_ORDER)}[p]
    near(a, f"push ecx; mov edx,[esp+4]", f"{s}_loop:; test edx,edx; js {s}_down; test ecx,ecx; jne {s}_up; inc ecx; jmp {s}_kept",
        f"{s}_up:; xor ecx,ecx; lea edi,[ebp+{order}]", f"{s}_up_find:; inc edi; cmp byte [edi],al; jne {s}_up_find; movzx eax,byte [edi+1]",
        f"cmp eax,255; jne. {s}_entry; {once}; je {s}_round; pop ecx; jmp. {s}_done",
        *([f"{s}_round:; {first}; jmp. {s}_entry"] if p == "tune" else          # (off: the first entry is there for the next step on)
          [f"{s}_round:; {first}; cmp [esp],0; je {s}_round_off; call keep_{p}", f"{s}_round_off:; call {p}_choose; jmp. {s}_off"]),
        f"{s}_last:; mov ecx,1; lea edi,[ebp+{order}+{size + 1}]; jmp {s}_down_to",
        f"{s}_down:; dec ecx; jns. {s}_entry; mov ecx,1; lea edi,[ebp+{order}]",
        f"{s}_down_find:; inc edi; cmp byte [edi],al; jne {s}_down_find",
        f"{s}_down_to:; movzx eax,byte [edi-1]; cmp eax,255; " + (f"jne {s}_kept; {once}; je {s}_last; jmp. {s}_off" if p == "tune" else f"je. {s}_off"),
        f"{s}_kept:; cmp [esp],0; jne {s}_loop; lea edi,[eax+1]; cmp [ebp+{at(a, 'km_keep_' + p)}],edi; jne {s}_loop; call keep_back_{p}; jmp {s}_moved",
        f"{s}_entry:; cmp eax,{own}; jb {s}_ptr")
    t_tour(a, tour)
    near(a, f"jb {s}_loop; {s}_ptr:; call {'tune_preset_ptr' if p == 'tune' else p + '_ptr'}; je {s}_loop; cmp [esp],0; je {s}_take; call keep_{p}",
        f"{s}_take:; " + (f"mov [ebx+{TUNE_LAST}],eax; call preset_load" if p == "tune" else f"call {p}_choose"),
        f"{s}_moved:; pop ecx; dec [esp+4]; jne. {s}_next; jmp. {s}_done")


def emit_tabs_page(a):
    """What the four pages share: tab_of, tabs_build, tab_info, tab_go. esi = menu, ebp = tune_T in all of them."""
    # Which tab is the page? "equal" with eax = its number and edx = the item of the first tab. Clobbers ecx.
    # tab_built: the same for the page that is being built (the menu still has the number of the one before).
    ins(a, f"tab_built:; mov ecx,[ebp+{at(a, 'km_tabpage')}]; jmp tab_of_page", f"tab_of:; mov ecx,{PAGE}", "tab_of_page:; xor eax,eax")
    for k, (page, *_) in enumerate(TABS):
        ins(a, *(["inc eax"] if k else []), f"mov edx,{TAB_ITEM0[page]}; cmp ecx,{page}", *(["je tab_of_out"] if k < TABS_N - 1 else []))
    ins(a, "tab_of_out:; ret")

    # Behind the page's own items: the tabs (the page's in orange), "Zufall", "Standardwerte"; what is not open
    # yet, and "Tuning" outside the tuning class, is an empty label. The cursor: the page's tab. Clobbers eax, ecx, edx.
    ins(a, f"tabs_build:; push ebx; push edi; mov [ebp+{at(a, 'km_tabpage')}],ebx; call tab_built; push eax; xor ebx,ebx",
        f"tabs_build_next:; lea eax,[ebx+{TXT_TAB0}]; cmp ebx,[esp]; jne tabs_build_add; add eax,{TXT_TAB_ON0 - TXT_TAB0}",
        f"tabs_build_add:; mov edx,{TAB_Y}; call tune_button; inc ebx; cmp ebx,{TABS_N}; jb tabs_build_next")
    for text_id, x in ((TXT_ERW_RANDOM, -TAB_X_ALL), (TXT_ERW_STD, TAB_X_ALL)):
        ins(a, f"mov eax,{text_id}; mov edx,{TAB_Y_ALL}; call tune_button; mov eax,{f32(x)}; call st_last_x")
    t_mov(a, "eax", GP_POINTER)
    ins(a, f"cmp [eax+16],5; je tabs_build_tune; call tab_built; lea eax,[edx+{TAB_TUNE}]; call tour_hide", "tabs_build_tune:")
    t_tour(a, TOUR_ITEMS)
    ins(a, f"jae tabs_build_items; call tab_built; lea eax,[edx+{TAB_ITEMS}]; call tour_hide", "tabs_build_items:")
    t_tour(a, TOUR_CHARS)
    ins(a, f"jae tabs_build_reset; call tab_built; lea eax,[edx+{TAB_RESET}]; call tour_hide", "tabs_build_reset:")
    ins(a, f"mov eax,[ebp+{at(a, 'km_tabpage')}]; call tab_place; call hot_hint; call tab_built; pop eax; add eax,edx; mov {SEL},eax; pop edi; pop ebx; ret")

    # The page of tab eax, the cursor on its tab. Keeps eax.
    ins(a, f"tab_go:; push eax; cmp eax,{TAB_ITEMS}; mov eax,{PAGE_ITEMS}; je tab_go_set; mov eax,{PAGE_RESET}; ja tab_go_set",
        f"cmp [esp],{TAB_OPP}; mov eax,{PAGE_OPP}; je tab_go_set; mov eax,{PAGE_ERW}",
        "tab_go_set:; push eax; mov ecx,esi")
    a.call(PAGE_SET)
    ins(a, "pop eax; ret")

    # From tune_info: on a tab, a button or the row of a preset that is on the explanation is the tab's text
    # (erw_row_*). "equal" if so. ebx = GameParameters. Clobbers eax, ecx, edx.
    ins(a, f"tab_info:; call tab_of; jne. tab_info_no; push eax; mov eax,{SEL}; call tune_item_row; pop edx; test eax,eax; jle tab_info_show",
        f"cmp eax,{ROW_PERCHAR}; jne tab_info_items; cmp [ebx+{PERCHAR_VALUE}],0; je. tab_info_no; jmp tab_info_show",
        f"tab_info_items:; cmp eax,{ROW_ITEM_PERITEM}; jne. tab_info_no; cmp [ebx+{ITEM_PERITEM_VALUE}],0; je. tab_info_no",
        f"tab_info_show:; push {TXT_ERW_ROW_LABEL}; cmp edx,1; jb tab_info_hint0; je tab_info_on1; cmp edx,{TAB_RESET}; je. tab_info_text; cmp [ebx+{ITEM_PERITEM_VALUE}],0; je. tab_info_text; jmp tab_info_hint2",
        f"tab_info_on1:; cmp [ebx+{PERCHAR_VALUE}],0; je. tab_info_text; jmp tab_info_hint1")
    for k, step in ((2, TOUR_EVERYTHING), (1, TOUR_CHARS_EDIT), (0, TOUR_TUNE_MORE)):      # (as tab_enter)
        a.label("tab_info_hint%d" % k)
        t_tour(a, step)
        ins(a, "jmp tab_info_hint" if k else "tab_info_hint:; jb tab_info_text; mov [esp],%d; test eax,eax; jns tab_info_text; mov [esp],%d" % (TXT_ERW_ROW_HINT, TXT_ERW_ROW_GAP))
    ins(a, f"tab_info_text:; sub esp,{2 * TAB_TEXT_BUF}; cmp edx,{TAB_RESET}; mov eax,edx; mov edx,esp; je tab_info_reset; cmp eax,1; jb tab_info_tune; je tab_info_opp",
        "call erw_row_items; jmp tab_info_set", f"tab_info_reset:; push {TXT_RESET_TAB}; push edx; call tune_printf; add esp,8; jmp tab_info_set", "tab_info_tune:; call erw_row_tune; jmp tab_info_set",
        f"tab_info_opp:; call erw_row_opp", f"tab_info_set:; mov ecx,esp; lea eax,[esp+{TAB_TEXT_BUF}]; push ecx; push [esp+{2 * TAB_TEXT_BUF + 4}]; push eax",
        f"call tune_printf; add esp,12; mov ecx,{PAGE}")
    for page, _, _, name in TABS:
        ins(a, f"mov eax,{TUNE_LIMIT_ITEM[name] + 1}", *([f"cmp ecx,{page}; je tab_info_item"] if name != TABS[-1][3] else []))
    ins(a, f"tab_info_item:; lea edx,[esp+{TAB_TEXT_BUF}]; call item_setstr; add esp,{2 * TAB_TEXT_BUF + 4}; " + YES, "tab_info_no:; " + NO)


def emit_tabs_input(a):
    """The input of the tabs: tab_nav, tab_button, tab_enter, tab_step, tab_list, tab_row. esi = menu, ebp = tune_T."""
    # In place of Menu::Navigate on the four pages (jumped to from grid_nav): up and down by the place of the items
    # (grid_target), on the tab row always to the page's tab; left and right on a button to its neighbour, on a tab the
    # neighbour's page; on a row they stay the value's.
    gx = at(a, "km_gx")
    # Q and E: the tab before, the next one (of those there are, round). The cursor on "Zufall", "Standardwerte" or "Weiter"
    # stays on that button (user, 2026-12-23), on "Weiter" when the new tab does not have it; from elsewhere it goes to the tab.
    # tab_next: ecx = the item of "Weiter" on the page of tab eax. Clobbers nothing else.
    ins(a, *(f"{'tab_next:; ' if not k else ''}mov ecx,{TAB_NEXT[page]}; cmp eax,{k}; je tab_next_out" for k, (page, *_) in enumerate(TABS)), "tab_next_out:; ret")
    ins(a, f"tab_nav:; push edi; mov edi,[ebp+{at(a, 'km_tabkey')}]; test edi,edi; je. tab_nav_keys; mov [ebp+{at(a, 'km_tabkey')}],0; lea edi,[edi+edi-3]; call tab_of",
        # ebx = the button: -1 "Weiter", TAB_RANDOM, TAB_STD, 0 none
        f"push ebx; call tab_next; cmp {SEL},ecx; mov ebx,-1; je tab_nav_next; mov ebx,{SEL}; sub ebx,edx; cmp ebx,{TAB_RANDOM}; je tab_nav_next; cmp ebx,{TAB_STD}; je tab_nav_next; xor ebx,ebx",
        f"tab_nav_next:; add eax,edi; and eax,{TABS_N - 1}; lea ecx,[eax+edx]; imul ecx,ecx,{MENU_ITEM_SIZE}; add ecx,{ITEMS}; cmp [ecx],0; je tab_nav_next",
        "call tab_go; test ebx,ebx; je tab_nav_kept; call tab_of; call tab_next; test ebx,ebx; js tab_nav_keep",
        f"lea eax,[edx+ebx]; imul edx,eax,{MENU_ITEM_SIZE}; add edx,{ITEMS}; cmp [edx],1; jne tab_nav_keep; mov ecx,eax",
        f"tab_nav_keep:; mov {SEL},ecx", "tab_nav_kept:; pop ebx; call pick_sound; jmp. tab_nav_out", "tab_nav_keys:; xor edi,edi")          # edi = the way + 1
    for way, name in ((1, STR_MENU_DOWN), (0, STR_MENU_UP)):
        t_lea(a, "eax", name)
        a.call("tune_pressed")
        ins(a, f"jne tab_nav_no{way}; mov edi,{way + 1}", f"tab_nav_no{way}:")
    ins(a, f"push {SEL}; push [esp+12]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    ins(a, "pop eax; test edi,edi; jne tab_nav_way")
    t_mov(a, "ecx", NAV_PEND)
    ins(a, "test ecx,ecx; je. tab_nav_out")
    t_store(a, NAV_PEND, 0)
    ins(a, "mov [esi+0x150],0x358637BD; mov edi,4; test ecx,ecx; jns tab_nav_way; dec edi",    # (the mouse lets go, as in grid_nav)
        f"tab_nav_way:; test eax,eax; jl tab_nav_out; mov [ebp+{gx}],{f32(-TAB_X_ALL)}; lea ecx,[edi-1]; call grid_target",
        f"push eax; call tab_of; pop ecx; push ecx; sub ecx,edx; cmp edi,3; jae tab_nav_side; cmp ecx,{TABS_N}; jae tab_nav_set; add eax,edx; mov [esp],eax",
        f"tab_nav_set:; pop eax; mov {SEL},eax; jmp tab_nav_out",
        f"tab_nav_side:; pop edx; cmp {SEL},edx; je tab_nav_out; mov {SEL},edx; cmp ecx,{TABS_N}; jae tab_nav_sound; cmp ecx,eax; je tab_nav_sound; mov eax,ecx; call tab_go",
        "tab_nav_sound:; call pick_sound", "tab_nav_out:; pop edi; ret 4")

    # Enter on an item of the four pages that is no row (jumped to from tune_buttons, "equal" = tab_of): a tab, "Zufall"
    # / "Standardwerte" (the question first when values would be lost), "Alle Vorlagen", "Zurück".
    ins(a, f"tab_button:; and [ebp+{at(a, 'km_hotsel')}],0; mov ecx,{SEL}; test ecx,ecx; jl. tune_out; sub ecx,edx; cmp ecx,{TAB_STD + 1}; jb tab_button_ours")
    for k, (page, _, item, _) in enumerate(TABS[:-1]):
        ins(a, f"cmp eax,{k}; jne tab_button_no{k}; cmp {SEL},{item}; je tab_button_list", f"tab_button_no{k}:")
    ins(a, f"cmp eax,{TAB_RESET}; jne. tune_sub_back; cmp {SEL},{RESET_ITEM_VARS}; jne. tune_sub_back")
    open_page(a, PAGE_TV)
    ins(a, "jmp. tune_out", "tab_button_list:; call tab_list; jmp. tune_out",
        f"tab_button_ours:; cmp ecx,{TAB_RANDOM}; jae tab_button_all; cmp ecx,eax; je tab_button_in; mov eax,ecx; call tab_go; call pick_sound; jmp. tune_out",
        f"tab_button_in:; mov eax,{SEL}; mov ecx,1; call grid_target; mov {SEL},eax; call pick_sound; jmp. tune_out",
        # Enter on a row that has no action of its own for it (from tune_select_up): the row below, from the last one "Weiter" (past "Zufall")
        f"tab_row_enter:; call ch_tab_key; jne. tune_out; mov [ebp+{gx}],{f32(-TAB_X_ALL)}; mov eax,{SEL}; mov ecx,1; call grid_target",
        f"imul edx,eax,{MENU_ITEM_SIZE}; add edx,{ITEMS}; cmp [edx],3; je tab_row_next; call tab_of; call tab_next; mov eax,ecx; tab_row_next:; mov {SEL},eax; jmp. tune_out",
        f"tab_button_all:; mov [ebp+{at(a, 'km_tab')}],eax; lea eax,[ecx+{CONF_ERW_RANDOM - TAB_RANDOM}]")
    t_mem(a, "89", 0, CONF_KIND, "mov         dword ptr %s,eax")
    ins(a, "call erw_unsaved; je. erw_conf_yes")               # nothing to lose: at once
    open_page(a, PAGE_CONF)
    ins(a, "jmp. tune_out")

    # The list of presets behind the page's row. Clobbers eax, ecx, edx.
    ins(a, f"tab_list:; mov [ebp+{at(a, 'km_tabedit')}],0; mov [ebp+{at(a, 'km_erw')}],1; mov ecx,{PAGE}; mov eax,{PAGE_TUNING}; cmp ecx,{PAGE_ERW}; je tab_list_go",
        f"mov eax,{PAGE_FIGL}; cmp ecx,{PAGE_OPP}; je tab_list_go; mov eax,{PAGE_ITML}", "tab_list_go:; push eax; mov ecx,esi")
    a.call(PAGE_SET)
    ins(a, "ret")

    # Enter on row eax: on the row of a preset its table, or the list while it is off or its table is not open yet.
    # "equal" if it was such a row. ebx = GameParameters. Clobbers eax, ecx, edx, edi.
    ins(a, "tab_enter:; test eax,eax; je tab_enter_tune",
        f"cmp eax,{ROW_PERCHAR}; je tab_enter_opp; cmp eax,{ROW_ITEM_PERITEM}; je tab_enter_items; " + NO, "tab_enter_tune:")
    t_tour(a, TOUR_TUNE_MORE)
    ins(a, "jb tab_enter_list; call tune_detach")
    for name, value, step, detach, page in (("", None, None, None, PAGE_KART),
                                            ("tab_enter_opp", PERCHAR_VALUE, TOUR_CHARS_EDIT, "figl_detach", PAGE_CHARS),
                                            ("tab_enter_items", ITEM_PERITEM_VALUE, TOUR_EVERYTHING, "itml_detach", PAGE_ITEMD)):
        if name:
            ins(a, f"{name}:; cmp [ebx+{value}],0; je tab_enter_list")
            t_tour(a, step)
            ins(a, f"jb tab_enter_list; call {detach}")
        ins(a, f"mov [ebp+{at(a, 'km_tabedit')}],1")
        open_page(a, page)
        ins(a, YES)
    ins(a, "tab_enter_list:; call tab_list; " + YES)

    # Back from a table that a tab opened (km_tabedit): the tab, the cursor on its row; from tune_sub_back.
    ins(a, f"tab_row:; mov eax,{PAGE}; cmp eax,{PAGE_CHARS}; je tab_row_opp; cmp eax,{PAGE_ITEMD}; je tab_row_items")
    for label, (page, row, _, _) in zip((None, "tab_row_opp", "tab_row_items"), TABS):
        if label:
            a.label(label)
        open_page(a, page)
        select_item(a, row)
        ins(a, "jmp. tune_out")

    # Left / right on the row of a preset (from tune_change): eax = row, edx = the way, km_steps = how often (0: once).
    # Off, then the presets in the order of the page with all of them, the own ones last, round; Bild auf / ab, Pos1 and Ende stop at the ends. The values of "Geändert" are kept
    # when a step leaves them (km_keep_...) and stand right behind the preset they came from, until they are reached again;
    # a step from other changed values replaces them.
    # In the loop: eax = the entry, ecx = 1 behind it (the place of "Geändert"), [esp] = 1: the values are "Geändert"
    # now, +4 the way, +8 the steps left, +12 the switch before (a list).
    ins(a, "tab_step:; push ebx; push edi; mov edi,eax")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"mov ecx,[ebp+{at(a, 'km_steps')}]; test ecx,ecx; jne tab_step_go; inc ecx", "tab_step_go:")
    ins(a, f"cmp edi,{ROW_PERCHAR}; je. tab_step_figl; ja. tab_step_itml", "push eax; push ecx; push edx")
    t_tour(a, TOUR_TUNE_MORE)
    ins(a, "jae tab_step_tune_next; add esp,12; call tab_list; jmp. tab_step_out",
        f"tab_step_tune_next:; call tune_match; xor ecx,ecx; test eax,eax; jns tab_step_tune_from; inc ecx; mov eax,[ebx+{TUNE_LAST}]",
        f"cmp eax,{PRESETS_ALL}; jb tab_step_tune_from; mov eax,{TUNE_PRESET_DEFAULT}", "tab_step_tune_from:")
    step_loop(a, "tune", len(TUNE_PRESETS), TOUR_TUNE_ALL)
    ins(a, "tab_step_tune_off:; pop ecx", "tab_step_tune_done:; add esp,12; jmp. tab_step_refresh")
    for p, preset, switch, on, step, (page, row, _, _) in (
            ("figl", CHARS_PRESET_VALUE, PERCHAR_VALUE, PERCHAR_ON, TOUR_CHARS_EDIT, TABS[1]),
            ("itml", ITEM_PRESET_VALUE, ITEM_PERITEM_VALUE, 1, TOUR_EVERYTHING, TABS[2])):
        s = "tab_step_" + p
        ins(a, f"{s}:; push [ebx+{switch}]; push ecx; push edx",
            f"{s}_next:; mov edx,[esp]; cmp [ebx+{switch}],0; jne {s}_on; test edx,edx; js. {s}_back",
            # on again, with the entry chosen: the page's first one after a step to off, that of the walkthrough, that before "Standardwerte"
            f"mov [ebx+{switch}],{on}; dec [esp+4]; jne {s}_next; jmp. {s}_done",
            # one step back from off: the last entry (the values may be "Geändert" there, after "Standardwerte")
            f"{s}_back:; cmp [ebp+{at(a, 'km_steps')}],0; jne. {s}_done; mov [ebx+{switch}],{on}; xor ecx,ecx; cmp [ebx+{preset}],0; jne {s}_back_from; inc ecx",
            f"{s}_back_from:; push ecx; jmp. {s}_last",
            f"{s}_on:; xor ecx,ecx; mov eax,[ebx+{preset}]; test eax,eax; jne {s}_from; call {p}_base; mov ecx,1", f"{s}_from:")
        step_loop(a, p, LIST_OWN0, step)
        ins(a, f"{s}_off:; pop ecx; mov [ebx+{switch}],0",
            f"{s}_done:; pop edx; pop ecx; pop ecx; cmp ecx,[ebx+{switch}]; je. tab_step_refresh")
        open_page(a, page)                                     # switched on or off: other rows
        select_item(a, row)
        ins(a, "jmp. tab_step_refresh")
    ins(a, f"tab_step_refresh:; mov [ebx+{INFO_SHOWN}],{INFO_NEW}; call tune_refresh; call play_toggle", f"tab_step_out:; mov [ebp+{at(a, 'km_steps')}],0; pop edi; pop ebx; ret")

    # What a step does with "Geändert": keep_<list> stores the values and the preset they came from; keep_back_<list> puts
    # them back. ebx = GameParameters, ebp = tune_T. Keep every register.
    for p, values, n, last in KEPT:
        keep = at(a, "km_keep_" + p)
        base = (f"mov eax,[ebx+{TUNE_LAST}]; cmp eax,{PRESETS_ALL}; jb keep_tune_base; mov eax,{TUNE_PRESET_DEFAULT}; keep_tune_base:"
                if p == "tune" else f"call {p}_base")
        ins(a, f"keep_{p}:; pushad; {base}; inc eax; mov [ebp+{keep}],eax; lea esi,[ebx+{values}]; lea edi,[ebp+{at(a, 'km_keep_' + p, 4)}]; mov ecx,{n}; rep movsd",
            *([f"lea esi,[ebx+{off}]; mov ecx,{size // 4}; rep movsd" for off, size in ITEM_BLOCKS] if p == "itml" else []), "popad; ret",
            f"keep_back_{p}:; pushad; mov eax,[ebp+{keep}]; mov [ebp+{keep}],0; dec eax; mov [ebx+{last}],eax",
            *([f"mov [ebx+{CHARS_PRESET_VALUE if p == 'figl' else ITEM_PRESET_VALUE}],0"] if p != "tune" else []),
            f"lea esi,[ebp+{at(a, 'km_keep_' + p, 4)}]; lea edi,[ebx+{values}]; mov ecx,{n}; rep movsd",
            *([f"lea edi,[ebx+{off}]; mov ecx,{size // 4}; rep movsd" for off, size in ITEM_BLOCKS] if p == "itml" else []), "popad; ret")
