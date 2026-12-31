"""Highscore lists: the rows of the new classes and of the presets, the patch version in
each entry, the highscore browser's class row, the highscore music, the championship tables.
"""
from ..asm import _imm, _le
from ..consts import *
from ..version import patch_version
from .challenge_levels import near
from .common import *
from .ops import at, ins

XCHG = {"ecx": "91", "edx": "92", "edi": "97"}


def hs_thunk(a, name, reg, tail_hex, tail_text):    # in place of "shl reg,6" + the next instruction
    a.label(name)
    if reg != "eax":
        a.raw(XCHG[reg], "xchg        eax,%s" % reg)
    a.call("hs_row")
    if reg != "eax":
        a.raw(XCHG[reg], "xchg        eax,%s" % reg)
    a.raw(tail_hex, tail_text)
    a.raw("C3", "ret")


def hsb_args(a, step, champ):             # ebp = tune_T; the arguments of hsb_step
    a.raw("BA " + _le(step & 0xFFFFFFFF), "mov         edx,%s" % _imm(step & 0xFFFFFFFF))
    t_lea(a, "edi", "ch_order" if champ else "hs_order")
    n, locked = (len(CH_ORDER), CH_ORDER_LOCKED) if champ else (len(HS_ORDER), HS_ORDER_LOCKED)
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("BB " + _le(locked), "mov         ebx,%s" % _imm(locked))


# in place of the game's "class + 1 (or + 2) mod 3" of the two browsers: jumps back to `back`
# (the next instruction), after `tail` (instructions the patch site covered)
def hsb_entry(a, name, step, champ, back, tail=()):
    a.label(name)
    a.raw("60", "pushad")
    a.call("tune_base")
    hsb_args(a, step, champ)
    a.call("hsb_step")
    a.raw("61", "popad")
    for hx, text in tail:
        a.raw(hx, text)
    a.jmp(back)


def champ_fold(a, name, cmp60, sub10, cmp70, sub40, cmp50, reg):
    a.raw(cmp60, "cmp         %s,3Ch" % reg)
    a.jcc_short("jb", name + "_ok")
    a.raw(sub10, "sub         %s,0Ah" % reg)       # 60.. -> 50.. (class 3); 80.. -> 70..; 100.. -> 90..
    a.raw(cmp70, "cmp         %s,46h" % reg)
    a.jcc_short("jb", name + "_ok")
    a.raw(sub40, "sub         %s,28h" % reg)       # 70.. -> 30.. (class 4); 90.. -> 50..
    a.raw(cmp50, "cmp         %s,32h" % reg)
    a.jcc_short("jb", name + "_ok")
    a.raw(sub40, "sub         %s,28h" % reg)       # 50.. -> 10.. (class 5)
    a.label(name + "_ok")


def emit_rows(a):
    """The row of a class in the record tables (hs_row and its thunks hs_*), the preset that the
    tuning class's values equal (hs_match) and the phantom file of a class (ph_preset, ph_fmt)."""
    # -- record table slots ---------------------------------------------------
    # The game indexes its [3 classes][64 tracks] tables with (class << 6) + track.
    # Classes 3 to 5 would run past the end, so their rows are folded onto the
    # upper halves of stock rows, which are never used (there are only 8 tracks):
    # class 3 (0C0h) -> slots 160..191 (0A0h, tracks 32..63 of the 150 cc row),
    # class 4 (100h) -> slots  96..127 ( 60h, tracks 32..63 of the 100 cc row),
    # class 5 (140h) -> slots  32..63  ( 20h, tracks 32..63 of the 50 cc row).
    # All are 160h - (class << 6).
    # The highscore lists and the phantom headers (1.13, issue #7): eax = class -> eax = the row
    # of its list; keeps every
    # other register. Classes 0..4 as above; class 5 (a race of the tuning class) the list of the
    # built-in preset from Rakete on whose eight values equal its values, else its own row 20h;
    # classes 6.. (the highscore browser) the list of preset class - 1.
    a.label("hs_row")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jb", "hs_row_stock")
    a.raw("55", "push        ebp")
    a.raw("53", "push        ebx")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("57", "push        edi")
    a.call("tune_base")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "hs_row_browser")
    t_mov(a, "ebx", GP_POINTER)
    a.call("hs_match")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "hs_row_preset")
    a.raw("B8 20 00 00 00", "mov         eax,20h")    # other values: the class's own list
    a.jmp_short("hs_row_done")
    a.label("hs_row_browser")
    a.raw("48", "dec         eax")                    # browser class c: preset c - 1
    a.raw("83 F8 %02X" % HS_PRESETS[-1], "cmp         eax,%s" % _imm(HS_PRESETS[-1]))
    a.jcc_short("jbe", "hs_row_preset")
    a.raw("B8 20 00 00 00", "mov         eax,20h")    # HS_OTHER (and above): the class's own list
    a.jmp_short("hs_row_done")
    a.label("hs_row_preset")
    disp = (tdisp(a, "hs_bases") - HS_PRESETS[0]) & 0xFFFFFFFF
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.label("hs_row_done")
    a.raw("5F", "pop         edi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5B", "pop         ebx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")
    a.label("hs_row_stock")
    a.raw("C1 E0 06", "shl         eax,6")
    a.raw("3D C0 00 00 00", "cmp         eax,0C0h")
    a.jcc_short("jb", "hs_row_stock_ok")
    a.raw("F7 D8", "neg         eax")
    a.raw("05 60 01 00 00", "add         eax,160h")
    a.label("hs_row_stock_ok")
    a.raw("C3", "ret")

    # Which built-in preset from Rakete on do the eight values equal? ebx = GameParameters,
    # ebp = tune_T. Returns eax = its number, or 0. Clobbers ecx, edx, edi.
    a.label("hs_match")
    a.raw("B8 " + _le(HS_PRESETS[0]), "mov         eax,%s" % _imm(HS_PRESETS[0]))
    a.label("hs_match_next")
    a.call("tune_preset_ptr")                     # a built-in preset: edi
    a.call("tune_equal")
    a.jcc_short("je", "hs_match_done")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % (HS_PRESETS[-1] + 1), "cmp         eax,%s" % _imm(HS_PRESETS[-1] + 1))
    a.jcc_short("jb", "hs_match_next")
    a.raw("33 C0", "xor         eax,eax")
    a.label("hs_match_done")
    a.raw("C3", "ret")

    # The phantoms per preset (1.13, issue #7) follow the highscore lists: eax = class ->
    # eax = the preset whose phantoms a race of this class uses (a race of the tuning class
    # with the values of a preset from Rakete on), or 0. Keeps every other register.
    a.label("ph_preset")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "ph_preset_none")
    a.raw("55", "push        ebp")
    a.raw("53", "push        ebx")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("57", "push        edi")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.call("hs_match")
    a.raw("5F", "pop         edi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5B", "pop         ebx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")
    a.label("ph_preset_none")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("C3", "ret")

    # The phantom file of a class's races, for a format call (..., format, argument, track):
    # eax = class -> ecx = the format, eax = its argument ("phantom-<class + 1>-<track>", or
    # "phantom-6-<preset>-<track>" for a preset of ph_preset). Keeps every other register.
    a.label("ph_fmt")
    a.raw("50", "push        eax")
    a.call("ph_preset")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ph_fmt_class")
    a.raw("C1 E0 04", "shl         eax,4")
    disp = (tdisp(a, "ph_slugs") - HS_PRESETS[0] * PH_SLUG_LEN) & 0xFFFFFFFF
    a.raw("8D 84 05 " + _le(disp), "lea         eax,[ebp+eax+%08Xh]" % disp)
    t_lea(a, "ecx", "ph_preset_fmt")
    a.raw("5D", "pop         ebp")
    a.raw("83 C4 04", "add         esp,4")
    a.raw("C3", "ret")
    a.label("ph_fmt_class")
    t_lea(a, "ecx", STR_PHANTOM_FMT)
    a.raw("5D", "pop         ebp")
    a.raw("58", "pop         eax")
    a.raw("40", "inc         eax")
    a.raw("C3", "ret")

    hs_thunk(a, "hs_edx_esi", "edx", "03 D6", "add         edx,esi")
    hs_thunk(a, "hs_ecx_into_edx", "ecx", "03 D1", "add         edx,ecx")
    hs_thunk(a, "hs_ecx_edx", "ecx", "03 CA", "add         ecx,edx")
    hs_thunk(a, "hs_edx_ecx", "edx", "03 D1", "add         edx,ecx")
    hs_thunk(a, "hs_edx_eax_to_edi", "edx", "8D 3C 02", "lea         edi,[edx+eax]")
    hs_thunk(a, "hs_edx_eax", "edx", "03 D0", "add         edx,eax")
    hs_thunk(a, "hs_eax_ecx", "eax", "03 C1", "add         eax,ecx")
    hs_thunk(a, "hs_edi_ebp", "edi", "03 FD", "add         edi,ebp")      # the phantom headers


def emit_versions(a, version):
    """The patch version in each new highscore (hsv_tt_store, hsv_ch_store), old entries
    (hsv_old) and their grey rows with the version behind the name (hsv_*_name, hsv_*_grey)."""
    # The version of the patch in each new highscore (see HSV_LISTS).
    hsv = hsv_parts(version or patch_version())
    HSV = hsv[0] << 8 | hsv[1] << 16 | hsv[2] << 24
    a.label("hsv_tt_store")                       # in place of the time trial insert's character
    a.raw("81 CA " + _le(HSV), "or          edx,%s" % _imm(HSV))
    a.raw("89 94 B7 A0 00 00 00", "mov         dword ptr [edi+esi*4+000000A0h],edx")
    a.raw("C3", "ret")
    a.label("hsv_ch_store")                       # ... and the championship insert's
    a.raw("8B 44 BB 58", "mov         eax,dword ptr [ebx+edi*4+58h]")
    a.raw("0D " + _le(HSV), "or          eax,%s" % _imm(HSV))
    a.raw("89 44 B5 78", "mov         dword ptr [ebp+esi*4+78h],eax")
    a.raw("C3", "ret")
    # the game's reads of a highscore's character: byte 0 only
    a.label("hsv_char_browser")                   # 0x41C99D, best lap of the browser
    a.raw("0F B6 84 8A D4 02 00 00", "movzx       eax,byte ptr [edx+ecx*4+000002D4h]")
    a.raw("C3", "ret")
    a.label("hsv_char_rows")                      # 0x4209A5, the rows (browser, result list)
    a.raw("0F B6 8C B8 D4 02 00 00", "movzx       ecx,byte ptr [eax+edi*4+000002D4h]")
    a.raw("C3", "ret")
    a.label("hsv_char_result")                    # 0x423D36, best lap of the result list
    a.raw("0F B6 94 8D D4 02 00 00", "movzx       edx,byte ptr [ebp+ecx*4+000002D4h]")
    a.raw("C3", "ret")
    a.label("hsv_char_champ")                     # 0x420F4D, the championship rows
    a.raw("0F B6 57 64", "movzx       edx,byte ptr [edi+64h]")
    a.raw("8B 4C 24 18", "mov         ecx,dword ptr [esp+18h]")             # displaced (+4)
    a.raw("C3", "ret")

    # Is a highscore entry old (set before the version its list names in HSV_LISTS)? eax = the
    # list id, edx = the character's dword, ebp = tune_T -> eax = 1 old, 0 not (or not a list
    # of HSV_LISTS). Keeps every other register.
    a.label("hsv_old")
    a.raw("83 F8 %02X" % HS_OTHER, "cmp         eax,%s" % _imm(HS_OTHER))
    a.jcc_short("ja", "hsv_old_no0")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("8B 8C 85 %s" % _le(tdisp(a, "hsv_since")), "mov         ecx,dword ptr [ebp+eax*4+%08Xh]" % tdisp(a, "hsv_since"))
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "hsv_old_no")
    a.raw("8B C2", "mov         eax,edx")             # the key: major << 16 | minor << 8 | pre (FFh: release)
    a.raw("C1 E8 08", "shr         eax,8")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("C1 EA 10", "shr         edx,10h")          # pre
    a.jcc_short("jne", "hsv_old_pre")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_old_key")                  # set before 1.13: key 0
    a.raw("B2 FF", "mov         dl,0FFh")
    a.label("hsv_old_pre")
    a.raw("8A F4", "mov         dh,ah")                # minor
    a.raw("0F B6 C0", "movzx       eax,al")            # major
    a.raw("C1 E0 10", "shl         eax,10h")
    a.raw("0B C2", "or          eax,edx")
    a.label("hsv_old_key")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jae", "hsv_old_no")
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")
    a.label("hsv_old_no")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.label("hsv_old_no0")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("C3", "ret")

    # The time trial list id of the rows' class: eax = the class -> eax = the list id (class 5:
    # a race of the tuning class, its preset's list or HS_OTHER). Keeps every other register.
    a.label("hsv_tt_list")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "hsv_tt_list_ret")
    a.call("ph_preset")
    a.raw("40", "inc         eax")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("jne", "hsv_tt_list_ret")
    a.raw("B8 " + _le(HS_OTHER), "mov         eax,%s" % _imm(HS_OTHER))
    a.label("hsv_tt_list_ret")
    a.raw("C3", "ret")

    # A row's name (in place of std::string(const char*): ecx = the string, [esp+4] = the name):
    # with the version when the entry is old (hsv_old) and has one. Time trial (0x4208F1, fn
    # 0x4207D0): the class at the caller's [esp+174h], the rank at [esp+14h]; championships
    # (0x420E68, fn 0x420D90): the class at [esp+0B8h], the character's dword at [edi+64h].
    a.label("hsv_tt_name")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 84 24 80 01 00 00", "mov         eax,dword ptr [esp+00000180h]")   # the class
    a.call("hsv_tt_list")
    a.raw("8B 54 24 08", "mov         edx,dword ptr [esp+8]")              # the name: entry + 50h + 16 * rank
    a.raw("50", "push        eax")
    a.raw("6B 44 24 24 F4", "imul        eax,dword ptr [esp+24h],0FFFFFFF4h")
    a.raw("8B 54 02 50", "mov         edx,dword ptr [edx+eax+50h]")        # entry + 0A0h + 4 * rank
    a.raw("58", "pop         eax")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "hsv_name_plain")
    a.raw("8B 54 24 08", "mov         edx,dword ptr [esp+8]")
    a.raw("6B 44 24 20 F4", "imul        eax,dword ptr [esp+20h],0FFFFFFF4h")
    a.raw("8B 44 02 50", "mov         eax,dword ptr [edx+eax+50h]")
    a.jmp_short("hsv_name_fmt")
    a.label("hsv_ch_name")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 84 24 C4 00 00 00", "mov         eax,dword ptr [esp+000000C4h]")   # the class
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "hsv_name_plain")
    a.raw("8B 57 64", "mov         edx,dword ptr [edi+64h]")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_name_plain")
    a.raw("8B 54 24 08", "mov         edx,dword ptr [esp+8]")
    a.raw("8B 47 64", "mov         eax,dword ptr [edi+64h]")
    a.label("hsv_name_fmt")                       # eax = the character's dword, edx = the name
    a.raw("C1 E8 08", "shr         eax,8")
    a.jcc_short("je", "hsv_name_plain")            # set before 1.13
    a.raw("51", "push        ecx")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E8 10", "shr         eax,10h")
    a.raw("50", "push        eax")                 # pre
    a.raw("0F B6 C5", "movzx       eax,ch")
    a.raw("50", "push        eax")                 # minor
    a.raw("0F B6 C1", "movzx       eax,cl")
    a.raw("50", "push        eax")                 # major
    a.raw("52", "push        edx")
    t_lea(a, "eax", "hsv_fmt_rel")
    a.raw("F7 C1 00 00 FF 00", "test        ecx,0FF0000h")
    a.jcc_short("je", "hsv_name_rel")
    t_lea(a, "eax", "hsv_fmt_pre")
    a.label("hsv_name_rel")
    a.raw("50", "push        eax")
    t_lea(a, "eax", HSV_BUF)
    a.raw("50", "push        eax")
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 18", "add         esp,18h")
    t_lea(a, "eax", HSV_BUF)
    a.raw("89 44 24 0C", "mov         dword ptr [esp+0Ch],eax")         # the name argument
    a.raw("59", "pop         ecx")
    a.label("hsv_name_plain")
    a.raw("5D", "pop         ebp")
    a.jmp(0x00494E70)

    # A string of a row in grey (HSV_GREY): ecx = the std::string (+4 its text or, from a
    # capacity [+18h] of 10h, a pointer to it), ebp = tune_T. Keeps ebx, esi, edi, ebp.
    ins(a, f"hsv_green:; lea edx,[ebp+{at(a, 'hsv_fmt_green')}]; jmp hsv_tint")     # ... in green
    a.label("hsv_grey")
    ins(a, f"lea edx,[ebp+{at(a, 'hsv_fmt_grey')}]", "hsv_tint:")
    a.raw("56", "push        esi")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("8D 46 04", "lea         eax,[esi+4]")
    a.raw("83 7E 18 10", "cmp         dword ptr [esi+18h],10h")
    a.jcc_short("jb", "hsv_grey_text")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")
    a.label("hsv_grey_text")
    a.raw("50", "push        eax")
    ins(a, "push edx")
    t_lea(a, "eax", HSV_BUF)
    a.raw("50", "push        eax")
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("83 7E 18 10", "cmp         dword ptr [esi+18h],10h")      # the string's own memory
    a.jcc_short("jb", "hsv_grey_set")
    a.raw("FF 76 04", "push        dword ptr [esi+4]")
    a.call(0x005787DA)                              # operator delete
    a.raw("83 C4 04", "add         esp,4")
    a.label("hsv_grey_set")
    t_lea(a, "eax", HSV_BUF)
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(0x00494E70)                              # std::string(const char*) anew
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # A finished row in grey when its entry is old (hsv_old). Time trial (0x420A11, fn 0x4207D0,
    # in place of `mov ecx,[esp+14h]; cmp byte ptr [ecx+edi+198h],bl`): esi = the row (strings
    # +0 rank, +1Ch name, +38h time, +54h character), the caller's [esp+14h] the rank, [esp+18h]
    # GameParameters, [esp+28h] the list (class * 64 + track), [esp+174h] the class.
    a.label("hsv_tt_grey")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 44 24 20", "mov         eax,dword ptr [esp+20h]")        # GameParameters
    a.raw("8B 54 24 30", "mov         edx,dword ptr [esp+30h]")        # the list
    a.raw("6B D2 2D", "imul        edx,edx,2Dh")
    a.raw("03 54 24 1C", "add         edx,dword ptr [esp+1Ch]")        # the rank
    a.raw("8B 94 90 D4 02 00 00", "mov         edx,dword ptr [eax+edx*4+000002D4h]")   # the character's dword
    a.raw("8B 84 24 7C 01 00 00", "mov         eax,dword ptr [esp+0000017Ch]")   # the class
    a.call("hsv_tt_list")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_tt_grey_done")
    for off in (0, 0x1C, 0x38, 0x54):
        if off:
            a.raw("8D 4E %02X" % off, "lea         ecx,[esi+%02Xh]" % off)
        else:
            a.raw("8B CE", "mov         ecx,esi")
        a.call("hsv_grey")
    a.label("hsv_tt_grey_done")
    a.raw("5D", "pop         ebp")
    a.raw("8B 4C 24 18", "mov         ecx,dword ptr [esp+18h]")        # displaced (+4)
    a.raw("38 9C 39 98 01 00 00", "cmp         byte ptr [ecx+edi+00000198h],bl")
    a.raw("C3", "ret")
    # Championships (0x420FAA, fn 0x420D90, in place of `mov eax,[esp+10h]; mov ecx,[esp+18h]`):
    # esi = the row + 38h (strings -38h rank, -1Ch name, 0 time, +1Ch points, +38h character),
    # edi + 64h the character's dword, the caller's [esp+0B8h] the class.
    a.label("hsv_ch_grey")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 84 24 C0 00 00 00", "mov         eax,dword ptr [esp+000000C0h]")   # the class
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "hsv_ch_grey_done")
    a.raw("8B 57 64", "mov         edx,dword ptr [edi+64h]")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_ch_grey_done")
    for off in (-0x38, -0x1C, 0, 0x1C, 0x38):
        if off:
            a.raw("8D 4E %02X" % (off & 0xFF), "lea         ecx,[esi%s%02Xh]" % ("-" if off < 0 else "+", abs(off)))
        else:
            a.raw("8B CE", "mov         ecx,esi")
        a.call("hsv_grey")
    a.label("hsv_ch_grey_done")
    a.raw("5D", "pop         ebp")
    a.raw("8B 44 24 14", "mov         eax,dword ptr [esp+14h]")        # displaced (+4)
    a.raw("8B 4C 24 1C", "mov         ecx,dword ptr [esp+1Ch]")
    a.raw("C3", "ret")


def emit_browser(a):
    """The highscore browser's class row: left / right through HS_ORDER and CH_ORDER (hsb_step),
    the ends of the rows (hsb_end) and its title (hsb_tt_title, hsb_ch_title)."""
    # The highscore browser's class row (1.13): left / right step through HS_ORDER (the time
    # trial lists) or CH_ORDER (the championship lists); while the tuning class is locked, only
    # through the first HS_ORDER_LOCKED of them. esi = menu (class at +1ACh), edx = the step
    # (+1, -1, or 0: a class the row may not show becomes the first one), edi = the order,
    # ecx = its length, ebx = the length while locked, ebp = tune_T. Keeps all registers.
    a.label("hsb_step")
    a.raw("60", "pushad")
    a.call("hsb_len")
    a.raw("8B 86 AC 01 00 00", "mov         eax,dword ptr [esi+000001ACh]")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("hsb_step_scan")
    a.raw("0F B6 14 3B", "movzx       edx,byte ptr [ebx+edi]")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "hsb_step_found")
    a.raw("43", "inc         ebx")
    a.raw("3B D9", "cmp         ebx,ecx")
    a.jcc_short("jb", "hsb_step_scan")
    a.raw("33 DB", "xor         ebx,ebx")              # not shown: the first one
    a.jmp_short("hsb_step_set")
    a.label("hsb_step_found")
    a.raw("03 5C 24 14", "add         ebx,dword ptr [esp+14h]")    # the step (edx of pushad); hsb_end keeps it inside
    a.label("hsb_step_set")
    a.raw("0F B6 04 3B", "movzx       eax,byte ptr [ebx+edi]")
    a.raw("89 86 AC 01 00 00", "mov         dword ptr [esi+000001ACh],eax")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # ecx = the length of the row now: ebx while the tuning class is locked. Clobbers eax.
    ins(a, "hsb_len:; push ecx")
    t_mov(a, "eax", GP_POINTER)
    ins(a, "call unlock_level; cmp ecx,5; pop ecx; jae hsb_len_out; mov ecx,ebx", "hsb_len_out:; ret")
    # Equal: the class is the last one of the row in the direction of the step (the registers of hsb_step). Clobbers eax, ecx, edi.
    ins(a, f"hsb_end:; call hsb_len; test edx,edx; js hsb_end_first; lea edi,[edi+ecx-1]", f"hsb_end_first:; movzx eax,byte [edi]; cmp eax,[esi+{0x1AC}]; ret")
    # In front of each step (HSB_ENDS): at the end of the row nothing happens, no sound either.
    for site, row, step, out in HSB_ENDS:
        name = "hsb_end_%X" % site
        ins(a, f"{name}:; pushad; call tune_base")
        hsb_args(a, step, row == "champ")
        ins(a, "call hsb_end")
        ins(a, f"popad; je {name}_out")
        a.jmp(site)
        a.label(name + "_out")
        a.jmp(out)
    ends = {site for site, _, _, _ in HSB_ENDS}

    def go(site):                                 # the step, through its check when it has one
        a.jmp("hsb_end_%X" % site if site in ends else site)
    for va, up, down, out, _ in HSB_CLICKS:       # eax = the arrow: 1 left, 2 right
        name = "hsb_click_%X" % va
        ins(a, f"{name}:; dec eax; je {name}_down; dec eax; je {name}_up")
        a.jmp(out)
        a.label(name + "_down")
        go(down)
        a.label(name + "_up")
        go(up)
    for va, item0, item1, out, _ in HSB_SIDES:    # eax = the item
        name = "hsb_side_%X" % va
        view = {0x0041EE85: "hsb_view_left", 0x0041EF3E: "hsb_view_right"}.get(va)      # the row of the two views (driver_list.py)
        ins(a, f"{name}:; test eax,eax; je {name}_0; dec eax; je {name}_1")
        if view:
            ins(a, "dec eax")
            a.jcc_near("je", view)
        a.jmp(out)
        a.label(name + "_0")
        go(item0)
        a.label(name + "_1")
        go(item1)

    hsb_entry(a, "hsb_tt_click_next", 1, False, 0x0041ED55)
    hsb_entry(a, "hsb_tt_click_prev", -1, False, 0x0041ED55)
    hsb_entry(a, "hsb_tt_left", -1, False, 0x0041EF04)
    hsb_entry(a, "hsb_tt_right", 1, False, 0x0041EF7D)
    hsb_entry(a, "hsb_ch_click_next", 1, True, 0x0041F16E)
    hsb_entry(a, "hsb_ch_click_prev", -1, True, 0x0041F16E)
    hsb_entry(a, "hsb_ch_left", -1, True, 0x0041F227)
    hsb_entry(a, "hsb_ch_right", 1, True, 0x0041F2A4,
              (("6A 1A", "push        1Ah"), ("8B CE", "mov         ecx,esi")))

    # The browsers' title row: a class the row may not show (the tuning class while locked, for
    # example after "Alles freigeschaltet" was switched off) becomes 50 cc; then the text id of
    # the class's name. esi = menu. Time trial: eax = the id (classes 6.. the presets' lists);
    # championships: ecx = the id. Keep every other register.
    a.label("hsb_tt_title")
    a.raw("83 BE AC 01 00 00 %02X" % CH_CUSTOM0, "cmp         dword ptr [esi+000001ACh],%s" % _imm(CH_CUSTOM0))
    a.jcc_short("jb", "hsb_tt_title_stock")
    a.raw("83 AE AC 01 00 00 %02X" % CH_CUSTOM0, "sub         dword ptr [esi+000001ACh],%s" % _imm(CH_CUSTOM0))   # a championship list of own settings: its class
    a.label("hsb_tt_title_stock")
    a.raw("83 BE AC 01 00 00 05", "cmp         dword ptr [esi+000001ACh],5")
    a.jcc_short("jne", "hsb_tt_title_class")
    a.raw("C7 86 AC 01 00 00 " + _le(HS_OTHER), "mov         dword ptr [esi+000001ACh],%s" % _imm(HS_OTHER))   # from the championship lists
    a.label("hsb_tt_title_class")
    a.raw("55", "push        ebp")
    a.raw("60", "pushad")
    a.call("tune_base")
    hsb_args(a, 0, False)
    a.call("hsb_step")
    a.raw("61", "popad")
    a.raw("5D", "pop         ebp")
    a.raw("8B 86 AC 01 00 00", "mov         eax,dword ptr [esi+000001ACh]")
    a.raw("83 F8 %02X" % HS_OTHER, "cmp         eax,%s" % _imm(HS_OTHER))
    a.jcc_short("je", "hsb_tt_title_other")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "hsb_tt_title_preset")
    a.raw("05 4C 01 00 00", "add         eax,14Ch")         # the game's: 332 + class
    a.raw("C3", "ret")
    a.label("hsb_tt_title_other")
    a.raw("B8 " + _le(TXT_HS_TUNE_OTHER), "mov         eax,%s" % _imm(TXT_HS_TUNE_OTHER))
    a.raw("C3", "ret")
    a.label("hsb_tt_title_preset")
    a.raw("05 " + _le(TXT_HS_PRESET0 - 6), "add         eax,%s" % _imm(TXT_HS_PRESET0 - 6))
    a.raw("C3", "ret")

    a.label("hsb_ch_title")
    a.raw("83 BE AC 01 00 00 %02X" % HS_OTHER, "cmp         dword ptr [esi+000001ACh],%s" % _imm(HS_OTHER))
    a.jcc_short("jne", "hsb_ch_title_class")
    a.raw("C7 86 AC 01 00 00 05 00 00 00", "mov         dword ptr [esi+000001ACh],5")   # from the time trial lists
    a.label("hsb_ch_title_class")
    a.raw("55", "push        ebp")
    a.raw("60", "pushad")
    a.call("tune_base")
    hsb_args(a, 0, True)
    a.call("hsb_step")
    a.raw("61", "popad")
    a.raw("5D", "pop         ebp")
    a.raw("8B 8E AC 01 00 00", "mov         ecx,dword ptr [esi+000001ACh]")
    a.raw("83 F9 %02X" % CH_CUSTOM0, "cmp         ecx,%s" % _imm(CH_CUSTOM0))
    a.jcc_short("jae", "hsb_ch_title_custom")
    a.raw("81 C1 4C 01 00 00", "add         ecx,14Ch")
    a.raw("C3", "ret")
    a.label("hsb_ch_title_custom")                # the lists of own "Gegner" settings
    a.raw("81 C1 " + _le(TXT_CH_CUSTOM0 - CH_CUSTOM0), "add         ecx,%s" % _imm(TXT_CH_CUSTOM0 - CH_CUSTOM0))
    a.raw("C3", "ret")


def emit_result_class(a):
    """The class line of the championship result pages: the tuning class's preset, own "Gegner"
    settings (res_class, res_class_label)."""
    # In place of the call STR_FORMAT(out, text 393, class name) of the result pages 10h..12h
    # (RES_CLASS_SITES; cdecl, the caller removes the three arguments): the class's name, in the
    # tuning class "Tuning: <preset>" (as the tuning page's "Vorlage" row, tune_row_name:
    # "300 cc (geändert)" with changed values), with own "Gegner" settings
    # (ch_custom; the pages exist only in championships, which have computer karts)
    # "<name>, eigene Gegner" (the tuning class: "Tuning: <preset><br>eigene Gegner", and
    # res_class_label puts the label one line higher); then "<halign right>": the label's x is
    # the right edge - 800 (RES_CLASS_RIGHT).
    # Stack after the pushad and the frame: two buffers of 80h at +0 and +80h, the return address
    # at +120h, out at +124h, the format at +128h, the name at +12Ch. Returns eax as STR_FORMAT.
    F = RES_CLASS_FRAME
    assert F == 0x100
    a.label("res_class")
    a.raw("60", "pushad")
    a.raw("81 EC " + _le(F), "sub         esp,%s" % _imm(F))
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B B4 24 2C 01 00 00", "mov         esi,dword ptr [esp+0000012Ch]")     # the class's name
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "res_class_opp")
    a.raw("8D 94 24 80 00 00 00", "lea         edx,[esp+00000080h]")
    a.call("tune_row_name")
    a.raw("8D 84 24 80 00 00 00", "lea         eax,[esp+00000080h]")             # "Tuning: <preset>" at +0
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.raw("68 " + _le(TXT_RES_TUNE), "push        %s" % _imm(TXT_RES_TUNE))
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("8B F4", "mov         esi,esp")
    a.label("res_class_opp")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("ch_custom")
    a.jcc_short("je", "res_class_align")
    a.raw("56", "push        esi")                                               # "<name>, eigene Gegner" at +80h
    a.raw("B8 " + _le(TXT_RES_CUSTOM), "mov         eax,%s" % _imm(TXT_RES_CUSTOM))
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "res_class_custom")
    a.raw("B8 " + _le(TXT_RES_CUSTOM2), "mov         eax,%s" % _imm(TXT_RES_CUSTOM2))   # the tuning class: two lines
    a.label("res_class_custom")
    a.raw("50", "push        eax")
    a.raw("8D 84 24 88 00 00 00", "lea         eax,[esp+00000088h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8D B4 24 80 00 00 00", "lea         esi,[esp+00000080h]")
    a.label("res_class_align")
    a.raw("8B FC", "mov         edi,esp")                                        # into the buffer esi is not
    a.raw("3B F7", "cmp         esi,edi")
    a.jcc_short("jne", "res_class_align_put")
    a.raw("8D BC 24 80 00 00 00", "lea         edi,[esp+00000080h]")
    a.label("res_class_align_put")
    a.raw("56", "push        esi")
    a.raw("68 " + _le(TXT_RES_CLASS), "push        %s" % _imm(TXT_RES_CLASS))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("57", "push        edi")
    a.raw("FF B4 24 2C 01 00 00", "push        dword ptr [esp+0000012Ch]")      # the format
    a.raw("FF B4 24 2C 01 00 00", "push        dword ptr [esp+0000012Ch]")      # out
    a.call(STR_FORMAT)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("89 84 24 1C 01 00 00", "mov         dword ptr [esp+0000011Ch],eax")  # eax of the pushad
    a.raw("81 C4 " + _le(F), "add         esp,%s" % _imm(F))
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # In place of the class line's AddLabel (ADD_LABEL_XY, thiscall: text, x, y at [esp+4]..):
    # with two lines (the tuning class and own "Gegner" settings, as res_class) RES_CLASS_LINE
    # higher, so the second line stays in the row of the track's name.
    a.label("res_class_label")
    a.raw("50", "push        eax")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", GP_POINTER)
    a.raw("83 78 10 05", "cmp         dword ptr [eax+10h],5")
    a.jcc_short("jne", "res_class_label_done")
    a.call("ch_custom")
    a.jcc_short("je", "res_class_label_done")
    a.raw("83 6C 24 14 %02X" % RES_CLASS_LINE, "sub         dword ptr [esp+14h],%s" % _imm(RES_CLASS_LINE))   # y
    a.label("res_class_label_done")
    a.raw("5D", "pop         ebp")
    a.raw("58", "pop         eax")
    a.jmp(ADD_LABEL_XY)


def emit_music(a):
    """The highscore music: the result pages start it, "Rennen wiederholen" stops it
    (hs_music_on, hs_retry)."""
    # The highscore music (see HS_MUSIC): the result pages start it, and "Rennen wiederholen"
    # (fn 0x421970, return value 3) brings the track's music back while it still plays.
    a.label("hs_music_on")
    a.call(MUSIC_HIGHSCORE)
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", MUSIC_CUR)
    t_mem(a, "89", 0, HS_MUSIC, "mov         dword ptr %s,eax")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    a.label("hs_retry")
    a.raw("C7 44 24 0C 03 00 00 00", "mov         dword ptr [esp+0Ch],3")    # the game's: "restart"
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "eax", MUSIC_CUR)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "hs_retry_done")
    t_mem(a, "3B", 0, HS_MUSIC, "cmp         eax,dword ptr %s")
    a.jcc_near("jne", "hs_retry_done")                     # not the highscore music
    t_store(a, HS_MUSIC, 0)
    a.raw("50", "push        eax")                         # as fn 0x420780: stop it
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(MUSIC_STOP)
    t_store(a, MUSIC_CUR, 0)
    t_lea(a, "eax", STR_TRACK_MUSIC)                          # as the race setup: the track's music
    a.raw("50", "push        eax")
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(MUSIC_LOAD)
    t_mem(a, "89", 0, MUSIC_CUR, "mov         dword ptr %s,eax")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hs_retry_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 0C", "call        dword ptr [edx+0Ch]")  # play
    a.label("hs_retry_done")
    a.raw("61", "popad")
    a.jmp(0x00421A15)                                       # the game's "jmp 004223D2"

    # In fn 0x488FD0 (esi = the music), in place of "mov eax,[esi+40h]; add esp,4" in front of the release of its buffer: the timer off, then
    # wait until its thread has left the music. The lock stays taken, so a refill that just begins leaves at once.
    near(a, f"music_free:; push ebp; push edi; call tune_base; cmp byte [esi+{MUSIC_HAS_TIMER}],0; je music_free_go; push [esi+{MUSIC_TIMER}]")
    t_call_import(a, IMP_TIMEKILLEVENT)
    near(a, "push 0x64")
    t_call_import(a, IMP_TIMEENDPERIOD)
    near(a, f"mov byte [esi+{MUSIC_HAS_TIMER}],0; mov edi,{MUSIC_WAIT}", f"music_free_wait:; push 1; lea eax,[esi+{MUSIC_LOCK}]; push eax")
    t_call_import(a, IMP_EXCHANGE)
    near(a, "test eax,eax; je music_free_go; push 1")
    t_call_import(a, IMP_SLEEP)
    near(a, "dec edi; jne music_free_wait", f"music_free_go:; pop edi; pop ebp; mov eax,[esi+{MUSIC_BUFFER}]; add esp,4; jmp {MUSIC_FREE_SITE + 6:#x}")


def emit_champ_tables(a):
    """The championship tables of the classes 3..5, folded onto unused ids (champ_index_ecx,
    champ_offset_ecx, champ_offset_edx)."""
    # Championship tables are [3 classes][20 championships], index class*20 + id.
    # Class 3 (60..) is folded onto 50..59 (ids 10..19 of the 150 cc row, unused),
    # class 4 (80..) onto 30..39 (100 cc row), class 5 (100..) onto 10..19 (50 cc row).
    FOLD_ECX = ("83 F9 3C", "83 E9 0A", "83 F9 46", "83 E9 28", "83 F9 32", "ecx")
    FOLD_EDX = ("83 FA 3C", "83 EA 0A", "83 FA 46", "83 EA 28", "83 FA 32", "edx")

    # The race's result (0x412D0F, the check "a new highscore?" fn 0x412CF0: eax = class, ecx =
    # championship id; eax is free) and its insert (0x412D9B, fn 0x412D60: ecx = class * 20 + id):
    # with own "Gegner" settings (ch_custom) the id + CH_CUSTOM_ID, the class's list of own settings.
    a.label("champ_index_ecx")
    a.raw("8D 04 80", "lea         eax,[eax+eax*4]")
    a.raw("8D 0C 81", "lea         ecx,[ecx+eax*4]")
    a.call("ch_custom_add")
    champ_fold(a, "champ_index_ecx", *FOLD_ECX)
    a.raw("C3", "ret")

    a.label("champ_offset_ecx")
    a.call("ch_custom_add")
    champ_fold(a, "champ_offset_ecx", *FOLD_ECX)
    a.raw("69 C9 8C 00 00 00", "imul        ecx,ecx,8Ch")
    a.raw("C3", "ret")

    # The browser's rows (0x420DDA, fn 0x420D90: edx = class * 20 + id): classes CH_CUSTOM0.. are
    # the lists of own settings of class - CH_CUSTOM0.
    a.label("champ_offset_edx")
    a.raw("81 FA " + _le(CH_CUSTOM0 * 20), "cmp         edx,%s" % _imm(CH_CUSTOM0 * 20))
    a.jcc_short("jb", "champ_offset_edx_fold")
    a.raw("81 EA " + _le(CH_BROWSER_SUB), "sub         edx,%s" % _imm(CH_BROWSER_SUB))
    a.label("champ_offset_edx_fold")
    champ_fold(a, "champ_offset_edx", *FOLD_EDX)
    a.raw("69 D2 8C 00 00 00", "imul        edx,edx,8Ch")
    a.raw("C3", "ret")

    # ecx = a championship's table index (class * 20 + id) of this race -> + CH_CUSTOM_ID when the
    # race has own "Gegner" settings (ch_custom). Keeps every other register.
    a.label("ch_custom_add")
    a.raw("50", "push        eax")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", GP_POINTER)
    a.call("ch_custom")
    a.jcc_short("je", "ch_custom_add_done")
    a.raw("83 C1 %02X" % CH_CUSTOM_ID, "add         ecx,%s" % _imm(CH_CUSTOM_ID))
    a.label("ch_custom_add_done")
    a.raw("5D", "pop         ebp")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # Do the "Gegner" settings differ from the stock race (issue #41 point 3; model.opp_custom)?
    # eax = GameParameters. Returns "not equal" if they do; keeps every register. Custom: the
    # karts (kart_setting) other than 7 ("Zufall" too), with "Pro Fahrer" off "Tempo" other than "Standard" (a save
    # without STD_MARK has "Standard"), and with it on (opp_perchar; the row "Tempo" is hidden then) a character's
    # "Tempo" other than "Standard" or a character switched off (a save without CHARS_ON_MARK has
    # every one on) or a size ("Größe" of a character or "Du", #41 point 4) other than 100 % (a save
    # without CHARS_SIZE_MARK has 100 % everywhere). "Startplatz" and "Verbessert" count as stock.
    # A further setting adds its condition here, as a jump to ch_custom_yes. ch_opp_stock is the
    # same check without the karts (Hundert gegen 49, #41 point 6; it returns "equal" when stock).
    # Since #43 the settings of "Items" count too (both checks): a respawn time other than 3 s or
    # special items make a race one of own settings, and so does a changed reset (reset_custom).
    # A row that the page hides has no effect in the race, so it does not count here either (user 2026-12-23): each
    # condition asks what opp_hidden asks for its row.
    a.label("ch_custom")
    a.raw("51", "push        ecx")
    a.call("kart_setting")
    a.raw("83 F9 %02X" % KARTS_STOCK, "cmp         ecx,%s" % _imm(KARTS_STOCK))
    a.jcc_near("jne", "ch_custom_yes")
    a.jmp_short("ch_custom_tempo")
    a.label("ch_opp_stock")
    a.raw("51", "push        ecx")
    a.label("ch_custom_tempo")
    # "Items" (#43): a respawn time or a chance of special items other than the game's (a save
    # without ITEMS_MARK has the game's, and so has one whose walkthrough is not there yet)
    t_tour(a, TOUR_ITEMS)
    a.jcc_short("jb", "ch_custom_items_std")
    a.raw("81 B8 %s %s" % (_le(ITEMS_MARK), _le(ITEMS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS_MARK, _imm(ITEMS_MAGIC)))
    a.jcc_short("jne", "ch_custom_items_std")
    a.raw("83 B8 %s %02X" % (_le(ITEM_RESPAWN_VALUE), RESPAWN_STD),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEM_RESPAWN_VALUE, _imm(RESPAWN_STD)))
    a.jcc_near("jne", "ch_custom_yes")
    a.call("items_peritem")                       # "Pro Item" (#43 point 3): a cell of the grid
    a.jcc_short("jne", "ch_custom_special")       # other than "Standard"'s
    a.call("items_custom")
    a.jcc_near("jne", "ch_custom_yes")
    a.jmp_short("ch_custom_items_std")
    a.label("ch_custom_special")
    a.raw("83 B8 %s 00" % _le(ITEM_SPECIAL_VALUE), "cmp         dword ptr [eax+%08Xh],0" % ITEM_SPECIAL_VALUE)
    a.jcc_near("jne", "ch_custom_yes")
    ins(a, "call items_all_custom; jne. ch_custom_yes")          # "Größe", "Treffer", "Dauer"
    a.label("ch_custom_items_std")
    a.call("reset_custom")                        # the resets (1.14)
    a.jcc_near("jne", "ch_custom_yes")
    a.call("opp_perchar")
    a.jcc_short("je", "ch_custom_perchar")
    ins(a, f"call size_all; cmp ecx,{SIZE_STD}; jne. ch_custom_yes")      # "Größe" of "Gegner"
    t_tour(a, TOUR_OPP)
    a.jcc_near("jb", "ch_custom_no")
    a.raw("81 B8 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_near("jne", "ch_custom_no")
    a.raw("83 B8 %s %02X" % (_le(OPP_VALUE), OPP_STANDARD & 0xFF),
          "cmp         dword ptr [eax+%08Xh],%s" % (OPP_VALUE, _imm(OPP_STANDARD)))
    a.jcc_near("jne", "ch_custom_yes")
    a.jmp("ch_custom_no")
    a.label("ch_custom_perchar")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("ch_custom_char")
    a.raw("83 BC 88 %s %02X" % (_le(CHAR_TEMPO_VALUES), OPP_STANDARD & 0xFF),
          "cmp         dword ptr [eax+ecx*4+%08Xh],%s" % (CHAR_TEMPO_VALUES, _imm(OPP_STANDARD)))
    a.jcc_near("jne", "ch_custom_yes")
    a.raw("81 B8 %s %s" % (_le(CHARS_ON_MARK), _le(CHARS_ON_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_ON_MARK, _imm(CHARS_ON_MAGIC)))
    a.jcc_short("jne", "ch_custom_next")
    a.raw("83 BC 88 %s 00" % _le(CHAR_ON_VALUES), "cmp         dword ptr [eax+ecx*4+%08Xh],0" % CHAR_ON_VALUES)
    a.jcc_near("je", "ch_custom_yes")
    a.label("ch_custom_next")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS, "cmp         ecx,%s" % _imm(CHARS))
    a.jcc_short("jb", "ch_custom_char")
    a.raw("81 B8 %s %s" % (_le(CHARS_SIZE_MARK), _le(CHARS_SIZE_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_SIZE_MARK, _imm(CHARS_SIZE_MAGIC)))
    a.jcc_short("jne", "ch_custom_no")
    a.raw("33 C9", "xor         ecx,ecx")                # the seven sizes and "Du"
    assert SIZE_DU_VALUE == CHAR_SIZE_VALUES + 4 * CHARS
    a.label("ch_custom_size")
    a.raw("83 BC 88 %s %02X" % (_le(CHAR_SIZE_VALUES), SIZE_STD),
          "cmp         dword ptr [eax+ecx*4+%08Xh],%s" % (CHAR_SIZE_VALUES, _imm(SIZE_STD)))
    a.jcc_near("jne", "ch_custom_yes")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % (CHARS + 1), "cmp         ecx,%s" % _imm(CHARS + 1))
    a.jcc_short("jb", "ch_custom_size")
    a.label("ch_custom_no")
    a.raw("33 C9", "xor         ecx,ecx")                # "equal": stock
    a.jmp_short("ch_custom_done")
    a.label("ch_custom_yes")
    a.raw("83 C9 01", "or          ecx,1")               # "not equal": custom
    a.label("ch_custom_done")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")
