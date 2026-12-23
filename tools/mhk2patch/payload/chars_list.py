"""The lists of presets of "Figuren" (2026-12-13, #41) and "Items", built like the tuning page: a list's page
(list_build) and input (list_input), the draw of "Zufall" (random_preset). The entries and the own
slots are in list_slots.py.
"""
import struct
from types import SimpleNamespace

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_random_preset(a):
    """The draw of "Zufall" (#43 point 5, model.random_preset): random_preset."""
    # A built-in preset at random, never the one chosen now: eax = the number of presets n, edx = the
    # one chosen now (0..n-1; anything else: none). Returns eax = 0..n-1: rand(n - 1), and from the
    # chosen one on one more; rand(n) when none is chosen (or n < 2). Clobbers ecx, edx.
    a.label("random_preset")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F0", "mov         esi,eax")
    a.raw("8B FA", "mov         edi,edx")
    a.raw("3B FE", "cmp         edi,esi")
    a.jcc_short("jae", "random_preset_any")
    a.raw("83 FE 02", "cmp         esi,2")
    a.jcc_short("jb", "random_preset_any")
    a.raw("8D 46 FF", "lea         eax,[esi-1]")
    a.raw("50", "push        eax")
    a.call(RAND_MOD)
    a.raw("83 C4 04", "add         esp,4")
    a.raw("3B C7", "cmp         eax,edi")
    a.jcc_short("jb", "random_preset_done")
    a.raw("40", "inc         eax")
    a.jmp_short("random_preset_done")
    a.label("random_preset_any")
    a.raw("56", "push        esi")
    a.call(RAND_MOD)
    a.raw("83 C4 04", "add         esp,4")
    a.label("random_preset_done")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")


LIST_FIELDS = ("p", "ITEMS", "N", "TXT_INFO0", "TXT_HEAD0", "TXT_TITLE", "PRESET", "X", "ITEM_EDIT", "ITEM_BACK",
               "ITEM_RANDOM", "ITEM_HEADS", "ITEM_INFO", "NAV_N", "PAGE", "PAGE_EDIT", "PAGE_BACK", "ITEM_BACK_TO",
               "STEP", "SHIFT", "SWITCH", "STD")       # STD: the entry of the key Entf
FIGL_LIST = SimpleNamespace(
    p="figl", ITEMS=FIGL_ITEMS, N=FIGL_N, TXT_INFO0=TXT_FIGL_INFO0, TXT_HEAD0=TXT_FIGL_HEAD0, TXT_TITLE=TXT_CHARS_TITLE,
    PRESET=CHARS_PRESET_VALUE, X=FIGL_X, ITEM_EDIT=FIGL_ITEM_EDIT, ITEM_BACK=FIGL_ITEM_BACK, ITEM_RANDOM=FIGL_ITEM_RANDOM,
    ITEM_HEADS=FIGL_ITEM_HEADS, ITEM_INFO=FIGL_ITEM_INFO, NAV_N=FIGL_NAV_N, PAGE=PAGE_FIGL, PAGE_EDIT=PAGE_CHARS,
    PAGE_BACK=PAGE_OPP, ITEM_BACK_TO=OPP_ITEM_PERCHAR, STEP=TOUR_CHARS_EDIT, SHIFT=LIST_SHIFT, SWITCH=PERCHAR_VALUE, STD=CHARS_STD)
assert sorted(vars(FIGL_LIST)) == sorted(LIST_FIELDS)


def f32(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def list_short(a, L):
    """The end of a list's build in the walkthrough, before step L.STEP is open: only the built-in presets,
    without the own column and "Bearbeiten", the other columns moved by L.SHIFT. esi = menu, ebp = tune_T.
    Clobbers eax, ecx, edx, edi."""
    p, own = L.p + "_short", LIST_SLOTS + 1               # the own column: the slots, "Geändert"
    t_tour(a, L.STEP)
    a.jcc_near("jae", p + "_done")
    a.raw("33 FF", "xor         edi,edi")
    a.label(p + "_own")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tour_hide")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % own, "cmp         edi,%s" % _imm(own))
    a.jcc_short("jb", p + "_own")
    for item in (L.ITEM_EDIT, L.ITEM_HEADS):
        a.raw("B8 " + _le(item), "mov         eax,%s" % _imm(item))
        a.call("tour_hide")
    shift_items(a, p, ((own, L.ITEMS - own), (L.ITEM_HEADS + 1, len(L.X) - 1)), L.SHIFT)
    a.raw("83 BE 48 01 00 00 %02X" % own, "cmp         dword ptr [esi+00000148h],%s" % _imm(own))
    a.jcc_short("jae", p + "_done")                       # the cursor on a hidden entry: the first preset
    select_item(a, own)
    t_store(a, PICK_LAST, own)
    a.label(p + "_done")


def list_build(a, L):
    """A list of presets as the menu builds it (L.p + "_build"; the list of "Figuren": figl_build; of
    "Items": itml_build). L: the list's names (FIGL_LIST, ITML_LIST)."""
    # The list (ecx = menu), as the tuning page: the entries of FIGL_ENTRIES (a <scale 0.6> button each,
    # the one the values equal green; an empty own slot, and "Geändert" while the values equal a
    # preset, are empty labels and the own column closes up, "(leer)" when it has none), "Bearbeiten",
    # "Zurück", "Zufall", the headings, the description of the entry under the cursor (empty here:
    # figl_details fills it in), the title. The cursor on the chosen entry.
    # Frame: +0 the name (40h), +40h the entry's text (A0h), +E0h the own entries shown.
    p = L.p
    tab = tdisp(a, p + "_tab")
    LB_CNT, FB = 0xE0, 0xE4
    a.label(p + "_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("81 EC " + _le(FB), "sub         esp,%s" % _imm(FB))
    a.raw("33 FF", "xor         edi,edi")
    a.raw("89 BC 24 " + _le(LB_CNT), "mov         dword ptr [esp+%08Xh],edi" % LB_CNT)
    a.label(p + "_build_entry")
    a.raw("0F B6 84 BD " + _le(tab), "movzx       eax,byte ptr [ebp+edi*4+%08Xh]" % tab)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", p + "_build_preset")
    a.raw("39 83 " + _le(L.PRESET), "cmp         dword ptr [ebx+%08Xh],eax" % L.PRESET)
    a.jcc_near("jne", p + "_build_hidden")            # "Geändert" only while no preset matches
    a.jmp_short(p + "_build_name")
    a.label(p + "_build_preset")
    a.raw("57", "push        edi")
    a.call(p + "_ptr")
    a.raw("5F", "pop         edi")
    a.jcc_near("je", p + "_build_hidden")             # an empty own slot
    a.label(p + "_build_name")
    a.raw("50", "push        eax")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call(p + "_name")
    a.raw("58", "pop         eax")
    a.raw("B9 " + _le(TXT_PICK), "mov         ecx,%s" % _imm(TXT_PICK))
    a.raw("3B 83 " + _le(L.PRESET), "cmp         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.jcc_short("jne", p + "_build_text")
    a.raw("B9 " + _le(TXT_PICK_ON), "mov         ecx,%s" % _imm(TXT_PICK_ON))   # the chosen one: green
    a.label(p + "_build_text")
    a.raw("8B C4", "mov         eax,esp")
    a.call("pick_format")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    d = tab + 2 & 0xFFFFFFFF                          # its y: from the table, in the own column the next row
    a.raw("0F B7 84 BD " + _le(d), "movzx       eax,word ptr [ebp+edi*4+%08Xh]" % d)
    d = tab + 1 & 0xFFFFFFFF
    a.raw("80 BC BD %s 00" % _le(d), "cmp         byte ptr [ebp+edi*4+%08Xh],0" % d)
    a.jcc_short("jne", p + "_build_y")
    a.raw("8B 84 24 " + _le(LB_CNT), "mov         eax,dword ptr [esp+%08Xh]" % LB_CNT)
    a.raw("6B C0 %02X" % LIST_Y_STEP, "imul        eax,eax,%s" % _imm(LIST_Y_STEP))
    a.raw("05 " + _le(LIST_Y0), "add         eax,%s" % _imm(LIST_Y0))
    a.raw("FF 84 24 " + _le(LB_CNT), "inc         dword ptr [esp+%08Xh]" % LB_CNT)
    a.label(p + "_build_y")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.jmp_short(p + "_build_x")
    a.label(p + "_build_hidden")                      # an empty label (not selectable)
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.label(p + "_build_x")
    a.raw("0F B6 8C BD " + _le(d), "movzx       ecx,byte ptr [ebp+edi*4+%08Xh]" % d)   # its column's x
    dx = tdisp(a, p + "_x")
    a.raw("8B 84 8D " + _le(dx), "mov         eax,dword ptr [ebp+ecx*4+%08Xh]" % dx)
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % L.ITEMS, "cmp         edi,%s" % _imm(L.ITEMS))
    a.jcc_near("jb", p + "_build_entry")
    a.raw("83 BC 24 %s 00" % _le(LB_CNT), "cmp         dword ptr [esp+%08Xh],0" % LB_CNT)
    a.jcc_short("jne", p + "_build_buttons")
    a.raw("68 " + _le(TXT_PICK_NONE), "push        %s" % _imm(TXT_PICK_NONE))   # no own one: "(leer)" in its place
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("8D 54 24 40", "lea         edx,[esp+40h]")
    a.call("item_setstr")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    a.raw("C7 40 28 " + _le(f32(LIST_Y0)), "mov         dword ptr [eax+28h],%s" % _imm(f32(LIST_Y0)))
    a.label(p + "_build_buttons")
    assert (L.ITEM_EDIT, L.ITEM_BACK, L.ITEM_RANDOM) == tuple(range(L.ITEMS, L.ITEMS + 3))
    for text_id, x in zip((TXT_PICK_EDIT, TXT_BACK, TXT_PICK_RANDOM), LIST_X_BUTTONS):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(LIST_Y_BUTTONS), "mov         edx,%s" % _imm(LIST_Y_BUTTONS))
        a.call("tune_button")
        a.raw("B8 " + _le(f32(x)), "mov         eax,%s" % _imm(f32(x)))
        a.call("st_last_x")
    assert L.ITEM_INFO == L.ITEM_HEADS + len(L.X)
    for k, x in enumerate(L.X):                       # the headings
        a.raw("B8 " + _le(L.TXT_HEAD0 + k), "mov         eax,%s" % _imm(L.TXT_HEAD0 + k))
        a.raw("BA " + _le(LIST_Y_HEAD), "mov         edx,%s" % _imm(LIST_Y_HEAD))
        a.call("tune_label")
        a.raw("B8 " + _le(f32(x)), "mov         eax,%s" % _imm(f32(x)))
        a.call("st_last_x")
    a.raw("6A 00", "push        0")                    # the description: figl_details fills it in
    a.raw("68 " + _le(LIST_Y_INFO), "push        %s" % _imm(LIST_Y_INFO))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.raw("B8 " + _le(L.TXT_TITLE), "mov         eax,%s" % _imm(L.TXT_TITLE))
    a.call("tune_title")
    a.raw("8B 83 " + _le(L.PRESET), "mov         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.raw("33 C9", "xor         ecx,ecx")                 # the cursor on the chosen entry
    a.label(p + "_build_find")
    a.raw("0F B6 94 8D " + _le(tab), "movzx       edx,byte ptr [ebp+ecx*4+%08Xh]" % tab)
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", p + "_build_found")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % L.ITEMS, "cmp         ecx,%s" % _imm(L.ITEMS))
    a.jcc_short("jb", p + "_build_find")              # (none: the button behind the entries)
    a.label(p + "_build_found")
    a.raw("89 8E 48 01 00 00", "mov         dword ptr [esi+00000148h],ecx")
    t_mem(a, "89", 1, PICK_LAST, "mov         dword ptr %s,ecx")
    info_new(a, "ebx")
    list_short(a, L)
    a.call("hot_hint")
    a.raw("81 C4 " + _le(FB), "add         esp,%s" % _imm(FB))
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def list_input(a, L):
    """A list's input (L.p + "_update"; figl_update, itml_update): where the cursor goes (figl_target), the description of the
    entry under it (figl_details), what Enter does."""
    tab = tdisp(a, L.p + "_tab")
    # ecx = menu, [esp+4] = frame time. Up, down, left and right go where figl_nav says (the game's
    # Navigate steps by item number and still serves the mouse); the entry under the cursor shows its
    # description; Enter on an entry chooses it and moves on to "Bearbeiten" (Enter again edits it, Esc leaves; 1.14); Enter on "Zufall"
    # (#43 point 5) chooses a built-in preset at random and the cursor lands on it; "Bearbeiten" opens
    # the details page, "Zurück" and back go to "Gegner" (the cursor on "Figuren").
    a.label(L.p + "_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("33 FF", "xor         edi,edi")                  # bit 0 "menu down", bit 1 "menu up"
    t_lea(a, "eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", L.p + "_update_nodown")
    a.raw("83 CF 01", "or          edi,1")
    a.label(L.p + "_update_nodown")
    t_lea(a, "eax", STR_MENU_UP)
    a.call("tune_pressed")
    a.jcc_short("jne", L.p + "_update_noup")
    a.raw("83 CF 02", "or          edi,2")
    a.label(L.p + "_update_noup")
    a.raw("FF B6 48 01 00 00", "push        dword ptr [esi+00000148h]")   # the item before
    a.raw("FF 74 24 18", "push        dword ptr [esp+18h]")            # the frame time
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    a.raw("58", "pop         eax")
    t_mov(a, "edx", NAV_PEND)                                # left / right (nav_pre): this page's own
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", L.p + "_update_keys")
    t_store(a, NAV_PEND, 0)
    a.raw("B9 03 00 00 00", "mov         ecx,3")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jg", L.p + "_update_way")
    a.raw("B9 02 00 00 00", "mov         ecx,2")
    a.jmp_short(L.p + "_update_way")
    a.label(L.p + "_update_keys")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.raw("F7 C7 01 00 00 00", "test        edi,1")
    a.jcc_short("jne", L.p + "_update_way")
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("F7 C7 02 00 00 00", "test        edi,2")
    a.jcc_short("je", L.p + "_update_moved")
    a.label(L.p + "_update_way")                            # eax = the item before, ecx = the way
    a.raw("83 F8 %02X" % L.ITEM_RANDOM, "cmp         eax,%s" % _imm(L.ITEM_RANDOM))
    a.jcc_short("ja", L.p + "_update_moved")               # (none: -1)
    a.raw("51", "push        ecx")
    a.call(L.p + "_target")
    a.raw("59", "pop         ecx")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("jb", L.p + "_update_moved")               # (up and down: Navigate played the sound)
    a.call("pick_sound")
    a.label(L.p + "_update_moved")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % L.ITEMS, "cmp         eax,%s" % _imm(L.ITEMS))
    a.jcc_short("jae", L.p + "_update_info")
    t_mem(a, "89", 0, PICK_LAST, "mov         dword ptr %s,eax")
    a.label(L.p + "_update_info")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", L.p + "_update_input")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call(L.p + "_details")
    a.label(L.p + "_update_input")
    ins(a, f"call hot_list; test eax,eax; je {L.p}_update_plain; dec eax; je. {L.p}_update_random",        # R, Entf (hotkeys.py)
        f"mov eax,{L.STD}; jmp. {L.p}_update_take", f"{L.p}_update_plain:")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", L.p + "_update_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % L.ITEMS, "cmp         eax,%s" % _imm(L.ITEMS))
    a.jcc_near("jb", L.p + "_update_choose")
    a.raw("83 F8 %02X" % L.ITEM_EDIT, "cmp         eax,%s" % _imm(L.ITEM_EDIT))
    a.jcc_short("jne", L.p + "_update_notedit")
    a.call(L.p + "_detach")
    ins(a, f"mov [ebx+{L.SWITCH}],1; mov [ebp+{at(a, 'km_tabedit')}],0")
    open_page(a, L.PAGE_EDIT)
    a.jmp("tune_out")
    a.label(L.p + "_update_notedit")
    a.raw("83 F8 %02X" % L.ITEM_RANDOM, "cmp         eax,%s" % _imm(L.ITEM_RANDOM))
    a.jcc_short("je", L.p + "_update_random")
    a.raw("83 F8 %02X" % L.ITEM_BACK, "cmp         eax,%s" % _imm(L.ITEM_BACK))
    a.jcc_near("jne", "tune_out")
    a.label(L.p + "_update_back")
    open_page(a, L.PAGE_BACK)
    select_item(a, L.ITEM_BACK_TO)
    a.jmp("tune_out")
    a.label(L.p + "_update_random")
    a.raw("8B 93 " + _le(L.PRESET), "mov         edx,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.raw("4A", "dec         edx")                          # the built-in one chosen now (an own slot, "Geändert": none)
    a.call(L.p + "_n")
    a.call("random_preset")
    a.raw("40", "inc         eax")
    a.call(L.p + "_choose")
    ins(a, f"mov [ebx+{L.SWITCH}],1")                       # (a choice counts: "Pro Figur" / "Pro Item" on)
    a.call("play_toggle")
    open_page(a, L.PAGE)                                    # (the cursor on the chosen entry)
    a.jmp("tune_out")
    a.label(L.p + "_update_choose")                         # an entry: chosen, then "Bearbeiten"
    a.raw("0F B6 84 85 " + _le(tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % tab)
    a.label(L.p + "_update_take")
    a.call(L.p + "_choose")
    ins(a, f"mov [ebx+{L.SWITCH}],1")
    a.call("play_toggle")
    open_page(a, L.PAGE)
    ins(a, f"mov eax,{L.ITEM_EDIT}; mov edx,[esi+0x134]; cmp [edx+{L.ITEM_EDIT * MENU_ITEM_SIZE}],0; jne {L.p}_update_cursor",
        f"mov eax,{L.ITEM_BACK}", f"{L.p}_update_cursor:; mov [esi+0x148],eax")     # (hidden in the walkthrough: "Zurück")
    a.jmp("tune_out")

    nav_target(a, L.p + "_target", L.p + "_nav", L.NAV_N, LIST_LAST_ITEM, L.ITEM_EDIT)

    # The description of the entry under the cursor (on the buttons: of the chosen one); an own slot's
    # has its name. esi = menu, ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label(L.p + "_details")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % L.ITEMS, "cmp         eax,%s" % _imm(L.ITEMS))
    a.jcc_short("jb", L.p + "_details_entry")
    a.raw("8B 83 " + _le(L.PRESET), "mov         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.jmp_short(L.p + "_details_text")
    a.label(L.p + "_details_entry")
    a.raw("0F B6 84 85 " + _le(tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % tab)
    a.label(L.p + "_details_text")
    a.raw("83 F8 %02X" % LIST_OWN0, "cmp         eax,%s" % _imm(LIST_OWN0))
    a.jcc_short("jae", L.p + "_details_own")
    a.raw("05 " + _le(L.TXT_INFO0), "add         eax,%s" % _imm(L.TXT_INFO0))
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "50", "push        eax")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("B8 " + _le(L.ITEM_INFO), "mov         eax,%s" % _imm(L.ITEM_INFO))
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("C3", "ret")
    a.label(L.p + "_details_own")                           # +0 the name (20h), +20h the text
    a.raw("81 EC 20 01 00 00", "sub         esp,120h")
    a.raw("8B D4", "mov         edx,esp")
    a.call(L.p + "_name")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(L.TXT_INFO0 + L.N), "push        %s" % _imm(L.TXT_INFO0 + L.N))
    a.raw("8D 44 24 28", "lea         eax,[esp+28h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("B8 " + _le(L.ITEM_INFO), "mov         eax,%s" % _imm(L.ITEM_INFO))
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("item_setstr")
    a.raw("81 C4 20 01 00 00", "add         esp,120h")
    a.raw("C3", "ret")


def emit_figl_page(a):
    """The list of "Figuren" as the menu builds it (figl_build)."""
    list_build(a, FIGL_LIST)


def emit_figl_input(a):
    """The list's input (figl_update): where the cursor goes (figl_target), the description of the
    entry under it (figl_details), what Enter does."""
    list_input(a, FIGL_LIST)
