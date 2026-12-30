"""The entries of the preset lists of "Fahrer" and "Items" and their eight own slots (user 2026-12-19):
where an entry's values are, which one the values equal now, choose, save, clear and reset
(emit_list_slots, model.list_match); the old single "Eigene" of a save becomes slot 1
(emit_lists_defaults, model.list_migrate); the slot routines of the list whose edit page is open, the
tuning class among them (emit_slot_dispatch: the buttons, the question and the name page are shared).
"""
from types import SimpleNamespace

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at as addr, ins

# Per list: prefix of its routines, the values (dwords) and their number, the table of the built-in
# presets, the own slots, the number behind the built-in ones, the entry of a new save, the dwords of
# the chosen entry and of the one copied last, the names' first text, and for lists_defaults the kept
# values of the old "Eigene": (address, number, bytes each, sign-extended). WORDS: the values in the slot itself; "Items"
# has one more, which sits apart (ITML_MORE).
FIGL_SLOT_LIST = SimpleNamespace(
    p="figl", VALUES=CHAR_TEMPO_VALUES, COUNT=CHARS_PRESET_ROWS, presets="chars_presets", SLOTS=FIGL_SLOTS,
    N=FIGL_N, STD=CHARS_STD, PRESET=CHARS_PRESET_VALUE, LAST=FIGL_LAST, NAME0=TXT_FIGL_NAME0,
    OLD=((CHARS_OWN_VALUES, CHARS_OWN_N, 2), (CHARS_OWN2, CHARS_OWN2_N, 1)), WORDS=CHARS_PRESET_ROWS)
ITML_SLOT_LIST = SimpleNamespace(
    p="itml", VALUES=ITEM_CELL_VALUES, COUNT=len(ITEM_CELLS), presets="item_presets", SLOTS=ITML_SLOTS,
    N=ITML_N, STD=ITEMS_STD, PRESET=ITEM_PRESET_VALUE, LAST=ITML_LAST, NAME0=TXT_ITML_NAME0,
    OLD=((ITEM_OWN_VALUES, ITEM_CELLS_36, 4),), WORDS=ITEM_CELLS_36)
SLOT_LISTS = (FIGL_SLOT_LIST, ITML_SLOT_LIST)
assert all(sum(n for _, n, _ in L.OLD) == L.WORDS for L in SLOT_LISTS)


def slot_addr(a, L):
    """edi = the address of own slot eax (0..7). ebx = GameParameters."""
    a.raw("6B F8 %02X" % LIST_SLOT, "imul        edi,eax,%s" % _imm(LIST_SLOT))
    a.raw("8D BC 3B " + _le(L.SLOTS), "lea         edi,[ebx+edi+%08Xh]" % L.SLOTS)


def emit_list_slots(a, L):
    """The entries of one list. ebx = GameParameters and ebp = tune_T everywhere unless it says so."""
    p = L.p
    # Where are the values (words) of entry eax? Returns edi = the address; "equal" if there is no such
    # entry: "Geändert", an empty own slot, a number of no entry. Keeps the other registers.
    a.label(p + "_ptr")
    if p == "itml":                               # one with variants: none while these are not open
        ins(a, f"cmp eax,{ITEMS_VAR0}; jb itml_ptr_open; cmp eax,{ITML_N}; jae itml_ptr_open; push eax; mov eax,ebx; call vars_on; pop eax",
            "jne. itml_ptr_none", "itml_ptr_open:")
    a.raw("83 F8 %02X" % L.N, "cmp         eax,%s" % _imm(L.N))
    a.jcc_short("jae", p + "_ptr_own")
    disp = tdisp(a, L.presets) - 2 * L.COUNT & 0xFFFFFFFF
    a.raw("6B F8 %02X" % (2 * L.COUNT), "imul        edi,eax,%s" % _imm(2 * L.COUNT))
    a.raw("8D BC 3D " + _le(disp), "lea         edi,[ebp+edi+%08Xh]" % disp)
    a.raw("85 C0", "test        eax,eax")
    a.raw("C3", "ret")
    a.label(p + "_ptr_own")
    a.raw("8D 78 %02X" % (-LIST_OWN0 & 0xFF), "lea         edi,[eax-%s]" % _imm(LIST_OWN0))
    a.raw("83 FF %02X" % LIST_SLOTS, "cmp         edi,%s" % _imm(LIST_SLOTS))
    a.jcc_short("jae", p + "_ptr_none")
    a.raw("6B FF %02X" % LIST_SLOT, "imul        edi,edi,%s" % _imm(LIST_SLOT))
    a.raw("8D BC 3B " + _le(L.SLOTS), "lea         edi,[ebx+edi+%08Xh]" % L.SLOTS)
    a.raw("66 83 7F %02X 00" % LIST_FILLED, "cmp         word ptr [edi+%s],0" % _imm(LIST_FILLED))
    if p == "itml":                               # its words and the one that sits apart, put together in km_itmlown
        own = addr(a, "km_itmlown")
        ins(a, f"je itml_ptr_out; push esi; push ecx; mov esi,edi; lea edi,[ebp+{own}]; mov ecx,{L.WORDS // 2}; rep movsd",
            f"movzx ecx,word [ebx+eax*2+{ITML_MORE - 2 * LIST_OWN0}]; xor ecx,{ITML_MORE_STD}; mov [ebp+{addr(a, 'km_itmlown', 2 * L.WORDS)}],ecx",
            f"pop ecx; pop esi; lea edi,[ebp+{own}]; test esp,esp", "itml_ptr_out:")
    a.raw("C3", "ret")
    a.label(p + "_ptr_none")
    a.raw("3B C0", "cmp         eax,eax")
    a.raw("C3", "ret")

    # Do the words at edi, those of entry eax, and the values agree? Returns "equal" if they do. Clobbers ecx, edx.
    a.label(p + "_equal")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label(p + "_equal_next")
    a.raw("0F BF 14 4F", "movsx       edx,word ptr [edi+ecx*2]")
    a.raw("3B 94 8B " + _le(L.VALUES), "cmp         edx,dword ptr [ebx+ecx*4+%08Xh]" % L.VALUES)
    a.jcc_short("jne", p + "_equal_done")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % L.COUNT, "cmp         ecx,%s" % _imm(L.COUNT))
    a.jcc_short("jb", p + "_equal_next")
    if p == "itml":                               # ... and the variants of the items (eax = the entry)
        a.jmp("vars_equal")
    a.label(p + "_equal_done")                    # (after the last value the count compares "equal")
    a.raw("C3", "ret")

    # The values into the words at edi (an own slot; "Items": without the last one, itml_more). Clobbers eax, ecx.
    a.label(p + "_copy")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label(p + "_copy_next")
    a.raw("8B 84 8B " + _le(L.VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % L.VALUES)
    a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % L.WORDS, "cmp         ecx,%s" % _imm(L.WORDS))
    a.jcc_short("jb", p + "_copy_next")
    a.raw("C3", "ret")

    # Entry eax is chosen: its values into the rows; it is the one the values equal now and the base of
    # later changes. Nothing for an entry without values. Keeps every register.
    a.label(p + "_choose")
    a.raw("60", "pushad")
    a.call(p + "_ptr")
    a.jcc_short("je", p + "_choose_out")
    a.raw("89 83 " + _le(L.LAST), "mov         dword ptr [ebx+%08Xh],eax" % L.LAST)
    a.raw("89 83 " + _le(L.PRESET), "mov         dword ptr [ebx+%08Xh],eax" % L.PRESET)
    if p == "itml":
        a.call("vars_choose")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label(p + "_choose_next")
    a.raw("0F BF 04 4F", "movsx       eax,word ptr [edi+ecx*2]")
    a.raw("89 84 8B " + _le(L.VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],eax" % L.VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % L.COUNT, "cmp         ecx,%s" % _imm(L.COUNT))
    a.jcc_short("jb", p + "_choose_next")
    a.label(p + "_choose_out")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Which entry do the values equal (model.list_match)? The one copied last if it still does, else the
    # first built-in one, else the first own slot, else 0 ("Geändert"): the chosen entry of the list.
    # Returns eax = it. Keeps the other registers.
    a.label(p + "_match")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("57", "push        edi")
    a.raw("8B 83 " + _le(L.LAST), "mov         eax,dword ptr [ebx+%08Xh]" % L.LAST)
    a.call(p + "_ptr")
    a.jcc_short("je", p + "_match_scan")
    a.call(p + "_equal")
    a.jcc_short("je", p + "_match_done")
    a.label(p + "_match_scan")
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.label(p + "_match_next")
    a.call(p + "_ptr")
    a.jcc_short("je", p + "_match_skip")
    a.call(p + "_equal")
    a.jcc_short("je", p + "_match_done")
    a.label(p + "_match_skip")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % L.N, "cmp         eax,%s" % _imm(L.N))
    a.jcc_short("jne", p + "_match_go")
    a.raw("B8 " + _le(LIST_OWN0), "mov         eax,%s" % _imm(LIST_OWN0))
    a.label(p + "_match_go")
    a.raw("83 F8 %02X" % LIST_ALL, "cmp         eax,%s" % _imm(LIST_ALL))
    a.jcc_short("jb", p + "_match_next")
    a.raw("33 C0", "xor         eax,eax")
    a.label(p + "_match_done")
    a.raw("89 83 " + _le(L.PRESET), "mov         dword ptr [ebx+%08Xh],eax" % L.PRESET)
    a.raw("5F", "pop         edi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # The name of entry eax (its text, or the own slot's) into edx (20h bytes or more); _slot_name: of
    # own slot eax, "Eigene N" without one. Only ebp is needed. Clobbers eax, ecx, edx.
    a.label(p + "_name")
    a.raw("83 F8 %02X" % LIST_OWN0, "cmp         eax,%s" % _imm(LIST_OWN0))
    a.jcc_short("jae", p + "_name_own")
    a.raw("05 " + _le(L.NAME0), "add         eax,%s" % _imm(L.NAME0))
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C3", "ret")
    a.label(p + "_name_own")
    a.raw("83 E8 %02X" % LIST_OWN0, "sub         eax,%s" % _imm(LIST_OWN0))
    a.label(p + "_slot_name")
    a.call(p + "_name_ptr")
    a.raw("80 39 00", "cmp         byte ptr [ecx],0")
    a.jcc_near("je", "own_name_default")
    a.jmp("own_name_copy")
    # ecx = where the name of own slot eax is. Keeps the other registers.
    a.label(p + "_name_ptr")
    t_mov(a, "ecx", GP_POINTER)
    a.raw("50", "push        eax")
    a.raw("6B C0 %02X" % LIST_SLOT, "imul        eax,eax,%s" % _imm(LIST_SLOT))
    d = L.SLOTS + LIST_NAME
    a.raw("8D 8C 01 " + _le(d), "lea         ecx,[ecx+eax+%08Xh]" % d)
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The entry the values came from (the base of "(geändert)", "Speichern", "Zurücksetzen"): the one
    # copied last, "Standard" when it is gone. Returns eax. Keeps the other registers.
    a.label(p + "_base")
    a.raw("57", "push        edi")
    a.raw("8B 83 " + _le(L.LAST), "mov         eax,dword ptr [ebx+%08Xh]" % L.LAST)
    a.call(p + "_ptr")
    a.jcc_short("jne", p + "_base_done")
    a.raw("B8 " + _le(L.STD), "mov         eax,%s" % _imm(L.STD))
    a.label(p + "_base_done")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # As edit_own, own_free, own_store, own_clear, own_reset, own_base_name of the tuning class: is the
    # base an own slot (eax = it, or -1, and the flags of test eax,eax); the first empty slot (the same);
    # the values into slot OWN_CUR; that slot empty; the base's values back; the base's name into edx.
    a.label(p + "_own")
    a.call(p + "_base")
    a.raw("83 F8 %02X" % LIST_OWN0, "cmp         eax,%s" % _imm(LIST_OWN0))
    a.jcc_short("jae", p + "_own_slot")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.raw("C3", "ret")
    a.label(p + "_own_slot")
    a.raw("83 E8 %02X" % LIST_OWN0, "sub         eax,%s" % _imm(LIST_OWN0))
    a.raw("C3", "ret")
    a.label(p + "_free")
    a.raw("57", "push        edi")
    a.raw("B8 " + _le(LIST_OWN0), "mov         eax,%s" % _imm(LIST_OWN0))
    a.label(p + "_free_next")
    a.call(p + "_ptr")
    a.jcc_short("je", p + "_free_found")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % LIST_ALL, "cmp         eax,%s" % _imm(LIST_ALL))
    a.jcc_short("jb", p + "_free_next")
    a.raw("B8 " + _le(LIST_OWN0 - 1), "mov         eax,%s" % _imm(LIST_OWN0 - 1))   # none: -1
    a.label(p + "_free_found")
    a.raw("5F", "pop         edi")
    a.raw("83 E8 %02X" % LIST_OWN0, "sub         eax,%s" % _imm(LIST_OWN0))
    a.raw("C3", "ret")
    a.label(p + "_store")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("50", "push        eax")
    slot_addr(a, L)
    a.call(p + "_copy")
    a.raw("66 C7 47 %02X 01 00" % LIST_FILLED, "mov         word ptr [edi+%s],1" % _imm(LIST_FILLED))
    a.raw("58", "pop         eax")
    a.raw("83 C0 %02X" % LIST_OWN0, "add         eax,%s" % _imm(LIST_OWN0))
    if p == "itml":
        ins(a, f"mov ecx,[ebx+{L.VALUES + 4 * L.WORDS}]; xor ecx,{ITML_MORE_STD}; mov word [ebx+eax*2+{ITML_MORE - 2 * LIST_OWN0}],ecx")
        a.call("vars_store")
    a.raw("89 83 " + _le(L.LAST), "mov         dword ptr [ebx+%08Xh],eax" % L.LAST)
    a.raw("89 83 " + _le(L.PRESET), "mov         dword ptr [ebx+%08Xh],eax" % L.PRESET)
    a.raw("C3", "ret")
    a.label(p + "_clear")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    slot_addr(a, L)
    if p == "itml":
        a.raw("83 C0 %02X" % LIST_OWN0, "add         eax,%s" % _imm(LIST_OWN0))
        a.call("vars_clear")
        ins(a, f"mov word [ebx+eax*2+{ITML_MORE - 2 * LIST_OWN0}],0")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le(LIST_SLOT // 2), "mov         ecx,%s" % _imm(LIST_SLOT // 2))
    a.raw("66 F3 AB", "rep stos    word ptr es:[edi]")
    a.raw("C7 83 %s %s" % (_le(L.LAST), _le(L.STD)), "mov         dword ptr [ebx+%08Xh],%s" % (L.LAST, _imm(L.STD)))
    a.jmp(p + "_match")                           # the values stay ("Geändert")
    a.label(p + "_reset")
    a.call(p + "_base")
    a.jmp(p + "_choose")
    a.label(p + "_base_name")
    a.call(p + "_base")
    a.jmp(p + "_name")

    # Before "Bearbeiten": the chosen entry is the base. Changed values of an own slot can only come from an older
    # patch or a game closed on the edit page: their base becomes "Standard", or leaving the page would store
    # them in the slot (edit_leave). Clobbers eax.
    a.label(p + "_detach")
    ins(a, f"call {p}_match; test eax,eax; jne {p}_detach_set; call {p}_base; cmp eax,{LIST_OWN0}; jb {p}_detach_done; mov eax,{L.STD}",
        f"{p}_detach_set:; mov [ebx+{L.LAST}],eax", f"{p}_detach_done:; ret")

    # The edit page's title (as edit_title_text): the chosen entry's name, or the base's with
    # "(geändert)"; an own slot's always has its own name. edx = buffer (100h bytes). Only ebp is needed. Clobbers eax, ecx, edx.
    a.label(p + "_title")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B FA", "mov         edi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 EC 7C", "sub         esp,7Ch")      # edit_title_text's frame
    ins(a, f"mov edx,esp; call {p}_base; cmp eax,{LIST_OWN0}; jb {p}_title_builtin; cmp eax,[ebx+{L.PRESET}]; jne {p}_title_changed",
        f"{p}_title_builtin:")
    a.raw("8B 83 " + _le(L.PRESET), "mov         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.raw("8B D4", "mov         edx,esp")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", p + "_title_changed")
    a.call(p + "_name")
    a.jmp("edit_title_name")
    a.label(p + "_title_changed")
    a.call(p + "_base_name")
    a.jmp("edit_title_add")


def emit_builtin_n(a):
    """How many built-in presets a list has (figl_n, itml_n): eax. ebx = GameParameters. Keeps the other registers."""
    ins(a, f"figl_n:; mov eax,{FIGL_N - 1}; ret", "itml_n:; mov eax,ebx; call vars_on",
        f"mov eax,{ITML_N - 1}; je itml_n_out; mov eax,{ITEMS_VAR0 - 1}; itml_n_out:; ret")


def emit_lists_changed(a):
    """The chosen entries follow the values (lists_changed)."""
    # After a new value in row edi (tune_step): which entry of its list do the values equal now?
    # ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("lists_changed")
    a.raw("50", "push        eax")
    a.raw("83 FF %02X" % ROW_CHAR_TEMPO, "cmp         edi,%s" % _imm(ROW_CHAR_TEMPO))
    a.jcc_short("jb", "lists_changed_done")
    a.raw("83 FF %02X" % ROW_CHAR_STR, "cmp         edi,%s" % _imm(ROW_CHAR_STR))    # "Stärke": in the size's dword
    a.jcc_short("jae", "lists_changed_chars")
    a.raw("83 FF %02X" % ROW_LAST, "cmp         edi,%s" % _imm(ROW_LAST))
    a.jcc_short("ja", "lists_changed_items")
    a.label("lists_changed_chars")
    a.call("figl_match")
    a.jmp_short("lists_changed_done")
    a.label("lists_changed_items")
    a.raw("83 FF %02X" % ROW_ITEM_CELL0, "cmp         edi,%s" % _imm(ROW_ITEM_CELL0))
    a.jcc_short("jb", "lists_changed_done")
    a.raw("83 FF %02X" % ROW_VALUE_LAST, "cmp         edi,%s" % _imm(ROW_VALUE_LAST))
    a.jcc_short("ja", "lists_changed_done")
    a.call("itml_match")
    a.label("lists_changed_done")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")


def emit_lists_defaults(a):
    """The own slots of both lists in settings.dat: empty ones and the old "Eigene" as slot 1
    (lists_defaults, model.list_migrate)."""
    # From tune_defaults, behind the conversions of both lists' values. eax = GameParameters,
    # ebp = tune_T. A save without LIST_MARK: empty slots; the own values (the rows while "Eigene" was
    # chosen, else the kept ones) become slot 1 unless they are "Standard"; a chosen "Eigene" stays
    # chosen as that slot (or as "Standard"). With the mark: a chosen entry that is none is looked up, and
    # "Riesen" and "Zwerge" get the values they have now (model.list_again).
    # Keeps every register.
    a.label("lists_defaults")
    a.raw("60", "pushad")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("81 BB %s %s" % (_le(LIST_MARK), _le(LIST_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (LIST_MARK, _imm(LIST_MAGIC)))
    a.jcc_near("je", "lists_defaults_check")
    a.raw("8D BB " + _le(LIST_BASE), "lea         edi,[ebx+%08Xh]" % LIST_BASE)
    a.raw("33 C0", "xor         eax,eax")
    n = (LIST_END - LIST_BASE) // 4
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("89 83 " + _le(OWN_LIST), "mov         dword ptr [ebx+%08Xh],eax" % OWN_LIST)
    for L in SLOT_LISTS:
        lab = "lists_defaults_" + L.p
        a.raw("8D BB " + _le(L.SLOTS), "lea         edi,[ebx+%08Xh]" % L.SLOTS)      # slot 1
        a.raw("83 BB %s 00" % _le(L.PRESET), "cmp         dword ptr [ebx+%08Xh],0" % L.PRESET)
        a.jcc_short("jne", lab + "_kept")
        a.call(L.p + "_copy")                     # "Eigene" chosen: the rows
        a.jmp_short(lab + "_std")
        a.label(lab + "_kept")                    # a preset chosen: the kept ones
        at = 0
        for k, (off, count, size) in enumerate(L.OLD):
            a.raw("33 C9", "xor         ecx,ecx")
            a.label("%s_kept%d" % (lab, k))
            if size == 1:
                a.raw("0F B6 84 0B " + _le(off), "movzx       eax,byte ptr [ebx+ecx+%08Xh]" % off)
            elif size == 2:
                a.raw("66 8B 84 4B " + _le(off), "mov         ax,word ptr [ebx+ecx*2+%08Xh]" % off)
            else:
                a.raw("8B 84 8B " + _le(off), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % off)
            if at:
                a.raw("66 89 44 4F %02X" % at, "mov         word ptr [edi+ecx*2+%s],ax" % _imm(at))
            else:
                a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
            a.raw("41", "inc         ecx")
            a.raw("83 F9 %02X" % count, "cmp         ecx,%s" % _imm(count))
            a.jcc_short("jb", "%s_kept%d" % (lab, k))
            at += 2 * count
        a.label(lab + "_std")
        a.raw("8B F7", "mov         esi,edi")
        a.raw("57", "push        edi")
        a.raw("B8 " + _le(L.STD), "mov         eax,%s" % _imm(L.STD))
        a.call(L.p + "_ptr")
        a.raw("B9 " + _le(L.WORDS), "mov         ecx,%s" % _imm(L.WORDS))
        a.raw("66 F3 A7", "repe cmps   word ptr [esi],word ptr es:[edi]")
        a.raw("5F", "pop         edi")
        a.jcc_short("jne", lab + "_own")
        a.raw("50", "push        eax")            # "Standard": no slot
        a.raw("33 C0", "xor         eax,eax")
        a.raw("B9 " + _le(L.WORDS), "mov         ecx,%s" % _imm(L.WORDS))
        a.raw("66 F3 AB", "rep stos    word ptr es:[edi]")
        a.raw("58", "pop         eax")
        a.jmp_short(lab + "_chosen")
        a.label(lab + "_own")
        a.raw("66 C7 47 %02X 01 00" % LIST_FILLED, "mov         word ptr [edi+%s],1" % _imm(LIST_FILLED))
        a.raw("B8 " + _le(LIST_OWN0), "mov         eax,%s" % _imm(LIST_OWN0))
        a.label(lab + "_chosen")                  # eax = what "Eigene" is now
        a.raw("8B 8B " + _le(L.PRESET), "mov         ecx,dword ptr [ebx+%08Xh]" % L.PRESET)
        a.raw("85 C9", "test        ecx,ecx")
        a.jcc_short("je", lab + "_last")
        a.raw("8B C1", "mov         eax,ecx")
        a.label(lab + "_last")
        a.raw("89 83 " + _le(L.PRESET), "mov         dword ptr [ebx+%08Xh],eax" % L.PRESET)
        a.raw("89 83 " + _le(L.LAST), "mov         dword ptr [ebx+%08Xh],eax" % L.LAST)
    a.raw("C7 83 %s %s" % (_le(LIST_MARK), _le(LIST_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (LIST_MARK, _imm(LIST_MAGIC)))
    a.label("lists_defaults_check")
    for L in SLOT_LISTS:
        a.raw("8B 83 " + _le(L.PRESET), "mov         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", "lists_defaults_ok_" + L.p)
        a.call(L.p + "_ptr")
        if L.p == "figl":                         # "Riesen", "Zwerge" chosen up to 1.14-pre400 (150 and 50 %): chosen again, as items_again
            ins(a, f"je lists_defaults_none; lea ecx,[eax-{CHARS_GIANTS}]; cmp ecx,{CHARS_DWARFS - CHARS_GIANTS}; ja lists_defaults_ok_figl",
                "call figl_equal; je lists_defaults_ok_figl; call figl_choose; jmp lists_defaults_ok_figl", "lists_defaults_none:")
        else:
            a.jcc_short("jne", "lists_defaults_ok_" + L.p)
        a.call(L.p + "_match")
        a.label("lists_defaults_ok_" + L.p)
    a.raw("61", "popad")
    a.raw("C3", "ret")


# The routines of the slots by page: the tuning class's, then those of the lists (the part behind the
# prefix). lst_xxx goes to the one of OWN_LIST (ebx = GameParameters, ebp = tune_T).
SLOT_ROUTINES = (("own", "edit_own"), ("free", "own_free"), ("store", "own_store"), ("clear", "own_clear"),
                 ("reset", "own_reset"), ("slot_name", "own_name"), ("name_ptr", "own_name_ptr"),
                 ("base_name", "own_base_name"))


def emit_slot_dispatch(a):
    """The slot routines of the list whose edit page is open (OWN_LIST): lst_own and so on, and its
    pages (lst_edit, lst_list)."""
    assert (OWN_LIST_FIGL, OWN_LIST_ITML) == (1, 2)
    for name, tuning in SLOT_ROUTINES:
        a.label("lst_" + name)
        a.raw("83 BB %s 01" % _le(OWN_LIST), "cmp         dword ptr [ebx+%08Xh],1" % OWN_LIST)
        a.jcc_near("je", "figl_" + name)
        a.jcc_near("ja", "itml_" + name)
        a.jmp(tuning)
    # ... its edit page with the cursor on button eax (0 "Speichern" .. 4 "Zurück"), or its list of
    # presets. esi = menu. Clobbers eax, ecx, edx.
    tab = tdisp(a, "lst_tab")
    a.label("lst_edit")
    a.raw("50", "push        eax")
    a.call("lst_entry")
    a.raw("0F B6 84 85 " + _le(tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % tab)
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(PAGE_SET)
    a.call("lst_item0")
    a.raw("59", "pop         ecx")
    a.raw("03 C1", "add         eax,ecx")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.raw("C3", "ret")
    a.label("lst_list")
    a.call("lst_entry")
    a.raw("0F B6 84 85 " + _le(tab + 2), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % (tab + 2))
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(PAGE_SET)
    a.raw("C3", "ret")
    # eax = its first button's item (the "Am Limit" line follows the five, then the explanation)
    a.label("lst_item0")
    a.call("lst_entry")
    a.raw("0F B6 84 85 " + _le(tab + 1), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % (tab + 1))
    a.raw("C3", "ret")
    a.label("lst_entry")                          # eax = OWN_LIST, 0 if it is none of the three
    a.raw("8B 83 " + _le(OWN_LIST), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_LIST)
    a.raw("83 F8 02", "cmp         eax,2")
    a.jcc_short("jbe", "lst_entry_done")
    a.raw("33 C0", "xor         eax,eax")
    a.label("lst_entry_done")
    a.raw("C3", "ret")


# lst_tab: per OWN_LIST the edit page, its first button's item, the list page
LST_TAB = ((PAGE_KART, EDIT_ITEM_SAVE, PAGE_TUNING), (PAGE_CHARS, CHARS_ITEM_SAVE, PAGE_FIGL),
           (PAGE_ITEMD, ITEMD_ITEM_SAVE, PAGE_ITML))
assert all(TUNE_LIMIT_ITEM[n] == LST_TAB[k][1] + len(EDIT_BUTTONS) for k, n in enumerate(("kart", "chars", "itemd")))
