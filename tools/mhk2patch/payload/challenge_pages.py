"""The challenge menu: the draw from a seed, the medal times, the race mode page and the
challenge page.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


def ch_label(a, y, buf):                # Menu::AddLabel(text at [esp+buf], y + CH_LINES_DY), esi = menu
    t_mem(a, "8B", 0, CH_LINES_DY, "mov         eax,dword ptr %s")
    a.raw("05 " + _le(y), "add         eax,%s" % _imm(y))
    a.raw("50", "push        eax")
    a.raw("8D 84 24 " + _le(buf + 4), "lea         eax,[esp+%08Xh]" % (buf + 4))
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)


def ch_mod(a, n, label=None):           # eax = edx = the next number % n (unsigned); label: of a loop that draws again
    if label:
        a.label(label)
    a.call("ch_next")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("8B C2", "mov         eax,edx")


def emit_draw(a):
    """The draw of a challenge from its seed (ch_next, ch_draw), its medal times (ch_cum,
    ch_medals), today's day number (ch_today); settings.dat always gets the player's own
    settings (ch_save<n>). challenge_draw() and challenge_medals() are the same in Python."""
    # In place of "mov ecx,esi / call [eax+14h]" (File::Write of GameParameters, at both places
    # that save settings.dat): the file gets the player's own settings, never the challenge's.
    for k, va in enumerate(CH_SAVE_HOOKS):
        a.label("ch_save%d" % k)
        a.call("ch_swap_if")
        a.raw("8B CE", "mov         ecx,esi")
        a.raw("FF 50 14", "call        dword ptr [eax+14h]")
        a.call("ch_swap_if")
        a.jmp(va + 5)

    # xorshift32 on CH_SEED: eax = the next number. ebp = tune_T. Clobbers edx.
    a.label("ch_next")
    t_mem(a, "8B", 0, CH_SEED, "mov         eax,dword ptr %s")
    for op, sh in (("shl", 13), ("shr", 17), ("shl", 5)):
        a.raw("8B D0", "mov         edx,eax")
        a.raw("C1 %s %02X" % ("E2" if op == "shl" else "EA", sh), "%-11s edx,%s" % (op, _imm(sh)))
        a.raw("33 C2", "xor         eax,edx")
    t_mem(a, "89", 0, CH_SEED, "mov         dword ptr %s,eax")
    a.raw("C3", "ret")

    # eax = MurmurHash3's finalizer of eax (challenge_mix). Clobbers ecx.
    a.label("ch_mix")
    for k, shift in enumerate(CH_MIX_SHIFT):
        ins(a, f"mov ecx,eax; shr ecx,{shift}; xor eax,ecx")
        if k < len(CH_MIX_MUL):
            ins(a, f"imul eax,eax,{CH_MIX_MUL[k]}")
    ins(a, "ret")

    # The draw: eax = seed (100000..899999), CH_DAY = the day of a daily challenge or 0, CH_PRESET = the preset of a random
    # one (a daily one sets it here), ebx = GameParameters, ebp = tune_T. Writes the challenge's settings into
    # GameParameters (see challenge_draw). Whoever draws another challenge than the one shown must set CH_DAY and CH_PRESET
    # too, and set them back (chl_build). Clobbers eax, ecx, edx.
    # r -> p -> the start k (esi) and the length j (edi):
    ins(a, f"ch_draw:; push esi; push edi; mov [ebp+{at(a, CH_SEED0)}],eax; xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx",
        "dec eax; and eax,7; mov [ebx+0x20],eax",                              # the track: the first digit - 1
        f"imul eax,edx,{CH_R_MUL}; add eax,{CH_R_ADD}; xor edx,edx; div ecx",
        f"mov eax,edx; xor edx,edx; mov ecx,{CH_LENGTHS}; div ecx; mov esi,eax; mov edi,edx",
        "imul eax,esi; add eax,edi; xor edx,edx; div ecx; mov edi,edx",        # j = (j + k * k) % 250
        f"mov eax,edi; imul eax,edi; add eax,esi; xor edx,edx; mov ecx,{CH_STARTS}; div ecx",     # k = (k + j * j) % 400
        f"mov [ebp+{at(a, CH_TMP)}],edx; fild dword [ebp+{at(a, CH_TMP)}]; fdiv dword [ebp+{at(a, 'ch_starts')}]; fstp dword [ebp+{at(a, CH_START)}]",
        f"mov ecx,[ebx+0x20]; mov [ebp+{at(a, CH_TMP)}],edi; fild dword [ebp+{at(a, CH_TMP)}]",
        f"fmul dword [ebp+ecx*8+{at(a, 'ch_len_tab', 4)}]; fadd dword [ebp+ecx*8+{at(a, 'ch_len_tab')}]; fstp dword [ebp+{at(a, CH_LEN)}]",
        "pop edi; pop esi")
    # the driver and the tuning: the player's choice, or both from the day
    ins(a, f"mov edx,[ebp+{at(a, CH_DAY)}]; test edx,edx; jne ch_draw_daily; call ch_pick; mov [ebx+0x58],ecx; mov eax,[ebp+{at(a, CH_PRESET)}]",
        f"cmp eax,{CH_N_PRESETS}; jb. ch_draw_preset; mov eax,{TUNE_PRESET_DEFAULT}; jmp. ch_draw_preset",               # (an older or damaged list file)
        f"ch_draw_daily:; mov eax,edx; shr eax,1; or eax,{CH_PAIR_KEY}; call ch_mix; xor eax,edx; push eax",       # bit 0: a preset
        f"mov eax,edx; or eax,{CH_DAY_KEY}; call ch_mix; mov [ebp+{at(a, CH_SEED)}],eax")
    ch_mod(a, 7, "ch_draw_driver")
    ins(a, f"mov ecx,[ebx+0x20]; movzx ecx,byte [ebp+ecx+{at(a, 'ch_char_out')}]")
    a.raw("0F A3 C1", "bt          ecx,eax")
    ins(a, "jb ch_draw_driver")                                      # a driver that a daily one skips on this track
    a.raw("89 43 58", "mov         dword ptr [ebx+58h],eax")         # player 1's character
    ins(a, "pop eax; test al,1; je ch_draw_set")
    ch_mod(a, CH_DAY_SLOTS, "ch_draw_day_preset")
    ins(a, f"cmp eax,{len(CH_DAY_PRESETS)}; jae ch_draw_day_preset; movzx eax,byte [ebp+eax+{at(a, 'ch_day_presets')}]; mov ecx,[ebx+0x20]; mov ecx,[ebp+ecx*4+{at(a, 'ch_preset_out')}]")
    a.raw("0F A3 C1", "bt          ecx,eax")
    ins(a, "jb ch_draw_day_preset", f"ch_draw_preset:; mov [ebp+{at(a, CH_PRESET)}],eax; lea ecx,[eax+{CH_SET_COUNT}]; mov [ebp+{at(a, CH_SET)}],ecx",
        f"shl eax,4; lea ecx,[ebp+eax+{at(a, 'tune_presets')}]; jmp ch_draw_values")
    a.label("ch_draw_set")
    ch_mod(a, CH_SET_COUNT)
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    disp = tdisp(a, "ch_pair_out")                      # 8 bytes per track, bit = set
    a.raw("0F A3 84 CD " + _le(disp), "bt          dword ptr [ebp+ecx*8+%08Xh],eax" % disp)
    a.jcc_short("jb", "ch_draw_set")                 # a set the computer karts drive badly here
    t_mem(a, "89", 0, CH_SET, "mov         dword ptr %s,eax")
    a.raw("C1 E0 04", "shl         eax,4")
    t_lea(a, "ecx", "ch_sets")
    a.raw("03 C8", "add         ecx,eax")
    ins(a, f"mov [ebp+{at(a, CH_PRESET)}],-1", "ch_draw_values:")
    for k in range(PRESET_VALUES):
        if k:
            a.raw("0F B7 41 %02X" % (2 * k), "movzx       eax,word ptr [ecx+%s]" % _imm(2 * k))
        else:
            a.raw("0F B7 01", "movzx       eax,word ptr [ecx]")
        a.raw("89 83 " + _le(TUNE_VALUES + 4 * k), "mov         dword ptr [ebx+%08Xh],eax" % (TUNE_VALUES + 4 * k))
    a.raw("C7 43 10 05 00 00 00", "mov         dword ptr [ebx+10h],5")       # the tuning class
    a.raw("C7 43 1C 00 00 00 00", "mov         dword ptr [ebx+1Ch],0")       # time trial
    # 60 FPS physics on; the low byte is the game's own bool, which must stay the player's: with
    # 0 the race start (0x408777) takes the debug path (track from the config's "level", 150 cc,
    # Moorhuhn)
    assert CH_SWAP[3] == PHYS_FLAG_OFFSET
    t_mem(a, "8B", 0, CH_SAVE + 4 * 3, "mov         eax,dword ptr %s")
    a.raw("25 FF 00 00 00", "and         eax,0FFh")
    a.raw("0D " + _le(PHYS_MAGIC << 8), "or          eax,%s" % _imm(PHYS_MAGIC << 8))
    a.raw("89 43 %02X" % PHYS_FLAG_OFFSET, "mov         dword ptr [ebx+%s],eax" % _imm(PHYS_FLAG_OFFSET))
    a.call("ch_medals")
    a.raw("C3", "ret")

    # st0 = p (progress, 0 <= p < 1), ecx = the row of ch_cum_tab (ch_cum_row): st0 = the share of the lap time up to p
    # (ch_cum_tab, between two of its 65 points). ebp = tune_T. Clobbers eax, edx.
    cum = tdisp(a, "ch_cum_tab")
    a.label("ch_cum")
    a.raw("D9 C0", "fld         st(0)")
    t_mem(a, "D8", 1, "ch_n64", "fmul        dword ptr %s")
    a.raw("D9 C0", "fld         st(0)")
    t_mem(a, "D8", 4, "ch_half", "fsub        dword ptr %s")
    t_mem(a, "DB", 3, CH_TMP, "fistp       dword ptr %s")                    # j = floor(64 p)
    t_mem(a, "8B", 0, CH_TMP, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jge", "ch_cum_lo")
    a.raw("33 C0", "xor         eax,eax")
    a.label("ch_cum_lo")
    a.raw("83 F8 3F", "cmp         eax,3Fh")
    a.jcc_short("jle", "ch_cum_hi")
    a.raw("B8 3F 00 00 00", "mov         eax,3Fh")
    a.label("ch_cum_hi")
    t_mem(a, "89", 0, CH_TMP, "mov         dword ptr %s,eax")
    t_mem(a, "DA", 4, CH_TMP, "fisub       dword ptr %s")                    # 64 p - j
    a.raw("69 D1 " + _le(65 * 4), "imul        edx,ecx,%s" % _imm(65 * 4))
    a.raw("8D 14 82", "lea         edx,[edx+eax*4]")
    a.raw("D9 84 15 " + _le(cum + 4), "fld         dword ptr [ebp+edx+%08Xh]" % (cum + 4))
    a.raw("D8 A4 15 " + _le(cum), "fsub        dword ptr [ebp+edx+%08Xh]" % cum)
    a.raw("DE C9", "fmulp       st(1),st")
    a.raw("D8 84 15 " + _le(cum), "fadd        dword ptr [ebp+edx+%08Xh]" % cum)
    a.raw("DD D9", "fstp        st(1)")
    a.raw("C3", "ret")

    # What the player chose for random challenges (CH_PICK): eax = the preset, ecx = the driver. ebx = GameParameters,
    # ebp = tune_T. Clobbers nothing else.
    ins(a, f"ch_pick:; call ch_pick_get; movzx eax,cl; cmp eax,{CH_N_PRESETS}; jb ch_pick_driver; mov eax,{TUNE_PRESET_DEFAULT}",
        "ch_pick_driver:; movzx ecx,ch; cmp ecx,7; jb ch_pick_out; mov ecx,[ebx+0x58]")               # the player's own
    t_active(a)
    ins(a, f"je ch_pick_out; mov ecx,[ebp+{at(a, CH_SAVE + 4 * CH_SWAP.index(0x58))}]", "ch_pick_out:; ret")
    # ecx = CH_PICK (with two players what that player picked, km_tpoff), or its default without the marker. Clobbers eax.
    ins(a, f"ch_pick_get:; mov ecx,[ebp+{at(a, 'km_tpoff')}]; mov ecx,[ebx+ecx+{CH_PICK}]; mov eax,ecx; shr eax,16; cmp eax,{CH_PICK_MAGIC}; je ch_pick_get_out",
        f"mov ecx,{CH_PICK_MAGIC << 16 | CH_PICK_OWN << 8 | TUNE_PRESET_DEFAULT}", "ch_pick_get_out:; ret")
    # The preset of the next draw (CH_PRESET), of the seed eax: the one chosen, or the seed's first offer. Keeps all registers.
    ins(a, f"ch_pick_preset:; pushad; mov ecx,eax; call ch_mode; test eax,eax; jne ch_pick_offer; call ch_pick; jmp ch_pick_preset_set",
        f"ch_pick_offer:; mov eax,ecx; call ch_offers; movzx eax,byte [eax]", f"ch_pick_preset_set:; mov [ebp+{at(a, CH_PRESET)}],eax; popad; ret")

    # The medal times of the draw (ebx = GameParameters, ebp = tune_T; see challenge_medals); 0 when the preset is not
    # measured here. Clobbers eax, ecx, edx.
    a.label("ch_medals")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne ch_medals_none")          # two players: no medals
    ins(a, f"imul ecx,[ebx+0x20],{CH_PACE_COLS}; add ecx,[ebp+{at(a, CH_SET)}]; cmp [ebp+ecx*4+{at(a, 'ch_pace_pair')}],0; jne ch_medals_known", "ch_medals_none:")
    for k in range(3):
        t_store(a, CH_MEDALS + 4 * k, 0)
    ins(a, "ret", f"ch_medals_known:; movzx ecx,byte [ebp+ecx+{at(a, 'ch_cum_row')}]")      # the shape: the track's, or the pair's own
    t_mem(a, "D9", 0, CH_START, "fld         dword ptr %s")
    t_mem(a, "D8", 0, CH_LEN, "fadd        dword ptr %s")                    # the end
    t_mem(a, "D8", 2, "ch_one", "fcom        dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "ch_medals_end")                                         # end < 1
    t_mem(a, "D8", 4, "ch_one", "fsub        dword ptr %s")
    a.call("ch_cum")
    t_mem(a, "D8", 0, "ch_one", "fadd        dword ptr %s")
    a.jmp_short("ch_medals_start")
    a.label("ch_medals_end")
    a.call("ch_cum")
    a.label("ch_medals_start")
    t_mem(a, "D9", 0, CH_START, "fld         dword ptr %s")
    a.call("ch_cum")
    a.raw("DE E9", "fsubp       st(1),st")                                   # share of the lap
    t_mem(a, "8B", 0, CH_SET, "mov         eax,dword ptr %s")
    ins(a, f"imul ecx,[ebx+0x20],{CH_PACE_COLS}; add ecx,eax")                           # the track's row + the set or the preset
    disp = tdisp(a, "ch_pace_pair")
    a.raw("D8 8C 8D " + _le(disp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    disp = tdisp(a, "ch_pace_loss")
    a.raw("D8 84 85 " + _le(disp), "fadd        dword ptr [ebp+eax*4+%08Xh]" % disp)
    ins(a, f"xor edx,edx; cmp [ebp+{at(a, CH_DAY)}],0; je ch_medals_any; mov edx,[ebx+0x58]",      # who drives a random one splits nothing
        f"fmul [ebp+edx*4+{at(a, 'ch_pace_char')}]",
        # never faster than a full-throttle run of the driver (random: the Moorhuhn) with one Turbodose
        f"ch_medals_any:; mov ecx,[ebx+0x20]; fld [ebp+{at(a, CH_LEN)}]; fmul [ebp+ecx*4+{at(a, 'ch_paths')}]",
        f"imul ecx,eax,7; add ecx,edx; fmul [ebp+ecx*4+{at(a, 'ch_flat_pace')}]; fadd [ebp+eax*4+{at(a, 'ch_flat_start')}]")
    a.raw("D8 D1", "fcom        st(1)")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "ch_medals_karts")                                    # the longer one stays
    a.raw("D9 C9", "fxch        st(1)")
    ins(a, "ch_medals_karts:; fstp st(0)")
    for k in range(3):
        if k < 2:
            a.raw("D9 C0", "fld         st(0)")
        disp = tdisp(a, "ch_medal_factors") + 4 * k
        a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
        t_mem(a, "D8", 1, "ch_hundred", "fmul        dword ptr %s")
        a.raw("D9 FC", "frndint")
        t_mem(a, "D8", 0, "ch_medal_up", "fadd        dword ptr %s")
        t_mem(a, "D8", 1, "hundredth", "fmul        dword ptr %s")
        t_mem(a, "D9", 3, CH_MEDALS + 4 * k, "fstp        dword ptr %s")
    a.raw("C3", "ret")

    # eax = today, in days since 1601 (UTC). ebp = tune_T. Clobbers ecx, edx.
    a.label("ch_today")
    a.raw("83 EC 08", "sub         esp,8")
    a.raw("54", "push        esp")
    t_call_import(a, IMP_SYSTIME)
    # FILETIME / DAY_100NS, exact: the game runs the x87 in single precision (Direct3D), so a
    # float division put the day change up to about 20 minutes off midnight (UTC). DAY_100NS =
    # 2^14 * 52734375: a shift, then a 64 / 32 bit division in two steps.
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    a.raw("8B 54 24 04", "mov         edx,dword ptr [esp+4]")
    a.raw("0F AC D0 0E", "shrd        eax,edx,0Eh")
    a.raw("C1 EA 0E", "shr         edx,0Eh")
    a.raw("89 04 24", "mov         dword ptr [esp],eax")
    a.raw("B9 " + _le(DAY_100NS >> 14), "mov         ecx,%s" % _imm(DAY_100NS >> 14))
    a.raw("8B C2", "mov         eax,edx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C3", "ret")

    # eax = a day: eax = the seed of its daily challenge (challenge_daily_seed). Clobbers ecx, edx.
    ins(a, f"ch_daily_seed:; push esi; push edi; mov esi,eax; mov ecx,{CH_DAY_MUL}; mul ecx; mov ecx,{CH_TRACK_SEEDS}; div ecx; mov edi,edx",
        f"mov eax,esi; shr eax,3; imul eax,eax,{CH_DAILY_MUL}; shr eax,16; mov ecx,eax",       # the block's number
        "shr eax,3; and eax,3; lea eax,[eax+eax+1]; and esi,7; imul eax,esi; and ecx,6; add eax,ecx; and eax,7",
        f"inc eax; imul eax,eax,{CH_TRACK_SEEDS}; add eax,edi; pop edi; pop esi; ret")

    # eax = text id, edx = room for a std::string (1Ch bytes, not built yet): eax = the text.
    # Clobbers ecx, edx.
    a.label("ch_text")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.call(TEXTMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(GET_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("C3", "ret")


def emit_pages(a):
    """The race mode page with the picker of the players and "Herausforderung" (mode_build), the challenge page (ch_build) and
    the lines of the challenge drawn (ch_lines)."""
    # The race mode page (4), after the game built it (ecx = menu), in the main menu: the picker of the players, the pair of the
    # choice and "Herausforderung" (MODE_ITEMS); the item chosen last is selected. A challenge drawn before ends here.
    a.label("mode_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "eax", MAIN_PROGRAM)
    ins(a, "test eax,eax; je. mode_build_done; cmp esi,[eax+4]; jne. mode_build_done; call ch_disarm")
    ins(a, f"mov ecx,[esi+0x138]; sub ecx,[esi+0x134]; cmp ecx,{(MODE_ITEM_LINE + 1) * MENU_ITEM_SIZE}; jb. mode_build_done")
    item = lambda k, off=0: f"[ecx+{k * MENU_ITEM_SIZE + off}]"
    ins(a, f"mov eax,{MODE_ITEM_CH}; mov edx,{TXT_CH_MODE}; call ch_item_text",
        f"mov ecx,[esi+0x134]; mov {item(MODE_ITEM_PLAYERS)},3; mov {item(MODE_ITEM_CH)},1; mov {item(MODE_ITEM_CH, 0x28)},{f32(MODE_Y[2])}; mov {item(MODE_ITEM_LINE)},0",       # (the line above "Zwei Spieler")
        f"mov {item(MODE_ITEM_LINE_BACK, 0x28)},{f32(MODE_Y_LINE_BACK)}; mov {item(MODE_ITEM_BACK, 0x28)},{f32(MODE_Y_BACK)}",
        *(f"mov {item(k, 0x28)},{f32(y)}" for pair in MODE_ITEMS for k, y in zip(pair, MODE_Y)),
        f"mov edi,{MODE_ITEMS[1][0]}; cmp [ebp+{at(a, 'km_mode2')}],0; je mode_build_hide; mov edi,{MODE_ITEMS[0][0]}",
        "mode_build_hide:; mov eax,edi; call tp_no_item; lea eax,[edi+1]; call tp_no_item",
        # the selection
        f"mov eax,[ebp+{at(a, 'km_modeit')}]; cmp [ebp+{at(a, CH_FROM)}],0; je mode_build_last; mov [ebp+{at(a, CH_FROM)}],0; mov eax,{MODE_ITEM_CH}",
        f"mode_build_last:; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; cmp [ecx],1; je mode_build_select; mov eax,{sum(p[0] for p in MODE_ITEMS)}; sub eax,edi",      # (the first of the pair)
        f"mode_build_select:; mov [esi+0x148],eax; mov [ebp+{at(a, 'km_modetx')}],0; call mode_arrows")
    a.label("mode_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The challenge page (ecx = menu): the tabs, the buttons, and after a draw the lines with the
    # challenge. Stack: +0 and +20h two std::strings (track, character), +40h one for the time,
    # +60h the eight values as words, +70h two numbers, +80h the text (200h bytes; the first one only 180h: NAME, PART).
    CH_FRAME, CH_BUF = 0x280, 0x80
    NAME, PART = CH_BUF + 0x180, CH_BUF + 0x1A0          # the preset's name (20h bytes), ", Vorlage: <name>" (60h)
    a.label("ch_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("ch_tab_active")                            # items 0..2: the tabs
    a.call("ch_tabs")
    ins(a, f"mov eax,{TXT_CHL_SEED}; mov edx,{CH_Y_BOTTOM}; call tune_button")
    # CH_ITEM_SAVE: "Speichern" after a draw, "Gespeichert" (a label) once saved, else an empty label
    a.raw("BA " + _le(CH_Y_BOTTOM), "mov         edx,%s" % _imm(CH_Y_BOTTOM))
    a.raw("B8 " + _le(TXT_OPT_EMPTY), "mov         eax,%s" % _imm(TXT_OPT_EMPTY))
    t_active(a)
    a.jcc_short("je", "ch_build_save_label")
    a.raw("B8 " + _le(TXT_CH_SAVED), "mov         eax,%s" % _imm(TXT_CH_SAVED))
    disp = tdisp(a, CH_SAVED)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("jge", "ch_build_save_label")
    a.raw("B8 " + _le(TXT_CH_SAVE), "mov         eax,%s" % _imm(TXT_CH_SAVE))
    a.call("tune_button")
    a.jmp_short("ch_build_save_done")
    a.label("ch_build_save_label")
    a.call("tune_label")
    a.label("ch_build_save_done")
    for text_id, y in ((TXT_NEXT, CH_Y_BOTTOM), (TXT_BACK, CH_Y_BACK)):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    for item, x in zip((CH_ITEM_SEED, CH_ITEM_SAVE, CH_ITEM_NEXT), CH_X_BOTTOM):
        item_float(a, item, 0x24, x)
    t_active(a)
    a.jcc_near("je", "ch_build_title")
    t_store(a, CH_LINES_DY, 0)
    ins(a, f"cmp [ebp+{at(a, CH_DAY)}],0; je. ch_build_random")
    for row, y in enumerate(CH_Y_ROWS):                # CH_ITEM_ROW0..: the preset, the driver
        ins(a, f"mov eax,{row}; mov edx,{y}; call ch_row_add")
    y0, y1 = CH_Y_RANDOM_ROWS
    ins(a, "jmp. ch_build_lines", f"ch_build_random:; call ch_mode; test eax,eax; jne ch_build_no_preset; mov edx,{y0}; call ch_row_add; jmp ch_build_driver",
        f"ch_build_no_preset:; mov eax,{TXT_OPT_EMPTY}; mov edx,{y0}; call tune_label",                       # the offers stand here
        f"ch_build_driver:; mov eax,1; mov edx,{y1}; call ch_row_add; mov eax,{CH_ROW_MODE}; mov edx,{CH_Y_MODE}; call ch_row_add; call ch_mode; test eax,eax; je ch_build_no_offers",
        f"mov eax,[ebp+{at(a, CH_SEED0)}]; mov ecx,[ebp+{at(a, CH_PRESET)}]; mov edx,{y0}; call ch_offer_row", "ch_build_no_offers:")
    t_store(a, CH_LINES_DY, CH_RANDOM_DY)
    a.label("ch_build_lines")
    t_store(a, "km_chrows", 1)
    a.call("ch_lines")
    t_store(a, "km_chrows", 0)
    t_store(a, CH_LINES_DY, 0)
    a.jmp("ch_build_title")

    # The lines of the challenge drawn (esi = menu, ebx = GameParameters, ebp = tune_T), at
    # CH_Y_LINES + CH_LINES_DY: the seed or the date (then the preset, unless the page has a row for it: km_chrows), the changed values
    # and the top speed, the medal times (if there are any), the best time. Keeps ebx, esi, ebp.
    a.label("ch_lines")
    a.call("ch_map_load")
    # the pictures: the menu's own textures (loaded with the menu, gone with it), for ch_pics
    ins(a, f"mov eax,[ebx+0x20]; mov ecx,[esi+{MENU_TRACK_PICS}]; mov eax,[ecx+eax*4]; mov eax,[eax+{TEX_RASTER}]; mov [ebp+{at(a, 'km_chpics')}],eax",
        f"mov eax,[ebx+0x58]; mov eax,[esi+eax*4+{MENU_DRIVER_PICS}]; mov eax,[eax+{TEX_RASTER}]; mov [ebp+{at(a, 'km_chpics', 4)}],eax")
    a.raw("81 EC " + _le(CH_FRAME), "sub         esp,%s" % _imm(CH_FRAME))
    # ", Vorlage: ..." at +PART, or nothing
    ins(a, f"lea edx,[esp+{PART}]; mov byte [edx],0; cmp [ebp+{at(a, 'km_chrows')}],0; jne ch_lines_nopart; mov eax,[ebp+{at(a, CH_PRESET)}]; test eax,eax; js ch_lines_nopart",
        f"lea edx,[esp+{NAME}]; call tune_preset_name; lea eax,[esp+{NAME}]; push eax; push {TXT_CH_PART_PRESET}; lea eax,[esp+{PART + 8}]; push eax; call tune_printf; add esp,12",
        f"ch_lines_nopart:; lea eax,[esp+{PART}]")
    # four words: the date of a daily one (day, month, year) or the two blocks of the seed of a random one,
    # the preset's part (and one the text does not read)
    a.raw("89 44 24 78", "mov         dword ptr [esp+78h],eax")       # the preset's part (free until the medals)
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_lines_daily")
    a.raw("50", "push        eax")
    a.raw("FF 74 24 7C", "push        dword ptr [esp+7Ch]")         # the preset's part
    push_seed(a)
    a.raw("B9 " + _le(TXT_CH_DRAW_SEED), "mov         ecx,%s" % _imm(TXT_CH_DRAW_SEED))   # random: with its seed
    a.jmp_short("ch_lines_draw")
    a.label("ch_lines_daily")
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")
    a.call("ch_date")
    a.raw("52", "push        edx")                                   # year
    a.raw("51", "push        ecx")                                   # month
    a.raw("50", "push        eax")                                   # day
    a.raw("B9 " + _le(TXT_CH_DRAW_DATE), "mov         ecx,%s" % _imm(TXT_CH_DRAW_DATE))   # daily: with its date
    a.label("ch_lines_draw")
    a.raw("51", "push        ecx")
    a.raw("8D 84 24 " + _le(CH_BUF + 0x14), "lea         eax,[esp+%08Xh]" % (CH_BUF + 0x14))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 18", "add         esp,18h")
    ins(a, f"cmp [ebp+{at(a, 'km_chrows')}],2; je. ch_lines_values")       # (the tab "Level" has the seed beside the driver)
    ch_label(a, CH_Y_LINES[0], CH_BUF)
    a.label("ch_lines_values")
    # the tuning values and the top speed, in lines that leave room for the pictures
    for k in range(PRESET_VALUES):
        a.raw("8B 83 " + _le(TUNE_VALUES + 4 * k), "mov         eax,dword ptr [ebx+%08Xh]" % (TUNE_VALUES + 4 * k))
        a.raw("66 89 44 24 %02X" % (0x60 + 2 * k), "mov         word ptr [esp+%Xh],ax" % (0x60 + 2 * k))
    a.raw("8D 54 24 60", "lea         edx,[esp+60h]")
    a.raw("8D 84 24 " + _le(CH_BUF), "lea         eax,[esp+%08Xh]" % CH_BUF)
    a.raw("56", "push        esi")
    # (the top speed depends on the driver: none in the result of two players, who have one each, so no comma behind the values)
    ins(a, f"mov esi,{VALUES_CH}; cmp [ebp+{at(a, 'km_tp')}],0; je ch_lines_values_id; cmp [ebp+{at(a, 'km_tpphase')}],{TP_RESULT}; jne ch_lines_values_id; and esi,{VALUES_MORE - 1}", "ch_lines_values_id:")
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("8D BC 24 " + _le(CH_BUF), "lea         edi,[esp+%08Xh]" % CH_BUF)
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; je ch_lines_top; cmp [ebp+{at(a, 'km_tpphase')}],{TP_RESULT}; je ch_lines_notop", "ch_lines_top:")
    a.raw("B8 " + _le(TXT_CH_TOP), "mov         eax,%s" % _imm(TXT_CH_TOP))
    a.call("top_text")
    a.label("ch_lines_notop")
    ch_label(a, CH_Y_LINES[1], CH_BUF)
    # the medals: three times into the strings at +0, +20h, +40h, their texts at +70h..+78h
    ins(a, f"cmp [ebp+{at(a, CH_MEDALS)}],0; je. ch_lines_nomedal")
    medal_times(a, 0x70)
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # bronze
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # silver
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # gold
    a.raw("68 " + _le(TXT_CH_MEDALS), "push        %s" % _imm(TXT_CH_MEDALS))
    a.raw("8D 84 24 " + _le(CH_BUF + 0x10), "lea         eax,[esp+%08Xh]" % (CH_BUF + 0x10))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    ch_label(a, CH_Y_LINES[2], CH_BUF)
    medal_strings_free(a)
    a.label("ch_lines_nomedal")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne. ch_build_lines_done")            # two players: their page has the times
    # the best time (of the day, for the daily challenge of today)
    a.call("ch_best_ids")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("89 54 24 7C", "mov         dword ptr [esp+7Ch],edx")
    t_mem(a, "8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "ch_build_no_best")
    t_lea(a, "eax", CH_BEST)
    a.call("ch_tags")
    a.raw("52", "push        edx")                                         # the closing tag
    a.raw("50", "push        eax")                                         # the opening tag
    t_mem(a, "FF", 6, CH_BEST, "push        dword ptr %s")
    a.raw("8D 44 24 4C", "lea         eax,[esp+4Ch]")
    a.raw("50", "push        eax")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("59", "pop         ecx")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("57", "push        edi")
    a.raw("8D 84 24 " + _le(CH_BUF + 0x10), "lea         eax,[esp+%08Xh]" % (CH_BUF + 0x10))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("8D 4C 24 40", "lea         ecx,[esp+40h]")
    a.call(STR_DTOR)
    a.jmp_short("ch_build_best")
    a.label("ch_build_no_best")
    a.raw("FF 74 24 7C", "push        dword ptr [esp+7Ch]")
    a.raw("8D 84 24 " + _le(CH_BUF + 4), "lea         eax,[esp+%08Xh]" % (CH_BUF + 4))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ch_build_best")
    ins(a, f"cmp [ebp+{at(a, CH_MEDALS)}],0; je ch_build_best_up")
    ch_label(a, CH_Y_LINES[3], CH_BUF)
    ins(a, "jmp ch_build_lines_done", "ch_build_best_up:")          # no medals: in their place
    ch_label(a, CH_Y_LINES[2], CH_BUF)
    a.label("ch_build_lines_done")
    a.raw("81 C4 " + _le(CH_FRAME), "add         esp,%s" % _imm(CH_FRAME))
    a.raw("C3", "ret")
    a.label("ch_build_title")
    a.raw("B8 " + _le(TXT_CH_TITLE), "mov         eax,%s" % _imm(TXT_CH_TITLE))
    a.call("tune_title")
    ins(a, f"mov ecx,[esi+0x134]; mov edx,{TAB_X_KEYS[0]}; call tab_keys_label")      # "Q / E", behind the items that have a number
    a.call("ch_tab_select")
    t_active(a)
    a.jcc_short("je", "ch_build_done")
    ch_select(a, CH_ITEM_NEXT)                         # with a challenge drawn: "Weiter"
    a.label("ch_build_done")
    a.call("hot_hint")                                 # the keys R and Entf for the rows: the last item
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The main menu with a challenge drawn (from main_build; ecx = menu, ebp pushed and = tune_T, then the return address and
    # the address of the page number): its race is over, since every other way out of the challenge pages goes through page 4
    # (ch_disarm). The page that started the race comes in place of the main menu, as in tour_build.
    # After a race GameParameters hold the player's own settings again (CH_SAVE has them too), so the challenge is drawn anew:
    # ch_draw writes every field of CH_SWAP, CH_DAY, CH_PRESET and CH_VER are still those of the race.
    ins(a, "ch_return:; push ebx; push ecx")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_draw; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_LV}; jne ch_return_drawn; call lv_return",
        f"ch_return_drawn:; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_TP}; jne ch_return_one; call tp_return", "ch_return_one:; call ch_after_take; pop ecx; pop ebx")
    ins(a, f"mov edx,[ebp+{at(a, 'km_chpage')}]; pop ebp; mov eax,[esp+4]; cmp edx,{PAGE_LV}; je ch_return_level; cmp edx,{PAGE_TP}; je ch_return_two; cmp edx,{PAGE_CHL}; je ch_return_list; mov [eax],{PAGE_CH}; jmp. ch_build",
        f"ch_return_list:; mov [eax],{PAGE_CHL}; jmp. chl_build", f"ch_return_level:; mov [eax],{PAGE_LV}; jmp. lv_build", f"ch_return_two:; mov [eax],{PAGE_TP}; jmp. tp_build")

    # The button for the next one was pressed: its page shows and draws it, then starts it with its first input (ch_after_go).
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx.
    near(a, f"ch_after_take:; mov eax,[ebp+{at(a, 'km_chnext')}]; test eax,eax; je ch_after_take_out; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_LV}; jne ch_after_take_list; jmp lv_goto",
         f"ch_after_take_list:; mov [ebp+{at(a, CHL_SEL)}],eax; sub eax,{CHL_ROWS - 1}; cmp eax,[ebp+{at(a, CHL_TOP)}]; jle ch_after_take_load; mov [ebp+{at(a, CHL_TOP)}],eax",
         "ch_after_take_load:; jmp chl_load", "ch_after_take_out:; ret")
    # "Not equal": the page is to start its challenge now (once). ebp = tune_T. Clobbers eax.
    ins(a, f"ch_after_go:; mov eax,[ebp+{at(a, 'km_chnext')}]; mov [ebp+{at(a, 'km_chnext')}],0; test eax,eax; ret")

    # The tab row (esi = menu, eax = the active tab): CH_TABS buttons at CH_Y_TABS, behind the items
    # so far, the active one orange. ebp = tune_T. Keeps ebx, esi, ebp.
    a.label("ch_tabs")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("ch_tabs_one")
    a.raw("8D 83 " + _le(TXT_CH_TAB), "lea         eax,[ebx+%08Xh]" % TXT_CH_TAB)
    a.raw("3B DF", "cmp         ebx,edi")
    a.jcc_short("jne", "ch_tabs_add")
    a.raw("83 C0 %02X" % CH_TABS, "add         eax,%s" % _imm(CH_TABS))   # the active one: TXT_CH_TAB_ON
    a.label("ch_tabs_add")
    a.raw("BA " + _le(CH_Y_TABS), "mov         edx,%s" % _imm(CH_Y_TABS))
    a.call("tune_button")
    a.raw("43", "inc         ebx")
    a.raw("83 FB %02X" % CH_TABS, "cmp         ebx,%s" % _imm(CH_TABS))
    a.jcc_short("jb", "ch_tabs_one")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")   # behind the last item
    a.raw("2D " + _le(CH_TABS * MENU_ITEM_SIZE), "sub         eax,%s" % _imm(CH_TABS * MENU_ITEM_SIZE))
    for k, x in enumerate(CH_X_TABS):
        item_float(a, k, 0x24, x)
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # eax = the active tab of page 22h: Täglich with a daily challenge drawn, else Zufall (a random
    # draw or a seed typed in). ebp = tune_T.
    a.label("ch_tab_active")
    a.raw("33 C0", "xor         eax,eax")
    disp = tdisp(a, CH_DAY)
    a.raw("39 85 " + _le(disp), "cmp         dword ptr [ebp+%08Xh],eax" % disp)
    a.raw("0F 94 C0", "sete        al")
    a.raw("40", "inc         eax")
    a.raw("C3", "ret")
    assert (CH_TAB_DAILY, CH_TAB_RANDOM) == (1, 2)

    # "menu select" on the active tab (esi = menu, ebp = tune_T): "not equal" for a click (the left button went down in this
    # frame, as InputController::Read asks it); "equal" for a key (user 2026-12-23: as "down"): the sound of "down" in place
    # of the click, and the mouse lets go, else one resting on the tab would select it again. Clobbers eax, ecx, edx.
    ins(a, f"ch_tab_key:; call {MOUSE_INSTANCE}; mov edx,[eax+0x2C]; not edx; and edx,[eax+0x30]; test dl,1; jne ch_tab_key_out")
    t_store(a, CLK_PEND, 0)
    ins(a, "mov [esi+0x150],0x358637BD; call pick_sound; xor eax,eax", "ch_tab_key_out:; ret")

    # Page 22h (esi = menu): the selection on the active tab.
    a.label("ch_tab_select")
    a.call("ch_tab_active")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.raw("C3", "ret")


def emit_input(a):
    """The input of the challenge page and of the race mode page (ch_update, mode_update)."""
    # The challenge page's input (ecx = menu, [esp+4] = frame time).
    # The tabs: left / right on a tab selects its neighbour (tab_side); up / down (and left /
    # right on the other buttons) move between the tab row and the buttons below it, as if the
    # active tab stood alone above them: down from a tab to "Weiter", up from a tab to
    # "Zurück", from below onto the tab row to the active tab.
    a.label("ch_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    nav_keys(a, "ch_update")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    t_mem(a, "89", 0, CHL_PREV, "mov         dword ptr %s,eax")      # the item before this frame's move
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov(a, "ebx", GP_POINTER)
    a.call("hot_show")
    tab_side(a, "ch_update", CH_ITEM_LEVEL)
    # up and down from the rows (the choice, the preset or the offers, the driver), then what else the row selected takes
    # (ch_row_input, ch_offer_input)
    n_rows = CH_ITEM_OFFER_END - CH_ITEM_ROW0
    ins(a, f"mov eax,[ebp+{at(a, CHL_PREV)}]; sub eax,{CH_ITEM_ROW0}; cmp eax,{n_rows}; jae ch_update_norow; test edi,3; je ch_update_norow",
        "call ch_row_way; mov [esi+0x148],eax; jmp. tune_out",
        f"ch_update_norow:; mov eax,[esi+0x148]; sub eax,{CH_ITEM_ROW0}; cmp eax,{n_rows}; jae ch_update_rows_done; cmp eax,{CH_ITEM_OFFER0 - CH_ITEM_ROW0}; jae ch_update_offer",
        "call ch_row_input; jmp ch_update_row_took", "ch_update_offer:; call ch_offer_input", "ch_update_row_took:; je ch_update_rows_done; push [esi+0x148]")
    ch_page(a, PAGE_CH)
    ins(a, "pop eax; mov [esi+0x148],eax; jmp. tune_out", "ch_update_rows_done:")
    button_way(a, "ch_update", CH_TABS, "ch_update_below")
    list_side(a, "ch_update")
    a.raw("F7 C7 03 00 00 00", "test        edi,3")
    a.jcc_short("je", "ch_update_keys_done")
    t_mem(a, "8B", 0, CHL_PREV, "mov         eax,dword ptr %s")
    a.raw("83 F8 %02X" % CH_TABS, "cmp         eax,%s" % _imm(CH_TABS))
    a.jcc_short("jae", "ch_update_below")
    a.raw("F7 C7 01 00 00 00", "test        edi,1")
    a.jcc_short("je", "ch_update_tab_up")
    a.call("ch_down")                                     # down from a tab
    a.jmp_short("ch_update_keys_done")
    a.label("ch_update_tab_up")
    ch_select(a, CH_ITEM_BACK)
    a.jmp_short("ch_update_keys_done")
    a.label("ch_update_below")
    a.raw("83 BE 48 01 00 00 %02X" % CH_TABS, "cmp         dword ptr [esi+00000148h],%s" % _imm(CH_TABS))
    a.jcc_short("jae", "ch_update_keys_done")
    a.call("ch_tab_select")                               # onto the tab row: the active tab
    a.label("ch_update_keys_done")
    a.label("ch_update_way_done")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "ch_update_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    ins(a, "call ch_tab_active; cmp eax,[esi+0x148]; jne ch_update_select; call ch_tab_key; jne ch_update_select")
    a.call("ch_down")                                     # Enter on the active tab: as "down"
    a.jmp("tune_out")
    a.label("ch_update_select")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    for item, label in ((CH_ITEM_LEVEL, "lv_tab"), (CH_ITEM_RANDOM, "ch_update_random"), (CH_ITEM_DAILY, "ch_update_daily"),
                        (CH_ITEM_LIST, "ch_update_list"), (CH_ITEM_SEED, "chl_update_seed"), (CH_ITEM_SAVE, "ch_update_save"),
                        (CH_ITEM_NEXT, "ch_update_go"), (CH_ITEM_BACK, "ch_update_back")):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_near("je", label)
    a.jmp("tune_out")
    a.label("ch_update_random")
    t_store(a, CH_DAY, 0)
    a.call("ch_random_seed")
    a.jmp_short("ch_update_draw")
    a.label("ch_update_daily")
    a.call("ch_today")
    t_mem(a, "89", 0, CH_DAY, "mov         dword ptr %s,eax")
    a.call("ch_daily_seed")
    a.label("ch_update_draw")
    a.call("lv_off")
    a.call("ch_arm")                                   # (keeps eax: the seed)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "tune_out")
    t_store(a, CH_VER, CH_DRAW_VERSION)                # Zufall and Täglich draw with the newest version
    a.call("ch_pick_preset")
    a.call("ch_draw")
    a.call("chl_find")
    ch_page(a, PAGE_CH)
    a.call("ch_tab_select")
    a.call("ch_keep")
    a.jmp("tune_out")
    a.label("ch_update_list")                      # the list page, its newest entry drawn
    t_store(a, CHL_TOP, 0)
    t_store(a, CHL_SEL, 0)
    a.call("chl_load")
    ch_page(a, PAGE_CHL)
    ch_select(a, CHL_ITEM_TAB0 + CH_TAB_LIST)
    t_store(a, CHL_PREV, CHL_ITEM_TAB0 + CH_TAB_LIST)
    a.call("ch_keep")
    a.jmp("tune_out")

    # eax = a random seed (challenge_random_seed). Clobbers ecx, edx.
    a.label("ch_random_seed")
    t_call_import(a, IMP_TICKS)
    ins(a, f"call ch_mix; xor edx,edx; mov ecx,{CH_SEED_COUNT}; div ecx; lea eax,[edx+{CH_SEED_FIRST}]; ret")

    # Down from the tabs: the first row, or "Weiter" where the rows are labels (Täglich). esi = menu. Clobbers eax.
    ins(a, f"ch_down:; mov eax,[esi+0x134]; cmp [eax+{CH_ITEM_ROW0 * MENU_ITEM_SIZE + MENU_ITEM_SIZE}],3; mov eax,{CH_ITEM_MODE}; je ch_down_to; mov eax,{CH_ITEM_NEXT}",
        "ch_down_to:; mov [esi+0x148],eax; ret")

    # The tab's page is there: the button that Q or E keeps (km_chbtn, tab_side) is selected again. "Weiter" stands in for
    # "Speichern" where that is none (saved already, or the list with its "Löschen"), "Seed eingeben" for "Weiter" on
    # an empty list. The mouse lets go, as in tab_nav: it may lie on "Löschen" now. esi = menu, ebp = tune_T. Clobbers eax, ecx.
    ins(a, f"ch_keep:; mov eax,[ebp+{at(a, 'km_chbtn')}]; test eax,eax; je. ch_keep_out; mov [ebp+{at(a, 'km_chbtn')}],0; dec eax; cmp [esi+0x140],{PAGE_CHL}; je ch_keep_list; cmp [esi+0x140],{PAGE_LV}; je ch_keep_level",
        f"cmp eax,{CH_BTN_MIDDLE}; jne ch_keep_page; mov ecx,[esi+0x134]; cmp [ecx+{CH_ITEM_SAVE * MENU_ITEM_SIZE}],1; je ch_keep_page; mov eax,{CH_BTN_NEXT}",
        f"ch_keep_page:; add eax,{CH_ITEM_SEED}; jmp ch_keep_set",
        # a level: "Zurück" stands in for "Weiter" where it is locked
        f"ch_keep_level:; cmp eax,{CH_BTN_MIDDLE}; jne ch_keep_level_next; mov ecx,[esi+0x134]; cmp [ecx+{CHL_ITEM_DELETE * MENU_ITEM_SIZE}],1; je ch_keep_there; mov eax,{CH_BTN_NEXT}",
        f"ch_keep_level_next:; cmp eax,{CH_BTN_NEXT}; jne ch_keep_there; cmp [ebp+{at(a, 'km_lvlock')}],0; je ch_keep_there; mov eax,{CH_BTN_BACK}; jmp ch_keep_there",
        f"ch_keep_list:; cmp eax,{CH_BTN_MIDDLE}; jne ch_keep_next; mov eax,{CH_BTN_NEXT}",
        f"ch_keep_next:; cmp eax,{CH_BTN_NEXT}; jne ch_keep_there; cmp [ebp+{at(a, CHL_COUNT)}],0; jne ch_keep_there; xor eax,eax",
        f"ch_keep_there:; add eax,{CHL_ITEM_SEED}; mov [ebp+{at(a, CHL_PREV)}],eax",
        "ch_keep_set:; mov [esi+0x148],eax; mov [esi+0x150],0x358637BD", "ch_keep_out:; ret")
    assert CH_BTN_SEED == 0 and CH_ITEM_BACK - CH_ITEM_SEED == CHL_ITEM_BACK - CHL_ITEM_SEED == CH_BTN_BACK

    # A tab chosen (ecx = the tab; ebx = GameParameters, esi = menu, ebp = tune_T, the registers of
    # a page input pushed): Level opens its page, Täglich draws today's challenge, Zufall a new one each time, Gespeicherte
    # opens the list page.
    a.label("ch_tab_go")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "lv_tab")
    a.raw("49", "dec         ecx")
    a.jcc_near("je", "ch_update_daily")
    a.raw("49", "dec         ecx")
    a.jcc_near("je", "ch_update_random")
    a.jmp("ch_update_list")
    a.label("ch_update_save")
    a.call("ch_save")
    a.call("play_toggle")
    ch_page(a, PAGE_CH)
    ch_select(a, CH_ITEM_SAVE)                         # grey now, and still selected
    a.call("sel_keep")
    a.jmp("tune_out")
    a.label("ch_update_go")
    t_active(a)
    a.jcc_near("je", "tune_out")
    t_store(a, "km_chpage", PAGE_CH)
    a.raw("8B CE", "mov         ecx,esi")
    a.call(START_RACE)
    a.jmp("tune_out")
    a.label("ch_update_back")
    a.call("ch_disarm")
    t_store(a, CH_FROM, 1)
    ch_page(a, PAGE_MODE)
    a.jmp("tune_out")

    # The race mode page's input (ecx = menu, [esp+4] = frame time): the game's own handler, then left / right or a click on an arrow of
    # the picker, and "menu select" on "Herausforderung". The choice and the item stay while the game runs (km_mode2, km_modeit).
    ins(a, "mode_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base")
    nav_keys(a, "mode_update")
    ins(a, "call mode_arrows")
    ins(a, f"mov eax,[esi+0x148]; mov [ebp+{at(a, CHL_PREV)}],eax; push [esp+20]; mov ecx,esi")
    a.call(PAGE_UPDATE_MAIN)
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"mov ecx,[esi+0x140]; cmp ecx,{PAGE_MODE}; je mode_update_here; cmp ecx,8; je mode_update_race; test ecx,ecx; jne mode_update_out; mov [ebp+{at(a, 'km_modeit')}],0; jmp mode_update_out",
        # one of the game's four: its item from the game mode 0..3 it has set
        f"mode_update_race:; mov ecx,[ebx+0x1C]; cmp ecx,2; jb mode_update_item; inc ecx", f"mode_update_item:; inc ecx; mov [ebp+{at(a, 'km_modeit')}],ecx",
        "mode_update_out:; pop ebp; pop edi; pop esi; pop ebx; ret 4", "mode_update_here:")
    assert MODE_ITEMS == ((1, 2), (4, 5))
    # up and down by the places (grid_target): for two players the pair stands above the item before it
    ins(a, f"test edi,3; je mode_update_noway; mov ecx,edi; and ecx,1; mov eax,[ebp+{at(a, CHL_PREV)}]; mov [ebp+{at(a, 'km_gx')}],0; call grid_target; mov [esi+0x148],eax; jmp. tune_out", "mode_update_noway:")
    ins(a, f"mov eax,[esi+0x148]; cmp eax,{MODE_ITEM_CH}; je mode_update_ch; cmp eax,{MODE_ITEM_PLAYERS}; jne. tune_out")
    for name in (STR_MENU_LEFT, STR_MENU_RIGHT):
        t_lea(a, "eax", name)
        ins(a, "call tune_pressed; je mode_update_flip")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne. tune_out; mov eax,[esi+0x14C]; dec eax; cmp eax,1; ja. tune_out; mov byte [esi+0x19D],1",                       # the arrow under the mouse
        f"mode_update_flip:; xor [ebp+{at(a, 'km_mode2')}],1; call play_toggle")
    ch_page(a, PAGE_MODE)
    ch_select(a, MODE_ITEM_PLAYERS)
    ins(a, "jmp. tune_out", "mode_update_ch:")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, f"call tune_pressed; jne. tune_out; mov [ebp+{at(a, 'km_modeit')}],{MODE_ITEM_CH}; cmp [ebp+{at(a, 'km_mode2')}],0; je. lv_tab; jmp. tp_open")      # one player: Level, the next one to do drawn


def emit_mode_arrows(a):
    """The arrows of the picker on the race mode page: smaller while its row is not selected."""
    # esi = menu, ebp = tune_T: the picker gets the text of its state when that changes (km_modetx). Clobbers eax, ecx, edx.
    ins(a, f"mode_arrows:; mov edx,[ebp+{at(a, 'km_mode2')}]; add edx,{TXT_MODE_PLAYERS}; cmp [esi+0x148],{MODE_ITEM_PLAYERS}; je mode_arrows_id; add edx,{TXT_MODE_PLAYERS_OFF - TXT_MODE_PLAYERS}",
        f"mode_arrows_id:; cmp edx,[ebp+{at(a, 'km_modetx')}]; je mode_arrows_out; mov [ebp+{at(a, 'km_modetx')}],edx; mov eax,{MODE_ITEM_PLAYERS}; call ch_item_text", "mode_arrows_out:; ret")


def emit_rows(a):
    """The rows of the preset, the driver and the choice on the challenge pages (ch_row_add, ch_row_input, ch_preset_text)."""
    # edx = a buffer (40h bytes): the name of the challenge's preset, or what a daily one with a tuning set has instead.
    # Clobbers eax, ecx, edx.
    ins(a, f"ch_preset_text:; mov eax,[ebp+{at(a, CH_PRESET)}]; test eax,eax; jns. tune_preset_name; push {TXT_CH_PRESET_SET}; push edx; call tune_printf; add esp,8; ret")

    # Adds row eax (0 the preset, 1 the driver, 2 the choice) at y edx: an arrow item, for a daily challenge a label (empty for the driver). esi = menu,
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.   frame: +0 the text, +80h the name
    ins(a, "ch_row_add:; push edi; push edx; sub esp,0xC0; mov edi,eax; lea edx,[esp+0x80]; test edi,edi; jne ch_row_add_other; call ch_preset_text; jmp ch_row_add_text",
        f"ch_row_add_other:; cmp edi,{CH_ROW_MODE}; jne ch_row_add_driver; call ch_mode; add eax,{TXT_CH_MODE0}; push eax; push edx; call tune_printf; add esp,8",
        f"lea eax,[esp+0x80]; push eax; mov eax,{TXT_CH_ROW_MODE}; jmp ch_row_add_print",
        f"ch_row_add_driver:; cmp [ebp+{at(a, CH_DAY)}],0; je ch_row_add_name; mov byte [esp],0; jmp. ch_row_add_label",       # (the picture says it)
        f"ch_row_add_name:; mov eax,[ebx+0x58]; add eax,{TXT_CH_CHAR0}; push eax; push edx; call tune_printf; add esp,8",
        f"ch_row_add_text:; lea eax,[esp+0x80]; push eax; lea eax,[edi+{TXT_CH_ROW0}]; cmp [ebp+{at(a, CH_DAY)}],0; je ch_row_add_print; add eax,{CH_ROWS}",
        f"ch_row_add_print:; push eax; lea eax,[esp+8]; push eax; call tune_printf; add esp,12",
        f"cmp [ebp+{at(a, CH_DAY)}],0; jne ch_row_add_label; push [esp+0xC0]; lea eax,[esp+4]; push eax; mov ecx,esi")
    a.call(ADD_BUTTON)
    ins(a, "mov [eax],3; jmp ch_row_add_out", "ch_row_add_label:; push [esp+0xC0]; lea eax,[esp+4]; push eax; mov ecx,esi")
    a.call(ADD_LABEL)
    ins(a, "ch_row_add_out:; add esp,0xC0; pop edx; pop edi; ret")

    # The input of row eax (selected; esi = menu, ebx = GameParameters, ebp = tune_T): left / right or a click on an arrow
    # goes to the next preset or driver, round the list, R takes another one at random, Entf "250 cc" or the player's own
    # driver. In the row of the choice all of them take the other one, Entf all presets. Then the challenge is drawn again with it. "equal": nothing pressed; else the page has to be built anew.
    # Clobbers eax, ecx, edx.
    ins(a, f"ch_row_input:; push edi; mov edi,eax; call hot_take; test eax,eax; je. ch_row_keys; cmp eax,{HOT_STD}; je ch_row_std; cmp edi,{CH_ROW_MODE}; je. ch_row_flip",
        f"call ch_pick; mov edx,eax; mov eax,{CH_N_PRESETS}; test edi,edi; je ch_row_random; mov edx,ecx; mov eax,7", "ch_row_random:; call random_preset; jmp. ch_row_set",
        f"ch_row_std:; xor eax,eax; cmp edi,{CH_ROW_MODE}; je. ch_row_mode; mov eax,{TUNE_PRESET_DEFAULT}; test edi,edi; je. ch_row_set; mov eax,{CH_PICK_OWN}; jmp. ch_row_set", "ch_row_keys:")
    for name, step in ((STR_MENU_LEFT, -1), (STR_MENU_RIGHT, 1)):
        t_lea(a, "eax", name)
        ins(a, f"call tune_pressed; mov edx,{step}; je ch_row_step")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne. ch_row_none; mov edx,[esi+0x14C]; lea edx,[edx+edx-3]; cmp edx,1; je ch_row_click; cmp edx,-1; jne. ch_row_none",     # the arrow under the mouse
        "ch_row_click:; mov byte [esi+0x19D],1",                                                      # (the mouse stays on it)
        f"ch_row_step:; cmp edi,{CH_ROW_MODE}; je. ch_row_flip; push edx; call ch_pick; pop edx; test edi,edi; je ch_row_step_preset; mov eax,ecx; mov ecx,7; jmp ch_row_step_add",
        # the preset: the next one in the order of its list (CH_PRESET_ORDER, FFh at both ends)
        f"ch_row_step_preset:; lea ecx,[ebp+{at(a, 'step_order_chal')}]", "ch_row_step_find:; inc ecx; cmp byte [ecx],al; jne ch_row_step_find",
        f"movzx eax,byte [ecx+edx]; cmp eax,255; jne ch_row_set; movzx eax,byte [ebp+{at(a, 'step_order_chal', 1)}]; cmp edx,1; je ch_row_set",
        f"movzx eax,byte [ebp+{at(a, 'step_order_chal', CH_N_PRESETS)}]; jmp ch_row_set",
        "ch_row_step_add:; add eax,edx; jns ch_row_step_hi; lea eax,[ecx-1]", "ch_row_step_hi:; cmp eax,ecx; jb ch_row_set; xor eax,eax",
        # eax = the new one: into CH_PICK, and the preset into CH_PRESET
        "ch_row_set:; push eax; call ch_pick_get; pop eax; test edi,edi; jne ch_row_set_driver; and ecx,0xFFFFFF00; or ecx,eax; jmp ch_row_store",
        "ch_row_set_driver:; and ecx,0xFFFF00FF; shl eax,8; or ecx,eax", f"ch_row_store:; mov edx,[ebp+{at(a, 'km_tpoff')}]; mov [ebx+edx+{CH_PICK}],ecx; test edi,edi; jne ch_row_draw",
        f"ch_row_first:; mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_pick_preset",
        f"ch_row_draw:; mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_draw; call chl_find; call play_toggle; or eax,1; pop edi; ret",
        "ch_row_none:; xor eax,eax; pop edi; ret",
        # the choice: the other one, or eax (0 all presets); the preset is then the player's own or the first offer
        f"ch_row_flip:; call ch_mode; dec eax", f"ch_row_mode:; test eax,eax; je ch_row_mode_set; mov eax,{CH_MODE_OFFERS}",
        f"ch_row_mode_set:; mov [ebx+{CH_MODE}],eax; jmp. ch_row_first")


def emit_offers(a):
    """The three presets that a seed offers (ch_offers; challenge_offers() is the same in Python), their buttons
    (ch_offer_row) and the input of Zufall's choice between all presets and them."""
    # eax = 1: Zufall shows the offers, 0: all presets. ebx = GameParameters. Clobbers nothing else.
    ins(a, f"ch_mode:; xor eax,eax; cmp [ebx+{CH_MODE}],{CH_MODE_OFFERS}; jne ch_mode_out; inc eax", "ch_mode_out:; ret")

    # eax = a seed: eax -> its three offers, one byte each. ebp = tune_T. Clobbers ecx, edx.
    ins(a, f"ch_offers:; push eax; or eax,{CH_OFFER_KEY}; call ch_mix; and eax,{CH_OFFER_ROWS - 1}; lea eax,[eax+eax*2]; pop ecx; push eax; mov eax,ecx",
        f"xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx; dec eax; and eax,7; imul eax,eax,{CH_OFFER_ROWS * CH_N_OFFERS}; pop ecx; add eax,ecx",
        f"lea eax,[ebp+eax+{at(a, 'ch_offer_tab')}]; ret")

    # eax = the place 0..2 of CH_PRESET in the offers of the seed drawn (0 when it is none of them). Clobbers ecx, edx.
    ins(a, f"ch_offer_cur:; mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_offers; mov edx,[ebp+{at(a, CH_PRESET)}]; xor ecx,ecx",
        f"ch_offer_cur_one:; cmp dl,byte [eax+ecx]; je ch_offer_cur_out; inc ecx; cmp ecx,{CH_N_OFFERS}; jb ch_offer_cur_one; xor ecx,ecx",
        "ch_offer_cur_out:; mov eax,ecx; ret")

    # Adds the offers of the seed eax as three buttons at y edx, the preset ecx in green (-1: none). For every page that lets
    # a player choose among them: it takes the seed, not the one drawn. esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    # frame: +0 the text, +80h the name, +C0h the preset chosen, +C4h y
    ins(a, f"ch_offer_row:; push edi; push ebx; push edx; push ecx; push eax; mov eax,[esi+0x138]; sub eax,[esi+0x134]; cdq; mov ecx,{MENU_ITEM_SIZE}; idiv ecx; mov [ebp+{at(a, 'km_choff')}],eax; pop eax; call ch_offers; mov edi,eax; xor ebx,ebx; sub esp,0xC0",
        "ch_offer_row_one:; movzx eax,byte [edi+ebx]; lea edx,[esp+0x80]; call tune_preset_name; movzx eax,byte [edi+ebx]",
        f"mov ecx,{TXT_CH_OFFER}; cmp eax,[esp+0xC0]; jne ch_offer_row_text; mov ecx,{TXT_CH_OFFER_ON}",
        "ch_offer_row_text:; lea eax,[esp+0x80]; push eax; push ecx; lea eax,[esp+8]; push eax; call tune_printf; add esp,12",
        "push [esp+0xC4]; lea eax,[esp+4]; push eax; mov ecx,esi")
    a.call(ADD_BUTTON)
    ins(a, f"mov ecx,[ebp+ebx*4+{at(a, 'ch_offer_xs')}]; mov [eax+0x24],ecx; inc ebx; cmp ebx,{CH_N_OFFERS}; jb ch_offer_row_one",
        "add esp,0xC8; pop ebx; pop edi; ret")

    # Up or down from a row of Zufall (eax = its item - CH_ITEM_ROW0, edi: nav_keys) -> eax = the item: the choice, the preset or
    # the offer chosen, the driver, "Weiter"; up from the choice the tab. Clobbers ecx, edx.
    row = CH_ITEM_ROW0
    ins(a, f"ch_row_way:; test edi,1; je ch_row_way_up; cmp eax,{CH_ROW_MODE}; je ch_row_way_preset; cmp eax,1; mov eax,{CH_ITEM_NEXT}; je ch_row_way_out; mov eax,{row + 1}; ret",
        f"ch_row_way_up:; cmp eax,{CH_ROW_MODE}; je. ch_tab_active; cmp eax,1; mov eax,{CH_ITEM_MODE}; jne ch_row_way_out",
        f"ch_row_way_preset:; call ch_mode; test eax,eax; mov eax,{row}; je ch_row_way_out; call ch_offer_cur; add eax,{CH_ITEM_OFFER0}", "ch_row_way_out:; ret")

    # The input of an offer (selected; ebx = GameParameters, esi = menu, ebp = tune_T): left / right takes the next one, round
    # the three, a click or Enter the selected one, R another one at random, Entf the first. Enter on the one chosen goes
    # on to the driver. The one taken is drawn and selected. "equal": nothing taken; else the page has to be built anew.
    # Clobbers eax, ecx, edx.
    # (nothing selected, -1: the mouse is beside the items, so a click is no offer)
    ins(a, f"ch_offer_input:; call hot_take; cmp [esi+0x148],0; jl. ch_offer_none; test eax,eax; je ch_offer_keys; cmp eax,{HOT_STD}; mov eax,0; je. ch_offer_set; call ch_offer_cur; mov edx,eax; mov eax,{CH_N_OFFERS}; call random_preset; jmp. ch_offer_set",
        f"ch_offer_keys:; mov ecx,[ebp+{at(a, NAV_PEND)}]; test ecx,ecx; je ch_offer_select; mov [ebp+{at(a, NAV_PEND)}],0; mov eax,[esi+0x148]; sub eax,[ebp+{at(a, 'km_choff')}]",
        f"add eax,ecx; jns ch_offer_hi; mov eax,{CH_N_OFFERS - 1}", f"ch_offer_hi:; cmp eax,{CH_N_OFFERS}; jb. ch_offer_key; xor eax,eax; jmp. ch_offer_key", "ch_offer_select:")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, f"call tune_pressed; jne. ch_offer_none; call ch_offer_cur; add eax,[ebp+{at(a, 'km_choff')}]; cmp eax,[esi+0x148]; jne ch_offer_other",
        f"call ch_tab_key; jne ch_offer_none; mov eax,{CH_ITEM_ROW0 + 1}; cmp [esi+0x140],{PAGE_CH}; je ch_offer_driver; mov eax,{CHL_ITEM_DRIVER}", "ch_offer_driver:; mov [esi+0x148],eax", "ch_offer_none:; xor eax,eax; ret",
        f"ch_offer_other:; mov eax,[esi+0x148]; sub eax,[ebp+{at(a, 'km_choff')}]; jmp ch_offer_set",
        "ch_offer_key:; mov [esi+0x150],0x358637BD",                                  # the mouse lets go: it may lie on another one
        f"ch_offer_set:; push eax; add eax,[ebp+{at(a, 'km_choff')}]; mov [esi+0x148],eax; mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_offers; pop ecx; movzx eax,byte [eax+ecx]; mov [ebp+{at(a, CH_PRESET)}],eax",
        f"mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_draw; call chl_find; call play_toggle; or eax,1; ret")
