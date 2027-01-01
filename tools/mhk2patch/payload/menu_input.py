"""Menu input: held arrow keys repeat, no input from the loading, left / right on buttons, the
click of a button.
"""
from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def emit_nav_wrap(a):
    """Around the input of the main menu's pages: left / right on a button move the selection
    (nav_first, nav_wrap)."""
    # In place of the call of Menu::UpdateMainPages (ecx = menu, [esp+4] = frame time): left / right
    # on a button (item type 1) of any page but the name page is read first (nav_pre; the game's
    # and the patch's handlers ignore it there); after the page's input the selection moves like
    # up / down would move it (nav_move), unless the page or the item changed meanwhile or the
    # page took the move itself (the lists of achievements and saved challenges).
    a.label("nav_first")                                  # in place of the call of the settings page's input
    a.raw("51", "push        ecx")                     # (0x4149B2), the first page input of Menu::Update
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")       # the frame time
    a.call("rep_update")
    a.call("nav_pre")
    a.raw("59", "pop         ecx")
    a.jmp(OPTIONS_UPDATE)
    a.label("nav_wrap")
    ins(a, "push ecx; push [esp+8]")
    a.call("page_update")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov(a, "eax", CLK_PEND)                                # "menu select" on a button: its click, unless
    a.raw("85 C0", "test        eax,eax")                 # the page's input played a menu sound itself
    a.jcc_short("je", "nav_wrap_nav")
    t_store(a, CLK_PEND, 0)
    t_mov(a, "eax", CLK_N)
    t_mem(a, "3B", 0, CLK_BASE, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "nav_wrap_nav")
    t_mem(a, "FF", 0, CLK_OWN, "inc         dword ptr %s")
    a.raw("6A 01", "push        1")
    t_lea(a, "eax", STR_MENU_CLICK)
    a.raw("50", "push        eax")
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(FIND_SOUND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "nav_wrap_nav")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("nav_wrap_nav")
    t_mem(a, "8B", 0, NAV_PEND, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "nav_wrap_done")
    t_mov(a, "esi", NAV_MENU)
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    t_mem(a, "3B", 1, NAV_PAGE, "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "nav_wrap_done")
    a.raw("8B 8E 48 01 00 00", "mov         ecx,dword ptr [esi+00000148h]")
    t_mem(a, "3B", 1, NAV_ITEM, "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "nav_wrap_done")
    a.call("nav_move")
    a.label("nav_wrap_done")
    t_store(a, NAV_PEND, 0)
    t_store(a, REP_FIRE, 0)                                  # no repeat outside the menu's frame
    # A key was taken in this frame (KEY_SEEN; "menu select" may be a click: not that one): the mouse, shown for 3 s after a move, lets go.
    # Else Navigate selects the item under it again in the next frame, and the key had no effect. It takes over again when it moves.
    ins(a, f"mov esi,[esp+0x20]; cmp [ebp+{at(a, KEY_SEEN)}],0; je nav_wrap_mouse; cmp [esi+0x150],0; jle nav_wrap_mouse; call ch_click; jne nav_wrap_mouse; mov [ebp+{at(a, MOUSE_LET)}],1; mov ecx,esi; call {MENU_MOUSE_OFF}", "nav_wrap_mouse:")
    ins(a, "call sel_fix")               # the menu; a grey button that is selected
    a.raw("61", "popad")
    a.raw("59", "pop         ecx")
    a.raw("C2 04 00", "ret         4")


def emit_grey(a):
    """A grey button takes no focus: it is a label (type 0), which the keys and the mouse skip. Only the one that turns grey
    while it is selected stays selected until the selection leaves it (km_gheld)."""
    held, last, real = (f"[ebp+{at(a, name)}]" for name in ("km_gheld", "km_gritem", "km_greal"))
    page, menu = (f"[ebp+{at(a, name)}]" for name in ("km_gpage", "km_gmenu"))
    # Menu esi, at the end of each frame's input (nav_wrap; ebp = tune_T). Clobbers eax, ecx, edx.
    # km_gheld: the grey button stays a button (type 1), so it is drawn as selected and the keys lead on from it; "menu select" is not
    # read then (tune_pressed, read_hook). Once the selection is elsewhere, it becomes a label.
    ins(a, f"sel_fix:; cmp {held},0; je sel_fix_look; call sel_same; je sel_fix_look; cmp esi,{menu}; jne. sel_fix_drop; mov eax,[esi+0x140]; cmp eax,{page}; jne sel_fix_drop",
        f"mov eax,{last}; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; cmp ecx,[esi+0x138]; jae sel_fix_drop; call item_grey; jne sel_fix_drop; mov [ecx],0",
        f"sel_fix_drop:; mov {held},0; mov {real},0")
    # the item selected: a button; or a label, and in the last frame a button in this place: it has just turned grey
    ins(a, f"sel_fix_look:; mov eax,[esi+0x148]; test eax,eax; jl. sel_fix_none; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; cmp ecx,[esi+0x138]; jae. sel_fix_none",
        f"test [ecx],1; je sel_fix_label; call item_grey; je. sel_fix_store; mov {held},0; jmp. sel_fix_store",
        f"sel_fix_label:; mov edx,ecx; cmp {real},0; je sel_fix_up; call sel_same; jne sel_fix_up; call item_grey; jne sel_fix_up; mov [ecx],1; mov {held},1; jmp. sel_fix_store")
    # any other label (a page that opens on one, a row that is hidden now) passes the selection to the next item above that takes it, else below
    ins(a, f"sel_fix_up:; sub ecx,{MENU_ITEM_SIZE}; cmp ecx,[esi+0x134]; jb sel_fix_down; test [ecx],1; je sel_fix_up; jmp sel_fix_set",
        f"sel_fix_down:; mov ecx,edx", f"sel_fix_next:; add ecx,{MENU_ITEM_SIZE}; cmp ecx,[esi+0x138]; jae. sel_fix_none; test [ecx],1; je sel_fix_next",
        f"sel_fix_set:; mov {held},0; mov eax,ecx; sub eax,[esi+0x134]; xor edx,edx; mov ecx,{MENU_ITEM_SIZE}; div ecx; mov [esi+0x148],eax",
        f"sel_fix_store:; mov eax,[esi+0x148]; mov {last},eax; mov eax,[esi+0x140]; mov {page},eax; mov {menu},esi; mov {real},1; ret",
        f"sel_fix_none:; mov {held},0; mov {real},0; ret")
    # "Speichern" was pressed (menu esi, that item selected): it stays selected although it is grey now, also when the mouse came to it and
    # clicked in one frame. Clobbers eax.
    ins(a, f"sel_keep:; mov eax,[esi+0x148]; mov {last},eax; mov eax,[esi+0x140]; mov {page},eax; mov {menu},esi; mov {real},1; ret")
    # "equal": menu esi has the item, page and menu of the last frame selected. Clobbers eax.
    ins(a, f"sel_same:; cmp esi,{menu}; jne sel_same_out; mov eax,[esi+0x140]; cmp eax,{page}; jne sel_same_out; mov eax,[esi+0x148]; cmp eax,{last}", "sel_same_out:; ret")
    # "equal": the text of item ecx is a grey button's (a long text, so not inside its std::string). Clobbers eax.
    ins(a, "item_grey:; mov eax,[ecx+0x20]; and eax,0xFFFFFFF0; jne item_grey_long; inc eax; ret", "item_grey_long:; mov eax,[ecx+0xC]")
    # eax = a text: "equal" when it is a grey button's: "<color 128 128 128 255>..." (BUTTON_GREY).
    ins(a, f"grey_text:; cmp [eax],{GREY_TAG[0]}; jne grey_text_out; cmp [eax+7],{GREY_TAG[1]}", "grey_text_out:; ret")
    # Item eax of the page (grey_last: the last one added) cannot be used now: it stays in its place as a grey label with its own text (menu rule 27).
    # esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"grey_item:; imul eax,eax,{MENU_ITEM_SIZE}; add eax,[esi+0x134]; jmp grey_item_at", f"grey_last:; mov eax,[esi+0x138]; sub eax,{MENU_ITEM_SIZE}",
        "grey_item_at:; push edi; mov edi,eax; mov [edi],0; lea ecx,[edi+8]")
    a.call(STR_CSTR)
    ins(a, f"call grey_text; je grey_item_out; sub esp,0x80; push eax; push {TXT_GREY}; lea eax,[esp+8]; push eax; call tune_printf; add esp,12; mov edx,esp; lea ecx,[edi+8]; call str_setc; add esp,0x80",
        "grey_item_out:; pop edi; ret")
    # In place of Menu::AddButton for "Starte Meisterschaft" (ecx = menu, [esp+4] = the text): grey while a track of it is locked.
    ins(a, "champ_start:; mov eax,[esp+4]; call grey_text")
    a.jcc_near("je", ADD_LABEL)
    a.jmp(ADD_BUTTON)
    # In place of Menu::Navigate on the track page (ecx = menu): item 1, "Rennen starten", whose text the page has just set.
    ins(a, f"track_nav:; push ecx; mov ecx,[ecx+0x134]; add ecx,{MENU_ITEM_SIZE}; mov [ecx],1; call item_grey; jne track_nav_go; mov [ecx],0",
        "track_nav_go:; pop ecx")
    a.jmp(MENU_NAVIGATE)


def emit_held_keys(a):
    """Held arrow keys repeat (rep_update)."""
    # The held arrow keys ([esp+4] = the frame time): REP_FIRE gets the bit of each key that repeats
    # in this frame. Keeps all registers.
    a.label("rep_update")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_store(a, REP_FIRE, 0)
    a.raw("33 F6", "xor         esi,esi")                 # the keyboard device
    t_mov(a, "eax", REP_INJ)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("js", "rep_update_kb")                    # tests: read the keyboard even without the focus
    t_call_import(a, IMP_ACTIVEWINDOW)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "rep_update_keys")
    a.label("rep_update_kb")
    a.call(KB_INSTANCE)                                   # the keyboard's key maps (as the keyboard device's Read takes them)
    a.raw("8B F0", "mov         esi,eax")
    a.label("rep_update_keys")
    t_mov(a, "ebx", REP_INJ)
    a.raw("85 F6", "test        esi,esi")
    a.jcc_near("je", "rep_update_held")
    for k, vk in [*enumerate(vk for vk, _ in REP_KEYS), *((k, vk) for k, (vk, _) in KEY_STEPS.items())]:
        a.raw("6A %02X" % vk, "push        %s" % _imm(vk))
        a.raw("8B CE", "mov         ecx,esi")
        a.call(KB_HELD)
        a.raw("84 C0", "test        al,al")
        a.jcc_short("je", "rep_update_up%d" % k)
        a.raw("80 CB %02X" % (1 << k), "or          bl,%s" % _imm(1 << k))
        a.label("rep_update_up%d" % k)
    for k, vk in (*TAB_KEYS.items(), *HOT_KEYS.items()):
        ins(a, f"push {vk}; mov ecx,esi; call {KB_HELD}; test al,al; je rep_update_up{k}; or ebx,{1 << k}", f"rep_update_up{k}:")
    a.label("rep_update_held")
    for name, keys in (("tab", TAB_KEYS), ("hot", HOT_KEYS)):                   # Q and E; R, Entf and C: just pressed, one alone
        bit = min(keys)
        ins(a, f"mov eax,ebx; shr eax,{bit}; and eax,{sum(1 << k - bit for k in keys)}; mov ecx,[ebp+{at(a, 'km_%sheld' % name)}]; mov [ebp+{at(a, 'km_%sheld' % name)}],eax; not ecx; and eax,ecx",
            f"lea ecx,[eax-1]; test ecx,eax; je rep_update_{name}; xor eax,eax; rep_update_{name}:; mov [ebp+{at(a, 'km_%skey' % name)}],eax")
    ins(a, "push esi; mov esi,[esp+28]; push [esp+40]; call key_hold; pop esi")       # (the menu and the frame time)
    for k in range(len(REP_KEYS)):
        a.raw("F6 C3 %02X" % (1 << k), "test        bl,%s" % _imm(1 << k))
        a.jcc_short("jne", "rep_update_on%d" % k)
        t_store(a, REP_T + 4 * k, 0)
        a.jmp_short("rep_update_next%d" % k)
        a.label("rep_update_on%d" % k)
        t_mem(a, "D9", 0, REP_T + 4 * k, "fld         dword ptr %s")
        a.raw("D8 44 24 24", "fadd        dword ptr [esp+24h]")
        t_mem(a, "D9", 2, REP_T + 4 * k, "fst         dword ptr %s")
        t_mem(a, "D8", 3, "rep_delay", "fcomp       dword ptr %s")
        fpu_flags(a, 0x01)
        a.jcc_short("jne", "rep_update_next%d" % k)       # held shorter than REP_DELAY
        t_mem(a, "D9", 0, REP_T + 4 * k, "fld         dword ptr %s")
        t_mem(a, "D8", 4, "km_lrrate" if k > 1 else "rep_rate", "fsub        dword ptr %s")
        t_mem(a, "D9", 3, REP_T + 4 * k, "fstp        dword ptr %s")
        disp = tdisp(a, REP_FIRE)
        a.raw("83 8D %s %02X" % (_le(disp), 1 << k), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(1 << k)))
        t_mem(a, "FF", 0, REP_COUNT, "inc         dword ptr %s")
        a.label("rep_update_next%d" % k)
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def emit_load_input(a):
    """No key press or click from the loading: the first frames of the keyboard and the mouse
    (kb_sync, mouse_sync)."""
    # The keyboard update of the frame loop (ecx = the keyboard, [esp+4] = the frame time): during
    # the first INPUT_SYNC_FRAMES frames its presses (the set at +1Ch) are dropped again, as the
    # update itself clears them at its start (0x45FF37..0x45FF5B); keys held from the loading then
    # stand in the map of the last frame (+4) and never count as pressed.
    a.label("kb_sync")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(KB_UPDATE)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.call("tune_base")
    disp = tdisp(a, INPUT_SYNC)
    a.raw("83 BD %s %02X" % (_le(disp), INPUT_SYNC_FRAMES),
          "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(INPUT_SYNC_FRAMES)))
    a.jcc_short("jae", "kb_sync_done")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("8B 47 20", "mov         eax,dword ptr [edi+20h]")
    a.raw("8B 48 04", "mov         ecx,dword ptr [eax+4]")
    a.raw("8D 77 1C", "lea         esi,[edi+1Ch]")
    a.raw("51", "push        ecx")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(KB_SET_CLEAR)
    a.raw("8B 46 04", "mov         eax,dword ptr [esi+4]")
    a.raw("89 40 04", "mov         dword ptr [eax+4],eax")
    a.raw("8B 46 04", "mov         eax,dword ptr [esi+4]")
    a.raw("C7 46 08 00 00 00 00", "mov         dword ptr [esi+8],0")
    a.raw("89 00", "mov         dword ptr [eax],eax")
    a.raw("8B 46 04", "mov         eax,dword ptr [esi+4]")
    a.raw("89 40 08", "mov         dword ptr [eax+8],eax")
    a.label("kb_sync_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The mouse update of the frame loop (ecx = the mouse, [esp+4]), after the keyboard's: during
    # the first INPUT_SYNC_FRAMES frames the buttons of the last frame (+2Ch) become this frame's
    # (+30h), so no button counts as pressed (0x4603B0: +30h and not +2Ch). Counts the frame.
    a.label("mouse_sync")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(MOUSE_UPDATE)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.call("tune_base")
    disp = tdisp(a, INPUT_SYNC)
    a.raw("83 BD %s %02X" % (_le(disp), INPUT_SYNC_FRAMES),
          "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(INPUT_SYNC_FRAMES)))
    a.jcc_short("jae", "mouse_sync_done")
    a.raw("8B 51 30", "mov         edx,dword ptr [ecx+30h]")
    a.raw("89 51 2C", "mov         dword ptr [ecx+2Ch],edx")
    t_mem(a, "FF", 0, INPUT_SYNC, "inc         dword ptr %s")
    a.label("mouse_sync_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def emit_read_and_click(a):
    """InputController::Read with the repeats (read_hook), the click of a button (snd_hook),
    left / right as a pending move (nav_pre), the selection one item on or back (nav_move)."""
    # InputController::Read (0x45C890; ecx = the controller, [esp+4] = the action): a menu arrow
    # key that repeats in this frame (REP_FIRE) reads as pressed, the rest as the game reads it.
    a.label("read_hook")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    ins(a, f"cmp [ebp+{at(a, 'km_gheld')}],0; je read_hook_free")              # on a button that has just turned grey: no "menu select"
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "cmp eax,[esp+8]; jne read_hook_free; pop ebp")
    a.raw("D9 EE", "fldz")
    ins(a, "ret 4", "read_hook_free:")
    t_mov(a, "edx", REP_FIRE)
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "read_hook_game")
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")
    a.raw("51", "push        ecx")
    for k, (_, name) in enumerate(REP_KEYS):
        t_lea(a, "ecx", name)
        a.raw("3B C1", "cmp         eax,ecx")
        a.jcc_short("jne", "read_hook_not%d" % k)
        a.raw("F6 C2 %02X" % (1 << k), "test        dl,%s" % _imm(1 << k))
        a.jcc_short("jne", "read_hook_fire")
        a.label("read_hook_not%d" % k)
    a.raw("59", "pop         ecx")
    a.label("read_hook_game")
    a.raw("5D", "pop         ebp")
    for h, t in (("51", "push        ecx"), ("53", "push        ebx"), ("55", "push        ebp"),
                 ("56", "push        esi"), ("57", "push        edi")):
        a.raw(h, t)                                       # displaced
    a.jmp(INPUT_READ_BODY)
    a.label("read_hook_fire")
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("D9 E8", "fld1")
    a.raw("C2 04 00", "ret         4")

    # In SoundManager::Find (name at [esp+50h] after its push ebp): counts the finds of the menu's
    # click and toggle sounds in CLK_N. eax is free there.
    a.label("snd_hook")
    a.raw("55", "push        ebp")                                # displaced
    a.call("tune_base")
    a.raw("8B 44 24 50", "mov         eax,dword ptr [esp+50h]")
    t_lea(a, "edx", STR_MENU_CLICK)                                  # edx is free too (thiscall)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("je", "snd_hook_menu")
    t_lea(a, "edx", STR_MENU_TOGGLE)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jne", "snd_hook_go")
    a.label("snd_hook_menu")
    t_mem(a, "FF", 0, CLK_N, "inc         dword ptr %s")
    a.label("snd_hook_go")
    a.raw("8B E8", "mov         ebp,eax")                            # displaced: mov ebp,[esp+50h]
    a.jmp(SND_BACK)

    # NAV_PEND = -1 for "menu left", +1 for "menu right" while a button is selected, else 0.
    # ecx = menu. Keeps all registers.
    a.label("nav_pre")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_store(a, NAV_PEND, 0)
    t_store(a, CLK_PEND, 0)
    # KEY_SEEN: Q, E, R, Entf and the keys for more steps here, "menu back" too, which the game's pages read themselves; the rest in tune_pressed
    ins(a, *(f"{'mov' if not k else 'or'} edi,[ebp+{at(a, name)}]" for k, name in enumerate(("km_tabkey", "km_hotkey", "km_keys"))))
    # (no jne behind a look: prep_class5.py finds the one at "menu select" below by it)
    for name, key in (("back", STR_MENU_BACK), ("up", STR_MENU_UP), ("down", STR_MENU_DOWN)):
        t_lea(a, "eax", key)
        ins(a, f"push eax; call {INPUT_GET}; mov ecx,eax; call {INPUT_READ}")
        a.raw("D9 EE", "fldz")
        a.raw("DA E9", "fucompp")
        fpu_flags(a, 0x40)
        ins(a, f"je nav_pre_{name}; jmp nav_pre_no{name}; nav_pre_{name}:", "inc edi" if name == "back" else f"mov [ebp+{at(a, MOUSE_LET)}],0", f"nav_pre_no{name}:")
    # A click after such a key, before the mouse has moved: the mouse is shown again, so Navigate finds the item under it in this frame.
    # (After up / down a click is for the item selected, as in the game.)
    ins(a, f"mov [ebp+{at(a, KEY_SEEN)}],edi; cmp [ebp+{at(a, MOUSE_LET)}],0; je nav_pre_nolet; cmp [esi+0x150],0; jg nav_pre_let; call ch_click; je nav_pre_nolet",
        f"mov [esi+0x150],{MOUSE_TIME}; cmp byte [ebp+{at(a, MOUSE_SHOWN)}],0; jne nav_pre_let; mov byte [ebp+{at(a, MOUSE_SHOWN)}],1; push 1")
    t_call_import(a, IMP_SHOWCURSOR)
    ins(a, f"nav_pre_let:; mov [ebp+{at(a, MOUSE_LET)}],0", "nav_pre_nolet:")
    ins(a, f"call sel_same; je nav_pre_same; mov [ebp+{at(a, 'km_gheld')}],0", "nav_pre_same:")       # another page or menu by now
    t_mem(a, "89", 6, NAV_MENU, "mov         dword ptr %s,esi")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jl", "nav_pre_done")
    a.raw("8B 96 34 01 00 00", "mov         edx,dword ptr [esi+00000134h]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "nav_pre_done")
    a.raw("6B C8 %02X" % MENU_ITEM_SIZE, "imul        ecx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("83 3C 11 01", "cmp         dword ptr [ecx+edx],1")
    a.jcc_near("jne", "nav_pre_done")                    # no button: arrows (left / right change a value) or none
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    for page in NAV_NOT_PAGES:
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_near("je", "nav_pre_done")
    t_mem(a, "89", 1, NAV_PAGE, "mov         dword ptr %s,ecx")
    t_mem(a, "89", 0, NAV_ITEM, "mov         dword ptr %s,eax")
    for page in CLK_NOT_PAGES:
        if page not in NAV_NOT_PAGES:
            a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
            a.jcc_short("je", "nav_pre_lr")
    ins(a, f"cmp [ebp+{at(a, 'km_gheld')}],0; jne nav_pre_lr")          # (no click sound on a grey button)
    # "menu select" read straight (not through tune_pressed, which a test build serves from its
    # one-shot keys: this look must not take the key from the page's input)
    t_lea(a, "eax", STR_MENU_SELECT)
    a.raw("50", "push        eax")
    a.call(INPUT_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(INPUT_READ)
    a.raw("D9 EE", "fldz")
    a.raw("DA E9", "fucompp")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 40", "test        ah,40h")
    a.jcc_short("jne", "nav_pre_lr")                      # zero: not pressed
    t_mov(a, "eax", CLK_N)
    t_mem(a, "89", 0, CLK_BASE, "mov         dword ptr %s,eax")
    t_store(a, CLK_PEND, 1)
    t_store(a, KEY_SEEN, 1)
    a.label("nav_pre_lr")
    t_lea(a, "eax", STR_MENU_LEFT)
    a.call("tune_pressed")
    a.raw("B9 FF FF FF FF", "mov         ecx,0FFFFFFFFh")
    a.jcc_short("je", "nav_pre_set")
    t_lea(a, "eax", STR_MENU_RIGHT)
    a.call("tune_pressed")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.jcc_short("jne", "nav_pre_done")
    a.label("nav_pre_set")
    t_mem(a, "89", 1, NAV_PEND, "mov         dword ptr %s,ecx")
    a.label("nav_pre_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The selection of menu esi one item back (eax < 0) or on (eax > 0), as Menu::Navigate moves it:
    # labels (type 0) and lines (type 2) are skipped, the ends wrap; with its sound. ebp = tune_T.
    # Clobbers eax, ecx, edx.
    a.label("nav_move")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 %s" % _le(MENU_ITEM_SIZE), "mov         ecx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("8B D8", "mov         ebx,eax")                 # the number of items
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "nav_move_done")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("8B CB", "mov         ecx,ebx")                 # at most once round
    a.label("nav_move_next")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("jl", "nav_move_back")
    a.raw("40", "inc         eax")
    a.raw("3B C3", "cmp         eax,ebx")
    a.jcc_short("jl", "nav_move_type")
    a.raw("33 C0", "xor         eax,eax")
    a.jmp_short("nav_move_type")
    a.label("nav_move_back")
    a.raw("48", "dec         eax")
    a.jcc_short("jge", "nav_move_type")
    a.raw("8D 43 FF", "lea         eax,[ebx-1]")
    a.label("nav_move_type")
    a.raw("6B D0 %02X" % MENU_ITEM_SIZE, "imul        edx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 96 34 01 00 00", "add         edx,dword ptr [esi+00000134h]")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "nav_move_skip")
    a.raw("83 FA 02", "cmp         edx,2")
    a.jcc_short("jne", "nav_move_set")
    a.label("nav_move_skip")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "nav_move_next")
    a.jmp_short("nav_move_done")
    a.label("nav_move_set")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.raw("6A 01", "push        1")
    t_lea(a, "eax", STR_MENU_PRESELECT)
    a.raw("50", "push        eax")
    a.call(SOUND_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(SOUND_START)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "nav_move_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("nav_move_done")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")
