"""Pictures on the patch's own menu pages: a texture by its path (pic_tex), a picture on the page (pic_draw), and the hook
behind the game's drawing of the menu's items (menu_pics) that lets a page draw its pictures over them (vars_pics: the
icons of an item's variants; ch_pics: the track and the driver of a challenge).

A page asks for its textures when it is built (pic_tex) and keeps the rasters in km_* memory. That is enough: the game
drops every texture when it changes between the menu and a race, and a page is always built anew after that. In a frame a
page calls pic_draw with rectangles in the units of the menu (800 x 600). The pictures of the drivers and the tracks need no
pic_tex: the menu holds them itself (MENU_DRIVER_PICS, MENU_TRACK_PICS).
"""
from ..consts import *
from .common import *
from .items_list import f32
from .ops import at, ins

ITEM_X, ITEM_Y = 0x24, 0x28                     # of a menu item: floats, x from the middle of the page


def emit_pics(a):
    # The texture of the file eax (a path in the archive, <PP> and <TP> as the game writes them) -> eax = its raster, 0
    # when there is no such file. A texture of that name that is loaded already is taken: the game's loader (TEX_LOAD)
    # means to do that but compares the whole path with the names it kept, and would load it once more for every call.
    # Clobbers ecx, edx.
    ins(a, "pic_tex:; push ebx; push esi; push edi; mov ebx,eax; mov edi,eax",
        "pic_tex_name:; mov cl,byte [eax]; inc eax; test cl,cl; je pic_tex_look; cmp cl,92; jne pic_tex_name; mov edi,eax; jmp pic_tex_name",
        "pic_tex_look:")                                                     # edi = the name behind the last "\"
    a.call(TEX_MANAGER_GET)
    ins(a, f"push eax; mov esi,[eax+{TEX_LIST}]; mov edx,[eax+{TEX_LIST + 4}]",
        "pic_tex_next:; cmp esi,edx; jae pic_tex_load; mov eax,[esi]; add esi,4; test eax,eax; je pic_tex_next; push eax; push edx",
        f"lea ecx,[eax+{TEX_NAME + 4}]; cmp [eax+{TEX_NAME + 0x18}],16; jb pic_tex_short; mov ecx,[ecx]", "pic_tex_short:; xor edx,edx",
        "pic_tex_char:; mov al,byte [ecx+edx]; cmp al,byte [edi+edx]; jne pic_tex_other; inc edx; test al,al; jne pic_tex_char",
        "pop edx; pop eax; jmp pic_tex_have", "pic_tex_other:; pop edx; pop eax; jmp pic_tex_next",
        "pic_tex_load:; mov ecx,[esp]; push 0; push 0; push ebx")
    a.call(TEX_LOAD)
    ins(a, f"pic_tex_have:; pop ecx; test eax,eax; je pic_tex_out; mov eax,[eax+{TEX_RASTER}]", "pic_tex_out:; pop edi; pop esi; pop ebx; ret")

    # A picture: pic_draw(raster, rectangle, part, colour, alpha), esi = menu. The rectangle (x, y, width, height) in units of
    # 800 x 600, the part of the texture (u, v, width, height: pic_full is all of it), the colour (R, G, B: it multiplies
    # the texture; the first of mark_rgb is white) are addresses of floats, the alpha is a float. Raster 0: nothing. Only
    # while the menu draws (from menu_pics). Keeps every register, takes its arguments off the stack.
    #   frame: +0 the rectangle in pixels; +34h the arguments
    ins(a, "pic_draw:; pushad; sub esp,16; mov edx,[esp+52]; test edx,edx; je pic_draw_out; mov eax,[esp+56]")
    for off, scale in ((0, MENU_SCALE_X), (4, MENU_SCALE_Y), (8, MENU_SCALE_X), (12, MENU_SCALE_Y)):
        ins(a, f"fld [eax+{off}]; fmul [esi+{scale}]; fstp [esp+{off}]")
    ins(a, "mov ecx,esp; mov edi,[esp+60]; mov ebx,[esp+64]; mov eax,[esp+68]",
        "push 1; push eax; push [ebx+8]; push [ebx+4]; push [ebx+0]; push edi; push ecx; push edx")
    a.call(SPRITE_DRAW)
    ins(a, "add esp,32", "pic_draw_out:; add esp,16; popad; ret 20")

    # In place of the call that draws the menu's items and texts (MENU_ITEMS_CALL, ecx = menu): then the page's pictures.
    ins(a, f"menu_pics:; call ch_rows_look; cmp [ecx+0x140],{PAGE_LV}; jne menu_pics_items; call theme_head", "menu_pics_items:; push ecx")
    a.call(MENU_ITEMS_DRAW)
    ins(a, f"pop ecx; call tab_lines; cmp [ecx+0x140],{PAGE_VARS}; je. vars_pics; cmp [ecx+0x140],{PAGE_CH}; je ch_pics; cmp [ecx+0x140],{PAGE_CHL}; je ch_pics; cmp [ecx+0x140],{PAGE_LV}; je ch_pics; cmp [ecx+0x140],{PAGE_WK}; je ch_pics; cmp [ecx+0x140],{PAGE_TP}; je ch_pics; cmp [ecx+0x140],{PAGE_CONF}; je ch_pics; ret")

    # The pages with a challenge's lines (the four tabs, the page of two players, the question before "Löschen"): its track on the left of them, its
    # driver on the right (km_chpics, set by ch_lines; none while the page shows no challenge), its map (ch_map_draw).
    ins(a, "ch_pics:; pushad; mov esi,ecx; call tune_base")
    for k in range(2):
        ins(a, f"push {f32(1.0)}; lea eax,[ebp+{at(a, 'mark_rgb')}]; push eax; lea eax,[ebp+{at(a, 'pic_full')}]; push eax; lea eax,[ebp+{at(a, 'ch_pic_rects', 16 * k)}]",
            f"push eax; push [ebp+{at(a, 'km_chpics', 4 * k)}]; call pic_draw")
    ins(a, "call ch_map_draw; popad; ret")

    # The page of an item's variants: the item's icon in each row as the race shows it (glow_icon): the size, with a colour
    # the tile behind it and the layer over it, its black box in the middle of the column.
    #   frame: +0 the icon's rectangle, +10h the tile's
    look = at(a, "km_vpage", 8)
    ins(a, "vars_pics:; pushad; mov esi,ecx; call tune_base; sub esp,32; xor edi,edi",
        f"vars_pics_next:; cmp edi,[ebp+{at(a, 'km_vpage')}]; jae. vars_pics_out; imul eax,edi,{VAR_V}; movzx eax,byte [ebp+eax+{look}]; mov ebx,eax; and ebx,15; shr eax,4",
        f"cmp ebx,{len(VAR_COLORS)}; jae. vars_pics_skip; cmp eax,{len(VAR_SIZES)}; jae. vars_pics_skip",
        f"mov edx,edi; shl edx,{VARS_SHIFT}; imul edx,edx,{MENU_ITEM_SIZE}; add edx,{VARS_COL_LOOK * MENU_ITEM_SIZE}; add edx,[esi+0x134]; cmp edx,[esi+0x138]; jae. vars_pics_out",
        f"fld [ebp+{at(a, 'pic_size')}]; fmul [ebp+eax*4+{at(a, 'icon_k')}]; fst [esp+8]; fst [esp+12]",
        f"fmul [ebp+{at(a, 'pic_box')}]; fadd [edx+{ITEM_X}]; fadd [ebp+{at(a, 'pic_mid')}]; fstp [esp+0]",
        f"fld [esp+12]; fmul [ebp+{at(a, 'pic_box', 4)}]; fadd [edx+{ITEM_Y}]; fadd [ebp+{at(a, 'pic_down')}]; fstp [esp+4]")
    for axis, x in (("x", 0), ("y", 4)):
        ins(a, f"fld [esp+{x + 8}]; fmul [ebp+{at(a, f'glow_{axis}0')}]; fadd [esp+{x}]; fstp [esp+{x + 16}]",
            f"fld [esp+{x + 8}]; fmul [ebp+{at(a, f'glow_{axis}w')}]; fstp [esp+{x + 24}]")
    ins(a, f"lea ebx,[ebx+ebx*2]; mov edx,ebx; lea ebx,[ebp+ebx*4+{at(a, 'mark_rgb')}]")
    for n, alpha in enumerate((GLOW_ALPHA, None, GOLD_ALPHA)):
        if alpha is None:
            ins(a, f"mov ecx,esp; push {f32(1.0)}; lea eax,[ebp+{at(a, 'mark_rgb')}]; push eax; lea eax,[ebp+{at(a, 'pic_full')}]; push eax",
                f"push ecx; push [ebp+{at(a, 'km_pics')}]; call pic_draw")
        else:
            ins(a, f"test edx,edx; je vars_pics_plain{n}; lea ecx,[esp+16]; push {f32(alpha)}; push ebx; lea eax,[ebp+{at(a, 'glow_uv')}]; push eax",
                f"push ecx; push [ebp+{at(a, 'km_pics', 4)}]; call pic_draw", f"vars_pics_plain{n}:")
    ins(a, "vars_pics_skip:; inc edi; jmp. vars_pics_next", "vars_pics_out:; add esp,32; popad; ret")
