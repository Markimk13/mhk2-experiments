"""The tab "Level" of the challenges, its data: the 50 fixed levels and the 30 stretches of the month (lv_key), their best times
in a file of their own (lv_match, lv_find, lv_put), which of them are open and which medal each one has (lv_scan), the one
selected (lv_load). The page is in challenge_level_page.

A level or a stretch of the month is a random challenge with a seed and a preset. CH_LEVEL says which one is drawn (0: none, a
challenge of another tab). The file STR_LV_FILE has the entries of the saved challenges (CHL_FIELDS) with the day LV_MONTH_BIT |
month (0: a level) and, in place of the track, the number of the phantom file. A new month writes over the entries and the phantoms of an
older one, so both stop at 30 x 3.
"""
import re

from ..consts import *
from .common import *
from .ops import at, ins


def near(a, *lines):
    """ins() with every jump near: long routines need no thought about the distance."""
    ins(a, *(re.sub(r"(^|;\s*)(j[a-z]+) ", r"\1\2. ", line) for line in lines))


def entry(a, field):                             # the address (from ebp) of a field of the entry read last
    return at(a, "km_lvent", 4 * CHL_FIELDS.index(field))


def emit_levels(a):
    m = lambda name, off=0: at(a, name, off)
    # The next challenge is none of the tab "Level" and none of two players. Keeps every register.
    ins(a, f"lv_off:; mov [ebp+{m(CH_LEVEL)}],0; mov [ebp+{m('km_lvlock')}],0; mov [ebp+{m('km_tp')}],0; mov [ebp+{m('km_tpoff')}],0; ret")

    # eax = the number of the month now (UTC; year * 12 + month - 1, challenge_month), km_lvnow = its tag. Clobbers ecx, edx.
    ins(a, "lv_now:; call ch_today; call ch_date; lea eax,[edx+edx*2]; lea eax,[ecx+eax*4-1]; mov ecx,eax",
        f"or ecx,{LV_MONTH_BIT}; mov [ebp+{m('km_lvnow')}],ecx; ret")
    # The month that the page shows: km_lvmonth, its last day km_lvlast. Keeps every register.
    near(a, f"lv_month:; pushad; call lv_now; mov [ebp+{m('km_lvmonth')}],eax; call ch_today; mov edi,eax",
         "lv_month_day:; mov eax,edi; call ch_date; mov esi,eax; inc edi; mov eax,edi; call ch_date; cmp eax,1; jne lv_month_day",
         f"mov [ebp+{m('km_lvlast')}],esi; popad; ret")

    # The list that the page shows: eax = its length. Keeps the others.
    near(a, f"lv_count:; mov eax,{LV_LEVELS}; cmp [ebp+{m('km_lvlist')}],0; je lv_count_out; mov eax,{LV_MONTHLY}", "lv_count_out:; ret")
    # eax = a place in that list: eax = its seed, edx = its preset (a stretch of the month: its first offer). Clobbers ecx.
    near(a, f"lv_key:; cmp [ebp+{m('km_lvlist')}],0; jne lv_key_month; mov eax,[ebp+eax*4+{m('lv_levels')}]; mov edx,eax; shr edx,{LV_KEY_SHIFT}; and eax,{(1 << LV_KEY_SHIFT) - 1}; ret",
         f"lv_key_month:; mov edx,[ebp+{m('km_lvmonth')}]; shl edx,5; add eax,edx; call ch_daily_seed; push eax; call ch_offers; movzx edx,byte [eax]; pop eax; ret")
    # eax = a place in the list: CH_LEVEL for it. Clobbers ecx.
    near(a, f"lv_id:; inc eax; cmp [ebp+{m('km_lvlist')}],0; je lv_id_out; mov ecx,[ebp+{m('km_lvmonth')}]; shl ecx,8; or eax,ecx", "lv_id_out:; ret")
    # eax = km_lvsel of the list shown
    near(a, f"lv_cur:; mov eax,[ebp+{m('km_lvlist')}]; mov eax,[ebp+eax*4+{m('km_lvsel')}]; ret")

    # Draws the one selected, with its best time. A locked level has none, whatever the other lists know. ebx = GameParameters, ebp =
    # tune_T. Keeps every register.
    near(a, f"lv_load:; pushad; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; call ch_arm; call lv_cur; mov esi,eax; call lv_id; mov [ebp+{m(CH_LEVEL)}],eax",
         f"xor ecx,ecx; test byte [ebp+esi+{m('km_lvmed')}],{LV_LOCKED}; je lv_load_open; inc ecx", f"lv_load_open:; mov [ebp+{m('km_lvlock')}],ecx",
         f"mov eax,esi; call lv_key; mov [ebp+{m(CH_PRESET)}],edx; call ch_draw; call chl_find; popad; ret")
    # Selects place eax of the list and draws it; the rows shown follow. Keeps every register.
    near(a, f"lv_goto:; pushad; mov ecx,[ebp+{m('km_lvlist')}]; mov [ebp+ecx*4+{m('km_lvsel')}],eax; mov edx,[ebp+ecx*4+{m('km_lvtop')}]",
         f"cmp eax,edx; jae lv_goto_low; mov edx,eax", f"lv_goto_low:; sub eax,{CHL_ROWS - 1}; cmp edx,eax; jge lv_goto_top; mov edx,eax",
         f"lv_goto_top:; mov [ebp+ecx*4+{m('km_lvtop')}],edx; call lv_load; popad; ret")

    # The tab opens: the month, the medals, and the list on the next one to do. Keeps every register.
    ins(a, f"lv_enter:; pushad; call lv_off; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; mov [ebp+{m('km_lvhad')}],0; call ch_arm; call lv_month; call lv_scan; mov eax,[ebp+{m('km_lvnext')}]; call lv_goto; popad; ret")

    # Back from the race of a level or a stretch of the month: its medals anew. A level that has its first medal now leads on to the
    # next one, a new month to its first stretch. Keeps every register.
    near(a, f"lv_return:; pushad; mov edi,[ebp+{m('km_lvmonth')}]; call lv_month; call lv_scan; cmp [ebp+{m('km_lvlist')}],0; je lv_return_level",
         f"xor eax,eax; cmp edi,[ebp+{m('km_lvmonth')}]; je lv_return_out; mov [ebp+{m('km_chnext')}],0; jmp lv_return_go",
         f"lv_return_level:; call lv_cur; cmp [ebp+{m('km_lvhad')}],0; jne lv_return_out; test byte [ebp+eax+{m('km_lvmed')}],3; je lv_return_out",
         f"inc eax; cmp eax,{LV_LEVELS}; jae lv_return_out", "lv_return_go:; call lv_goto", "lv_return_out:; popad; ret")


def emit_level_file(a):
    m = lambda name, off=0: at(a, name, off)
    # eax = a handle of the file (made when missing) or -1, as chl_open. Clobbers ecx, edx.
    ins(a, f"lv_open:; push 0; push 0x80; push 4; push 0; push 3; push 0xC0000000; lea eax,[ebp+{m('lv_file')}]; push eax")
    t_call_import(a, IMP_CREATEFILE)
    ins(a, "ret")

    # km_lvwant = the day of the entry that the challenge drawn has: 0 a level, the month's tag, LV_ANY for one of another tab (it finds
    # a level or a stretch of this month with the same seed and preset). Clobbers eax, ecx, edx.
    near(a, f"lv_want:; call lv_now; mov eax,[ebp+{m(CH_LEVEL)}]; test eax,eax; jne lv_want_mine; mov eax,{LV_ANY}; jmp lv_want_out",
         f"lv_want_mine:; shr eax,8; je lv_want_out; or eax,{LV_MONTH_BIT}", f"lv_want_out:; mov [ebp+{m('km_lvwant')}],eax; ret")

    # eax = the handle: eax = the entry of the challenge drawn (it is in km_lvent) or -1, edx = an entry of another month to
    # write over, or -1. Clobbers ecx.
    near(a, f"lv_match:; push esi; push edi; push ebx; push -1; mov esi,eax; call chl_count; mov edi,eax; mov eax,esi; xor ecx,ecx; call chl_seek; xor ebx,ebx",
         f"lv_match_next:; cmp ebx,edi; jae lv_match_none; mov eax,esi; lea edx,[ebp+{m('km_lvent')}]; call chl_read",
         f"mov ecx,[ebp+{entry(a, 'day')}]; mov eax,[ebp+{m('km_lvwant')}]; cmp ecx,eax; je lv_match_key; cmp eax,{LV_ANY}; je lv_match_any",
         "test eax,eax; jns lv_match_skip; test ecx,ecx; jns lv_match_skip; mov [esp],ebx; jmp lv_match_skip",
         f"lv_match_any:; test ecx,ecx; je lv_match_key; cmp ecx,[ebp+{m('km_lvnow')}]; jne lv_match_skip",
         f"lv_match_key:; mov eax,[ebp+{entry(a, 'seed')}]; cmp eax,[ebp+{m(CH_SEED0)}]; jne lv_match_skip",
         f"call chl_key; xor eax,[ebp+{entry(a, 'char')}]; cmp eax,256; jae lv_match_skip; mov eax,ebx; jmp lv_match_out",
         "lv_match_skip:; inc ebx; jmp lv_match_next", "lv_match_none:; mov eax,-1", "lv_match_out:; pop edx; pop ebx; pop edi; pop esi; ret")

    # After chl_find: the best time that the challenge drawn has as a level or as a stretch of this month, when it is faster than the one of
    # the saved challenge. km_lvsrc: 0 no, else the phantom is that file (lv_phantom). Keeps every register.
    near(a, f"lv_find:; pushad; mov [ebp+{m('km_lvsrc')}],0; cmp [ebp+{m(CH_DAY)}],0; jne lv_find_out; cmp [ebp+{m('km_lvlock')}],0; je lv_find_open; mov [ebp+{m(CH_BEST)}],0; jmp lv_find_out",
         "lv_find_open:; call lv_want; call lv_open; cmp eax,-1; je lv_find_out; mov esi,eax; call lv_match; mov edi,eax; mov eax,esi; call chl_close; test edi,edi; js lv_find_out",
         f"mov eax,[ebp+{entry(a, 'best')}]; test eax,eax; je lv_find_out; mov ecx,[ebp+{m(CH_BEST)}]; test ecx,ecx; je lv_find_take; cmp eax,ecx; jae lv_find_out",     # positive floats: as integers
         f"lv_find_take:; mov [ebp+{m(CH_BEST)}],eax; call lv_source; movzx eax,byte [ebp+{entry(a, 'char')}]; cmp eax,7; jae lv_find_out; mov [ebp+{m(CH_BESTCHAR)}],eax",
         "lv_find_out:; popad; ret")
    # The phantom of the entry km_lvent becomes the challenge's. Clobbers eax.
    ins(a, f"lv_source:; mov eax,[ebp+{entry(a, 'track')}]; mov [ebp+{m('km_lvslot')}],eax; mov eax,[ebp+{entry(a, 'day')}]; or eax,1; mov [ebp+{m('km_lvsrc')}],eax; ret")
    # Its file: ecx = a wsprintf format, eax, edx = the two arguments (as ch_phantom_fmt).
    near(a, f"lv_phantom:; cmp [ebp+{m('km_lvsrc')}],0; js lv_phantom_month; lea ecx,[ebp+{m('lv_fmt')}]; mov eax,[ebp+{m(CH_SEED0)}]; mov edx,[ebp+{m(CH_PRESET)}]; ret",
         f"lv_phantom_month:; mov eax,[ebp+{m('km_lvslot')}]; xor edx,edx; mov ecx,{CH_N_OFFERS}; div ecx; inc eax; inc edx; lea ecx,[ebp+{m('lv_fmt_month')}]; ret")

    # A new best time of the challenge drawn: eax = the time (its bits), edx = who drove it, ecx -> the name of the run's phantom file. A
    # level or a stretch of the month (CH_LEVEL) gets its entry; a challenge of another tab only changes one that is there, so
    # no level gets a medal before it is open. Keeps every register.
    #   pushad's frame: +14h edx, +18h ecx, +1Ch eax
    near(a, "lv_put:; pushad; call lv_want; call lv_open; cmp eax,-1; je lv_put_out; mov esi,eax; call lv_match; mov edi,eax; test edi,edi; jns lv_put_have",
         f"cmp [ebp+{m('km_lvwant')}],{LV_ANY}; je lv_put_close; mov edi,edx; test edi,edi; jns lv_put_new; mov eax,esi; call chl_count; mov edi,eax",
         f"lv_put_new:; mov eax,[ebp+{m('km_lvwant')}]; mov [ebp+{entry(a, 'day')}],eax; test eax,eax; mov eax,[ebp+{m(CH_SEED0)}]; mov [ebp+{entry(a, 'seed')}],eax",
         "mov eax,0; jns lv_put_slot; call ch_offer_cur", f"push eax; movzx eax,byte [ebp+{m(CH_LEVEL)}]; dec eax; lea eax,[eax+eax*2]; pop ecx; add eax,ecx",
         f"lv_put_slot:; mov [ebp+{entry(a, 'track')}],eax", *(f"mov [ebp+{entry(a, f)}],0" for f in ("metres", "start", "kmh")),
         f"lv_put_have:; mov eax,[esp+28]; mov [ebp+{entry(a, 'best')}],eax; call chl_key; or eax,[esp+20]; mov [ebp+{entry(a, 'char')}],eax",
         f"mov eax,esi; mov ecx,edi; call chl_seek; mov eax,esi; lea edx,[ebp+{m('km_lvent')}]; call chl_write; mov eax,esi; call chl_close; call lv_source",
         "sub esp,64; call lv_phantom; push edx; push eax; push ecx; lea eax,[esp+12]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,16; mov eax,esp; push 0; push eax; push [esp+%d]" % (8 + 64 + 24))
    t_call_import(a, IMP_COPYFILE)
    near(a, "add esp,64; jmp lv_put_out", "lv_put_close:; mov eax,esi; call chl_close", "lv_put_out:; popad; ret")


def emit_level_scan(a):
    """What the page knows of its list: lv_scan. challenge_levels() is the rule of the open levels in Python."""
    m = lambda name, off=0: at(a, name, off)
    # The times of the file eax (a handle; it is closed) for the list's keys: entries with the day km_lvwant, their best time into
    # [edi], a place per key, the driver behind the times. Clobbers eax, ecx, edx.
    #   frame: +0 the entries left
    near(a, "lv_times:; push esi; push ebx; mov esi,eax; cmp eax,-1; je lv_times_out; call chl_count; push eax; mov eax,esi; xor ecx,ecx; call chl_seek",
         f"lv_times_next:; dec [esp]; js lv_times_end; mov eax,esi; lea edx,[ebp+{m('km_lvent')}]; call chl_read; mov eax,[ebp+{entry(a, 'day')}]; cmp eax,[ebp+{m('km_lvwant')}]; jne lv_times_next",
         f"movzx eax,byte [ebp+{at(a, 'km_lvent', 29)}]; cmp eax,{CH_DRAW_VERSION}; jne lv_times_next",
         f"mov ebx,[ebp+{entry(a, 'best')}]; test ebx,ebx; je lv_times_next; movzx eax,byte [ebp+{at(a, 'km_lvent', 30)}]; dec eax; shl eax,{LV_KEY_SHIFT}; or eax,[ebp+{entry(a, 'seed')}]; xor ecx,ecx",
         f"lv_times_key:; cmp eax,[ebp+ecx*4+{m('km_lvkey')}]; je lv_times_found; inc ecx; cmp ecx,[ebp+{m('km_lvn')}]; jb lv_times_key; jmp lv_times_next",
         "lv_times_found:; mov edx,[edi+ecx*4]; test edx,edx; je lv_times_take; cmp ebx,edx; jae lv_times_next",
         f"lv_times_take:; mov [edi+ecx*4],ebx; mov al,byte [ebp+{at(a, 'km_lvent', 28)}]; mov byte [edi+ecx+{4 * LV_KEYS}],al; jmp lv_times_next",
         "lv_times_end:; pop eax; mov eax,esi; call chl_close", "lv_times_out:; pop ebx; pop esi; ret")

    # eax = a time (its bits; 0 none): eax = the medal it has in the challenge drawn: 3 gold, 2 silver, 1 bronze, 0 none. Clobbers ecx.
    near(a, f"lv_medal:; mov ecx,eax; xor eax,eax; test ecx,ecx; je lv_medal_out; cmp ecx,[ebp+{m(CH_MEDALS, 8)}]; ja lv_medal_out; inc eax",
         f"cmp ecx,[ebp+{m(CH_MEDALS, 4)}]; ja lv_medal_out; inc eax; cmp ecx,[ebp+{m(CH_MEDALS)}]; ja lv_medal_out; inc eax", "lv_medal_out:; ret")

    # The whole list: km_lvbest and km_lvmed per key (a level; an offer of a stretch), LV_LOCKED for a level that is not open: it is open
    # when it is the first, when it has a medal, when the one before has one, or with "Alles freigeschaltet". A faster time of the
    # same challenge under Gespeicherte counts for an open one: it goes into the file with its phantom, so it stays when that
    # entry is deleted. km_lvcnt: how many have a medal, then bronze, silver, gold (a stretch of the month: its best one). km_lvnext:
    # the first open one without a medal (0 when all have one). The settings must be armed (ch_arm). ebx = GameParameters,
    # ebp = tune_T. The challenge drawn is the same behind it. Keeps every register.
    #   frame: +0 the name of a phantom file (40h), +40h what the challenge drawn had
    keep = (CH_SEED0, CH_PRESET, CH_LEVEL, "km_lvsrc", "km_lvslot")
    near(a, f"lv_scan:; pushad; sub esp,{0x40 + 4 * len(keep)}", *(f"mov eax,[ebp+{m(k)}]; mov [esp+{0x40 + 4 * n}],eax" for n, k in enumerate(keep)),
         # the keys: seed | preset << LV_KEY_SHIFT
         f"lea edi,[ebp+{m('km_lvkey')}]; xor esi,esi", f"lv_scan_key:; mov eax,esi; cmp [ebp+{m('km_lvlist')}],0; jne lv_scan_key_month; mov eax,[ebp+eax*4+{m('lv_levels')}]; mov [edi],eax; add edi,4; jmp lv_scan_key_next",
         "lv_scan_key_month:; call lv_key; push eax; call ch_offers; pop ecx",
         *(f"movzx edx,byte [eax+{k}]; shl edx,{LV_KEY_SHIFT}; or edx,ecx; mov [edi+{4 * k}],edx" for k in range(CH_N_OFFERS)), f"add edi,{4 * CH_N_OFFERS}",
         f"lv_scan_key_next:; inc esi; call lv_count; cmp esi,eax; jb lv_scan_key; lea eax,[ebp+{m('km_lvkey')}]; sub edi,eax; shr edi,2; mov [ebp+{m('km_lvn')}],edi",
         # the times of both files
         f"xor eax,eax; mov ecx,{(KM_SIZE['km_lvbest'] + KM_SIZE['km_lvsav']) // 4}; lea edi,[ebp+{m('km_lvbest')}]; rep stosd",
         f"cmp [ebp+{m('km_lvlist')}],0; je lv_scan_tag; mov eax,[ebp+{m('km_lvmonth')}]; or eax,{LV_MONTH_BIT}", f"lv_scan_tag:; mov [ebp+{m('km_lvwant')}],eax",
         f"call lv_open; lea edi,[ebp+{m('km_lvbest')}]; call lv_times; mov [ebp+{m('km_lvwant')}],0; call chl_open; lea edi,[ebp+{m('km_lvsav')}]; call lv_times",
         # the medals, one after the other
         f"xor esi,esi", f"lv_scan_medal:; mov eax,[ebp+esi*4+{m('km_lvkey')}]; mov ecx,eax; shr ecx,{LV_KEY_SHIFT}; mov [ebp+{m(CH_PRESET)}],ecx; and eax,{(1 << LV_KEY_SHIFT) - 1}; call ch_draw",
         f"cmp [ebp+{m('km_lvlist')}],0; jne lv_scan_open; test esi,esi; je lv_scan_open; test byte [ebp+esi+{m('km_lvmed', -1)}],3; jne lv_scan_open",
         f"cmp [ebx+{UNLOCK_MARK}],{UNLOCK_MAGIC}; je lv_scan_open; mov eax,[ebp+esi*4+{m('km_lvbest')}]; call lv_medal; test eax,eax; jne lv_scan_open",
         f"mov [ebp+esi*4+{m('km_lvbest')}],0; mov eax,{LV_LOCKED}; jmp lv_scan_store",
         f"lv_scan_open:; mov eax,[ebp+esi*4+{m('km_lvsav')}]; test eax,eax; je lv_scan_have; mov ecx,[ebp+esi*4+{m('km_lvbest')}]; test ecx,ecx; je lv_scan_take; cmp eax,ecx; jae lv_scan_have",
         f"lv_scan_take:; mov [ebp+esi*4+{m('km_lvbest')}],eax; mov eax,esi; cmp [ebp+{m('km_lvlist')}],0; je lv_scan_id; xor edx,edx; mov ecx,{CH_N_OFFERS}; div ecx",
         f"lv_scan_id:; call lv_id; mov [ebp+{m(CH_LEVEL)}],eax; push [ebp+{m(CH_PRESET)}]; push [ebp+{m(CH_SEED0)}]; lea eax,[ebp+{m('ch_chal_fmt')}]; push eax; lea eax,[esp+12]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    near(a, f"add esp,16; mov ecx,esp; movzx edx,byte [ebp+esi+{m('km_lvsav', 4 * LV_KEYS)}]; mov eax,[ebp+esi*4+{m('km_lvbest')}]; call lv_put",
         f"lv_scan_have:; mov eax,[ebp+esi*4+{m('km_lvbest')}]; call lv_medal", f"lv_scan_store:; mov byte [ebp+esi+{m('km_lvmed')}],al; inc esi; cmp esi,[ebp+{m('km_lvn')}]; jb lv_scan_medal",
         # how many
         *(f"mov [ebp+{m('km_lvcnt', 4 * k)}],0" for k in range(4)), f"mov [ebp+{m('km_lvnext')}],-1; xor esi,esi",
         f"lv_scan_count:; cmp [ebp+{m('km_lvlist')}],0; jne lv_scan_count_month; movzx eax,byte [ebp+esi+{m('km_lvmed')}]; jmp lv_scan_count_has",
         f"lv_scan_count_month:; lea edx,[esi+esi*2]; movzx eax,byte [ebp+edx+{m('km_lvmed')}]",
         *(f"movzx ecx,byte [ebp+edx+{m('km_lvmed', k)}]; cmp ecx,eax; jbe lv_scan_count_{k}; mov eax,ecx; lv_scan_count_{k}:" for k in range(1, CH_N_OFFERS)),
         f"lv_scan_count_has:; test eax,3; je lv_scan_count_none; inc [ebp+{m('km_lvcnt')}]; inc [ebp+eax*4+{m('km_lvcnt')}]; jmp lv_scan_count_next",
         f"lv_scan_count_none:; cmp [ebp+{m('km_lvnext')}],0; jge lv_scan_count_next; mov [ebp+{m('km_lvnext')}],esi",
         f"lv_scan_count_next:; inc esi; call lv_count; cmp esi,eax; jb lv_scan_count; cmp [ebp+{m('km_lvnext')}],0; jge lv_scan_back; mov [ebp+{m('km_lvnext')}],0",
         "lv_scan_back:", *(f"mov eax,[esp+{0x40 + 4 * n}]; mov [ebp+{m(k)}],eax" for n, k in enumerate(keep)),
         f"mov eax,[ebp+{m(CH_SEED0)}]; call ch_draw; add esp,{0x40 + 4 * len(keep)}; popad; ret")
