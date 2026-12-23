"""The tables ("Figuren", the grid of "Items", an item's variants; GRID_PAGES): the arrow keys move from cell to cell
(grid_nav), Enter opens and closes a cell (grid_enter, grid_back). And the keys for more than one step (key_step).
"""
from ..consts import *
from .common import *
from .ops import at, ins

SEL, PAGE, ITEMS, ITEMS_END = "[esi+0x148]", "[esi+0x140]", "[esi+0x134]", "[esi+0x138]"
ITEM_X, ITEM_Y = 0x24, 0x28                      # of an item: floats, x from the middle of the page


def emit_grid(a):
    """The cursor of the tables: grid_nav, page_target, grid_target, grid_adopt, grid_set, grid_enter, grid_back."""
    gsel, gstate, gx = at(a, "km_gsel"), at(a, "km_gstate"), at(a, "km_gx")

    # In place of the call of Menu::Navigate on the pages with values (ecx = esi = menu, ebp = tune_T, [esp+4] = the
    # frame time). In a table the keys go where grid_target says (Navigate steps by item number and still serves
    # the mouse, which opens the cell under it). Keeps ebx, esi, edi, ebp.
    ins(a, f"grid_nav:; mov eax,{PAGE}")
    for page in GRID_PAGES:
        ins(a, f"cmp eax,{page}; je. grid_nav_go")
    for page in TAB_ITEM0:
        ins(a, f"cmp eax,{page}; je. tab_nav")
    ins(a, f"cmp eax,{PAGE_KART}; je grid_nav_kart")
    a.jmp(MENU_NAVIGATE)

    # The edit page of "Tuning" is no table (left and right change the values), only up and down, and left and right on
    # a button, go by page_target.
    ins(a, "grid_nav_kart:; push edi; xor edi,edi")
    for way, name in ((1, STR_MENU_DOWN), (0, STR_MENU_UP)):
        t_lea(a, "eax", name)
        a.call("tune_pressed")
        ins(a, f"jne grid_nav_kart_no{way}; mov edi,{way + 1}", f"grid_nav_kart_no{way}:")
    ins(a, f"push {SEL}; push [esp+12]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    ins(a, "pop eax; test edi,edi; jne grid_nav_kart_way")
    t_mov(a, "ecx", NAV_PEND)
    ins(a, "test ecx,ecx; je grid_nav_kart_out")
    t_store(a, NAV_PEND, 0)
    ins(a, "mov [esi+0x150],0x358637BD; mov edi,4; test ecx,ecx; jns grid_nav_kart_way; dec edi",       # (the mouse lets go)
        "grid_nav_kart_way:; test eax,eax; jl grid_nav_kart_out",
        f"imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,{ITEMS}; mov ecx,[ecx+{ITEM_X}]; mov [ebp+{gx}],ecx",
        f"push eax; lea ecx,[edi-1]; call page_target; mov {SEL},eax; pop ecx; cmp edi,3; jb grid_nav_kart_out; cmp eax,ecx; je grid_nav_kart_out; call pick_sound",
        "grid_nav_kart_out:; pop edi; ret 4")

    ins(a, "grid_nav_go:; push edi; mov eax,1; call grid_adopt; xor edi,edi")      # edi = the way + 1
    for way, name in ((1, STR_MENU_DOWN), (0, STR_MENU_UP)):
        t_lea(a, "eax", name)
        a.call("tune_pressed")
        ins(a, f"jne grid_nav_no{way}; mov edi,{way + 1}", f"grid_nav_no{way}:")
    ins(a, f"push {SEL}; push [esp+12]; mov ecx,esi")
    a.call(MENU_NAVIGATE)
    ins(a, "pop eax; test edi,edi; jne grid_nav_way")
    t_mov(a, "ecx", NAV_PEND)                    # left / right on a closed cell or a button (nav_pre)
    ins(a, "test ecx,ecx; je grid_nav_mouse")
    t_store(a, NAV_PEND, 0)
    ins(a, "mov [esi+0x150],0x358637BD",         # the mouse, shown for 3 s after a move, lets go (1e-6 s left)
        "mov edi,4; test ecx,ecx; jns grid_nav_way; dec edi",
        "grid_nav_way:; test eax,eax; jl grid_nav_mouse; push eax; lea ecx,[edi-1]; call page_target; pop ecx",
        f"mov {SEL},eax; cmp eax,ecx; mov eax,2; je grid_nav_same; cmp edi,3; jb grid_nav_adopt; call pick_sound; jmp grid_nav_moved; grid_nav_same:; cmp edi,3; jb grid_nav_adopt; grid_nav_moved:; xor eax,eax; jmp grid_nav_adopt",
        "grid_nav_mouse:; xor eax,eax; test edi,edi; jne grid_nav_adopt; inc eax", "grid_nav_adopt:; call grid_adopt; pop edi; ret 4")

    # Another item is selected than the table knows: the old cell gets its arrows back, the new one is closed, or
    # open with bit 0 of eax (the mouse; not on a new page). The column up and down keep is the new item's, but not
    # with bit 1 (it was up or down). Clobbers eax, ecx, edx.
    ins(a, f"grid_adopt:; mov ecx,{SEL}; add ecx,2; mov edx,[ebp+{gsel}]; cmp ecx,edx; je grid_adopt_out",
        "test edx,edx; jne grid_adopt_known; xor eax,eax",
        f"grid_adopt_known:; cmp [ebp+{gstate}],{GRID_NONE}; je grid_adopt_new",
        f"imul edx,edx,{MENU_ITEM_SIZE}; add edx,{ITEMS}; mov [edx-{2 * MENU_ITEM_SIZE}],3",
        f"grid_adopt_new:; mov [ebp+{gsel}],ecx; mov [ebp+{gstate}],{GRID_NONE}; cmp ecx,2; jl grid_adopt_out",
        f"imul ecx,ecx,{MENU_ITEM_SIZE}; add ecx,{ITEMS}; test eax,2; jne grid_adopt_cell",
        f"mov edx,[ecx-{2 * MENU_ITEM_SIZE - ITEM_X}]; mov [ebp+{gx}],edx",
        f"grid_adopt_cell:; cmp [ecx-{2 * MENU_ITEM_SIZE}],3; jne grid_adopt_out; and eax,1; inc eax; call grid_set",
        "grid_adopt_out:; ret")

    # The selected cell is closed or open from now on (eax). Clobbers ecx, edx.
    ins(a, f"grid_set:; mov [ebp+{gstate}],eax; imul ecx,{SEL},{MENU_ITEM_SIZE}; add ecx,{ITEMS}",
        "lea edx,[eax+eax-1]; mov [ecx],edx; ret")
    assert (GRID_CLOSED * 2 - 1, GRID_OPEN * 2 - 1) == (1, 3)                      # a button, an arrow item

    # "menu back" with an open cell closes it: returns "equal" then, else "not equal". Clobbers eax, ecx, edx.
    ins(a, f"grid_back:; cmp [ebp+{gstate}],{GRID_OPEN}; jne grid_back_out; mov eax,{GRID_CLOSED}; call grid_set; cmp eax,eax",
        "grid_back_out:; ret")

    # "menu select" on a cell, not on one of its arrows: edx = menu+14Ch (0: the mouse is on its value, -1: a key).
    # Clobbers eax, ecx, edx.
    ins(a, f"grid_enter:; mov eax,[ebp+{gstate}]; cmp eax,{GRID_CLOSED}; jb grid_enter_out; mov eax,{GRID_OPEN}; je grid_enter_set",
        "test edx,edx; je grid_enter_out; dec eax", "grid_enter_set:; call grid_set", "grid_enter_out:; ret")

    # grid_target, but up and down from a value to the buttons lead to "Zurück" (GRID_BACK, model.page_target).
    ins(a, "page_target:; push eax; push ecx; call grid_target; pop ecx; pop edx; cmp ecx,2; jae page_target_out",
        f"mov ecx,{PAGE}")
    for page, (first, back) in GRID_BACK.items():
        ins(a, f"cmp ecx,{page}; jne page_target_no{page}; cmp edx,{first}; jge page_target_out; cmp eax,{first}; jl page_target_out",
            f"mov eax,{back}; ret", f"page_target_no{page}:")
    ins(a, "page_target_out:; ret")

    # Where does way ecx (0 up, 1 down, 2 left, 3 right) lead from item eax (model.grid_target)? Up and down to the
    # next row, there to the item nearest to km_gx; left and right to the next item of the row; round at the edges.
    # Among the buttons at the bottom (GRID_Y_BUTTONS): up and down from the button's own x.
    # Left and right from a button alone in its line (model.lone_target): to the first button of the line above, the last one of
    # the line below, or of the line on the other side.
    #   frame: +0 x, +4 y of the start, +8 the best score, +0Ch its item, +10h x, +14h y of an item, +18h the way, +1Ch its own x;
    #   then +0 the side (-1 above, 1 below), +20h the line's distance, +24h its buttons, +28h, +2Ch the best one's item and x
    # Returns eax. Clobbers ecx, edx.
    ins(a, "grid_target:; push ebx; push edi; sub esp,48; mov [esp+24],ecx; mov [esp+12],eax; mov [esp+8],0x7FFFFFFF",
        f"imul edi,eax,{MENU_ITEM_SIZE}; add edi,{ITEMS}; fld [edi+{ITEM_Y}]; fistp [esp+4]; lea eax,[edi+{ITEM_X}]; fld [eax]; fistp [esp+28]",
        f"cmp ecx,2; jae grid_target_x; lea eax,[ebp+{gx}]", "grid_target_x:; fld [eax]; fistp [esp+0]",
        f"mov edi,{ITEMS}; xor ebx,ebx",
        "grid_target_next:; mov eax,[edi]; test eax,eax; je. grid_target_skip; cmp eax,2; je. grid_target_skip",
        f"fld [edi+{ITEM_X}]; fistp [esp+16]; fld [edi+{ITEM_Y}]; fistp [esp+20]",
        f"mov eax,[esp+16]; mov edx,[esp+20]; cmp edx,{GRID_Y_BUTTONS}; jl grid_target_column; cmp [esp+4],{GRID_Y_BUTTONS}; jl grid_target_column",
        "sub eax,[esp+28]; jmp grid_target_dy; grid_target_column:; sub eax,[esp+0]; grid_target_dy:; sub edx,[esp+4]",
        "mov ecx,edx; add ecx,%d; cmp ecx,%d; mov ecx,[esp+24]; jbe grid_target_row" % (GRID_ROW_TOL, 2 * GRID_ROW_TOL),
        # an item of another row
        f"cmp ecx,2; jae grid_target_skip; test ecx,ecx; jne grid_target_down; neg edx",
        f"grid_target_down:; test edx,edx; jns grid_target_dx; add edx,{GRID_WRAP_Y}",
        "grid_target_dx:; mov ecx,eax; sar ecx,31; xor eax,ecx; sub eax,ecx; shl edx,12; add eax,edx; jmp grid_target_score",
        # one of the same row
        "grid_target_row:; cmp ecx,2; jb grid_target_skip; jne grid_target_right; neg eax",
        f"grid_target_right:; test eax,eax; je grid_target_skip; jns grid_target_score; add eax,{GRID_WRAP_X}",
        "grid_target_score:; cmp eax,[esp+8]; jge grid_target_skip; mov [esp+8],eax; mov [esp+12],ebx",
        f"grid_target_skip:; inc ebx; add edi,{MENU_ITEM_SIZE}; cmp edi,{ITEMS_END}; jb. grid_target_next",
        "cmp [esp+8],0x7FFFFFFF; jne. grid_target_out; mov ecx,[esp+24]; cmp ecx,2; jb. grid_target_out",
        f"cmp [esp+4],{GRID_Y_BUTTONS}; jl. grid_target_out; lea eax,[ecx+ecx-5]; mov [esp+0],eax",
        f"grid_line:; mov [esp+32],0x7FFFFFFF; mov [esp+36],0; mov edi,{ITEMS}; xor ebx,ebx",
        f"grid_line_next:; cmp [edi],1; jne grid_line_skip; fld [edi+{ITEM_Y}]; fistp [esp+20]; mov edx,[esp+20]; cmp edx,{GRID_Y_BUTTONS}; jl grid_line_skip",
        f"sub edx,[esp+4]; cmp [esp+0],0; jns grid_line_below; neg edx; grid_line_below:; cmp edx,{GRID_ROW_TOL}; jle grid_line_skip",
        f"fld [edi+{ITEM_X}]; fistp [esp+16]; mov eax,[esp+16]; mov ecx,edx; sub ecx,[esp+32]; cmp ecx,{-GRID_ROW_TOL}; jl grid_line_new; cmp ecx,{GRID_ROW_TOL}; jg grid_line_skip",
        "inc [esp+36]; mov ecx,eax; sub ecx,[esp+44]; cmp [esp+24],3; je grid_line_right; neg ecx",
        "grid_line_right:; test ecx,ecx; jle grid_line_skip; jmp grid_line_take",
        "grid_line_new:; mov [esp+32],edx; mov [esp+36],1", "grid_line_take:; mov [esp+44],eax; mov [esp+40],ebx",
        f"grid_line_skip:; inc ebx; add edi,{MENU_ITEM_SIZE}; cmp edi,{ITEMS_END}; jb. grid_line_next",
        "cmp [esp+36],2; jae grid_line_found; mov ecx,[esp+24]; lea ecx,[ecx+ecx-5]; mov eax,[esp+0]; neg eax; mov [esp+0],eax; cmp eax,ecx; jne. grid_line; jmp grid_target_out",
        "grid_line_found:; mov eax,[esp+40]; mov [esp+12],eax",
        "grid_target_out:; mov eax,[esp+12]; add esp,48; pop edi; pop ebx; ret")


def emit_key_step(a):
    """The keys Bild auf / ab, Pos1, Ende (key_step) and the rate of left and right (key_hold)."""
    keys, keyt, lrt = at(a, "km_keys"), "km_keyt", at(a, "km_lrt")
    # One of them pressed in this frame? Returns edx = +1 or -1 and km_steps = how often, or edx = 0. Clobbers eax.
    up = sum(1 << k for k, (_, n) in KEY_STEPS.items() if n > 0)
    ends = sum(1 << k for k, (_, n) in KEY_STEPS.items() if abs(n) == 100)
    ins(a, f"key_step:; mov eax,[ebp+{keys}]; xor edx,edx; test eax,eax; je key_step_out; mov [ebp+{keys}],0",
        f"mov [ebp+{at(a, 'km_steps')}],5; test eax,{ends}; je key_step_way; mov [ebp+{at(a, 'km_steps')}],100",
        f"key_step_way:; inc edx; test eax,{up}; jne key_step_out; neg edx", "key_step_out:; ret")

    # From rep_update, before its keys: ebx = the held keys (bits of REP_KEYS and KEY_STEPS), esi = menu, [esp+4] = the
    # frame time. Sets km_keys and km_lrrate. Clobbers eax, ecx, edx.
    ins(a, f"key_hold:; mov [ebp+{keys}],0")
    for k in sorted(KEY_STEPS):
        t = at(a, keyt, 4 * (k - 4))
        ins(a, f"test bl,{1 << k}; jne key_hold_on{k}; mov [ebp+{t}],0; jmp. key_hold_next{k}",
            f"key_hold_on{k}:; cmp [ebp+{t}],0; jne key_hold_more{k}; or [ebp+{keys}],{1 << k}",
            f"key_hold_more{k}:; fld [ebp+{t}]; fadd [esp+4]; fst [ebp+{t}]")
        if abs(KEY_STEPS[k][1]) == 100:
            ins(a, "fstp st(0)")
        else:
            ins(a, f"fcomp [ebp+{at(a, 'rep_delay')}]")
            fpu_flags(a, 0x01)
            ins(a, f"jne key_hold_next{k}; fld [ebp+{t}]; fsub [ebp+{at(a, 'rep_rate')}]; fstp [ebp+{t}]; or [ebp+{keys}],{1 << k}")
        a.label(f"key_hold_next{k}")
    # left and right: faster after a while, on a value (an arrow item) of VALUE_PAGES
    ins(a, f"mov eax,[ebp+{at(a, 'rep_rate')}]; mov [ebp+{at(a, 'km_lrrate')}],eax",
        f"test bl,12; jne key_hold_lr", f"key_hold_lr0:; mov [ebp+{lrt}],0; jmp key_hold_out", f"key_hold_lr:; mov eax,{PAGE}")
    for page in VALUE_PAGES:
        ins(a, f"cmp eax,{page}; je key_hold_page")
    ins(a, f"jmp key_hold_lr0", f"key_hold_page:; mov eax,{SEL}; test eax,eax; jl key_hold_lr0",
        f"imul eax,eax,{MENU_ITEM_SIZE}; add eax,{ITEMS}; cmp [eax],3; jne key_hold_lr0",
        f"fld [ebp+{lrt}]; fadd [esp+4]; fst [ebp+{lrt}]; fcomp [ebp+{at(a, 'rep_fast_after')}]")
    fpu_flags(a, 0x01)
    ins(a, f"jne key_hold_out; mov eax,[ebp+{at(a, 'rep_fast')}]; mov [ebp+{at(a, 'km_lrrate')}],eax", "key_hold_out:; ret 4")
    assert [vk for vk, _ in REP_KEYS[2:4]] == [0x25, 0x27]                          # bits 2 and 3: left, right
