"""The input of the tuning class's pages: the rows of the edit page and of "Gegner", the tuning
page's cursor, the edit page's buttons. Also the name labels of the settings page's rows.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *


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
    a.jcc_short("je", "tune_item_row_tuning")
    a.call("sub_rows")
    a.raw("03 C1", "add         eax,ecx")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jl", "tune_item_row_none")       # no item selected (-1)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jge", "tune_item_row_none")
    a.jmp("opp_item_map")                         # "Gegner": in the order of OPP_ITEM_ROWS
    # The row of "Gegner" that its item n shows: eax = 9 + n -> eax = OPP_ITEM_ROWS[n]; of
    # "Figuren": eax = 14 + n -> CHARS_ITEM_ROWS[n]; any other row stays. Keeps the other registers.
    a.label("opp_item_map")
    a.raw("83 F8 %02X" % ROW_OPP, "cmp         eax,%s" % _imm(ROW_OPP))
    a.jcc_short("jb", "opp_item_map_done")
    a.raw("83 F8 %02X" % ROW_LAST, "cmp         eax,%s" % _imm(ROW_LAST))
    a.jcc_short("ja", "opp_item_map_done")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    disp = tdisp(a, "opp_item_rows") - ROW_OPP & 0xFFFFFFFF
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
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_OWN, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_OWN))
    a.jcc_short("jne", "tune_settext_tuning")
    a.call("own_text")
    a.jmp_short("tune_settext_set")
    a.label("tune_settext_tuning")
    a.call("tune_item_row")
    a.raw("50", "push        eax")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("tune_text")
    a.raw("58", "pop         eax")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jle", "tune_settext_set")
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
    for name, page in (("kart", PAGE_KART), ("opp", PAGE_OPP), ("chars", PAGE_CHARS)):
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
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_short("jne", "tune_refresh_end")
    a.raw("8B D4", "mov         edx,esp")         # the edit page: its title ("(geändert)")
    a.call("edit_title_text")
    a.raw("B8 " + _le(EDIT_ITEM_TITLE), "mov         eax,%s" % _imm(EDIT_ITEM_TITLE))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.label("tune_refresh_end")
    a.raw("81 C4 04 01 00 00", "add         esp,104h")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # The explanation on a detail page follows the selected item: the text of its row, or
    # nothing while "Zurück" (or no item) is selected. esi = menu, ebx = GameParameters,
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_info")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", "tune_info_done")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call("tune_names")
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
    for name, page in (("kart", PAGE_KART), ("chars", PAGE_CHARS)):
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
    for name, page in (("kart", PAGE_KART), ("opp", PAGE_OPP)):
        a.raw("BB " + _le(TUNE_LIMIT_ITEM[name] + 2), "mov         ebx,%s" % _imm(TUNE_LIMIT_ITEM[name] + 2))
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_short("je", "tune_names_go")
    a.raw("83 F9 %02X" % PAGE_CHARS, "cmp         ecx,%s" % _imm(PAGE_CHARS))
    a.jcc_near("jne", "tune_names_done")
    a.call("chars_names")                         # "Figuren": one name per character
    a.jmp("tune_names_done")
    a.label("tune_names_go")
    a.raw("33 FF", "xor         edi,edi")
    a.label("tune_names_next")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jle", "tune_names_done")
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
    a.raw("61", "popad")
    a.jmp(PAGE_UPDATE_MAIN)

    # The names of the settings page (labels 12..19). esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("opt_names")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    for k, item in enumerate(OPTIONS_NAMED):
        a.raw("B8 " + _le(TXT_OPT_NAMES + k), "mov         eax,%s" % _imm(TXT_OPT_NAMES + k))
        a.raw("83 BE 48 01 00 00 %02X" % item, "cmp         dword ptr [esi+00000148h],%s" % _imm(item))
        a.jcc_short("jne", "opt_names_%d" % k)
        a.raw("83 C0 08", "add         eax,8")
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
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jne", "tune_step")
    # Row 0, "Vorlage": the next or previous preset (built-in ones, then the filled own
    # slots), counted from the one the values equal (see tune_match), or else from the one
    # copied last.
    # Its values go into the rows.
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("52", "push        edx")
    a.call("tune_match")
    a.raw("5A", "pop         edx")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jge", "tune_preset_next")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "tune_preset_next")
    a.raw("B8 " + _le(TUNE_PRESET_DEFAULT), "mov         eax,%s" % _imm(TUNE_PRESET_DEFAULT))
    a.label("tune_preset_next")
    a.raw("03 C2", "add         eax,edx")
    a.jcc_short("jge", "tune_preset_low_ok")
    a.raw("83 C0 %02X" % PRESETS_ALL, "add         eax,%s" % _imm(PRESETS_ALL))   # before the first: the last
    a.label("tune_preset_low_ok")
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "tune_preset_high_ok")
    a.raw("33 C0", "xor         eax,eax")                                   # behind the last: the first
    a.label("tune_preset_high_ok")
    a.call("tune_preset_ptr")
    a.jcc_short("je", "tune_preset_next")                                  # an empty slot: one further
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.call("preset_load")
    a.jmp_short("tune_step_refresh")

    # One step up or down for a value, then its row shows the new value.
    # eax = row (1..8), edx = +1 or -1, esi = menu, ebp = tune_T.
    a.label("tune_step")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    t_mov(a, "ebx", GP_POINTER)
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
    a.call("chars_preset")                        # "Pro Figur": a preset's values in, or the own ones back
    a.raw("89 02", "mov         dword ptr [edx],eax")
    a.raw("83 FF %02X" % ROW_PERCHAR, "cmp         edi,%s" % _imm(ROW_PERCHAR))
    a.jcc_short("jne", "tune_step_refresh")
    open_page(a, PAGE_OPP)                        # "Pro Figur": "Gegner" anew (Tempo and Verbesserte
    select_item(a, OPP_ITEM_PERCHAR)              # Gegner shown or hidden), the cursor stays on it
    a.label("tune_step_refresh")
    a.call("tune_refresh")
    a.label("tune_step_done")
    a.call("play_toggle")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The new value of a row: eax = step * (+1 or -1), edx = the value's address, edi = row,
    # ebp = tune_T. Returns eax = value + eax, or on a "Tempo" row (ROW_OPP, the seven of
    # "Figuren") the next value of TEMPO_STEPS in eax's direction (model.tempo_step); on "Karts"
    # (ROW_KARTS) at least kart_min, so two players keep a computer kart; below it KARTS_RANDOM
    # ("Zufall"), and right from there kart_min again. Keeps the other registers.
    a.label("tempo_add")
    a.raw("83 FF %02X" % ROW_OPP, "cmp         edi,%s" % _imm(ROW_OPP))
    a.jcc_short("je", "tempo_add_steps")
    a.raw("83 FF %02X" % ROW_KARTS, "cmp         edi,%s" % _imm(ROW_KARTS))
    a.jcc_short("je", "tempo_add_karts")
    a.raw("57", "push        edi")
    a.raw("83 EF %02X" % ROW_CHAR_TEMPO, "sub         edi,%s" % _imm(ROW_CHAR_TEMPO))
    a.raw("83 FF %02X" % CHARS, "cmp         edi,%s" % _imm(CHARS))
    a.raw("5F", "pop         edi")                                  # keeps the flags
    a.jcc_short("jb", "tempo_add_steps")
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


def emit_tune_wrap(a):
    """A row of two values turns around (tune_wrap2): right on the second gives the first."""
    # A row of two values (maximum - minimum = step, e.g. "Pro Figur", "Startplatz", "Verbessert"
    # of "Figuren") turns around, as the game's own switches: below the minimum the maximum,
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
    # "An" of "Figuren" (rows ROW_CHAR_ON..+6; user 2026-12-13: "at least one character always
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


def emit_chars_preset(a):
    """The presets of "Pro Figur" (chars_preset, #41 point 2; model.perchar_choose, perchar_edit)."""
    # Before a row's new value is stored (tune_step): eax = the new value, edx = its address,
    # edi = row, ebx = GameParameters, ebp = tune_T. Row "Pro Figur" from "Aus" / "Eigene" onto a
    # preset: the 14 values of "Figuren" ("Tempo", "Verbessert") are kept in CHARS_OWN_VALUES (words)
    # and the preset's go into the rows; from a preset onto another: its values; from a preset back
    # to "Aus" / "Eigene": the kept ones return. "Tempo" or "Verbessert" of "Figuren" changed while
    # a preset is chosen: the row becomes "Eigene" (the rows keep the changed values). Keeps every
    # register.
    assert CHAR_SMART_VALUES == CHAR_TEMPO_VALUES + 4 * CHARS and CHARS_OWN_N == 2 * CHARS
    a.label("chars_preset")
    a.raw("83 FF %02X" % ROW_PERCHAR, "cmp         edi,%s" % _imm(ROW_PERCHAR))
    a.jcc_short("je", "chars_preset_row")
    a.raw("83 FF %02X" % ROW_CHAR_TEMPO, "cmp         edi,%s" % _imm(ROW_CHAR_TEMPO))
    a.jcc_short("jb", "chars_preset_done")
    a.raw("83 FF %02X" % ROW_CHAR_ON, "cmp         edi,%s" % _imm(ROW_CHAR_ON))
    a.jcc_short("jae", "chars_preset_done")
    a.raw("83 BB %s %02X" % (_le(PERCHAR_VALUE), PERCHAR_PRESET0),
          "cmp         dword ptr [ebx+%08Xh],%s" % (PERCHAR_VALUE, _imm(PERCHAR_PRESET0)))
    a.jcc_short("jb", "chars_preset_done")
    a.raw("C7 83 %s %s" % (_le(PERCHAR_VALUE), _le(PERCHAR_OWN)),
          "mov         dword ptr [ebx+%08Xh],%s" % (PERCHAR_VALUE, _imm(PERCHAR_OWN)))   # edited: "Eigene"
    a.label("chars_preset_done")
    a.raw("C3", "ret")
    a.label("chars_preset_row")
    a.raw("51", "push        ecx")
    a.raw("56", "push        esi")
    a.raw("8B 0A", "mov         ecx,dword ptr [edx]")                  # the value until now
    a.raw("83 F9 %02X" % PERCHAR_PRESET0, "cmp         ecx,%s" % _imm(PERCHAR_PRESET0))
    a.jcc_short("jae", "chars_preset_from")
    a.raw("83 F8 %02X" % PERCHAR_PRESET0, "cmp         eax,%s" % _imm(PERCHAR_PRESET0))
    a.jcc_short("jb", "chars_preset_out")                              # "Aus" <-> "Eigene": nothing
    a.raw("33 C9", "xor         ecx,ecx")                              # onto a preset: keep the own values
    a.label("chars_preset_keep")
    a.raw("8B B4 8B " + _le(CHAR_TEMPO_VALUES), "mov         esi,dword ptr [ebx+ecx*4+%08Xh]" % CHAR_TEMPO_VALUES)
    a.raw("66 89 B4 4B " + _le(CHARS_OWN_VALUES), "mov         word ptr [ebx+ecx*2+%08Xh],si" % CHARS_OWN_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN_N, "cmp         ecx,%s" % _imm(CHARS_OWN_N))
    a.jcc_short("jb", "chars_preset_keep")
    a.jmp_short("chars_preset_load")
    a.label("chars_preset_from")
    a.raw("83 F8 %02X" % PERCHAR_PRESET0, "cmp         eax,%s" % _imm(PERCHAR_PRESET0))
    a.jcc_short("jae", "chars_preset_load")
    a.raw("33 C9", "xor         ecx,ecx")                              # back from a preset: the own values
    a.label("chars_preset_back")
    a.raw("0F BF B4 4B " + _le(CHARS_OWN_VALUES), "movsx       esi,word ptr [ebx+ecx*2+%08Xh]" % CHARS_OWN_VALUES)
    a.raw("89 B4 8B " + _le(CHAR_TEMPO_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],esi" % CHAR_TEMPO_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN_N, "cmp         ecx,%s" % _imm(CHARS_OWN_N))
    a.jcc_short("jb", "chars_preset_back")
    a.jmp_short("chars_preset_out")
    a.label("chars_preset_load")                                       # the preset's values (chars_presets)
    a.raw("50", "push        eax")
    a.raw("6B F0 %02X" % (2 * CHARS_OWN_N), "imul        esi,eax,%s" % _imm(2 * CHARS_OWN_N))
    a.raw("03 F5", "add         esi,ebp")
    a.raw("33 C9", "xor         ecx,ecx")
    disp = tdisp(a, "chars_presets") - PERCHAR_PRESET0 * 2 * CHARS_OWN_N & 0xFFFFFFFF
    a.label("chars_preset_next")
    a.raw("0F BF 84 4E " + _le(disp), "movsx       eax,word ptr [esi+ecx*2+%08Xh]" % disp)
    a.raw("89 84 8B " + _le(CHAR_TEMPO_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],eax" % CHAR_TEMPO_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN_N, "cmp         ecx,%s" % _imm(CHARS_OWN_N))
    a.jcc_short("jb", "chars_preset_next")
    a.raw("58", "pop         eax")
    a.label("chars_preset_out")
    a.raw("5E", "pop         esi")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")


def emit_chars_names(a):
    """The names of the page "Figuren" (chars_names): the row of the selected item in orange."""
    # The eight names of "Figuren" (behind its explanation: the seven characters and "Du"), the one
    # of the selected item's row in orange (items n, n + 7, n + 14, n + 21 are the same character,
    # item CHARS_ITEM_DU is "Du"). esi = menu, ebp = tune_T.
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
    a.raw("B8 " + _le(TXT_TUNE_NAME), "mov         eax,%s" % _imm(TXT_TUNE_NAME))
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
    a.raw("83 F8 %02X" % PICK_ITEM_BACK, "cmp         eax,%s" % _imm(PICK_ITEM_BACK))
    a.jcc_short("ja", "pick_update_moved")               # (none: -1)
    a.raw("51", "push        ecx")
    a.call("pick_target")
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
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "pick_update_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_short("jb", "pick_update_load")
    for item, page in ((PICK_ITEM_EDIT, PAGE_KART), (PICK_ITEM_NEXT, PAGE_CHARACTER)):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_short("jne", "pick_update_not%d" % item)
        open_page(a, page)
        a.jmp("tune_out")
        a.label("pick_update_not%d" % item)
    a.raw("83 F8 %02X" % PICK_ITEM_BACK, "cmp         eax,%s" % _imm(PICK_ITEM_BACK))
    a.jcc_near("jne", "tune_out")
    a.label("pick_update_back")
    open_page(a, PAGE_CLASS)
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
    a.label("pick_update_next")
    select_item(a, PICK_ITEM_NEXT)
    a.jmp("tune_out")

    # Where does way ecx (0 up, 1 down, 2 left, 3 right) lead from item eax of the tuning page?
    # pick_nav, past what is hidden: up and down go on in the column; left and right take the
    # nearest shown entry above in that column (only the own column hides entries, items 0..),
    # else the next column. esi = menu, ebp = tune_T. Returns eax. Clobbers edx.
    nav = tdisp(a, "pick_nav")
    a.label("pick_target")
    a.raw("6B D1 %02X" % PICK_NAV_N, "imul        edx,ecx,%s" % _imm(PICK_NAV_N))
    a.raw("03 D0", "add         edx,eax")
    a.raw("0F B6 84 15 " + _le(nav), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % nav)
    a.raw("3D " + _le(PICK_LAST_ITEM), "cmp         eax,%s" % _imm(PICK_LAST_ITEM))
    a.jcc_short("jne", "pick_target_type")
    t_mov(a, "eax", PICK_LAST)
    a.label("pick_target_type")
    a.raw("6B D0 %02X" % MENU_ITEM_SIZE, "imul        edx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 96 34 01 00 00", "add         edx,dword ptr [esi+00000134h]")
    a.raw("83 3A 00", "cmp         dword ptr [edx],0")
    a.jcc_short("jne", "pick_target_done")               # shown (a button)
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("jae", "pick_target_side")
    a.label("pick_target_on")
    a.raw("6B D1 %02X" % PICK_NAV_N, "imul        edx,ecx,%s" % _imm(PICK_NAV_N))
    a.raw("03 D0", "add         edx,eax")
    a.raw("0F B6 84 15 " + _le(nav), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % nav)
    a.jmp_short("pick_target_type")
    a.label("pick_target_side")
    a.raw("8B D0", "mov         edx,eax")
    a.label("pick_target_scan")
    a.raw("4A", "dec         edx")
    a.jcc_short("js", "pick_target_on")
    a.raw("50", "push        eax")
    a.raw("6B C2 %02X" % MENU_ITEM_SIZE, "imul        eax,edx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 86 34 01 00 00", "add         eax,dword ptr [esi+00000134h]")
    a.raw("83 38 00", "cmp         dword ptr [eax],0")
    a.raw("58", "pop         eax")
    a.jcc_short("je", "pick_target_scan")
    a.raw("8B C2", "mov         eax,edx")
    a.label("pick_target_done")
    a.raw("C3", "ret")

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
    a.raw("83 F8 %02X" % PAGE_KART, "cmp         eax,%s" % _imm(PAGE_KART))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_CHARS, "cmp         eax,%s" % _imm(PAGE_CHARS))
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
    a.call(MENU_NAVIGATE)
    t_mov(a, "ebx", GP_POINTER)
    a.call("tune_info")                           # the explanation of the selected row
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_short("jne", "tune_no_back")
    a.label("tune_sub_back")                      # "menu back", or "Zurück": the edit page goes back to
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_short("jne", "tune_sub_back_chars")     # the tuning page (its cursor on the values' entry)
    open_page(a, PAGE_TUNING)
    a.jmp("tune_out")
    a.label("tune_sub_back_chars")                # "Figuren": "Gegner" (the cursor on "Figuren")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_CHARS, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_CHARS))
    a.jcc_short("jne", "tune_sub_back_opp")
    open_page(a, PAGE_OPP)
    select_item(a, OPP_ITEM_CHARS)
    a.jmp("tune_out")
    a.label("tune_sub_back_opp")
    open_page(a, PAGE_CHAMP)                         # "Gegner": the championship page, the cursor on
    select_item(a, CHAMP_ITEM_START)                 # "Starte Meisterschaft" (user, 2026-12-12)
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
    a.jcc_near("jne", "tune_out")                 # "select" on the row itself does nothing, as for "Qualität"
    a.raw("C6 86 9D 01 00 00 01", "mov         byte ptr [esi+0000019Dh],1")
    a.jmp("tune_right")
    a.label("tune_buttons")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_near("jne", "tune_sub_button")          # "Gegner" has one button: "Zurück"
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    for item, label in ((EDIT_ITEM_SAVE, "edit_save"), (EDIT_ITEM_RENAME, "edit_rename"),
                        (EDIT_ITEM_DELETE, "edit_delete"), (EDIT_ITEM_RESET, "edit_reset"),
                        (EDIT_ITEM_BACK, "tune_sub_back")):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_near("je", label)
    a.jmp("tune_out")
    a.label("tune_sub_button")                    # "Gegner": "Figuren" or "Zurück"; "Figuren": "Zurück"
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # (no item: a click beside every item)
    a.jcc_near("jl", "tune_out")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_OPP, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_OPP))
    a.jcc_near("jne", "tune_sub_back")
    a.raw("83 BE 48 01 00 00 %02X" % OPP_ITEM_CHARS, "cmp         dword ptr [esi+00000148h],%s" % _imm(OPP_ITEM_CHARS))
    a.jcc_near("jne", "tune_sub_back")
    open_page(a, PAGE_CHARS)
    a.jmp("tune_out")
    a.label("tune_no_select")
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
    # The edit page's buttons (esi = menu, ebx = GameParameters, ebp = tune_T). "Speichern": values
    # from an own preset go back into its slot (after the question), others into the first free
    # slot, then its name; "Umbenennen" and "Löschen" (after the question) work on that slot;
    # "Zurücksetzen" puts the preset's values back (after the question).
    a.label("edit_save")
    a.call("edit_own")
    a.jcc_short("js", "edit_save_new")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    t_store(a, CONF_KIND, CONF_OWN_SAVE)
    open_page(a, PAGE_CONF)
    a.jmp("tune_out")
    a.label("edit_save_new")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("edit_save_free")
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("C1 E2 05", "shl         edx,5")
    a.raw("66 83 BC 13 %s 00" % _le(OWN_BASE + OWN_FILLED), "cmp         word ptr [ebx+edx+%08Xh],0" % (OWN_BASE + OWN_FILLED))
    a.jcc_short("je", "edit_save_slot")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % OWN_SLOTS, "cmp         ecx,%s" % _imm(OWN_SLOTS))
    a.jcc_short("jb", "edit_save_free")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # every slot taken: the explanation says so
    a.raw("68 " + _le(TXT_EDIT_FULL), "push        %s" % _imm(TXT_EDIT_FULL))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["kart"] + 1), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["kart"] + 1))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")
    a.label("edit_save_slot")                     # ecx = the slot, edx = its offset
    a.raw("89 8B " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],ecx" % OWN_CUR)
    a.raw("8D BC 13 " + _le(OWN_BASE), "lea         edi,[ebx+edx+%08Xh]" % OWN_BASE)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("edit_save_copy")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "edit_save_copy")           # the last value (never 0) marks the slot as filled
    a.raw("C6 47 %02X 00" % OWN_NAME, "mov         byte ptr [edi+%s],0" % _imm(OWN_NAME))   # "Eigene N" until named
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 C0 %02X" % len(TUNE_PRESETS), "add         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.call("play_toggle")
    a.jmp_short("own_rename")
    a.label("edit_rename")
    a.call("edit_own")
    a.jcc_near("js", "tune_out")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    a.jmp_short("own_rename")
    a.label("edit_delete")
    a.call("edit_own")
    a.jcc_near("js", "tune_out")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    t_store(a, CONF_KIND, CONF_OWN_DELETE)
    open_page(a, PAGE_CONF)
    a.jmp("tune_out")
    a.label("edit_reset")
    t_store(a, CONF_KIND, CONF_TUNE_RESET)
    open_page(a, PAGE_CONF)
    a.jmp("tune_out")
    # "Umbenennen": the game's name page, with the name of slot OWN_CUR in the field
    a.label("own_rename")
    open_page(a, PAGE_NAME)
    a.raw("C7 83 %s 01 00 00 00" % _le(OWN_FLAG), "mov         dword ptr [ebx+%08Xh],1" % OWN_FLAG)
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("8B D4", "mov         edx,esp")
    a.call("own_name")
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
