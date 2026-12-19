"""The page "Erweitert" (PAGE_ERW, opened by its button on the championship page; user 2026-12-19): the
buttons "Tuning" (tuning class only), "Gegner" and "Items", each with its values in a small line, and
"Alles zufällig" and "Alles Standard" for all of them at once.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .opponents import champ_line


def cmp_mem(a, target, value):          # cmp dword ptr [ebp+disp],imm8
    t_mem(a, "83", 7, target, "cmp         dword ptr %%s,%s" % _imm(value))
    a.buf += bytes([value])


def erw_value(a, off, std, text_id):
    """Adds the value at [ebx+off] to the line when it is not `std` (erw_add)."""
    lab = "erw_value_%x" % off
    a.raw("8B 8B " + _le(off), "mov         ecx,dword ptr [ebx+%08Xh]" % off)
    a.raw("83 F9 %02X" % (std & 0xFF), "cmp         ecx,%s" % _imm(std))
    a.jcc_short("je", lab)
    a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
    a.call("erw_add")
    a.label(lab)


def erw_print(a, text_id, parts):
    """erw_text: the line with the strings at these offsets of its frame, then its end."""
    for off in reversed(parts):
        a.raw("8D 87 " + _le(off), "lea         eax,[edi+%08Xh]" % off)
        a.raw("50", "push        eax")
    a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.jmp("erw_text_done")


def emit_erw_texts(a):
    """The names of what is chosen: erw_opp, erw_items (the parts of the line under the button "Erweitert"),
    erw_tune_text (the line of "Tuning" on the page)."""
    # The name of the tuning values' preset ("Geändert" without one) into edx (20h bytes).
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("erw_tune_name")
    a.raw("52", "push        edx")
    a.call("tune_match")
    a.raw("5A", "pop         edx")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jns", "tune_preset_name")
    a.raw("68 " + _le(TXT_PICK_CHANGED), "push        %s" % _imm(TXT_PICK_CHANGED))
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C3", "ret")

    # "Mondfahrt, Spitze etwa 220 km/h" into edx (OPP_TEXT_BUF bytes). ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("erw_tune_text")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("8B F2", "mov         esi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B D4", "mov         edx,esp")
    a.call("erw_tune_name")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.call("tune_top")
    a.raw("8B CC", "mov         ecx,esp")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_ERW_TUNE_LINE), "push        %s" % _imm(TXT_ERW_TUNE_LINE))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 30", "add         esp,30h")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # What stands for the whole page "Gegner" / "Items" into edx (OPP_TEXT_BUF bytes; model.erw_parts): with "Pro
    # Figur" / "Pro Item" on (and open in the walkthrough) the chosen entry's name, else the changed values, "Tempo
    # 120 %, Karts 20" ("Standard" without one). ebx = GameParameters, ebp = tune_T, behind tune_defaults.
    # Clobbers eax, ecx, edx.
    for p, on, std, preset, name in (("opp", "opp_perchar", CHARS_STD, CHARS_PRESET_VALUE, "figl_name"),
                                     ("items", "items_peritem", ITEMS_STD, ITEM_PRESET_VALUE, "itml_name")):
        lab = "erw_" + p
        a.label(lab)
        a.raw("56", "push        esi")
        a.raw("57", "push        edi")
        a.raw("8B F2", "mov         esi,edx")
        a.raw("8B FA", "mov         edi,edx")
        if p == "items":                                  # not open yet in the walkthrough: "Standard"
            t_tour(a, TOUR_ITEMS)
            a.jcc_near("jb", lab + "_std")
        a.raw("8B C3", "mov         eax,ebx")
        a.call(on)
        a.jcc_short("jne", lab + "_rows")
        a.raw("8B 83 " + _le(preset), "mov         eax,dword ptr [ebx+%08Xh]" % preset)
        a.raw("83 F8 %02X" % std, "cmp         eax,%s" % _imm(std))
        a.jcc_near("jne", lab + "_name")
        a.jmp(lab + "_more")
        a.label(lab + "_rows")
        if p == "opp":
            erw_value(a, OPP_VALUE, OPP_STANDARD, TXT_ERW_V_TEMPO)
            erw_value(a, NEW_VALUE, 0, TXT_ERW_V_NEW)
        else:
            erw_value(a, ITEM_SPECIAL_VALUE, 0, TXT_ERW_V_SPECIAL)
        a.label(lab + "_more")
        if p == "opp":
            t_tour(a, TOUR_KARTS)
            a.jcc_short("jb", lab + "_end")
            a.raw("8B C3", "mov         eax,ebx")
            a.call("kart_setting")
            a.raw("83 F9 %02X" % KARTS_STOCK, "cmp         ecx,%s" % _imm(KARTS_STOCK))
            a.jcc_short("je", lab + "_start")
            a.call("kart_text")
            a.raw("B8 " + _le(TXT_ERW_V_KARTS), "mov         eax,%s" % _imm(TXT_ERW_V_KARTS))
            a.call("erw_add")
            a.label(lab + "_start")
            erw_value(a, STARTPOS_VALUE, 0, TXT_ERW_V_START)
        else:
            a.raw("8B 83 " + _le(ITEM_RESPAWN_VALUE), "mov         eax,dword ptr [ebx+%08Xh]" % ITEM_RESPAWN_VALUE)
            a.raw("83 F8 %02X" % RESPAWN_STD, "cmp         eax,%s" % _imm(RESPAWN_STD))
            a.jcc_short("je", lab + "_end")
            a.raw("83 EC 20", "sub         esp,20h")
            a.raw("8B D4", "mov         edx,esp")
            a.call("items_secs")
            a.raw("8B CC", "mov         ecx,esp")
            a.raw("B8 " + _le(TXT_ERW_V_BOX), "mov         eax,%s" % _imm(TXT_ERW_V_BOX))
            a.call("erw_add")
            a.raw("83 C4 20", "add         esp,20h")
        a.label(lab + "_end")
        a.raw("3B FE", "cmp         edi,esi")
        a.jcc_short("je", lab + "_std")
        a.raw("C6 47 FE 00", "mov         byte ptr [edi-2],0")               # (the last ", ")
        a.jmp_short(lab + "_done")
        a.label(lab + "_std")
        a.raw("B8 " + _le(std), "mov         eax,%s" % _imm(std))
        a.label(lab + "_name")
        a.raw("8B D6", "mov         edx,esi")
        a.call(name)
        a.label(lab + "_done")
        a.raw("5F", "pop         edi")
        a.raw("5E", "pop         esi")
        a.raw("C3", "ret")

    # Text eax with the value ecx and ", " to edi, the end of the string so far, which moves on. ebp = tune_T.
    # Clobbers eax, ecx, edx.
    a.label("erw_add")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.label("erw_add_end")
    a.raw("80 3F 00", "cmp         byte ptr [edi],0")
    a.jcc_short("je", "erw_add_comma")
    a.raw("47", "inc         edi")
    a.jmp_short("erw_add_end")
    a.label("erw_add_comma")
    a.raw("C7 07 2C 20 00 00", "mov         dword ptr [edi],202Ch")
    a.raw("83 C7 02", "add         edi,2")
    a.raw("C3", "ret")


def emit_erw_line(a):
    """The line under the button "Erweitert" (erw_text)."""
    # "Gegner: Riesen, Items: Standard", in the tuning class with "Tuning: Mondfahrt" in front, into edx
    # (CHAMP_LINE_BUF bytes). With many values two lines, "Gegner" alone in the first (km_erw2 = 1).
    # ebp = tune_T. Clobbers eax, ecx, edx.
    # Frame (edi): +0 the tuning preset, +20h "Gegner", +20h + OPP_TEXT_BUF "Items".
    opp, items = 0x20, 0x20 + OPP_TEXT_BUF
    frame = items + OPP_TEXT_BUF
    a.label("erw_text")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F2", "mov         esi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("81 EC " + _le(frame), "sub         esp,%s" % _imm(frame))
    a.raw("8B FC", "mov         edi,esp")
    a.raw("C6 07 00", "mov         byte ptr [edi],0")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "erw_text_names")
    a.raw("8B D7", "mov         edx,edi")
    a.call("erw_tune_name")
    a.label("erw_text_names")
    for off, name in ((opp, "erw_opp"), (items, "erw_items")):
        a.raw("8D 97 " + _le(off), "lea         edx,[edi+%08Xh]" % off)
        a.call(name)
    t_store(a, "km_erw2", 0)
    a.raw("33 C9", "xor         ecx,ecx")                 # the characters of all three
    for k, off in enumerate((0, opp, items)):
        a.raw("8D 97 " + _le(off), "lea         edx,[edi+%08Xh]" % off)
        a.label("erw_text_len%d" % k)
        a.raw("80 3A 00", "cmp         byte ptr [edx],0")
        a.jcc_short("je", "erw_text_end%d" % k)
        a.raw("42", "inc         edx")
        a.raw("41", "inc         ecx")
        a.jmp_short("erw_text_len%d" % k)
        a.label("erw_text_end%d" % k)
    # the cases: with "Tuning", with "Items"; one line or two
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_near("jne", "erw_text_00")
    for tune, no_items, with_items in ((1, (TXT_TOUR_LINE_TUNE, TXT_TOUR_LINE2_TUNE), (TXT_ERW_LINE_TUNE, TXT_ERW_LINE2_TUNE)),
                                       (0, (TXT_TOUR_LINE, None), (TXT_ERW_LINE, TXT_ERW_LINE2))):
        if not tune:
            a.label("erw_text_00")
        t_tour(a, TOUR_ITEMS)
        a.jcc_near("jae", "erw_text_%d1" % tune)
        for (one, two), more in ((no_items, []), (with_items, [items])):
            lab = "erw_text_%d%d" % (tune, bool(more))
            if more:
                a.label(lab)
            if two:
                a.raw("83 F9 %02X" % ERW_ONE_LINE, "cmp         ecx,%s" % _imm(ERW_ONE_LINE))
                a.jcc_short("ja", lab + "_two")
            erw_print(a, one, [0] * tune + [opp] + more)
            if two:
                a.label(lab + "_two")
                t_store(a, "km_erw2", 1)
                erw_print(a, two, [opp] + [0] * tune + more)
    a.label("erw_text_done")
    a.raw("8D A7 " + _le(frame), "lea         esp,[edi+%08Xh]" % frame)
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_erw_page(a):
    """The page "Erweitert" as the menu builds it (erw_build)."""
    # ecx = menu. Outside the tuning class its button and line are empty labels, so the items keep their
    # numbers, and the other two rows stand further up. The cursor: the first button.
    a.label("erw_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    for text_id, text, y in zip((TXT_ERW_TUNE, TXT_CHAMP_OPP, TXT_ITEMS_BUTTON), ("erw_tune_text", "opp_text", "items_text"),
                                ERW_Y_ROWS):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
        champ_line(a, text, y + ERW_Y_LINE)
    for text_id, y in ((TXT_ERW_RANDOM, ERW_Y_RANDOM), (TXT_ERW_STD, ERW_Y_STD), (TXT_BACK, TUNE_Y_BACK)):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    a.raw("B8 " + _le(TXT_ERW_TITLE), "mov         eax,%s" % _imm(TXT_ERW_TITLE))
    a.call("tune_title")
    # the walkthrough: "Alles zufällig" and "Items" come later
    t_tour(a, TOUR_EVERYTHING)
    a.jcc_short("jae", "erw_build_random")
    a.raw("B8 " + _le(ERW_ITEM_RANDOM), "mov         eax,%s" % _imm(ERW_ITEM_RANDOM))
    a.call("tour_hide")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    item_float(a, ERW_ITEM_STD, 0x28, ERW_Y_STD_ALONE)
    a.label("erw_build_random")
    t_tour(a, TOUR_ITEMS)
    a.jcc_near("jae", "erw_build_rows")
    for item in (ERW_ITEM_ITEMS, ERW_ITEM_ITEMS_LINE):
        a.raw("B8 " + _le(item), "mov         eax,%s" % _imm(item))
        a.call("tour_hide")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    for item, y in zip((ERW_ITEM_TUNE, ERW_ITEM_OPP), ERW_Y_ROWS_PLAIN):
        item_float(a, item, 0x28, y)
        item_float(a, item + 1, 0x28, y + ERW_Y_LINE)
    a.label("erw_build_rows")
    select_item(a, ERW_ITEM_TUNE)
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_near("je", "erw_build_done")
    select_item(a, ERW_ITEM_OPP)
    for item in (ERW_ITEM_TUNE, ERW_ITEM_TUNE_LINE):
        a.raw("6A 00", "push        0")
        a.raw("B8 " + _le(item), "mov         eax,%s" % _imm(item))
        a.raw("8B D4", "mov         edx,esp")
        a.call("item_setstr")
        a.raw("59", "pop         ecx")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    a.raw("C7 00 00 00 00 00", "mov         dword ptr [eax],0")          # (the keys skip a label)
    for item, y in zip((ERW_ITEM_OPP, ERW_ITEM_ITEMS), ERW_Y_ROWS_PLAIN):
        item_float(a, item, 0x28, y)
        item_float(a, item + 1, 0x28, y + ERW_Y_LINE)
    t_tour(a, TOUR_ITEMS)
    a.jcc_short("jae", "erw_build_done")
    item_float(a, ERW_ITEM_OPP, 0x28, ERW_Y_ONE)
    item_float(a, ERW_ITEM_OPP_LINE, 0x28, ERW_Y_ONE + ERW_Y_LINE)
    a.label("erw_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def emit_erw_input(a):
    """The page's input (erw_update) and its two buttons for everything at once (erw_random, erw_std)."""
    a.label("erw_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")          # the frame time
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "erw_update_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B BE 48 01 00 00", "mov         edi,dword ptr [esi+00000148h]")
    for item, page in ((ERW_ITEM_TUNE, PAGE_TUNING), (ERW_ITEM_OPP, PAGE_OPP), (ERW_ITEM_ITEMS, PAGE_ITEMS)):
        a.raw("83 FF %02X" % item, "cmp         edi,%s" % _imm(item))
        a.jcc_short("jne", "erw_update_not%d" % item)
        if item == ERW_ITEM_TUNE:
            t_store(a, "km_erw", 1)
        open_page(a, page)
        a.jmp("tune_out")
        a.label("erw_update_not%d" % item)
    a.raw("83 FF %02X" % ERW_ITEM_BACK, "cmp         edi,%s" % _imm(ERW_ITEM_BACK))
    a.jcc_near("je", "erw_update_back")
    d = CONF_ERW_RANDOM - ERW_ITEM_RANDOM
    assert CONF_ERW_STD - ERW_ITEM_STD == d and ERW_ITEM_STD == ERW_ITEM_RANDOM + 1
    a.raw("83 FF %02X" % ERW_ITEM_RANDOM, "cmp         edi,%s" % _imm(ERW_ITEM_RANDOM))
    a.jcc_near("jb", "tune_out")
    a.raw("83 FF %02X" % ERW_ITEM_STD, "cmp         edi,%s" % _imm(ERW_ITEM_STD))
    a.jcc_near("ja", "tune_out")                         # (none: -1)
    a.raw("8D 47 %02X" % d, "lea         eax,[edi+%d]" % d)
    t_mem(a, "89", 0, CONF_KIND, "mov         dword ptr %s,eax")
    a.call("erw_unsaved")
    a.jcc_near("je", "erw_conf_yes")                      # nothing to lose: at once
    open_page(a, PAGE_CONF)
    a.jmp("tune_out")
    a.label("erw_update_back")
    open_page(a, PAGE_CHAMP)                              # the cursor on "Starte Meisterschaft" (user, 2026-12-12)
    select_item(a, CHAMP_ITEM_START)
    a.jmp("tune_out")

    # Would the button of CONF_KIND overwrite values that no preset has? The tuning
    # class's (both buttons), the rows of "Figuren" and the grid of "Items" ("Alles zufällig"; "Alles
    # Standard" leaves them, it switches "Pro Figur" and "Pro Item" off). Returns "not equal" if it would.
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("erw_unsaved")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "erw_unsaved_lists")
    t_tour(a, TOUR_TUNE)
    a.jcc_short("jb", "erw_unsaved_lists")
    a.call("tune_match")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("js", "erw_unsaved_yes")
    a.label("erw_unsaved_lists")
    cmp_mem(a, CONF_KIND, CONF_ERW_STD)
    a.jcc_short("je", "erw_unsaved_done")
    for off in (CHARS_PRESET_VALUE, ITEM_PRESET_VALUE):
        a.raw("83 BB %s 00" % _le(off), "cmp         dword ptr [ebx+%08Xh],0" % off)
        a.jcc_short("je", "erw_unsaved_yes")
    a.raw("3B C0", "cmp         eax,eax")
    a.label("erw_unsaved_done")
    a.raw("C3", "ret")
    a.label("erw_unsaved_yes")
    a.raw("83 C9 01", "or          ecx,1")
    a.raw("C3", "ret")

    # "Alles zufällig": a built-in preset of each list, never the one chosen now (random_preset), with "Pro
    # Figur" and "Pro Item" on so that they count; the tuning values only in the tuning class. "Karts",
    # "Startplatz" and "Neue Box" stay. ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx, edi.
    a.label("erw_random")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "erw_random_lists")
    t_tour(a, TOUR_TUNE)                                  # (the class chosen while it was open, locked again since)
    a.jcc_short("jb", "erw_random_lists")
    a.call("tune_random")
    a.label("erw_random_lists")
    for p, n, preset, switch, on in (("figl", FIGL_N, CHARS_PRESET_VALUE, PERCHAR_VALUE, PERCHAR_ON),
                                     ("itml", ITML_N, ITEM_PRESET_VALUE, ITEM_PERITEM_VALUE, 1)):
        a.raw("8B 93 " + _le(preset), "mov         edx,dword ptr [ebx+%08Xh]" % preset)
        a.raw("4A", "dec         edx")
        a.raw("B8 " + _le(n - 1), "mov         eax,%s" % _imm(n - 1))
        a.call("random_preset")
        a.raw("40", "inc         eax")
        a.call(p + "_choose")
        a.raw("C7 83 %s %s" % (_le(switch), _le(on)), "mov         dword ptr [ebx+%08Xh],%s" % (switch, _imm(on)))
    a.raw("C3", "ret")

    # "Alles Standard": every row of "Gegner" and "Items" as the game has it, "Pro Figur" and "Pro Item" off
    # (their values stay); in the tuning class the values of 250 cc. ebx = GameParameters, ebp = tune_T.
    # Clobbers eax, ecx, edx.
    a.label("erw_std")
    for off, value in ((OPP_VALUE, OPP_STANDARD), (NEW_VALUE, NEW_ROW[3]), (KARTS_VALUE, KARTS_ROW[3]),
                       (STARTPOS_VALUE, STARTPOS_ROW[3]), (PERCHAR_VALUE, PERCHAR_OFF), (ITEM_RESPAWN_VALUE, RESPAWN_STD),
                       (ITEM_SPECIAL_VALUE, 0), (ITEM_PERITEM_VALUE, 0)):
        a.raw("C7 83 %s %s" % (_le(off), _le(value)), "mov         dword ptr [ebx+%08Xh],%s" % (off, _imm(value)))
    a.raw("8B C3", "mov         eax,ebx")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "erw_std_done")
    t_tour(a, TOUR_TUNE)
    a.jcc_short("jb", "erw_std_done")
    t_tour(a, TOUR_TUNE_ALL)
    a.jcc_near("jae", "tune_reset")
    a.raw("57", "push        edi")                       # the walkthrough's short tuning page: its first preset
    a.call("tour_tune_first")
    a.raw("5F", "pop         edi")
    a.label("erw_std_done")
    a.raw("C3", "ret")


def emit_erw_question(a):
    """The question before the two buttons overwrite values that no preset has: the branches of the question
    page (conf_build, conf_update) for CONF_ERW_RANDOM and CONF_ERW_STD."""
    # edi = CONF_KIND, esi = menu, ebp = tune_T; back to conf_build's end
    a.label("erw_conf_build")
    for text_id, y in ((TXT_CONF_OVERWRITE, CONF_Y_OWN[0]), (TXT_CONF_CANCEL, CONF_Y_OWN[1])):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    a.raw("B8 " + _le(TXT_ERW_CONF_INFO), "mov         eax,%s" % _imm(TXT_ERW_CONF_INFO))
    a.raw("BA " + _le(CONF_Y_RESET_INFO), "mov         edx,%s" % _imm(CONF_Y_RESET_INFO))
    a.call("tune_label")
    d = TXT_ERW_CONF0 - CONF_ERW_RANDOM
    a.raw("8D 87 " + _le(d), "lea         eax,[edi+%08Xh]" % d)
    a.call("tune_title")
    a.jmp("conf_build_select")

    # "Ja" (erw_conf_yes; erw_update comes here too when nothing gets lost: CONF_KIND is set), then, as after
    # "Abbrechen", the page with its values, the cursor on the button again (so it can be pressed again).
    a.label("erw_conf_yes")
    cmp_mem(a, CONF_KIND, CONF_ERW_STD)
    a.jcc_short("je", "erw_conf_std")
    a.call("erw_random")
    a.jmp_short("erw_conf_done")
    a.label("erw_conf_std")
    a.call("erw_std")
    a.label("erw_conf_done")
    a.call("play_toggle")
    a.label("erw_conf_no")
    open_page(a, PAGE_ERW)
    t_mem(a, "8B", 0, CONF_KIND, "mov         eax,dword ptr %s")
    d = CONF_ERW_RANDOM - ERW_ITEM_RANDOM
    a.raw("83 E8 %02X" % d, "sub         eax,%d" % d)
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.jmp("tune_out")
