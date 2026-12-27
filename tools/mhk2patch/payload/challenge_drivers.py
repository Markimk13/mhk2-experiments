"""The best time of each driver in a challenge, with its phantom (1.14, #45): the second line top right.

Medals, unlocking and the lists count the best time over all drivers (CH_BEST, driven by CH_BESTCHAR). Beside it each driver keeps an own one,
for a random challenge (seed + preset), wherever it is raced: Level, both months, Gespeicherte, Zufall. The driver of a daily
challenge is fixed and two players have their round's times, so both have none.

A challenge that a list knows (dr_free) has its drivers' times in STR_DR_FILE, entries like those of challenges4.dat (CHL_FIELDS), and their phantoms
in files of their own (STR_DR_FMT). They go with the challenge: when it is deleted, or its place in a month's list is written over, and no other
list has it (dr_drop). A random challenge that is not saved has them in memory (km_cudrv) and in one file per driver
(STR_DR_CUR), until a run of the next one, as chal-current does; "Speichern" moves them into the store. So nothing grows with the draws.

The best time also counts as the own one of who drove it. It gets into the store at the latest when another driver is about to
beat it (dr_run), so files of the builds before need nothing: their best time is its driver's, the others begin without one.
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins

DRV = 4 * CHARS                                  # behind the times of km_drv: one byte per driver, 1: the store has that time


def emit_drivers(a):
    m = lambda name, off=0: at(a, name, off)
    field = lambda name, off=0: at(a, "km_drent", 4 * CHL_FIELDS.index(name) + off)
    # Equal: no list knows the challenge drawn (a random one that is not saved). Keeps every register.
    near(a, f"dr_free:; cmp [ebp+{m(CH_SAVED)}],-1; jne dr_free_out; cmp [ebp+{m('km_lvsrc')}],0; jne dr_free_out; cmp [ebp+{m(CH_LEVEL)}],0", "dr_free_out:; ret")
    # Equal: the entry read last (km_drent) belongs to the challenge with the seed esi and chl_key edi. Clobbers eax.
    near(a, f"dr_match:; cmp [ebp+{field('seed')}],esi; jne dr_match_out; mov eax,[ebp+{field('char')}]; xor eax,edi; shr eax,8", "dr_match_out:; ret")
    # eax = OPEN_ALWAYS or OPEN_EXISTING: eax = a handle of the store or -1. Clobbers ecx, edx.
    ins(a, f"dr_open:; mov edx,eax; lea eax,[ebp+{m('dr_file')}]; jmp. file_open")
    # The phantom of the entry km_drent; dr_name_cur: of driver eax in a challenge that is not saved. edx -> 64 bytes for the name. Clobbers
    # eax, ecx, edx.
    ins(a, f"dr_name:; movzx eax,byte [ebp+{field('char')}]; push eax; movzx eax,byte [ebp+{field('char', 2)}]; dec eax; push eax; push [ebp+{field('seed')}]; lea eax,[ebp+{m('dr_fmt')}]; push eax; push edx")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, f"add esp,20; ret", f"dr_name_cur:; push eax; lea eax,[ebp+{m('dr_fmt_cur')}]; push eax; push edx")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,12; ret")
    # No driver has a time. Keeps every register.
    ins(a, "dr_zero:", *(f"mov [ebp+{m('km_drv', off)}],0" for off in range(0, KM_SIZE["km_drv"], 4)), "ret")

    # After chl_find and lv_find: the times of the challenge drawn (km_drv). One faster than the best time belongs to a list that is gone: none.
    # A challenge that is not saved gets back what it had, its best time too, while chal-current is its own. Keeps every register.
    near(a, f"dr_load:; pushad; call dr_zero; cmp [ebp+{m(CH_DAY)}],0; jne dr_load_out; mov esi,[ebp+{m(CH_SEED0)}]; call chl_key; mov edi,eax; cmp [ebp+{m(CH_BEST)}],0; je dr_load_cur",
         f"mov eax,{OPEN_EXISTING}; call dr_open; cmp eax,-1; je dr_load_own; mov ebx,eax; call chl_count; push eax; mov eax,ebx; xor ecx,ecx; call chl_seek",
         f"dr_load_next:; dec [esp]; js dr_load_end; mov eax,ebx; lea edx,[ebp+{m('km_drent')}]; call chl_read; call dr_match; jne dr_load_next",
         f"movzx ecx,byte [ebp+{field('char')}]; cmp ecx,{CHARS}; jae dr_load_next; mov eax,[ebp+{field('best')}]; cmp eax,[ebp+{m(CH_BEST)}]; jb dr_load_next",       # positive floats: as integers
         f"mov [ebp+ecx*4+{m('km_drv')}],eax; mov byte [ebp+ecx+{m('km_drv', DRV)}],1; jmp dr_load_next",
         "dr_load_end:; pop eax; mov eax,ebx; call chl_close",
         f"dr_load_own:; mov ecx,[ebp+{m(CH_BESTCHAR)}]; cmp ecx,{CHARS}; jae dr_load_out; mov eax,[ebp+{m(CH_BEST)}]; cmp eax,[ebp+ecx*4+{m('km_drv')}]; je dr_load_out",
         f"mov [ebp+ecx*4+{m('km_drv')}],eax; mov byte [ebp+ecx+{m('km_drv', DRV)}],0; jmp dr_load_out",
         f"dr_load_cur:; call dr_free; jne dr_load_out; cmp [ebp+{m('km_cuseed')}],esi; jne dr_load_out; cmp [ebp+{m('km_cukey')}],edi; jne dr_load_out; xor ecx,ecx; xor edx,edx",
         f"dr_load_copy:; mov eax,[ebp+ecx*4+{m('km_cudrv')}]; mov [ebp+ecx*4+{m('km_drv')}],eax; mov byte [ebp+ecx+{m('km_drv', DRV)}],1; test eax,eax; je dr_load_skip; test edx,edx; je dr_load_take; cmp eax,edx; jae dr_load_skip",
         f"dr_load_take:; mov edx,eax; mov [ebp+{m(CH_BESTCHAR)}],ecx", f"dr_load_skip:; inc ecx; cmp ecx,{CHARS}; jb dr_load_copy; mov [ebp+{m(CH_BEST)}],edx",
         "dr_load_out:; popad; ret")

    # A new own time in the challenge drawn: eax = the time (its bits), edx = the driver, ecx -> the name of the run's phantom file. Keeps every
    # register.   pushad's frame: +14h edx, +18h ecx, +1Ch eax
    near(a, f"dr_put:; pushad; mov [ebp+edx*4+{m('km_drv')}],eax; mov byte [ebp+edx+{m('km_drv', DRV)}],1; call dr_free; jne dr_put_list",
         f"mov [ebp+edx*4+{m('km_cudrv')}],eax; mov eax,edx; sub esp,64; mov edx,esp; call dr_name_cur; jmp dr_put_copy",
         f"dr_put_list:; mov esi,[ebp+{m(CH_SEED0)}]; call chl_key; or eax,[esp+20]; mov edi,eax; mov eax,{OPEN_ALWAYS}; call dr_open; cmp eax,-1; je dr_put_out; mov ebx,eax",
         "call chl_count; push eax; push -1; mov eax,ebx; xor ecx,ecx; call chl_seek",
         f"dr_put_next:; inc [esp]; mov eax,[esp]; cmp eax,[esp+4]; jae dr_put_here; mov eax,ebx; lea edx,[ebp+{m('km_drent')}]; call chl_read",
         f"cmp [ebp+{field('seed')}],esi; jne dr_put_next; cmp [ebp+{field('char')}],edi; jne dr_put_next",
         f"dr_put_here:; pop ecx; pop eax; mov eax,[esp+28]; mov [ebp+{field('best')}],eax; mov [ebp+{field('seed')}],esi; mov [ebp+{field('char')}],edi",
         *(f"mov [ebp+{field(name)}],0" for name in CHL_FIELDS if name not in ("seed", "best", "char")),
         f"mov eax,ebx; call chl_seek; mov eax,ebx; lea edx,[ebp+{m('km_drent')}]; call chl_write; mov eax,ebx; call chl_close; sub esp,64; mov edx,esp; call dr_name",
         "dr_put_copy:; mov eax,esp; push 0; push eax; push [esp+%d]" % (8 + 64 + 24))
    t_call_import(a, IMP_COPYFILE)
    ins(a, "add esp,64", "dr_put_out:; popad; ret")

    # The finish of a challenge's run, before ch_promote looks at it: the best time of another driver moves into the store while its phantom is
    # still there, then a run faster than the driver's own time (or the first one) becomes it. Without a best time nobody has an own one. Keeps every register.
    near(a, "dr_run:; pushad")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"cmp [ebp+{m(CH_DAY)}],0; jne dr_run_out; mov edx,[ebx+0x58]; cmp edx,{CHARS}; jae dr_run_out",
         # (the run of a level that is not saved too goes to chal-current: what another challenge had there is gone)
         f"cmp [ebp+{m(CH_SAVED)}],-1; jne dr_run_first; call dr_free; je dr_run_first; mov eax,[ebp+{m(CH_BEST)}]; test eax,eax; je dr_run_other; cmp [ebx+{PHANTOM_RUN + 0x58}],eax; jae dr_run_first",
         f"dr_run_other:; mov [ebp+{m('km_cuseed')}],0", f"dr_run_first:; cmp [ebp+{m(CH_BEST)}],0; jne dr_run_have",
         f"call dr_zero; mov esi,[ebp+{m(CH_SEED0)}]; call chl_key; mov edi,eax; call dr_free; je dr_run_cur; call dr_remove; jmp dr_run_own",
         f"dr_run_cur:; mov [ebp+{m('km_cuseed')}],esi; mov [ebp+{m('km_cukey')}],edi", *(f"mov [ebp+{m('km_cudrv', 4 * k)}],0" for k in range(CHARS)), "jmp dr_run_own",
         f"dr_run_have:; mov ecx,[ebp+{m(CH_BESTCHAR)}]; cmp ecx,edx; je dr_run_own; cmp ecx,{CHARS}; jae dr_run_own; cmp byte [ebp+ecx+{m('km_drv', DRV)}],0; jne dr_run_own",
         "sub esp,64; call ch_phantom_src; push edx; push eax; push ecx; lea eax,[esp+12]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    near(a, f"add esp,16; mov ecx,esp; mov edx,[ebp+{m(CH_BESTCHAR)}]; mov eax,[ebp+{m(CH_BEST)}]; call dr_put; add esp,64",
         f"dr_run_own:; mov edx,[ebx+0x58]; mov eax,[ebx+{PHANTOM_RUN + 0x58}]; mov ecx,[ebp+edx*4+{m('km_drv')}]; test ecx,ecx; je dr_run_put; cmp eax,ecx; jae dr_run_out", "dr_run_put:")
    t_lea(a, "ecx", STR_NEW_PHANTOM)
    ins(a, "call dr_put", "dr_run_out:; popad; ret")

    # eax = the own best time of the driver chosen when the best time is another driver's, else 0 (its bits); in a time trial too. Keeps the others.
    near(a, "dr_own:; push ecx; xor eax,eax; cmp [ebp+%s],0; je dr_own_tt; cmp [ebp+%s],0; jne dr_own_out; cmp [ebp+%s],0; jne dr_own_out; cmp [ebp+%s],0; je dr_own_out" % (
        m(CH_ACTIVE), m("km_tp"), m(CH_DAY), m(CH_BEST)))
    t_mov(a, "ecx", GP_POINTER)
    near(a, f"mov ecx,[ecx+0x58]; cmp ecx,{CHARS}; jae dr_own_out; cmp ecx,[ebp+{m(CH_BESTCHAR)}]; je dr_own_out; mov eax,[ebp+ecx*4+{m('km_drv')}]", "dr_own_out:; pop ecx; ret",
         f"dr_own_tt:; call tt_other; mov eax,0; je dr_own_out; mov eax,[ebp+{m('km_ttown')}]; jmp dr_own_out")

    # The phantom of that time -> 64 bytes at edx. Clobbers eax, ecx, edx.
    near(a, f"dr_own_name:; cmp [ebp+{m(CH_ACTIVE)}],0; je tt_own_name")
    t_mov(a, "eax", GP_POINTER)
    ins(a, f"mov eax,[eax+0x58]; call dr_free; je. dr_name_cur; push eax; push [ebp+{m(CH_PRESET)}]; push [ebp+{m(CH_SEED0)}]; lea eax,[ebp+{m('dr_fmt')}]; push eax; push edx")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,20; ret")

    # Behind the third line top right (DR_HUD_HOOK; esi = the Hud, ebx = 10h, edi = 0): once more the code of that line, for the own time. Its label, its
    # height and its time come from ch_hudbeat, ch_hudrow and ch_hudbest while km_drhud is on.
    near(a, f"dr_hud:; push ebp; call tune_base; cmp [ebp+{m('km_drhud')}],0; jne dr_hud_out; cmp [ebp+{m(CH_ACTIVE)}],0; je dr_hud_out; call dr_own; test eax,eax; je dr_hud_out; mov [ebp+{m('km_drhud')}],eax; pop ebp")
    a.jmp(CH_HUDBEAT_HOOK)
    ins(a, f"dr_hud_out:; mov [ebp+{m('km_drhud')}],0; call trap_hud; pop ebp; mov edx,[esi+4]; fld [esi+edx*4+0x84]")                       # displaced
    a.jmp(DR_HUD_BACK)


def emit_driver_store(a):
    """What goes out of the store, and "Speichern"."""
    m = lambda name, off=0: at(a, name, off)
    field = lambda name, off=0: at(a, "km_drent", 4 * CHL_FIELDS.index(name) + off)
    # Deletes the file eax -> its name. Clobbers eax, ecx, edx.
    near(a, f"file_delete:; push eax; lea eax,[ebp+{m('upd_kernel32')}]; push eax")
    t_call_import(a, IMP_LOADLIBRARY)
    near(a, f"test eax,eax; je file_delete_no; lea ecx,[ebp+{m('chl_delete_file')}]; push ecx; push eax")
    t_call_import(a, IMP_GETPROCADDRESS)
    near(a, "test eax,eax; je file_delete_no")
    a.raw("FF D0", "call        eax")                                       # DeleteFileA
    ins(a, "ret", "file_delete_no:; pop eax; ret")

    # The times and phantoms of the challenge with the seed esi and chl_key edi go: the last entry takes the place of each one. Keeps every register.
    #   frame: +0 the entry, +4 how many
    near(a, f"dr_remove:; pushad; mov eax,{OPEN_EXISTING}; call dr_open; cmp eax,-1; je dr_remove_out; mov ebx,eax; call chl_count; push eax; push 0",
         f"dr_remove_next:; mov ecx,[esp]; cmp ecx,[esp+4]; jae dr_remove_end; call dr_remove_read; call dr_match; je dr_remove_this; inc [esp]; jmp dr_remove_next",
         "dr_remove_this:; sub esp,64; mov edx,esp; call dr_name; mov eax,esp; call file_delete; add esp,64; dec [esp+4]; mov ecx,[esp+4]; call dr_remove_read",
         f"mov ecx,[esp]; mov eax,ebx; call chl_seek; mov eax,ebx; lea edx,[ebp+{m('km_drent')}]; call chl_write; jmp dr_remove_next",
         "dr_remove_end:; mov ecx,[esp+4]; mov eax,ebx; call chl_seek; push ebx")
    t_call_import(a, IMP_SETENDOFFILE)
    near(a, "add esp,8; mov eax,ebx; call chl_close", "dr_remove_out:; popad; ret",
         f"dr_remove_read:; mov eax,ebx; call chl_seek; mov eax,ebx; lea edx,[ebp+{m('km_drent')}]; jmp chl_read")

    # Equal: the list with the handle eax (it is closed) has the challenge esi, edi, not as a daily one. A list that cannot be read counts as one that has it.
    # Clobbers eax, ecx, edx.
    near(a, "dr_in:; cmp eax,-1; je dr_in_out; push ebx; mov ebx,eax; call chl_count; push eax; mov eax,ebx; xor ecx,ecx; call chl_seek",
         f"dr_in_next:; dec [esp]; js dr_in_no; mov eax,ebx; lea edx,[ebp+{m('km_drent')}]; call chl_read; cmp [ebp+{field('day')}],0; jg dr_in_next; call dr_match; jne dr_in_next",
         "pop eax; mov eax,ebx; call chl_close; pop ebx; xor eax,eax; ret", "dr_in_no:; pop eax; mov eax,ebx; call chl_close; pop ebx; test esp,esp", "dr_in_out:; ret")
    # An entry of a list has gone: esi, edi as above. Its drivers' times go too, unless a list still has the challenge. Keeps every register.
    near(a, "dr_drop:; pushad; call chl_open; call dr_in; je dr_drop_out; call lv_open; call dr_in; je dr_drop_out; call dr_remove", "dr_drop_out:; popad; ret")
    # A saved challenge was deleted (from chl_delete; km_drgone, 0: a daily one): also what chal-current had of it. Keeps every register.
    near(a, f"dr_deleted:; pushad; mov esi,[ebp+{m('km_drgone')}]; mov edi,[ebp+{m('km_drgone', 4)}]; test esi,esi; je dr_deleted_out; call dr_drop; cmp [ebp+{m('km_cuseed')}],esi; jne dr_deleted_out; cmp [ebp+{m('km_cukey')}],edi; jne dr_deleted_out",
         f"mov [ebp+{m('km_cuseed')}],0", "dr_deleted_out:; popad; ret")

    # "Speichern" (from ch_save, the entry is written): the times and phantoms that chal-current's challenge has move into the store. Keeps every register.
    near(a, f"dr_save:; pushad; mov esi,[ebp+{m(CH_SEED0)}]; call chl_key; mov edi,eax; call dr_remove; sub esp,64; xor ebx,ebx",
         f"dr_save_next:; mov eax,[ebp+ebx*4+{m('km_drv')}]; test eax,eax; je dr_save_skip; mov eax,ebx; mov edx,esp; call dr_name_cur; mov eax,[ebp+ebx*4+{m('km_drv')}]; mov edx,ebx; mov ecx,esp; call dr_put",
         f"dr_save_skip:; inc ebx; cmp ebx,{CHARS}; jb dr_save_next; add esp,64; popad; ret")
