"""The list of "Figuren" (2026-12-13, #41): its page (figl_build) and input (figl_update), built like
the tuning page; the choice of a preset (chars_choose) and the edit that makes it "Eigene"
(chars_edit); the texts with the chosen preset's name (chars_preset_text).
"""
import struct
from types import SimpleNamespace

from ..asm import _imm, _le
from ..consts import *
from .common import *


def preset_text(a, label, preset, name0):
    """The routine `label`: a text with the chosen entry's name (the list's entry in dword `preset` of
    GameParameters, its name text name0 + entry): format eax (one %s) into edx (80h bytes or more).
    ebp = tune_T. Clobbers eax, ecx, edx. (chars_preset_text, items_preset_text)"""
    a.label(label)
    a.raw("57", "push        edi")
    a.raw("8B FA", "mov         edi,edx")
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("50", "push        eax")                                           # [esp] the format, +4 the name
    t_mov(a, "ecx", GP_POINTER)
    a.raw("8B 89 " + _le(preset), "mov         ecx,dword ptr [ecx+%08Xh]" % preset)
    a.raw("81 C1 " + _le(name0), "add         ecx,%s" % _imm(name0))
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("58", "pop         eax")
    a.raw("8B CC", "mov         ecx,esp")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("83 C4 40", "add         esp,40h")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")


def emit_chars_choose(a):
    """The chosen entry of "Figuren" (CHARS_PRESET_VALUE): chars_edit, chars_choose, chars_load,
    chars_keep_own, chars_own_back, chars_preset_text (model.chars_choose, chars_edit)."""
    assert CHAR_ON_VALUES == CHAR_TEMPO_VALUES + 4 * CHARS_OWN_N and CHARS_OWN == 0
    # Before a row's new value is stored (tune_step): eax = the new value, edx = its address,
    # edi = row, ebx = GameParameters. A value of "Figuren" (rows ROW_CHAR_TEMPO..ROW_LAST) that
    # changes while a built-in preset is chosen makes the choice "Eigene" (the rows keep the values:
    # the preset's with this change). Keeps every register.
    a.label("chars_edit")
    a.raw("83 FF %02X" % ROW_CHAR_TEMPO, "cmp         edi,%s" % _imm(ROW_CHAR_TEMPO))
    a.jcc_short("jb", "chars_edit_done")
    a.raw("83 FF %02X" % ROW_LAST, "cmp         edi,%s" % _imm(ROW_LAST))
    a.jcc_short("ja", "chars_edit_done")
    a.raw("3B 02", "cmp         eax,dword ptr [edx]")
    a.jcc_short("je", "chars_edit_done")                                   # (the last character that is on)
    a.raw("83 A3 %s 00" % _le(CHARS_PRESET_VALUE), "and         dword ptr [ebx+%08Xh],0" % CHARS_PRESET_VALUE)
    a.label("chars_edit_done")
    a.raw("C3", "ret")

    # The list's entry eax is chosen (0 "Eigene", k the built-in preset k): from "Eigene" onto a
    # preset the 29 values of "Figuren" are kept as the own ones (chars_keep_own), a preset's values
    # go into the rows (chars_load); from a preset back on "Eigene" the own ones return
    # (chars_own_back). ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("chars_choose")
    a.raw("60", "pushad")
    a.raw("8B 93 " + _le(CHARS_PRESET_VALUE), "mov         edx,dword ptr [ebx+%08Xh]" % CHARS_PRESET_VALUE)
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jne", "chars_choose_from")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chars_choose_out")                                 # "Eigene" again: nothing
    a.call("chars_keep_own")
    a.jmp_short("chars_choose_load")
    a.label("chars_choose_from")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "chars_choose_load")
    a.call("chars_own_back")
    a.jmp_short("chars_choose_out")
    a.label("chars_choose_load")
    a.call("chars_load")
    a.label("chars_choose_out")
    a.raw("89 83 " + _le(CHARS_PRESET_VALUE), "mov         dword ptr [ebx+%08Xh],eax" % CHARS_PRESET_VALUE)
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The rows of "Figuren" get the 29 values of built-in preset eax (1..; table chars_presets).
    # ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("chars_load")
    a.raw("60", "pushad")
    a.raw("6B F0 %02X" % (2 * CHARS_PRESET_ROWS), "imul        esi,eax,%s" % _imm(2 * CHARS_PRESET_ROWS))
    a.raw("03 F5", "add         esi,ebp")
    a.raw("33 C9", "xor         ecx,ecx")
    disp = tdisp(a, "chars_presets") - 2 * CHARS_PRESET_ROWS & 0xFFFFFFFF
    a.label("chars_load_next")
    a.raw("0F BF 94 4E " + _le(disp), "movsx       edx,word ptr [esi+ecx*2+%08Xh]" % disp)
    a.raw("89 94 8B " + _le(CHAR_TEMPO_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],edx" % CHAR_TEMPO_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_PRESET_ROWS, "cmp         ecx,%s" % _imm(CHARS_PRESET_ROWS))
    a.jcc_short("jb", "chars_load_next")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The 29 values of the rows become the own ones: "Tempo" and "Verbessert" as words in
    # CHARS_OWN_VALUES, "An", "Größe" and "Du" as bytes in CHARS_OWN2. ebx = GameParameters.
    # Clobbers ecx, edx.
    a.label("chars_keep_own")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chars_keep_own_words")
    a.raw("8B 94 8B " + _le(CHAR_TEMPO_VALUES), "mov         edx,dword ptr [ebx+ecx*4+%08Xh]" % CHAR_TEMPO_VALUES)
    a.raw("66 89 94 4B " + _le(CHARS_OWN_VALUES), "mov         word ptr [ebx+ecx*2+%08Xh],dx" % CHARS_OWN_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN_N, "cmp         ecx,%s" % _imm(CHARS_OWN_N))
    a.jcc_short("jb", "chars_keep_own_words")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chars_keep_own_bytes")
    a.raw("8B 94 8B " + _le(CHAR_ON_VALUES), "mov         edx,dword ptr [ebx+ecx*4+%08Xh]" % CHAR_ON_VALUES)
    a.raw("88 94 0B " + _le(CHARS_OWN2), "mov         byte ptr [ebx+ecx+%08Xh],dl" % CHARS_OWN2)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN2_N, "cmp         ecx,%s" % _imm(CHARS_OWN2_N))
    a.jcc_short("jb", "chars_keep_own_bytes")
    a.raw("C3", "ret")

    # The own values return into the rows. ebx = GameParameters. Clobbers ecx, edx.
    a.label("chars_own_back")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chars_own_back_words")
    a.raw("0F BF 94 4B " + _le(CHARS_OWN_VALUES), "movsx       edx,word ptr [ebx+ecx*2+%08Xh]" % CHARS_OWN_VALUES)
    a.raw("89 94 8B " + _le(CHAR_TEMPO_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],edx" % CHAR_TEMPO_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN_N, "cmp         ecx,%s" % _imm(CHARS_OWN_N))
    a.jcc_short("jb", "chars_own_back_words")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chars_own_back_bytes")
    a.raw("0F B6 94 0B " + _le(CHARS_OWN2), "movzx       edx,byte ptr [ebx+ecx+%08Xh]" % CHARS_OWN2)
    a.raw("89 94 8B " + _le(CHAR_ON_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],edx" % CHAR_ON_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN2_N, "cmp         ecx,%s" % _imm(CHARS_OWN2_N))
    a.jcc_short("jb", "chars_own_back_bytes")
    a.raw("C3", "ret")

    # A text with the chosen entry's name: format eax (one %s) into edx (80h bytes or more).
    # ebp = tune_T. Clobbers eax, ecx, edx.
    preset_text(a, "chars_preset_text", CHARS_PRESET_VALUE, TXT_FIGL_NAME0)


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


LIST_FIELDS = ("p", "tab", "xs", "nav", "N", "TXT_NAME0", "TXT_INFO0", "TXT_HEAD0", "TXT_TITLE", "PRESET", "X",
               "X_BUTTONS", "Y_BUTTONS", "Y_HEAD", "Y_INFO", "ITEM_EDIT", "ITEM_BACK", "ITEM_HEADS", "ITEM_INFO",
               "NAV_N", "LAST_ITEM", "choose", "PAGE", "PAGE_EDIT", "PAGE_BACK", "ITEM_BACK_TO", "RANDOM", "PRESETS")
FIGL_LIST = SimpleNamespace(
    p="figl", tab="figl_tab", xs="figl_x", nav="figl_nav", N=FIGL_ITEMS, TXT_NAME0=TXT_FIGL_NAME0, TXT_INFO0=TXT_FIGL_INFO0,
    TXT_HEAD0=TXT_FIGL_HEAD0, TXT_TITLE=TXT_CHARS_TITLE, PRESET=CHARS_PRESET_VALUE, X=FIGL_X, X_BUTTONS=FIGL_X_BUTTONS,
    Y_BUTTONS=FIGL_Y_BUTTONS, Y_HEAD=FIGL_Y_HEAD, Y_INFO=FIGL_Y_INFO, ITEM_EDIT=FIGL_ITEM_EDIT, ITEM_BACK=FIGL_ITEM_BACK,
    ITEM_HEADS=FIGL_ITEM_HEADS, ITEM_INFO=FIGL_ITEM_INFO, NAV_N=FIGL_NAV_N, LAST_ITEM=FIGL_LAST_ITEM,
    choose="chars_choose", PAGE=PAGE_FIGL, PAGE_EDIT=PAGE_CHARS, PAGE_BACK=PAGE_OPP, ITEM_BACK_TO=OPP_ITEM_CHARS,
    RANDOM=FIGL_RANDOM, PRESETS=len(CHAR_PRESETS))
assert sorted(vars(FIGL_LIST)) == sorted(LIST_FIELDS)


def list_build(a, L):
    """A list of presets as the menu builds it (L.p + "_build"; the list of "Figuren": figl_build; of
    "Items": itml_build). L: the list's names (FIGL_LIST, ITML_LIST)."""
    # The list (ecx = menu): the entries of FIGL_ENTRIES (a <scale 0.6> button each, the chosen one
    # green), "Bearbeiten", "Zurück", the four headings, the description of the entry under the
    # cursor (empty here: figl_details fills it in), the title. The cursor on the chosen entry.
    # Frame: +0 the name (40h), +40h the entry's text (80h).
    tab = tdisp(a, L.tab)
    FB = 0xC0
    a.label(L.p + "_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("81 EC " + _le(FB), "sub         esp,%s" % _imm(FB))
    a.raw("33 FF", "xor         edi,edi")
    a.label(L.p + "_build_entry")
    a.raw("0F B6 84 BD " + _le(tab), "movzx       eax,byte ptr [ebp+edi*4+%08Xh]" % tab)
    a.raw("05 " + _le(L.TXT_NAME0), "add         eax,%s" % _imm(L.TXT_NAME0))
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B9 " + _le(TXT_PICK), "mov         ecx,%s" % _imm(TXT_PICK))
    a.raw("0F B6 84 BD " + _le(tab), "movzx       eax,byte ptr [ebp+edi*4+%08Xh]" % tab)
    a.raw("3B 83 " + _le(L.PRESET), "cmp         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.jcc_short("jne", L.p + "_build_text")
    a.raw("B9 " + _le(TXT_PICK_ON), "mov         ecx,%s" % _imm(TXT_PICK_ON))   # the chosen one: green
    a.label(L.p + "_build_text")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    d = tab + 2 & 0xFFFFFFFF
    a.raw("0F B7 84 BD " + _le(d), "movzx       eax,word ptr [ebp+edi*4+%08Xh]" % d)   # its y
    a.raw("50", "push        eax")
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    d = tab + 1 & 0xFFFFFFFF
    a.raw("0F B6 8C BD " + _le(d), "movzx       ecx,byte ptr [ebp+edi*4+%08Xh]" % d)   # its column's x
    dx = tdisp(a, L.xs)
    a.raw("8B 84 8D " + _le(dx), "mov         eax,dword ptr [ebp+ecx*4+%08Xh]" % dx)
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % L.N, "cmp         edi,%s" % _imm(L.N))
    a.jcc_near("jb", L.p + "_build_entry")
    for text_id, x in zip((TXT_PICK_EDIT, TXT_BACK), L.X_BUTTONS):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(L.Y_BUTTONS), "mov         edx,%s" % _imm(L.Y_BUTTONS))
        a.call("tune_button")
        bits = struct.unpack("<I", struct.pack("<f", x))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    assert L.ITEM_INFO == L.ITEM_HEADS + len(L.X)
    for k, x in enumerate(L.X):                       # the headings
        a.raw("83 EC 1C", "sub         esp,1Ch")
        get_text(a, "68 " + _le(L.TXT_HEAD0 + k), "push        %s" % _imm(L.TXT_HEAD0 + k))
        a.raw("68 " + _le(L.Y_HEAD), "push        %s" % _imm(L.Y_HEAD))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
        a.raw("83 C4 1C", "add         esp,1Ch")
        bits = struct.unpack("<I", struct.pack("<f", x))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    a.raw("6A 00", "push        0")                    # the description: figl_details fills it in
    a.raw("68 " + _le(L.Y_INFO), "push        %s" % _imm(L.Y_INFO))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.raw("B8 " + _le(L.TXT_TITLE), "mov         eax,%s" % _imm(L.TXT_TITLE))
    a.call("tune_title")
    a.raw("8B 83 " + _le(L.PRESET), "mov         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.raw("33 C9", "xor         ecx,ecx")                 # the cursor on the chosen entry
    a.label(L.p + "_build_find")
    a.raw("0F B6 94 8D " + _le(tab), "movzx       edx,byte ptr [ebp+ecx*4+%08Xh]" % tab)
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", L.p + "_build_found")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % L.N, "cmp         ecx,%s" % _imm(L.N))
    a.jcc_short("jb", L.p + "_build_find")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label(L.p + "_build_found")
    a.raw("89 8E 48 01 00 00", "mov         dword ptr [esi+00000148h],ecx")
    t_mem(a, "89", 1, PICK_LAST, "mov         dword ptr %s,ecx")
    a.raw("83 8B %s FF" % _le(INFO_SHOWN), "or          dword ptr [ebx+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("81 C4 " + _le(FB), "add         esp,%s" % _imm(FB))
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def list_input(a, L):
    """A list's input (L.p + "_update"; figl_update, itml_update): where the cursor goes (figl_target), the description of the
    entry under it (figl_details), what Enter does."""
    tab = tdisp(a, L.tab)
    # ecx = menu, [esp+4] = frame time. Up, down, left and right go where figl_nav says (the game's
    # Navigate steps by item number and still serves the mouse); the entry under the cursor shows its
    # description; Enter on an entry chooses it and moves on to "Zurück"; Enter on "Zufall" (L.RANDOM,
    # #43 point 5) chooses a built-in preset at random and the cursor lands on it; "Bearbeiten" opens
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
    a.raw("83 F8 %02X" % L.ITEM_BACK, "cmp         eax,%s" % _imm(L.ITEM_BACK))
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
    a.raw("83 F8 %02X" % L.N, "cmp         eax,%s" % _imm(L.N))
    a.jcc_short("jae", L.p + "_update_info")
    t_mem(a, "89", 0, PICK_LAST, "mov         dword ptr %s,eax")
    a.label(L.p + "_update_info")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", L.p + "_update_input")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call(L.p + "_details")
    a.label(L.p + "_update_input")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_short("je", L.p + "_update_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % L.N, "cmp         eax,%s" % _imm(L.N))
    a.jcc_short("jb", L.p + "_update_choose")
    a.raw("83 F8 %02X" % L.ITEM_EDIT, "cmp         eax,%s" % _imm(L.ITEM_EDIT))
    a.jcc_short("jne", L.p + "_update_notedit")
    open_page(a, L.PAGE_EDIT)
    a.jmp("tune_out")
    a.label(L.p + "_update_notedit")
    a.raw("83 F8 %02X" % L.ITEM_BACK, "cmp         eax,%s" % _imm(L.ITEM_BACK))
    a.jcc_near("jne", "tune_out")
    a.label(L.p + "_update_back")
    open_page(a, L.PAGE_BACK)
    select_item(a, L.ITEM_BACK_TO)
    a.jmp("tune_out")
    a.label(L.p + "_update_choose")                         # an entry: chosen, then "Zurück"
    a.raw("0F B6 84 85 " + _le(tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % tab)
    a.raw("83 F8 %02X" % L.RANDOM, "cmp         eax,%s" % _imm(L.RANDOM))
    a.jcc_short("jne", L.p + "_update_entry")
    a.raw("8B 93 " + _le(L.PRESET), "mov         edx,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.raw("4A", "dec         edx")                          # the built-in one chosen now (Eigene: none)
    a.raw("B8 " + _le(L.PRESETS), "mov         eax,%s" % _imm(L.PRESETS))
    a.call("random_preset")
    a.raw("40", "inc         eax")
    a.call(L.choose)
    a.call("play_toggle")
    open_page(a, L.PAGE)                                    # (the cursor on the chosen entry)
    a.jmp("tune_out")
    a.label(L.p + "_update_entry")
    a.call(L.choose)
    a.call("play_toggle")
    open_page(a, L.PAGE)
    select_item(a, L.ITEM_BACK)
    a.jmp("tune_out")

    # Where does way ecx (0 up, 1 down, 2 left, 3 right) lead from item eax of the list (figl_nav)?
    # ebp = tune_T. Returns eax. Clobbers edx.
    nav = tdisp(a, L.nav)
    a.label(L.p + "_target")
    a.raw("6B D1 %02X" % L.NAV_N, "imul        edx,ecx,%s" % _imm(L.NAV_N))
    a.raw("03 D0", "add         edx,eax")
    a.raw("0F B6 84 15 " + _le(nav), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % nav)
    a.raw("3D " + _le(L.LAST_ITEM), "cmp         eax,%s" % _imm(L.LAST_ITEM))
    a.jcc_short("jne", L.p + "_target_done")
    t_mov(a, "eax", PICK_LAST)
    a.label(L.p + "_target_done")
    a.raw("C3", "ret")

    # The description of the entry under the cursor (on the buttons: of the chosen one).
    # esi = menu, ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label(L.p + "_details")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % L.N, "cmp         eax,%s" % _imm(L.N))
    a.jcc_short("jb", L.p + "_details_entry")
    a.raw("8B 83 " + _le(L.PRESET), "mov         eax,dword ptr [ebx+%08Xh]" % L.PRESET)
    a.jmp_short(L.p + "_details_text")
    a.label(L.p + "_details_entry")
    a.raw("0F B6 84 85 " + _le(tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % tab)
    a.label(L.p + "_details_text")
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


def emit_figl_page(a):
    """The list of "Figuren" as the menu builds it (figl_build)."""
    list_build(a, FIGL_LIST)


def emit_figl_input(a):
    """The list's input (figl_update): where the cursor goes (figl_target), the description of the
    entry under it (figl_details), what Enter does."""
    list_input(a, FIGL_LIST)
