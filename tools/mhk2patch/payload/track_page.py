"""The page "Strecken-Varianten" (34h, 2.0), from the button on the tab "Strecke": for each of the eight tracks the original, a built-in variant
(TRACK_VARIANTS) or a track file of data\\tracks, in a championship. Left and right go round (track_step in track_mod.py, which also knows the
files and their names).
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import ins

SEL = "[esi+0x148]"
LEVELS = 8


def emit_track_page(a):
    # Text edx (128 bytes) of the variant of track eax (0..7), with its markers. ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    near(a, f"tv_text:; push edi; mov edi,edx; mov ecx,[ebx+eax*4+{TRACK_VAR_VALUES}]; cmp ecx,{len(TRACK_VARIANTS)}; jb tv_text_own",
         "sub esp,64; push 40; lea edx,[esp+4]; push edx; push ecx; inc eax; push eax; call track_title; add esp,16; mov ecx,esp",
         f"test eax,eax; mov eax,{TXT_TV_FILE}; jne tv_text_file; mov eax,{TXT_TV_GONE}", "tv_text_file:; push ecx; push eax; push edi; call tune_printf; add esp,76; pop edi; ret",
         f"tv_text_own:; lea eax,[ecx+{TXT_TV_VALUE0}]; push eax; push edi; call tune_printf; add esp,8; pop edi; ret")

    # The page (ecx = menu): the values, "Zufall", "Standardwerte", "Zurück", the explanation, the names (tv_names), the title.
    ins(a, "tv_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    near(a, "call tune_defaults; xor edi,edi",
         f"tv_build_row:; sub esp,128; mov eax,edi; mov edx,esp; call tv_text; mov ecx,esp; imul eax,edi,{TV_Y_STEP}; add eax,{TV_Y0}; push eax; push ecx; mov ecx,esi")
    a.call(ADD_BUTTON)
    near(a, f"mov [eax],3; add esp,128; mov eax,{f32(TV_X_VALUES)}; call st_last_x; inc edi; cmp edi,{LEVELS}; jb tv_build_row")
    for text, x in ((TXT_ERW_RANDOM, -TAB_X_ALL), (TXT_ERW_STD, TAB_X_ALL)):
        ins(a, f"mov eax,{text}; mov edx,{TAB_Y_ALL}; call tune_button; mov eax,{f32(x)}; call st_last_x")
    near(a, f"mov eax,{TXT_BACK}; mov edx,{TUNE_Y_BACK}; call tune_button; mov eax,{TXT_TV_INFO}; mov edx,{TV_Y_INFO}; call tune_label; xor edi,edi",
         f"tv_build_name:; imul edx,edi,{TV_Y_STEP}; add edx,{TV_Y0}; mov eax,{TXT_TUNING_HIDDEN}; call tune_label; mov eax,{f32(TV_X_NAMES)}; call st_last_x; inc edi; cmp edi,{LEVELS}; jb tv_build_name",
         f"mov eax,{TXT_TV_TITLE}; call tune_title; call hot_hint; mov {SEL},0; call tv_names; popad; ret 4")
    assert TV_ITEM_INFO == TV_ITEM_BACK + 1 == TV_ITEM_NAMES - 1

    # The names of the tracks, the selected one's in orange. Clobbers eax, ecx, edx.
    near(a, f"tv_names:; push edi; mov eax,{SEL}; mov [ebx+{INFO_SHOWN}],eax; xor edi,edi",
         f"tv_names_next:; sub esp,256; lea eax,[edi+{TXT_TRACK0}]; mov edx,esp; call ch_text; push eax; mov eax,{TXT_TV_NAME}; cmp edi,{SEL}; jne tv_names_grey; inc eax",
         f"tv_names_grey:; push eax; lea eax,[esp+136]; push eax; call tune_printf; add esp,12; lea eax,[edi+{TV_ITEM_NAMES}]; lea edx,[esp+128]; call item_setstr; add esp,256; inc edi; cmp edi,{LEVELS}; jb tv_names_next; pop edi; ret")

    # The values again, after a change. Clobbers eax, ecx, edx.
    near(a, "tv_refresh:; push edi; xor edi,edi", f"tv_refresh_next:; sub esp,128; mov eax,edi; mov edx,esp; call tv_text; mov eax,edi; mov edx,esp; call item_setstr; add esp,128; inc edi; cmp edi,{LEVELS}; jb tv_refresh_next; pop edi; jmp. play_toggle")

    # A built-in variant at random for track ecx, never the one it has. Keeps ecx.
    near(a, f"tv_draw:; push ecx; push {len(TRACK_VARIANTS) - 1}")
    a.call(RAND_MOD)
    near(a, f"pop ecx; pop ecx; inc eax; add eax,[ebx+ecx*4+{TRACK_VAR_VALUES}]; and eax,{len(TRACK_VARIANTS) - 1}; mov [ebx+ecx*4+{TRACK_VAR_VALUES}],eax; ret")
    assert len(TRACK_VARIANTS) == 8
    # All eight at random or original (ebx = GameParameters; also from the buttons of the tab "Strecke"). Clobber eax, ecx, edx.
    near(a, f"tv_random:; xor ecx,ecx; tv_random_next:; call tv_draw; inc ecx; cmp ecx,{LEVELS}; jb tv_random_next; ret")
    near(a, f"tv_std:; xor ecx,ecx; tv_std_next:; mov [ebx+ecx*4+{TRACK_VAR_VALUES}],0; inc ecx; cmp ecx,{LEVELS}; jb tv_std_next; ret")
    # How many tracks have a variant now -> ecx (0 while the walkthrough has them closed or the save has none). eax = GameParameters. Keeps the others.
    near(a, f"tv_count:; push eax; push edx; xor ecx,ecx; cmp [eax+{TRACK_VAR_MARK}],{TRACK_VAR_MAGIC}; jne tv_count_out; push {TOUR_CHARS}; call tour_open; jb tv_count_out; xor edx,edx",
         f"tv_count_next:; cmp [eax+edx*4+{TRACK_VAR_VALUES}],1; sbb ecx,-1; inc edx; cmp edx,{LEVELS}; jb tv_count_next", "tv_count_out:; pop edx; pop eax; ret")


def emit_track_input(a):
    def key(name, other):
        t_lea(a, "eax", name)
        near(a, f"call tune_pressed; jne {other}")
    # ecx = menu, [esp+4] = the frame time. "Zufall" and "Standardwerte" stand beside each other: edi = where up and down lead from there, else -1
    # (asked before the game's own navigation, as in tab_nav)
    ins(a, "tv_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base; mov edi,-1")
    for name, item, to in ((STR_MENU_DOWN, TV_ITEM_RANDOM, TV_ITEM_BACK), (STR_MENU_UP, TV_ITEM_STD, LEVELS - 1)):
        near(a, f"cmp {SEL},{item}; jne tv_update_not{item}")
        key(name, f"tv_update_not{item}")
        near(a, f"mov edi,{to}; tv_update_not{item}:")
    ins(a, "push [esp+20]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"test edi,edi; js tv_update_way; mov {SEL},edi; tv_update_way:")
    near(a, f"call hot_show; mov eax,{SEL}; cmp eax,[ebx+{INFO_SHOWN}]; je tv_update_named; call tv_names", "tv_update_named:")
    key(STR_MENU_BACK, "tv_update_noback")
    a.jmp("tv_update_back")
    near(a, f"tv_update_noback:; call hot_take; mov ecx,{SEL}; test eax,eax; je tv_update_keys; cmp eax,{HOT_RANDOM}; jne tv_update_hotstd",
         f"cmp ecx,{LEVELS}; jae tv_update_random; call tv_draw; jmp tv_update_show", f"tv_update_hotstd:; cmp ecx,{LEVELS}; jae tv_update_std; mov [ebx+ecx*4+{TRACK_VAR_VALUES}],0; jmp tv_update_show",
         f"tv_update_keys:; cmp ecx,{LEVELS}; jae tv_update_buttons; call ch_arrow; test edx,edx; je tv_update_out; cmp edx,2; je tv_update_enter; mov ecx,{SEL}; push edx; push [ebx+ecx*4+{TRACK_VAR_VALUES}]; inc ecx; push ecx; call track_step",
         f"add esp,12; mov ecx,{SEL}; mov [ebx+ecx*4+{TRACK_VAR_VALUES}],eax", "tv_update_show:; call tv_refresh", "tv_update_out:; jmp. tune_out",
         # Enter on a row: the next one, from the last one "Zurück"
         f"tv_update_enter:; cmp {SEL},{LEVELS - 1}; je tv_update_last; call enter_next; jmp tv_update_out", f"tv_update_last:; call ch_tab_key; jne tv_update_out; mov {SEL},{TV_ITEM_BACK}; jmp tv_update_out",
         f"tv_update_buttons:; cmp ecx,{TV_ITEM_STD}; ja tv_update_select")
    for name in (STR_MENU_LEFT, STR_MENU_RIGHT):
        key(name, f"tv_update_no_{'left' if name == STR_MENU_LEFT else 'right'}")
        near(a, f"jmp tv_update_side; tv_update_no_{'left' if name == STR_MENU_LEFT else 'right'}:")
    near(a, "jmp tv_update_select", f"tv_update_side:; xor {SEL},{TV_ITEM_RANDOM ^ TV_ITEM_STD}; call pick_sound; jmp tv_update_out", "tv_update_select:")
    key(STR_MENU_SELECT, "tv_update_out")
    near(a, f"mov ecx,{SEL}; cmp ecx,{TV_ITEM_BACK}; je tv_update_back; cmp ecx,{TV_ITEM_STD}; je tv_update_std; cmp ecx,{TV_ITEM_RANDOM}; jne tv_update_out",
         "tv_update_random:; call tv_random; jmp tv_update_show", "tv_update_std:; call tv_std; jmp tv_update_show", "tv_update_back:")
    open_page(a, PAGE_RESET)
    select_item(a, RESET_ITEM_VARS)
    ins(a, "jmp. tune_out")
