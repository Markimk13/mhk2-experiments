"""The times of the karts that are still on the road when the race ends.

The race ends when the last player is through. The game (fn 0x437920) then gives every other kart
the mean of its finished laps (90 s without one) for each lap that is missing, from the lap it is
in, and takes no account of the time that has passed. Karts far back got a time before the
player's, and the game then added up to a second until it was behind. So a kart 1.6 laps back was
0.06 s behind the player. finish_times takes the race time T and the distance D (in laps, of 3)
the kart has driven (in a race of N laps: of N, payload/laps.py): it drives the rest at its mean pace so far, T / D per lap. A kart with less
than one lap gets T per lap, three times the winner's pace, or one that stands still would never
arrive. The lists stay in the order of the race. Python: model.finish_times.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_finish_times(a):
    # In place of the call of fn 0x437920 (ecx = the race object: +10h / +14h the cars, +38h their
    # numbers in race order). [esp] = T, +4 = the progress at the finish, +8 = the total of the
    # kart in front, +0Ch = laps, +10h = km_lap0. ebx = the place, ebp = the race object, esi = the car.
    total = lambda: [a.raw("D9 86 " + _le(CAR_LAP_TIMES + 8), "fld         dword ptr [esi+%08Xh]" % (CAR_LAP_TIMES + 8)),
                     a.raw("D8 86 " + _le(CAR_LAP_TIMES + 4), "fadd        dword ptr [esi+%08Xh]" % (CAR_LAP_TIMES + 4)),
                     a.raw("D8 86 " + _le(CAR_LAP_TIMES), "fadd        dword ptr [esi+%08Xh]" % CAR_LAP_TIMES)]
    a.label("finish_times")
    a.raw("60", "pushad")
    a.raw("83 EC 14", "sub         esp,14h")
    a.call("tune_base")
    ins(a, f"mov eax,[ebp+{at(a, 'km_lap0')}]; mov [esp+16],eax")
    a.raw("8B E9", "mov         ebp,ecx")
    a.raw("D9 EE", "fldz")
    a.raw("D9 54 24 08", "fst         dword ptr [esp+8]")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    # the kart that is through with the longest time has just come in: T, and where the line is
    a.raw("8B 7D 10", "mov         edi,dword ptr [ebp+10h]")
    a.label("fin_line")
    a.raw("3B 7D 14", "cmp         edi,dword ptr [ebp+14h]")
    a.jcc_short("jae", "fin_line_done")
    a.raw("8B 37", "mov         esi,dword ptr [edi]")
    a.raw("83 C7 04", "add         edi,4")
    a.raw("83 BE %s 03" % _le(CAR_LAPS), "cmp         dword ptr [esi+%08Xh],3" % CAR_LAPS)
    a.jcc_short("jl", "fin_line")
    total()
    a.raw("D8 14 24", "fcom        dword ptr [esp]")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "fin_line_drop")
    a.raw("D9 14 24", "fst         dword ptr [esp]")
    a.raw("8B 86 " + _le(CAR_PROGRESS), "mov         eax,dword ptr [esi+%08Xh]" % CAR_PROGRESS)
    a.raw("89 44 24 04", "mov         dword ptr [esp+4],eax")
    a.label("fin_line_drop")
    a.raw("DD D8", "fstp        st(0)")
    a.jmp_short("fin_line")
    a.label("fin_line_done")
    a.raw("83 3C 24 00", "cmp         dword ptr [esp],0")
    a.jcc_short("jne", "fin_karts")
    a.raw("83 C4 14", "add         esp,14h")            # nobody is through: the game's way
    a.raw("61", "popad")
    a.jmp(FINISH_TIMES)

    # Every other kart is done now (state 4, as the game sets it), and the sort of the places puts
    # each kart that is done in its final place, by progress. The game did that only a frame after
    # the estimate: karts side by side could change places, and their times were the wrong way round.
    a.label("fin_karts")
    a.raw("8B 7D 10", "mov         edi,dword ptr [ebp+10h]")
    a.label("fin_state")
    a.raw("3B 7D 14", "cmp         edi,dword ptr [ebp+14h]")
    a.jcc_short("jae", "fin_sort")
    a.raw("8B 37", "mov         esi,dword ptr [edi]")
    a.raw("83 C7 04", "add         edi,4")
    a.raw("83 BE %s 03" % _le(CAR_LAPS), "cmp         dword ptr [esi+%08Xh],3" % CAR_LAPS)
    a.jcc_short("jge", "fin_state")
    a.raw("C7 86 %s 04 00 00 00" % _le(CAR_STATE), "mov         dword ptr [esi+%08Xh],4" % CAR_STATE)
    a.jmp_short("fin_state")
    a.label("fin_sort")
    a.raw("8B CD", "mov         ecx,ebp")
    a.call(RACE_SORT)
    emit_finish_order(a, total)
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("fin_kart")
    a.raw("8B 45 14", "mov         eax,dword ptr [ebp+14h]")
    a.raw("8B 4D 10", "mov         ecx,dword ptr [ebp+10h]")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("C1 F8 02", "sar         eax,2")
    a.raw("3B D8", "cmp         ebx,eax")
    a.jcc_near("jge", "fin_end")
    a.raw("8B 45 38", "mov         eax,dword ptr [ebp+38h]")
    a.raw("8B 04 98", "mov         eax,dword ptr [eax+ebx*4]")
    a.raw("8B 34 81", "mov         esi,dword ptr [ecx+eax*4]")
    a.raw("43", "inc         ebx")
    a.raw("8B 8E " + _le(CAR_LAPS), "mov         ecx,dword ptr [esi+%08Xh]" % CAR_LAPS)
    a.raw("83 F9 03", "cmp         ecx,3")
    a.jcc_near("jge", "fin_total")
    # r = what is left of the lap it is in: (progress at the finish - its progress) - (2 - laps),
    # not below 0 (a kart that missed the start line once) and not above 1
    a.raw("89 4C 24 0C", "mov         dword ptr [esp+0Ch],ecx")
    a.raw("83 6C 24 0C 02", "sub         dword ptr [esp+0Ch],2")
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")
    a.raw("D8 A6 " + _le(CAR_PROGRESS), "fsub        dword ptr [esi+%08Xh]" % CAR_PROGRESS)
    a.raw("DA 44 24 0C", "fiadd       dword ptr [esp+0Ch]")
    a.raw("D9 E4", "ftst")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "fin_left")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 EE", "fldz")
    a.label("fin_left")
    a.raw("D9 E8", "fld1")
    a.raw("D8 D9", "fcomp       st(1)")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "fin_lap")                          # r <= 1
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 E8", "fld1")
    a.label("fin_lap")
    # the pace T / D, D = laps + 1 - r, at least 1 (the laps driven: the counter starts at km_lap0)
    a.raw("41", "inc         ecx")
    ins(a, "mov eax,ecx; sub eax,[esp+16]; mov [esp+12],eax")
    a.raw("DB 44 24 0C", "fild        dword ptr [esp+0Ch]")
    a.raw("D8 E1", "fsub        st,st(1)")
    a.raw("D9 E8", "fld1")
    a.raw("D8 D9", "fcomp       st(1)")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "fin_pace")                        # 1 <= D
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 E8", "fld1")
    a.label("fin_pace")
    a.raw("D8 3C 24", "fdivr       dword ptr [esp]")      # st0 = pace, st1 = r
    # the lap it is in: T - its finished laps + r x pace; each further lap: the pace
    a.raw("DC C9", "fmul        st(1),st")
    a.raw("D9 C9", "fxch        st(1)")
    a.raw("D8 04 24", "fadd        dword ptr [esp]")
    a.raw("8D 96 " + _le(CAR_LAP_TIMES), "lea         edx,[esi+%08Xh]" % CAR_LAP_TIMES)
    # (a race of four or five laps, the counter still below 0: the first slot takes the pace for each lap up to its own, too)
    ins(a, "fin_below:; cmp ecx,1; jge fin_done_laps")
    a.raw("D8 C1", "fadd        st,st(1)")
    ins(a, "inc ecx; jmp fin_below")
    a.label("fin_done_laps")
    a.raw("49", "dec         ecx")
    a.jcc_short("je", "fin_this_lap")
    a.raw("D8 22", "fsub        dword ptr [edx]")
    a.raw("83 C2 04", "add         edx,4")
    a.jmp_short("fin_done_laps")
    a.label("fin_this_lap")
    a.raw("8D 8E " + _le(CAR_LAP_TIMES + 12), "lea         ecx,[esi+%08Xh]" % (CAR_LAP_TIMES + 12))
    a.label("fin_next_lap")
    a.raw("D9 1A", "fstp        dword ptr [edx]")
    a.raw("83 C2 04", "add         edx,4")
    a.raw("3B D1", "cmp         edx,ecx")
    a.jcc_short("jae", "fin_laps_done")
    a.raw("D9 C0", "fld         st(0)")
    a.jmp_short("fin_next_lap")
    a.label("fin_laps_done")
    a.raw("DD D8", "fstp        st(0)")
    # The kart drives on, and at the start line the game would write the real time over the lap
    # (0x4306D8, while laps < 3): a kart close behind then had a time that does not fit its place.
    a.raw("C7 86 %s 03 00 00 00" % _le(CAR_LAPS), "mov         dword ptr [esi+%08Xh],3" % CAR_LAPS)
    # behind the kart in front: what is missing and FINISH_GAP (the game: up to a second at random;
    # in a close field that pushed every kart behind it too)
    total()
    a.raw("D8 6C 24 08", "fsubr       dword ptr [esp+8]")
    a.raw("D9 E4", "ftst")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "fin_behind")
    a.raw("DD D8", "fstp        st(0)")
    a.jmp_short("fin_total")
    a.label("fin_behind")
    gap = struct.unpack("<I", struct.pack("<f", FINISH_GAP))[0]
    a.raw("68 " + _le(gap), "push        %s" % _imm(gap))
    a.raw("D8 04 24", "fadd        dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("D8 86 " + _le(CAR_LAP_TIMES + 8), "fadd        dword ptr [esi+%08Xh]" % (CAR_LAP_TIMES + 8))
    a.raw("D9 9E " + _le(CAR_LAP_TIMES + 8), "fstp        dword ptr [esi+%08Xh]" % (CAR_LAP_TIMES + 8))
    a.label("fin_total")
    total()
    a.raw("D9 5C 24 08", "fstp        dword ptr [esp+8]")
    a.jmp("fin_kart")
    a.label("fin_end")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_finish_order(a, total):
    # The karts that are through come first in the race order, as they crossed the line (in one
    # frame: by progress). The game cuts each lap to hundredths, so a kart over the line in the same
    # frame or the next can have a total 0.01..0.03 s below the one in front, and the list said the
    # 15th was faster than the 14th. A computer kart FINISH_SLACK or more below the kart in front
    # gets the difference and FINISH_LIFT on its last lap; a human kart keeps its time and moves up
    # past every kart with a longer one. The sort then writes the places again. model.finish_order.
    # ebx = i, edx = the race order, ecx = the cars, esi = the kart at i, edi = the one in front.
    slack = struct.unpack("<I", struct.pack("<f", FINISH_SLACK))[0]
    lift = struct.unpack("<I", struct.pack("<f", FINISH_LIFT))[0]
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("fin_ord_next")
    a.raw("43", "inc         ebx")
    a.label("fin_ord")
    a.raw("8B 45 14", "mov         eax,dword ptr [ebp+14h]")
    a.raw("8B 4D 10", "mov         ecx,dword ptr [ebp+10h]")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("C1 F8 02", "sar         eax,2")
    a.raw("3B D8", "cmp         ebx,eax")
    a.jcc_near("jge", "fin_ord_done")
    a.raw("8B 55 38", "mov         edx,dword ptr [ebp+38h]")
    a.raw("8B 04 9A", "mov         eax,dword ptr [edx+ebx*4]")
    a.raw("8B 34 81", "mov         esi,dword ptr [ecx+eax*4]")
    a.raw("83 BE %s 03" % _le(CAR_LAPS), "cmp         dword ptr [esi+%08Xh],3" % CAR_LAPS)
    a.jcc_near("jl", "fin_ord_done")
    a.raw("8B 44 9A FC", "mov         eax,dword ptr [edx+ebx*4-4]")
    a.raw("8B 3C 81", "mov         edi,dword ptr [ecx+eax*4]")
    a.raw("D9 87 " + _le(CAR_LAP_TIMES + 8), "fld         dword ptr [edi+%08Xh]" % (CAR_LAP_TIMES + 8))
    a.raw("D8 87 " + _le(CAR_LAP_TIMES + 4), "fadd        dword ptr [edi+%08Xh]" % (CAR_LAP_TIMES + 4))
    a.raw("D8 87 " + _le(CAR_LAP_TIMES), "fadd        dword ptr [edi+%08Xh]" % CAR_LAP_TIMES)
    total()
    a.raw("DE E9", "fsubp       st(1),st")                 # the one in front - this one
    a.raw("68 " + _le(slack), "push        %s" % _imm(slack))
    a.raw("D8 14 24", "fcom        dword ptr [esp]")
    a.raw("58", "pop         eax")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "fin_ord_ok")
    a.raw("80 BE %s 00" % _le(CAR_HUMAN), "cmp         byte ptr [esi+%08Xh],0" % CAR_HUMAN)
    a.jcc_short("jne", "fin_ord_up")
    a.raw("68 " + _le(lift), "push        %s" % _imm(lift))
    a.raw("D8 04 24", "fadd        dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("D8 86 " + _le(CAR_LAP_TIMES + 8), "fadd        dword ptr [esi+%08Xh]" % (CAR_LAP_TIMES + 8))
    a.raw("D9 9E " + _le(CAR_LAP_TIMES + 8), "fstp        dword ptr [esi+%08Xh]" % (CAR_LAP_TIMES + 8))
    a.jmp("fin_ord_next")
    a.label("fin_ord_ok")
    a.raw("DD D8", "fstp        st(0)")
    a.jmp("fin_ord_next")
    a.label("fin_ord_up")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B 44 9A FC", "mov         eax,dword ptr [edx+ebx*4-4]")
    a.raw("8B 0C 9A", "mov         ecx,dword ptr [edx+ebx*4]")
    a.raw("89 4C 9A FC", "mov         dword ptr [edx+ebx*4-4],ecx")
    a.raw("89 04 9A", "mov         dword ptr [edx+ebx*4],eax")
    a.raw("4B", "dec         ebx")
    a.jcc_near("jne", "fin_ord")
    a.jmp("fin_ord_next")
    a.label("fin_ord_done")
    a.raw("8B CD", "mov         ecx,ebp")
    a.call(RACE_SORT)
