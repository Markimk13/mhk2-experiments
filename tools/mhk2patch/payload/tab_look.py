"""The look of a row of tabs (1.14, #45): the game's red line with the yellow middle, short and upright, between two of them, on
Rennmodus also in full length below them. The open tab stands in the font of the game's headings (texts.py: TAB_ON), the others are grey.

The rows are in TAB_LOOK (consts/menu.py). The tabs themselves are items of the menu. tab_place puts them side by side when the page is
built, with the same gap between any two, whatever the names and the language; tab_lines draws the lines in each frame. Both measure
the texts as the mouse does (0x411C2D).
"""
import struct

from ..consts import *
from .common import *
from .items_list import f32
from .ops import at, ins

VERTEX = 28                                      # RwIm2DVertex: x, y, z, 1/w, colour, u, v
#   the frame: a text's rectangle in pixels, the right end of the tab before (0: none), the left end of the first one, scratch, the line's
#   rectangle (menu units), the render states, the vertices
TEXT, RIGHT, FIRST, HALF, RECT, STATES, VERTS = 0, 0x10, 0x14, 0x18, 0x20, 0x30, 0x40
FRAME = VERTS + 4 * VERTEX
PAGE_, ITEM_, COUNT_, STEP_, LINE_, TOP_, BOTTOM_, GAP_, LINE2_, ROW_SIZE = range(0, 40, 4)      # a row of tab_look


def emit_data(a):
    a.label("tab_look")
    a.data(b"".join(struct.pack("<4i5f", *row) for row in TAB_LOOK) + bytes(4), "the rows of tabs: page, first item, count, items from one to the next, the line's y (0: none), the upright lines' top and bottom, the gap, the y of a second line")
    a.label("tab_line_k")
    a.data(struct.pack("<5f", 0.5, TAB_LINE_H / 2, TAB_LINE_PAD, 2 * TAB_LINE_PAD, TAB_X_KEYS), "... half, half the line's thickness, how far it goes beyond the tabs, twice that, \"Q / E\" in front of the tabs")


def emit_tab_place(a):
    # ecx = an item: "equal" when it is no tab: a label, but not a tab that is still locked, which is a grey button (item_grey). Keeps every register.
    ins(a, "tab_there:; cmp [ecx],0; jne tab_there_out; push eax; call item_grey; pop eax; jne tab_there_no; test esp,esp; ret", "tab_there_no:; cmp eax,eax", "tab_there_out:; ret")
    # ecx = an item: its text's rectangle in pixels to edx. The renderer as tab_font sets it. Clobbers eax, ecx, edx.
    ins(a, f"tab_text:; push edx; add ecx,8; call {STR_CSTR}; pop edx; push eax; push edx; call {HUD_FONT}; mov ecx,eax; call {TEXT_RECT}; ret",
        f"tab_font:; call {HUD_FONT}; mov [eax+0x34],2; push {STR_FONT_WHITE}; mov ecx,eax; call {FONT_SET}; ret")
    # eax = the page that is built (esi = menu), its tabs there with their texts: side by side around the middle, "Q / E" in front of them.
    # Keeps all registers. The frame: a text's rectangle, the next left end (menu units), the first one, the y as a number.
    x, first, y = 0x10, 0x14, 0x18
    k = lambda n: f"[ebp+{at(a, 'tab_line_k', 4 * n)}]"
    ins(a, f"tab_place:; pushad; call tune_base; lea edi,[ebp+{at(a, 'tab_look')}]",
        f"tab_place_find:; mov ecx,[edi]; test ecx,ecx; je. tab_place_out; cmp ecx,eax; je tab_place_row; add edi,{ROW_SIZE}; jmp tab_place_find",
        f"tab_place_row:; sub esp,0x1C; call tab_font; fldz; fsub [edi+{GAP_}]; fstp [esp+{x}]; xor ebx,ebx")
    item = lambda out: f"mov ecx,ebx; imul ecx,[edi+{STEP_}]; add ecx,[edi+{ITEM_}]; imul ecx,ecx,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; call tab_there; je {out}"
    ins(a, f"tab_place_sum:; {item('tab_place_none')}; lea edx,[esp]; call tab_text",
        f"fld [esp+8]; fdiv [esi+{MENU_SCALE_X}]; fadd [edi+{GAP_}]; fadd [esp+{x}]; fstp [esp+{x}]",
        f"tab_place_none:; inc ebx; cmp ebx,[edi+{COUNT_}]; jb tab_place_sum",
        f"fldz; fsub [esp+{x}]; fmul {k(0)}; fst [esp+{x}]; fstp [esp+{first}]; xor ebx,ebx")
    ins(a, f"tab_place_tab:; {item('tab_place_skip')}; fld [ecx+0x28]; fistp [esp+{y}]; push ecx; lea edx,[esp+4]; call tab_text; pop ecx",
        f"fld [esp+8]; fdiv [esi+{MENU_SCALE_X}]; fst [esp+8]; fmul {k(0)}; fadd [esp+{x}]; fstp [ecx+0x24]; fld [esp+8]; fadd [edi+{GAP_}]; fadd [esp+{x}]; fstp [esp+{x}]",
        f"tab_place_skip:; inc ebx; cmp ebx,[edi+{COUNT_}]; jb tab_place_tab",
        f"call {HUD_FONT}; mov [eax+0x34],0; mov edx,[esp+{y}]; mov eax,{TXT_TAB_KEYS}; call tune_label",
        f"fld [esp+{first}]; fsub {k(4)}; fstp [esp+{first}]; mov eax,[esp+{first}]; cmp eax,{f32(TAB_X_KEYS_MIN)}; jbe tab_place_keys; mov eax,{f32(TAB_X_KEYS_MIN)}", "tab_place_keys:; call st_last_x; add esp,0x1C", "tab_place_out:; popad; ret")


def emit_tab_lines(a):
    # From menu_pics, behind the menu's items (ecx = menu). Keeps all registers.
    k = lambda n: f"[ebp+{at(a, 'tab_line_k', 4 * n)}]"
    ins(a, f"tab_lines:; pushad; mov esi,ecx; call tune_base; lea edi,[ebp+{at(a, 'tab_look')}]; mov ecx,[esi+0x140]",
        f"tab_lines_find:; mov eax,[edi]; test eax,eax; je. tab_lines_out; cmp eax,ecx; je tab_lines_row; add edi,{ROW_SIZE}; jmp tab_lines_find",
        f"tab_lines_row:; mov eax,[edi+{COUNT_}]; dec eax; imul eax,[edi+{STEP_}]; add eax,[edi+{ITEM_}]; inc eax; imul eax,eax,{MENU_ITEM_SIZE}; add eax,[esi+0x134]; cmp eax,[esi+0x138]; ja. tab_lines_out",
        f"sub esp,{FRAME}; mov [esp+{RIGHT}],0; call tab_font; xor ebx,ebx")
    ins(a, f"tab_lines_tab:; mov eax,ebx; imul eax,[edi+{STEP_}]; add eax,[edi+{ITEM_}]; imul eax,eax,{MENU_ITEM_SIZE}; add eax,[esi+0x134]; mov ecx,eax; call tab_there; je. tab_lines_next",
        f"push eax; mov ecx,eax; lea edx,[esp+{TEXT + 4}]; call tab_text; pop eax",
        f"fld [eax+0x24]; fmul [esi+{MENU_SCALE_X}]; fadd [esp+{TEXT}]; cmp [esp+{RIGHT}],0; jne tab_lines_between; fst [esp+{FIRST}]; jmp. tab_lines_right",
        # the upright line: the texture turned by a quarter
        f"tab_lines_between:; fst [esp+{TEXT}]; fadd [esp+{RIGHT}]; fmul {k(0)}; fstp [esp+{RIGHT}]; fld {k(1)}; fmul [esi+{MENU_SCALE_X}]; fstp [esp+{HALF}]")
    t_mov(a, "eax", RW_ENGINE)
    ins(a, "mov eax,[eax+0x18]")
    for n in range(4):
        v = VERTS + n * VERTEX
        ins(a, f"fld [esp+{RIGHT}]; {'fadd' if n & 1 else 'fsub'} [esp+{HALF}]; fstp [esp+{v}]; fld [edi+{BOTTOM_ if n & 2 else TOP_}]; fmul [esi+{MENU_SCALE_Y}]; fstp [esp+{v + 4}]",
            f"mov [esp+{v + 8}],eax; mov [esp+{v + 12}],{f32(1.0)}; mov [esp+{v + 16}],0xFFFFFFFF; mov [esp+{v + 20}],{f32(float(n >> 1))}; mov [esp+{v + 24}],{f32(float(n & 1))}")
    ins(a, f"lea ecx,[esp+{STATES}]")
    a.call(RSTATE_INIT)
    for state, value in ((7, 1), (1, None), (10, 5), (11, 6), (12, 1), (20, 1), (6, 0), (8, 0)):     # as ch_map_draw
        ins(a, f"push {value}" if value is not None else f"mov eax,[esi+{MENU_LINE_TEX}]; push [eax+{TEX_RASTER}]", f"push {state}; lea ecx,[esp+{STATES + 8}]")
        a.call(RSTATE_SET)
    ins(a, f"lea eax,[esp+{VERTS}]; push 4; push eax; push 4")                             # 4: a triangle strip
    t_mov(a, "eax", RW_ENGINE)
    a.raw("FF 50 30", "call        dword ptr [eax+30h]")
    ins(a, f"add esp,12; lea ecx,[esp+{STATES}]")
    a.call(RSTATE_RESTORE)
    ins(a, f"fld [esp+{TEXT}]", f"tab_lines_right:; fadd [esp+{TEXT + 8}]; fstp [esp+{RIGHT}]",
        f"tab_lines_next:; inc ebx; cmp ebx,[edi+{COUNT_}]; jb. tab_lines_tab",
        # the line below, from the first tab to the last one, and the second one in the same length
        f"cmp [edi+{LINE_}],0; je. tab_lines_done; cmp [esp+{RIGHT}],0; je. tab_lines_done",
        f"fld [esp+{FIRST}]; fdiv [esi+{MENU_SCALE_X}]; fsub {k(2)}; fstp [esp+{RECT}]; fld [esp+{RIGHT}]; fsub [esp+{FIRST}]; fdiv [esi+{MENU_SCALE_X}]; fadd {k(3)}; fstp [esp+{RECT + 8}]",
        f"mov ebx,[edi+{LINE_}]", f"tab_lines_line:; mov [esp+{RECT + 4}],ebx; mov [esp+{RECT + 12}],{f32(float(TAB_LINE_H))}",
        f"lea ecx,[esp+{RECT}]; push {f32(1.0)}; lea eax,[ebp+{at(a, 'mark_rgb')}]; push eax; lea eax,[ebp+{at(a, 'pic_full')}]; push eax; push ecx; mov eax,[esi+{MENU_LINE_TEX}]; push [eax+{TEX_RASTER}]; call pic_draw",
        f"mov eax,[edi+{LINE2_}]; cmp eax,ebx; je tab_lines_done; mov ebx,eax; jmp tab_lines_line",
        f"tab_lines_done:; call {HUD_FONT}; mov [eax+0x34],0; add esp,{FRAME}", "tab_lines_out:; popad; ret")
