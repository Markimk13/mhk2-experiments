"""The word EXPERIMENTS under the 2 of the logo: blended into the pictures when the game reads them."""
from ..asm import _imm, _le
from ..consts import *
from ..logo_word import LOGO_H, LOGO_PIXELS, LOGO_RED, LOGO_W, LOGO_YELLOW
from .common import *


def emit_logo(a):
    """logo_read, in place of the image reader that the texture reader calls (LOGO_READ_CALL): reads
    the image, and when LOGO_PICTURES has its name and height, blends the word into its pixels."""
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
    a.raw("83 C7 18", "add         edi,18h")
    a.jmp_short("logo_next")
    a.label("logo_found")
    a.raw("8B 5E %02X" % IMAGE_DEPTH, "mov         ebx,dword ptr [esi+%s]" % _imm(IMAGE_DEPTH))
    a.raw("C1 EB 03", "shr         ebx,3")                      # bytes per pixel
    a.raw("83 FB 03", "cmp         ebx,3")
    a.jcc_near("jb", "logo_done")                               # a palette: leave it
    # the word's first pixel: pixels + y * stride + x * bytes per pixel
    a.raw("8B 47 14", "mov         eax,dword ptr [edi+14h]")
    a.raw("0F AF 46 %02X" % IMAGE_STRIDE, "imul        eax,dword ptr [esi+%s]" % _imm(IMAGE_STRIDE))
    a.raw("8B 57 10", "mov         edx,dword ptr [edi+10h]")
    a.raw("0F AF D3", "imul        edx,ebx")
    a.raw("03 C2", "add         eax,edx")
    a.raw("03 46 %02X" % IMAGE_PIXELS, "add         eax,dword ptr [esi+%s]" % _imm(IMAGE_PIXELS))
    a.raw("8B F8", "mov         edi,eax")
    a.raw("83 EC 10", "sub         esp,10h")                    # rows left, columns left, to the next row, opacity
    a.raw("C7 04 24 " + _le(LOGO_H), "mov         dword ptr [esp],%s" % _imm(LOGO_H))
    a.raw("C7 44 24 04 " + _le(LOGO_W), "mov         dword ptr [esp+4],%s" % _imm(LOGO_W))
    a.raw("69 C3 " + _le(LOGO_W), "imul        eax,ebx,%s" % _imm(LOGO_W))
    a.raw("8B 56 %02X" % IMAGE_STRIDE, "mov         edx,dword ptr [esi+%s]" % _imm(IMAGE_STRIDE))
    a.raw("2B D0", "sub         edx,eax")
    a.raw("89 54 24 08", "mov         dword ptr [esp+8],edx")
    t_lea(a, "esi", "logo_pixels")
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
    a.raw("C7 44 24 04 " + _le(LOGO_W), "mov         dword ptr [esp+4],%s" % _imm(LOGO_W))
    a.raw("03 7C 24 08", "add         edi,dword ptr [esp+8]")
    a.raw("FF 0C 24", "dec         dword ptr [esp]")
    a.jcc_short("jne", "logo_pixel")
    a.raw("83 C4 10", "add         esp,10h")
    a.label("logo_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_logo_data(a):
    """The pictures with a logo, the word's colours and its pixels."""
    a.label("logo_tab")
    for name, height, x, y in LOGO_PICTURES:
        a.data(name + b"\0" * (12 - len(name)) + b"".join(v.to_bytes(4, "little") for v in (height, x + LOGO_X, y + LOGO_Y)),
               "picture %s..: height %d, the word at %d, %d" % (name.decode(), height, x + LOGO_X, y + LOGO_Y))
    a.data(b"\0" * 4, "end of the pictures")
    a.label("logo_colours")
    a.data(b"".join(bytes([round(r + (y - r) * i / 15) for r, y in zip(LOGO_RED, LOGO_YELLOW)] + [255])
                    for i in range(16)), "R G B FF from the outline's red to yellow")
    a.label("logo_pixels")
    a.data(LOGO_PIXELS, "EXPERIMENTS, %d x %d" % (LOGO_W, LOGO_H))
