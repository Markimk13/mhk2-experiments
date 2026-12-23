"""The page of an item's variants (PAGE_VARS, ITEMX_SEL the item): a column per variant with its chance, its mark in
the HUD (colour, size of the icon) and its strengths, "Löschen" under each but the first, "Neue Variante", "Zurück".
And the button of an item in the grid (vars_button). Constants: VARS_ in consts/tuning.py; the variants: variants.py.
"""
from ..consts import *
from .common import *
from .items_list import f32
from .ops import at, ins
from .tuning_pages import arrow_row

W0 = 4                                          # an expanded item (VAR_W bytes): the first variant


def push_text(a, text, buf):                    # tune_printf(buf, text id) with the arguments pushed before
    ins(a, f"push {text}; lea eax,[{buf}]; push eax; call tune_printf")


def emit_vars_page(a):
    """The page (vars_build), the text of a cell (vars_text), of a heading (vars_head), the button of the grid
    (vars_button)."""
    fv = at(a, "km_vpage")
    # Cell eax (variant * VARS_ROWS + row) into the buffer edx (80h bytes). Returns ecx = 0 nothing there, 1 an arrow
    # item, 2 the button "Löschen". ebp = tune_T, km_vpage the variants. Clobbers eax, edx.
    ins(a, "vars_text:; push ebx; push esi; push edi; mov edi,edx; mov byte [edi],0; mov ecx,eax",
        f"shr eax,{VARS_SHIFT}; and ecx,{VARS_ROWS - 1}; cmp eax,[ebp+{fv}]; jae. vars_text_none",
        f"cmp ecx,{VARS_ROW_DEL}; jne vars_text_row; test eax,eax; je. vars_text_none",
        "push 0")
    push_text(a, TXT_VARS_DEL, "edi")
    ins(a, "add esp,12; mov ecx,2; jmp. vars_text_out",
        f"vars_text_row:; imul eax,eax,{VAR_V}; lea esi,[ebp+eax+{at(a, 'km_vpage', W0)}]",      # esi = the variant
        "test ecx,ecx; jne vars_text_look; push [esi]", f"jmp. vars_text_pct",
        "vars_text_look:; cmp ecx,2; ja vars_text_str; mov eax,[esi+4]; jne vars_text_color",
        f"shr eax,4; add eax,{TXT_VARS_SIZE0}; jmp vars_text_plain",
        f"vars_text_color:; and eax,15; add eax,{TXT_VARS_COLOR0}", "vars_text_plain:; push eax; push edi; call tune_printf; add esp,8; jmp. vars_text_one")
    # a strength: ebx = its cell, ecx = its number
    ins(a, "vars_text_str:; sub ecx,3", f"mov eax,ds:[{ITEMX_SEL}]; lea eax,[ecx+eax*4]; movzx ebx,byte [ebp+eax+{at(a, 'var_cells')}]",
        f"cmp ebx,{len(ITEM_CELLS)}; jae. vars_text_none; mov eax,[esi+ecx*4+8]; movzx ecx,byte [ebp+ebx*2+{at(a, 'itemd_cells')}]",
        f"cmp ecx,{ITEM_COL_LIFE}; jne vars_text_dur; test eax,eax; jne vars_text_life", "push 0")
    push_text(a, TXT_VARS_NEVER, "edi")
    ins(a, "add esp,12; jmp. vars_text_one", "vars_text_life:; push eax")
    push_text(a, TXT_VARS_SECS, "edi")
    ins(a, "add esp,12; jmp. vars_text_one",
        f"vars_text_dur:; cmp ecx,{ITEM_COL_DUR}; je vars_text_time; push eax",
        "vars_text_pct:")
    push_text(a, TXT_VARS_PCT, "edi")
    ins(a, "add esp,12; jmp vars_text_one",
        "vars_text_time:; sub esp,32; add eax,5; xor edx,edx; mov ecx,10; div ecx; lea edx,[esp+0]; call items_secs; mov eax,esp; push eax")
    push_text(a, TXT_VARS_STR, "edi")
    ins(a, "add esp,44", "vars_text_one:; mov ecx,1; jmp vars_text_out", "vars_text_none:; xor ecx,ecx",
        "vars_text_out:; pop edi; pop esi; pop ebx; ret")

    # The heading of variant eax into the buffer edx (40h bytes): "Normal", "Spezial" (the look it always had), else
    # "Variante 3"; empty behind the last. Clobbers eax, ecx, edx.
    ins(a, f"vars_head:; mov byte [edx],0; cmp eax,[ebp+{fv}]; jae. vars_head_out; imul ecx,eax,{VAR_V}",
        f"mov ecx,[ebp+ecx+{at(a, 'km_vpage', W0 + 4)}]; inc eax; push eax; dec eax; mov eax,{TXT_VARS_NORMAL}; je vars_head_go",
        f"mov eax,{TXT_VARS_N}; cmp ecx,{VAR_LOOK_SPECIAL}; jne vars_head_go; mov eax,{TXT_VARS_SPECIAL}",
        "vars_head_go:; push eax; push edx; call tune_printf; add esp,12", "vars_head_out:; ret")

    # The page (ecx = menu): the cells column by column, "Neue Variante", "Zurück", the explanation, the names, the
    # headings, the title.
    a.label("vars_build")
    ins(a, "pushad; mov esi,ecx; call tune_base; lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"mov eax,ds:[{ITEMX_SEL}]; lea edi,[ebp+{fv}]; call var_load; xor edi,edi", "vars_build_cell:; sub esp,128; mov eax,edi; mov edx,esp; call vars_text",
        f"mov eax,edi; and eax,{VARS_ROWS - 1}; imul eax,eax,{VARS_Y_STEP}; add eax,{VARS_Y0}; dec ecx; jne vars_build_other")
    arrow_row(a, "50", "push        eax")
    ins(a, "add esp,64; jmp vars_build_x", "vars_build_other:; push eax; lea eax,[esp+4]; push eax; dec ecx; mov ecx,esi; je vars_build_button")
    a.call(ADD_LABEL)
    ins(a, "jmp vars_build_added", "vars_build_button:")
    a.call(ADD_BUTTON)
    ins(a, "vars_build_added:; add esp,128", "vars_build_x:; mov ecx,edi", f"shr ecx,{VARS_SHIFT}; call vars_x; call st_last_x",
        f"inc edi; cmp edi,{VARS_CELLS}; jb. vars_build_cell",
        f"mov eax,{TXT_VARS_NEW}; mov edx,{VARS_Y_BUTTONS}; cmp [ebp+{fv}],{VAR_MAX}; jae vars_build_full; call tune_button; jmp vars_build_new",
        f"vars_build_full:; mov eax,{TXT_TUNING_HIDDEN}; call tune_label",
        f"vars_build_new:; mov eax,{f32(-VARS_X_BUTTONS)}; call st_last_x",
        f"mov eax,{TXT_BACK}; mov edx,{VARS_Y_BUTTONS}; call tune_button; mov eax,{f32(VARS_X_BUTTONS)}; call st_last_x",
        f"mov eax,{TXT_TUNING_HIDDEN}; mov edx,{VARS_Y_INFO}; call tune_label")
    # the names of the rows: chance, colour, icon, then the item's strengths
    ins(a, "xor edi,edi", f"vars_build_name:; lea eax,[edi+{TXT_VARS_NAME0}]; cmp edi,3; jb vars_build_name_go",
        f"mov ecx,ds:[{ITEMX_SEL}]; lea ecx,[edi+ecx*4-3]; movzx ecx,byte [ebp+ecx+{at(a, 'var_cells')}]; mov eax,{TXT_TUNING_HIDDEN}",
        f"cmp ecx,{len(ITEM_CELLS)}; jae vars_build_name_go; movzx eax,byte [ebp+ecx*2+{at(a, 'itemd_cells')}]; add eax,{TXT_VARS_NAME0 + 3 - ITEM_STR_COLS[0]}",
        f"vars_build_name_go:; imul edx,edi,{VARS_Y_STEP}; add edx,{VARS_Y0}; call tune_label",
        f"mov eax,{VAR_MAX}; sub eax,[ebp+{fv}]; mov eax,[ebp+eax*4+{at(a, 'vars_x_names')}]; call st_last_x",
        f"inc edi; cmp edi,{VARS_NAMES}; jb. vars_build_name; xor edi,edi",
        f"vars_build_head:; sub esp,64; mov eax,edi; mov edx,esp; call vars_head; mov eax,esp; push {VARS_Y_HEAD}; push eax; mov ecx,esi")
    a.call(ADD_LABEL)
    ins(a, "add esp,64; mov ecx,edi; call vars_x; call st_last_x", f"inc edi; cmp edi,{VAR_MAX}; jb vars_build_head",
        "sub esp,256", f"mov eax,ds:[{ITEMX_SEL}]; add eax,{TXT_ITEM_NAME0}; push eax; lea eax,[esp+132]; push eax; call tune_printf; add esp,8",
        "lea eax,[esp+128]; push eax")
    push_text(a, TXT_VARS_TITLE, "esp+8")
    ins(a, "add esp,12; mov eax,esp; push eax; mov ecx,esi")
    a.call(SET_TITLE)
    ins(a, "add esp,256; call hot_hint", f"mov [ebx+{INFO_SHOWN}],{INFO_NEW}; and [esi+0x148],0; popad; ret 4")

    # The x of column ecx -> eax (all columns there are, in the middle). Clobbers ecx.
    ins(a, f"vars_x:; add ecx,ecx; add ecx,{VAR_MAX}; sub ecx,[ebp+{fv}]; mov eax,[ebp+ecx*4+{at(a, 'vars_x_cols')}]; ret")

    # The button of item eax in the grid (from itemd_build; edx = y): its chances ("70 / 30 %"), "geändert" with only one
    # that comes and other strengths, else "wie im Spiel". Clobbers eax, ecx, edx.
    #   frame: +0 the text (80h), +80h the chances (40h), +C0h the variants (VAR_W), then y
    ins(a, "vars_button:; push edi; push ebx; push edx; sub esp,320; mov byte [esp+128],0; mov ebx,eax; lea edi,[esp+192]; call var_load",
        "xor ecx,ecx; lea edx,[esp+128]", "vars_button_next:; cmp [edi+4],100; je vars_button_one",
        f"imul eax,ecx,{VAR_V}; mov eax,[edi+eax+{W0}]; test eax,eax; je vars_button_skip; push ecx; cmp byte [esp+132],0; je vars_button_first",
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
    ins(a, f"cmp [ebp+{at(a, 'km_hotkey')}],0; jne. vars_hot")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    ins(a, "jne vars_no_back; call grid_back; je. tune_out", "vars_back:")          # (an open cell: closes it)
    open_page(a, PAGE_ITEMD)                      # the grid, the cursor on the item's button
    ins(a, f"mov eax,ds:[{ITEMX_SEL}]; add eax,{ITEMD_ITEM_STR0}; mov {item},eax; jmp. tune_out", "vars_no_back:")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    ins(a, f"jne. vars_no_select; mov eax,{item}; cmp eax,{VARS_ITEM_BACK}; je vars_back; cmp eax,{VARS_ITEM_NEW}; je vars_new",
        f"cmp eax,{VARS_CELLS}; jae. tune_out; mov ecx,eax; and ecx,{VARS_ROWS - 1}; cmp ecx,{VARS_ROW_DEL}; je vars_del",
        "mov edx,[esi+0x14C]; cmp edx,1; je vars_mouse; cmp edx,2; je vars_mouse; call grid_enter; jmp. tune_out",   # (as tune_no_back: 1 left, 2 right)
        "vars_mouse:; mov byte [esi+0x19D],1; lea edx,[edx+edx-3]; call vars_change; jmp. tune_out",
        # "Löschen": the cursor stays on that button of the next one
        f"vars_del:; shr eax,{VARS_SHIFT}; {page}; push eax; call var_delete; pop ecx; cmp ecx,[edi]; jb vars_del_col; dec ecx",
        f"vars_del_col:; shl ecx,{VARS_SHIFT}; add ecx,{VARS_ROW_DEL}; cmp ecx,{VARS_ROWS}; jae vars_rebuild; mov ecx,{VARS_ITEM_NEW}; jmp vars_rebuild",
        # "Neue Variante": the cursor on its chance
        f"vars_new:; {page}; call var_add; mov ecx,[edi]; dec ecx; shl ecx,{VARS_SHIFT}",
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
    ins(a, "vars_change:; push edx", f"vars_change_next:; mov edx,[esp]; mov eax,{item}; cmp eax,{VARS_CELLS}; jae. vars_change_out; call vars_cell",
        f"{page}; cmp eax,[edi]; jae. vars_change_out; cmp ecx,{VARS_ROW_DEL}; je. vars_change_out",
        "test ecx,ecx; jne vars_change_look; call var_chance; jmp. vars_change_save",
        f"vars_change_look:; imul eax,eax,{VAR_V}; lea edi,[edi+eax+{W0}]; cmp ecx,2; ja vars_change_str; mov eax,[edi+4]; mov ecx,eax",
        f"mov [ebp+{steps}],0; je vars_change_size",                    # (few values, round: one step)
        "and eax,15; and ecx,-16; add eax,edx; jns vars_change_color; mov eax,%d" % (len(VAR_COLORS) - 1),
        f"vars_change_color:; cmp eax,{len(VAR_COLORS)}; jb vars_change_color_ok; xor eax,eax", "vars_change_color_ok:; add eax,ecx; jmp vars_change_set",
        "vars_change_size:; and ecx,15; shr eax,4; add eax,edx; jns vars_change_small; mov eax,%d" % (len(VAR_SIZES) - 1),
        f"vars_change_small:; cmp eax,{len(VAR_SIZES)}; jb vars_change_size_ok; xor eax,eax", "vars_change_size_ok:; shl eax,4; add eax,ecx",
        "vars_change_set:; mov [edi+4],eax; jmp vars_change_save",
        f"vars_change_str:; mov eax,ds:[{ITEMX_SEL}]; lea eax,[ecx+eax*4-3]; movzx eax,byte [ebp+eax+{at(a, 'var_cells')}]; cmp eax,{len(ITEM_CELLS)}; jae. vars_change_out",
        f"lea ecx,[edi+ecx*4-4]; lea edi,[eax+{ROW_ITEM_CELL0}]; mov eax,[ecx]; call str_step; mov [ecx],eax",
        f"vars_change_save:; dec [ebp+{steps}]; jg. vars_change_next; call vars_show", f"vars_change_out:; mov [ebp+{steps}],0; pop edx; ret",
        # What cell eax of the page shows: eax = the variant, ecx = its row (0 the chance, 1 colour, 2 icon, then the strengths).
        f"vars_cell:; mov ecx,eax; shr eax,{VARS_SHIFT}; and ecx,{VARS_ROWS - 1}; ret")
    # After a new value: the item and every text anew. Clobbers eax, ecx, edx, edi.
    ins(a, f"vars_show:; mov eax,ds:[{ITEMX_SEL}]; {page}; call var_save; xor edi,edi",
        "vars_change_cell:; sub esp,128; mov eax,edi; mov edx,esp; call vars_text; test ecx,ecx; je vars_change_skip; mov eax,edi; mov edx,esp; call item_setstr",
        f"vars_change_skip:; add esp,128; inc edi; cmp edi,{VARS_CELLS}; jb vars_change_cell; xor edi,edi",
        f"vars_change_head:; sub esp,64; mov eax,edi; mov edx,esp; call vars_head; lea eax,[edi+{VARS_ITEM_HEADS}]; mov edx,esp; call item_setstr",
        f"add esp,64; inc edi; cmp edi,{VAR_MAX}; jb vars_change_head; jmp. play_toggle")

    # The explanation of the selected cell or button, when the cursor has moved. Clobbers eax, ecx, edx.
    ins(a, f"vars_info:; mov eax,{item}; cmp eax,[ebx+{INFO_SHOWN}]; je. vars_info_out; mov [ebx+{INFO_SHOWN}],eax",
        f"mov ecx,{TXT_VARS_INFO_NEW}; cmp eax,{VARS_ITEM_NEW}; je vars_info_set; mov ecx,{TXT_TUNING_HIDDEN}; ja vars_info_set",
        f"and eax,{VARS_ROWS - 1}; mov ecx,{TXT_VARS_INFO_DEL}; cmp eax,{VARS_ROW_DEL}; je vars_info_set",
        f"lea ecx,[eax+{TXT_VARS_INFO0}]; cmp eax,3; jb vars_info_set; mov ecx,ds:[{ITEMX_SEL}]; lea ecx,[eax+ecx*4-3]",
        f"movzx eax,byte [ebp+ecx+{at(a, 'var_cells')}]; mov ecx,{TXT_TUNING_HIDDEN}; cmp eax,{len(ITEM_CELLS)}; jae vars_info_set",
        f"movzx ecx,word [ebp+eax*2+{at(a, 'tune_info_texts', 2 * (ROW_ITEM_CELL0 - 1))}]",
        "vars_info_set:; sub esp,28")
    get_text(a, "51", "push        ecx")
    ins(a, f"mov edx,eax; mov eax,{VARS_ITEM_INFO}; call item_setstr; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, "add esp,28", "vars_info_out:; ret")


def emit_vars_hot(a):
    """R and Entf on the page (vars_hot, from vars_update; hotkeys.py): in a cell its value, on "Neue Variante" and
    "Zurück" Entf the whole item. They work on the variant and its row (vars_cell), not on the cell's place."""
    var, key = f"lea edi,[ebp+{at(a, 'km_vpage')}]", at(a, "km_hotnow")
    ins(a, f"vars_hot:; call hot_take; mov eax,[esi+0x148]; test eax,eax; jl. tune_out; cmp eax,{VARS_CELLS}; jae. vars_hot_all",
        f"call vars_cell; {var}; cmp eax,[edi]; jae. tune_out; cmp ecx,{VARS_ROW_DEL}; je. tune_out",
        # edx = the row of hot_values: of the chance, the colour, the icon, or the strength's cell
        f"lea edx,[ecx+{HOT_CHANCE}]; cmp ecx,3; jb vars_hot_row; mov edx,ds:[{ITEMX_SEL}]; lea edx,[ecx+edx*4-3]",
        f"movzx edx,byte [ebp+edx+{at(a, 'var_cells')}]; cmp edx,{len(ITEM_CELLS)}; jae. tune_out; add edx,{ROW_ITEM_CELL0}",
        f"vars_hot_row:; push eax; push ecx; cmp [ebp+{key}],{HOT_RANDOM}; jne vars_hot_std",
        "push edi; push edx; call vars_get; mov ecx,eax; pop edi; call hot_draw; pop edi; jmp vars_hot_set",
        # the preset's value; a variant that the preset does not have: what "Neue Variante" gives, with the usual look
        f"vars_hot_std:; sub esp,{VAR_W}; mov edi,esp; push eax; mov eax,ds:[{ITEMX_SEL}]; call vars_base; pop eax; cmp eax,[edi]; jb vars_hot_get",
        f"xor eax,eax; cmp ecx,3; jae vars_hot_get; lea eax,[ecx-1]; test ecx,ecx; jne vars_hot_have; mov eax,{VAR_CHANCE_NEW}; jmp vars_hot_have",
        f"vars_hot_get:; call vars_get", f"vars_hot_have:; add esp,{VAR_W}; {var}",
        "vars_hot_set:; pop ecx; pop edx; call vars_set; call vars_show; jmp. tune_out",
        f"vars_hot_all:; cmp [ebp+{key}],{HOT_STD}; jne. tune_out; mov eax,ds:[{ITEMX_SEL}]; jmp. hot_item")
    assert (VAR_LOOK_STD & 15, VAR_LOOK_STD >> 4) == (0, 1)

    # The value in row ecx of variant eax of the item at edi -> eax. Keeps the other registers.
    ins(a, f"vars_get:; imul eax,eax,{VAR_V}; lea eax,[edi+eax+{W0}]; cmp ecx,2; ja vars_get_str; je vars_get_size; test ecx,ecx; jne vars_get_color",
        "mov eax,[eax]; ret", "vars_get_color:; mov eax,[eax+4]; and eax,15; ret", "vars_get_size:; mov eax,[eax+4]; shr eax,4; ret",
        "vars_get_str:; mov eax,[eax+ecx*4-4]; ret")
    # The other way: eax into row ecx of variant edx; the chance in the steps of left and right (var_chance: the others
    # give and take; a single variant keeps its 100 %). Clobbers eax, ecx.
    ins(a, f"vars_set:; push esi; imul esi,edx,{VAR_V}; lea esi,[edi+esi+{W0}]; cmp ecx,2; ja vars_set_str; je vars_set_size; test ecx,ecx; jne vars_set_color",
        f"mov ecx,{100 // VAR_CHANCE_STEP}", "vars_set_step:; cmp [esi],eax; je vars_set_out; push eax; push edx; mov eax,edx; mov edx,1; jl vars_set_way; mov edx,-1",
        "vars_set_way:; call var_chance; pop edx; pop eax; dec ecx; jne vars_set_step; jmp vars_set_out",
        "vars_set_color:; and [esi+4],-16; or [esi+4],eax; jmp vars_set_out",
        "vars_set_size:; shl eax,4; and [esi+4],15; or [esi+4],eax; jmp vars_set_out",
        "vars_set_str:; mov [esi+ecx*4-4],eax", "vars_set_out:; pop esi; ret")

    # Item eax as the preset has it that the values came from (itml_base), expanded to edi (VAR_W bytes): the preset
    # stands in for the values meanwhile. ebx = GameParameters. Keeps every register.
    cells, block = 4 * len(ITEM_CELLS), VAR_BLOCK
    assert block % 4 == 0
    ins(a, f"vars_base:; pushad; sub esp,{cells + block}; lea esi,[ebx+{ITEM_CELL_VALUES}]; mov edi,esp; mov ecx,{cells // 4}; rep movsd",
        f"lea esi,[ebx+{var_block(0)}]; mov ecx,{block // 4}; rep movsd; push [ebx+{ITEM_PRESET_VALUE}]; push [ebx+{ITML_LAST}]",
        f"call itml_base; call itml_choose; mov eax,[esp+{cells + block + 8 + 28}]; mov edi,[esp+{cells + block + 8}]; call var_load",
        f"pop eax; mov [ebx+{ITML_LAST}],eax; pop eax; mov [ebx+{ITEM_PRESET_VALUE}],eax; mov esi,esp",
        f"lea edi,[ebx+{ITEM_CELL_VALUES}]; mov ecx,{cells // 4}; rep movsd; lea edi,[ebx+{var_block(0)}]; mov ecx,{block // 4}; rep movsd",
        f"add esp,{cells + block}; popad; ret")
