"""The page of the saved challenges: its rows and its input, the seed typed on the name page,
the result list of a challenge.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .challenge_levels import near
from .challenge_list_keys import list_input
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_list_page(a):
    """The list page of the saved challenges (chl_build) and what it uses: an entry is drawn
    (chl_load), "Speichern" / "Gespeichert" (ch_save_text), a label from the text file (tune_label)."""
    # Draws the entry CHL_SEL of the list page (newest first): its day, its seed, its version, its preset, CH_SAVED and
    # CH_BEST. ebx = GameParameters, ebp = tune_T. Keeps all registers.
    a.label("chl_load")
    a.raw("60", "pushad")
    a.call("lv_off")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "chl_load_done")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B F8", "mov         edi,eax")
    t_mem(a, "8B", 1, CHL_SEL, "mov         ecx,dword ptr %s")
    a.raw("3B CF", "cmp         ecx,edi")
    a.jcc_short("jae", "chl_load_close")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("48", "dec         eax")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_seek")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    t_mem(a, "89", 0, CH_DAY, "mov         dword ptr %s,eax")
    a.raw("0F B6 44 24 1D", "movzx       eax,byte ptr [esp+1Dh]")          # the entry's draw version
    t_mem(a, "89", 0, CH_VER, "mov         dword ptr %s,eax")
    ins(a, f"movzx eax,byte [esp+0x1E]; dec eax; mov [ebp+{at(a, CH_PRESET)}],eax")
    a.call("ch_arm")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.call("ch_draw")
    a.call("chl_find")
    a.raw("83 C4 20", "add         esp,20h")
    a.label("chl_load_close")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_load_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Item ecx of the page (esi = menu) says "Speichern" or, once the challenge is saved,
    # "Gespeichert", a label then. ebp = tune_T. Keeps all registers.
    a.label("ch_save_text")
    a.raw("60", "pushad")
    ins(a, f"imul eax,ecx,{MENU_ITEM_SIZE}; add eax,[esi+0x134]; mov [eax],1; cmp [ebp+{at(a, CH_SAVED)}],0; jl ch_save_type; mov [eax],0", "ch_save_type:")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("B8 " + _le(TXT_CH_SAVE), "mov         eax,%s" % _imm(TXT_CH_SAVE))
    disp = tdisp(a, CH_SAVED)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("jl", "ch_save_text_set")
    a.raw("B8 " + _le(TXT_CH_SAVED), "mov         eax,%s" % _imm(TXT_CH_SAVED))
    a.label("ch_save_text_set")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B C7", "mov         eax,edi")
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A label with a text from the text file. eax = text id, edx = y, esi = menu.
    a.label("tune_label")
    a.raw("52", "push        edx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "50", "push        eax")
    a.raw("FF 74 24 1C", "push        dword ptr [esp+1Ch]")          # y
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("C3", "ret")

    # The list page (ecx = menu): CHL_ROWS rows from CHL_TOP (buttons; labels behind the last
    # entry), "Seed eingeben", "Löschen", "Weiter", "Zurück", the tab row, the row of the driver, the pager, the preset, then the lines of
    # the challenge drawn (the selected one) and the title. Frame: +0 a std::string, +20h an entry,
    # +40h the handle, +44h the number of entries, +48h / +54h / +58h the seed, the day and the preset drawn before,
    # +4Ch / +50h the row's colour tags, +60h its preset's name or top speed, +80h the text, from CHL_F_BEST per row its best time (0: none), opening
    # and closing tag. A row's best time is a label of the second column (after all other items,
    # so the item numbers stay) in its medal's colour: the row's seed is drawn for the medal times
    # (ch_draw only computes), and the challenge drawn before is drawn again after the rows.
    CHL_F_BEST = 0x180
    CHL_F_OPEN, CHL_F_CLOSE = CHL_F_BEST + 4 * CHL_ROWS, CHL_F_BEST + 8 * CHL_ROWS
    CHL_FRAME = CHL_F_BEST + 12 * CHL_ROWS
    a.label("chl_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.raw("81 EC " + _le(CHL_FRAME), "sub         esp,%s" % _imm(CHL_FRAME))
    a.raw("C7 44 24 44 00 00 00 00", "mov         dword ptr [esp+44h],0")
    a.call("chl_open")
    a.raw("89 44 24 40", "mov         dword ptr [esp+40h],eax")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "chl_build_rows")
    a.call("chl_count")
    a.raw("89 44 24 44", "mov         dword ptr [esp+44h],eax")
    a.label("chl_build_rows")
    t_mem(a, "8B", 0, CH_SEED0, "mov         eax,dword ptr %s")
    a.raw("89 44 24 48", "mov         dword ptr [esp+48h],eax")
    ins(a, f"mov eax,[ebp+{at(a, CH_DAY)}]; mov [esp+0x54],eax; mov eax,[ebp+{at(a, CH_PRESET)}]; mov [esp+0x58],eax")
    a.raw("8B 44 24 44", "mov         eax,dword ptr [esp+44h]")
    t_mem(a, "89", 0, CHL_COUNT, "mov         dword ptr %s,eax")
    a.raw("33 FF", "xor         edi,edi")
    a.label("chl_build_row")
    t_mem(a, "8B", 0, CHL_TOP, "mov         eax,dword ptr %s")
    a.raw("03 C7", "add         eax,edi")
    a.raw("3B 44 24 44", "cmp         eax,dword ptr [esp+44h]")
    a.jcc_near("jae", "chl_build_empty")
    a.raw("8B 4C 24 44", "mov         ecx,dword ptr [esp+44h]")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("49", "dec         ecx")
    a.raw("8B 44 24 40", "mov         eax,dword ptr [esp+40h]")
    a.call("chl_seek")
    a.raw("8B 44 24 40", "mov         eax,dword ptr [esp+40h]")
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("chl_read")
    # an entry with a preset that no challenge has (an older or damaged file) is drawn with 250 cc: its row says so, without its time
    ins(a, f"movzx eax,byte [esp+0x3E]; dec eax; cmp eax,{CH_N_PRESETS}; jb chl_build_known; test eax,eax; jns chl_build_other; cmp [esp+0x20],0; jne chl_build_known",
        f"chl_build_other:; mov byte [esp+0x3E],{TUNE_PRESET_DEFAULT + 1}; mov [esp+0x28],0", "chl_build_known:")
    t_lea(a, "eax", "ch_tag_none")                                           # the colour: none
    a.raw("89 44 24 4C", "mov         dword ptr [esp+4Ch],eax")
    a.raw("89 44 24 50", "mov         dword ptr [esp+50h],eax")
    a.raw("83 7C 24 28 00", "cmp         dword ptr [esp+28h],0")            # no best time
    a.jcc_short("je", "chl_build_text")
    t_active(a)
    a.jcc_short("je", "chl_build_text")
    ins(a, f"mov eax,[esp+0x20]; mov [ebp+{at(a, CH_DAY)}],eax",           # the day: a daily one draws its driver and tuning from it
        f"movzx eax,byte [esp+0x3E]; dec eax; mov [ebp+{at(a, CH_PRESET)}],eax")
    a.raw("8B 44 24 24", "mov         eax,dword ptr [esp+24h]")            # the seed
    a.call("ch_draw")
    a.raw("8D 44 24 28", "lea         eax,[esp+28h]")                      # the best time
    a.call("ch_tags")
    a.raw("89 44 24 4C", "mov         dword ptr [esp+4Ch],eax")
    a.raw("89 54 24 50", "mov         dword ptr [esp+50h],edx")
    a.label("chl_build_text")
    for src, dst in ((0x28, CHL_F_BEST), (0x4C, CHL_F_OPEN), (0x50, CHL_F_CLOSE)):   # best time, tags
        a.raw("8B 44 24 %02X" % src, "mov         eax,dword ptr [esp+%s]" % _imm(src))
        a.raw("89 84 BC " + _le(dst), "mov         dword ptr [esp+edi*4+%08Xh],eax" % dst)   # ... of the row
    # the preset's name, with a tuning set the top speed
    ins(a, "movzx eax,byte [esp+0x3E]; lea edx,[esp+0x60]; dec eax; js chl_build_kmh; call tune_preset_name; jmp chl_build_track",
        f"chl_build_kmh:; push [esp+0x38]; push {TXT_CHL_KMH}; push edx; call tune_printf; add esp,12", "chl_build_track:")
    a.raw("8B 44 24 2C", "mov         eax,dword ptr [esp+2Ch]")            # the track
    a.raw("05 " + _le(TXT_TRACK0), "add         eax,%s" % _imm(TXT_TRACK0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    ins(a, "lea ecx,[esp+0x60]; push ecx")                                    # the preset or km/h
    a.raw("FF 74 24 38", "push        dword ptr [esp+38h]")                # start in percent
    a.raw("FF 74 24 38", "push        dword ptr [esp+38h]")                # metres
    a.raw("50", "push        eax")                                        # the track
    a.raw("8B 44 24 30", "mov         eax,dword ptr [esp+30h]")            # the day
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_build_random")
    a.call("ch_date")
    a.raw("51", "push        ecx")                                        # month
    a.raw("50", "push        eax")                                        # day of the month
    a.raw("68 " + _le(TXT_CHL_ROW_DAILY), "push        %s" % _imm(TXT_CHL_ROW_DAILY))
    a.raw("8D 84 24 9C 00 00 00", "lea         eax,[esp+0000009Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 20", "add         esp,20h")
    a.jmp_short("chl_build_add")
    a.label("chl_build_random")
    a.raw("68 " + _le(TXT_CHL_ROW), "push        %s" % _imm(TXT_CHL_ROW))
    a.raw("8D 84 24 94 00 00 00", "lea         eax,[esp+00000094h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 18", "add         esp,18h")
    a.label("chl_build_add")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("6B C7 %02X" % CH_Y_ROW_STEP, "imul        eax,edi,%s" % _imm(CH_Y_ROW_STEP))
    a.raw("05 " + _le(CH_Y_ROW0), "add         eax,%s" % _imm(CH_Y_ROW0))
    a.raw("50", "push        eax")
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.jmp_short("chl_build_next")
    a.label("chl_build_empty")                                           # no entry: an empty label
    a.raw("C7 84 BC %s 00 00 00 00" % _le(CHL_F_BEST), "mov         dword ptr [esp+edi*4+%08Xh],0" % CHL_F_BEST)
    a.raw("6B C7 %02X" % CH_Y_ROW_STEP, "imul        eax,edi,%s" % _imm(CH_Y_ROW_STEP))
    a.raw("05 " + _le(CH_Y_ROW0), "add         eax,%s" % _imm(CH_Y_ROW0))
    a.raw("50", "push        eax")
    t_lea(a, "eax", "ch_no_file")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.label("chl_build_next")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHL_ROWS, "cmp         edi,%s" % _imm(CHL_ROWS))
    a.jcc_near("jb", "chl_build_row")
    a.raw("8B 44 24 40", "mov         eax,dword ptr [esp+40h]")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "chl_build_buttons")
    a.call("chl_close")
    t_active(a)
    a.jcc_short("je", "chl_build_buttons")
    ins(a, f"mov eax,[esp+0x54]; mov [ebp+{at(a, CH_DAY)}],eax; mov eax,[esp+0x58]; mov [ebp+{at(a, CH_PRESET)}],eax")
    a.raw("8B 44 24 48", "mov         eax,dword ptr [esp+48h]")            # the challenge drawn before, again
    a.call("ch_draw")
    a.label("chl_build_buttons")
    for text_id in (TXT_CHL_SEED, TXT_CHL_DELETE, TXT_NEXT):                  # items CHL_ROWS..
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(CH_Y_BOTTOM), "mov         edx,%s" % _imm(CH_Y_BOTTOM))
        a.call("tune_button")
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(CH_Y_BACK), "mov         edx,%s" % _imm(CH_Y_BACK))
    a.call("tune_button")
    a.raw("B8 " + _le(CH_TAB_LIST), "mov         eax,%s" % _imm(CH_TAB_LIST))   # the tab row, Gespeicherte active
    a.call("ch_tabs")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    for k, x in enumerate(CH_X_BOTTOM):
        item_float(a, CHL_ITEM_SEED + k, 0x24, x)
    for k in range(CHL_ROWS):
        item_float(a, k, 0x24, CHL_X_ROWS)
    a.raw("83 7C 24 44 00", "cmp         dword ptr [esp+44h],0")
    a.jcc_short("jne", "chl_build_have")
    a.raw("68 " + _le(TXT_CHL_EMPTY), "push        %s" % _imm(TXT_CHL_EMPTY))   # no entry at all
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("8D 94 24 80 00 00 00", "lea         edx,[esp+00000080h]")
    a.call("item_setstr")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    item_float(a, 0, 0x24, 0.0)                                              # in the middle: at the rows' x it left the picture
    ch_select(a, CHL_ITEM_SEED)
    a.jmp("chl_build_title")
    a.label("chl_build_have")
    # CHL_ITEM_DRIVER, an empty label (where Level has the choice of its list), LV_ITEM_PAGER, the preset
    ins(a, f"mov eax,1; mov edx,{CH_Y_DRIVER}; call ch_row_add; mov eax,{TXT_OPT_EMPTY}; mov edx,{CH_Y_HEAD}; call tune_label",
        f"mov eax,[ebp+{at(a, CHL_TOP)}]; mov ecx,[esp+0x44]; call ch_pager; xor eax,eax; mov edx,{CH_Y_PRESET}; call ch_row_label")
    t_active(a)
    a.jcc_short("je", "chl_build_times")
    a.call("ch_lines")
    a.label("chl_build_times")                         # the second column: the rows' best times
    a.raw("33 FF", "xor         edi,edi")
    a.label("chl_build_time")
    a.raw("8B 84 BC " + _le(CHL_F_BEST), "mov         eax,dword ptr [esp+edi*4+%08Xh]" % CHL_F_BEST)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "chl_build_time_next")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("FF B4 BC " + _le(CHL_F_CLOSE), "push        dword ptr [esp+edi*4+%08Xh]" % CHL_F_CLOSE)
    a.raw("50", "push        eax")
    a.raw("FF B4 BC " + _le(CHL_F_OPEN + 8), "push        dword ptr [esp+edi*4+%08Xh]" % (CHL_F_OPEN + 8))
    a.raw("68 " + _le(TXT_CHL_TIME), "push        %s" % _imm(TXT_CHL_TIME))
    a.raw("8D 84 24 90 00 00 00", "lea         eax,[esp+00000090h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("6B C7 %02X" % CH_Y_ROW_STEP, "imul        eax,edi,%s" % _imm(CH_Y_ROW_STEP))
    a.raw("05 " + _le(CH_Y_ROW0), "add         eax,%s" % _imm(CH_Y_ROW0))
    a.raw("50", "push        eax")
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    bits = struct.unpack("<I", struct.pack("<f", CHL_X_TIME))[0]
    a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
    a.call("st_last_x")
    a.label("chl_build_time_next")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHL_ROWS, "cmp         edi,%s" % _imm(CHL_ROWS))
    a.jcc_near("jb", "chl_build_time")
    ch_select(a, CHL_ITEM_NEXT)                        # as on the other pages; whoever opens it may choose another item
    a.label("chl_build_title")
    a.raw("B8 " + _le(TXT_CH_TITLE), "mov         eax,%s" % _imm(TXT_CH_TITLE))   # a tab of the challenge page
    a.call("tune_title")
    ins(a, f"mov ecx,[esi+0x134]; add ecx,{CHL_ITEM_TAB0 * MENU_ITEM_SIZE}; mov edx,{TAB_X_KEYS[0]}; call tab_keys_label; call hot_hint")
    a.raw("81 C4 " + _le(CHL_FRAME), "add         esp,%s" % _imm(CHL_FRAME))
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def emit_list_input(a):
    """The list page's input: list_input with its own ways, "Löschen", "Weiter", "Seed eingeben"."""
    m = lambda name, off=0: at(a, name, off)
    next_ = CHL_ITEM_NEXT
    # What list_input asks for: the list in the file, newest first. No entry: "Seed eingeben", all that works then. Clobbers ecx.
    near(a, f"chl_cur:; mov eax,[ebp+{m(CHL_SEL)}]; ret", f"chl_total:; mov eax,[ebp+{m(CHL_COUNT)}]; ret",
         f"chl_goto:; pushad; mov [ebp+{m(CHL_SEL)}],eax; mov edx,[ebp+{m(CHL_TOP)}]; cmp eax,edx; jae chl_goto_low; mov edx,eax",
         f"chl_goto_low:; sub eax,{CHL_ROWS - 1}; cmp edx,eax; jge chl_goto_top; mov edx,eax", f"chl_goto_top:; mov [ebp+{m(CHL_TOP)}],edx; call chl_load; popad; ret",
         f"chl_row:; mov eax,{CHL_ITEM_SEED}; cmp [ebp+{m(CHL_COUNT)}],0; je chl_row_out; mov eax,[ebp+{m(CHL_SEL)}]; sub eax,[ebp+{m(CHL_TOP)}]", "chl_row_out:; ret",
         f"chl_first:; jmp chl_row", f"chl_over:; jmp chl_row", f"chl_head:; mov eax,{CHL_ITEM_TAB0 + CH_TAB_LIST}; ret", f"chl_next:; mov eax,{next_}; ret",
         # the driver, for a daily one, whose day fixes it, "Weiter" below the rows and the row above the buttons; with no entry the tab
         f"chl_driver:; mov ecx,[esi+0x134]; cmp [ecx+{CHL_ITEM_DRIVER * MENU_ITEM_SIZE}],3; mov eax,{CHL_ITEM_DRIVER}; ret",
         f"chl_below:; call chl_driver; je chl_below_out; mov eax,{next_}", "chl_below_out:; ret",
         f"chl_above:; cmp [ebp+{m(CHL_COUNT)}],0; je chl_head; call chl_driver; jne chl_row; ret")
    list_input(a, "chl", PAGE_CHL, CH_TAB_LIST)
    ins(a, "jmp. chl_update_delete", "chl_update_enter:; jmp. chl_update_down_driver")          # Enter on a row: "Weiter"
    a.label("chl_update_go")
    disp = tdisp(a, CHL_COUNT)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "tune_out")
    t_active(a)
    a.jcc_near("je", "tune_out")
    t_store(a, "km_chpage", PAGE_CHL)
    a.raw("8B CE", "mov         ecx,esi")
    a.call(START_RACE)
    a.jmp("tune_out")
    a.label("chl_update_delete")                         # "Löschen": the question first (conf_update)
    disp = tdisp(a, CHL_COUNT)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "tune_out")
    t_store(a, CONF_KIND, CONF_CHL)
    ch_page(a, PAGE_CONF)
    a.jmp("tune_out")
    a.label("chl_delete_yes")                            # from conf_update: the entry CHL_SEL goes
    t_mem(a, "8B", 1, CHL_COUNT, "mov         ecx,dword ptr %s")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "tune_out")
    t_mem(a, "8B", 0, CHL_SEL, "mov         eax,dword ptr %s")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("49", "dec         ecx")
    a.call("chl_delete")
    a.call("play_toggle")
    t_mem(a, "8B", 1, CHL_COUNT, "mov         ecx,dword ptr %s")
    a.raw("49", "dec         ecx")
    t_mem(a, "89", 1, CHL_COUNT, "mov         dword ptr %s,ecx")
    ins(a, "je. chl_delete_show")                        # the last one went: nothing to draw
    t_mem(a, "8B", 0, CHL_SEL, "mov         eax,dword ptr %s")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jb", "chl_update_sel_ok")
    a.raw("8D 41 FF", "lea         eax,[ecx-1]")
    t_mem(a, "89", 0, CHL_SEL, "mov         dword ptr %s,eax")
    a.label("chl_update_sel_ok")
    t_mem(a, "8B", 2, CHL_TOP, "mov         edx,dword ptr %s")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("jbe", "chl_update_top_sel")
    a.raw("8B D0", "mov         edx,eax")
    a.label("chl_update_top_sel")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("83 E8 %02X" % CHL_ROWS, "sub         eax,%s" % _imm(CHL_ROWS))
    a.jcc_short("jns", "chl_update_top_max")
    a.raw("33 C0", "xor         eax,eax")
    a.label("chl_update_top_max")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("jle", "chl_update_top_ok")
    a.raw("8B D0", "mov         edx,eax")
    a.label("chl_update_top_ok")
    t_mem(a, "89", 2, CHL_TOP, "mov         dword ptr %s,edx")
    a.call("chl_load")
    ins(a, "chl_delete_show:; call chl_row; jmp. chl_update_show")
    a.label("chl_update_seed")                           # the game's name page takes the seed (ch_update comes here too)
    ins(a, f"mov eax,[esi+0x140]; mov [ebp+{at(a, 'km_chseed')}],eax")
    ch_page(a, PAGE_NAME)
    a.raw("C7 83 %s %s" % (_le(OWN_FLAG), _le(OWN_FLAG_SEED)),
          "mov         dword ptr [ebx+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_SEED)))
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    t_lea(a, "edx", "ch_no_file")                            # an empty field
    a.call("str_setc")
    a.raw("C7 86 74 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000174h],0")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    for text_id, item in ((TXT_CHL_SEED_TITLE, 3), (TXT_CHL_SEED_PROMPT, 2)):   # the title, the prompt
        a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.call("tune_printf")
        a.raw("83 C4 08", "add         esp,8")
        a.raw("B8 %s" % _le(item), "mov         eax,%s" % _imm(item))
        a.raw("8B D4", "mov         edx,esp")
        a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")


def emit_seed_page(a):
    """The name page while it takes a seed (seed_update), and the result list of a challenge
    (chres_update)."""
    # The name page while it takes a seed (from result_update; ebx = GameParameters, esi = menu):
    # "Weiter" draws the random challenge of the typed seed and shows it on the challenge page;
    # "menu back" (or an empty field) returns to the tab it came from, on "Seed eingeben"; after a text that is no seed
    # (ch_parse) the prompt says so in orange (TXT_CHL_SEED_BAD) and the text stays to be corrected. Typing is left to
    # the game, which takes only digits and spaces here (name_char). Space is "menu select" too, which leads from the field to
    # "Weiter": when the text grew with it, the field stays selected, so "341 720" can be typed as the pages show it.
    a.label("seed_update")
    t_lea(a, "eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "seed_update_back")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # "Weiter"
    a.jcc_near("jne", "seed_update_field")
    a.raw("83 BE 90 01 00 00 00", "cmp         dword ptr [esi+00000190h],0")   # nothing typed
    a.jcc_near("je", "seed_update_back")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.call("ch_parse")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "seed_update_bad")
    ins(a, f"cmp [ebp+{at(a, 'km_chseed')}],{PAGE_TP}; je. tp_seed")
    t_mem(a, "89", 2, CH_VER, "mov         dword ptr %s,edx")
    a.raw("50", "push        eax")
    t_store(a, CH_DAY, 0)
    a.call("lv_off")
    a.call("ch_arm")
    a.raw("58", "pop         eax")
    a.call("ch_pick_preset")
    a.call("ch_draw")
    a.call("chl_find")
    ch_page(a, PAGE_CH)
    a.jmp("tune_out")
    ins(a, "seed_update_field:; mov edi,[esi+0x190]; push [esp+0x14]; mov ecx,esi")          # the text's length; the frame time
    a.call(RESULT_UPDATE)
    ins(a, "cmp [esi+0x190],edi; jbe. tune_out; mov [esi+0x148],1; jmp. tune_out")
    a.label("seed_update_bad")                             # no seed: the prompt says so, the text stays
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("68 " + _le(TXT_CHL_SEED_BAD), "push        %s" % _imm(TXT_CHL_SEED_BAD))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B8 02 00 00 00", "mov         eax,2")                 # the prompt
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")
    a.label("seed_update_back")
    ins(a, f"push [ebp+{at(a, 'km_chseed')}]; mov ecx,esi")
    a.call(PAGE_SET)
    ins(a, f"mov eax,{CH_ITEM_SEED}; cmp [ebp+{at(a, 'km_chseed')}],{PAGE_CH}; je seed_update_from; mov eax,{CHL_ITEM_SEED}",
        "seed_update_from:; mov [esi+0x148],eax")
    a.jmp("tune_out")

    # The result list of a challenge (page 0Fh, from result_update): "menu select" on item 1
    # (the game's "Phantom Kart übertragen", which says "Speichern" in a challenge) saves it.
    a.label("chres_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("je", "chres_update_game")
    # two players without time for another try: "Rennen wiederholen" is no button, the way out is selected (the page selects item 0)
    ins(a, "mov eax,[esi+0x148]; mov ecx,[esi+0x134]; or eax,[ecx]; jne chres_update_one")
    ch_select(a, RESULT_ITEM_MENU)
    a.label("chres_update_one")
    a.raw("83 BE 48 01 00 00 01", "cmp         dword ptr [esi+00000148h],1")
    a.jcc_short("jne", "chres_update_game")
    t_lea(a, "eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "chres_update_game")
    t_mov(a, "ebx", GP_POINTER)
    a.call("ch_save")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.call("ch_save_text")
    a.call("play_toggle")
    a.call("sel_keep")
    a.jmp("tune_out")
    a.label("chres_update_game")
    # with a next one (km_chnextk) the game leaves the race from item 2: to start that one. Item 3 leaves it too, to the challenges.
    # The game's page moves the selection to what a click hits, so the item counts behind it.
    ins(a, f"cmp [ebp+{at(a, 'km_chnextk')}],0; je. chres_update_all")
    t_active(a)
    ins(a, "je. chres_update_all; xor ebx,ebx")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne chres_update_page; inc ebx", "chres_update_page:; push [esp+0x14]; mov ecx,esi")
    a.call(RESULT_UPDATE)
    ins(a, f"test ebx,ebx; je chres_update_out; mov ecx,[esi+0x148]; cmp ecx,{RESULT_ITEM_NEXT}; jne chres_update_way; call ch_after_press; jmp chres_update_leave",
        f"chres_update_way:; cmp ecx,{RESULT_ITEM_OUT}; jne chres_update_out", "chres_update_leave:; mov eax,1", "chres_update_out:; pop ebp; pop edi; pop esi; pop ebx; ret 4")
    a.label("chres_update_all")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(RESULT_UPDATE)
