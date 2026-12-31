"""Saved challenges: the list file, saving and deleting an entry, a typed seed. The page is in
challenge_list_page.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_file(a):
    """The list file of the saved challenges: open, seek, count, read and write, close
    (chl_open ... chl_close), and the entry of the challenge drawn (chl_find)."""
    # -- saved challenges (1.12) ---------------------------------------------------------------
    # The list file STR_CHL_FILE: CHL_ENTRY bytes per challenge (CHL_FIELDS), oldest first; the
    # list page counts them newest first. Every routine opens and closes the file itself.

    # eax = a handle of the list file (made when missing; read and write) or -1. ebp = tune_T.
    # Clobbers ecx, edx. file_open: any file, eax = its name, edx = OPEN_ALWAYS or OPEN_EXISTING.
    ins(a, f"chl_open:; lea eax,[ebp+{at(a, 'chl_file')}]; mov edx,{OPEN_ALWAYS}", "file_open:")
    a.raw("6A 00", "push        0")
    a.raw("68 80 00 00 00", "push        80h")
    ins(a, "push edx")
    a.raw("6A 00", "push        0")
    a.raw("6A 03", "push        3")                           # others may read and write
    a.raw("68 00 00 00 C0", "push        0C0000000h")         # GENERIC_READ | GENERIC_WRITE
    a.raw("50", "push        eax")
    t_call_import(a, IMP_CREATEFILE)
    a.raw("C3", "ret")

    # eax = handle, ecx = entry: the file pointer to the entry. Clobbers eax, ecx, edx.
    a.label("chl_seek")
    a.raw("6A 00", "push        0")                           # FILE_BEGIN
    a.raw("6A 00", "push        0")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_SETFILEPOINTER)
    a.raw("C3", "ret")

    # eax = handle: eax = the number of entries, the file pointer at the end. Clobbers ecx, edx.
    a.label("chl_count")
    a.raw("6A 02", "push        2")                           # FILE_END
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_SETFILEPOINTER)
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("jne", "chl_count_ok")
    a.raw("33 C0", "xor         eax,eax")
    a.label("chl_count_ok")
    a.raw("C1 E8 05", "shr         eax,5")
    a.raw("C3", "ret")

    # eax = handle, edx = CHL_ENTRY bytes: one entry from / to the file pointer. Clobbers eax, ecx, edx.
    for name, imp in (("chl_read", IMP_READFILE), ("chl_write", IMP_WRITEFILE)):
        a.label(name)
        if name == "chl_read":
            ins(a, "push edx")
        a.raw("6A 00", "push        0")                       # the bytes done
        a.raw("8B CC", "mov         ecx,esp")
        a.raw("6A 00", "push        0")
        a.raw("51", "push        ecx")
        a.raw("6A %02X" % CHL_ENTRY, "push        %s" % _imm(CHL_ENTRY))
        a.raw("52", "push        edx")
        a.raw("50", "push        eax")
        t_call_import(a, imp)
        a.raw("59", "pop         ecx")
        if name == "chl_read":
            ins(a, "pop edx; jmp. chl_fix")
        a.raw("C3", "ret")
    # edx -> an entry of the saved ones, the levels or the drivers, just read: one from before the short stretches (CH_SHORT_VERSION) has the time of
    # another, longer stretch when its seed is a short one now. It loses the time and gets the new version. Keeps every register.
    ins(a, f"chl_fix:; cmp byte [edx+0x1D],{CH_DRAW_VERSION}; jne chl_fix_out; pushad; mov esi,edx; mov eax,[esi+4]; call seed_ver; cmp eax,{CH_DRAW_VERSION}; je chl_fix_same; mov byte [esi+0x1D],al; mov [esi+8],0",
        "chl_fix_same:; popad", "chl_fix_out:; ret")

    # eax = handle: closes it. Clobbers eax, ecx, edx.
    a.label("chl_close")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_CLOSEHANDLE)
    a.raw("C3", "ret")

    # The draw version and the preset of the challenge drawn as an entry has them, without who drove (its last dword):
    # eax. ebp = tune_T. Clobbers ecx.
    ins(a, f"chl_key:; mov eax,[ebp+{at(a, CH_PRESET)}]; inc eax; shl eax,{CHL_PRESET_SHIFT}; mov ecx,[ebp+{at(a, CH_VER)}]; shl ecx,{CHL_VER_SHIFT}; or eax,ecx; ret")

    # The challenge drawn (CH_DAY, CH_SEED0, CH_VER, CH_PRESET): CH_SAVED = its place in the list or -1 (of a random one: of its seed), km_svrec = its
    # record or -1, CH_BEST = its best time (the record's; of a daily one also the week's, wk_time) or 0, CH_BESTCHAR = who drove it. ebx = GameParameters,
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("chl_find")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne. tp_find; push esi; push edi; push ebx")                  # two players: the times of the round
    ins(a, f"mov [ebp+{at(a, CH_SAVED)}],-1; mov [ebp+{at(a, 'km_svrec')}],-1; mov [ebp+{at(a, CH_BEST)}],0; mov eax,[ebx+0x58]; mov [ebp+{at(a, CH_BESTCHAR)}],eax",
        f"call sv_read; mov edi,eax; xor ebx,ebx; mov esi,[ebp+{at(a, 'km_svbuf')}]",
        f"chl_find_loop:; cmp ebx,edi; jae. chl_find_daily; mov eax,[esi]; cmp eax,[ebp+{at(a, CH_DAY)}]; jne chl_find_next; mov eax,[esi+4]; cmp eax,[ebp+{at(a, CH_SEED0)}]; jne chl_find_next",
        f"call chl_key; xor eax,[esi+0x1C]; cmp eax,256; jb chl_find_found; shr eax,{CHL_VER_SHIFT}; test eax,255; jne chl_find_next; cmp [esi],0; jne chl_find_next",       # (another preset)
        f"cmp [ebp+{at(a, CH_SAVED)}],0; jge chl_find_next; mov ecx,ebx; call sv_place; mov [ebp+{at(a, CH_SAVED)}],eax", f"chl_find_next:; inc ebx; add esi,{CHL_ENTRY}; jmp chl_find_loop",
        f"chl_find_found:; mov [ebp+{at(a, 'km_svrec')}],ebx; mov ecx,ebx; mov edx,eax; call sv_place; mov [ebp+{at(a, CH_SAVED)}],eax; mov eax,[esi+8]; mov [ebp+{at(a, CH_BEST)}],eax",
        f"test eax,eax; je chl_find_daily; cmp edx,7; jae chl_find_daily; mov [ebp+{at(a, CH_BESTCHAR)}],edx")       # who drove is what is left
    a.label("chl_find_daily")
    a.raw("5B", "pop         ebx")
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_find_done")
    ins(a, f"call wk_read; call wk_time; test eax,eax; je chl_find_done; mov ecx,[ebp+{at(a, CH_BEST)}]; dec ecx; cmp eax,ecx; ja chl_find_done; mov [ebp+{at(a, CH_BEST)}],eax")      # (the faster one; 0 - 1 is above every time)
    a.label("chl_find_done")
    a.call("lv_find")                                     # a level or a level of the month: its time, if that is faster
    a.call("dr_load")                                     # ... and the time of each driver
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")


def emit_save_delete(a):
    """Saves the challenge drawn (ch_save), stores its best time (chl_set_best), deletes an entry
    (chl_delete)."""
    # "Speichern". The runs since the last challenge may have been with another preset of this seed (chal-current): they are saved first, so no time
    # is lost, and the preset chosen stays the one chosen. ebx = GameParameters, ebp = tune_T. Keeps all registers.
    ins(a, f"ch_save:; pushad; mov eax,{TOUR_CH_SAVED}; call tour_seen; cmp [ebp+{at(a, CH_ACTIVE)}],0; je ch_save_this; cmp [ebp+{at(a, CH_DAY)}],0; jne ch_save_this; cmp [ebp+{at(a, CH_SAVED)}],0; jge ch_save_this",
        f"mov eax,[ebp+{at(a, 'km_cuseed')}]; cmp eax,[ebp+{at(a, CH_SEED0)}]; jne ch_save_this; call chl_key; mov edx,[ebp+{at(a, 'km_cukey')}]; cmp eax,edx; je ch_save_this",
        f"mov edi,[ebp+{at(a, CH_PRESET)}]; shr edx,{CHL_PRESET_SHIFT}; dec edx; mov [ebp+{at(a, CH_PRESET)}],edx; mov esi,[ebp+{at(a, CH_LEVEL)}]; mov [ebp+{at(a, CH_LEVEL)}],0; call chl_find; cmp [ebp+{at(a, CH_BEST)}],0; je ch_save_other; call ch_save_one",
        f"ch_save_other:; mov [ebp+{at(a, CH_LEVEL)}],esi; mov [ebp+{at(a, CH_PRESET)}],edi; call chl_find", "ch_save_this:; popad")
    # Saves the challenge drawn, unless it is saved already: one record at the end of the list
    # file; a random one with a best time also gets its phantom (chal-current -> chal-<seed>-<preset>).
    # ebx = GameParameters, ebp = tune_T. Keeps all registers.
    a.label("ch_save_one")
    a.raw("60", "pushad")
    t_active(a)
    ins(a, f"je. ch_save_done; cmp [ebp+{at(a, 'km_svrec')}],0; jge. ch_save_done; sub esp,{CHL_ENTRY}; mov edx,esp; call sv_record; mov edx,esp; call sv_append; cmp [ebp+{at(a, 'km_svrec')}],0; jl. ch_save_free")
    ins(a, f"cmp [ebp+{at(a, CH_DAY)}],0; jne. ch_save_free; cmp [ebp+{at(a, CH_BEST)}],0; je. ch_save_free; sub esp,0x80",
        f"push [ebp+{at(a, CH_PRESET)}]; push [ebp+{at(a, CH_SEED0)}]; lea eax,[ebp+{at(a, 'ch_chal_fmt')}]; push eax; lea eax,[esp+12]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    # the run of its best time: chal-current, for a level or a level of the month its own file (lv_phantom)
    ins(a, f"add esp,16; lea eax,[ebp+{at(a, 'ch_chal_cur')}]; cmp [ebp+{at(a, 'km_lvsrc')}],0; je ch_save_from; call lv_phantom; push edx; push eax; push ecx; lea eax,[esp+0x4C]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,16; lea eax,[esp+0x40]", "ch_save_from:; mov ecx,esp; push 0; push ecx; push eax")
    t_call_import(a, IMP_COPYFILE)
    ins(a, f"add esp,0x80; cmp [ebp+{at(a, 'km_lvsrc')}],0; jne ch_save_free; call dr_save")      # (those of a level are kept already)
    a.label("ch_save_free")
    a.raw("83 C4 20", "add         esp,20h")
    a.label("ch_save_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # CH_BEST and who drove it into the record of the challenge drawn; a saved seed driven with another preset gets one for it.
    # ebp = tune_T. Keeps all registers.
    ins(a, f"chl_set_best:; pushad; sub esp,{CHL_ENTRY}; mov edx,esp; cmp [ebp+{at(a, 'km_svrec')}],0; jge chl_set_best_have; call sv_record; mov edx,esp; call sv_append; jmp chl_set_best_done",
        "chl_set_best_have:; call chl_open; cmp eax,-1; je chl_set_best_done; mov esi,eax", f"mov ecx,[ebp+{at(a, 'km_svrec')}]; call chl_seek; mov eax,esi; mov edx,esp; call chl_read",
        f"mov eax,[ebp+{at(a, CH_BEST)}]; mov [esp+8],eax; mov eax,[ebp+{at(a, CH_BESTCHAR)}]; mov byte [esp+0x1C],al; mov eax,esi; mov ecx,[ebp+{at(a, 'km_svrec')}]; call chl_seek",
        f"mov eax,esi; mov edx,esp; call chl_write; mov eax,esi; call chl_close", f"chl_set_best_done:; add esp,{CHL_ENTRY}; popad; ret")

    # Deletes the saved challenge at place ecx of the list, a random one with all its presets: the newest record first, so the oldest one, which says where the place
    # is, goes last. ebp = tune_T. Keeps all registers.
    ins(a, "chl_delete:; pushad; mov edi,ecx; call sv_read; mov eax,edi; call sv_count; mov esi,eax", "chl_delete_next:; dec esi; js chl_delete_all; call sv_read; mov eax,edi; call sv_last; call chl_drop; jmp chl_delete_next", "chl_delete_all:")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "call chl_find; popad; ret")

    # Deletes record ecx of the list file (the later ones move up) and, for a random
    # challenge, its phantom. ebp = tune_T. Keeps all registers.
    a.label("chl_drop")
    a.raw("60", "pushad")
    a.raw("8B F9", "mov         edi,ecx")
    ins(a, f"mov [ebp+{at(a, 'km_drgone')}],0")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "chl_drop_done")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("3B FB", "cmp         edi,ebx")
    a.jcc_near("jae", "chl_drop_close")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("83 3C 24 00", "cmp         dword ptr [esp],0")
    a.jcc_short("jne", "chl_drop_shift")                # a daily phantom stays (the day's best)
    ins(a, f"mov eax,[esp+4]; mov [ebp+{at(a, 'km_drgone')}],eax; mov eax,[esp+0x1C]; and eax,-256; mov [ebp+{at(a, 'km_drgone', 4)}],eax")     # (as chl_key: without who drove it)
    a.raw("83 EC 40", "sub         esp,40h")
    ins(a, "movzx eax,byte [esp+0x5E]; dec eax; push eax")             # its preset
    a.raw("FF 74 24 48", "push        dword ptr [esp+48h]")     # the seed
    t_lea(a, "eax", "ch_chal_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 10", "add         esp,10h")
    ins(a, "mov eax,esp; call file_delete")
    a.raw("83 C4 40", "add         esp,40h")
    a.label("chl_drop_shift")
    a.raw("47", "inc         edi")
    a.label("chl_drop_move")
    a.raw("3B FB", "cmp         edi,ebx")
    a.jcc_short("jae", "chl_drop_cut")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("8D 4F FF", "lea         ecx,[edi-1]")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_write")
    a.raw("47", "inc         edi")
    a.jmp_short("chl_drop_move")
    a.label("chl_drop_cut")
    a.raw("8D 4B FF", "lea         ecx,[ebx-1]")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_seek")
    a.raw("56", "push        esi")
    t_call_import(a, IMP_SETENDOFFILE)
    a.raw("83 C4 20", "add         esp,20h")
    a.label("chl_drop_close")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.call("dr_deleted")                                  # the drivers' times of a random one
    a.label("chl_drop_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_seed(a):
    """The phantom file and the best time texts of the challenge drawn (ch_phantom_fmt,
    ch_best_ids); a typed seed (ch_parse, name_char)."""
    # The phantom file of the challenge drawn: ecx = a wsprintf format, eax, edx = its two arguments
    # (daily-<day>, chal-<seed>-<preset> when saved, chal-current). ebp = tune_T.
    # ch_phantom_src: the file that has the run of the best time shown (a level's or a month's, lv_find), else the same.
    ins(a, f"ch_phantom_src:; cmp [ebp+{at(a, 'km_tp')}],0; jne. tp_phantom; cmp [ebp+{at(a, 'km_lvsrc')}],0; jne. lv_phantom")
    a.label("ch_phantom_fmt")
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    t_lea(a, "ecx", "ch_daily_fmt")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_phantom_fmt_done")
    t_mem(a, "8B", 0, CH_SEED0, "mov         eax,dword ptr %s")
    t_lea(a, "ecx", "ch_chal_fmt")
    t_mem(a, "8B", 2, CH_SAVED, "mov         edx,dword ptr %s")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jns", "ch_phantom_fmt_done")
    t_lea(a, "ecx", "ch_chal_cur")
    a.label("ch_phantom_fmt_done")
    t_mem(a, "8B", 2, CH_PRESET, "mov         edx,dword ptr %s")
    a.raw("C3", "ret")

    # The texts of the best time line: eax = with a time, edx = without one ("heute" for the
    # daily challenge of today). ebp = tune_T. Clobbers ecx.
    a.label("ch_best_ids")
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_best_ids_any")
    a.call("ch_today")
    t_mem(a, "3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "ch_best_ids_any")
    a.raw("B8 " + _le(TXT_CH_BEST), "mov         eax,%s" % _imm(TXT_CH_BEST))
    a.raw("BA " + _le(TXT_CH_BEST_NONE), "mov         edx,%s" % _imm(TXT_CH_BEST_NONE))
    a.raw("C3", "ret")
    a.label("ch_best_ids_any")
    a.raw("B8 " + _le(TXT_CH_BEST_ANY), "mov         eax,%s" % _imm(TXT_CH_BEST_ANY))
    a.raw("BA " + _le(TXT_CH_BEST_ANY_NONE), "mov         edx,%s" % _imm(TXT_CH_BEST_ANY_NONE))
    a.raw("C3", "ret")

    # eax = a typed seed (challenge_parse_seed): eax = the seed, edx = its draw version, or edx = 0 when the
    # text is no seed. Spaces do not count; the rest must be six digits, the first one 1..8. Clobbers ecx.
    ins(a, "ch_parse:; push esi; mov esi,eax; xor eax,eax; xor edx,edx",
        "ch_parse_char:; movzx ecx,byte [esi]; inc esi; test ecx,ecx; je ch_parse_end; cmp ecx,0x20; je ch_parse_char",
        f"sub ecx,0x30; cmp ecx,9; ja ch_parse_bad; inc edx; cmp edx,{CH_SEED_DIGITS}; ja ch_parse_bad",
        "imul eax,eax,10; add eax,ecx; jmp ch_parse_char",
        f"ch_parse_end:; cmp edx,{CH_SEED_DIGITS}; jne ch_parse_bad; lea ecx,[eax-{CH_SEED_FIRST}]; cmp ecx,{CH_SEED_COUNT}; jae ch_parse_bad",
        f"mov edx,{CH_DRAW_VERSION}; pop esi; ret", "ch_parse_bad:; xor edx,edx; pop esi; ret")

    # In place of the name page's strchr(allowed characters, typed character) at 0x421DA7: while
    # the page takes a seed, only the digits and the space (seed_update); else the game's own (letters, digits, äöüÄÖÜß-.!), for the name of
    # a variant none behind the VNAME_LENth (ebp = menu).
    a.label("name_char")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", GP_POINTER)
    a.raw("5D", "pop         ebp")
    a.raw("83 B8 %s %02X" % (_le(OWN_FLAG), OWN_FLAG_SEED), "cmp         dword ptr [eax+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_SEED)))
    a.jcc_short("je", "name_char_seed")
    ins(a, f"cmp [eax+{OWN_FLAG}],{OWN_FLAG_VAR}; jne name_char_game; cmp [ebp+0x190],{VNAME_LEN}; jb name_char_game; xor eax,eax; ret", "name_char_game:")
    a.jmp(STRCHR)
    a.label("name_char_seed")
    # (the byte alone: ToAscii writes one, the game passes a word whose other byte is left over on its stack)
    ins(a, "movzx eax,byte [esp+8]; cmp eax,0x20; je name_char_space")
    a.raw("83 E8 30", "sub         eax,30h")
    a.raw("83 F8 0A", "cmp         eax,0Ah")
    a.raw("1B C0", "sbb         eax,eax")                     # -1: a digit (any non-zero takes it), 0: not
    a.label("name_char_space")
    a.raw("C3", "ret")
