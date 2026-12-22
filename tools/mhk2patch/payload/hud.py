"""The race HUD and the pause page: the speed in the race, the pause page's line with the class
and the tuning values.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def pause_line(a, text, skip=0):
    """Appends a line to the text at edi: the format eax (one %s) with what the routine `text`
    (opp_text, items_text) writes into the buffer at esp + skip. Clobbers eax, ecx, edx."""
    a.raw("50", "push        eax")
    a.raw("8D 54 24 %02X" % (4 + skip), "lea         edx,[esp+%s]" % _imm(4 + skip))
    a.call(text)
    a.raw("59", "pop         ecx")                # the format
    if skip:
        a.raw("8D 44 24 %02X" % skip, "lea         eax,[esp+%s]" % _imm(skip))     # its argument
    else:
        a.raw("8B C4", "mov         eax,esp")
    a.raw("8B D7", "mov         edx,edi")
    a.call("top_text_end")


def emit_pause_info(a):
    """The pause page: a line with the class, the 60 FPS switch and the tuning values
    (pause_info, pause_opp)."""
    # The pause page, after the game built it (esi = menu): a line with the class and the 60 FPS
    # switch, in the tuning class with the preset the values match, and then the values. In a
    # championship the values of "Gegner" and "Items" follow the top speed, in every class.
    # Stack: +0 class name, +20h "An"/"Aus", +40h preset name, +60h the line (tuning class),
    # +160h the eight values (words in the tuning class, else dwords), +180h the values text
    # (tuning class) or the line with the top speed (the others), up to the end of the frame.
    a.label("pause_info")
    a.raw("C7 86 44 01 00 00 FF FF FF FF", "mov         dword ptr [esi+00000144h],0FFFFFFFFh")   # displaced
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("81 EC " + _le(PAUSE_FRAME), "sub         esp,%s" % _imm(PAUSE_FRAME))
    disp = tdisp(a, CH_ACTIVE)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("jne", "pause_ch")                 # a challenge: its own lines
    a.raw("8B 4B 10", "mov         ecx,dword ptr [ebx+10h]")                     # the class
    a.raw("81 C1 " + _le(TXT_CLASS0), "add         ecx,%s" % _imm(TXT_CLASS0))
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("8B 43 %02X" % PHYS_FLAG_OFFSET, "mov         eax,dword ptr [ebx+%s]" % _imm(PHYS_FLAG_OFFSET))
    a.raw("C1 E8 08", "shr         eax,8")
    a.raw("3D " + _le(PHYS_OFF_MAGIC), "cmp         eax,%s" % _imm(PHYS_OFF_MAGIC))
    a.raw("0F 95 C0", "setne       al")
    a.raw("0F B6 C0", "movzx       eax,al")
    a.raw("05 " + _le(TXT_PHYS_OFF), "add         eax,%s" % _imm(TXT_PHYS_OFF))
    a.raw("50", "push        eax")
    a.raw("8D 44 24 24", "lea         eax,[esp+24h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_near("jne", "pause_info_plain")
    a.call("tune_match")
    a.raw("8D 54 24 40", "lea         edx,[esp+40h]")
    a.call("tune_preset_name")
    a.raw("8D 44 24 40", "lea         eax,[esp+40h]")                      # the preset
    a.raw("50", "push        eax")
    a.raw("8D 44 24 24", "lea         eax,[esp+24h]")                      # "An" / "Aus"
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")                        # the class
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_PAUSE_TUNING), "push        %s" % _imm(TXT_PAUSE_TUNING))
    a.raw("8D 44 24 70", "lea         eax,[esp+70h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("68 " + _le(PAUSE_Y_HEAD), "push        %s" % _imm(PAUSE_Y_HEAD))
    a.raw("8D 44 24 64", "lea         eax,[esp+64h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pause_info_words")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 84 4C 60 01 00 00", "mov         word ptr [esp+ecx*2+00000160h],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pause_info_words")
    a.raw("8D 94 24 60 01 00 00", "lea         edx,[esp+00000160h]")
    a.raw("8D 84 24 80 01 00 00", "lea         eax,[esp+00000180h]")
    a.raw("56", "push        esi")
    a.raw("BE " + _le(TXT_PAUSE_VALUES), "mov         esi,%s" % _imm(TXT_PAUSE_VALUES))
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("8D BC 24 80 01 00 00", "lea         edi,[esp+00000180h]")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("B8 " + _le(TXT_TOP_PAUSE[0]), "mov         eax,%s" % _imm(TXT_TOP_PAUSE[0]))
    a.call("top_text_pause")
    a.raw("B8 " + _le(TXT_PAUSE_OPP[0]), "mov         eax,%s" % _imm(TXT_PAUSE_OPP[0]))
    a.raw("BA " + _le(TXT_PAUSE_ITEMS[0]), "mov         edx,%s" % _imm(TXT_PAUSE_ITEMS[0]))
    a.call("pause_opp")
    a.raw("68 " + _le(PAUSE_Y_VALUES), "push        %s" % _imm(PAUSE_Y_VALUES))
    a.raw("8D 84 24 84 01 00 00", "lea         eax,[esp+00000184h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.jmp("pause_info_done")
    a.label("pause_info_plain")
    a.raw("8D 44 24 20", "lea         eax,[esp+20h]")                      # "An" / "Aus"
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")                        # the class
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_PAUSE_PLAIN), "push        %s" % _imm(TXT_PAUSE_PLAIN))
    a.raw("8D 84 24 8C 01 00 00", "lea         eax,[esp+0000018Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    # the top speed of a stock class: the built-in preset of the same number holds its values
    assert all(TUNE_PRESETS[n][1][0] == round(100 * f) for n, f in enumerate((0.9, 1.1, 1.3)))
    assert PRESET_VALUES == 8
    a.raw("8B 4B 10", "mov         ecx,dword ptr [ebx+10h]")
    a.raw("C1 E1 04", "shl         ecx,4")
    t_lea(a, "edx", "tune_presets")
    a.raw("03 D1", "add         edx,ecx")
    a.raw("B9 " + _le(PRESET_VALUES - 1), "mov         ecx,%d" % (PRESET_VALUES - 1))
    a.label("pause_info_class_values")
    a.raw("0F BF 04 4A", "movsx       eax,word ptr [edx+ecx*2]")
    a.raw("89 84 8C 60 01 00 00", "mov         dword ptr [esp+ecx*4+00000160h],eax")
    a.raw("49", "dec         ecx")
    a.jcc_short("jns", "pause_info_class_values")
    a.raw("8D BC 24 80 01 00 00", "lea         edi,[esp+00000180h]")
    a.raw("8D 94 24 60 01 00 00", "lea         edx,[esp+00000160h]")
    a.raw("B8 " + _le(TXT_TOP_PAUSE[1]), "mov         eax,%s" % _imm(TXT_TOP_PAUSE[1]))
    a.call("top_text_pause")
    a.raw("B8 " + _le(TXT_PAUSE_OPP[1]), "mov         eax,%s" % _imm(TXT_PAUSE_OPP[1]))
    a.raw("BA " + _le(TXT_PAUSE_ITEMS[1]), "mov         edx,%s" % _imm(TXT_PAUSE_ITEMS[1]))
    a.call("pause_opp")
    a.raw("68 " + _le(PAUSE_Y_HEAD), "push        %s" % _imm(PAUSE_Y_HEAD))
    a.raw("8D 84 24 84 01 00 00", "lea         eax,[esp+00000184h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.label("pause_info_done")
    a.raw("81 C4 " + _le(PAUSE_FRAME), "add         esp,%s" % _imm(PAUSE_FRAME))
    a.raw("61", "popad")
    a.jmp(PAUSE_PAGE_DONE)

    # Appends the values of "Gegner" to the text at edi, with the format eax (one %s), then on
    # the next lines the changed resets (when there are any) and those of "Items" (#43) with the format edx, and moves the page's volumes and
    # buttons down for them (PAUSE_Y_CHAMP, PAUSE_Y_RESETS). Not in a time trial or a duel (no computer karts;
    # "Items" counts in championships only, items_on). esi = menu, ebx = GameParameters, ebp =
    # tune_T. Clobbers eax, ecx, edx.
    a.label("pause_opp")
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")
    a.jcc_near("je", "pause_opp_done")
    a.raw("83 7B 1C 02", "cmp         dword ptr [ebx+1Ch],2")
    a.jcc_near("je", "pause_opp_done")
    a.raw("83 EC %02X" % OPP_TEXT_BUF, "sub         esp,%s" % _imm(OPP_TEXT_BUF))
    a.raw("52", "push        edx")
    pause_line(a, "opp_text", 4)
    ins(a, "lea edx,[esp+4]; call resets_text; test eax,eax; je pause_opp_items", f"mov ecx,[esp]; add ecx,{TXT_PAUSE_RESETS[0] - TXT_PAUSE_ITEMS[0]}",
        "lea eax,[esp+4]; mov edx,edi; call top_text_end; pause_opp_items:")
    assert TXT_PAUSE_RESETS[1] - TXT_PAUSE_ITEMS[1] == TXT_PAUSE_RESETS[0] - TXT_PAUSE_ITEMS[0]
    a.raw("58", "pop         eax")
    pause_line(a, "items_text")
    ins(a, "mov edx,esp; call resets_text; test eax,eax", f"mov eax,{PAUSE_Y_CHAMP}; je pause_opp_shift; add eax,{PAUSE_Y_RESETS}; pause_opp_shift:")
    a.raw("83 C4 %02X" % OPP_TEXT_BUF, "add         esp,%s" % _imm(OPP_TEXT_BUF))
    # every item from the first volume on (the title and the patch's lines stand above them)
    y0 = struct.unpack("<I", struct.pack("<f", PAUSE_Y_NEW[0]))[0]
    assert PAUSE_Y_VALUES < PAUSE_Y_NEW[0] == min(PAUSE_Y_NEW) and PAUSE_Y_CHAMP < 0x80
    a.raw("50", "push        eax")
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.label("pause_opp_item")
    a.raw("3B 8E 38 01 00 00", "cmp         ecx,dword ptr [esi+00000138h]")
    a.jcc_short("jae", "pause_opp_moved")
    a.raw("81 79 28 " + _le(y0), "cmp         dword ptr [ecx+28h],%s" % _imm(y0))   # (floats >= 0: as integers)
    a.jcc_short("jl", "pause_opp_next")
    a.raw("D9 41 28", "fld         dword ptr [ecx+28h]")
    a.raw("DA 04 24", "fiadd       dword ptr [esp]")
    a.raw("D9 59 28", "fstp        dword ptr [ecx+28h]")
    a.label("pause_opp_next")
    a.raw("83 C1 %02X" % MENU_ITEM_SIZE, "add         ecx,%s" % _imm(MENU_ITEM_SIZE))
    a.jmp_short("pause_opp_item")
    a.label("pause_opp_moved")
    a.raw("58", "pop         eax")
    a.label("pause_opp_done")
    a.raw("C3", "ret")


def emit_speed(a):
    """The speed in the race, below "Runde" / "Position" (hud_speed)."""
    # The speed in the race, below "Runde" / "Position" (see HUD_SPEED_HOOK); esi = the Hud.
    # Stack: +0 scratch, +4 the y, +8 the text (100h bytes); the caller's frame starts at +128h.
    frame = 0x108 + 0x20
    a.label("hud_speed")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("81 EC 08 01 00 00", "sub         esp,108h")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "hud_speed_done")
    a.raw("8B 4E 04", "mov         ecx,dword ptr [esi+4]")
    a.raw("8B 50 10", "mov         edx,dword ptr [eax+10h]")
    a.raw("8B 40 14", "mov         eax,dword ptr [eax+14h]")
    a.raw("2B C2", "sub         eax,edx")
    a.raw("C1 F8 02", "sar         eax,2")
    a.raw("3B C8", "cmp         ecx,eax")
    a.jcc_near("jae", "hud_speed_done")
    a.raw("8B 14 8A", "mov         edx,dword ptr [edx+ecx*4]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "hud_speed_done")
    for k in range(3):
        off = CAR_VELOCITY + 4 * k
        a.raw("D9 82 " + _le(off), "fld         dword ptr [edx+%08Xh]" % off)
        a.raw("D8 C8", "fmul        st,st(0)")
        if k:
            a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    fc(a, "fmul", "kmh")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("FF 34 24", "push        dword ptr [esp]")
    a.raw("68 " + _le(TXT_SPEED), "push        %s" % _imm(TXT_SPEED))
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.call(HUD_GAME_MODE)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("83 78 1C 00", "cmp         dword ptr [eax+1Ch],0")
    a.raw("0F 95 C1", "setne       cl")
    a.raw("D9 84 24 " + _le(frame + 0x10), "fld         dword ptr [esp+%08Xh]" % (frame + 0x10))   # the y scale
    ydisp = tdisp(a, "hud_speed_y")
    a.raw("D8 8C 8D " + _le(ydisp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % ydisp)
    a.raw("D9 5C 24 04", "fstp        dword ptr [esp+4]")
    a.raw("FF 74 24 04", "push        dword ptr [esp+4]")
    a.raw("FF B4 24 " + _le(frame + 0x20 + 4), "push        dword ptr [esp+%08Xh]" % (frame + 0x20 + 4))   # the x of "Runde"
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call(HUD_FONT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(HUD_DRAW_TEXT)
    a.raw("83 7E 04 00", "cmp         dword ptr [esi+4],0")      # player 1: the stats and the popup
    a.jcc_short("jne", "hud_speed_done")
    a.raw("8B 84 24 " + _le(frame + 0x20), "mov         eax,dword ptr [esp+%08Xh]" % (frame + 0x20))   # the x of "Runde"
    a.raw("8B 8C 24 " + _le(frame + 0x10), "mov         ecx,dword ptr [esp+%08Xh]" % (frame + 0x10))   # the y scale
    a.call("st_hud")
    a.label("hud_speed_done")
    a.raw("81 C4 08 01 00 00", "add         esp,108h")
    a.raw("61", "popad")
    a.raw("57", "push        edi")                       # displaced
    a.raw("8D 4C 24 28", "lea         ecx,[esp+28h]")
    a.jmp(HUD_SPEED_BACK)
