"""The word EXPERIMENTS under the 2 of the logo, EXP on the small one: blended into the pictures when the game reads them."""
import struct

from ..asm import _imm, _le
from ..consts import *
from .. import logo_word
from .common import *


def emit_logo(a):
    """logo_read, in place of the image reader that the texture reader calls (LOGO_READ_CALL): reads
    the image, and for each row of LOGO_PICTURES with its name and height blends the row's word into its
    pixels. logo.png becomes LOGO_COPIES times as high first: one copy per kind of logo."""
    a.label("logo_read")                        # cdecl: (name, mask) -> RwImage* or 0
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(IMAGE_READ)
    a.raw("83 C4 08", "add         esp,8")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "logo_look")
    a.raw("C3", "ret")
    a.label("logo_look")
    a.raw("60", "pushad")
    a.raw("8B F0", "mov         esi,eax")                       # the image
    a.raw("8B 54 24 24", "mov         edx,dword ptr [esp+24h]")     # its name
    a.call("tune_base")
    t_lea(a, "edi", "logo_tab")
    a.label("logo_next")
    a.raw("8B 07", "mov         eax,dword ptr [edi]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "logo_done")
    a.raw("3B 02", "cmp         eax,dword ptr [edx]")
    a.jcc_short("jne", "logo_step")
    a.raw("8B 47 04", "mov         eax,dword ptr [edi+4]")
    a.raw("3B 42 04", "cmp         eax,dword ptr [edx+4]")
    a.jcc_short("jne", "logo_step")
    a.raw("8A 47 08", "mov         al,byte ptr [edi+8]")
    a.raw("3A 42 08", "cmp         al,byte ptr [edx+8]")
    a.jcc_short("jne", "logo_step")
    a.raw("8B 47 0C", "mov         eax,dword ptr [edi+0Ch]")
    a.raw("3B 46 %02X" % IMAGE_HEIGHT, "cmp         eax,dword ptr [esi+%s]" % _imm(IMAGE_HEIGHT))
    a.jcc_short("je", "logo_found")
    a.label("logo_step")
    a.raw("83 C7 20", "add         edi,20h")
    a.jmp_short("logo_next")
    a.label("logo_found")
    a.raw("81 7F 0C " + _le(LOGO_PNG_H), "cmp         dword ptr [edi+0Ch],%s" % _imm(LOGO_PNG_H))
    a.jcc_short("jne", "logo_place")
    a.call("logo_copies")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "logo_done")
    a.raw("8B F0", "mov         esi,eax")
    a.raw("89 44 24 1C", "mov         dword ptr [esp+1Ch],eax")         # the image to return (pushad's eax)
    a.label("logo_place")
    a.raw("8B 5E %02X" % IMAGE_DEPTH, "mov         ebx,dword ptr [esi+%s]" % _imm(IMAGE_DEPTH))
    a.raw("C1 EB 03", "shr         ebx,3")                      # bytes per pixel
    a.raw("83 FB 03", "cmp         ebx,3")
    a.jcc_near("jb", "logo_done")                               # a palette: leave it
    a.raw("55", "push        ebp")
    a.raw("57", "push        edi")                              # the row, to look on
    a.raw("56", "push        esi")
    a.raw("83 EC 14", "sub         esp,14h")                    # rows left, columns left, to the next row, opacity, width
    a.raw("0F B7 47 1E", "movzx       eax,word ptr [edi+1Eh]")
    a.raw("89 04 24", "mov         dword ptr [esp],eax")
    a.raw("0F B7 47 1C", "movzx       eax,word ptr [edi+1Ch]")
    a.raw("89 44 24 04", "mov         dword ptr [esp+4],eax")
    a.raw("89 44 24 10", "mov         dword ptr [esp+10h],eax")
    a.raw("0F AF C3", "imul        eax,ebx")
    a.raw("8B 56 %02X" % IMAGE_STRIDE, "mov         edx,dword ptr [esi+%s]" % _imm(IMAGE_STRIDE))
    a.raw("2B D0", "sub         edx,eax")
    a.raw("89 54 24 08", "mov         dword ptr [esp+8],edx")
    a.raw("8B 4F 18", "mov         ecx,dword ptr [edi+18h]")    # the word's pixels, from logo_pixels
    # the word's first pixel: pixels + y * stride + x * bytes per pixel
    a.raw("8B 47 14", "mov         eax,dword ptr [edi+14h]")
    a.raw("0F AF 46 %02X" % IMAGE_STRIDE, "imul        eax,dword ptr [esi+%s]" % _imm(IMAGE_STRIDE))
    a.raw("8B 57 10", "mov         edx,dword ptr [edi+10h]")
    a.raw("0F AF D3", "imul        edx,ebx")
    a.raw("03 C2", "add         eax,edx")
    a.raw("03 46 %02X" % IMAGE_PIXELS, "add         eax,dword ptr [esi+%s]" % _imm(IMAGE_PIXELS))
    a.raw("8B F8", "mov         edi,eax")
    t_lea(a, "esi", "logo_pixels")
    a.raw("03 F1", "add         esi,ecx")
    t_lea(a, "eax", "logo_colours")
    a.raw("8B E8", "mov         ebp,eax")
    a.label("logo_pixel")
    a.raw("0F B6 06", "movzx       eax,byte ptr [esi]")
    a.raw("46", "inc         esi")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("83 E2 0F", "and         edx,0Fh")
    a.raw("8D 54 95 00", "lea         edx,[ebp+edx*4]")             # the colour R G B FF
    a.raw("C1 E8 04", "shr         eax,4")
    a.jcc_short("je", "logo_pixel_done")
    a.raw("6B C0 11", "imul        eax,eax,11h")                # opacity 0..FFh
    a.raw("83 FB 04", "cmp         ebx,4")
    a.jcc_short("jne", "logo_blend")
    a.raw("80 7F 03 00", "cmp         byte ptr [edi+3],0")
    a.jcc_short("jne", "logo_blend")
    # nothing there yet: the plain colour with the word's opacity, so no dark rim
    a.raw("C1 E0 18", "shl         eax,18h")
    a.raw("8B 0A", "mov         ecx,dword ptr [edx]")
    a.raw("81 E1 FF FF FF 00", "and         ecx,0FFFFFFh")
    a.raw("0B C1", "or          eax,ecx")
    a.raw("89 07", "mov         dword ptr [edi],eax")
    a.jmp_short("logo_pixel_done")
    a.label("logo_blend")                       # each channel += (colour - channel) * opacity / 256
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E9 07", "shr         ecx,7")
    a.raw("03 C1", "add         eax,ecx")                       # 0..100h
    a.raw("89 44 24 0C", "mov         dword ptr [esp+0Ch],eax")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("logo_channel")
    a.raw("0F B6 04 0A", "movzx       eax,byte ptr [edx+ecx]")
    a.raw("52", "push        edx")
    a.raw("0F B6 14 0F", "movzx       edx,byte ptr [edi+ecx]")
    a.raw("2B C2", "sub         eax,edx")
    a.raw("0F AF 44 24 10", "imul        eax,dword ptr [esp+10h]")
    a.raw("C1 F8 08", "sar         eax,8")
    a.raw("00 04 0F", "add         byte ptr [edi+ecx],al")
    a.raw("5A", "pop         edx")
    a.raw("41", "inc         ecx")
    a.raw("3B CB", "cmp         ecx,ebx")
    a.jcc_short("jb", "logo_channel")
    a.label("logo_pixel_done")
    a.raw("03 FB", "add         edi,ebx")
    a.raw("FF 4C 24 04", "dec         dword ptr [esp+4]")
    a.jcc_short("jne", "logo_pixel")
    a.raw("8B 44 24 10", "mov         eax,dword ptr [esp+10h]")
    a.raw("89 44 24 04", "mov         dword ptr [esp+4],eax")
    a.raw("03 7C 24 08", "add         edi,dword ptr [esp+8]")
    a.raw("FF 0C 24", "dec         dword ptr [esp]")
    a.jcc_short("jne", "logo_pixel")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("5E", "pop         esi")
    a.raw("5F", "pop         edi")
    a.raw("5D", "pop         ebp")
    a.raw("8B 54 24 24", "mov         edx,dword ptr [esp+24h]")     # the name
    a.jmp("logo_step")
    a.label("logo_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # esi = an image of 32 bits per pixel -> eax = a new one with it LOGO_COPIES times, one below the
    # other (the old one is gone), or 0 (no memory, other depth: the old one stays). Keeps ebx, ebp, edi.
    a.label("logo_copies")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("83 7E %02X 20" % IMAGE_DEPTH, "cmp         dword ptr [esi+%s],20h" % _imm(IMAGE_DEPTH))
    a.jcc_short("jne", "logo_double_ret")
    a.raw("6A 20", "push        20h")
    a.raw("8B 46 %02X" % IMAGE_HEIGHT, "mov         eax,dword ptr [esi+%s]" % _imm(IMAGE_HEIGHT))
    a.raw("C1 E0 02", "shl         eax,2")
    a.raw("50", "push        eax")
    a.raw("FF 76 %02X" % IMAGE_WIDTH, "push        dword ptr [esi+%s]" % _imm(IMAGE_WIDTH))
    a.call(IMAGE_CREATE)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "logo_double_ret")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("53", "push        ebx")
    a.call(IMAGE_ALLOC)
    a.raw("59", "pop         ecx")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "logo_double_fail")
    a.raw("8B 46 %02X" % IMAGE_STRIDE, "mov         eax,dword ptr [esi+%s]" % _imm(IMAGE_STRIDE))
    a.raw("3B 43 %02X" % IMAGE_STRIDE, "cmp         eax,dword ptr [ebx+%s]" % _imm(IMAGE_STRIDE))
    a.jcc_short("jne", "logo_double_fail")
    a.raw("0F AF 46 %02X" % IMAGE_HEIGHT, "imul        eax,dword ptr [esi+%s]" % _imm(IMAGE_HEIGHT))
    a.raw("C1 E8 02", "shr         eax,2")                      # dwords of the old image
    a.raw("8B 7B %02X" % IMAGE_PIXELS, "mov         edi,dword ptr [ebx+%s]" % _imm(IMAGE_PIXELS))
    a.raw("56", "push        esi")
    a.raw("8B 76 %02X" % IMAGE_PIXELS, "mov         esi,dword ptr [esi+%s]" % _imm(IMAGE_PIXELS))
    a.raw("6A %02X" % LOGO_COPIES, "push        %s" % _imm(LOGO_COPIES))
    a.raw("5A", "pop         edx")
    a.label("logo_copy")
    a.raw("56", "push        esi")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("F3 A5", "rep movs    dword ptr es:[edi],dword ptr [esi]")
    a.raw("5E", "pop         esi")
    a.raw("4A", "dec         edx")
    a.jcc_short("jne", "logo_copy")
    a.raw("5E", "pop         esi")
    a.raw("56", "push        esi")
    a.call(IMAGE_DESTROY)                                       # the old image is still pushed
    a.raw("5E", "pop         esi")
    a.raw("8B C3", "mov         eax,ebx")
    a.jmp_short("logo_double_pop")
    a.label("logo_double_fail")
    a.raw("53", "push        ebx")
    a.call(IMAGE_DESTROY)
    a.raw("59", "pop         ecx")
    a.raw("33 C0", "xor         eax,eax")
    a.label("logo_double_pop")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.label("logo_double_ret")
    a.raw("C3", "ret")

    # thiscall (x, y, w, h): the part of the logo picture with EXP (the small logo of the menu pages)
    # and with EXPERIMENTS (the main menu), copies 1 and 2 of LOGO_COPIES
    quarter, half = struct.unpack("<I", struct.pack("<f", 1 / LOGO_COPIES))[0], struct.unpack("<I", struct.pack("<f", 2 / LOGO_COPIES))[0]
    a.label("logo_uv_small")
    a.raw("8B 86 " + _le(MENU_PAGE_NO), "mov         eax,dword ptr [esi+%08Xh]" % MENU_PAGE_NO)
    for page in LOGO_PLAIN_PAGES:
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_short("je", "logo_uv_plain")
    a.raw("B8 " + _le(quarter), "mov         eax,%s" % _imm(quarter))
    a.jmp_short("logo_uv_set")
    a.label("logo_uv_plain")                    # copy 0, the logo without a word
    a.raw("33 C0", "xor         eax,eax")
    a.jmp_short("logo_uv_set")
    a.label("logo_uv")
    a.raw("B8 " + _le(half), "mov         eax,%s" % _imm(half))
    a.label("logo_uv_set")
    a.raw("89 44 24 08", "mov         dword ptr [esp+8],eax")
    a.raw("C7 44 24 10 " + _le(quarter), "mov         dword ptr [esp+10h],%s" % _imm(quarter))
    a.jmp(RECT_SET)


def emit_logo_data(a):
    """The pictures with a logo, the word's colours and its pixels."""
    offset, at = 0, {}
    for word in ("LOGO", "LOGO_EXP"):
        at[word] = offset
        offset += len(getattr(logo_word, word + "_PIXELS"))
    a.label("logo_tab")                         # rows of 20h: name, height, x, y, word's pixels, its width and height
    for name, height, x, y, word in LOGO_PICTURES:
        wx, wy, ww, wh = (getattr(logo_word, word + k) for k in ("_X", "_Y", "_W", "_H"))
        a.data(name + b"\0" * (12 - len(name)) + b"".join(v.to_bytes(4, "little") for v in (height, x + wx, y + wy, at[word]))
               + ww.to_bytes(2, "little") + wh.to_bytes(2, "little"),
               "picture %s..: height %d, %s at %d, %d" % (name.decode(), height, word, x + wx, y + wy))
    a.data(b"\0" * 4, "end of the pictures")
    a.label("logo_colours")
    a.data(b"".join(bytes([round(r + (y - r) * i / 15) for r, y in zip(logo_word.LOGO_RED, logo_word.LOGO_YELLOW)] + [255])
                    for i in range(16)), "R G B FF from the outline's red to yellow")
    a.label("logo_pixels")
    a.data(logo_word.LOGO_PIXELS, "EXPERIMENTS, %d x %d" % (logo_word.LOGO_W, logo_word.LOGO_H))
    a.data(logo_word.LOGO_EXP_PIXELS, "EXP, %d x %d" % (logo_word.LOGO_EXP_W, logo_word.LOGO_EXP_H))
