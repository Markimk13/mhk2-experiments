""""Am Limit" and the top speed of a set of tuning values, as the pages show them."""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def esp_ref(c):
    return "[esp]" if c == 0 else "[esp+%s]" % _imm(4 * c)


def esp_modrm(reg, c):             # ModRM (+SIB, disp8) of [esp+4c] with the given reg field
    return ("%02X 24" % (0x04 | reg << 3)) if c == 0 else ("%02X 24 %02X" % (0x44 | reg << 3, 4 * c))


def fl(a, op, off):                             # x87 op with a local [esp+off]
    modrm = {"fld": ("D9", 0x44), "fstp": ("D9", 0x5C), "fst": ("D9", 0x54), "fmul": ("D8", 0x4C),
             "fadd": ("D8", 0x44), "fdiv": ("D8", 0x74), "fcom": ("D8", 0x54)}[op]
    a.raw("%s %02X 24 %02X" % (modrm[0], modrm[1], off), "%-11s dword ptr [esp+%s]" % (op, _imm(off)))


def fmin(a, kind, ref, label):                  # st0 = min(st0, operand)
    (fc if kind == "c" else fl)(a, "fcom", ref)
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("jne", label)                # not above it (or not a number): keep
    a.raw("DD D8", "fstp        st(0)")
    (fc if kind == "c" else fl)(a, "fld", ref)
    a.label(label)


def emit_limit(a):
    """"Am Limit": the points of a set of values (tune_limit) and the line the pages show
    (tune_limit_text)."""
    # Is the set of values "am Limit"? ebx = GameParameters, ebp = tune_T. Returns eax = the text
    # id of the line (TXT_LIMIT, TXT_LIMIT_LOW or TXT_LIMIT_OVER), ecx = risk, edx = challenge. Adds up the points of every channel from tune_limit_tab (one entry of
    # len(LIMIT_CHANNELS) signed bytes per grid step of a row, the row's block found through
    # tune_limit_rows: word last step, word offset), then the pairs; see LIMIT_POINTS. Clobbers ecx, edx.
    NCH = len(LIMIT_CHANNELS)

    a.label("tune_limit")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("83 EC %02X" % (4 * NCH), "sub         esp,%s" % _imm(4 * NCH))
    a.raw("33 C0", "xor         eax,eax")
    for c in range(NCH):
        a.raw("89 " + esp_modrm(0, c), "mov         dword ptr %s,eax" % esp_ref(c))
    a.raw("33 FF", "xor         edi,edi")                            # the row
    a.label("tune_limit_row")
    t_lea(a, "esi", "tune_rows")
    a.raw("0F BF 04 FE", "movsx       eax,word ptr [esi+edi*8]")     # minimum
    a.raw("8B 8C BB " + _le(TUNE_VALUES), "mov         ecx,dword ptr [ebx+edi*4+%08Xh]" % TUNE_VALUES)
    a.raw("2B C8", "sub         ecx,eax")
    a.jcc_short("jge", "tune_limit_pos")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_limit_pos")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("99", "cdq")
    a.raw("0F BF 4C FE 04", "movsx       ecx,word ptr [esi+edi*8+4]")   # step
    a.raw("F7 F9", "idiv        eax,ecx")
    t_lea(a, "esi", "tune_limit_rows")
    a.raw("0F B7 0C BE", "movzx       ecx,word ptr [esi+edi*4]")     # the row's last step
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jle", "tune_limit_step")
    a.raw("8B C1", "mov         eax,ecx")
    a.label("tune_limit_step")
    a.raw("6B C0 %02X" % NCH, "imul        eax,eax,%s" % _imm(NCH))
    a.raw("0F B7 4C BE 02", "movzx       ecx,word ptr [esi+edi*4+2]")   # the row's block
    a.raw("03 C1", "add         eax,ecx")
    t_lea(a, "esi", "tune_limit_tab")
    a.raw("03 F0", "add         esi,eax")
    for c in range(NCH):
        if c:
            a.raw("0F BE 46 %02X" % c, "movsx       eax,byte ptr [esi+%s]" % _imm(c))
        else:
            a.raw("0F BE 06", "movsx       eax,byte ptr [esi]")
        a.raw("01 " + esp_modrm(0, c), "add         dword ptr %s,eax" % esp_ref(c))
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % PRESET_VALUES, "cmp         edi,%s" % _imm(PRESET_VALUES))
    a.jcc_short("jl", "tune_limit_row")
    for n, (pa, pb, shift) in enumerate(LIMIT_PAIRS):
        ca, cb = LIMIT_CHANNELS.index(pa), LIMIT_CHANNELS.index(pb)
        a.raw("8B " + esp_modrm(0, ca), "mov         eax,dword ptr %s" % esp_ref(ca))
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("jle", "tune_limit_pair%d" % n)
        a.raw("8B " + esp_modrm(1, cb), "mov         ecx,dword ptr %s" % esp_ref(cb))   # may be negative
        a.raw("0F AF C1", "imul        eax,ecx")
        a.raw("C1 F8 %02X" % shift, "sar         eax,%s" % _imm(shift))
        a.raw("01 04 24", "add         dword ptr [esp],eax")
        a.label("tune_limit_pair%d" % n)
    assert LIMIT_CHANNELS[:2] == ("risk", "push")
    assert all(-128 <= x <= 127 for x in (LIMIT_PUSH_MIN, LIMIT_RISK_HARD, LIMIT_RISK_MAX))
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")
    a.raw("8B 54 24 04", "mov         edx,dword ptr [esp+4]")
    a.raw("B8 " + _le(TXT_LIMIT_OVER), "mov         eax,%s" % _imm(TXT_LIMIT_OVER))
    a.raw("83 F9 %02X" % (LIMIT_RISK_MAX & 0xFF), "cmp         ecx,%s" % _imm(LIMIT_RISK_MAX))
    a.jcc_short("jge", "tune_limit_done")
    a.raw("B8 " + _le(TXT_LIMIT_LOW), "mov         eax,%s" % _imm(TXT_LIMIT_LOW))
    a.raw("83 FA %02X" % (LIMIT_PUSH_MIN & 0xFF), "cmp         edx,%s" % _imm(LIMIT_PUSH_MIN))
    a.jcc_short("jl", "tune_limit_done")
    a.raw("B8 " + _le(TXT_LIMIT[0]), "mov         eax,%s" % _imm(TXT_LIMIT[0]))
    a.raw("83 F9 %02X" % (LIMIT_RISK_HARD & 0xFF), "cmp         ecx,%s" % _imm(LIMIT_RISK_HARD))
    a.jcc_short("jl", "tune_limit_done")
    a.raw("B8 " + _le(TXT_LIMIT[1]), "mov         eax,%s" % _imm(TXT_LIMIT[1]))
    a.label("tune_limit_done")
    a.raw("83 C4 %02X" % (4 * NCH), "add         esp,%s" % _imm(4 * NCH))
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # The "Am Limit" line's text (the same on the tuning pages, empty on "Gegner" and "Fahrer") with the
    # challenge and risk points (shown from 0 up). eax = the page, edx = buffer (100h bytes),
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_limit_text")
    a.raw("83 F8 %02X" % PAGE_OPP, "cmp         eax,%s" % _imm(PAGE_OPP))
    a.jcc_short("je", "tune_limit_text_none")
    ins(a, f"cmp eax,{PAGE_RESET}; je tune_limit_text_none")
    a.raw("83 F8 %02X" % PAGE_ITEMS, "cmp         eax,%s" % _imm(PAGE_ITEMS))
    a.jcc_short("je", "tune_limit_text_none")
    a.raw("83 F8 %02X" % PAGE_ITEMD, "cmp         eax,%s" % _imm(PAGE_ITEMD))
    a.jcc_short("je", "tune_limit_text_none")
    a.raw("83 F8 %02X" % PAGE_ITEMX, "cmp         eax,%s" % _imm(PAGE_ITEMX))
    a.jcc_short("je", "tune_limit_text_none")
    a.raw("83 F8 %02X" % PAGE_CHARS, "cmp         eax,%s" % _imm(PAGE_CHARS))
    a.jcc_short("jne", "tune_limit_text_go")
    a.label("tune_limit_text_none")
    a.raw("C6 02 00", "mov         byte ptr [edx],0")
    a.raw("C3", "ret")
    a.label("tune_limit_text_go")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("8B F2", "mov         esi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("C6 06 00", "mov         byte ptr [esi],0")
    t_tour(a, TOUR_TUNE_MORE)                      # the walkthrough's short tuning page: only the top speed
    a.jcc_short("jb", "tune_limit_text_top")
    a.call("tune_limit")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jge", "tune_limit_text_risk")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_limit_text_risk")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jge", "tune_limit_text_push")
    a.raw("33 D2", "xor         edx,edx")
    a.label("tune_limit_text_push")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.label("tune_limit_text_top")
    a.raw("57", "push        edi")
    a.raw("8B FE", "mov         edi,esi")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("B8 " + _le(TXT_TOP), "mov         eax,%s" % _imm(TXT_TOP))
    a.call("top_text")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_top_speed_text(a):
    """The top speed behind a text, for the tuning pages (top_text) and the pause page
    (top_text_pause)."""
    # Appends the top speed to a text: eax = text id of the format (one %d, km/h), edx = the
    # values (dwords, as at GameParameters+TUNE_VALUES), edi = the text, ebx = GameParameters,
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("top_text")
    a.raw("50", "push        eax")
    a.call("tune_top")
    a.label("top_text_have")
    a.raw("59", "pop         ecx")
    a.raw("8B D7", "mov         edx,edi")
    a.label("top_text_end")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "top_text_print")
    a.raw("42", "inc         edx")
    a.jmp_short("top_text_end")
    a.label("top_text_print")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("C3", "ret")

    # The same for the pause page: with the switch "60-FPS-Fahrphysik" off, TOP_OFF_PCT percent
    # of it (the top speed at 200 FPS). ebx = GameParameters.
    a.label("top_text_pause")
    a.raw("50", "push        eax")
    a.call("tune_top")
    a.raw("8B 4B %02X" % PHYS_FLAG_OFFSET, "mov         ecx,dword ptr [ebx+%s]" % _imm(PHYS_FLAG_OFFSET))
    a.raw("C1 E9 08", "shr         ecx,8")
    a.raw("81 F9 " + _le(PHYS_OFF_MAGIC), "cmp         ecx,%s" % _imm(PHYS_OFF_MAGIC))
    a.jcc_short("jne", "top_text_have")
    a.raw("6B C0 %02X" % TOP_OFF_PCT, "imul        eax,eax,%s" % _imm(TOP_OFF_PCT))
    a.raw("83 C0 32", "add         eax,32h")
    a.raw("99", "cdq")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.jmp_short("top_text_have")


def emit_top_speed(a):
    """The top speed of a set of values in km/h (tune_top; top_speed() is the same in Python)."""
    # Top speed in km/h of a set of values for player 1's character; the model and its numbers
    # are at TOP_CHARS, top_speed() is the same in Python. edx = the values (dwords), ebx =
    # GameParameters, ebp = tune_T. Returns eax. Clobbers ecx, edx.
    chars = tdisp(a, "top_chars")
    a.label("tune_top")
    a.raw("8B 4B 58", "mov         ecx,dword ptr [ebx+58h]")      # player 1's character
    a.label("tune_top_of")                                        # ... or the one in ecx
    a.call("tune_top_v")
    fc(a, "fmul", "kmh")
    a.raw("50", "push        eax")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The same in units/s for character ecx (chars_equal): edx = the values, ebp = tune_T.
    # Returns st0. Clobbers eax, ecx, edx.
    # Locals: +4 Gewicht, +8 mass, +0Ch rpm per unit/s, +10h high and +14h low end of the
    # bisection, +18h drive per torque, +1Ch largest drive, +20h speed limit of the downforce,
    # +24h load above the chassis' limit at speed 0, +28h rubbing, +2Ch speed, +30h scratch.
    a.label("tune_top_v")
    a.raw("83 EC 34", "sub         esp,34h")
    a.raw("DB 42 0C", "fild        dword ptr [edx+0Ch]")         # Gewicht
    fc(a, "fmul", "hundredth")
    fl(a, "fstp", 0x04)
    a.raw("83 F9 %02X" % (len(TOP_CHARS) - 1), "cmp         ecx,%d" % (len(TOP_CHARS) - 1))
    a.jcc_short("jbe", "tune_top_char")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_top_char")
    a.raw("D9 84 CD " + _le(chars), "fld         dword ptr [ebp+ecx*8+%08Xh]" % chars)   # its mass
    fl(a, "fmul", 0x04)
    fl(a, "fstp", 0x08)
    a.raw("DB 02", "fild        dword ptr [edx]")             # Übersetzung
    fc(a, "fmul", "hundredth")
    fl(a, "fstp", 0x30)
    a.raw("D9 84 CD " + _le(chars + 4), "fld         dword ptr [ebp+ecx*8+%08Xh]" % (chars + 4))   # its k
    fl(a, "fdiv", 0x30)
    fl(a, "fst", 0x0C)
    fc(a, "fdivr", "rpm_max")
    fl(a, "fstp", 0x10)
    a.raw("D9 EE", "fldz")
    fl(a, "fstp", 0x14)
    a.raw("DB 42 04", "fild        dword ptr [edx+4]")           # Motorkraft
    fc(a, "fmul", "hundredth")
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 8C CD " + _le(chars + 4), "fmul        dword ptr [ebp+ecx*8+%08Xh]" % (chars + 4))
    fc(a, "fmul", "drive")
    fl(a, "fstp", 0x18)
    fc(a, "fmul", "traction")
    fmin(a, "c", "drive_max", "tune_top_drive_max")
    fl(a, "fstp", 0x1C)
    fc(a, "fld", "no_limit")
    a.raw("83 7A 18 00", "cmp         dword ptr [edx+18h],0")      # Anpressdruck
    a.jcc_short("jle", "tune_top_vcl")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DB 42 0C", "fild        dword ptr [edx+0Ch]")
    a.raw("DA 72 18", "fidiv       dword ptr [edx+18h]")
    a.raw("D9 FA", "fsqrt")
    fc(a, "fmul", "downforce_speed")
    a.label("tune_top_vcl")
    fl(a, "fstp", 0x20)
    a.raw("DB 42 1C", "fild        dword ptr [edx+1Ch]")         # Schwerkraft
    fc(a, "fmul", "hundredth")
    fl(a, "fst", 0x30)
    fc(a, "fmul", "load_g")
    fc(a, "fsub", "cap")
    fc(a, "fmul", "gravity")
    fl(a, "fmul", 0x08)
    fl(a, "fstp", 0x24)
    fl(a, "fld", 0x30)
    fl(a, "fmul", 0x08)
    fc(a, "fmul", "rub_g")
    fc(a, "fld", "rub_light")
    fl(a, "fdiv", 0x04)
    a.raw("DE C1", "faddp       st(1),st")
    fc(a, "fadd", "rub")
    fl(a, "fstp", 0x28)
    a.raw("DB 42 18", "fild        dword ptr [edx+18h]")
    fc(a, "fmul", "downforce")
    fl(a, "fstp", 0x30)
    a.raw("B9 " + _le(TOP_STEPS), "mov         ecx,%s" % _imm(TOP_STEPS))
    a.label("tune_top_step")
    fl(a, "fld", 0x14)
    fl(a, "fadd", 0x10)
    fc(a, "fmul", "half")
    fl(a, "fst", 0x2C)
    fl(a, "fmul", 0x0C)                                             # engine speed
    fc(a, "fcom", "rpm_mid")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("je", "tune_top_high")
    fc(a, "fmul", "torque_slope1")
    fc(a, "fsubr", "torque_at0")
    a.jmp_short("tune_top_drive")
    a.label("tune_top_high")
    fc(a, "fmul", "torque_slope2")
    fc(a, "fsubr", "torque_at0_2")
    a.label("tune_top_drive")
    fl(a, "fmul", 0x18)
    fmin(a, "l", 0x1C, "tune_top_drive_cap")                        # st0 = drive
    fl(a, "fld", 0x2C)
    fmin(a, "l", 0x20, "tune_top_vd")
    a.raw("D8 C8", "fmul        st,st(0)")
    fl(a, "fmul", 0x30)
    fl(a, "fadd", 0x24)                                             # load above the limit
    a.raw("D9 E4", "ftst")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("je", "tune_top_rub")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 EE", "fldz")
    a.jmp_short("tune_top_air")
    a.label("tune_top_rub")
    fc(a, "fmul", "rub_load")
    fl(a, "fadd", 0x28)
    a.label("tune_top_air")
    fl(a, "fld", 0x2C)
    a.raw("D8 C8", "fmul        st,st(0)")
    fc(a, "fmul", "air")
    a.raw("DE C1", "faddp       st(1),st")                       # st0 = resistance, st1 = drive
    a.raw("DE D9", "fcompp")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("8B 54 24 2C", "mov         edx,dword ptr [esp+2Ch]")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("je", "tune_top_slower")
    a.raw("89 54 24 14", "mov         dword ptr [esp+14h],edx")   # faster than this speed
    a.jmp_short("tune_top_next")
    a.label("tune_top_slower")
    a.raw("89 54 24 10", "mov         dword ptr [esp+10h],edx")
    a.label("tune_top_next")
    a.raw("49", "dec         ecx")
    a.jcc_near("jne", "tune_top_step")
    fl(a, "fld", 0x14)
    a.raw("83 C4 34", "add         esp,34h")
    a.raw("C3", "ret")
