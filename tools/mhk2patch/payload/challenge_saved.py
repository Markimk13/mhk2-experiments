"""The list of the saved challenges as the player sees it (1.14, user 2026-12-27): one place per seed, with whichever preset.

The file keeps one record per seed and preset (CHL_FIELDS), each with its best time and phantom, so files of earlier builds need no conversion. sv_read
reads it and gives each record its place in the list: the random ones of one seed share the place of the oldest of them, each daily one has its own.

A row shows the preset that the seed was driven best with (user, 2026-12-28): gold, silver, bronze, a time without a medal, else the one it was saved with; the
row selected the one chosen there (sv_shown). The picker has the driven ones first, in this order (sv_mixes, challenge_saved_order in model.py).
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins

F = {name: 4 * k for k, name in enumerate(CHL_FIELDS)}
VER, PRE = F["char"] + 1, F["char"] + 2


def emit_saved(a):
    m = lambda name, off=0: at(a, name, off)
    n, places, buf, cap = (f"[ebp+{m(name)}]" for name in ("km_svn", "km_svp", "km_svbuf", "km_svcap"))
    # The file into memory: km_svbuf the records, behind the room for km_svcap of them the place of each, then the level file (sv_levels); km_svn records, km_svp places.
    # The memory only grows (twice as much) and stays. eax = km_svn. Clobbers ecx, edx.
    near(a, f"sv_read:; push ebx; push esi; push edi; mov {n},0; mov {places},0; call chl_open; cmp eax,-1; je sv_read_out; mov ebx,eax; call chl_count; mov edi,eax",
         f"cmp edi,{cap}; jbe sv_read_room; mov eax,{cap}; test eax,eax; jne sv_read_grow; mov eax,{SV_ROOM // 2}", f"sv_read_grow:; add eax,eax; cmp eax,edi; jb sv_read_grow; mov {cap},eax; lea eax,[eax+eax*8]; shl eax,2; add eax,{CHL_ENTRY * LV_FILE_MAX}; push eax")
    a.call(OP_NEW)
    near(a, f"pop ecx; mov {buf},eax", f"sv_read_room:; test edi,edi; je sv_read_close; mov eax,ebx; xor ecx,ecx; call chl_seek; push 0; mov ecx,esp; push 0; push ecx; mov eax,edi; shl eax,5; push eax; push {buf}; push ebx")
    t_call_import(a, IMP_READFILE)
    near(a, f"pop eax; shr eax,5; mov {n},eax", "sv_read_close:; mov eax,ebx; call chl_close; xor ebx,ebx",
         # record ebx at esi; an earlier one (ecx at edx) with the same seed and draw version?
         f"sv_read_one:; cmp ebx,{n}; jae sv_read_out; mov esi,ebx; shl esi,5; add esi,{buf}; mov edx,esi; call chl_fix; cmp [esi],0; jne sv_read_new; mov edx,{buf}; xor ecx,ecx",
         f"sv_read_same:; cmp ecx,ebx; jae sv_read_new; cmp [edx],0; jne sv_read_other; mov eax,[edx+{F['seed']}]; cmp eax,[esi+{F['seed']}]; jne sv_read_other; mov al,byte [edx+{VER}]; cmp byte [esi+{VER}],al; je sv_read_found",
         f"sv_read_other:; inc ecx; add edx,{CHL_ENTRY}; jmp sv_read_same", "sv_read_found:; call sv_place; jmp sv_read_put", f"sv_read_new:; mov eax,{places}; inc {places}",
         f"sv_read_put:; mov ecx,ebx; mov edx,eax; call sv_place_at; mov [ecx],edx; inc ebx; jmp sv_read_one", f"sv_read_out:; mov eax,{n}; pop edi; pop esi; pop ebx; ret",
         # ecx = a record: ecx -> its place (sv_place: eax = it). Clobbers nothing else.
         f"sv_place_at:; shl ecx,2; push edx; mov edx,{cap}; shl edx,5; add ecx,edx; pop edx; add ecx,{buf}; ret", "sv_place:; push ecx; call sv_place_at; mov eax,[ecx]; pop ecx; ret")

    # The rest works with what sv_read read last.
    # eax = a place: eax -> its oldest record, ecx = the number of that one; eax = 0: no such place. Clobbers edx. sv_last: the newest one.
    near(a, "sv_head:; push ebx; mov edx,eax; xor ecx,ecx", f"sv_head_next:; cmp ecx,{n}; jae sv_none; call sv_place; cmp eax,edx; je sv_have; inc ecx; jmp sv_head_next",
         f"sv_last:; push ebx; mov edx,eax; mov ecx,{n}", "sv_last_next:; dec ecx; js sv_none; call sv_place; cmp eax,edx; jne sv_last_next", f"sv_have:; mov eax,ecx; shl eax,5; add eax,{buf}; pop ebx; ret", "sv_none:; xor eax,eax; pop ebx; ret",
         # eax = a place: eax = how many records it has. Clobbers ecx, edx.
         "sv_count:; push ebx; mov edx,eax; xor ebx,ebx; xor ecx,ecx", f"sv_count_next:; cmp ecx,{n}; jae sv_count_out; call sv_place; cmp eax,edx; jne sv_count_skip; inc ebx", "sv_count_skip:; inc ecx; jmp sv_count_next", "sv_count_out:; mov eax,ebx; pop ebx; ret")

    # edx -> CHL_ENTRY bytes: the record of the challenge drawn with its best time. Clobbers eax, ecx.
    near(a, f"sv_record:; mov eax,[ebp+{m(CH_DAY)}]; mov [edx],eax; mov eax,[ebp+{m(CH_SEED0)}]; mov [edx+{F['seed']}],eax; mov eax,[ebp+{m(CH_BEST)}]; mov [edx+{F['best']}],eax", *(f"mov [edx+{F[f]}],0" for f in CHL_UNUSED))
    t_mov(a, "eax", GP_POINTER)
    ins(a, f"mov eax,[eax+0x20]; mov [edx+{F['track']}],eax; call chl_key; or eax,[ebp+{m(CH_BESTCHAR)}]; mov [edx+{F['char']}],eax; ret")
    # Writes the record edx -> behind the last whole one (a damaged file may end in a part of one): km_svrec = its number, CH_SAVED = its place (one of its own, or that of its seed). Clobbers eax, ecx, edx.
    near(a, f"sv_append:; push esi; push edi; mov edi,edx; call chl_open; cmp eax,-1; je sv_append_out; mov esi,eax; call chl_count; mov [ebp+{m('km_svrec')}],eax; mov ecx,eax; mov eax,esi; call chl_seek; mov eax,esi; mov edx,edi; call chl_write; mov eax,esi; call chl_close; call sv_read",
         f"mov ecx,[ebp+{m('km_svrec')}]; call sv_place; mov [ebp+{m(CH_SAVED)}],eax", "sv_append_out:; pop edi; pop esi; ret")
    # "negative": the challenge drawn can be saved. On Level and its months each preset by itself (its time goes with the month), else one of a saved seed is
    # saved with it. Clobbers eax.
    near(a, f"sv_saved:; mov eax,[ebp+{m('km_svrec')}]; cmp [ebp+{m(CH_LEVEL)}],0; jne sv_saved_out; mov eax,[ebp+{m(CH_SAVED)}]", "sv_saved_out:; test eax,eax; ret")


def emit_saved_best(a):
    """The presets of an entry by their medals: the one that its row shows (sv_shown), the medals of all rows (chl_counts)."""
    m = lambda name, off=0: at(a, name, off)
    n, places, buf, cap, levels = (f"[ebp+{m(name)}]" for name in ("km_svn", "km_svp", "km_svbuf", "km_svcap", "km_svlv"))
    order, rank = m("step_order_chal", 1), m("km_svrank")
    # The level file into memory, behind the places of sv_read (which goes first): km_svlv entries, km_lvnow = the month. Keeps every register.
    near(a, f"sv_levels:; pushad; mov {levels},0; cmp {buf},0; je sv_levels_out; call lv_now; call lv_open; cmp eax,-1; je sv_levels_out; mov esi,eax; call chl_count; test eax,eax; je sv_levels_close; mov eax,esi; xor ecx,ecx; call chl_seek",
         f"push 0; mov ecx,esp; push 0; push ecx; push {CHL_ENTRY * LV_FILE_MAX}; xor ecx,ecx; call sv_level_at; push ecx; push esi")
    t_call_import(a, IMP_READFILE)
    near(a, f"pop eax; shr eax,5; mov {levels},eax; xor edi,edi", f"sv_levels_fix:; cmp edi,{levels}; jae sv_levels_close; mov ecx,edi; call sv_level_at; mov edx,ecx; call chl_fix; inc edi; jmp sv_levels_fix", "sv_levels_close:; mov eax,esi; call chl_close", "sv_levels_out:; popad; ret",
         # ecx = the number of one: ecx -> it. Clobbers nothing else.
         f"sv_level_at:; push edx; mov edx,{cap}; lea edx,[edx+edx*8]; shl edx,2; shl ecx,5; add ecx,edx; add ecx,{buf}; pop edx; ret",
         # a preset (ch_known) and its place in the usual order of the picker, the Mixes behind the named ones: eax -> ecx, eax -> eax
         f"sv_rank:; lea ecx,[eax-{CH_PRESET_MIX - CH_N_NAMED}]; cmp eax,{CH_PRESET_MIX}; jae sv_rank_out; or ecx,-1", f"sv_rank_next:; inc ecx; cmp byte [ebp+ecx+{order}],al; jne sv_rank_next", "sv_rank_out:; ret",
         f"sv_unrank:; cmp eax,{CH_N_NAMED}; jae sv_unrank_mix; movzx eax,byte [ebp+eax+{order}]; ret", f"sv_unrank_mix:; add eax,{CH_PRESET_MIX - CH_N_NAMED}; ret")

    # eax = a place: km_svrank = for each preset, at its sv_rank, 0: it is not there, 1: saved without a time, 2: a time without a medal, 3, 4, 5: bronze, silver,
    # gold; all 0 for a daily one. A time that the seed has as a level counts too, as in lv_find. After sv_read and sv_levels; ebx = GameParameters, ebp = tune_T.
    # The challenge drawn is another one behind it. Keeps every register.
    #   edi the place, esi its oldest record, [esp] the number of the next record or level
    near(a, f"sv_fill:; pushad; lea edi,[ebp+{rank}]; xor eax,eax; mov ecx,{SV_RANKS // 4}; rep stosd; mov eax,[esp+28]; mov edi,eax; call sv_head; test eax,eax; je sv_fill_out; mov esi,eax; cmp [esi],0; jne sv_fill_out; push 0",
         f"sv_fill_record:; mov ecx,[esp]; cmp ecx,{n}; jae sv_fill_levels; inc [esp]; call sv_place; cmp eax,edi; jne sv_fill_record; mov edx,ecx; shl edx,5; add edx,{buf}; call sv_fill_one; jmp sv_fill_record",
         "sv_fill_levels:; mov [esp],0",
         f"sv_fill_level:; mov ecx,[esp]; cmp ecx,{levels}; jae sv_fill_end; inc [esp]; call sv_level_at; mov edx,ecx; mov eax,[edx+{F['seed']}]; cmp eax,[esi+{F['seed']}]; jne sv_fill_level; cmp [edx+{F['best']}],0; je sv_fill_level",
         f"mov ecx,[edx]; test ecx,ecx; je sv_fill_level_take; mov eax,[ebp+{m('km_lvnow')}]; sub eax,ecx; cmp eax,1; ja sv_fill_level", "sv_fill_level_take:; call sv_fill_one; jmp sv_fill_level", "sv_fill_end:; pop eax", "sv_fill_out:; popad; ret",
         # edx -> a record or a level of the seed at esi: the better one of what its preset has already. Clobbers eax, ecx, edx.
         f"sv_fill_one:; movzx eax,byte [edx+{PRE}]; dec eax; call ch_known; jae sv_fill_one_out; call sv_rank; push ecx; mov ecx,eax; mov eax,1; cmp [edx+{F['best']}],0; je sv_fill_put",
         # (a time of another draw is none, and without a challenge ch_draw would write over the player's settings)
         f"push eax; push ecx; push edx; mov eax,[esi+{F['seed']}]; call seed_ver; pop edx; pop ecx; cmp byte [edx+{VER}],al; pop eax; jne sv_fill_put; inc eax; cmp [ebp+{m(CH_ACTIVE)}],0; je sv_fill_put",
         f"push [edx+{F['best']}]; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_PRESET)}],ecx; mov eax,[esi+{F['seed']}]; call ch_draw; pop eax; call lv_medal; add eax,2",
         f"sv_fill_put:; pop ecx; cmp byte [ebp+ecx+{rank}],al; jae sv_fill_one_out; mov byte [ebp+ecx+{rank}],al", "sv_fill_one_out:; ret")

    # eax = a place: eax = the preset that its row shows, edx = what it has (km_svrank). sv_best: the one driven best, the first in the usual order among
    # equal ones; without a time that of the newest record with a preset that there is (ch_known), else of the oldest one. -1: a daily one with a tuning set.
    # sv_shown: for the row selected km_svsel, the preset chosen there (-1: as sv_best). As sv_fill, but it clobbers ecx.
    near(a, f"sv_shown:; cmp eax,[ebp+{m(CHL_SEL)}]; jne sv_best; cmp [ebp+{m('km_svsel')}],0; jl sv_best; push eax; call sv_head; test eax,eax; je sv_shown_other; cmp [eax],0; jne sv_shown_other; pop eax; call sv_fill",
         f"mov eax,[ebp+{m('km_svsel')}]; call sv_rank; movzx edx,byte [ebp+ecx+{rank}]; ret", "sv_shown_other:; pop eax",
         "sv_best:; push esi; push edi; push ebx; mov esi,eax; call sv_head; xor edx,edx; test eax,eax; je sv_best_out; mov edi,eax; cmp [eax],0; jne sv_best_own; mov eax,esi; call sv_fill; xor ecx,ecx; or ebx,-1; mov edx,1",
         f"sv_best_next:; movzx eax,byte [ebp+ecx+{rank}]; cmp eax,edx; jbe sv_best_skip; mov edx,eax; mov ebx,ecx", f"sv_best_skip:; inc ecx; cmp ecx,{SV_RANKS}; jb sv_best_next; test ebx,ebx; js sv_best_none; mov eax,ebx; call sv_unrank; jmp sv_best_out",
         f"sv_best_none:; mov ebx,{n}", f"sv_best_back:; dec ebx; js sv_best_own; mov ecx,ebx; call sv_place; cmp eax,esi; jne sv_best_back; mov eax,ebx; shl eax,5; add eax,{buf}; movzx eax,byte [eax+{PRE}]; dec eax; call ch_known; jae sv_best_back; jmp sv_best_out",
         f"sv_best_own:; movzx eax,byte [edi+{PRE}]; dec eax", "sv_best_out:; pop ebx; pop edi; pop esi; ret")

    # km_svcnt: how many of the rows of the whole list have a medal, each with the preset it shows: bronze, silver, gold in 1..3. After sv_read and sv_levels; ebx =
    # GameParameters, ebp = tune_T. The challenge drawn is another one behind it. Keeps every register.
    # The best time of a daily one is that of its record, when its version and preset are those drawn (as chl_find has it); the one of today goes through chl_find.
    ins(a, "chl_counts:; pushad", *(f"mov [ebp+{m('km_svcnt', 4 * k)}],0" for k in range(4)), "call ch_today; push eax; xor edi,edi")
    near(a, f"chl_counts_place:; cmp edi,{places}; jae chl_counts_out; mov eax,edi; call sv_head; mov esi,eax; mov eax,edi; call sv_shown; cmp [esi],0; jne chl_counts_day; lea eax,[edx-2]; test eax,eax; jge chl_counts_add; jmp chl_counts_next",
         f"chl_counts_day:; call ch_known; jb chl_counts_known; test eax,eax; jns chl_counts_next", f"chl_counts_known:; mov [ebp+{m(CH_PRESET)}],eax; mov ecx,[esi]; mov [ebp+{m(CH_DAY)}],ecx; cmp ecx,[esp]; mov eax,[esi+{F['seed']}]; je chl_counts_today",
         f"cmp [esi+{F['best']}],0; je chl_counts_next; call ch_draw; call chl_key; xor eax,[esi+{F['char']}]; cmp eax,256; jae chl_counts_next; mov eax,[esi+{F['best']}]; jmp chl_counts_medal",
         f"chl_counts_today:; call ch_draw; call chl_find; mov eax,[ebp+{m(CH_BEST)}]", "chl_counts_medal:; call lv_medal", f"chl_counts_add:; inc [ebp+eax*4+{m('km_svcnt')}]", "chl_counts_next:; inc edi; jmp chl_counts_place",
         "chl_counts_out:; pop eax; popad; ret")


def emit_saved_mix(a):
    """The row "Vorlage" of Gespeicherte: the driven presets, the best first, then the others in their usual order, a new Mix at the end."""
    m = lambda name, off=0: at(a, name, off)
    mix, preset, rank, chosen = f"[ebp+{m('km_mix')}]", f"[ebp+{m(CH_PRESET)}]", m("km_svrank"), m("km_svlist")
    # After an entry was drawn: km_svlist = its picker between two FFh (challenge_saved_order). At its end km_mix, a Mix that the seed has no record of: the one
    # chosen, else the one it was (0: none yet), or another one when that has a record now. Keeps every register and the challenge drawn.
    near(a, f"sv_mixes:; pushad; cmp [ebp+{m(CH_DAY)}],0; jne sv_mixes_out; cmp [ebp+{m(CH_SAVED)}],0; jl sv_mixes_out; call sv_read; call sv_levels; push {preset}; push [ebp+{m(CH_SEED0)}]; mov eax,[ebp+{m(CH_SAVED)}]; call sv_fill; pop eax; pop ecx; mov {preset},ecx; call ch_draw; call chl_find",
         f"lea edi,[ebp+{chosen}]; mov byte [edi],255; inc edi; mov edx,5", "sv_list_pass:; xor ecx,ecx",
         f"sv_list_one:; movzx eax,byte [ebp+ecx+{rank}]; cmp eax,edx; je sv_list_put; cmp edx,1; jne sv_list_skip; test eax,eax; jne sv_list_skip; cmp ecx,{CH_N_NAMED}; jae sv_list_skip",
         f"sv_list_put:; mov eax,ecx; call sv_unrank; mov byte [edi],al; inc edi", f"sv_list_skip:; inc ecx; cmp ecx,{SV_RANKS}; jb sv_list_one; dec edx; jne sv_list_pass; mov byte [edi],255",
         f"mov eax,{preset}; cmp eax,{CH_PRESET_MIX}; jb sv_mixes_roll; call sv_known; je sv_mixes_roll; mov {mix},eax; jmp sv_mixes_add",
         f"sv_mixes_roll:; mov eax,{mix}; test eax,eax; je sv_mixes_new; call sv_known; jne sv_mixes_add", "sv_mixes_new:; call sv_new; call sv_known; je sv_mixes_out", f"sv_mixes_add:; mov byte [edi],al; mov byte [edi+1],255", "sv_mixes_out:; popad; ret",
         # km_mix, eax = a Mix that is not in the picker (when it has nearly all: any). Clobbers ecx, edx.
         f"sv_new:; push edi; mov edi,{SV_TRIES}", f"sv_new_again:; mov eax,[ebp+{m(CH_SEED0)}]; call mix_roll; mov eax,{mix}; call sv_known; jne sv_new_out; dec edi; jne sv_new_again", f"sv_new_out:; mov eax,{mix}; pop edi; ret",
         # "equal": the preset eax is in the picker, at ecx. Clobbers ecx.
         f"sv_known:; lea ecx,[ebp+{chosen}]", "sv_known_next:; inc ecx; cmp byte [ecx],al; je sv_known_out; cmp byte [ecx],255; jne sv_known_next; test esp,esp", "sv_known_out:; ret",
         # edx = -1, 1: eax = the preset before or behind the one drawn, round; FFh: it is not in the picker. Clobbers ecx.
         f"sv_step:; mov eax,{preset}; call sv_known; mov eax,255; jne sv_step_out; movzx eax,byte [ecx+edx]; cmp eax,255; jne sv_step_out; lea ecx,[ebp+{chosen}+1]; test edx,edx; jns sv_step_take",
         "sv_step_end:; inc ecx; cmp byte [ecx],255; jne sv_step_end; dec ecx", "sv_step_take:; movzx eax,byte [ecx]", "sv_step_out:; ret")
    assert CH_PRESET_ORDER[-1] == CH_PRESET_MIX and SV_TRIES > 0
