"""The achievements that follow from saved times and presets (1.14, #45): gold in all 48 levels ("lv48"), a medal in all of them ("lvall"), gold in
all levels of one month ("lvmonth"), a time of every driver in one list of the time trial ("drivers7"), ten different Mix presets ("mix10").

All but the last need nothing saved of their own. They are looked at when a run can have given them (ach_level_run, ach_drivers_run), and once
for what a save had before this version (ach_first). Nothing of two players comes here: tp_promote and wk_run leave ch_promote before it.
"""
from ..asm import _le as le
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins


def emit_ach_lists(a):
    m = lambda name, off=0: at(a, name, off)
    # -- the levels ----------------------------------------------------------------
    # km_achg: how many of the 48 levels have gold, in the second byte how many have a medal; behind it the gold ones of this month or the one before, whichever has more. Both 0 without a file of the
    # levels (none is made). In the menu and in a challenge's race: there the challenge drawn, its settings in GameParameters and what lv_scan
    # knows of the list shown are as before, and so is every value of the draw (`race`). ebx = GameParameters, ebp = tune_T. Keeps every register.
    keep = (CH_DAY, CH_PRESET, CH_VER, "km_lvlist", "km_lvmonth", CH_ACTIVE)
    race = [k for k in (*range(CH_DATA, CH_SAVE, 4), *range(CH_MEDALS, CH_SAVED + 4, 4)) if k not in keep]
    KEPT, SWAP = 0, 4 * len(keep)
    RACE = SWAP + 4 * len(CH_SWAP)
    frame = RACE + 4 * len(race)
    near(a, f"ach_golds:; pushad; mov [ebp+{m('km_achg')}],0; mov [ebp+{m('km_achg', 4)}],0; lea eax,[ebp+{m('lv_file')}]; mov edx,{OPEN_EXISTING}; call file_open; cmp eax,-1; je ach_golds_out; call chl_close",
         f"sub esp,{frame}", *(f"mov eax,[ebp+{m(k)}]; mov [esp+{KEPT + 4 * n}],eax" for n, k in enumerate(keep)),
         *(f"mov eax,[ebx+{off}]; mov [esp+{SWAP + 4 * n}],eax" for n, off in enumerate(CH_SWAP)),
         *(f"mov eax,[ebp+{m(k)}]; mov [esp+{RACE + 4 * n}],eax" for n, k in enumerate(race)),
         f"call ch_arm; mov [ebp+{m(CH_DAY)}],0; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; xor esi,esi",
         f"ach_golds_list:; mov [ebp+{m('km_lvlist')}],esi; call lv_month; call lv_scan; mov eax,[ebp+{m('km_lvcnt', 12)}]; xor ecx,ecx; mov edx,[ebp+{m('km_lvcnt')}]; shl edx,8; test esi,esi; je ach_golds_all; inc ecx; jmp ach_golds_max", "ach_golds_all:; or eax,edx",
         f"ach_golds_max:; cmp eax,[ebp+ecx*4+{m('km_achg')}]; jbe ach_golds_next; mov [ebp+ecx*4+{m('km_achg')}],eax", f"ach_golds_next:; inc esi; cmp esi,{LV_LISTS}; jb ach_golds_list",
         *(f"mov eax,[esp+{KEPT + 4 * keep.index(k)}]; mov [ebp+{m(k)}],eax" for k in ("km_lvlist", "km_lvmonth")),
         f"cmp [esp+{KEPT + 4 * keep.index(CH_ACTIVE)}],0; jne ach_golds_race; call ch_disarm; call ach_golds_back; jmp ach_golds_end",
         # (lv_scan wants no day; the draw behind it does)
         f"ach_golds_race:; call lv_scan; call ach_golds_back; mov eax,[ebp+{m(CH_SEED0)}]; call ch_draw",
         *(f"mov eax,[esp+{SWAP + 4 * n}]; mov [ebx+{off}],eax" for n, off in enumerate(CH_SWAP)),
         *(f"mov eax,[esp+{RACE + 4 * n}]; mov [ebp+{m(k)}],eax" for n, k in enumerate(race)),
         f"ach_golds_end:; add esp,{frame}", "ach_golds_out:; popad; ret")
    near(a, "ach_golds_back:", *(f"mov eax,[esp+{4 + KEPT + 4 * keep.index(k)}]; mov [ebp+{m(k)}],eax" for k in (CH_DAY, CH_PRESET, CH_VER)), "ret")

    # The achievements of the levels, unless all three are earned. ebx = GameParameters, ebp = tune_T. Keeps every register.
    assert 32 <= ACH["lv48"] < ACH["lvmonth"] and ST["ach2"] == ST["ach"] + 4
    both = sum(1 << ACH[key] - 32 for key in ("lv48", "lvmonth", "lvall"))
    near(a, f"ach_levels:; push eax; mov eax,[ebx+{ST['ach2']}]; and eax,{both}; cmp eax,{both}; je ach_levels_out; call ach_golds")
    for off, key in ((0, "lv48"), (1, "lvall"), (4, "lvmonth")):
        near(a, f"cmp byte [ebp+{m('km_achg', off)}],{ACH_LISTS[key]}; jb ach_levels_{key}; mov eax,{ACH[key]}; call st_unlock", f"ach_levels_{key}:")
    ins(a, "ach_levels_out:; pop eax; ret")

    # A challenge of one player is finished and its time is in the lists (ch_promote_done). With any time, when it is a level or one of a month, also
    # when it was started on another tab (lv_which): after "Erfolge zurücksetzen" one level is enough, the medals stay (user, 2026-12-31).
    # ebp = tune_T. Keeps every register.
    ins(a, "ach_level_run:; pushad")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"cmp [ebp+{m(CH_DAY)}],0; jne ach_level_run_out; cmp [ebp+{m(CH_LEVEL)}],0; jne ach_level_run_look; call lv_which; test eax,eax; je ach_level_run_out", "ach_level_run_look:; call ach_levels", "ach_level_run_out:; popad; ret")

    # -- the drivers ---------------------------------------------------------------
    # How many drivers have a time in a list of the time trial: ecx = the track (1 ..), edx = the class (0 .. 5), eax = the preset of the list or 0,
    # edi = its entry in the table of the phantoms: eax = the number. The rule is that of "Pro Fahrer" (hsb_view_rows): the driver's own file, or the
    # track's phantom when it is theirs and the player's. Clobbers ecx, edx.
    #   frame: +0 a file's name, +40h what tt_name_as reads of a header (track, class, driver), +4Ch the preset
    near(a, f"ach_drivers:; push ebx; push esi; sub esp,0x50; mov [esp+0x40],ecx; mov [esp+0x44],edx; mov [esp+0x48],{CHARS - 1}; mov [esp+0x4C],eax; xor ebx,ebx",
         "ach_drivers_one:; lea esi,[esp-12]; mov edx,esp; mov eax,[esp+0x4C]; call tt_name_as; mov eax,esp; call tt_time; test eax,eax; jne ach_drivers_has",
         "cmp [edi+0x4C],0; je ach_drivers_next; mov eax,[edi+0x54]; cmp eax,[esp+0x48]; jne ach_drivers_next; call tt_mine; jne ach_drivers_next",
         "ach_drivers_has:; inc ebx", "ach_drivers_next:; dec [esp+0x48]; jns ach_drivers_one; mov eax,ebx; add esp,0x50; pop esi; pop ebx; ret")

    # A run of the time trial is in its driver's file (tt_run; esi = its header, edi = the table's entry): the last driver of this list? ebp = tune_T.
    # Keeps every register.
    ins(a, "ach_drivers_run:; pushad")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"cmp [ebx+0x1C],0; jne ach_drivers_run_out; call st_init; mov eax,[esi+0x50]; call ph_preset; mov ecx,[esi+0x4C]; mov edx,[esi+0x50]; call ach_drivers; cmp eax,{ACH_LISTS['drivers7']}; jb ach_drivers_run_out",
         f"mov eax,{ACH['drivers7']}; call st_unlock", "ach_drivers_run_out:; popad; ret")

    # eax = the most drivers that one list has, over all tracks and lists (a list without a phantom has none). The lists by their number in the
    # highscores: 0 .. 4 a class, 6 .. a preset, HS_OTHER other values. ebx = GameParameters, ebp = tune_T. Clobbers ecx, edx.
    #   frame: +0 the most so far; esi = list * 8 + track - 1
    near(a, f"ach_drivers_most:; push esi; push edi; push 0; xor esi,esi", f"ach_drivers_list:; mov eax,esi; shr eax,3; cmp eax,5; je ach_drivers_skip; mov ecx,esi; and ecx,7; inc ecx; call hs_row; add eax,ecx; imul edi,eax,{PHANTOM_SIZE}",
         f"lea edi,[ebx+edi+{PHANTOM_TABLE - PHANTOM_SIZE}]; cmp [edi+0x4C],0; je ach_drivers_skip; mov edx,esi; shr edx,3; xor eax,eax; cmp edx,5; jb ach_drivers_ask; cmp edx,{HS_OTHER}; je ach_drivers_tune; lea eax,[edx-1]",
         "ach_drivers_tune:; mov edx,5", "ach_drivers_ask:; call ach_drivers; cmp eax,[esp]; jbe ach_drivers_skip; mov [esp],eax",
         f"ach_drivers_skip:; inc esi; cmp esi,{8 * (HS_OTHER + 1)}; jb ach_drivers_list; pop eax; pop edi; pop esi; ret")

    # -- the Mix presets -----------------------------------------------------------
    # eax = how many Mix presets have a bit. ebx = GameParameters. Clobbers ecx, edx.
    ins(a, f"ach_mixes:; push esi; xor eax,eax; xor esi,esi", f"ach_mixes_word:; mov ecx,[ebx+esi*4+{ACH_MIX_BITS}]",
        "ach_mixes_bit:; test ecx,ecx; je ach_mixes_next; lea edx,[ecx-1]; and ecx,edx; inc eax; jmp ach_mixes_bit", "ach_mixes_next:; inc esi; cmp esi,2; jb ach_mixes_word; pop esi; ret")
    # A challenge of one player is finished (st_challenge): with a Mix, its bit. A daily one with a tuning set counts, the pages call it a Mix too.
    # ebx = GameParameters, ebp = tune_T. Keeps every register.
    ins(a, f"ach_mix_run:; pushad; mov eax,[ebp+{m(CH_SET)}]; cmp eax,{CH_PRESET_MIX}; jae ach_mix_run_out")
    a.raw("0F AB 83 " + le(ACH_MIX_BITS), "bts         dword ptr [ebx+%08Xh],eax" % ACH_MIX_BITS)
    ins(a, f"call ach_mixes; cmp eax,{ACH_LISTS['mix10']}; jb ach_mix_run_out; mov eax,{ACH['mix10']}; call st_unlock", "ach_mix_run_out:; popad; ret")

    # -- both ----------------------------------------------------------------------
    # The main menu: once per save, the times that were there before this version. ebp = tune_T. Keeps every register.
    ins(a, "ach_first:; pushad")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"call st_init; cmp [ebx+{ACH_MIX}],{ACH_MIX_NEW}; jne ach_first_out; mov [ebx+{ACH_MIX}],{ACH_MIX_MAGIC}; call ach_levels; call ach_drivers_most; cmp eax,{ACH_LISTS['drivers7']}; jb ach_first_out; mov eax,{ACH['drivers7']}; call st_unlock",
         "ach_first_out:; popad; ret")

    # The state on the page of achievements: ecx = one of the five: eax = how far it is, edx = what it needs. ebx = GameParameters, ebp = tune_T.
    # Clobbers ecx.
    a.label("ach_state")
    for key, call in (("drivers7", "ach_drivers_most"), ("mix10", "ach_mixes")):
        near(a, f"cmp ecx,{ACH[key]}; jne ach_state_{key}; call {call}; mov edx,{ACH_LISTS[key]}; ret", f"ach_state_{key}:")
    near(a, f"call ach_golds; movzx eax,byte [ebp+{m('km_achg')}]; mov edx,{LV_LEVELS}; cmp ecx,{ACH['lv48']}; je ach_state_out; movzx eax,byte [ebp+{m('km_achg', 1)}]; cmp ecx,{ACH['lvall']}; je ach_state_out; mov eax,[ebp+{m('km_achg', 4)}]; mov edx,{LV_MONTHLY}", "ach_state_out:; ret")
