"""What is set behind the button "Erweitert" of the championship page (user 2026-12-19): the lines under it, and
"Zufall" and "Standardwerte" of the open tab. The pages themselves: tabs.py.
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
    # The name of the tuning values' preset ("Geändert" without one; tune_row_name knows the one they come from) into edx (20h bytes).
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
    # Fahrer" / "Pro Item" on (and open in the walkthrough) the other settings and the chosen entry's
    # name, "Karts 49, Riesen", else the changed values, "Tempo 120 %, Karts 20". Returns eax = 0 (and no text) when nothing
    # is changed or the walkthrough has the part closed. ebx = GameParameters, ebp = tune_T, behind tune_defaults. Clobbers ecx, edx.
    for p, on, std, preset, name in (("opp", "opp_perchar", CHARS_STD, CHARS_PRESET_VALUE, "figl_row_name"),
                                     ("items", "items_peritem", ITEMS_STD, ITEM_PRESET_VALUE, "itml_row_name")):
        lab = "erw_" + p
        a.label(lab)
        a.raw("56", "push        esi")
        a.raw("57", "push        edi")
        a.raw("8B F2", "mov         esi,edx")
        a.raw("8B FA", "mov         edi,edx")
        t_tour(a, TOUR_ITEMS if p == "items" else TOUR_OPP)
        a.jcc_near("jb", lab + "_std")
        a.raw("8B C3", "mov         eax,ebx")
        a.call(on)
        a.jcc_near("je", lab + "_more")
        if p == "opp":
            erw_value(a, OPP_VALUE, OPP_STANDARD, TXT_ERW_V_TEMPO)
            erw_value(a, NEW_VALUE, 0, TXT_ERW_V_NEW)
            ins(a, f"mov eax,ebx; call size_all; cmp ecx,{SIZE_STD}; je erw_opp_size_std; mov eax,ecx; call size_pct; mov ecx,eax; mov eax,{TXT_ERW_V_SIZE}; call erw_add; erw_opp_size_std:")
        else:
            erw_value(a, ITEM_SPECIAL_VALUE, 0, TXT_ERW_V_SPECIAL)
            for k, text in enumerate(TXT_ITEMS_ALL_V):
                ins(a, f"mov eax,ebx; mov ecx,{k}; call items_all; cmp ecx,{ITEMS_ALL_ROW[3]}; je erw_items_all{k}; mov eax,{text}; call erw_add; erw_items_all{k}:")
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
            erw_value(a, ROUTES_VALUE, 0, TXT_ERW_V_ROUTES)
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
        a.jmp_short(lab + "_some")
        a.label(lab + "_std")
        a.raw("33 C0", "xor         eax,eax")
        a.jmp_short(lab + "_done")
        a.label(lab + "_name")
        a.raw("8B D7", "mov         edx,edi")               # (behind the other settings)
        a.call(name)
        a.label(lab + "_some")
        a.raw("B8 01 00 00 00", "mov         eax,1")
        a.label(lab + "_done")
        a.raw("5F", "pop         edi")
        a.raw("5E", "pop         esi")
        a.raw("C3", "ret")

    # The number of laps, the gravity and the changed resets, each with ", " behind it, to edi, the end of the string so far, which moves on (nothing while the
    # walkthrough has them closed). ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("resets_add")
    t_tour(a, TOUR_CHARS)
    ins(a, f"jb resets_add_out; mov ecx,[ebx+{LAPS_VALUE}]; cmp ecx,{LAPS_STD}; je resets_add_three; mov eax,{TXT_ERW_V_LAPS}; call erw_add",
        f"resets_add_three:; mov eax,ebx; call track_grav; test ecx,ecx; je resets_add_tracks; mov eax,{TXT_ERW_V_GRAV}; call erw_add",
        f"resets_add_tracks:; mov eax,ebx; call tv_count; test ecx,ecx; je resets_add_waits; mov eax,{TXT_ERW_V_TRACKS}; call erw_add",
        "resets_add_waits:; push esi; xor esi,esi", f"resets_add_one:; mov eax,[ebx+esi*4+{RESET_VALUES}]; movsx ecx,word [ebp+esi*8+{at(a, 'tune_rows', 8 * ROW_FALL - 2)}]",
        "cmp eax,ecx; je resets_add_next; sub esp,32; mov edx,esp; call reset_text; mov ecx,esp",
        f"lea eax,[esi+{TXT_ERW_V_RESET0}]; call erw_add; add esp,32",
        f"resets_add_next:; inc esi; cmp esi,{len(RESET_ROWS)}; jb resets_add_one; pop esi; resets_add_out:; ret")

    # The same as a text of its own, "Runden 5, Wasser 2 s, Rand 1 s", into edx. Returns eax = 0 (and no text) when all are the game's.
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
    """The lines under the button "Erweitert" (erw_text), the same on the pause page (erw_lines)."""
    # "Tuning: Mondfahrt" (in the tuning class), "Gegner: Riesen", "Items: Neue Box 1 s", "Strecke: Rand 1 s" (these three only when
    # something is changed there), each on a line of its own, into edx (CHAMP_LINE_BUF bytes); km_erwn = the number of lines
    # (model.erw_line). Below them a grey line when the championship races as one without own settings (ch_custom, which also
    # chooses the highscore list): "Keine eigenen Einstellungen", or with a line of "Gegner" or "Items" that those do not count.
    # erw_lines: without "Tuning" and the grey line. ebp = tune_T, behind tune_defaults. Clobbers eax, ecx, edx.
    ins(a, "erw_lines:; mov ecx,-1; jmp erw_text_go; erw_text:; mov ecx,5",
        "erw_text_go:; push ebx; push edi; push ecx; mov edi,edx; mov byte [edi],0")
    t_mov(a, "ebx", GP_POINTER)
    t_store(a, "km_erwn", 0)
    ins(a, f"sub esp,{OPP_TEXT_BUF}; cmp [ebx+16],ecx; jne erw_text_opp",
        f"mov edx,esp; call tune_row_name; mov eax,{TXT_ERW_PART0}; call erw_part; erw_text_opp:")
    for text, part in (("erw_opp", TXT_ERW_PART0 + 1), ("erw_items", TXT_ERW_PART0 + 2), ("resets_text", TXT_ERW_PART_RESET)):
        ins(a, f"mov edx,esp; call {text}; test eax,eax; je erw_text_no_{text}; mov eax,{part}; call erw_part; erw_text_no_{text}:")
    # (ecx = the lines without "Tuning". Own settings always have one: what the pages hide counts nowhere)
    ins(a, f"add esp,{OPP_TEXT_BUF}; pop ecx; test ecx,ecx; js erw_text_out",
        f"mov ecx,[ebp+{at(a, 'km_erwn')}]; cmp [ebx+16],5; jne erw_text_own; dec ecx; erw_text_own:; mov eax,ebx; call ch_custom; jne erw_text_out",
        f"mov eax,{TXT_ERW_NONE}; test ecx,ecx; je erw_text_last; mov eax,{TXT_ERW_NO_COUNT}",
        "erw_text_last:; call erw_part; erw_text_out:; pop edi; pop ebx; ret")

    # One of those lines to edi, which moves to its end: text eax with the string at the caller's esp, behind a line break
    # when it is not the first. ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"erw_part:; cmp [ebp+{at(a, 'km_erwn')}],0; je erw_part_first; mov dword [edi],{int.from_bytes(b'<br>', 'little')}; add edi,4",
        f"erw_part_first:; inc [ebp+{at(a, 'km_erwn')}]; lea edx,[esp+4]; push edx; push eax; push edi; call tune_printf; add esp,12",
        "erw_part_end:; cmp byte [edi],0; je erw_part_done; inc edi; jmp erw_part_end; erw_part_done:; ret")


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
    """The two buttons "Zufall" and "Standardwerte" of a tab (erw_random, erw_std), and whether they lose something
    (erw_unsaved). They change only the settings of the tab km_tab (user 2026-12-22; until 1.14-pre172 of all four).
    ebx = GameParameters, ebp = tune_T in all of them."""
    tab = f"mov eax,[ebp+{at(a, 'km_tab')}]"
    # May the buttons change the tuning values: the tuning class, and it is open (the class chosen while it was, locked
    # again since)? "equal" if so.
    ins(a, "erw_tune_open:; cmp [ebx+16],5; jne erw_tune_open_out")
    t_tour(a, TOUR_TUNE)
    ins(a, "jb erw_tune_open_no; cmp eax,eax; ret", "erw_tune_open_no:; test esp,esp", "erw_tune_open_out:; ret")

    # Would the button of CONF_KIND overwrite values that no preset has? The tuning class's (both buttons), the rows of
    # "Fahrer" and the grid of "Items" ("Zufall"; "Standardwerte" leaves them, it switches "Pro Fahrer" / "Pro Item" off;
    # neither touches them while the switch is off or not open in the walkthrough).
    # Returns "not equal" if it would. Clobbers eax, ecx, edx.
    ins(a, f"erw_unsaved:; {tab}; cmp eax,{TAB_TUNE}; jne erw_unsaved_lists; call erw_tune_open; jne erw_unsaved_no",
        "call tune_match; test eax,eax; js erw_unsaved_yes", "erw_unsaved_no:; cmp eax,eax; ret", "erw_unsaved_lists:")
    cmp_mem(a, CONF_KIND, CONF_ERW_STD)
    ins(a, f"je erw_unsaved_no; cmp eax,{TAB_RESET}; je erw_unsaved_no; cmp eax,{TAB_OPP}; mov eax,ebx; jne erw_unsaved_items; mov ecx,[ebx+{CHARS_PRESET_VALUE}]; call opp_perchar; jmp erw_unsaved_test",
        f"erw_unsaved_items:; mov ecx,[ebx+{ITEM_PRESET_VALUE}]; call items_peritem", "erw_unsaved_test:; jne erw_unsaved_no; test ecx,ecx; jne erw_unsaved_no", "erw_unsaved_yes:; test esp,esp; ret")

    # "Zufall": a built-in preset of the tab, never the one chosen now (random_preset), with only while "Pro Fahrer" / "Pro Item" is
    # on (and open in the walkthrough); the rows that no preset holds and the page shows, each a value of its ERW_DRAWS. Clobbers eax, ecx, edx, edi.
    ins(a, f"erw_random:; {tab}; cmp eax,{TAB_OPP}; je. erw_random_figl; cmp eax,{TAB_ITEMS}; je. erw_random_itml; cmp eax,{TAB_RESET}; je. erw_random_reset",
        "call erw_tune_open; je. tune_random; ret")
    for p, preset, switch, k in (("figl", CHARS_PRESET_VALUE, "opp_perchar", TAB_OPP),
                                 ("itml", ITEM_PRESET_VALUE, "items_peritem", TAB_ITEMS)):
        ins(a, f"erw_random_{p}:; mov eax,ebx; call {switch}; jne erw_random_{p}_rows; mov edx,[ebx+{preset}]; dec edx; call {p}_n; call random_preset; inc eax; call {p}_choose", f"erw_random_{p}_rows:")
        draw_rows(a, k)
        ins(a, "ret")
    a.label("erw_random_reset")
    draw_rows(a, TAB_RESET)
    ins(a, "jmp. tv_random")

    # "Standardwerte": every row of the tab as the game has it, "Pro Fahrer" / "Pro Item" off (their values stay); on "Tuning"
    # the values of 250 cc. A row that the walkthrough hides keeps its value (the switch goes off first, so that it hides none).
    # Clobbers eax, ecx, edx.
    ins(a, f"erw_std:; {tab}; cmp eax,{TAB_OPP}; je. erw_std_opp; cmp eax,{TAB_ITEMS}; je. erw_std_items; cmp eax,{TAB_RESET}; je. erw_std_reset",
        "call erw_tune_open; mov eax,ebx; je erw_std_tune; ret", "erw_std_tune:")
    t_tour(a, TOUR_TUNE_MORE)
    ins(a, "jae. tune_reset; push edi; call tour_tune_first; pop edi; ret")       # (the walkthrough's short tuning page: its first preset)
    for name, rows in (("opp", ((ROW_PERCHAR, PERCHAR_OFF), (ROW_OPP, OPP_STANDARD), (ROW_NEW, NEW_ROW[3]), (ROW_KARTS, KARTS_ROW[3]),
                                (ROW_STARTPOS, STARTPOS_ROW[3]), (ROW_ROUTES, ROUTES_ROW[3]),
                                (ROW_SIZE_ALL, SIZE_ROW[3]))),
                       ("items", ((ROW_ITEM_PERITEM, 0), (ROW_ITEM_RESPAWN, RESPAWN_STD), (ROW_ITEM_SPECIAL, 0),
                                  *((row, ITEMS_ALL_ROW[3]) for row in ITEMS_ALL_ROWS))),
                       ("reset", tuple(zip(TRACK_ROWS, TRACK_DEFAULTS)))):
        a.label("erw_std_" + name)
        for row, value in rows:
            off = row_offset(row)
            ins(a, f"mov eax,{row}; call opp_hidden; je erw_std_skip{row}")
            a.raw("C7 83 %s %s" % (_le(off), _le(value)), "mov         dword ptr [ebx+%08Xh],%s" % (off, _imm(value)))
            a.label(f"erw_std_skip{row}")
        ins(a, "jmp. tv_std" if name == "reset" else "ret")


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
    # "Abbrechen", the page with its values, the cursor on the button again (so it can be pressed again), or where it was
    # when R or Entf took the whole tab (km_hotsel; the button when that item is not there any more).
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
    ins(a, f"lea eax,[eax+edx+{TAB_RANDOM - CONF_ERW_RANDOM}]; mov ecx,[ebp+{at(a, 'km_hotsel')}]; dec ecx; js erw_conf_button",
        f"imul edx,ecx,{MENU_ITEM_SIZE}; add edx,[esi+0x134]; cmp [edx],0; je erw_conf_button; mov eax,ecx", "erw_conf_button:; mov [esi+0x148],eax")
    a.jmp("tune_out")
