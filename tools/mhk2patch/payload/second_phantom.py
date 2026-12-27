"""A second phantom in the race (1.14, #45): the own best run of the driver chosen, when the best time is another driver's (dr_own).

The game replays one recording, "phantom replay", in one car without a body (byte CAR_PHANTOM). The second one is a car of the
same kind with PHANTOM_SECOND in that byte, and a recorder of its own (ph2_name). It gets everything that the first one gets, at the same places: made
at the race start, its clock set back, advanced and its file loaded with the first one's, deleted at the way out.

The car is there from the race start whenever the best time is another driver's, for a try may be the first one of the driver. Without a recording
(km_ph2on = 0) it is not drawn. A race that starts with the driver's own best time, or with none, never needs it: only the
player's runs change the times.
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins


def emit_second(a):
    m = lambda name, off=0: at(a, name, off)
    # ecx = the recorder of the second phantom, equal: there is none. ebp = tune_T. Clobbers eax, edx.
    ins(a, f"ph2_rec:; lea eax,[ebp+{m('ph2_name')}]; push eax")
    a.call(REC_FIND)
    ins(a, "add esp,4; mov ecx,eax; test eax,eax; ret")

    # In place of the call that makes the replay's recorder (race start; [esp+4] = its name, ebp = the race state, +64h the track).
    near(a, "ph2_create:; push ebp; mov eax,[ebp+0x64]; call tune_base; call tt_load; pop ebp; push [esp+4]")
    a.call(REC_CREATE)
    ins(a, f"add esp,4; push ebp; call tune_base; mov [ebp+{m('km_ph2on')}],0; mov [ebp+{m('km_ph2make')}],0; lea eax,[ebp+{m('ph2_name')}]; push eax")
    a.call(REC_CREATE)
    near(a, "add esp,4; call ph2_rec; je ph2_create_out; mov byte [ecx+0x31],0", "ph2_create_out:; pop ebp; ret")
    # ... that sets its clock back (ecx = the recorder).
    a.label("ph2_reset")
    a.call(REC_RESET)
    near(a, "push ebp; call tune_base; call ph2_rec; je ph2_reset_out")
    a.call(REC_RESET)
    ins(a, "ph2_reset_out:; pop ebp; ret")
    # ... that advances it (ecx = the recorder, [esp+4] -> the frame time).
    ins(a, "ph2_tick:; push [esp+4]")
    a.call(REC_TICK)
    near(a, "push ebp; call tune_base; call ph2_rec; je ph2_tick_out; push [esp+8]")
    a.call(REC_TICK)
    ins(a, "ph2_tick_out:; pop ebp; ret 4")
    # ... that deletes it at the way out of the race ([esp+4] = its name).
    ins(a, "ph2_destroy:; push [esp+4]")
    a.call(REC_DESTROY)
    near(a, f"add esp,4; push ebp; call tune_base; mov [ebp+{m('km_ph2on')}],0; call ph2_rec; je ph2_destroy_out")
    a.call(REC_STOP)
    ins(a, f"lea eax,[ebp+{m('ph2_name')}]; push eax")
    a.call(REC_DESTROY)
    ins(a, "add esp,4", "ph2_destroy_out:; pop ebp; ret")

    # The race start and each new try, in place of the call that starts the first one's replay (ecx = its recorder, [esp+4] = 0).
    ins(a, "ph2_start:; push [esp+4]")
    a.call(REC_START)
    ins(a, "pushad; call tune_base; call ph2_load; popad; ret 4")
    # The own run of the driver into the second recorder: km_ph2on. Clobbers every register but ebp.   frame: +0 the name (40h), +40h the header
    near(a, f"ph2_load:; mov [ebp+{m('km_ph2on')}],0; call ph2_rec; je ph2_load_out; mov ebx,ecx")
    a.call(REC_STOP)
    near(a, "call dr_own; test eax,eax; je ph2_load_out; sub esp,%d; mov edx,esp; call dr_own_name; mov esi,esp" % (0x40 + PHANTOM_SIZE))
    ins(a, "push 0")
    t_lea(a, "eax", STR_OPEN_READ)
    ins(a, "push eax; push esi")
    a.call(FILEMGR_GET)
    ins(a, "mov ecx,eax")
    a.call(FILE_OPEN)
    near(a, f"mov edi,eax; test edi,edi; je ph2_load_free; push {PHANTOM_SIZE}; lea eax,[esp+0x44]; push eax; mov ecx,edi; mov eax,[edi]")
    a.raw("FF 50 10", "call        dword ptr [eax+10h]")                     # read
    ins(a, "push edi; mov ecx,ebx")
    a.call(REC_LOAD)
    ins(a, "push edi")
    a.call(FILEMGR_GET)
    ins(a, "mov ecx,eax")
    a.call(FILE_CLOSE)
    ins(a, "push 0; mov ecx,ebx")
    a.call(REC_START)
    ins(a, f"mov [ebp+{m('km_ph2on')}],1", "ph2_load_free:; add esp,%d" % (0x40 + PHANTOM_SIZE), "ph2_load_out:; ret")

    # Car::Update asks for the replay's recorder (esi = the car, [esp+4] = its name): the second phantom has the other one.
    near(a, f"ph2_find:; cmp byte [esi+{CAR_PHANTOM}],{PHANTOM_SECOND}; jne ph2_find_go; push ebp; call tune_base; lea eax,[ebp+{m('ph2_name')}]; mov [esp+8],eax; pop ebp", "ph2_find_go:")
    a.jmp(REC_FIND)
    # A phantom is drawn in car state 2 (in place of "cmp [esi+2D0h],ebp"; ebp = 2): the second one only with a recording. Clobbers nothing.
    near(a, f"ph2_shown:; cmp [esi+{CAR_STATE}],ebp; jne ph2_shown_out; cmp byte [esi+{CAR_PHANTOM}],{PHANTOM_SECOND}; jne ph2_shown_yes; push ebp; call tune_base; cmp [ebp+{m('km_ph2on')}],1; pop ebp", "ph2_shown_out:; ret",
         "ph2_shown_yes:; cmp esp,esp; ret")

    # Car::Update, a phantom's dot on the minimap (in place of "mov cl,[eax+54h]" / "test cl,cl", eax = GameParameters): equal, no dot. Clobbers ecx.
    near(a, f"ph2_dot:; cmp byte [esi+{CAR_PHANTOM}],{PHANTOM_SECOND}; je ph2_dot_second; movzx ecx,byte [eax+0x54]; test ecx,ecx; ret",
         f"ph2_dot_second:; push ebp; call tune_base; cmp [ebp+{m('km_ph2on')}],0; pop ebp; ret")
    # Race start, behind the phantom's car (all race modes; ebx = 0): once more through the same code when a second one may be needed.
    near(a, "ph2_car:; pushad; call tune_base")
    t_mov(a, "eax", GP_POINTER)
    near(a, f"cmp [eax+0x1C],0; jne ph2_car_out; cmp [ebp+{m('km_ph2make')}],0; jne ph2_car_made; call ph2_want; test eax,eax; je ph2_car_out; mov [ebp+{m('km_ph2make')}],1; popad")
    a.jmp(PHANTOM_CAR_MAKE)
    near(a, f"ph2_car_made:; mov [ebp+{m('km_ph2make')}],0")
    t_mov(a, "eax", CAR_MANAGER)
    ins(a, f"mov eax,[eax+0x14]; mov eax,[eax-4]; mov byte [eax+{CAR_PHANTOM}],{PHANTOM_SECOND}", "ph2_car_out:; popad; xor esi,esi; lea ecx,[ecx]")     # displaced
    a.jmp(PH2_CAR_BACK)
    # eax = 1: the best time is another driver's than the one chosen. ebp = tune_T. Keeps the others.
    near(a, f"ph2_want:; push ecx; xor eax,eax; cmp [ebp+{m(CH_ACTIVE)}],0; je ph2_want_tt; cmp [ebp+{m('km_tp')}],0; jne ph2_want_out; cmp [ebp+{m(CH_DAY)}],0; jne ph2_want_out; cmp [ebp+{m(CH_BEST)}],0; je ph2_want_out")
    t_mov(a, "ecx", GP_POINTER)
    near(a, f"mov ecx,[ecx+0x58]; cmp ecx,{CHARS}; jae ph2_want_out; cmp ecx,[ebp+{m(CH_BESTCHAR)}]; je ph2_want_out; inc eax", "ph2_want_out:; pop ecx; ret",
         "ph2_want_tt:; call tt_other; mov eax,0; je ph2_want_out; inc eax; jmp ph2_want_out")
