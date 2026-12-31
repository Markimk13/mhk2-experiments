"""Helpers of the payload's parts: each emits a few instructions into the Asm it is given.

Most of the new code finds its data relative to one label: `call tune_base` leaves the
address of tune_T in ebp, and tdisp() is the displacement of an address from there
(t_mov, t_lea, t_mem ... use it). A helper that only one part uses is in that part's module.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .ops import at, ins


__all__ = ["cell_std", "char_of", "dbg_stamp", "emit_tune_base", "esp_op", "f32_bits", "fc", "fpu_flags",
           "get_text", "info_new", "button_way", "item_float", "list_side", "nav_keys", "nav_target", "on_key", "medal_strings_free", "medal_times", "open_page",
           "phys_flag", "push_seed", "rt_inc", "select_item", "shift_items", "st_inc", "st_unlock_id", "t_active", "tab_side", "t_call_import",
           "t_lea", "t_tour", "t_mem", "t_mov", "t_store", "tdisp", "upd_off_flag"]


T_REG = {"eax": 0x85, "ecx": 0x8D, "edx": 0x95, "ebx": 0x9D, "esi": 0xB5, "edi": 0xBD}


def emit_tune_base(a):
    """The new code is spread over many routines that call each other. Most of them take their
    addresses relative to one label: `call tune_base` leaves the address of tune_T in ebp, and
    tdisp() is the displacement of an address from there."""
    a.label("tune_base")
    a.call("tune_T")
    a.label("tune_T")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")


def f32_bits(v):                        # a float's bits, for an immediate
    return struct.unpack("<I", struct.pack("<f", v))[0]


def tdisp(a, target):                   # displacement of an address from tune_T
    target = a.later(target) if isinstance(target, str) else target
    return (target - a.labels["tune_T"]) & 0xFFFFFFFF


def t_mov(a, reg, target):              # mov reg,[ebp+disp]
    disp = tdisp(a, target)
    a.raw("8B %02X %s" % (T_REG[reg], _le(disp)), "mov         %s,dword ptr [ebp+%08Xh]" % (reg, disp))


def t_lea(a, reg, target):              # lea reg,[ebp+disp]
    disp = tdisp(a, target)
    a.raw("8D %02X %s" % (T_REG[reg], _le(disp)), "lea         %s,[ebp+%08Xh]" % (reg, disp))


def t_call_import(a, slot):
    disp = tdisp(a, slot)
    a.raw("FF 95 " + _le(disp), "call        dword ptr [ebp+%08Xh]" % disp)


# x87 or plain ops on [ebp+disp] (ebp = tune_T): op = opcode hex, r = ModRM reg field.
def cell_std(a):                        # displacement of item cell 0's default in tune_rows (the game's value; 8 a row)
    return tdisp(a, "tune_rows") + 8 * (ROW_ITEM_CELL0 - 1) + 6 & 0xFFFFFFFF


def t_mem(a, op, r, target, text):
    disp = tdisp(a, target)
    a.raw("%s %02X %s" % (op, 0x85 | r << 3, _le(disp)), text % ("[ebp+%08Xh]" % disp))


def push_seed(a):                       # the seed drawn as two arguments, its first and its last three digits; clobbers eax, ecx, edx
    ins(a, f"mov eax,[ebp+{at(a, CH_SEED0)}]; xor edx,edx; mov ecx,1000; div ecx; push edx; push eax")


def t_store(a, target, value):          # mov dword ptr [ebp+disp],imm32
    disp = tdisp(a, target)
    a.raw("C7 85 %s %s" % (_le(disp), _le(value)), "mov         dword ptr [ebp+%08Xh],%s" % (disp, _imm(value)))


def upd_off_flag(a):                  # flags: equal = "Nach Updates suchen" is off; clobbers eax, ecx
    a.call(GP_GET)
    a.raw("81 B8 %s %s" % (_le(UPD_MARK), _le(UPD_OFF_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UPD_MARK, _imm(UPD_OFF_MAGIC)))


REG_NO = {"eax": 0, "ecx": 1, "edx": 2, "ebx": 3, "esi": 6, "edi": 7}


def char_of(a, reg, label):
    """reg = an item or row offset of "Fahrer" (column * CHARS + character) -> the character:
    subtracts CHARS while it is CHARS or more. The row "Du" (offset CHARS_ITEM_DU, behind the
    column "Größe") gives CHARS, its line below the seven. The items of "Stärke" (CHARS_ITEM_STR..,
    the seven and "Du") count as those of "Größe"."""
    r = REG_NO[reg]
    assert CHARS_ITEM_DU == ROW_SIZE_DU - ROW_CHAR_TEMPO == 4 * CHARS
    assert CHARS_ITEM_STR == CHARS_ITEM_DU + 1 and CHARS_ITEM_STR_DU == CHARS_ITEM_DU + CHARS + 1
    a.raw("83 %02X %02X" % (0xF8 | r, CHARS_ITEM_STR), "cmp         %s,%s" % (reg, _imm(CHARS_ITEM_STR)))
    a.jcc_short("jb", label + "_str")
    a.raw("83 %02X %02X" % (0xE8 | r, CHARS + 1), "sub         %s,%s" % (reg, _imm(CHARS + 1)))
    a.label(label + "_str")
    a.raw("83 %02X %02X" % (0xF8 | r, CHARS_ITEM_DU), "cmp         %s,%s" % (reg, _imm(CHARS_ITEM_DU)))
    a.jcc_short("jne", label)
    a.raw("83 %02X %02X" % (0xE8 | r, CHARS_ITEM_DU - CHARS), "sub         %s,%s" % (reg, _imm(CHARS_ITEM_DU - CHARS)))
    a.jmp_short(label + "_done")
    a.label(label)
    a.raw("83 %02X %02X" % (0xF8 | r, CHARS), "cmp         %s,%s" % (reg, _imm(CHARS)))
    a.jcc_short("jb", label + "_done")
    a.raw("83 %02X %02X" % (0xE8 | r, CHARS), "sub         %s,%s" % (reg, _imm(CHARS)))
    a.jmp_short(label)
    a.label(label + "_done")


def get_text(a, text_push_hex, text_push_text):
    """GetText(temp string at [esp], id, line 0); the id is pushed by the given instruction.
    Needs 1Ch free bytes at [esp] for the temp string. Leaves eax = const char*."""
    a.raw("6A 00", "push        0")
    a.raw(text_push_hex, text_push_text)
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call(TEXTMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(GET_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)


def item_float(a, item, field, value):           # a float of an item: +24h its x from the middle, +28h its y
    off = MENU_ITEM_SIZE * item + field
    bits = struct.unpack("<I", struct.pack("<f", value))[0]
    a.raw("C7 80 %s %s" % (_le(off), _le(bits)), "mov         dword ptr [eax+%08Xh],%s" % (off, _imm(bits)))


def shift_items(a, label, ranges, dx):
    """The menu items of each (first, number) in `ranges` move by dx to the side. esi = menu. Clobbers eax, ecx."""
    bits = struct.unpack("<I", struct.pack("<f", dx))[0]
    a.raw("68 " + _le(bits), "push        %s" % _imm(bits))
    for k, (first, n) in enumerate(ranges):
        a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
        a.raw("05 " + _le(first * MENU_ITEM_SIZE), "add         eax,%s" % _imm(first * MENU_ITEM_SIZE))
        a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
        a.label("%s_x%d" % (label, k))
        a.raw("D9 40 24", "fld         dword ptr [eax+24h]")
        a.raw("D8 04 24", "fadd        dword ptr [esp]")
        a.raw("D9 58 24", "fstp        dword ptr [eax+24h]")
        a.raw("83 C0 %02X" % MENU_ITEM_SIZE, "add         eax,%s" % _imm(MENU_ITEM_SIZE))
        a.raw("49", "dec         ecx")
        a.jcc_short("jne", "%s_x%d" % (label, k))
    a.raw("59", "pop         ecx")


def c_disp(a, name):
    return tdisp(a, "top_consts") + 4 * TOP_CONSTS.index(name) & 0xFFFFFFFF


def fc(a, op, name):                            # x87 op with a constant of top_consts
    modrm = {"fld": ("D9", 0x85), "fmul": ("D8", 0x8D), "fadd": ("D8", 0x85), "fsub": ("D8", 0xA5),
             "fsubr": ("D8", 0xAD), "fdivr": ("D8", 0xBD), "fcom": ("D8", 0x95)}[op]
    d = c_disp(a, name)
    a.raw("%s %02X %s" % (modrm[0], modrm[1], _le(d)), "%-11s dword ptr [ebp+%08Xh]" % (op, d))


def t_active(a):                      # flags: equal = no challenge
    disp = tdisp(a, CH_ACTIVE)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)


def fpu_flags(a, mask):                 # after an x87 compare: test the C0 (1) / C3 (40h) bits
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 %02X" % mask, "test        ah,%s" % _imm(mask))


def esp_op(a, hex_op, reg_field, off, text):    # op [esp+off] with an 8- or 32-bit displacement
    if off < 0x80:
        a.raw("%s %02X 24 %02X" % (hex_op, 0x44 | reg_field << 3, off), text % ("[esp+%s]" % _imm(off)))
    else:
        a.raw("%s %02X 24 %s" % (hex_op, 0x84 | reg_field << 3, _le(off)), text % ("[esp+%08Xh]" % off))


def medal_times(a, dst):                # the three medal times as "mm:ss:hh" into std::strings at
    for k in range(3):               # [esp], [esp+20h], [esp+40h]; their texts to [esp+dst+4k]
        t_mem(a, "FF", 6, CH_MEDALS + 4 * k, "push        dword ptr %s")
        esp_op(a, "8D", 0, 0x20 * k + 4, "lea         eax,%s")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(TIME_TEXT)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(STR_CSTR)
        esp_op(a, "89", 0, dst + 4 * k, "mov         dword ptr %s,eax")


def medal_strings_free(a):
    for k in range(3):
        if k:
            esp_op(a, "8D", 1, 0x20 * k, "lea         ecx,%s")
        else:
            a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)


# A list page takes a pending left / right itself (after its Menu::Navigate): the move, and
# edi's bit for its own scrolling (bit 0 "down" for right, bit 1 "up" for left).
def list_side(a, prefix):
    t_mem(a, "8B", 0, NAV_PEND, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", prefix + "_noside")
    t_store(a, NAV_PEND, 0)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jg", prefix + "_right")
    a.raw("83 CF 02", "or          edi,2")
    a.jmp_short(prefix + "_side")
    a.label(prefix + "_right")
    a.raw("83 CF 01", "or          edi,1")
    a.label(prefix + "_side")
    a.call("nav_move")
    a.label(prefix + "_noside")


# A page that moves its selection itself reads "menu down" / "menu up" before its Menu::Navigate
# (a test build's one-shot keys are seen there too): edi bit 0 "down", bit 1 "up".
def nav_keys(a, prefix):
    a.raw("33 FF", "xor         edi,edi")
    on_key(a, STR_MENU_DOWN, "jne", prefix + "_nodown", near=False)
    a.raw("83 CF 01", "or          edi,1")
    a.label(prefix + "_nodown")
    on_key(a, STR_MENU_UP, "jne", prefix + "_noup", near=False)
    a.raw("83 CF 02", "or          edi,2")
    a.label(prefix + "_noup")


# The challenge pages' tab row (items tab0..tab0+3): a pending left / right on a tab (CHL_PREV, the
# item before this frame's input) chooses its neighbour, round the row, with the toggle sound
# (ch_tab_go). Q and E do it from every item, and a button below stays selected (km_chbtn, ch_keep), only
# "Löschen" does not: "Weiter". After the page's Menu::Navigate; ebx = GameParameters.
def tab_side(a, prefix, tab0, tab):              # tab: the page's one
    button0 = CHL_ITEM_SEED if tab0 else CH_ITEM_SEED
    ins(a, f"mov eax,[ebp+{at(a, 'km_tabkey')}]; test eax,eax; je {prefix}_nokey; mov [ebp+{at(a, 'km_tabkey')}],0; lea edx,[eax+eax-3]",      # Q, E
        f"mov ecx,[esi+0x148]; sub ecx,{button0 - 1}; cmp ecx,{CH_BTN_BACK + 1}; jbe {prefix}_key_button; xor ecx,ecx",
        f"{prefix}_key_button:", *([f"cmp ecx,{CH_BTN_MIDDLE + 1}; jne {prefix}_key_keep; inc ecx", f"{prefix}_key_keep:"] if tab == CH_TAB_LIST else []),
        f"mov [ebp+{at(a, 'km_chbtn')}],ecx",
        f"mov ecx,{tab}; mov eax,edx; jmp {prefix}_tab_add", f"{prefix}_nokey:")
    t_mem(a, "8B", 0, NAV_PEND, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", prefix + "_notab")
    t_mem(a, "8B", 1, CHL_PREV, "mov         ecx,dword ptr %s")
    if tab0:
        a.raw("83 E9 %02X" % tab0, "sub         ecx,%s" % _imm(tab0))
    a.raw("83 F9 %02X" % CH_TABS, "cmp         ecx,%s" % _imm(CH_TABS))
    a.jcc_short("jae", prefix + "_notab")
    a.label(prefix + "_tab_add")
    t_store(a, NAV_PEND, 0)
    a.raw("03 C8", "add         ecx,eax")
    a.jcc_short("jns", prefix + "_tab_hi")
    a.raw("B9 %s" % _le(CH_TABS - 1), "mov         ecx,%s" % _imm(CH_TABS - 1))
    a.label(prefix + "_tab_hi")
    a.raw("83 F9 %02X" % CH_TABS, "cmp         ecx,%s" % _imm(CH_TABS))
    a.jcc_short("jb", prefix + "_tab_go")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label(prefix + "_tab_go")
    # (past the tabs that are still locked; back at the page's own one: nothing, unless the mouse had left the cursor on another tab)
    ins(a, f"call ch_tab_open; jb {prefix}_tab_add; cmp ecx,{tab}; jne {prefix}_tab_other; mov eax,[ebp+{at(a, CHL_PREV)}]; cmp eax,{tab0 + tab}; je {prefix}_tab_same; sub eax,{tab0}; cmp eax,{CH_TABS}; jb {prefix}_tab_other",
        f"{prefix}_tab_same:; mov [ebp+{at(a, 'km_chbtn')}],0; mov eax,[ebp+{at(a, CHL_PREV)}]; mov [esi+0x148],eax; jmp {prefix}_notab", f"{prefix}_tab_other:")
    a.raw("51", "push        ecx")
    a.call("play_toggle")
    a.raw("59", "pop         ecx")
    a.jmp("ch_tab_go")
    a.label(prefix + "_notab")


def info_new(a, reg):                   # the page is new: its names and explanation come with the first frame (tune_info)
    a.raw("C7 8%d %s %s" % (3 if reg == "ebx" else 0, _le(INFO_SHOWN), _le(INFO_NEW)),
          "mov         dword ptr [%s+%08Xh],%s" % (reg, INFO_SHOWN, _imm(INFO_NEW)))


def button_way(a, prefix, first, done):
    """On a challenge page: a key on a button below the tabs or rows (CHL_PREV >= first) goes to the one that way
    (grid_target): left and right here, up and down when `done` (edi: nav_keys; from the tab row's items on: `done` with eax = the item)."""
    ins(a, f"mov eax,[ebp+{at(a, CHL_PREV)}]; cmp eax,{first}; jb {prefix}_noway; mov edx,[ebp+{at(a, NAV_PEND)}]; mov ecx,2; test edx,edx; js {prefix}_way; mov ecx,3; jne {prefix}_way",
        f"mov ecx,1; test edi,1; jne {prefix}_way; dec ecx; test edi,2; je {prefix}_noway",
        f"{prefix}_way:; mov [ebp+{at(a, NAV_PEND)}],0; mov [ebp+{at(a, 'km_gx')}],0; push ecx; call grid_target; pop ecx; mov [esi+0x148],eax; cmp ecx,2; jb. {done}",
        f"cmp eax,[ebp+{at(a, CHL_PREV)}]; je {prefix}_way_same; call pick_sound", f"{prefix}_way_same:; jmp. {prefix}_way_done", f"{prefix}_noway:")


def st_inc(a, name):                    # inc dword ptr [ebx+ST[name]] (ebx = GameParameters)
    a.raw("FF 83 " + _le(ST[name]), "inc         dword ptr [ebx+%08Xh]" % ST[name])


def rt_inc(a, target):                  # inc dword ptr [ebp+disp] (ebp = tune_T)
    t_mem(a, "FF", 0, target, "inc         dword ptr %s")


def dbg_stamp(a, target):               # target = the race clock of the last HUD frame (RT_LAST); x87 only
    t_mem(a, "D9", 0, RT_LAST, "fld         dword ptr %s")
    t_mem(a, "D9", 3, target, "fstp        dword ptr %s")


def st_unlock_id(a, key):
    a.raw("B8 " + _le(ACH[key]), "mov         eax,%s" % _imm(ACH[key]))
    a.call("st_unlock")


def on_key(a, key, cond, label, near=True):
    """The jump `cond` ("je", "jne") to a label when the menu's action (STR_MENU_BACK ...) was pressed in this frame. Clobbers eax, ecx, edx."""
    t_lea(a, "eax", key)
    a.call("tune_pressed")
    (a.jcc_near if near else a.jcc_short)(cond, label)


def open_page(a, page):
    """Menu::SetPage(page), esi = menu."""
    a.raw("6A %02X" % page, "push        %s" % _imm(page))
    a.raw("8B CE", "mov         ecx,esi")
    a.call(PAGE_SET)


def select_item(a, item):
    a.raw("C7 86 48 01 00 00 %s" % _le(item), "mov         dword ptr [esi+00000148h],%s" % _imm(item))


def t_tour(a, step):
    """Is a step of the walkthrough open (tour_open)? "below" if not; keeps every register."""
    a.raw("6A %02X" % step, "push        %s" % _imm(step))
    a.call("tour_open")


def nav_target(a, label, table, nav_n, last_item, item_edit):
    """The routine `label`: where the keys lead on a page with a list of presets (the tuning page, "Fahrer",
    "Items"). table: the moves (nav_n items per way), last_item: the entry selected last (PICK_LAST),
    item_edit: "Bearbeiten", which the walkthrough hides at first (its neighbours in the row stand in)."""
    # Where does way ecx (0 up, 1 down, 2 left, 3 right) lead from item eax of a list of presets?
    # Its table (pick_nav, list_nav), past what is hidden: up and down go on in the column; left and right take the
    # nearest shown entry above in that column (only the own column hides entries, items 0..),
    # else the next column. esi = menu, ebp = tune_T. Returns eax. Clobbers edx.
    nav = tdisp(a, table)
    a.label(label)
    a.raw("6B D1 %02X" % nav_n, "imul        edx,ecx,%s" % _imm(nav_n))
    a.raw("03 D0", "add         edx,eax")
    a.raw("0F B6 84 15 " + _le(nav), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % nav)
    a.raw("3D " + _le(last_item), "cmp         eax,%s" % _imm(last_item))
    a.jcc_short("jne", label + "_type")
    t_mov(a, "eax", PICK_LAST)
    a.label(label + "_type")
    a.raw("6B D0 %02X" % MENU_ITEM_SIZE, "imul        edx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 96 34 01 00 00", "add         edx,dword ptr [esi+00000134h]")
    a.raw("83 3A 00", "cmp         dword ptr [edx],0")
    a.jcc_short("jne", label + "_done")               # shown (a button)
    a.raw("83 F8 %02X" % item_edit, "cmp         eax,%s" % _imm(item_edit))
    a.jcc_short("jne", label + "_entry")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.raw("B8 " + _le(nav_n - 1), "mov         eax,%s" % _imm(nav_n - 1))      # left: "Zufall", the last item of the row
    a.jcc_short("je", label + "_type")
    a.raw("B8 " + _le(item_edit + 1), "mov         eax,%s" % _imm(item_edit + 1))
    a.jmp_short(label + "_type")
    a.label(label + "_entry")                         # a button behind it ("Weiter", pick_erw): the next one of the row
    a.jcc_short("jb", label + "_column")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("jae", label + "_on")
    a.raw("40", "inc         eax")
    a.jmp_short(label + "_type")
    a.label(label + "_column")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("jae", label + "_side")
    a.label(label + "_on")
    a.raw("6B D1 %02X" % nav_n, "imul        edx,ecx,%s" % _imm(nav_n))
    a.raw("03 D0", "add         edx,eax")
    a.raw("0F B6 84 15 " + _le(nav), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % nav)
    a.jmp_short(label + "_type")
    a.label(label + "_side")
    a.raw("8B D0", "mov         edx,eax")
    a.label(label + "_scan")
    a.raw("4A", "dec         edx")
    a.jcc_short("js", label + "_on")
    a.raw("50", "push        eax")
    a.raw("6B C2 %02X" % MENU_ITEM_SIZE, "imul        eax,edx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 86 34 01 00 00", "add         eax,dword ptr [esi+00000134h]")
    a.raw("83 38 00", "cmp         dword ptr [eax],0")
    a.raw("58", "pop         eax")
    a.jcc_short("je", label + "_scan")
    a.raw("8B C2", "mov         eax,edx")
    a.label(label + "_done")
    a.raw("C3", "ret")


def phys_flag(a):                     # flags: equal = switched on; clobbers eax, ecx
    a.call(GP_GET)
    a.raw("8B 40 4C", "mov         eax,dword ptr [eax+4Ch]")
    a.raw("C1 E8 08", "shr         eax,8")
    a.raw("3D " + _le(PHYS_OFF_MAGIC), "cmp         eax,%s" % _imm(PHYS_OFF_MAGIC))
    a.raw("0F 95 C0", "setne       al")                                       # on unless marked off
    a.raw("3C 01", "cmp         al,1")
