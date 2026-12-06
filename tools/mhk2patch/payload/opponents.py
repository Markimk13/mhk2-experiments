"""The computer karts: their AI tables and "Tempo" in the new classes, the throttle sense,
the power-up rate, and the championship page with the button "Gegner".
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *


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
    a.call("opp_tempo")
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


def emit_champ_page(a):
    """The championship page with the button "Gegner" (champ_build) and its picture on the left
    (champ_rect)."""
    # The championship page, after the game built it (ecx = menu): with the tuning class unlocked
    # the championship row moves to the top and the four track rows to the right column (the
    # picture goes left in champ_rect), and the button "Gegner" (CHAMP_ITEM_OPP) and a label with
    # its two values follow as the last items. The game builds this page in every frame it shows.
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
    a.raw("8B C3", "mov         eax,ebx")
    a.call("unlock_level")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_near("jl", "champ_build_done")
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
    a.raw("B8 " + _le(TXT_CHAMP_OPP), "mov         eax,%s" % _imm(TXT_CHAMP_OPP))
    a.raw("BA " + _le(CHAMP_Y_OPP), "mov         edx,%s" % _imm(CHAMP_Y_OPP))
    a.call("tune_button")
    a.raw("81 EC C0 00 00 00", "sub         esp,0C0h")       # +0 the values (40h), +40h the label's text
    a.raw("8B D4", "mov         edx,esp")
    a.call("opp_text")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_CHAMP_OPP_VALUES), "push        %s" % _imm(TXT_CHAMP_OPP_VALUES))
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("68 " + _le(CHAMP_Y_OPP_VALUES), "push        %s" % _imm(CHAMP_Y_OPP_VALUES))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 C0 00 00 00", "add         esp,0C0h")
    a.label("champ_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # In place of the four pushes of the championship page's picture (height, width, y, x; esi =
    # menu): on the left while the page has the button "Gegner", else where the game has it.
    a.label("champ_rect")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    size = (CHAMP_ITEM_OPP + 2) * MENU_ITEM_SIZE
    a.raw("3D " + _le(size), "cmp         eax,%s" % _imm(size))
    a.jcc_short("je", "champ_rect_left")
    for v in reversed(CHAMP_PICTURE_STOCK):
        bits = struct.unpack("<I", struct.pack("<f", v))[0]
        a.raw("68 " + _le(bits), "push        %s" % _imm(bits))
    a.jmp(CHAMP_RECT_BACK)
    a.label("champ_rect_left")
    for v in reversed(CHAMP_PICTURE):
        bits = struct.unpack("<I", struct.pack("<f", v))[0]
        a.raw("68 " + _le(bits), "push        %s" % _imm(bits))
    a.jmp(CHAMP_RECT_BACK)


def emit_champ_input(a):
    """The championship page's input with the button "Gegner" (champ_update)."""
    # The championship page (ecx = menu, [esp+4] = frame time) with the button "Gegner" behind
    # the game's items (and a label behind it). The game steps through the items by their number, so "menu down" would reach
    # the button behind "Zurück". Before the game's handler runs, the selected item is set so
    # that the game's step lands where the page shows it: the last track row (the championship,
    # while the tracks are labels) -> the button -> "Starte Meisterschaft". "menu select" on the
    # button opens the page "Gegner"; the game's handler does nothing for that item.
    a.label("champ_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    size = (CHAMP_ITEM_OPP + 2) * MENU_ITEM_SIZE
    a.raw("3D " + _le(size), "cmp         eax,%s" % _imm(size))
    a.jcc_near("jne", "champ_update_game")        # no button (the tuning class is locked)
    a.raw("8B BE 48 01 00 00", "mov         edi,dword ptr [esi+00000148h]")   # the selected item
    t_lea(a, "eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_no_down")
    champ_step(a, CHAMP_ITEM_OPP, CHAMP_ITEM_START - 1, "champ_set")
    champ_step(a, CHAMP_ITEM_BACK, -1, "champ_set")
    champ_step(a, 4, CHAMP_ITEM_OPP - 1, "champ_set")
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
    champ_step(a, CHAMP_ITEM_START, CHAMP_ITEM_OPP + 1, "champ_set")
    champ_step(a, CHAMP_ITEM_OPP, CHAMP_ITEM_START, "champ_set")   # (the game skips the tracks while they are labels)
    champ_step(a, 0, CHAMP_ITEM_BACK + 1, "champ_set")
    a.jmp_short("champ_select")
    a.label("champ_set")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.label("champ_select")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_update_game")
    a.raw("83 BE 48 01 00 00 %02X" % CHAMP_ITEM_OPP, "cmp         dword ptr [esi+00000148h],%s" % _imm(CHAMP_ITEM_OPP))
    a.jcc_short("jne", "champ_update_game")
    open_page(a, PAGE_OPP)
    a.jmp("tune_out")
    a.label("champ_update_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(PAGE_UPDATE_MAIN)
