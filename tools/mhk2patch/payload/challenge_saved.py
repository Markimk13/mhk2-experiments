"""The list of the saved challenges as the player sees it (1.14, user 2026-12-27): one place per seed, with whichever preset.

The file keeps one record per seed and preset (CHL_FIELDS), each with its best time and phantom, so files of earlier builds need no conversion. sv_read
reads it and gives each record its place in the list: the random ones of one seed share the place of the oldest of them, each daily one has its own. The
oldest record of a place keeps the preset chosen last (its field "pick").
"""
from ..asm import _le as le
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins

F = {name: 4 * k for k, name in enumerate(CHL_FIELDS)}
VER, PRE = F["char"] + 1, F["char"] + 2


def emit_saved(a):
    m = lambda name, off=0: at(a, name, off)
    n, places, buf, cap = (f"[ebp+{m(name)}]" for name in ("km_svn", "km_svp", "km_svbuf", "km_svcap"))
    # The file into memory: km_svbuf the records, behind the room for km_svcap of them the place of each; km_svn records, km_svp places.
    # The memory only grows (twice as much) and stays. eax = km_svn. Clobbers ecx, edx.
    near(a, f"sv_read:; push ebx; push esi; push edi; mov {n},0; mov {places},0; call chl_open; cmp eax,-1; je sv_read_out; mov ebx,eax; call chl_count; mov edi,eax",
         f"cmp edi,{cap}; jbe sv_read_room; mov eax,{cap}; test eax,eax; jne sv_read_grow; mov eax,{SV_ROOM // 2}", f"sv_read_grow:; add eax,eax; cmp eax,edi; jb sv_read_grow; mov {cap},eax; lea eax,[eax+eax*8]; shl eax,2; push eax")
    a.call(OP_NEW)
    near(a, f"pop ecx; mov {buf},eax", f"sv_read_room:; test edi,edi; je sv_read_close; mov eax,ebx; xor ecx,ecx; call chl_seek; push 0; mov ecx,esp; push 0; push ecx; mov eax,edi; shl eax,5; push eax; push {buf}; push ebx")
    t_call_import(a, IMP_READFILE)
    near(a, f"pop eax; shr eax,5; mov {n},eax", "sv_read_close:; mov eax,ebx; call chl_close; xor ebx,ebx",
         # record ebx at esi; an earlier one (ecx at edx) with the same seed and draw version?
         f"sv_read_one:; cmp ebx,{n}; jae sv_read_out; mov esi,ebx; shl esi,5; add esi,{buf}; cmp [esi],0; jne sv_read_new; mov edx,{buf}; xor ecx,ecx",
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
         "sv_count:; push ebx; mov edx,eax; xor ebx,ebx; xor ecx,ecx", f"sv_count_next:; cmp ecx,{n}; jae sv_count_out; call sv_place; cmp eax,edx; jne sv_count_skip; inc ebx", "sv_count_skip:; inc ecx; jmp sv_count_next", "sv_count_out:; mov eax,ebx; pop ebx; ret",
         # eax = a place: eax = its preset, the one chosen last; without a choice (a file of an earlier build) that of the newest record with a preset that there is
         # (ch_known), else of the oldest one. -1: a daily one with a tuning set. Clobbers ecx, edx.
         f"sv_preset:; push esi; push edi; push ebx; mov esi,eax; call sv_head; test eax,eax; je sv_preset_out; mov edi,eax; cmp [eax],0; jne sv_preset_own; mov eax,[edi+{F['pick']}]; xor eax,{SV_PICK_MAGIC << 16}; call ch_known; jb sv_preset_out; mov ebx,{n}",
         f"sv_preset_next:; dec ebx; js sv_preset_own; mov ecx,ebx; call sv_place; cmp eax,esi; jne sv_preset_next; mov eax,ebx; shl eax,5; add eax,{buf}; movzx eax,byte [eax+{PRE}]; dec eax; call ch_known; jae sv_preset_next; jmp sv_preset_out",
         f"sv_preset_own:; movzx eax,byte [edi+{PRE}]; dec eax", "sv_preset_out:; pop ebx; pop edi; pop esi; ret")

    # The preset drawn is the one chosen last of the saved challenge drawn (CH_SAVED): into its oldest record. Keeps every register.
    near(a, f"sv_pick:; pushad; cmp [ebp+{m(CH_DAY)}],0; jne sv_pick_out; cmp [ebp+{m(CH_SAVED)}],0; jl sv_pick_out; call sv_read; mov eax,[ebp+{m(CH_SAVED)}]; call sv_head; test eax,eax; je sv_pick_out",
         f"mov edi,eax; mov edx,[ebp+{m(CH_PRESET)}]; or edx,{SV_PICK_MAGIC << 16}; cmp edx,[edi+{F['pick']}]; je sv_pick_out; mov [edi+{F['pick']}],edx; push ecx; call chl_open; pop ecx; mov esi,eax; cmp eax,-1; je sv_pick_out",
         "call chl_seek; mov eax,esi; mov edx,edi; call chl_write; mov eax,esi; call chl_close", "sv_pick_out:; popad; ret")

    # edx -> CHL_ENTRY bytes: the record of the challenge drawn with its best time. Clobbers eax, ecx.
    near(a, f"sv_record:; mov eax,[ebp+{m(CH_DAY)}]; mov [edx],eax; mov eax,[ebp+{m(CH_SEED0)}]; mov [edx+{F['seed']}],eax; mov eax,[ebp+{m(CH_BEST)}]; mov [edx+{F['best']}],eax", *(f"mov [edx+{F[f]}],0" for f in ("metres", "start", "pick")))
    t_mov(a, "eax", GP_POINTER)
    ins(a, f"mov eax,[eax+0x20]; mov [edx+{F['track']}],eax; call chl_key; or eax,[ebp+{m(CH_BESTCHAR)}]; mov [edx+{F['char']}],eax; ret")
    # Writes the record edx -> behind the last one: km_svrec = its number, CH_SAVED = its place (one of its own, or that of its seed). Clobbers eax, ecx, edx.
    near(a, f"sv_append:; push esi; push edi; mov edi,edx; call chl_open; cmp eax,-1; je sv_append_out; mov esi,eax; call chl_count; mov [ebp+{m('km_svrec')}],eax; mov eax,esi; mov edx,edi; call chl_write; mov eax,esi; call chl_close; call sv_read",
         f"mov ecx,[ebp+{m('km_svrec')}]; call sv_place; mov [ebp+{m(CH_SAVED)}],eax", "sv_append_out:; pop edi; pop esi; ret")
    # "negative": the challenge drawn can be saved. On Level and its months each preset by itself (its time goes with the month), else one of a saved seed is
    # saved with it. Clobbers eax.
    near(a, f"sv_saved:; mov eax,[ebp+{m('km_svrec')}]; cmp [ebp+{m(CH_LEVEL)}],0; jne sv_saved_out; mov eax,[ebp+{m(CH_SAVED)}]", "sv_saved_out:; test eax,eax; ret")


def emit_saved_mix(a):
    """The row "Vorlage" of Gespeicherte: the presets with a name, the Mixes that the list has of the seed, a new one at the end."""
    m = lambda name, off=0: at(a, name, off)
    mix, preset = f"[ebp+{m('km_mix')}]", f"[ebp+{m(CH_PRESET)}]"
    # After an entry was drawn: km_svmix = the Mixes that the seed has records of, a bit each; km_mix = the one behind them: the one chosen while it has no
    # record, else the one it was (0: none yet), or another one that is not among them (while there is any). Keeps every register.
    near(a, f"sv_mixes:; pushad; mov [ebp+{m('km_svmix')}],0; mov [ebp+{m('km_svmix', 4)}],0; cmp [ebp+{m(CH_DAY)}],0; jne sv_mixes_out; cmp [ebp+{m(CH_SAVED)}],0; jl sv_mixes_out; call sv_read; mov edi,eax; mov ebx,[ebp+{m('km_svbuf')}]; xor ecx,ecx",
         f"sv_mixes_next:; cmp ecx,edi; jae sv_mixes_own; call sv_place; cmp eax,[ebp+{m(CH_SAVED)}]; jne sv_mixes_skip; movzx eax,byte [ebx+{PRE}]; sub eax,{CH_PRESET_MIX + 1}; cmp eax,{CH_SET_COUNT}; jae sv_mixes_skip")
    disp = tdisp(a, "km_svmix")
    a.raw("0F AB 85 " + le(disp), "bts         dword ptr [ebp+%08Xh],eax" % disp)
    near(a, f"sv_mixes_skip:; inc ecx; add ebx,{CHL_ENTRY}; jmp sv_mixes_next",
         f"sv_mixes_own:; mov eax,{preset}; cmp eax,{CH_PRESET_MIX}; jb sv_mixes_roll; call sv_known; jb sv_mixes_roll; mov {mix},eax; jmp sv_mixes_out",
         f"sv_mixes_roll:; mov eax,{mix}; test eax,eax; je sv_mixes_new; call sv_known; jae sv_mixes_out", "sv_mixes_new:; call sv_new", "sv_mixes_out:; popad; ret",
         # km_mix, eax = a Mix that the seed has no record of (when it has nearly all: any). Clobbers ecx, edx.
         f"sv_new:; push edi; mov edi,{SV_TRIES}", f"sv_new_again:; mov eax,[ebp+{m(CH_SEED0)}]; call mix_roll; mov eax,{mix}; call sv_known; jae sv_new_out; dec edi; jne sv_new_again", f"sv_new_out:; mov eax,{mix}; pop edi; ret",
         # "below": the Mix eax has a record. Clobbers ecx.
         f"sv_known:; lea ecx,[eax-{CH_PRESET_MIX}]")
    a.raw("0F A3 8D " + le(disp), "bt          dword ptr [ebp+%08Xh],ecx" % disp)
    ins(a, "ret")
    # edx = -1, 1: eax = the preset before or behind the one drawn, FFh: the row ends there. Clobbers ecx, edx.
    near(a, f"sv_step:; mov eax,{preset}; cmp eax,{CH_PRESET_MIX}; jae sv_step_mix; lea ecx,[ebp+{m('step_order_chal')}]", "sv_step_find:; inc ecx; cmp byte [ecx],al; jne sv_step_find",
         f"movzx eax,byte [ecx+edx]; cmp eax,{CH_PRESET_MIX}; jne sv_step_out; dec eax; jmp sv_step_on", f"sv_step_mix:; cmp eax,{mix}; jne sv_step_on; test edx,edx; jns sv_step_end; mov eax,{CH_PRESET_MIX + CH_SET_COUNT}",
         f"sv_step_on:; add eax,edx; cmp eax,{CH_PRESET_MIX}; jb sv_step_named; cmp eax,{CH_PRESET_MIX + CH_SET_COUNT}; jae sv_step_new; cmp eax,{mix}; je sv_step_on; call sv_known; jae sv_step_on; ret",
         f"sv_step_new:; mov eax,{mix}; ret", f"sv_step_named:; mov eax,{CH_PRESET_ORDER[-2]}; ret", "sv_step_end:; mov eax,255", "sv_step_out:; ret")
    assert CH_PRESET_ORDER[-1] == CH_PRESET_MIX and SV_TRIES > 0
