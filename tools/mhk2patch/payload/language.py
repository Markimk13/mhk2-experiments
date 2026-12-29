"""The language of the texts (1.14): one file per language, data\\MK2\\text-<code>.csv, chosen in the settings.

The game loads its texts with every level and menu (0x4918C0): text.csv from its data, then text-01.csv to text-99.csv over
it. The patch keeps that loop and changes the names in it (lang_name), so it runs LANG_PASSES times:

    1  the chosen language's file, only to compare: is the game's data in this language (LANG_PROBE)? Then nothing is taken from it
    2  text-en.csv: every text, so that one that the chosen language lacks is English
    3  the chosen language's file, if it is not English

lang_parse, behind the game's parser of a file, drops the lines that do not count (lang_filter): the game's own texts when its data is
in the chosen language (its original wording stays), and in pass 3 each text that the English file does not know or whose
placeholders (%d, %s) are others than there, because such a text would crash the game (text_check.text_signature).
"""
from ..consts import *
from ..kana import ENCODING, GLYPHS, pack
from .challenge_levels import near
from .common import *
from .ops import at


def code(a, *lines):
    """As near, with "call import <slot>" for a function of Windows and "call eax"."""
    for line in ";".join(lines).split(";"):
        line = line.strip()
        if line.startswith("call import "):
            t_call_import(a, int(line.split()[2], 0))
        elif line == "call eax":
            a.raw("FF D0", "call        eax")
        else:
            near(a, line)


def emit_lang_load(a):
    """The files' names (lang_name) and what of a file counts (lang_parse, lang_filter, lang_sig)."""
    m = lambda name: at(a, name)
    # In place of sprintf(out, "%s-%02d.%s", base, pass, "csv") in the loop. Changes the arguments, then goes there.
    code(a, "lang_name:; pushad; call tune_base; mov eax,[esp+0x30]", f"mov [ebp+{m('km_langpass')}],eax",       # [esp+20h] the return address
        f"cmp eax,1; jne lang_name_pass; mov [ebp+{m('km_langkeep')}],0", f"call lang_pick; mov [ebp+{m('km_lang')}],eax",
        f"lang_name_pass:; mov ecx,[ebp+{m('km_lang')}]; cmp [ebp+{m('km_langpass')}],2; je lang_name_en; jb lang_name_set",
        f"cmp ecx,{LANG_EN}; jne lang_name_set; xor ecx,ecx",                                           # (pass 3 for English: no file)
        "jmp lang_name_set", f"lang_name_en:; mov ecx,{LANG_EN}",
        "lang_name_set:; call lang_code; mov [esp+0x30],eax", f"lea eax,[ebp+{m('lang_fmt')}]; mov [esp+0x28],eax; popad",
        f"jmp. {STR_FORMAT:#x}")
    # ecx = a language's number (c1 << 8 | c2) -> eax = its two letters as a text. Clobbers ecx.
    code(a, f"lang_code:; lea eax,[ebp+{m('km_langcode')}]; mov byte [eax],ch; mov byte [eax+1],cl; mov byte [eax+2],0; ret")

    # In place of the parser of a file (thiscall, ecx = the text manager, the file's name): what does not count is dropped behind it.
    code(a, f"lang_parse:; push [esp+4]; call {TEXT_PARSE:#x}; pushad; mov edi,ebp; call tune_base; call lang_filter; popad; ret 4")

    # edi = the text manager (its texts at +4, those of the file at +10h). Clobbers all but ebp, edi.
    code(a, f"lang_filter:; cmp [ebp+{m('km_langpass')}],1; jne lang_filter_file",
        f"lea ecx,[edi+4]; mov eax,{LANG_PROBE}; call lang_find; je lang_filter_probed; mov esi,eax",
        f"lea ecx,[edi+0x10]; mov eax,{LANG_PROBE}; call lang_find; je lang_filter_probed; mov edx,eax",
        "lang_filter_cmp:; mov al,byte [esi]; cmp al,byte [edx]; jne lang_filter_probed; inc esi; inc edx; test al,al; jne lang_filter_cmp",
        f"inc [ebp+{m('km_langkeep')}]",
        f"lang_filter_probed:; lea ecx,[edi+0xC]; jmp. {TEXT_CLEAR:#x}")                  # (clears the map at ecx+4)
    code(a, "lang_filter_file:; mov eax,[edi+0x14]; mov ebx,[eax]",
        "lang_filter_next:; cmp ebx,[edi+0x14]; je. lang_filter_done",
        f"mov eax,[ebx+0xC]; cmp [ebp+{m('km_langkeep')}],0; je lang_filter_known",
        f"mov ecx,eax; sub ecx,{LANG_OWN0}; jb lang_filter_known; cmp ecx,{LANG_OWN_N}; jae lang_filter_known",
        "mov edx,ecx; shr edx,3; and ecx,7", f"movzx edx,byte [ebp+edx+{m('lang_own')}]; shr edx,cl; test edx,1; jne lang_filter_drop",
        f"lang_filter_known:; cmp [ebp+{m('km_langpass')}],3; jne lang_filter_keep",
        f"lea ecx,[edi+4]; call lang_find; je lang_filter_drop; cmp [ebx+0xC],{TXT_CREDITS}; je lang_filter_keep",
        f"mov esi,eax; call lang_sig; push eax; push edx; lea ecx,[ebx+0x10]; call {STR_CSTR:#x}; mov esi,eax; call lang_sig",
        "pop ecx; pop esi; cmp eax,esi; jne lang_filter_drop; cmp edx,ecx; ja lang_filter_drop",
        f"lang_filter_keep:; cmp [ebp+{m('km_langpass')}],3; jne lang_filter_go; cmp [ebp+{m('km_lang')}],{LANG_JA}; jne lang_filter_go; lea ecx,[ebx+0x10]; call kana_pack",
        f"lang_filter_go:; push ebx; mov ecx,esp; call {TEXT_NEXT:#x}; pop ebx; jmp lang_filter_next",
        f"lang_filter_drop:; push ebx; mov eax,esp; push ebx; push eax; lea ecx,[edi+0x10]; call {TEXT_ERASE:#x}; pop ebx; jmp. lang_filter_next",
        "lang_filter_done:; ret")
    # ecx = a string in Shift-JIS: from now on a kana is one byte, one with ゛ or ゜ two (kana.py; kana.pack mirrors it). A sign that the fonts
    # do not have goes away. Never longer than before. Keeps every register.
    code(a, f"kana_pack:; pushad; mov ebx,ecx; call {STR_CSTR:#x}; mov esi,eax; mov edi,eax; push eax",
        "kana_pack_next:; movzx eax,byte [esi]; inc esi; test eax,eax; je kana_pack_done; cmp eax,0x80; jb kana_pack_one",
        f"movzx edx,byte [esi]; test edx,edx; je kana_pack_done; inc esi; sub eax,{KANA_LEAD}; jb kana_pack_next; cmp eax,{KANA_LEADS}; jae kana_pack_next; sub edx,{KANA_TRAIL}; jb kana_pack_next; cmp edx,{KANA_TRAILS}; jae kana_pack_next",
        f"imul eax,eax,{KANA_TRAILS}; add edx,eax; movzx eax,byte [ebp+edx*2+{m('kana_bytes')}]; test eax,eax; je kana_pack_next; mov byte [edi],al; inc edi",
        f"movzx eax,byte [ebp+edx*2+{at(a, 'kana_bytes', 1)}]; test eax,eax; je kana_pack_next",
        "kana_pack_one:; mov byte [edi],al; inc edi; jmp kana_pack_next",
        "kana_pack_done:; mov byte [edi],0; pop eax; sub edi,eax; mov [ebx+0x14],edi; popad; ret")
    # ecx = a map of texts, eax = an id -> eax = its (first) text, "e" if there is none. Clobbers ecx, edx.
    code(a, f"lang_find:; push ebx; push eax; mov ebx,ecx; mov edx,esp; push eax; mov eax,esp; push edx; push eax; call {TEXT_FIND:#x}",
        f"mov eax,[esp]; cmp eax,[ebx+4]; je lang_find_out; lea ecx,[eax+0x10]; call {STR_CSTR:#x}; test esp,esp",
        "lang_find_out:; pop edx; pop edx; pop ebx; ret")
    # esi = a text -> eax = its placeholders as one number, edx = 1 when it has a lone % (one that printf would misread).
    # Keeps ebx, edi. text_check.text_signature mirrors it.
    code(a, "lang_sig:; xor eax,eax; xor edx,edx",
        "lang_sig_next:; movzx ecx,byte [esi]; test ecx,ecx; je lang_sig_done; inc esi; cmp ecx,0x25; jne lang_sig_next",
        "movzx ecx,byte [esi]; cmp ecx,0x25; jne lang_sig_flags; inc esi; jmp lang_sig_next",                    # %%
        "lang_sig_flags:; movzx ecx,byte [esi]; cmp ecx,0x23; je lang_sig_flag; cmp ecx,0x2B; jb lang_sig_letter; cmp ecx,0x39; ja lang_sig_letter",
        "lang_sig_flag:; inc esi; jmp lang_sig_flags",                                                           # # + , - . / 0..9
        "lang_sig_letter:; or ecx,0x20; cmp ecx,0x61; jb lang_sig_lone; cmp ecx,0x7A; ja lang_sig_lone; imul eax,eax,31; add eax,ecx; jmp lang_sig_next",
        "lang_sig_lone:; mov edx,1; jmp lang_sig_next", "lang_sig_done:; ret")


def emit_lang_pick(a):
    """Which language: the setting, else that of Windows, else English (lang_pick); the row of the settings page (lang_step)."""
    m = lambda name: at(a, name)
    # -> eax = the language's number: the setting when its file is there, else the language of Windows when there is a file for it, else English.
    # Clobbers ecx, edx; ebp = tune_T.
    code(a, f"lang_pick:; call {GP_GET:#x}; mov eax,[eax+{LANG_MARK:#x}]; mov ecx,eax; shr ecx,16; cmp ecx,{LANG_MAGIC:#x}; jne lang_pick_windows",
        "and eax,0xFFFF; call lang_have; jne lang_pick_out",
        "lang_pick_windows:; call lang_windows; call lang_have; jne lang_pick_out", f"mov eax,{LANG_EN}", "lang_pick_out:; ret")
    # Is there a file for the language eax? "ne": yes. Keeps eax; clobbers ecx, edx.
    code(a, "lang_have:; push eax; mov ecx,eax; call lang_code; push eax", f"lea eax,[ebp+{m('lang_path')}]; push eax",
        f"lea eax,[ebp+{m('km_langpath')}]; push eax; call import {IMP_WSPRINTF:#x}; add esp,12",
        f"call {FILEMGR_GET:#x}; mov ecx,eax", f"lea eax,[ebp+{m('km_langpath')}]; push eax; call {FILE_EXISTS:#x}; test al,al; pop eax; ret")
    # -> eax = the language of Windows (of its menus and dialogs), asked once; 0: none with two letters. Clobbers ecx, edx.
    code(a, f"lang_windows:; mov eax,[ebp+{m('km_langwin')}]; test eax,eax; jne lang_windows_known",
        f"lea eax,[ebp+{m('lang_ui')}]; push eax; lea eax,[ebp+{m('lang_kernel')}]; push eax; call import {IMP_LOADLIBRARY:#x}",
        f"push eax; call import {IMP_GETPROCADDRESS:#x}; test eax,eax; je lang_windows_none; call eax; and eax,0xFFFF",
        f"push 0; push 0; mov ecx,esp; push 8; push ecx; push {LOCALE_ISO639}; push eax; call import {IMP_GETLOCALEINFO:#x}",
        "pop eax; pop ecx; test eax,0xFF0000; jne lang_windows_none; mov ecx,eax; shr ecx,8; and ecx,0xFF; and eax,0xFF; shl eax,8; or eax,ecx; jmp lang_windows_set",
        "lang_windows_none:; mov eax,1", f"lang_windows_set:; mov [ebp+{m('km_langwin')}],eax", "lang_windows_known:; ret")

    # eax = a language's number, edi = room for LANG_KEY bytes: writes the text by which the row "Sprache" sorts the languages: 0 German, 1 English,
    # 2 the others, 3 those in another script (the name starts with two bytes from 80h on; Í in Íslenska is one alone); the language's own name (text TXT_LANG_NAME of its file); its letters. Keeps every register.
    block = 0x400
    code(a, f"lang_key:; pushad; mov byte [edi],0x32; cmp eax,{LANG_DE}; jne lang_key_en; mov byte [edi],0x30", f"lang_key_en:; cmp eax,{LANG_EN}; jne lang_key_open; mov byte [edi],0x31",
        "lang_key_open:; inc edi; push eax; mov ecx,eax; call lang_code; push eax", f"lea eax,[ebp+{m('lang_file')}]; push eax",
        f"lea eax,[ebp+{m('km_langpath')}]; push eax; call import {IMP_WSPRINTF:#x}; add esp,12",
        f"push 0; push 0x80; push 3; push 0; push 1; push 0x80000000; lea eax,[ebp+{m('km_langpath')}]; push eax; call import {IMP_CREATEFILE:#x}",     # (read, OPEN_EXISTING)
        f"cmp eax,-1; je lang_key_end; mov esi,eax; sub esp,{block + 8}; lea eax,[edi+{LANG_KEY - 8}]; mov [esp+{block + 4}],eax; xor ebx,ebx",
        # a block of the file; ebx = how much of "1399;" a line has so far (5: its text, -1: another line)
        f"lang_key_read:; push 0; lea eax,[esp+4]; push eax; push {block}; lea eax,[esp+0x10]; push eax; push esi; call import {IMP_READFILE:#x}",
        "test eax,eax; je lang_key_close; mov ecx,[esp]; test ecx,ecx; je lang_key_close; lea edx,[esp+4]",
        "lang_key_byte:; mov al,byte [edx]; cmp al,13; je lang_key_line; cmp al,10; je lang_key_line; cmp ebx,5; je lang_key_copy; ja lang_key_next",
        f"cmp al,byte [ebp+ebx+{m('lang_name_id')}]; jne lang_key_other; inc ebx; jmp lang_key_next", "lang_key_other:; or ebx,-1; jmp lang_key_next",
        f"lang_key_copy:; cmp al,0x3B; je lang_key_close; cmp al,0x22; je lang_key_next; cmp edi,[esp+{block + 4}]; jae lang_key_next; mov byte [edi],al; inc edi; jmp lang_key_next",
        "lang_key_line:; cmp ebx,5; je lang_key_close; xor ebx,ebx",
        "lang_key_next:; inc edx; dec ecx; jne lang_key_byte; jmp lang_key_read",
        f"lang_key_close:; push esi; call import {IMP_CLOSEHANDLE:#x}; add esp,{block + 8}",
        "lang_key_end:; pop eax; mov byte [edi],0x20; mov byte [edi+1],ah; mov byte [edi+2],al; mov byte [edi+3],0",
         "mov ecx,[esp]; cmp byte [ecx],0x32; jne lang_key_out; cmp byte [ecx+1],0x80; jb lang_key_out; cmp byte [ecx+2],0x80; jb lang_key_out; mov byte [ecx],0x33",      # (the start: pushad's edi)
         "lang_key_out:; popad; ret")

    # The row "Sprache": edx = +1 / -1, esi = menu. The languages are the files data\MK2\text-<two letters>.csv: German, English, then the others by
    # their own names, those in another script last (lang_key; 2026-12-28). The row goes round (menu rule 16): behind the last one comes the one furthest on the other side. The texts are loaded again and
    # the page is built with them. Keeps ebx, esi, edi, ebp.
    found, near, way, side, own, best, key, handle, size = 0x140, 0x144, 0x148, 0x14C, 0x150, 0x190, 0x1D0, 0x210, 0x214        # behind WIN32_FIND_DATAA
    assert key - best == best - own == LANG_KEY
    code(a, f"lang_step:; pushad; mov ebx,edx; call tune_base; sub esp,{size}; mov [esp+{way}],ebx; xor eax,eax; mov [esp+{found}],eax; mov [esp+{near}],eax",
        f"mov eax,[ebp+{m('km_lang')}]; lea edi,[esp+{own}]; call lang_key",
        f"push esp; lea eax,[ebp+{m('lang_files')}]; push eax; call import {IMP_FINDFIRST:#x}; mov [esp+{handle}],eax; cmp eax,-1; je lang_step_none",
        "lang_step_file:; movzx eax,byte [esp+0x31]; or eax,0x20; movzx ecx,byte [esp+0x32]; or ecx,0x20",     # cFileName + 5, + 6
        "cmp eax,0x61; jb lang_step_next; cmp eax,0x7A; ja lang_step_next; cmp ecx,0x61; jb lang_step_next; cmp ecx,0x7A; ja lang_step_next",
        f"cmp byte [esp+0x33],0x2E; jne lang_step_next; shl eax,8; or eax,ecx; cmp eax,[ebp+{m('km_lang')}]; je lang_step_next",
        f"mov ebx,eax; lea edi,[esp+{key}]; call lang_key",
        # side = 1: in the direction of the step, 0: on the other side, which counts only while there is none in the direction; of one side the first one in the direction
        f"lea eax,[esp+{own}]; push eax; push edi; call import {IMP_LSTRCMPI:#x}; imul eax,[esp+{way}]; xor ecx,ecx; test eax,eax; jle lang_step_side; inc ecx",
        f"lang_step_side:; mov [esp+{side}],ecx; cmp [esp+{found}],0; je lang_step_take; cmp ecx,[esp+{near}]; ja lang_step_take; jb lang_step_next; lea eax,[esp+{best}]; push eax; push edi; call import {IMP_LSTRCMPI:#x}; imul eax,[esp+{way}]; test eax,eax; jge lang_step_next",
        f"lang_step_take:; mov [esp+{found}],ebx; mov ecx,[esp+{side}]; mov [esp+{near}],ecx; push esi; mov esi,edi; lea edi,[esp+{best + 4}]; mov ecx,{LANG_KEY // 4}; rep movsd; pop esi",
        f"lang_step_next:; mov eax,[esp+{handle}]; push esp; push eax; call import {IMP_FINDNEXT:#x}; test eax,eax; jne lang_step_file; push [esp+{handle}]; call import {IMP_FINDCLOSE:#x}",
        f"mov eax,[esp+{found}]; test eax,eax; je lang_step_none",
        f" mov ecx,{LANG_MAGIC:#x}; shl ecx,16; or eax,ecx; mov edi,eax; call {GP_GET:#x}; mov [eax+{LANG_MARK:#x}],edi",
        f"call {TEXTMGR_GET:#x}; mov ecx,eax", f"lea eax,[ebp+{m(STR_TEXT_CSV)}]; push eax; call {TEXT_LOAD:#x}")
    open_page(a, PAGE_OPTIONS)
    select_item(a, OPTIONS_ITEM_LANG)
    a.call("play_toggle")
    code(a, f"lang_step_none:; add esp,{size}; popad; ret")


KANA_LEAD, KANA_LEADS, KANA_TRAIL, KANA_TRAILS = 0x81, 3, 0x40, 0xC0        # the first and the second byte of the kana in Shift-JIS


def kana_bytes():
    """Two bytes for each pair of Shift-JIS bytes: what the fonts take (0: nothing)."""
    out = bytearray(2 * KANA_LEADS * KANA_TRAILS)
    for c in GLYPHS:
        lead, trail = c.encode(ENCODING)
        at_ = 2 * ((lead - KANA_LEAD) * KANA_TRAILS + trail - KANA_TRAIL)
        out[at_:at_ + 2] = pack(c).ljust(2, b"\0")
    return bytes(out)


def emit_lang_data(a):
    a.label("lang_own")
    a.data(bytes(sum((LANG_OWN0 + 8 * k + n in LANG_OWN) << n for n in range(8)) for k in range(LANG_OWN_N // 8)),
           "language files: a bit per text id from %d on: the game's own text, dropped when its data is in this language" % LANG_OWN0)
    for label, text in (("lang_fmt", "%s-%s.%s"), ("lang_path", "<PP>\\text-%s.csv"), ("lang_files", "data\\MK2\\text-*.csv"), ("lang_file", "data\\MK2\\text-%s.csv"),
                        ("lang_name_id", "%d;" % TXT_LANG_NAME),
                        ("lang_kernel", "kernel32.dll"), ("lang_ui", "GetUserDefaultUILanguage")):
        a.label(label)
        a.data(text.encode("ascii") + b"\0", text)
    a.label("kana_bytes")
    a.data(kana_bytes(), "Shift-JIS %02X%02Xh to %02X%02Xh: the one or two bytes of each kana in the fonts" % (KANA_LEAD, KANA_TRAIL, KANA_LEAD + KANA_LEADS - 1, KANA_TRAIL + KANA_TRAILS - 1))
