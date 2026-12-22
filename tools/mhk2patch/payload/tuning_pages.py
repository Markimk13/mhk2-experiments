"""The pages of the tuning class as the menu builds them: the tuning page with every preset, the
edit page and "Gegner". Their input is in tuning_input.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def limit_label(a, y_push_hex, y_push_text, eax_hex, eax_text, routine="tune_limit_text", size=0x100):
    """Adds the "Am Limit" label (an empty text while the values are not am Limit), or the label
    of another text routine (edx = buffer of `size` bytes, eax set by the given instruction).
    esi = menu, ebp = tune_T.
    The y is pushed after the text is made, so it must not be in eax, ecx or edx."""
    a.raw("81 EC " + _le(size), "sub         esp,%s" % _imm(size))
    a.raw("8B D4", "mov         edx,esp")
    a.raw(eax_hex, eax_text)
    a.call(routine)
    a.raw(y_push_hex, y_push_text)
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 " + _le(size), "add         esp,%s" % _imm(size))


def arrow_row(a, y_push_hex, y_push_text):
    """Adds an arrow item (like "Qualität") with the text at [esp]; the text buffer is 40h
    bytes at [esp], the y is pushed by the given instruction."""
    a.raw(y_push_hex, y_push_text)
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.raw("C7 00 03 00 00 00", "mov         dword ptr [eax],3")
    a.raw("83 C4 40", "add         esp,40h")


def esp_rm(reg, off):                 # ModRM, SIB and disp32 of [esp+off]
    return "%02X 24 %s" % (0x84 | reg << 3, _le(off))


def emit_page_builder(a):
    """The page builder behind Menu::SetPage (page_build): the tuning page with every preset, and
    the calls of the other pages' builders."""
    # In place of the last page builder that Menu::SetPage calls (ecx = menu,
    # [esp+4] = address of the page number; the menu's own page number is still the old
    # one): builds the tuning page, the pages "Kart", "Welt" and "Gegner" and the page of own
    # presets, and adds to the main menu, the name page and the championship page.
    # Any page that is built ends a renaming on the name page.
    a.label("page_build")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_store(a, "km_gsel", 0)                              # a new page: no cell of a table is open (grid.py)
    t_store(a, "km_gstate", GRID_NONE)
    t_mov(a, "eax", GP_POINTER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "page_build_flag")
    a.raw("83 A0 %s 00" % _le(OWN_FLAG), "and         dword ptr [eax+%08Xh],0" % OWN_FLAG)
    a.label("page_build_flag")
    a.raw("5D", "pop         ebp")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "main_build")
    a.raw("83 F8 %02X" % PAGE_NAME, "cmp         eax,%s" % _imm(PAGE_NAME))
    a.jcc_near("je", "name_build")
    a.raw("83 F8 %02X" % PAGE_CH, "cmp         eax,%s" % _imm(PAGE_CH))
    a.jcc_near("je", "ch_build")
    a.raw("83 F8 %02X" % PAGE_CHL, "cmp         eax,%s" % _imm(PAGE_CHL))
    a.jcc_near("je", "chl_build")
    a.raw("83 F8 %02X" % PAGE_CONF, "cmp         eax,%s" % _imm(PAGE_CONF))
    a.jcc_near("je", "conf_build")
    for page, label in ((PAGE_HS, "hs_build"), (PAGE_STATS, "stp_build"), (PAGE_ACH, "ach_build"), (0x1B, "trophy_build")):
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_near("je", label)
    a.raw("83 F8 %02X" % PAGE_MODE, "cmp         eax,%s" % _imm(PAGE_MODE))
    a.jcc_near("je", "mode_build")
    a.raw("83 F8 %02X" % PAGE_CHAMP, "cmp         eax,%s" % _imm(PAGE_CHAMP))
    a.jcc_near("je", "champ_build")
    a.raw("83 F8 %02X" % PAGE_CLASS, "cmp         eax,%s" % _imm(PAGE_CLASS))
    a.jcc_near("je", "class_build")
    for page, _, _ in SUB_PAGES:
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_near("je", {PAGE_CHARS: "chars_build", PAGE_ITEMD: "itemd_build", PAGE_ITEMX: "itemx_build"}.get(page, "sub_build"))
    a.raw("83 F8 %02X" % PAGE_ITML, "cmp         eax,%s" % _imm(PAGE_ITML))
    a.jcc_near("je", "itml_build")
    a.raw("83 F8 %02X" % PAGE_VARS, "cmp         eax,%s" % _imm(PAGE_VARS))
    a.jcc_near("je", "vars_build")
    a.raw("83 F8 %02X" % PAGE_FIGL, "cmp         eax,%s" % _imm(PAGE_FIGL))
    a.jcc_near("je", "figl_build")
    a.raw("83 F8 %02X" % PAGE_TUNING, "cmp         eax,%s" % _imm(PAGE_TUNING))
    a.jcc_near("jne", PAGE_BUILD_LAST)
    # The tuning page (1.13): the entries of PICK_ENTRIES (a name each, the one the values equal in
    # green; an empty own slot, and "Geändert" while the values equal a preset, are empty labels and
    # the own column closes up), the buttons, the headings, the values of the entry under the cursor
    # and its "Am Limit" line (empty here: pick_details fills them in), the title.
    # Frame: +0 the name (20h), +20h the text (80h), then the dwords below.
    PB_M, PB_CNT, PB_ITEM, PB_P = 0xA0, 0xA4, 0xA8, 0xAC      # tune_match; own entries shown; item; its preset
    PB = 0xB0

    pick_tab = tdisp(a, "pick_tab")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    a.call("tour_tune_page")
    a.raw("81 EC " + _le(PB), "sub         esp,%s" % _imm(PB))
    a.call("tune_match")
    a.raw("89 " + esp_rm(0, PB_M), "mov         dword ptr [esp+%08Xh],eax" % PB_M)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("89 " + esp_rm(0, PB_CNT), "mov         dword ptr [esp+%08Xh],eax" % PB_CNT)
    a.raw("89 " + esp_rm(0, PB_ITEM), "mov         dword ptr [esp+%08Xh],eax" % PB_ITEM)
    a.label("pick_build_entry")
    a.raw("8B " + esp_rm(1, PB_ITEM), "mov         ecx,dword ptr [esp+%08Xh]" % PB_ITEM)
    a.raw("0F B6 84 8D " + _le(pick_tab), "movzx       eax,byte ptr [ebp+ecx*4+%08Xh]" % pick_tab)
    a.raw("89 " + esp_rm(0, PB_P), "mov         dword ptr [esp+%08Xh],eax" % PB_P)
    a.raw("3D " + _le(PICK_CHANGED), "cmp         eax,%s" % _imm(PICK_CHANGED))
    a.jcc_short("jne", "pick_build_preset")
    a.raw("83 " + esp_rm(7, PB_M) + " FF", "cmp         dword ptr [esp+%08Xh],0FFFFFFFFh" % PB_M)
    a.jcc_near("jne", "pick_build_hidden")                # "Geändert" only while no preset matches
    a.raw("68 " + _le(TXT_PICK_CHANGED), "push        %s" % _imm(TXT_PICK_CHANGED))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp_short("pick_build_on")
    a.label("pick_build_preset")
    a.call("tune_preset_ptr")
    a.jcc_near("je", "pick_build_hidden")                 # an empty own slot
    a.raw("8B " + esp_rm(0, PB_P), "mov         eax,dword ptr [esp+%08Xh]" % PB_P)
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.raw("B9 " + _le(TXT_PICK), "mov         ecx,%s" % _imm(TXT_PICK))
    a.raw("8B " + esp_rm(0, PB_P), "mov         eax,dword ptr [esp+%08Xh]" % PB_P)
    a.raw("3B " + esp_rm(0, PB_M), "cmp         eax,dword ptr [esp+%08Xh]" % PB_M)
    a.jcc_short("jne", "pick_build_text")
    a.label("pick_build_on")                              # the values equal this one: green
    a.raw("B9 " + _le(TXT_PICK_ON), "mov         ecx,%s" % _imm(TXT_PICK_ON))
    a.label("pick_build_text")
    a.raw("8B C4", "mov         eax,esp")
    a.call("pick_format")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 28", "lea         eax,[esp+28h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B " + esp_rm(1, PB_ITEM), "mov         ecx,dword ptr [esp+%08Xh]" % PB_ITEM)   # its y: from the table,
    d = pick_tab + 2 & 0xFFFFFFFF
    a.raw("0F B7 84 8D " + _le(d), "movzx       eax,word ptr [ebp+ecx*4+%08Xh]" % d)    # in the own column the next row
    d = pick_tab + 1 & 0xFFFFFFFF
    a.raw("80 BC 8D %s 00" % _le(d), "cmp         byte ptr [ebp+ecx*4+%08Xh],0" % d)
    a.jcc_short("jne", "pick_build_y")
    a.raw("8B " + esp_rm(0, PB_CNT), "mov         eax,dword ptr [esp+%08Xh]" % PB_CNT)
    a.raw("6B C0 %02X" % PICK_Y_STEP, "imul        eax,eax,%s" % _imm(PICK_Y_STEP))
    a.raw("05 " + _le(PICK_Y0), "add         eax,%s" % _imm(PICK_Y0))
    a.raw("FF " + esp_rm(0, PB_CNT), "inc         dword ptr [esp+%08Xh]" % PB_CNT)
    a.label("pick_build_y")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 24", "lea         eax,[esp+24h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.jmp_short("pick_build_x")
    a.label("pick_build_hidden")                          # an empty label (not selectable)
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.label("pick_build_x")
    a.raw("8B " + esp_rm(1, PB_ITEM), "mov         ecx,dword ptr [esp+%08Xh]" % PB_ITEM)
    a.raw("0F B6 8C 8D " + _le(d), "movzx       ecx,byte ptr [ebp+ecx*4+%08Xh]" % d)
    dx = tdisp(a, "pick_x")
    a.raw("8B 84 8D " + _le(dx), "mov         eax,dword ptr [ebp+ecx*4+%08Xh]" % dx)
    a.call("st_last_x")
    a.raw("FF " + esp_rm(0, PB_ITEM), "inc         dword ptr [esp+%08Xh]" % PB_ITEM)
    a.raw("83 " + esp_rm(7, PB_ITEM) + " %02X" % PICK_N, "cmp         dword ptr [esp+%08Xh],%s" % (PB_ITEM, _imm(PICK_N)))
    a.jcc_near("jb", "pick_build_entry")
    a.raw("83 " + esp_rm(7, PB_CNT) + " 00", "cmp         dword ptr [esp+%08Xh],0" % PB_CNT)
    a.jcc_short("jne", "pick_build_buttons")
    a.raw("68 " + _le(TXT_PICK_NONE), "push        %s" % _imm(TXT_PICK_NONE))   # no own preset: "(leer)" in its place
    a.raw("8D 44 24 24", "lea         eax,[esp+24h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("item_setstr")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    bits = struct.unpack("<I", struct.pack("<f", PICK_Y0))[0]
    a.raw("C7 40 28 " + _le(bits), "mov         dword ptr [eax+28h],%s" % _imm(bits))
    a.label("pick_build_buttons")
    assert PICK_ITEM_RANDOM == PICK_ITEM_BACK + 1           # "Zufall" last in item order, first in the row
    for text_id, x in zip((TXT_PICK_EDIT, TXT_NEXT, TXT_BACK, TXT_PICK_RANDOM), PICK_X_BUTTONS + (PICK_X_RANDOM,)):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(PICK_Y_BUTTONS), "mov         edx,%s" % _imm(PICK_Y_BUTTONS))
        a.call("tune_button")
        bits = struct.unpack("<I", struct.pack("<f", x))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    heads = [(PICK_Y_HEAD, x) for x in PICK_X]
    assert PICK_ITEM_VALUES == PICK_ITEM_HEADS + len(heads)
    for k, (y, x) in enumerate(heads):
        a.raw("83 EC 1C", "sub         esp,1Ch")
        get_text(a, "68 " + _le(TXT_PICK_HEAD0 + k), "push        %s" % _imm(TXT_PICK_HEAD0 + k))
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
        a.raw("83 C4 1C", "add         esp,1Ch")
        bits = struct.unpack("<I", struct.pack("<f", x))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    for y in (PICK_Y_VALUES, PICK_Y_LIMIT):               # the entry's values and "Am Limit" line
        a.raw("6A 00", "push        0")
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("59", "pop         ecx")
    a.raw("B8 " + _le(TXT_TUNE_TITLE), "mov         eax,%s" % _imm(TXT_TUNE_TITLE))
    a.call("tune_title")
    # the cursor on the entry the values equal ("Geändert" if none: its byte is the low byte of -1)
    a.raw("8B " + esp_rm(0, PB_M), "mov         eax,dword ptr [esp+%08Xh]" % PB_M)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pick_build_find")
    a.raw("0F B6 94 8D " + _le(pick_tab), "movzx       edx,byte ptr [ebp+ecx*4+%08Xh]" % pick_tab)
    a.raw("38 C2", "cmp         dl,al")
    a.jcc_short("je", "pick_build_found")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PICK_N, "cmp         ecx,%s" % _imm(PICK_N))
    a.jcc_short("jb", "pick_build_find")
    a.raw("B9 " + _le(PICK_ITEM_NEXT), "mov         ecx,%s" % _imm(PICK_ITEM_NEXT))
    a.label("pick_build_found")
    a.raw("89 8E 48 01 00 00", "mov         dword ptr [esi+00000148h],ecx")
    t_mem(a, "89", 1, PICK_LAST, "mov         dword ptr %s,ecx")
    a.raw("83 8B %s FF" % _le(INFO_SHOWN), "or          dword ptr [ebx+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.call("tour_pick_build")
    a.raw("81 C4 " + _le(PB), "add         esp,%s" % _imm(PB))
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def emit_edit_page(a):
    """The edit page and the page "Gegner" (sub_build): one arrow item per value, the y of a row
    (sub_y), the title with the preset (edit_own, edit_title_text)."""
    # First row and the row behind the last of a page "Kart" (rows 1..7), "Welt" (8) or
    # "Gegner" (9). ecx = page. Returns ecx, edx (0, 0 for any other page). Keeps eax.
    a.label("sub_rows")
    for page, first, end in SUB_PAGES:
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_short("jne", "sub_rows_%X" % page)
        a.raw("B9 " + _le(first), "mov         ecx,%s" % _imm(first))
        a.raw("BA " + _le(end), "mov         edx,%s" % _imm(end))
        a.raw("C3", "ret")
        a.label("sub_rows_%X" % page)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("C3", "ret")

    X_VALUES, X_NAMES = (struct.unpack("<I", struct.pack("<f", x))[0] for x in (TUNE_X_VALUES, TUNE_X_NAMES))
    OPP_X_VALUES_I, OPP_X_NAMES_I = (struct.unpack("<I", struct.pack("<f", x))[0] for x in (OPP_X_VALUES, OPP_X_NAMES))

    # The text "Name: value" at edx becomes "value" (from behind the first ": "). Clobbers eax, ecx, edx.
    a.label("tune_cut_value")
    a.raw("8B CA", "mov         ecx,edx")
    a.label("tune_cut_value_find")
    a.raw("8A 01", "mov         al,byte ptr [ecx]")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("je", "tune_cut_value_done")
    a.raw("41", "inc         ecx")
    a.raw("3C 3A", "cmp         al,3Ah")
    a.jcc_short("jne", "tune_cut_value_find")
    a.raw("80 39 20", "cmp         byte ptr [ecx],20h")
    a.jcc_short("jne", "tune_cut_value_copy")
    a.raw("41", "inc         ecx")
    a.label("tune_cut_value_copy")
    a.raw("8A 01", "mov         al,byte ptr [ecx]")
    a.raw("88 02", "mov         byte ptr [edx],al")
    a.raw("41", "inc         ecx")
    a.raw("42", "inc         edx")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("jne", "tune_cut_value_copy")
    a.label("tune_cut_value_done")
    a.raw("C3", "ret")

    # The edit page (1Fh, "Kart": the eight values since 1.13) and the page "Gegner": one arrow item
    # per row (its value, right of the middle), then the buttons (the edit page: Speichern,
    # Umbenennen, Löschen, Zurücksetzen, Zurück in one row; "Gegner": Zurück), the "Am Limit" line,
    # the explanation of the selected row, one label per row (its name, right-aligned up to the
    # middle), on the edit page the captions "Kart" and "Welt", and the title. eax = the page.
    a.label("sub_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("8B D8", "mov         ebx,eax")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("8B F9", "mov         edi,ecx")
    a.label("sub_build_row")
    ins(a, "sub esp,128")                         # (a preset's name with its scale: tune_text_named)
    a.raw("8B C7", "mov         eax,edi")
    a.call("opp_item_map")                        # "Gegner": in the order of OPP_ITEM_ROWS
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_text")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_cut_value")
    a.raw("8B CB", "mov         ecx,ebx")      # y of the n-th row of the page
    a.call("sub_rows")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("2B C1", "sub         eax,ecx")
    a.call("sub_y")
    arrow_row(a, "50", "push        eax")
    ins(a, "add esp,64")                          # (arrow_row has freed 64)
    a.raw("50", "push        eax")                # a row hidden by "Pro Figur": a label (the keys skip it)
    a.raw("8B C7", "mov         eax,edi")
    a.call("opp_item_map")
    a.call("opp_hidden")
    a.raw("58", "pop         eax")
    a.jcc_short("jne", "sub_build_row_x")
    a.raw("C7 00 00 00 00 00", "mov         dword ptr [eax],0")
    a.label("sub_build_row_x")
    a.raw("B8 " + _le(X_VALUES), "mov         eax,%s" % _imm(X_VALUES))
    a.raw("83 FB %02X" % PAGE_OPP, "cmp         ebx,%s" % _imm(PAGE_OPP))
    a.jcc_short("jne", "sub_build_row_set")
    a.raw("B8 " + _le(OPP_X_VALUES_I), "mov         eax,%s" % _imm(OPP_X_VALUES_I))   # "Gegner": its own columns
    a.label("sub_build_row_set")
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("3B FA", "cmp         edi,edx")
    a.jcc_short("jb", "sub_build_row")
    a.raw("83 FB %02X" % PAGE_ITEMS, "cmp         ebx,%s" % _imm(PAGE_ITEMS))
    a.jcc_near("je", "sub_build_items")
    a.raw("83 FB %02X" % PAGE_ERW, "cmp         ebx,%s" % _imm(PAGE_ERW))
    a.jcc_near("je", "sub_build_tune")
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_near("jne", "sub_build_back")
    a.call("edit_own")                            # the edit page's buttons
    a.raw("8B F8", "mov         edi,eax")
    assert (EDIT_ITEM_SAVE, EDIT_ITEM_BACK) == (EDIT_ROWS, EDIT_ROWS + len(EDIT_BUTTONS) - 1)
    a.call("edit_btns")
    a.raw("BF " + _le(TUNE_Y_LIMIT["kart"]), "mov         edi,%s" % _imm(TUNE_Y_LIMIT["kart"]))   # (the text routine clobbers eax)
    a.jmp("sub_build_limit")
    a.label("sub_build_back")                     # "Gegner": "Figuren", "Zurück"
    # "Figuren" only while "Pro Figur" is on, right below it (in the place of the hidden "Tempo");
    # else an empty label, so the items keep their numbers (user, 2026-12-12)
    a.raw("B8 " + _le(OPP_ITEM_PERCHAR + 1), "mov         eax,%s" % _imm(OPP_ITEM_PERCHAR + 1))
    a.call("sub_y")
    a.raw("8B D0", "mov         edx,eax")
    t_mov(a, "eax", GP_POINTER)
    a.call("opp_perchar")
    a.raw("B8 " + _le(TXT_CHARS_BUTTON_PRESET), "mov         eax,%s" % _imm(TXT_CHARS_BUTTON_PRESET))     # "Alle Vorlagen"
    a.jcc_short("jne", "sub_build_chars_off")
    a.call("tune_button")
    a.jmp_short("sub_build_chars_done")
    a.label("sub_build_chars_off")
    a.raw("B8 " + _le(TXT_TUNING_HIDDEN), "mov         eax,%s" % _imm(TXT_TUNING_HIDDEN))
    a.call("tune_label")
    a.label("sub_build_chars_done")
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(TUNE_Y_BACK), "mov         edx,%s" % _imm(TUNE_Y_BACK))
    a.call("tune_button")
    a.raw("BF " + _le(TUNE_Y_LIMIT["opp"]), "mov         edi,%s" % _imm(TUNE_Y_LIMIT["opp"]))
    a.jmp("sub_build_limit")
    a.label("sub_build_items")                    # "Items" (#43): the button "Items", "Zurück"
    # the button "Items: <the chosen entry>" only while "Pro Item" is on, in the place of the hidden
    # "Spezial-Items"; else an empty label (#43 point 3)
    a.raw("B8 " + _le(ITEMS_ITEM_ROWS.index(ITEMS_HIDDEN_ROW)), "mov         eax,%s" % _imm(ITEMS_ITEM_ROWS.index(ITEMS_HIDDEN_ROW)))
    a.call("sub_y")
    a.raw("8B D0", "mov         edx,eax")
    t_mov(a, "eax", GP_POINTER)
    a.call("items_peritem")
    a.raw("B8 " + _le(TXT_CHARS_BUTTON_PRESET), "mov         eax,%s" % _imm(TXT_CHARS_BUTTON_PRESET))     # "Alle Vorlagen"
    a.jcc_short("jne", "sub_build_list_off")
    a.call("tune_button")
    a.jmp_short("sub_build_list_done")
    a.label("sub_build_list_off")
    a.raw("B8 " + _le(TXT_TUNING_HIDDEN), "mov         eax,%s" % _imm(TXT_TUNING_HIDDEN))
    a.call("tune_label")
    a.label("sub_build_list_done")
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(TUNE_Y_BACK), "mov         edx,%s" % _imm(TUNE_Y_BACK))
    a.call("tune_button")
    a.raw("BF " + _le(TUNE_Y_LIMIT["items"]), "mov         edi,%s" % _imm(TUNE_Y_LIMIT["items"]))
    a.jmp_short("sub_build_limit")
    a.label("sub_build_tune")                     # the tab "Tuning": "Alle Vorlagen", "Zurück"
    for text_id, y in ((TXT_CHARS_BUTTON_PRESET, TUNE_Y0 + TUNE_Y_STEP), (TXT_BACK, TUNE_Y_BACK)):
        ins(a, f"mov eax,{text_id}; mov edx,{y}; call tune_button")
    a.raw("BF " + _le(TUNE_Y_LIMIT["opp"]), "mov         edi,%s" % _imm(TUNE_Y_LIMIT["opp"]))
    a.label("sub_build_limit")
    limit_label(a, "57", "push        edi", "8B C3", "mov         eax,ebx")   # behind the buttons
    # the explanation of the selected row: empty here, page_update fills it in
    a.raw("BF " + _le(TUNE_Y_INFO["kart"]), "mov         edi,%s" % _imm(TUNE_Y_INFO["kart"]))
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_short("je", "sub_build_info")
    ins(a, f"cmp ebx,{PAGE_ERW}; je sub_build_info_erw")
    a.raw("BF " + _le(TUNE_Y_INFO["opp"]), "mov         edi,%s" % _imm(TUNE_Y_INFO["opp"]))
    a.raw("83 FB %02X" % PAGE_ITEMS, "cmp         ebx,%s" % _imm(PAGE_ITEMS))
    a.jcc_short("jne", "sub_build_info_opp")
    a.raw("BF " + _le(TUNE_Y_INFO["items"]), "mov         edi,%s" % _imm(TUNE_Y_INFO["items"]))
    ins(a, "jmp sub_build_info", "sub_build_info_opp:")
    t_mov(a, "eax", GP_POINTER)
    ins(a, f"call opp_perchar; jne sub_build_info; mov edi,{OPP_Y_INFO_ON}; jmp sub_build_info")
    a.label("sub_build_info_erw")
    a.raw("BF " + _le(TUNE_Y_INFO["erw"]), "mov         edi,%s" % _imm(TUNE_Y_INFO["erw"]))
    a.label("sub_build_info")
    a.raw("6A 00", "push        0")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    # the names of the rows: empty labels here, tune_names fills them in (as the explanation)
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("33 C0", "xor         eax,eax")
    a.label("sub_build_name")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    a.call("sub_y")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("B8 " + _le(X_NAMES), "mov         eax,%s" % _imm(X_NAMES))
    a.raw("83 FB %02X" % PAGE_OPP, "cmp         ebx,%s" % _imm(PAGE_OPP))
    a.jcc_short("jne", "sub_build_name_set")
    a.raw("B8 " + _le(OPP_X_NAMES_I), "mov         eax,%s" % _imm(OPP_X_NAMES_I))
    a.label("sub_build_name_set")
    a.call("st_last_x")
    a.raw("58", "pop         eax")
    a.raw("59", "pop         ecx")
    a.raw("40", "inc         eax")
    a.raw("47", "inc         edi")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("3B FA", "cmp         edi,edx")
    a.jcc_short("jb", "sub_build_name")
    t_mov(a, "eax", GP_POINTER)
    a.raw("83 88 %s FF" % _le(INFO_SHOWN), "or          dword ptr [eax+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_near("jne", "sub_build_opp_title")
    for k, n in enumerate((0, ROW_GRAVITY - 1)):          # the captions "Kart", "Welt" beside their first rows
        a.raw("83 EC 1C", "sub         esp,1Ch")
        get_text(a, "68 " + _le(TXT_EDIT_CAPTION0 + k), "push        %s" % _imm(TXT_EDIT_CAPTION0 + k))
        y = EDIT_Y0 + EDIT_Y_STEP * n + (EDIT_Y_GAP if n == ROW_GRAVITY - 1 else 0) + 6
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
        a.raw("83 C4 1C", "add         esp,1Ch")
        bits = struct.unpack("<I", struct.pack("<f", EDIT_X_CAPTION))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # the title: "<preset>"
    a.raw("8B D4", "mov         edx,esp")
    a.call("edit_title_text")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(SET_TITLE)
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp_short("sub_build_done")
    a.label("sub_build_opp_title")
    a.raw("B8 " + _le(TXT_ERW_TITLE), "mov         eax,%s" % _imm(TXT_ERW_TITLE))
    a.call("tune_title")
    a.label("sub_build_done")
    ins(a, f"cmp ebx,{PAGE_KART}; je sub_build_first; call tabs_build; jmp sub_build_cursor", "sub_build_first:; call edit_short")
    a.raw("C7 86 48 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000148h],0")
    a.label("sub_build_cursor")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The y of row n of page ebx (the edit page a little closer, with a gap before "Schwerkraft").
    # ("Gegner" has eight rows; "Figuren" is built by chars_build.)
    # Returns eax. Keeps the other registers.
    a.label("sub_y")
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_short("je", "sub_y_edit")
    a.raw("83 FB %02X" % PAGE_OPP, "cmp         ebx,%s" % _imm(PAGE_OPP))
    a.jcc_short("jne", "sub_y_items")
    t_tour(a, TOUR_CHARS)
    a.jcc_short("jae", "sub_y_opp")
    a.raw("83 F8 %02X" % (OPP_ITEM_PERCHAR + 1), "cmp         eax,%s" % _imm(OPP_ITEM_PERCHAR + 1))
    a.jcc_short("jb", "sub_y_rows")
    a.raw("48", "dec         eax")               # the walkthrough: up into the place of "Pro Figur",
    t_tour(a, TOUR_KARTS)                         # ... and of "Startplatz"
    a.jcc_short("jae", "sub_y_rows")
    a.raw("48", "dec         eax")
    a.jmp_short("sub_y_rows")
    a.label("sub_y_items")
    a.raw("83 F8 %02X" % 2, "cmp         eax,2")
    a.jcc_short("jne", "sub_y_rows")
    assert ITEMS_ITEM_ROWS.index(ROW_ITEM_SPECIAL) == 2
    a.raw("83 FB %02X" % PAGE_ITEMS, "cmp         ebx,%s" % _imm(PAGE_ITEMS))
    a.jcc_short("jne", "sub_y_rows")
    t_tour(a, TOUR_PERITEM)                       # "Items": into the place of "Pro Item"
    a.jcc_short("jae", "sub_y_rows")
    a.raw("48", "dec         eax")
    a.jmp_short("sub_y_rows")
    a.label("sub_y_opp")
    gap1, gap2 = OPP_ITEM_GAPS                    # "Gegner": closer rows, a gap above "Pro Figur", the resets below the explanation
    ins(a, f"cmp eax,{gap2}; jae sub_y_opp2; cmp eax,{gap1}; jae sub_y_opp1; imul eax,eax,{OPP_Y_STEP}; add eax,{OPP_Y0}; ret",
        f"sub_y_opp1:; imul eax,eax,{OPP_Y_STEP}; add eax,{OPP_Y0 + OPP_Y_GAP}; ret",
        f"sub_y_opp2:; imul eax,eax,{OPP_Y_STEP}; add eax,{OPP_Y_RESETS - gap2 * OPP_Y_STEP}; ret")
    a.label("sub_y_rows")
    a.raw("6B C0 %02X" % TUNE_Y_STEP, "imul        eax,eax,%s" % _imm(TUNE_Y_STEP))
    a.raw("05 " + _le(TUNE_Y0), "add         eax,%s" % _imm(TUNE_Y0))
    a.raw("C3", "ret")
    a.label("sub_y_edit")
    t_tour(a, TOUR_TUNE_ALL)                      # the walkthrough's two rows
    a.jcc_short("jae", "sub_y_whole")
    a.raw("6B C0 %02X" % EDIT_Y_STEP_SHORT, "imul        eax,eax,%s" % _imm(EDIT_Y_STEP_SHORT))
    a.raw("05 " + _le(EDIT_Y0_SHORT), "add         eax,%s" % _imm(EDIT_Y0_SHORT))
    a.raw("C3", "ret")
    a.label("sub_y_whole")
    a.raw("83 F8 %02X" % (ROW_GRAVITY - 1), "cmp         eax,%s" % _imm(ROW_GRAVITY - 1))
    a.jcc_short("jb", "sub_y_kart")
    a.raw("6B C0 %02X" % EDIT_Y_STEP, "imul        eax,eax,%s" % _imm(EDIT_Y_STEP))
    a.raw("05 " + _le(EDIT_Y0 + EDIT_Y_GAP), "add         eax,%s" % _imm(EDIT_Y0 + EDIT_Y_GAP))
    a.raw("C3", "ret")
    a.label("sub_y_kart")
    a.raw("6B C0 %02X" % EDIT_Y_STEP, "imul        eax,eax,%s" % _imm(EDIT_Y_STEP))
    a.raw("05 " + _le(EDIT_Y0), "add         eax,%s" % _imm(EDIT_Y0))
    a.raw("C3", "ret")

    # The five buttons of an edit page (the tuning class, "Figuren", the grid of "Items"): an own preset
    # (edi = its slot) has five, a built-in one (edi = -1) three. esi = menu, ebp = tune_T. Clobbers
    # eax, ecx, edx.
    a.label("edit_btns")
    for k, (text, (x_own, y_own), builtin) in enumerate(EDIT_BUTTONS):
        if builtin is None:
            a.raw("85 FF", "test        edi,edi")
            a.jcc_short("jns", "edit_btns_%d" % k)
            a.raw("6A 00", "push        0")       # a built-in preset: an empty label in its place
            a.raw("6A 00", "push        0")
            a.raw("8D 44 24 04", "lea         eax,[esp+4]")
            a.raw("50", "push        eax")
            a.raw("8B CE", "mov         ecx,esi")
            a.call(ADD_LABEL)
            a.raw("59", "pop         ecx")
            a.jmp_short("edit_btns_%d_done" % k)
            a.label("edit_btns_%d" % k)
            x_builtin, y_builtin = x_own, y_own
        else:
            x_builtin, y_builtin = builtin
        a.raw("B8 " + _le(TXT_EDIT_BUTTON0 + text), "mov         eax,%s" % _imm(TXT_EDIT_BUTTON0 + text))
        if k == 0:                                # an own preset: "Kopie speichern"
            a.raw("85 FF", "test        edi,edi")
            a.jcc_short("js", "edit_btns_%d_text" % k)
            a.raw("B8 " + _le(TXT_EDIT_COPY), "mov         eax,%s" % _imm(TXT_EDIT_COPY))
            a.label("edit_btns_%d_text" % k)
        a.raw("BA " + _le(y_own), "mov         edx,%s" % _imm(y_own))
        if y_builtin != y_own:
            a.raw("85 FF", "test        edi,edi")
            a.jcc_short("jns", "edit_btns_%d_y" % k)
            a.raw("BA " + _le(y_builtin), "mov         edx,%s" % _imm(y_builtin))
            a.label("edit_btns_%d_y" % k)
        a.call("tune_button")
        bits_own, bits_builtin = (struct.unpack("<I", struct.pack("<f", x))[0] for x in (x_own, x_builtin))
        a.raw("B8 " + _le(bits_own), "mov         eax,%s" % _imm(bits_own))
        if bits_builtin != bits_own:
            a.raw("85 FF", "test        edi,edi")
            a.jcc_short("jns", "edit_btns_%d_x" % k)
            a.raw("B8 " + _le(bits_builtin), "mov         eax,%s" % _imm(bits_builtin))
            a.label("edit_btns_%d_x" % k)
        a.call("st_last_x")
        a.label("edit_btns_%d_done" % k)
    a.raw("C3", "ret")

    # Do the values come from an own preset (TUNE_LAST a filled slot)? Returns eax = the slot, or
    # -1, and the flags of test eax,eax. ebp = tune_T. Clobbers ecx.
    a.label("edit_own")
    a.raw("53", "push        ebx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 E8 %02X" % len(TUNE_PRESETS), "sub         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.raw("83 F8 %02X" % OWN_SLOTS, "cmp         eax,%s" % _imm(OWN_SLOTS))
    a.jcc_short("jae", "edit_own_none")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("66 83 BC 0B %s 00" % _le(OWN_BASE + OWN_FILLED), "cmp         word ptr [ebx+ecx+%08Xh],0" % (OWN_BASE + OWN_FILLED))
    a.jcc_short("jne", "edit_own_done")
    a.label("edit_own_none")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.label("edit_own_done")
    a.raw("5B", "pop         ebx")
    a.raw("85 C0", "test        eax,eax")
    a.raw("C3", "ret")

    # The edit page's title: "<the preset the values equal>", or the one they came from
    # with "(geändert)"; an own preset's always has its own name. edx = buffer (100h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    # (figl_title and itml_title go on at edit_title_name and edit_title_add, with the same frame.)
    a.label("edit_title_text")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B FA", "mov         edi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 EC 7C", "sub         esp,7Ch")      # +0 the name (20h), +20h with "(geändert)" (5Ch)
    a.call("tune_match")
    ins(a, "push eax; call edit_own; pop eax")            # (pop keeps the flags)
    a.jcc_short("js", "edit_title_builtin")
    ins(a, f"cmp eax,[ebx+{TUNE_LAST}]; jne edit_title_changed", "edit_title_builtin:")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("js", "edit_title_changed")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.label("edit_title_name")                    # only the name (figl_title and itml_title too)
    a.raw("8B C4", "mov         eax,esp")
    a.raw("B9 " + _le(TXT_EDIT_TITLE), "mov         ecx,%s" % _imm(TXT_EDIT_TITLE))
    a.call("name_wide")
    a.jcc_short("jbe", "edit_title_print")
    a.raw("B9 " + _le(TXT_EDIT_TITLE_SMALL), "mov         ecx,%s" % _imm(TXT_EDIT_TITLE_SMALL))
    a.jmp_short("edit_title_print")
    a.label("edit_title_changed")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "edit_title_base")
    a.raw("B8 " + _le(TUNE_PRESET_DEFAULT), "mov         eax,%s" % _imm(TUNE_PRESET_DEFAULT))
    a.label("edit_title_base")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.label("edit_title_add")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("B9 " + _le(TXT_EDIT_CHANGED), "mov         ecx,%s" % _imm(TXT_EDIT_CHANGED))
    a.call("name_wide")
    a.jcc_short("jbe", "edit_title_format")
    a.raw("B9 " + _le(TXT_EDIT_CHANGED_SMALL), "mov         ecx,%s" % _imm(TXT_EDIT_CHANGED_SMALL))
    a.label("edit_title_format")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 28", "lea         eax,[esp+28h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8D 44 24 20", "lea         eax,[esp+20h]")
    a.raw("B9 " + _le(TXT_EDIT_TITLE), "mov         ecx,%s" % _imm(TXT_EDIT_TITLE))
    a.label("edit_title_print")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("83 C4 7C", "add         esp,7Ch")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # Is the name at eax wider than NAME_WIDE (name_width)? Returns "above" if so. ebp = tune_T. Keeps
    # every register. pick_format: the format ecx of an entry (TXT_PICK or TXT_PICK_ON) becomes the
    # smaller one for such a name.
    # name_wide_row: the same against NAME_WIDE_ROW.
    ins(a, f"name_wide_row:; pushad; mov esi,{NAME_WIDE_ROW}; jmp name_wide_sum", f"name_wide:; pushad; mov esi,{NAME_WIDE}",
        "name_wide_sum:")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("name_wide_next")
    a.raw("0F B6 10", "movzx       edx,byte ptr [eax]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "name_wide_done")
    d = tdisp(a, "name_widths")
    a.raw("0F B6 94 15 " + _le(d), "movzx       edx,byte ptr [ebp+edx+%08Xh]" % d)
    a.raw("03 CA", "add         ecx,edx")
    a.raw("40", "inc         eax")
    a.jmp_short("name_wide_next")
    a.label("name_wide_done")
    ins(a, "cmp ecx,esi")
    a.raw("61", "popad")                          # (keeps the flags)
    a.raw("C3", "ret")
    a.label("pick_format")
    a.call("name_wide")
    a.jcc_short("jbe", "pick_format_done")
    d = (TXT_PICK_SMALL - TXT_PICK) & 0xFFFFFFFF
    a.raw("81 C1 " + _le(d), "add         ecx,%s" % _imm(d))
    a.label("pick_format_done")
    a.raw("C3", "ret")


def emit_chars_page(a):
    """The page "Figuren" (chars_build, issue #41): "An", "Tempo", "Verbessert", "Größe" and "Stärke" of each
    character in columns, one row per character with its name, the row "Du" with only "Größe" and
    "Stärke", "Zurück", the explanation of the selected row."""
    # The page "Figuren" (ecx = menu, eax = the page): first the columns of CHARS_COLS ("An",
    # "Tempo", "Verbessert", "Größe", "Stärke"), seven each, the last two with an eighth, "Du" (the rows of
    # CHARS_ITEM_ROWS; the keys step down the first column, then the next), "Zurück", the "Am
    # Limit" line (always empty here), the explanation of the selected row, the eight names (empty
    # labels: chars_names fills them in), the headings and the title.
    X_COLS = [struct.unpack("<I", struct.pack("<f", x))[0] for x in CHARS_X_COLS]
    X_NAMES = struct.unpack("<I", struct.pack("<f", CHARS_X_NAMES))[0]
    a.label("chars_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    a.raw("BF " + _le(ROW_CHARSX0), "mov         edi,%s" % _imm(ROW_CHARSX0))   # ROW_CHARSX0 + the item
    a.label("chars_build_row")
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("8B C7", "mov         eax,edi")
    a.call("opp_item_map")                        # the row the item shows
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_text")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_cut_value")
    assert ROW_CHARSX0 <= 0x80
    a.raw("8D 47 %02X" % (-ROW_CHARSX0 & 0xFF), "lea         eax,[edi-%s]" % _imm(ROW_CHARSX0))   # the character
    char_of(a, "eax", "chars_build_mod")
    a.raw("6B C0 %02X" % TUNE_Y_STEP, "imul        eax,eax,%s" % _imm(TUNE_Y_STEP))
    a.raw("05 " + _le(TUNE_Y0), "add         eax,%s" % _imm(TUNE_Y0))
    arrow_row(a, "50", "push        eax")
    a.raw("B8 " + _le(X_COLS[0]), "mov         eax,%s" % _imm(X_COLS[0]))   # the x of its column
    for col in range(1, len(CHARS_COLS)):
        end = ROW_CHARSX0 + CHARS_COL_ITEMS[col]
        a.raw("81 FF " + _le(end), "cmp         edi,%s" % _imm(end))
        a.jcc_short("jb", "chars_build_x")
        a.raw("B8 " + _le(X_COLS[col]), "mov         eax,%s" % _imm(X_COLS[col]))
    a.label("chars_build_x")
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    end = ROW_CHARSX0 + len(CHARS_ITEM_ROWS)
    a.raw("81 FF " + _le(end), "cmp         edi,%s" % _imm(end))
    a.jcc_near("jb", "chars_build_row")
    t_mov(a, "ebx", GP_POINTER)
    a.call("figl_own")                            # the edit page's buttons, as the tuning class has them
    a.raw("8B F8", "mov         edi,eax")
    a.call("edit_btns")
    y = TUNE_Y_LIMIT["chars"]
    limit_label(a, "68 " + _le(y), "push        %s" % _imm(y),
                "B8 " + _le(PAGE_CHARS), "mov         eax,%s" % _imm(PAGE_CHARS))
    a.raw("6A 00", "push        0")                  # the explanation: page_update fills it in
    a.raw("68 " + _le(TUNE_Y_INFO["chars"]), "push        %s" % _imm(TUNE_Y_INFO["chars"]))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.raw("33 FF", "xor         edi,edi")             # the names: chars_names fills them in
    a.label("chars_build_name")
    a.raw("6A 00", "push        0")
    a.raw("6B C7 %02X" % TUNE_Y_STEP, "imul        eax,edi,%s" % _imm(TUNE_Y_STEP))
    a.raw("05 " + _le(TUNE_Y0), "add         eax,%s" % _imm(TUNE_Y0))
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("B8 " + _le(X_NAMES), "mov         eax,%s" % _imm(X_NAMES))
    a.call("st_last_x")
    a.raw("59", "pop         ecx")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHARS_NAMES, "cmp         edi,%s" % _imm(CHARS_NAMES))
    a.jcc_short("jb", "chars_build_name")
    for text, x in zip(TXT_CHARS_HEADS, X_COLS):      # the headings
        a.raw("83 EC 1C", "sub         esp,1Ch")
        get_text(a, "68 " + _le(text), "push        %s" % _imm(text))
        a.raw("68 " + _le(CHARS_Y_HEAD), "push        %s" % _imm(CHARS_Y_HEAD))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
        a.raw("83 C4 1C", "add         esp,1Ch")
        a.raw("B8 " + _le(x), "mov         eax,%s" % _imm(x))
        a.call("st_last_x")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # the title: "<the chosen preset>"
    a.raw("8B D4", "mov         edx,esp")
    a.call("figl_title")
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
