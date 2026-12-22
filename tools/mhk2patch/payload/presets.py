"""The tuning class's values: the block in settings.dat, built-in and own presets, their names
and the texts of the values.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import ins


def emit_own_presets(a):
    """The tuning class is chosen (class_selected); its values in settings.dat: defaults, the own
    presets' block and the conversions of older saves (tune_defaults, tune_reset)."""
    # -- tuning class ------------------------------------------------------------
    # Choosing "Tuning" in the class menu opens the tuning page before the character
    # menu (in place of the call that opens the next page; edi = class, [esp+4] = page).
    a.label("class_selected")
    a.raw("83 FF 05", "cmp         edi,5")
    a.jcc_short("jne", "class_selected_go")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_store(a, "km_erw", 0)                       # (not from "Erweitert": "Weiter" goes on to the characters)
    a.raw("5D", "pop         ebp")
    a.raw("C7 44 24 04 " + _le(PAGE_TUNING), "mov         dword ptr [esp+4],%s" % _imm(PAGE_TUNING))
    a.label("class_selected_go")
    a.jmp(PAGE_SET)

    # First the own presets: they exist once their marker is there, a save from before gets
    # eight empty slots. Then the tuning values: once their marker is there, else the defaults.
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_defaults")
    t_mov(a, "eax", GP_POINTER)
    a.raw("81 B8 %s %s" % (_le(OWN_MARK), _le(OWN_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (OWN_MARK, _imm(OWN_MAGIC)))
    a.jcc_short("je", "own_defaults_done")
    a.raw("57", "push        edi")
    a.raw("8D B8 " + _le(OWN_BASE), "lea         edi,[eax+%08Xh]" % OWN_BASE)
    a.raw("33 C0", "xor         eax,eax")
    n = (OWN_FLAG + 4 - OWN_BASE) // 4
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")          # slots, marker, slot shown, flag
    a.raw("5F", "pop         edi")
    t_mov(a, "eax", GP_POINTER)
    a.raw("C7 80 %s %s" % (_le(OWN_MARK), _le(OWN_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (OWN_MARK, _imm(OWN_MAGIC)))
    a.label("own_defaults_done")
    # Up to 1.6 there were seven values, and the dword behind them was the number of the preset
    # copied last (own slots from 14 on). Now the gravity is there: the number moves, the
    # gravity and every filled own slot's gravity (its "filled" word, 1 up to 1.6) become 100 %.
    a.raw("81 B8 %s %s" % (_le(VALUES8_MARK), _le(VALUES8_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (VALUES8_MARK, _imm(VALUES8_MAGIC)))
    a.jcc_short("je", "values8_done")
    a.raw("8B 88 " + _le(OLD_TUNE_LAST), "mov         ecx,dword ptr [eax+%08Xh]" % OLD_TUNE_LAST)
    a.raw("83 F9 %02X" % OLD_PRESETS, "cmp         ecx,%s" % _imm(OLD_PRESETS))
    a.jcc_short("jb", "values8_last")
    a.raw("83 C1 %02X" % (PRESETS_18 - OLD_PRESETS), "add         ecx,%s" % _imm(PRESETS_18 - OLD_PRESETS))   # 1.8 numbers
    a.label("values8_last")
    a.raw("89 88 " + _le(TUNE_LAST), "mov         dword ptr [eax+%08Xh],ecx" % TUNE_LAST)
    a.raw("C7 80 %s %s" % (_le(OLD_TUNE_LAST), _le(TUNE_ROWS[ROW_GRAVITY - 1][3])),
          "mov         dword ptr [eax+%08Xh],%s" % (OLD_TUNE_LAST, _imm(TUNE_ROWS[ROW_GRAVITY - 1][3])))
    a.raw("8D 90 " + _le(OWN_BASE + OWN_FILLED), "lea         edx,[eax+%08Xh]" % (OWN_BASE + OWN_FILLED))
    a.raw("B9 " + _le(OWN_SLOTS), "mov         ecx,%s" % _imm(OWN_SLOTS))
    a.label("values8_slot")
    a.raw("66 83 3A 00", "cmp         word ptr [edx],0")
    a.jcc_short("je", "values8_empty")
    a.raw("66 C7 02 " + struct.pack("<H", TUNE_ROWS[ROW_GRAVITY - 1][3]).hex(" "), "mov         word ptr [edx],%s" % _imm(TUNE_ROWS[ROW_GRAVITY - 1][3]))
    a.label("values8_empty")
    a.raw("83 C2 %02X" % OWN_SLOT, "add         edx,%s" % _imm(OWN_SLOT))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "values8_slot")
    a.raw("C7 80 %s %s" % (_le(VALUES8_MARK), _le(VALUES8_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (VALUES8_MARK, _imm(VALUES8_MAGIC)))
    a.label("values8_done")
    # Up to 1.8 there was no "Gegner" ("Tempo" gets its value further down)
    a.raw("81 B8 %s %s" % (_le(OPP_MARK), _le(OPP_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (OPP_MARK, _imm(OPP_MAGIC)))
    a.jcc_short("je", "opp_done")
    # ... and the own slots in the "Vorlage" row moved behind the 1.9 presets
    a.raw("8B 88 " + _le(TUNE_LAST), "mov         ecx,dword ptr [eax+%08Xh]" % TUNE_LAST)
    a.raw("83 F9 %02X" % PRESETS_18, "cmp         ecx,%s" % _imm(PRESETS_18))
    a.jcc_short("jb", "opp_last_done")
    a.raw("83 F9 %02X" % (PRESETS_18 + OWN_SLOTS), "cmp         ecx,%s" % _imm(PRESETS_18 + OWN_SLOTS))
    a.jcc_short("jae", "opp_last_done")
    a.raw("83 C1 %02X" % (PRESETS_19 - PRESETS_18), "add         ecx,%s" % _imm(PRESETS_19 - PRESETS_18))   # 1.9 numbers
    a.raw("89 88 " + _le(TUNE_LAST), "mov         dword ptr [eax+%08Xh],ecx" % TUNE_LAST)
    a.label("opp_last_done")
    a.raw("C7 80 %s %s" % (_le(OPP_MARK), _le(OPP_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (OPP_MARK, _imm(OPP_MAGIC)))
    a.label("opp_done")
    # Up to 1.13-pre33 there were 19 built-in presets: the own slots move up behind the new ones
    a.raw("81 B8 %s %s" % (_le(PRE20_MARK), _le(PRE20_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (PRE20_MARK, _imm(PRE20_MAGIC)))
    a.jcc_short("je", "pre20_done")
    a.raw("8B 88 " + _le(TUNE_LAST), "mov         ecx,dword ptr [eax+%08Xh]" % TUNE_LAST)
    a.raw("83 F9 %02X" % PRESETS_19, "cmp         ecx,%s" % _imm(PRESETS_19))
    a.jcc_short("jb", "pre20_last_done")
    a.raw("83 F9 %02X" % (PRESETS_19 + OWN_SLOTS), "cmp         ecx,%s" % _imm(PRESETS_19 + OWN_SLOTS))
    a.jcc_short("jae", "pre20_last_done")
    a.raw("83 C1 %02X" % (len(TUNE_PRESETS) - PRESETS_19), "add         ecx,%s" % _imm(len(TUNE_PRESETS) - PRESETS_19))
    a.raw("89 88 " + _le(TUNE_LAST), "mov         dword ptr [eax+%08Xh],ecx" % TUNE_LAST)
    a.label("pre20_last_done")
    a.raw("C7 80 %s %s" % (_le(PRE20_MARK), _le(PRE20_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (PRE20_MARK, _imm(PRE20_MAGIC)))
    a.label("pre20_done")
    # Up to 1.9 "Gegner" had one row: the second gets its default (a character number was there)
    a.raw("81 B8 %s %s" % (_le(NEW_MARK), _le(NEW_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (NEW_MARK, _imm(NEW_MAGIC)))
    a.jcc_short("je", "new_row_done")
    a.raw("C7 80 %s %s" % (_le(NEW_VALUE), _le(NEW_ROW[3])),
          "mov         dword ptr [eax+%08Xh],%s" % (NEW_VALUE, _imm(NEW_ROW[3])))
    a.raw("C7 80 %s %s" % (_le(NEW_MARK), _le(NEW_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (NEW_MARK, _imm(NEW_MAGIC)))
    a.label("new_row_done")
    # Up to 1.13 "Gegner" had two rows: the third ("Karts", issue #16) gets its default
    a.raw("81 B8 %s %s" % (_le(KARTS_MARK), _le(KARTS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (KARTS_MARK, _imm(KARTS_MAGIC)))
    a.jcc_short("je", "karts_row_done")
    a.raw("C7 80 %s %s" % (_le(KARTS_VALUE), _le(KARTS_ROW[3])),
          "mov         dword ptr [eax+%08Xh],%s" % (KARTS_VALUE, _imm(KARTS_ROW[3])))
    a.raw("C7 80 %s %s" % (_le(KARTS_MARK), _le(KARTS_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (KARTS_MARK, _imm(KARTS_MAGIC)))
    a.label("karts_row_done")
    # Up to 1.14-pre4 "Gegner" had three rows: the fourth ("Startplatz") gets its default
    a.raw("81 B8 %s %s" % (_le(STARTPOS_MARK), _le(STARTPOS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STARTPOS_MARK, _imm(STARTPOS_MAGIC)))
    a.jcc_short("je", "startpos_row_done")
    a.raw("C7 80 %s %s" % (_le(STARTPOS_VALUE), _le(STARTPOS_ROW[3])),
          "mov         dword ptr [eax+%08Xh],%s" % (STARTPOS_VALUE, _imm(STARTPOS_ROW[3])))
    a.raw("C7 80 %s %s" % (_le(STARTPOS_MARK), _le(STARTPOS_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (STARTPOS_MARK, _imm(STARTPOS_MAGIC)))
    a.label("startpos_row_done")
    # Up to 1.14-pre6 there was nothing per character (issue #41): "Pro Figur" off, every
    # character's "Tempo" "Standard" and "Verbessert" off
    a.raw("81 B8 %s %s" % (_le(CHARS_MARK), _le(CHARS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_MARK, _imm(CHARS_MAGIC)))
    a.jcc_short("je", "chars_rows_done")
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("89 88 " + _le(PERCHAR_VALUE), "mov         dword ptr [eax+%08Xh],ecx" % PERCHAR_VALUE)
    a.label("chars_rows_next")
    a.raw("C7 84 88 %s %s" % (_le(CHAR_TEMPO_VALUES), _le(OPP_STANDARD)),
          "mov         dword ptr [eax+ecx*4+%08Xh],%s" % (CHAR_TEMPO_VALUES, _imm(OPP_STANDARD)))
    a.raw("C7 84 88 %s %s" % (_le(CHAR_SMART_VALUES), _le(SMART_ROW[3])),
          "mov         dword ptr [eax+ecx*4+%08Xh],%s" % (CHAR_SMART_VALUES, _imm(SMART_ROW[3])))
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS, "cmp         ecx,%s" % _imm(CHARS))
    a.jcc_short("jb", "chars_rows_next")
    a.raw("C7 80 %s %s" % (_le(CHARS_MARK), _le(CHARS_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (CHARS_MARK, _imm(CHARS_MAGIC)))
    a.label("chars_rows_done")
    # Up to 1.14-pre21 "Figuren" had no column "An": every character on
    a.raw("81 B8 %s %s" % (_le(CHARS_ON_MARK), _le(CHARS_ON_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_ON_MARK, _imm(CHARS_ON_MAGIC)))
    a.jcc_short("je", "chars_on_done")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chars_on_next")
    a.raw("C7 84 88 %s %s" % (_le(CHAR_ON_VALUES), _le(ON_ROW[3])),
          "mov         dword ptr [eax+ecx*4+%08Xh],%s" % (CHAR_ON_VALUES, _imm(ON_ROW[3])))
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS, "cmp         ecx,%s" % _imm(CHARS))
    a.jcc_short("jb", "chars_on_next")
    a.raw("C7 80 %s %s" % (_le(CHARS_ON_MARK), _le(CHARS_ON_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (CHARS_ON_MARK, _imm(CHARS_ON_MAGIC)))
    a.label("chars_on_done")
    # Up to 1.14-pre27 "Figuren" had no column "Größe" and no row "Du" (#41 point 4): every size 100 %
    a.raw("81 B8 %s %s" % (_le(CHARS_SIZE_MARK), _le(CHARS_SIZE_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (CHARS_SIZE_MARK, _imm(CHARS_SIZE_MAGIC)))
    a.jcc_short("je", "chars_size_done")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chars_size_next")
    a.raw("C7 84 88 %s %s" % (_le(CHAR_SIZE_VALUES), _le(SIZE_ROW[3])),
          "mov         dword ptr [eax+ecx*4+%08Xh],%s" % (CHAR_SIZE_VALUES, _imm(SIZE_ROW[3])))
    a.raw("41", "inc         ecx")
    assert SIZE_DU_VALUE == CHAR_SIZE_VALUES + 4 * CHARS
    a.raw("83 F9 %02X" % (CHARS + 1), "cmp         ecx,%s" % _imm(CHARS + 1))      # the seven and "Du"
    a.jcc_short("jb", "chars_size_next")
    a.raw("C7 80 %s %s" % (_le(CHARS_SIZE_MARK), _le(CHARS_SIZE_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (CHARS_SIZE_MARK, _imm(CHARS_SIZE_MAGIC)))
    a.label("chars_size_done")
    # Up to 1.14-pre40 the row "Pro Figur" held the preset of "Figuren" (CHARS_OLD_PRESET0..): it
    # becomes "An" with that preset chosen in the list; the own "Tempo" and "Verbessert" were kept
    # already, "An" and "Größe" of the rows become the own ones, the rows get the preset's values
    # (model.chars_convert).
    a.raw("8B 88 " + _le(PERCHAR_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % PERCHAR_VALUE)
    a.raw("83 F9 %02X" % CHARS_OLD_PRESET0, "cmp         ecx,%s" % _imm(CHARS_OLD_PRESET0))
    a.jcc_short("jb", "chars_old_done")
    a.raw("83 F9 %02X" % (CHARS_OLD_PRESET0 + 4), "cmp         ecx,%s" % _imm(CHARS_OLD_PRESET0 + 4))
    a.jcc_short("jae", "chars_old_bad")
    a.raw("83 E9 %02X" % (CHARS_OLD_PRESET0 - 1), "sub         ecx,%s" % _imm(CHARS_OLD_PRESET0 - 1))
    a.raw("89 88 " + _le(CHARS_PRESET_VALUE), "mov         dword ptr [eax+%08Xh],ecx" % CHARS_PRESET_VALUE)
    a.raw("C7 80 %s %s" % (_le(PERCHAR_VALUE), _le(PERCHAR_ON)),
          "mov         dword ptr [eax+%08Xh],%s" % (PERCHAR_VALUE, _imm(PERCHAR_ON)))
    a.raw("53", "push        ebx")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chars_old_own")
    a.raw("8B 94 8B " + _le(CHAR_ON_VALUES), "mov         edx,dword ptr [ebx+ecx*4+%08Xh]" % CHAR_ON_VALUES)
    a.raw("88 94 0B " + _le(CHARS_OWN2), "mov         byte ptr [ebx+ecx+%08Xh],dl" % CHARS_OWN2)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % CHARS_OWN2_N, "cmp         ecx,%s" % _imm(CHARS_OWN2_N))
    a.jcc_short("jb", "chars_old_own")
    a.raw("8B 83 " + _le(CHARS_PRESET_VALUE), "mov         eax,dword ptr [ebx+%08Xh]" % CHARS_PRESET_VALUE)
    a.call("figl_choose")
    a.raw("8B C3", "mov         eax,ebx")
    a.raw("5B", "pop         ebx")
    a.jmp_short("chars_old_done")
    a.label("chars_old_bad")                      # not a value of the row: "Aus"
    a.raw("83 A0 %s 00" % _le(PERCHAR_VALUE), "and         dword ptr [eax+%08Xh],0" % PERCHAR_VALUE)
    a.label("chars_old_done")
    a.call("vars_defaults")                       # the variants of the items: none of the player's own yet
    # Up to 1.14-pre there was no page "Items" (#43): the game's values, the room of #43 point 3 zero
    a.raw("81 B8 %s %s" % (_le(ITEMS_MARK), _le(ITEMS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS_MARK, _imm(ITEMS_MAGIC)))
    a.jcc_short("je", "items_rows_done")
    a.raw("57", "push        edi")
    a.raw("8D B8 " + _le(ITEMS_BASE), "lea         edi,[eax+%08Xh]" % ITEMS_BASE)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le((ITEMS_END - ITEMS_BASE) // 4), "mov         ecx,%s" % _imm((ITEMS_END - ITEMS_BASE) // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("5F", "pop         edi")
    t_mov(a, "eax", GP_POINTER)
    a.raw("C7 80 %s %s" % (_le(ITEM_RESPAWN_VALUE), _le(RESPAWN_ROW[3])),
          "mov         dword ptr [eax+%08Xh],%s" % (ITEM_RESPAWN_VALUE, _imm(RESPAWN_ROW[3])))
    a.raw("C7 80 %s %s" % (_le(ITEM_SPECIAL_VALUE), _le(SPECIAL_ROW[3])),
          "mov         dword ptr [eax+%08Xh],%s" % (ITEM_SPECIAL_VALUE, _imm(SPECIAL_ROW[3])))
    a.raw("C7 80 %s %s" % (_le(ITEMS_MARK), _le(ITEMS_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (ITEMS_MARK, _imm(ITEMS_MAGIC)))
    a.label("items_rows_done")
    # #43 point 3's builds (ITEMS3_OLD): the cells of "Liegezeit" were room, the own ones never
    # written: "Nie" in both, then as a save with ITEMS4_OLD
    a.raw("81 B8 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS3_OLD)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS3_OLD)))
    a.jcc_short("jne", "items4_done")
    for base in (ITEM_CELL_VALUES, ITEM_OWN_VALUES):
        for k in range(ITEM_CELL_LIFE0, len(ITEM_CELLS)):
            d = base + 4 * k
            a.raw("83 A0 %s 00" % _le(d), "and         dword ptr [eax+%08Xh],0" % d)
    a.raw("C7 80 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS4_OLD)),
          "mov         dword ptr [eax+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS4_OLD)))
    a.label("items4_done")
    # ITEMS5_OLD: "Treffer" was in hundredths of a second, in both: % again, to the nearest step
    # (model.items_convert)
    a.raw("81 B8 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS5_OLD)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS5_OLD)))
    a.jcc_near("jne", "items6_done")
    for base in (ITEM_CELL_VALUES, ITEM_OWN_VALUES):
        for item, std in ITEM5_HIT_STD.items():
            d = base + 4 * ITEM_CELLS.index((ITEM_COL_HIT, item))
            a.raw("8D 90 " + _le(d), "lea         edx,[eax+%08Xh]" % d)
            a.raw("B9 " + _le(std), "mov         ecx,%s" % _imm(std))
            a.call("item_unsecs")
    a.raw("C7 80 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS3_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS3_MAGIC)))
    a.label("items6_done")
    # ITEMS4_OLD: "Dauer" was in %: every cell and own one becomes that % of its game's value
    # (model.items_convert; the other columns stay as they are: 100 or 0 there)
    a.raw("81 B8 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS4_OLD)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS4_OLD)))
    a.jcc_short("jne", "items5_done")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("33 F6", "xor         esi,esi")
    a.label("items5_next")
    for base in (ITEM_CELL_VALUES, ITEM_OWN_VALUES):
        a.raw("8B 84 B3 " + _le(base), "mov         eax,dword ptr [ebx+esi*4+%08Xh]" % base)
        a.call("item_from_pct")
        a.raw("89 84 B3 " + _le(base), "mov         dword ptr [ebx+esi*4+%08Xh],eax" % base)
    a.raw("46", "inc         esi")
    a.raw("83 FE %02X" % len(ITEM_CELLS), "cmp         esi,%s" % _imm(len(ITEM_CELLS)))
    a.jcc_short("jb", "items5_next")
    a.raw("C7 83 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS3_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS3_MAGIC)))
    a.raw("8B C3", "mov         eax,ebx")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.label("items5_done")
    # Up to 1.14-pre (#43 point 2) no "Pro Item" and no grid: "Aus", the cells and the own ones as
    # "Standard", the entry "Standard" (#43 point 3)
    a.raw("81 B8 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS3_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS3_MAGIC)))
    a.jcc_short("je", "items3_done")
    a.raw("53", "push        ebx")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("83 A3 %s 00" % _le(ITEM_PERITEM_VALUE), "and         dword ptr [ebx+%08Xh],0" % ITEM_PERITEM_VALUE)
    a.raw("B8 " + _le(ITEMS_STD), "mov         eax,%s" % _imm(ITEMS_STD))
    a.call("itml_choose")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("items3_own")                         # (the old own ones: lists_defaults reads them)
    a.raw("8B 84 8B " + _le(ITEM_CELL_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % ITEM_CELL_VALUES)
    a.raw("89 84 8B " + _le(ITEM_OWN_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],eax" % ITEM_OWN_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % len(ITEM_CELLS), "cmp         ecx,%s" % _imm(len(ITEM_CELLS)))
    a.jcc_short("jb", "items3_own")
    a.raw("C7 83 %s %s" % (_le(ITEMS3_MARK), _le(ITEMS3_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (ITEMS3_MARK, _imm(ITEMS3_MAGIC)))
    a.raw("8B C3", "mov         eax,ebx")
    a.raw("5B", "pop         ebx")
    a.label("items3_done")
    a.call("lists_defaults")                      # the own slots of "Figuren" and "Items"
    # Up to 1.9 "Tempo" was a value of the tuning class: it becomes "Standard" once
    a.raw("81 B8 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("je", "std_done")
    a.raw("C7 80 %s %s" % (_le(OPP_VALUE), _le(OPP_STANDARD)),
          "mov         dword ptr [eax+%08Xh],%s" % (OPP_VALUE, _imm(OPP_STANDARD)))
    a.raw("C7 80 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.label("std_done")
    # Up to 1.14-pre133 there was no "Runterfall-Zeit": 100 % in the value and in every own slot (a 1.9 save
    # held the slots' "Tempo" there)
    a.raw("81 B8 %s %s" % (_le(FALL_MARK), _le(FALL_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (FALL_MARK, _imm(FALL_MAGIC)))
    a.jcc_short("je", "fall_done")
    a.raw("C7 80 %s %s" % (_le(FALL_VALUE), _le(FALL_STD)),
          "mov         dword ptr [eax+%08Xh],%s" % (FALL_VALUE, _imm(FALL_STD)))
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("fall_slots")
    a.raw("66 C7 84 48 %s %s" % (_le(OWN_FALL), struct.pack("<H", FALL_STD).hex(" ")),
          "mov         word ptr [eax+ecx*2+%08Xh],%s" % (OWN_FALL, _imm(FALL_STD)))
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % OWN_SLOTS, "cmp         ecx,%s" % _imm(OWN_SLOTS))
    a.jcc_short("jb", "fall_slots")
    a.raw("C7 80 %s %s" % (_le(FALL_MARK), _le(FALL_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (FALL_MARK, _imm(FALL_MAGIC)))
    a.label("fall_done")
    a.raw("81 B8 %s %s" % (_le(TUNE_MARK), _le(TUNE_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (TUNE_MARK, _imm(TUNE_MAGIC)))
    a.jcc_short("je", "tune_defaults_done")
    a.label("tune_reset")                         # eax = GameParameters
    a.raw("C7 80 %s %s" % (_le(TUNE_MARK), _le(TUNE_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (TUNE_MARK, _imm(TUNE_MAGIC)))
    a.raw("C7 80 %s %s" % (_le(TUNE_LAST), _le(TUNE_PRESET_DEFAULT)),
          "mov         dword ptr [eax+%08Xh],%s" % (TUNE_LAST, _imm(TUNE_PRESET_DEFAULT)))
    a.raw("C7 80 %s %s" % (_le(FALL_VALUE), _le(FALL_STD)),
          "mov         dword ptr [eax+%08Xh],%s" % (FALL_VALUE, _imm(FALL_STD)))
    a.raw("33 C9", "xor         ecx,ecx")           # the eight values; "Gegner" is not the tuning class's
    a.label("tune_defaults_next")
    disp = tdisp(a, "tune_rows") + 6 & 0xFFFFFFFF
    a.raw("0F B7 94 CD " + _le(disp), "movzx       edx,word ptr [ebp+ecx*8+%08Xh]" % disp)   # the row's default
    a.raw("89 94 88 " + _le(TUNE_VALUES), "mov         dword ptr [eax+ecx*4+%08Xh],edx" % TUNE_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "tune_defaults_next")
    # tracks 5-8 and Meisterschaft 2 are open in the tuning class from the start
    a.raw("83 88 0C FD 00 00 20", "or          dword ptr [eax+0000FD0Ch],20h")
    a.label("tune_defaults_done")
    a.raw("C3", "ret")


def emit_preset_names(a):
    """tune_printf; a preset's name (own_name, tune_preset_name), where its values are
    (tune_preset_ptr), compare, copy and find (tune_equal, preset_load, tune_match)."""
    # wsprintf with a format from the text file: [esp+4] = buffer, [esp+8] = text id,
    # [esp+0Ch].. = up to ten arguments (the caller removes them). ebp = tune_T.
    # Clobbers eax, ecx, edx.
    PRINTF_ARGS = 10
    last = 0x28 + 4 * (PRINTF_ARGS - 1)
    a.label("tune_printf")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "FF 74 24 28", "push        dword ptr [esp+28h]")
    for _ in range(PRINTF_ARGS):                  # the arguments, the last one first
        a.raw("FF 74 24 %02X" % last, "push        dword ptr [esp+%s]" % _imm(last))
    a.raw("50", "push        eax")                # the format
    a.raw("FF 74 24 %02X" % last, "push        dword ptr [esp+%s]" % _imm(last))              # the buffer
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 %02X" % (4 * PRINTF_ARGS + 8), "add         esp,%s" % _imm(4 * PRINTF_ARGS + 8))
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("C3", "ret")

    # Name of an own preset: the one it was given, else "Eigene N".
    # eax = slot, edx = buffer (at least 10h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("own_name")
    a.call("own_name_ptr")
    a.raw("80 39 00", "cmp         byte ptr [ecx],0")
    a.jcc_short("je", "own_name_default")
    a.label("own_name_copy")
    a.raw("6A 10", "push        10h")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    t_call_import(a, IMP_LSTRCPYN)
    a.raw("C3", "ret")
    a.label("own_name_default")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_OWN_DEFAULT), "push        %s" % _imm(TXT_OWN_DEFAULT))
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("C3", "ret")

    # ecx = where the name of own slot eax is. ebp = tune_T. Keeps the other registers.
    a.label("own_name_ptr")
    t_mov(a, "ecx", GP_POINTER)
    a.raw("50", "push        eax")
    a.raw("C1 E0 05", "shl         eax,5")
    a.raw("8D 8C 01 " + _le(OWN_BASE + OWN_NAME), "lea         ecx,[ecx+eax+%08Xh]" % (OWN_BASE + OWN_NAME))
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # Where are the eight words of preset eax (built-in, then the own slots)? Returns
    # edi = the address, "equal" if it is an empty own slot. ebx = GameParameters, ebp = tune_T.
    a.label("tune_preset_ptr")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jb", "tune_preset_ptr_builtin")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("C1 E7 05", "shl         edi,5")
    disp = OWN_BASE - len(TUNE_PRESETS) * OWN_SLOT
    a.raw("8D BC 3B " + _le(disp), "lea         edi,[ebx+edi+%08Xh]" % disp)
    a.raw("66 83 7F %02X 00" % OWN_FILLED, "cmp         word ptr [edi+%s],0" % _imm(OWN_FILLED))
    a.raw("C3", "ret")
    a.label("tune_preset_ptr_builtin")
    a.raw("6B F8 %02X" % (2 * PRESET_VALUES), "imul        edi,eax,%s" % _imm(2 * PRESET_VALUES))
    a.raw("8D BC 3D " + _le(tdisp(a, "tune_presets")), "lea         edi,[ebp+edi+%08Xh]" % tdisp(a, "tune_presets"))
    a.raw("C3", "ret")                            # not zero: "not equal"

    # Do the preset at edi and the eight values agree, and its "Runterfall-Zeit" (preset_fall) the value's?
    # Returns "equal" if they do. ebx = GameParameters. Clobbers ecx, edx.
    a.label("tune_equal")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_equal_next")
    a.raw("0F B7 14 4F", "movzx       edx,word ptr [edi+ecx*2]")
    a.raw("3B 94 8B " + _le(TUNE_VALUES), "cmp         edx,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.jcc_short("jne", "tune_equal_done")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "tune_equal_next")
    a.call("preset_fall")
    a.raw("3B 93 " + _le(FALL_VALUE), "cmp         edx,dword ptr [ebx+%08Xh]" % FALL_VALUE)
    a.label("tune_equal_done")
    a.raw("C3", "ret")

    # "Runterfall-Zeit" of the preset at edi: edx = the word of its own slot (OWN_FALL), 100 % for a built-in
    # one. ebx = GameParameters. Keeps the other registers.
    a.label("preset_fall")
    a.raw("8B D7", "mov         edx,edi")
    a.raw("2B D3", "sub         edx,ebx")
    a.raw("81 EA " + _le(OWN_BASE), "sub         edx,%s" % _imm(OWN_BASE))
    a.raw("81 FA " + _le(OWN_SLOT * OWN_SLOTS), "cmp         edx,%s" % _imm(OWN_SLOT * OWN_SLOTS))
    a.jcc_short("jae", "preset_fall_builtin")
    a.raw("C1 EA 05", "shr         edx,5")
    assert OWN_SLOT == 1 << 5
    a.raw("0F B7 94 53 " + _le(OWN_FALL), "movzx       edx,word ptr [ebx+edx*2+%08Xh]" % OWN_FALL)
    a.raw("C3", "ret")
    a.label("preset_fall_builtin")
    a.raw("BA " + _le(FALL_STD), "mov         edx,%s" % _imm(FALL_STD))
    a.raw("C3", "ret")

    # The preset at edi into the eight values and "Runterfall-Zeit"; preset_load8: the eight alone.
    # ebx = GameParameters. Clobbers eax, ecx.
    a.label("preset_load")
    a.raw("52", "push        edx")
    a.call("preset_fall")
    a.raw("89 93 " + _le(FALL_VALUE), "mov         dword ptr [ebx+%08Xh],edx" % FALL_VALUE)
    a.raw("5A", "pop         edx")
    a.label("preset_load8")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("preset_load_next")
    a.raw("0F B7 04 4F", "movzx       eax,word ptr [edi+ecx*2]")
    a.raw("89 84 8B " + _le(TUNE_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],eax" % TUNE_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "preset_load_next")
    a.raw("C3", "ret")

    # Which preset do the eight values equal? The one copied last if it still does, else the
    # first: built-in ones (0..15), then the filled own slots (16..23).
    # ebx = GameParameters, ebp = tune_T. Returns eax = its number, or -1. Clobbers ecx, edx.
    a.label("tune_match")
    a.raw("57", "push        edi")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jae", "tune_match_scan")
    a.call("tune_preset_ptr")
    a.jcc_short("je", "tune_match_scan")
    a.call("tune_equal")
    a.jcc_short("je", "tune_match_done")
    a.label("tune_match_scan")
    a.raw("33 C0", "xor         eax,eax")
    a.label("tune_match_next")
    a.call("tune_preset_ptr")
    a.jcc_short("je", "tune_match_skip")
    a.call("tune_equal")
    a.jcc_short("je", "tune_match_done")
    a.label("tune_match_skip")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "tune_match_next")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.label("tune_match_done")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # Name for the "Vorlage" row: eax = preset number or -1 ("Ungespeichert"), edx = buffer
    # (at least 10h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_preset_name")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jae", "tune_preset_name_other")
    a.raw("83 F8 10", "cmp         eax,10h")
    a.jcc_short("jb", "tune_preset_name_text")
    d = TXT_TUNE_PRESET16 - 16 - TXT_TUNE_PRESET0    # presets 16..: their own range
    a.raw("05 " + _le(d), "add         eax,%s" % _imm(d))
    a.jmp_short("tune_preset_name_text")
    a.label("tune_preset_name_other")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("jne", "tune_preset_name_own")
    a.raw("B8 " + _le(TXT_TUNE_OWN - TXT_TUNE_PRESET0), "mov         eax,%s" % _imm(TXT_TUNE_OWN - TXT_TUNE_PRESET0))   # -> "Ungespeichert"
    a.label("tune_preset_name_text")
    a.raw("05 " + _le(TXT_TUNE_PRESET0), "add         eax,%s" % _imm(TXT_TUNE_PRESET0))
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C3", "ret")
    a.label("tune_preset_name_own")
    a.raw("83 E8 %02X" % len(TUNE_PRESETS), "sub         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jmp("own_name")


def emit_own_slots(a):
    """The own slots of the tuning class for its edit page and its question page (own_free, own_store,
    own_clear, own_reset, own_base_name; "Figuren" and "Items" have the same in list_slots.py)."""
    # ebx = GameParameters, ebp = tune_T everywhere.
    # The first empty slot, its name cleared: eax = it, or -1 with every slot taken, and the flags of
    # test eax,eax. Clobbers ecx.
    a.label("own_free")
    a.raw("33 C0", "xor         eax,eax")
    a.label("own_free_next")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("66 83 BC 0B %s 00" % _le(OWN_BASE + OWN_FILLED), "cmp         word ptr [ebx+ecx+%08Xh],0" % (OWN_BASE + OWN_FILLED))
    a.jcc_short("je", "own_free_found")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % OWN_SLOTS, "cmp         eax,%s" % _imm(OWN_SLOTS))
    a.jcc_short("jb", "own_free_next")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.raw("C3", "ret")
    a.label("own_free_found")
    a.raw("C6 84 0B %s 00" % _le(OWN_BASE + OWN_NAME), "mov         byte ptr [ebx+ecx+%08Xh],0" % (OWN_BASE + OWN_NAME))
    a.raw("85 C0", "test        eax,eax")
    a.raw("C3", "ret")

    # The eight values into slot OWN_CUR, which is the preset copied last then. Clobbers eax, ecx, edi.
    a.label("own_store")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("C1 E7 05", "shl         edi,5")
    a.raw("8D BC 3B " + _le(OWN_BASE), "lea         edi,[ebx+edi+%08Xh]" % OWN_BASE)
    a.raw("83 C0 %02X" % len(TUNE_PRESETS), "add         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("own_store_copy")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "own_store_copy")           # the last value (never 0) marks the slot as filled
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("8B 8B " + _le(FALL_VALUE), "mov         ecx,dword ptr [ebx+%08Xh]" % FALL_VALUE)
    a.raw("66 89 8C 43 " + _le(OWN_FALL), "mov         word ptr [ebx+eax*2+%08Xh],cx" % OWN_FALL)   # "Runterfall-Zeit"
    a.raw("C3", "ret")

    # Slot OWN_CUR empty; the values stay ("Geändert"). Clobbers eax, ecx, edi.
    a.label("own_clear")
    a.raw("8B BB " + _le(OWN_CUR), "mov         edi,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E7 07", "and         edi,7")
    a.raw("C1 E7 05", "shl         edi,5")
    a.raw("8D BC 3B " + _le(OWN_BASE), "lea         edi,[ebx+edi+%08Xh]" % OWN_BASE)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 %s" % _le(OWN_SLOT // 4), "mov         ecx,%s" % _imm(OWN_SLOT // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("C7 83 %s %s" % (_le(TUNE_LAST), _le(TUNE_PRESET_DEFAULT)),
          "mov         dword ptr [ebx+%08Xh],%s" % (TUNE_LAST, _imm(TUNE_PRESET_DEFAULT)))
    a.raw("C3", "ret")

    # The values of the preset copied last again, or the defaults (250 cc). Clobbers eax, ecx, edx, edi.
    a.label("own_reset")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jae", "own_reset_default")
    a.call("tune_preset_ptr")
    a.jcc_near("jne", "preset_load")
    a.label("own_reset_default")
    a.raw("8B C3", "mov         eax,ebx")
    a.jmp("tune_reset")

    # The name of the preset copied last (or of the default one) into edx. Clobbers eax, ecx, edx.
    a.label("own_base_name")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "own_base_name_go")
    a.raw("B8 " + _le(TUNE_PRESET_DEFAULT), "mov         eax,%s" % _imm(TUNE_PRESET_DEFAULT))
    a.label("own_base_name_go")
    a.jmp("tune_preset_name")


def emit_value_texts(a):
    """The texts of the tuning values: a row (tune_text), the own presets' page (own_text), the
    values in one text (values_text, group_text), the two values of "Gegner" (opp_text)."""
    # Text of a row: the format from the text file, filled in with the value (rows 1..8) or
    # with the name of the preset that equals the values (row 0, "Vorlage").
    # eax = row, edx = buffer (40h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_text")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B F2", "mov         esi,edx")
    a.call("opp_hidden")                          # "Tempo" and "Verbesserte Gegner" with "Pro Figur": no text
    a.jcc_short("jne", "tune_text_visible")
    a.raw("C6 06 00", "mov         byte ptr [esi],0")
    a.jmp("tune_text_done")
    a.label("tune_text_visible")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("jne", "tune_text_value")
    ins(a, f"sub esp,144; mov edx,esp; call tune_row_name; push {TXT_TUNE_PRESET}; jmp tune_text_named")      # "Vorlage: %s"
    for name, text in (("figl", TXT_PERCHAR_ROW + 1), ("itml", TXT_PERITEM_ROW + 1)):                        # "Pro Figur: %s"
        ins(a, f"tune_text_{name}:; sub esp,144; mov edx,esp; call {name}_row_name; push {text}" + ("; jmp tune_text_named" if name == "figl" else ""))
    # (a wide name smaller, so that it stays clear of the row's name)   [esp] the name (48), +48 with its scale
    ins(a, f"tune_text_named:; pop ecx; mov eax,esp; call name_wide_row; jbe tune_text_name; push ecx",
        f"mov ecx,{TXT_PICK}; call pick_format; push eax; push ecx",
        "lea edx,[esp+60]; push edx; call tune_printf; add esp,12; pop ecx; lea eax,[esp+48]", "tune_text_name:; push eax; push ecx")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    ins(a, "add esp,156")
    a.jmp("tune_text_done")
    a.label("tune_text_value")
    a.call("tune_row_ptr")
    a.raw("8B 0A", "mov         ecx,dword ptr [edx]")
    ins(a, f"test ecx,ecx; je tune_text_off; cmp edi,{ROW_PERCHAR}; je tune_text_figl; cmp edi,{ROW_ITEM_PERITEM}; je tune_text_itml", "tune_text_off:")
    a.raw("83 FF %02X" % ROW_FALL, "cmp         edi,%s" % _imm(ROW_FALL))
    a.jcc_short("jne", "tune_text_not_fall")
    a.raw("6A 00", "push        0")
    a.raw("51", "push        ecx")
    a.raw("B8 " + _le(TXT_FALL_ROW), "mov         eax,%s" % _imm(TXT_FALL_ROW))     # "Runterfall-Zeit: %d %"
    a.jmp("tune_text_id")
    a.label("tune_text_not_fall")
    a.raw("83 FF %02X" % ROW_CHAR_STR, "cmp         edi,%s" % _imm(ROW_CHAR_STR))
    a.jcc_near("jae", "tune_text_char")
    a.raw("83 FF %02X" % ROW_ITEM_RESPAWN, "cmp         edi,%s" % _imm(ROW_ITEM_RESPAWN))
    a.jcc_near("jae", "tune_text_item")
    a.raw("83 FF %02X" % ROW_CHAR_TEMPO, "cmp         edi,%s" % _imm(ROW_CHAR_TEMPO))
    a.jcc_near("jae", "tune_text_char")
    a.raw("83 FF 01", "cmp         edi,1")
    a.jcc_short("jne", "tune_text_percent")
    a.raw("8B C1", "mov         eax,ecx")      # row 1 is in hundredths: "%d.%02d"
    a.raw("99", "cdq")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.jmp_short("tune_text_format")
    a.label("tune_text_percent")
    a.raw("83 FF %02X" % ROW_KARTS, "cmp         edi,%s" % _imm(ROW_KARTS))
    a.jcc_short("jne", "tune_text_shown")
    t_mov(a, "eax", GP_POINTER)                      # row 11 shows the computer karts (a string: kart_text)
    a.call("kart_text")
    a.label("tune_text_shown")
    a.raw("6A 00", "push        0")
    a.raw("51", "push        ecx")
    a.label("tune_text_format")
    a.raw("8D 87 " + _le(TXT_TUNE_ROW0 - 1), "lea         eax,[edi+%08Xh]" % (TXT_TUNE_ROW0 - 1))
    a.raw("83 FF %02X" % KART_ROWS, "cmp         edi,%d" % KART_ROWS)
    a.jcc_short("jbe", "tune_text_id")
    disp = TXT_TUNE_ROW8 - ROW_GRAVITY
    a.raw("8D 87 " + _le(disp), "lea         eax,[edi+%08Xh]" % disp)    # row 8: text 233
    a.raw("83 FF %02X" % ROW_GRAVITY, "cmp         edi,%d" % ROW_GRAVITY)
    a.jcc_short("jbe", "tune_text_id")
    a.raw("8D 81 " + _le(TXT_PERCHAR_ROW), "lea         eax,[ecx+%08Xh]" % TXT_PERCHAR_ROW)   # row 13: one text per value
    a.raw("83 FF %02X" % ROW_STARTPOS, "cmp         edi,%s" % _imm(ROW_STARTPOS))
    a.jcc_short("ja", "tune_text_id")
    a.raw("8D 81 " + _le(TXT_STARTPOS_ROW), "lea         eax,[ecx+%08Xh]" % TXT_STARTPOS_ROW)   # row 12: one text per value
    a.raw("83 FF %02X" % ROW_KARTS, "cmp         edi,%s" % _imm(ROW_KARTS))
    a.jcc_short("ja", "tune_text_id")
    a.raw("B8 " + _le(TXT_KARTS_ROW), "mov         eax,%s" % _imm(TXT_KARTS_ROW))   # row 11
    a.raw("83 FF %02X" % ROW_NEW, "cmp         edi,%s" % _imm(ROW_NEW))
    a.jcc_short("ja", "tune_text_id")
    a.raw("B8 " + _le(TXT_NEW_ROW), "mov         eax,%s" % _imm(TXT_NEW_ROW))   # row 10
    a.raw("83 FF %02X" % ROW_OPP, "cmp         edi,%d" % ROW_OPP)
    a.jcc_short("ja", "tune_text_id")
    a.raw("B8 " + _le(TXT_OPP_ROW), "mov         eax,%s" % _imm(TXT_OPP_ROW))   # row 9: "Tempo" ...
    a.raw("83 F9 %02X" % (OPP_STANDARD & 0xFF), "cmp         ecx,%s" % _imm(OPP_STANDARD))
    a.jcc_short("jne", "tune_text_id")
    a.raw("B8 " + _le(TXT_OPP_ROW_STD), "mov         eax,%s" % _imm(TXT_OPP_ROW_STD))   # ... or "Standard", its lowest step
    a.label("tune_text_id")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.label("tune_text_done")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")
    # rows 14..42 and "Stärke" ("Figuren"): "<character>: <value>" ("Du: 120" for row 42); the name at [esp+4]
    # (20h bytes)
    a.label("tune_text_char")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("51", "push        ecx")
    a.raw("8D 47 %02X" % (-ROW_CHAR_TEMPO & 0xFF), "lea         eax,[edi-%s]" % _imm(ROW_CHAR_TEMPO))
    a.raw("83 FF %02X" % ROW_CHAR_STR, "cmp         edi,%s" % _imm(ROW_CHAR_STR))
    a.jcc_short("jb", "tune_text_char_of")
    d = ROW_CHAR_STR - CHARS_ITEM_STR
    a.raw("8D 47 %02X" % (-d & 0xFF), "lea         eax,[edi-%s]" % _imm(d))
    a.label("tune_text_char_of")
    char_of(a, "eax", "tune_text_char_mod")
    a.raw("05 " + _le(TXT_CH_CHAR0), "add         eax,%s" % _imm(TXT_CH_CHAR0))
    a.raw("3D " + _le(TXT_CH_CHAR0 + CHARS), "cmp         eax,%s" % _imm(TXT_CH_CHAR0 + CHARS))
    a.jcc_short("jne", "tune_text_char_name")
    a.raw("B8 " + _le(TXT_SIZE_DU_NAME), "mov         eax,%s" % _imm(TXT_SIZE_DU_NAME))   # the row "Du"
    a.label("tune_text_char_name")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("59", "pop         ecx")
    a.raw("83 FF %02X" % ROW_CHAR_STR, "cmp         edi,%s" % _imm(ROW_CHAR_STR))
    a.jcc_short("jb", "tune_text_char_size")
    a.raw("8B C1", "mov         eax,ecx")              # "Stärke": the number or "wie Größe"
    a.call("str_pct")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("85 C9", "test        ecx,ecx")
    a.raw("B8 " + _le(TXT_CHAR_SIZE), "mov         eax,%s" % _imm(TXT_CHAR_SIZE))
    a.jcc_near("jne", "tune_text_char_print")
    a.raw("B8 " + _le(TXT_CHAR_STR_SAME), "mov         eax,%s" % _imm(TXT_CHAR_STR_SAME))
    a.jmp("tune_text_char_print")
    a.label("tune_text_char_size")
    a.raw("83 FF %02X" % ROW_CHAR_SIZE, "cmp         edi,%s" % _imm(ROW_CHAR_SIZE))
    a.jcc_short("jb", "tune_text_char_smart")
    a.raw("B8 " + _le(TXT_CHAR_SIZE), "mov         eax,%s" % _imm(TXT_CHAR_SIZE))   # "Größe", "Du": the number
    a.raw("0F B6 C9", "movzx       ecx,cl")
    a.jmp_short("tune_text_char_print")
    a.label("tune_text_char_smart")
    a.raw("B8 " + _le(TXT_CHAR_SMART), "mov         eax,%s" % _imm(TXT_CHAR_SMART))   # "Verbessert", "An": one text per value
    a.raw("83 FF %02X" % ROW_CHAR_SMART, "cmp         edi,%s" % _imm(ROW_CHAR_SMART))
    a.jcc_short("jb", "tune_text_char_tempo")
    a.raw("03 C1", "add         eax,ecx")
    a.jmp_short("tune_text_char_print")
    a.label("tune_text_char_tempo")
    a.raw("B8 " + _le(TXT_CHAR_TEMPO_AUTO), "mov         eax,%s" % _imm(TXT_CHAR_TEMPO_AUTO))   # "Gleich schnell": "Auto"
    a.raw("83 BB %s %02X" % (_le(CHARS_PRESET_VALUE), CHARS_EQUAL),
          "cmp         dword ptr [ebx+%08Xh],%s" % (CHARS_PRESET_VALUE, _imm(CHARS_EQUAL)))
    a.jcc_short("je", "tune_text_char_print")
    a.raw("B8 " + _le(TXT_CHAR_TEMPO), "mov         eax,%s" % _imm(TXT_CHAR_TEMPO))
    a.raw("83 F9 %02X" % (OPP_STANDARD & 0xFF), "cmp         ecx,%s" % _imm(OPP_STANDARD))
    a.jcc_short("jne", "tune_text_char_print")
    a.raw("B8 " + _le(TXT_CHAR_TEMPO_STD), "mov         eax,%s" % _imm(TXT_CHAR_TEMPO_STD))
    a.label("tune_text_char_print")
    a.raw("51", "push        ecx")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 30", "add         esp,30h")
    a.jmp("tune_text_done")
    # rows 43.. ("Items", #43): "Neue Box: 2.5 s" (the time as a string, items_secs), "Spezial-Items: 30 %"
    a.label("tune_text_item")
    a.raw("83 FF %02X" % ROW_ITEM_RESPAWN, "cmp         edi,%s" % _imm(ROW_ITEM_RESPAWN))
    a.jcc_short("jne", "tune_text_item_pct")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("8B D4", "mov         edx,esp")
    a.call("items_secs")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ITEM_RESPAWN_ROW), "push        %s" % _imm(TXT_ITEM_RESPAWN_ROW))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 2C", "add         esp,2Ch")
    a.jmp("tune_text_done")
    a.label("tune_text_item_pct")
    a.raw("83 FF %02X" % ROW_ITEM_SPECIAL, "cmp         edi,%s" % _imm(ROW_ITEM_SPECIAL))
    a.jcc_short("jne", "tune_text_item_more")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_ITEM_SPECIAL_ROW), "push        %s" % _imm(TXT_ITEM_SPECIAL_ROW))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.jmp("tune_text_done")
    # "Pro Item: Aus" / "An" (#43 point 3)
    a.label("tune_text_item_more")
    a.raw("83 FF %02X" % ROW_ITEM_PERITEM, "cmp         edi,%s" % _imm(ROW_ITEM_PERITEM))
    a.jcc_short("jne", "tune_text_item_cell")
    a.raw("8D 81 " + _le(TXT_PERITEM_ROW), "lea         eax,[ecx+%08Xh]" % TXT_PERITEM_ROW)
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp("tune_text_done")
    # a cell of the items' grid: the format of its column; a share with its part of the sum ("Anteil:
    # 10  (9 %)"), or "Anteil: Platz" while every share is 0 (the game's draw by place); "Dauer"
    # of an item in seconds ("Dauer: 7.5 s"); a row of "Alle Items" in % of each item's own
    # value, or while these differ "Größe: verschieden" (the grid's follow-up)
    a.label("tune_text_item_cell")
    disp = tdisp(a, "itemd_cells") - 2 * ROW_ITEM_CELL0 & 0xFFFFFFFF
    a.raw("0F B6 84 7D " + _le(disp), "movzx       eax,byte ptr [ebp+edi*2+%08Xh]" % disp)
    a.raw("83 FF %02X" % ROW_ITEM_ALL0, "cmp         edi,%s" % _imm(ROW_ITEM_ALL0))
    a.jcc_short("jb", "tune_text_item_one")
    a.raw("50", "push        eax")
    a.raw("8B C8", "mov         ecx,eax")
    a.call("item_pct_of")                                       # (edx = the first item's cell)
    a.raw("8B D0", "mov         edx,eax")
    a.call("item_col_eq")
    a.raw("8B CA", "mov         ecx,edx")                       # (keeps the flags)
    a.raw("58", "pop         eax")
    a.jcc_short("je", "tune_text_item_one")
    a.raw("05 " + _le(TXT_ITEMD_FMT0), "add         eax,%s" % _imm(TXT_ITEMD_FMT0))   # "Größe: 0 %", then the value's place
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B D6", "mov         edx,esi")
    a.label("tune_text_item_colon")
    a.raw("8A 02", "mov         al,byte ptr [edx]")
    a.raw("42", "inc         edx")
    a.raw("3C 3A", "cmp         al,3Ah")
    a.jcc_short("jne", "tune_text_item_colon")
    a.raw("80 3A 20", "cmp         byte ptr [edx],20h")
    a.jcc_short("jne", "tune_text_item_mixed")
    a.raw("42", "inc         edx")
    a.label("tune_text_item_mixed")
    a.raw("68 " + _le(TXT_ITEMD_MIXED), "push        %s" % _imm(TXT_ITEMD_MIXED))
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp("tune_text_done")
    a.label("tune_text_item_one")
    assert ITEM_COL_SHARE == 0 and ITEM_CELLS[:ITEMS_N] == tuple((ITEM_COL_SHARE, i) for i in range(ITEMS_N))
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "tune_text_item_fmt")
    a.raw("51", "push        ecx")
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("33 D2", "xor         edx,edx")
    a.label("tune_text_item_sum")
    a.raw("03 8C 93 " + _le(ITEM_CELL_VALUES), "add         ecx,dword ptr [ebx+edx*4+%08Xh]" % ITEM_CELL_VALUES)
    a.raw("42", "inc         edx")
    a.raw("83 FA %02X" % ITEMS_N, "cmp         edx,%s" % _imm(ITEMS_N))
    a.jcc_short("jb", "tune_text_item_sum")
    a.raw("58", "pop         eax")                          # the share
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "tune_text_item_share")
    a.raw("68 " + _le(TXT_ITEMD_PLACE), "push        %s" % _imm(TXT_ITEMD_PLACE))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp("tune_text_done")
    a.label("tune_text_item_share")                       # (share * 100 + sum / 2) / sum (model.share_pct)
    a.raw("50", "push        eax")
    a.raw("6B C0 64", "imul        eax,eax,64h")
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("D1 EA", "shr         edx,1")
    a.raw("03 C2", "add         eax,edx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("5A", "pop         edx")
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.raw("68 " + _le(TXT_ITEMD_FMT0), "push        %s" % _imm(TXT_ITEMD_FMT0))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.jmp("tune_text_done")
    a.label("tune_text_item_fmt")
    a.raw("83 F8 %02X" % ITEM_COL_LIFE, "cmp         eax,%s" % _imm(ITEM_COL_LIFE))   # "Liegezeit: Nie" (0, #43 point 4)
    a.jcc_short("jne", "tune_text_item_num")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "tune_text_item_num")
    a.raw("68 " + _le(TXT_ITEMD_NEVER), "push        %s" % _imm(TXT_ITEMD_NEVER))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp("tune_text_done")
    a.label("tune_text_item_num")
    a.raw("83 FF %02X" % ROW_ITEM_ALL0, "cmp         edi,%s" % _imm(ROW_ITEM_ALL0))
    a.jcc_short("jae", "tune_text_item_plain")
    for c, text in sorted(TXT_ITEMD_SECS.items()):
        a.raw("BA " + _le(text), "mov         edx,%s" % _imm(text))
        a.raw("83 F8 %02X" % c, "cmp         eax,%s" % _imm(c))
        a.jcc_short("je", "tune_text_item_secs")
    a.label("tune_text_item_plain")
    a.raw("05 " + _le(TXT_ITEMD_FMT0), "add         eax,%s" % _imm(TXT_ITEMD_FMT0))
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.jmp("tune_text_done")
    a.label("tune_text_item_secs")                        # edx = the format; hundredths shown in tenths (model.item_secs)
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("52", "push        edx")
    a.raw("8D 41 05", "lea         eax,[ecx+5]")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 0A 00 00 00", "mov         ecx,0Ah")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("items_secs")
    a.raw("58", "pop         eax")
    a.raw("8B CC", "mov         ecx,esp")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 2C", "add         esp,2Ch")
    a.jmp("tune_text_done")

    # The hundredths of a second at the address edx in % of ecx of them, to the nearest 25 %
    # (tune_defaults, ITEMS5_OLD). Clobbers ecx; keeps the other registers.
    a.label("item_unsecs")
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.raw("8B 02", "mov         eax,dword ptr [edx]")
    a.raw("8D 04 C1", "lea         eax,[ecx+eax*8]")
    a.raw("03 C9", "add         ecx,ecx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("6B C0 19", "imul        eax,eax,19h")
    a.raw("5A", "pop         edx")
    a.raw("89 02", "mov         dword ptr [edx],eax")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # Where is the dword of value row edi (1..44)? ebx = GameParameters. Returns edx; keeps the
    # others. Rows 1..12 behind TUNE_VALUES, rows 13..42 ("Pro Figur", "Figuren") behind CHARS_MARK,
    # rows 43.. ("Items") behind ITEMS_MARK.
    a.label("tune_row_ptr")
    a.raw("8D 93 " + _le(FALL_VALUE), "lea         edx,[ebx+%08Xh]" % FALL_VALUE)
    a.raw("83 FF %02X" % ROW_FALL, "cmp         edi,%s" % _imm(ROW_FALL))
    a.jcc_short("je", "tune_row_ptr_done")        # "Runterfall-Zeit" (1.14)
    d = CHAR_SIZE_VALUES - 4 * ROW_CHAR_STR            # "Stärke": in the second byte of "Größe" (char_size_pack)
    a.raw("8D 94 BB " + _le(d), "lea         edx,[ebx+edi*4+%08Xh]" % d)
    a.raw("83 FF %02X" % ROW_CHAR_STR, "cmp         edi,%s" % _imm(ROW_CHAR_STR))
    a.jcc_near("jae", "tune_row_ptr_done")
    a.raw("8D 94 BB " + _le(TUNE_VALUES - 4), "lea         edx,[ebx+edi*4+%08Xh]" % (TUNE_VALUES - 4))
    a.raw("83 FF %02X" % ROW_PERCHAR, "cmp         edi,%s" % _imm(ROW_PERCHAR))
    a.jcc_short("jb", "tune_row_ptr_done")
    d = PERCHAR_VALUE - 4 * ROW_PERCHAR
    a.raw("8D 94 BB " + _le(d), "lea         edx,[ebx+edi*4+%08Xh]" % d)
    a.raw("83 FF %02X" % ROW_ITEM_RESPAWN, "cmp         edi,%s" % _imm(ROW_ITEM_RESPAWN))
    a.jcc_short("jb", "tune_row_ptr_done")
    d = ITEM_RESPAWN_VALUE - 4 * ROW_ITEM_RESPAWN       # "Items" (#43): rows 43.. in their own entry
    a.raw("8D 94 BB " + _le(d), "lea         edx,[ebx+edi*4+%08Xh]" % d)
    # the rows of "Alle Items" (no storage of their own): the cell of their column's first item
    a.raw("83 FF %02X" % ROW_ITEM_ALL0, "cmp         edi,%s" % _imm(ROW_ITEM_ALL0))
    a.jcc_short("jb", "tune_row_ptr_done")
    for row in range(ROW_ITEM_ALL0, ROW_VALUE_LAST + 1):
        off = row_offset(item_all_first(row))
        a.raw("83 FF %02X" % row, "cmp         edi,%s" % _imm(row))
        a.jcc_short("jne", "tune_row_ptr_all%d" % row)
        a.raw("8D 93 " + _le(off), "lea         edx,[ebx+%08Xh]" % off)
        a.label("tune_row_ptr_all%d" % row)
    a.label("tune_row_ptr_done")
    a.raw("C3", "ret")

    # Text of the two upper items of the page of own presets: item 0 the slot ("Platz 3:
    # name"), item 1 its values or "(leer)". eax = item, edx = buffer (100h bytes),
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("own_text")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B FA", "mov         edi,edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B 8B " + _le(OWN_CUR), "mov         ecx,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E1 07", "and         ecx,7")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "own_text_values")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("51", "push        ecx")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("lst_slot_name")                       # (the question page works for the three lists)
    a.raw("59", "pop         ecx")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("41", "inc         ecx")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_OWN_SLOT), "push        %s" % _imm(TXT_OWN_SLOT))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 30", "add         esp,30h")
    a.jmp_short("own_text_done")
    a.label("own_text_values")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("8D 94 0B " + _le(OWN_BASE), "lea         edx,[ebx+ecx+%08Xh]" % OWN_BASE)
    a.raw("66 83 7A %02X 00" % OWN_FILLED, "cmp         word ptr [edx+%s],0" % _imm(OWN_FILLED))
    a.jcc_short("jne", "own_text_full")
    a.raw("68 " + _le(TXT_OWN_EMPTY), "push        %s" % _imm(TXT_OWN_EMPTY))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp_short("own_text_done")
    a.label("own_text_full")
    a.raw("8B C7", "mov         eax,edi")
    a.call("values_text")
    a.label("own_text_done")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The values text of an own slot (text 269, grouped "Kart" / "Welt"). edx = the
    # eight values as words, eax = buffer (OWN_VALUES_BUF bytes),
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("values_text")
    a.raw("56", "push        esi")
    a.raw("BE " + _le(TXT_OWN_VALUES), "mov         esi,%s" % _imm(TXT_OWN_VALUES))
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")
    # The same with the format esi (the pause page's, TXT_PAUSE_VALUES).
    # Behind the gravity the part of "Runterfall-Zeit" (TXT_FALL_PART, a string: words_fall), or nothing at 100 %.
    FALL_BUF = 0x40
    a.label("values_text_id")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("83 EC %02X" % FALL_BUF, "sub         esp,%s" % _imm(FALL_BUF))
    a.raw("C6 04 24 00", "mov         byte ptr [esp],0")
    a.call("words_fall")
    a.raw("83 F8 %02X" % FALL_STD, "cmp         eax,%s" % _imm(FALL_STD))
    a.jcc_short("je", "values_text_fall")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_FALL_PART), "push        %s" % _imm(TXT_FALL_PART))
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("5A", "pop         edx")
    a.label("values_text_fall")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")                # the tenth argument: that part (up to 1.9 "Tempo")
    a.raw("B9 %s" % _le(PRESET_VALUES - 1), "mov         ecx,%d" % (PRESET_VALUES - 1))
    a.label("values_text_push")                   # the percent values, the last one first
    a.raw("0F B7 04 4A", "movzx       eax,word ptr [edx+ecx*2]")
    a.raw("50", "push        eax")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "values_text_push")
    a.raw("0F B7 02", "movzx       eax,word ptr [edx]")    # the gearing, in hundredths
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("99", "cdq")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.call("tune_printf")
    n = 4 * (1 + PRESET_VALUES - 1 + 2 + 2) + FALL_BUF
    a.raw("83 C4 %02X" % n, "add         esp,%s" % _imm(n))
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # "Runterfall-Zeit" of the words at edx: an own slot's (OWN_FALL), 100 % for a built-in preset, else (a copy
    # of the tuning values) the value of the tuning class, 100 % in a challenge. ebp = tune_T. Returns eax;
    # clobbers ecx.
    a.label("words_fall")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("52", "push        edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8B FA", "mov         edi,edx")
    a.call("preset_fall")
    a.raw("8B C2", "mov         eax,edx")
    a.raw("8B CF", "mov         ecx,edi")
    a.raw("2B CB", "sub         ecx,ebx")
    a.raw("81 E9 " + _le(OWN_BASE), "sub         ecx,%s" % _imm(OWN_BASE))
    a.raw("81 F9 " + _le(OWN_SLOT * OWN_SLOTS), "cmp         ecx,%s" % _imm(OWN_SLOT * OWN_SLOTS))
    a.jcc_short("jb", "words_fall_done")          # an own slot
    a.raw("8B CF", "mov         ecx,edi")
    a.raw("2B CD", "sub         ecx,ebp")
    a.raw("81 E9 " + _le(tdisp(a, "tune_presets")), "sub         ecx,%s" % _imm(tdisp(a, "tune_presets")))
    a.raw("81 F9 " + _le(2 * PRESET_VALUES * len(TUNE_PRESETS)), "cmp         ecx,%s" % _imm(2 * PRESET_VALUES * len(TUNE_PRESETS)))
    a.jcc_short("jb", "words_fall_done")          # a built-in preset: 100 %
    t_active(a)
    a.jcc_short("jne", "words_fall_done")         # a challenge's values: 100 %
    a.raw("8B 83 " + _le(FALL_VALUE), "mov         eax,dword ptr [ebx+%08Xh]" % FALL_VALUE)
    a.label("words_fall_done")
    a.raw("5A", "pop         edx")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The values of one group of the tuning page: eax = 0 "Kart" (seven values), 1 "Welt";
    # edx = buffer (100h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("group_text")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F2", "mov         esi,edx")
    a.raw("8B FC", "mov         edi,esp")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "group_text_one")
    a.raw("B9 %s" % _le(KART_ROWS - 1), "mov         ecx,%d" % (KART_ROWS - 1))
    a.label("group_text_push")                    # the percent values, the last one first
    a.raw("FF B4 8B " + _le(TUNE_VALUES), "push        dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "group_text_push")
    a.raw("8B 83 " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_VALUES)
    a.raw("99", "cdq")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_GROUP_TEXTS[0]), "push        %s" % _imm(TXT_GROUP_TEXTS[0]))
    a.jmp_short("group_text_print")
    a.label("group_text_one")                     # "Welt": value 8
    off = TUNE_VALUES + 4 * (ROW_GRAVITY - 1)
    a.raw("FF B3 " + _le(off), "push        dword ptr [ebx+%08Xh]" % off)
    a.raw("68 " + _le(TXT_GROUP_TEXTS[1]), "push        %s" % _imm(TXT_GROUP_TEXTS[1]))
    a.label("group_text_print")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("8B E7", "mov         esp,edi")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The three values of "Gegner" in one line ("Tempo Standard, Karts 7, verbessert 0"), without
    # tags; a save without the marker shows "Standard" and 0, as opp_tempo and the driver take
    # it (and 7 karts without the marker of "Karts", as kart_count); with "Pro Figur" (#41) the
    # tempo range and the improved characters of the opponents (opp_chars_sum).
    # edx = buffer (OPP_TEXT_BUF bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("opp_text")
    a.raw("57", "push        edi")
    a.raw("8B FC", "mov         edi,esp")
    t_mov(a, "eax", GP_POINTER)
    a.call("opp_perchar")                         # "Pro Figur": "Tempo 30 - 80 %, ... (pro Figur)"
    a.jcc_short("jne", "opp_text_simple")
    a.raw("8B 88 " + _le(CHARS_PRESET_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % CHARS_PRESET_VALUE)
    assert CHARS_CHANGED == 0
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "opp_text_own")
    a.raw("83 EC 20", "sub         esp,20h")      # an entry of "Figuren": "Computer-Karts 12, Gleich schnell"
    a.raw("52", "push        edx")                # (its name at [edi-20h])
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("8D 57 E0", "lea         edx,[edi-20h]")
    a.call("figl_name")
    t_mov(a, "eax", GP_POINTER)
    a.call("kart_text")
    a.raw("5A", "pop         edx")
    a.raw("8D 47 E0", "lea         eax,[edi-20h]")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_OPP_VALUES_PRESET), "push        %s" % _imm(TXT_OPP_VALUES_PRESET))
    a.jmp("opp_text_print")
    a.label("opp_text_own")
    a.raw("52", "push        edx")                # [edi-4] the buffer
    a.call("kart_text")
    a.raw("51", "push        ecx")                # [edi-8] the karts
    a.call("opp_chars_sum")
    a.raw("52", "push        edx")                # improved
    a.raw("FF 77 F8", "push        dword ptr [edi-8]")
    a.raw("83 F8 %02X" % (OPP_STANDARD & 0xFF), "cmp         eax,%s" % _imm(OPP_STANDARD))
    a.jcc_short("je", "opp_text_char_std")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("je", "opp_text_char_one")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_OPP_VALUES_CHAR), "push        %s" % _imm(TXT_OPP_VALUES_CHAR))
    a.jmp_short("opp_text_char_print")
    a.label("opp_text_char_one")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_OPP_VALUES_CHAR1), "push        %s" % _imm(TXT_OPP_VALUES_CHAR1))
    a.jmp_short("opp_text_char_print")
    a.label("opp_text_char_std")
    a.raw("68 " + _le(TXT_OPP_VALUES_CHAR_STD), "push        %s" % _imm(TXT_OPP_VALUES_CHAR_STD))
    a.label("opp_text_char_print")
    a.raw("FF 77 FC", "push        dword ptr [edi-4]")
    a.jmp_short("opp_text_call")
    a.label("opp_text_simple")
    t_tour(a, TOUR_OPP)
    a.jcc_short("jb", "opp_text_game")
    a.raw("81 B8 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("je", "opp_text_values")
    a.label("opp_text_game")
    a.raw("6A 00", "push        0")
    a.call("kart_text")
    a.raw("51", "push        ecx")
    a.jmp_short("opp_text_std")
    a.label("opp_text_values")
    a.raw("FF B0 " + _le(NEW_VALUE), "push        dword ptr [eax+%08Xh]" % NEW_VALUE)
    a.call("kart_text")
    a.raw("51", "push        ecx")
    a.raw("8B 88 " + _le(OPP_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % OPP_VALUE)
    a.raw("83 F9 %02X" % (OPP_STANDARD & 0xFF), "cmp         ecx,%s" % _imm(OPP_STANDARD))
    a.jcc_short("je", "opp_text_std")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_OPP_VALUES), "push        %s" % _imm(TXT_OPP_VALUES))
    a.jmp_short("opp_text_print")
    a.label("opp_text_std")
    a.raw("68 " + _le(TXT_OPP_VALUES_STD), "push        %s" % _imm(TXT_OPP_VALUES_STD))
    a.label("opp_text_print")
    a.raw("52", "push        edx")
    a.label("opp_text_call")
    a.call("tune_printf")
    a.raw("8B E7", "mov         esp,edi")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")
