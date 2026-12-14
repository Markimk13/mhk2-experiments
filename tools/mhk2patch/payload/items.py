"""The page "Items" (issue #43): its texts, the settings in the race (items_on), the respawn time of
the item boxes, the special items (the draw, the element's factor and owner, its readers) and the gold tile
behind the HUD's item icon while the player holds a special item.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *

F_SPECIAL = struct.unpack("<I", struct.pack("<f", SPECIAL_K))[0]
F_ONE = struct.unpack("<I", struct.pack("<f", 1.0))[0]
REGS = {"eax": 0, "ecx": 1, "edx": 2, "ebx": 3, "esi": 6, "edi": 7}


def _f32(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def km_byte_cmp0(a, reg, label):                # cmp byte ptr [ebp+reg+disp(label)],0
    disp = tdisp(a, label)
    a.raw("80 BC %02X %s 00" % (REGS[reg] << 3 | 5, _le(disp)),
          "cmp         byte ptr [ebp+%s+%08Xh],0" % (reg, disp))


def special_cmp(a, reg, off):                   # cmp dword ptr [reg+off],SPECIAL_K: is the element special?
    if off < 0x80:
        a.raw("81 %02X %02X %s" % (0x78 | REGS[reg], off, _le(F_SPECIAL)),
              "cmp         dword ptr [%s+%s],%s" % (reg, _imm(off), _imm(F_SPECIAL)))
    else:
        a.raw("81 %02X %s %s" % (0xB8 | REGS[reg], _le(off), _le(F_SPECIAL)),
              "cmp         dword ptr [%s+%08Xh],%s" % (reg, off, _imm(F_SPECIAL)))



def owner_cmp(a, reg, car, off):                 # cmp car,dword ptr [reg+off]: did car fire the element?
    assert off < 0x80 and reg not in ("esp", "ebp")
    a.raw("3B %02X %02X" % (0x40 | REGS[car] << 3 | REGS[reg], off),
          "cmp         %s,dword ptr [%s+%s]" % (car, reg, _imm(off)))


def emit_items_texts(a):
    """The texts of "Items": a time in tenths of a second (items_secs), the championship page's line
    under the button (items_line)."""
    # eax = a time in tenths of a second, edx = buffer (20h bytes), ebp = tune_T: "3 s" or "2,5 s".
    # Clobbers eax, ecx, edx.
    a.label("items_secs")
    a.raw("53", "push        ebx")
    a.raw("8B DA", "mov         ebx,edx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 0A 00 00 00", "mov         ecx,0Ah")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "items_secs_whole")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ITEMS_SECS + 1), "push        %s" % _imm(TXT_ITEMS_SECS + 1))
    a.raw("53", "push        ebx")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")
    a.label("items_secs_whole")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ITEMS_SECS), "push        %s" % _imm(TXT_ITEMS_SECS))
    a.raw("53", "push        ebx")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The line under the button "Items": "Neue Box: 3 s, Spezial: 0 %". edx = buffer (80h bytes),
    # ebp = tune_T (tune_defaults has run). Clobbers eax, ecx, edx.
    a.label("items_line")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("8B F2", "mov         esi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B 83 " + _le(ITEM_RESPAWN_VALUE), "mov         eax,dword ptr [ebx+%08Xh]" % ITEM_RESPAWN_VALUE)
    a.raw("8B D4", "mov         edx,esp")
    a.call("items_secs")
    a.raw("FF B3 " + _le(ITEM_SPECIAL_VALUE), "push        dword ptr [ebx+%08Xh]" % ITEM_SPECIAL_VALUE)
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ITEMS_LINE), "push        %s" % _imm(TXT_ITEMS_LINE))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 30", "add         esp,30h")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_items_race(a):
    """The settings of "Items" in the race: items_on at the race start, the draw (item_got), the
    use (item_act), the element's factor (spec_mark), the boxes' respawn time (box_respawn)."""
    # At kart 0 of the race start (kart_char), ebp = tune_T: no kart holds a special item; the
    # respawn time is the game's (GameSettings +24h) and no item is special, unless the race is a
    # championship (GP+1Ch 1 or 3, as kart_size_on) and the save has the values of "Items".
    # Keeps every register.
    a.label("items_on")
    a.raw("60", "pushad")
    names = [name for name, _ in KART_MEM]
    assert names.index("km_spact") == names.index("km_spec") + 1 and KM_SIZE["km_spec"] % 4 == 0
    t_lea(a, "edi", "km_spec")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le(2 * KM_SIZE["km_spec"] // 4), "mov         ecx,%s" % _imm(2 * KM_SIZE["km_spec"] // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    t_store(a, "km_special", 0)
    a.call(GS_GET)
    a.raw("8B 48 24", "mov         ecx,dword ptr [eax+24h]")
    t_mem(a, "89", 1, "km_respawn", "mov         dword ptr %s,ecx")
    t_mov(a, "eax", GP_POINTER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "items_on_done")
    a.raw("83 78 1C 01", "cmp         dword ptr [eax+1Ch],1")
    a.jcc_short("je", "items_on_champ")
    a.raw("83 78 1C 03", "cmp         dword ptr [eax+1Ch],3")
    a.jcc_short("jne", "items_on_done")                   # no championship: the game's items
    a.label("items_on_champ")
    a.raw("81 B8 %s %s" % (_le(ITEMS_MARK), _le(ITEMS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS_MARK, _imm(ITEMS_MAGIC)))
    a.jcc_short("jne", "items_on_done")
    a.raw("DB 80 " + _le(ITEM_RESPAWN_VALUE), "fild        dword ptr [eax+%08Xh]" % ITEM_RESPAWN_VALUE)
    a.raw("6A 0A", "push        0Ah")
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")
    a.raw("59", "pop         ecx")
    t_mem(a, "D9", 3, "km_respawn", "fstp        dword ptr %s")
    a.raw("8B 88 " + _le(ITEM_SPECIAL_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % ITEM_SPECIAL_VALUE)
    t_mem(a, "89", 1, "km_special", "mov         dword ptr %s,ecx")
    a.label("items_on_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The respawn time of a box a kart took (box_take, in place of GameSettings +24h; eax =
    # GameSettings): ecx = km_respawn, or the game's time before the first race start. Keeps the
    # other registers.
    a.label("box_respawn")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "ecx", "km_respawn")
    a.raw("5D", "pop         ebp")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "box_respawn_done")
    a.raw("8B 48 24", "mov         ecx,dword ptr [eax+24h]")
    a.label("box_respawn_done")
    a.raw("C3", "ret")

    # A kart drew an item (ITEM_DRAW_STORE, in place of mov [ecx+270h],eax; ecx = the car, eax =
    # the item): the item, then is it special? rand(100) < km_special into km_spec of the kart
    # (no rand at 0 % and 100 %, so the game's draws stay as they were at 0 %). Keeps every register.
    a.label("item_got")
    a.raw("89 81 70 02 00 00", "mov         dword ptr [ecx+00000270h],eax")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B B1 " + _le(CAR_KART), "mov         esi,dword ptr [ecx+%08Xh]" % CAR_KART)
    a.raw("83 FE %02X" % KARTS_MAX, "cmp         esi,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "item_got_done")
    a.raw("33 DB", "xor         ebx,ebx")
    t_mov(a, "eax", "km_special")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "item_got_set")
    a.raw("43", "inc         ebx")
    a.raw("83 F8 64", "cmp         eax,64h")
    a.jcc_short("jge", "item_got_set")
    a.raw("6A 64", "push        64h")
    a.call(RAND_MOD)
    a.raw("83 C4 04", "add         esp,4")
    a.raw("33 DB", "xor         ebx,ebx")
    t_mem(a, "3B", 0, "km_special", "cmp         eax,dword ptr %s")
    a.jcc_short("jge", "item_got_set")
    a.raw("43", "inc         ebx")
    a.label("item_got_set")
    disp = tdisp(a, "km_spec")
    a.raw("88 9C 35 " + _le(disp), "mov         byte ptr [ebp+esi+%08Xh],bl" % disp)
    a.label("item_got_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # ActivatePowerUp (ITEM_ACTIVATE, ecx = the car, [esp+4] = its held item): the game's first
    # instructions, then the held item's special flag moves to km_spact (the item in use) and the
    # kart holds no special item any more.
    a.label("item_act")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F1", "mov         esi,ecx")
    a.call(ITEM_ACTIVATE_CALL)
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B 96 " + _le(CAR_KART), "mov         edx,dword ptr [esi+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "item_act_done")
    disp = tdisp(a, "km_spec")
    a.raw("0F B6 84 15 " + _le(disp), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % disp)
    a.raw("C6 84 15 %s 00" % _le(disp), "mov         byte ptr [ebp+edx+%08Xh],0" % disp)
    disp = tdisp(a, "km_spact")
    a.raw("88 84 15 " + _le(disp), "mov         byte ptr [ebp+edx+%08Xh],al" % disp)
    a.label("item_act_done")
    a.raw("61", "popad")
    a.jmp(ITEM_ACTIVATE_BACK)

    # pu_create: a new element (edi) of kind ebx that car esi made, ebp = tune_T: its factor at its
    # old size (ITEM_FACTOR) is SPECIAL_K when the car's item in use is special, else 1.0, and
    # behind it the car. A special Fakebox, X-Feld or Glibberkugel gets its model's scale x
    # SPECIAL_K (ITEM_MODEL). Keeps every register.
    a.label("spec_mark")
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.raw("B8 " + _le(F_ONE), "mov         eax,%s" % _imm(F_ONE))
    a.raw("8B 96 " + _le(CAR_KART), "mov         edx,dword ptr [esi+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "spec_mark_set")
    km_byte_cmp0(a, "edx", "km_spact")
    a.jcc_short("je", "spec_mark_set")
    a.raw("B8 " + _le(F_SPECIAL), "mov         eax,%s" % _imm(F_SPECIAL))
    a.label("spec_mark_set")
    for kind, off in sorted(ITEM_FACTOR.items()):
        a.raw("83 FB %02X" % kind, "cmp         ebx,%s" % _imm(kind))
        a.jcc_short("jne", "spec_mark_not%d" % kind)
        a.raw("89 87 " + _le(off), "mov         dword ptr [edi+%08Xh],eax" % off)
        a.raw("89 B7 " + _le(off + ITEM_OWNER), "mov         dword ptr [edi+%08Xh],esi" % (off + ITEM_OWNER))
        if kind in ITEM_MODEL:                              # a special one looks bigger
            a.raw("3D " + _le(F_SPECIAL), "cmp         eax,%s" % _imm(F_SPECIAL))
            a.jcc_short("jne", "spec_mark_not%d" % kind)
            a.raw("8B 57 %02X" % ITEM_MODEL[kind], "mov         edx,dword ptr [edi+%s]" % _imm(ITEM_MODEL[kind]))
            a.raw("85 D2", "test        edx,edx")
            a.jcc_short("je", "spec_mark_not%d" % kind)
            for i in range(3):
                d = MODEL_SCALE + 4 * i
                a.raw("D9 42 %02X" % d, "fld         dword ptr [edx+%s]" % _imm(d))
                t_mem(a, "D8", 1, "spec_k", "fmul        dword ptr %s")
                a.raw("D9 5A %02X" % d, "fstp        dword ptr [edx+%s]" % _imm(d))
        a.label("spec_mark_not%d" % kind)
    a.raw("5A", "pop         edx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")


def emit_items_special(a):
    """The readers of a special item: GameSettings x SPECIAL_K (spec_gs_car, spec_gs_rocket,
    spec_gs_hole) and the hit reach (spec_len1, 4, 5, 6)."""
    # In place of a call of GameSettings (SPEC_GS_CALLS): returns eax = GameSettings, or, for a
    # special item, km_gs3: a copy of its block [PowerUpInfo] x SPECIAL_K (the same offsets). The
    # item is special when the car esi's item in use is (km_spact; Blaulicht, Schutzschild,
    # Turbodose), or when the element esi has the factor SPECIAL_K (rocket, Wurfloch). Keeps every
    # other register (the game's call: GS_GET's own).
    a.label("spec_gs_car")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("52", "push        edx")
    a.raw("8B 96 " + _le(CAR_KART), "mov         edx,dword ptr [esi+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "spec_gs_car_no")
    km_byte_cmp0(a, "edx", "km_spact")
    a.jcc_short("je", "spec_gs_car_no")
    a.raw("5A", "pop         edx")
    a.jmp_short("spec_gs_yes")
    a.label("spec_gs_car_no")
    a.raw("5A", "pop         edx")
    a.raw("5D", "pop         ebp")
    a.jmp(GS_GET)
    for label, off in (("spec_gs_rocket", ITEM_FACTOR[PU_MISSILE]), ("spec_gs_hole", ITEM_FACTOR[PU_HOLE])):
        a.label(label)
        special_cmp(a, "esi", off)
        a.jcc_near("jne", GS_GET)
        a.raw("55", "push        ebp")
        a.call("tune_base")
        if label == "spec_gs_rocket":
            a.jmp_short("spec_gs_yes")
    a.label("spec_gs_yes")                        # ebp = tune_T, the caller's ebp on the stack
    a.call(GS_GET)
    a.raw("51", "push        ecx")
    a.raw("B9 " + _le(GS_ITEMS_FIRST), "mov         ecx,%s" % _imm(GS_ITEMS_FIRST))
    a.label("spec_gs_copy")
    a.raw("D9 04 08", "fld         dword ptr [eax+ecx]")
    t_mem(a, "D8", 1, "spec_k", "fmul        dword ptr %s")
    disp = tdisp(a, "km_gs3")
    a.raw("D9 9C 0D " + _le(disp), "fstp        dword ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("83 C1 04", "add         ecx,4")
    a.raw("83 F9 %02X" % GS_ITEMS_END, "cmp         ecx,%s" % _imm(GS_ITEMS_END))
    a.jcc_short("jb", "spec_gs_copy")
    a.raw("59", "pop         ecx")
    t_lea(a, "eax", "km_gs3")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # The hit reach of an item with a "Größe" (in place of item_len_* at KITEM_LEN_SITES): the
    # length that the kart's size gives, minus the item's part of the reach x (SPECIAL_K - 1) for a
    # special element (the reach x SPECIAL_K). Keeps every register but eax, as item_len_*.
    sites = {va: label for va, label, _ in KITEM_LEN_SITES}
    for kind, (reg, car, reach) in sorted(SPEC_LEN.items()):
        a.label("spec_len%d" % kind)
        a.call(sites[SPEC_LEN_SITES[kind]])
        special_cmp(a, reg, ITEM_FACTOR[kind])
        a.jcc_short("jne", "spec_len%d_done" % kind)
        owner_cmp(a, reg, car, ITEM_FACTOR[kind] + ITEM_OWNER)
        a.jcc_short("je", "spec_len%d_done" % kind)
        a.raw("68 " + _le(_f32(reach * (SPECIAL_K - 1))), "push        %s" % _imm(_f32(reach * (SPECIAL_K - 1))))
        a.raw("D8 24 24", "fsub        dword ptr [esp]")
        a.raw("8D 64 24 04", "lea         esp,[esp+4]")
        a.label("spec_len%d_done" % kind)
        a.raw("C3", "ret")


def emit_items_glow(a):
    """The gold tile behind the HUD's item icon while the player holds a special item (glow_icon)."""
    # In place of the call of the sprite draw for the item icon (HUD_ICON_CALL; esi = the Hud;
    # [esp+4] the raster, [esp+8] the screen rectangle x y w h, [esp+0Ch] the UV rectangle,
    # [esp+10h] the colour R G B A flag): while the Hud's player holds a special item (km_spec of
    # its car) and the icon shows that item (the roulette has stopped), first a gold tile (the
    # white middle of trackline.png, GLOW_UV) as large as the icon grown by GLOW_GROW of its size
    # on each side, its alpha pulsing with the race clock; then the icon as the game draws it.
    a.label("glow_icon")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B 46 %02X" % HUD_PLAYER, "mov         eax,dword ptr [esi+%s]" % _imm(HUD_PLAYER))
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "glow_icon_done")
    a.raw("8B 51 14", "mov         edx,dword ptr [ecx+14h]")
    a.raw("2B 51 10", "sub         edx,dword ptr [ecx+10h]")
    a.raw("C1 FA 02", "sar         edx,2")
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_near("jae", "glow_icon_done")
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("8B 0C 81", "mov         ecx,dword ptr [ecx+eax*4]")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "glow_icon_done")
    a.raw("8B 54 86 %02X" % HUD_SHOWN, "mov         edx,dword ptr [esi+eax*4+%s]" % _imm(HUD_SHOWN))
    a.raw("3B 91 70 02 00 00", "cmp         edx,dword ptr [ecx+00000270h]")
    a.jcc_near("jne", "glow_icon_done")           # the roulette still runs
    a.raw("8B 91 " + _le(CAR_KART), "mov         edx,dword ptr [ecx+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_near("jae", "glow_icon_done")
    km_byte_cmp0(a, "edx", "km_spec")
    a.jcc_near("je", "glow_icon_done")
    a.raw("8B BE " + _le(HUD_LINE_TEX), "mov         edi,dword ptr [esi+%08Xh]" % HUD_LINE_TEX)
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "glow_icon_done")
    a.raw("8B 7F %02X" % TEX_RASTER, "mov         edi,dword ptr [edi+%s]" % _imm(TEX_RASTER))
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "glow_icon_done")
    a.raw("83 EC 10", "sub         esp,10h")       # the grown rectangle at [esp]; the arguments from [esp+34h]
    a.raw("8B 44 24 38", "mov         eax,dword ptr [esp+38h]")
    for x, w in ((0, 8), (4, 0x0C)):              # x, w and y, h
        a.raw("D9 40 %02X" % w, "fld         dword ptr [eax+%s]" % _imm(w))
        t_mem(a, "D8", 1, "glow_k", "fmul        dword ptr %s")      # d
        a.raw("D9 40 %02X" % x if x else "D9 00", "fld         dword ptr [eax%s]" % ("+%s" % _imm(x) if x else ""))
        a.raw("D8 E1", "fsub        st,st(1)")
        a.raw("D9 5C 24 %02X" % x if x else "D9 1C 24", "fstp        dword ptr [esp%s]" % ("+%s" % _imm(x) if x else ""))
        a.raw("D9 40 %02X" % w, "fld         dword ptr [eax+%s]" % _imm(w))
        a.raw("D8 C1", "fadd        st,st(1)")
        a.raw("D8 C1", "fadd        st,st(1)")
        a.raw("D9 5C 24 %02X" % w, "fstp        dword ptr [esp+%s]" % _imm(w))
        a.raw("DD D8", "fstp        st(0)")
    a.raw("FF 74 24 50", "push        dword ptr [esp+50h]")        # the colour's flag
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")             # the race clock
    t_mem(a, "D8", 1, "glow_w", "fmul        dword ptr %s")
    a.raw("D9 FE", "fsin")
    t_mem(a, "D8", 1, "glow_pulse", "fmul        dword ptr %s")
    t_mem(a, "D8", 0, "glow_alpha", "fadd        dword ptr %s")
    a.raw("51", "push        ecx")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")                  # A
    for v in reversed(GLOW_RGB):                                     # B, G, R
        a.raw("68 " + _le(_f32(v)), "push        %s" % _imm(_f32(v)))
    t_lea(a, "eax", "glow_uv")
    a.raw("50", "push        eax")                              # the UV rectangle
    a.raw("8D 44 24 18", "lea         eax,[esp+18h]")              # the grown rectangle
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")                              # the raster of trackline.png
    a.call(SPRITE_DRAW)
    a.raw("83 C4 30", "add         esp,30h")
    a.label("glow_icon_done")
    a.raw("61", "popad")
    a.jmp(SPRITE_DRAW)
