"""The page of an item's variants (PAGE_VARS, ITEMX_SEL the item): a row per variant with its name in front (a
button: the game's name page, vars_rename), its mark in the HUD (colour and size of the icon, drawn as a picture: pics.py), its
share, how many times it can be used, its strengths and, in each but the first, "Löschen" at the end, "Neue Variante", "Zurück". And the button of an item in the grid (vars_button). Constants: VARS_ in consts/tuning.py; the variants: variants.py.
"""
from ..consts import *
from .common import *
from .items_list import f32
from .ops import at, ins
from .tuning_pages import arrow_row

W0 = 4                                          # an expanded item (VAR_W bytes): the first variant
VARS_INFO_BUF = 512                             # the share's explanation with a name in it


def push_text(a, text, buf):                    # tune_printf(buf, text id) with the arguments pushed before
    ins(a, f"push {text}; lea eax,[{buf}]; push eax; call tune_printf")


def emit_vars_page(a):
    """The page (vars_build), the text of a cell (vars_text), the button of the grid (vars_button)."""
    fv = at(a, "km_vpage")
    # Cell eax (variant * VARS_COLS + column) into the buffer edx (80h bytes). Returns ecx = 0 nothing there, 1 an arrow
    # item, 2 a button (the name, "Löschen"). ebx = GameParameters, ebp = tune_T, km_vpage the variants. Clobbers eax, edx.
    ins(a, "vars_text:; push ebx; push esi; push edi; mov edi,edx; mov byte [edi],0; mov ecx,eax",
        f"shr eax,{VARS_SHIFT}; and ecx,{VARS_COLS - 1}; cmp eax,[ebp+{fv}]; jae. vars_text_none",
        f"cmp ecx,{VARS_COL_NAME}; jb. vars_text_col; je vars_text_name; cmp ecx,{VARS_COL_DEL}; jne. vars_text_none; test eax,eax; je. vars_text_none",
        "push 0")
    push_text(a, TXT_VARS_DEL, "edi")
    ins(a, "add esp,12; mov ecx,2; jmp. vars_text_out",
        "vars_text_name:; sub esp,32; mov edx,esp; push edi; call vname_text; pop edi",
        f"mov eax,esp; mov ecx,{TXT_VNAME}; call vname_wide; jbe vars_text_name_go; mov ecx,{TXT_VNAME_SMALL}",
        "vars_text_name_go:; push eax; push ecx; push edi; call tune_printf; add esp,44; mov ecx,2; jmp. vars_text_out",
        f"vars_text_col:; imul esi,eax,{VAR_V}; lea esi,[ebp+esi+{at(a, 'km_vpage', W0)}]",        # esi = the variant
        f"cmp ecx,{VARS_COL_SHARE}; jb. vars_text_look; ja vars_text_num; push edi; lea edi,[ebp+{fv}]; call var_pct; pop edi; push eax; push [esi]")
    push_text(a, TXT_VARS_SHARE, "edi")                                                          # "10  (9 %)"
    ins(a, f"add esp,16; jmp. vars_text_one", f"vars_text_look:; push {TXT_VARS_LOOK}; push edi; call tune_printf; add esp,8; jmp. vars_text_one")
    ins(a, f"vars_text_num:; cmp ecx,{VARS_COL_NUM}; jne vars_text_str; movzx eax,byte [esi+5]; inc eax; push eax")
    push_text(a, TXT_VARS_NUM, "edi")
    ins(a, "add esp,12; jmp. vars_text_one")
    # a strength: ebx = its cell, ecx = its number
    ins(a, "vars_text_str:; sub ecx,%d" % VARS_COL_STR, f"mov eax,ds:[{ITEMX_SEL}]; lea eax,[ecx+eax*4]; movzx ebx,byte [ebp+eax+{at(a, 'var_cells')}]",
        f"cmp ecx,{VAR_STRENGTHS}; jae. vars_text_none; cmp ebx,{len(ITEM_CELLS)}; jae. vars_text_none; mov eax,[esi+ecx*4+8]; movzx ecx,byte [ebp+ebx*2+{at(a, 'itemd_cells')}]",
        f"cmp ecx,{ITEM_COL_LIFE}; jne vars_text_dur; test eax,eax; jne vars_text_life", "push 0")
    push_text(a, TXT_VARS_NEVER, "edi")
    ins(a, "add esp,12; jmp. vars_text_one", "vars_text_life:; push eax")
    push_text(a, TXT_VARS_SECS, "edi")
    ins(a, "add esp,12; jmp. vars_text_one",
        f"vars_text_dur:; cmp ecx,{ITEM_COL_DUR}; je vars_text_time; push eax")
    push_text(a, TXT_VARS_PCT, "edi")
    ins(a, "add esp,12; jmp vars_text_one",
        "vars_text_time:; sub esp,32; add eax,5; xor edx,edx; mov ecx,10; div ecx; lea edx,[esp+0]; call items_secs; mov eax,esp; push eax")
    push_text(a, TXT_VARS_STR, "edi")
    ins(a, "add esp,44", "vars_text_one:; mov ecx,1; jmp vars_text_out", "vars_text_none:; xor ecx,ecx",
        "vars_text_out:; pop edi; pop esi; pop ebx; ret")

    # The page (ecx = menu): the cells row by row, "Neue Variante", "Zurück", the explanation, the headings,
    # the title; and the pictures it draws (vars_pics).
    a.label("vars_build")
    ins(a, "pushad; mov esi,ecx; call tune_base; lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"imul eax,ds:[{ITEMX_SEL}],{PIC_NAME}; lea eax,[ebp+eax+{at(a, 'pic_items')}]; call pic_tex; mov [ebp+{at(a, 'km_pics')}],eax",
        f"lea eax,[ebp+{at(a, 'pic_tile')}]; call pic_tex; mov [ebp+{at(a, 'km_pics', 4)}],eax",
        f"mov eax,ds:[{ITEMX_SEL}]; lea edi,[ebp+{fv}]; call var_load; xor edi,edi", "vars_build_cell:; sub esp,128; mov eax,edi; mov edx,esp; call vars_text",
        f"mov eax,edi; shr eax,{VARS_SHIFT}; imul eax,eax,{VARS_Y_STEP}; add eax,{VARS_Y0}; dec ecx; jne vars_build_other")
    arrow_row(a, "50", "push        eax")
    ins(a, "add esp,64; jmp vars_build_x", "vars_build_other:; push eax; lea eax,[esp+4]; push eax; dec ecx; mov ecx,esi; je vars_build_button")
    a.call(ADD_LABEL)
    ins(a, "jmp vars_build_added", "vars_build_button:")
    a.call(ADD_BUTTON)
    ins(a, "vars_build_added:; add esp,128", f"vars_build_x:; mov ecx,edi; and ecx,{VARS_COLS - 1}; call vars_x; call st_last_x",
        f"inc edi; cmp edi,{VARS_CELLS}; jb. vars_build_cell",
        f"mov eax,{TXT_VARS_NEW}; mov edx,{VARS_Y_BUTTONS}; call tune_button; cmp [ebp+{fv}],{VAR_MAX}; jb vars_build_new; call grey_last",
        f"vars_build_new:; mov eax,{f32(-VARS_X_BUTTONS)}; call st_last_x",
        f"mov eax,{TXT_BACK}; mov edx,{VARS_Y_BUTTONS}; call tune_button; mov eax,{f32(VARS_X_BUTTONS)}; call st_last_x",
        f"mov eax,{TXT_TUNING_HIDDEN}; mov edx,{VARS_Y_INFO}; call tune_label")
    # the headings of the columns: the icon, the share, the number, then the item's strengths
    ins(a, "xor edi,edi", f"vars_build_head:; lea eax,[edi+{TXT_VARS_COL0}]; cmp edi,{VARS_COL_STR}; jb vars_build_head_go",
        f"mov ecx,ds:[{ITEMX_SEL}]; lea ecx,[edi+ecx*4-{VARS_COL_STR}]; movzx ecx,byte [ebp+ecx+{at(a, 'var_cells')}]; mov eax,{TXT_TUNING_HIDDEN}",
        f"cmp ecx,{len(ITEM_CELLS)}; jae vars_build_head_go; movzx eax,byte [ebp+ecx*2+{at(a, 'itemd_cells')}]; add eax,{TXT_VARS_COL0 + VARS_COL_STR - ITEM_STR_COLS[0]}",
        f"vars_build_head_go:; mov edx,{VARS_Y_HEAD}; call tune_label; mov ecx,edi; call vars_x; call st_last_x",
        f"inc edi; cmp edi,{VARS_HEADS}; jb. vars_build_head",
        "sub esp,256", f"mov eax,ds:[{ITEMX_SEL}]; add eax,{TXT_ITEM_NAME0}; push eax; lea eax,[esp+132]; push eax; call tune_printf; add esp,8",
        "lea eax,[esp+128]; push eax")
    push_text(a, TXT_VARS_TITLE, "esp+8")
    ins(a, "add esp,12; mov eax,esp; push eax; mov ecx,esi")
    a.call(SET_TITLE)
    ins(a, "add esp,256; call hot_hint", f"mov [ebx+{INFO_SHOWN}],{INFO_NEW}; and [esi+0x148],0; popad; ret 4")

    # The x of column ecx on the item's page -> eax (vars_x_row). Clobbers ecx.
    ins(a, f"vars_x:; mov eax,ds:[{ITEMX_SEL}]; shl eax,{VARS_SHIFT}; add ecx,eax; mov eax,[ebp+ecx*4+{at(a, 'vars_x_cols')}]; ret")

    # The button of item eax in the grid (from itemd_build; edx = y): its variants in percent ("70 / 30 %"), "geändert" with only one
    # that comes and other strengths, else "wie im Spiel". Clobbers eax, ecx, edx.
    #   frame: +0 the text (80h), +80h the percents (40h), +C0h the variants (VAR_W), then y
    ins(a, "vars_button:; push edi; push ebx; push edx; sub esp,320; mov byte [esp+128],0; mov ebx,eax; lea edi,[esp+192]; call var_load",
        "xor ecx,ecx; lea edx,[esp+128]", "vars_button_next:; mov eax,ecx; call var_pct; cmp eax,100; je vars_button_one",
        "test eax,eax; je vars_button_skip; push ecx; cmp byte [esp+132],0; je vars_button_first",
        "mov [edx],0x202F20; add edx,3",                                      # " / "
        f"vars_button_first:; push edx; push eax; push {TXT_KARTS_NUM}; push edx; call tune_printf; add esp,12; pop edx; call str_end; pop ecx",
        "vars_button_skip:; inc ecx; cmp ecx,[edi]; jb vars_button_next; lea eax,[esp+128]; push eax; lea eax,[esp+4]",
        f"push {TXT_VARS_BTN_FMT}; push eax; call tune_printf; add esp,12; mov eax,esp; push [esp+320]; push eax; mov ecx,esi")
    a.call(ADD_BUTTON)
    ins(a, "add esp,324; pop ebx; pop edi; ret",
        "vars_button_one:; add esp,320; pop edx; mov eax,ebx")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"call item_changed; mov eax,{TXT_ITEMD_STR_STD}; je vars_button_std; mov eax,{TXT_ITEMD_STR_CHANGED}",
        "vars_button_std:; pop ebx; pop edi; jmp. tune_button")


def emit_vars_input(a):
    """The page's input (vars_update): a step on a cell (vars_change), a variant less or more."""
    fv = at(a, "km_vpage")
    item, page = "[esi+0x148]", f"lea edi,[ebp+{fv}]"
    # ecx = menu, [esp+4] = the frame time (page_update)
    ins(a, "vars_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base; push [esp+20]; mov ecx,esi")
    a.call("grid_nav")                            # Menu::Navigate, from cell to cell
    t_mov(a, "ebx", GP_POINTER)
    a.call("vars_info")
    ins(a, f"call hot_show; cmp [ebp+{at(a, 'km_hotkey')}],0; jne. vars_hot")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    ins(a, "jne vars_no_back; call grid_back; je. tune_out", "vars_back:")          # (an open cell: closes it)
    open_page(a, PAGE_ITEMD)                      # the grid, the cursor on the item's button
    ins(a, f"mov eax,ds:[{ITEMX_SEL}]; add eax,{ITEMD_ITEM_STR0}; mov {item},eax; jmp. tune_out", "vars_no_back:")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    ins(a, f"jne. vars_no_select; mov eax,{item}; cmp eax,{VARS_ITEM_BACK}; je vars_back; cmp eax,{VARS_ITEM_NEW}; je. vars_new",
        f"cmp eax,{VARS_CELLS}; jae. tune_out; mov ecx,eax; and ecx,{VARS_COLS - 1}; cmp ecx,{VARS_COL_DEL}; je. vars_del; ja. tune_out; cmp ecx,{VARS_COL_NAME}; je. vars_rename",
        "mov edx,[esi+0x14C]; cmp edx,1; je vars_mouse; cmp edx,2; je vars_mouse; call grid_enter; jmp. tune_out",   # (as tune_no_back: 1 left, 2 right)
        "vars_mouse:; mov byte [esi+0x19D],1; lea edx,[edx+edx-3]; call vars_change; jmp. tune_out",
        # "Löschen": the cursor stays on that button of the next one
        f"vars_del:; shr eax,{VARS_SHIFT}; {page}; push eax; call var_delete; call vname_delete; pop ecx; cmp ecx,[edi]; jb vars_del_col; dec ecx",
        f"vars_del_col:; shl ecx,{VARS_SHIFT}; add ecx,{VARS_COL_DEL}; cmp ecx,{VARS_COLS}; jae vars_rebuild; mov ecx,{VARS_ITEM_NEW}; jmp vars_rebuild",
        # "Neue Variante": the cursor on its share
        f"vars_new:; {page}; call var_add; mov ecx,[edi]; dec ecx; mov eax,ecx; call vname_new; shl ecx,{VARS_SHIFT}; add ecx,{VARS_COL_SHARE}",
        f"vars_rebuild:; mov eax,ds:[{ITEMX_SEL}]; call var_save; push ecx")
    open_page(a, PAGE_VARS)
    ins(a, f"pop ecx; mov {item},ecx; call play_toggle; jmp. tune_out", "vars_no_select:; call key_step; test edx,edx; je vars_no_keys; call vars_change; jmp. tune_out",
        f"vars_no_keys:; cmp [ebp+{at(a, 'km_gstate')}],{GRID_CLOSED}; je. tune_out")        # (left / right moved)
    for name, way in (("LEFT", -1), ("RIGHT", 1)):
        t_lea(a, "eax", {"LEFT": STR_MENU_LEFT, "RIGHT": STR_MENU_RIGHT}[name])
        a.call("tune_pressed")
        ins(a, f"jne vars_no_{name.lower()}; mov edx,{way}; call vars_change; jmp. tune_out", f"vars_no_{name.lower()}:")
    a.jmp("tune_out")

    # A step edx (+1, -1; km_steps of them) on the selected cell, its item and every text anew. Clobbers eax, ecx, edx, edi.
    steps = at(a, "km_steps")
    ins(a, "vars_change:; push edx", f"vars_change_next:; mov eax,{item}; cmp eax,{VARS_CELLS}; jae. vars_change_out; call vars_cell; {page}; cmp eax,[edi]; jae. vars_change_out",
        "call vars_row; je. vars_change_out; push eax; push ecx; push edx; call vars_get; pop edi; mov edx,[esp+8]",
        f"cmp edi,{HOT_LOOK}; je vars_change_look; cmp edi,{HOT_SHARE}; jne vars_change_str; mov edi,{ROW_ITEM_CELL0}",        # (the share: steps as in the grid)
        f"vars_change_str:; cmp edi,{HOT_NUM}; je vars_change_num; call str_step; jmp vars_change_set",
        f"vars_change_num:; add eax,edx; cmp eax,1; jge vars_change_num_up; mov eax,1", f"vars_change_num_up:; cmp eax,{NUM_MAX}; jle vars_change_set; mov eax,{NUM_MAX}; jmp vars_change_set",
        f"vars_change_look:; mov [ebp+{steps}],0; add eax,edx; jns vars_change_look_up; mov eax,{len(VAR_LOOKS) - 1}",      # (round: one step)
        f"vars_change_look_up:; cmp eax,{len(VAR_LOOKS)}; jb vars_change_set; xor eax,eax",
        f"vars_change_set:; {page}; pop ecx; pop edx; call vars_set; dec [ebp+{steps}]; jg. vars_change_next; call vars_show",
        f"vars_change_out:; mov [ebp+{steps}],0; pop edx; ret",
        # What cell eax of the page shows: eax = the variant, ecx = its column (VARS_COL_LOOK, VARS_COL_SHARE, VARS_COL_NUM, then the strengths).
        f"vars_cell:; mov ecx,eax; shr eax,{VARS_SHIFT}; and ecx,{VARS_COLS - 1}; ret")
    # Column ecx -> edx = its row of hot_values (HOT_LOOK, HOT_SHARE, HOT_NUM, a strength's row); "equal": it has no value. Keeps the
    # other registers.
    ins(a, f"vars_row:; lea edx,[ecx+{HOT_LOOK}]; cmp ecx,{VARS_COL_STR}; jb vars_row_have; cmp ecx,{VARS_HEADS}; jae vars_row_none",
        f"mov edx,ds:[{ITEMX_SEL}]; lea edx,[ecx+edx*4-{VARS_COL_STR}]; movzx edx,byte [ebp+edx+{at(a, 'var_cells')}]; cmp edx,{len(ITEM_CELLS)}; jae vars_row_none",
        f"add edx,{ROW_ITEM_CELL0}", "vars_row_have:; test esp,esp; ret", "vars_row_none:; cmp eax,eax; ret")
    assert (ITEM_CELLS[0][0], HOT_SHARE - HOT_LOOK, HOT_NUM - HOT_LOOK, VARS_COL_LOOK, VAR_STRENGTHS) == (ITEM_COL_SHARE, VARS_COL_SHARE, VARS_COL_NUM, 0, 4)
    # After a new value: the item and every text anew. Clobbers eax, ecx, edx, edi.
    ins(a, f"vars_show:; mov eax,ds:[{ITEMX_SEL}]; {page}; call var_save; xor edi,edi",
        "vars_change_cell:; sub esp,128; mov eax,edi; mov edx,esp; call vars_text; test ecx,ecx; je vars_change_skip; mov eax,edi; mov edx,esp; call item_setstr",
        f"vars_change_skip:; add esp,128; inc edi; cmp edi,{VARS_CELLS}; jb vars_change_cell; mov [ebx+{INFO_SHOWN}],{INFO_NEW}; jmp. play_toggle")      # (the explanation names the look)

    # The explanation of the selected cell or button, when the cursor has moved. Clobbers eax, ecx, edx.
    ins(a, f"vars_info:; mov eax,{item}; cmp eax,[ebx+{INFO_SHOWN}]; je. vars_info_out; mov [ebx+{INFO_SHOWN}],eax",
        f"mov ecx,{TXT_VARS_INFO_NEW}; cmp eax,{VARS_ITEM_NEW}; je vars_info_set; mov ecx,{TXT_TUNING_HIDDEN}; ja vars_info_set",
        f"push edi; call vars_cell; {page}; mov edx,ecx; mov ecx,{TXT_TUNING_HIDDEN}; cmp eax,[edi]; jae vars_info_have",
        f"mov ecx,{TXT_VNAME_INFO}; cmp edx,{VARS_COL_NAME}; je vars_info_have", f"mov ecx,{TXT_VARS_INFO_DEL}; cmp edx,{VARS_COL_DEL}; je vars_info_have; cmp edx,{VARS_COL_SHARE}; je. vars_info_share; jb vars_info_look; mov ecx,{TXT_VARS_INFO_NUM}; cmp edx,{VARS_COL_NUM}; je vars_info_have; ja vars_info_str; vars_info_look:",
        f"mov ecx,edx; call vars_get; lea ecx,[eax+{TXT_VARS_LOOK0}]; jmp vars_info_have",
        f"vars_info_str:; mov ecx,edx; call vars_row; mov ecx,{TXT_TUNING_HIDDEN}; je vars_info_have; movzx ecx,word [ebp+edx*2+{at(a, 'tune_info_texts', -2)}]",
        "vars_info_have:; pop edi",
        "vars_info_set:; sub esp,28")
    get_text(a, "51", "push        ecx")
    ins(a, f"mov edx,eax; mov eax,{VARS_ITEM_INFO}; call item_setstr; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, "add esp,28", "vars_info_out:; ret",
        # the share: with the name of the first variant ("Alle 0: immer Normal")
        f"vars_info_share:; sub esp,{32 + VARS_INFO_BUF}; lea edx,[esp+{VARS_INFO_BUF}]; xor eax,eax; call vname_text; mov edx,esp; lea eax,[esp+{VARS_INFO_BUF}]; push eax; push {TXT_VARS_INFO_SHARE}; push edx",
        f"call tune_printf; add esp,12; mov edx,esp; mov eax,{VARS_ITEM_INFO}; call item_setstr; add esp,{32 + VARS_INFO_BUF}; pop edi; ret")


def emit_vars_rename(a):
    """The name of a variant: the game's name page (vars_rename) and its input (vname_update, from result_update)."""
    # Enter or a click on the name in cell eax (from vars_update): as own_rename, the field holds the name it was given. Its
    # items: 2 the prompt, 3 the title.
    var = at(a, "km_vname")
    ins(a, f"vars_rename:; shr eax,{VARS_SHIFT}; mov [ebp+{var}],eax; sub esp,256; lea edx,[esp+128]; call vname_usual")
    open_page(a, PAGE_NAME)                       # (the variants stay in km_vpage)
    ins(a, f"mov [ebx+{OWN_FLAG}],{OWN_FLAG_VAR}")
    push_text(a, TXT_VNAME_TITLE, "esp+4")
    ins(a, "add esp,8; mov eax,3; mov edx,esp; call item_setstr; lea eax,[esp+128]; push eax")
    push_text(a, TXT_VNAME_PROMPT, "esp+8")
    ins(a, f"add esp,12; mov eax,2; mov edx,esp; call item_setstr; mov edx,[ebp+{var}]; xor eax,eax; call vname_at",
        "mov eax,[edi]; mov [esp],eax; mov eax,[edi+4]; mov [esp+4],eax; mov byte [esp+8],0; lea ecx,[esi+0x17C]; mov edx,esp; call str_setc",
        "mov eax,[esi+0x190]; mov [esi+0x174],eax; add esp,256; jmp. tune_out")               # (the cursor at its end)

    # The name page's input: "Weiter" stores the name, "menu back" does not; both lead back to it. esi = menu, ebx = GameParameters.
    ins(a, "vname_update:")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    ins(a, "je vname_update_out")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    ins(a, "jne. rename_game; cmp [esi+0x148],0; jne. rename_game; lea ecx,[esi+0x17C]")
    a.call(STR_CSTR)
    ins(a, f"mov ecx,eax; mov edx,[ebp+{var}]; xor eax,eax; call vname_at; mov [edi],eax; mov [edi+4],eax; xor edx,edx",
        f"vname_update_next:; mov al,byte [ecx+edx]; test al,al; je vname_update_have; mov byte [edi+edx],al; inc edx; cmp edx,{VNAME_LEN}; jb vname_update_next",
        "vname_update_have:; call itml_match; call play_toggle", "vname_update_out:")
    open_page(a, PAGE_VARS)
    ins(a, f"mov eax,[ebp+{var}]; shl eax,{VARS_SHIFT}; add eax,{VARS_COL_NAME}; mov [esi+0x148],eax; jmp. tune_out")


def emit_vars_hot(a):
    """R, Entf and C on the page (vars_hot, from vars_update; hotkeys.py): in a cell its value (a name: only Entf; the look: not C), on
    "Neue Variante" and "Zurück" Entf the whole item. They work on the variant and its column (vars_cell), not on the cell's place."""
    var, key = f"lea edi,[ebp+{at(a, 'km_vpage')}]", at(a, "km_hotnow")
    ins(a, f"vars_hot:; cmp [ebp+{at(a, 'km_hotkey')}],{HOT_COL}; je. vars_hot_col; call hot_take; mov eax,[esi+0x148]; test eax,eax; jl. tune_out; cmp eax,{VARS_CELLS}; jae. vars_hot_all",
        f"call vars_cell; {var}; cmp eax,[edi]; jae. tune_out; cmp ecx,{VARS_COL_NAME}; je. vars_hot_name; call vars_row; je. tune_out",
        f"push eax; push ecx; cmp [ebp+{key}],{HOT_RANDOM}; jne vars_hot_std",
        "push edi; push edx; call vars_get; mov ecx,eax; pop edi; call hot_draw; pop edi; jmp vars_hot_set",
        # the preset's value; a variant that the preset does not have: what "Neue Variante" gives, with the usual look
        f"vars_hot_std:; sub esp,{VAR_W}; mov edi,esp; push eax; mov eax,ds:[{ITEMX_SEL}]; call vars_base; pop eax; cmp eax,[edi]; jb vars_hot_get",
        f"mov eax,{VAR_SHARE_NEW}; cmp ecx,{VARS_COL_SHARE}; je vars_hot_have; mov eax,{VAR_LOOKS.index(VAR_LOOK_STD)}; jb vars_hot_have; mov eax,1; cmp ecx,{VARS_COL_NUM}; je vars_hot_have; xor eax,eax",
        "vars_hot_get:; call vars_get", f"vars_hot_have:; add esp,{VAR_W}; {var}",
        "vars_hot_set:; pop ecx; pop edx; call vars_set; call vars_show; jmp. tune_out",
        f"vars_hot_all:; cmp [ebp+{key}],{HOT_STD}; jne. tune_out; mov eax,ds:[{ITEMX_SEL}]; jmp. hot_item",
        f"vars_hot_name:; cmp [ebp+{key}],{HOT_STD}; jne. tune_out; call vname_std; call vars_show; jmp. tune_out")

    # C: the value of the cell for every variant. Not the look: it tells them apart.
    ins(a, f"vars_hot_col:; call hot_take; call vars_col; je. tune_out; {var}; call vars_get; push eax",
        "vars_hot_col_next:; dec edx; mov eax,[esp]; push edx; call vars_set; pop edx; test edx,edx; jne vars_hot_col_next; pop eax; call vars_show; jmp. tune_out")
    # Does C do something on the selected item? "equal": no, else eax = the variant, ecx = its column, edx = how many variants there are.
    ins(a, f"vars_col:; mov eax,[esi+0x148]; cmp eax,{VARS_CELLS}; jae vars_col_none; call vars_cell; cmp eax,[ebp+{at(a, 'km_vpage')}]; jae vars_col_none",
        f"cmp ecx,{VARS_COL_LOOK}; je vars_col_none; call vars_row; je vars_col_none; mov edx,[ebp+{at(a, 'km_vpage')}]; cmp edx,1; ret", "vars_col_none:; cmp eax,eax; ret")

    # What the keys do on the selected item (from hot_what, which see): in the cells of a variant that the preset does not have,
    # Entf brings the usual values of a new one; on a name R does nothing. Clobbers ecx, edx, edi.
    ins(a, f"vars_what:; mov eax,[esi+0x148]; cmp eax,{VARS_CELLS}; jae. hot_from; call vars_cell; {var}; cmp eax,[edi]; jae vars_what_none; push ecx; cmp ecx,{VARS_COL_NAME}; je vars_what_base; call vars_row; pop edx; je vars_what_none; push edx",
        f"vars_what_base:; mov ecx,eax; sub esp,{VAR_W}; mov edi,esp; mov eax,ds:[{ITEMX_SEL}]; call vars_base; cmp ecx,[edi]; lea esp,[esp+{VAR_W}]",
        f"mov eax,{HOT_GAME}; jae vars_what_r; call hot_from", f"vars_what_r:; pop ecx; cmp ecx,{VARS_COL_NAME}; je vars_what_out; or eax,{HOT_R}; push eax; call vars_col; pop eax; jne. hot_what_col; vars_what_out:; ret", "vars_what_none:; xor eax,eax; ret")

    # The value in column ecx of variant eax of the item at edi -> eax: the share, the look's number in VAR_LOOKS, "Anzahl", a
    # strength. Keeps the other registers.
    ins(a, f"vars_get:; imul eax,eax,{VAR_V}; lea eax,[edi+eax+{W0}]; cmp ecx,{VARS_COL_SHARE}; jb vars_get_look; ja vars_get_str; mov eax,[eax]; ret",
        "vars_get_num:; movzx eax,byte [eax+5]; inc eax; ret",
        f"vars_get_str:; cmp ecx,{VARS_COL_NUM}; je vars_get_num; mov eax,[eax+ecx*4+{8 - 4 * VARS_COL_STR}]; ret",
        "vars_get_look:; push ecx; movzx eax,byte [eax+4]; mov ecx,eax; and eax,15; lea eax,[eax+eax*2]; shr ecx,4; add eax,ecx; pop ecx; ret")
    assert all(VAR_LOOKS[3 * (look & 15) + (look >> 4)] == look for look in VAR_LOOKS)
    # The other way: eax into column ecx of variant edx. Clobbers eax, edx.
    ins(a, f"vars_set:; imul edx,edx,{VAR_V}; lea edx,[edi+edx+{W0}]; cmp ecx,{VARS_COL_SHARE}; jb vars_set_look; ja vars_set_str; mov [edx],eax; ret",
        f"vars_set_str:; cmp ecx,{VARS_COL_NUM}; je vars_set_num; mov [edx+ecx*4+{8 - 4 * VARS_COL_STR}],eax; ret",
        f"vars_set_look:; movzx eax,byte [ebp+eax+{at(a, 'var_looks')}]; mov byte [edx+4],al; ret", "vars_set_num:; dec eax; mov byte [edx+5],al; ret")

    # Item eax as the preset has it that the values came from (itml_base), expanded to edi (VAR_W bytes): the preset
    # stands in for the values meanwhile. ebx = GameParameters. Keeps every register.
    cells, block, names, first = 4 * len(ITEM_CELLS), VAR_BLOCK, VNAME_SET, VNAME0_SET
    room = cells + block + names + first
    assert block % 4 == 0
    ins(a, f"vars_base:; pushad; sub esp,{room}; lea esi,[ebx+{ITEM_CELL_VALUES}]; mov edi,esp; mov ecx,{cells // 4}; rep movsd",
        f"lea esi,[ebx+{var_block(0)}]; mov ecx,{block // 4}; rep movsd; lea esi,[ebx+{vname_item(0, 0)}]; mov ecx,{names // 4}; rep movsd; lea esi,[ebx+{vname0_item(0, 0)}]; mov ecx,{first // 4}; rep movsd; push [ebx+{ITEM_PRESET_VALUE}]; push [ebx+{ITML_LAST}]",
        f"call itml_base; call itml_choose; mov eax,[esp+{room + 8 + 28}]; mov edi,[esp+{room + 8}]; call var_load",
        f"pop eax; mov [ebx+{ITML_LAST}],eax; pop eax; mov [ebx+{ITEM_PRESET_VALUE}],eax; mov esi,esp",
        f"lea edi,[ebx+{ITEM_CELL_VALUES}]; mov ecx,{cells // 4}; rep movsd; lea edi,[ebx+{var_block(0)}]; mov ecx,{block // 4}; rep movsd",
        f"lea edi,[ebx+{vname_item(0, 0)}]; mov ecx,{names // 4}; rep movsd; lea edi,[ebx+{vname0_item(0, 0)}]; mov ecx,{first // 4}; rep movsd; add esp,{room}; popad; ret")
