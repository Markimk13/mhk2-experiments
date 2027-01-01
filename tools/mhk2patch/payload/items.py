"""The page "Items" (issue #43): its texts, the settings in the race (items_on), the respawn time of
the item boxes, the variants of the items in the race (the draw, the element's variant and owner, its readers) and the
mark of the held item's variant in the HUD. Where a comment says "special" it means every variant but the first
(until 1.14 there was only the special item). The variants' values: variants.py.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .karts import km_op
from .ops import at, ins

F_ONE = struct.unpack("<I", struct.pack("<f", 1.0))[0]
REGS = {"eax": 0, "ecx": 1, "edx": 2, "ebx": 3, "esi": 6, "edi": 7}


def _f32(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def elem_var(a, reg, off):                      # eax = the variant of the element reg, with its flags against 0
    ins(a, f"mov eax,[{reg}+{off}]; call var_clamp")


def owner_cmp(a, reg, car, off):                 # cmp car,dword ptr [reg+off]: did car fire the element?
    assert off < 0x80 and reg not in ("esp", "ebp")
    a.raw("3B %02X %02X" % (0x40 | REGS[car] << 3 | REGS[reg], off),
          "cmp         %s,dword ptr [%s+%s]" % (car, reg, _imm(off)))


def emit_items_texts(a):
    """The texts of "Items": a time in tenths of a second (items_secs)."""
    # eax = a time in tenths of a second, edx = buffer (20h bytes), ebp = tune_T: "3 s" or "2.5 s".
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


def emit_items_race(a):
    """The settings of "Items" in the race: items_on at the race start, the draw (item_got), the
    use (item_act), the element's factor (spec_mark), the boxes' respawn time (box_respawn)."""
    # At kart 0 of the race start (kart_char), ebp = tune_T: no kart holds a variant; the
    # respawn time is the game's (GameSettings +24h) and no item is special, unless the race is a
    # championship (GP+1Ch 1 or 3, as kart_size_on) and the save has the values of "Items".
    # Keeps every register.
    a.label("items_on")
    a.raw("60", "pushad")
    names = [name for name, _ in KART_MEM]
    assert names.index("km_spact") == names.index("km_spec") + 1 and KM_SIZE["km_spec"] % 4 == 0
    assert names.index("km_hitv") == names.index("km_vact") + 1 and (KM_SIZE["km_vact"] + KM_SIZE["km_hitv"]) % 4 == 0
    t_lea(a, "edi", "km_spec")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le(2 * KM_SIZE["km_spec"] // 4), "mov         ecx,%s" % _imm(2 * KM_SIZE["km_spec"] // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    t_store(a, "km_special", 0)
    t_store(a, "km_peritem", 0)
    t_store(a, "km_varstd", 1)
    t_store(a, "km_tseen", 0)                             # the walkthrough: the main menu may show its next page
    t_lea(a, "edi", "km_vact")
    a.raw("B9 " + _le((KM_SIZE["km_vact"] + KM_SIZE["km_hitv"]) // 4), "mov         ecx,%s" % _imm((KM_SIZE["km_vact"] + KM_SIZE["km_hitv"]) // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    assert names.index("km_fkey") == names.index("km_more") + 1 and KM_SIZE["km_more"] % 4 == 0
    ins(a, f"lea edi,[ebp+{at(a, 'km_more')}]; mov ecx,{2 * KM_SIZE['km_more'] // 4}; rep stosd")
    t_lea(a, "edi", "km_backt")
    a.raw("B9 " + _le(KARTS_MAX), "mov         ecx,%s" % _imm(KARTS_MAX))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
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
    t_tour(a, TOUR_ITEMS)
    a.jcc_short("jb", "items_on_done")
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
    t_store(a, "km_varstd", 2)                            # ("Größe", "Treffer", "Dauer")
    a.call("items_peritem")                               # "Pro Item" (#43 point 3)
    a.jcc_short("jne", "items_on_done")
    t_store(a, "km_peritem", 1)
    t_store(a, "km_varstd", 0)
    a.label("items_on_done")
    a.call("reset_on")
    a.call("laps_on")                                     # the laps (payload/laps.py)
    a.call("vars_race")                                   # the variants (payload/variants.py)
    a.call("items_fx")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Is "Pro Item" on? eax = GameParameters. Returns "equal" if it is (a save without the marker
    # of point 3 has it off). Keeps every register.
    a.label("items_peritem")
    a.raw("81 B8 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS3_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS3_MAGIC)))
    a.jcc_short("jne", "items_peritem_done")
    t_tour(a, TOUR_PERITEM)
    a.jcc_short("jb", "items_peritem_locked")
    a.raw("83 B8 %s 01" % _le(ITEM_PERITEM_VALUE), "cmp         dword ptr [eax+%08Xh],1" % ITEM_PERITEM_VALUE)
    a.label("items_peritem_done")
    a.raw("C3", "ret")
    a.label("items_peritem_locked")
    a.raw("85 E4", "test        esp,esp")                 # "not equal"
    a.raw("C3", "ret")

    # The strength in % that the row ITEMS_ALL_ROWS[ecx] gives its items (model.items_all): eax = GameParameters -> ecx; 100
    # while "Pro Item" is on or the walkthrough has the rows closed, without their marker and for a value outside ITEMS_ALL_ROW.
    # Keeps the other registers.
    ins(a, f"items_all:; push edx; mov edx,ecx; mov ecx,{ITEMS_ALL_ROW[3]}; call items_peritem; je items_all_out; push {TOUR_EVERYTHING}; call tour_open; jb items_all_out",
        f"cmp [eax+{ITEMS_ALL_MARK}],{ITEMS_ALL_MAGIC}; jne items_all_out; mov edx,[eax+edx*4+{ITEMS_ALL_VALUES}]; cmp edx,{ITEMS_ALL_ROW[1]}; ja items_all_out; mov ecx,edx",
        "items_all_out:; pop edx; ret")
    # Is one of them not 100 %? eax = GameParameters. Returns "not equal" if so. Keeps every register.
    ins(a, f"items_all_custom:; push ecx; push edx; mov edx,{len(ITEMS_ALL_ROWS) - 1}",
        f"items_all_next:; mov ecx,edx; call items_all; cmp ecx,{ITEMS_ALL_ROW[3]}; jne items_all_done; dec edx; jns items_all_next; cmp eax,eax",
        "items_all_done:; pop edx; pop ecx; ret")

    # Do the grid's cells differ from "Standard" (each its row's default in tune_rows), or are there variants of
    # the player's own (vars_custom)? The cell "Spezial" of an item with own variants does not count: the variants stand in
    # for it, and the grid does not show it (opp_hidden).
    # eax = GameParameters. Returns "not equal" if one does (model.opp_custom). Keeps every register.
    a.label("items_custom")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("items_custom_next")
    d = cell_std(a)
    a.raw("0F BF 94 CD " + _le(d), "movsx       edx,word ptr [ebp+ecx*8+%08Xh]" % d)
    a.raw("39 94 88 " + _le(ITEM_CELL_VALUES), "cmp         dword ptr [eax+ecx*4+%08Xh],edx" % ITEM_CELL_VALUES)
    a.jcc_short("jne", "items_custom_cell")
    a.label("items_custom_same")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % len(ITEM_CELLS), "cmp         ecx,%s" % _imm(len(ITEM_CELLS)))
    a.jcc_short("jb", "items_custom_next")
    a.call("vars_custom")
    ins(a, "jmp items_custom_done", f"items_custom_cell:; lea edx,[ecx-{ITEMS_N}]; cmp edx,{ITEMS_N}; jae items_custom_yes",
        f"imul edx,edx,{VAR_ITEM}; movzx edx,byte [eax+edx+{var_block(0)}]; and edx,{VAR_COUNT_MASK}; je items_custom_yes",
        "call vars_on; je items_custom_same", "items_custom_yes:; test esp,esp")
    a.label("items_custom_done")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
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
    # the item): the item, then its variant into km_spec of the kart (model.var_draw): rand(sum of the
    # shares) against those of variants 1.. in turn, the rest is "Normal" (no rand when these are 0 or one has the whole sum, so
    # the game's draws stay as they were at 0). Keeps every register.
    # With "Pro Item" (km_peritem) and own shares (their sum > 0) the item is drawn anew:
    # rand(sum) over the shares of items 0..7 (model.item_draw; the game's draw by place is
    # replaced).
    a.label("item_got")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("83 BD %s 00" % _le(tdisp(a, "km_peritem")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp(a, "km_peritem"))
    a.jcc_short("je", "item_got_store")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("56", "push        esi")
    t_mov(a, "edx", GP_POINTER)
    a.raw("33 F6", "xor         esi,esi")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("item_got_sum")
    a.raw("03 B4 8A " + _le(ITEM_CELL_VALUES), "add         esi,dword ptr [edx+ecx*4+%08Xh]" % ITEM_CELL_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % ITEMS_N, "cmp         ecx,%s" % _imm(ITEMS_N))
    a.jcc_short("jb", "item_got_sum")
    a.raw("85 F6", "test        esi,esi")
    a.jcc_short("je", "item_got_place")                   # all shares 0: the game's draw by place
    a.raw("56", "push        esi")
    a.call(RAND_MOD)
    a.raw("83 C4 04", "add         esp,4")
    t_mov(a, "edx", GP_POINTER)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("item_got_pick")
    a.raw("2B 84 8A " + _le(ITEM_CELL_VALUES), "sub         eax,dword ptr [edx+ecx*4+%08Xh]" % ITEM_CELL_VALUES)
    a.jcc_short("jl", "item_got_picked")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % (ITEMS_N - 1), "cmp         ecx,%s" % _imm(ITEMS_N - 1))
    a.jcc_short("jb", "item_got_pick")
    a.label("item_got_picked")
    a.raw("8B C1", "mov         eax,ecx")
    a.label("item_got_place")
    a.raw("5E", "pop         esi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.label("item_got_store")
    a.call("trap_item")                                               # a challenge of two with traps: only these
    a.raw("5D", "pop         ebp")
    a.raw("89 81 70 02 00 00", "mov         dword ptr [ecx+00000270h],eax")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B B1 " + _le(CAR_KART), "mov         esi,dword ptr [ecx+%08Xh]" % CAR_KART)
    a.raw("83 FE %02X" % KARTS_MAX, "cmp         esi,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "item_got_done")
    # esi = the kart, edi = the item's variants (km_var), ebx = the result
    ins(a, f"mov edi,eax; shl edi,7; lea edi,[ebp+edi+{at(a, 'km_var')}]; xor eax,eax; mov ebx,1; mov edx,edi",
        f"item_got_scan:; cmp ebx,[edi]; jae item_got_scanned; add edx,{VAR_V}; add eax,[edx+4]; inc ebx; jmp item_got_scan",
        "item_got_scanned:; xor ebx,ebx; test eax,eax; jle item_got_set; add eax,[edi+4]; mov edx,edi",
        f"item_got_all:; inc ebx; cmp ebx,[edi]; jae item_got_rand; add edx,{VAR_V}; cmp [edx+4],eax; je item_got_set; jmp item_got_all",
        "item_got_rand:; push eax")
    a.call(RAND_MOD)
    ins(a, "add esp,4; mov edx,edi; mov ebx,1",
        f"item_got_var:; cmp ebx,[edi]; jae item_got_normal; add edx,{VAR_V}; sub eax,[edx+4]; jl item_got_set; inc ebx; jmp item_got_var",
        "item_got_normal:; xor ebx,ebx")
    a.label("item_got_set")
    disp = tdisp(a, "km_spec")
    a.raw("88 9C 35 " + _le(disp), "mov         byte ptr [ebp+esi+%08Xh],bl" % disp)
    # its number: what was left of the item before is gone
    ins(a, f"imul ebx,ebx,{VAR_V}; mov al,byte [edi+ebx+9]; mov byte [ebp+esi+{at(a, 'km_more')}],al")
    a.label("item_got_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # ActivatePowerUp (ITEM_ACTIVATE, ecx = the car, [esp+4] = its held item): the game's first
    # instructions, then the held item's variant moves to km_spact (the item in use) and to km_vact of this item (a
    # Blaulicht goes on while the kart uses the next item), and the kart holds none any more, unless its number ("Anzahl",
    # km_more) has a use left: then it keeps the item with its variant (item_gone).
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
    more = at(a, "km_more")
    ins(a, f"movzx ecx,byte [ebp+edx+{more}]; and ecx,{MORE_USED - 1}; je item_act_last; add ecx,{MORE_USED - 1}; mov byte [ebp+edx+{more}],cl; mov byte [ebp+edx+{at(a, 'km_fkey')}],1; call item_next; jmp item_act_have",
        f"item_act_last:; mov byte [ebp+edx+{more}],0; mov byte [ebp+edx+{at(a, 'km_spec')}],0; item_act_have:")
    disp = tdisp(a, "km_spact")
    a.raw("88 84 15 " + _le(disp), "mov         byte ptr [ebp+edx+%08Xh],al" % disp)
    ins(a, f"mov ecx,[esp+44]; cmp ecx,{ITEMS_N}; jae item_act_done; lea ecx,[ecx+edx*8]; mov byte [ebp+ecx+{at(a, 'km_vact')}],al")
    a.label("item_act_done")
    a.raw("61", "popad")
    a.jmp(ITEM_ACTIVATE_BACK)

    # Kart edx used an item that it can use again: when it does, if the computer drives it (ai_item_chance): AI_NEXT s from now. Keeps every register.
    ins(a, "item_next:; pushad; mov esi,edx; push 1000")
    a.call(RAND_MOD)
    t_mov(a, "ecx", CAR_MANAGER)
    ins(a, f"add esp,4; push eax; fild [esp]; fmul [ebp+{at(a, 'ai_next')}]; fadd [ebp+{at(a, 'ai_next', 4)}]; fadd [ecx+0x20]; fstp [ebp+esi*4+{at(a, 'km_next')}]; pop eax; popad; ret")

    # ITEM_TAKE_SITE, in place of the store that takes the item after its use (esi = the car, ebp = -1): not while uses are left. Keeps
    # every register.
    ins(a, f"item_gone:; push eax; mov eax,[esi+{CAR_KART}]; cmp eax,{KARTS_MAX}; jae item_gone_take; push ebp; call tune_base; movzx eax,byte [ebp+eax+{more}]; pop ebp; test eax,{MORE_USED}; jne item_gone_out",
        "item_gone_take:; mov [esi+0x270],ebp", "item_gone_out:; pop eax; ret")

    # ITEM_KEY_SITE, in place of the read of the key that uses the item (eax = the controller, esi = the car): cl and the flags of test cl,cl.
    # After a use that left some the key counts only once it was up, else a key held down for a few frames would use them all.
    ins(a, f"fire_key:; mov cl,byte [eax+0x22]; push edx; push ebp; mov edx,[esi+{CAR_KART}]; cmp edx,{KARTS_MAX}; jae fire_key_out; call tune_base; test cl,cl; jne fire_key_down",
        f"mov byte [ebp+edx+{at(a, 'km_fkey')}],0; jmp fire_key_out", f"fire_key_down:; cmp byte [ebp+edx+{at(a, 'km_fkey')}],0; je fire_key_out; xor ecx,ecx",
        "fire_key_out:; pop ebp; pop edx; test cl,cl; ret")

    # pu_create: a new element (edi) of kind ebx that car esi made, ebp = tune_T: behind its
    # old size (ITEM_FACTOR) the variant of the car's item in use and the car. A Fakebox, X-Feld or Glibberkugel gets
    # its model's scale x km_look of the variant (ITEM_MODEL). Keeps every register.
    a.label("spec_mark")
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("8B 96 " + _le(CAR_KART), "mov         edx,dword ptr [esi+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "spec_mark_set")
    ins(a, f"movzx eax,byte [ebp+edx+{at(a, 'km_spact')}]")
    a.label("spec_mark_set")
    for kind, off in sorted(ITEM_FACTOR.items()):
        a.raw("83 FB %02X" % kind, "cmp         ebx,%s" % _imm(kind))
        a.jcc_short("jne", "spec_mark_not%d" % kind)
        a.raw("89 87 " + _le(off), "mov         dword ptr [edi+%08Xh],eax" % off)
        a.raw("89 B7 " + _le(off + ITEM_OWNER), "mov         dword ptr [edi+%08Xh],esi" % (off + ITEM_OWNER))
        if kind in ITEM_MODEL:          # its look: "Größe" of the variant (km_look)
            a.raw("8B 57 %02X" % ITEM_MODEL[kind], "mov         edx,dword ptr [edi+%s]" % _imm(ITEM_MODEL[kind]))
            a.raw("85 D2", "test        edx,edx")
            a.jcc_short("je", "spec_mark_not%d" % kind)
            ins(a, f"shl eax,5; fld [ebp+eax+{at(a, 'km_look', 4 * kind)}]; shr eax,5")
            for i in range(3):
                d = MODEL_SCALE + 4 * i
                a.raw("D9 42 %02X" % d, "fld         dword ptr [edx+%s]" % _imm(d))
                a.raw("D8 C9", "fmul        st,st(1)")
                a.raw("D9 5A %02X" % d, "fstp        dword ptr [edx+%s]" % _imm(d))
            a.raw("DD D8", "fstp        st(0)")
        a.label("spec_mark_not%d" % kind)
    a.raw("5A", "pop         edx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")


def emit_ball_y(a):
    # BALL_POS_SITE (esi = the ball, ebx = its position): the game's copy into its model. Then, by the model's x
    # scale s: above 1 the model's y + (s - 1) x BALL_RADIUS, so a large ball sits on the road on its sphere of 0.5;
    # else the sphere's radius BALL_RADIUS x s (its look's), and at 0 BALL_R_MIN and the ball's end (BALL_GONE_AGE).
    # Clobbers ecx, edx (as the call).
    assert BALL_RADIUS == 0.5                       # FLOAT_HALF
    a.label("ball_y")
    a.raw("8B 4E 4C", "mov         ecx,dword ptr [esi+4Ch]")
    a.raw("8B 11", "mov         edx,dword ptr [ecx]")
    a.raw("53", "push        ebx")
    a.raw("FF 52 18", "call        dword ptr [edx+18h]")
    a.raw("8B 4E 4C", "mov         ecx,dword ptr [esi+4Ch]")
    a.raw("81 79 %02X %s" % (MODEL_SCALE, _le(F_ONE)), "cmp         dword ptr [ecx+%s],%s" % (_imm(MODEL_SCALE), _imm(F_ONE)))
    a.jcc_short("jbe", "ball_y_small")             # s <= 1 (s >= 0: the bits order as the floats)
    a.raw("D9 41 %02X" % MODEL_SCALE, "fld         dword ptr [ecx+%s]" % _imm(MODEL_SCALE))
    a.raw("D8 25 " + _le(FLOAT_ONE), "fsub        dword ptr ds:[%08Xh]" % FLOAT_ONE)
    a.raw("D8 0D " + _le(FLOAT_HALF), "fmul        dword ptr ds:[%08Xh]" % FLOAT_HALF)
    a.raw("D8 41 %02X" % (MODEL_POS + 4), "fadd        dword ptr [ecx+%s]" % _imm(MODEL_POS + 4))
    a.raw("D9 59 %02X" % (MODEL_POS + 4), "fstp        dword ptr [ecx+%s]" % _imm(MODEL_POS + 4))
    a.raw("C3", "ret")
    a.label("ball_y_small")
    a.raw("8B 56 %02X" % BALL_BODY, "mov         edx,dword ptr [esi+%s]" % _imm(BALL_BODY))
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "ball_y_done")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")
    a.raw("8B 52 04", "mov         edx,dword ptr [edx+4]")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")
    a.raw("D9 41 %02X" % MODEL_SCALE, "fld         dword ptr [ecx+%s]" % _imm(MODEL_SCALE))
    a.raw("D8 0D " + _le(FLOAT_HALF), "fmul        dword ptr ds:[%08Xh]" % FLOAT_HALF)
    a.raw("D9 5A %02X" % BALL_GEOM_RADIUS, "fstp        dword ptr [edx+%s]" % _imm(BALL_GEOM_RADIUS))
    a.raw("83 79 %02X 00" % MODEL_SCALE, "cmp         dword ptr [ecx+%s],0" % _imm(MODEL_SCALE))
    a.jcc_short("jne", "ball_y_done")
    rmin, gone = _f32(BALL_R_MIN), _f32(BALL_GONE_AGE)
    a.raw("C7 42 %02X %s" % (BALL_GEOM_RADIUS, _le(rmin)), "mov         dword ptr [edx+%s],%s" % (_imm(BALL_GEOM_RADIUS), _imm(rmin)))
    a.raw("C7 46 %02X %s" % (BALL_AGE, _le(gone)), "mov         dword ptr [esi+%s],%s" % (_imm(BALL_AGE), _imm(gone)))
    a.label("ball_y_done")
    a.raw("C3", "ret")


def short_cmp(a, kind):                         # cmp dword ptr [km_throw of the item],1.0: "Reichweite" of "Normal" below 100 %?
    assert kind in ITEM_SPEED
    disp = tdisp(a, a.later("km_throw") + 4 * kind)
    a.raw("81 BD " + _le(disp) + " " + _le(_f32(1.0)), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(_f32(1.0))))


def item_age(a, reg, kind):                       # flags: "equal" = the element reg is OWNER_GRACE s old or older; clobbers eax
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("D9 40 20", "fld         dword ptr [eax+20h]")
    a.raw("D8 %02X %02X" % (0x60 | REGS[reg], ITEM_FACTOR[kind] + ITEM_BIRTH),
          "fsub        dword ptr [%s+%s]" % (reg, _imm(ITEM_FACTOR[kind] + ITEM_BIRTH)))
    t_mem(a, "D8", 3, "owner_grace", "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)


def emit_items_special(a):
    """The readers of a variant: its GameSettings (spec_gs_car<kind>, spec_gs_rocket, spec_gs_hole) and the
    hit reach (spec_len1, 4, 5, 6)."""
    # In place of a call of GameSettings (SPEC_GS_CALLS): returns eax = GameSettings, or for a variant but the first
    # its copy of the block [PowerUpInfo] with its own strengths (km_gsv, the same offsets). The variant is the one
    # of the item of this kind the car esi used last (km_vact; Blaulicht, Schutzschild, Turbodose), or the element
    # esi's (rocket, Wurfloch). Keeps every other register (the game's call: GS_GET's own).
    for kind in (PU_BLUE, PU_SHIELD, PU_TURBO):
        ins(a, f"spec_gs_car{kind}:; push ebp; call tune_base; push edx; mov edx,[esi+{CAR_KART}]; cmp edx,{KARTS_MAX}; jae. spec_gs_no",
            f"movzx edx,byte [ebp+edx*8+{at(a, 'km_vact', kind)}]; jmp. spec_gs_var")
    for label, kind in (("spec_gs_rocket", PU_MISSILE), ("spec_gs_hole", PU_HOLE)):
        ins(a, f"{label}:; push ebp; call tune_base; push edx; mov edx,[esi+{ITEM_FACTOR[kind]}]; jmp. spec_gs_var")
    ins(a, f"spec_gs_var:; dec edx; cmp edx,{VAR_MAX - 1}; jae spec_gs_no",
        f"imul edx,edx,{GS_ITEMS_END}; lea eax,[ebp+edx+{at(a, 'km_gsv', GS_ITEMS_END)}]; pop edx; pop ebp; ret",
        "spec_gs_no:; pop edx; pop ebp")
    a.jmp(GS_GET)

    # The hit reach of an item with a "Größe" (in place of item_len_* at KITEM_LEN_SITES): the
    # length that the kart's size gives, minus the item's part of the reach that its variant's "Größe" adds.
    # Keeps every register but eax, as item_len_*: the length minus
    # km_lenx of the variant, what the reach grows by (ITEM_FX; only the drawn half
    # ITEM_HALF of it grows); the car that fired a normal element keeps at most the game's reach for OWNER_GRACE s.
    # The Fakebox and the X-Feld: the distance to their drawn square (cube_len), see ITEM_CUBE; a kart that
    # is being set back, or was set back onto a placed item: out of reach (BACK_GAP).
    sites = {va: label for va, label, _ in KITEM_LEN_SITES}
    for kind, (reg, car, reach) in sorted(SPEC_LEN.items()):
        a.label("spec_len%d" % kind)
        if kind == PU_HOLE:                                 # the Wurfloch: the distance on the ground
            a.raw("FF 71 04", "push        dword ptr [ecx+4]")
            a.raw("C7 41 04 00 00 00 00", "mov         dword ptr [ecx+4],0")
        a.call(sites[SPEC_LEN_SITES[kind]])
        a.raw("55", "push        ebp")
        a.call("tune_base")
        if kind == PU_HOLE:                                 # too far above or below it (HOLE_HIGH)
            a.raw("D9 C0", "fld         st(0)")
            t_mem(a, "D8", 1, "hole_slope", "fmul        dword ptr %s")
            a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")
            a.raw("D9 E1", "fabs")
            a.raw("DE E1", "fsubrp      st(1),st")             # the height - the slope x the distance
            t_mem(a, "D8", 3, "hole_high", "fcomp       dword ptr %s")
            fpu_flags(a, 0x41)
            a.jcc_short("je", "spec_len%d_none" % kind)
        elem_var(a, reg, ITEM_FACTOR[kind])
        a.jcc_short("je", "spec_len%d_stock" % kind)
        owner_cmp(a, reg, car, ITEM_FACTOR[kind] + ITEM_OWNER)
        a.jcc_short("jne", "spec_len%d_spec" % kind)
        item_age(a, reg, kind)                              # its owner: none in the first OWNER_GRACE s
        a.jcc_short("je", "spec_len%d_spec" % kind)          # age >= the grace
        a.label("spec_len%d_none" % kind)
        t_mem(a, "D8", 0, "owner_far", "fadd        dword ptr %s")
        a.jmp_short("spec_len%d_out" % kind)
        a.label("spec_len%d_spec" % kind)
        if kind == PU_HOLE:                                 # the Wurfloch: as far as it looks, every kart
            a.jmp_short("spec_len%d_disc" % kind)
            a.label("spec_len%d_stock" % kind)
            owner_cmp(a, reg, car, ITEM_FACTOR[kind] + ITEM_OWNER)
            a.jcc_short("jne", "spec_len%d_disc" % kind)
            short_cmp(a, kind)
            a.jcc_near("jb", "spec_len%d_fresh" % kind)
            a.label("spec_len%d_disc" % kind)
            a.raw("D9 %02X %02X" % (0x40 | REGS[reg], HOLE_SIZE), "fld         dword ptr [%s+%s]" % (reg, _imm(HOLE_SIZE)))
            t_mem(a, "D8", 1, "hole_r", "fmul        dword ptr %s")
            a.raw("DE E9", "fsubp       st(1),st")
            t_mem(a, "D8", 0, "hole_reach", "fadd        dword ptr %s")
        else:
            if kind in ITEM_CUBE:
                elem_var(a, reg, ITEM_FACTOR[kind])
                ins(a, f"shl eax,5; push [ebp+eax+{at(a, 'km_lenx', 4 * kind)}]")
                a.jmp("spec_len%d_cube" % kind)
            else:
                elem_var(a, reg, ITEM_FACTOR[kind])
                ins(a, f"shl eax,5; fsub [ebp+eax+{at(a, 'km_lenx', 4 * kind)}]")
                a.jmp("spec_len%d_out" % kind)
            a.label("spec_len%d_stock" % kind)
            owner_cmp(a, reg, car, ITEM_FACTOR[kind] + ITEM_OWNER)
            a.jcc_short("jne", "spec_len%d_grown" % kind)
            if kind in ITEM_SPEED:
                short_cmp(a, kind)
                a.jcc_near("jb", "spec_len%d_fresh" % kind)
                a.label("spec_len%d_own_stock" % kind)
            disp = tdisp(a, a.later("km_lenx") + 4 * kind)
            a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
            a.jcc_short("jl", "spec_len%d_grown" % kind)    # its owner: at most the game's reach in the first OWNER_GRACE s
            item_age(a, reg, kind)
            a.jcc_near("jne", "spec_len%d_out" % kind)
            a.label("spec_len%d_grown" % kind)
            if kind in ITEM_CUBE:
                a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
                a.jcc_short("jne", "spec_len%d_square" % kind)
                a.raw("8B %02X" % (0xC0 | REGS[car]), "mov         eax,%s" % car)
                a.call("kart_size_of")
                a.raw("83 F8 %02X" % SIZE_STD, "cmp         eax,%s" % _imm(SIZE_STD))
                a.jcc_short("je", "spec_len%d_out" % kind)  # the game's item and kart: the game's reach
                a.label("spec_len%d_square" % kind)
                t_mem(a, "FF", 6, a.later("km_lenx") + 4 * kind, "push        dword ptr %s")
                a.label("spec_len%d_cube" % kind)           # [esp] = what the half side grows by
                a.raw("DD D8", "fstp        st(0)")
                a.raw("D9 04 24", "fld         dword ptr [esp]")
                t_mem(a, "D8", 0, "cube_half%d" % kind, "fadd        dword ptr %s")
                a.raw("D9 1C 24", "fstp        dword ptr [esp]")
                a.raw("8D %02X %02X" % (0x40 | REGS[reg], ITEM_QUAT), "lea         eax,[%s+%s]" % (reg, _imm(ITEM_QUAT)))
                a.raw("50", "push        eax")
                a.raw("%02X" % (0x50 | REGS[car]), "push        %s" % car)
                a.call("cube_len")
                t_mem(a, "D8", 0, "reach%d" % kind, "fadd        dword ptr %s")
            else:
                t_mem(a, "D8", 4, a.later("km_lenx") + 4 * kind, "fsub        dword ptr %s")
        if kind in ITEM_SPEED:
            a.jmp_short("spec_len%d_out" % kind)            # its owner, thrown slower than in the game: the grace too
            a.label("spec_len%d_fresh" % kind)
            item_age(a, reg, kind)
            a.jcc_near("jne", "spec_len%d_none" % kind)
            a.jmp("spec_len%d_%s" % (kind, "disc" if kind == PU_HOLE else "own_stock"))
        a.label("spec_len%d_out" % kind)
        a.raw("83 %02X %s %02X" % (0xB8 | REGS[car], _le(CAR_ANIM), ANIM_BACK),     # being set back: nothing touches it
              "cmp         dword ptr [%s+%08Xh],%s" % (car, CAR_ANIM, _imm(ANIM_BACK)))
        if kind == PU_BALL:
            a.jcc_short("jne", "spec_len%d_done" % kind)
        else:
            a.jcc_short("je", "spec_len%d_back" % kind)
            t_mem(a, "D8", 2, "reach%d" % kind, "fcom        dword ptr %s")
            fpu_flags(a, 0x01)
            a.jcc_short("je", "spec_len%d_done" % kind)     # no touch
            a.raw("8B %02X" % (0xC0 | REGS[car]), "mov         eax,%s" % car)
            a.call("back_fresh")
            a.jcc_short("je", "spec_len%d_done" % kind)     # not fresh on the track
            a.jmp_short("spec_len%d_spare" % kind)
            a.label("spec_len%d_back" % kind)
            a.raw("8B %02X" % (0xC0 | REGS[car]), "mov         eax,%s" % car)
            a.call("back_stamp")
            a.label("spec_len%d_spare" % kind)
        t_mem(a, "D8", 0, "owner_far", "fadd        dword ptr %s")
        a.label("spec_len%d_done" % kind)
        a.raw("5D", "pop         ebp")
        if kind == PU_HOLE:
            a.raw("58", "pop         eax")
        a.raw("C3", "ret")

    # The kart eax touches a placed item (ebp = tune_T): did it touch one within the last BACK_GAP s since it
    # was set back? Then "not equal", and the time starts anew. back_stamp: it starts (the kart is being set
    # back). Both clobber eax only.
    a.label("back_fresh")
    a.raw("52", "push        edx")
    a.raw("8B 90 " + _le(CAR_KART), "mov         edx,dword ptr [eax+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "back_no")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "back_no")
    a.raw("D9 40 20", "fld         dword ptr [eax+20h]")
    km_op(a, "D8", 4, "km_backt", "fsub        dword ptr %s", idx="edx")
    t_mem(a, "D8", 3, "back_gap", "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "back_no")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("8B 40 20", "mov         eax,dword ptr [eax+20h]")
    km_op(a, "89", 0, "km_backt", "mov         dword ptr %s,eax", idx="edx")
    a.raw("85 E4", "test        esp,esp")                 # "not equal"
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")
    a.label("back_no")
    a.raw("33 C0", "xor         eax,eax")                 # "equal"
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")
    a.label("back_stamp")
    a.raw("52", "push        edx")
    a.raw("8B 90 " + _le(CAR_KART), "mov         edx,dword ptr [eax+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "back_stamp_done")
    t_mov(a, "eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "back_stamp_done")
    a.raw("8B 40 20", "mov         eax,dword ptr [eax+20h]")
    km_op(a, "89", 0, "km_backt", "mov         dword ptr %s,eax", idx="edx")
    a.label("back_stamp_done")
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")

    # cube_len(car, quaternion, h): ecx = the vector car - item, ebp = tune_T. Returns st(0) = the distance from the
    # car's middle (as high as that of a kart of 100 %) to the cube of half side h around the item, turned as
    # the quaternion says, minus CUBE_KART x the car's size (model.cube_gap). Clobbers eax; takes its arguments.
    #   [esp] the quaternion's inverse, [esp+10h] the vector, [esp+1Ch] the vector in the cube's axes
    a.label("cube_len")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("83 EC 28", "sub         esp,28h")
    a.raw("8B 44 24 34", "mov         eax,dword ptr [esp+34h]")
    a.call("kart_size_of")
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("58", "pop         eax")
    t_mem(a, "D8", 1, "item_pct", "fmul        dword ptr %s")            # s
    a.raw("8B 54 24 38", "mov         edx,dword ptr [esp+38h]")
    for k in range(3):
        a.raw("D9 02" if not k else "D9 42 %02X" % (4 * k), "fld         dword ptr [edx%s]" % ("+%s" % _imm(4 * k) if k else ""))
        a.raw("D9 E0", "fchs")
        a.raw("D9 1C 24" if not k else "D9 5C 24 %02X" % (4 * k), "fstp        dword ptr [esp%s]" % ("+%s" % _imm(4 * k) if k else ""))
    a.raw("8B 42 0C", "mov         eax,dword ptr [edx+0Ch]")
    a.raw("89 44 24 0C", "mov         dword ptr [esp+0Ch],eax")
    a.raw("8B 01", "mov         eax,dword ptr [ecx]")
    a.raw("89 44 24 10", "mov         dword ptr [esp+10h],eax")
    a.raw("8B 41 08", "mov         eax,dword ptr [ecx+8]")
    a.raw("89 44 24 18", "mov         dword ptr [esp+18h],eax")
    a.raw("D9 C0", "fld         st(0)")
    t_mem(a, "D8", 4, "item_one", "fsub        dword ptr %s")
    t_mem(a, "D8", 1, "cube_h", "fmul        dword ptr %s")
    a.raw("D8 69 04", "fsubr       dword ptr [ecx+4]")
    a.raw("D9 5C 24 14", "fstp        dword ptr [esp+14h]")
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 20", "lea         eax,[esp+20h]")
    a.raw("50", "push        eax")
    a.raw("8D 4C 24 08", "lea         ecx,[esp+8]")
    a.call(QUAT_ROTATE)
    a.raw("D9 EE", "fldz")
    for k in range(3):                                      # how far outside of the cube along each axis
        a.raw("D9 44 24 %02X" % (0x1C + 4 * k), "fld         dword ptr [esp+%s]" % _imm(0x1C + 4 * k))
        a.raw("D9 E1", "fabs")
        a.raw("D8 64 24 3C", "fsub        dword ptr [esp+3Ch]")
        a.raw("D9 54 24 1C", "fst         dword ptr [esp+1Ch]")
        a.raw("83 7C 24 1C 00", "cmp         dword ptr [esp+1Ch],0")
        a.jcc_short("jg", "cube_len_%d" % k)
        a.raw("DD D8", "fstp        st(0)")
        a.raw("D9 EE", "fldz")
        a.label("cube_len_%d" % k)
        a.raw("D8 C8", "fmul        st,st(0)")
        a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    a.raw("D9 C9", "fxch        st(1)")
    t_mem(a, "D8", 1, "cube_kart", "fmul        dword ptr %s")
    a.raw("DE E9", "fsubp       st(1),st")
    a.raw("83 C4 28", "add         esp,28h")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C2 0C 00", "ret         0Ch")

    for va, kind, stock, special in SPEC_DROP:
        emit_drop(a, va, kind, stock, special)
    # In place of the push of BALL_AHEAD (esi = the car): model.ball_ahead. Keeps every register.
    ins(a, f"ball_ahead:; push {_f32(BALL_AHEAD)}; pushad; call tune_base; mov eax,esi; call kart_size_of; sub eax,{SIZE_FINE}; jbe ball_ahead_out",
        "push eax; fild [esp]; pop eax")
    t_mem(a, "D8", 1, "drop_kart", "fmul        dword ptr %s")
    ins(a, "fadd [esp+32]; fstp [esp+32]; ball_ahead_out:; popad")
    a.jmp(BALL_AHEAD_SITE + 5)


def emit_hole_look(a):
    """What the Wurfloch draws (HOLE_GROW, HOLE_FACE): all of its disc, no walls."""
    # In place of the store of the growing size (esi = the Wurfloch, edx = its ProjectedTexture; eax
    # is free): the size, and the box in which the texture collects its triangles around it.
    a.label("hole_box")
    a.raw("8B 46 %02X" % HOLE_SIZE, "mov         eax,dword ptr [esi+%s]" % _imm(HOLE_SIZE))
    a.raw("89 42 %02X" % PT_SIZE, "mov         dword ptr [edx+%s],eax" % _imm(PT_SIZE))
    a.raw("68 " + _le(_f32(HOLE_HIGH)), "push        %s" % _imm(_f32(HOLE_HIGH)))
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    a.raw("D8 42 %02X" % PT_SIZE, "fadd        dword ptr [edx+%s]" % _imm(PT_SIZE))
    a.raw("D9 5A %02X" % PT_BOX, "fstp        dword ptr [edx+%s]" % _imm(PT_BOX))
    a.raw("58", "pop         eax")
    a.raw("C7 42 %02X 00 00 00 00" % PT_DEPTH, "mov         dword ptr [edx+%s],0" % _imm(PT_DEPTH))
    a.raw("C3", "ret")

    # In the triangle callback, in place of the flags of "normal x axis > 0" (ebx = the triangle, its
    # normal first; edi = the callback's data, the axis first): ZF set drops the triangle. eax, ecx
    # and edx are free. Every ProjectedTexture as before; one that keeps its triangles drops the walls too.
    a.label("hole_face")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "hole_face_done")
    a.raw("8B 47 %02X" % HOLE_FACE_CTX, "mov         eax,dword ptr [edi+%s]" % _imm(HOLE_FACE_CTX))
    a.raw("80 78 %02X 01" % PT_KEEP, "cmp         byte ptr [eax+%s],1" % _imm(PT_KEEP))
    a.jcc_short("jne", "hole_face_line")
    a.raw("D9 03", "fld         dword ptr [ebx]")
    a.raw("D8 0F", "fmul        dword ptr [edi]")
    for off in (4, 8):
        a.raw("D9 43 %02X" % off, "fld         dword ptr [ebx+%d]" % off)
        a.raw("D8 4F %02X" % off, "fmul        dword ptr [edi+%d]" % off)
        a.raw("DE C1", "faddp       st(1),st")
    a.raw("68 " + _le(_f32(-HOLE_STEEP)), "push        %s" % _imm(_f32(-HOLE_STEEP)))
    a.raw("D8 1C 24", "fcomp       dword ptr [esp]")
    a.raw("58", "pop         eax")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "hole_face_done")
    a.raw("8B 47 %02X" % HOLE_FACE_CTX, "mov         eax,dword ptr [edi+%s]" % _imm(HOLE_FACE_CTX))
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("B9 03 00 00 00", "mov         ecx,3")
    a.label("hole_face_corner")                           # a corner within the height the hole hits?
    a.raw("8B 54 8B %02X" % (RPC_VERTS - 4), "mov         edx,dword ptr [ebx+ecx*4+%s]" % _imm(RPC_VERTS - 4))
    for off in (0, 8):
        a.raw("D9 02" if not off else "D9 42 08", "fld         dword ptr [edx%s]" % ("+8" if off else ""))
        a.raw("D8 60 %02X" % (PT_POS + off), "fsub        dword ptr [eax+%s]" % _imm(PT_POS + off))
        a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    t_mem(a, "D8", 1, "hole_slope", "fmul        dword ptr %s")
    a.raw("D9 42 04", "fld         dword ptr [edx+4]")
    a.raw("D8 60 %02X" % (PT_POS + 4), "fsub        dword ptr [eax+%s]" % _imm(PT_POS + 4))
    a.raw("D9 E1", "fabs")
    a.raw("DE E1", "fsubrp      st(1),st")
    t_mem(a, "D8", 3, "hole_high", "fcomp       dword ptr %s")
    a.raw("8B D0", "mov         edx,eax")
    fpu_flags(a, 0x41)
    a.raw("8B C2", "mov         eax,edx")
    a.jcc_short("jne", "hole_face_in")                    # ZF clear: keep it
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "hole_face_corner")                # ZF set at the end: drop it
    a.label("hole_face_in")
    a.raw("5D", "pop         ebp")
    a.label("hole_face_done")
    a.raw("C3", "ret")
    a.label("hole_face_line")                             # a challenge's finish line: no walls; the karts' shadows keep all (ZF clear)
    ins(a, f"cmp [eax+{PT_BLEND}],{BLEND_ALPHA}; jne hole_face_done; push {_f32(HOLE_STEEP)}; fld [esp]; pop eax; fcomp [ebx+4]")
    fpu_flags(a, 0x41)
    a.raw("C3", "ret")

    # "All three corners above the texture's origin" (PF clear) drops a triangle: not for one that
    # keeps its triangles (PF set: go on). eax is free.
    a.label("hole_above")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 05", "test        ah,5")
    a.jcc_short("jp", "hole_above_done")
    a.raw("8B 47 %02X" % HOLE_FACE_CTX, "mov         eax,dword ptr [edi+%s]" % _imm(HOLE_FACE_CTX))
    a.raw("80 78 %02X 01" % PT_KEEP, "cmp         byte ptr [eax+%s],1" % _imm(PT_KEEP))
    a.jcc_short("jne", "hole_above_out")
    a.raw("33 C0", "xor         eax,eax")                   # PF set
    a.label("hole_above_done")
    a.raw("C3", "ret")
    a.label("hole_above_out")
    a.raw("B0 01", "mov         al,1")
    a.raw("84 C0", "test        al,al")                     # PF clear
    a.raw("C3", "ret")


def emit_drop(a, va, kind, stock, special):
    """The x of the offset at which a kart drops an item behind it (SPEC_DROP, in place of its push at
    va; esi = the car): model.drop_distance. Keeps every register and the stack but the pushed x."""
    def fld_imm(v):
        a.raw("68 " + _le(_f32(v)), "push        %s" % _imm(_f32(v)))
        a.raw("D9 04 24", "fld         dword ptr [esp]")
        a.raw("8D 64 24 04", "lea         esp,[esp+4]")
    def reach():                                            # how far from its middle it can hit a kart of 100 % ahead
        grown = at(a, "km_lenx", 4 * kind)                  # (eax = 32 x its variant)
        if kind in ITEM_CUBE:
            ins(a, f"fld [ebp+eax+{grown}]")
            t_mem(a, "D8", 0, "cube_half%d" % kind, "fadd        dword ptr %s")
            t_mem(a, "D8", 1, "cube_corner%d" % kind, "fmul        dword ptr %s")
            t_mem(a, "D8", 0, "cube_kart", "fadd        dword ptr %s")
        else:
            fld_imm(SPEC_LEN[kind][2])
            ins(a, f"fadd [ebp+eax+{grown}]")
    name = "spec_drop_%X" % va
    a.label(name)
    a.raw("68 " + _le(_f32(stock)), "push        %s" % _imm(_f32(stock)))
    for r in ("50 eax", "51 ecx", "52 edx", "55 ebp"):
        a.raw(r[:2], "push        " + r[3:])
    a.call("tune_base")
    a.raw("8B 86 " + _le(CAR_KART), "mov         eax,dword ptr [esi+%08Xh]" % CAR_KART)
    a.raw("83 F8 %02X" % KARTS_MAX, "cmp         eax,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", name + "_stock")
    ins(a, f"movzx eax,byte [ebp+eax+{at(a, 'km_spact')}]; test eax,eax")
    a.jcc_short("je", name + "_stock")
    if kind == PU_HOLE:                                     # its disc's radius ("Groesse" in GS+60h)
        ins(a, f"imul eax,eax,{GS_ITEMS_END}; fld [ebp+eax+{at(a, 'km_gsv', 0x60)}]; fmul [ebp+{at(a, 'hole_r')}]")
    else:                                                   # the variant's reach
        ins(a, "shl eax,5")
        reach()
    t_mem(a, "D8", 0, "hole_gap", "fadd        dword ptr %s")
    fld_imm(-special)
    a.jmp_short(name + "_max")
    a.label(name + "_stock")
    if kind == PU_HOLE:
        ins(a, f"fld [ebp+{at(a, 'km_gsv', 0x60)}]; fmul [ebp+{at(a, 'hole_r')}]")
        t_mem(a, "D8", 0, "hole_gap", "fadd        dword ptr %s")
        fld_imm(-stock)
    elif kind in ITEM_CUBE:                                 # a normal one hits its owner too after OWNER_GRACE
        ins(a, "xor eax,eax")
        reach()
        t_mem(a, "D8", 0, "hole_gap", "fadd        dword ptr %s")
        fld_imm(-stock)
    else:
        fld_imm(-stock)
        a.jmp_short(name + "_kart")
    a.label(name + "_max")                                  # the least distance, the reach + the gap
    a.raw("D8 D1", "fcom        st(1)")
    fpu_flags(a, 0x01)
    a.jcc_short("je", name + "_min")
    a.raw("D9 C9", "fxch        st(1)")
    a.label(name + "_min")
    a.raw("DD D9", "fstp        st(1)")
    a.label(name + "_kart")                                 # a kart above 100 %: as much farther as it is hit from
    a.raw("8B C6", "mov         eax,esi")
    a.call("kart_size_of")
    a.raw("83 E8 %02X" % SIZE_STD, "sub         eax,%s" % _imm(SIZE_STD))
    a.jcc_short("jbe", name + "_set")
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    t_mem(a, "D8", 1, "drop_kart", "fmul        dword ptr %s")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("58", "pop         eax")
    a.label(name + "_set")
    a.raw("D9 E0", "fchs")
    a.raw("D9 5C 24 10", "fstp        dword ptr [esp+10h]")
    for r in ("5D ebp", "5A edx", "59 ecx", "58 eax"):
        a.raw(r[:2], "pop         " + r[3:])
    a.jmp(va + 5)


def glow_quad(a, alpha):
    """The tile in the mark's colour (ebx = its R G B): the icon's black box (GLOW_BOX of its rectangle) with GLOW_GROW of its size on
    each side, drawn with the sprite draw. Inside glow_icon: edi = the raster of trackline.png,
    [esp] = 10h bytes for the tile's rectangle, [esp+34h] = the caller's arguments. Clobbers eax,
    ecx, edx."""
    a.raw("8B 44 24 38", "mov         eax,dword ptr [esp+38h]")    # the icon's rectangle
    for x, w, axis in ((0, 8, "x"), (4, 0x0C, "y")):   # x, w and y, h
        mx = "[eax+%s]" % _imm(x) if x else "[eax]"
        a.raw("D9 40 %02X" % w, "fld         dword ptr [eax+%s]" % _imm(w))
        a.raw("D9 C0", "fld         st(0)")
        t_mem(a, "D8", 1, "glow_%s0" % axis, "fmul        dword ptr %s")      # w (box0 - g)
        a.raw("D8 40 %02X" % x if x else "D8 00", "fadd        dword ptr %s" % mx)
        a.raw("D9 5C 24 %02X" % x if x else "D9 1C 24", "fstp        dword ptr [esp%s]" % ("+%s" % _imm(x) if x else ""))
        t_mem(a, "D8", 1, "glow_%sw" % axis, "fmul        dword ptr %s")      # w (box1 - box0 + 2 g)
        a.raw("D9 5C 24 %02X" % w, "fstp        dword ptr [esp+%s]" % _imm(w))
    a.raw("FF 74 24 50", "push        dword ptr [esp+50h]")        # the colour's flag
    ins(a, f"push {_f32(alpha)}; push [ebx+8]; push [ebx+4]; push [ebx]")      # A, B, G, R
    t_lea(a, "eax", "glow_uv")
    a.raw("50", "push        eax")                              # the UV rectangle
    a.raw("8D 44 24 18", "lea         eax,[esp+18h]")              # the tile's rectangle
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")                              # the raster of trackline.png
    a.call(SPRITE_DRAW)
    a.raw("83 C4 20", "add         esp,20h")


def emit_items_glow(a):
    """The mark of the held item's variant in the HUD (glow_icon): the size of the icon, and with a colour a tile
    behind it and a layer over it."""
    # In place of the call of the sprite draw for the item icon (HUD_ICON_CALL; esi = the Hud;
    # [esp+4] the raster, [esp+8] the screen rectangle x y w h, [esp+0Ch] the UV rectangle,
    # [esp+10h] the colour R G B A flag): while the Hud's player holds an item whose variant has a mark (km_spec of
    # its car, its look in km_var) and the icon shows that item (the roulette has stopped), the icon's screen rectangle
    # (the caller's, built anew each frame) becomes ICON_SIZES x its size, moved to the left by ICON_SHIFT and up by
    # ICON_UP (the icon sits in the corner, the texts to its right); every other icon only moves (glow_icon_plain); then, with a colour (MARK_RGB),
    # a tile in it (the white middle of trackline.png, GLOW_UV, steady alpha GLOW_ALPHA) around the
    # icon's black box (GLOW_BOX of its rectangle) with GLOW_GROW of its size on each side; then the
    # icon as the game draws it; then the same tile over it, GOLD_ALPHA.
    # Its number ("Anzahl") goes to hud_num, which draws it (km_hudn: 0 or 1, none).
    a.label("glow_icon")
    a.raw("60", "pushad")
    a.call("tune_base")
    ins(a, f"mov eax,[esp+40]; mov [ebp+{at(a, 'km_hudr')}],eax; mov [ebp+{at(a, 'km_hudn')}],0")
    a.raw("8B 46 %02X" % HUD_PLAYER, "mov         eax,dword ptr [esi+%s]" % _imm(HUD_PLAYER))
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "glow_icon_plain")
    a.raw("8B 51 14", "mov         edx,dword ptr [ecx+14h]")
    a.raw("2B 51 10", "sub         edx,dword ptr [ecx+10h]")
    a.raw("C1 FA 02", "sar         edx,2")
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_near("jae", "glow_icon_plain")
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("8B 0C 81", "mov         ecx,dword ptr [ecx+eax*4]")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "glow_icon_plain")
    a.raw("8B 54 86 %02X" % HUD_SHOWN, "mov         edx,dword ptr [esi+eax*4+%s]" % _imm(HUD_SHOWN))
    a.raw("3B 91 70 02 00 00", "cmp         edx,dword ptr [ecx+00000270h]")
    a.jcc_near("jne", "glow_icon_plain")           # the icon shows another item
    a.raw("83 B9 70 02 00 00 00", "cmp         dword ptr [ecx+00000270h],0")
    a.jcc_near("jl", "glow_icon_plain")            # no item held (km_spec can be left over: the finish clears the item)
    a.raw("8B 91 " + _le(CAR_KART), "mov         edx,dword ptr [ecx+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_near("jae", "glow_icon_plain")
    ins(a, f"movzx eax,byte [ebp+edx+{at(a, 'km_more')}]; and eax,{MORE_USED - 1}; inc eax; mov [ebp+{at(a, 'km_hudn')}],eax")
    # ebx = the look of the variant: colour | size << 4
    ins(a, f"movzx eax,byte [ebp+edx+{at(a, 'km_spec')}]; imul eax,eax,{VAR_V}; mov ecx,[ecx+0x270]; shl ecx,7; add eax,ecx",
        f"movzx ebx,byte [ebp+eax+{at(a, 'km_var', 8)}]; cmp ebx,{VAR_LOOK_STD}; je. glow_icon_plain",
        f"mov edi,ebx; shr edi,4; and ebx,15; cmp edi,{len(ICON_SIZES)}; jae. glow_icon_plain; cmp ebx,{len(MARK_RGB)}; jae. glow_icon_plain")
    a.raw("8B 44 24 28", "mov         eax,dword ptr [esp+28h]")       # the icon's rectangle
    for x, w in ((0, 8), (4, 0x0C)):              # x, w and y, h: x - w * shift, w k
        mx = "[eax+%s]" % _imm(x) if x else "[eax]"
        a.raw("D9 40 %02X" % w, "fld         dword ptr [eax+%s]" % _imm(w))
        a.raw("D9 C0", "fld         st(0)")
        ins(a, f"fmul [ebp+edi*4+{at(a, 'icon_up' if x else 'icon_shift')}]")
        a.raw("D8 68 %02X" % x if x else "D8 28", "fsubr       dword ptr %s" % mx)
        a.raw("D9 58 %02X" % x if x else "D9 18", "fstp        dword ptr %s" % mx)
        ins(a, f"fmul [ebp+edi*4+{at(a, 'icon_k')}]")             # w k
        a.raw("D9 58 %02X" % w, "fstp        dword ptr [eax+%s]" % _imm(w))
    ins(a, "test ebx,ebx; je. glow_icon_done", f"lea ebx,[ebx+ebx*2]; lea ebx,[ebp+ebx*4+{at(a, 'mark_rgb')}]")
    a.raw("8B BE " + _le(HUD_LINE_TEX), "mov         edi,dword ptr [esi+%08Xh]" % HUD_LINE_TEX)
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "glow_icon_done")
    a.raw("8B 7F %02X" % TEX_RASTER, "mov         edi,dword ptr [edi+%s]" % _imm(TEX_RASTER))
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "glow_icon_done")
    a.raw("83 EC 10", "sub         esp,10h")       # the grown rectangle at [esp]; the arguments from [esp+34h]
    glow_quad(a, GLOW_ALPHA)                       # the tile behind the icon
    for _ in range(8):                             # the icon: the caller's eight arguments again
        a.raw("FF 74 24 50", "push        dword ptr [esp+50h]")
    a.call(SPRITE_DRAW)
    a.raw("83 C4 20", "add         esp,20h")
    glow_quad(a, GOLD_ALPHA)                       # the layer over the icon
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("61", "popad")
    a.raw("C3", "ret")                             # the caller pops the arguments
    # the icon without a variant, and the empty one: at the same middle
    ins(a, f"glow_icon_plain:; mov eax,[esp+40]; fld [eax+8]; fmul [ebp+{at(a, 'icon_shift', 4 * ICON_SIZES.index(1.0))}]; fsubr [eax]; fstp [eax]")
    a.label("glow_icon_done")
    a.raw("61", "popad")
    a.jmp(SPRITE_DRAW)

    # HUD_NUM_CALL (Hud::Draw, the texts' font and scale are set): the number of the icon just drawn, from 2 on, at the lower right corner
    # of its black box (NUM_AT). Its rectangle is still in the caller's frame. Then the call that was there. Keeps every register.
    #   frame: +0 the text, +4 its x, +8 its y; the caller's frame from +60 on (its scales: HUD_NUM_CALL)
    ins(a, f"hud_num:; pushad; sub esp,12; call tune_base; mov ecx,[ebp+{at(a, 'km_hudn')}]; cmp ecx,2; jb. hud_num_out; mov [ebp+{at(a, 'km_hudn')}],0; add ecx,48; mov [esp],ecx; mov eax,[ebp+{at(a, 'km_hudr')}]")
    for x, w, edge, scale in ((0, 8, 0, 0x1C), (4, 12, 4, 0x10)):
        ins(a, f"fld [eax+{w}]; fmul [ebp+{at(a, 'num_edge', edge)}]; fadd [eax+{x}]; fstp [esp+{4 + x}]; fld [esp+{60 + scale}]; fmul [ebp+{at(a, 'num_at', edge)}]; fadd [esp+{4 + x}]; fstp [esp+{4 + x}]")
    ins(a, "mov ebx,esp; push [ebx+8]; push [ebx+4]; push ebx")
    a.call(HUD_FONT)
    ins(a, "mov ecx,eax")
    a.call(HUD_DRAW_TEXT)
    ins(a, "hud_num_out:; add esp,12; popad")
    a.jmp(HUD_NUM_ORIG)


def emit_items_strengths(a):
    """The strengths per item at the race start (items_fx) and the hit time of the five hit items
    (hit_t<kind>, #43 point 3)."""
    # At the race start (items_on, inside its pushad; ebp = tune_T): GameSettings' [PowerUpInfo] is
    # copied once as the game loaded it (km_gs0); then every entry of ITEM_FX gets its value for
    # each variant from the factor f of its strength (km_var / the game's value, % or seconds; without "Pro Item" the
    # game's): model.item_fx. Clobbers eax, ebx, ecx, edx, esi, edi.
    # The end of the game's read of [PowerUpInfo] (GS_READ_END, in place of `pop edi; pop esi;
    # ret 8`): the values of this race again (a race loads karts.txt after items_on).
    a.label("items_gs_read")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("60", "pushad")
    a.raw("A1 " + _le(GS_SINGLETON), "mov         eax,dword ptr ds:[%08Xh]" % GS_SINGLETON)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "items_gs_read_out")
    a.call("tune_base")
    a.call("items_fx")
    a.label("items_gs_read_out")
    a.raw("61", "popad")
    a.raw("C2 08 00", "ret         8")
    a.label("items_fx")
    a.call(GS_GET)
    a.raw("8B F8", "mov         edi,eax")
    a.raw("83 BD %s 00" % _le(tdisp(a, "km_gs0ok")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp(a, "km_gs0ok"))
    a.jcc_short("jne", "items_fx_have")
    a.raw("B9 " + _le(GS_ITEMS_FIRST), "mov         ecx,%s" % _imm(GS_ITEMS_FIRST))
    gs0 = tdisp(a, "km_gs0")
    a.label("items_fx_copy")
    a.raw("8B 14 0F", "mov         edx,dword ptr [edi+ecx]")
    a.raw("89 94 0D " + _le(gs0), "mov         dword ptr [ebp+ecx+%08Xh],edx" % gs0)
    a.raw("83 C1 04", "add         ecx,4")
    a.raw("83 F9 %02X" % GS_ITEMS_END, "cmp         ecx,%s" % _imm(GS_ITEMS_END))
    a.jcc_short("jb", "items_fx_copy")
    t_store(a, "km_gs0ok", 1)
    a.label("items_fx_have")
    for v in range(VAR_MAX):                               # every variant's block starts as the game's
        ins(a, f"mov ecx,{GS_ITEMS_FIRST}", f"items_fx_gs{v}:; mov edx,[ebp+ecx+{at(a, 'km_gs0')}]",
            f"mov [ebp+ecx+{at(a, 'km_gsv', GS_ITEMS_END * v)}],edx; add ecx,4; cmp ecx,{GS_ITEMS_END}; jb items_fx_gs{v}")
    t_lea(a, "esi", "item_fx")
    a.raw("B9 " + _le(len(ITEM_FX)), "mov         ecx,%s" % _imm(len(ITEM_FX)))
    # esi = the entry, ecx = how many are left, ebx = the variant, edi = GameSettings
    d = "0x%08X" % (cell_std(a) - 8 * ROW_ITEM_CELL0 & 0xFFFFFFFF)
    ins(a, "items_fx_next:; xor ebx,ebx", "items_fx_var:; fld1",
        f"cmp [ebp+{at(a, 'km_var')}],0; je items_fx_f; fstp st(0)",     # (no race yet: the game's values)
        f"movzx edx,word [esi+4]; imul eax,ebx,{VAR_V}; add edx,eax; fild [ebp+edx+{at(a, 'km_var')}]",
        f"movzx edx,byte [esi+7]; fidiv word [ebp+edx*8+{d}]",            # the game's value is exactly 1
        "items_fx_f:",                                                   # st0 = f
        f"movzx edx,byte [esi+6]; mov eax,[esi]; cmp edx,{FX_GS_PUSH}; ja items_fx_km",
        f"fld [ebp+eax+{at(a, 'km_gs0')}]; test edx,edx; je items_fx_mul; fsub [ebp+{at(a, 'item_one')}]")
    assert (FX_GS_MUL, FX_GS_PUSH) == (0, 1)
    a.raw("DE C9", "fmulp       st(1),st")
    ins(a, f"fadd [ebp+{at(a, 'item_one')}]; jmp items_fx_gs", "items_fx_mul:")
    a.raw("DE C9", "fmulp       st(1),st")
    ins(a, "items_fx_gs:", f"imul edx,ebx,{GS_ITEMS_END}; add edx,eax; fst [ebp+edx+{at(a, 'km_gsv')}]",
        "test ebx,ebx; jne items_fx_gs_pop; fstp [edi+eax]; jmp items_fx_step",       # "Normal": the game's own too
        "items_fx_gs_pop:; fstp st(0); jmp items_fx_step",
        f"items_fx_km:; cmp edx,{FX_KM_MIN}; jne items_fx_km_len; fcom [ebp+{at(a, 'item_one')}]")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("9E", "sahf")
    ins(a, "jbe items_fx_lin; fstp st(0); fld1; jmp items_fx_lin",
        f"items_fx_km_len:; cmp edx,{FX_KM_LEN}; jne items_fx_lin; ftst")   # 0 %: never near enough
    fpu_flags(a, 0x40)
    ins(a, f"je items_fx_lin; fstp st(0); fld [ebp+{at(a, 'item_never')}]; jmp items_fx_store",
        "items_fx_lin:; fmul [esi+8]; fadd [esi+12]",
        "items_fx_store:; mov edx,ebx; shl edx,5; add edx,[esi]; fstp [ebp+edx+0x00000000]",
        f"items_fx_step:; inc ebx; cmp ebx,{VAR_MAX}; jb. items_fx_var; add esi,16; dec ecx; jne. items_fx_next; ret")

    # In place of the store of the hit time into car+268h (ITEM_HIT_SITES, esi = car+2Ch): the
    # time of the variant (km_hit), and what "Treffer" adds to the hit's animation for this
    # kart (km_hitadd of the kind -> km_hitleft; not for the X-Feld, which has none); not at 100 %, it also
    # ends the brake of an X-Feld that still runs (CAR_XFIELD). Keeps every register.
    left = tdisp(a, "km_hitleft")
    for _, kind, _ in ITEM_HIT_SITES:
        a.label("hit_t%d" % kind)
        a.raw("55", "push        ebp")
        a.call("tune_base")
        a.raw("50", "push        eax")
        # (the variant of the item that hit it: hit_var)
        ins(a, f"push ecx; mov ecx,[esi+{CAR_INDEX - 0x2C}]; movzx eax,byte [ebp+ecx+{at(a, 'km_hitv')}]; shl eax,5",
            # during a fall off the track: hit_fall, but for a race with the game's times (fall_t)
            f"cmp [esi+{CAR_ANIM - 0x2C}],{CAR_ANIM_DROP}; jne hit_t{kind}_own",
            f"cmp byte [ebp+ecx+{at(a, 'km_fall')}],{FALL_OWN}; jb hit_t{kind}_own", f"mov [esp+12],{HIT_FALL_ENDS[kind]}")
        if kind in HIT_ANIM:                               # its time as the drop's clock counts it (HOLE_ANIM_RATE)
            ins(a, f"mov ecx,[esi+{CAR_CHAR - 0x2C}]; fld [ebp+eax+{at(a, 'km_hitadd', 4 * kind)}]; fadd [ebp+{at(a, 'item_one')}]",
                f"fmul [ebp+ecx*4+{at(a, 'fall_hit_len', 4 * CHARS * (kind == PU_HOLE))}]")
        else:
            ins(a, f"fld [ebp+eax+{at(a, 'km_hit', 4 * kind)}]; fmul [ebp+{at(a, 'hole_rate')}]")
        ins(a, "jmp. hit_fall", f"hit_t{kind}_own:; mov byte [ebp+ecx+{at(a, 'km_fall')}],0; pop ecx")
        ins(a, f"push eax; mov eax,[ebp+eax+{at(a, 'km_hit', 4 * kind)}]")
        a.raw("89 86 3C 02 00 00", "mov         dword ptr [esi+0000023Ch],eax")
        ins(a, "pop eax")
        if kind in HIT_ANIM:
            a.raw("51", "push        ecx")
            ins(a, f"mov eax,[ebp+eax+{at(a, 'km_hitadd', 4 * kind)}]")
            a.raw("8B 8E " + _le(CAR_INDEX - 0x2C), "mov         ecx,dword ptr [esi+%08Xh]" % (CAR_INDEX - 0x2C))
            a.raw("89 84 8D " + _le(left), "mov         dword ptr [ebp+ecx*4+%08Xh],eax" % left)
            a.raw("59", "pop         ecx")
            a.raw("85 C0", "test        eax,eax")
            a.jcc_short("je", "hit_t%d_out" % kind)           # 100 %: as in the game
            a.raw("C6 86 %s 00" % _le(CAR_XFIELD - 0x2C), "mov         byte ptr [esi+%08Xh],0" % (CAR_XFIELD - 0x2C))
            a.label("hit_t%d_out" % kind)
        a.raw("58", "pop         eax")
        a.raw("5D", "pop         ebp")
        a.raw("C3", "ret")


    # A hit during a fall (model.fall_hit; HIT_FALL_ENDS): st0 = the hit's length on the drop's clock, esi = car+2Ch,
    # ebp = tune_T; the stack: ecx, eax, ebp, where the handler goes on. The drop runs on until the later of the two ends;
    # the kart loses its item as by the game's hit.
    ins(a, "hit_fall:; push ebx; push edi", f"mov ebx,[esi+{CAR_INDEX - 0x2C}]; mov byte [ebp+ebx+{at(a, 'km_fall')}],{FALL_HIT}",
        f"lea ebx,[ebp+ebx*4+{at(a, 'km_hitleft')}]; mov byte [esi+{CAR_XFIELD - 0x2C}],0",
        "sub esp,8; fstp [esp]", f"mov eax,[esi+{CAR_MODEL - 0x2C}]; lea ecx,[eax+0x94]; mov eax,[ecx]")
    a.raw("FF 50 08", "call        dword ptr [eax+8]")
    ins(a, f"fst [esp+4]; fsub [esi+{CAR_ANIM_T - 0x2C}]; fld [ebx]",                 # st1 = the rest of the animation
        "cmp [ebx],0; jl hit_fall_less; fmul [esp+4]")
    a.raw("D8 C1", "fadd        st,st(1)")
    ins(a, "jmp hit_fall_max", f"hit_fall_less:; fadd [ebp+{at(a, 'item_one')}]")
    a.raw("D8 C9", "fmul        st,st(1)")
    ins(a, "hit_fall_max:; fcom [esp]")                                         # st0 = the rest of the fall
    fpu_flags(a, 0x01)
    ins(a, "je hit_fall_rest; fstp st(0); fld [esp]", "hit_fall_rest:")          # the hit ends later
    a.raw("D8 D1", "fcom        st(1)")
    fpu_flags(a, 0x01)
    ins(a, "jne hit_fall_fast")
    a.raw("D8 E1", "fsub        st,st(1)")
    ins(a, "fdiv [esp+4]; jmp hit_fall_out", "hit_fall_fast:")
    a.raw("D8 F1", "fdiv        st,st(1)")
    ins(a, f"fsub [ebp+{at(a, 'item_one')}]", "hit_fall_out:; fstp [ebx]; fstp st(0); add esp,8",
        f"lea ecx,[esi-0x2C]; call {CAR_POWER_END}", f"or eax,-1; mov [esi+{CAR_HIT_ITEM - 0x2C}],eax; mov [esi+{CAR_HIT_ITEM - 0x28}],eax",
        f"mov [esi+{CAR_HIT_ITEM - 0x24}],0", "pop edi; pop ebx; pop ecx; pop eax; pop ebp; ret")


def hit_step_in(a):
    """The start of spin_step and hole_step (in place of ANIM_STEP: ecx = the car, [esp+4] = dt; `ret
    4`): ebp = tune_T, esi = the car, ebx = its km_hitleft; [esp] is then the length of the running
    animation (as ANIM_STEP asks for it), [esp+14h] dt. Flags: km_hitleft against 0."""
    left = tdisp(a, "km_hitleft")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("51", "push        ecx")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("8B 9E " + _le(CAR_INDEX), "mov         ebx,dword ptr [esi+%08Xh]" % CAR_INDEX)
    a.raw("8D 9C 9D " + _le(left), "lea         ebx,[ebp+ebx*4+%08Xh]" % left)
    a.raw("8B 86 " + _le(CAR_MODEL), "mov         eax,dword ptr [esi+%08Xh]" % CAR_MODEL)
    a.raw("8D 88 94 00 00 00", "lea         ecx,[eax+00000094h]")
    a.raw("8B 01", "mov         eax,dword ptr [ecx]")
    a.raw("FF 50 08", "call        dword ptr [eax+8]")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("83 3B 00", "cmp         dword ptr [ebx],0")           # a float: the sign as of an integer


def hit_step_game(a):                                     # ANIM_STEP with dt; al = 1 at the end
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ANIM_STEP)
    a.raw("84 C0", "test        al,al")


def hit_step_out(a):
    a.raw("59", "pop         ecx")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("5D", "pop         ebp")
    a.raw("C2 04 00", "ret         4")


def emit_items_hit(a):
    """"Treffer" of the hits that end with their animation (model.hit_step; what and why: ITEM_HIT_SITES
    in consts/extras.py): the steps of the animations 24 and 15, the drop off the track, the fall of a
    kart hit in a jump."""
    t_at = ("%s " + _le(CAR_ANIM_T), "dword ptr [esi+%08Xh]" % CAR_ANIM_T)
    a.label("spin_step")
    hit_step_in(a)
    a.jcc_short("jle", "spin_step_go")
    a.raw(t_at[0] % "D9 86", "fld         " + t_at[1])
    t_mem(a, "D8", 3, "spin_burned", "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "spin_step_go")                     # still in the air
    # part = dt x rest / (rest + left x length) with rest = length - t; left -= (dt - part) / length; dt = part
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    a.raw(t_at[0] % "D8 A6", "fsub        " + t_at[1])
    a.raw("D9 03", "fld         dword ptr [ebx]")
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw("D8 C1", "fadd        st,st(1)")
    a.raw("DE F9", "fdivp       st(1),st")
    a.raw("D8 4C 24 14", "fmul        dword ptr [esp+14h]")
    a.raw("D9 44 24 14", "fld         dword ptr [esp+14h]")
    a.raw("D8 E1", "fsub        st,st(1)")
    a.raw("D8 34 24", "fdiv        dword ptr [esp]")
    a.raw("D8 2B", "fsubr       dword ptr [ebx]")
    a.raw("D9 1B", "fstp        dword ptr [ebx]")
    a.raw("D9 5C 24 14", "fstp        dword ptr [esp+14h]")
    a.label("spin_step_go")
    hit_step_game(a)
    a.jcc_short("jne", "spin_step_out")
    a.raw("83 3B 00", "cmp         dword ptr [ebx],0")
    a.jcc_short("jge", "spin_step_out")
    a.raw("D9 03", "fld         dword ptr [ebx]")         # below 100 %: the end at length x (1 + left)
    t_mem(a, "D8", 0, "item_one", "fadd        dword ptr %s")
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw(t_at[0] % "D8 9E", "fcomp       " + t_at[1])
    fpu_flags(a, 0x41)
    a.raw("0F 95 C0", "setne       al")
    a.label("spin_step_out")
    hit_step_out(a)

    a.label("hole_step")
    hit_step_in(a)
    a.jcc_short("jge", "hole_step_go")
    a.raw("D9 03", "fld         dword ptr [ebx]")
    t_mem(a, "D8", 0, "item_one", "fadd        dword ptr %s")
    t_mem(a, "D8", 2, "item_pct", "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("je", "hole_step_fast")
    a.raw("DD D8", "fstp        st(0)")                   # 0 %: at its end at once
    a.raw("B0 01", "mov         al,1")
    a.jmp_short("hole_step_out")
    a.label("hole_step_fast")                             # dt / (1 + left)
    a.raw("D8 7C 24 14", "fdivr       dword ptr [esp+14h]")
    a.raw("D9 5C 24 14", "fstp        dword ptr [esp+14h]")
    a.label("hole_step_go")
    hit_step_game(a)
    a.jcc_short("je", "hole_step_out")
    a.raw("83 3B 00", "cmp         dword ptr [ebx],0")
    a.jcc_short("jle", "hole_step_out")
    a.raw("D9 44 24 14", "fld         dword ptr [esp+14h]")     # the end: stay there for the added time
    a.raw("D8 34 24", "fdiv        dword ptr [esp]")
    a.raw("D8 2B", "fsubr       dword ptr [ebx]")
    a.raw("D9 1B", "fstp        dword ptr [ebx]")
    a.raw("83 3B 00", "cmp         dword ptr [ebx],0")
    a.raw("0F 9E C0", "setle       al")
    a.label("hole_step_out")
    hit_step_out(a)

    # In place of the play of the hole's hit sound (HOLE_SND_SITE: edi = the sound, esi = car+2Ch): the
    # play, and with "Treffer" below 100 % (km_hitleft of this kart < 0, hit_t5 wrote it) the sound and
    # the part of its sample to skip for snd_skip. Clobbers eax, ecx, edx (as the play does).
    left = tdisp(a, "km_hitleft")
    a.label("hole_snd")
    a.raw("8B 17", "mov         edx,dword ptr [edi]")
    a.raw("8B CF", "mov         ecx,edi")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 8E " + _le(CAR_INDEX - 0x2C), "mov         ecx,dword ptr [esi+%08Xh]" % (CAR_INDEX - 0x2C))
    a.raw("D9 84 8D " + _le(left), "fld         dword ptr [ebp+ecx*4+%08Xh]" % left)
    a.raw("D9 E4", "ftst")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "hole_snd_less")
    a.raw("DD D8", "fstp        st(0)")                   # 100 % and above: as in the game
    a.jmp_short("hole_snd_out")
    a.label("hole_snd_less")
    a.raw("D9 E0", "fchs")                                # 1 - f
    t_mem(a, "D8", 1, "hole_snd_k", "fmul        dword ptr %s")
    t_mem(a, "D9", 3, "km_sndk", "fstp        dword ptr %s")
    t_mem(a, "89", 7, "km_sndi", "mov         dword ptr %s,edi")
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("8B 41 20", "mov         eax,dword ptr [ecx+20h]")
    t_mem(a, "89", 0, "km_sndt", "mov         dword ptr %s,eax")
    a.label("hole_snd_out")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # In place of SND_VOICE_ORIG, the play of the voice that 0x489540 gave the sound esi (from 0): the play,
    # then for the sound of hole_snd, within HOLE_SND_LATE of its hit, the buffer's position at km_sndk of
    # its length (GetCaps, SetCurrentPosition). Clobbers eax, ecx, edx (as the play does).
    a.label("snd_skip")
    a.raw("8B 4E %02X" % SND_VOICE, "mov         ecx,dword ptr [esi+%s]" % _imm(SND_VOICE))
    a.raw("8B 01", "mov         eax,dword ptr [ecx]")
    a.raw("FF 50 04", "call        dword ptr [eax+4]")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mem(a, "3B", 6, "km_sndi", "cmp         esi,dword ptr %s")
    a.jcc_near("jne", "snd_skip_out")
    t_store(a, "km_sndi", 0)
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "snd_skip_out")
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")
    t_mem(a, "D8", 4, "km_sndt", "fsub        dword ptr %s")
    t_mem(a, "D8", 3, "hole_snd_late", "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "snd_skip_out")                      # too late: some other sound
    a.raw("8B 4E %02X" % SND_VOICE, "mov         ecx,dword ptr [esi+%s]" % _imm(SND_VOICE))
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "snd_skip_out")
    a.raw("8B 49 %02X" % VOICE_DSB, "mov         ecx,dword ptr [ecx+%s]" % _imm(VOICE_DSB))
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "snd_skip_out")
    a.raw("57", "push        edi")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("83 EC %02X" % DSBCAPS_SIZE, "sub         esp,%s" % _imm(DSBCAPS_SIZE))
    a.raw("C7 04 24 %s" % _le(DSBCAPS_SIZE), "mov         dword ptr [esp],%s" % _imm(DSBCAPS_SIZE))
    a.raw("54", "push        esp")
    a.raw("57", "push        edi")
    a.raw("8B 07", "mov         eax,dword ptr [edi]")
    a.raw("FF 50 %02X" % DSB_GETCAPS, "call        dword ptr [eax+%s]" % _imm(DSB_GETCAPS))
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "snd_skip_free")
    a.raw("DB 44 24 %02X" % DSBCAPS_BYTES, "fild        dword ptr [esp+%s]" % _imm(DSBCAPS_BYTES))
    t_mem(a, "D8", 1, "km_sndk", "fmul        dword ptr %s")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    a.raw("83 E0 FC", "and         eax,0FFFFFFFCh")       # whole frames (16 bit, mono or stereo)
    t_mem(a, "89", 0, "km_sndp", "mov         dword ptr %s,eax")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    a.raw("8B 0F", "mov         ecx,dword ptr [edi]")
    a.raw("FF 51 %02X" % DSB_SETPOS, "call        dword ptr [ecx+%s]" % _imm(DSB_SETPOS))
    a.label("snd_skip_free")
    a.raw("83 C4 %02X" % DSBCAPS_SIZE, "add         esp,%s" % _imm(DSBCAPS_SIZE))
    a.raw("5F", "pop         edi")
    a.label("snd_skip_out")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # The resets of this race (RESET_ROWS; at its start, items_on): km_reset in s, the game's (-1, 0, 0) but in a
    # championship. ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"reset_on:; mov [ebp+{at(a, 'km_reset')}],{_f32(-1.0)}; and [ebp+{at(a, 'km_reset', 4)}],0; and [ebp+{at(a, 'km_reset', 8)}],0")
    t_mov(a, "eax", GP_POINTER)
    ins(a, "test eax,eax; je reset_on_out; cmp [eax+28],1; je reset_on_champ; cmp [eax+28],3; jne reset_on_out",
        "reset_on_champ:; call reset_custom; je reset_on_out; xor ecx,ecx; push 10",
        f"reset_on_next:; fild [eax+ecx*4+{RESET_VALUES}]; fidiv [esp]; fstp [ebp+ecx*4+{at(a, 'km_reset')}]",
        f"inc ecx; cmp ecx,{len(RESET_ROWS)}; jb reset_on_next; pop ecx", "reset_on_out:; ret")

    # The gravity of "Strecke" (model.track_grav): eax = GameParameters -> ecx = its value in %, TRACK_GRAV_STD (0) for "Standard", a save without it,
    # a value outside the row and while the walkthrough has the tab closed. Keeps the other registers.
    t_grav = TRACK_GRAV_ROW
    ins(a, f"track_grav:; push {TOUR_CHARS}; call tour_open; jb track_grav_std; cmp [eax+{TRACK_GRAV_MARK}],{TRACK_GRAV_MAGIC}; jne track_grav_std",
        f"mov ecx,[eax+{TRACK_GRAV_VALUE}]; cmp ecx,{t_grav[1]}; jbe track_grav_out; track_grav_std:; xor ecx,ecx; track_grav_out:; ret")

    # Is a reset, the gravity or the number of laps not the game's (model.opp_custom)? eax = GameParameters. Returns "not equal" if one is, "equal" too while the
    # walkthrough has them closed or the save has none. Keeps every register.
    a.label("reset_custom")
    t_tour(a, TOUR_CHARS)
    ins(a, f"jb reset_custom_no; cmp [eax+{RESET_MARK}],{RESET_MAGIC}; jne reset_custom_no",
        *("cmp [eax+%d],%d; jne reset_custom_out" % (row_offset(row), std) for row, std in zip(TRACK_ROWS, TRACK_DEFAULTS) if row != ROW_TRACK_GRAV),
        "push ecx; call track_grav; test ecx,ecx; jne reset_custom_pop; call tv_count; test ecx,ecx; reset_custom_pop:; pop ecx",
        "reset_custom_out:; ret; reset_custom_no:; cmp esp,esp; ret")

    # The time of a drop in this race (esi = the car, ecx = its index, ebp = tune_T): st0 = km_hitleft for the wait of its kind
    # (km_fall: FALL_BORDER, FALL_KEY, else a fall; model.fall_left), 0 for the game's own time; eax = FALL_OWN when it has
    # one or an item of this race, of a variant that has a chance, hits with another "Treffer" than 100 %, else FALL_GAME.
    a.label("fall_own")
    ins(a, f"push edx; mov edx,{FALL_GAME}; xor eax,eax", "fall_own_var:")
    for _, kind, _ in ITEM_HIT_SITES:
        ins(a, f"cmp [ebp+eax+{at(a, 'km_var', VAR_W * kind + 4)}],0; je fall_own_std{kind}",
            f"cmp [ebp+eax+{at(a, 'km_var', var_field(kind, ITEM_CELLS.index((ITEM_COL_HIT, kind))))}],100; jne fall_own_items; fall_own_std{kind}:")
    ins(a, f"add eax,{VAR_V}; cmp eax,{VAR_V * VAR_MAX}; jb fall_own_var; jmp fall_own_value",
        f"fall_own_items:; mov edx,{FALL_OWN}", f"fall_own_value:; movzx eax,byte [ebp+ecx+{at(a, 'km_fall')}]; sub eax,{FALL_BORDER - 1}; jns fall_own_kind; xor eax,eax",
        f"fall_own_kind:; cmp [ebp+eax*4+{at(a, 'km_reset')}],0; jge fall_own_time; fldz; jmp fall_own_out",
        f"fall_own_time:; mov edx,[esi+{CAR_CHAR}]; fld [ebp+eax*4+{at(a, 'km_reset')}]; fmul [ebp+{at(a, 'hole_rate')}]",
        f"fdiv [ebp+edx*4+{at(a, 'fall_hit_len', 4 * CHARS)}]; fsub [ebp+{at(a, 'item_one')}]; mov edx,{FALL_OWN}",
        "fall_own_out:; mov eax,edx; pop edx; ret")

    # st0 = the time a hit of the kart still has to run, on the drop's clock (x HOLE_ANIM_RATE; 0 or less: none does): the brake
    # of an X-Feld (its timer ends every hit), else the animation 24 (model.hit_rest). esi = the car, ecx = its index,
    # ebp = tune_T. Clobbers edx.
    ins(a, "hit_rest:", f"cmp byte [esi+{CAR_XFIELD}],0; je hit_rest_anim; fld [esi+{CAR_HIT_T}]; fmul [ebp+{at(a, 'hole_rate')}]; ret",
        f"hit_rest_anim:; cmp [esi+{CAR_ANIM}],{CAR_ANIM_HIT}; jne hit_rest_none",
        f"mov edx,[esi+{CAR_CHAR}]; fld [ebp+ecx*4+{at(a, 'km_hitleft')}]; fadd [ebp+{at(a, 'item_one')}]; fmul [ebp+edx*4+{at(a, 'fall_hit_len')}]",
        f"fld [esi+{CAR_ANIM_T}]; fmul [ebp+{at(a, 'hole_rate')}]")
    a.raw("DE E9", "fsubp       st(1),st")
    ins(a, "ret; hit_rest_none:; fldz; ret")

    # In place of FALL_STORE (esi = the car, its animation still the one before): the game's 1 s, and the game's animation, which
    # the resets make run longer or shorter, as "Treffer" does for the Wurfloch's hit (hole_step): km_hitleft. A kart that
    # a hit holds falls until the later one of the two ends (model.hit_then_fall), but not after the reset key, which gets
    # a kart off an X-Feld's brake in the game too. With FALL_OWN it also ends that brake where it still runs, as
    # hit_t<kind> does (else its timer sets the kart back). Keeps every register.
    ins(a, "fall_t:; push ebp; call tune_base; push eax; push ecx; push edx", f"mov ecx,[esi+{CAR_INDEX}]",
        f"movzx edx,byte [ebp+ecx+{at(a, 'km_fall')}]; call fall_own; mov byte [ebp+ecx+{at(a, 'km_fall')}],al",
        f"cmp eax,{FALL_OWN}; jne. fall_t_store; cmp edx,{FALL_KEY}; je. fall_t_brake",
        "call hit_rest; ftst")
    fpu_flags(a, 0x41)
    ins(a, f"jne fall_t_free; mov byte [ebp+ecx+{at(a, 'km_fall')}],{FALL_HIT}",
        f"mov edx,[esi+{CAR_CHAR}]; fdiv [ebp+edx*4+{at(a, 'fall_hit_len', 4 * CHARS)}]; fsub [ebp+{at(a, 'item_one')}]")
    a.raw("D8 D1", "fcom        st(1)")
    fpu_flags(a, 0x01)
    ins(a, "jne fall_t_free")
    a.raw("DD D9", "fstp        st(1)")                        # the hit ends later
    ins(a, f"jmp fall_t_brake; fall_t_free:; fstp st(0); fall_t_brake:; mov byte [esi+{CAR_XFIELD}],0",
        f"fall_t_store:; fstp [ebp+ecx*4+{at(a, 'km_hitleft')}]; mov [esi+{CAR_HIT_T}],{_f32(1.0)}; pop edx; pop ecx; pop eax; pop ebp; ret")

    # In place of BORDER_ORIG (esi = the car, ecx = its contacts, edi = the highest kind of surface it touches, the flags of
    # cmp edi,4: equal = "reset car" at once): not equal too while a longer drop or one with a hit in it runs. A kart that a hit
    # holds falls instead until the hit is over, but in a race with the game's times (edi = 3: the surface of a fall, km_fall =
    # FALL_BORDER for fall_t). With a wait at the border (ROW_BORDER) every kart falls so. Keeps every other register.
    a.label("border_drop")
    a.raw(BORDER_ORIG, "mov         dword ptr [ecx+000002BCh],0")
    ins(a, "jne border_drop_out; push ebp; push eax; push ecx; push edx; call tune_base", f"mov ecx,[esi+{CAR_INDEX}]",
        f"cmp [esi+{CAR_ANIM}],{CAR_ANIM_DROP}; jne border_drop_hit",
        f"cmp byte [ebp+ecx+{at(a, 'km_fall')}],{FALL_HIT}; je border_drop_keep",
        f"cmp [ebp+ecx*4+{at(a, 'km_hitleft')}],0; jg border_drop_keep",
        f"cmp [ebp+{at(a, 'km_reset', 4)}],0; jne border_drop_keep",
        "border_drop_reset:; cmp edi,edi; jmp border_drop_pop",
        f"border_drop_hit:; cmp [esi+{CAR_STATE}],2; jne border_drop_reset; cmp [ebp+{at(a, 'km_reset', 4)}],0; jne border_drop_wait; call fall_own; fstp st(0); cmp eax,{FALL_OWN}; jne border_drop_reset",
        "call hit_rest; ftst; fstp st(0)")
    fpu_flags(a, 0x41)
    ins(a, f"jne border_drop_reset; border_drop_wait:; mov byte [ebp+ecx+{at(a, 'km_fall')}],{FALL_BORDER}; mov edi,3",
        "border_drop_keep:; test edi,edi", "border_drop_pop:; pop edx; pop ecx; pop eax; pop ebp", "border_drop_out:; ret")

    # In place of KEY_ORIG (esi+10h = the player's car, ebx = 0; what follows sends "respawn car"): with a wait (ROW_KEY) the
    # kart drops as in water and its end sets it back; while it does, or the game would refuse the key, or the kart
    # was just set back, nothing happens, nor while the key is still held from the drop it began (km_key). Clobbers eax, ecx, edx, edi, as the game's send does.
    a.label("key_reset")
    ins(a, f"push ebp; call tune_base; mov eax,[esi+16]; cmp [ebp+{at(a, 'km_reset', 8)}],0; je key_reset_game; test eax,eax; je key_reset_game",
        f"push esi; mov esi,eax; mov ecx,[esi+{CAR_INDEX}]")
    t_mov(a, "edx", CAR_MANAGER)
    ins(a, "mov edx,[edx+32]; push edx; fld [esp]", f"fsub [ebp+ecx*4+{at(a, 'km_key')}]; fstp [esp]; pop eax",
        f"cmp eax,{struct.unpack('<I', struct.pack('<f', KEY_HELD_S))[0]}; jb key_reset_held",     # (before it: a sign bit, above)
        f"cmp [esi+{CAR_STATE}],2; jne key_reset_skip; mov eax,[esi+{CAR_ANIM}]",
        *(f"cmp eax,{n}; je key_reset_skip" for n in KEY_BUSY), f"mov [ebp+ecx*4+{at(a, 'km_key')}],edx; call key_fall; jmp key_reset_skip",
        f"key_reset_held:; mov [ebp+ecx*4+{at(a, 'km_key')}],edx",
        "key_reset_skip:; pop esi; pop ebp; add esp,4")
    a.jmp(KEY_DONE)
    ins(a, "key_reset_game:; pop ebp; cmp eax,ebx; ret")

    # The car esi drops as in water (0x431B97..0x431C13): fall_t, the sound, the animation. ebp = tune_T. Clobbers eax, ecx, edx, edi.
    ins(a, f"key_fall:; mov ecx,[esi+{CAR_INDEX}]; mov byte [ebp+ecx+{at(a, 'km_fall')}],{FALL_KEY}; call fall_t",
        f"cmp byte [{SND_ON}],0; je key_fall_anim; push 1; push {SND_DROP}")
    a.call(SND_NAMES)
    ins(a, "mov ecx,eax")
    a.call(SND_FIND)
    ins(a, "mov edi,eax; test edi,edi; je key_fall_anim; mov edx,[edi]; lea eax,[esi+16]; push eax; mov ecx,edi")
    a.raw("FF 52 4C", "call        dword ptr [edx+4Ch]")
    ins(a, "mov eax,[edi]; mov ecx,edi")
    a.raw("FF 50 28", "call        dword ptr [eax+28h]")
    ins(a, f"key_fall_anim:; mov ecx,[esi+{CAR_MODEL}]; push 0; mov [esi+{CAR_ANIM}],{CAR_ANIM_DROP}; and [esi+{CAR_ANIM_T}],0; mov edx,[ecx]; push {CAR_ANIM_DROP}")
    a.raw("FF 52 50", "call        dword ptr [edx+50h]")
    ins(a, f"mov ecx,[esi+{CAR_MODEL}]; add ecx,148; mov eax,[ecx]; push [esi+{CAR_ANIM_T}]")
    a.raw("FF 10", "call        dword ptr [eax]")
    a.raw("C3", "ret")

    # In place of XFIELD_FLAG_ORIG (esi = car+2Ch): the brake of an X-Feld that hits, but not while a hit or a
    # fall of another length than the game's runs (km_hitleft): the brake's timer would end it. Keeps every register.
    a.label("xfield_flag")
    ins(a, "push ebp; push ecx; call tune_base", f"mov ecx,[esi+{CAR_INDEX - 0x2C}]",
        f"cmp [ebp+ecx*4+{at(a, 'km_hitleft')}],0", "je xfield_flag_on",
        f"mov ecx,[esi+{CAR_ANIM - 0x2C}]", f"cmp ecx,{CAR_ANIM_DROP}; je xfield_flag_out", f"cmp ecx,{CAR_ANIM_HIT}; je xfield_flag_out",
        "xfield_flag_on:")
    a.raw(XFIELD_FLAG_ORIG, "mov         byte ptr [esi+%08Xh],1" % (CAR_XFIELD - 0x2C))
    ins(a, "xfield_flag_out:; pop ecx; pop ebp; ret")

    # In place of HOLD_Y_SITES (esi = the car, eax = its velocity, edx = 0): y = 0, except for a fall
    # during a longer hit. Then the game's next instruction ([esp+34h] = 0). Keeps every register.
    a.label("hold_y")
    a.raw("83 BE %s %02X" % (_le(CAR_ANIM), CAR_ANIM_HIT), "cmp         dword ptr [esi+%08Xh],%s" % (CAR_ANIM, _imm(CAR_ANIM_HIT)))
    a.jcc_short("jne", "hold_y_0")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("51", "push        ecx")
    a.raw("8B 8E " + _le(CAR_INDEX), "mov         ecx,dword ptr [esi+%08Xh]" % CAR_INDEX)
    a.raw("83 BC 8D %s 00" % _le(left), "cmp         dword ptr [ebp+ecx*4+%08Xh],0" % left)
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.jcc_short("jle", "hold_y_0")
    a.raw("83 78 04 00", "cmp         dword ptr [eax+4],0")
    a.jcc_short("jl", "hold_y_keep")
    a.label("hold_y_0")
    a.raw("89 50 04", "mov         dword ptr [eax+4],edx")
    a.label("hold_y_keep")
    a.raw("C7 44 24 38 00 00 00 00", "mov         dword ptr [esp+38h],0")
    a.raw("C3", "ret")


def emit_items_life(a):
    """"Liegezeit" (#43 point 4): the birth time of a placed item (item_born) and the check in the
    updates of Wurfloch, Fakebox and X-Feld (life_<kind>, LIFE_HOOKS) that takes away an item older
    than km_life of its kind, the game's way."""
    # pu_create, behind spec_mark: the new element edi of kind ebx gets the race clock (CarManager
    # +20h, 0 without a race) at ITEM_BIRTH. ebp = tune_T. Keeps every register.
    a.label("item_born")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("33 C0", "xor         eax,eax")
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "item_born_set")
    a.raw("8B 41 20", "mov         eax,dword ptr [ecx+20h]")
    a.label("item_born_set")
    for kind in sorted(ITEM_FACTOR):                         # all five: the Glibberkugel's grace asks it too
        off = ITEM_FACTOR[kind] + ITEM_BIRTH
        a.raw("83 FB %02X" % kind, "cmp         ebx,%s" % _imm(kind))
        a.jcc_short("jne", "item_born_not%d" % kind)
        if off < 0x80:
            a.raw("89 47 %02X" % off, "mov         dword ptr [edi+%s],eax" % _imm(off))
        else:                                               # the Lenkrakete's
            a.raw("89 87 " + _le(off), "mov         dword ptr [edi+%08Xh],eax" % off)
        a.label("item_born_not%d" % kind)
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # Is the element ecx of kind eax too old? edx = its birth time (the address). Only while it is
    # armed (+44h) and its kind has a "Liegezeit" (km_life > 0): the race clock - the birth time >=
    # km_life. Returns eax = 1 (take it away) or 0; keeps the other registers.
    life = a.later("km_life")                             # ([edx-8]: the element's variant)
    assert ITEM_BIRTH == 8
    a.label("life_check")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("80 79 %02X 00" % ITEM_ARMED, "cmp         byte ptr [ecx+%s],0" % _imm(ITEM_ARMED))
    a.jcc_short("je", "life_check_no")
    d = tdisp(a, life)
    ins(a, f"push ecx; mov ecx,eax; mov eax,[edx-8]; call var_clamp; lea eax,[ecx+eax*8]; pop ecx")
    a.raw("83 BC 85 %s 00" % _le(d), "cmp         dword ptr [ebp+eax*4+%08Xh],0" % d)
    a.jcc_short("je", "life_check_no")
    a.raw("51", "push        ecx")
    t_mov(a, "ecx", CAR_MANAGER)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "life_check_none")
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")
    a.raw("D8 22", "fsub        dword ptr [edx]")
    a.raw("D8 9C 85 " + _le(d), "fcomp       dword ptr [ebp+eax*4+%08Xh]" % d)
    a.raw("59", "pop         ecx")
    fpu_flags(a, 0x01)
    a.jcc_short("jne", "life_check_no")                   # younger
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")
    a.label("life_check_none")
    a.raw("59", "pop         ecx")
    a.label("life_check_no")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # The element edi goes: its PU_TAB entry too (pu_box reads player 1's Fakeboxes there, the hits
    # look them up). ebp = tune_T. Clobbers eax, ecx.
    a.label("life_unlist")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("pu_find")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "life_unlist_done")
    a.raw("C7 00 00 00 00 00", "mov         dword ptr [eax],0")
    a.label("life_unlist_done")
    a.raw("C3", "ret")

    # On the first bytes of each kind's update (LIFE_HOOKS; ecx = the element, [esp+4] = dt; eax and
    # edx are free there): a Fakebox or an X-Feld too old posts "delete game element" and clears
    # +44h as its hit does, and the update returns (ret 4); a Wurfloch too old closes the game's
    # way (+44h = 0, +48h = LIFE_HOLE_CLOSE: the sound, the shrink, its own delete) and the update
    # runs on.
    for kind, va, orig, back in LIFE_HOOKS:
        off = ITEM_FACTOR[kind] + ITEM_BIRTH
        a.label("life_%d" % kind)
        a.raw("B8 " + _le(kind), "mov         eax,%s" % _imm(kind))
        a.raw("8D 51 %02X" % off, "lea         edx,[ecx+%s]" % _imm(off))
        a.call("life_check")
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("jne", "life_%d_old" % kind)
        a.label("life_%d_run" % kind)
        for hexb, text in orig:
            a.raw(hexb, text)
        a.jmp(back)
        a.label("life_%d_old" % kind)
        a.raw("60", "pushad")
        a.raw("8B F9", "mov         edi,ecx")
        a.call("tune_base")
        a.call("life_unlist")
        if kind == PU_HOLE:
            a.raw("61", "popad")
            a.raw("C6 41 %02X 00" % ITEM_ARMED, "mov         byte ptr [ecx+%s],0" % _imm(ITEM_ARMED))
            a.raw("C7 41 %02X %s" % (HOLE_CLOSE, _le(_f32(LIFE_HOLE_CLOSE))),
                  "mov         dword ptr [ecx+%s],%s" % (_imm(HOLE_CLOSE), _imm(_f32(LIFE_HOLE_CLOSE))))
            a.jmp_short("life_%d_run" % kind)
            continue
        a.call(GAME_ELEMENTS)
        a.raw("8B 70 04", "mov         esi,dword ptr [eax+4]")
        a.raw("57", "push        edi")
        t_lea(a, "eax", STR_DELETE_ELEMENT)
        a.raw("50", "push        eax")
        a.call(MSG_NAME)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(MSG_ID)
        a.raw("50", "push        eax")
        a.raw("56", "push        esi")
        a.call(MSG_NAME)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(MSG_SEND)
        a.raw("C6 47 %02X 00" % ITEM_ARMED, "mov         byte ptr [edi+%s],0" % _imm(ITEM_ARMED))
        a.raw("61", "popad")
        a.raw("C2 04 00", "ret         4")


def emit_ball_room(a):
    """A Glibberkugel only when the physics world has a free body slot (#16 / #43: many balls at once
    with 50 karts crashed at 0x4D31F7), and with BALL_RESERVE or fewer free the oldest live ball ends
    the game's way. On BALL_ROOM_HOOK (ebx = the message, eax = the id of a "create glibber ball"
    message, edi = the world; eax, ecx and edx are free there)."""
    a.label("ball_room")
    a.raw("3B D8", "cmp         ebx,eax")
    a.jcc_near("jne", BALL_NONE)
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", PHYS_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ball_room_make")
    a.raw("8B 40 04", "mov         eax,dword ptr [eax+4]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ball_room_make")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ball_room_make")
    # the used slots below the slot count (bits beyond it never count, as in 0x4D23B0)
    a.raw("56", "push        esi")
    a.raw("53", "push        ebx")
    a.raw("8B 70 %02X" % BODY_TAB_BITS, "mov         esi,dword ptr [eax+%s]" % _imm(BODY_TAB_BITS))
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("33 D2", "xor         edx,edx")
    a.label("ball_room_count")
    a.raw("3B 48 %02X" % BODY_TAB_MAX, "cmp         ecx,dword ptr [eax+%s]" % _imm(BODY_TAB_MAX))
    a.jcc_short("jae", "ball_room_free")
    a.raw("0F A3 0E", "bt          dword ptr [esi],ecx")
    a.raw("83 D2 00", "adc         edx,0")
    a.raw("41", "inc         ecx")
    a.jmp_short("ball_room_count")
    a.label("ball_room_free")
    a.raw("2B CA", "sub         ecx,edx")                          # the free slots
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jle", "ball_room_none")
    a.raw("83 F9 %02X" % BALL_RESERVE, "cmp         ecx,%s" % _imm(BALL_RESERVE))
    a.jcc_short("ja", "ball_room_yes")
    # few left: the oldest ball that is armed and not ending yet ends at its next update
    a.raw("8B 77 %02X" % (ELEMENTS + 4), "mov         esi,dword ptr [edi+%s]" % _imm(ELEMENTS + 4))
    a.raw("8B 5F %02X" % (ELEMENTS + 8), "mov         ebx,dword ptr [edi+%s]" % _imm(ELEMENTS + 8))
    t_lea(a, "edx", BALL_VTABLE)
    a.label("ball_room_walk")
    a.raw("3B F3", "cmp         esi,ebx")
    a.jcc_short("jae", "ball_room_yes")
    a.raw("8B 0E", "mov         ecx,dword ptr [esi]")
    a.raw("83 C6 04", "add         esi,4")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "ball_room_walk")
    a.raw("39 11", "cmp         dword ptr [ecx],edx")
    a.jcc_short("jne", "ball_room_walk")
    a.raw("80 79 %02X 00" % ITEM_ARMED, "cmp         byte ptr [ecx+%s],0" % _imm(ITEM_ARMED))
    a.jcc_short("je", "ball_room_walk")
    gone = _f32(BALL_GONE_AGE)
    a.raw("81 79 %02X %s" % (BALL_AGE, _le(gone)), "cmp         dword ptr [ecx+%s],%s" % (_imm(BALL_AGE), _imm(gone)))
    a.jcc_short("jae", "ball_room_walk")                       # already ending (ages are >= 0)
    a.raw("C7 41 %02X %s" % (BALL_AGE, _le(gone)), "mov         dword ptr [ecx+%s],%s" % (_imm(BALL_AGE), _imm(gone)))
    a.label("ball_room_yes")
    a.raw("5B", "pop         ebx")
    a.raw("5E", "pop         esi")
    a.label("ball_room_make")
    a.raw("5D", "pop         ebp")
    a.jmp(BALL_MAKE)
    a.label("ball_room_none")
    a.raw("5B", "pop         ebx")
    a.raw("5E", "pop         esi")
    a.raw("5D", "pop         ebp")
    a.jmp(BALL_NONE)
