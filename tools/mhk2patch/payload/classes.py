"""The engine class menu with the new classes, their unlock chain and messages."""
from ..asm import _imm, _le
from ..consts import *
from .common import *


def menu_item(a, text_id, add_fn, y):
    a.raw("53", "push        ebx")                       # line 0
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")      # temp std::string
    a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
    a.raw("50", "push        eax")
    a.call(TEXTMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(GET_TEXT)
    a.raw("68 " + _le(y), "push        %s" % _imm(y))
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(add_fn)


def emit_class_menu(a):
    """The engine class menu's new entries (engine_menu_item) and what the menus and the track
    lock read of the progress, with "Alles freigeschaltet" (unlock_level, unlock_cmp2, unlock_test)."""
    # -- engine class menu: fourth and fifth entry ------------------------------
    # "Alles freigeschaltet": what the menus and the track lock read of the progress.
    # unlock_level: eax = GameParameters; ecx = the highest unlocked class (5 while the switch
    # is on). Keeps every other register.
    a.label("unlock_level")
    a.raw("8B 88 08 FD 00 00", "mov         ecx,dword ptr [eax+0000FD08h]")
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))
    a.jcc_short("jne", "unlock_level_done")
    a.raw("B9 05 00 00 00", "mov         ecx,5")
    a.label("unlock_level_done")
    a.raw("C3", "ret")
    # In place of "cmp dword ptr [eax+0FD08h],2" in the class menu (100 cc row): the same flags.
    a.label("unlock_cmp2")
    a.raw("51", "push        ecx")
    a.call("unlock_level")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")
    # In place of "test dword ptr [eax+0FD0Ch],edx" in the track lock (edx = the class's bit):
    # nonzero while the switch is on.
    a.label("unlock_test")
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))
    a.jcc_short("je", "unlock_test_on")
    a.raw("85 90 0C FD 00 00", "test        dword ptr [eax+0000FD0Ch],edx")
    a.raw("C3", "ret")
    a.label("unlock_test_on")
    a.raw("85 D2", "test        edx,edx")
    a.raw("C3", "ret")

    # A class is a button once the "highest unlocked class" counter has reached
    # it, and a greyed-out label before. esi = menu, ebx = 0.
    a.label("engine_menu_item")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    for cls, text_id, locked_id in ((3, TXT_200CC, TXT_200CC_LOCKED), (4, TXT_250CC, TXT_250CC_LOCKED)):
        a.call(GP_GET)
        a.call("unlock_level")
        a.raw("83 F9 %02X" % cls, "cmp         ecx,%d" % cls)
        a.jcc_short("jl", "engine_menu_locked_%d" % cls)
        menu_item(a, text_id, ADD_BUTTON, MENU_Y_CLASSES[cls])
        a.jmp_short("engine_menu_done_%d" % cls)
        a.label("engine_menu_locked_%d" % cls)
        menu_item(a, locked_id, ADD_LABEL, MENU_Y_CLASSES[cls])
        a.label("engine_menu_done_%d" % cls)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
    # the tuning class: an empty label (it is not shown) until championship 2 is won in 250 cc
    a.call(GP_GET)
    a.call("unlock_level")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_short("jl", "engine_menu_locked_5")
    menu_item(a, TXT_TUNING, ADD_BUTTON, MENU_Y_CLASSES[5])
    a.jmp_short("engine_menu_done_5")
    a.label("engine_menu_locked_5")
    menu_item(a, TXT_TUNING_HIDDEN, ADD_LABEL, MENU_Y_CLASSES[5])
    a.label("engine_menu_done_5")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("53", "push        ebx")                                   # displaced
    a.raw("8D 84 24 E8 08 00 00", "lea         eax,[esp+000008E8h]")  # displaced
    a.jmp(0x0041B3FC)


def emit_unlock_messages(a):
    """The unlock messages of the new classes (unlock_text, unlock_class_text)."""
    # -- unlock message: "championship 2 unlocked in this class" is text 580 + class,
    # but 584 is taken by another message (edi = class on entry, text id on return)
    a.label("unlock_text")
    a.raw("81 C7 " + _le(TXT_CHAMP2_UNLOCKED), "add         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED))   # displaced
    a.raw("81 FF " + _le(TXT_CHAMP2_UNLOCKED + 4), "cmp         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED + 4))
    a.jcc_short("jne", "unlock_text_ok")
    a.raw("BF " + _le(TXT_CHAMP2_UNLOCKED_250), "mov         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED_250))
    a.label("unlock_text_ok")
    a.raw("C3", "ret")

    # "next class unlocked" is text 584 + class: 588 would be the 250 cc message above, so
    # winning championship 2 in 250 cc (it unlocks the tuning class) shows a text of its own
    a.label("unlock_class_text")
    a.raw("81 C7 48 02 00 00", "add         edi,248h")                   # displaced
    a.raw("81 FF " + _le(TXT_CHAMP2_UNLOCKED_250), "cmp         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED_250))
    a.jcc_short("jne", "unlock_class_text_ok")
    a.raw("BF " + _le(TXT_TUNING_UNLOCKED), "mov         edi,%s" % _imm(TXT_TUNING_UNLOCKED))
    a.label("unlock_class_text_ok")
    a.raw("C3", "ret")


def emit_class_page(a):
    """The class page starts on the class chosen last (class_build)."""
    # The class page, after the game built it (ecx = menu): the cursor on the class chosen last
    # (GameParameters+10h) in place of 50 cc, if its item (class + 1) is a button.
    a.label("class_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call(GP_GET)
    a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")    # the class
    a.raw("40", "inc         eax")                              # its item
    a.raw("83 F8 %02X" % (len(MENU_Y_CLASSES) + 1), "cmp         eax,%s" % _imm(len(MENU_Y_CLASSES) + 1))
    a.jcc_short("jae", "class_build_done")                      # also a class < 0
    a.raw("6B D0 %02X" % MENU_ITEM_SIZE, "imul        edx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("8B 8E 38 01 00 00", "mov         ecx,dword ptr [esi+00000138h]")
    a.raw("2B 8E 34 01 00 00", "sub         ecx,dword ptr [esi+00000134h]")
    a.raw("3B D1", "cmp         edx,ecx")
    a.jcc_short("jae", "class_build_done")                      # no such item
    a.raw("03 96 34 01 00 00", "add         edx,dword ptr [esi+00000134h]")
    a.raw("83 3A 01", "cmp         dword ptr [edx],1")
    a.jcc_short("jne", "class_build_done")                      # a locked class: a label
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.label("class_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")
