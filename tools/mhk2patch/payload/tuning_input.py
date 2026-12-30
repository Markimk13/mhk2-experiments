"""The input of the tuning class's pages: the rows of the edit page and of "Gegner", the tuning
page's cursor, the edit page's buttons. Also the name labels of the settings page's rows.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_rows_refresh(a):
    """The rows of the edit page, of "Gegner" and of the settings page: an item shows its text
    again (tune_settext, tune_refresh), the explanation and the name labels follow the
    selection (tune_info, tune_names, opt_names), left / right change a value (tune_change, tune_step)."""
    # Which row does an item of the current page show? eax = item, esi = menu.
    # Returns eax = the row (0 "Vorlage", 1..11 the values; "Gegner" in the order of
    # OPP_ITEM_ROWS) or -1. Clobbers ecx, edx.
    a.label("tune_item_row")
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    a.raw("83 F9 %02X" % PAGE_TUNING, "cmp         ecx,%s" % _imm(PAGE_TUNING))
    a.jcc_near("je", "tune_item_row_tuning")
    a.call("sub_rows")
    a.raw("03 C1", "add         eax,ecx")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jl", "tune_item_row_none")       # no item selected (-1)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jge", "tune_item_row_none")
    a.jmp("opp_item_map")                         # "Gegner": in the order of OPP_ITEM_ROWS
    # The row of "Gegner" that its item n shows: eax = 9 + n -> eax = OPP_ITEM_ROWS[n]; of
    # "Fahrer": eax = ROW_CHARSX0 + n -> CHARS_ITEM_ROWS[n]; any other row stays. Keeps the other registers.
    a.label("opp_item_map")
    a.raw("83 F8 %02X" % ROW_OPP, "cmp         eax,%s" % _imm(ROW_OPP))
    a.jcc_short("jb", "opp_item_map_done")
    assert ITEMS_ITEM_ROWS[-1] == ROW_ITEM_PERITEM - 1 and max(ITEMS_ITEM_ROWS) == ROW_ITEM_PERITEM
    a.raw("83 F8 %02X" % ROW_ITEM_PERITEM, "cmp         eax,%s" % _imm(ROW_ITEM_PERITEM))
    a.jcc_short("jbe", "opp_item_map_go")
    # the details page of "Items" (sub rows ROW_ITEMX0 + k): the k-th row of the chosen item
    # (itemx_tab), or -1 where it has no more
    a.raw("83 F8 %02X" % ROW_ITEMX0, "cmp         eax,%s" % _imm(ROW_ITEMX0))
    a.jcc_short("jb", "opp_item_map_done")
    a.raw("83 F8 %02X" % (ROW_ITEMX0 + ITEMX_SLOTS), "cmp         eax,%s" % _imm(ROW_ITEMX0 + ITEMX_SLOTS))
    a.jcc_short("jae", "opp_item_map_edit")
    a.raw("55", "push        ebp")
    a.raw("51", "push        ecx")
    a.call("tune_base")
    a.raw("8B 0D " + _le(ITEMX_SEL), "mov         ecx,dword ptr ds:[%08Xh]" % ITEMX_SEL)
    a.raw("8D 0C C8", "lea         ecx,[eax+ecx*8]")
    assert ITEMX_STRIDE == 8
    disp = tdisp(a, "itemx_tab") - ROW_ITEMX0 & 0xFFFFFFFF
    a.raw("0F B6 84 0D " + _le(disp), "movzx       eax,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "opp_item_map_done")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.jmp_short("opp_item_map_done")
    # the page "Gegner" (sub rows ROW_OPPX0 + n): OPP_ITEM_ROWS[n]
    a.label("opp_item_map_edit")
    assert ROW_OPPX0 == ROW_ITEMX0 + ITEMX_SLOTS
    a.raw("83 F8 %02X" % (ROW_OPPX0 + OPP_ROWS), "cmp         eax,%s" % _imm(ROW_OPPX0 + OPP_ROWS))
    a.jcc_short("jae", "opp_item_map_chars")
    ins(a, f"push ebp; call tune_base; movzx eax,byte [ebp+eax+{at(a, 'opp_item_rows', -ROW_OPPX0)}]; pop ebp; jmp opp_item_map_done")
    a.label("opp_item_map_chars")                 # the page "Fahrer" (sub rows ROW_CHARSX0 + n)
    assert ROW_CHARSX0 == ROW_OPPX0 + OPP_ROWS
    a.raw("55", "push        ebp")
    a.call("tune_base")
    disp = tdisp(a, "chars_item_rows") - ROW_CHARSX0 & 0xFFFFFFFF
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.raw("5D", "pop         ebp")
    a.jmp_short("opp_item_map_done")
    a.label("opp_item_map_go")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    disp = tdisp(a, "items_item_rows") - ROW_OPP & 0xFFFFFFFF
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.raw("5D", "pop         ebp")
    a.label("opp_item_map_done")
    a.raw("C3", "ret")
    a.label("tune_item_row_tuning")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "tune_item_row_done")
    a.label("tune_item_row_none")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.label("tune_item_row_done")
    a.raw("C3", "ret")

    # The item shows its text again (after a value changed), on any of the pages.
    # eax = item, esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_settext")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("81 EC " + _le(OWN_VALUES_BUF), "sub         esp,%s" % _imm(OWN_VALUES_BUF))
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_item_row")
    a.raw("50", "push        eax")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("tune_text")
    a.raw("58", "pop         eax")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jl", "tune_settext_set")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_cut_value")
    a.label("tune_settext_set")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 " + _le(OWN_VALUES_BUF), "add         esp,%s" % _imm(OWN_VALUES_BUF))
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # Every arrow item of the current page shows its text again (they are the first items).
    # esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_refresh")
    a.raw("57", "push        edi")
    a.raw("33 FF", "xor         edi,edi")
    a.label("tune_refresh_next")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jl", "tune_refresh_done")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_settext")
    a.raw("47", "inc         edi")
    a.jmp_short("tune_refresh_next")
    a.label("tune_refresh_done")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["tuning"]), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["tuning"]))   # the "Am Limit" label
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    for name, page in (("erw", PAGE_ERW), ("kart", PAGE_KART), ("opp", PAGE_OPP), ("chars", PAGE_CHARS), ("items", PAGE_ITEMS),
                       ("reset", PAGE_RESET), ("itemd", PAGE_ITEMD), ("itemx", PAGE_ITEMX)):
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_short("jne", "tune_refresh_not_" + name)
        a.raw("B8 " + _le(TUNE_LIMIT_ITEM[name]), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM[name]))
        a.label("tune_refresh_not_" + name)
    a.label("tune_refresh_limit")
    a.raw("50", "push        eax")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8B D4", "mov         edx,esp")
    a.raw("8B 86 40 01 00 00", "mov         eax,dword ptr [esi+00000140h]")
    a.call("tune_limit_text")
    a.raw("8B 84 24 00 01 00 00", "mov         eax,dword ptr [esp+00000100h]")
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_CHARS, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_CHARS))
    a.jcc_short("jne", "tune_refresh_itemd")
    a.raw("8B D4", "mov         edx,esp")         # "Fahrer": its title ("(geändert)")
    a.call("figl_title")
    a.raw("B8 " + _le(CHARS_ITEM_TITLE), "mov         eax,%s" % _imm(CHARS_ITEM_TITLE))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.jmp_short("tune_refresh_end")
    a.label("tune_refresh_itemd")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_ITEMD, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_ITEMD))
    a.jcc_short("jne", "tune_refresh_kart")
    a.raw("8B D4", "mov         edx,esp")         # the items' grid: the same
    a.call("itml_title")
    a.raw("B8 " + _le(ITEMD_ITEM_TITLE), "mov         eax,%s" % _imm(ITEMD_ITEM_TITLE))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.jmp_short("tune_refresh_end")
    a.label("tune_refresh_kart")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_short("jne", "tune_refresh_end")
    a.raw("8B D4", "mov         edx,esp")         # the edit page: its title ("(geändert)")
    a.call("edit_title_text")
    a.raw("B8 " + _le(EDIT_ITEM_TITLE), "mov         eax,%s" % _imm(EDIT_ITEM_TITLE))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.label("tune_refresh_end")
    a.call("edit_back")
    a.raw("81 C4 04 01 00 00", "add         esp,104h")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # The explanation on a detail page follows the selected item: the text of its row, or
    # nothing while "Zurück" (or no item) is selected. esi = menu, ebx = GameParameters,
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_info")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_near("je", "tune_info_done")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call("tune_names")
    a.call("edit_back")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_ITEMD, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_ITEMD))
    a.jcc_short("jne", "tune_info_row")
    a.raw("8D 48 %02X" % (-ITEMD_ITEM_STR0 & 0xFF), "lea         ecx,[eax-%s]" % _imm(ITEMD_ITEM_STR0))
    a.raw("83 F9 %02X" % ITEMD_ROWS, "cmp         ecx,%s" % _imm(ITEMD_ROWS))
    a.jcc_near("jb", "itemd_line")                 # the items' grid, a button "Stärken": its item's line
    a.label("tune_info_row")
    ins(a, "call tab_info; je. tune_info_done")    # a tab's own text
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("tune_item_row")
    a.raw("B9 " + _le(TXT_TUNING_HIDDEN), "mov         ecx,%s" % _imm(TXT_TUNING_HIDDEN))
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jle", "tune_info_set")
    disp = tdisp(a, "tune_info_texts") - 2 & 0xFFFFFFFF
    a.raw("0F B7 8C 45 " + _le(disp), "movzx       ecx,word ptr [ebp+eax*2+%08Xh]" % disp)
    a.label("tune_info_set")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "51", "push        ecx")
    a.raw("8B D0", "mov         edx,eax")
    for name, page in (("kart", PAGE_KART), ("reset", PAGE_RESET), ("chars", PAGE_CHARS), ("items", PAGE_ITEMS), ("itemd", PAGE_ITEMD),
                       ("itemx", PAGE_ITEMX)):
        a.raw("B8 " + _le(TUNE_LIMIT_ITEM[name] + 1), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM[name] + 1))
        a.raw("83 BE 40 01 00 00 %02X" % page, "cmp         dword ptr [esi+00000140h],%s" % _imm(page))
        a.jcc_short("je", "tune_info_item")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["opp"] + 1), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["opp"] + 1))
    a.label("tune_info_item")
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.label("tune_info_done")
    a.raw("C3", "ret")

    # The name labels of a detail page (behind its explanation), the selected row's in orange.
    # esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_names")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    for name, page in (("erw", PAGE_ERW), ("kart", PAGE_KART), ("opp", PAGE_OPP), ("items", PAGE_ITEMS), ("reset", PAGE_RESET), ("itemx", PAGE_ITEMX)):
        a.raw("BB " + _le(TUNE_LIMIT_ITEM[name] + 2), "mov         ebx,%s" % _imm(TUNE_LIMIT_ITEM[name] + 2))
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_short("je", "tune_names_go")
    a.raw("83 F9 %02X" % PAGE_CHARS, "cmp         ecx,%s" % _imm(PAGE_CHARS))
    a.jcc_near("jne", "tune_names_done")
    a.call("chars_names")                         # "Fahrer": one name per character
    a.jmp("tune_names_done")
    a.label("tune_names_go")
    a.raw("33 FF", "xor         edi,edi")
    a.label("tune_names_next")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jl", "tune_names_done")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_text")
    a.raw("8B C4", "mov         eax,esp")
    a.label("tune_names_cut")
    a.raw("80 38 00", "cmp         byte ptr [eax],0")
    a.jcc_short("je", "tune_names_cut_done")
    a.raw("80 38 3A", "cmp         byte ptr [eax],3Ah")
    a.jcc_short("je", "tune_names_cut_done")
    a.raw("40", "inc         eax")
    a.jmp_short("tune_names_cut")
    a.label("tune_names_cut_done")
    a.raw("C6 00 00", "mov         byte ptr [eax],0")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("B8 " + _le(TXT_TUNE_NAME), "mov         eax,%s" % _imm(TXT_TUNE_NAME))
    a.raw("3B BE 48 01 00 00", "cmp         edi,dword ptr [esi+00000148h]")
    a.jcc_short("jne", "tune_names_fmt")
    a.raw("40", "inc         eax")
    a.label("tune_names_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 84 24 88 00 00 00", "lea         eax,[esp+00000088h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8D 04 3B", "lea         eax,[ebx+edi]")
    a.raw("8D 94 24 80 00 00 00", "lea         edx,[esp+00000080h]")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("47", "inc         edi")
    a.jmp_short("tune_names_next")
    a.label("tune_names_done")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The settings page: when the selection moved, its name labels again (the selected one orange).
    a.label("opt_update")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "opt_update_done")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", "opt_update_done")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call("opt_names")
    a.label("opt_update_done")
    # Enter on a volume or on "Qualität", which have no action of their own for it: the next row
    ins(a, "mov eax,[esi+0x148]; cmp eax,1; je opt_update_row; cmp eax,3; je opt_update_row; cmp eax,6; jne opt_update_game")
    ins(a, "opt_update_row:; call enter_key; jne opt_update_game; popad; ret 4", "opt_update_game:")
    a.raw("61", "popad")
    a.jmp(PAGE_UPDATE_MAIN)

    # "menu select" with a key on a row with arrows: goes on to the next item, "equal". esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, "enter_key:; call ch_click; jne enter_key_out")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne enter_key_out; call enter_next", "enter_key_out:; ret")
    # The two lists of the highscores (17h to 1Ah): Enter on their rows goes on, all else is the game's.
    ins(a, "hsb_update:; pushad; mov esi,ecx; call tune_base; mov eax,[esi+0x148]; test eax,eax; jl hsb_update_game")
    ins(a, f"imul eax,eax,{MENU_ITEM_SIZE}; add eax,[esi+0x134]; cmp [eax],3; jne hsb_update_game; call enter_key; jne hsb_update_game; popad; ret 4", "hsb_update_game:; popad")
    a.jmp(PAGE_UPDATE_MAIN)

    # The names of the settings page (labels OPTIONS_ITEM_NAMES on). esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("opt_names")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    for k, item in enumerate(OPTIONS_NAMED):
        a.raw("B8 " + _le(TXT_OPT_NAMES + k), "mov         eax,%s" % _imm(TXT_OPT_NAMES + k))
        a.raw("83 BE 48 01 00 00 %02X" % item, "cmp         dword ptr [esi+00000148h],%s" % _imm(item))
        a.jcc_short("jne", "opt_names_%d" % k)
        ins(a, f"add eax,{len(OPTIONS_NAMED)}")
        a.label("opt_names_%d" % k)
        a.raw("50", "push        eax")
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.call("tune_printf")
        a.raw("83 C4 08", "add         esp,8")
        a.raw("B8 " + _le(OPTIONS_ITEM_NAMES + k), "mov         eax,%s" % _imm(OPTIONS_ITEM_NAMES + k))
        a.raw("8B D4", "mov         edx,esp")
        a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("C3", "ret")

    # Left / right on an arrow row. eax = row (0..9), edx = +1 or -1, esi = menu, ebp = tune_T.
    a.label("tune_change")
    ins(a, "test eax,eax; je. tab_step", f"cmp eax,{ROW_PERCHAR}; je. tab_step; cmp eax,{ROW_ITEM_PERITEM}; je. tab_step")   # a preset (tabs.py)
    a.jmp("tune_step")

    # One step up or down for a value, then its row shows the new value.
    # eax = row (1..8), edx = +1 or -1, esi = menu, ebp = tune_T. km_steps: so many steps (0: one; a row of two
    # values always one).
    steps = at(a, "km_steps")
    a.label("tune_step")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"call tune_two; jne tune_step_next; mov [ebp+{steps}],0", "tune_step_next:; push edx")
    disp = tdisp(a, "tune_rows") - 8 & 0xFFFFFFFF
    a.raw("8D 8C FD " + _le(disp), "lea         ecx,[ebp+edi*8+%08Xh]" % disp)
    a.raw("0F B7 41 04", "movzx       eax,word ptr [ecx+4]")         # step
    a.raw("0F AF C2", "imul        eax,edx")
    a.call("tune_row_ptr")
    a.call("tempo_add")                                             # eax = the new value
    a.raw("52", "push        edx")
    a.raw("0F BF 11", "movsx       edx,word ptr [ecx]")              # minimum (may be negative)
    a.call("tune_wrap2")                                            # a row of two values: the other one
    a.jcc_short("je", "tune_step_max_ok")
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jge", "tune_step_min_ok")
    a.raw("8B C2", "mov         eax,edx")
    a.label("tune_step_min_ok")
    a.raw("0F B7 51 02", "movzx       edx,word ptr [ecx+2]")         # maximum
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jle", "tune_step_max_ok")
    a.raw("8B C2", "mov         eax,edx")
    a.label("tune_step_max_ok")
    a.raw("5A", "pop         edx")
    a.call("chars_keep_one")                      # "An": the last character that is on stays on
    a.call("items_edit")                          # "Alle Items": the whole column
    a.call("size_join")                           # "Größe", "Stärke": the other one of the two stays
    a.raw("89 02", "mov         dword ptr [edx],eax")
    ins(a, f"pop edx; dec [ebp+{steps}]; jg tune_step_next; mov [ebp+{steps}],0")
    a.call("lists_changed")                       # which entry do "Fahrer" / the items' grid equal now?
    a.label("tune_step_refresh")
    a.call("tune_refresh")
    a.label("tune_step_done")
    a.call("play_toggle")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # Has row edi two values (tune_wrap2)? Returns "equal" then. Clobbers eax, ecx.
    ins(a, f"tune_two:; movsx eax,word [ebp+edi*8+{at(a, 'tune_rows', -8)}]; movzx ecx,word [ebp+edi*8+{at(a, 'tune_rows', -4)}]",
        f"add eax,ecx; movzx ecx,word [ebp+edi*8+{at(a, 'tune_rows', -6)}]; cmp eax,ecx; ret")

    # The new value of a row: eax = step * (+1 or -1), edx = the value's address, edi = row,
    # ebp = tune_T. Returns eax = value + eax, or on a "Tempo" row (ROW_OPP, the seven of
    # "Fahrer") the next value of TEMPO_STEPS in eax's direction (model.tempo_step); on "Karts"
    # (ROW_KARTS) at least kart_min, so two players keep a computer kart; below it KARTS_RANDOM
    # ("Zufall"), and right from there kart_min again; on the items' cells the next multiple of the
    # step (tempo_add_item). ebx = GameParameters. Keeps the other registers.
    a.label("tempo_add")
    a.raw("83 FF %02X" % ROW_CHAR_STR, "cmp         edi,%s" % _imm(ROW_CHAR_STR))
    a.jcc_near("jae", "tempo_add_str")                # "Stärke": the second byte
    a.raw("83 FF %02X" % ROW_LAPS, "cmp         edi,%s" % _imm(ROW_LAPS))
    a.jcc_short("jae", "tempo_add_plain")             # the laps, the resets: their step
    a.raw("83 FF %02X" % ROW_ITEM_CELL0, "cmp         edi,%s" % _imm(ROW_ITEM_CELL0))
    a.jcc_near("jae", "tempo_add_item")
    a.raw("83 FF %02X" % ROW_OPP, "cmp         edi,%s" % _imm(ROW_OPP))
    a.jcc_short("je", "tempo_add_steps")
    a.raw("83 FF %02X" % ROW_KARTS, "cmp         edi,%s" % _imm(ROW_KARTS))
    a.jcc_short("je", "tempo_add_karts")
    a.raw("57", "push        edi")
    a.raw("83 EF %02X" % ROW_CHAR_TEMPO, "sub         edi,%s" % _imm(ROW_CHAR_TEMPO))
    a.raw("83 FF %02X" % CHARS, "cmp         edi,%s" % _imm(CHARS))
    a.raw("5F", "pop         edi")                                  # keeps the flags
    a.jcc_short("jb", "tempo_add_steps")
    a.raw("83 FF %02X" % ROW_CHAR_SIZE, "cmp         edi,%s" % _imm(ROW_CHAR_SIZE))
    a.jcc_short("jb", "tempo_add_plain")
    a.raw("83 FF %02X" % ROW_SIZE_DU, "cmp         edi,%s" % _imm(ROW_SIZE_DU))
    a.jcc_near("jbe", "tempo_add_size")               # "Größe": the first byte
    a.label("tempo_add_plain")
    a.raw("03 02", "add         eax,dword ptr [edx]")
    a.raw("C3", "ret")
    a.label("tempo_add_karts")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")                                  # [esp] = the direction
    a.raw("03 02", "add         eax,dword ptr [edx]")
    a.raw("50", "push        eax")
    t_mov(a, "eax", GP_POINTER)
    a.call("kart_min")
    a.raw("58", "pop         eax")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jge", "tempo_add_karts_ok")
    a.raw("8B C1", "mov         eax,ecx")                              # right from "Zufall": kart_min
    a.raw("83 3C 24 00", "cmp         dword ptr [esp],0")
    a.jcc_short("jg", "tempo_add_karts_ok")
    a.raw("B8 " + _le(KARTS_RANDOM), "mov         eax,%s" % _imm(KARTS_RANDOM))   # left from kart_min: "Zufall"
    a.label("tempo_add_karts_ok")
    a.raw("59", "pop         ecx")                                  # the direction
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")
    a.label("tempo_add_steps")
    a.raw("53", "push        ebx")
    a.raw("51", "push        ecx")
    a.raw("56", "push        esi")
    a.raw("8B 1A", "mov         ebx,dword ptr [edx]")                # the value now
    t_lea(a, "esi", "tempo_steps")
    a.raw("B9 " + _le(len(TEMPO_STEPS)), "mov         ecx,%s" % _imm(len(TEMPO_STEPS)))
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("js", "tempo_add_down")
    a.label("tempo_add_up")                                         # the first value above, else the last
    a.raw("0F BF 06", "movsx       eax,word ptr [esi]")
    a.raw("3B C3", "cmp         eax,ebx")
    a.jcc_short("jg", "tempo_add_done")
    a.raw("83 C6 02", "add         esi,2")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "tempo_add_up")
    a.jmp_short("tempo_add_done")
    a.label("tempo_add_down")                                       # the last value below, else the first
    a.raw("0F BF 44 4E FE", "movsx       eax,word ptr [esi+ecx*2-2]")
    a.raw("3B C3", "cmp         eax,ebx")
    a.jcc_short("jl", "tempo_add_done")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "tempo_add_down")
    a.label("tempo_add_done")
    a.raw("5E", "pop         esi")
    a.raw("59", "pop         ecx")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # "Größe" and "Stärke" share a dword (char_size_pack): each goes to the next of SIZE_CODES in eax's direction
    # (model.size_step; "Stärke" with "wie Größe" in front of the first) and returns its own byte ...
    n = len(SIZE_CODES)
    ins(a, f"tempo_add_size:; push ecx; movzx ecx,byte [edx]; push esi; lea esi,[ebp+{at(a, 'size_steps', 1)}]; push {n - 1}; call size_next; pop esi; pop ecx; ret",
        f"tempo_add_str:; push ecx; push eax; mov eax,[edx]; call str_code; mov ecx,eax; pop eax; push esi; lea esi,[ebp+{at(a, 'size_steps')}]; push {n}; call size_next; pop esi",
        f"xor ecx,ecx; tempo_add_str_find:; cmp byte [ebp+ecx+{at(a, 'str_codes')}],al; je tempo_add_str_done; inc ecx; jmp tempo_add_str_find",
        "tempo_add_str_done:; mov eax,ecx; pop ecx; ret")
    # (esi = the steps, [esp+4] the last one's place, ecx = the value now, the sign of eax the direction -> eax: the first
    # step above, else the last; the last one below, else the first. Clobbers ecx, takes its argument.)
    ins(a, "size_next:; push edx; push ebx; mov ebx,ecx; test eax,eax; js size_next_down; xor edx,edx",
        "size_next_up:; movzx eax,byte [esi+edx]; cmp eax,ebx; ja size_next_done; inc edx; cmp edx,[esp+12]; jbe size_next_up; jmp size_next_done",
        "size_next_down:; mov edx,[esp+12]",
        "size_next_below:; movzx eax,byte [esi+edx]; cmp eax,ebx; jb size_next_done; dec edx; jns size_next_below",
        "size_next_done:; pop ebx; pop edx; ret 4")
    # ... and gets the other one back: eax = the new value of row edi, edx = the dword's address. Returns
    # eax = the dword (any other row: as it was). Keeps the other registers.
    a.label("size_join")
    a.raw("83 FF %02X" % ROW_CHAR_STR, "cmp         edi,%s" % _imm(ROW_CHAR_STR))
    a.jcc_short("jae", "size_join_str")
    a.raw("83 FF %02X" % ROW_CHAR_SIZE, "cmp         edi,%s" % _imm(ROW_CHAR_SIZE))
    a.jcc_short("jb", "size_join_done")
    a.raw("83 FF %02X" % ROW_SIZE_DU, "cmp         edi,%s" % _imm(ROW_SIZE_DU))
    a.jcc_short("ja", "size_join_done")
    a.raw("8A 62 01", "mov         ah,byte ptr [edx+1]")
    a.label("size_join_done")
    a.raw("C3", "ret")
    a.label("size_join_str")
    a.raw("8A E0", "mov         ah,al")
    a.raw("8A 02", "mov         al,byte ptr [edx]")
    a.raw("C3", "ret")

    # A cell of "Items" or a row of "Alle Items" (there in % of its first item's own value): the next
    # multiple of the step in eax's direction; model.item_step.
    # (str_step; both limits too, the variants' lock included.)
    a.label("tempo_add_item")
    a.raw("51", "push        ecx")
    a.raw("56", "push        esi")
    a.raw("52", "push        edx")
    a.raw("8B F0", "mov         esi,eax")                              # the step, its sign the direction
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("8B 02", "mov         eax,dword ptr [edx]")
    a.raw("83 FF %02X" % ROW_ITEM_ALL0, "cmp         edi,%s" % _imm(ROW_ITEM_ALL0))
    a.jcc_short("jb", "tempo_add_item_cell")
    a.call("item_pct_of")
    a.label("tempo_add_item_cell")
    a.raw("8B D6", "mov         edx,esi")
    a.raw("C1 FA 1F", "sar         edx,1Fh")
    a.raw("8D 54 12 01", "lea         edx,[edx+edx+1]")              # + 1 or - 1
    a.call("str_step")
    a.raw("5A", "pop         edx")
    a.raw("5E", "pop         esi")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")


def emit_tune_wrap(a):
    """A row of two values turns around (tune_wrap2): right on the second gives the first."""
    # A row of two values (maximum - minimum = step, e.g. "Pro Fahrer", "Startplatz", "Verbessert"
    # of "Fahrer") turns around, as the game's own switches: below the minimum the maximum,
    # above the maximum the minimum (user, 2026-12-12). eax = the new value, edx = minimum,
    # ecx = the row's entry of tune_rows. Returns "equal" and eax = the value if the row has two
    # values, else "not equal" and eax as it was. Keeps the other registers.
    a.label("tune_wrap2")
    a.raw("53", "push        ebx")
    a.raw("0F B7 59 02", "movzx       ebx,word ptr [ecx+2]")         # maximum
    a.raw("2B DA", "sub         ebx,edx")
    a.raw("66 3B 59 04", "cmp         bx,word ptr [ecx+4]")          # = step: two values
    a.jcc_short("jne", "tune_wrap2_out")
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jge", "tune_wrap2_high")
    a.raw("0F B7 41 02", "movzx       eax,word ptr [ecx+2]")         # below the minimum: the maximum
    a.jmp_short("tune_wrap2_yes")
    a.label("tune_wrap2_high")
    a.raw("0F B7 59 02", "movzx       ebx,word ptr [ecx+2]")
    a.raw("3B C3", "cmp         eax,ebx")
    a.jcc_short("jle", "tune_wrap2_yes")
    a.raw("8B C2", "mov         eax,edx")                            # above the maximum: the minimum
    a.label("tune_wrap2_yes")
    a.raw("33 DB", "xor         ebx,ebx")                            # "equal"
    a.label("tune_wrap2_out")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_chars_keep(a):
    """The last character that is on stays on (chars_keep_one)."""
    # "An" of "Fahrer" (rows ROW_CHAR_ON..+6; user 2026-12-13: "at least one character always
    # stays on"): eax = the new value, edx = its address, edi = row, ebx = GameParameters. Returns eax
    # = 1 instead of 0 when no other character is on; keeps the other registers.
    a.label("chars_keep_one")
    a.raw("83 FF %02X" % ROW_CHAR_ON, "cmp         edi,%s" % _imm(ROW_CHAR_ON))
    a.jcc_short("jb", "chars_keep_one_done")
    a.raw("83 FF %02X" % (ROW_CHAR_ON + CHARS - 1), "cmp         edi,%s" % _imm(ROW_CHAR_ON + CHARS - 1))
    a.jcc_short("ja", "chars_keep_one_done")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "chars_keep_one_done")
    a.raw("51", "push        ecx")
    a.raw("B9 " + _le(CHARS - 1), "mov         ecx,%s" % _imm(CHARS - 1))
    a.label("chars_keep_one_next")
    a.raw("8D 84 8B " + _le(CHAR_ON_VALUES), "lea         eax,[ebx+ecx*4+%08Xh]" % CHAR_ON_VALUES)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("je", "chars_keep_one_skip")                     # the row itself
    a.raw("83 38 00", "cmp         dword ptr [eax],0")
    a.jcc_short("jne", "chars_keep_one_other")                   # another one is on: off is fine
    a.label("chars_keep_one_skip")
    a.raw("49", "dec         ecx")
    a.jcc_short("jns", "chars_keep_one_next")
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")
    a.label("chars_keep_one_other")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("59", "pop         ecx")
    a.label("chars_keep_one_done")
    a.raw("C3", "ret")


def emit_chars_names(a):
    """The names of the page "Fahrer" (chars_names): the row of the selected item in orange."""
    # The eight names of "Fahrer" (behind its explanation: the seven characters and "Du"), the one
    # of the selected item's row in orange (char_of). esi = menu, ebp = tune_T.
    # Clobbers eax, ecx, edx.
    first = TUNE_LIMIT_ITEM["chars"] + 2
    a.label("chars_names")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B 9E 48 01 00 00", "mov         ebx,dword ptr [esi+00000148h]")   # the selected row's character
    a.raw("83 FB %02X" % len(CHARS_ITEM_ROWS), "cmp         ebx,%s" % _imm(len(CHARS_ITEM_ROWS)))
    a.jcc_short("jb", "chars_names_col")
    a.raw("83 CB FF", "or          ebx,0FFFFFFFFh")             # "Zurück" or none: no row
    a.jmp_short("chars_names_go")
    a.label("chars_names_col")
    char_of(a, "ebx", "chars_names_mod")
    a.label("chars_names_go")
    a.raw("33 FF", "xor         edi,edi")
    a.label("chars_names_next")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8D 87 " + _le(TXT_CH_CHAR0), "lea         eax,[edi+%08Xh]" % TXT_CH_CHAR0)
    a.raw("83 FF %02X" % CHARS, "cmp         edi,%s" % _imm(CHARS))
    a.jcc_short("jb", "chars_names_char")
    a.raw("B8 " + _le(TXT_SIZE_DU_NAME), "mov         eax,%s" % _imm(TXT_SIZE_DU_NAME))   # "Du"
    a.label("chars_names_char")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("B8 " + _le(TXT_CHARS_NAME), "mov         eax,%s" % _imm(TXT_CHARS_NAME))
    a.raw("3B FB", "cmp         edi,ebx")
    a.jcc_short("jne", "chars_names_fmt")
    a.raw("40", "inc         eax")
    a.label("chars_names_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 84 24 88 00 00 00", "lea         eax,[esp+00000088h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8D 47 %02X" % first, "lea         eax,[edi+%s]" % _imm(first))
    a.raw("8D 94 24 80 00 00 00", "lea         edx,[esp+00000080h]")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHARS_NAMES, "cmp         edi,%s" % _imm(CHARS_NAMES))
    a.jcc_short("jb", "chars_names_next")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_pick_input(a):
    """The tuning page's input (pick_update): where the cursor goes (pick_target, pick_sound) and
    what Enter does."""
    pick_tab = tdisp(a, "pick_tab")
    # The tuning page's input (ecx = menu, [esp+4] = frame time). Up, down, left and right go where
    # pick_nav says (the game's Navigate steps by item number and still serves the mouse); the
    # entry under the cursor shows its values; Enter on an entry loads it and moves on to "Weiter".
    a.label("pick_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("33 FF", "xor         edi,edi")                  # bit 0 "menu down", bit 1 "menu up"
    t_lea(a, "eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", "pick_update_nodown")
    a.raw("83 CF 01", "or          edi,1")
    a.label("pick_update_nodown")
    t_lea(a, "eax", STR_MENU_UP)
    a.call("tune_pressed")
    a.jcc_short("jne", "pick_update_noup")
    a.raw("83 CF 02", "or          edi,2")
    a.label("pick_update_noup")
    a.raw("FF B6 48 01 00 00", "push        dword ptr [esi+00000148h]")   # the item before
    a.raw("FF 74 24 18", "push        dword ptr [esp+18h]")            # the frame time
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    a.raw("58", "pop         eax")
    t_mov(a, "edx", NAV_PEND)                                # left / right (nav_pre): this page's own
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pick_update_keys")
    t_store(a, NAV_PEND, 0)
    a.raw("B9 03 00 00 00", "mov         ecx,3")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jg", "pick_update_way")
    a.raw("B9 02 00 00 00", "mov         ecx,2")
    a.jmp_short("pick_update_way")
    a.label("pick_update_keys")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.raw("F7 C7 01 00 00 00", "test        edi,1")
    a.jcc_short("jne", "pick_update_way")
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("F7 C7 02 00 00 00", "test        edi,2")
    a.jcc_short("je", "pick_update_moved")
    a.label("pick_update_way")                            # eax = the item before, ecx = the way
    a.raw("83 F8 %02X" % PICK_ITEM_RANDOM, "cmp         eax,%s" % _imm(PICK_ITEM_RANDOM))
    a.jcc_short("ja", "pick_update_moved")               # (none: -1)
    a.raw("51", "push        ecx")
    a.call("tour_pick_target")
    a.raw("59", "pop         ecx")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("jb", "pick_update_moved")               # (up and down: Navigate played the sound)
    a.call("pick_sound")
    a.label("pick_update_moved")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_short("jae", "pick_update_info")
    t_mem(a, "89", 0, PICK_LAST, "mov         dword ptr %s,eax")
    a.label("pick_update_info")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", "pick_update_input")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call("pick_details")
    a.label("pick_update_input")
    ins(a, "call hot_list; test eax,eax; je pick_update_plain; dec eax; je. pick_update_random; call tune_first; call play_toggle")       # R, Entf (hotkeys.py)
    open_page(a, PAGE_TUNING)
    ins(a, "jmp. tune_out", "pick_update_plain:")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "pick_update_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_near("jb", "pick_update_load")
    for item, page in ((PICK_ITEM_EDIT, PAGE_KART), (PICK_ITEM_NEXT, PAGE_CHARACTER)):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_short("jne", "pick_update_not%d" % item)
        if item == PICK_ITEM_NEXT:
            t_mem(a, "83", 7, "km_erw", "cmp         dword ptr %s,0")
            a.buf += b"\0"
            a.jcc_short("jne", "pick_update_erw")
        else:                                             # (as figl_detach)
            ins(a, f"call tune_detach; mov [ebp+{at(a, 'km_tabedit')}],0")
        open_page(a, page)
        a.jmp("tune_out")
        a.label("pick_update_not%d" % item)
    a.raw("83 F8 %02X" % PICK_ITEM_RANDOM, "cmp         eax,%s" % _imm(PICK_ITEM_RANDOM))
    a.jcc_short("je", "pick_update_random")
    a.raw("83 F8 %02X" % PICK_ITEM_BACK, "cmp         eax,%s" % _imm(PICK_ITEM_BACK))
    a.jcc_near("jne", "tune_out")
    a.label("pick_update_back")
    t_mem(a, "83", 7, "km_erw", "cmp         dword ptr %s,0")
    a.buf += b"\0"
    a.jcc_short("jne", "pick_update_erw")
    open_page(a, PAGE_CLASS)
    a.jmp("tune_out")
    a.label("pick_update_erw")                    # opened by the tab "Tuning": back there, on its row
    open_page(a, PAGE_ERW)
    select_item(a, ERW_ITEM_ROW)
    a.jmp("tune_out")
    # "Zufall" (#43 point 5): a built-in preset at random, never the one the values equal now; it is
    # loaded as if picked, and the page built anew puts the cursor on it (its values and line show).
    a.label("pick_update_random")
    a.call("tune_random")
    a.call("play_toggle")
    open_page(a, PAGE_TUNING)
    a.jmp("tune_out")
    a.label("pick_update_load")                           # an entry: its values, then "Weiter"
    a.raw("0F B6 84 85 " + _le(pick_tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % pick_tab)
    a.raw("3D " + _le(PICK_CHANGED), "cmp         eax,%s" % _imm(PICK_CHANGED))
    a.jcc_short("je", "pick_update_next")
    a.call("tune_preset_ptr")
    a.jcc_near("je", "tune_out")
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.call("preset_load")
    a.call("play_toggle")
    open_page(a, PAGE_TUNING)
    a.label("pick_update_next")                           # (opened by "Erweitert": "Bearbeiten", as in the lists)
    ins(a, f"mov eax,{PICK_ITEM_NEXT}; cmp [ebp+{at(a, 'km_erw')}],0; je pick_update_cursor; inc eax; mov edx,[esi+0x134]",
        f"cmp [edx+{PICK_ITEM_EDIT * MENU_ITEM_SIZE}],0; je pick_update_cursor; mov eax,{PICK_ITEM_EDIT}",
        "pick_update_cursor:; mov [esi+0x148],eax")
    a.jmp("tune_out")

    # The tuning page opened from its tab: no "Weiter", the others spread (PICK_X_ERW_SHORT). esi = menu, ebp = tune_T. Keeps every register.
    assert PICK_ITEM_BACK == PICK_ITEM_NEXT + 1
    x_erw = "0x%X" % struct.unpack("<I", struct.pack("<f", PICK_X_ERW_SHORT))[0]
    ins(a, f"pick_erw:; pushad; cmp [ebp+{at(a, 'km_erw')}],0; je pick_erw_out; mov eax,{PICK_ITEM_NEXT}; call tour_hide; mov eax,[esi+0x134]",
        f"cmp [eax+{PICK_ITEM_EDIT * MENU_ITEM_SIZE}],0; je pick_erw_short; and [eax+{PICK_ITEM_EDIT * MENU_ITEM_SIZE + 0x24}],0; jmp pick_erw_cursor",
        f"pick_erw_short:; mov ecx,{x_erw}; mov [eax+{PICK_ITEM_BACK * MENU_ITEM_SIZE + 0x24}],ecx; or ecx,0x80000000; mov [eax+{PICK_ITEM_RANDOM * MENU_ITEM_SIZE + 0x24}],ecx",
        f"pick_erw_cursor:; cmp [esi+0x148],{PICK_ITEM_NEXT}; jne pick_erw_out; inc [esi+0x148]", "pick_erw_out:; popad; ret")

    # The base of the changes to come: the preset the values equal, else the last own one stays, else the default.
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, "tune_detach:; call tune_match; test eax,eax; jge tune_detach_set; call edit_own")
    a.jcc_short("js", "tune_detach_done")
    ins(a, f"mov eax,{TUNE_PRESET_DEFAULT}", f"tune_detach_set:; mov [ebx+{TUNE_LAST}],eax", "tune_detach_done:; ret")

    nav_target(a, "pick_target", "pick_nav", PICK_NAV_N, PICK_LAST_ITEM, PICK_ITEM_EDIT)

    # The default preset of the tuning page (Entf): 250 cc, on the walkthrough's short page its first one. Clobbers eax, ecx, edx, edi.
    a.label("tune_first")
    t_tour(a, TOUR_TUNE_MORE)
    ins(a, f"jb. tour_tune_first; mov eax,{TUNE_PRESET_DEFAULT}; jmp tune_random_load")

    # The draw of "Zufall" (also of the tab's, advanced.py): the values of a built-in preset other
    # than the one they equal now. ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx, edi.
    # (on the walkthrough's short page: another one of TOUR_PRESETS.)
    a.label("tune_random")
    a.call("tune_match")
    t_tour(a, TOUR_TUNE_MORE)
    a.jcc_short("jae", "tune_random_all")
    a.call("tour_preset")
    a.raw("B8 " + _le(len(TOUR_PRESETS)), "mov         eax,%s" % _imm(len(TOUR_PRESETS)))
    a.call("random_preset")
    presets = tdisp(a, "tour_presets")
    a.raw("0F B6 84 05 " + _le(presets), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % presets)
    a.jmp_short("tune_random_load")
    a.label("tune_random_all")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("B8 " + _le(len(TUNE_PRESETS)), "mov         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.call("random_preset")
    a.label("tune_random_load")
    a.call("tune_preset_ptr")
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.jmp("preset_load")

    # Menu::Navigate's sound of a move. Clobbers eax, ecx, edx.
    a.label("pick_sound")
    a.raw("6A 01", "push        1")
    t_lea(a, "eax", STR_MENU_PRESELECT)
    a.raw("50", "push        eax")
    a.call(SOUND_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(SOUND_START)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pick_sound_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("pick_sound_done")
    a.raw("C3", "ret")


def emit_pick_values(a):
    """The values and the "Am Limit" line of the entry under the tuning page's cursor
    (pick_details)."""
    pick_tab = tdisp(a, "pick_tab")
    # The values and the "Am Limit" line of the entry under the cursor of the tuning page (the
    # values as they are for "Geändert", the buttons and no selection). esi = menu,
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    PD_BUF = max(OWN_VALUES_BUF, 0x100)
    PD_SAVE, PD_WORDS = PD_BUF, PD_BUF + 4 * PRESET_VALUES
    PD = PD_WORDS + 2 * PRESET_VALUES
    a.label("pick_details")
    a.raw("57", "push        edi")
    a.raw("81 EC " + _le(PD), "sub         esp,%s" % _imm(PD))
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_short("jae", "pick_details_now")
    a.raw("0F B6 84 85 " + _le(pick_tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % pick_tab)
    a.raw("3D " + _le(PICK_CHANGED), "cmp         eax,%s" % _imm(PICK_CHANGED))
    a.jcc_short("je", "pick_details_now")
    a.call("tune_preset_ptr")
    a.jcc_short("jne", "pick_details_words")
    a.label("pick_details_now")                           # the values as words, as a preset has them
    a.raw("8D BC 24 " + _le(PD_WORDS), "lea         edi,[esp+%08Xh]" % PD_WORDS)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pick_details_copy")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pick_details_copy")
    a.label("pick_details_words")                         # edi = the eight words
    a.raw("8B D7", "mov         edx,edi")
    a.raw("8B C4", "mov         eax,esp")
    a.call("values_text")
    a.raw("B8 " + _le(PICK_ITEM_VALUES), "mov         eax,%s" % _imm(PICK_ITEM_VALUES))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    t_tour(a, TOUR_TUNE_MORE)
    a.jcc_short("jae", "pick_details_all")
    a.call("tour_pick_text")                              # the walkthrough's short page: a sentence
    a.label("pick_details_all")
    a.raw("33 C9", "xor         ecx,ecx")                 # the line of those values: they stand in
    a.label("pick_details_save")                          # for the tuning values meanwhile
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("89 84 8C " + _le(PD_SAVE), "mov         dword ptr [esp+ecx*4+%08Xh],eax" % PD_SAVE)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pick_details_save")
    a.call("preset_load")
    a.raw("B8 " + _le(PAGE_TUNING), "mov         eax,%s" % _imm(PAGE_TUNING))
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_limit_text")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pick_details_back")
    a.raw("8B 84 8C " + _le(PD_SAVE), "mov         eax,dword ptr [esp+ecx*4+%08Xh]" % PD_SAVE)
    a.raw("89 84 8B " + _le(TUNE_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],eax" % TUNE_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pick_details_back")
    a.raw("B8 " + _le(PICK_ITEM_LIMIT), "mov         eax,%s" % _imm(PICK_ITEM_LIMIT))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 " + _le(PD), "add         esp,%s" % _imm(PD))
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")


def emit_pages_input(a):
    """The input of the main menu's pages (page_update): the patch's own pages, and on the edit
    page and "Gegner" back, the buttons, left and right (tune_sub_back, tune_buttons, tune_left,
    tune_right)."""
    # In place of the call that handles the input of the main menu pages
    # (ecx = menu, [esp+4] = frame time): the tuning page and the page of own presets.
    a.label("page_update")
    a.raw("8B 81 40 01 00 00", "mov         eax,dword ptr [ecx+00000140h]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "main_update")
    a.raw("83 F8 %02X" % PAGE_OPTIONS, "cmp         eax,%s" % _imm(PAGE_OPTIONS))
    a.jcc_near("je", "opt_update")
    a.raw("83 F8 %02X" % PAGE_CH, "cmp         eax,%s" % _imm(PAGE_CH))
    a.jcc_near("je", "ch_update")
    a.raw("83 F8 %02X" % PAGE_CHL, "cmp         eax,%s" % _imm(PAGE_CHL))
    a.jcc_near("je", "chl_update")
    ins(a, f"lea edx,[eax-{PAGE_HSB}]; cmp edx,{PAGE_HSB_LAST - PAGE_HSB}; jbe. hsb_update; cmp eax,{PAGE_LV}; je. lv_update; cmp eax,{PAGE_WK}; je. wk_update; cmp eax,{PAGE_TP}; je. tp_update; cmp eax,{PAGE_TR}; je. tr_update")
    a.raw("83 F8 %02X" % PAGE_CONF, "cmp         eax,%s" % _imm(PAGE_CONF))
    a.jcc_near("je", "conf_update")
    for page, label in ((PAGE_HS, "hs_update"), (PAGE_STATS, "stp_update"), (PAGE_ACH, "ach_update")):
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_near("je", label)
    a.raw("83 F8 %02X" % PAGE_MODE, "cmp         eax,%s" % _imm(PAGE_MODE))
    a.jcc_near("je", "mode_update")
    a.raw("83 F8 %02X" % PAGE_CHAMP, "cmp         eax,%s" % _imm(PAGE_CHAMP))
    a.jcc_near("je", "champ_update")
    a.raw("83 F8 %02X" % PAGE_TUNING, "cmp         eax,%s" % _imm(PAGE_TUNING))
    a.jcc_near("je", "pick_update")
    a.raw("83 F8 %02X" % PAGE_FIGL, "cmp         eax,%s" % _imm(PAGE_FIGL))
    a.jcc_near("je", "figl_update")
    a.raw("83 F8 %02X" % PAGE_ITML, "cmp         eax,%s" % _imm(PAGE_ITML))
    a.jcc_near("je", "itml_update")
    a.raw("83 F8 %02X" % PAGE_VARS, "cmp         eax,%s" % _imm(PAGE_VARS))
    a.jcc_near("je", "vars_update")
    a.raw("83 F8 %02X" % PAGE_TOUR, "cmp         eax,%s" % _imm(PAGE_TOUR))
    a.jcc_near("je", "tour_update")
    ins(a, f"cmp eax,{PAGE_RESET}; je page_update_go")
    a.raw("83 F8 %02X" % PAGE_ERW, "cmp         eax,%s" % _imm(PAGE_ERW))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_KART, "cmp         eax,%s" % _imm(PAGE_KART))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_CHARS, "cmp         eax,%s" % _imm(PAGE_CHARS))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_ITEMS, "cmp         eax,%s" % _imm(PAGE_ITEMS))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_ITEMD, "cmp         eax,%s" % _imm(PAGE_ITEMD))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_ITEMX, "cmp         eax,%s" % _imm(PAGE_ITEMX))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_OPP, "cmp         eax,%s" % _imm(PAGE_OPP))
    a.jcc_near("jne", PAGE_UPDATE_MAIN)
    a.label("page_update_go")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")          # the frame time
    a.raw("8B CE", "mov         ecx,esi")
    a.call("grid_nav")                            # Menu::Navigate, in a table from cell to cell
    t_mov(a, "ebx", GP_POINTER)
    a.call("tune_info")                           # the explanation of the selected row
    ins(a, f"call hot_show; cmp [ebp+{at(a, 'km_hotkey')}],0; jne. hot_go")       # R, Entf (hotkeys.py)
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_no_back")
    a.call("grid_back")                           # an open cell: closes it
    a.jcc_near("je", "tune_out")
    a.label("tune_sub_back")                      # "menu back", or "Zurück": the edit page goes back to
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_short("jne", "tune_sub_back_chars")     # the tuning page (its cursor on the values' entry)
    ins(a, f"mov [ebx+{OWN_LIST}],0; call edit_leave; cmp [ebp+{at(a, 'km_tabedit')}],0; jne. tab_row")
    open_page(a, PAGE_TUNING)
    a.jmp("tune_out")
    a.label("tune_sub_back_chars")                # "Fahrer": its list (its cursor on the values' entry)
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_CHARS, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_CHARS))
    a.jcc_short("jne", "tune_sub_back_itemd")
    ins(a, f"mov [ebx+{OWN_LIST}],{OWN_LIST_FIGL}; call edit_leave; cmp [ebp+{at(a, 'km_tabedit')}],0; jne. tab_row")
    open_page(a, PAGE_FIGL)
    a.jmp("tune_out")
    a.label("tune_sub_back_itemd")                # the items' grid: the same
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_ITEMD, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_ITEMD))
    a.jcc_short("jne", "tune_sub_back_itemx")
    ins(a, f"mov [ebx+{OWN_LIST}],{OWN_LIST_ITML}; call edit_leave; cmp [ebp+{at(a, 'km_tabedit')}],0; jne. tab_row")
    open_page(a, PAGE_ITML)
    a.jmp("tune_out")
    a.label("tune_sub_back_itemx")                # an item's strengths: the grid (the cursor on its button)
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_ITEMX, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_ITEMX))
    a.jcc_short("jne", "tune_sub_back_opp")
    open_page(a, PAGE_ITEMD)
    a.raw("A1 " + _le(ITEMX_SEL), "mov         eax,dword ptr ds:[%08Xh]" % ITEMX_SEL)
    a.raw("83 C0 %02X" % ITEMD_ITEM_STR0, "add         eax,%s" % _imm(ITEMD_ITEM_STR0))
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.jmp("tune_out")
    a.label("tune_sub_back_opp")                  # a tab: the championship page, the cursor on "Starte Meisterschaft"
    open_page(a, PAGE_CHAMP)                      # (user, 2026-12-12)
    select_item(a, CHAMP_ITEM_START)
    a.jmp("tune_out")
    a.label("tune_no_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_no_select")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")   # the selected item
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jl", "tune_buttons")
    a.raw("8B 96 4C 01 00 00", "mov         edx,dword ptr [esi+0000014Ch]")   # arrow under the mouse: 1 left, 2 right
    a.raw("83 FA 01", "cmp         edx,1")
    a.jcc_short("jne", "tune_select_up")
    a.raw("C6 86 9D 01 00 00 01", "mov         byte ptr [esi+0000019Dh],1")   # clicked an arrow: keep the mouse on it
    a.jmp("tune_left")
    a.label("tune_select_up")
    a.raw("83 FA 02", "cmp         edx,2")
    a.jcc_short("je", "tune_select_arrow")
    # "select" on the row of a preset (tabs.py): its table or its list
    ins(a, "push eax; push edx; call tab_enter; pop edx; pop eax; je. tune_out")
    # "select" on the value itself: on a page with one column Enter goes on (as "down"); in a table it opens or
    # closes the cell, or turns a value of two around
    ins(a, f"cmp [ebp+{at(a, 'km_gstate')}],{GRID_NONE}; je. tab_row_enter; push edi; push eax; mov edi,eax; call tune_two; pop eax; pop edi",
        "je. tune_right; call grid_enter; jmp. tune_out", "tune_select_arrow:")
    a.raw("C6 86 9D 01 00 00 01", "mov         byte ptr [esi+0000019Dh],1")
    a.jmp("tune_right")
    a.label("tune_buttons")
    ins(a, "call tab_of; je. tab_button")
    # the three edit pages have the same five buttons, which work on the slots of OWN_LIST
    a.raw("8B 86 40 01 00 00", "mov         eax,dword ptr [esi+00000140h]")
    a.raw("33 C9", "xor         ecx,ecx")
    for k, page in enumerate((PAGE_KART, PAGE_CHARS, PAGE_ITEMD)):
        if k:
            a.raw("41", "inc         ecx")
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_short("je", "tune_buttons_edit")
    a.jmp("tune_sub_button")
    a.label("tune_buttons_edit")
    a.raw("89 8B " + _le(OWN_LIST), "mov         dword ptr [ebx+%08Xh],ecx" % OWN_LIST)
    a.call("lst_item0")
    a.raw("8B 8E 48 01 00 00", "mov         ecx,dword ptr [esi+00000148h]")
    a.raw("2B C8", "sub         ecx,eax")
    a.jcc_near("je", "edit_save")
    for k, label in ((1, "edit_rename"), (2, "edit_delete"), (3, "edit_reset"), (4, "tune_sub_back")):
        a.raw("83 F9 %02X" % k, "cmp         ecx,%d" % k)
        a.jcc_near("je", label)
    a.label("tune_sub_button")                    # "Gegner": "Fahrer" or "Zurück"; "Items"; the grid's "Stärken"
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # (no item: a click beside every item)
    a.jcc_near("jl", "tune_out")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_ITEMD, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_ITEMD))
    a.jcc_near("jne", "tune_sub_back")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")   # the items' grid: a button "Stärken"
    a.raw("83 E8 %02X" % ITEMD_ITEM_STR0, "sub         eax,%s" % _imm(ITEMD_ITEM_STR0))
    a.raw("83 F8 %02X" % ITEMD_ROWS, "cmp         eax,%s" % _imm(ITEMD_ROWS))
    a.jcc_near("jae", "tune_out")
    a.raw("A3 " + _le(ITEMX_SEL), "mov         dword ptr ds:[%08Xh],eax" % ITEMX_SEL)
    a.raw("83 F8 %02X" % ITEMX_ALL, "cmp         eax,%s" % _imm(ITEMX_ALL))
    a.jcc_short("je", "tune_sub_button_str")
    t_tour(a, TOUR_VARS)
    a.jcc_short("jb", "tune_sub_button_str")
    open_page(a, PAGE_VARS)                       # opens its item's variants,
    a.jmp("tune_out")
    a.label("tune_sub_button_str")
    open_page(a, PAGE_ITEMX)                      # ... or strengths
    a.jmp("tune_out")
    a.label("tune_no_select")
    # Bild auf / ab, Pos1, Ende: more steps at once, in a table also on a closed cell
    ins(a, "call key_step; test edx,edx; je tune_no_keys; mov eax,[esi+0x148]; push edx; call tune_item_row; pop edx; test eax,eax",
        "jle tune_keys_none; call tune_change; jmp. tune_out",
        f"tune_keys_none:; mov [ebp+{at(a, 'km_steps')}],0",
        f"tune_no_keys:; cmp [ebp+{at(a, 'km_gstate')}],{GRID_CLOSED}; je. tune_out")        # (left / right moved)
    t_lea(a, "eax", STR_MENU_LEFT)
    a.call("tune_pressed")
    a.jcc_short("jne", "tune_no_left")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jl", "tune_out")
    a.label("tune_left")
    a.raw("83 CA FF", "or          edx,0FFFFFFFFh")
    a.call("tune_change")
    a.jmp("tune_out")
    a.label("tune_no_left")
    t_lea(a, "eax", STR_MENU_RIGHT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jl", "tune_out")
    a.label("tune_right")
    a.raw("BA 01 00 00 00", "mov         edx,1")
    a.call("tune_change")
    a.jmp("tune_out")


def emit_edit_buttons(a):
    """The edit page's buttons: Speichern, Umbenennen, Löschen, Zurücksetzen (edit_save,
    edit_rename, edit_delete, edit_reset; own_rename, tune_out)."""
    # The buttons of the edit pages of the tuning class, "Fahrer" and "Items" (OWN_LIST; the lst_
    # routines: list_slots.py; esi = menu, ebx = GameParameters, ebp = tune_T). "Speichern" ("Kopie
    # speichern" of an own preset, which itself stays as it was): the values into the first free slot, then its
    # name; "Umbenennen" and "Löschen" (after the question) work on the own preset's slot; "Zurücksetzen" puts
    # the preset's values back, for an own one those it had when the page opened (since 1.14 without a question).
    # Leaving the page (edit_leave): the values of an own preset go into its slot (1.14).
    a.label("edit_leave")
    a.call("lst_own")
    a.jcc_short("js", "edit_leave_done")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    a.jmp("lst_store")
    a.label("edit_leave_done")
    a.raw("C3", "ret")
    # The text of the button that leaves an edit page (page esi+140h, else nothing): "Speichern" while the values of an own
    # preset are not those in its slot, else "Zurück" (user 2026-12-22). esi = menu, ebp = tune_T. Keeps every register.
    ins(a, f"edit_back:; pushad; mov ebx,[ebp+{at(a, GP_POINTER)}]; mov ecx,[esi+0x140]; cmp ecx,{PAGE_KART}; je edit_back_tune; cmp ecx,{PAGE_CHARS}; je edit_back_figl",
        f"cmp ecx,{PAGE_ITEMD}; jne. edit_back_out; mov edi,{ITEMD_ITEM_SAVE + 4}; mov edx,[ebx+{ITEM_PRESET_VALUE}]; call itml_own; jmp edit_back_list",
        f"edit_back_figl:; mov edi,{CHARS_ITEM_SAVE + 4}; mov edx,[ebx+{CHARS_PRESET_VALUE}]; call figl_own",
        f"edit_back_list:; js edit_back_same; add eax,{LIST_OWN0}; cmp eax,edx; je edit_back_same; jmp edit_back_changed",
        f"edit_back_tune:; mov edi,{EDIT_ITEM_BACK}; call edit_own; js edit_back_same; push edi; mov eax,[ebx+{TUNE_LAST}]; call tune_preset_ptr; call tune_equal; pop edi; je edit_back_same",
        f"edit_back_changed:; mov ecx,{TXT_EDIT_BUTTON0}; jmp edit_back_set", f"edit_back_same:; mov ecx,{TXT_EDIT_BUTTON0 + 4}",
        "edit_back_set:; sub esp,28")
    get_text(a, "51", "push        ecx")
    ins(a, "mov edx,eax; mov eax,edi; call item_setstr; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, "add esp,28", "edit_back_out:; popad; ret")
    a.label("edit_save")
    a.call("lst_free")
    a.jcc_short("jns", "edit_save_slot")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # every slot taken: the explanation says so
    a.raw("68 " + _le(TXT_EDIT_FULL), "push        %s" % _imm(TXT_EDIT_FULL))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.call("lst_item0")
    a.raw("83 C0 %02X" % (len(EDIT_BUTTONS) + 1), "add         eax,%s" % _imm(len(EDIT_BUTTONS) + 1))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")
    a.label("edit_save_slot")                     # eax = the slot: "Eigene N" until named
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    a.call("lst_store")
    a.call("play_toggle")
    a.jmp_short("own_rename")
    a.label("edit_rename")
    a.call("lst_own")
    a.jcc_near("js", "tune_out")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    a.jmp_short("own_rename")
    a.label("edit_delete")
    a.call("lst_own")
    a.jcc_near("js", "tune_out")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    t_store(a, CONF_KIND, CONF_OWN_DELETE)
    open_page(a, PAGE_CONF)
    a.jmp("tune_out")
    a.label("edit_reset")
    ins(a, f"call lst_reset; call play_toggle; mov eax,{EDIT_ITEM_RESET - EDIT_ITEM_SAVE}; call lst_edit; jmp. tune_out")
    # "Umbenennen": the game's name page, with the name of slot OWN_CUR in the field
    a.label("own_rename")
    open_page(a, PAGE_NAME)
    a.raw("C7 83 %s 01 00 00 00" % _le(OWN_FLAG), "mov         dword ptr [ebx+%08Xh],1" % OWN_FLAG)
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("8B D4", "mov         edx,esp")
    a.call("lst_slot_name")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")    # the typed name
    a.raw("8B D4", "mov         edx,esp")
    a.call("str_setc")
    a.raw("8B 86 90 01 00 00", "mov         eax,dword ptr [esi+00000190h]")   # its length
    a.raw("89 86 74 01 00 00", "mov         dword ptr [esi+00000174h],eax")   # = the cursor
    a.raw("68 " + _le(TXT_OWN_RENAME_TITLE), "push        %s" % _imm(TXT_OWN_RENAME_TITLE))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B8 03 00 00 00", "mov         eax,3")                  # the title
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_OWN_RENAME), "push        %s" % _imm(TXT_OWN_RENAME))
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("B8 02 00 00 00", "mov         eax,2")                  # the prompt
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.label("tune_out")
    a.raw("B8 9D FF FF FF", "mov         eax,0FFFFFF9Dh")            # what the stock handler returns
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C2 04 00", "ret         4")
