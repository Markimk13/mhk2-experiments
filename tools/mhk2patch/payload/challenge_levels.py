"""The tab "Level" of the challenges, its data: the 48 fixed levels, the 24 levels of the month and those of the month before (lv_key), their best times
in a file of their own (lv_match, lv_find, lv_put), which of them are open and which medal each one has (lv_scan), the one
selected (lv_load). The page is in challenge_level_page.

A level is a random challenge with a seed and a preset, also one of a month (lv_preset). CH_LEVEL, its id, says which one is
drawn (0: none, a challenge of another tab). For any use elsewhere: lv_all (one of all LV_ALL: its id), lv_of (an id: seed and preset),
lv_name (an id: its name); in Python challenge_level_id, challenge_level_of and texts.level_name.

The file STR_LV_FILE has the entries of the saved challenges (CHL_FIELDS) with the day LV_MONTH_BIT | month (0: a level) and, in place of the
track, the number of the phantom file. Even and odd months have their own LV_MONTHLY x 3 numbers, of which every third is used. A new time of a month writes over the entry
with its number, which is that month's own or that of one at least two months away. So the times of this month and of the one
before stay, and entries and phantoms stop at 2 x LV_MONTHLY x 3.
"""
import re

from ..asm import _le as le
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
    # The month of the list shown: km_lvmonth. Keeps every register.
    near(a, f"lv_month:; pushad; call lv_now; cmp [ebp+{m('km_lvlist')}],2; jne lv_month_this; dec eax", f"lv_month_this:; mov [ebp+{m('km_lvmonth')}],eax; popad; ret")

    # The list that the page shows: eax = its length. Keeps the others.
    near(a, f"lv_total:; mov eax,{LV_LEVELS}; cmp [ebp+{m('km_lvlist')}],0; je lv_total_out; mov eax,{LV_MONTHLY}", "lv_total_out:; ret")
    # eax = a place in that list: eax = its seed, edx = its preset. Clobbers ecx.
    ins(a, "lv_key:; call lv_id")
    # The same for eax = an id (challenge_level_of): of a level, or of a month's one (challenge_month_seed, lv_preset).
    near(a, f"lv_of:; cmp eax,{1 << LV_MONTH_ID}; jae lv_of_month; mov eax,[ebp+eax*4+{m('lv_levels', -4)}]; mov edx,eax; shr edx,{LV_KEY_SHIFT}; and eax,{(1 << LV_KEY_SHIFT) - 1}; ret",
         f"lv_of_month:; movzx ecx,al; dec ecx; push ecx; shr eax,{LV_MONTH_ID}; push eax; shl eax,5; add eax,ecx; mov ecx,{CH_DAY_MUL}; mul ecx; mov ecx,{CH_TRACK_SEEDS}; div ecx",
         f"mov eax,[esp+4]; and eax,7; inc eax; imul eax,eax,{CH_TRACK_SEEDS}; add edx,eax; pop eax; pop ecx; push edx; call lv_preset; mov edx,eax; pop eax; ret")
    emit_month_preset(a)
    # eax = a place in the list: its id, CH_LEVEL for it. Clobbers ecx.
    near(a, f"lv_id:; inc eax; cmp [ebp+{m('km_lvlist')}],0; je lv_id_out; mov ecx,[ebp+{m('km_lvmonth')}]; shl ecx,{LV_MONTH_ID}; or eax,ecx", "lv_id_out:; ret")
    # eax = 0..LV_ALL - 1, one of all: the levels, then this month's, then those of the month before: eax = its id (challenge_level_id).
    # Clobbers ecx, edx.
    near(a, f"lv_all:; cmp eax,{LV_LEVELS}; jae lv_all_month; inc eax; ret", f"lv_all_month:; push eax; call lv_now; pop ecx; sub ecx,{LV_LEVELS}; cmp ecx,{LV_MONTHLY}; jb lv_all_this; dec eax; sub ecx,{LV_MONTHLY}",
         f"lv_all_this:; shl eax,{LV_MONTH_ID}; lea eax,[eax+ecx+1]; ret")
    # eax = the number of a level in its list (from 1): eax = its group, ecx = the track in it, both from 1: "2.3" (challenge_level_number). Keeps the others.
    ins(a, f"lv_nums:; dec eax; mov ecx,eax; and ecx,{CHL_ROWS - 1}; inc ecx; shr eax,{CHL_ROWS.bit_length() - 1}; inc eax; ret")
    # eax = an id: eax -> its name, "Level 1.7" or "Monat 12/2026, Level 1.7" (km_lvname). Clobbers ecx, edx.
    near(a, f"lv_name:; cmp eax,{1 << LV_MONTH_ID}; jae lv_name_month; call lv_nums; push ecx; push eax; push {TXT_LV_NAME}; lea eax,[ebp+{m('km_lvname')}]; push eax; call tune_printf; add esp,16; jmp lv_name_out",
         f"lv_name_month:; mov edx,eax; movzx eax,al; call lv_nums; push ecx; push eax; mov eax,edx; shr eax,{LV_MONTH_ID}; xor edx,edx; mov ecx,12; div ecx; inc edx; push eax; push edx; push {TXT_LV_NAME_MONTH}; lea eax,[ebp+{m('km_lvname')}]; push eax; call tune_printf; add esp,24",
         f"lv_name_out:; lea eax,[ebp+{m('km_lvname')}]; ret")
    # What the random challenge drawn is called: eax -> the name of the level (its own, CH_LEVEL, or the level with the same seed
    # and preset, lv_which), of the saved one, or both; 0 without any. In km_lvname. Clobbers ecx, edx.
    near(a, f"ch_names:; mov eax,[ebp+{m(CH_LEVEL)}]; test eax,eax; jne ch_names_level; call lv_which; test eax,eax; jne ch_names_level",
         f"mov eax,[ebp+{m(CH_SAVED)}]; inc eax; je ch_names_out; push eax; push {TXT_CHL_NAME}; lea eax,[ebp+{m('km_lvname')}]; jmp ch_names_print",
         f"ch_names_level:; call lv_name; cmp [ebp+{m(CH_SAVED)}],0; jl ch_names_out", "ch_names_end:; cmp byte [eax],0; je ch_names_also; inc eax; jmp ch_names_end",
         f"ch_names_also:; mov ecx,[ebp+{m(CH_SAVED)}]; inc ecx; push ecx; push {TXT_CHL_NAME_ALSO}", f"ch_names_print:; push eax; call tune_printf; add esp,12; lea eax,[ebp+{m('km_lvname')}]", "ch_names_out:; ret")
    # eax = the id of the level with the seed and the preset drawn; 0: none, or one that is still locked (km_lvopen). Clobbers ecx, edx.
    near(a, "lv_which:; push esi; xor esi,esi", f"lv_which_next:; mov eax,esi; call lv_all; push eax; call lv_of; cmp eax,[ebp+{m(CH_SEED0)}]; jne lv_which_skip",
         f"cmp edx,[ebp+{m(CH_PRESET)}]; jne lv_which_skip; mov eax,[esp]; cmp eax,{1 << LV_MONTH_ID}; jae lv_which_found; call lv_is_open; jb lv_which_found", f"lv_which_skip:; pop eax; inc esi; cmp esi,{LV_ALL}; jb lv_which_next; xor eax,eax; pop esi; ret", "lv_which_found:; pop eax; pop esi; ret")
    # eax = the id of a level: "below" when it was open at the last look (lv_scan). The challenges begin with the tab Level, so there was one. Clobbers eax.
    ins(a, "lv_is_open:; dec eax")
    a.raw("0F A3 85 " + le(tdisp(a, "km_lvopen")), "bt          dword ptr [ebp+%08Xh],eax" % tdisp(a, "km_lvopen"))
    ins(a, "ret")
    emit_known(a)
    # eax = km_lvsel of the list shown
    near(a, f"lv_cur:; mov eax,[ebp+{m('km_lvlist')}]; mov eax,[ebp+eax*4+{m('km_lvsel')}]; ret")

    # Draws the one selected, with its best time. A locked level has none, whatever the other lists know. ebx = GameParameters, ebp =
    # tune_T. Keeps every register.
    near(a, f"lv_load:; pushad; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; call ch_arm; call lv_cur; mov esi,eax; call lv_id; mov [ebp+{m(CH_LEVEL)}],eax",
         f"xor ecx,ecx; test byte [ebp+esi+{m('km_lvmed')}],{LV_LOCKED}; je lv_load_open; inc ecx", f"lv_load_open:; mov [ebp+{m('km_lvlock')}],ecx",
         f"mov eax,esi; call lv_key; mov [ebp+{m(CH_PRESET)}],edx; call ch_draw; call chl_find; popad; ret")
    # Selects place eax of the list and draws it; its group is shown. Keeps every register.
    near(a, f"lv_goto:; pushad; mov ecx,[ebp+{m('km_lvlist')}]; mov [ebp+ecx*4+{m('km_lvsel')}],eax; and eax,{-CHL_ROWS}; mov [ebp+ecx*4+{m('km_lvtop')}],eax; call lv_load; popad; ret")

    # The tab opens: the month, the medals, and the list on the next one to do. Keeps every register.
    ins(a, f"lv_enter:; pushad; call lv_off; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; call ch_arm; call lv_month; cmp [ebp+{m('km_lvlist')}],0; je lv_enter_scan; mov eax,{TOUR_CH_MONTHS}; call tour_seen", f"lv_enter_scan:; call lv_scan; mov eax,[ebp+{m('km_lvnext')}]; call lv_goto; popad; ret")

    # Back from the race of a level: its medals anew, the same level selected. When the
    # month ended meanwhile, the list of its race is the one of the month before now, with the same place. A list that is gone leads to this
    # month's first level, and no race of the next one starts (km_chnext). Keeps every register.
    near(a, f"lv_return:; pushad; mov edx,[ebp+{m('km_lvlist')}]; test edx,edx; je lv_return_level; push edx; call lv_now; pop edx; sub eax,[ebp+{m('km_lvmonth')}]; cmp eax,1; ja lv_return_gone",
         *(f"mov ecx,[ebp+edx*4+{m(k)}]; mov [ebp+eax*4+{m(k, 4)}],ecx" for k in ("km_lvsel", "km_lvtop")),
         f"inc eax; mov [ebp+{m('km_lvlist')}],eax; call lv_month; call lv_scan; jmp lv_return_out",
         f"lv_return_gone:; mov [ebp+{m('km_lvlist')}],1; mov [ebp+{m('km_chnext')}],0; call lv_month; call lv_scan; xor eax,eax; jmp lv_return_go",
         "lv_return_level:; call lv_scan; jmp lv_return_out", "lv_return_go:; call lv_goto", "lv_return_out:; popad; ret")


def emit_month_preset(a):
    """lv_preset: the preset of a level of a month (challenge_month_presets)."""
    # eax = a month, ecx = the place 0..LV_MONTHLY - 1: eax = the preset. Clobbers ecx, edx.
    #   frame: +0 the presets so far, +18h the tries left, +1Ch the month, +20h the place asked for; esi the place, edi the presets that were there, ebx the place in CH_DAY_PRESETS
    LEFT, MONTH, ASKED = 0x18, 0x1C, 0x20
    n = len(CH_DAY_PRESETS)
    assert LV_MONTHLY == LEFT
    near(a, f"lv_preset:; lea edx,[eax-{LV_MONTH_FIRST}]; cmp edx,{len(LV_MONTH_SET)}; jae lv_preset_draw; imul edx,edx,{LV_MONTHLY}; add edx,ecx; movzx eax,byte [ebp+edx+{at(a, 'lv_months')}]; ret",
         f"lv_preset_draw:; push esi; push edi; push ebx; sub esp,0x24; mov [esp+{MONTH}],eax; mov [esp+{ASKED}],ecx; xor esi,esi; xor edi,edi",
         f"lv_preset_level:; mov eax,[esp+{MONTH}]; shl eax,5; or eax,esi; or eax,{LV_PRESET_KEY}; call ch_mix; xor edx,edx; mov ecx,{n}; div ecx; mov ebx,edx", f"lv_preset_all:; mov [esp+{LEFT}],{n}",
         f"lv_preset_try:; movzx eax,byte [ebp+ebx+{at(a, 'ch_day_presets')}]; mov ecx,esi; and ecx,7; mov edx,[ebp+ecx*4+{at(a, 'ch_preset_out')}]; or edx,edi")
    a.raw("0F A3 C2", "bt          edx,eax")
    near(a, "jb lv_preset_next", *(f"cmp esi,{k}; jb lv_preset_take; cmp al,byte [esp+esi-{k}]; je lv_preset_next" for k in (1, 8, 16)), "lv_preset_take:; mov byte [esp+esi],al")
    a.raw("0F AB C7", "bts         edi,eax")
    near(a, f"cmp esi,[esp+{ASKED}]; je lv_preset_out; inc esi; jmp lv_preset_level", f"lv_preset_next:; inc ebx; cmp ebx,{n}; jb lv_preset_left; xor ebx,ebx", f"lv_preset_left:; dec [esp+{LEFT}]; jne lv_preset_try; xor edi,edi; jmp lv_preset_all",
         "lv_preset_out:; add esp,0x24; pop ebx; pop edi; pop esi; ret")


def emit_known(a):
    """What the lists know of a seed on Zufall (user, 2026-12-27): seed_known, and the line in place of "Noch keine Zeit"."""
    m = lambda name, off=0: at(a, name, off)
    best, preset = f"[ebp+{m(CH_BEST)}]", f"[ebp+{m(CH_PRESET)}]"
    kn_preset, kn_time = f"[ebp+{m('km_kn')}]", f"[ebp+{m('km_kn', 4)}]"
    # km_kn: with which other preset a list knows the seed of the random challenge drawn: the one with the fastest time, else the first one
    # that is there without a time (its time is 0); -1: none. The saved ones, the levels that are open, both months. Clobbers eax, ecx, edx and what
    # chl_find sets.
    #   frame: +0 an entry
    near(a, f"seed_known:; push esi; push edi; push ebx; push {preset}; sub esp,{CHL_ENTRY}; mov {kn_preset},-1; mov {kn_time},0",
         "call chl_open; mov esi,eax; cmp eax,-1; je seed_known_levels; call chl_count; mov edi,eax; xor ebx,ebx",
         f"seed_known_saved:; cmp ebx,edi; jae seed_known_close; mov eax,esi; mov ecx,ebx; call chl_seek; mov eax,esi; mov edx,esp; call chl_read; inc ebx; cmp [esp],0; jne seed_known_saved; mov eax,[esp+4]; cmp eax,[ebp+{m(CH_SEED0)}]; jne seed_known_saved",
         "movzx eax,byte [esp+0x1E]; dec eax; call seed_known_try; jmp seed_known_saved", "seed_known_close:; mov eax,esi; call chl_close",
         f"seed_known_levels:; xor esi,esi", f"seed_known_level:; mov eax,esi; call lv_all; mov edi,eax; call lv_of; cmp eax,[ebp+{m(CH_SEED0)}]; jne seed_known_next; cmp edi,{1 << LV_MONTH_ID}; jae seed_known_open",
         "mov eax,edi; call lv_is_open; jae seed_known_next", "seed_known_open:; mov eax,edx; call seed_known_try",
         f"seed_known_next:; inc esi; cmp esi,{LV_ALL}; jb seed_known_level; add esp,{CHL_ENTRY}; pop eax; mov {preset},eax; pop ebx; pop edi; pop esi; ret")
    #   its question: the preset eax. ebx, esi, edi stay. (chl_find reads GameParameters through ebx)
    near(a, "seed_known_try:; call ch_known; jae seed_known_try_out; push ebx; push eax")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"mov {preset},eax; call chl_find; pop ecx; pop ebx; mov eax,{best}; test eax,eax; je seed_known_try_none; mov edx,{kn_time}; test edx,edx; je seed_known_try_take; cmp eax,edx; jae seed_known_try_out",
         f"seed_known_try_take:; mov {kn_time},eax; mov {kn_preset},ecx; ret", f"seed_known_try_none:; cmp {kn_preset},-1; jne seed_known_try_out; mov {kn_preset},ecx", "seed_known_try_out:; ret")

    # The line of the best time of a random challenge (from ch_best_line; esi = menu, ebx = GameParameters): "Level 12, Gespeichert 4: 00:18:66" when a
    # list knows it; without a time what a list knows of its seed with another preset, "Level 12, Bremsversagen: 00:18:66". Else as before
    # (ch_best_plain). The challenge drawn is the same behind it. Clobbers eax, ecx, edx, edi.
    #   frame: +0 the time's string, +20h, +24h its tags, +28h the preset drawn, +30h a preset's name, +60h the whole name, +100h the text
    TAG, OWN, PRESET, NAME, TEXT, FRAME = 0x20, 0x28, 0x30, 0x60, 0x100, 0x280
    redraw = f"mov {preset},eax; mov eax,[ebp+{m(CH_SEED0)}]; call ch_draw; call chl_find"
    near(a, f"known_line:; sub esp,{FRAME}; mov eax,{preset}; mov [esp+{OWN}],eax; cmp {best},0; jne known_line_name; call seed_known; cmp {kn_preset},-1; jne known_line_have; call chl_find; jmp known_line_name",
         # with a time, or the challenge itself is in no list: the other preset
         f"known_line_have:; call chl_find; cmp {kn_time},0; jne known_line_other; call ch_names; test eax,eax; jne known_line_name", f"known_line_other:; mov eax,{kn_preset}; {redraw}",
         f"known_line_name:; call ch_names; test eax,eax; je known_line_plain; push eax; push {TXT_CH_KNOWN_PRESET + 1}; lea eax,[esp+{NAME + 8}]; push eax; call tune_printf; add esp,12",
         f"mov eax,{preset}; cmp eax,[esp+{OWN}]; je known_line_time; lea edx,[esp+{PRESET}]; call ch_preset_name; lea eax,[esp+{PRESET}]; push eax; lea eax,[ebp+{m('km_lvname')}]; push eax; push {TXT_CH_KNOWN_PRESET}; lea eax,[esp+{NAME + 12}]; push eax; call tune_printf; add esp,16",
         f"known_line_time:; cmp {best},0; je known_line_none; lea eax,[ebp+{m(CH_BEST)}]; call ch_tags; mov [esp+{TAG}],eax; mov [esp+{TAG + 4}],edx; push {best}; lea eax,[esp+4]; push eax")
    a.call(TIME_TEXT)
    ins(a, "mov ecx,eax")
    a.call(STR_CSTR)
    ins(a, f"push [esp+{TAG + 4}]; push eax; push [esp+{TAG + 8}]; lea eax,[esp+{NAME + 12}]; push eax; push {TXT_CH_KNOWN}; lea eax,[esp+{TEXT + 20}]; push eax; call tune_printf; add esp,24; mov ecx,esp")
    a.call(STR_DTOR)
    near(a, "jmp known_line_add", f"known_line_none:; lea eax,[esp+{NAME}]; push eax; push {TXT_CH_KNOWN_NONE}; lea eax,[esp+{TEXT + 8}]; push eax; call tune_printf; add esp,12",
         f"known_line_add:; push {CH_Y_BEST}; lea eax,[esp+{TEXT + 4}]; push eax; mov ecx,esi")
    a.call(ADD_LABEL)
    near(a, f"mov eax,[esp+{OWN}]; cmp eax,{preset}; je known_line_out; {redraw}", f"known_line_out:; add esp,{FRAME}; ret", f"known_line_plain:; add esp,{FRAME}; jmp ch_best_plain")


def emit_level_file(a):
    m = lambda name, off=0: at(a, name, off)
    # eax = a handle of the file (made when missing) or -1, as chl_open. Clobbers ecx, edx.
    ins(a, f"lv_open:; push 0; push 0x80; push 4; push 0; push 3; push 0xC0000000; lea eax,[ebp+{m('lv_file')}]; push eax")
    t_call_import(a, IMP_CREATEFILE)
    ins(a, "ret")

    # km_lvwant = the day of the entry that the challenge drawn has: 0 a level, the month's tag, LV_ANY for one of another tab (it finds
    # a level, of this month or of the one before too, with the same seed and preset). km_lvmine = the number of its phantom file
    # (challenge_month_slot; 0 without a month). Clobbers eax, ecx, edx.
    near(a, f"lv_want:; call lv_now; mov [ebp+{m('km_lvmine')}],0; mov eax,[ebp+{m(CH_LEVEL)}]; test eax,eax; jne lv_want_mine; mov eax,{LV_ANY}; jmp lv_want_out",
         f"lv_want_mine:; shr eax,{LV_MONTH_ID}; je lv_want_out; push eax; and eax,1; imul eax,eax,{LV_MONTHLY}; movzx ecx,byte [ebp+{m(CH_LEVEL)}]; lea eax,[eax+ecx-1]; lea eax,[eax+eax*2]",
         f"mov [ebp+{m('km_lvmine')}],eax; pop eax; or eax,{LV_MONTH_BIT}", f"lv_want_out:; mov [ebp+{m('km_lvwant')}],eax; ret")

    # eax = the handle: eax = the entry of the challenge drawn (it is in km_lvent) or -1, edx = the entry to write over when it is -1:
    # the one with the number of its phantom file, or -1 (challenge_month_entry). Clobbers ecx.
    near(a, f"lv_match:; push esi; push edi; push ebx; push -1; mov esi,eax; call chl_count; mov edi,eax; mov eax,esi; xor ecx,ecx; call chl_seek; xor ebx,ebx",
         f"lv_match_next:; cmp ebx,edi; jae lv_match_none; mov eax,esi; lea edx,[ebp+{m('km_lvent')}]; call chl_read",
         f"mov ecx,[ebp+{entry(a, 'day')}]; mov eax,[ebp+{m('km_lvwant')}]; cmp ecx,eax; je lv_match_key; cmp eax,{LV_ANY}; je lv_match_any",
         f"lv_match_slot:; cmp [ebp+{m('km_lvwant')}],0; jge lv_match_skip; cmp [ebp+{entry(a, 'day')}],0; jge lv_match_skip; mov ecx,[ebp+{entry(a, 'track')}]; cmp ecx,[ebp+{m('km_lvmine')}]; jne lv_match_skip; mov [esp],ebx; jmp lv_match_skip",
         f"lv_match_any:; test ecx,ecx; je lv_match_key; mov eax,[ebp+{m('km_lvnow')}]; sub eax,ecx; cmp eax,1; ja lv_match_skip",
         f"lv_match_key:; mov eax,[ebp+{entry(a, 'seed')}]; cmp eax,[ebp+{m(CH_SEED0)}]; jne lv_match_slot",
         f"call chl_key; xor eax,[ebp+{entry(a, 'char')}]; cmp eax,256; jae lv_match_slot; mov eax,ebx; jmp lv_match_out",
         "lv_match_skip:; inc ebx; jmp lv_match_next", "lv_match_none:; mov eax,-1", "lv_match_out:; pop edx; pop ebx; pop edi; pop esi; ret")

    # After chl_find: the best time that the challenge drawn has as a level, also of this month or of the one before, when it is faster than the one of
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
         f"lv_phantom_month:; mov eax,[ebp+{m('km_lvslot')}]; xor edx,edx; mov ecx,{LV_MONTH_FILES}; div ecx; inc eax; inc edx; lea ecx,[ebp+{m('lv_fmt_month')}]; ret")

    # A new best time of the challenge drawn: eax = the time (its bits), edx = who drove it, ecx -> the name of the run's phantom file. A
    # level (CH_LEVEL) gets its entry; a challenge of another tab only changes one that is there, so
    # no level gets a medal before it is open. Keeps every register.
    #   pushad's frame: +14h edx, +18h ecx, +1Ch eax
    near(a, f"lv_put:; pushad; mov [ebp+{m('km_drlost')}],0; call lv_want; call lv_open; cmp eax,-1; je lv_put_out; mov esi,eax; call lv_match; mov edi,eax; test edi,edi; jns lv_put_have",
         f"cmp [ebp+{m('km_lvwant')}],{LV_ANY}; je lv_put_close; mov edi,edx; test edi,edi; jns lv_put_over; mov eax,esi; call chl_count; mov edi,eax; jmp lv_put_new",
         # (one of an earlier month goes: its seed and key for dr_drop)
         f"lv_put_over:; mov eax,esi; mov ecx,edi; call chl_seek; mov eax,esi; lea edx,[ebp+{m('km_lvent')}]; call chl_read; mov eax,[ebp+{entry(a, 'seed')}]; mov [ebp+{m('km_drlost')}],eax; mov eax,[ebp+{entry(a, 'char')}]; mov [ebp+{m('km_drlost', 4)}],eax",
         f"lv_put_new:; mov eax,[ebp+{m('km_lvwant')}]; mov [ebp+{entry(a, 'day')}],eax; mov eax,[ebp+{m(CH_SEED0)}]; mov [ebp+{entry(a, 'seed')}],eax",
         f"mov eax,[ebp+{m('km_lvmine')}]; mov [ebp+{entry(a, 'track')}],eax", *(f"mov [ebp+{entry(a, f)}],0" for f in ("metres", "start", "pick")),
         f"lv_put_have:; mov eax,[esp+28]; mov [ebp+{entry(a, 'best')}],eax; call chl_key; or eax,[esp+20]; mov [ebp+{entry(a, 'char')}],eax",
         f"mov eax,esi; mov ecx,edi; call chl_seek; mov eax,esi; lea edx,[ebp+{m('km_lvent')}]; call chl_write; mov eax,esi; call chl_close; call lv_source",
         f"mov esi,[ebp+{m('km_drlost')}]; test esi,esi; je lv_put_file; mov edi,[ebp+{m('km_drlost', 4)}]; call dr_drop",
         "lv_put_file:; sub esp,64; call lv_phantom; push edx; push eax; push ecx; lea eax,[esp+12]; push eax")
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
         f"mov eax,[ebp+{entry(a, 'seed')}]; call seed_ver; cmp byte [ebp+{at(a, 'km_lvent', 29)}],al; jne lv_times_next",
         f"mov ebx,[ebp+{entry(a, 'best')}]; test ebx,ebx; je lv_times_next; movzx eax,byte [ebp+{at(a, 'km_lvent', 30)}]; dec eax; shl eax,{LV_KEY_SHIFT}; or eax,[ebp+{entry(a, 'seed')}]; xor ecx,ecx",
         f"lv_times_key:; cmp eax,[ebp+ecx*4+{m('km_lvkey')}]; je lv_times_found; inc ecx; cmp ecx,[ebp+{m('km_lvn')}]; jb lv_times_key; jmp lv_times_next",
         "lv_times_found:; mov edx,[edi+ecx*4]; test edx,edx; je lv_times_take; cmp ebx,edx; jae lv_times_next",
         f"lv_times_take:; mov [edi+ecx*4],ebx; mov al,byte [ebp+{at(a, 'km_lvent', 28)}]; mov byte [edi+ecx+{4 * LV_KEYS}],al; jmp lv_times_next",
         "lv_times_end:; pop eax; mov eax,esi; call chl_close", "lv_times_out:; pop ebx; pop esi; ret")

    # eax = a time (its bits; 0 none): eax = the medal it has in the challenge drawn: 3 gold, 2 silver, 1 bronze, 0 none. Clobbers ecx.
    near(a, f"lv_medal:; mov ecx,eax; xor eax,eax; test ecx,ecx; je lv_medal_out; cmp ecx,[ebp+{m(CH_MEDALS, 8)}]; ja lv_medal_out; inc eax",
         f"cmp ecx,[ebp+{m(CH_MEDALS, 4)}]; ja lv_medal_out; inc eax; cmp ecx,[ebp+{m(CH_MEDALS)}]; ja lv_medal_out; inc eax", "lv_medal_out:; ret")

    # The whole list: km_lvbest and km_lvmed per place, LV_LOCKED for a level that is not open: it is open
    # when it is the first, when it has a medal, when the one before has one, or with "Alles freigeschaltet". A faster time of the
    # same challenge under Gespeicherte counts for an open one: it goes into the file with its phantom, so it stays when that
    # entry is deleted. The levels of a month are locked until TOUR_CH_MONTHS is open, but for those with a medal. km_lvcnt: how many medals, then bronze, silver, gold. km_lvnext:
    # the first open one without a medal (0 when all have one). The settings must be armed (ch_arm). ebx = GameParameters,
    # ebp = tune_T. The challenge drawn is the same behind it. Keeps every register.
    #   frame: +0 the name of a phantom file (40h), +40h what the challenge drawn had
    keep = (CH_SEED0, CH_PRESET, CH_LEVEL, "km_lvsrc", "km_lvslot")
    near(a, f"lv_scan:; pushad; sub esp,{0x40 + 4 * len(keep)}", *(f"mov eax,[ebp+{m(k)}]; mov [esp+{0x40 + 4 * n}],eax" for n, k in enumerate(keep)),
         # the keys: seed | preset << LV_KEY_SHIFT
         f"xor esi,esi", f"lv_scan_key:; mov eax,esi; call lv_key; shl edx,{LV_KEY_SHIFT}; or eax,edx; mov [ebp+esi*4+{m('km_lvkey')}],eax; inc esi; call lv_total; cmp esi,eax; jb lv_scan_key; mov [ebp+{m('km_lvn')}],eax",
         # the times of both files
         f"xor eax,eax; mov ecx,{(KM_SIZE['km_lvbest'] + KM_SIZE['km_lvsav']) // 4}; lea edi,[ebp+{m('km_lvbest')}]; rep stosd",
         f"cmp [ebp+{m('km_lvlist')}],0; je lv_scan_tag; mov eax,[ebp+{m('km_lvmonth')}]; or eax,{LV_MONTH_BIT}", f"lv_scan_tag:; mov [ebp+{m('km_lvwant')}],eax",
         f"call lv_open; lea edi,[ebp+{m('km_lvbest')}]; call lv_times; mov [ebp+{m('km_lvwant')}],0; call chl_open; lea edi,[ebp+{m('km_lvsav')}]; call lv_times",
         # the medals, one after the other
         *(f"mov [ebp+{m('km_lvcnt', 4 * k)}],0" for k in range(4)), f"xor esi,esi", f"lv_scan_medal:; mov eax,[ebp+esi*4+{m('km_lvkey')}]; mov ecx,eax; shr ecx,{LV_KEY_SHIFT}; mov [ebp+{m(CH_PRESET)}],ecx; and eax,{(1 << LV_KEY_SHIFT) - 1}; call ch_draw",
         f"cmp [ebp+{m('km_lvlist')}],0; jne lv_scan_month; test esi,esi; je lv_scan_open; test byte [ebp+esi+{m('km_lvmed', -1)}],3; jne lv_scan_open",
         f"cmp [ebx+{UNLOCK_MARK}],{UNLOCK_MAGIC}; je lv_scan_open; jmp lv_scan_own", f"lv_scan_month:; push {TOUR_CH_MONTHS}; call tour_open; jae lv_scan_open",
         f"lv_scan_own:; mov eax,[ebp+esi*4+{m('km_lvbest')}]; call lv_medal; test eax,eax; jne lv_scan_open",
         f"mov [ebp+esi*4+{m('km_lvbest')}],0; mov eax,{LV_LOCKED}; jmp lv_scan_store",
         f"lv_scan_open:; mov eax,[ebp+esi*4+{m('km_lvsav')}]; test eax,eax; je lv_scan_have; mov ecx,[ebp+esi*4+{m('km_lvbest')}]; test ecx,ecx; je lv_scan_take; cmp eax,ecx; jae lv_scan_have",
         f"lv_scan_take:; mov [ebp+esi*4+{m('km_lvbest')}],eax; mov eax,esi; call lv_id; mov [ebp+{m(CH_LEVEL)}],eax; push [ebp+{m(CH_PRESET)}]; push [ebp+{m(CH_SEED0)}]; lea eax,[ebp+{m('ch_chal_fmt')}]; push eax; lea eax,[esp+12]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    near(a, f"add esp,16; mov ecx,esp; movzx edx,byte [ebp+esi+{m('km_lvsav', 4 * LV_KEYS)}]; mov eax,[ebp+esi*4+{m('km_lvbest')}]; call lv_put",
         f"lv_scan_have:; mov eax,[ebp+esi*4+{m('km_lvbest')}]; call lv_medal", f"lv_scan_store:; mov byte [ebp+esi+{m('km_lvmed')}],al; test eax,3; je lv_scan_nomedal; inc [ebp+{m('km_lvcnt')}]; inc [ebp+eax*4+{m('km_lvcnt')}]", f"lv_scan_nomedal:; cmp [ebp+{m('km_lvlist')}],0; jne lv_scan_medal_next")
    # (which ones are open, for the other tabs)
    for op, code in (("btr", "B3"), ("bts", "AB")):
        a.raw("0F %s B5 " % code + le(tdisp(a, "km_lvopen")), "%-11s dword ptr [ebp+%08Xh],esi" % (op, tdisp(a, "km_lvopen")))
        if op == "btr":
            near(a, f"cmp eax,{LV_LOCKED}; je lv_scan_medal_next")
    near(a, f"lv_scan_medal_next:; inc esi; cmp esi,[ebp+{m('km_lvn')}]; jb lv_scan_medal",
         # the next one to do
         "xor esi,esi",
         f"lv_scan_todo:; test byte [ebp+esi+{m('km_lvmed')}],3; je lv_scan_found; inc esi; cmp esi,[ebp+{m('km_lvn')}]; jb lv_scan_todo; xor esi,esi", f"lv_scan_found:; mov [ebp+{m('km_lvnext')}],esi",
         "lv_scan_back:", *(f"mov eax,[esp+{0x40 + 4 * n}]; mov [ebp+{m(k)}],eax" for n, k in enumerate(keep)),
         f"mov eax,[ebp+{m(CH_SEED0)}]; call ch_draw; add esp,{0x40 + 4 * len(keep)}; popad; ret")
