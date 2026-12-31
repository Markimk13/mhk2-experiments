"""The key F12 (1.14): the game's picture as a PNG file in the folder "screenshots", then a short note on the screen.

Every picture of the game (menu, race, pause, loading) goes to the screen through one call, RwCameraShowRaster's (SHOT_SITE).
shot_show stands in its place: the picture is complete there and not yet shown. So the order is: take the picture, then draw the
line at the bottom left (the note, or on the start page the grey "F12: Screenshot"), then show. That line is never in a file.

Only the game's own back buffer is read, and F12 only from the game's own map of held keys while its window is active.
The exe can read PNG files but has no writer. A PNG may hold its pixels uncompressed ("stored" blocks of deflate), so a row of the
file is 5 bytes of block, the filter 0 and the pixels; the check sums come from the zlib inside the exe.
The time a picture takes does not count for the game: the frame loop's clock is set on by it, so the next step is as long as any.
"""
import struct
import zlib

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins

CHUNK = 0x50                                    # the file's name on the stack


def com(a, obj, slot):
    """call [vtable of obj + slot]; the arguments and obj are on the stack. Clobbers eax, ecx, edx."""
    ins(a, f"mov ecx,[{obj}]")
    raw_call(a, 1, slot)


def raw_call(a, reg, slot):
    name = ("eax", "ecx", "edx", "ebx")[reg]
    if slot < 0x80:
        a.raw("FF %02X %02X" % (0x50 | reg, slot), "call        dword ptr [%s+%s]" % (name, _imm(slot)))
    else:
        a.raw("FF %02X %s" % (0x90 | reg, _le(slot)), "call        dword ptr [%s+%08Xh]" % (name, slot))


def bswap(a, reg):
    a.raw("0F %02X" % (0xC8 | ("eax", "ecx", "edx", "ebx").index(reg)), "bswap       %s" % reg)


def emit_screenshot(a):
    s = lambda name, off=0: at(a, SHOT[name], off)

    # In place of RwCameraShowRaster's caller (thiscall, no arguments; ecx = the camera), called by App::Show, which has pushed esi:
    # [esp+8] is where App::Show was called from. Keeps every register for the game's function.
    ins(a, "shot_show:; pushad; call tune_base; mov esi,ecx; call shot_key; mov ecx,[ebp+" + s("held") + "]; mov [ebp+" + s("held") + "],eax",
        "not ecx; and eax,ecx; je shot_show_line; call shot_take", "shot_show_line:; xor edi,edi; mov ebx,[esp+0x28]")     # (only a key that has just gone down)
    t_lea(a, "eax", SHOT_FROM_MENU)
    ins(a, "cmp ebx,eax; je shot_show_note")
    t_lea(a, "eax", SHOT_FROM_RACE)
    ins(a, "cmp ebx,eax; jne shot_show_out",                                   # a loading screen: its fonts may be gone
        f"shot_show_note:; mov edi,[ebp+{s('note')}]; test edi,edi; je shot_show_hint")
    t_call_import(a, IMP_TICKS)
    ins(a, f"sub eax,[ebp+{s('t')}]; cmp eax,{SHOT_NOTE_MS}; jb shot_show_text; xor edi,edi; mov [ebp+{s('note')}],edi", "shot_show_hint:")
    t_lea(a, "eax", SHOT_FROM_MENU)                                            # the start page, no page of the walkthrough in its place
    ins(a, f"cmp ebx,eax; jne shot_show_out; mov eax,[ebp+{at(a, MAIN_PROGRAM)}]; test eax,eax; je shot_show_out; mov eax,[eax+4]; test eax,eax; je shot_show_out",
        f"cmp [eax+0x140],0; jne shot_show_out; cmp [ebp+{at(a, 'km_tour')}],0; jne shot_show_out; mov edi,{TXT_SHOT_HINT}",
        "shot_show_text:; call shot_text", "shot_show_out:; popad")
    a.jmp(CAMERA_SHOW)

    # eax = 1 while F12 is held and the game's window is active, else 0. Clobbers ecx, edx.
    ins(a, f"shot_key:; mov eax,[ebp+{at(a, REP_INJ)}]; test eax,{1 << SHOT_BIT}; jne shot_key_on; test eax,eax; js shot_key_map")      # (tests)
    t_call_import(a, IMP_ACTIVEWINDOW)
    ins(a, "test eax,eax; je shot_key_out",
        f"shot_key_map:; mov ecx,[ebp+{at(a, KB_POINTER)}]; xor eax,eax; test ecx,ecx; je shot_key_out; push {VK_F12}; call {KB_HELD}; movzx eax,al; ret",
        "shot_key_on:; xor eax,eax; inc eax", "shot_key_out:; ret")

    # The text edi small at the bottom left, over the picture that is ready. esi = the camera, ebp = tune_T. Clobbers eax, ecx, edx, ebx.
    # Frame: +0 the text's string, +20h the text renderer's area and its scale (kept: a race of two has halves), +38h width, +3Ch height.
    ins(a, "shot_text:; mov ecx,esi; mov edx,[ecx]")
    raw_call(a, 2, CAMERA_BEGIN)
    ins(a, "test al,al; je. shot_text_out; sub esp,0x40")
    for slot, off in ((CAMERA_WIDTH, 0x38), (CAMERA_HEIGHT, 0x3C)):
        ins(a, "mov ecx,esi; mov edx,[ecx]")
        raw_call(a, 2, slot)
        ins(a, f"fstp [esp+{off}]")
    ins(a, f"call {HUD_FONT}; mov ebx,eax")
    for k in range(6):
        ins(a, f"mov eax,[ebx+{HUD_AREA + 4 * k}]; mov [esp+{0x20 + 4 * k}],eax")
    ins(a, f"xor eax,eax; mov [ebx+{HUD_AREA}],eax; mov [ebx+{HUD_AREA + 4}],eax; mov eax,[esp+0x38]; mov [ebx+{HUD_AREA + 8}],eax",
        f"mov eax,[esp+0x3C]; mov [ebx+{HUD_AREA + 12}],eax")
    for off, per, to in ((0x38, SCREEN_PER_X, 16), (0x3C, SCREEN_PER_Y, 20)):   # the menu's scale: the screen / 800 x 600
        ins(a, f"fld [esp+{off}]; fmul [ebp+{at(a, per)}]; fstp [ebx+{HUD_AREA + to}]")
    get_text(a, "57", "push        edi")
    ins(a, f"fld [esp+0x3C]; fmul [ebp+{at(a, 'shot_place', 4)}]; fld [esp+0x38]; fmul [ebp+{at(a, 'shot_place')}]; sub esp,8; fstp [esp]; fstp [esp+4]",
        f"push eax; mov ecx,ebx; call {HUD_DRAW_TEXT}")
    for k in range(6):
        ins(a, f"mov eax,[esp+{0x20 + 4 * k}]; mov [ebx+{HUD_AREA + 4 * k}],eax")
    ins(a, f"mov ecx,esp; call {STR_DTOR}; add esp,0x40; mov ecx,esi; mov edx,[ecx]")
    raw_call(a, 2, CAMERA_END)
    ins(a, "shot_text_out:; ret")


def emit_shot_take(a):
    s = lambda name, off=0: at(a, SHOT[name], off)

    # Takes the picture, writes the file, sets the note. ebp = tune_T. Keeps all registers.
    # ebx = the note at the end (first: not saved).
    ins(a, f"shot_take:; pushad; xor eax,eax; mov [ebp+{s('surf')}],eax; mov [ebp+{s('img')}],eax; mov [ebp+{s('buf')}],eax; mov [ebp+{s('bits')}],eax",
        f"lea eax,[ebp+{s('t0')}]; push eax")
    t_call_import(a, IMP_QPC)
    ins(a, f"mov edi,[ebp+{at(a, D3D_DEVICE)}]; test edi,edi; je. shot_fail", f"lea eax,[ebp+{s('surf')}]; push eax; push edi")
    com(a, "edi", D3D_GETTARGET)
    ins(a, "test eax,eax; jl. shot_fail; sub esp,0x20; mov eax,esp", f"mov edx,[ebp+{s('surf')}]; push eax; push edx")
    com(a, "edx", SURF_GETDESC)
    ins(a, "mov eax,[esp]; mov esi,[esp+0x18]; mov ebx,[esp+0x1C]; add esp,0x20",                                          # esi = width, ebx = height
        f"lea ecx,[eax-{D3DFMT_A8R8G8B8}]; cmp ecx,1; ja. shot_fail",                                                      # 32 bits a pixel: what the game always takes
        f"lea edx,[ebp+{s('img')}]; push edx; push eax; push ebx; push esi; push edi")
    com(a, "edi", D3D_CREATEIMAGE)
    ins(a, f"test eax,eax; jl. shot_fail; push 0; push [ebp+{s('img')}]; push 0; push 0; push [ebp+{s('surf')}]; push edi")
    com(a, "edi", D3D_COPYRECTS)
    ins(a, f"test eax,eax; jl. shot_fail; mov edx,[ebp+{s('img')}]; push 0x10; push 0; lea eax,[ebp+{s('pitch')}]; push eax; push edx")      # (read only)
    com(a, "edx", SURF_LOCK)
    ins(a, "test eax,eax; jl. shot_fail",
        f"lea eax,[esi+esi*2+6]; imul eax,ebx; add eax,{SHOT_EXTRA}; mov [ebp+{s('size')}],eax; push 4; push 0x3000; push eax; push 0")
    t_call_import(a, IMP_VIRTUALALLOC)
    ins(a, f"test eax,eax; je. shot_fail; mov [ebp+{s('buf')}],eax",
        # the head: signature, IHDR, the start of IDAT and of its zlib stream
        "mov edi,eax; mov edx,esi")
    t_lea(a, "esi", "shot_head")
    ins(a, f"mov ecx,{SHOT_HEAD // 4}; rep movsd; mov esi,edx; mov edi,eax")
    bswap(a, "edx")
    ins(a, "mov [edi+0x10],edx; mov edx,ebx")
    bswap(a, "edx")
    ins(a, f"mov [edi+0x14],edx; mov edx,[ebp+{s('size')}]; sub edx,{SHOT_EXTRA - 6}")
    bswap(a, "edx")
    ins(a, f"mov [edi+{SHOT_IDAT}],edx; lea eax,[edi+12]; push 17; push eax; push 0; call {ZLIB_CRC32}; add esp,12")
    bswap(a, "eax")
    ins(a, f"mov [edi+0x1D],eax; add edi,{SHOT_ROWS}; mov [ebp+{s('adler')}],1",
        # a row: the block's head (the last one marked), the filter 0, the pixels
        "shot_row:; xor eax,eax; cmp ebx,1; jne shot_row_head; inc eax",
        "shot_row_head:; mov byte [edi],al; lea eax,[esi+esi*2+1]; mov word [edi+1],eax; not eax; mov word [edi+3],eax; mov byte [edi+5],0; add edi,6",
        f"mov edx,[ebp+{s('bits')}]; mov ecx,esi", "shot_pixel:; mov eax,[edx]")      # B G R x
    bswap(a, "eax")
    ins(a, "shr eax,8; mov [edi],eax; add edx,4; add edi,3; dec ecx; jne shot_pixel",                                      # R G B (the fourth byte: overwritten next)
        f"mov eax,[ebp+{s('pitch')}]; add [ebp+{s('bits')}],eax",
        f"lea eax,[esi+esi*2+1]; mov ecx,edi; sub ecx,eax; push eax; push ecx; push [ebp+{s('adler')}]; call {ZLIB_ADLER32}; add esp,12; mov [ebp+{s('adler')}],eax",
        "dec ebx; jne. shot_row")
    bswap(a, "eax")
    ins(a, f"mov [edi],eax; mov edx,[ebp+{s('buf')}]; add edx,{SHOT_IDAT + 4}; mov eax,[ebp+{s('size')}]; sub eax,{SHOT_EXTRA - 6 - 4}",
        f"push eax; push edx; push 0; call {ZLIB_CRC32}; add esp,12")
    bswap(a, "eax")
    ins(a, "mov [edi+4],eax; add edi,8")
    t_lea(a, "esi", "shot_end")
    ins(a, "mov ecx,3; rep movsd", "call shot_file; jmp shot_done", f"shot_fail:; mov ebx,{TXT_SHOT_FAILED}", "shot_done:")
    # everything back: the locked picture, the two surfaces, the memory
    ins(a, f"cmp [ebp+{s('bits')}],0; je shot_unlocked; mov edx,[ebp+{s('img')}]; push edx")
    com(a, "edx", SURF_UNLOCK)
    ins(a, "shot_unlocked:")
    for name in ("img", "surf"):
        ins(a, f"mov edx,[ebp+{s(name)}]; test edx,edx; je shot_no_{name}; push edx")
        com(a, "edx", COM_RELEASE)
        ins(a, f"shot_no_{name}:")
    ins(a, f"mov eax,[ebp+{s('buf')}]; test eax,eax; je shot_no_buf; push 0x8000; push 0; push eax")
    t_call_import(a, IMP_VIRTUALFREE)
    ins(a, f"shot_no_buf:; mov [ebp+{s('note')}],ebx")
    t_call_import(a, IMP_TICKS)
    # the frame loop's clock (the time of the last frame) goes on by what the picture took
    ins(a, f"mov [ebp+{s('t')}],eax; inc [ebp+{s('n')}]; sub esp,8; push esp")
    t_call_import(a, IMP_QPC)
    ins(a, f"pop eax; pop edx; sub eax,[ebp+{s('t0')}]; sbb edx,[ebp+{s('t0', 4)}]; mov [ebp+{s('ticks')}],eax",
        f"add [ebp+{at(a, FRAME_CLOCK)}],eax; adc [ebp+{at(a, FRAME_CLOCK, 4)}],edx; popad; ret")

    # Writes the picture: ebx = the note, TXT_SHOT_SAVED or TXT_SHOT_FAILED. ebp = tune_T. Clobbers eax, ecx, edx, esi, edi.
    # A name that is there already gets a number; a file is never overwritten. Frame: +0 the time, +10h the name.
    ins(a, f"shot_file:; mov ebx,{TXT_SHOT_FAILED}; sub esp,{0x10 + CHUNK}")
    t_lea(a, "eax", "shot_mkdir")
    ins(a, "call shot_proc; test eax,eax; je. shot_file_out; push 0")
    t_lea(a, "ecx", "shot_dir")
    ins(a, "push ecx")
    a.raw("FF D0", "call        eax")                                          # (there already: fine)
    t_lea(a, "eax", "shot_time")
    ins(a, "call shot_proc; test eax,eax; je. shot_file_out; mov ecx,esp; push ecx")
    a.raw("FF D0", "call        eax")
    ins(a, "xor edi,edi; inc edi", "shot_name:; push edi")
    for k, off in enumerate((12, 10, 8, 6, 2, 0)):                              # second, minute, hour, day, month, year
        ins(a, f"movzx eax,word [esp+{4 * (k + 1) + off}]; push eax")
    t_lea(a, "eax", "shot_fmt")
    ins(a, "cmp edi,1; je shot_name_first")
    t_lea(a, "eax", "shot_fmt_n")
    ins(a, "shot_name_first:; push eax; lea eax,[esp+0x30]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, "add esp,0x24; lea eax,[esp+0x10]; push 0; push 0x80; push 1; push 0; push 0; push 0x40000000; push eax")      # (CREATE_NEW)
    t_call_import(a, IMP_CREATEFILE)
    ins(a, "cmp eax,-1; jne shot_write")
    t_call_import(a, IMP_LASTERROR)
    ins(a, f"cmp eax,{ERROR_FILE_EXISTS}; jne. shot_file_out; inc edi; cmp edi,{SHOT_SAME_MAX}; jbe. shot_name; jmp. shot_file_out",
        f"shot_write:; mov esi,eax; push 0; mov eax,esp; push 0; push eax; push [ebp+{s('size')}]; push [ebp+{s('buf')}]; push esi")
    t_call_import(a, IMP_WRITEFILE)
    ins(a, f"pop edi; test eax,eax; je shot_part; cmp edi,[ebp+{s('size')}]; jne shot_part; mov ebx,{TXT_SHOT_SAVED}", "shot_part:; push esi")
    t_call_import(a, IMP_CLOSEHANDLE)
    ins(a, f"cmp ebx,{TXT_SHOT_SAVED}; je shot_file_out")                       # the disk is full: no broken file stays
    t_lea(a, "eax", "shot_delete")
    ins(a, "call shot_proc; test eax,eax; je shot_file_out; lea ecx,[esp+0x10]; push ecx")
    a.raw("FF D0", "call        eax")
    ins(a, f"shot_file_out:; add esp,{0x10 + CHUNK}; ret",
        "shot_proc:; push eax")                                                 # eax = a name -> the function of kernel32, 0: none
    t_lea(a, "eax", "shot_kernel")
    ins(a, "push eax")
    t_call_import(a, IMP_GETMODULEHANDLE)
    ins(a, "push eax")
    t_call_import(a, IMP_GETPROCADDRESS)
    ins(a, "ret")


def shot_head():
    """The first bytes of the file (SHOT_ROWS, filled up to dwords); width, height, the length of IDAT and the check sum of IHDR are 0."""
    ihdr = struct.pack(">IIBBBBB", 0, 0, 8, 2, 0, 0, 0)
    head = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr + bytes(4) + bytes(4) + b"IDAT" + b"\x78\x01"
    assert len(head) == SHOT_ROWS and head.index(b"IDAT") == SHOT_IDAT + 4
    return head.ljust(SHOT_HEAD, b"\0")


def emit_data(a):
    a.label("shot_place")
    a.data(struct.pack("<2f", SHOT_X / 800, SHOT_Y / 600), "screenshot: the note's place, share of the width and the height")
    a.label("shot_head")
    a.data(shot_head(), "screenshot: the head of a PNG file")
    a.label("shot_end")
    a.data(struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND")), "screenshot: the end of a PNG file")
    for label, text in (("shot_dir", SHOT_DIR), ("shot_fmt", SHOT_DIR + "\\%04d-%02d-%02d %02d-%02d-%02d.png"),
                        ("shot_fmt_n", SHOT_DIR + "\\%04d-%02d-%02d %02d-%02d-%02d (%d).png"), ("shot_kernel", "kernel32.dll"),
                        ("shot_mkdir", "CreateDirectoryA"), ("shot_time", "GetLocalTime"), ("shot_delete", "DeleteFileA")):
        assert len(text) < CHUNK - 16
        a.label(label)
        a.data(text.encode() + b"\0", "screenshot: \"%s\"" % text)
