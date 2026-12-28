"""The letters with accents that the game's fonts lack (1.14, #45): á, ì, ñ's capital, ¿ and so on, for the languages in lang/.

A font is a picture with all its glyphs in a row and a list of their characters. font_scan, in place of the game's search for the
glyphs, makes that picture wider: it puts each letter of font_letters.py together out of the glyphs that are there (a letter and the accent of another
one) and searches again. So the letters come from the player's own game, and no other file is needed. The glyphs of the game
stay as they are and come first; behind the letters with accents come the kana (kana_glyphs.py, kana_draw) and
the star of the medals (star_glyph.py, "*" in a text of any language), in the font's own colours. The space between two words, the mean width of all glyphs, stays the game's too (font_pack), so German and
English look as before. A font that is not one of the four the patch knows (FONT_GLYPHS, FONT_HEIGHT, its last character) stays as it is.
"""
from ..consts import *
from ..font_letters import LETTERS_HEADING, LETTERS_TEXT
from ..kana import BYTES, GLYPHS, KANA_CODES, MARKS, SINGLE, VOICED
from ..kana_glyphs import KANA_GLYPHS
from ..star_glyph import STAR_GLYPH
from .challenge_levels import near
from .common import *
from .ops import at

TURNED = 0xFF                       # as the first row of a part: the whole glyph, turned by 180 degrees
# The frame of font_scan, from esp on
F_ENTRY, F_IMAGE, F_X, F_PART, F_PARTS, F_FROM, F_ROW, F_END, F_WIDTH, F_STEP, F_TO, F_INT, F_DY, F_STRIDE = range(0, 0x38, 4)
F_STRING, F_CHARS, F_SIZE = 0x40, 0x60, 0x1C0
KANA_N = len(GLYPHS)
DRAWN = (*KANA_GLYPHS.values(), STAR_GLYPH)          # what kana_draw draws
DRAWN_N = len(DRAWN)
assert FONT_GLYPHS + max(len(LETTERS_TEXT), len(LETTERS_HEADING)) + DRAWN_N < F_SIZE - F_CHARS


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
         f"cmp [ebx+{IMAGE_DEPTH}],0x20; jne font_scan_out; cmp [ebx+{IMAGE_HEIGHT}],{FONT_HEIGHT}; jne font_scan_out; lea ecx,[esi+{FONT_CHARSET}]; call {STR_CSTR:#x}; mov edi,eax; xor ecx,ecx",
         f"font_scan_chars:; mov al,byte [edi+ecx]; mov byte [esp+ecx+{F_CHARS}],al; test al,al; je font_scan_counted; inc ecx; cmp ecx,{FONT_GLYPHS}; jbe font_scan_chars; jmp font_scan_out",
         f"font_scan_counted:; cmp ecx,{FONT_GLYPHS}; jne font_scan_out; mov eax,[esi+{FONT_RECTS + 4}]; sub eax,[esi+{FONT_RECTS}]; cmp eax,{glyphs}; jne font_scan_out",
         f"lea edx,[ebp+{m('font_text')}]; mov al,byte [esp+{F_CHARS + FONT_GLYPHS - 1}]; cmp al,{FONT_LAST_TEXT}; je font_scan_known",
         f"lea edx,[ebp+{m('font_heading')}]; cmp al,{FONT_LAST_HEADING}; jne font_scan_out", f"font_scan_known:; mov [esp+{F_ENTRY}],edx",
         # the new characters behind the font's own, ecx = the new picture's width
         f"lea edi,[esp+{F_CHARS + FONT_GLYPHS}]; mov ecx,[ebx+{IMAGE_WIDTH}]; add ecx,{FONT_GAP}",
         f"font_scan_width:; mov al,byte [edx]; mov byte [edi],al; test al,al; je font_scan_new; movzx eax,byte [edx+1]; lea ecx,[ecx+eax+{FONT_GAP}]; add edx,12; inc edi; jmp font_scan_width",
         f"font_scan_new:; mov edx,ecx; mov ecx,{KANA_N}; mov al,{FONT_KANA}; rep stosb; mov byte [edi],{ord(FONT_STAR)}; mov byte [edi+1],0; lea ecx,[edx+{sum(w + FONT_GAP for w, _, _, _ in DRAWN)}]",
         f"push 0x20; push [ebx+{IMAGE_HEIGHT}]; push ecx; call {IMAGE_CREATE:#x}; add esp,12; test eax,eax; je font_scan_out",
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
         f"font_scan_again:; call kana_draw; mov eax,[esi+{FONT_RECTS}]; mov [esi+{FONT_RECTS + 4}],eax; push [esp+{F_IMAGE}]; mov ecx,esi; call {FONT_SCAN:#x}",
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
         f"cmp ecx,{glyphs + (len(LETTERS_TEXT) + DRAWN_N) * FONT_GLYPH_SIZE}; je font_pack_space; cmp ecx,{glyphs + (len(LETTERS_HEADING) + DRAWN_N) * FONT_GLYPH_SIZE}; jne font_pack_out",
         f"font_pack_space:; fldz; mov ecx,{FONT_GLYPHS}",
         f"font_pack_glyph:; fadd [eax+12]; fadd [{FONT_ONE:#x}]; add eax,{FONT_GLYPH_SIZE}; dec ecx; jne font_pack_glyph",
         f"push {FONT_GLYPHS}; fidiv [esp]; pop ecx; fmul [{FONT_SPACE_SCALE:#x}]; fstp [esi+{FONT_SPACE}]", "font_pack_out:; ret 4")


def emit_kana(a):
    """The kana in the game's fonts (kana.py): drawn into a font's picture when it is loaded, found when a Japanese text is drawn."""
    m = lambda name: at(a, name)
    # font_scan's frame (4 higher here), esi = the font, ebx = its old picture: draws the kana and the star behind the letters. Keeps every register.
    column, wide, left, run, count, size = 0x34, 0x38, 0x3C, 0x40, 0x44, 0x48        # behind the 13 colours
    f = lambda field: "[esp+%d]" % (field + size + 0x20 + 4)
    line, light, dark = (4 * x for x in FONT_H_COLUMNS)
    near(a, f"kana_draw:; pushad; sub esp,{size}; mov eax,[esi+{FONT_RECTS}]; fld [eax+{FONT_H * FONT_GLYPH_SIZE + 4}]; fistp [esp+{column}]",
         f"mov edi,[ebx+{IMAGE_STRIDE}]; imul edi,edi,{FONT_H_ROW}; add edi,[ebx+{IMAGE_PIXELS}]; mov ecx,[esp+{column}]; lea edi,[edi+ecx*4]",       # the H
         "mov [esp],0; mov ecx,1",
         f"kana_line:; mov eax,ecx; shl eax,6; dec eax; shl eax,24; mov edx,[edi+{line}]; and edx,0xFFFFFF; or eax,edx; mov [esp+ecx*4],eax; inc ecx; cmp ecx,4; jbe kana_line",
         f"kana_mix:; lea edx,[edi+{light}]; cmp ecx,9; jb kana_mix_from; lea edx,[edi+{dark}]", "kana_mix_from:; mov byte [esp+ecx*4+3],0xFF; mov esi,2",
         f"kana_mix_colour:; lea ebx,[ecx-5]; and ebx,3; inc ebx; movzx eax,byte [edx+esi]; imul eax,ebx; neg ebx; add ebx,4; push edx; movzx edx,byte [edi+esi+{line}]; imul edx,ebx; add eax,edx; pop edx; shr eax,2",
         "lea ebx,[esp+ecx*4]; mov byte [ebx+esi],al; dec esi; jns kana_mix_colour; inc ecx; cmp ecx,13; jb kana_mix",
         f"mov [esp+{count}],{DRAWN_N}; mov edx,{f(F_X)}; mov edi,{f(F_IMAGE)}; lea esi,[ebp+{m('kana_glyphs')}]",
         f"kana_glyph:; movzx ecx,byte [esi]; mov [esp+{wide}],ecx; movzx eax,byte [esi+2]; imul eax,ecx; mov [esp+{left}],eax",
         f"movzx ebx,byte [esi+1]; imul ebx,[edi+{IMAGE_STRIDE}]; lea ebx,[ebx+edx*4]; add ebx,[edi+{IMAGE_PIXELS}]; add esi,3",
         # the first row holds the glyph together: the search takes three empty columns for its end (い)
         "kana_top:; dec ecx; mov [ebx+ecx*4],0x01000000; jne kana_top",
         f"kana_run:; movzx eax,byte [esi]; inc esi; mov ebp,eax; shr ebp,4; mov [esp+{run}],ebp; and eax,15; mov eax,[esp+eax*4]",
         "kana_pixel:; test eax,eax; je kana_pixel_next; mov [ebx+ecx*4],eax",
         f"kana_pixel_next:; inc ecx; cmp ecx,[esp+{wide}]; jb kana_pixel_row; xor ecx,ecx; add ebx,[edi+{IMAGE_STRIDE}]",
         f"kana_pixel_row:; dec [esp+{left}]; dec [esp+{run}]; jns kana_pixel; cmp [esp+{left}],0; jne kana_run",
         f"add edx,[esp+{wide}]; add edx,{FONT_GAP}; dec [esp+{count}]; jne kana_glyph; add esp,{size}; popad; ret")

    # In place of string::find (thiscall: a font's list of characters; the character, 0), edi = the character's place in the text -> eax = its glyph, -1: none.
    a.label("font_find")
    near(a, "push ebp; push ebx; call tune_base", f"cmp [ebp+{m('km_lang')}],{LANG_JA}; jne font_find_own; movzx eax,byte [esp+12]; sub eax,{BYTES[0]}; jb font_find_own",
         f"mov edx,[ecx+0x14]; sub edx,{FONT_GLYPHS + DRAWN_N}; jb font_find_own", f"add edx,{FONT_GLYPHS}",       # (its length; edx = the first kana)
         f"cmp eax,{len(MARKS)}; jb font_find_mark; movzx ebx,byte [edi+1]; sub ebx,{BYTES[0]}; cmp ebx,{len(MARKS)}; jae font_find_plain",
         f"lea ebx,[ebx+eax*2]; movzx ebx,byte [ebp+ebx+{m('kana_voiced')}]; cmp ebx,0xFF; je font_find_plain; mov eax,ebx; jmp font_find_kana",
         f"font_find_plain:; movzx eax,byte [ebp+eax+{m('kana_single')}]; cmp eax,0xFF; je font_find_own",
         "font_find_kana:; add eax,edx; pop ebx; pop ebp; ret 8", "font_find_mark:; or eax,-1; pop ebx; pop ebp; ret 8", f"font_find_own:; pop ebx; pop ebp; jmp {FONT_FIND:#x}")
    # In place of the width of a character (thiscall font, char): a mark takes back the space that the game adds to each character.
    near(a, f"font_width:; push ebp; call tune_base; cmp [ebp+{m('km_lang')}],{LANG_JA}; pop ebp; jne font_width_own; movzx eax,byte [esp+4]; sub eax,{BYTES[0]}; cmp eax,{len(MARKS)}; jae font_width_own",
         f"fld [ecx+{FONT_SPACING}]; fchs; ret 4", f"font_width_own:; jmp {FONT_WIDTH:#x}")


def kana_tables():
    """For a byte from 80h on (kana.py): the glyph of the kana (FFh: none), and with each mark behind it."""
    single, voiced = bytearray([0xFF] * (0x100 - BYTES[0])), bytearray([0xFF] * 2 * (0x100 - BYTES[0]))
    for c in SINGLE:
        single[KANA_CODES[c] - BYTES[0]] = GLYPHS.index(c)
    for c, (plain, mark) in VOICED.items():
        voiced[2 * (KANA_CODES[plain] - BYTES[0]) + MARKS.index(mark)] = GLYPHS.index(c)
    return bytes(single), bytes(voiced)


def emit_font_data(a):
    for label, letters, what in (("font_text", LETTERS_TEXT, "menu's font"), ("font_heading", LETTERS_HEADING, "font of the headings")):
        a.label(label)
        a.data(letter_table(letters), "the new letters of the %s: character, width, two parts (character, dx, dy, first row, last row)" % what)
    a.label("kana_glyphs")
    for c in GLYPHS:
        w, y, h, runs = KANA_GLYPHS[c]
        a.data(bytes([w, y, h]) + runs, "kana U+%04X: width, first row, rows, runs (length - 1, the number of the pixels: sandbox/tools/kana_font.py)" % ord(c))
    w, y, h, runs = STAR_GLYPH
    a.data(bytes([w, y, h]) + runs, "the star, the same way (sandbox/tools/star_font.py)")
    for label, data, what in zip(("kana_single", "kana_voiced"), kana_tables(), ("the glyph of a kana", "... with a mark behind it, two each")):
        a.label(label)
        a.data(data, "Japanese texts, a byte per character from %02Xh on: %s" % (BYTES[0], what))
