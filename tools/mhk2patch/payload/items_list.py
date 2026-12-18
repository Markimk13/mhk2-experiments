"""The settings per item of "Items" (#43 point 3): the choice of a preset (items_choose) and the edit
that makes it "Eigene" (items_edit), the list of presets (itml_build, itml_update: list_build and
list_input of the list of "Figuren"), the grid of the settings per item (itemd_build).
"""
import struct
from types import SimpleNamespace

from ..asm import _imm, _le
from ..consts import *
from .chars_list import LIST_FIELDS, list_build, list_input, preset_text
from .common import *
from .tuning_pages import arrow_row, limit_label

ITML_LIST = SimpleNamespace(
    p="itml", tab="itml_tab", xs="itml_x", nav="itml_nav", N=ITML_ITEMS, TXT_NAME0=TXT_ITML_NAME0, TXT_INFO0=TXT_ITML_INFO0,
    TXT_HEAD0=TXT_ITML_HEAD0, TXT_TITLE=TXT_ITML_TITLE, PRESET=ITEM_PRESET_VALUE, X=ITML_X, X_BUTTONS=FIGL_X_BUTTONS,
    Y_BUTTONS=FIGL_Y_BUTTONS, Y_HEAD=FIGL_Y_HEAD, Y_INFO=FIGL_Y_INFO, ITEM_EDIT=ITML_ITEM_EDIT, ITEM_BACK=ITML_ITEM_BACK,
    ITEM_HEADS=ITML_ITEM_HEADS, ITEM_INFO=ITML_ITEM_INFO, NAV_N=ITML_NAV_N, LAST_ITEM=FIGL_LAST_ITEM,
    choose="items_choose", PAGE=PAGE_ITML, PAGE_EDIT=PAGE_ITEMD, PAGE_BACK=PAGE_ITEMS, ITEM_BACK_TO=ITEMS_ITEM_LIST,
    RANDOM=ITML_RANDOM, PRESETS=len(ITEM_PRESETS))
assert sorted(vars(ITML_LIST)) == sorted(LIST_FIELDS)
CELLS_N = len(ITEM_CELLS)


def f32(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def emit_items_choose(a):
    """The chosen entry of "Items" (ITEM_PRESET_VALUE): items_edit, items_choose, items_load,
    items_keep_own, items_own_back, items_preset_text (model.items_choose, items_edit)."""
    # Before a row's new value is stored (tune_step): eax = the new value, edx = its address,
    # edi = row, ebx = GameParameters, ebp = tune_T. A cell of the grid that changes while a built-in
    # preset is chosen makes the choice "Eigene" (the cells keep the values). A row of "Alle Items"
    # writes that % of the item's own value into every cell of its column (item_from_pct); any cell that
    # changes makes it "Eigene" (model.items_set_all), and eax becomes the first item's value, which
    # tune_step stores. Keeps the other registers.
    a.label("items_edit")
    a.raw("83 FF %02X" % ROW_ITEM_CELL0, "cmp         edi,%s" % _imm(ROW_ITEM_CELL0))
    a.jcc_short("jb", "items_edit_done")
    a.raw("83 FF %02X" % ROW_ITEM_ALL0, "cmp         edi,%s" % _imm(ROW_ITEM_ALL0))
    a.jcc_short("jae", "items_edit_all")
    a.raw("3B 02", "cmp         eax,dword ptr [edx]")
    a.jcc_short("je", "items_edit_done")
    a.label("items_edit_own")
    a.raw("83 A3 %s 00" % _le(ITEM_PRESET_VALUE), "and         dword ptr [ebx+%08Xh],0" % ITEM_PRESET_VALUE)
    a.label("items_edit_done")
    a.raw("C3", "ret")
    a.label("items_edit_all")
    a.raw("83 FF %02X" % ROW_VALUE_LAST, "cmp         edi,%s" % _imm(ROW_VALUE_LAST))
    a.jcc_short("ja", "items_edit_done")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("56", "push        esi")
    a.raw("50", "push        eax")
    d = tdisp(a, "itemd_cells") - 2 * ROW_ITEM_CELL0 & 0xFFFFFFFF
    a.raw("0F B6 8C 7D " + _le(d), "movzx       ecx,byte ptr [ebp+edi*2+%08Xh]" % d)    # its column
    a.raw("33 F6", "xor         esi,esi")
    a.label("items_edit_all_next")
    d = tdisp(a, "itemd_cells")
    a.raw("0F B6 94 75 " + _le(d), "movzx       edx,byte ptr [ebp+esi*2+%08Xh]" % d)
    a.raw("3B D1", "cmp         edx,ecx")
    a.jcc_short("jne", "items_edit_all_skip")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    a.call("item_from_pct")
    a.raw("39 84 B3 " + _le(ITEM_CELL_VALUES), "cmp         dword ptr [ebx+esi*4+%08Xh],eax" % ITEM_CELL_VALUES)
    a.jcc_short("je", "items_edit_all_skip")
    a.raw("89 84 B3 " + _le(ITEM_CELL_VALUES), "mov         dword ptr [ebx+esi*4+%08Xh],eax" % ITEM_CELL_VALUES)
    a.raw("83 A3 %s 00" % _le(ITEM_PRESET_VALUE), "and         dword ptr [ebx+%08Xh],0" % ITEM_PRESET_VALUE)
    a.label("items_edit_all_skip")
    a.raw("46", "inc         esi")
    a.raw("83 FE %02X" % CELLS_N, "cmp         esi,%s" % _imm(CELLS_N))
    a.jcc_short("jb", "items_edit_all_next")
    a.raw("58", "pop         eax")
    a.raw("5E", "pop         esi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("8B 02", "mov         eax,dword ptr [edx]")
    a.raw("C3", "ret")

    # The value of cell esi at eax % of the game's, or eax itself where the game's value is 0 (the
    # shares, the special chances, "Liegezeit"; model.item_from_pct). ebp = tune_T. Keeps the other
    # registers.
    a.label("item_from_pct")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    std = cell_std(a)
    a.raw("0F BF 8C F5 " + _le(std), "movsx       ecx,word ptr [ebp+esi*8+%08Xh]" % std)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "item_from_pct_out")
    a.raw("0F AF C1", "imul        eax,ecx")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("99", "cdq")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.label("item_from_pct_out")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # The cell at the address edx in % of the game's value, rounded down, or itself where that is 0
    # (model.item_pct). ebx = GameParameters, ebp = tune_T. Returns eax; keeps the other registers.
    a.label("item_pct_of")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("8B 02", "mov         eax,dword ptr [edx]")
    a.raw("2B D3", "sub         edx,ebx")
    d = std - 2 * ITEM_CELL_VALUES & 0xFFFFFFFF                  # 4 bytes a cell, 8 a row
    a.raw("0F BF 8C 55 " + _le(d), "movsx       ecx,word ptr [ebp+edx*2+%08Xh]" % d)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "item_pct_of_out")
    a.raw("6B C0 64", "imul        eax,eax,64h")
    a.raw("99", "cdq")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.label("item_pct_of_out")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # Is every cell of column ecx at edx % of its item's own value (item_from_pct)?
    # ebx = GameParameters, ebp = tune_T. Returns "equal" if so. Clobbers eax.
    a.label("item_col_eq")
    a.raw("56", "push        esi")
    a.raw("33 F6", "xor         esi,esi")
    a.label("item_col_eq_next")
    d = tdisp(a, "itemd_cells")
    a.raw("0F B6 84 75 " + _le(d), "movzx       eax,byte ptr [ebp+esi*2+%08Xh]" % d)
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jne", "item_col_eq_skip")
    a.raw("8B C2", "mov         eax,edx")
    a.call("item_from_pct")
    a.raw("39 84 B3 " + _le(ITEM_CELL_VALUES), "cmp         dword ptr [ebx+esi*4+%08Xh],eax" % ITEM_CELL_VALUES)
    a.jcc_short("jne", "item_col_eq_out")
    a.label("item_col_eq_skip")
    a.raw("46", "inc         esi")
    a.raw("83 FE %02X" % CELLS_N, "cmp         esi,%s" % _imm(CELLS_N))
    a.jcc_short("jb", "item_col_eq_next")
    a.raw("3B F6", "cmp         esi,esi")                       # "equal"
    a.label("item_col_eq_out")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # Does row edi (a cell, or a row of "Alle Items") hold the game's value (every cell of the
    # column)? ebx = GameParameters, ebp = tune_T. Returns "equal" if so. Clobbers eax.
    a.label("itemx_std")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    d2 = tdisp(a, "itemd_cells") - 2 * ROW_ITEM_CELL0 & 0xFFFFFFFF
    a.raw("0F B6 8C 7D " + _le(d2), "movzx       ecx,byte ptr [ebp+edi*2+%08Xh]" % d2)
    d3 = cell_std(a) - 8 * ROW_ITEM_CELL0 & 0xFFFFFFFF           # the row's default
    a.raw("0F BF 94 FD " + _le(d3), "movsx       edx,word ptr [ebp+edi*8+%08Xh]" % d3)
    a.raw("83 FF %02X" % ROW_ITEM_ALL0, "cmp         edi,%s" % _imm(ROW_ITEM_ALL0))
    a.jcc_short("jae", "itemx_std_all")
    d4 = ITEM_CELL_VALUES - 4 * ROW_ITEM_CELL0 & 0xFFFFFFFF
    a.raw("39 94 BB " + _le(d4), "cmp         dword ptr [ebx+edi*4+%08Xh],edx" % d4)
    a.jmp_short("itemx_std_out")
    a.label("itemx_std_all")
    a.call("item_col_eq")
    a.label("itemx_std_out")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # Has item eax (0..7, or ITEMX_ALL) a strength other than the game's (model.item_changed)?
    # ebx = GameParameters, ebp = tune_T. Returns "not equal" if so. Clobbers eax.
    a.label("item_changed")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    assert ITEMX_STRIDE == 8
    a.raw("8D 34 C5 00 00 00 00", "lea         esi,[eax*8+00000000h]")
    a.label("item_changed_next")
    d5 = tdisp(a, "itemx_tab")
    a.raw("0F B6 BC 2E " + _le(d5), "movzx       edi,byte ptr [esi+ebp+%08Xh]" % d5)
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("je", "item_changed_out")                      # the end: "equal" (test of 0)
    a.raw("46", "inc         esi")
    a.call("itemx_std")
    a.jcc_short("je", "item_changed_next")
    a.label("item_changed_out")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # edx moves to the end (the 0) of the text at edx. Keeps the other registers.
    a.label("str_end")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "str_end_done")
    a.raw("42", "inc         edx")
    a.jmp_short("str_end")
    a.label("str_end_done")
    a.raw("C3", "ret")

    # The list's entry eax is chosen (0 "Eigene", k the built-in preset k): from "Eigene" onto a
    # preset the cells are kept as the own ones (items_keep_own), a preset's values go into the
    # cells (items_load); from a preset back on "Eigene" the own ones return (items_own_back).
    # ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("items_choose")
    a.raw("60", "pushad")
    a.raw("8B 93 " + _le(ITEM_PRESET_VALUE), "mov         edx,dword ptr [ebx+%08Xh]" % ITEM_PRESET_VALUE)
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jne", "items_choose_from")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "items_choose_out")                                 # "Eigene" again: nothing
    a.call("items_keep_own")
    a.jmp_short("items_choose_load")
    a.label("items_choose_from")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "items_choose_load")
    a.call("items_own_back")
    a.jmp_short("items_choose_out")
    a.label("items_choose_load")
    a.call("items_load")
    a.label("items_choose_out")
    a.raw("89 83 " + _le(ITEM_PRESET_VALUE), "mov         dword ptr [ebx+%08Xh],eax" % ITEM_PRESET_VALUE)
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The cells get the values of built-in preset eax (1..; table item_presets).
    # ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("items_load")
    a.raw("60", "pushad")
    a.raw("6B F0 %02X" % (2 * CELLS_N), "imul        esi,eax,%s" % _imm(2 * CELLS_N))
    a.raw("03 F5", "add         esi,ebp")
    a.raw("33 C9", "xor         ecx,ecx")
    disp = tdisp(a, "item_presets") - 2 * CELLS_N & 0xFFFFFFFF
    a.label("items_load_next")
    a.raw("0F BF 94 4E " + _le(disp), "movsx       edx,word ptr [esi+ecx*2+%08Xh]" % disp)
    a.raw("89 94 8B " + _le(ITEM_CELL_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],edx" % ITEM_CELL_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CELLS_N, "cmp         ecx,%s" % _imm(CELLS_N))
    a.jcc_short("jb", "items_load_next")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The cells become the own ones (ITEM_OWN_VALUES), or the own ones return into the cells.
    # ebx = GameParameters. Clobbers ecx, edx.
    for label, src, dst in (("items_keep_own", ITEM_CELL_VALUES, ITEM_OWN_VALUES),
                            ("items_own_back", ITEM_OWN_VALUES, ITEM_CELL_VALUES)):
        a.label(label)
        a.raw("33 C9", "xor         ecx,ecx")
        a.label(label + "_next")
        a.raw("8B 94 8B " + _le(src), "mov         edx,dword ptr [ebx+ecx*4+%08Xh]" % src)
        a.raw("89 94 8B " + _le(dst), "mov         dword ptr [ebx+ecx*4+%08Xh],edx" % dst)
        a.raw("41", "inc         ecx")
        a.raw("83 F9 %02X" % CELLS_N, "cmp         ecx,%s" % _imm(CELLS_N))
        a.jcc_short("jb", label + "_next")
        a.raw("C3", "ret")

    # A text with the chosen entry's name ("Items: Standard"): format eax into edx.
    preset_text(a, "items_preset_text", ITEM_PRESET_VALUE, TXT_ITML_NAME0)


def emit_itml_page(a):
    """The list of "Items" as the menu builds it (itml_build)."""
    list_build(a, ITML_LIST)


def emit_itml_input(a):
    """The list's input (itml_update, itml_target, itml_details)."""
    list_input(a, ITML_LIST)


def name_label(a):
    """A label with an item's name for the grid's row edi (TXT_ITEMD_NAME_FMT around the plain name of
    the text id in eax). esi = menu, ebp = tune_T. Clobbers eax, ecx, edx."""
    a.raw("81 EC 80 00 00 00", "sub         esp,80h")
    a.raw("50", "push        eax")                       # the plain name into +40h
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("8D 44 24 40", "lea         eax,[esp+40h]")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ITEMD_NAME_FMT), "push        %s" % _imm(TXT_ITEMD_NAME_FMT))
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("6B C7 %02X" % ITEMD_Y_STEP, "imul        eax,edi,%s" % _imm(ITEMD_Y_STEP))
    a.raw("05 " + _le(ITEMD_Y0), "add         eax,%s" % _imm(ITEMD_Y0))
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 80 00 00 00", "add         esp,80h")
    a.raw("B8 " + _le(f32(ITEMD_X_NAMES)), "mov         eax,%s" % _imm(f32(ITEMD_X_NAMES)))
    a.call("st_last_x")


def emit_itemd_page(a):
    """The grid of "Items" (itemd_build): the arrow cells of "Anteil" and "Spezial", a button
    "Stärken" per item and for "Alle Items", "Zurück", the "Am Limit" line (empty), the explanation,
    the names, the headings, the title. The line of a selected button (itemd_line)."""
    # ecx = menu, eax = the page. Items: the cells (ROW_ITEM_CELL0 + n, column by column; the keys
    # step down a column, then the next), the buttons "Stärken" (ITEMD_ITEM_STR0 + item), "Zurück",
    # the empty "Am Limit" line, the explanation (empty here: page_update fills it in), the nine
    # names, the headings, the title "Items: <entry>".
    cells = tdisp(a, "itemd_cells")
    xs = tdisp(a, "itemd_x")
    a.label("itemd_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("BF " + _le(ROW_ITEM_CELL0), "mov         edi,%s" % _imm(ROW_ITEM_CELL0))
    a.label("itemd_build_cell")
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_text")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_cut_value")
    d = cells - 2 * ROW_ITEM_CELL0 + 1 & 0xFFFFFFFF
    a.raw("0F B6 84 7D " + _le(d), "movzx       eax,byte ptr [ebp+edi*2+%08Xh]" % d)   # its item: the row on the page
    a.raw("6B C0 %02X" % ITEMD_Y_STEP, "imul        eax,eax,%s" % _imm(ITEMD_Y_STEP))
    a.raw("05 " + _le(ITEMD_Y0), "add         eax,%s" % _imm(ITEMD_Y0))
    arrow_row(a, "50", "push        eax")
    d = cells - 2 * ROW_ITEM_CELL0 & 0xFFFFFFFF
    a.raw("0F B6 8C 7D " + _le(d), "movzx       ecx,byte ptr [ebp+edi*2+%08Xh]" % d)   # its column
    a.raw("8B 84 8D " + _le(xs), "mov         eax,dword ptr [ebp+ecx*4+%08Xh]" % xs)
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % ROW_ITEMD_END, "cmp         edi,%s" % _imm(ROW_ITEMD_END))
    a.jcc_short("jb", "itemd_build_cell")
    a.raw("33 FF", "xor         edi,edi")             # the buttons "Stärken": "geändert" or "wie im Spiel"
    a.label("itemd_build_str")
    a.raw("8B C7", "mov         eax,edi")
    a.call("item_changed")
    a.raw("B8 " + _le(TXT_ITEMD_STR_STD), "mov         eax,%s" % _imm(TXT_ITEMD_STR_STD))
    a.jcc_short("je", "itemd_build_str_go")
    a.raw("B8 " + _le(TXT_ITEMD_STR_CHANGED), "mov         eax,%s" % _imm(TXT_ITEMD_STR_CHANGED))
    a.label("itemd_build_str_go")
    a.raw("6B D7 %02X" % ITEMD_Y_STEP, "imul        edx,edi,%s" % _imm(ITEMD_Y_STEP))
    a.raw("81 C2 " + _le(ITEMD_Y0), "add         edx,%s" % _imm(ITEMD_Y0))
    a.call("tune_button")
    a.raw("B8 " + _le(f32(ITEMD_X_COLS[2])), "mov         eax,%s" % _imm(f32(ITEMD_X_COLS[2])))
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % ITEMD_ROWS, "cmp         edi,%s" % _imm(ITEMD_ROWS))
    a.jcc_short("jb", "itemd_build_str")
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(TUNE_Y_BACK), "mov         edx,%s" % _imm(TUNE_Y_BACK))
    a.call("tune_button")
    y = TUNE_Y_LIMIT["itemd"]
    limit_label(a, "68 " + _le(y), "push        %s" % _imm(y),
                "B8 " + _le(PAGE_ITEMD), "mov         eax,%s" % _imm(PAGE_ITEMD))
    a.raw("6A 00", "push        0")                  # the explanation: page_update fills it in
    a.raw("68 " + _le(TUNE_Y_INFO["itemd"]), "push        %s" % _imm(TUNE_Y_INFO["itemd"]))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.raw("33 FF", "xor         edi,edi")             # the names (right-aligned) and "Alle Items"
    a.label("itemd_build_name")
    a.raw("8D 87 " + _le(TXT_ITEM_NAME0), "lea         eax,[edi+%08Xh]" % TXT_ITEM_NAME0)
    a.raw("83 FF %02X" % ITEMX_ALL, "cmp         edi,%s" % _imm(ITEMX_ALL))
    a.jcc_short("jne", "itemd_build_name_go")
    a.raw("B8 " + _le(TXT_ITEM_NAME_ALL), "mov         eax,%s" % _imm(TXT_ITEM_NAME_ALL))
    a.label("itemd_build_name_go")
    name_label(a)
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % ITEMD_ROWS, "cmp         edi,%s" % _imm(ITEMD_ROWS))
    a.jcc_short("jb", "itemd_build_name")
    for c in range(ITEMD_HEADS):                         # the headings
        a.raw("B8 " + _le(TXT_ITEMD_HEAD0 + c), "mov         eax,%s" % _imm(TXT_ITEMD_HEAD0 + c))
        a.raw("BA " + _le(ITEMD_Y_HEAD), "mov         edx,%s" % _imm(ITEMD_Y_HEAD))
        a.call("tune_label")
        a.raw("B8 " + _le(f32(ITEMD_X_COLS[c])), "mov         eax,%s" % _imm(f32(ITEMD_X_COLS[c])))
        a.call("st_last_x")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # the title: "Items: <the chosen entry>"
    a.raw("8B D4", "mov         edx,esp")
    a.raw("B8 " + _le(TXT_ITEMD_TITLE), "mov         eax,%s" % _imm(TXT_ITEMD_TITLE))
    a.call("items_preset_text")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(SET_TITLE)
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("83 8B %s FF" % _le(INFO_SHOWN), "or          dword ptr [ebx+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("C7 86 48 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000148h],0")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The explanation while a button "Stärken" is selected (from tune_info; ecx = its item, 0..7 or
    # ITEMX_ALL): TXT_ITEMD_LINE with the item's name and its strengths other than the game's, each
    # "Größe 200 %" (the row's text without its colon), ", " between them and a new line after the
    # third, or "alle Stärken wie im Spiel" (model.itemd_line). esi = menu, ebx = GameParameters,
    # ebp = tune_T. Frame: the line, the parts, a part, the name, then the dwords.
    LN_PARTS, LN_PART, LN_NAME, LN_N, LN_TAB, LN = 0x200, 0x380, 0x400, 0x440, 0x444, 0x448
    a.label("itemd_line")
    a.raw("60", "pushad")
    a.raw("81 EC " + _le(LN), "sub         esp,%s" % _imm(LN))
    a.raw("8D 81 " + _le(TXT_ITEM_NAME0), "lea         eax,[ecx+%08Xh]" % TXT_ITEM_NAME0)
    a.raw("83 F9 %02X" % ITEMX_ALL, "cmp         ecx,%s" % _imm(ITEMX_ALL))
    a.jcc_short("jne", "itemd_line_name")
    a.raw("B8 " + _le(TXT_ITEM_NAME_ALL), "mov         eax,%s" % _imm(TXT_ITEM_NAME_ALL))
    a.label("itemd_line_name")
    a.raw("C1 E1 03", "shl         ecx,3")
    assert ITEMX_STRIDE == 8
    a.raw("89 8C 24 " + _le(LN_TAB), "mov         dword ptr [esp+%08Xh],ecx" % LN_TAB)
    a.raw("83 A4 24 %s 00" % _le(LN_N), "and         dword ptr [esp+%08Xh],0" % LN_N)
    a.raw("C6 84 24 %s 00" % _le(LN_PARTS), "mov         byte ptr [esp+%08Xh],0" % LN_PARTS)
    a.raw("50", "push        eax")                       # the plain name
    a.raw("8D 84 24 " + _le(LN_NAME + 4), "lea         eax,[esp+%08Xh]" % (LN_NAME + 4))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.label("itemd_line_next")
    a.raw("8B 8C 24 " + _le(LN_TAB), "mov         ecx,dword ptr [esp+%08Xh]" % LN_TAB)
    d5 = tdisp(a, "itemx_tab")
    a.raw("0F B6 BC 29 " + _le(d5), "movzx       edi,byte ptr [ecx+ebp+%08Xh]" % d5)
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "itemd_line_end")
    a.raw("FF 84 24 " + _le(LN_TAB), "inc         dword ptr [esp+%08Xh]" % LN_TAB)
    a.call("itemx_std")
    a.jcc_short("je", "itemd_line_next")                 # the game's value: not in the line
    a.raw("8D 94 24 " + _le(LN_PARTS), "lea         edx,[esp+%08Xh]" % LN_PARTS)
    a.call("str_end")
    a.raw("8B 84 24 " + _le(LN_N), "mov         eax,dword ptr [esp+%08Xh]" % LN_N)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "itemd_line_part")
    a.raw("83 F8 03", "cmp         eax,3")
    a.jcc_short("jne", "itemd_line_comma")
    a.raw("C7 02 3C 62 72 3E", "mov         dword ptr [edx],3E72623Ch")      # "<br>"
    a.raw("83 C2 04", "add         edx,4")
    a.jmp_short("itemd_line_sep")
    a.label("itemd_line_comma")
    a.raw("66 C7 02 2C 20", "mov         word ptr [edx],202Ch")            # ", "
    a.raw("83 C2 02", "add         edx,2")
    a.label("itemd_line_sep")
    a.raw("C6 02 00", "mov         byte ptr [edx],0")
    a.label("itemd_line_part")
    a.raw("FF 84 24 " + _le(LN_N), "inc         dword ptr [esp+%08Xh]" % LN_N)
    a.raw("8B C7", "mov         eax,edi")                # the row's text ("Größe: 200 %") into the part
    a.raw("8D 94 24 " + _le(LN_PART), "lea         edx,[esp+%08Xh]" % LN_PART)
    a.call("tune_text")
    a.raw("8D 94 24 " + _le(LN_PARTS), "lea         edx,[esp+%08Xh]" % LN_PARTS)
    a.call("str_end")
    a.raw("8D 8C 24 " + _le(LN_PART), "lea         ecx,[esp+%08Xh]" % LN_PART)
    a.label("itemd_line_copy")                           # appended without its colon
    a.raw("8A 01", "mov         al,byte ptr [ecx]")
    a.raw("41", "inc         ecx")
    a.raw("3C 3A", "cmp         al,3Ah")
    a.jcc_short("je", "itemd_line_copy")
    a.raw("88 02", "mov         byte ptr [edx],al")
    a.raw("42", "inc         edx")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("jne", "itemd_line_copy")
    a.jmp("itemd_line_next")
    a.label("itemd_line_end")
    a.raw("83 BC 24 %s 00" % _le(LN_N), "cmp         dword ptr [esp+%08Xh],0" % LN_N)
    a.jcc_short("jne", "itemd_line_join")
    a.raw("68 " + _le(TXT_ITEMD_LINE_NONE), "push        %s" % _imm(TXT_ITEMD_LINE_NONE))
    a.raw("8D 84 24 " + _le(LN_PARTS + 4), "lea         eax,[esp+%08Xh]" % (LN_PARTS + 4))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.label("itemd_line_join")
    a.raw("8D 84 24 " + _le(LN_PARTS), "lea         eax,[esp+%08Xh]" % LN_PARTS)
    a.raw("50", "push        eax")
    a.raw("8D 84 24 " + _le(LN_NAME + 4), "lea         eax,[esp+%08Xh]" % (LN_NAME + 4))
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ITEMD_LINE), "push        %s" % _imm(TXT_ITEMD_LINE))
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["itemd"] + 1), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["itemd"] + 1))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 " + _le(LN), "add         esp,%s" % _imm(LN))
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_itemx_page(a):
    """The strengths of one item, or of "Alle Items" (itemx_build): a row per strength the item has
    (ITEMX_SEL, itemx_tab; empty labels in the rest of the ITEMX_SLOTS), "Zurück", the "Am Limit"
    line (empty), the explanation, the names, the title "Stärken: <item>"."""
    X_VALUES, X_NAMES = f32(TUNE_X_VALUES), f32(TUNE_X_NAMES)
    a.label("itemx_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("33 FF", "xor         edi,edi")
    a.label("itemx_build_row")
    a.raw("8D 47 %02X" % ROW_ITEMX0, "lea         eax,[edi+%s]" % _imm(ROW_ITEMX0))
    a.call("opp_item_map")                        # the row of slot edi, or -1
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jle", "itemx_build_empty")
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_text")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_cut_value")
    a.raw("6B C7 %02X" % TUNE_Y_STEP, "imul        eax,edi,%s" % _imm(TUNE_Y_STEP))
    a.raw("05 " + _le(TUNE_Y0), "add         eax,%s" % _imm(TUNE_Y0))
    arrow_row(a, "50", "push        eax")
    a.raw("B8 " + _le(X_VALUES), "mov         eax,%s" % _imm(X_VALUES))
    a.call("st_last_x")
    a.jmp_short("itemx_build_next")
    a.label("itemx_build_empty")                  # an empty label: the item has no more strengths
    a.raw("B8 " + _le(TXT_TUNING_HIDDEN), "mov         eax,%s" % _imm(TXT_TUNING_HIDDEN))
    a.raw("6B D7 %02X" % TUNE_Y_STEP, "imul        edx,edi,%s" % _imm(TUNE_Y_STEP))
    a.raw("81 C2 " + _le(TUNE_Y0), "add         edx,%s" % _imm(TUNE_Y0))
    a.call("tune_label")
    a.label("itemx_build_next")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % ITEMX_SLOTS, "cmp         edi,%s" % _imm(ITEMX_SLOTS))
    a.jcc_short("jb", "itemx_build_row")
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(TUNE_Y_BACK), "mov         edx,%s" % _imm(TUNE_Y_BACK))
    a.call("tune_button")
    y = TUNE_Y_LIMIT["itemx"]
    limit_label(a, "68 " + _le(y), "push        %s" % _imm(y),
                "B8 " + _le(PAGE_ITEMX), "mov         eax,%s" % _imm(PAGE_ITEMX))
    a.raw("6A 00", "push        0")                  # the explanation: page_update fills it in
    a.raw("68 " + _le(TUNE_Y_INFO["itemx"]), "push        %s" % _imm(TUNE_Y_INFO["itemx"]))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.raw("33 FF", "xor         edi,edi")             # the names: empty labels, tune_names fills them in
    a.label("itemx_build_name")
    a.raw("6A 00", "push        0")
    a.raw("6B C7 %02X" % TUNE_Y_STEP, "imul        eax,edi,%s" % _imm(TUNE_Y_STEP))
    a.raw("05 " + _le(TUNE_Y0), "add         eax,%s" % _imm(TUNE_Y0))
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.raw("B8 " + _le(X_NAMES), "mov         eax,%s" % _imm(X_NAMES))
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % ITEMX_SLOTS, "cmp         edi,%s" % _imm(ITEMX_SLOTS))
    a.jcc_short("jb", "itemx_build_name")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # the title: "Stärken: <item>"
    a.raw("A1 " + _le(ITEMX_SEL), "mov         eax,dword ptr ds:[%08Xh]" % ITEMX_SEL)
    a.raw("83 F8 %02X" % ITEMX_ALL, "cmp         eax,%s" % _imm(ITEMX_ALL))
    a.raw("8D 80 " + _le(TXT_ITEM_NAME0), "lea         eax,[eax+%08Xh]" % TXT_ITEM_NAME0)
    a.jcc_short("jne", "itemx_build_title")
    a.raw("B8 " + _le(TXT_ITEM_NAME_ALL), "mov         eax,%s" % _imm(TXT_ITEM_NAME_ALL))
    a.label("itemx_build_title")
    a.raw("50", "push        eax")                       # the plain name into +80h
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("8D 84 24 80 00 00 00", "lea         eax,[esp+00000080h]")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ITEMX_TITLE), "push        %s" % _imm(TXT_ITEMX_TITLE))
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(SET_TITLE)
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("83 8B %s FF" % _le(INFO_SHOWN), "or          dword ptr [ebx+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("C7 86 48 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000148h],0")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")
