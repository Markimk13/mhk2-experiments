"""The themes of the level packs and the months (1.14, #45): a symbol and a colour each (THEMES in consts/challenges.py), as a band behind the two texts at the
start of a level's race (theme_band) and behind the choice of the list on the tab "Level" (theme_head).

The symbols are the patch's own drawings (pack_symbols.py). The game asks its image reader for a picture with the name THEME_PICTURE; there is no such file, and
theme_image makes the picture in its place (from logo_read). So it is a texture like the others: pics.py loads it, the game drops it.
"""
import struct

from ..asm import _le
from ..consts import *
from ..pack_symbols import PACK_SYMBOLS
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins

SMALL = THEME_CELLS                              # in theme_uv the small cells follow the large ones
SCALES, RECT, TEXT, HALF, FRAME = 8, 0x10, 0x20, 0x30, 0x34                 # theme_band's frame


def emit_data(a):
    a.label("theme_path")
    a.data((PIC_HUD % THEME_PICTURE).encode().ljust(PIC_NAME, b"\0"), "themes: the picture that theme_image makes")
    a.label("theme_rgb")
    a.data(b"".join(struct.pack("<3f", *(v / 255 for v in rgb)) for rgb in THEMES), "themes: their colours, R G B")
    a.label("theme_uv")
    # (the band's cell is full at its upper and lower edge: half a pixel of it stays out, or the cells beside it would show)
    cells = [(k % (THEME_W // size) * size, top + k // (THEME_W // size) * size + e, size, size - 2 * e)
             for size, top in ((64, 0), (32, THEME_SMALL_Y)) for k in range(THEME_CELLS) for e in ((1 if k == THEME_BAND else 0),)]
    a.data(b"".join(struct.pack("<4f", x / THEME_W, y / THEME_H, w / THEME_W, h / THEME_H) for x, y, w, h in cells), "themes: the cells, large and small: u, v, width, height")
    a.label("theme_head_k")
    side = THEME_HEAD_SYMBOL + THEME_HEAD_GAP
    x = 400 + LV_X_LIST - (side if THEME_HEAD_RIGHT else 0)                 # the middle of the choice of the list; both together are in the same place either way
    a.data(struct.pack("<4f", 0.5, x + (THEME_HEAD_GAP if THEME_HEAD_RIGHT else -side), x - (0 if THEME_HEAD_RIGHT else side) - THEME_HEAD_PAD, side + 2 * (THEME_HEAD_PAD - THEME_HEAD_FADE)),
           "themes: the head of the list: half, the symbol and the band from there (half the text on or back), what the band has more than the text between its fading ends")
    a.label("theme_head_uv")
    x, y = THEME_BAND % (THEME_W // 64) * 64, THEME_BAND // (THEME_W // 64) * 64
    a.data(b"".join(struct.pack("<4f", (x + u) / THEME_W, (y + 1) / THEME_H, w / THEME_W, 62 / THEME_H) for u, w in ((0, 10), (24, 16), (54, 10))), "... the parts of the band's cell: an end, the middle, an end")
    a.label("theme_k")
    # (the second text is drawn at 0.8 of its size: TXT_CH_START)
    a.data(struct.pack("<8f", THEME_BAND_ALPHA / 255, 1 / 255, 0.5, 0.4, THEME_BAND_PAD, 400, 400 - THEME_SYMBOL_GAP - THEME_SYMBOL, 400 + THEME_SYMBOL_GAP),
           "themes: the opacity of the band and of its symbols per 1/255 of the texts', half the width of each text, the band beyond it, the middle, the symbols from there")
    a.label("theme_bits")
    a.data(PACK_SYMBOLS, "themes: the symbols, runs of opacity")


def emit_themes(a):
    m = lambda name, off=0: at(a, name, off)
    # From logo_read, cdecl: (name, mask) -> the picture as RwImage*, 0 without memory.
    ins(a, f"theme_image:; push esi; push edi; push ebx; push ebp; push 0x20; push {THEME_H}; push {THEME_W}")
    a.call(IMAGE_CREATE)
    ins(a, "add esp,12; mov ebx,eax; test eax,eax; je theme_image_out; push eax")
    a.call(IMAGE_ALLOC)
    ins(a, f"pop ecx; test eax,eax; je theme_image_drop; mov edi,[ebx+{IMAGE_PIXELS}]; call tune_base; lea esi,[ebp+{m('theme_bits')}]; lea edx,[esi+{len(PACK_SYMBOLS)}]",
        "theme_image_run:; movzx eax,byte [esi]; inc esi; mov ecx,eax; shr ecx,4; and eax,15; cmp ecx,15; jne theme_image_fill; movzx ecx,byte [esi]; inc esi; add ecx,15",
        "theme_image_fill:; inc ecx; imul eax,eax,17; shl eax,24; or eax,0xFFFFFF; rep stosd; cmp esi,edx; jb theme_image_run; jmp theme_image_out", "theme_image_drop:; push ebx")
    a.call(IMAGE_DESTROY)
    ins(a, "pop ecx; xor ebx,ebx", "theme_image_out:; mov eax,ebx; pop ebp; pop ebx; pop edi; pop esi; ret")

    # eax = what CH_LEVEL holds -> the theme (challenge_theme), -1 without a level. Clobbers ecx, edx.
    ins(a, f"theme_of:; dec eax; js theme_of_out; cmp eax,{1 << LV_MONTH_ID}; jae theme_of_month; shr eax,3; ret",
        f"theme_of_month:; shr eax,{LV_MONTH_ID}; xor edx,edx; mov ecx,12; div ecx; lea eax,[edx+{THEME_MONTH0}]", "theme_of_out:; ret")
    # eax = the theme of the race's challenge; the flags of "test eax,eax". Clobbers ecx, edx.
    ins(a, f"theme_race:; mov eax,[ebp+{m(CH_LEVEL)}]; cmp [ebp+{m('km_tp')}],0; je theme_race_of; mov eax,[ebp+{m('km_tplevel')}]", "theme_race_of:; call theme_of; test eax,eax; ret")
    # The picture's raster, each time a page is built and at the race start (pics.py says why). Clobbers eax, ecx, edx.
    ins(a, f"theme_load:; lea eax,[ebp+{m('theme_path')}]; call pic_tex; mov [ebp+{m('km_themes')}],eax; ret")
    # Draws the cell eax at the rectangle edx (address) in the colour ecx (address), the opacity (float) on the stack; esi as for pic_draw. Clobbers eax, edx.
    ins(a, f"theme_draw:; shl eax,4; lea eax,[ebp+eax+{m('theme_uv')}]; push [esp+4]; push ecx; push eax; push edx; push [ebp+{m('km_themes')}]; call pic_draw; ret 4")
    # edi = the theme: ecx = its colour.
    ins(a, f"theme_colour:; lea ecx,[edi+edi*2]; lea ecx,[ebp+ecx*4+{m('theme_rgb')}]; ret")

    # The head of the list on the tab "Level", before the menu's items (from menu_pics, ecx = menu): the band in the colour of the first row's theme behind the
    # choice of the list and the symbol beside it. Keeps every register. The frame: the band's rectangle, the symbol's, the text's in pixels.
    h = lambda n: f"[ebp+{m('theme_head_k', 4 * n)}]"
    ins(a, f"theme_head:; pushad; mov esi,ecx; call tune_base; sub esp,48; call tab_font; mov ecx,[esi+0x134]; add ecx,{LV_ITEM_LIST * MENU_ITEM_SIZE}; lea edx,[esp+32]; call tab_text; call {HUD_FONT}; mov [eax+0x34],0",
        f"fld [esp+40]; fdiv [esi+{MENU_SCALE_X}]; fst [esp+40]; fmul {h(0)}; fld st(0); {'fadd' if THEME_HEAD_RIGHT else 'fsubr'} {h(1)}; fstp [esp+16]; fsubr {h(2)}; fstp [esp]",
        f"mov [esp+4],{f32(THEME_HEAD_Y)}; mov [esp+12],{f32(THEME_HEAD_H)}; mov [esp+20],{f32(THEME_HEAD_SYMBOL_Y)}; mov eax,{f32(THEME_HEAD_SYMBOL)}; mov [esp+24],eax; mov [esp+28],eax",
        f"mov eax,[ebp+{m('km_lvlist')}]; mov eax,[ebp+eax*4+{m('km_lvtop')}]; call lv_id; call theme_of; mov edi,eax; call theme_colour; xor ebx,ebx",
        # the band in three parts: an end, the middle, an end
        f"theme_head_part:; mov eax,{f32(THEME_HEAD_FADE)}; mov [esp+8],eax; cmp ebx,16; jne theme_head_draw; fld [esp+40]; fadd {h(3)}; fstp [esp+8]",
        f"theme_head_draw:; mov edx,esp; push {f32(THEME_BAND_ALPHA)}; push ecx; lea eax,[ebp+ebx+{m('theme_head_uv')}]; push eax; push edx; push [ebp+{m('km_themes')}]; call pic_draw",
        "fld [esp]; fadd [esp+8]; fstp [esp]; add ebx,16; cmp ebx,48; jb theme_head_part",
        f"lea ecx,[ebp+{m('mark_rgb')}]; lea eax,[edi+{SMALL}]; lea edx,[esp+16]; push {f32(1.0)}; call theme_draw; add esp,48; popad; ret")

    # The band at the start of a race (from race_hud, esi = the opacity of the texts 0..255, before them; the renderer has the HUD's scale). Keeps every register.
    #   the frame: the opacity of the band and of the symbols, what pic_draw reads of a menu (the scales), a rectangle, that of a text in pixels, half the wider text
    k = lambda n: f"[ebp+{m('theme_k', 4 * n)}]"
    near(a, f"theme_band:; pushad; call theme_race; js theme_band_out; mov edi,eax; sub esp,{FRAME}")
    for get, per, off in ((0x24, SCREEN_PER_X, SCALES), (0x28, SCREEN_PER_Y, SCALES + 4)):
        a.call(SCREEN_GET)
        ins(a, "mov ecx,eax")
        a.call(SCREEN_CAMERA)
        ins(a, "mov edx,[eax]; mov ecx,eax")
        a.raw("FF 52 %02X" % get, "call        dword ptr [edx+%02Xh]" % get)
        a.raw("D8 0D " + _le(per), "fmul        dword ptr ds:[%08Xh]" % per)
        ins(a, f"fstp [esp+{off}]")
    ins(a, f"mov [esp],esi; fild [esp]; fld st(0); fmul {k(0)}; fstp [esp]; fmul {k(1)}; fstp [esp+4]; mov ebx,{f32(THEME_HALF_MIN)}")
    for n in range(2):                                    # (positive floats compare like their bits)
        ins(a, f"lea edx,[esp+{TEXT}]; lea eax,[ebp+{m('km_chintxt', CH_START_SIZE * n)}]; push eax; push edx; call {HUD_FONT}; mov ecx,eax; call {TEXT_RECT}",
            f"fld [esp+{TEXT + 8}]; fdiv [esp+{SCALES}]; fmul {k(2 + n)}; fstp [esp+{HALF}]; mov eax,[esp+{HALF}]; cmp eax,ebx; jle theme_band_text{n}; mov ebx,eax", f"theme_band_text{n}:")
    ins(a, f"mov [esp+{HALF}],ebx; lea esi,[esp+{SCALES - MENU_SCALE_X}]; fld [esp+{HALF}]; fadd {k(4)}; fst [esp+{RECT}]; fadd [esp+{RECT}]; fstp [esp+{RECT + 8}]; fld {k(5)}; fsub [esp+{RECT}]; fstp [esp+{RECT}]",
        f"mov [esp+{RECT + 4}],{f32(THEME_BAND_Y)}; mov [esp+{RECT + 12}],{f32(THEME_BAND_H)}; call theme_colour; mov eax,{THEME_BAND}; lea edx,[esp+{RECT}]; push [esp]; call theme_draw",
        f"lea ecx,[ebp+{m('mark_rgb')}]; mov eax,{f32(THEME_SYMBOL_Y)}; mov [esp+{RECT + 4}],eax; mov eax,{f32(THEME_SYMBOL)}; mov [esp+{RECT + 8}],eax; mov [esp+{RECT + 12}],eax",
        f"fld {k(6)}; fsub [esp+{HALF}]; fstp [esp+{RECT}]; mov eax,edi; lea edx,[esp+{RECT}]; push [esp+4]; call theme_draw",
        f"fld {k(7)}; fadd [esp+{HALF}]; fstp [esp+{RECT}]; mov eax,edi; lea edx,[esp+{RECT}]; push [esp+4]; call theme_draw; add esp,{FRAME}", "theme_band_out:; popad; ret")
