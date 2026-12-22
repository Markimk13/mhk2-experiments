"""What is set behind the button "Erweitert" of the championship page (user 2026-12-19): the lines under it, and
"Zufall" and "Originalwerte" of the open tab. The pages themselves: tabs.py.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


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


def emit_erw_texts(a):
    """The names of what is chosen: erw_tune_name, erw_opp, erw_items (the parts of the lines under the button "Erweitert")."""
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

    # What stands for the whole page "Gegner" / "Items" into edx (OPP_TEXT_BUF bytes; model.erw_parts): with "Pro
    # Figur" / "Pro Item" on (and open in the walkthrough) the other settings and the chosen entry's
    # name, "Karts 49, Riesen", else the changed values, "Tempo 120 %, Karts 20" ("Standard" without one). ebx = GameParameters, ebp = tune_T, behind tune_defaults.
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
        a.jcc_near("je", lab + "_more")
        if p == "opp":
            erw_value(a, OPP_VALUE, OPP_STANDARD, TXT_ERW_V_TEMPO)
            erw_value(a, NEW_VALUE, 0, TXT_ERW_V_NEW)
        else:
            erw_value(a, ITEM_SPECIAL_VALUE, 0, TXT_ERW_V_SPECIAL)
        a.label(lab + "_more")
        if p == "opp":
            t_tour(a, TOUR_KARTS)
            a.jcc_near("jb", lab + "_end")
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
        a.raw("8B C3", "mov         eax,ebx")
        a.call(on)
        a.jcc_short("jne", lab + "_cut")
        a.raw("8B 83 " + _le(preset), "mov         eax,dword ptr [ebx+%08Xh]" % preset)
        a.raw("83 F8 %02X" % std, "cmp         eax,%s" % _imm(std))
        a.jcc_short("jne", lab + "_name")
        a.label(lab + "_cut")
        a.raw("3B FE", "cmp         edi,esi")
        a.jcc_short("je", lab + "_std")
        a.raw("C6 47 FE 00", "mov         byte ptr [edi-2],0")               # (the last ", ")
        a.jmp_short(lab + "_done")
        a.label(lab + "_std")
        a.raw("B8 " + _le(std), "mov         eax,%s" % _imm(std))
        a.label(lab + "_name")
        a.raw("8B D7", "mov         edx,edi")               # (behind the other settings)
        a.call(name)
        a.label(lab + "_done")
        a.raw("5F", "pop         edi")
        a.raw("5E", "pop         esi")
        a.raw("C3", "ret")

    # The changed resets, each with ", " behind it, to edi, the end of the string so far, which moves on (nothing while the
    # walkthrough has them closed). ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("resets_add")
    t_tour(a, TOUR_CHARS)
    ins(a, "jb resets_add_out; push esi; xor esi,esi", f"resets_add_one:; mov eax,[ebx+esi*4+{RESET_VALUES}]; movsx ecx,word [ebp+esi*8+{at(a, 'tune_rows', 8 * ROW_FALL - 2)}]",
        "cmp eax,ecx; je resets_add_next; sub esp,32; mov edx,esp; call reset_text; mov ecx,esp",
        f"lea eax,[esi+{TXT_ERW_V_RESET0}]; call erw_add; add esp,32",
        f"resets_add_next:; inc esi; cmp esi,{len(RESET_ROWS)}; jb resets_add_one; pop esi; resets_add_out:; ret")

    # The same as a text of its own, "Wasser 2 s, Rand 1 s", into edx. Returns eax = 0 (and no text) when all are the game's.
    ins(a, "resets_text:; push edi; push edx; mov edi,edx; call resets_add; pop eax; sub eax,edi; je resets_text_out; mov byte [edi-2],0",
        "resets_text_out:; pop edi; ret")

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
    """The lines under the button "Erweitert" (erw_text)."""
    # "Tuning: Mondfahrt" (in the tuning class), "Gegner: Riesen", "Items: Standard" (once open), "Reset: Rand 1 s" (when changed), each on a line of
    # its own, into edx (CHAMP_LINE_BUF bytes); km_erw2 = the number of lines behind the first (model.erw_line).
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("erw_text")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B FA", "mov         edi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 EC %02X" % OPP_TEXT_BUF, "sub         esp,%s" % _imm(OPP_TEXT_BUF))
    t_store(a, "km_erw2", 0)
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "erw_text_opp")
    a.raw("8B D4", "mov         edx,esp")
    a.call("erw_tune_name")
    a.raw("B8 " + _le(TXT_ERW_PART0), "mov         eax,%s" % _imm(TXT_ERW_PART0))
    a.call("erw_part")
    a.call("erw_part_next")
    a.label("erw_text_opp")
    a.raw("8B D4", "mov         edx,esp")
    a.call("erw_opp")
    a.raw("B8 " + _le(TXT_ERW_PART0 + 1), "mov         eax,%s" % _imm(TXT_ERW_PART0 + 1))
    a.call("erw_part")
    t_tour(a, TOUR_ITEMS)
    a.jcc_short("jb", "erw_text_done")
    a.call("erw_part_next")
    a.raw("8B D4", "mov         edx,esp")
    a.call("erw_items")
    a.raw("B8 " + _le(TXT_ERW_PART0 + 2), "mov         eax,%s" % _imm(TXT_ERW_PART0 + 2))
    a.call("erw_part")
    a.label("erw_text_done")                              # the changed resets last, when there are any
    ins(a, f"mov edx,esp; call resets_text; test eax,eax; je erw_text_out; call erw_part_next; mov eax,{TXT_ERW_PART_RESET}; call erw_part; erw_text_out:")
    a.raw("83 C4 %02X" % OPP_TEXT_BUF, "add         esp,%s" % _imm(OPP_TEXT_BUF))
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # One of those lines to edi, which moves to its end: text eax with the string at the caller's esp.
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("erw_part")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.label("erw_part_end")
    a.raw("80 3F 00", "cmp         byte ptr [edi],0")
    a.jcc_short("je", "erw_part_done")
    a.raw("47", "inc         edi")
    a.jmp_short("erw_part_end")
    a.label("erw_part_done")
    a.raw("C3", "ret")

    # A line break at edi, which moves behind it; one line more. ebp = tune_T.
    a.label("erw_part_next")
    a.raw("C7 07 " + b"<br>".hex(" ").upper(), "mov         dword ptr [edi],3E72623Ch")
    a.raw("83 C7 04", "add         edi,4")
    t_mem(a, "FF", 0, "km_erw2", "inc         dword ptr %s")
    a.raw("C3", "ret")


def draw_rows(a, tab):
    """Each row of the tab that no preset holds and the player sees (opp_hidden): one of its values in ERW_DRAWS. Clobbers eax, ecx, edx."""
    draws = tdisp(a, "erw_draws")
    first = 0
    for off, _, values in ERW_DRAWS:
        if off in ERW_DRAW_ROWS[tab]:
            ins(a, f"mov eax,{ERW_DRAW_ROWS[tab][off]}; call opp_hidden; je. draw_rows_{off}")
            a.raw("6A %02X" % len(values), "push        %s" % _imm(len(values)))
            a.call(RAND_MOD)
            a.raw("83 C4 04", "add         esp,4")
            a.raw("0F BF 84 45 " + _le(draws + 2 * first), "movsx       eax,word ptr [ebp+eax*2+%08Xh]" % (draws + 2 * first))
            a.raw("89 83 " + _le(off), "mov         dword ptr [ebx+%08Xh],eax" % off)
            a.label(f"draw_rows_{off}")
        first += len(values)


def emit_erw_all(a):
    """The two buttons "Zufall" and "Originalwerte" of a tab (erw_random, erw_std), and whether they lose something
    (erw_unsaved). They change only the settings of the tab km_tab (user 2026-12-22; until 1.14-pre172 of all four).
    ebx = GameParameters, ebp = tune_T in all of them."""
    tab = f"mov eax,[ebp+{at(a, 'km_tab')}]"
    # May the buttons change the tuning values: the tuning class, and it is open (the class chosen while it was, locked
    # again since)? "equal" if so.
    ins(a, "erw_tune_open:; cmp [ebx+16],5; jne erw_tune_open_out")
    t_tour(a, TOUR_TUNE)
    ins(a, "jb erw_tune_open_no; cmp eax,eax; ret", "erw_tune_open_no:; test esp,esp", "erw_tune_open_out:; ret")

    # Would the button of CONF_KIND overwrite values that no preset has? The tuning class's (both buttons), the rows of
    # "Figuren" and the grid of "Items" ("Zufall"; "Originalwerte" leaves them, it switches "Pro Figur" / "Pro Item" off).
    # Returns "not equal" if it would. Clobbers eax, ecx, edx.
    ins(a, f"erw_unsaved:; {tab}; cmp eax,{TAB_TUNE}; jne erw_unsaved_lists; call erw_tune_open; jne erw_unsaved_no",
        "call tune_match; test eax,eax; js erw_unsaved_yes", "erw_unsaved_no:; cmp eax,eax; ret", "erw_unsaved_lists:")
    cmp_mem(a, CONF_KIND, CONF_ERW_STD)
    ins(a, f"je erw_unsaved_no; cmp eax,{TAB_RESET}; je erw_unsaved_no; mov ecx,[ebx+{CHARS_PRESET_VALUE}]; mov edx,[ebx+{PERCHAR_VALUE}]; cmp eax,{TAB_OPP}; je erw_unsaved_test",
        f"mov ecx,[ebx+{ITEM_PRESET_VALUE}]; mov edx,[ebx+{ITEM_PERITEM_VALUE}]", "erw_unsaved_test:; test edx,edx; je erw_unsaved_no; test ecx,ecx; jne erw_unsaved_no", "erw_unsaved_yes:; test esp,esp; ret")

    # "Zufall": a built-in preset of the tab, never the one chosen now (random_preset), with only while "Pro Figur" / "Pro Item" is
    # on; the rows that no preset holds and the page shows, each a value of its ERW_DRAWS. Clobbers eax, ecx, edx, edi.
    ins(a, f"erw_random:; {tab}; cmp eax,{TAB_OPP}; je. erw_random_figl; cmp eax,{TAB_ITEMS}; je. erw_random_itml; cmp eax,{TAB_RESET}; je. erw_random_reset",
        "call erw_tune_open; je. tune_random; ret")
    for p, preset, switch, k in (("figl", CHARS_PRESET_VALUE, PERCHAR_VALUE, TAB_OPP),
                                 ("itml", ITEM_PRESET_VALUE, ITEM_PERITEM_VALUE, TAB_ITEMS)):
        ins(a, f"erw_random_{p}:; cmp [ebx+{switch}],0; je erw_random_{p}_rows; mov edx,[ebx+{preset}]; dec edx; call {p}_n; call random_preset; inc eax; call {p}_choose", f"erw_random_{p}_rows:")
        draw_rows(a, k)
        ins(a, "ret")
    a.label("erw_random_reset")
    draw_rows(a, TAB_RESET)
    ins(a, "ret")

    # "Originalwerte": every row of the tab as the game has it, "Pro Figur" / "Pro Item" off (their values stay); on "Tuning"
    # the values of 250 cc. Clobbers eax, ecx, edx.
    ins(a, f"erw_std:; {tab}; cmp eax,{TAB_OPP}; je. erw_std_opp; cmp eax,{TAB_ITEMS}; je. erw_std_items; cmp eax,{TAB_RESET}; je. erw_std_reset",
        "call erw_tune_open; mov eax,ebx; je erw_std_tune; ret", "erw_std_tune:")
    t_tour(a, TOUR_TUNE_MORE)
    ins(a, "jae. tune_reset; push edi; call tour_tune_first; pop edi; ret")       # (the walkthrough's short tuning page: its first preset)
    for name, rows in (("opp", ((OPP_VALUE, OPP_STANDARD), (NEW_VALUE, NEW_ROW[3]), (KARTS_VALUE, KARTS_ROW[3]),
                                (STARTPOS_VALUE, STARTPOS_ROW[3]), (PERCHAR_VALUE, PERCHAR_OFF))),
                       ("items", ((ITEM_RESPAWN_VALUE, RESPAWN_STD), (ITEM_SPECIAL_VALUE, 0), (ITEM_PERITEM_VALUE, 0))),
                       ("reset", [(RESET_VALUES + 4 * k, std) for k, std in enumerate(RESET_DEFAULTS)])):
        a.label("erw_std_" + name)
        for off, value in rows:
            a.raw("C7 83 %s %s" % (_le(off), _le(value)), "mov         dword ptr [ebx+%08Xh],%s" % (off, _imm(value)))
        ins(a, "ret")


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

    # "Ja" (erw_conf_yes; tab_button comes here too when nothing gets lost: CONF_KIND is set), then, as after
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
    ins(a, f"mov eax,[ebp+{at(a, 'km_tab')}]; call tab_go; call tab_of")
    t_mem(a, "8B", 0, CONF_KIND, "mov         eax,dword ptr %s")
    ins(a, f"lea eax,[eax+edx+{TAB_RANDOM - CONF_ERW_RANDOM}]; mov [esi+0x148],eax")
    a.jmp("tune_out")
