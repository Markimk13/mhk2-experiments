"""The achievements of the settings of "Gegner" (1.14, #41 point 6): Hundert gegen 49 at the trophy
page, Kopf an Kopf, Profis and David gegen Goliath at a race won. The Python mirrors are
model.ach_hundred, ach_rival, ach_pros and ach_david.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *


def emit_gegner_ach(a):
    """Hundert gegen 49 (ach_hundred, from trophy_build) and the achievements of a race won against
    computer karts (ach_gegner, from st_finish)."""
    # A championship won, once (trophy_build after the count; ebx = GameParameters, ebp = tune_T):
    # Hundert gegen 49 when it was 250 cc with one player and 49 computer karts, player 1 (kart 0)
    # has HUNDRED_POINTS, and the other settings of "Gegner" are stock (ch_opp_stock). Keeps all
    # registers.
    a.label("ach_hundred")
    a.raw("60", "pushad")
    a.raw("83 7B 10 %02X" % ACH_CLASS, "cmp         dword ptr [ebx+10h],%s" % _imm(ACH_CLASS))
    a.jcc_short("jne", "ach_hundred_done")
    a.call("kart_h")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("jne", "ach_hundred_done")                # two players
    t_mov(a, "eax", "km_n")
    a.raw("83 F8 %02X" % (ACH_OPP + 1), "cmp         eax,%s" % _imm(ACH_OPP + 1))
    a.jcc_short("jne", "ach_hundred_done")
    t_mov(a, "eax", "km_pts")                             # kart 0's points
    a.raw("83 F8 %02X" % HUNDRED_POINTS, "cmp         eax,%s" % _imm(HUNDRED_POINTS))
    a.jcc_short("jl", "ach_hundred_done")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("ch_opp_stock")
    a.jcc_short("jne", "ach_hundred_done")                # Tempo, a character's Tempo, a character off, a size
    st_unlock_id(a, "hundred49")
    a.label("ach_hundred_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Player 1 won a race against computer karts (st_finish; ebx = GameParameters, ebp = tune_T).
    # Keeps all registers. esi = the human players (kart_h), edi = the computer karts (km_n - esi).
    a.label("ach_gegner")
    a.raw("60", "pushad")
    a.call("kart_h")
    a.raw("8B F0", "mov         esi,eax")
    t_mov(a, "edi", "km_n")
    a.raw("2B F8", "sub         edi,eax")
    # Kopf an Kopf: exactly one computer kart (kart number esi), at TEMPO_MAX and improved: with
    # "Pro Fahrer" its character's (km_char) columns, else the rows "Tempo" and "Verbesserte Gegner"
    # (the one computer kart is the first: 1 is enough; a save without STD_MARK has neither)
    a.raw("83 FF 01", "cmp         edi,1")
    a.jcc_short("jne", "ach_gegner_rival_done")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("opp_perchar")
    a.jcc_short("jne", "ach_gegner_rival_rows")
    disp = tdisp(a, "km_char")
    a.raw("0F B6 84 35 " + _le(disp), "movzx       eax,byte ptr [ebp+esi+%08Xh]" % disp)
    a.raw("81 BC 83 %s %s" % (_le(CHAR_TEMPO_VALUES), _le(TEMPO_MAX)),
          "cmp         dword ptr [ebx+eax*4+%08Xh],%s" % (CHAR_TEMPO_VALUES, _imm(TEMPO_MAX)))
    a.jcc_short("jne", "ach_gegner_rival_done")
    a.raw("83 BC 83 %s 00" % _le(CHAR_SMART_VALUES), "cmp         dword ptr [ebx+eax*4+%08Xh],0" % CHAR_SMART_VALUES)
    a.jcc_short("je", "ach_gegner_rival_done")
    a.jmp_short("ach_gegner_rival")
    a.label("ach_gegner_rival_rows")
    t_tour(a, TOUR_OPP)
    a.jcc_short("jb", "ach_gegner_rival_done")
    a.raw("81 BB %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("jne", "ach_gegner_rival_done")
    a.raw("81 BB %s %s" % (_le(OPP_VALUE), _le(TEMPO_MAX)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (OPP_VALUE, _imm(TEMPO_MAX)))
    a.jcc_short("jne", "ach_gegner_rival_done")
    a.raw("83 BB %s 01" % _le(NEW_VALUE), "cmp         dword ptr [ebx+%08Xh],1" % NEW_VALUE)
    a.jcc_short("jl", "ach_gegner_rival_done")
    a.label("ach_gegner_rival")
    st_unlock_id(a, "rival200")
    a.label("ach_gegner_rival_done")
    # Profis: 250 cc, 49 computer karts, "Pro Fahrer" on and the preset CHARS_PROS of "Fahrer"
    a.raw("83 7B 10 %02X" % ACH_CLASS, "cmp         dword ptr [ebx+10h],%s" % _imm(ACH_CLASS))
    a.jcc_short("jne", "ach_gegner_pros_done")
    a.raw("83 FF %02X" % ACH_OPP, "cmp         edi,%s" % _imm(ACH_OPP))
    a.jcc_short("jne", "ach_gegner_pros_done")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("opp_perchar")
    a.jcc_short("jne", "ach_gegner_pros_done")
    a.raw("83 BB %s %02X" % (_le(CHARS_PRESET_VALUE), CHARS_PROS),
          "cmp         dword ptr [ebx+%08Xh],%s" % (CHARS_PRESET_VALUE, _imm(CHARS_PROS)))
    a.jcc_short("jne", "ach_gegner_pros_done")
    st_unlock_id(a, "pros")
    a.label("ach_gegner_pros_done")
    # David gegen Goliath: the sizes count in this race (km_szon), at least DAVID_MIN computer
    # karts, kart 0 (player 1) at DAVID_DU, each computer kart (esi .. km_n - 1) at DAVID_OPP
    t_mov(a, "eax", "km_szon")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ach_gegner_done")
    a.raw("83 FF %02X" % DAVID_MIN, "cmp         edi,%s" % _imm(DAVID_MIN))
    a.jcc_short("jl", "ach_gegner_done")
    disp = tdisp(a, "km_size")
    a.raw("0F B6 85 " + _le(disp), "movzx       eax,byte ptr [ebp+%08Xh]" % disp)
    a.raw("83 F8 %02X" % DAVID_DU, "cmp         eax,%s" % _imm(DAVID_DU))
    a.jcc_short("jne", "ach_gegner_done")
    a.raw("8B CE", "mov         ecx,esi")
    a.label("ach_gegner_david_next")
    a.raw("0F B6 84 0D " + _le(disp), "movzx       eax,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("3D " + _le(DAVID_OPP), "cmp         eax,%s" % _imm(DAVID_OPP))
    a.jcc_short("jne", "ach_gegner_done")
    a.raw("41", "inc         ecx")
    t_mem(a, "3B", 1, "km_n", "cmp         ecx,dword ptr %s")
    a.jcc_short("jl", "ach_gegner_david_next")
    st_unlock_id(a, "david")
    a.label("ach_gegner_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")
