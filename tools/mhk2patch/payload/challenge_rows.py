"""The rows of a list on the challenge pages (Level, Täglich, Gespeicherte): CHL_ROWS at a time, always a whole group (1-8, 9-16, ...; levels: 1.1-1.8, 2.1-2.8, ...), in columns: the
name (the button), the track, the preset, the time, the stars of its medal. A page fills km_rows, a record of CHL_ROW_SIZE bytes per row (row_disp), and calls
ch_rows (items 0..CHL_ROWS - 1) and, behind all items with a number, ch_row_cells. Also the pager and the medals in the head of the list and what builds a text (add_text).
"""
import struct

from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins

#   the frame of a page's builder: a std::string, then numbers and pointers, a name, the text
STR, NUM, PRESET, TRACK, NAME, TEXT, FRAME = 0, 0x20, 0x24, 0x28, 0x60, 0x80, 0x200
#   a record: the number or the address of its name (0: no such row), the track, the colour tag of the row (0: none), not 0: a label, the texts of the preset, of
#   the time and of its stars (empty: none), room for a name
R_NUM, R_TRACK, R_TAG, R_LABEL, R_PRESET, R_TIME, R_STARS, R_NAME = 0, 4, 8, 0x0C, 0x10, 0x50, 0x98, 0xC0
OPEN, CLOSE, Y, REC = 44, 48, 52, 56                     # ... of ch_rows and ch_row_cells: the colour tags, the row's y, its record


def add_text(a, text_id, args, y, kind=None, x=None):
    """An item with the text `text_id` (an id or a register) of the dwords `args`: a label, with `kind` an item of that kind (1 a button,
    3 an arrow item). `y`: an operand. Clobbers eax, ecx, edx."""
    for n, arg in enumerate(reversed(args)):
        ins(a, "push [esp+%d]" % (arg[0] + 4 * n) if isinstance(arg, tuple) else f"push {arg}")
    ins(a, f"push {text_id}; lea eax,[esp+{TEXT + 4 * len(args) + 4}]; push eax; call tune_printf; add esp,{4 * len(args) + 8}")
    ins(a, f"push {y}; lea eax,[esp+{TEXT + 4}]; push eax; mov ecx,esi")
    a.call(ADD_LABEL if kind is None else ADD_BUTTON)
    if kind == 3:
        ins(a, "mov [eax],3")
    if x is not None:
        ins(a, f"mov eax,{f32(x)}; call st_last_x")


def emit_rows_of_list(a):
    m = lambda name, off=0: at(a, name, off)
    # edx = the record of row edi. Clobbers nothing else.
    ins(a, f"ch_row_at:; mov edx,edi; shl edx,{CHL_ROW_SIZE.bit_length() - 1}; lea edx,[ebp+edx+{m('km_rows')}]; ret")
    # The time eax (its bits) between the colour tags ecx and edx (lv_tag) into the record of row edi, the stars of the closing tag apart from it. esi = menu.
    # Clobbers eax, ecx, edx.
    ins(a, f"ch_row_time:; cmp byte [edx],0x20; jne ch_row_time_tags; push eax; push ecx; lea eax,[ebp+{m('ch_tag_none')}]; push eax; lea eax,[edx+1]; push eax; push ecx; push {TXT_CHL_TIME}; call ch_row_at; add edx,{R_STARS}; push edx; call tune_printf; add esp,20",
        f"pop ecx; pop eax; lea edx,[ebp+{m('ch_tag_close')}]", "ch_row_time_tags:; sub esp,0x20; push edx; push ecx; push eax; lea eax,[esp+12]; push eax; mov ecx,esi")
    a.call(TIME_TEXT)
    ins(a, "mov ecx,eax")
    a.call(STR_CSTR)
    ins(a, f"pop ecx; push eax; push ecx; push {TXT_CHL_TIME}; call ch_row_at; add edx,{R_TIME}; push edx; call tune_printf; add esp,20; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, "add esp,0x20; ret")

    # The frame of both routines for row edi: its record, its colour tags, its y. "Equal": no such row.
    def row(skip):
        near(a, f"call ch_row_at; mov [esp+{REC}],edx; imul eax,edi,{CH_Y_ROW_STEP}; add eax,{CH_Y_ROW0}; mov [esp+{Y}],eax; cmp [edx],0; je {skip}")
        ins(a, f"mov eax,[edx+{R_TAG}]; lea ecx,[ebp+{m('ch_tag_close')}]; test eax,eax; jne {skip}_tag; lea eax,[ebp+{m('ch_tag_none')}]; mov ecx,eax", f"{skip}_tag:; mov [esp+{OPEN}],eax; mov [esp+{CLOSE}],ecx")

    # The names as the first CHL_ROWS items: buttons (with R_LABEL labels) with the text eax (tag, number, tag), an empty label where the list has no row. esi =
    # menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"ch_rows:; push edi; push ebx; mov ebx,eax; sub esp,{FRAME}; xor edi,edi", "ch_rows_one:")
    row("ch_rows_empty")
    ins(a, f"mov eax,[edx]; mov [esp+{NUM}],eax")
    add_text(a, "ebx", [(OPEN,), (NUM,), (CLOSE,)], f"[esp+{Y}]", 1, CHL_X_NAME)
    near(a, f"mov edx,[esp+{REC}]; cmp [edx+{R_LABEL}],0; je ch_rows_next; mov eax,[esi+0x138]; mov [eax-{MENU_ITEM_SIZE}],0; jmp ch_rows_next", f"ch_rows_empty:; mov eax,{TXT_OPT_EMPTY}; mov edx,[esp+{Y}]; call tune_label", f"ch_rows_next:; inc edi; cmp edi,{CHL_ROWS}; jb ch_rows_one; add esp,{FRAME}; pop ebx; pop edi; ret")
    # The other columns: labels. The same registers.
    ins(a, f"ch_row_cells:; push edi; mov eax,[esi+0x138]; sub eax,[esi+0x134]; cdq; mov ecx,{MENU_ITEM_SIZE}; idiv ecx; mov [ebp+{m('km_rowcell')}],eax; sub esp,{FRAME}; xor edi,edi", "ch_row_cells_one:")
    row("ch_row_cells_next")
    ins(a, f"mov eax,[edx+{R_TRACK}]; add eax,{TXT_TRACK0}; lea edx,[esp+{STR}]; call ch_text; mov [esp+{TRACK}],eax")
    add_text(a, TXT_CHL_CELL, [(OPEN,), (TRACK,), (CLOSE,)], f"[esp+{Y}]", None, CHL_X_TRACK)
    ins(a, f"lea ecx,[esp+{STR}]")
    a.call(STR_DTOR)
    ins(a, f"mov eax,[esp+{REC}]; add eax,{R_PRESET}; mov [esp+{PRESET}],eax")
    add_text(a, TXT_CHL_CELL, [(OPEN,), (PRESET,), (CLOSE,)], f"[esp+{Y}]", None, CHL_X_PRESET)
    ins(a, f"mov eax,[esp+{REC}]; add eax,{R_TIME}; mov [esp+{PRESET}],eax; cmp byte [eax],0x3C; jne ch_row_cells_time; lea eax,[ebp+{m('ch_tag_none')}]; mov [esp+{OPEN}],eax; mov [esp+{CLOSE}],eax", "ch_row_cells_time:")      # (a time with a medal has its own colour)
    add_text(a, TXT_CHL_CELL, [(OPEN,), (PRESET,), (CLOSE,)], f"[esp+{Y}]", None, CHL_X_TIME)
    near(a, f"ch_row_cells_next:; inc edi; cmp edi,{CHL_ROWS}; jb ch_row_cells_one; xor edi,edi", f"ch_row_stars:; call ch_row_at; cmp [edx],0; je ch_row_stars_next; add edx,{R_STARS}; cmp byte [edx],0; je ch_row_stars_next",
         f"mov [esp+{PRESET}],edx; imul eax,edi,{CH_Y_ROW_STEP}; add eax,{CH_Y_ROW0}; mov [esp+{Y}],eax; lea eax,[ebp+{m('ch_tag_none')}]; mov [esp+{OPEN}],eax")
    # (behind the cells of all rows: ch_rows_look counts three to a row)
    add_text(a, TXT_CHL_CELL, [(OPEN,), (PRESET,), (OPEN,)], f"[esp+{Y}]", None, CHL_X_STARS)
    near(a, f"ch_row_stars_next:; inc edi; cmp edi,{CHL_ROWS}; jb ch_row_stars; add esp,{FRAME}; pop edi; ret")

    # Before the menu draws its items (from menu_pics, ecx = menu): the row chosen is orange as a whole while the cursor is on it, green (lv_tag_on) while the
    # cursor is elsewhere; a time with a medal keeps its colour (user, 2026-12-27). The name's own colour is white under the cursor, for the menu's orange
    # would darken any other. The numbers are written over in the texts. Keeps every register.
    rgb = lambda text: [struct.unpack_from("<I", text.encode(), 4 * k)[0] for k in range(3)]
    at_tag = len("<halign left><scale 0.6>")
    near(a, f"ch_rows_look:; pushad; mov esi,ecx; call tune_base; mov eax,[esi+0x140]; cmp eax,{PAGE_LV}; je ch_rows_look_list; cmp eax,{PAGE_WK}; je ch_rows_look_list; cmp eax,{PAGE_CHL}; jne ch_rows_look_out", "ch_rows_look_list:; xor edi,edi",
         f"ch_rows_look_one:; call ch_row_at; cmp [edx],0; je ch_rows_look_next; lea eax,[ebp+{m('lv_tag_on')}]; cmp eax,[edx+{R_TAG}]; jne ch_rows_look_next; mov ebx,edx; mov eax,edi; lea edx,[ebp+{m('row_white')}]; call ch_rows_colour",
         *(f"lea eax,[edi+edi*2+{k}]; add eax,[ebp+{m('km_rowcell')}]; lea edx,[ebp+{m('row_orange')}]; call ch_rows_colour" for k in range(2)),
         f"cmp byte [ebx+{R_TIME}],0x3C; je ch_rows_look_next; lea eax,[edi+edi*2+2]; add eax,[ebp+{m('km_rowcell')}]; lea edx,[ebp+{m('row_orange')}]; call ch_rows_colour",
         f"ch_rows_look_next:; inc edi; cmp edi,{CHL_ROWS}; jb ch_rows_look_one", 
         # the arrows of the pager: orange while left and right change it, with the cursor on a row; else white (with the mouse on it the menu draws all of it orange)
         f"mov ecx,[esi+0x134]; mov eax,[esi+0x138]; sub eax,ecx; cmp eax,{(LV_ITEM_PAGER + 1) * MENU_ITEM_SIZE}; jb ch_rows_look_out; add ecx,{LV_ITEM_PAGER * MENU_ITEM_SIZE}; cmp [ecx],3; jne ch_rows_look_out; add ecx,8")
    a.call(STR_CSTR)
    near(a, f"lea edx,[ebp+{m('row_white')}]; cmp [esi+0x148],{CHL_ROWS}; jae ch_rows_look_arrows; lea edx,[ebp+{m('row_orange')}]", f"ch_rows_look_arrows:; mov edi,eax; add eax,{len('<scale 0.6><color ')}; call ch_rows_rgb",
         f"ch_rows_look_end:; inc edi; cmp byte [edi],0x5D; jne ch_rows_look_end; lea eax,[edi-{len('255 255 255 255>')}]; call ch_rows_rgb", "ch_rows_look_out:; popad; ret",
         "ch_rows_rgb:", *(f"mov ecx,[edx+{4 * k}]; mov [eax+{4 * k}],ecx" for k in range(3)), "ret",
         # item eax of row edi: green, or the colour edx (three dwords of text) while the row is selected. Clobbers eax, ecx, edx.
         f"ch_rows_colour:; push edx; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; add ecx,8")
    a.call(STR_CSTR)
    near(a, f"pop edx; cmp [eax+{at_tag}],{struct.unpack('<I', b'<col')[0]}; jne ch_rows_colour_out; add eax,{at_tag + len('<color ')}; cmp edi,[esi+0x148]; je ch_rows_colour_sel", *(f"mov [eax+{4 * k}],{v}" for k, v in enumerate(rgb("120 230 120 "))),
         "ch_rows_colour_out:; ret", "ch_rows_colour_sel:; jmp ch_rows_rgb")

    # edx = -1, 1: the group before or behind (challenge_group in model.py). eax = the place, ecx = the length of the list -> eax = the same row of that
    # group, in a shorter one its last row; the place as it was when no group is there. Two groups turn over. Keeps the others.
    shift = CHL_ROWS.bit_length() - 1
    near(a, f"ch_group:; push ebx; push edi; mov edi,eax; lea ebx,[ecx+{CHL_ROWS - 1}]; shr ebx,{shift}; shr eax,{shift}; add eax,edx; cmp eax,ebx; jb ch_group_to; cmp ebx,2; mov eax,edi; jne ch_group_out; shr eax,{shift}; xor eax,1",
         f"ch_group_to:; shl eax,{shift}; and edi,{CHL_ROWS - 1}; add eax,edi; cmp eax,ecx; jb ch_group_out; lea eax,[ecx-1]", "ch_group_out:; pop edi; pop ebx; ret")

    # The medals in the head of the list: eax gold, ecx silver, edx bronze (esi = menu). Clobbers eax, ecx, edx.
    ins(a, f"ch_counts:; sub esp,{FRAME}; mov [esp+{NUM}],eax; mov [esp+{TRACK}],ecx; mov [esp+{PRESET}],edx")
    add_text(a, TXT_LV_STATUS, [(NUM,), (TRACK,), (PRESET,)], CH_Y_STATUS)
    ins(a, f"mov eax,{f32(LV_X_COUNTS)}", *(f"cmp [esp+{k}],100; jae ch_counts_wide" for k in (NUM, TRACK, PRESET)), f"jmp ch_counts_x; ch_counts_wide:; mov eax,{f32(LV_X_COUNTS_WIDE)}; ch_counts_x:; call st_last_x; add esp,{FRAME}; ret")

    # The pager in the head of Gespeicherte (the one of the levels: lv_build), "9-16 von 50" between two arrows (their colour: ch_rows_look): left and right go to the next group. One group: only the text. eax = the first
    # place shown (from 0), ecx = the length of the list; esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    near(a, f"ch_pager:; sub esp,{FRAME}; mov [esp+{PRESET}],ecx; inc eax; mov [esp+{NUM}],eax; add eax,{CHL_ROWS - 1}; cmp eax,ecx; jbe ch_pager_last; mov eax,ecx", f"ch_pager_last:; mov [esp+{TRACK}],eax; cmp ecx,{CHL_ROWS}; jbe ch_pager_one")
    add_text(a, TXT_LV_PAGER, [(NUM,), (TRACK,), (PRESET,)], CH_Y_HEAD, 3, LV_X_PAGER)
    near(a, "jmp ch_pager_out", "ch_pager_one:")
    add_text(a, TXT_LV_PAGER_ONE, [(NUM,), (TRACK,), (PRESET,)], CH_Y_HEAD, None, LV_X_PAGER)
    ins(a, f"ch_pager_out:; add esp,{FRAME}; ret")
