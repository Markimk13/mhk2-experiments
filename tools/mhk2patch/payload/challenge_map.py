"""The track's minimap on the challenge pages, with the stretch marked: the road's edges from the track's own files
(ch_map_load), the drawing over the page (ch_map_draw).

The race loads the edges as a TrackPath and draws them in Hud::DisplayTrack; here a TrackPath lives only as long as its points
are read. The map stays in km_* memory until another track is shown; the textures are asked for each time a page is built
(pics.py).
"""
from ..consts import *
from .common import *
from .items_list import f32
from .ops import at, ins

VERTEX = 28                                      # RwIm2DVertex: x, y, z, 1/w, colour, u, v
VERTS = 2 * (CH_MAP_N + 1)
#   ch_map_load's frame: the box (left, top, then width, height), the number of points, scratch, a std::string, the level
BOX, COUNT, HALF, NAME, LEVEL, LOAD_FRAME = 0, 0x10, 0x18, 0x20, 0x3C, 0x40
#   ch_map_draw's: the map in pixels, scratch, v, the render states, the vertices
SCRATCH, V, STATES, DOT, VERTICES = 0x10, 0x14, 0x20, 0x30, 0x40
DRAW_FRAME = (VERTICES + VERTS * VERTEX + 7) // 8 * 8
assert DRAW_FRAME // 2 < 0x1000                  # in two steps, so that no page of the stack is skipped


def emit_map(a):
    # The map of the track of the challenge drawn (ebx = GameParameters, ebp = tune_T), unless it is there already: km_chmap,
    # km_chmapp, and the textures. As Hud::DisplayTrack: each edge moved half the road's width out, both axes stretched to the
    # box of the edges. Keeps all registers.
    ins(a, "ch_map_load:; pushad", f"lea eax,[ebp+{at(a, 'pic_dots')}]; call pic_tex; mov [ebp+{at(a, 'km_chmapt', 4)}],eax",
        f"lea eax,[ebp+{at(a, 'pic_tile')}]; call pic_tex; mov [ebp+{at(a, 'km_chmapt')}],eax",
        f"mov edi,[ebx+0x20]; inc edi; cmp edi,[ebp+{at(a, 'km_chmap')}]; je. ch_map_load_out; mov [ebp+{at(a, 'km_chmap')}],0",
        f"sub esp,{LOAD_FRAME}; mov [esp+{LEVEL}],edi; push {TRACK_PATH_SIZE}")
    a.call(OP_NEW)
    ins(a, "pop ecx; test eax,eax; je. ch_map_load_done; mov ecx,eax")
    a.call(TRACK_PATH_CTOR)
    ins(a, f"mov esi,eax; push edi; lea eax,[ebp+{at(a, 'ch_map_path')}]; push eax; lea eax,[esp+{NAME + 8}]; push eax")
    a.call(STR_FORMAT)
    ins(a, f"add esp,12; lea ecx,[esp+{NAME}]")
    a.call(STR_CSTR)
    ins(a, "push eax; mov ecx,esi")
    a.call(TRACK_PATH_LOAD)
    ins(a, f"movzx edi,al; lea ecx,[esp+{NAME}]")
    a.call(STR_DTOR)
    left, right = TRACK_PATH_LEFT, TRACK_PATH_RIGHT
    ins(a, "test edi,edi; je. ch_map_load_free",
        f"mov eax,[esi+{left + 4}]; sub eax,[esi+{left}]; cdq; mov ecx,12; idiv ecx; mov [esp+{COUNT}],eax; cmp eax,2; jl. ch_map_load_free",
        f"mov eax,[esi+{right + 4}]; sub eax,[esi+{right}]; cdq; idiv ecx; cmp eax,[esp+{COUNT}]; jne. ch_map_load_free",
        f"mov edx,[esi+{left}]; mov eax,[edx]; mov [esp+{BOX}],eax; mov [esp+{BOX + 8}],eax; mov eax,[edx+8]; mov [esp+{BOX + 4}],eax; mov [esp+{BOX + 12}],eax")
    for edge in (left, right):                   # the box of all points: x and z
        n = "ch_map_box%d" % edge
        ins(a, f"mov edx,[esi+{edge}]; mov ecx,[esp+{COUNT}]", f"{n}:")
        for axis in (0, 1):
            ins(a, f"fld [edx+{8 * axis}]; fcom [esp+{BOX + 4 * axis}]")
            fpu_flags(a, 0x01)
            ins(a, f"je {n}_lo{axis}; fst [esp+{BOX + 4 * axis}]", f"{n}_lo{axis}:; fcom [esp+{BOX + 8 + 4 * axis}]")
            fpu_flags(a, 0x41)
            ins(a, f"jne {n}_hi{axis}; fst [esp+{BOX + 8 + 4 * axis}]", f"{n}_hi{axis}:; fstp st(0)")
        ins(a, f"add edx,12; dec ecx; jne {n}")
    for axis in (0, 1):
        ins(a, f"fld [esp+{BOX + 8 + 4 * axis}]; fsub [esp+{BOX + 4 * axis}]; fstp [esp+{BOX + 8 + 4 * axis}]")
    # point k of the map is point k * n / CH_MAP_N of the road, the last one the first again
    ins(a, "xor edi,edi", f"ch_map_point:; mov eax,edi; imul eax,[esp+{COUNT}]; xor edx,edx; mov ecx,{CH_MAP_N}; div ecx; xor edx,edx; div [esp+{COUNT}]",
        f"lea edx,[edx+edx*2]; shl edx,2; mov eax,[esi+{left}]; add eax,edx; mov ecx,[esi+{right}]; add ecx,edx",
        f"mov edx,edi; shl edx,4; lea edx,[ebp+edx+{at(a, 'km_chmapp')}]")
    for axis in (0, 1):
        lo, size, o = BOX + 4 * axis, BOX + 8 + 4 * axis, 8 * axis
        ins(a, f"fld [ecx+{o}]; fsub [eax+{o}]; fmul [ebp+{at(a, 'ch_half')}]; fstp [esp+{HALF}]",
            f"fld [eax+{o}]; fsub [esp+{HALF}]; fsub [esp+{lo}]; fdiv [esp+{size}]; fstp [edx+{4 * axis}]",
            f"fld [ecx+{o}]; fadd [esp+{HALF}]; fsub [esp+{lo}]; fdiv [esp+{size}]; fstp [edx+{8 + 4 * axis}]")
    ins(a, f"inc edi; cmp edi,{CH_MAP_N}; jbe. ch_map_point; mov eax,[esp+{LEVEL}]; mov [ebp+{at(a, 'km_chmap')}],eax",
        "ch_map_load_free:; push 1; mov ecx,esi")
    a.call(TRACK_PATH_DELETE)
    ins(a, f"ch_map_load_done:; add esp,{LOAD_FRAME}", "ch_map_load_out:; popad; ret")

    # Draws it at CH_MAP_RECT with the stretch of the challenge drawn, from menu_pics (esi = menu, ebp = tune_T); nothing while
    # the page shows no challenge or the track has no map. Keeps all registers.
    ins(a, f"ch_map_draw:; pushad; cmp [ebp+{at(a, 'km_chpics')}],0; je. ch_map_draw_out; cmp [ebp+{at(a, 'km_chmap')}],0; je. ch_map_draw_out",
        f"cmp [ebp+{at(a, 'km_chmapt')}],0; je. ch_map_draw_out; sub esp,{DRAW_FRAME // 2}; mov [esp],0; sub esp,{DRAW_FRAME // 2}")
    for k, scale in enumerate((MENU_SCALE_X, MENU_SCALE_Y) * 2):
        ins(a, f"fld [ebp+{at(a, 'ch_map_rect', 4 * k)}]; fmul [esi+{scale}]; fstp [esp+{4 * k}]")
    c = lambda k: at(a, "ch_map_c", 4 * k)       # 1 / CH_MAP_N, CH_MAP_BAND, -CH_MAP_BAND, CH_MAP_N
    ins(a, f"xor edi,edi; lea edx,[esp+{VERTICES}]", f"ch_map_vertex:; mov [esp+{SCRATCH}],edi; fild [esp+{SCRATCH}]; fmul [ebp+{c(0)}]; fst [esp+{V}]",
        f"fsub [ebp+{at(a, CH_START)}]; ftst")
    fpu_flags(a, 0x01)
    ins(a, f"je ch_map_behind; fadd [ebp+{at(a, 'ch_one')}]", f"ch_map_behind:; fsub [ebp+{at(a, CH_LEN)}]; mov ebx,{CH_COLORS['rest']}; fcom [ebp+{c(1)}]")
    fpu_flags(a, 0x41)
    ins(a, f"je ch_map_colour; mov ebx,{CH_COLORS['finish']}; fcom [ebp+{c(2)}]")
    fpu_flags(a, 0x41)
    ins(a, f"je ch_map_colour; mov ebx,{CH_COLORS['stretch']}", f"ch_map_colour:; fstp st(0); mov ecx,edi; shl ecx,4; lea ecx,[ebp+ecx+{at(a, 'km_chmapp')}]")
    t_mov(a, "eax", RW_ENGINE)
    ins(a, "mov eax,[eax+0x18]")
    for edge in (0, 1):
        for axis in (0, 1):
            ins(a, f"fld [ecx+{8 * edge + 4 * axis}]; fmul [esp+{8 + 4 * axis}]; fadd [esp+{4 * axis}]; fstp [edx+{4 * axis}]")
        ins(a, f"mov [edx+8],eax; mov [edx+12],{f32(1.0)}; mov [edx+16],ebx; mov [edx+20],{f32(float(edge))}; fld [esp+{V}]; fstp [edx+24]; add edx,{VERTEX}")
    ins(a, f"inc edi; cmp edi,{CH_MAP_N}; jbe. ch_map_vertex; lea ecx,[esp+{STATES}]")
    a.call(RSTATE_INIT)
    for state, value in ((7, 1), (1, None), (10, 5), (11, 6), (12, 1), (20, 1), (6, 0), (8, 0)):     # as Hud::DisplayTrack
        ins(a, f"push {value}" if value is not None else f"push [ebp+{at(a, 'km_chmapt')}]", f"push {state}; lea ecx,[esp+{STATES + 8}]")
        a.call(RSTATE_SET)
    ins(a, f"lea eax,[esp+{VERTICES}]; push {VERTS}; push eax; push 4")                    # 4: a triangle strip
    t_mov(a, "eax", RW_ENGINE)
    a.raw("FF 50 30", "call        dword ptr [eax+30h]")
    ins(a, f"add esp,12; lea ecx,[esp+{STATES}]")
    a.call(RSTATE_RESTORE)
    # the start: the dot in the middle of the road there
    ins(a, f"fld [ebp+{at(a, CH_START)}]; fmul [ebp+{c(3)}]; fistp [esp+{SCRATCH}]; mov ecx,[esp+{SCRATCH}]; shl ecx,4; lea ecx,[ebp+ecx+{at(a, 'km_chmapp')}]")
    for axis in (0, 1):
        ins(a, f"fld [ecx+{4 * axis}]; fadd [ecx+{8 + 4 * axis}]; fmul [ebp+{at(a, 'ch_half')}]; fmul [ebp+{at(a, 'ch_map_rect', 8 + 4 * axis)}]; fadd [ebp+{at(a, 'ch_map_dot', 4 * axis)}]; fstp [esp+{DOT + 4 * axis}]",
            f"mov eax,[ebp+{at(a, 'ch_map_dot', 8)}]; mov [esp+{DOT + 8 + 4 * axis}],eax")
    ins(a, f"lea ecx,[esp+{DOT}]; push {f32(1.0)}; lea eax,[ebp+{at(a, 'mark_rgb')}]; push eax; lea eax,[ebp+{at(a, 'ch_map_uv')}]; push eax; push ecx; push [ebp+{at(a, 'km_chmapt', 4)}]; call pic_draw",
        f"add esp,{DRAW_FRAME}", "ch_map_draw_out:; popad; ret")
