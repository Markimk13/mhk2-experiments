"""The race HUD and the pause page: the speed in the race, the pause page's line with the class
and the tuning values.
"""

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_pause_info(a):
    """The lines of the pause page outside a challenge (pause_info, pause_opp)."""
    # The pause page, after the game built it (esi = menu): one label with the class, in the tuning class the preset the values match (with
    # "(geändert)" behind it); the top speed, and the 60 FPS switch when it is off; in a championship, below a gap (in TXT_PAUSE_LINES), what is
    # changed of "Gegner", "Items" and the track. The same size and order as in a challenge (pause_ch).
    # Stack: +40h the name of the class or the preset, +160h the eight values of a class, +180h the text, up to the end of the frame.
    a.label("pause_info")
    a.raw("C7 86 44 01 00 00 FF FF FF FF", "mov         dword ptr [esi+00000144h],0FFFFFFFFh")   # displaced
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"sub esp,{PAUSE_FRAME}; lea edi,[esp+0x180]; cmp [ebp+{at(a, CH_ACTIVE)}],0; jne. pause_ch",       # a challenge: its own lines
        f"cmp [ebx+0x10],5; jne pause_info_class; lea edx,[esp+0x40]; call tune_row_name; mov ecx,{TXT_PAUSE_PRESET}; jmp pause_info_head",
        f"pause_info_class:; mov eax,[ebx+0x10]; add eax,{TXT_CLASS0}; push eax; lea eax,[esp+0x44]; push eax; call tune_printf; add esp,8; mov ecx,{TXT_PAUSE_CLASS}",
        "pause_info_head:; lea eax,[esp+0x40]; push eax; push ecx; push edi; call tune_printf; add esp,12",
        # the top speed of a stock class: the built-in preset of the same number holds its values
        f"pause_info_values:; lea edx,[ebx+{TUNE_VALUES}]; cmp [ebx+0x10],5; je pause_info_top; mov ecx,[ebx+0x10]; shl ecx,4; lea edx,[ebp+ecx+{at(a, 'tune_presets')}]; mov ecx,{PRESET_VALUES - 1}",
        "pause_info_class_values:; movsx eax,word [edx+ecx*2]; mov [esp+ecx*4+0x160],eax; dec ecx; jns pause_info_class_values; lea edx,[esp+0x160]",
        f"pause_info_top:; mov eax,{TXT_PAUSE_TOP}; call top_text_pause",
        f"mov eax,[ebx+{PHYS_FLAG_OFFSET}]; shr eax,8; cmp eax,{PHYS_OFF_MAGIC}; jne pause_info_opp; push {TXT_PAUSE_PHYS}; call pause_end; push eax; call tune_printf; add esp,8",
        "pause_info_opp:; call pause_opp", f"pause_info_add:; push {PAUSE_Y_HEAD}; push edi; mov ecx,esi")
    assert all(TUNE_PRESETS[n][1][0] == round(100 * f) for n, f in enumerate((0.9, 1.1, 1.3)))
    assert PRESET_VALUES == 8
    a.call(ADD_LABEL)
    ins(a, f"add esp,{PAUSE_FRAME}; popad")
    a.jmp(PAUSE_PAGE_DONE)
    # eax = the end of the text at edi. Clobbers nothing else.
    ins(a, "pause_end:; mov eax,edi", "pause_end_next:; cmp byte [eax],0; je pause_end_out; inc eax; jmp pause_end_next", "pause_end_out:; ret")

    # Appends the lines "Gegner", "Items" and "Strecke" as they stand under the button "Erweitert" (erw_lines: only what is
    # changed) to the text at edi. A save without the fields gets them first (tune_defaults). Not in a time trial or a duel (no
    # computer karts; "Items" counts in championships only, items_on).
    # esi = menu, ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, "pause_opp:; cmp [ebx+28],0; je pause_opp_done; cmp [ebx+28],2; je pause_opp_done",
        f"call tune_defaults; sub esp,{CHAMP_LINE_BUF}; mov edx,esp; call erw_lines",
        f"cmp [ebp+{at(a, 'km_erwn')}],0; je pause_opp_none; mov eax,esp; mov edx,{PAUSE_LINE_CHARS}; call erw_wide; mov ecx,{TXT_PAUSE_LINES}; jb pause_opp_fits; mov ecx,{TXT_PAUSE_LINES_SMALL}",
        "pause_opp_fits:; mov edx,edi; call top_text_end",
        f"pause_opp_none:; add esp,{CHAMP_LINE_BUF}", "pause_opp_done:; ret")


def emit_speed(a):
    """The speed in the race, below "Runde" / "Position" (hud_speed)."""
    # The speed in the race, below "Runde" / "Position" (see HUD_SPEED_HOOK); esi = the Hud.
    # Stack: +0 scratch, +4 the y, +8 the text (100h bytes); the caller's frame starts at +128h.
    frame = 0x108 + 0x20
    # HUD_X_SITE: the x of the three lines (st(0) = the game's) moves right, then the two instructions that were there. Clobbers ecx.
    ins(a, f"hud_x:; pop ecx; push {f32(HUD_TEXT_X / HUD_X_GAME)}; fmul [esp]; mov [esp],ebp; fstp [esp+0x24]; push ecx; ret")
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
    # eax = the game's x of "Runde" (HUD_X_GAME times the x scale)
    ins(a, f"push {f32(HUD_X_GAME)}; fld [esp]; fmul [esp+{frame + 0x1C + 4}]; fstp [esp]; pop eax")
    a.raw("8B 8C 24 " + _le(frame + 0x10), "mov         ecx,dword ptr [esp+%08Xh]" % (frame + 0x10))   # the y scale
    a.call("st_hud")
    a.label("hud_speed_done")
    a.raw("81 C4 08 01 00 00", "add         esp,108h")
    a.raw("61", "popad")
    # The lines beside the icon are drawn: the game's own x back into the frame (hud_x). The times top right take it too: their x = the width - it.
    ins(a, f"push {f32(HUD_X_GAME)}; fld [esp]; fmul [esp+0x20]; fstp [esp+0x24]; add esp,4")
    a.raw("57", "push        edi")                       # displaced
    a.raw("8D 4C 24 28", "lea         ecx,[esp+28h]")
    a.jmp(HUD_SPEED_BACK)
