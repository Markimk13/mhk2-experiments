"""The variant of a track in a championship (2.0): reversed, mirrored, flatter or steeper, or a track file of data\\tracks.

The work is done by the C code of track_mod.py (sandbox/tools/track_mod.c): it changes each file of the track in memory while the game opens
it. Here are its ties to the game: which variant a track has (track_value), the hook at the places that open files (track_file), the
road driven the other way or seen in the mirror (track_turn), the rows of the page and their names.
"""
from ..consts import *
from .common import *
from .ops import ins


def emit_track_variants(a):
    # Do variants count now? "above or equal" in a championship, alone or of two, once the tab is open and with the marker. eax = GameParameters.
    ins(a, "track_var_on:", f"mov eax,ds:[0x{GP_POINTER:08X}]; test eax,eax; je track_var_on_no; cmp [eax+28],1; je track_var_on_mode; cmp [eax+28],3; jne track_var_on_no",
        f"track_var_on_mode:; cmp [eax+{TRACK_VAR_MARK}],{TRACK_VAR_MAGIC}; jne track_var_on_no; push {TOUR_CHARS}; call tour_open; ret; track_var_on_no:; stc; ret")

    # cdecl track_value(level 1..8) -> the variant of this track in this race, 0 the original (model.track_variant). Called by the C code.
    ins(a, "track_value:; call track_var_on; jb track_value_none; mov ecx,[esp+4]; dec ecx; cmp ecx,7; ja track_value_none",
        f"mov eax,[eax+ecx*4+{TRACK_VAR_VALUES}]; ret; track_value_none:; xor eax,eax; ret")
    ins(a, f"track_level:; mov eax,ds:[0x{LEVEL_NUMBER:08X}]; ret")

    # Has the track of this race a variant? eax = its value, 0: no. Keeps the others. Reads no file, for every frame (geo_watch).
    ins(a, f"track_varied:; push ecx; push edx; push ds:[0x{LEVEL_NUMBER:08X}]; call track_value; pop edx; pop edx; pop ecx; ret")

    # Variant of the track of this race: eax = track_flags (bit 0 reversed, 1 mirrored, 2 any; the file's gravity << 8). Keeps the others.
    ins(a, f"track_var_now:; push ecx; push edx; push ds:[0x{LEVEL_NUMBER:08X}]; call track_flags; pop edx; pop edx; pop ecx; ret")

    # In place of the calls of FileManager::Open (ecx = it; name, mode, flag; the callee takes them): the file may come back changed.
    ins(a, "track_file:; push [esp+12]; push [esp+12]; push [esp+12]")
    a.call(FILE_OPEN)
    ins(a, "push eax; push [esp+8]; call track_open; add esp,8; ret 0x0C")

    # TrackPath::Load, in place of the call that pairs the points of both edges (esi = ecx = it; the pairs: vectors at +68h left, +78h right,
    # points of 12 bytes). The game pairs them in its own direction: walked backwards, it takes the wrong leg of Bergwerk's hairpin. Then the
    # finished pairs: the other way round, the edges change places and run backwards from the same first point; in the mirror they only
    # change places.
    ins(a, "track_turn:")
    a.call(PATH_PAIR)
    ins(a, "push ebx; call track_var_now; mov ebx,eax; test bl,1; je track_turn_way")
    for edge in (0x6C, 0x7C):
        ins(a, f"mov eax,[esi+{edge}]; mov edx,[esi+{edge + 4}]; call track_back")
    ins(a, "track_turn_way:; mov eax,ebx; shr eax,1; xor eax,ebx; test al,1; je track_turn_done")
    for k in (0x6C, 0x70, 0x74):
        ins(a, f"mov eax,[esi+{k}]; mov ecx,[esi+{k + 16}]; mov [esi+{k}],ecx; mov [esi+{k + 16}],eax")
    ins(a, "track_turn_done:; pop ebx; ret")
    # The points eax..edx (end) but the first in the opposite order. Changes eax, ecx, edx.
    ins(a, "track_back:; test eax,eax; je track_back_done; push edi; track_back_next:; add eax,12; sub edx,12; cmp eax,edx; jae track_back_out")
    for k in (0, 4, 8):
        ins(a, f"mov ecx,[eax+{k}]; mov edi,[edx+{k}]; mov [eax+{k}],edi; mov [edx+{k}],ecx")
    ins(a, "jmp track_back_next; track_back_out:; pop edi; track_back_done:; ret")
