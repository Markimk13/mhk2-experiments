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
        a.raw("6A 00", "push        0")                       # the bytes done
        a.raw("8B CC", "mov         ecx,esp")
        a.raw("6A 00", "push        0")
        a.raw("51", "push        ecx")
        a.raw("6A %02X" % CHL_ENTRY, "push        %s" % _imm(CHL_ENTRY))
        a.raw("52", "push        edx")
        a.raw("50", "push        eax")
        t_call_import(a, imp)
        a.raw("59", "pop         ecx")
        a.raw("C3", "ret")

    # eax = handle: closes it. Clobbers eax, ecx, edx.
    a.label("chl_close")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_CLOSEHANDLE)
    a.raw("C3", "ret")

    # The draw version and the preset of the challenge drawn as an entry has them, without who drove (its last dword):
    # eax. ebp = tune_T. Clobbers ecx.
    ins(a, f"chl_key:; mov eax,[ebp+{at(a, CH_PRESET)}]; inc eax; shl eax,{CHL_PRESET_SHIFT}; mov ecx,[ebp+{at(a, CH_VER)}]; shl ecx,{CHL_VER_SHIFT}; or eax,ecx; ret")

    # The challenge drawn (CH_DAY, CH_SEED0, CH_VER, CH_PRESET): CH_SAVED = its entry or -1, CH_BEST = its best time
    # (the entry's; a daily one of today: DAILY_ENTRY's) or 0, CH_BESTCHAR = who drove it. ebx = GameParameters,
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("chl_find")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne. tp_find")                  # two players: the times of the round
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("53", "push        ebx")
    t_store(a, CH_SAVED, 0xFFFFFFFF)
    t_store(a, CH_BEST, 0)
    ins(a, f"mov eax,[ebx+0x58]; mov [ebp+{at(a, CH_BESTCHAR)}],eax")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "chl_find_daily")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("33 C9", "xor         ecx,ecx")
    a.call("chl_seek")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("chl_find_loop")
    a.raw("3B DF", "cmp         ebx,edi")
    a.jcc_short("jae", "chl_find_close")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    t_mem(a, "3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "chl_find_next")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    t_mem(a, "3B", 0, CH_SEED0, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "chl_find_next")
    ins(a, "call chl_key; xor eax,[esp+0x1C]; cmp eax,256; jae chl_find_next",       # who drove is what is left
        f"cmp [esp+8],0; je chl_find_found; cmp eax,7; jae chl_find_found; mov [ebp+{at(a, CH_BESTCHAR)}],eax", "chl_find_found:")
    t_mem(a, "89", 3, CH_SAVED, "mov         dword ptr %s,ebx")
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")
    t_mem(a, "89", 0, CH_BEST, "mov         dword ptr %s,eax")
    a.jmp_short("chl_find_close")
    a.label("chl_find_next")
    a.raw("43", "inc         ebx")
    a.jmp_short("chl_find_loop")
    a.label("chl_find_close")
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_find_daily")
    a.raw("5B", "pop         ebx")
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_find_done")
    a.raw("81 BB %s %s" % (_le(DAILY_ENTRY), _le(DAILY_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (DAILY_ENTRY, _imm(DAILY_MAGIC)))
    a.jcc_short("jne", "chl_find_done")
    a.raw("3B 83 " + _le(DAILY_ENTRY + 4), "cmp         eax,dword ptr [ebx+%08Xh]" % (DAILY_ENTRY + 4))
    a.jcc_short("jne", "chl_find_done")
    a.raw("8B 83 " + _le(DAILY_ENTRY + 8), "mov         eax,dword ptr [ebx+%08Xh]" % (DAILY_ENTRY + 8))
    t_mem(a, "89", 0, CH_BEST, "mov         dword ptr %s,eax")
    a.label("chl_find_done")
    a.call("lv_find")                                     # a level or a stretch of the month: its time, if that is faster
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")


def emit_save_delete(a):
    """Saves the challenge drawn (ch_save), stores its best time (chl_set_best), deletes an entry
    (chl_delete)."""
    # Saves the challenge drawn, unless it is saved already: one entry at the end of the list
    # file; a random one with a best time also gets its phantom (chal-current -> chal-<seed>-<preset>).
    # ebx = GameParameters, ebp = tune_T. Keeps all registers.
    a.label("ch_save")
    a.raw("60", "pushad")
    t_active(a)
    a.jcc_near("je", "ch_save_done")
    t_mem(a, "8B", 0, CH_SAVED, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jns", "ch_save_done")
    a.raw("83 EC 20", "sub         esp,20h")
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("89 04 24", "mov         dword ptr [esp],eax")
    t_mem(a, "8B", 0, CH_SEED0, "mov         eax,dword ptr %s")
    a.raw("89 44 24 04", "mov         dword ptr [esp+4],eax")
    t_mem(a, "8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("89 44 24 08", "mov         dword ptr [esp+8],eax")
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    a.raw("89 4C 24 0C", "mov         dword ptr [esp+0Ch],ecx")
    t_mem(a, "D9", 0, CH_LEN, "fld         dword ptr %s")
    disp = tdisp(a, "ch_paths")
    a.raw("D8 8C 8D " + _le(disp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    a.raw("DB 5C 24 10", "fistp       dword ptr [esp+10h]")
    t_mem(a, "D9", 0, CH_START, "fld         dword ptr %s")
    t_mem(a, "D8", 1, "ch_hundred", "fmul        dword ptr %s")
    a.raw("DB 5C 24 14", "fistp       dword ptr [esp+14h]")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.call("tune_top")
    a.raw("89 44 24 18", "mov         dword ptr [esp+18h],eax")
    a.call("chl_key")
    t_mem(a, "0B", 0, CH_BESTCHAR, "or          eax,dword ptr %s")          # who drove, the draw version, the preset
    a.raw("89 44 24 1C", "mov         dword ptr [esp+1Ch],eax")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "ch_save_free")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_write")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    t_mem(a, "89", 7, CH_SAVED, "mov         dword ptr %s,edi")
    ins(a, f"cmp [ebp+{at(a, CH_DAY)}],0; jne. ch_save_free; cmp [ebp+{at(a, CH_BEST)}],0; je. ch_save_free; sub esp,0x80",
        f"push [ebp+{at(a, CH_PRESET)}]; push [ebp+{at(a, CH_SEED0)}]; lea eax,[ebp+{at(a, 'ch_chal_fmt')}]; push eax; lea eax,[esp+12]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    # the run of its best time: chal-current, for a level or a stretch of the month its own file (lv_phantom)
    ins(a, f"add esp,16; lea eax,[ebp+{at(a, 'ch_chal_cur')}]; cmp [ebp+{at(a, 'km_lvsrc')}],0; je ch_save_from; call lv_phantom; push edx; push eax; push ecx; lea eax,[esp+0x4C]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,16; lea eax,[esp+0x40]", "ch_save_from:; mov ecx,esp; push 0; push ecx; push eax")
    t_call_import(a, IMP_COPYFILE)
    ins(a, "add esp,0x80")
    a.label("ch_save_free")
    a.raw("83 C4 20", "add         esp,20h")
    a.label("ch_save_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # CH_BEST and who drove it into the entry CH_SAVED of the list file. ebp = tune_T. Keeps all registers.
    a.label("chl_set_best")
    a.raw("60", "pushad")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "chl_set_best_done")
    a.raw("8B F0", "mov         esi,eax")
    a.raw("83 EC 20", "sub         esp,20h")
    t_mem(a, "8B", 1, CH_SAVED, "mov         ecx,dword ptr %s")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    t_mem(a, "8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("89 44 24 08", "mov         dword ptr [esp+8],eax")
    ins(a, f"mov eax,[ebp+{at(a, CH_BESTCHAR)}]; mov byte [esp+0x1C],al")
    a.raw("8B C6", "mov         eax,esi")
    t_mem(a, "8B", 1, CH_SAVED, "mov         ecx,dword ptr %s")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_write")
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_set_best_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Deletes entry ecx of the list file (the later ones move up one place) and, for a random
    # challenge, its phantom. CH_SAVED follows. ebp = tune_T. Keeps all registers.
    a.label("chl_delete")
    a.raw("60", "pushad")
    a.raw("8B F9", "mov         edi,ecx")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "chl_delete_done")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("3B FB", "cmp         edi,ebx")
    a.jcc_near("jae", "chl_delete_close")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("83 3C 24 00", "cmp         dword ptr [esp],0")
    a.jcc_short("jne", "chl_delete_saved")                # a daily phantom stays (the day's best)
    a.raw("83 EC 40", "sub         esp,40h")
    ins(a, "movzx eax,byte [esp+0x5E]; dec eax; push eax")             # its preset
    a.raw("FF 74 24 48", "push        dword ptr [esp+48h]")     # the seed
    t_lea(a, "eax", "ch_chal_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 10", "add         esp,10h")
    t_lea(a, "eax", "upd_kernel32")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_LOADLIBRARY)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_delete_kept")
    t_lea(a, "ecx", "chl_delete_file")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_GETPROCADDRESS)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_delete_kept")
    a.raw("8B CC", "mov         ecx,esp")
    a.raw("51", "push        ecx")
    a.raw("FF D0", "call        eax")                     # DeleteFileA
    a.label("chl_delete_kept")
    a.raw("83 C4 40", "add         esp,40h")
    a.label("chl_delete_saved")                           # CH_SAVED: gone, or one place up
    t_mem(a, "8B", 0, CH_SAVED, "mov         eax,dword ptr %s")
    a.raw("3B C7", "cmp         eax,edi")
    a.jcc_short("jl", "chl_delete_shift")
    a.jcc_short("jne", "chl_delete_later")
    t_store(a, CH_SAVED, 0xFFFFFFFF)
    a.raw("83 3C 24 00", "cmp         dword ptr [esp],0")
    a.jcc_short("jne", "chl_delete_shift")
    t_store(a, CH_BEST, 0)                                   # its phantom is gone
    a.jmp_short("chl_delete_shift")
    a.label("chl_delete_later")
    a.raw("48", "dec         eax")
    t_mem(a, "89", 0, CH_SAVED, "mov         dword ptr %s,eax")
    a.label("chl_delete_shift")
    a.raw("47", "inc         edi")
    a.label("chl_delete_move")
    a.raw("3B FB", "cmp         edi,ebx")
    a.jcc_short("jae", "chl_delete_cut")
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
    a.jmp_short("chl_delete_move")
    a.label("chl_delete_cut")
    a.raw("8D 4B FF", "lea         ecx,[ebx-1]")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_seek")
    a.raw("56", "push        esi")
    t_call_import(a, IMP_SETENDOFFILE)
    a.raw("83 C4 20", "add         esp,20h")
    a.label("chl_delete_close")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_delete_done")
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
    ins(a, f"cmp [ebp+{at(a, 'km_lvlock')}],0; je ch_best_ids_open; mov edx,{TXT_LV_WHY}", "ch_best_ids_open:")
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
