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
    # edi = row, ebx = GameParameters. A cell of the grid that changes while a built-in preset is
    # chosen makes the choice "Eigene" (the cells keep the values). Keeps every register.
    a.label("items_edit")
    a.raw("83 FF %02X" % ROW_ITEM_CELL0, "cmp         edi,%s" % _imm(ROW_ITEM_CELL0))
    a.jcc_short("jb", "items_edit_done")
    a.raw("83 FF %02X" % ROW_ITEM_LAST, "cmp         edi,%s" % _imm(ROW_ITEM_LAST))
    a.jcc_short("ja", "items_edit_done")
    a.raw("3B 02", "cmp         eax,dword ptr [edx]")
    a.jcc_short("je", "items_edit_done")
    a.raw("83 A3 %s 00" % _le(ITEM_PRESET_VALUE), "and         dword ptr [ebx+%08Xh],0" % ITEM_PRESET_VALUE)
    a.label("items_edit_done")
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


def emit_itemd_page(a):
    """The grid of "Items" (itemd_build): one arrow item per cell, "Zurück", the "Am Limit" line
    (empty), the explanation of the selected cell, the items' names, the headings, the title."""
    # ecx = menu, eax = the page. Items: the cells (ROW_ITEM_CELL0 + n, column by column; the keys
    # step down a column, then the next), "Zurück", the empty "Am Limit" line, the explanation (empty
    # here: page_update fills it in), the eight names, the headings, the title "Items: <entry>".
    cells = tdisp(a, "itemd_cells")
    xs = tdisp(a, "itemd_x")
    a.label("itemd_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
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
    a.raw("83 FF %02X" % (ROW_ITEM_LAST + 1), "cmp         edi,%s" % _imm(ROW_ITEM_LAST + 1))
    a.jcc_short("jb", "itemd_build_cell")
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
    a.raw("33 FF", "xor         edi,edi")             # the names (each text right-aligned, the name in it)
    a.label("itemd_build_name")
    a.raw("6B D7 %02X" % ITEMD_Y_STEP, "imul        edx,edi,%s" % _imm(ITEMD_Y_STEP))
    a.raw("81 C2 " + _le(ITEMD_Y0 + ITEMD_NAME_DY), "add         edx,%s" % _imm(ITEMD_Y0 + ITEMD_NAME_DY))
    a.raw("8D 87 " + _le(TXT_ITEM_NAME0), "lea         eax,[edi+%08Xh]" % TXT_ITEM_NAME0)
    a.call("tune_label")
    a.raw("B8 " + _le(f32(ITEMD_X_NAMES)), "mov         eax,%s" % _imm(f32(ITEMD_X_NAMES)))
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % ITEMS_N, "cmp         edi,%s" % _imm(ITEMS_N))
    a.jcc_short("jb", "itemd_build_name")
    for c in range(len(ITEM_COLS)):                     # the headings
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
    t_mov(a, "eax", GP_POINTER)
    a.raw("83 88 %s FF" % _le(INFO_SHOWN), "or          dword ptr [eax+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("C7 86 48 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000148h],0")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")
