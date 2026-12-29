"""The game's menu pages the patch adds to (main menu, name page, result pages) and small
routines every page uses.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_text_helpers(a):
    """Small routines the pages use: a string or an item gets a text (str_setc, item_setstr), a
    button and a page title from the text file (tune_button, tune_title)."""
    # ecx = a std::string, edx = a text: the string gets the text. Clobbers eax, ecx, edx.
    a.label("str_setc")
    a.raw("53", "push        ebx")
    a.raw("8B D9", "mov         ebx,ecx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("52", "push        edx")
    a.raw("8D 4C 24 04", "lea         ecx,[esp+4]")
    a.call(STR_CTOR)
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call(STR_ASSIGN)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # eax = item, edx = a text, esi = menu: the item shows the text. Clobbers eax, ecx, edx.
    a.label("item_setstr")
    a.raw("6B C8 %02X" % MENU_ITEM_SIZE, "imul        ecx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 8E 34 01 00 00", "add         ecx,dword ptr [esi+00000134h]")
    a.raw("83 C1 08", "add         ecx,8")
    a.jmp_short("str_setc")

    # A button with a text from the text file. eax = text id, edx = y, esi = menu.
    a.label("tune_button")
    a.raw("52", "push        edx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "50", "push        eax")
    a.raw("FF 74 24 1C", "push        dword ptr [esp+1Ch]")          # y
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("C3", "ret")

    # The page title from the text file. eax = text id, esi = menu.
    a.label("tune_title")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "50", "push        eax")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(SET_TITLE)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("C3", "ret")


def emit_main_page(a):
    """The main menu: the patch version under the buttons (main_build)."""
    # The main menu: the game's page, then the patch version under the buttons. ecx = menu.
    # A page of the walkthrough that waits comes first, in its place (tour_due; only in the main menu itself).
    a.label("main_build")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "eax", MAIN_PROGRAM)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "main_build_tour")
    a.raw("3B 48 04", "cmp         ecx,dword ptr [eax+4]")
    a.raw("B8 00 00 00 00", "mov         eax,0")
    a.jcc_short("jne", "main_build_tour")
    a.call("tour_due")
    a.label("main_build_tour")
    a.raw("5D", "pop         ebp")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jne", "tour_build")
    ins(a, "push ebp; call tune_base")            # back from a challenge's race: to the page it was started from
    t_mov(a, "eax", MAIN_PROGRAM)
    ins(a, "test eax,eax; je main_build_game; cmp ecx,[eax+4]; jne main_build_game")
    t_active(a)
    ins(a, "jne. ch_return", "main_build_game:; pop ebp")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "eax", MAIN_PROGRAM)                    # only the main menu itself (a race's overlay menu
    a.raw("85 C0", "test        eax,eax")         # also goes to page 0 when it closes)
    a.jcc_near("je", "main_build_done")
    a.raw("3B 70 04", "cmp         esi,dword ptr [eax+4]")
    a.jcc_near("jne", "main_build_done")
    a.call("ch_disarm")                           # a challenge drawn before ends here
    a.call("ach_first")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "68 " + _le(TXT_VERSION), "push        %s" % _imm(TXT_VERSION))
    a.raw("68 " + _le(MAIN_Y_VERSION), "push        %s" % _imm(MAIN_Y_VERSION))
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.call("upd_start")
    t_store(a, UPD_SHOWN, 0)
    t_mov(a, "eax", UPD_STATE)
    a.raw("83 F8 %02X" % UPD_NEWER, "cmp         eax,%s" % _imm(UPD_NEWER))
    a.jcc_near("jne", "main_build_done")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")   # the button's item number
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 " + _le(MENU_ITEM_SIZE), "mov         ecx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("F7 F1", "div         eax,ecx")
    t_mem(a, "89", 0, UPD_ITEM, "mov         dword ptr %s,eax")
    a.raw("81 EC 80 00 00 00", "sub         esp,80h")
    t_lea(a, "eax", UPD_TAG)
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_UPD_BUTTON), "push        %s" % _imm(TXT_UPD_BUTTON))
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("68 " + _le(MAIN_Y_UPDATE), "push        %s" % _imm(MAIN_Y_UPDATE))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.raw("81 C4 80 00 00 00", "add         esp,80h")
    t_store(a, UPD_SHOWN, 1)
    a.label("main_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def emit_name_page(a):
    """The name page: the name typed last is there again (name_build, name_prefill)."""
    # The name page (highscores, and renaming an own preset): the game's page, then the name typed
    # last goes into the field, the cursor behind it. Renaming puts the slot's name there afterwards.
    a.label("name_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.call("name_prefill")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The stored name into the name field, cursor at its end (if a name was stored).
    # esi = menu, ebx = GameParameters. Clobbers eax, ecx, edx.
    a.label("name_prefill")
    a.raw("81 BB %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.jcc_short("jne", "name_prefill_done")
    a.raw("8D 93 " + _le(NAME_OFFSET), "lea         edx,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call("str_setc")
    a.raw("8B 86 90 01 00 00", "mov         eax,dword ptr [esi+00000190h]")
    a.raw("89 86 74 01 00 00", "mov         dword ptr [esi+00000174h],eax")
    a.label("name_prefill_done")
    a.raw("C3", "ret")


def emit_action_pressed(a):
    """Was an action pressed in this frame (tune_pressed)?"""
    # Was the action pressed in this frame? eax = its name. Returns "equal" if it was.
    # Never "menu select" while a button that has just turned grey is selected (km_gheld).
    ins(a, f"tune_pressed:; cmp [ebp+{at(a, 'km_gheld')}],0; je tune_pressed_read")
    t_lea(a, "ecx", STR_MENU_SELECT)
    ins(a, "cmp eax,ecx; jne tune_pressed_read; test esp,esp; ret", "tune_pressed_read:")
    a.raw("50", "push        eax")
    a.call(INPUT_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(INPUT_READ)
    a.raw("D9 EE", "fldz")
    a.raw("DA E9", "fucompp")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 40", "test        ah,40h")       # C3: the value is zero, not pressed
    a.raw("C3", "ret")


def emit_result_input(a):
    """The input of the result pages, the name entry among them (result_update)."""
    # In place of the call that handles the result pages, the name entry among them
    # (ecx = menu, [esp+4] = frame time): while a slot is renamed, "Weiter" stores the typed
    # name in the slot and "menu back" leaves it as it was; both return to the page of own
    # presets. Typing is left to the game.
    a.label("result_update")
    a.raw("83 B9 40 01 00 00 0F", "cmp         dword ptr [ecx+00000140h],0Fh")
    a.jcc_near("je", "chres_update")
    a.raw("83 B9 40 01 00 00 %02X" % PAGE_NAME, "cmp         dword ptr [ecx+00000140h],%s" % _imm(PAGE_NAME))
    a.jcc_near("jne", RESULT_UPDATE)
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("83 BB %s %02X" % (_le(OWN_FLAG), OWN_FLAG_SEED), "cmp         dword ptr [ebx+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_SEED)))
    a.jcc_near("je", "seed_update")
    a.raw("83 BB %s %02X" % (_le(OWN_FLAG), OWN_FLAG_VAR), "cmp         dword ptr [ebx+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_VAR)))
    a.jcc_near("je", "vname_update")
    a.raw("83 BB %s 01" % _le(OWN_FLAG), "cmp         dword ptr [ebx+%08Xh],1" % OWN_FLAG)
    a.jcc_near("jne", "name_confirm_check")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_short("je", "rename_done")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # "Weiter"
    a.jcc_near("jne", "rename_game")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.call("lst_name_ptr")
    a.raw("6A 10", "push        10h")
    a.raw("52", "push        edx")
    a.raw("51", "push        ecx")
    t_call_import(a, IMP_LSTRCPYN)
    a.label("rename_done")
    a.raw("B8 01 00 00 00", "mov         eax,1")      # ends the renaming: back to the edit page, on "Umbenennen"
    a.call("lst_edit")
    a.jmp("tune_out")
    # A highscore name: "Weiter" with an empty field takes the stored name; a typed one is stored
    # (time trial names are stored again in name_confirm, which also stamps the phantom).
    a.label("name_confirm_check")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # "Weiter"
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 90 01 00 00 00", "cmp         dword ptr [esi+00000190h],0")   # the typed name's length
    a.jcc_short("jne", "name_confirm_store")
    a.call("name_prefill")
    a.jmp_short("rename_game")
    a.label("name_confirm_store")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.raw("8D BB " + _le(NAME_OFFSET), "lea         edi,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("33 C9", "xor         ecx,ecx")
    for off in (0, 4, 8, 12):
        a.raw("89 4F %02X" % off if off else "89 0F",
              "mov         dword ptr [edi+%s],ecx" % _imm(off) if off else "mov         dword ptr [edi],ecx")
    a.raw("6A %02X" % (PHANTOM_NAME_LEN + 1), "push        %s" % _imm(PHANTOM_NAME_LEN + 1))
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    t_call_import(a, IMP_LSTRCPYN)
    a.raw("C7 83 %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "mov         dword ptr [ebx+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.label("rename_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(RESULT_UPDATE)
