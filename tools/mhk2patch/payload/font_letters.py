"""The letters with accents that the game's fonts lack (1.14, #45): á, ì, ñ's capital, ¿ and so on, for the languages in lang/.

A font is a picture with all its glyphs in a row and a list of their characters. font_scan, in place of the game's search for the
glyphs, makes that picture wider: it puts each letter of font_letters.py together out of the glyphs that are there (a letter and the accent of another
one) and searches again. So the letters come from the player's own game, and no other file is needed. The glyphs of the game
stay as they are and come first; the space between two words, the mean width of all glyphs, stays the game's too (font_pack), so German and
English look as before. A font that is not one of the four the patch knows (FONT_GLYPHS, its last character) stays as it is.
"""
from ..consts import *
from ..font_letters import LETTERS_HEADING, LETTERS_TEXT
from .challenge_levels import near
from .common import *
from .ops import at

TURNED = 0xFF                       # as the first row of a part: the whole glyph, turned by 180 degrees
# The frame of font_scan, from esp on
F_ENTRY, F_IMAGE, F_X, F_PART, F_PARTS, F_FROM, F_ROW, F_END, F_WIDTH, F_STEP, F_TO, F_INT, F_DY, F_STRIDE = range(0, 0x38, 4)
F_STRING, F_CHARS, F_SIZE = 0x40, 0x60, 0x160
assert FONT_GLYPHS + max(len(LETTERS_TEXT), len(LETTERS_HEADING)) < F_SIZE - F_CHARS


def letter_table(letters):
    """A record per letter: character, width, two parts of (character, dx, dy, first row, row behind the last); a 0 at the end."""
    out = b""
    for char, (width, parts) in letters.items():
        out += char.encode("cp1252") + bytes([width])
        for source, dx, dy, y0, y1 in parts:
            out += source.encode("cp1252") + bytes([dx & 255, dy & 255, TURNED if y0 == "turned" else y0, y1])
        out += bytes(5 * (2 - len(parts)))
    return out + b"\0"


def emit_font_letters(a):
    m = lambda name: at(a, name)
    glyphs = FONT_GLYPHS * FONT_GLYPH_SIZE
    # In place of the search for the glyphs in the loader of a font (thiscall font, RwImage*): esi = the font, ebx = its picture; ebx = the new picture.
    near(a, f"font_scan:; push ebx; mov ecx,esi; call {FONT_SCAN:#x}; pushad; call tune_base; sub esp,{F_SIZE}",
         f"cmp [ebx+{IMAGE_DEPTH}],0x20; jne font_scan_out; lea ecx,[esi+{FONT_CHARSET}]; call {STR_CSTR:#x}; mov edi,eax; xor ecx,ecx",
         f"font_scan_chars:; mov al,byte [edi+ecx]; mov byte [esp+ecx+{F_CHARS}],al; test al,al; je font_scan_counted; inc ecx; cmp ecx,{FONT_GLYPHS}; jbe font_scan_chars; jmp font_scan_out",
         f"font_scan_counted:; cmp ecx,{FONT_GLYPHS}; jne font_scan_out; mov eax,[esi+{FONT_RECTS + 4}]; sub eax,[esi+{FONT_RECTS}]; cmp eax,{glyphs}; jne font_scan_out",
         f"lea edx,[ebp+{m('font_text')}]; mov al,byte [esp+{F_CHARS + FONT_GLYPHS - 1}]; cmp al,{FONT_LAST_TEXT}; je font_scan_known",
         f"lea edx,[ebp+{m('font_heading')}]; cmp al,{FONT_LAST_HEADING}; jne font_scan_out", f"font_scan_known:; mov [esp+{F_ENTRY}],edx",
         # the new characters behind the font's own, ecx = the new picture's width
         f"lea edi,[esp+{F_CHARS + FONT_GLYPHS}]; mov ecx,[ebx+{IMAGE_WIDTH}]; add ecx,{FONT_GAP}",
         f"font_scan_width:; mov al,byte [edx]; mov byte [edi],al; test al,al; je font_scan_new; movzx eax,byte [edx+1]; lea ecx,[ecx+eax+{FONT_GAP}]; add edx,12; inc edi; jmp font_scan_width",
         f"font_scan_new:; push 0x20; push [ebx+{IMAGE_HEIGHT}]; push ecx; call {IMAGE_CREATE:#x}; add esp,12; test eax,eax; je font_scan_out",
         f"mov edi,eax; push eax; call {IMAGE_ALLOC:#x}; pop ecx; test eax,eax; je font_scan_drop; mov [esp+{F_IMAGE}],edi",
         f"push edi; mov ecx,[edi+{IMAGE_STRIDE}]; imul ecx,[edi+{IMAGE_HEIGHT}]; shr ecx,2; mov edi,[edi+{IMAGE_PIXELS}]; xor eax,eax; rep stosd; pop edi",
         # the old picture at its left
         f"push esi; mov edx,[ebx+{IMAGE_HEIGHT}]; mov eax,[edi+{IMAGE_PIXELS}]; mov esi,[ebx+{IMAGE_PIXELS}]",
         f"font_scan_row:; push esi; push edi; mov edi,eax; mov ecx,[ebx+{IMAGE_WIDTH}]; rep movsd; pop edi; pop esi; add esi,[ebx+{IMAGE_STRIDE}]; add eax,[edi+{IMAGE_STRIDE}]; dec edx; jne font_scan_row",
         f"pop esi; mov eax,[ebx+{IMAGE_WIDTH}]; add eax,{FONT_GAP}; mov [esp+{F_X}],eax",
         f"font_scan_letter:; mov edx,[esp+{F_ENTRY}]; cmp byte [edx],0; je font_scan_again; lea eax,[edx+2]; mov [esp+{F_PART}],eax; mov [esp+{F_PARTS}],2",
         "font_scan_part:; call font_part",
         f"add [esp+{F_PART}],5; dec [esp+{F_PARTS}]; jne font_scan_part",
         f"mov edx,[esp+{F_ENTRY}]; movzx eax,byte [edx+1]; add eax,{FONT_GAP}; add [esp+{F_X}],eax; add edx,12; mov [esp+{F_ENTRY}],edx; jmp font_scan_letter",
         # the search in the new picture: it must find each of them
         f"font_scan_again:; mov eax,[esi+{FONT_RECTS}]; mov [esi+{FONT_RECTS + 4}],eax; push [esp+{F_IMAGE}]; mov ecx,esi; call {FONT_SCAN:#x}",
         f"mov eax,[esi+{FONT_RECTS + 4}]; sub eax,[esi+{FONT_RECTS}]; lea edx,[esp+{F_CHARS}]",
         f"font_scan_count:; cmp byte [edx],0; je font_scan_found; sub eax,{FONT_GLYPH_SIZE}; inc edx; jmp font_scan_count",
         "font_scan_found:; test eax,eax; jne font_scan_back",
         f"lea eax,[esp+{F_CHARS}]; push eax; lea ecx,[esp+{F_STRING + 4}]; call {STR_CTOR:#x}",
         f"lea eax,[esp+{F_STRING}]; push eax; lea ecx,[esi+{FONT_CHARSET}]; call {STR_ASSIGN:#x}; lea ecx,[esp+{F_STRING}]; call {STR_DTOR:#x}",
         f"push ebx; call {IMAGE_DESTROY:#x}; pop ecx; mov eax,[esp+{F_IMAGE}]; mov [esp+{F_SIZE + 0x10}],eax; jmp font_scan_out",     # (pushad's ebx)
         f"font_scan_back:; mov eax,[esi+{FONT_RECTS}]; mov [esi+{FONT_RECTS + 4}],eax; push ebx; mov ecx,esi; call {FONT_SCAN:#x}; mov edi,[esp+{F_IMAGE}]",
         f"font_scan_drop:; push edi; call {IMAGE_DESTROY:#x}; pop ecx", f"font_scan_out:; add esp,{F_SIZE}; popad; ret 4")

    # A part of a new letter: font_scan's frame (4 higher here), esi = the font, ebx = its old picture. Keeps esi, ebx.
    f = lambda field: "[esp+%d]" % (field + 4)
    near(a, f"font_part:; mov edx,{f(F_PART)}; mov al,byte [edx]; test al,al; je font_part_out; lea ecx,{f(F_CHARS)}",
         "font_part_find:; cmp byte [ecx],0; je font_part_out; cmp al,byte [ecx]; je font_part_found; inc ecx; jmp font_part_find",
         f"font_part_found:; lea eax,{f(F_CHARS)}; sub ecx,eax; lea ecx,[ecx+ecx*4]; mov eax,[esi+{FONT_RECTS}]; lea ecx,[eax+ecx*4]",       # * FONT_GLYPH_SIZE
         f"fld [ecx+12]; fistp {f(F_WIDTH)}; inc {f(F_WIDTH)}; fld [ecx+4]; fistp {f(F_INT)}; mov eax,{f(F_INT)}",       # (it has the width - 1) eax = the glyph's column
         f"movzx ecx,byte [edx+4]; mov {f(F_END)},ecx; movsx ecx,byte [edx+2]; mov {f(F_DY)},ecx; movzx ecx,byte [edx+3]; mov edi,[ebx+{IMAGE_STRIDE}]",
         f"cmp ecx,{TURNED}; jne font_part_upright",
         f"add eax,{f(F_WIDTH)}; dec eax; mov ecx,[ebx+{IMAGE_HEIGHT}]; dec ecx; imul ecx,edi; neg edi; mov {f(F_STEP)},-4; mov {f(F_ROW)},0; jmp font_part_from",
         f"font_part_upright:; mov {f(F_ROW)},ecx; imul ecx,edi; mov {f(F_STEP)},4",
         f"font_part_from:; mov {f(F_STRIDE)},edi; lea eax,[ecx+eax*4]; add eax,[ebx+{IMAGE_PIXELS}]; mov {f(F_FROM)},eax",
         f"mov edi,{f(F_IMAGE)}; mov ecx,{f(F_ROW)}; add ecx,{f(F_DY)}; imul ecx,[edi+{IMAGE_STRIDE}]; movsx eax,byte [edx+1]; add eax,{f(F_X)}; lea eax,[ecx+eax*4]; add eax,[edi+{IMAGE_PIXELS}]; mov {f(F_TO)},eax",
         f"font_part_row:; mov eax,{f(F_ROW)}; cmp eax,{f(F_END)}; jge font_part_out; add eax,{f(F_DY)}; js font_part_next; cmp eax,[ebx+{IMAGE_HEIGHT}]; jge font_part_next",
         f"mov edx,{f(F_FROM)}; mov edi,{f(F_TO)}; mov ecx,{f(F_WIDTH)}",
         f"font_part_pixel:; call font_pixel; add edx,{f(F_STEP)}; add edi,4; dec ecx; jne font_part_pixel",
         f"font_part_next:; inc {f(F_ROW)}; mov eax,{f(F_STRIDE)}; add {f(F_FROM)},eax; mov eax,{f(F_IMAGE)}; mov eax,[eax+{IMAGE_STRIDE}]; add {f(F_TO)},eax; jmp font_part_row",
         "font_part_out:; ret")
    # Draws the pixel edx (R G B opacity) over the pixel edi. Keeps every register.
    near(a, "font_pixel:; pushad; movzx ebx,byte [edx+3]; test ebx,ebx; je font_pixel_out; cmp ebx,0xFF; je font_pixel_copy; movzx eax,byte [edi+3]; test eax,eax; jne font_pixel_mix",
         "font_pixel_copy:; mov eax,[edx]; mov [edi],eax; popad; ret",
         "font_pixel_mix:; mov ecx,0xFF; sub ecx,ebx; imul eax,ecx; add eax,127; push edx; xor edx,edx; mov ecx,0xFF; div ecx; pop edx; mov esi,eax",      # what is left of the lower one
         "lea ebp,[esi+ebx]; mov ecx,2",                                                                                       # both: the new opacity
         "font_pixel_colour:; movzx eax,byte [edx+ecx]; imul eax,ebx; push edx; movzx edx,byte [edi+ecx]; imul edx,esi; add eax,edx; mov edx,ebp; shr edx,1; add eax,edx",
         "xor edx,edx; div ebp; pop edx; mov byte [edi+ecx],al; dec ecx; jns font_pixel_colour; mov eax,ebp; mov byte [edi+3],al", "font_pixel_out:; popad; ret")

    # In place of the packing of the glyphs into a texture (thiscall font, RwImage*), which also sets the width of a space: that of the game's own glyphs.
    near(a, f"font_pack:; push [esp+4]; call {FONT_PACK:#x}; mov eax,[esi+{FONT_RECTS}]; mov ecx,[esi+{FONT_RECTS + 4}]; sub ecx,eax",
         f"cmp ecx,{glyphs + len(LETTERS_TEXT) * FONT_GLYPH_SIZE}; je font_pack_space; cmp ecx,{glyphs + len(LETTERS_HEADING) * FONT_GLYPH_SIZE}; jne font_pack_out",
         f"font_pack_space:; fldz; mov ecx,{FONT_GLYPHS}",
         f"font_pack_glyph:; fadd [eax+12]; fadd [{FONT_ONE:#x}]; add eax,{FONT_GLYPH_SIZE}; dec ecx; jne font_pack_glyph",
         f"push {FONT_GLYPHS}; fidiv [esp]; pop ecx; fmul [{FONT_SPACE_SCALE:#x}]; fstp [esi+{FONT_SPACE}]", "font_pack_out:; ret 4")


def emit_font_data(a):
    for label, letters, what in (("font_text", LETTERS_TEXT, "menu's font"), ("font_heading", LETTERS_HEADING, "font of the headings")):
        a.label(label)
        a.data(letter_table(letters), "the new letters of the %s: character, width, two parts (character, dx, dy, first row, last row)" % what)
