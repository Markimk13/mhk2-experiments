"""Traps in the challenge of two players (1.14, #45): the first player drives with item boxes, which give only items that are
laid on the road (ITEM_TRAPS). What lies there at the finish of the try whose time counts lies on the road again in every
later try, for the second player and for the first one. A trap that was hit is gone for the rest of the round.

km_traps has them, km_trapon switches them on. The race state is the world: its vector of elements is at ELEMENTS.
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_traps(a):
    m = lambda name, off=0: at(a, name, off)
    # "Not equal": this race is one of two players with traps. ebp = tune_T. Keeps every register.
    a.label("trap_race")
    t_active(a)
    near(a, f"je trap_race_out; cmp [ebp+{m('km_tp')}],0; je trap_race_out; cmp [ebp+{m('km_trapon')}],0", "trap_race_out:; ret")
    # ... and it is the first player's. Keeps every register.
    near(a, f"trap_first:; call trap_race; je trap_first_out; cmp [ebp+{m('km_tpphase')}],{TP_FIRST}; jne trap_first_no; test esp,esp; ret",
         "trap_first_no:; cmp esp,esp", "trap_first_out:; ret")

    # The factory of the elements, an item box (TRAP_BOX_SITE; eax = GameParameters): ecx, "equal" = none. Keeps the other registers.
    near(a, "trap_boxes:; mov ecx,[eax+0x1C]; test ecx,ecx; jne trap_boxes_out; push ebp; call tune_base; call trap_first; pop ebp", "trap_boxes_out:; ret")

    # A kart takes a box (item_got; eax = the item that the game drew, ebp = tune_T): in the first player's race one of the traps.
    # Keeps the other registers.
    near(a, "trap_item:; call trap_first; je trap_item_out; push ecx; push edx; push 3")
    a.call(RAND_MOD)
    ins(a, f"add esp,4; pop edx; pop ecx; add eax,{ITEM_TRAPS[0]}", "trap_item_out:; ret")

    # A new round has no traps yet (tp_round). Keeps every register.
    near(a, f"trap_clear:; pushad; lea edi,[ebp+{m('km_traps')}]; mov ecx,{TRAPS_N * TRAP_SIZE // 4}; xor eax,eax; rep stosd; popad; ret")

    # Every frame of the race of two (race_tick; edi = the race state): in the first one the traps are laid. On the road, an element that
    # has gone or closes was hit: this trap does not come again. Behind the finish line the computer drives, its hits do not count.
    # Keeps every register.
    near(a, f"trap_tick:; call trap_race; je trap_tick_out; pushad; xor ebx,ebx; cmp [ebp+{m('km_trapset')}],0; jne trap_tick_look; mov [ebp+{m('km_trapset')}],1",
         f"trap_tick_lay:; mov esi,ebx; shl esi,5; lea esi,[ebp+esi+{m('km_traps')}]; xor eax,eax; cmp [esi],0; je trap_tick_laid; call trap_lay",
         f"trap_tick_laid:; mov [ebp+ebx*4+{m('km_trapel')}],eax; inc ebx; cmp ebx,{TRAPS_N}; jb trap_tick_lay; jmp trap_tick_done",
         f"trap_tick_look:; cmp [edi+{RACE_PHASE}],2; jne trap_tick_done",
         f"trap_tick_next:; mov eax,[ebp+ebx*4+{m('km_trapel')}]; test eax,eax; je trap_tick_kept; mov edx,ebx; shl edx,5; lea edx,[ebp+edx+{m('km_traps')}]; call trap_lies; je trap_tick_kept",
         f"mov [edx],0; mov [ebp+ebx*4+{m('km_trapel')}],0", f"trap_tick_kept:; inc ebx; cmp ebx,{TRAPS_N}; jb trap_tick_next",
         "trap_tick_done:; popad", "trap_tick_out:; ret")
    # "Equal": the element eax of the trap edx is still there: in the world edi, at the same place (another one may get its address), armed.
    # Clobbers ecx, esi.
    near(a, f"trap_lies:; mov ecx,[edi+{ELEMENTS + 4}]; mov esi,[edi+{ELEMENTS + 8}]",
         "trap_lies_next:; cmp ecx,esi; jae trap_lies_not; add ecx,4; cmp [ecx-4],eax; jne trap_lies_next",
         f"mov ecx,[eax+0x10]; cmp ecx,[edx+4]; jne trap_lies_not; cmp byte [eax+{ITEM_ARMED}],1; ret", "trap_lies_not:; test esp,esp; ret")

    # The trap esi becomes an element of the world edi: eax = the element, 0: none. It has no owner and is of the variant "Normal".
    # Clobbers ecx, edx.
    ins(a, "trap_lay:; push ebx; mov ecx,[esi]")
    for kind, (name, _, _) in TRAP_KINDS.items():
        t_lea(a, "eax", name)
        near(a, f"cmp ecx,{kind}; je trap_lay_make")
    near(a, "trap_lay_make:; push 1; push 0; push eax; mov ecx,edi")
    a.call(OBJ_CREATE)
    near(a, "mov ebx,eax; test eax,eax; je trap_lay_out")
    for off, vfunc in ((4, 0x18), (16, 0x20)):                           # its position, its rotation
        ins(a, f"lea ecx,[esi+{off}]; push ecx; mov ecx,ebx; mov eax,[ebx]")
        a.raw("FF 50 %02X" % vfunc, "call        dword ptr [eax+%Xh]" % vfunc)
    for kind, (_, _, sound) in TRAP_KINDS.items():
        off = ITEM_FACTOR[kind]
        near(a, f"cmp [esi],{kind}; jne trap_lay_not{kind}; mov byte [ebx+{sound}],0", *(f"mov [ebx+{off + k}],0" for k in range(0, ITEM_GROW, 4)),
             *((f"mov [ebx+{TRAP_HOLE_FLIGHT}],{f32(TRAP_HOLE_LANDED)}; mov byte [ebx+{ITEM_ARMED}],1",) if kind == PU_HOLE else ()), f"trap_lay_not{kind}:")
    near(a, "mov eax,ebx", "trap_lay_out:; pop ebx; ret")

    # The first player has a new best time (tp_promote, at the finish line): the traps of this try, armed now, are the round's. The ones
    # that were laid at its start belong to the time before. Then km_trapel no longer fits the table, so it is emptied. Keeps every register.
    near(a, f"trap_store:; call trap_first; je trap_store_out; pushad; mov edi,[ebp+{m('km_tprace')}]; test edi,edi; je trap_store_done; call trap_clear; lea edx,[ebp+{m('km_traps')}]; mov ebx,[edi+{ELEMENTS + 4}]",
         f"trap_store_next:; cmp ebx,[edi+{ELEMENTS + 8}]; jae trap_store_end; lea eax,[ebp+{m('km_traps', TRAPS_N * TRAP_SIZE)}]; cmp edx,eax; jae trap_store_end; mov esi,[ebx]; add ebx,4; test esi,esi; je trap_store_next")
    for kind, (_, vtable, _) in TRAP_KINDS.items():
        t_lea(a, "eax", vtable)
        near(a, f"mov ecx,{kind}; cmp [esi],eax; je trap_store_kind")
    near(a, f"jmp trap_store_next", f"trap_store_kind:; cmp byte [esi+{ITEM_ARMED}],0; je trap_store_next; xor eax,eax",
         f"trap_store_old:; cmp [ebp+eax*4+{m('km_trapel')}],esi; je trap_store_next; inc eax; cmp eax,{TRAPS_N}; jb trap_store_old",
         "push edi; mov [edx],ecx; lea edi,[edx+4]; add esi,16; mov ecx,7; rep movsd; pop edi; add edx,%d; jmp trap_store_next" % TRAP_SIZE,
         f"trap_store_end:; lea edi,[ebp+{m('km_trapel')}]; mov ecx,{TRAPS_N}; xor eax,eax; rep stosd", "trap_store_done:; popad", "trap_store_out:; ret")
