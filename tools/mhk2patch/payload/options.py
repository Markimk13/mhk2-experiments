"""The settings page: the row "Sprache" (its work: language.py) and the switches "Alles freigeschaltet", "60-FPS-Fahrphysik", "V1.1-Daten"
and "Nach Updates suchen".
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def unlock_flag(a):                   # flags: equal = "Alles freigeschaltet" is on; clobbers eax, ecx
    a.call(GP_GET)
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))


def text_to_item(a, y, add_fn):         # GetText arguments are on the stack already
    a.call(TEXTMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(GET_TEXT)
    a.raw("68 " + _le(y), "push        %s" % _imm(y))
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("50", "push        eax")
    a.raw("8B CF", "mov         ecx,edi")
    a.call(add_fn)


def add_item(a, text_id, y, add_fn):
    a.raw("53", "push        ebx")                       # line 0
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")      # temp std::string
    a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
    a.raw("50", "push        eax")
    text_to_item(a, y, add_fn)


def drop_temp(a):
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)


def flag_text(a, flag_fn, base):        # eax = text id of a switch: base (off) or base + 1 (on)
    flag_fn(a)
    a.raw("0F 94 C0", "sete        al")
    a.raw("0F B6 C0", "movzx       eax,al")
    a.raw("05 " + _le(base), "add         eax,%s" % _imm(base))


def v11_text_eax(a):
    a.call("v11_text")
    a.raw("8B C1", "mov         eax,ecx")


def switch_value(a, text_fn, y):        # the value item of a switch, "Name: Aus" / "Name: An" with arrows
    text_fn(a)
    a.raw("53", "push        ebx")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    text_to_item(a, y, ADD_BUTTON)
    a.raw("C7 00 03 00 00 00", "mov         dword ptr [eax],3")      # value item with arrows, like "Qualität"
    drop_temp(a)


def emit_options_page(a):
    """The settings page: the four switches (options_items), their texts (v11_text,
    switch_text), a switch is flipped (unlock_toggle, phys_toggle, v11_toggle, upd_toggle,
    play_toggle) and the input (options_select, options_toggle, options_left, options_right)."""
    # Options menu: the stock loop now stops after item 6 (quality); this adds the
    # language, the switches and "Zurück" (OPTIONS_ITEM_...). edi = menu, ebx = 0.
    a.label("options_items")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    switch_value(a, lambda a: ins(a, f"mov eax,{TXT_LANG_NAME}"), OPTIONS_Y_SWITCHES[0])
    switch_value(a, lambda a: flag_text(a, unlock_flag, TXT_UNLOCK_OFF), OPTIONS_Y_SWITCHES[1])
    switch_value(a, lambda a: flag_text(a, phys_flag, TXT_PHYS_OPT_OFF), OPTIONS_Y_SWITCHES[2])
    switch_value(a, v11_text_eax, OPTIONS_Y_SWITCHES[3])
    a.call("v11_builtin")                                 # V1.1 in mhk2-00.dat: a label, no arrows
    a.jcc_short("jne", "options_v11_switch")
    a.raw("8B 8F 38 01 00 00", "mov         ecx,dword ptr [edi+00000138h]")
    a.raw("C7 41 %02X 00 00 00 00" % ((-MENU_ITEM_SIZE) & 0xFF), "mov         dword ptr [ecx-%02Xh],0" % MENU_ITEM_SIZE)
    a.label("options_v11_switch")
    switch_value(a, lambda a: flag_text(a, upd_off_flag, TXT_UPD_ON), OPTIONS_Y_SWITCHES[4])
    add_item(a, TXT_BACK_OPTIONS, OPTIONS_Y_BACK, ADD_BUTTON)
    drop_temp(a)
    a.raw("83 C4 1C", "add         esp,1Ch")
    # two columns: the values right of the middle, the names as labels (filled in by opt_names)
    x_values = struct.unpack("<I", struct.pack("<f", OPTIONS_X_VALUES))[0]
    x_names = struct.unpack("<I", struct.pack("<f", OPTIONS_X_NAMES))[0]
    a.raw("8B 8F 34 01 00 00", "mov         ecx,dword ptr [edi+00000134h]")
    for item in OPTIONS_NAMED:
        off = item * MENU_ITEM_SIZE + 0x24
        a.raw("C7 81 %s %s" % (_le(off), _le(x_values)), "mov         dword ptr [ecx+%08Xh],%s" % (off, _imm(x_values)))
    for item in OPTIONS_NAMED:
        y = OPTIONS_Y[item] if item < len(OPTIONS_Y) else OPTIONS_Y_SWITCHES[item - OPTIONS_ITEM_LANG]
        a.raw("53", "push        ebx")
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CF", "mov         ecx,edi")
        a.call(ADD_LABEL)
        a.raw("59", "pop         ecx")
        a.raw("8B 8F 38 01 00 00", "mov         ecx,dword ptr [edi+00000138h]")
        a.raw("C7 41 %02X %s" % ((0x24 - MENU_ITEM_SIZE) & 0xFF, _le(x_names)),
              "mov         dword ptr [ecx-%02Xh],%s" % (MENU_ITEM_SIZE - 0x24, _imm(x_names)))
    a.call(GP_GET)
    info_new(a, "eax")
    a.raw("53", "push        ebx")                                   # displaced
    a.raw("8D 8C 24 A0 01 00 00", "lea         ecx,[esp+000001A0h]")  # displaced
    a.jmp(0x004206F8)

    # ecx = text id of "V1.1-Daten": TXT_V11_OFF + the switch (0 / 1), + 2 while the data
    # loaded now ("V1.1" in the phantom version, see version_detect) differ from it.
    # Clobbers eax, ecx.
    a.label("v11_text")
    a.call("v11_builtin")
    a.jcc_short("jne", "v11_text_switch")
    a.raw("B9 " + _le(TXT_V11_BUILTIN), "mov         ecx,%s" % _imm(TXT_V11_BUILTIN))
    a.raw("C3", "ret")
    a.label("v11_text_switch")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(V11_MARK), _le(V11_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (V11_MARK, _imm(V11_MAGIC)))
    a.raw("0F 94 C1", "sete        cl")
    a.call("v11_text_pc")
    a.label("v11_text_pc")
    a.raw("58", "pop         eax")
    disp = (VERSION_STRING + 3 - a.labels["v11_text_pc"]) & 0xFFFFFFFF
    a.raw("80 B8 %s 31" % _le(disp), "cmp         byte ptr [eax+%08Xh],31h" % disp)
    a.raw("0F 94 C0", "sete        al")
    a.raw("3A C1", "cmp         al,cl")
    a.jcc_short("je", "v11_text_same")
    a.raw("83 C1 02", "add         ecx,2")
    a.label("v11_text_same")
    a.raw("81 C1 " + _le(TXT_V11_OFF), "add         ecx,%s" % _imm(TXT_V11_OFF))
    a.raw("C3", "ret")

    # Flip a switch, refresh its menu text, play the menu's toggle sound.
    # esi = menu; keeps ebx, esi, edi, ebp.
    a.label("v11_toggle")
    a.call("v11_builtin")                                  # built in: nothing to switch
    a.jcc_short("jne", "v11_toggle_switch")
    a.raw("C3", "ret")
    a.label("v11_toggle_switch")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(V11_MARK), _le(V11_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (V11_MARK, _imm(V11_MAGIC)))
    a.jcc_short("je", "v11_toggle_store")
    a.raw("B9 " + _le(V11_MAGIC), "mov         ecx,%s" % _imm(V11_MAGIC))
    a.label("v11_toggle_store")
    a.raw("89 88 " + _le(V11_MARK), "mov         dword ptr [eax+%08Xh],ecx" % V11_MARK)
    a.call("v11_text")
    a.raw("BA " + _le(OPTIONS_ITEM_V11 * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_V11 * MENU_ITEM_SIZE + 8))
    a.jmp("switch_text_id")

    a.label("phys_toggle")
    a.call(GP_GET)
    a.raw("8B 48 4C", "mov         ecx,dword ptr [eax+4Ch]")
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("C1 EA 08", "shr         edx,8")
    a.raw("81 E1 FF 00 00 00", "and         ecx,0FFh")               # keep the game's own bool
    a.raw("81 FA " + _le(PHYS_OFF_MAGIC), "cmp         edx,%s" % _imm(PHYS_OFF_MAGIC))
    a.raw("BA " + _le(PHYS_MAGIC << 8), "mov         edx,%s" % _imm(PHYS_MAGIC << 8))      # off: on
    a.jcc_short("je", "phys_toggle_store")
    a.raw("BA " + _le(PHYS_OFF_MAGIC << 8), "mov         edx,%s" % _imm(PHYS_OFF_MAGIC << 8))  # on: off
    a.label("phys_toggle_store")
    a.raw("0B CA", "or          ecx,edx")
    a.raw("89 48 4C", "mov         dword ptr [eax+4Ch],ecx")
    a.raw("C1 E9 08", "shr         ecx,8")
    a.raw("81 F9 " + _le(PHYS_OFF_MAGIC), "cmp         ecx,%s" % _imm(PHYS_OFF_MAGIC))
    a.raw("0F 95 C1", "setne       cl")                     # switch_text: ecx != 0 is "An"
    a.raw("0F B6 C9", "movzx       ecx,cl")
    a.raw("BA " + _le(OPTIONS_ITEM_PHYS * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_PHYS * MENU_ITEM_SIZE + 8))
    a.raw("B8 " + _le(TXT_PHYS_OPT_OFF), "mov         eax,%s" % _imm(TXT_PHYS_OPT_OFF))
    a.jmp("switch_text")

    # "Nach Updates suchen": the marker means off, so the text is TXT_UPD_ON + (marker set).
    # Switched on while the check was skipped for the switch, the next main menu asks.
    a.label("upd_toggle")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(UPD_MARK), _le(UPD_OFF_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UPD_MARK, _imm(UPD_OFF_MAGIC)))
    a.jcc_short("je", "upd_toggle_store")
    a.raw("B9 " + _le(UPD_OFF_MAGIC), "mov         ecx,%s" % _imm(UPD_OFF_MAGIC))
    a.label("upd_toggle_store")
    a.raw("89 88 " + _le(UPD_MARK), "mov         dword ptr [eax+%08Xh],ecx" % UPD_MARK)
    a.call("upd_toggle_pc")
    a.label("upd_toggle_pc")
    a.raw("58", "pop         eax")
    disp = (UPD_STATE - a.labels["upd_toggle_pc"]) & 0xFFFFFFFF
    a.raw("83 B8 %s %02X" % (_le(disp), UPD_SWITCHED_OFF), "cmp         dword ptr [eax+%08Xh],%s" % (disp, _imm(UPD_SWITCHED_OFF)))
    a.jcc_short("jne", "upd_toggle_text")
    a.raw("83 A0 %s 00" % _le(disp), "and         dword ptr [eax+%08Xh],0" % disp)
    a.label("upd_toggle_text")
    a.raw("BA " + _le(OPTIONS_ITEM_UPD * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_UPD * MENU_ITEM_SIZE + 8))
    a.raw("B8 " + _le(TXT_UPD_ON), "mov         eax,%s" % _imm(TXT_UPD_ON))
    a.jmp("switch_text")

    a.label("unlock_toggle")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))
    a.jcc_short("je", "unlock_toggle_store")
    a.raw("B9 " + _le(UNLOCK_MAGIC), "mov         ecx,%s" % _imm(UNLOCK_MAGIC))
    a.label("unlock_toggle_store")
    a.raw("89 88 " + _le(UNLOCK_MARK), "mov         dword ptr [eax+%08Xh],ecx" % UNLOCK_MARK)
    a.raw("BA " + _le(OPTIONS_ITEM_UNLOCK * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_UNLOCK * MENU_ITEM_SIZE + 8))
    a.raw("B8 " + _le(TXT_UNLOCK_OFF), "mov         eax,%s" % _imm(TXT_UNLOCK_OFF))

    # ecx = the switch's new state (nonzero: on), eax = its text "off" (+ 1: "on"),
    # edx = offset of its item's text in the item list
    a.label("switch_text")
    a.raw("85 C9", "test        ecx,ecx")
    a.raw("0F 95 C1", "setne       cl")
    a.raw("0F B6 C9", "movzx       ecx,cl")
    a.raw("03 C8", "add         ecx,eax")
    a.label("switch_text_id")                 # ecx = the text id
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("52", "push        edx")
    a.raw("6A 00", "push        0")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.call(TEXTMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(GET_TEXT)
    a.raw("50", "push        eax")
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.raw("03 4C 24 04", "add         ecx,dword ptr [esp+4]")
    a.call(STR_ASSIGN)
    a.raw("5A", "pop         edx")
    drop_temp(a)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.label("play_toggle")                    # also called on its own: the menu's toggle sound
    a.raw("6A 01", "push        1")
    a.call("phys_toggle_pc")                  # position independent address of "MENU_toggle"
    a.label("phys_toggle_pc")
    a.raw("58", "pop         eax")
    disp = (STR_MENU_TOGGLE - a.labels["phys_toggle_pc"]) & 0xFFFFFFFF
    a.raw("8D 80 " + _le(disp), "lea         eax,[eax+%08Xh]" % disp)
    a.raw("50", "push        eax")
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(FIND_SOUND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "phys_toggle_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("phys_toggle_done")
    a.raw("C3", "ret")

    # "menu select": returns the item number for the stock jump table in eax.
    a.label("options_select")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 07", "cmp         eax,7")
    a.jcc_short("jb", "options_select_done")          # 1..6: stock items
    a.raw("83 F8 %02X" % OPTIONS_ITEM_BACK, "cmp         eax,%s" % _imm(OPTIONS_ITEM_BACK))
    a.jcc_short("ja", "options_select_done")
    a.jcc_short("je", "options_select_back")
    a.raw("8B D0", "mov         edx,eax")                # the language and the switches
    a.raw("8B 86 4C 01 00 00", "mov         eax,dword ptr [esi+0000014Ch]")
    a.raw("48", "dec         eax")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("ja", "options_select_toggle")
    a.raw("C6 86 9D 01 00 00 01", "mov         byte ptr [esi+0000019Dh],1")   # clicked an arrow: keep the mouse on it
    a.label("options_select_toggle")
    ins(a, "mov eax,edx; mov edx,1; cmp dword [esi+0x14C],1; jne options_select_way; neg edx; options_select_way:")
    a.call("options_toggle")
    a.raw("B8 02 00 00 00", "mov         eax,2")      # item 2 is a heading: the stock table does nothing
    a.raw("C3", "ret")
    a.label("options_select_back")
    a.raw("B8 07 00 00 00", "mov         eax,7")      # "Zurück" moved from item 7 to OPTIONS_ITEM_BACK
    a.label("options_select_done")
    a.raw("C3", "ret")

    # eax = item, edx = -1 left, +1 right: flips the switch of that item, if it is one, or steps the language. Keeps ebx, esi, edi, ebp.
    a.label("options_toggle")
    ins(a, f"cmp eax,{OPTIONS_ITEM_LANG}; je. lang_step")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_UNLOCK, "cmp         eax,%s" % _imm(OPTIONS_ITEM_UNLOCK))
    a.jcc_near("je", "unlock_toggle")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_PHYS, "cmp         eax,%s" % _imm(OPTIONS_ITEM_PHYS))
    a.jcc_near("je", "phys_toggle")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_V11, "cmp         eax,%s" % _imm(OPTIONS_ITEM_V11))
    a.jcc_near("je", "v11_toggle")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_UPD, "cmp         eax,%s" % _imm(OPTIONS_ITEM_UPD))
    a.jcc_near("je", "upd_toggle")
    a.raw("C3", "ret")

    # "menu left" / "menu right" on a switch
    a.label("options_left")
    ins(a, "mov eax,[esi+0x148]; mov edx,-1")
    a.call("options_toggle")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")   # displaced
    a.raw("C3", "ret")

    a.label("options_right")
    ins(a, "mov eax,[esi+0x148]; mov edx,1")
    a.call("options_toggle")
    a.raw("8B B6 48 01 00 00", "mov         esi,dword ptr [esi+00000148h]")   # displaced
    a.raw("C3", "ret")
