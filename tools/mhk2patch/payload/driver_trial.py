"""The best time of each driver in the time trial, with its phantom (1.14, #45): the second phantom and the times in the highscores (driver_list.py).

A track's phantom file and the table of the headers (gp + PHANTOM_TABLE) stay the best over all drivers. Beside each such file every driver has one of
an own (TT_OWN_FMT, TT_OWN_PRESET_FMT: "own-", as "phantom-" is the prefix of the tracks' files); its header has the time and the driver, so nothing else is
stored. A run that is the driver's best goes there at the finish (tt_run). The phantom that a build before left behind goes to its driver when
another one is about to beat it, if it is the player's own (tt_mine): an imported one never becomes a time of the player.

The race start reads the time of the driver chosen (tt_load -> km_ttown); dr_own compares the drivers. The race itself does not show that time.
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins
from .phantoms import table_entry


def emit_trial(a):
    m = lambda name, off=0: at(a, name, off)
    # The own file of the header esi (track +4Ch, class +50h, driver +54h) -> 64 bytes at edx. Keeps every register.
    ins(a, "tt_name:; push eax; mov eax,[esi+0x50]; call ph_preset; call tt_name_as; pop eax; ret",
        # ... of the preset eax (0: its class) in place of the one that the tuning values equal
        "tt_name_as:; pushad; push [esi+0x54]; push [esi+0x4C]; test eax,eax; je tt_name_class; shl eax,4")
    disp = (tdisp(a, "ph_slugs") - HS_PRESETS[0] * PH_SLUG_LEN) & 0xFFFFFFFF
    ins(a, f"lea eax,[ebp+eax+{disp}]; lea ecx,[ebp+{m('tt_own_preset_fmt')}]; jmp tt_name_go",
        f"tt_name_class:; mov eax,[esi+0x50]; inc eax; lea ecx,[ebp+{m('tt_own_fmt')}]", "tt_name_go:; push eax; push ecx; push edx")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,20; popad; ret")

    # eax = the time in the header of the file named at eax, 0 without one. Clobbers ecx, edx.   frame: +0 the bytes read, +4 the header
    near(a, f"tt_time:; mov edx,{OPEN_EXISTING}; call file_open; cmp eax,-1; je tt_time_no; push ebx; mov ebx,eax; sub esp,{PHANTOM_SIZE + 4}")
    ins(a, f"mov [esp],0; push 0; lea eax,[esp+4]; push eax; push {PHANTOM_SIZE}; lea eax,[esp+16]; push eax; push ebx")
    t_call_import(a, IMP_READFILE)
    ins(a, "push ebx")
    t_call_import(a, IMP_CLOSEHANDLE)
    near(a, f"cmp [esp],{PHANTOM_SIZE}; mov eax,[esp+{4 + 0x58}]; je tt_time_out; xor eax,eax", f"tt_time_out:; lea esp,[esp+{PHANTOM_SIZE + 4}]; pop ebx; ret",
         "tt_time_no:; xor eax,eax; ret")

    # Equal: the phantom with the header edi is a run of the player: the id of this PC, or the name that the patch writes into the
    # player's runs (those can have another id). Clobbers eax, ecx.
    near(a, f"tt_mine:; push esi; push edi; lea esi,[ebp+{m(MACHINE_ID)}]; add edi,0x28; mov ecx,8")
    ins(a, "tt_mine_id:; mov eax,[esi]; cmp eax,[edi]; jne tt_mine_name; add esi,4; add edi,4; dec ecx; jne tt_mine_id; pop edi; pop esi; ret",
        f"tt_mine_name:; pop edi; push edi; cmp byte [edi+{PHANTOM_NAME}],1; jb tt_mine_no")
    t_mov(a, "esi", GP_POINTER)
    ins(a, f"cmp [esi+{NAME_MARK_OFFSET}],{NAME_MARK}; jne tt_mine_no",
        *(f"mov eax,[esi+{NAME_OFFSET + i}]; cmp eax,[edi+{PHANTOM_NAME + i}]; jne tt_mine_no" for i in range(0, PHANTOM_NAME_LEN, 4)),
        "tt_mine_no:; pop edi; pop esi; ret")

    # Time trial finish, before the run may replace the track's phantom (esi = the run's header, edi = the table's entry): the driver's own best.
    # Keeps every register.   frame: +0 the name
    near(a, "tt_run:; pushad; call tune_base; sub esp,64; mov edx,esp; call tt_name; mov eax,esp; call tt_time; test eax,eax; je tt_run_save; cmp eax,[esi+0x58]; jbe tt_run_old",
         "tt_run_save:; push 0; lea eax,[esp+4]; push eax")
    t_lea(a, "eax", STR_NEW_PHANTOM)
    ins(a, "push eax")
    t_call_import(a, IMP_COPYFILE)
    # ... and the best run of another driver, which this one is about to beat, when it is the player's and not kept yet
    near(a, f"mov eax,[esi+0x58]; mov [ebp+{m('km_ttown')}],eax",
         f"tt_run_old:; cmp [edi+0x4C],0; je tt_run_out; mov eax,[edi+0x54]; cmp eax,[esi+0x54]; je tt_run_out; cmp eax,{CHARS}; jae tt_run_out; mov eax,[esi+0x58]; cmp eax,[edi+0x58]; jae tt_run_out; call tt_mine; jne tt_run_out",
         "push esi; mov esi,edi; lea edx,[esp+4]; call tt_name; pop esi; mov eax,esp; call tt_time; test eax,eax; je tt_run_move; cmp eax,[edi+0x58]; jbe tt_run_out",
         "tt_run_move:; mov ebx,esp; sub esp,64; push [esi+0x4C]; mov eax,[esi+0x50]; call ph_fmt; push eax; push ecx; lea eax,[esp+12]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,16; mov eax,esp; push 0; push ebx; push eax")
    t_call_import(a, IMP_COPYFILE)
    ins(a, "add esp,64", "tt_run_out:; call ach_drivers_run; add esp,64; popad; ret")

    # The race start (ph2_create; eax = the track, 1 ..): in a time trial the entry of its phantom (km_ttent) and the own time of the driver chosen
    # (km_ttown, 0: none); both 0 in every other race. Keeps every register.   km_tthdr: what tt_name reads of a header (+4Ch .. +54h)
    near(a, f"tt_load:; pushad; mov [ebp+{m('km_ttent')}],0; mov [ebp+{m('km_ttown')}],0; mov [ebp+{m('km_tthdr')}],eax")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"cmp [ebp+{m(CH_ACTIVE)}],0; jne tt_load_out; cmp [ebx+0x1C],0; jne tt_load_out; mov eax,[ebx+0x10]; mov [ebp+{m('km_tthdr', 4)}],eax; mov eax,[ebx+0x58]; mov [ebp+{m('km_tthdr', 8)}],eax; cmp eax,{CHARS}; jae tt_load_out",
         f"lea esi,[ebp+{m('km_tthdr', -0x4C)}]")
    table_entry(a, "BC", "edi")
    ins(a, f"mov [ebp+{m('km_ttent')}],edi; sub esp,64; mov edx,esp; call tt_name; mov eax,esp; call tt_time; add esp,64; mov [ebp+{m('km_ttown')}],eax", "tt_load_out:; popad; ret")
    # The phantom of that own time -> 64 bytes at edx (dr_own_name in a time trial). Keeps every register.
    ins(a, f"tt_own_name:; push esi; lea esi,[ebp+{m('km_tthdr', -0x4C)}]; call tt_name; pop esi; ret")
    # Equal: no time trial, or one whose best time (its phantom) is of the driver chosen, or without one. ebp = tune_T. Clobbers eax, ecx.
    near(a, f"tt_other:; mov eax,[ebp+{m('km_ttent')}]; test eax,eax; je tt_other_out; cmp [eax+0x4C],0; je tt_other_out; mov eax,[eax+0x54]; cmp eax,[ebp+{m('km_tthdr', 8)}]", "tt_other_out:; ret")
