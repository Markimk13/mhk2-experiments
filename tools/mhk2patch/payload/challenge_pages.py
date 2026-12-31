"""The challenge menu: the draw from a seed, the medal times, the race mode page and the
challenge page.
"""
from ..asm import _imm, _le
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


def ch_label(a, y, buf):                # Menu::AddLabel(text at [esp+buf], y), esi = menu
    ins(a, f"push {y}; lea eax,[esp+{buf + 4}]; push eax; mov ecx,esi")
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
    ins(a, f"ch_draw:; push esi; push edi; mov [ebp+{at(a, CH_SEED0)}],eax; call ch_split; mov [ebx+0x20],eax; mov ecx,{CH_DRAW_VERSION}; jae ch_draw_long; mov edi,edx; add eax,8; mov ecx,{CH_SHORT_VERSION}",
        f"ch_draw_long:; cmp [ebp+{at(a, CH_VER)}],{CH_SHORT_VERSION}; ja ch_draw_ver; mov [ebp+{at(a, CH_VER)}],ecx", "ch_draw_ver:",       # (an entry of a version unknown keeps it)
        f"mov [ebp+{at(a, CH_TMP)}],edi; fild dword [ebp+{at(a, CH_TMP)}]; fmul dword [ebp+eax*8+{at(a, 'ch_len_tab', 4)}]; fadd dword [ebp+eax*8+{at(a, 'ch_len_tab')}]; fstp dword [ebp+{at(a, CH_LEN)}]",
        f"mov [ebp+{at(a, CH_TMP)}],esi; fild dword [ebp+{at(a, CH_TMP)}]; fdiv dword [ebp+{at(a, 'ch_starts')}]; fstp dword [ebp+{at(a, CH_START)}]; pop edi; pop esi; jmp. ch_draw_rest")
    # eax = a seed: eax = the track, esi = the start k, edi = the length j; "below": a short stretch, edx = the number of its length (challenge_stretch,
    # challenge_short). Clobbers ecx. r -> p -> k, j:
    ins(a, f"ch_split:; xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx; dec eax; and eax,7; push eax",      # the track: the first digit - 1
        f"imul eax,edx,{CH_R_MUL}; add eax,{CH_R_ADD}; xor edx,edx; div ecx",
        f"mov eax,edx; xor edx,edx; mov ecx,{CH_LENGTHS}; div ecx; mov esi,eax; mov edi,edx",
        "imul eax,esi; add eax,edi; xor edx,edx; div ecx; mov edi,edx",        # j = (j + k * k) % 250
        f"mov eax,edi; imul eax,edi; add eax,esi; xor edx,edx; mov ecx,{CH_STARTS}; div ecx; mov esi,edx",     # k = (k + j * j) % 400
        f"imul eax,edi,{CH_SHORT_MUL}; add eax,{CH_SHORT_ADD}; xor edx,edx; mov ecx,{CH_LENGTHS}; div ecx; pop eax; cmp edx,{CH_SHORT}; ret",
        # eax = a seed: eax = the version of its times (challenge_seed_version). Clobbers ecx, edx.
        f"seed_ver:; push esi; push edi; call ch_split; mov eax,{CH_DRAW_VERSION}; jae seed_ver_out; mov eax,{CH_SHORT_VERSION}", "seed_ver_out:; pop edi; pop esi; ret",
        "ch_draw_rest:")
    # the driver and the tuning: the player's choice, or both from the day
    ins(a, f"mov edx,[ebp+{at(a, CH_DAY)}]; test edx,edx; jne ch_draw_daily; call ch_pick; mov [ebx+0x58],ecx; mov eax,[ebp+{at(a, CH_PRESET)}]",
        f"call ch_known; jb. ch_draw_preset; mov eax,{TUNE_PRESET_DEFAULT}; jmp. ch_draw_preset",               # (an older or damaged list file)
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
    # (a Mix, CH_PRESET_MIX + its set, gets the set's column this way too)
    ins(a, "jb ch_draw_day_preset", f"ch_draw_preset:; mov [ebp+{at(a, CH_PRESET)}],eax; xor eax,{CH_PRESET_MIX}; mov [ebp+{at(a, CH_SET)}],eax; test al,{CH_SET_COUNT}; je ch_draw_set_values",
        f"shl eax,4; lea ecx,[ebp+eax+{at(a, 'tune_presets', -16 * CH_SET_COUNT)}]; jmp ch_draw_values")
    a.label("ch_draw_set")
    ch_mod(a, CH_SET_COUNT)
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    disp = tdisp(a, "ch_pair_out")                      # 8 bytes per track, bit = set
    a.raw("0F A3 84 CD " + _le(disp), "bt          dword ptr [ebp+ecx*8+%08Xh],eax" % disp)
    a.jcc_short("jb", "ch_draw_set")                 # a set the computer karts drive badly here
    ins(a, f"mov [ebp+{at(a, CH_SET)}],eax; mov [ebp+{at(a, CH_PRESET)}],-1", f"ch_draw_set_values:; shl eax,4; lea ecx,[ebp+eax+{at(a, 'ch_sets')}]", "ch_draw_values:")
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

    # Is eax a preset that a random challenge may have? "Below": yes. Clobbers nothing else.
    ins(a, f"ch_known:; cmp eax,{CH_N_NAMED}; jb ch_known_out; push eax; sub eax,{CH_PRESET_MIX}; cmp eax,{CH_SET_COUNT}; pop eax", "ch_known_out:; ret")

    # What the player chose for random challenges (CH_PICK): eax = the preset (CH_PRESET_MIX: a Mix, any), ecx = the driver.
    # ebx = GameParameters, ebp = tune_T. Clobbers nothing else.
    ins(a, f"ch_pick:; call ch_pick_get; movzx eax,cl; cmp eax,{CH_PRESET_MIX}; je ch_pick_driver; cmp eax,{CH_N_NAMED}; jb ch_pick_driver; mov eax,{TUNE_PRESET_DEFAULT}",
        f"ch_pick_driver:; call preset_ok; je ch_pick_allowed; mov eax,{TUNE_PRESET_DEFAULT}", "ch_pick_allowed:; movzx ecx,ch; cmp ecx,7; jb ch_pick_out; mov ecx,[ebx+0x58]")               # the player's own
    t_active(a)
    ins(a, f"je ch_pick_out; mov ecx,[ebp+{at(a, CH_SAVE + 4 * CH_SWAP.index(0x58))}]", "ch_pick_out:; ret")
    # ecx = CH_PICK (with two players what that player picked, km_tpoff), or its default without the marker. Clobbers eax.
    ins(a, f"ch_pick_get:; mov ecx,[ebp+{at(a, 'km_tpoff')}]; mov ecx,[ebx+ecx+{CH_PICK}]; mov eax,ecx; shr eax,16; cmp eax,{CH_PICK_MAGIC}; je ch_pick_get_out",
        f"mov ecx,{CH_PICK_MAGIC << 16 | CH_PICK_OWN << 8 | TUNE_PRESET_DEFAULT}", "ch_pick_get_out:; ret")
    # The preset of the next draw (CH_PRESET): the one chosen ("Mix ?": km_mix), or the first offer (two players: until one is chosen, km_tpask). ch_pick_new: the seed eax is a new stretch, so the
    # offers and the Mix are drawn anew first. ebx = GameParameters. Both keep all registers.
    ins(a, f"ch_pick_new:; pushad; mov esi,eax; call offers_roll; mov eax,esi; call mix_roll; popad", "ch_pick_preset:; pushad; call ch_mode; test eax,eax; jne ch_pick_offer",
        f"call ch_pick; cmp eax,{CH_PRESET_MIX}; jne ch_pick_preset_set; mov eax,[ebp+{at(a, 'km_mix')}]; jmp ch_pick_preset_set",
        f"ch_pick_offer:; cmp [ebp+{at(a, 'km_tp')}],0; je ch_pick_offer_first; mov [ebp+{at(a, 'km_tpask')}],1", f"ch_pick_offer_first:; movzx eax,byte [ebp+{at(a, 'km_offers')}]", f"ch_pick_preset_set:; mov [ebp+{at(a, CH_PRESET)}],eax; popad; ret")

    # The medal times of the draw (ebx = GameParameters, ebp = tune_T; see challenge_medals); 0 when the preset is not
    # measured here. Clobbers eax, ecx, edx.
    a.label("ch_medals")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne ch_medals_none; cmp [ebp+{at(a, CH_SET)}],{CH_PACE_COLS}; jae ch_medals_none")      # two players and Maximale Energie: no medals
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
    ins(a, f"imul ecx,[ebx+0x20],{CH_PACE_COLS}; add ecx,eax",                           # the track's row + the set or the preset
        # a short stretch: its start loss and the second line of its limit are behind the other columns (positive floats: as integers)
        f"mov edx,[ebx+0x20]; mov edx,[ebp+edx*8+{at(a, 'ch_len_tab')}]; cmp [ebp+{at(a, CH_LEN)}],edx; jae ch_medals_long; add eax,{CH_PACE_COLS}", "ch_medals_long:")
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
    ins(a, "push eax")
    fpu_flags(a, 0x01)
    ins(a, "pop eax")
    a.jcc_short("jne", "ch_medals_karts")                                    # the longer one stays
    a.raw("D9 C9", "fxch        st(1)")
    ins(a, f"ch_medals_karts:; fstp st(0); cmp eax,{CH_PACE_COLS}; jb ch_medals_limits; sub eax,{CH_PACE_COLS}; jmp ch_medals_any", "ch_medals_limits:")   # ... then the line of every stretch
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
    """The race mode page with the tabs of the players and "Herausforderung" (mode_build), the challenge page (ch_build) and
    the lines of the challenge drawn (ch_lines)."""
    # The race mode page (4), after the game built it (ecx = menu), in the main menu: the tabs "1 Spieler" and "2 Spieler", the pair of the
    # open one and "Herausforderung" (MODE_ITEMS); the item chosen last is selected. A challenge drawn before ends here.
    a.label("mode_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "eax", MAIN_PROGRAM)
    ins(a, "test eax,eax; je. mode_build_done; cmp esi,[eax+4]; jne. mode_build_done; call ch_disarm; call lv_look")
    ins(a, f"mov ecx,[esi+0x138]; sub ecx,[esi+0x134]; cmp ecx,{MODE_ITEM_TAB2 * MENU_ITEM_SIZE}; jne. mode_build_done")
    item = lambda k, off=0: f"[ecx+{k * MENU_ITEM_SIZE + off}]"
    ins(a, f"mov eax,{MODE_ITEM_CH}; mov edx,{TXT_CH_MODE}; call ch_item_text",
        f"mov ecx,[esi+0x134]; mov {item(MODE_ITEM_PLAYERS)},1; mov {item(MODE_ITEM_PLAYERS, 0x28)},{f32(MODE_Y_TABS)}; mov {item(MODE_ITEM_LINE_TABS)},0; mov {item(MODE_ITEM_CH)},1; mov {item(MODE_ITEM_CH, 0x28)},{f32(MODE_Y[2])}; mov {item(MODE_ITEM_LINE)},0",       # (the line above "Zwei Spieler")
        f"mov {item(MODE_ITEM_LINE_BACK)},0; mov {item(MODE_ITEM_BACK, 0x28)},{f32(MODE_Y_BACK)}",
        *(f"mov {item(k, 0x28)},{f32(y)}" for pair in MODE_ITEMS for k, y in zip(pair, MODE_Y)),
        f"mov edi,{MODE_ITEMS[1][0]}; cmp [ebp+{at(a, 'km_mode2')}],0; je mode_build_hide; mov edi,{MODE_ITEMS[0][0]}",
        "mode_build_hide:; mov eax,edi; call tp_no_item; lea eax,[edi+1]; call tp_no_item",
        # not open yet: grey, the reason at the bottom of the page
        f"push {TOUR_CH}; call tour_open; jae mode_build_open; mov eax,{MODE_ITEM_CH}; call grey_item", "mode_build_open:",
        # the selection
        f"mov eax,[ebp+{at(a, 'km_modeit')}]; cmp [ebp+{at(a, CH_FROM)}],0; je mode_build_last; mov [ebp+{at(a, CH_FROM)}],0; mov eax,{MODE_ITEM_CH}",
        f"mode_build_last:; test eax,eax; je mode_build_first; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; cmp [ecx],1; je mode_build_select", f"mode_build_first:; mov eax,{sum(p[0] for p in MODE_ITEMS)}; sub eax,edi",      # (the first of the pair)
        f"mode_build_select:; mov [esi+0x148],eax",
        # the tabs, "Q / E" in front of them
        f"mov eax,{TXT_MODE_PLAYERS_OFF + 1}; cmp [ebp+{at(a, 'km_mode2')}],0; je mode_build_tab2; mov eax,{TXT_MODE_PLAYERS + 1}",
        f"mode_build_tab2:; mov edx,{MODE_Y_TABS}; call tune_button",
        f"mov edx,{TXT_MODE_PLAYERS}; cmp [ebp+{at(a, 'km_mode2')}],0; je mode_build_tab1; mov edx,{TXT_MODE_PLAYERS_OFF}", f"mode_build_tab1:; mov eax,{MODE_ITEM_PLAYERS}; call ch_item_text",
        f"mov eax,{PAGE_MODE}; call tab_place; push {TOUR_CH}; call tour_open; jae mode_build_done; mov eax,{TXT_CHU_OFF}; mov edx,{MODE_Y_WHY}; call tune_label")
    a.label("mode_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The challenge page (ecx = menu): the tabs, the buttons, and after a draw the lines with the
    # challenge. Stack: +0 and +20h two std::strings (track, character), +40h one for the time,
    # +60h the eight values as words, +70h two numbers, +80h the text (200h bytes).
    CH_FRAME, CH_BUF = 0x280, 0x80
    a.label("ch_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    ins(a, f"mov eax,{CH_TAB_RANDOM}; call ch_tabs")   # items 0..3: the tabs
    a.call("seed_button")
    # CH_ITEM_SAVE: "Speichern" after a draw, "Gespeichert" (a label) once saved, else an empty label
    a.raw("BA " + _le(CH_Y_BOTTOM), "mov         edx,%s" % _imm(CH_Y_BOTTOM))
    a.raw("B8 " + _le(TXT_OPT_EMPTY), "mov         eax,%s" % _imm(TXT_OPT_EMPTY))
    t_active(a)
    a.jcc_short("je", "ch_build_save_label")
    a.raw("B8 " + _le(TXT_CH_SAVED), "mov         eax,%s" % _imm(TXT_CH_SAVED))
    ins(a, "push eax; call sv_saved; pop eax; jns ch_build_save_label")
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
    # CH_ITEM_ROW0..: the preset (an empty label while the offers stand there), the driver; on Zufall the choice, the offers
    add_row = lambda row, y: f"mov eax,{row}; mov edx,{y}; call ch_row_add"
    near(a, f"call ch_mode; test eax,eax; je ch_build_preset; mov eax,{TXT_OPT_EMPTY}; mov edx,{CH_Y_PRESET}; call tune_label; jmp ch_build_driver",
         f"ch_build_preset:; {add_row(0, CH_Y_PRESET)}", f"ch_build_driver:; {add_row(1, CH_Y_DRIVER)}",
         f"{add_row(CH_ROW_MODE, CH_Y_CHOICE)}; call ch_mode; test eax,eax; je ch_build_lines; {add_row(CH_ROW_CHANCE, CH_Y_CHANCE)}; call ch_offer_row", "ch_build_lines:")
    a.call("ch_lines")
    a.call("ch_best_line")
    a.jmp("ch_build_title")

    # The lines of the challenge drawn (esi = menu, ebx = GameParameters, ebp = tune_T), at the same heights on every page: the seed or the
    # date small above the track's picture, the changed values and the top speed, the medal times (if there are any), for a locked
    # level why it is locked. Keeps ebx, esi, ebp.
    a.label("ch_lines")
    a.call("ch_map_load")
    # the pictures: the menu's own textures (loaded with the menu, gone with it), for ch_pics
    ins(a, f"mov eax,[ebx+0x20]; mov ecx,[esi+{MENU_TRACK_PICS}]; mov eax,[ecx+eax*4]; mov eax,[eax+{TEX_RASTER}]; mov [ebp+{at(a, 'km_chpics')}],eax",
        f"mov eax,[ebx+0x58]; mov eax,[esi+eax*4+{MENU_DRIVER_PICS}]; mov eax,[eax+{TEX_RASTER}]; mov [ebp+{at(a, 'km_chpics', 4)}],eax")
    a.raw("81 EC " + _le(CH_FRAME), "sub         esp,%s" % _imm(CH_FRAME))
    near(a, f"mov eax,[ebp+{at(a, CH_DAY)}]; test eax,eax; jne ch_lines_daily; push eax")          # (one word the text does not read)
    push_seed(a)
    ins(a, f"mov ecx,{TXT_CH_DRAW_SEED}; jmp ch_lines_draw", f"ch_lines_daily:; call ch_date; push edx; push ecx; push eax; mov ecx,{TXT_CH_DRAW_DATE}",      # year, month, day
        f"ch_lines_draw:; push ecx; lea eax,[esp+{CH_BUF + 0x10}]; push eax; call tune_printf; add esp,20")
    ch_label(a, CH_Y_SEED, CH_BUF)
    ins(a, f"mov eax,{f32(CH_X_SEED)}; call st_last_x")
    # the tuning values and the top speed, in lines that leave room for the pictures
    for k in range(PRESET_VALUES):
        a.raw("8B 83 " + _le(TUNE_VALUES + 4 * k), "mov         eax,dword ptr [ebx+%08Xh]" % (TUNE_VALUES + 4 * k))
        a.raw("66 89 44 24 %02X" % (0x60 + 2 * k), "mov         word ptr [esp+%Xh],ax" % (0x60 + 2 * k))
    a.raw("8D 54 24 60", "lea         edx,[esp+60h]")
    a.raw("8D 84 24 " + _le(CH_BUF), "lea         eax,[esp+%08Xh]" % CH_BUF)
    a.raw("56", "push        esi")
    ins(a, f"mov esi,{VALUES_CH}")
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("8D BC 24 " + _le(CH_BUF), "lea         edi,[esp+%08Xh]" % CH_BUF)
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; je ch_lines_top; cmp [ebp+{at(a, 'km_tpphase')}],{TP_RESULT}; jne ch_lines_top; call tp_top_text; jmp ch_lines_topped",
        f"ch_lines_top:; call tp_ask; je ch_lines_values; push {TXT_TP_ASK}; push edi; call tune_printf; add esp,8; jmp ch_lines_topped", "ch_lines_values:")
    a.raw("B8 " + _le(TXT_CH_TOP), "mov         eax,%s" % _imm(TXT_CH_TOP))
    a.call("top_text")
    a.label("ch_lines_topped")
    ch_label(a, CH_Y_VALUES, CH_BUF)
    # the medals: three times into the strings at +0, +20h, +40h, their texts at +70h..+78h
    ins(a, f"cmp [ebp+{at(a, 'km_lvlock')}],0; je ch_lines_medals; mov eax,[ebp+{at(a, CH_LEVEL)}]; cmp eax,{1 << LV_MONTH_ID}; jb ch_lines_why; mov eax,{8 * len(CH_STAGES) + 1}; ch_lines_why:; dec eax; call lv_nums; push ecx; push eax; push {TXT_LV_WHY}; lea eax,[esp+{CH_BUF + 12}]; push eax; call tune_printf; add esp,16")
    ch_label(a, CH_Y_MEDALS, CH_BUF)
    ins(a, "jmp. ch_lines_done", f"ch_lines_medals:; cmp [ebp+{at(a, CH_MEDALS)}],0; je. ch_lines_done")
    medal_times(a, 0x70)
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # bronze
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # silver
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # gold
    a.raw("68 " + _le(TXT_CH_MEDALS), "push        %s" % _imm(TXT_CH_MEDALS))
    a.raw("8D 84 24 " + _le(CH_BUF + 0x10), "lea         eax,[esp+%08Xh]" % (CH_BUF + 0x10))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    ch_label(a, CH_Y_MEDALS, CH_BUF)
    medal_strings_free(a)
    a.label("ch_lines_done")
    a.raw("81 C4 " + _le(CH_FRAME), "add         esp,%s" % _imm(CH_FRAME))
    a.raw("C3", "ret")

    # The best time of the challenge drawn (of the day, for a daily one) on a page without a list, whose rows have it. The registers
    # and the frame of ch_lines.
    ins(a, f"ch_best_line:; cmp [ebp+{at(a, CH_DAY)}],0; je. known_line", "ch_best_plain:")
    a.raw("81 EC " + _le(CH_FRAME), "sub         esp,%s" % _imm(CH_FRAME))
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
    ch_label(a, CH_Y_BEST, CH_BUF)
    a.raw("81 C4 " + _le(CH_FRAME), "add         esp,%s" % _imm(CH_FRAME))
    a.raw("C3", "ret")
    a.label("ch_build_title")
    a.raw("B8 " + _le(TXT_CH_TITLE), "mov         eax,%s" % _imm(TXT_CH_TITLE))
    a.call("tune_title")
    ins(a, f"call ch_news; mov eax,{PAGE_CH}; call tab_place")      # "Q / E", behind the items that have a number
    select_item(a, CH_ITEM_RANDOM)
    t_active(a)
    a.jcc_short("je", "ch_build_done")
    select_item(a, CH_ITEM_NEXT)                         # with a challenge drawn: "Weiter"
    a.label("ch_build_done")
    a.call("hot_hint")                                 # the keys R and Entf for the rows: the last item
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The main menu with a challenge drawn (from main_build; ecx = menu, ebp pushed and = tune_T, then the return address and
    # the address of the page number): its race is over, since every other way out of the challenge pages goes through page 4
    # (ch_disarm). The page that started the race comes in place of the main menu, as in tour_build.
    # After a race GameParameters hold the player's own settings again (CH_SAVE has them too), so the challenge is drawn anew:
    # ch_draw writes every field of CH_SWAP, CH_DAY, CH_PRESET and CH_VER are still those of the race.
    # The menu has had no frame yet, so its scale is not there, and the text renderer still has the race's: tab_place needs both (as 0x41494F, 0x415B77).
    ins(a, "ch_return:; push ebx; push ecx; mov ebx,ecx")
    for get, per, off in ((0x24, SCREEN_PER_X, MENU_SCALE_X), (0x28, SCREEN_PER_Y, MENU_SCALE_Y)):
        a.call(SCREEN_GET)
        ins(a, "mov ecx,eax")
        a.call(SCREEN_CAMERA)
        ins(a, "mov edx,[eax]; mov ecx,eax")
        a.raw("FF 52 %02X" % get, "call        dword ptr [edx+%02Xh]" % get)
        a.raw("D8 0D " + _le(per), "fmul        dword ptr ds:[%08Xh]" % per)
        ins(a, f"fstp [ebx+{off}]")
    ins(a, f"call {HUD_FONT}; mov ecx,[ebx+{MENU_SCALE_X}]; mov [eax+0x4C],ecx; mov ecx,[ebx+{MENU_SCALE_Y}]; mov [eax+0x50],ecx")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_draw; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_LV}; jne ch_return_drawn; call lv_return",
        f"ch_return_drawn:; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_TP}; jne ch_return_one; call tp_return", f"ch_return_one:; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_WK}; jne ch_return_other; call wk_return", f"ch_return_other:; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_CHL}; jne ch_return_take; call sv_mixes", "ch_return_take:; call ch_after_take; pop ecx; pop ebx")
    ins(a, f"mov edx,[ebp+{at(a, 'km_chpage')}]; pop ebp; mov eax,[esp+4]; cmp edx,{PAGE_LV}; je ch_return_level; cmp edx,{PAGE_TP}; je ch_return_two; cmp edx,{PAGE_CHL}; je ch_return_list; cmp edx,{PAGE_WK}; je ch_return_week; mov [eax],{PAGE_CH}; jmp. ch_build", *(f"ch_return_{name}:; mov [eax],{page}; push 0; call {p}_build; jmp ch_return_row" for name, page, p in (("week", PAGE_WK, "wk"), ("list", PAGE_CHL, "chl"), ("level", PAGE_LV, "lv"))),
        f"ch_return_two:; mov [eax],{PAGE_TP}; jmp. tp_build")
    # ... in a list the cursor stands on the row of the challenge driven. Enter there leads to "Weiter" as always, the second one starts (user, 2026-12-30).
    ins(a, f"ch_return_row:; push ebp; push esi; call tune_base; mov esi,ecx; cmp edx,{PAGE_LV}; je ch_return_row_level; cmp edx,{PAGE_WK}; je ch_return_row_week; call chl_row; jmp ch_return_row_set",
        "ch_return_row_level:; call lv_row; jmp ch_return_row_set", "ch_return_row_week:; call wk_row", "ch_return_row_set:; mov [esi+0x148],eax; pop esi; pop ebp; ret 4")

    # The button for the next one was pressed: its page shows and draws it, then starts it with its first input (ch_after_go).
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx.
    near(a, f"ch_after_take:; mov eax,[ebp+{at(a, 'km_chnext')}]; test eax,eax; je ch_after_take_out; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_WK}; je wk_after_take; cmp [ebp+{at(a, 'km_chpage')}],{PAGE_LV}; jne ch_after_take_list; jmp lv_goto",
         "ch_after_take_list:; jmp chl_goto", "ch_after_take_out:; ret")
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
    ins(a, f"mov ecx,ebx; call ch_tab_open; jae ch_tabs_open; lea eax,[ebx+{TXT_CHU_TAB0 - 1}]; mov edx,{CH_Y_TABS}; call tune_label; jmp ch_tabs_next", "ch_tabs_open:")
    a.raw("8D 83 " + _le(TXT_CH_TAB), "lea         eax,[ebx+%08Xh]" % TXT_CH_TAB)
    a.raw("3B DF", "cmp         ebx,edi")
    a.jcc_short("jne", "ch_tabs_add")
    a.raw("83 C0 %02X" % CH_TABS, "add         eax,%s" % _imm(CH_TABS))   # the active one: TXT_CH_TAB_ON
    a.label("ch_tabs_add")
    a.raw("BA " + _le(CH_Y_TABS), "mov         edx,%s" % _imm(CH_Y_TABS))
    a.call("tune_button")
    a.label("ch_tabs_next")
    a.raw("43", "inc         ebx")
    a.raw("83 FB %02X" % CH_TABS, "cmp         ebx,%s" % _imm(CH_TABS))
    a.jcc_short("jb", "ch_tabs_one")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # "menu select" on the active tab (esi = menu, ebp = tune_T): "not equal" for a click (the left button went down in this
    # frame, as InputController::Read asks it); "equal" for a key (user 2026-12-23: as "down"): the sound of "down" in place
    # of the click, and the mouse lets go, else one resting on the tab would select it again. Clobbers eax, ecx, edx.
    # ch_click: only the question. Enter on a row with arrows takes both (ch_row_input, then the page's "menu select").
    # enter_next: "menu select" on a row that has no action of its own for it (menu rule 29): a key goes on to the next item ("equal"),
    # a click does nothing here ("not equal").
    ins(a, f"ch_click:; call {MOUSE_INSTANCE}; mov edx,[eax+0x2C]; not edx; and edx,[eax+0x30]; test dl,1; ret")
    ins(a, "ch_tab_key:; call ch_click; jne ch_tab_key_out")
    t_store(a, CLK_PEND, 0)
    ins(a, "mov [esi+0x150],0x358637BD; call pick_sound; xor eax,eax", "ch_tab_key_out:; ret")
    ins(a, "enter_next:; call ch_click; jne enter_next_out")
    t_store(a, CLK_PEND, 0)
    ins(a, "mov [esi+0x150],0x358637BD; mov eax,1; call nav_move; xor eax,eax", "enter_next_out:; ret")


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
    tab_side(a, "ch_update", CH_ITEM_LEVEL, CH_TAB_RANDOM)
    # up and down from the rows (the choice, the preset or the offers, the driver), then what else the row selected takes
    # (ch_row_input, ch_offer_input)
    n_rows = CH_ITEM_OFFER_END - CH_ITEM_ROW0
    ins(a, f"mov eax,[ebp+{at(a, CHL_PREV)}]; sub eax,{CH_ITEM_ROW0}; cmp eax,{n_rows}; jae ch_update_norow; test edi,3; je ch_update_norow",
        "call ch_row_way; mov [esi+0x148],eax; jmp. tune_out",
        f"ch_update_norow:; mov eax,[esi+0x148]; sub eax,{CH_ITEM_ROW0}; cmp eax,{n_rows}; jae ch_update_rows_done; cmp eax,{CH_ITEM_OFFER0 - CH_ITEM_ROW0}; jae ch_update_offer",
        "call ch_row_input; jmp ch_update_row_took", "ch_update_offer:; call ch_offer_input", "ch_update_row_took:; je ch_update_rows_done; push [esi+0x148]")
    open_page(a, PAGE_CH)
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
    select_item(a, CH_ITEM_BACK)
    a.jmp_short("ch_update_keys_done")
    a.label("ch_update_below")
    a.raw("83 BE 48 01 00 00 %02X" % CH_TABS, "cmp         dword ptr [esi+00000148h],%s" % _imm(CH_TABS))
    a.jcc_short("jae", "ch_update_keys_done")
    select_item(a, CH_ITEM_RANDOM)                          # onto the tab row: the active tab
    a.label("ch_update_keys_done")
    a.label("ch_update_way_done")
    on_key(a, STR_MENU_BACK, "je", "ch_update_back")
    on_key(a, STR_MENU_SELECT, "jne", "tune_out")
    ins(a, f"cmp [esi+0x148],{CH_ITEM_RANDOM}; jne ch_update_select; call ch_tab_key; jne ch_update_select")
    a.call("ch_down")                                     # Enter on the active tab: as "down"
    a.jmp("tune_out")
    a.label("ch_update_select")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    for item, label in (*((CH_ITEM_ROW0 + row, "ch_update_down") for row in (0, 1, CH_ROW_MODE, CH_ROW_CHANCE)), (CH_ITEM_LEVEL, "lv_tab"), (CH_ITEM_RANDOM, "ch_update_random"), (CH_ITEM_DAILY, "wk_tab"),
                        (CH_ITEM_LIST, "ch_update_list"), (CH_ITEM_SEED, "chl_update_seed"), (CH_ITEM_SAVE, "ch_update_save"),
                        (CH_ITEM_NEXT, "ch_update_go"), (CH_ITEM_BACK, "ch_update_back")):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_near("je", label)
    a.jmp("tune_out")
    # Enter on a row (the preset, the driver, the choice, the chance): as "down"
    ins(a, f"ch_update_down:; call ch_tab_key; jne. tune_out; mov eax,[esi+0x148]; sub eax,{CH_ITEM_ROW0}; mov edi,1; call ch_row_way; mov [esi+0x148],eax; jmp. tune_out")
    a.label("ch_update_random")
    ins(a, f"mov eax,{TOUR_CH_RANDOM}; call tour_seen")
    t_store(a, CH_DAY, 0)
    a.call("ch_random_seed")
    a.call("lv_off")
    a.call("ch_arm")                                   # (keeps eax: the seed)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "tune_out")
    t_store(a, CH_VER, CH_DRAW_VERSION)                # Zufall draws with the newest version
    a.call("ch_pick_new")
    a.call("ch_draw")
    a.call("chl_find")
    open_page(a, PAGE_CH)
    select_item(a, CH_ITEM_RANDOM)
    a.call("ch_keep")
    a.jmp("tune_out")
    a.label("ch_update_list")                      # the list page, its newest entry drawn
    ins(a, f"mov eax,{TOUR_CH_SAVED}; call tour_seen; call chl_newest; call chl_goto")
    open_page(a, PAGE_CHL)
    select_item(a, CHL_ITEM_TAB0 + CH_TAB_LIST)
    a.call("ch_keep")
    a.jmp("tune_out")

    # eax = a random seed (challenge_random_seed). Clobbers ecx, edx.
    a.label("ch_random_seed")
    t_call_import(a, IMP_TICKS)
    ins(a, f"call ch_mix; xor edx,edx; mov ecx,{CH_SEED_COUNT}; div ecx; lea eax,[edx+{CH_SEED_FIRST}]; ret")

    # Down from the tabs: the first row. esi = menu. Clobbers eax, ecx, edx.
    ins(a, "ch_down:; call ch_row_way_preset; mov [esi+0x148],eax; ret")

    # The tab's page is there: the button that Q or E keeps (km_chbtn, tab_side) is selected again. "Weiter" stands in for
    # "Speichern" where that is none (saved already, or the list with its "Löschen"), "Seed eingeben" for "Weiter" on
    # an empty list. The mouse lets go, as in tab_nav: it may lie on "Löschen" now. esi = menu, ebp = tune_T. Clobbers eax, ecx.
    ins(a, f"ch_keep:; mov eax,[ebp+{at(a, 'km_chbtn')}]; test eax,eax; je. ch_keep_out; mov [ebp+{at(a, 'km_chbtn')}],0; dec eax; cmp [esi+0x140],{PAGE_CHL}; je ch_keep_list; cmp [esi+0x140],{PAGE_LV}; je ch_keep_level; cmp [esi+0x140],{PAGE_WK}; je ch_keep_level",
        f"cmp eax,{CH_BTN_MIDDLE}; jne ch_keep_page; mov ecx,[esi+0x134]; cmp [ecx+{CH_ITEM_SAVE * MENU_ITEM_SIZE}],1; je ch_keep_page; mov eax,{CH_BTN_NEXT}",
        f"ch_keep_page:; add eax,{CH_ITEM_SEED}; jmp ch_keep_set",
        # a level or a day: "Zurück" stands in for "Weiter" where that is a label
        f"ch_keep_level:; cmp eax,{CH_BTN_MIDDLE}; jne ch_keep_level_next; mov ecx,[esi+0x134]; cmp [ecx+{CHL_ITEM_DELETE * MENU_ITEM_SIZE}],1; je ch_keep_there; mov eax,{CH_BTN_NEXT}",
        f"ch_keep_level_next:; cmp eax,{CH_BTN_NEXT}; jne ch_keep_there; mov ecx,[esi+0x134]; cmp [ecx+{CHL_ITEM_NEXT * MENU_ITEM_SIZE}],1; je ch_keep_there; mov eax,{CH_BTN_BACK}; jmp ch_keep_there",
        f"ch_keep_list:; cmp eax,{CH_BTN_MIDDLE}; jne ch_keep_next; mov eax,{CH_BTN_NEXT}",
        f"ch_keep_next:; cmp eax,{CH_BTN_NEXT}; jne ch_keep_there; cmp [ebp+{at(a, CHL_COUNT)}],0; jne ch_keep_there; call chl_none; jmp ch_keep_set",
        f"ch_keep_there:; add eax,{CHL_ITEM_SEED}",
        "ch_keep_set:; mov [esi+0x148],eax; mov [esi+0x150],0x358637BD", "ch_keep_out:; ret")
    assert CH_BTN_SEED == 0 and CH_ITEM_BACK - CH_ITEM_SEED == CHL_ITEM_BACK - CHL_ITEM_SEED == CH_BTN_BACK

    # A tab chosen (ecx = the tab; ebx = GameParameters, esi = menu, ebp = tune_T, the registers of
    # a page input pushed): Level opens its page, Täglich its week, Zufall a new one each time, Gespeicherte
    # opens the list page.
    a.label("ch_tab_go")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "lv_tab")
    a.raw("49", "dec         ecx")
    a.jcc_near("je", "wk_tab")
    a.raw("49", "dec         ecx")
    a.jcc_near("je", "ch_update_random")
    a.jmp("ch_update_list")
    a.label("ch_update_save")
    a.call("ch_save")
    a.call("play_toggle")
    open_page(a, PAGE_CH)
    select_item(a, CH_ITEM_SAVE)                         # grey now, and still selected
    a.call("sel_keep")
    a.jmp("tune_out")
    a.label("ch_update_go")
    t_active(a)
    a.jcc_near("je", "tune_out")
    ins(a, f"mov eax,{PAGE_CH}; call ch_start; jmp. tune_out")
    # The race of the challenge drawn starts from page eax (esi = menu), which gets the way back. Clobbers eax, ecx, edx.
    ins(a, f"ch_start:; mov [ebp+{at(a, 'km_chpage')}],eax; mov [ebp+{at(a, 'km_chintro')}],2; mov ecx,esi")
    a.jmp(START_RACE)
    a.label("ch_update_back")
    a.call("ch_disarm")
    t_store(a, CH_FROM, 1)
    open_page(a, PAGE_MODE)
    a.jmp("tune_out")

    # The race mode page's input (ecx = menu, [esp+4] = frame time): the game's own handler, then the tabs (left / right,
    # Q / E, a click; Enter on the open one: as "down"), and "menu select" on "Herausforderung". The choice and the item stay while the game runs (km_mode2, km_modeit).
    ins(a, "mode_update:; push ebx; push esi; push edi; push ebp; mov esi,ecx; call tune_base")
    nav_keys(a, "mode_update")
    ins(a, f"mov eax,[esi+0x148]; mov [ebp+{at(a, CHL_PREV)}],eax; push [esp+20]; mov ecx,esi")
    a.call(PAGE_UPDATE_MAIN)
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"mov ecx,[esi+0x140]; cmp ecx,{PAGE_MODE}; je mode_update_here; cmp ecx,8; je mode_update_race; test ecx,ecx; jne mode_update_out; mov [ebp+{at(a, 'km_modeit')}],0; jmp mode_update_out",
        # one of the game's four: its item from the game mode 0..3 it has set
        f"mode_update_race:; mov ecx,[ebx+0x1C]; cmp ecx,2; jb mode_update_item; inc ecx", f"mode_update_item:; inc ecx; mov [ebp+{at(a, 'km_modeit')}],ecx",
        "mode_update_out:; pop ebp; pop edi; pop esi; pop ebx; ret 4", "mode_update_here:")
    assert MODE_ITEMS == ((1, 2), (4, 5))
    # up and down by the places (grid_target): for two players the pair stands above the item before it
    ins(a, f"test edi,3; je mode_update_noway; mov ecx,edi; and ecx,1; mov eax,[ebp+{at(a, CHL_PREV)}]", "mode_update_way:; mov [ebp+%s],0; call grid_target; call mode_tab; mov [esi+0x148],eax; jmp. tune_out" % at(a, 'km_gx'), "mode_update_noway:",
        # Q and E: the other tab, "Herausforderung" or "Zurück" stays selected
        f"mov eax,[ebp+{at(a, 'km_tabkey')}]; test eax,eax; je mode_update_noq; mov [ebp+{at(a, 'km_tabkey')}],0; mov ecx,[ebp+{at(a, CHL_PREV)}]; cmp ecx,{MODE_ITEM_CH}; je. mode_update_go; cmp ecx,{MODE_ITEM_BACK}; je. mode_update_go; jmp. mode_update_flip", "mode_update_noq:",
        f"mov ecx,[ebp+{at(a, NAV_PEND)}]; mov [ebp+{at(a, NAV_PEND)}],0; test ecx,ecx; je mode_update_noside; mov eax,[ebp+{at(a, CHL_PREV)}]; test eax,eax; je. mode_update_flip; cmp eax,{MODE_ITEM_TAB2}; je. mode_update_flip")
    assert MODE_ITEM_PLAYERS == 0
    ins(a, f"mode_update_noside:; mov eax,[esi+0x148]; cmp eax,{MODE_ITEM_CH}; je. mode_update_ch; test eax,eax; je mode_update_tab; cmp eax,{MODE_ITEM_TAB2}; jne. tune_out", "mode_update_tab:")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne. tune_out; mov eax,[esi+0x148]; push eax; call mode_tab; pop ecx; cmp eax,ecx; jne mode_update_flip",
        "call ch_tab_key; jne. tune_out; mov eax,[esi+0x148]; mov ecx,1; jmp. mode_update_way",
        f"mode_update_flip:; xor ecx,ecx; cmp [ebp+{at(a, 'km_mode2')}],0; jne mode_update_go; mov ecx,{MODE_ITEM_TAB2}",        # (the tab that opens)
        f"mode_update_go:; push ecx; xor [ebp+{at(a, 'km_mode2')}],1; call play_toggle")
    open_page(a, PAGE_MODE)
    ins(a, "pop eax; mov [esi+0x148],eax")
    ins(a, "jmp. tune_out", "mode_update_ch:")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, f"call tune_pressed; jne. tune_out; mov [ebp+{at(a, 'km_modeit')}],{MODE_ITEM_CH}; cmp [ebp+{at(a, 'km_mode2')}],0; je. lv_tab; jmp. tp_open")      # one player: Level, the next one to do drawn


def emit_mode_tab(a):
    # eax = an item of the race mode page; one of the tabs: the open one. ebp = tune_T. Clobbers nothing else.
    ins(a, f"mode_tab:; test eax,eax; je mode_tab_open; cmp eax,{MODE_ITEM_TAB2}; jne mode_tab_out", f"mode_tab_open:; xor eax,eax; cmp [ebp+{at(a, 'km_mode2')}],0; je mode_tab_out; mov eax,{MODE_ITEM_TAB2}", "mode_tab_out:; ret")


def emit_rows(a):
    """The rows of the preset, the driver and the choice on the challenge pages (ch_row_add, ch_row_input, ch_preset_text)."""
    # edx = a buffer (40h bytes): the name of the challenge's preset; ch_preset_name: of the preset eax (a Mix too), ch_set_name: of the tuning
    # set drawn. Clobbers eax, ecx, edx.
    ins(a, f"ch_preset_text:; mov eax,[ebp+{at(a, CH_PRESET)}]; test eax,eax; jns ch_preset_name", f"ch_set_name:; mov eax,[ebp+{at(a, CH_SET)}]; xor eax,{CH_PRESET_MIX}",
        f"ch_preset_name:; cmp eax,{CH_PRESET_MIX}; jb. tune_preset_name; sub eax,{CH_PRESET_MIX - 1}; push eax; push {TXT_CH_MIX}; push edx; call tune_printf; add esp,12; ret")

    # Adds row eax (0 the preset, 1 the driver, 2 the choice, 3 the chance of a Mix) at y edx: an arrow item, for a daily challenge a label, which nothing selects;
    # ch_row_label: a label anyway. esi = menu, ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    # frame: +0 the text, +80h the name, +C0h y, +C8h not 0: a label
    ins(a, "ch_row_label:; push 1; jmp ch_row_add_any", f"ch_row_add:; push [ebp+{at(a, CH_DAY)}]",
        "ch_row_add_any:; push edi; push edx; sub esp,0xC0; mov edi,eax; lea edx,[esp+0x80]; test edi,edi; jne ch_row_add_other; call ch_preset_text; jmp ch_row_add_text",
        f"ch_row_add_other:; cmp edi,{CH_ROW_MODE}; jb ch_row_add_driver; jne ch_row_add_chance; call ch_mode; add eax,{TXT_CH_MODE0}; push {TXT_CH_ROW_MODE}; jmp ch_row_add_choice",
        f"ch_row_add_chance:; call mix_chance; add eax,{TXT_CH_CHANCE0}; push {TXT_CH_ROW_CHANCE}",
        "ch_row_add_choice:; push eax; push edx; call tune_printf; add esp,8; pop eax; lea ecx,[esp+0x80]; push ecx; cmp [esp+0xCC],0; je. ch_row_add_print",
        f"mov ecx,{TXT_TR_MODE}; cmp eax,{TXT_CH_ROW_MODE}; je ch_row_add_fixed; mov ecx,{TXT_TR_CHANCE}", "ch_row_add_fixed:; mov eax,ecx; jmp ch_row_add_print",
        f"ch_row_add_driver:; mov eax,[ebx+0x58]; add eax,{TXT_CH_CHAR0}; push eax; push edx; call tune_printf; add esp,8",
        f"ch_row_add_text:; lea eax,[esp+0x80]; push eax; lea eax,[edi+{TXT_CH_ROW0}]; cmp [esp+0xCC],0; je ch_row_add_print; add eax,{CH_ROWS}",
        f"ch_row_add_print:; push eax; lea eax,[esp+8]; push eax; call tune_printf; add esp,12",
        "cmp [esp+0xC8],0; jne ch_row_add_label; push [esp+0xC0]; lea eax,[esp+4]; push eax; mov ecx,esi")
    a.call(ADD_BUTTON)
    ins(a, "mov [eax],3; jmp ch_row_add_out", "ch_row_add_label:; push [esp+0xC0]; lea eax,[esp+4]; push eax; mov ecx,esi")
    a.call(ADD_LABEL)
    ins(a, "ch_row_add_out:; add esp,0xC0; pop edx; pop edi; pop ecx; ret")

    # The input of row eax (selected; esi = menu, ebx = GameParameters, ebp = tune_T): left / right or a click on an arrow
    # goes to the next preset or driver, at the ends of the list nothing happens (menu rule 16), R takes another one at random (with a Mix
    # another Mix), Entf "250 cc" or the player's own
    # driver; Enter is for the page (as "down"), wherever the mouse rests. In the row of the choice all of them take the other one, Entf all presets; the chance of a Mix
    # goes from end to end, and a new one draws new offers. Row 4 (CH_ROW_TRAPS) is "Fallen" on the page "Regeln" of two players, off or on.
    # Then the challenge is drawn again with it. "equal": nothing pressed; else the page has to be built anew.
    # Clobbers eax, ecx, edx.
    # On Gespeicherte the preset is one of the entry's: its row begins with the driven ones, the best first (sv_step).
    ins(a, f"ch_pick_here:; call ch_pick; cmp [esi+0x140],{PAGE_CHL}; jne ch_pick_here_out; mov eax,[ebp+{at(a, CH_PRESET)}]; cmp eax,{CH_PRESET_MIX}; jb ch_pick_here_out; mov eax,{CH_PRESET_MIX}", "ch_pick_here_out:; ret")
    ins(a, f"ch_row_input:; push edi; mov edi,eax; call hot_take; test eax,eax; je. ch_row_keys; cmp eax,{HOT_STD}; je. ch_row_std; cmp edi,{CH_ROW_MODE}; je. ch_row_flip; ja. ch_row_chance_r",
        f"call ch_pick_here; test edi,edi; mov edx,ecx; mov ecx,eax; mov eax,7; jne ch_row_random; cmp ecx,{CH_PRESET_MIX}; je. ch_row_mix; mov edx,ecx", f"ch_row_random_named:; push edx; mov eax,{CH_N_NAMED}; call random_preset; pop edx; call preset_ok; jne ch_row_random_named; jmp. ch_row_set", "ch_row_random:; call random_preset; jmp. ch_row_set",
        f"ch_row_chance_r:; cmp edi,{CH_ROW_TRAPS}; je. ch_row_traps; call mix_chance; mov edx,eax; mov eax,{CH_CHANCES}; call random_preset; jmp. ch_row_chance",
        f"ch_row_std:; cmp edi,{CH_ROW_TRAPS}; mov eax,0; je. ch_row_traps_set; mov eax,{CH_CHANCE_DEFAULT}; cmp edi,{CH_ROW_MODE}; ja. ch_row_chance; mov eax,0; je. ch_row_mode; mov eax,{TUNE_PRESET_DEFAULT}; test edi,edi; je. ch_row_set; mov eax,{CH_PICK_OWN}; jmp. ch_row_set", "ch_row_keys:")
    for name, step in ((STR_MENU_LEFT, -1), (STR_MENU_RIGHT, 1)):
        t_lea(a, "eax", name)
        ins(a, f"call tune_pressed; mov edx,{step}; je ch_row_step")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne. ch_row_none; call ch_click; je. ch_row_none; mov edx,[esi+0x14C]; lea edx,[edx+edx-3]; cmp edx,1; je ch_row_click; cmp edx,-1; jne. ch_row_none",     # the arrow under the mouse
        "ch_row_click:; mov byte [esi+0x19D],1",                                                      # (the mouse stays on it)
        f"ch_row_step:; cmp edi,{CH_ROW_MODE}; je. ch_row_flip; jb ch_row_step_pick; cmp edi,{CH_ROW_TRAPS}; je. ch_row_traps; call mix_chance; add eax,edx; cmp eax,{CH_CHANCES}; jae. ch_row_none; jmp. ch_row_chance", "ch_row_step_pick:; push edx; call ch_pick; pop edx; test edi,edi; je ch_row_step_preset; mov eax,ecx; mov ecx,7; jmp ch_row_step_add",
        # the preset: the next one in the order of its list (CH_PRESET_ORDER, FFh at both ends), round; the driver goes round too
        f"ch_row_step_preset:; cmp [esi+0x140],{PAGE_CHL}; jne ch_row_step_order; call sv_step; cmp eax,255; je. ch_row_none; jmp. ch_row_own", f"ch_row_step_order:; lea ecx,[ebp+{at(a, 'step_order_chal')}]", "ch_row_step_find:; inc ecx; cmp byte [ecx],al; jne ch_row_step_find",
        f"movzx eax,byte [ecx+edx]; cmp eax,255; jne ch_row_step_ok; mov eax,{CH_PRESET_ORDER[0]}; test edx,edx; jns ch_row_step_ok; mov eax,{CH_PRESET_ORDER[-1]}", "ch_row_step_ok:; call preset_ok; jne ch_row_step_order; jmp ch_row_set",      # (past what two players cannot choose yet)
        "ch_row_step_add:; add eax,edx; jns ch_row_step_top; lea eax,[ecx-1]", "ch_row_step_top:; cmp eax,ecx; jb ch_row_set; xor eax,eax",
        # eax = the new one: into CH_PICK, and the preset into CH_PRESET
        f"ch_row_set:; test edi,edi; jne ch_row_pick; cmp [esi+0x140],{PAGE_CHL}; je. ch_row_own", "ch_row_pick:; push eax; call ch_pick_get; pop eax; test edi,edi; jne ch_row_set_driver; and ecx,0xFFFFFF00; or ecx,eax; jmp ch_row_store",
        "ch_row_set_driver:; and ecx,0xFFFF00FF; shl eax,8; or ecx,eax", f"ch_row_store:; mov edx,[ebp+{at(a, 'km_tpoff')}]; mov [ebx+edx+{CH_PICK}],ecx; test edi,edi; jne ch_row_draw; jmp. ch_row_first",
        f"ch_row_mix:; mov eax,[ebp+{at(a, CH_SEED0)}]; cmp [esi+0x140],{PAGE_CHL}; je ch_row_mix_own; call mix_roll; jmp ch_row_first", f"ch_row_mix_own:; call sv_new; mov [ebp+{at(a, CH_PRESET)}],eax; call sv_mixes",
        # Gespeicherte: the preset of the entry, not the choice of Zufall
        f"ch_row_own:; mov [ebp+{at(a, CH_PRESET)}],eax; jmp ch_row_draw", "ch_row_first:; call ch_pick_preset",
        f"ch_row_draw:; mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_draw; call chl_find; call play_toggle; or eax,1; pop edi; ret",
        "ch_row_none:; xor eax,eax; pop edi; ret",
        # the choice: the other one, or eax (0 all presets); the preset is then the player's own or the first offer
        f"ch_row_flip:; call ch_mode; dec eax", f"ch_row_mode:; cmp [ebp+{at(a, 'km_tp')}],0; je ch_row_mode_one; and eax,1; mov ecx,{TP_SET_MODE}; call tp_set_part; jmp. ch_row_first", f"ch_row_mode_one:; test eax,eax; je ch_row_mode_set; mov eax,{CH_MODE_OFFERS}",
        f"ch_row_mode_set:; mov [ebx+{CH_MODE}],eax; jmp. ch_row_first",
        f"ch_row_chance:; cmp [ebp+{at(a, 'km_tp')}],0; je ch_row_chance_one; mov ecx,{TP_SET_CHANCE}; call tp_set_part; jmp ch_row_chance_new", f"ch_row_chance_one:; or eax,{CH_MIX_MAGIC << 16}; mov [ebx+{CH_MIX_SAVE}],eax", f"ch_row_chance_new:; mov eax,[ebp+{at(a, CH_SEED0)}]; call offers_roll; jmp. ch_row_first",
        # "Fallen" of two players: the other one, or eax
        f"ch_row_traps:; call tp_set_get; shr eax,{TP_SET_TRAPS}; and eax,1; xor eax,1", f"ch_row_traps_set:; mov ecx,{TP_SET_TRAPS}; call tp_set_part; jmp. ch_row_draw")


def emit_offers(a):
    """The three offers of Zufall and of two players (offers_roll) and their Mix (mix_roll), the offers'
    buttons (ch_offer_row) and their input (ch_offer_input). In Python: challenge_roll_offers(), challenge_roll_mix()."""
    # eax = 1: the offers, 0: all presets; two players have their own setting (TP_SET). ebx = GameParameters, ebp = tune_T. Clobbers nothing else.
    ins(a, f"ch_mode:; cmp [ebp+{at(a, 'km_tp')}],0; je ch_mode_one; push ecx; call tp_set_get; pop ecx; movzx eax,al; ret", f"ch_mode_one:; xor eax,eax; cmp [ebx+{CH_MODE}],{CH_MODE_OFFERS}; jne ch_mode_out; inc eax", "ch_mode_out:; ret")

    # eax = the chance of a Mix, 0..4 (CH_MIX_SAVE; two players: TP_SET); 0 until TOUR_CH_RANDOM is open. ebx = GameParameters, ebp = tune_T. Clobbers nothing else.
    ins(a, f"mix_chance:; push {TOUR_CH_RANDOM}; call tour_open; jae mix_chance_open; xor eax,eax; ret", f"mix_chance_open:; cmp [ebp+{at(a, 'km_tp')}],0; je mix_chance_one; push ecx; call tp_set_get; pop ecx; movzx eax,ah; ret", f"mix_chance_one:; mov eax,[ebx+{CH_MIX_SAVE}]; xor eax,{CH_MIX_MAGIC << 16}; cmp eax,{CH_CHANCES}; jb mix_chance_out; mov eax,{CH_CHANCE_DEFAULT}", "mix_chance_out:; ret")
    # ch_next begins anew, from the tick count and what it began with before. Clobbers eax, ecx, edx.
    a.label("roll_new")
    t_call_import(a, IMP_TICKS)
    ins(a, f"add eax,[ebp+{at(a, 'km_roll')}]; call ch_mix; test eax,eax; jne roll_new_set; inc eax", f"roll_new_set:; mov [ebp+{at(a, 'km_roll')}],eax; mov [ebp+{at(a, CH_SEED)}],eax; ret")
    # eax = a seed: eax = its track 0..7. Clobbers ecx, edx.
    ins(a, f"seed_track:; xor edx,edx; mov ecx,{CH_TRACK_SEEDS}; div ecx; dec eax; and eax,7; ret")
    # esi = a track: eax = a Mix that it allows (its preset number). Clobbers edx.
    ins(a, f"mix_any:; call ch_next; and eax,{CH_SET_COUNT - 1}")
    disp = tdisp(a, "ch_pair_out")
    a.raw("0F A3 84 F5 " + _le(disp), "bt          dword ptr [ebp+esi*8+%08Xh],eax" % disp)
    ins(a, f"jb mix_any; add eax,{CH_PRESET_MIX}; ret")
    # eax = a seed: km_mix = another Mix for it. Clobbers eax, ecx, edx.
    ins(a, f"mix_roll:; push esi; call seed_track; mov esi,eax; call roll_new", f"mix_roll_next:; call mix_any; cmp eax,[ebp+{at(a, 'km_mix')}]; je mix_roll_next; mov [ebp+{at(a, 'km_mix')}],eax; pop esi; ret")
    # eax = a seed: new offers for it (km_offers, one byte each), with the chance set (ebx = GameParameters). ebp = tune_T. Clobbers eax, ecx, edx.
    # offers_make: the same with the chance edx, from CH_SEED on.
    #   esi the track, edi how many there are, ebx the presets that are out or taken; frame: +0 the places left for a Mix, +4 the chance
    ins(a, "offers_roll:; push eax; call roll_new; call mix_chance; mov edx,eax; pop eax", f"offers_make:; push ebx; push esi; push edi; push edx; movzx ecx,byte [ebp+edx+{at(a, 'mix_caps')}]; push ecx; call seed_track; mov esi,eax; mov ebx,[ebp+esi*4+{at(a, 'ch_preset_out')}]; call preset_lim; or ebx,edx; xor edi,edi",
        "offers_place:; dec [esp]; js offers_named; call ch_next; and eax,3; cmp eax,[esp+4]; jae offers_place", "offers_mix:; call mix_any; xor ecx,ecx",
        f"offers_same:; cmp ecx,edi; jae offers_put; cmp byte [ebp+ecx+{at(a, 'km_offers')}],al; je offers_mix; inc ecx; jmp offers_same", f"offers_put:; mov byte [ebp+edi+{at(a, 'km_offers')}],al; inc edi; jmp offers_place",
        f"offers_named:; cmp edi,{CH_N_OFFERS}; jae offers_shuffle")
    ch_mod(a, CH_N_PRESETS, "offers_next")
    a.raw("0F AB C3", "bts         ebx,eax")
    ins(a, f"jb offers_next; mov byte [ebp+edi+{at(a, 'km_offers')}],al; inc edi; jmp offers_named", "offers_shuffle:; dec edi", "offers_swap:; call ch_next; xor edx,edx; lea ecx,[edi+1]; div ecx",
        f"mov al,byte [ebp+edi+{at(a, 'km_offers')}]; mov cl,byte [ebp+edx+{at(a, 'km_offers')}]; mov byte [ebp+edx+{at(a, 'km_offers')}],al; mov byte [ebp+edi+{at(a, 'km_offers')}],cl; dec edi; jne offers_swap; add esp,8; pop edi; pop esi; pop ebx; ret")
    assert CH_CHANCES == 5

    # eax = the place 0..2 of CH_PRESET in the offers (0 when it is none of them). Clobbers ecx, edx.
    ins(a, f"ch_offer_cur:; lea eax,[ebp+{at(a, 'km_offers')}]; mov edx,[ebp+{at(a, CH_PRESET)}]; xor ecx,ecx",
        f"ch_offer_cur_one:; cmp dl,byte [eax+ecx]; je ch_offer_cur_out; inc ecx; cmp ecx,{CH_N_OFFERS}; jb ch_offer_cur_one; xor ecx,ecx",
        "ch_offer_cur_out:; mov eax,ecx; ret")

    # Adds the offers as three buttons in the place of the preset's row, the preset drawn in green, unless two players still have to choose. esi = menu, ebp = tune_T.
    # Clobbers eax, ecx, edx.
    # frame: +0 the text, +80h the name, +C0h the preset chosen, +C4h y
    ins(a, f"ch_offer_row:; mov ecx,[ebp+{at(a, CH_PRESET)}]; call tp_ask; je ch_offer_row_chosen; or ecx,-1; ch_offer_row_chosen:; mov edx,{CH_Y_PRESET}; push edi; push ebx; push edx; push ecx; mov eax,[esi+0x138]; sub eax,[esi+0x134]; cdq; mov ecx,{MENU_ITEM_SIZE}; idiv ecx; mov [ebp+{at(a, 'km_choff')}],eax; lea edi,[ebp+{at(a, 'km_offers')}]; xor ebx,ebx; sub esp,0xC0",
        "ch_offer_row_one:; movzx eax,byte [edi+ebx]; lea edx,[esp+0x80]; call ch_preset_name; movzx eax,byte [edi+ebx]",
        f"mov ecx,{TXT_CH_OFFER}; cmp eax,[esp+0xC0]; jne ch_offer_row_text; mov ecx,{TXT_CH_OFFER_ON}",
        "ch_offer_row_text:; lea eax,[esp+0x80]; push eax; push ecx; lea eax,[esp+8]; push eax; call tune_printf; add esp,12",
        "push [esp+0xC4]; lea eax,[esp+4]; push eax; mov ecx,esi")
    a.call(ADD_BUTTON)
    ins(a, f"mov ecx,[ebp+ebx*4+{at(a, 'ch_offer_xs')}]; mov [eax+0x24],ecx; inc ebx; cmp ebx,{CH_N_OFFERS}; jb ch_offer_row_one",
        "add esp,0xC8; pop ebx; pop edi; ret")

    # Up or down from a row of Zufall (eax = its item - CH_ITEM_ROW0, edi: nav_keys) -> eax = the item. From the top: the tab, the preset or
    # the offer chosen (ch_row_way_preset), the driver, the choice, the chance (with the offers), "Weiter". Clobbers ecx, edx.
    row = CH_ITEM_ROW0
    near(a, f"ch_row_way:; test edi,1; je ch_row_way_up; cmp eax,{CH_ROW_CHANCE}; je ch_row_way_next; cmp eax,{CH_ROW_MODE}; je ch_row_way_chance; cmp eax,1; mov eax,{CH_ITEM_MODE}; je ch_row_way_out", f"ch_row_way_driver:; mov eax,{row + 1}; ret", f"ch_row_way_chance:; call ch_mode; test eax,eax; mov eax,{CH_ITEM_CHANCE}; jne ch_row_way_out", f"ch_row_way_next:; mov eax,{CH_ITEM_NEXT}; ret",
         f"ch_row_way_up:; cmp eax,{CH_ROW_CHANCE}; jne ch_row_way_up_mode; mov eax,{CH_ITEM_MODE}; ret", f"ch_row_way_up_mode:; cmp eax,{CH_ROW_MODE}; je ch_row_way_driver; cmp eax,1; je ch_row_way_preset; mov eax,{CH_ITEM_RANDOM}; ret",
         f"ch_row_way_preset:; call ch_mode; test eax,eax; mov eax,{row}; je ch_row_way_out; call ch_offer_cur; add eax,{CH_ITEM_OFFER0}", "ch_row_way_out:; ret")

    # The input of an offer (selected; ebx = GameParameters, esi = menu, ebp = tune_T): left / right takes the next one, round
    # the three, a click or Enter the selected one, R another one at random, Entf the first. Enter on the one chosen goes
    # on to the driver. While two players still have to choose (tp_ask), left / right only goes to the next one, and Enter chooses it. The one taken is drawn and selected. "equal": nothing taken; else the page has to be built anew (for the driver too:
    # the page does not read the same press again, which would go on from there).
    # Clobbers eax, ecx, edx.
    # (nothing selected, -1: the mouse is beside the items, so a click is no offer)
    ins(a, f"ch_offer_input:; call hot_take; cmp [esi+0x148],0; jl. ch_offer_none; test eax,eax; je ch_offer_keys; cmp eax,{HOT_STD}; mov eax,0; je. ch_offer_set; call ch_offer_cur; mov edx,eax; call tp_ask; je ch_offer_random; or edx,-1; ch_offer_random:; mov eax,{CH_N_OFFERS}; call random_preset; jmp. ch_offer_set",
        f"ch_offer_keys:; mov ecx,[ebp+{at(a, NAV_PEND)}]; test ecx,ecx; je ch_offer_select; mov [ebp+{at(a, NAV_PEND)}],0; mov eax,[esi+0x148]; sub eax,[ebp+{at(a, 'km_choff')}]",
        f"add eax,ecx; jns ch_offer_hi; mov eax,{CH_N_OFFERS - 1}", f"ch_offer_hi:; cmp eax,{CH_N_OFFERS}; jb. ch_offer_key; xor eax,eax; jmp. ch_offer_key", "ch_offer_select:")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, f"call tune_pressed; jne. ch_offer_none; call tp_ask; jne ch_offer_other; call ch_offer_cur; add eax,[ebp+{at(a, 'km_choff')}]; cmp eax,[esi+0x148]; jne ch_offer_other",
        f"call ch_tab_key; jne ch_offer_none; mov eax,{CH_ITEM_ROW0 + 1}; cmp [esi+0x140],{PAGE_CH}; je ch_offer_driver; mov eax,{CHL_ITEM_DRIVER}", "ch_offer_driver:; mov [esi+0x148],eax; or eax,1; ret", "ch_offer_none:; xor eax,eax; ret",
        f"ch_offer_other:; mov eax,[esi+0x148]; sub eax,[ebp+{at(a, 'km_choff')}]; jmp ch_offer_set",
        "ch_offer_key:; mov [esi+0x150],0x358637BD",                                  # the mouse lets go: it may lie on another one
        f"call tp_ask; je ch_offer_set; add eax,[ebp+{at(a, 'km_choff')}]; mov [esi+0x148],eax; call pick_sound; xor eax,eax; ret",
        f"ch_offer_set:; cmp [ebp+{at(a, 'km_tp')}],0; je ch_offer_take; mov [ebp+{at(a, 'km_tpask')}],0", f"ch_offer_take:; push eax; add eax,[ebp+{at(a, 'km_choff')}]; mov [esi+0x148],eax; pop ecx; movzx eax,byte [ebp+ecx+{at(a, 'km_offers')}]; mov [ebp+{at(a, CH_PRESET)}],eax",
        f"mov eax,[ebp+{at(a, CH_SEED0)}]; call ch_draw; call chl_find; call play_toggle; or eax,1; ret")
