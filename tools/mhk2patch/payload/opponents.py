"""The computer karts: their AI tables and "Tempo" in the new classes, the throttle sense,
the power-up rate, and the championship page with the button "Gegner".
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def champ_step(a, frm, to, label):               # from item `frm`: the game steps on from `to`
    a.raw("B8 " + _le(to), "mov         eax,%s" % _imm(to))
    a.raw("83 FF %02X" % frm, "cmp         edi,%s" % _imm(frm))
    a.jcc_short("je", label)


def emit_tempo(a):
    """The computer karts in the new classes: the AI tables of 150 cc (ai_class_clamp), their
    "Tempo" (opp_tempo) and the throttle it gives (ai_throttle)."""
    # -- computer karts: per-level AI tables only exist for 3 classes ----------
    # (reached through the retargeted `call LevelSettings::Instance`; edi = class)
    a.label("ai_class_clamp")
    a.raw("83 FF 02", "cmp         edi,2")
    a.jcc_short("jbe", "ai_class_clamp_ok")
    a.raw("BF 02 00 00 00", "mov         edi,2")
    a.label("ai_class_clamp_ok")
    a.jmp(LS_GET)

    # The computer karts' "Tempo" for this race, in percent: the value of the page "Gegner", or
    # for "Standard" (and for a save without the marker) the class's own. Returns eax, keeps
    # every other register.
    a.label("opp_tempo")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", GP_POINTER)
    a.raw("51", "push        ecx")
    a.raw("8B 88 " + _le(OPP_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % OPP_VALUE)
    t_tour(a, TOUR_OPP)                           # a setting the walkthrough has not opened counts as the game's
    a.jcc_short("jb", "opp_tempo_class")
    a.raw("81 B8 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("jne", "opp_tempo_class")
    a.raw("83 F9 %02X" % (OPP_STANDARD & 0xFF), "cmp         ecx,%s" % _imm(OPP_STANDARD))
    a.jcc_short("jne", "opp_tempo_done")
    a.label("opp_tempo_class")
    a.raw("8B 48 10", "mov         ecx,dword ptr [eax+10h]")                 # class
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_short("jbe", "opp_tempo_table")
    a.raw("33 C9", "xor         ecx,ecx")
    a.jmp_short("opp_tempo_done")
    a.label("opp_tempo_table")
    disp = tdisp(a, "opp_class_tempo")
    a.raw("0F BE 8C 0D " + _le(disp), "movsx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.label("opp_tempo_done")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # In place of the computer kart's "throttle factor * strength of this kart" (st0 = factor,
    # the strength is [eax+edx*4+54h]; the next instruction loads eax): the throttle t becomes
    # t + (1 - t) * g, below 0 t + t * g, g = "Tempo" in hundredths (see AI_CATCHUP). Keeps ecx, edx.
    a.label("ai_throttle")
    a.raw("D8 4C 90 54", "fmul        dword ptr [eax+edx*4+54h]")      # displaced
    a.raw("51", "push        ecx")
    a.raw("8B 4E 10", "mov         ecx,dword ptr [esi+10h]")                 # this kart's "Tempo"
    a.call("opp_tempo_car")
    a.raw("59", "pop         ecx")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ai_throttle_done")                                    # 0 %: as the game has it
    a.raw("6A 64", "push        64h")
    a.raw("50", "push        eax")
    a.jcc_short("jl", "ai_throttle_slower")                                  # (the pushes keep the flags)
    a.raw("D9 E8", "fld1")
    a.raw("D8 E1", "fsub        st,st(1)")                                   # 1 - t
    a.jmp_short("ai_throttle_mul")
    a.label("ai_throttle_slower")                 # below 0: t + t * g
    a.raw("D9 C0", "fld         st(0)")
    a.label("ai_throttle_mul")
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")
    a.raw("DA 74 24 04", "fidiv       dword ptr [esp+4]")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ai_throttle_done")
    a.raw("8B 46 10", "mov         eax,dword ptr [esi+10h]")                 # displaced
    a.raw("C3", "ret")


def emit_per_char(a):
    """The computer karts' values per kart (issue #41): with "Pro Figur" its character's "Tempo"
    and "Verbessert", else the rows of "Gegner" (opp_tempo_car, opp_tempo_veh, opp_smart; the
    character of a car, opp_car_char). The geometric driver asks opp_smart and opp_changed."""
    gp = tdisp(a, GP_POINTER)

    # Is "Pro Figur" on (anything but "Aus")? eax = GameParameters. Returns
    # "equal" if it is; keeps every register.
    a.label("opp_perchar")
    a.raw("81 B8 %s %s" % (_le(CHARS_MARK), _le(CHARS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_MARK, _imm(CHARS_MAGIC)))
    a.jcc_short("jne", "opp_perchar_done")
    assert PERCHAR_OFF == 0
    a.raw("83 B8 %s 00" % _le(PERCHAR_VALUE), "cmp         dword ptr [eax+%08Xh],0" % PERCHAR_VALUE)
    a.jcc_short("je", "opp_perchar_off")
    t_tour(a, TOUR_CHARS)
    a.jcc_short("jb", "opp_perchar_locked")
    a.raw("3B C0", "cmp         eax,eax")                                    # "equal": on
    a.raw("C3", "ret")
    a.label("opp_perchar_locked")
    a.raw("85 E4", "test        esp,esp")                                    # "not equal"
    a.raw("C3", "ret")
    a.label("opp_perchar_off")
    a.raw("83 B8 %s 01" % _le(PERCHAR_VALUE), "cmp         dword ptr [eax+%08Xh],1" % PERCHAR_VALUE)   # 0: "not equal"
    a.label("opp_perchar_done")
    a.raw("C3", "ret")

    # The character a car drives: eax = car -> eax = the character (0..6) its kart number got at
    # the race start (km_char, kart_pick: a copy as its slot, with "Pro Figur" the characters that
    # are on). Keeps the other registers.
    a.label("opp_car_char")
    a.raw("55", "push        ebp")
    a.raw("8B 80 " + _le(CAR_KART_NUMBER), "mov         eax,dword ptr [eax+%08Xh]" % CAR_KART_NUMBER)
    a.call("tune_base")
    a.raw("83 F8 %02X" % KARTS_MAX, "cmp         eax,%s" % _imm(KARTS_MAX))
    a.jcc_short("jb", "opp_car_char_kart")
    a.raw("33 C0", "xor         eax,eax")                                    # (no kart of the race)
    a.label("opp_car_char_kart")
    disp = tdisp(a, "km_char")
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # The class's own "Tempo" ("Standard"), in percent: OPP_CLASS_TEMPO. Returns eax; keeps the others.
    a.label("opp_std_tempo")
    a.raw("51", "push        ecx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 8D " + _le(gp), "mov         ecx,dword ptr [ebp+%08Xh]" % gp)
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")                 # class
    a.raw("33 C0", "xor         eax,eax")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_short("ja", "opp_std_tempo_done")
    disp = tdisp(a, "opp_class_tempo")
    a.raw("0F BE 84 0D " + _le(disp), "movsx       eax,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.label("opp_std_tempo_done")
    a.raw("5D", "pop         ebp")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # "Tempo" of one car, in percent: ecx = the car (or 0) -> eax. With "Pro Figur" its
    # character's ("Standard": the class's), else the row of "Gegner" (opp_tempo). Keeps the others.
    a.label("opp_tempo_car")
    a.raw("52", "push        edx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 85 " + _le(gp), "mov         eax,dword ptr [ebp+%08Xh]" % gp)
    a.call("opp_perchar")
    a.jcc_short("jne", "opp_tempo_car_all")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "opp_tempo_car_all")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B C1", "mov         eax,ecx")
    a.call("opp_car_char")
    a.raw("83 BA %s %02X" % (_le(CHARS_PRESET_VALUE), CHARS_EQUAL),
          "cmp         dword ptr [edx+%08Xh],%s" % (CHARS_PRESET_VALUE, _imm(CHARS_EQUAL)))
    a.jcc_short("jne", "opp_tempo_car_rows")
    disp = tdisp(a, "km_eqt")                                                # "Gleich schnell": this race's (chars_equal)
    a.raw("8B 84 85 " + _le(disp), "mov         eax,dword ptr [ebp+eax*4+%08Xh]" % disp)
    a.jmp_short("opp_tempo_car_done")
    a.label("opp_tempo_car_rows")
    a.raw("8B 84 82 " + _le(CHAR_TEMPO_VALUES), "mov         eax,dword ptr [edx+eax*4+%08Xh]" % CHAR_TEMPO_VALUES)
    a.raw("83 F8 %02X" % (OPP_STANDARD & 0xFF), "cmp         eax,%s" % _imm(OPP_STANDARD))
    a.jcc_short("jne", "opp_tempo_car_done")
    a.call("opp_std_tempo")
    a.jmp_short("opp_tempo_car_done")
    a.label("opp_tempo_car_all")
    a.call("opp_tempo")
    a.label("opp_tempo_car_done")
    a.raw("5D", "pop         ebp")
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")

    # "Tempo" of the kart of a vehicle (the force function: edi = vehicle) -> eax. With "Pro Figur"
    # the car is looked up in the race's car list (race +10h .. +14h, car+44h = its vehicle).
    # Keeps the other registers.
    a.label("opp_tempo_veh")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 85 " + _le(gp), "mov         eax,dword ptr [ebp+%08Xh]" % gp)
    a.call("opp_perchar")
    a.jcc_short("jne", "opp_tempo_veh_all")
    t_mov(a, "edx", RACE_POINTER)
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "opp_tempo_veh_all")
    a.raw("8B 4A 10", "mov         ecx,dword ptr [edx+10h]")
    a.raw("8B 52 14", "mov         edx,dword ptr [edx+14h]")
    a.label("opp_tempo_veh_next")
    a.raw("3B CA", "cmp         ecx,edx")
    a.jcc_short("jae", "opp_tempo_veh_all")
    a.raw("8B 01", "mov         eax,dword ptr [ecx]")
    a.raw("83 C1 04", "add         ecx,4")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "opp_tempo_veh_next")
    a.raw("3B 78 44", "cmp         edi,dword ptr [eax+44h]")
    a.jcc_short("jne", "opp_tempo_veh_next")
    a.raw("8B C8", "mov         ecx,eax")
    a.call("opp_tempo_car")
    a.jmp_short("opp_tempo_veh_done")
    a.label("opp_tempo_veh_all")
    a.call("opp_tempo")
    a.label("opp_tempo_veh_done")
    a.raw("5D", "pop         ebp")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # Does this car drive the learned way (the geometric driver's mode 2)? eax = car -> eax = 1 or
    # 0. With "Pro Figur" its character's "Verbessert"; else "Verbesserte Gegner" N counts the
    # computer slots: slot - humans + 1 <= N (a human's kart after the finish counts as 1, a copy
    # as its slot; model.opp_smart). Keeps the other registers.
    a.label("opp_smart")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("55", "push        ebp")
    a.raw("8B C8", "mov         ecx,eax")
    a.call("tune_base")
    a.raw("8B 95 " + _le(gp), "mov         edx,dword ptr [ebp+%08Xh]" % gp)
    a.raw("8B C2", "mov         eax,edx")
    a.call("opp_perchar")
    a.jcc_short("jne", "opp_smart_simple")
    a.raw("8B C1", "mov         eax,ecx")
    a.call("opp_car_char")
    a.raw("8B 84 82 " + _le(CHAR_SMART_VALUES), "mov         eax,dword ptr [edx+eax*4+%08Xh]" % CHAR_SMART_VALUES)
    a.jmp_short("opp_smart_done")
    a.label("opp_smart_simple")
    a.raw("33 C0", "xor         eax,eax")
    t_tour(a, TOUR_OPP)
    a.jcc_short("jb", "opp_smart_done")
    a.raw("81 BA %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [edx+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("jne", "opp_smart_done")
    a.raw("8B 81 " + _le(CAR_KART_NUMBER), "mov         eax,dword ptr [ecx+%08Xh]" % CAR_KART_NUMBER)
    a.call("kart_slot")
    a.raw("8B C8", "mov         ecx,eax")
    a.call("kart_h")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("41", "inc         ecx")                                           # the computer slot, 1..
    a.raw("83 F9 01", "cmp         ecx,1")
    a.jcc_short("jge", "opp_smart_count")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.label("opp_smart_count")
    a.raw("3B 8A " + _le(NEW_VALUE), "cmp         ecx,dword ptr [edx+%08Xh]" % NEW_VALUE)
    a.raw("B8 00 00 00 00", "mov         eax,0")                              # (keeps the flags)
    a.jcc_short("jg", "opp_smart_done")
    a.raw("40", "inc         eax")
    a.label("opp_smart_done")
    a.raw("5D", "pop         ebp")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # Is row eax hidden on the page "Gegner" ("Tempo" and "Verbesserte Gegner" while "Pro Figur" is
    # on, OPP_HIDDEN_ROWS)? Returns "equal" if it is; keeps every register.
    # "Items" (#43 point 3): "Spezial-Items" while "Pro Item" is on (ITEMS_HIDDEN_ROW).
    assert OPP_HIDDEN_ROWS == (ROW_OPP, ROW_NEW)
    # The rows the walkthrough has not opened yet are hidden too.
    # The edit page of the tuning class: the rows behind TOUR_EDIT_ROWS until its last step.
    a.label("opp_hidden")
    a.raw("83 F8 %02X" % TOUR_EDIT_ROWS, "cmp         eax,%s" % _imm(TOUR_EDIT_ROWS))
    a.jcc_short("jle", "opp_hidden_tuned")
    a.raw("83 F8 %02X" % ROW_GRAVITY, "cmp         eax,%s" % _imm(ROW_GRAVITY))
    a.jcc_short("jg", "opp_hidden_tuned")
    t_tour(a, TOUR_TUNE_ALL)
    a.jmp("opp_hidden_step")
    a.label("opp_hidden_tuned")
    for row, step in ((ROW_KARTS, TOUR_KARTS), (ROW_STARTPOS, TOUR_KARTS), (ROW_PERCHAR, TOUR_CHARS),
                      (ROW_ITEM_PERITEM, TOUR_PERITEM), *((row, TOUR_CHARS) for row in RESET_ROWS)):
        a.raw("83 F8 %02X" % row, "cmp         eax,%s" % _imm(row))
        a.jcc_short("jne", "opp_hidden_not%d" % row)
        t_tour(a, step)
        a.jmp("opp_hidden_step")
        a.label("opp_hidden_not%d" % row)
    # The grid of "Items": "Spezial" once the variants are open (their page has the chances).
    a.raw("83 F8 %02X" % (ROW_ITEM_CELL0 + ITEMS_N), "cmp         eax,%s" % _imm(ROW_ITEM_CELL0 + ITEMS_N))
    a.jcc_short("jb", "opp_hidden_cells")
    a.raw("83 F8 %02X" % (ROW_ITEM_CELL0 + 2 * ITEMS_N), "cmp         eax,%s" % _imm(ROW_ITEM_CELL0 + 2 * ITEMS_N))
    a.jcc_short("jae", "opp_hidden_cells")
    t_tour(a, TOUR_VARS)
    a.jcc_short("jb", "opp_hidden_shown")
    a.raw("3B C0", "cmp         eax,eax")
    a.raw("C3", "ret")
    a.label("opp_hidden_shown")
    a.raw("85 E4", "test        esp,esp")         # "not equal"
    a.raw("C3", "ret")
    a.label("opp_hidden_cells")
    a.raw("83 F8 %02X" % ITEMS_HIDDEN_ROW, "cmp         eax,%s" % _imm(ITEMS_HIDDEN_ROW))
    a.jcc_short("jne", "opp_hidden_opp")
    a.raw("50", "push        eax")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 85 " + _le(gp), "mov         eax,dword ptr [ebp+%08Xh]" % gp)
    a.call("items_peritem")
    a.raw("5D", "pop         ebp")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")
    a.label("opp_hidden_step")                    # "below" becomes "equal"
    a.raw("50", "push        eax")
    a.raw("1B C0", "sbb         eax,eax")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")
    a.label("opp_hidden_opp")
    a.raw("83 F8 %02X" % ROW_OPP, "cmp         eax,%s" % _imm(ROW_OPP))
    a.jcc_short("je", "opp_hidden_check")
    a.raw("83 F8 %02X" % ROW_NEW, "cmp         eax,%s" % _imm(ROW_NEW))
    a.jcc_short("jne", "opp_hidden_done")
    a.label("opp_hidden_check")
    a.raw("50", "push        eax")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 85 " + _le(gp), "mov         eax,dword ptr [ebp+%08Xh]" % gp)
    a.call("opp_perchar")
    a.raw("5D", "pop         ebp")
    a.raw("58", "pop         eax")
    a.label("opp_hidden_done")
    a.raw("C3", "ret")

    # Is a value of "Gegner" not as the game has it (the watch of the geometric driver runs then in
    # 50 to 150 cc too)? Returns eax = 1 or 0; keeps the other registers.
    a.label("opp_changed")
    a.raw("52", "push        edx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 95 " + _le(gp), "mov         edx,dword ptr [ebp+%08Xh]" % gp)
    a.raw("8B C2", "mov         eax,edx")
    a.call("opp_perchar")
    a.jcc_short("je", "opp_changed_yes")
    a.raw("33 C0", "xor         eax,eax")
    t_tour(a, TOUR_OPP)
    a.jcc_short("jb", "opp_changed_done")
    a.raw("81 BA %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [edx+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("jne", "opp_changed_done")
    a.raw("83 BA %s 00" % _le(NEW_VALUE), "cmp         dword ptr [edx+%08Xh],0" % NEW_VALUE)
    a.jcc_short("jne", "opp_changed_yes")
    a.raw("83 BA %s %02X" % (_le(OPP_VALUE), OPP_STANDARD & 0xFF),
          "cmp         dword ptr [edx+%08Xh],%s" % (OPP_VALUE, _imm(OPP_STANDARD)))
    a.jcc_short("je", "opp_changed_done")
    a.label("opp_changed_yes")
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.label("opp_changed_done")
    a.raw("5D", "pop         ebp")
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")


def emit_chars_equal(a):
    """"Gleich schnell" for this race's class or tuning values (chars_equal, model.equal_tempos)."""
    # At the race start (kart_char, kart 0): the tempo of each character into km_eqt. The values:
    # the class's (eq_class_vals, 50..250 cc) or the tuning values (class 5). Target: the highest
    # top speed of the seven at 100 % (tune_top_v). Each character: its goal is the target, or
    # EQ_WALL below its top speed at TEMPO_MAX if that is lower; its tempo the first from
    # EQ_TEMPO_MIN up whose top speed reaches the goal, TEMPO_MAX at most. Keeps every register.
    # Locals: +0 the values, +20h the values at a tempo (chars_eq_vals), +40h target, +48h goal,
    # +4Ch tempo; edi = the character.
    a.label("chars_equal")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("83 EC 50", "sub         esp,50h")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B 43 10", "mov         eax,dword ptr [ebx+10h]")                 # class
    a.raw("8D B3 " + _le(TUNE_VALUES), "lea         esi,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("je", "chars_equal_copy")                                    # the tuning class: its values
    a.jcc_short("jb", "chars_equal_class")
    a.raw("B8 04 00 00 00", "mov         eax,4")                             # (no class of the game: 250 cc)
    a.label("chars_equal_class")
    a.raw("6B C0 20", "imul        eax,eax,20h")
    disp = tdisp(a, "eq_class_vals")
    a.raw("8D B4 05 " + _le(disp), "lea         esi,[ebp+eax+%08Xh]" % disp)
    a.label("chars_equal_copy")
    a.raw("8B FC", "mov         edi,esp")
    a.raw("B9 08 00 00 00", "mov         ecx,8")
    a.raw("FC", "cld")
    a.raw("F3 A5", "rep movs    dword ptr es:[edi],dword ptr [esi]")
    a.raw("D9 EE", "fldz")
    a.raw("D9 5C 24 40", "fstp        dword ptr [esp+40h]")
    a.raw("33 FF", "xor         edi,edi")
    a.label("chars_equal_max")                                               # the target
    a.raw("8B D4", "mov         edx,esp")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("tune_top_v")
    a.raw("D8 54 24 40", "fcom        dword ptr [esp+40h]")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "chars_equal_less")
    a.raw("D9 54 24 40", "fst         dword ptr [esp+40h]")
    a.label("chars_equal_less")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHARS, "cmp         edi,%s" % _imm(CHARS))
    a.jcc_short("jb", "chars_equal_max")
    a.raw("33 FF", "xor         edi,edi")
    a.label("chars_equal_char")
    a.raw("B8 " + _le(TEMPO_MAX), "mov         eax,%s" % _imm(TEMPO_MAX))   # its goal
    a.raw("8D 5C 24 20", "lea         ebx,[esp+20h]")
    a.raw("8B F4", "mov         esi,esp")
    a.call("chars_eq_vals")
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("tune_top_v")
    t_mem(a, "D8", 4, "eq_wall", "fsub        dword ptr %s")
    a.raw("D8 54 24 40", "fcom        dword ptr [esp+40h]")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "chars_equal_goal")                                   # below the target
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 44 24 40", "fld         dword ptr [esp+40h]")
    a.label("chars_equal_goal")
    a.raw("D9 5C 24 48", "fstp        dword ptr [esp+48h]")
    a.raw("C7 44 24 4C " + _le(EQ_TEMPO_MIN), "mov         dword ptr [esp+4Ch],%s" % _imm(EQ_TEMPO_MIN))
    a.label("chars_equal_try")                                               # its tempo
    a.raw("8B 44 24 4C", "mov         eax,dword ptr [esp+4Ch]")
    a.raw("81 F8 " + _le(TEMPO_MAX), "cmp         eax,%s" % _imm(TEMPO_MAX))
    a.jcc_short("jge", "chars_equal_found")
    a.raw("8D 5C 24 20", "lea         ebx,[esp+20h]")
    a.raw("8B F4", "mov         esi,esp")
    a.call("chars_eq_vals")
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("tune_top_v")
    a.raw("D8 5C 24 48", "fcomp       dword ptr [esp+48h]")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "chars_equal_reached")                                 # not below the goal
    a.raw("FF 44 24 4C", "inc         dword ptr [esp+4Ch]")
    a.jmp_short("chars_equal_try")
    a.label("chars_equal_reached")
    a.raw("8B 44 24 4C", "mov         eax,dword ptr [esp+4Ch]")
    a.label("chars_equal_found")
    disp = tdisp(a, "km_eqt")
    a.raw("89 84 BD " + _le(disp), "mov         dword ptr [ebp+edi*4+%08Xh],eax" % disp)
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHARS, "cmp         edi,%s" % _imm(CHARS))
    a.jcc_near("jb", "chars_equal_char")
    a.raw("83 C4 50", "add         esp,50h")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The values at tempo eax (model.equal_values): esi = the values, ebx = where to put them; the
    # gearing times 1 + OPP_SPEED_K (eax - 100) / 100 (fistp: rounded), the pull times eax / 100.
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("chars_eq_vals")
    a.raw("B9 07 00 00 00", "mov         ecx,7")
    a.label("chars_eq_vals_copy")
    a.raw("8B 14 8E", "mov         edx,dword ptr [esi+ecx*4]")
    a.raw("89 14 8B", "mov         dword ptr [ebx+ecx*4],edx")
    a.raw("49", "dec         ecx")
    a.jcc_short("jns", "chars_eq_vals_copy")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("8B 46 04", "mov         eax,dword ptr [esi+4]")                   # Motorkraft
    a.raw("0F AF C1", "imul        eax,ecx")
    a.raw("99", "cdq")
    a.raw("51", "push        ecx")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.raw("59", "pop         ecx")
    a.raw("89 43 04", "mov         dword ptr [ebx+4],eax")
    a.raw("83 E9 64", "sub         ecx,64h")                                 # Übersetzung
    a.raw("51", "push        ecx")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    t_mem(a, "D8", 1, "opp_speed_k", "fmul        dword ptr %s")
    t_mem(a, "D8", 0, "ch_one", "fadd        dword ptr %s")
    a.raw("DA 0E", "fimul       dword ptr [esi]")
    a.raw("DB 1B", "fistp       dword ptr [ebx]")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")


def emit_chars_sum(a):
    """The values of the line of "Gegner" with "Pro Figur" (opp_chars_sum, model.opp_chars_summary)."""
    # Over the characters of the computer karts (opp_chars_mask): eax = GameParameters -> eax = the
    # lowest "Tempo" ("Standard" as the class's own), ecx = the highest, edx = how many drive
    # improved; eax = OPP_STANDARD if each of them is on "Standard". Keeps the other registers.
    a.label("opp_chars_sum")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("6A 00", "push        0")                                     # [esp+4] a character on "Standard"
    a.call("opp_chars_mask")
    a.raw("50", "push        eax")                                      # [esp] the characters, one bit each
    a.raw("BE FF FF FF 7F", "mov         esi,7FFFFFFFh")                 # lowest
    a.raw("BF 00 00 00 80", "mov         edi,80000000h")                 # highest
    a.raw("33 D2", "xor         edx,edx")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("opp_chars_sum_next")
    a.raw("0F A3 0C 24", "bt          dword ptr [esp],ecx")
    a.jcc_short("jae", "opp_chars_sum_skip")                           # (carry clear: not among them)
    a.raw("03 94 8B " + _le(CHAR_SMART_VALUES), "add         edx,dword ptr [ebx+ecx*4+%08Xh]" % CHAR_SMART_VALUES)
    a.raw("8B 84 8B " + _le(CHAR_TEMPO_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % CHAR_TEMPO_VALUES)
    a.raw("83 F8 %02X" % (OPP_STANDARD & 0xFF), "cmp         eax,%s" % _imm(OPP_STANDARD))
    a.jcc_short("jne", "opp_chars_sum_value")
    a.raw("C7 44 24 04 01 00 00 00", "mov         dword ptr [esp+4],1")
    a.jmp_short("opp_chars_sum_skip")
    a.label("opp_chars_sum_value")
    a.call("opp_chars_minmax")
    a.label("opp_chars_sum_skip")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS, "cmp         ecx,%s" % _imm(CHARS))
    a.jcc_short("jb", "opp_chars_sum_next")
    a.raw("B8 " + _le(OPP_STANDARD & 0xFFFFFFFF), "mov         eax,%s" % _imm(OPP_STANDARD))
    a.raw("81 FF 00 00 00 80", "cmp         edi,80000000h")
    a.jcc_short("je", "opp_chars_sum_done")                            # each on "Standard"
    a.raw("83 7C 24 04 00", "cmp         dword ptr [esp+4],0")
    a.jcc_short("je", "opp_chars_sum_range")
    a.call("opp_std_tempo")                                            # "Standard": the class's own
    a.call("opp_chars_minmax")
    a.label("opp_chars_sum_range")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B CF", "mov         ecx,edi")
    a.label("opp_chars_sum_done")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The characters of the computer karts for that line (model.opp_chars): eax = GameParameters ->
    # eax = one bit per character: the first max(computer karts, n) of chars_list, n = those no
    # human drives ("Zufall": all). The human players: 2 in a split-screen championship (mode 3),
    # else 1. Keeps the other registers.
    a.label("opp_chars_mask")
    a.raw("53", "push        ebx")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("56", "push        esi")
    a.raw("55", "push        ebp")
    a.raw("8B D8", "mov         ebx,eax")
    a.call("tune_base")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.raw("83 7B 1C 03", "cmp         dword ptr [ebx+1Ch],3")
    a.jcc_short("jne", "opp_chars_mask_h")
    a.raw("41", "inc         ecx")
    a.label("opp_chars_mask_h")
    a.raw("51", "push        ecx")                                      # [esp] the human players
    a.raw("8B C3", "mov         eax,ebx")
    a.call("kart_setting")                                             # ecx = the karts
    a.raw("BE 3F 00 00 00", "mov         esi,3Fh")                       # "Zufall": all
    a.raw("83 F9 %02X" % KARTS_RANDOM, "cmp         ecx,%s" % _imm(KARTS_RANDOM))
    a.jcc_short("je", "opp_chars_mask_list")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("2B 34 24", "sub         esi,dword ptr [esp]")                 # the computer karts
    a.label("opp_chars_mask_list")
    a.raw("59", "pop         ecx")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("chars_list")                                               # eax = how many, edx = no human's
    a.raw("3B F2", "cmp         esi,edx")
    a.jcc_short("jge", "opp_chars_mask_n")
    a.raw("8B F2", "mov         esi,edx")
    a.label("opp_chars_mask_n")
    a.raw("3B F0", "cmp         esi,eax")
    a.jcc_short("jle", "opp_chars_mask_m")
    a.raw("8B F0", "mov         esi,eax")
    a.label("opp_chars_mask_m")
    a.raw("33 C0", "xor         eax,eax")
    a.label("opp_chars_mask_next")
    a.raw("4E", "dec         esi")
    a.jcc_short("js", "opp_chars_mask_done")
    disp = tdisp(a, "km_clist")
    a.raw("0F B6 94 35 " + _le(disp), "movzx       edx,byte ptr [ebp+esi+%08Xh]" % disp)
    a.raw("0F AB D0", "bts         eax,edx")
    a.jmp_short("opp_chars_mask_next")
    a.label("opp_chars_mask_done")
    a.raw("5D", "pop         ebp")
    a.raw("5E", "pop         esi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # esi = min(esi, eax), edi = max(edi, eax).
    a.label("opp_chars_minmax")
    a.raw("3B C6", "cmp         eax,esi")
    a.jcc_short("jge", "opp_chars_minmax_hi")
    a.raw("8B F0", "mov         esi,eax")
    a.label("opp_chars_minmax_hi")
    a.raw("3B C7", "cmp         eax,edi")
    a.jcc_short("jle", "opp_chars_minmax_done")
    a.raw("8B F8", "mov         edi,eax")
    a.label("opp_chars_minmax_done")
    a.raw("C3", "ret")


def emit_throttle_sense(a):
    """The computer karts' throttle sense (ai_thr): less throttle in the air, in a wheelie and
    on their side."""
    # The computer karts' throttle sense (1.13, user 2026-12-05: "know how much gas they can use
    # without landing upside down"). In place of the steering's "fld [esp+20h]; fdiv [esi+0BCh]"
    # at 0x43AB69, where the stock code has written the throttle ([esi+14h]; full throttle below
    # 10 units/s). For a computer kart (byte car+308h clear) the throttle is cut to a cap:
    # 0 while the front wheels are off and the nose is up (p above THR_PMIN): in the air (THR_AIR)
    # or on the rear wheels (THR_WHEELIE); else 1, times a speed part T0 + (1 - T0) * v / VF (capped at 1),
    # times a pitch part clamp((PZ - p) / PW, 0, 1), p = the forward axis' y minus the road's
    # slope (velocity y / v, above 3 units/s, with a wheel down; in the air p is against the
    # horizon, as a falling kart's velocity points down). And a kart on its back for THR_TU seconds goes back to
    # the road. Keeps every register.
    a.label("ai_thr")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("83 BD %s 00" % _le(tdisp(a, "thr_on")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp(a, "thr_on"))
    a.jcc_near("je", "ai_thr_done")
    a.raw("8B 4E 10", "mov         ecx,dword ptr [esi+10h]")                 # the car
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "ai_thr_done")
    a.raw("80 B9 08 03 00 00 00", "cmp         byte ptr [ecx+00000308h],0")   # a human drives it
    a.jcc_near("jne", "ai_thr_done")
    a.raw("8B 51 44", "mov         edx,dword ptr [ecx+44h]")                 # the vehicle
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "ai_thr_done")
    a.raw("8B 7A 30", "mov         edi,dword ptr [edx+30h]")                 # its frame
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "ai_thr_done")
    # On its back (up axis y below THR_UY) for THR_TU seconds: back to the road (the watch's way)
    a.raw("83 BD %s 00" % _le(tdisp(a, "thr_flip")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp(a, "thr_flip"))
    a.jcc_short("je", "ai_thr_upright")
    t_mem(a, "D9", 0, "thr_uy", "fld         dword ptr %s")
    a.raw("D9 47 24", "fld         dword ptr [edi+24h]")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.raw("DD D8", "fstp        st(0)")
    a.jcc_short("jb", "ai_thr_back")
    a.label("ai_thr_upright")
    a.raw("C7 86 C8 00 00 00 00 00 00 00", "mov         dword ptr [esi+000000C8h],0")
    a.jmp_short("ai_thr_contacts")
    a.label("ai_thr_back")
    a.raw("D9 86 C8 00 00 00", "fld         dword ptr [esi+000000C8h]")
    a.raw("D8 84 24 B0 00 00 00", "fadd        dword ptr [esp+000000B0h]")    # the frame time (8Ch + 4 + 20h)
    a.raw("D9 96 C8 00 00 00", "fst         dword ptr [esi+000000C8h]")
    t_mem(a, "D9", 0, "thr_tu", "fld         dword ptr %s")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.raw("DD D8", "fstp        st(0)")
    a.jcc_short("jae", "ai_thr_contacts")                                     # not yet THR_TU seconds
    a.raw("8B 81 9C 02 00 00", "mov         eax,dword ptr [ecx+0000029Ch]")   # the game holds the car: wait
    for st in (10, 15, 20, 24):
        a.raw("83 F8 %02X" % st, "cmp         eax,%s" % _imm(st))
        a.jcc_short("je", "ai_thr_contacts")
    a.raw("8B 41 5C", "mov         eax,dword ptr [ecx+5Ch]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ai_thr_contacts")
    a.raw("C6 81 4C 02 00 00 01", "mov         byte ptr [ecx+0000024Ch],1")   # to the road, not a respawn box's place
    a.raw("C6 40 08 01", "mov         byte ptr [eax+8],1")
    a.raw("C7 86 C8 00 00 00 00 00 00 00", "mov         dword ptr [esi+000000C8h],0")
    a.label("ai_thr_contacts")
    a.raw("8B 42 4C", "mov         eax,dword ptr [edx+4Ch]")                 # front wheels' contacts
    a.raw("0B 82 D0 00 00 00", "or          eax,dword ptr [edx+000000D0h]")
    a.raw("8B 9A 54 01 00 00", "mov         ebx,dword ptr [edx+00000154h]")   # rear wheels'
    a.raw("0B 9A D8 01 00 00", "or          ebx,dword ptr [edx+000001D8h]")
    a.raw("83 EC 08", "sub         esp,8")                                    # [esp] v, [esp+4] p
    a.raw("D9 81 B4 02 00 00", "fld         dword ptr [ecx+000002B4h]")      # v = |velocity|
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 81 B8 02 00 00", "fld         dword ptr [ecx+000002B8h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 81 BC 02 00 00", "fld         dword ptr [ecx+000002BCh]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("D9 47 14", "fld         dword ptr [edi+14h]")                      # p: forward axis y ...
    a.raw("8B D0", "mov         edx,eax")
    a.raw("0B D3", "or          edx,ebx")
    a.jcc_short("je", "ai_thr_pitch")                                         # (in the air: against the horizon)
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem(a, "D9", 0, "thr_vslope", "fld         dword ptr %s")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.jcc_short("jae", "ai_thr_flat")                                         # slow: no slope
    a.raw("D9 81 B8 02 00 00", "fld         dword ptr [ecx+000002B8h]")
    a.raw("DE F1", "fdivrp      st(1),st")                                    # ... minus velocity y / v
    a.raw("DE E9", "fsubp       st(1),st")
    a.jmp_short("ai_thr_pitch")
    a.label("ai_thr_flat")
    a.raw("DD D8", "fstp        st(0)")
    a.label("ai_thr_pitch")
    a.raw("D9 5C 24 04", "fstp        dword ptr [esp+4]")
    # No gas while the front wheels are off with the nose up: standing on the rear wheels (THR_WHEELIE)
    # or in the air (THR_AIR); a level crest at speed is neither
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ai_thr_soft")
    t_mem(a, "D9", 0, "thr_pmin", "fld         dword ptr %s")
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.raw("DD D8", "fstp        st(0)")
    a.jcc_short("jbe", "ai_thr_soft")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "ai_thr_air")
    a.raw("83 BD %s 00" % _le(tdisp(a, "thr_wheelie")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp(a, "thr_wheelie"))
    a.jcc_short("je", "ai_thr_soft")
    a.jmp_short("ai_thr_zero")
    a.label("ai_thr_air")
    a.raw("83 BD %s 00" % _le(tdisp(a, "thr_air")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp(a, "thr_air"))
    a.jcc_short("je", "ai_thr_soft")
    a.label("ai_thr_zero")
    a.raw("83 7E 14 00", "cmp         dword ptr [esi+14h],0")
    a.jcc_short("jle", "ai_thr_free")
    a.raw("C7 46 14 00 00 00 00", "mov         dword ptr [esi+14h],0")
    a.jmp_short("ai_thr_free")
    a.label("ai_thr_soft")
    a.raw("D9 E8", "fld1")                                                    # cap
    a.raw("D9 04 24", "fld         dword ptr [esp]")                          # speed part
    t_mem(a, "D8", 6, "thr_vf", "fdiv        dword ptr %s")
    a.raw("D9 E8", "fld1")
    t_mem(a, "D8", 4, "thr_t0", "fsub        dword ptr %s")
    a.raw("DE C9", "fmulp       st(1),st")
    t_mem(a, "D8", 0, "thr_t0", "fadd        dword ptr %s")
    a.raw("DB F1", "fcomi       st,st(1)")                                    # the lower of the two
    a.jcc_short("jb", "ai_thr_min1")
    a.raw("D9 C9", "fxch        st(1)")
    a.label("ai_thr_min1")
    a.raw("DD D9", "fstp        st(1)")
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")                    # pitch part
    t_mem(a, "D8", 5, "thr_pz", "fsubr       dword ptr %s")                     # (PZ - p) / PW
    t_mem(a, "D8", 6, "thr_pw", "fdiv        dword ptr %s")
    a.raw("D9 EE", "fldz")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.jcc_short("jb", "ai_thr_pos")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 EE", "fldz")
    a.label("ai_thr_pos")
    a.raw("D9 E8", "fld1")
    a.raw("DB F1", "fcomi       st,st(1)")
    a.jcc_short("jb", "ai_thr_min2")
    a.raw("D9 C9", "fxch        st(1)")
    a.label("ai_thr_min2")
    a.raw("DD D9", "fstp        st(1)")
    a.raw("DE C9", "fmulp       st(1),st")                                    # cap
    a.raw("D9 46 14", "fld         dword ptr [esi+14h]")
    a.raw("DB F1", "fcomi       st,st(1)")
    a.jcc_short("jbe", "ai_thr_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 5E 14", "fstp        dword ptr [esi+14h]")
    a.jmp_short("ai_thr_free")
    a.label("ai_thr_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DD D8", "fstp        st(0)")
    a.label("ai_thr_free")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ai_thr_done")
    a.raw("61", "popad")
    a.raw("D9 44 24 24", "fld         dword ptr [esp+24h]")                  # displaced
    a.raw("D8 B6 BC 00 00 00", "fdiv        dword ptr [esi+000000BCh]")
    a.raw("C3", "ret")


def emit_item_rate(a):
    """How often a computer kart fires its power-up, the same at every frame rate
    (ai_item_chance)."""
    # In place of "rand(800)" in the computer kart's decision to fire its power-up (the frame
    # time is the update's argument, [esp+88h] at the call site): rand(800 / 60 / frame time).
    a.label("ai_item_chance")
    a.call("ai_item_chance_pc")
    a.label("ai_item_chance_pc")
    a.raw("58", "pop         eax")
    disp = (a.later("ai_item_rate") - a.labels["ai_item_chance_pc"]) & 0xFFFFFFFF
    a.raw("D9 80 " + _le(disp), "fld         dword ptr [eax+%08Xh]" % disp)
    a.raw("D8 B4 24 8C 00 00 00", "fdiv        dword ptr [esp+0000008Ch]")   # the frame time
    a.raw("50", "push        eax")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("jge", "ai_item_chance_ok")             # (a zero frame time gives a negative number)
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.label("ai_item_chance_ok")
    a.raw("50", "push        eax")
    a.call(RAND_MOD)
    a.raw("83 C4 04", "add         esp,4")
    a.raw("C3", "ret")


def champ_line(a, text, y, label=TXT_CHAMP_OPP_VALUES):
    """The small line under a button of the championship page: a label at y with what the routine
    `text` (erw_text, erw_row_*) writes, in the format `label`. esi = menu, ebp = tune_T. Clobbers eax, ecx, edx."""
    frame = 2 * CHAMP_LINE_BUF                    # +0 the values, +CHAMP_LINE_BUF the label's text
    a.raw("81 EC " + _le(frame), "sub         esp,%s" % _imm(frame))
    a.raw("8B D4", "mov         edx,esp")
    a.call(text)
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(label), "push        %s" % _imm(label))
    a.raw("8D 84 24 " + _le(CHAMP_LINE_BUF + 8), "lea         eax,[esp+%08Xh]" % (CHAMP_LINE_BUF + 8))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("68 " + _le(y), "push        %s" % _imm(y))
    a.raw("8D 84 24 " + _le(CHAMP_LINE_BUF + 4), "lea         eax,[esp+%08Xh]" % (CHAMP_LINE_BUF + 4))
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 " + _le(frame), "add         esp,%s" % _imm(frame))


def emit_champ_page(a):
    """The championship page with the button "Erweitert" (champ_build) and its picture on the left
    (champ_rect)."""
    # The championship page, after the game built it (ecx = menu): the
    # championship row moves to the top and the four track rows to the right column (the
    # picture goes left in champ_rect), and the button "Erweitert" (CHAMP_ITEM_ERW) a label with
    # what is chosen there and the walkthrough's next goal (tour_goal) follow as the last items. The game builds this page in every frame it shows.
    a.label("champ_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "champ_build_done")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    a.raw("8B 8E 38 01 00 00", "mov         ecx,dword ptr [esi+00000138h]")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("81 F9 " + _le(CHAMP_ITEMS * MENU_ITEM_SIZE), "cmp         ecx,%s" % _imm(CHAMP_ITEMS * MENU_ITEM_SIZE))
    a.jcc_near("jne", "champ_build_done")
    item_float(a, 0, 0x28, CHAMP_Y_CHAMP)
    for k, y in enumerate(CHAMP_Y_TRACKS):        # items 1..4
        item_float(a, k + 1, 0x24, CHAMP_X_TRACKS)
        item_float(a, k + 1, 0x28, y)
    a.call("tune_defaults")
    a.raw("B8 " + _le(TXT_ERW_BUTTON), "mov         eax,%s" % _imm(TXT_ERW_BUTTON))
    a.raw("BA " + _le(CHAMP_Y_ERW), "mov         edx,%s" % _imm(CHAMP_Y_ERW))
    a.call("tune_button")
    champ_line(a, "erw_text", CHAMP_Y_ERW_LINE)
    for more in range(1, CHAMP_LINES):                           # the more lines, the higher stand the button and they
        t_mov(a, "eax", "km_erw2")
        a.raw("83 F8 %02X" % more, "cmp         eax,%d" % more)
        a.jcc_short("jne", "champ_build_lines%d" % more)
        a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
        item_float(a, CHAMP_ITEM_ERW, 0x28, CHAMP_Y_ERW - CHAMP_Y_ERW_UP[more])
        item_float(a, CHAMP_ITEM_ERW + 1, 0x28, CHAMP_Y_ERW_LINE - CHAMP_Y_ERW_UP[more])
        a.label("champ_build_lines%d" % more)
    a.call("tour_goal")
    a.raw("BA " + _le(CHAMP_Y_GOAL), "mov         edx,%s" % _imm(CHAMP_Y_GOAL))
    a.call("tune_label")
    t_tour(a, TOUR_OPP)
    a.jcc_short("jae", "champ_build_done")        # before the first win: no button, the goal in its place
    for item in (CHAMP_ITEM_ERW, CHAMP_ITEM_ERW + 1):
        a.raw("B8 " + _le(item), "mov         eax,%s" % _imm(item))
        a.call("tour_hide")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    item_float(a, CHAMP_ITEM_ERW + 2, 0x28, CHAMP_Y_GOAL_FIRST)
    a.label("champ_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # In place of the four pushes of the championship page's picture (height, width, y, x; esi =
    # menu): on the left while the page has the button "Erweitert", else where the game has it.
    a.label("champ_rect")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    size = CHAMP_ITEMS_ALL * MENU_ITEM_SIZE
    a.raw("3D " + _le(size), "cmp         eax,%s" % _imm(size))
    a.jcc_short("je", "champ_rect_left")
    for v in reversed(CHAMP_PICTURE_STOCK):
        bits = struct.unpack("<I", struct.pack("<f", v))[0]
        a.raw("68 " + _le(bits), "push        %s" % _imm(bits))
    a.jmp(CHAMP_RECT_BACK)
    a.label("champ_rect_left")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", "km_erw2")
    a.raw("5D", "pop         ebp")
    a.raw("83 F8 %02X" % (CHAMP_LINES - 1), "cmp         eax,%d" % (CHAMP_LINES - 1))
    a.jcc_short("je", "champ_rect_small")
    for rect in (CHAMP_PICTURE, CHAMP_PICTURE_SMALL):
        for v in reversed(rect):
            bits = struct.unpack("<I", struct.pack("<f", v))[0]
            a.raw("68 " + _le(bits), "push        %s" % _imm(bits))
        a.jmp(CHAMP_RECT_BACK)
        if rect == CHAMP_PICTURE:
            a.label("champ_rect_small")


def emit_champ_input(a):
    """The championship page's input with the button "Erweitert" (champ_update)."""
    # The championship page (ecx = menu, [esp+4] = frame time) with the button "Erweitert" behind
    # the game's items (and a label behind it). The game steps through the items by their number, so "menu down" would reach
    # the button behind "Zurück". Before the game's handler runs, the selected item is set so
    # that the game's step lands where the page shows it: the last track row (the championship,
    # while the tracks are labels) -> the button -> "Starte Meisterschaft". "menu select" on the
    # button opens the page "Erweitert"; the game's handler does nothing for that item.
    a.label("champ_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    size = CHAMP_ITEMS_ALL * MENU_ITEM_SIZE
    a.raw("3D " + _le(size), "cmp         eax,%s" % _imm(size))
    a.jcc_near("jne", "champ_update_game")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    d = CHAMP_ITEM_ERW * MENU_ITEM_SIZE
    a.raw("83 B8 %s 00" % _le(d), "cmp         dword ptr [eax+%08Xh],0" % d)
    a.jcc_near("je", "champ_update_game")         # no button yet (walkthrough)
    a.raw("8B BE 48 01 00 00", "mov         edi,dword ptr [esi+00000148h]")   # the selected item
    t_lea(a, "eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_no_down")
    champ_step(a, CHAMP_ITEM_ERW, CHAMP_ITEM_START - 1, "champ_set")
    champ_step(a, CHAMP_ITEM_BACK, -1, "champ_set")
    champ_step(a, 4, CHAMP_ITEM_ERW - 1, "champ_set")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("jne", "champ_select")
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.raw("83 79 %02X 00" % MENU_ITEM_SIZE, "cmp         dword ptr [ecx+%s],0" % _imm(MENU_ITEM_SIZE))   # item 1: a label?
    a.jcc_short("jne", "champ_select")
    a.jmp_short("champ_set")
    a.label("champ_no_down")
    t_lea(a, "eax", STR_MENU_UP)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_select")
    champ_step(a, CHAMP_ITEM_START, CHAMP_ITEM_ERW + 1, "champ_set")
    champ_step(a, CHAMP_ITEM_ERW, CHAMP_ITEM_START, "champ_set")   # (the game skips the tracks while they are labels)
    champ_step(a, 0, CHAMP_ITEM_BACK + 1, "champ_set")
    a.jmp_short("champ_select")
    a.label("champ_set")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.label("champ_select")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_update_game")
    a.raw("83 BE 48 01 00 00 %02X" % CHAMP_ITEM_ERW, "cmp         dword ptr [esi+00000148h],%s" % _imm(CHAMP_ITEM_ERW))
    a.jcc_short("jne", "champ_update_game")
    open_page(a, PAGE_OPP)                                # the tab "Gegner" (also in the tuning class, whose preset was just chosen: user 2026-12-22)
    a.jmp("tune_out")
    a.label("champ_update_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(PAGE_UPDATE_MAIN)


def emit_box_aim(a):
    """Item boxes for the improved computer karts (1.14): the boxes of the race with their place
    on the track (box_reg), and the planner's nodes on a box near the line (box_aim)."""
    # The item box's update (from pu_box, ecx = the box): a box not yet in km_boxes goes in with
    # its path progress and lateral. Keeps all registers.
    a.label("box_reg")
    a.raw("60", "pushad")
    a.raw("8B F9", "mov         edi,ecx")
    a.call("tune_base")
    t_lea(a, "esi", "km_boxes")
    t_mov(a, "ecx", "km_box_n")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "box_reg_new")
    a.label("box_reg_find")
    a.raw("39 3E", "cmp         dword ptr [esi],edi")
    a.jcc_short("je", "box_reg_done")
    a.raw("83 C6 0C", "add         esi,0Ch")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "box_reg_find")
    a.label("box_reg_new")
    n_disp = tdisp(a, "km_box_n")
    a.raw("83 BD %s %02X" % (_le(n_disp), BOX_AIM_N), "cmp         dword ptr [ebp+%08Xh],%s" % (n_disp, _imm(BOX_AIM_N)))
    a.jcc_short("jae", "box_reg_done")
    a.call(RACE_GET)
    a.raw("8B 58 1C", "mov         ebx,dword ptr [eax+1Ch]")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "box_reg_done")                     # no track path (yet)
    a.raw("8D 47 10", "lea         eax,[edi+10h]")
    a.raw("50", "push        eax")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call(PATH_PROG)
    a.raw("D9 56 04", "fst         dword ptr [esi+4]")
    a.raw("51", "push        ecx")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("8D 47 10", "lea         eax,[edi+10h]")
    a.raw("50", "push        eax")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call(PATH_LAT)
    a.raw("D9 5E 08", "fstp        dword ptr [esi+8]")
    a.raw("89 3E", "mov         dword ptr [esi],edi")
    t_mem(a, "FF", 0, "km_box_n", "inc         dword ptr %s")
    a.label("box_reg_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The planner's node loop (from geo_line for a kart that drives the learned way; esi = the
    # planner, ebp = the track path, [esp+10h] the node's lateral, [esp+1Ch] its progress; back
    # to PLAN_NODE_BACK with every register kept). For a kart without a power-up: the candidates
    # (see BOX_AIM_LAT) go into a list on the stack, lateral and "there" (+68h) per entry; the
    # kart takes the one whose rank by lateral is its kart number mod their count, or if that one
    # is taken the nearest one that is there, and puts the node on its lateral.
    L = 8 * BOX_AIM_PICK                                  # the list; [esp+L] = its count
    F = 0x20 + L + 4                                      # pushad, the list and the count
    a.label("box_aim")
    a.raw("60", "pushad")
    a.raw("8B 46 10", "mov         eax,dword ptr [esi+10h]")
    a.raw("83 B8 %s 00" % _le(CAR_POWERUP), "cmp         dword ptr [eax+%08Xh],0" % CAR_POWERUP)
    a.jcc_near("jge", "box_aim_out")                      # holds a power-up
    a.raw("8B CD", "mov         ecx,ebp")
    a.call(PATH_LENGTH)                                   # st0 = the lap's length
    a.call("tune_base")
    a.raw("83 EC %02X" % (L + 4), "sub         esp,%s" % _imm(L + 4))
    esp_op(a, "C7", 0, L, "mov         dword ptr %s,0")
    a.buf += b"\0\0\0\0"
    t_lea(a, "esi", "km_boxes")
    t_mov(a, "ecx", "km_box_n")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "box_aim_end")
    a.label("box_aim_loop")
    a.raw("D9 46 04", "fld         dword ptr [esi+4]")
    esp_op(a, "D8", 4, F + 0x1C, "fsub        dword ptr %s")   # box - node, in laps
    t_mem(a, "D8", 2, "ch_half", "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "box_aim_w1")
    t_mem(a, "D8", 4, "ch_one", "fsub        dword ptr %s")
    a.label("box_aim_w1")
    t_mem(a, "D8", 2, "ch_mhalf", "fcom        dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "box_aim_w2")
    t_mem(a, "D8", 0, "ch_one", "fadd        dword ptr %s")
    a.label("box_aim_w2")
    a.raw("D8 C9", "fmul        st,st(1)")                # in units
    t_mem(a, "D8", 2, "box_aim_behind", "fcom        dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "box_aim_drop")                    # behind the node
    t_mem(a, "D8", 3, "box_aim_ahead", "fcomp       dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "box_aim_next")                     # too far ahead
    a.raw("D9 46 08", "fld         dword ptr [esi+8]")
    esp_op(a, "D8", 4, F + 0x10, "fsub        dword ptr %s")
    a.raw("D9 E1", "fabs")
    t_mem(a, "D8", 2, "box_aim_lat", "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "box_aim_drop")                     # too far beside the line
    a.raw("DD D8", "fstp        st(0)")
    esp_op(a, "8B", 0, L, "mov         eax,dword ptr %s")
    a.raw("83 F8 %02X" % BOX_AIM_PICK, "cmp         eax,%s" % _imm(BOX_AIM_PICK))
    a.jcc_short("jae", "box_aim_next")                    # the list is full
    a.raw("8B 56 08", "mov         edx,dword ptr [esi+8]")
    a.raw("89 14 C4", "mov         dword ptr [esp+eax*8],edx")
    a.raw("8B 16", "mov         edx,dword ptr [esi]")
    a.raw("0F B6 52 68", "movzx       edx,byte ptr [edx+68h]")
    a.raw("89 54 C4 04", "mov         dword ptr [esp+eax*8+4],edx")
    esp_op(a, "FF", 0, L, "inc         dword ptr %s")
    a.jmp_short("box_aim_next")
    a.label("box_aim_drop")
    a.raw("DD D8", "fstp        st(0)")
    a.label("box_aim_next")
    a.raw("83 C6 0C", "add         esi,0Ch")
    a.raw("49", "dec         ecx")
    a.jcc_near("jne", "box_aim_loop")
    a.label("box_aim_end")
    a.raw("DD D8", "fstp        st(0)")
    esp_op(a, "8B", 1, L, "mov         ecx,dword ptr %s")   # the count
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "box_aim_none")
    esp_op(a, "8B", 0, L + 4 + 4, "mov         eax,dword ptr %s")   # the planner (pushad's esi)
    a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")
    a.raw("8B 80 04 03 00 00", "mov         eax,dword ptr [eax+00000304h]")   # the kart number
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")                 # edx = the rank to take
    a.raw("33 FF", "xor         edi,edi")                 # candidate i
    a.label("box_aim_rank")
    a.raw("33 DB", "xor         ebx,ebx")                 # its rank
    a.raw("33 F6", "xor         esi,esi")                 # candidate j
    a.label("box_aim_rank_j")
    a.raw("D9 04 F4", "fld         dword ptr [esp+esi*8]")
    a.raw("D8 1C FC", "fcomp       dword ptr [esp+edi*8]")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "box_aim_rank_jn")                  # not lower
    a.raw("43", "inc         ebx")
    a.label("box_aim_rank_jn")
    a.raw("46", "inc         esi")
    a.raw("3B F1", "cmp         esi,ecx")
    a.jcc_short("jb", "box_aim_rank_j")
    a.raw("3B DA", "cmp         ebx,edx")
    a.jcc_short("je", "box_aim_mine")
    a.raw("47", "inc         edi")
    a.raw("3B F9", "cmp         edi,ecx")
    a.jcc_short("jb", "box_aim_rank")
    a.jmp_short("box_aim_near")                           # (equal laterals: no rank fits)
    a.label("box_aim_mine")
    a.raw("83 7C FC 04 00", "cmp         dword ptr [esp+edi*8+4],0")
    a.jcc_short("je", "box_aim_near")                     # taken
    a.raw("8B 04 FC", "mov         eax,dword ptr [esp+edi*8]")
    a.jmp_short("box_aim_set")
    # the nearest candidate that is there: edi = the best, st0 = its distance
    a.label("box_aim_near")
    a.raw("83 CF FF", "or          edi,0FFFFFFFFh")
    a.raw("33 F6", "xor         esi,esi")
    a.label("box_aim_near_loop")
    a.raw("83 7C F4 04 00", "cmp         dword ptr [esp+esi*8+4],0")
    a.jcc_short("je", "box_aim_near_next")                # taken
    a.raw("D9 04 F4", "fld         dword ptr [esp+esi*8]")
    esp_op(a, "D8", 4, F + 0x10, "fsub        dword ptr %s")
    a.raw("D9 E1", "fabs")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("js", "box_aim_near_take")                # the first one
    a.raw("D8 D1", "fcom        st(1)")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "box_aim_near_swap")               # nearer
    a.raw("DD D8", "fstp        st(0)")
    a.jmp_short("box_aim_near_next")
    a.label("box_aim_near_swap")
    a.raw("DD D9", "fstp        st(1)")
    a.raw("8B FE", "mov         edi,esi")
    a.jmp_short("box_aim_near_next")
    a.label("box_aim_near_take")
    a.raw("8B FE", "mov         edi,esi")
    a.label("box_aim_near_next")
    a.raw("46", "inc         esi")
    a.raw("3B F1", "cmp         esi,ecx")
    a.jcc_short("jb", "box_aim_near_loop")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("js", "box_aim_none")                     # all taken
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B 04 FC", "mov         eax,dword ptr [esp+edi*8]")
    a.label("box_aim_set")
    esp_op(a, "89", 0, F + 0x10, "mov         dword ptr %s,eax")
    a.label("box_aim_none")
    a.raw("83 C4 %02X" % (L + 4), "add         esp,%s" % _imm(L + 4))
    a.label("box_aim_out")
    a.raw("61", "popad")
    a.jmp(PLAN_NODE_BACK)
