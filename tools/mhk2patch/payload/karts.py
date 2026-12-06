"""More karts in a race (issue #16, test builds only: patch_200cc.py --karts N).

The game races 7 karts. Its car list grows as needed, but some arrays have room for 7: the
planners of the computer karts in GameMK2 (+E8h), and in GameParameters the character and the
strength of each slot (+58h, +218h) and the karts of the 7 ranks at the race end (+1A8h). The
planners move to the planner array (KARTS_MAX of them); a kart number of 7 and up drives as a copy of a slot
of the game (kart_slot, the same rule as model.kart_slot); the race end lists the 7 karts of the
game's slots in their order, so the championship's points and pages stay as they are.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *


def t_cmp_imm8(a, target, value):            # cmp dword ptr [ebp+disp],imm8
    disp = tdisp(a, target)
    a.raw("83 BD %s %02X" % (_le(disp), value), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(value)))


def pl_access(a, label, hex_op, reg_field, index_reg, text):
    """A routine `op reg,[km_planners + index*4]` (or the store), for a site that used GameMK2+E8h."""
    sib = {"ebx": 0x9D, "ecx": 0x8D, "edi": 0xBD}[index_reg]
    disp = tdisp(a, "km_planners")
    a.label(label)
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("%s %02X %02X %s" % (hex_op, 0x84 | reg_field << 3, sib, _le(disp)),
          text % ("[ebp+%s*4+%08Xh]" % (index_reg, disp)))
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")


def emit_more_karts(a, karts):
    """The routines of the sites in sites.py (only built with --karts)."""
    assert KARTS_STOCK < karts <= KARTS_MAX
    # kart_slot: eax = the kart number -> eax = the slot of the game it drives as, all other
    # registers kept. Slots 0..6 stay; above, the computer karts' slots repeat:
    # humans + (kart - humans) % (7 - humans).
    a.label("kart_slot")
    a.raw("83 F8 07", "cmp         eax,7")
    a.jcc_short("jb", "kart_slot_done")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "ecx", "km_humans")
    a.raw("5D", "pop         ebp")
    a.raw("8D 51 FF", "lea         edx,[ecx-1]")
    a.raw("83 FA 01", "cmp         edx,1")
    a.jcc_short("jbe", "kart_slot_h")
    a.raw("B9 01 00 00 00", "mov         ecx,1")            # not set: one player
    a.label("kart_slot_h")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("51", "push        ecx")
    a.raw("F7 D9", "neg         ecx")
    a.raw("83 C1 07", "add         ecx,7")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("59", "pop         ecx")
    a.raw("8D 04 0A", "lea         eax,[edx+ecx]")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.label("kart_slot_done")
    a.raw("C3", "ret")

    # Race start, per kart (0x409833, edi = kart number, [esp+1Ch] = GameMK2 at the site): keeps
    # the number of human players, returns eax = the character of the kart's slot.
    a.label("kart_char")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 44 24 24", "mov         eax,dword ptr [esp+24h]")
    a.raw("8B 40 %02X" % GAMEMK2_HUMANS, "mov         eax,dword ptr [eax+%s]" % _imm(GAMEMK2_HUMANS))
    t_mem(a, "89", 0, "km_humans", "mov         dword ptr %s,eax")
    t_cmp_imm8(a, "km_veh", 0)
    a.jcc_short("jne", "kart_char_veh")
    t_store(a, "km_veh", 1)
    a.call("kart_veh_install")
    a.label("kart_char_veh")
    a.raw("5D", "pop         ebp")
    a.raw("8B C7", "mov         eax,edi")
    a.call("kart_slot")
    a.raw("50", "push        eax")
    a.call(GP_GET)
    a.raw("59", "pop         ecx")
    a.raw("8B 44 88 %02X" % GP_SLOT_CHAR, "mov         eax,dword ptr [eax+ecx*4+%s]" % _imm(GP_SLOT_CHAR))
    a.raw("C3", "ret")

    # The computer kart's strength (0x43A488, 0x43A5A6; ecx = car, eax = GameParameters kept):
    # edx = the slot of its kart number.
    a.label("kart_strength")
    a.raw("8B 91 " + _le(CAR_KART_NUMBER), "mov         edx,dword ptr [ecx+%08Xh]" % CAR_KART_NUMBER)
    a.raw("83 FA 07", "cmp         edx,7")
    a.jcc_short("jb", "kart_strength_done")
    a.raw("50", "push        eax")
    a.raw("8B C2", "mov         eax,edx")
    a.call("kart_slot")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("58", "pop         eax")
    a.label("kart_strength_done")
    a.raw("C3", "ret")

    # The championship grid (0x40650D, ebx = place on the grid, eax = GameParameters, [esp+10h]
    # at the site = 1FCh + 4 * place): places 0..6 take the kart of the game's grid order
    # (GameParameters+1FCh, 7 of them), the copies line up behind in the order of their numbers.
    a.label("kart_grid")
    a.raw("83 FB 07", "cmp         ebx,7")
    a.jcc_short("jae", "kart_grid_copy")
    a.raw("8B 4C 24 14", "mov         ecx,dword ptr [esp+14h]")
    a.raw("8B 34 08", "mov         esi,dword ptr [eax+ecx]")
    a.raw("C3", "ret")
    a.label("kart_grid_copy")
    a.raw("8B F3", "mov         esi,ebx")
    a.raw("C3", "ret")

    # The kart sheet (0x42FF65, esi = car): eax = the slot, so a copy has its slot's colour
    # (CART_sheet2..7.bmp; there are no more).
    a.label("kart_sheet")
    a.raw("8B 86 " + _le(CAR_KART_NUMBER), "mov         eax,dword ptr [esi+%08Xh]" % CAR_KART_NUMBER)
    a.jmp("kart_slot")

    # The human players' input object has one byte per kart at +48h, for kart numbers 0..6
    # (0x431F89, esi = car): no byte for the others. Leaves edi = kart number, eax = the object.
    a.label("kart_flag")
    a.raw("8B BE " + _le(CAR_KART_NUMBER), "mov         edi,dword ptr [esi+%08Xh]" % CAR_KART_NUMBER)
    a.call(PLAYER_FLAGS_GET)
    a.raw("83 FF 07", "cmp         edi,7")
    a.jcc_short("jae", "kart_flag_done")
    a.raw("C6 44 38 48 00", "mov         byte ptr [eax+edi+48h],0")
    a.label("kart_flag_done")
    a.raw("C3", "ret")

    # GameMK2's planners [7] at +E8h -> km_planners [KARTS_MAX]
    pl_access(a, "pl_set_edi_eax", "89", 0, "edi", "mov         dword ptr %s,eax")
    pl_access(a, "pl_get_edi_edx", "8B", 2, "edi", "mov         edx,dword ptr %s")
    pl_access(a, "pl_get_ecx_ecx", "8B", 1, "ecx", "mov         ecx,dword ptr %s")
    pl_access(a, "pl_get_ebx_eax", "8B", 0, "ebx", "mov         eax,dword ptr %s")
    pl_access(a, "pl_set_ebx_eax", "89", 0, "ebx", "mov         dword ptr %s,eax")
    pl_access(a, "pl_get_ebx_ecx", "8B", 1, "ebx", "mov         ecx,dword ptr %s")
    for reg, code in (("ebx", 0x9D), ("edi", 0xBD)):
        a.label("pl_base_" + reg)
        a.raw("55", "push        ebp")
        a.call("tune_base")
        disp = tdisp(a, "km_planners")
        a.raw("8D %02X %s" % (code, _le(disp)), "lea         %s,[ebp+%08Xh]" % (reg, disp))
        a.raw("5D", "pop         ebp")
        a.raw("C3", "ret")
    a.label("pl_clear")                                     # race start: no planners yet
    a.raw("60", "pushad")
    a.call("tune_base")
    t_lea(a, "edi", "km_planners")
    a.raw("B9 " + _le(KARTS_MAX), "mov         ecx,%s" % _imm(KARTS_MAX))
    a.raw("33 C0", "xor         eax,eax")
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Race end of a championship (jump from 0x40760B, ecx = GameParameters, back to 0x40765E):
    # the karts of the 7 ranks, only the game's slots 0..6, in the order of the race.
    a.label("kart_ranks")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call(RACE_GET)
    a.raw("8B 68 14", "mov         ebp,dword ptr [eax+14h]")
    a.raw("2B 68 10", "sub         ebp,dword ptr [eax+10h]")
    a.raw("C1 FD 02", "sar         ebp,2")                   # the number of karts
    a.raw("33 DB", "xor         ebx,ebx")
    a.raw("33 FF", "xor         edi,edi")
    a.label("kart_ranks_loop")
    a.raw("83 FF 07", "cmp         edi,7")
    a.jcc_short("jae", "kart_ranks_done")
    a.raw("3B DD", "cmp         ebx,ebp")
    a.jcc_short("jae", "kart_ranks_done")
    a.raw("53", "push        ebx")
    a.call(RACE_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(RACE_KART_AT_RANK)
    a.raw("83 F8 07", "cmp         eax,7")
    a.jcc_short("jae", "kart_ranks_next")                 # a copy: not in the lists
    a.raw("89 84 BE " + _le(GP_RANK_KART), "mov         dword ptr [esi+edi*4+%08Xh],eax" % GP_RANK_KART)
    a.raw("47", "inc         edi")
    a.label("kart_ranks_next")
    a.raw("43", "inc         ebx")
    a.jmp_short("kart_ranks_loop")
    a.label("kart_ranks_done")
    a.raw("61", "popad")
    a.jmp(RACE_END_RANKS_BACK)
    emit_crash_log(a)


def emit_crash_log(a):
    """Test aid: a vectored exception handler that writes the first KART_VEH_MAX exceptions of
    the system (code C0000000h and up) to log.txt, with the registers and 16 dwords of the stack;
    the game itself closes without a word on a crash. Installed at the first race start."""
    a.label("kart_veh_install")                         # ebp = tune_T
    a.raw("60", "pushad")
    t_lea(a, "eax", "upd_kernel32")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_LOADLIBRARY)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_veh_none")
    t_lea(a, "ecx", "kart_veh_name")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_GETPROCADDRESS)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_veh_none")
    t_lea(a, "ecx", "kart_veh")
    a.raw("51", "push        ecx")
    a.raw("6A 01", "push        1")
    a.raw("FF D0", "call        eax")                     # AddVectoredExceptionHandler(1, kart_veh)
    a.label("kart_veh_none")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    a.label("kart_veh")                                 # stdcall (EXCEPTION_POINTERS*)
    a.raw("60", "pushad")
    a.raw("8B 74 24 24", "mov         esi,dword ptr [esp+24h]")
    a.raw("8B 1E", "mov         ebx,dword ptr [esi]")       # the record
    a.raw("8B 76 04", "mov         esi,dword ptr [esi+4]")  # the context
    a.raw("81 3B 00 00 00 C0", "cmp         dword ptr [ebx],0C0000000h")
    a.jcc_near("jb", "kart_veh_pass")
    a.call("tune_base")
    t_cmp_imm8(a, "km_veh_n", KART_VEH_MAX)
    a.jcc_near("jae", "kart_veh_pass")
    t_mem(a, "FF", 0, "km_veh_n", "inc         dword ptr %s")
    for off in (0xC4, 0xB4, 0x9C, 0xA0, 0xA4, 0xA8, 0xAC, 0xB0):   # esp ebp edi esi ebx edx ecx eax
        a.raw("FF B6 " + _le(off), "push        dword ptr [esi+%08Xh]" % off)
    a.raw("FF 73 18", "push        dword ptr [ebx+18h]")       # the address read or written
    a.raw("FF B6 B8 00 00 00", "push        dword ptr [esi+000000B8h]")   # eip
    a.raw("FF 33", "push        dword ptr [ebx]")           # the code
    t_lea(a, "eax", "kart_veh_fmt")
    a.raw("50", "push        eax")
    a.call(LOG_PRINTF)
    a.raw("83 C4 30", "add         esp,30h")
    a.raw("8B BE C4 00 00 00", "mov         edi,dword ptr [esi+000000C4h]")
    a.raw("B9 10 00 00 00", "mov         ecx,10h")
    a.label("kart_veh_stack")                           # 16 dwords of the stack, last first
    a.raw("FF 74 8F FC", "push        dword ptr [edi+ecx*4-4]")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "kart_veh_stack")
    t_lea(a, "eax", "kart_veh_stk")
    a.raw("50", "push        eax")
    a.call(LOG_PRINTF)
    a.raw("83 C4 44", "add         esp,44h")
    a.label("kart_veh_pass")
    a.raw("61", "popad")
    a.raw("33 C0", "xor         eax,eax")                 # EXCEPTION_CONTINUE_SEARCH
    a.raw("C2 04 00", "ret         4")
    a.label("kart_veh_name")
    a.data(b"AddVectoredExceptionHandler\0", "'AddVectoredExceptionHandler'")
    a.label("kart_veh_fmt")
    a.data(b"KARTS exception %08X at %08X addr %08X eax %08X ecx %08X edx %08X ebx %08X esi %08X "
           b"edi %08X ebp %08X esp %08X\n\0", "the crash line")
    a.label("kart_veh_stk")
    a.data(b"KARTS stack" + b" %08X" * 16 + b"\n\0", "the stack line")
