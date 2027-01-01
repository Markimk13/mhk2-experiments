"""The keys R, Entf and C on the pages of the settings (user 2026-12-22): a value at random and the default one, for what is
selected. On a row or in a cell of a table only that value, on a tab or a button the whole tab as with its buttons "Zufall"
and "Standardwerte" (on an edit page only the second). C (user 2027-01-01) only in a cell of a table: its value for the whole column (hot_col).
The pages ask km_hotkey (rep_update) behind their
explanation: the tabs and edit pages hot_go, the lists of presets hot_list, the variants vars_hot (variants_page.py). A page
that does not ask, as the name page and the question page, does not know the keys. What R draws from: hot_values.
The hint under the title follows the cursor (user 2026-12-23): only the keys that do something there, and what Entf
brings back (hot_what). A new row with hot_values and a button of these pages need nothing more; a cell of the variants: vars_what.
"""
from ..consts import *
from .common import *
from .items_list import f32
from .ops import at, ins

SEL, ITEMS = "[esi+0x148]", "[esi+0x134]"
FIGL_WORDS = ROW_CHAR_TEMPO                 # the first row of a preset of "Fahrer"


def emit_hot_values(a):
    """The key of this frame (hot_take, hot_list), the draw (hot_draw), the default of a row (hot_default), the strengths of
    an item (hot_cells)."""
    # The key of this frame, taken: into km_hotnow and eax. C counts as none: a page with a table looks for it in km_hotkey before. ebp = tune_T.
    ins(a, f"hot_take:; mov eax,[ebp+{at(a, 'km_hotkey')}]; and eax,{HOT_RANDOM | HOT_STD}; mov [ebp+{at(a, 'km_hotkey')}],0; mov [ebp+{at(a, 'km_hotnow')}],eax; ret")
    # The same on a list of presets, with its hint: 0 also while nothing is selected.
    ins(a, f"hot_list:; call hot_show; call hot_take; cmp {SEL},0; jge hot_list_out; xor eax,eax", "hot_list_out:; ret")

    # One of the values of row edi (hot_values) other than ecx -> eax. Clobbers ecx, edx.
    ins(a, f"hot_draw:; push esi; movzx esi,word [ebp+edi*4+{at(a, 'hot_rows', -4)}]; lea esi,[ebp+esi*2+{at(a, 'hot_values')}]; xor edx,edx",
        f"hot_draw_find:; movsx eax,word [esi+edx*2]; cmp eax,ecx; je hot_draw_go; inc edx; movzx eax,word [ebp+edi*4+{at(a, 'hot_rows', -2)}]; cmp edx,eax; jb hot_draw_find",
        f"hot_draw_go:; movzx eax,word [ebp+edi*4+{at(a, 'hot_rows', -2)}]; call random_preset; movsx eax,word [esi+eax*2]; pop esi; ret")

    # The default of row edi -> eax: on an edit page the value of the preset that the values came from (what its button
    # "Zurücksetzen" brings back), else the game's. ebx = GameParameters. Clobbers ecx, edx.
    ins(a, f"hot_default:; push edi; cmp edi,{PRESET_VALUES}; ja hot_default_figl; mov ecx,edi; mov eax,[ebx+{TUNE_LAST}]; cmp eax,{PRESETS_ALL}; jae hot_default_row",
        "call tune_preset_ptr; je hot_default_back; movzx eax,word [edi+ecx*2-2]; jmp hot_default_out", "hot_default_back:; mov edi,ecx; jmp hot_default_row",
        f"hot_default_figl:; cmp edi,{ROW_CHAR_STR}; jae hot_default_str; cmp edi,{ROW_CHAR_TEMPO}; jb hot_default_row; cmp edi,{ROW_LAST}; ja hot_default_itml",
        f"mov ecx,edi; call figl_base; call figl_ptr; movsx eax,word [edi+ecx*2-{2 * FIGL_WORDS}]; cmp ecx,{ROW_CHAR_SIZE}; jb hot_default_out; and eax,255; jmp hot_default_out",
        f"hot_default_str:; mov ecx,edi; call figl_base; call figl_ptr; movzx eax,byte [edi+ecx*2-{2 * (FIGL_WORDS + ROW_CHAR_STR - ROW_CHAR_SIZE) - 1}]; jmp hot_default_out",
        f"hot_default_itml:; cmp edi,{ROW_ITEM_CELL0}; jb hot_default_row; cmp edi,{ROW_ITEM_LAST}; ja hot_default_row",
        f"mov ecx,edi; call itml_base; call itml_ptr; movsx eax,word [edi+ecx*2-{2 * ROW_ITEM_CELL0}]; jmp hot_default_out",
        f"hot_default_row:; movsx eax,word [ebp+edi*8+{at(a, 'tune_rows', -2)}]", "hot_default_out:; pop edi; ret")

    # The strengths of item edx (ITEMX_ALL: of all) in column ecx (-1: every one) as that preset of "Items" has them.
    # ebx = GameParameters. Keeps every register.
    ins(a, "hot_cells:; pushad; call itml_base; call itml_ptr; xor esi,esi",
        f"hot_cells_next:; movzx eax,byte [ebp+esi*2+{at(a, 'itemd_cells')}]; cmp eax,{ITEM_COL_SIZE}; jb hot_cells_skip; test ecx,ecx; js hot_cells_item; cmp eax,ecx; jne hot_cells_skip",
        f"hot_cells_item:; movzx eax,byte [ebp+esi*2+{at(a, 'itemd_cells', 1)}]; cmp edx,{ITEMX_ALL}; je hot_cells_take; cmp eax,edx; jne hot_cells_skip",
        f"hot_cells_take:; movsx eax,word [edi+esi*2]; mov [ebx+esi*4+{ITEM_CELL_VALUES}],eax",
        f"hot_cells_skip:; inc esi; cmp esi,{len(ITEM_CELLS)}; jb hot_cells_next; popad; ret")


def emit_hot_hint(a):
    """The hint under the title: hot_hint builds it, hot_show fills it in, hot_what says what stands there."""
    # The hint as the last item of the page, empty until the first hot_show. esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"hot_hint:; mov [ebp+{at(a, 'km_hotat')}],{INFO_NEW}; mov eax,{TXT_TUNING_HIDDEN}; mov edx,{HOT_Y}; call tune_label; mov eax,{f32(HOT_X)}; jmp. st_last_x")

    # In every frame of such a page: the hint anew when the cursor has moved. esi = menu, ebx = GameParameters,
    # ebp = tune_T. Keeps every register.
    ins(a, f"hot_show:; pushad; mov eax,{SEL}; cmp eax,[ebp+{at(a, 'km_hotat')}]; je hot_show_out; mov [ebp+{at(a, 'km_hotat')}],eax",
        "call hot_what; add eax,%d; sub esp,28" % TXT_HOT0)
    get_text(a, "50", "push        eax")
    ins(a, f"mov edx,eax; mov ecx,[esi+0x138]; sub ecx,{MENU_ITEM_SIZE - 8}; call str_setc; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, "add esp,28", "hot_show_out:; popad; ret")

    # What the keys do on the selected item -> eax = one of HOT_BACK, + HOT_R (0: neither does anything). It has to say what
    # hot_go, hot_list and vars_hot do. Clobbers ecx, edx, edi.
    ins(a, f"hot_what:; mov ecx,{SEL}; xor eax,eax; test ecx,ecx; jl hot_what_out; imul edx,ecx,{MENU_ITEM_SIZE}; add edx,{ITEMS}; cmp [edx],0; je hot_what_out",
        f"mov ecx,[esi+0x140]; cmp ecx,{PAGE_VARS}; je. vars_what; cmp ecx,{PAGE_CH}; je hot_what_ch; cmp ecx,{PAGE_CHL}; je hot_what_ch; cmp ecx,{PAGE_LV}; je hot_what_ch; cmp ecx,{PAGE_WK}; je hot_what_ch; cmp ecx,{PAGE_TP}; je hot_what_ch; cmp ecx,{PAGE_TR}; je. hot_what_ch_row; mov eax,{HOT_GAME + HOT_R}",
        *(f"cmp ecx,{p}; je hot_what_out" for p in (PAGE_TUNING, PAGE_FIGL, PAGE_ITML)),
        f"call tab_of; mov eax,{HOT_GAME + HOT_R}; je hot_what_out",
        # an edit page: R on a value only, Entf also on its buttons
        "call hot_from; push eax", f"mov eax,{SEL}; call tune_item_row; test eax,eax; jl hot_what_button; call hot_col; pop eax; jne hot_what_col; or eax,{HOT_R}", "hot_what_out:; ret", "hot_what_button:; pop eax; ret",
        # with C: texts of their own, in the order of HOT_BACK (eax = one of it, with or without HOT_R)
        f"hot_what_col:; shr eax,1; sub eax,{TXT_HOT0 + 1 - TXT_HOT_COL0}; ret",
        # the challenge pages: on the rows of the preset and the driver, the only arrow items there (ch_row_input), and on
        # the offers of Zufall (ch_offer_input) and of two players; the rows of "Regeln"
        f"hot_what_ch:; cmp ecx,{PAGE_CH}; je hot_what_ch_row; cmp {SEL},{CHL_ITEM_DRIVER}; je hot_what_row; cmp ecx,{PAGE_TP}; je hot_what_ch_two; cmp ecx,{PAGE_CHL}; jne hot_what_ch_out; cmp {SEL},{CHL_ITEM_PRESET}; je hot_what_row", "hot_what_ch_out:; ret", f"hot_what_ch_two:; cmp {SEL},{TP_ITEM_OFFER0}; jge hot_what_row; ret",
        f"hot_what_ch_row:; cmp [edx],3; je hot_what_row; cmp {SEL},{CH_ITEM_OFFER0}; jl. hot_what_out", f"hot_what_row:; mov eax,{HOT_GAME + HOT_R}; ret")
    assert HOT_R == 1

    # Does C do something in row eax? "equal": no, else ecx, edx = the first and the last row of its column (HOT_COLS). Not on "Aus" in the
    # column "An" (one driver stays on) and not on "Auto" of "Gleich schnell". ebx = GameParameters, ebp = tune_T. Keeps the other registers.
    ins(a, "hot_col:; push edi; xor edi,edi", f"hot_col_next:; movzx ecx,byte [ebp+edi*2+{at(a, 'hot_cols')}]; movzx edx,byte [ebp+edi*2+{at(a, 'hot_cols', 1)}]; cmp eax,ecx; jb hot_col_skip; cmp eax,edx; jbe hot_col_have",
        f"hot_col_skip:; inc edi; cmp edi,{len(HOT_COLS)}; jb hot_col_next; cmp eax,eax; jmp hot_col_out",
        f"hot_col_have:; cmp ecx,{ROW_CHAR_TEMPO}; jne hot_col_on; cmp [ebx+{CHARS_PRESET_VALUE}],{CHARS_EQUAL}; jmp hot_col_out",
        f"hot_col_on:; cmp ecx,{ROW_CHAR_ON}; jne hot_col_yes; cmp [ebx+eax*4+{CHAR_ON_VALUES - 4 * ROW_CHAR_ON}],0; jmp hot_col_out",
        "hot_col_yes:; test esp,esp", "hot_col_out:; pop edi; ret")

    # The preset that the values of an edit page came from (hot_default, "Zurücksetzen") -> eax = HOT_SAVED for an own one,
    # HOT_PRESET for a built-in one, also in place of one that is gone. Clobbers ecx.
    ins(a, f"hot_from:; mov ecx,[esi+0x140]; cmp ecx,{PAGE_KART}; je hot_from_tune; cmp ecx,{PAGE_CHARS}; je hot_from_figl; call itml_own; jmp hot_from_have",
        "hot_from_figl:; call figl_own; jmp hot_from_have", "hot_from_tune:; call edit_own",
        f"hot_from_have:; mov eax,{HOT_PRESET}; js hot_from_out; mov eax,{HOT_SAVED}", "hot_from_out:; ret")


def emit_hot_input(a):
    """What the keys do on the tabs and the edit pages (hot_go, jumped to from page_update) and with a whole item
    (hot_item). esi = menu, ebx = GameParameters, ebp = tune_T."""
    key = f"cmp [ebp+{at(a, 'km_hotnow')}],{HOT_RANDOM}"
    ins(a, f"hot_go:; cmp [ebp+{at(a, 'km_hotkey')}],{HOT_COL}; je. hot_go_col; call hot_take; mov eax,{SEL}; test eax,eax; jl. tune_out; imul edx,eax,{MENU_ITEM_SIZE}; add edx,{ITEMS}; cmp [edx],0; je. tune_out",
        "call tune_item_row; test eax,eax; jl. hot_button; mov edi,eax; call opp_hidden; je. tune_out",
        f"test edi,edi; je. hot_tune; cmp edi,{ROW_PERCHAR}; je. hot_figl; cmp edi,{ROW_ITEM_PERITEM}; je. hot_itml; {key}; jne hot_row_std",
        # R on a value: ecx = the one it has, in the row's own unit
        f"call tune_row_ptr; mov ecx,[edx]; cmp edi,{ROW_CHAR_STR}; jae hot_row_str; cmp edi,{ROW_CHAR_SIZE}; jb hot_row_draw; cmp edi,{ROW_SIZE_DU}; jbe hot_row_size",
        f"cmp edi,{ROW_ITEM_ALL0}; jb hot_row_draw; cmp edi,{ROW_VALUE_LAST}; ja hot_row_draw; call item_pct_of; mov ecx,eax; jmp hot_row_draw",
        "hot_row_str:; shr ecx,8", "hot_row_size:; and ecx,255", "hot_row_draw:; call hot_draw; jmp hot_row_set",
        # Entf: its default; a row of "Alle Items": its whole column
        f"hot_row_std:; cmp edi,{ROW_ITEM_ALL0}; jb hot_row_default; cmp edi,{ROW_VALUE_LAST}; ja hot_row_default",
        f"movzx ecx,byte [ebp+edi*2+{at(a, 'itemd_cells', -2 * ROW_ITEM_CELL0)}]; mov edx,{ITEMX_ALL}; call hot_cells; jmp hot_row_show",
        "hot_row_default:; call hot_default",
        # (as tune_step with its new value)
        "hot_row_set:; call tune_row_ptr; call chars_keep_one; call items_edit; call size_join; mov [edx],eax",
        "hot_row_show:; call lists_changed; call tune_refresh; call play_toggle; jmp. tune_out")

    # C: the value of the selected cell into every row of its column. "Größe" and "Stärke" share a dword (size_join).
    ins(a, f"hot_go_col:; call hot_take; mov eax,{SEL}; call tune_item_row; test eax,eax; jl. tune_out; call hot_col; je. tune_out; mov edi,eax; push edx; push ecx",
        f"call tune_row_ptr; mov eax,[edx]; cmp edi,{ROW_CHAR_STR}; jae hot_go_col_str; cmp edi,{ROW_CHAR_SIZE}; jb hot_go_col_have; cmp edi,{ROW_SIZE_DU}; jbe hot_go_col_size; jmp hot_go_col_have",
        "hot_go_col_str:; shr eax,8", "hot_go_col_size:; and eax,255", "hot_go_col_have:; pop edi; mov ecx,eax",
        "hot_go_col_next:; mov eax,ecx; call tune_row_ptr; call size_join; mov [edx],eax; inc edi; cmp edi,[esp]; jbe hot_go_col_next; pop edi; jmp. hot_row_show")

    # The row of a preset: R a built-in one, as the list's "Zufall" (switched on with it), Entf what "Standardwerte" of the tab
    # does with this row. Changed values are kept, as when left and right step away from them (tab_step).
    ins(a, f"hot_tune:; call erw_tune_open; jne. tune_out; call tune_match; test eax,eax; jns hot_tune_go; call keep_tune",
        f"hot_tune_go:; {key}; jne hot_tune_std; call tune_random; jmp. hot_preset_show",
        f"hot_tune_std:; mov [ebp+{at(a, 'km_tab')}],{TAB_TUNE}; call erw_std; jmp. hot_preset_show")
    for p, preset, switch, on, page, item in (("figl", CHARS_PRESET_VALUE, PERCHAR_VALUE, PERCHAR_ON, PAGE_OPP, OPP_ITEM_PERCHAR),
                                              ("itml", ITEM_PRESET_VALUE, ITEM_PERITEM_VALUE, 1, PAGE_ITEMS, ITEMS_ITEM_PERITEM)):
        ins(a, f"hot_{p}:; push [ebx+{switch}]; {key}; mov [ebx+{switch}],0; jne hot_{p}_done; mov [ebx+{switch}],{on}",
            f"mov edx,[ebx+{preset}]; test edx,edx; jne hot_{p}_draw; call keep_{p}",
            f"hot_{p}_draw:; dec edx; call {p}_n; call random_preset; inc eax; call {p}_choose",
            f"hot_{p}_done:; pop ecx; cmp ecx,[ebx+{switch}]; je. hot_preset_show")
        open_page(a, page)                                     # switched on or off: other rows
        select_item(a, item)
        ins(a, "jmp. hot_preset_show")
    ins(a, f"hot_preset_show:; mov [ebx+{INFO_SHOWN}],{INFO_NEW}; call tune_refresh; call play_toggle; jmp. tune_out")

    # No row. On a tab: its button "Zufall" or "Standardwerte" with its question, then the cursor where it was (km_hotsel).
    ins(a, f"hot_button:; call tab_of; jne hot_edit; mov ecx,{SEL}; inc ecx; mov [ebp+{at(a, 'km_hotsel')}],ecx",
        f"mov ecx,[ebp+{at(a, 'km_hotnow')}]; add ecx,{TAB_RANDOM - HOT_RANDOM}; jmp. tab_button_all")
    assert TAB_STD - TAB_RANDOM == HOT_STD - HOT_RANDOM
    # On an edit page: only Entf, its button "Zurücksetzen"; on the button of an item in the grid of "Items" and on the
    # page of its strengths that item.
    ins(a, f"hot_edit:; {key}; je. tune_out; mov ecx,[esi+0x140]; cmp ecx,{PAGE_ITEMX}; jne hot_edit_grid; mov eax,ds:[{ITEMX_SEL}]; jmp. hot_item",
        f"hot_edit_grid:; xor eax,eax; cmp ecx,{PAGE_KART}; je hot_edit_list; inc eax; cmp ecx,{PAGE_CHARS}; je hot_edit_list; inc eax; cmp ecx,{PAGE_ITEMD}; jne. tune_out",
        f"mov ecx,{SEL}; sub ecx,{ITEMD_ITEM_STR0}; cmp ecx,{ITEMD_ROWS}; jae hot_edit_list; mov eax,ecx; jmp hot_item",
        f"hot_edit_list:; mov [ebx+{OWN_LIST}],eax; call lst_item0; mov ecx,{SEL}; sub ecx,eax; cmp ecx,{len(EDIT_BUTTONS)}; jae. tune_out",
        "push ecx; call lst_reset; call play_toggle; pop eax; call lst_edit; jmp. tune_out")
    assert (OWN_LIST_FIGL, OWN_LIST_ITML) == (1, 2)

    # Item eax (ITEMX_ALL: the strengths of all) as the preset has it that the values came from, with its variants once these are open,
    # else its strengths; then the page anew, the cursor where it was ("Zurück" when "Neue Variante" is gone).
    ins(a, f"hot_item:; cmp eax,{ITEMX_ALL}; je hot_item_cells")
    t_tour(a, TOUR_VARS)
    ins(a, f"jb hot_item_cells; sub esp,{VAR_W}; mov edi,esp; call vname_base; call vars_base; call var_save; add esp,{VAR_W}; jmp hot_item_page",
        "hot_item_cells:; mov edx,eax; or ecx,-1; call hot_cells; call itml_match",
        f"hot_item_page:; push {SEL}; push [esi+0x140]; mov ecx,esi")
    a.call(PAGE_SET)
    ins(a, f"pop eax; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,{ITEMS}; cmp [ecx],0; jne hot_item_sel; mov eax,{VARS_ITEM_BACK}",
        f"hot_item_sel:; mov {SEL},eax; call play_toggle; jmp. tune_out")
