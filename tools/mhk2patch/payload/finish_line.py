"""The finish line of a challenge on the road (1.14, #35): a strip of black and white squares, as wide as the road, across it where the clock stops.

The game projects its pictures (a kart's shadow, a Wurfloch) from above onto the triangles of the track: PT_PAINT collects the triangles in a box
and draws them once more with the picture. finish_draw does the same in every frame behind the drawing of the track, with a ProjectedTexture of its own
on the stack, so nothing is made, kept or freed: a restart, the pause, the next level and two players need nothing. Only the picture is loaded
(finish_load, at every start of a race): there is no such file, finish_image makes it for the game's image reader (from logo_read).
"""
import struct

from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins

# finish_draw's frame: the points of the road (left edge, right edge, middle before and behind the line), a ray (from, to, what it hits), the line across the
# road and along it (x, z; unit vectors), half its width (signed: from the middle to the left edge), its middle, the ground's lowest and highest
# point under it, the box (its upper and lower corner, its kind), the matrix, the ProjectedTexture, the place on the path, the step before and
# behind it
LEFT, RIGHT, BEHIND, AHEAD, HIT, FROM, TO = 0, 0x0C, 0x18, 0x24, 0x30, 0x4C, 0x58
ACROSS, ALONG, HALF, DEEP, MID, LOW, HIGH = 0x64, 0x6C, 0x74, 0x78, 0x7C, 0x88, 0x8C
BOX, MATRIX, PT, PLACE, TMP, STEP, FRAME = 0x90, 0xAC, 0xEC, 0x14C, 0x150, 0x154, 0x160


def emit_data(a):
    a.label("finish_path")
    a.data((PIC_HUD % FIN_PICTURE).encode().ljust(PIC_NAME, b"\0"), "finish line: the picture that finish_image makes")
    a.label("finish_k")
    a.data(struct.pack("<12f", FIN_STEP, 0.5, FIN_UP, FIN_DOWN, FIN_ROWS / FIN_COLS, FIN_DEEP_MIN, FIN_W / (FIN_COLS * FIN_CELL), FIN_H / (FIN_ROWS * FIN_CELL),
                       FIN_ROOM, FIN_SIDE_MAX, FIN_NEAR, FIN_STEP_MAX), "finish line: see the names in finish_line.py")
    a.label("finish_sides")
    a.data(struct.pack("<3f", 0.0, FIN_SIDE, -FIN_SIDE), "finish line: where the rays look for the ground, from the middle to the edge")


K = {name: 4 * k for k, name in enumerate(("step", "half", "up", "down", "deep", "deep_min", "wide_u", "wide_v", "room", "side_max", "near", "step_max"))}


def emit_finish_line(a):
    m = lambda name, off=0: at(a, name, off)
    k = lambda name: f"[ebp+{m('finish_k', K[name])}]"
    # From logo_read, cdecl: (name, mask) -> the picture as RwImage*, 0 without memory: the squares with an empty edge around them.
    ins(a, f"finish_image:; push edi; push ebx; push 0x20; push {FIN_H}; push {FIN_W}")
    a.call(IMAGE_CREATE)
    ins(a, "add esp,12; mov ebx,eax; test eax,eax; je finish_image_out; push eax")
    a.call(IMAGE_ALLOC)
    ins(a, f"pop ecx; test eax,eax; je finish_image_drop; mov edi,[ebx+{IMAGE_PIXELS}]; xor edx,edx",
        f"finish_image_next:; mov eax,edx; and eax,{FIN_W - 1}; sub eax,{FIN_X}; cmp eax,{FIN_COLS * FIN_CELL}; jae finish_image_empty",
        f"mov ecx,edx; shr ecx,{FIN_W.bit_length() - 1}; sub ecx,{FIN_Y}; cmp ecx,{FIN_ROWS * FIN_CELL}; jae finish_image_empty",
        f"xor eax,ecx; and eax,{FIN_CELL}; mov eax,{FIN_DARK}; je finish_image_put; mov eax,{FIN_LIGHT}; jmp finish_image_put",
        f"finish_image_empty:; mov eax,{FIN_EMPTY}", f"finish_image_put:; mov [edi],eax; add edi,4; inc edx; cmp edx,{FIN_W * FIN_H}; jb finish_image_next; jmp finish_image_out",
        "finish_image_drop:; push ebx")
    a.call(IMAGE_DESTROY)
    ins(a, "pop ecx; xor ebx,ebx", "finish_image_out:; mov eax,ebx; pop ebx; pop edi; ret")

    # At every start of a challenge's race (from ch_grid): the picture's raster. Keeps every register.
    ins(a, f"finish_load:; pushad; lea eax,[ebp+{m('finish_path')}]; call pic_tex; mov [ebp+{m(FIN_RASTER)}],eax; popad; ret")

    # In place of the call that draws a world (FIN_SITE, cdecl: the world), for each camera: then the line. Only in a race: the menu draws a world too, and
    # there the cars' manager, its path and the raster are those of the race before, freed. A race draws nothing before its first ch_grid.
    ins(a, "finish_world:; push [esp+4]")
    a.call(WORLD_RENDER)
    near(a, f"pop ecx; pushad; call tune_base; cmp [ebp+{m(CH_ACTIVE)}],0; je finish_world_out; cmp [ebp+{m(FIN_RASTER)}],0; je finish_world_out",
         f"mov ebx,[ebp+{m(MAIN_PROGRAM)}]; mov ebx,[ebx+4]; test ebx,ebx; je finish_world_out; cmp [ebx],{RACE_STATE_VT}; jne finish_world_out; mov ebx,[ebp+{m(CAR_MANAGER)}]; test ebx,ebx; je finish_world_out",
         f"mov ebx,[ebx+{FIN_PATH}]; test ebx,ebx; je finish_world_out; sub esp,{FRAME}; mov edi,esp; call finish_draw; add esp,{FRAME}", "finish_world_out:; popad; ret")

    # edi = the frame, ebx = the track's path. Clobbers all but edi, ebp.
    ins(a, f"finish_draw:; fld [ebp+{m(CH_START)}]; fadd [ebp+{m(CH_LEN)}]; fstp [edi+{PLACE}]; mov eax,{k('step')}; mov [edi+{STEP}],eax", f"finish_draw_step:; fld [edi+{PLACE}]; fsub [edi+{STEP}]; fstp [edi+{TMP}]")
    for out, across, place in ((LEFT, 0.0, PLACE), (RIGHT, 1.0, PLACE), (BEHIND, 0.5, TMP), (AHEAD, 0.5, TMP)):
        if out == AHEAD:
            ins(a, f"fld [edi+{PLACE}]; fadd [edi+{STEP}]; fstp [edi+{TMP}]")
        ins(a, f"push 0; push {f32(across)}; push [edi+{place}]; lea eax,[edi+{out}]; push eax; mov ecx,ebx")
        a.call(PATH_POINT)
    # along the road (flat, length 1) and across it; where the path turns back on itself (the lap line of Moorhuhn X and Sumpf), from points further off
    ins(a, f"fld [edi+{AHEAD}]; fsub [edi+{BEHIND}]; fst [edi+{ALONG}]; fmul [edi+{ALONG}]; fld [edi+{AHEAD + 8}]; fsub [edi+{BEHIND + 8}]; fst [edi+{ALONG + 4}]; fmul [edi+{ALONG + 4}]")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    ins(a, f"fstp [edi+{TMP}]; mov eax,{k('near')}; cmp [edi+{TMP}],eax; jge finish_draw_flat; fld [edi+{STEP}]; fadd [edi+{STEP}]; fstp [edi+{STEP}]; mov eax,{k('step_max')}; cmp [edi+{STEP}],eax; jb. finish_draw_step; jmp. finish_draw_out", "finish_draw_flat:",
        f"fld [edi+{ALONG}]; fdiv [edi+{TMP}]; fst [edi+{ALONG}]; fchs; fstp [edi+{ACROSS + 4}]; fld [edi+{ALONG + 4}]; fdiv [edi+{TMP}]; fst [edi+{ALONG + 4}]; fstp [edi+{ACROSS}]")
    # its middle, half its width, half its depth
    for c in (0, 4, 8):
        ins(a, f"fld [edi+{LEFT + c}]; fadd [edi+{RIGHT + c}]; fmul {k('half')}; fstp [edi+{MID + c}]")
    ins(a, f"fld [edi+{LEFT}]; fsub [edi+{RIGHT}]; fmul [edi+{ACROSS}]; fld [edi+{LEFT + 8}]; fsub [edi+{RIGHT + 8}]; fmul [edi+{ACROSS + 4}]")
    a.raw("DE C1", "faddp       st(1),st")
    ins(a, f"fmul {k('half')}; fst [edi+{HALF}]")
    a.raw("D9 E1", "fabs")
    ins(a, f"fmul {k('deep')}; fstp [edi+{DEEP}]; mov eax,{k('deep_min')}; cmp [edi+{DEEP}],eax; jge finish_draw_deep; mov [edi+{DEEP}],eax", "finish_draw_deep:")
    # the ground: the path's edges are up to 4 units above or below the road (Burg)
    ins(a, f"lea esi,[ebp+{m('finish_sides')}]; call finish_ray; je. finish_draw_out; mov eax,[edi+{HIT + 4}]; mov [edi+{LOW}],eax; mov [edi+{HIGH}],eax; mov [edi+{MID + 4}],eax")
    for n in (1, 2):
        ins(a, f"add esi,4; call finish_side; je finish_draw_side{n}")
        for off, skip in ((LOW, "jae"), (HIGH, "jbe")):
            ins(a, f"fld [edi+{HIT + 4}]; fcomp [edi+{off}]")
            a.raw("DF E0", "fnstsw      ax")
            a.raw("9E", "sahf")
            ins(a, f"{skip} finish_draw_keep{n}{off}; mov eax,[edi+{HIT + 4}]; mov [edi+{off}],eax", f"finish_draw_keep{n}{off}:")
        ins(a, f"finish_draw_side{n}:")
    # the box around the strip, a little above and below that ground: no road on another level
    for n, c in enumerate((0, 8)):
        ins(a, f"fld [edi+{ACROSS + 4 * n}]; fmul [edi+{HALF}]")
        a.raw("D9 E1", "fabs")
        ins(a, f"fld [edi+{ALONG + 4 * n}]; fmul [edi+{DEEP}]")
        a.raw("D9 E1", "fabs")
        a.raw("DE C1", "faddp       st(1),st")
        ins(a, f"fst [edi+{TMP}]; fadd [edi+{MID + c}]; fstp [edi+{BOX + c}]; fld [edi+{MID + c}]; fsub [edi+{TMP}]; fstp [edi+{BOX + 12 + c}]")
    ins(a, f"fld [edi+{HIGH}]; fadd {k('room')}; fst [edi+{BOX + 4}]; fstp [edi+{MATRIX + 0x34}]; fld [edi+{LOW}]; fsub {k('room')}; fstp [edi+{BOX + 16}]; mov [edi+{BOX + 24}],{BOX_KIND}")
    # the matrix: from the middle to the picture's edge, along the road, down; its place above the ground
    ins(a, f"xor eax,eax; mov [edi+{MATRIX + 4}],eax; mov [edi+{MATRIX + 12}],eax; mov [edi+{MATRIX + 0x14}],eax; mov [edi+{MATRIX + 0x20}],eax; mov [edi+{MATRIX + 0x28}],eax; mov [edi+{MATRIX + 0x24}],{f32(-1.0)}")
    for n, c in enumerate((0, 8)):
        ins(a, f"fld [edi+{ACROSS + 4 * n}]; fmul [edi+{HALF}]; fmul {k('wide_u')}; fstp [edi+{MATRIX + c}]",
            f"fld [edi+{ALONG + 4 * n}]; fmul [edi+{DEEP}]; fmul {k('wide_v')}; fstp [edi+{MATRIX + 0x10 + c}]; mov eax,[edi+{MID + c}]; mov [edi+{MATRIX + 0x30 + c}],eax")
    # the ProjectedTexture: collects anew (PT_KEEP 0), no fading
    ins(a, f"lea edx,[edi+{PT}]; push edi; mov edi,edx; xor eax,eax; mov ecx,{0x60 // 4}; rep stosd; pop edi; mov eax,[ebp+{m(FIN_RASTER)}]; mov [edi+{PT + PT_RASTER}],eax",
        f"mov [edi+{PT + PT_ALPHA}],{f32(1.0)}; mov [edi+{PT + PT_SIZE}],{f32(1.0)}; mov [edi+{PT + PT_BLEND}],{BLEND_ALPHA}; mov [edi+{PT + PT_BLEND + 4}],{BLEND_ALPHA + 1}; push 1; push {D3D_ZBIAS}")
    a.call(D3D_STATE)
    ins(a, f"add esp,8; push 0; lea eax,[edi+{BOX}]; push eax; lea eax,[edi+{MATRIX}]; push eax; lea ecx,[edi+{PT}]")
    a.call(PT_PAINT)
    ins(a, f"push 0; push {D3D_ZBIAS}")
    a.call(D3D_STATE)
    ins(a, "add esp,8", "finish_draw_out:; ret")

    # A ray down onto the ground, at the part [esi] of the way from the line's middle to its left edge -> HIT; "equal": nothing there. Clobbers eax, ecx, edx.
    for n, c in enumerate((0, 8)):
        if not n:
            a.label("finish_ray")
        ins(a, f"fld [edi+{ACROSS + 4 * n}]; fmul [edi+{HALF}]; fmul [esi]; fadd [edi+{MID + c}]; fst [edi+{FROM + c}]; fstp [edi+{TO + c}]")
    ins(a, f"fld [edi+{LEFT + 4}]; fsub [edi+{RIGHT + 4}]; fmul {k('half')}; fmul [esi]; fld [edi+{LEFT + 4}]; fadd [edi+{RIGHT + 4}]; fmul {k('half')}")
    a.raw("DE C1", "faddp       st(1),st")
    ins(a, f"fadd {k('up')}; fst [edi+{FROM + 4}]; fsub {k('down')}; fstp [edi+{TO + 4}]")
    ins(a, f"lea eax,[edi+{HIT}]; push eax; lea eax,[edi+{TO}]; push eax; lea eax,[edi+{FROM}]; push eax")
    a.call(GROUND_RAY)
    ins(a, "test al,al; ret")
    # The same for a side: "equal" too when it is far from the ground in the middle (a wall, another level).
    ins(a, f"finish_side:; call finish_ray; je finish_side_out; fld [edi+{HIT + 4}]; fsub [edi+{MID + 4}]")
    a.raw("D9 E1", "fabs")
    ins(a, f"fcomp {k('side_max')}")
    fpu_flags(a, 0x01)
    ins(a, "finish_side_out:; ret")
