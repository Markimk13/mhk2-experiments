"""More karts in a race (issue #16): the row "Karts" of the page "Gegner" (7 to 50).

The game races 7 karts. Its car list grows as needed, but some arrays have room for 7: the
planners of the computer karts in GameMK2 (+E8h), and in GameParameters the character and the
strength of each slot (+58h, +218h), the karts of the 7 ranks at the race end (+1A8h) and the
championship's points, times and standings (+1E0h, +1C4h, +1FCh). The planners move to the
planner array (KARTS_MAX of them); a kart number of 7 and up drives as a copy of a slot of the
game (kart_slot, the same rule as model.kart_slot). The championship keeps points, times and
standings of every kart in arrays of its own (km_pts ...; the game's 7 get the values of slots
0..6), the grid follows those standings, and the result pages show 7 rows of them at a time:
the human players and a page of computer karts, with buttons to page. The number of karts is
read at every race start with computer karts (kart_count, km_n); 7 races as the game does.
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins


def t_cmp_imm8(a, target, value):            # cmp dword ptr [ebp+disp],imm8
    disp = tdisp(a, target)
    a.raw("83 BD %s %02X" % (_le(disp), value), "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(value)))


REGS = ("eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi")


def km_op(a, op, r, label, text, idx=None, scale=4, adj=0):
    """op with ModRM reg field r on [ebp+idx*scale+disp] (ebp = tune_T); text has %s for the operand."""
    disp = (tdisp(a, label) + adj) & 0xFFFFFFFF
    if idx is None:
        a.raw("%s %02X %s" % (op, 0x85 | r << 3, _le(disp)), text % ("[ebp+%08Xh]" % disp))
        return
    sib = {1: 0, 2: 1, 4: 2, 8: 3}[scale] << 6 | REGS.index(idx) << 3 | 5
    mem = "[ebp+%s%s+%08Xh]" % (idx, "*%d" % scale if scale > 1 else "", disp)
    a.raw("%s %02X %02X %s" % (op, 0x84 | r << 3, sib, _le(disp)), text % mem)


def k_esp(a, op, r, off, text):          # op reg-field r on dword ptr [esp+off]
    esp_op(a, op, r, off, text)


def k_printf(a, fmt_label, buf_off, nargs):
    """wsprintf(buffer at [esp+buf_off], the format at fmt_label, the nargs dwords pushed before);
    removes the arguments. ebp = tune_T. Clobbers eax, ecx, edx."""
    t_lea(a, "eax", fmt_label)
    a.raw("50", "push        eax")
    k_esp(a, "8D", 0, buf_off + 4 * (nargs + 1), "lea         eax,%s")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 %02X" % (4 * (nargs + 2)), "add         esp,%s" % _imm(4 * (nargs + 2)))


def pl_access(a, label, hex_op, reg_field, index_reg, text):
    """A routine `op reg,[km_planners + index*4]` (or the store), for a site that used GameMK2+E8h."""
    sib = {"ebx": 0x9D, "ecx": 0x8D, "edi": 0xBD}[index_reg]
    disp = tdisp(a, "km_planners")
    a.label(label)
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("%s %02X %02X %s" % (hex_op, 0x84 | reg_field << 3, sib, _le(disp)),
          text % ("[ebp+%s*4+%08Xh]" % (index_reg, disp)))
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")


def emit_more_karts(a, crash_log=False):
    """The routines of the sites in more_karts_sites (sites.py). `crash_log`: test builds
    (--crash-log) install a logger of system exceptions at the first race start."""
    # The row "Karts" of a save: eax = GameParameters -> ecx = the karts, 7 without the marker,
    # KARTS_RANDOM for "Zufall", else within kart_min..50. Keeps the other registers.
    a.label("kart_setting")
    a.raw("B9 " + _le(KARTS_STOCK), "mov         ecx,%s" % _imm(KARTS_STOCK))
    t_tour(a, TOUR_KARTS)                         # not open yet in the walkthrough: the game's 7
    a.jcc_short("jb", "kart_setting_done")
    a.raw("81 B8 %s %s" % (_le(KARTS_MARK), _le(KARTS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (KARTS_MARK, _imm(KARTS_MAGIC)))
    a.jcc_short("jne", "kart_setting_done")
    a.raw("B9 " + _le(KARTS_RANDOM), "mov         ecx,%s" % _imm(KARTS_RANDOM))
    a.raw("83 B8 %s %02X" % (_le(KARTS_VALUE), KARTS_RANDOM),
          "cmp         dword ptr [eax+%08Xh],%s" % (KARTS_VALUE, _imm(KARTS_RANDOM)))
    a.jcc_short("je", "kart_setting_done")
    a.raw("52", "push        edx")
    a.raw("8B 90 " + _le(KARTS_VALUE), "mov         edx,dword ptr [eax+%08Xh]" % KARTS_VALUE)
    a.call("kart_min")
    a.raw("3B D1", "cmp         edx,ecx")
    a.jcc_short("jl", "kart_setting_min")
    a.raw("8B CA", "mov         ecx,edx")
    a.label("kart_setting_min")
    a.raw("5A", "pop         edx")
    a.label("kart_setting_low")
    a.raw("83 F9 %02X" % KARTS_MAX, "cmp         ecx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jle", "kart_setting_done")
    a.raw("B9 " + _le(KARTS_MAX), "mov         ecx,%s" % _imm(KARTS_MAX))
    a.label("kart_setting_done")
    a.raw("C3", "ret")

    # Race start with computer karts (0x409443, in place of mov esi,7): esi = the karts of the
    # race (kart_setting), also into km_n. "Zufall": kart_min + rand(KARTS_MAX - kart_min + 1),
    # into km_rand; a championship's races after its first take km_rand again. Keeps the other
    # registers.
    a.label("kart_count")
    a.raw("60", "pushad")
    a.call(GP_GET)
    a.call("tune_base")
    a.call("kart_setting")
    a.raw("83 F9 %02X" % KARTS_RANDOM, "cmp         ecx,%s" % _imm(KARTS_RANDOM))
    a.jcc_short("jne", "kart_count_set")
    a.raw("8B D8", "mov         ebx,eax")                 # GameParameters
    a.call("kart_min")
    a.raw("8B 53 1C", "mov         edx,dword ptr [ebx+1Ch]")
    a.raw("83 FA 01", "cmp         edx,1")
    a.jcc_short("je", "kart_count_champ")
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("jne", "kart_count_draw")
    a.label("kart_count_champ")
    a.raw("83 7B %02X 00" % GP_CHAMP_RACE, "cmp         dword ptr [ebx+%s],0" % _imm(GP_CHAMP_RACE))
    a.jcc_short("je", "kart_count_draw")                  # its first race draws
    t_mem(a, "3B", 1, "km_rand", "cmp         ecx,dword ptr %s")
    a.jcc_short("jg", "kart_count_draw")                  # no draw yet (or one for one player)
    t_mov(a, "ecx", "km_rand")
    a.raw("83 F9 %02X" % KARTS_MAX, "cmp         ecx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jle", "kart_count_set")
    a.label("kart_count_draw")
    a.raw("51", "push        ecx")                     # kart_min
    a.raw("B8 " + _le(KARTS_MAX + 1), "mov         eax,%s" % _imm(KARTS_MAX + 1))
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("50", "push        eax")
    a.call(RAND_MOD)
    a.raw("83 C4 04", "add         esp,4")
    a.raw("59", "pop         ecx")
    a.raw("03 C8", "add         ecx,eax")
    t_mem(a, "89", 1, "km_rand", "mov         dword ptr %s,ecx")
    a.label("kart_count_set")
    t_mem(a, "89", 1, "km_n", "mov         dword ptr %s,ecx")
    a.raw("89 4C 24 04", "mov         dword ptr [esp+4],ecx")   # esi of the popad
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # kart_shown: eax = GameParameters -> ecx = the computer karts the row shows (kart_setting
    # minus the human players: 2 in a split-screen championship, mode 3, else 1).
    # Keeps the other registers.
    a.label("kart_shown")
    a.call("kart_setting")
    a.raw("49", "dec         ecx")
    a.raw("83 78 1C 03", "cmp         dword ptr [eax+1Ch],3")
    a.jcc_short("jne", "kart_shown_done")
    a.raw("49", "dec         ecx")
    a.label("kart_shown_done")
    a.raw("C3", "ret")

    # kart_text: eax = GameParameters -> ecx = km_kstr, the computer karts of "Gegner" as a
    # string: the number kart_shown, or TXT_KARTS_RANDOM ("Zufall"). ebp = tune_T. Keeps the other
    # registers.
    a.label("kart_text")
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.call("kart_setting")
    a.raw("83 F9 %02X" % KARTS_RANDOM, "cmp         ecx,%s" % _imm(KARTS_RANDOM))
    a.jcc_short("je", "kart_text_random")
    a.call("kart_shown")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_KARTS_NUM), "push        %s" % _imm(TXT_KARTS_NUM))
    a.jmp_short("kart_text_print")
    a.label("kart_text_random")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_KARTS_RANDOM), "push        %s" % _imm(TXT_KARTS_RANDOM))
    a.label("kart_text_print")
    t_lea(a, "eax", "km_kstr")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    t_lea(a, "ecx", "km_kstr")
    a.raw("5A", "pop         edx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # kart_min: eax = GameParameters -> ecx = the fewest karts of a race with computer karts, one
    # computer kart: KARTS_MIN_2P in a split-screen championship (mode 3), else KARTS_MIN.
    # Keeps the other registers.
    a.label("kart_min")
    a.raw("B9 " + _le(KARTS_MIN), "mov         ecx,%s" % _imm(KARTS_MIN))
    a.raw("83 78 1C 03", "cmp         dword ptr [eax+1Ch],3")
    a.jcc_short("jne", "kart_min_done")
    a.raw("B9 " + _le(KARTS_MIN_2P), "mov         ecx,%s" % _imm(KARTS_MIN_2P))
    a.label("kart_min_done")
    a.raw("C3", "ret")

    # fin_place: in place of the race update's call of RACE_PLACE_OF (FIN_PLACE_SITE, ecx = the
    # race, [esp+4] = the kart that finished): its place, but the last place of a race of 2 or
    # more karts counts as 3, so it boos (state 4, RACE_failure) instead of cheering (places
    # 0..2; user 2026-12-12: "the last place should always get a booh animation"). ret 4.
    a.label("fin_place")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(RACE_PLACE_OF)
    a.raw("59", "pop         ecx")
    a.raw("52", "push        edx")
    a.raw("8B 51 14", "mov         edx,dword ptr [ecx+14h]")       # the car list: its size
    a.raw("2B 51 10", "sub         edx,dword ptr [ecx+10h]")
    a.raw("C1 FA 02", "sar         edx,2")
    a.raw("4A", "dec         edx")
    a.jcc_short("jle", "fin_place_done")                  # one kart: no last place
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jne", "fin_place_done")
    a.raw("83 F8 03", "cmp         eax,3")
    a.jcc_short("jge", "fin_place_done")
    a.raw("B8 03 00 00 00", "mov         eax,3")
    a.label("fin_place_done")
    a.raw("5A", "pop         edx")
    a.raw("C2 04 00", "ret         4")

    # kart_ends: the race end of a championship (0x40757E, in place of mov ecx,7) notes the times
    # of karts 0..6, which a race of fewer karts does not have: ecx = min(km_n, 7). Keeps the
    # other registers.
    a.label("kart_ends")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "ecx", "km_n")
    a.raw("5D", "pop         ebp")
    a.raw("83 F9 07", "cmp         ecx,7")
    a.jcc_short("jle", "kart_ends_done")
    a.raw("B9 07 00 00 00", "mov         ecx,7")
    a.label("kart_ends_done")
    a.raw("C3", "ret")

    # kart_item: a kart takes an item box (0x437C61, ebx = the race, eax = its place array, edi =
    # 4 * kart): esi = 7 * place + 29 is the chance in % of the first item set, so a place
    # behind the seventh always drew that set. With more or fewer karts the place is scaled to
    # 0..6 first (round(place * 6 / (n - 1)), n from the race's car list; n = 7 keeps it).
    # Clobbers eax, ecx, edx.
    a.label("kart_item")
    a.raw("8B 34 38", "mov         esi,dword ptr [eax+edi]")
    a.raw("8B 4B 10", "mov         ecx,dword ptr [ebx+10h]")
    a.raw("2B 4B 0C", "sub         ecx,dword ptr [ebx+0Ch]")
    a.raw("C1 F9 02", "sar         ecx,2")
    a.raw("83 F9 01", "cmp         ecx,1")
    a.jcc_short("jle", "kart_item_done")
    a.raw("49", "dec         ecx")
    a.raw("6B C6 06", "imul        eax,esi,6")
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("D1 EA", "shr         edx,1")
    a.raw("03 C2", "add         eax,edx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("8B F0", "mov         esi,eax")
    a.label("kart_item_done")
    a.raw("6B F6 07", "imul        esi,esi,7")
    a.raw("C3", "ret")

    # kart_seek / kart_fread: the archive reader (fn 0x450470) seeks before every read, even of 12
    # bytes, and fseek empties the C runtime's buffer, so every read went to the disk again (50
    # karts: 24 s of load, 90 % of it in fseek and fread). kart_fread (in place of its fread at
    # 0x4504A3; esi = the reader) notes the stream, the position after the read and the stream's
    # _ptr / _cnt; kart_seek (its fseek at 0x450492, cdecl stream, offset, origin) skips the
    # seek while all four still hold, else forgets them and seeks. Any other read or seek of the
    # stream through the C runtime moves _ptr or empties _cnt.
    a.label("kart_seek")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("83 7C 24 10 00", "cmp         dword ptr [esp+10h],0")
    a.jcc_short("jne", "kart_seek_do")
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")
    t_mem(a, "3B", 0, "km_rd_file", "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "kart_seek_do")
    a.raw("8B 4C 24 0C", "mov         ecx,dword ptr [esp+0Ch]")
    t_mem(a, "3B", 1, "km_rd_pos", "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "kart_seek_do")
    a.raw("8B 08", "mov         ecx,dword ptr [eax]")
    t_mem(a, "3B", 1, "km_rd_ptr", "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "kart_seek_do")
    a.raw("8B 48 04", "mov         ecx,dword ptr [eax+4]")
    t_mem(a, "3B", 1, "km_rd_cnt", "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "kart_seek_do")
    a.raw("5D", "pop         ebp")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("C3", "ret")
    a.label("kart_seek_do")
    t_store(a, "km_rd_file", 0)
    a.raw("5D", "pop         ebp")
    a.jmp(CRT_FSEEK)

    a.label("kart_fread")                                 # cdecl fread(buffer, 1, count, stream)
    for _ in range(4):
        a.raw("FF 74 24 10", "push        dword ptr [esp+10h]")
    a.call(CRT_FREAD)
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 4C 24 14", "mov         ecx,dword ptr [esp+14h]")              # the stream
    t_mem(a, "89", 1, "km_rd_file", "mov         dword ptr %s,ecx")
    a.raw("8B 11", "mov         edx,dword ptr [ecx]")
    t_mem(a, "89", 2, "km_rd_ptr", "mov         dword ptr %s,edx")
    a.raw("8B 51 04", "mov         edx,dword ptr [ecx+4]")
    t_mem(a, "89", 2, "km_rd_cnt", "mov         dword ptr %s,edx")
    a.raw("8B 56 08", "mov         edx,dword ptr [esi+8]")                  # the entry's start
    a.raw("03 56 10", "add         edx,dword ptr [esi+10h]")                # + the read's position
    a.raw("03 D0", "add         edx,eax")                                 # + what fread read
    t_mem(a, "89", 2, "km_rd_pos", "mov         dword ptr %s,edx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # snd_copies (in place of "mov dword ptr [esp+14h],6" at 0x4864B8, the copies of a sample's
    # sound buffer in fn 0x4862C0; edi = the sample's name): KARTS_MAX - 1 copies for the engine
    # samples (CAL_ENGINE50 / 100 / 150, one voice per kart), the game's 6 for all others. 49
    # copies of all 239 samples made the start 3 s longer. eax, ecx are free there. A byte is
    # read only after the one before it matched, so nothing behind the name's end.
    a.label("snd_copies")
    a.raw("C7 44 24 18 06 00 00 00", "mov         dword ptr [esp+18h],6")
    a.raw("8B CF", "mov         ecx,edi")
    a.label("snd_copies_scan")
    a.raw("8A 01", "mov         al,byte ptr [ecx]")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("je", "snd_copies_done")
    for k, ch in enumerate(b"ENGINE"):
        a.raw("80 79 %02X %02X" % (k, ch) if k else "80 39 %02X" % ch,
              "cmp         byte ptr [ecx%s],%s" % ("+%s" % _imm(k) if k else "", _imm(ch)))
        a.jcc_short("jne", "snd_copies_next")
    a.raw("C7 44 24 18 " + _le(KARTS_MAX - 1), "mov         dword ptr [esp+18h],%s" % _imm(KARTS_MAX - 1))
    a.raw("C3", "ret")
    a.label("snd_copies_next")
    a.raw("41", "inc         ecx")
    a.jmp_short("snd_copies_scan")
    a.label("snd_copies_done")
    a.raw("C3", "ret")

    # kart_finish: the finish message of a human player (0x419C2A): edx = the place (0 = first)
    # -> edx = its text id, the game's 140 + place up to the seventh, TXT_FINISH_PLACE from the
    # eighth. Keeps the others.
    a.label("kart_finish")
    a.raw("83 FA 07", "cmp         edx,7")
    a.jcc_short("jb", "kart_finish_stock")
    a.raw("81 C2 " + _le(TXT_FINISH_PLACE - 7 - TXT_FINISH0),
          "add         edx,%s" % _imm(TXT_FINISH_PLACE - 7 - TXT_FINISH0))
    a.label("kart_finish_stock")
    a.raw("81 C2 " + _le(TXT_FINISH0), "add         edx,%s" % _imm(TXT_FINISH0))
    a.raw("C3", "ret")

    # kart_points: ecx = the place (0 = first) -> eax = its championship points in a race of
    # km_n karts (CHAMP_POINTS_TABLES, the row of kart_points_tab). ebp = tune_T. Keeps the others.
    a.label("kart_points")
    a.raw("52", "push        edx")
    t_mov(a, "edx", "km_n")
    a.raw("33 C0", "xor         eax,eax")
    for n, (most, _) in enumerate(CHAMP_POINTS_TABLES[:-1]):
        a.raw("83 FA %02X" % most, "cmp         edx,%s" % _imm(most))
        a.jcc_short("jbe", "kart_points_row")
        a.raw("B0 %02X" % (CHAMP_POINTS_ROW * (n + 1)), "mov         al,%s" % _imm(CHAMP_POINTS_ROW * (n + 1)))
    a.label("kart_points_row")
    a.raw("83 F9 %02X" % CHAMP_POINTS_ROW, "cmp         ecx,%s" % _imm(CHAMP_POINTS_ROW))
    a.jcc_short("jae", "kart_points_none")
    a.raw("03 C1", "add         eax,ecx")
    disp = tdisp(a, "kart_points_tab")
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")
    a.label("kart_points_none")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")

    # kart_slot: eax = the kart number -> eax = the slot of the game it drives as, all other
    # registers kept. Slots 0..6 stay; above, the computer karts' slots repeat:
    # humans + (kart - humans) % (7 - humans).
    a.label("kart_slot")
    a.raw("83 F8 07", "cmp         eax,7")
    a.jcc_short("jb", "kart_slot_done")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov(a, "ecx", "km_humans")
    a.raw("5D", "pop         ebp")
    a.raw("8D 51 FF", "lea         edx,[ecx-1]")
    a.raw("83 FA 01", "cmp         edx,1")
    a.jcc_short("jbe", "kart_slot_h")
    a.raw("B9 01 00 00 00", "mov         ecx,1")            # not set: one player
    a.label("kart_slot_h")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("51", "push        ecx")
    a.raw("F7 D9", "neg         ecx")
    a.raw("83 C1 07", "add         ecx,7")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("59", "pop         ecx")
    a.raw("8D 04 0A", "lea         eax,[edx+ecx]")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.label("kart_slot_done")
    a.raw("C3", "ret")

    # kart_h: eax = the human players of the race (1 or 2, from km_humans). ebp = tune_T.
    a.label("kart_h")
    t_mov(a, "eax", "km_humans")
    a.raw("48", "dec         eax")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("jbe", "kart_h_ok")
    a.raw("33 C0", "xor         eax,eax")
    a.label("kart_h_ok")
    a.raw("40", "inc         eax")
    a.raw("C3", "ret")

    # kart_pages: eax = the result pages: the computer karts, 7 - humans on a page
    # ((km_n - h + 6 - h) / (7 - h)). ebp = tune_T. Keeps the other registers.
    a.label("kart_pages")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call("kart_h")
    a.raw("B9 07 00 00 00", "mov         ecx,7")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("03 C0", "add         eax,eax")
    a.raw("F7 D8", "neg         eax")
    t_mem(a, "03", 0, "km_n", "add         eax,dword ptr %s")
    a.raw("83 C0 06", "add         eax,6")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # Race start, per kart (0x409833, edi = kart number, [esp+1Ch] = GameMK2 at the site): keeps
    # the number of human players, returns eax = the character of the kart (kart_pick).
    a.label("kart_char")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 44 24 24", "mov         eax,dword ptr [esp+24h]")
    a.raw("8B 40 %02X" % GAMEMK2_HUMANS, "mov         eax,dword ptr [eax+%s]" % _imm(GAMEMK2_HUMANS))
    t_mem(a, "89", 0, "km_humans", "mov         dword ptr %s,eax")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("jne", "kart_char_first")
    a.call("kart_champ")                                  # once per race: kart 0 comes first
    a.call("kart_h")                                      # ... and the characters of "Fahrer"
    a.raw("8B C8", "mov         ecx,eax")
    t_mov(a, "eax", GP_POINTER)
    a.call("chars_list")
    a.call("chars_equal")                                 # ... and "Gleich schnell" for this class
    t_store(a, "km_omask", 0)
    a.call("kart_size_on")                                # ... and whether the sizes count
    a.call("items_on")                                    # ... and the settings of "Items" (#43)
    a.label("kart_char_first")
    if crash_log:
        t_cmp_imm8(a, "km_veh", 0)
        a.jcc_short("jne", "kart_char_veh")
        t_store(a, "km_veh", 1)
        a.call("kart_veh_install")
        a.label("kart_char_veh")
    a.raw("8B C7", "mov         eax,edi")
    a.call("kart_pick")
    a.raw("52", "push        edx")                        # its size (#41 point 4)
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B C7", "mov         eax,edi")
    a.call("kart_size_pick")
    a.raw("8B C2", "mov         eax,edx")
    a.raw("5A", "pop         edx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # The character of a kart at the race start (model.kart_char): eax = the kart number -> eax =
    # the character, also into km_char (and its bit into km_omask for karts 1..). Its slot's
    # (kart_slot), with "Pro Fahrer" for a computer kart the list of chars_list in turn. ebp = tune_T,
    # keeps the other registers.
    a.label("kart_pick")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("53", "push        ebx")
    a.raw("8B D8", "mov         ebx,eax")
    a.call("kart_slot")
    a.raw("8B C8", "mov         ecx,eax")
    t_mov(a, "eax", GP_POINTER)
    a.raw("8B 4C 88 %02X" % GP_SLOT_CHAR, "mov         ecx,dword ptr [eax+ecx*4+%s]" % _imm(GP_SLOT_CHAR))
    a.call("opp_perchar")
    a.jcc_short("jne", "kart_pick_store")
    t_cmp_imm8(a, "km_cn", 0)
    a.jcc_short("je", "kart_pick_store")
    a.call("kart_h")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B C3", "mov         eax,ebx")
    a.raw("2B C2", "sub         eax,edx")
    a.jcc_short("jb", "kart_pick_store")                  # a human player: the slot's
    a.raw("33 D2", "xor         edx,edx")
    t_mem(a, "F7", 6, "km_cn", "div         eax,dword ptr %s")
    disp = tdisp(a, "km_clist")
    a.raw("0F B6 8C 15 " + _le(disp), "movzx       ecx,byte ptr [ebp+edx+%08Xh]" % disp)
    a.label("kart_pick_store")
    a.raw("83 F9 %02X" % (CHARS - 1), "cmp         ecx,%s" % _imm(CHARS - 1))
    a.jcc_short("jbe", "kart_pick_char")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("kart_pick_char")
    a.raw("83 FB %02X" % KARTS_MAX, "cmp         ebx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "kart_pick_done")
    disp = tdisp(a, "km_char")
    a.raw("88 8C 1D " + _le(disp), "mov         byte ptr [ebp+ebx+%08Xh],cl" % disp)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "kart_pick_done")
    t_mem(a, "0F AB", 1, "km_omask", "bts         dword ptr %s,ecx")
    a.label("kart_pick_done")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("5B", "pop         ebx")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # The characters the computer karts take in turn with "Pro Fahrer" (model.char_order): eax =
    # GameParameters, ecx = the human players (1 or 2), ebp = tune_T. First the characters of slots
    # ecx..6 that are on ("An" of "Fahrer"; every one without its marker), then those of slots
    # 0..ecx-1; none on: slots ecx..6. Into km_clist, km_cn. Returns eax = how many, edx = how many
    # of them no human drives; keeps the other registers.
    a.label("chars_list")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("51", "push        ecx")                        # [esp] the human players
    a.raw("8B D8", "mov         ebx,eax")
    t_lea(a, "edi", "km_clist")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("8B F1", "mov         esi,ecx")
    a.label("chars_list_others")
    a.raw("83 FE 07", "cmp         esi,7")
    a.jcc_short("jae", "chars_list_others_done")
    a.raw("8B 44 B3 %02X" % GP_SLOT_CHAR, "mov         eax,dword ptr [ebx+esi*4+%s]" % _imm(GP_SLOT_CHAR))
    a.call("chars_add")
    a.raw("46", "inc         esi")
    a.jmp_short("chars_list_others")
    a.label("chars_list_others_done")
    a.raw("52", "push        edx")                        # [esp] how many no human drives, [esp+4] humans
    a.raw("33 F6", "xor         esi,esi")
    a.label("chars_list_humans")
    a.raw("3B 74 24 04", "cmp         esi,dword ptr [esp+4]")
    a.jcc_short("jae", "chars_list_humans_done")
    a.raw("8B 44 B3 %02X" % GP_SLOT_CHAR, "mov         eax,dword ptr [ebx+esi*4+%s]" % _imm(GP_SLOT_CHAR))
    a.call("chars_add")
    a.raw("46", "inc         esi")
    a.jmp_short("chars_list_humans")
    a.label("chars_list_humans_done")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jne", "chars_list_done")
    a.raw("8B 74 24 04", "mov         esi,dword ptr [esp+4]")  # none on: the computer karts' slots
    a.label("chars_list_slots")
    a.raw("8B 44 B3 %02X" % GP_SLOT_CHAR, "mov         eax,dword ptr [ebx+esi*4+%s]" % _imm(GP_SLOT_CHAR))
    a.raw("88 04 3A", "mov         byte ptr [edx+edi],al")
    a.raw("42", "inc         edx")
    a.raw("46", "inc         esi")
    a.raw("83 FE 07", "cmp         esi,7")
    a.jcc_short("jb", "chars_list_slots")
    a.raw("89 14 24", "mov         dword ptr [esp],edx")
    a.label("chars_list_done")
    t_mem(a, "89", 2, "km_cn", "mov         dword ptr %s,edx")
    a.raw("8B C2", "mov         eax,edx")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")
    # eax = a character, ebx = GameParameters: if it is on, into [edi+edx] and edx + 1. Clobbers eax.
    a.label("chars_add")
    a.raw("83 F8 %02X" % (CHARS - 1), "cmp         eax,%s" % _imm(CHARS - 1))
    a.jcc_short("ja", "chars_add_done")
    a.raw("81 BB %s %s" % (_le(CHARS_ON_MARK), _le(CHARS_ON_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (CHARS_ON_MARK, _imm(CHARS_ON_MAGIC)))
    a.jcc_short("jne", "chars_add_on")                    # no marker yet: every character on
    a.raw("83 BC 83 %s 00" % _le(CHAR_ON_VALUES), "cmp         dword ptr [ebx+eax*4+%08Xh],0" % CHAR_ON_VALUES)
    a.jcc_short("je", "chars_add_done")
    a.label("chars_add_on")
    a.raw("88 04 3A", "mov         byte ptr [edx+edi],al")
    a.raw("42", "inc         edx")
    a.label("chars_add_done")
    a.raw("C3", "ret")

    # The name of a computer kart on the result pages (model.char_group): eax = the kart number ->
    # eax = the slot whose driver name it shows (the slot of its character, km_char), edx = its
    # number among the karts of that character (1: none shown). ebp = tune_T; keeps the others.
    a.label("kart_name")
    a.raw("51", "push        ecx")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("8B D8", "mov         ebx,eax")
    disp = tdisp(a, "km_char")
    a.raw("0F B6 8C 1D " + _le(disp), "movzx       ecx,byte ptr [ebp+ebx+%08Xh]" % disp)
    a.raw("BA 01 00 00 00", "mov         edx,1")
    a.raw("33 F6", "xor         esi,esi")
    a.label("kart_name_count")
    a.raw("3B F3", "cmp         esi,ebx")
    a.jcc_short("jae", "kart_name_counted")
    a.raw("38 8C 35 " + _le(disp), "cmp         byte ptr [ebp+esi+%08Xh],cl" % disp)
    a.jcc_short("jne", "kart_name_other")
    a.raw("42", "inc         edx")
    a.label("kart_name_other")
    a.raw("46", "inc         esi")
    a.jmp_short("kart_name_count")
    a.label("kart_name_counted")
    t_mov(a, "eax", GP_POINTER)
    a.raw("33 F6", "xor         esi,esi")
    a.label("kart_name_slot")
    a.raw("39 4C B0 %02X" % GP_SLOT_CHAR, "cmp         dword ptr [eax+esi*4+%s],ecx" % _imm(GP_SLOT_CHAR))
    a.jcc_short("je", "kart_name_found")
    a.raw("46", "inc         esi")
    a.raw("83 FE 07", "cmp         esi,7")
    a.jcc_short("jb", "kart_name_slot")
    a.raw("8B C3", "mov         eax,ebx")                 # (no slot has it: the kart's own slot)
    a.call("kart_slot")
    a.raw("8B F0", "mov         esi,eax")
    a.label("kart_name_found")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # The computer kart's strength (0x43A488, 0x43A5A6; ecx = car, eax = GameParameters kept):
    # edx = the slot of its kart number.
    a.label("kart_strength")
    a.raw("8B 91 " + _le(CAR_KART_NUMBER), "mov         edx,dword ptr [ecx+%08Xh]" % CAR_KART_NUMBER)
    a.raw("83 FA 07", "cmp         edx,7")
    a.jcc_short("jb", "kart_strength_done")
    a.raw("50", "push        eax")
    a.raw("8B C2", "mov         eax,edx")
    a.call("kart_slot")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("58", "pop         eax")
    a.label("kart_strength_done")
    a.raw("C3", "ret")

    # The championship grid (0x40650D, ebx = place on the grid, eax = GameParameters): the kart
    # of each place from the standings of all karts (km_order; race 1: the reverse of the kart
    # numbers, so player 1 starts last as in the game). With "Startplatz: ganz hinten" the human
    # players (kart numbers below km_humans) take the last places in the order of their
    # standings, the computer karts the others in theirs (model.champ_grid).
    a.label("kart_grid")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_tour(a, TOUR_KARTS)
    a.jcc_near("jb", "kart_grid_order")
    a.raw("81 B8 %s %s" % (_le(STARTPOS_MARK), _le(STARTPOS_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STARTPOS_MARK, _imm(STARTPOS_MAGIC)))
    a.jcc_short("jne", "kart_grid_order")
    a.raw("83 B8 %s 00" % _le(STARTPOS_VALUE), "cmp         dword ptr [eax+%08Xh],0" % STARTPOS_VALUE)
    a.jcc_short("je", "kart_grid_order")
    a.raw("60", "pushad")
    t_mov(a, "edx", "km_humans")
    t_mov(a, "ecx", "km_n")
    a.raw("2B CA", "sub         ecx,edx")       # the first place of the human players
    a.raw("33 C0", "xor         eax,eax")       # eax: a human player wanted
    a.raw("8B FB", "mov         edi,ebx")       # edi: how many of them to pass
    a.raw("2B F9", "sub         edi,ecx")
    a.jcc_short("jae", "kart_grid_human")
    a.raw("8B FB", "mov         edi,ebx")
    a.jmp_short("kart_grid_find")
    a.label("kart_grid_human")
    a.raw("40", "inc         eax")
    a.label("kart_grid_find")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("kart_grid_next")
    km_op(a, "8B", 6, "km_order", "mov         esi,dword ptr %s", "ecx")
    a.raw("3B F2", "cmp         esi,edx")
    a.jcc_short("jb", "kart_grid_is_human")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "kart_grid_skip")
    a.jmp_short("kart_grid_count")
    a.label("kart_grid_is_human")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_grid_skip")
    a.label("kart_grid_count")
    a.raw("4F", "dec         edi")
    a.jcc_short("js", "kart_grid_found")
    a.label("kart_grid_skip")
    a.raw("41", "inc         ecx")
    t_mem(a, "3B", 1, "km_n", "cmp         ecx,dword ptr %s")
    a.jcc_short("jb", "kart_grid_next")
    km_op(a, "8B", 6, "km_order", "mov         esi,dword ptr %s", "ebx")   # (not found: the standings)
    a.label("kart_grid_found")
    a.raw("89 74 24 04", "mov         dword ptr [esp+4],esi")   # esi of the popad
    a.raw("61", "popad")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")
    a.label("kart_grid_order")
    km_op(a, "8B", 6, "km_order", "mov         esi,dword ptr %s", "ebx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # The kart sheet (0x42FF65, esi = car): eax = the slot, so a copy has its slot's colour
    # (CART_sheet2..7.bmp; there are no more).
    a.label("kart_sheet")
    a.raw("8B 86 " + _le(CAR_KART_NUMBER), "mov         eax,dword ptr [esi+%08Xh]" % CAR_KART_NUMBER)
    a.jmp("kart_slot")

    # The human players' input object has one byte per kart at +48h, for kart numbers 0..6
    # (0x431F89, esi = car): no byte for the others. Leaves edi = kart number, eax = the object.
    a.label("kart_flag")
    a.raw("8B BE " + _le(CAR_KART_NUMBER), "mov         edi,dword ptr [esi+%08Xh]" % CAR_KART_NUMBER)
    a.call(PLAYER_FLAGS_GET)
    a.raw("83 FF 07", "cmp         edi,7")
    a.jcc_short("jae", "kart_flag_done")
    a.raw("C6 44 38 48 00", "mov         byte ptr [eax+edi+48h],0")
    a.label("kart_flag_done")
    a.raw("C3", "ret")

    # GameMK2's planners [7] at +E8h -> km_planners [KARTS_MAX]
    pl_access(a, "pl_set_edi_eax", "89", 0, "edi", "mov         dword ptr %s,eax")
    pl_access(a, "pl_get_edi_edx", "8B", 2, "edi", "mov         edx,dword ptr %s")
    pl_access(a, "pl_get_ecx_ecx", "8B", 1, "ecx", "mov         ecx,dword ptr %s")
    pl_access(a, "pl_get_ebx_eax", "8B", 0, "ebx", "mov         eax,dword ptr %s")
    pl_access(a, "pl_set_ebx_eax", "89", 0, "ebx", "mov         dword ptr %s,eax")
    pl_access(a, "pl_get_ebx_ecx", "8B", 1, "ebx", "mov         ecx,dword ptr %s")
    for reg, code in (("ebx", 0x9D), ("edi", 0xBD)):
        a.label("pl_base_" + reg)
        a.raw("55", "push        ebp")
        a.call("tune_base")
        disp = tdisp(a, "km_planners")
        a.raw("8D %02X %s" % (code, _le(disp)), "lea         %s,[ebp+%08Xh]" % (reg, disp))
        a.raw("5D", "pop         ebp")
        a.raw("C3", "ret")
    a.label("pl_clear")                                     # race start: no planners yet
    a.raw("60", "pushad")
    a.call("tune_base")
    t_lea(a, "edi", "km_planners")
    a.raw("B9 " + _le(KARTS_MAX), "mov         ecx,%s" % _imm(KARTS_MAX))
    a.raw("33 C0", "xor         eax,eax")
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    # ... and no power-ups of the race before: pu_clear runs only at player 1's first HUD frame,
    # and the item boxes (pu_box) read the fake boxes of PU_TAB before it. After "Rennen
    # wiederholen" those were freed objects: a crash at pu_box (user 2026-12-12, Moorhuhn X).
    t_lea(a, "edi", PU_TAB)
    a.raw("B9 " + _le(PU_N * PU_SIZE // 4), "mov         ecx,%s" % _imm(PU_N * PU_SIZE // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    t_store(a, "km_box_n", 0)                             # ... and no item boxes (box_reg)
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Race end of a championship (jump from 0x40760B, ecx = GameParameters, back to 0x40765E):
    # the kart and its time at every place (km_rank, km_time); for the game's lists the karts of
    # its slots 0..6 in their order (GameParameters+1A8h), copies left out.
    a.label("kart_ranks")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("33 DB", "xor         ebx,ebx")
    a.raw("33 FF", "xor         edi,edi")
    a.label("kart_ranks_loop")
    a.raw("53", "push        ebx")
    a.call(RACE_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(RACE_KART_AT_RANK)
    km_op(a, "89", 0, "km_rank", "mov         dword ptr %s,eax", "ebx")
    a.raw("50", "push        eax")
    a.raw("6A FF", "push        0FFFFFFFFh")             # the whole race
    a.raw("50", "push        eax")
    a.call(RACE_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(RACE_KART_TIME)
    a.raw("58", "pop         eax")
    km_op(a, "D9", 3, "km_time", "fstp        dword ptr %s", "eax")
    a.raw("83 F8 07", "cmp         eax,7")
    a.jcc_short("jae", "kart_ranks_next")                 # a copy: not in the game's lists
    a.raw("83 FF 07", "cmp         edi,7")
    a.jcc_short("jae", "kart_ranks_next")
    a.raw("89 84 BE " + _le(GP_RANK_KART), "mov         dword ptr [esi+edi*4+%08Xh],eax" % GP_RANK_KART)
    a.raw("47", "inc         edi")
    a.label("kart_ranks_next")
    a.raw("43", "inc         ebx")
    t_mem(a, "3B", 3, "km_n", "cmp         ebx,dword ptr %s")
    a.jcc_short("jb", "kart_ranks_loop")
    t_store(a, "km_page", 0)
    a.raw("61", "popad")
    a.jmp(RACE_END_RANKS_BACK)
    emit_standings(a)
    emit_result_rows(a)
    emit_result_pages(a)
    emit_trophy_place(a)
    if crash_log:
        emit_crash_log(a)
    emit_result_data(a)


def grid_frac(a, tag):
    """st0 = frac(st0 + s) as the car update computes the path position from the start line:
    s = 0.5 on Sumpf, whose path starts half a lap off (0x432F5C). Keeps the registers but eax."""
    t_cmp_imm8(a, TRACK_NOW, 8)
    a.jcc_short("jne", "grid_frac_%s" % tag)
    t_mem(a, "D8", 0, FLOAT_HALF, "fadd        dword ptr %s")
    a.label("grid_frac_%s" % tag)
    t_mem(a, "D8", 2, FLOAT_ONE, "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "grid_frac_%s_done" % tag)
    t_mem(a, "D8", 4, FLOAT_ONE, "fsub        dword ptr %s")
    a.label("grid_frac_%s_done" % tag)


def emit_long_grid(a):
    """A long grid (issue #16): the karts behind the start line, the start animations of far karts."""
    # The progress (car+220h) of a kart that starts behind the line, while the front of the grid
    # stands past it: the game counts it from 0.97, so it was a lap ahead of the front all race
    # (place on the HUD, the finish place). Before the start (race phase 0 / 1) each kart gets
    # its laps to add (km_lapfix): -1 when its path position is more than half a lap above the
    # front's (km_front), +1 when more than half a lap below. Racing, they are added. In place of
    # "fstp [esi+220h]" at LAP_PROG_SITE: st0 = the progress, st1 = the path position.
    a.label("lap_prog")
    a.raw("55", "push        ebp")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call("tune_base")
    a.raw("8B 96 " + _le(CAR_KART), "mov         edx,dword ptr [esi+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "lap_prog_store")
    a.raw("83 BE %s 02" % _le(CAR_PHASE), "cmp         dword ptr [esi+%08Xh],2" % CAR_PHASE)
    a.jcc_short("jge", "lap_prog_add")
    ins(a, f"mov ecx,[ebp+{at(a, 'km_lap0')}]; mov [esi+{CAR_LAPS}],ecx")      # the laps of this race (payload/laps.py)
    t_mem(a, "D9", 0, "km_front", "fld         dword ptr %s")
    grid_frac(a, "lap")
    a.raw("D8 EA", "fsubr       st,st(2)")                     # path position - front
    a.raw("33 C9", "xor         ecx,ecx")
    t_mem(a, "D8", 2, FLOAT_HALF, "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "lap_prog_ahead")
    a.raw("49", "dec         ecx")                             # behind the line: a lap less
    a.label("lap_prog_ahead")
    a.raw("D9 E0", "fchs")
    t_mem(a, "D8", 2, FLOAT_HALF, "fcom        dword ptr %s")
    fpu_flags(a, 0x41)
    a.jcc_short("jne", "lap_prog_flag")
    a.raw("41", "inc         ecx")                             # past the line, the front behind it
    a.label("lap_prog_flag")
    a.raw("DD D8", "fstp        st(0)")
    km_op(a, "88", 1, "km_lapfix", "mov         byte ptr %s,cl", idx="edx", scale=1)
    a.raw("D9 EE", "fldz")                                     # no run-out yet (runout)
    km_op(a, "D9", 3, "km_run", "fstp        dword ptr %s", idx="edx")
    a.label("lap_prog_add")
    km_op(a, "0F BE", 1, "km_lapfix", "movsx       ecx,byte ptr %s", idx="edx", scale=1)
    a.raw("51", "push        ecx")
    a.raw("DA 04 24", "fiadd       dword ptr [esp]")
    a.raw("59", "pop         ecx")
    a.label("lap_prog_store")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("D9 9E " + _le(0x220), "fstp        dword ptr [esi+00000220h]")
    a.raw("C3", "ret")

    # The start animation of a kart far from the camera: the chooser (fn 0x42D6C0) waits while
    # the driver model blends, and the blend runs on only while the model is drawn. A failed start
    # (state 10) held the kart at the line until the player came near, a turbo start (11) kept
    # its boost. In these two states the chooser runs on. In place of "call [eax+60h]; test al,al"
    # at ANIM_BUSY_SITE (ecx = the model, esi = the car); the flags as there.
    a.label("anim_busy")
    a.raw("FF 50 60", "call        dword ptr [eax+60h]")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("je", "anim_busy_done")
    a.raw("83 BE %s 0A" % _le(CAR_ANIM), "cmp         dword ptr [esi+%08Xh],0Ah" % CAR_ANIM)
    a.jcc_short("je", "anim_busy_free")
    a.raw("83 BE %s 0B" % _le(CAR_ANIM), "cmp         dword ptr [esi+%08Xh],0Bh" % CAR_ANIM)
    a.jcc_short("jne", "anim_busy_done")
    a.label("anim_busy_free")
    a.raw("32 C0", "xor         al,al")
    a.label("anim_busy_done")
    a.raw("C3", "ret")

    # The landing of a kart that was set back (LAND_AIR_SITE, in place of the load of CAR_AIR that the
    # chooser compares with 0.3 s; esi = the car): in animation 20 of a running race LAND_AIR_ADD more.
    # Clobbers eax (fnstsw ax follows).
    a.label("land_air")
    a.raw("D9 86 " + _le(CAR_AIR), "fld         dword ptr [esi+%08Xh]" % CAR_AIR)
    a.raw("83 BE %s %02X" % (_le(CAR_ANIM), ANIM_BACK), "cmp         dword ptr [esi+%08Xh],%s" % (CAR_ANIM, _imm(ANIM_BACK)))
    a.jcc_short("jne", "land_air_done")
    a.raw("A1 " + _le(CAR_MANAGER), "mov         eax,dword ptr ds:[%08Xh]" % CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "land_air_done")
    a.raw("83 78 20 00", "cmp         dword ptr [eax+20h],0")     # before the start: the game's
    a.jcc_short("je", "land_air_done")
    add = struct.unpack("<I", struct.pack("<f", LAND_AIR_ADD))[0]
    a.raw("68 " + _le(add), "push        %s" % _imm(add))
    a.raw("D8 04 24", "fadd        dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.label("land_air_done")
    a.raw("C3", "ret")

    # BACK_END_SITE, "reset car" (esi = car+2Ch): animation 20 as the game, and the end of a hit's time and of an
    # X-Feld's brake. Keeps every register.
    a.label("back_end")
    a.raw("C7 86 %s %s" % (_le(CAR_ANIM - 0x2C), _le(ANIM_BACK)), "mov         dword ptr [esi+%08Xh],%s" % (CAR_ANIM - 0x2C, _imm(ANIM_BACK)))
    a.raw("C7 86 %s 00 00 00 00" % _le(CAR_HIT_T - 0x2C), "mov         dword ptr [esi+%08Xh],0" % (CAR_HIT_T - 0x2C))
    a.raw("C6 86 %s 00" % _le(CAR_XFIELD_FLAG - 0x2C), "mov         byte ptr [esi+%08Xh],0" % (CAR_XFIELD_FLAG - 0x2C))
    a.raw("C3", "ret")

    # The run-out after the finish: the computer driver braked a finished kart (state 3 / 4) to a
    # stop right behind the line, and with 50 karts the last ones hit that wall. Now a finished
    # kart drives on (ai_out caps its throttle) until it has driven RUNOUT_M metres (km_run +=
    # speed x frame time), then the stock brake. In place of "cmp eax,3; je; cmp eax,4; je" at
    # RUNOUT_SITE (eax = the state, ecx = the car); the site's je follows: equal = brake.
    # Keeps every register but eax.
    a.label("runout")
    a.raw("83 F8 03", "cmp         eax,3")
    a.jcc_short("je", "runout_fin")
    a.raw("83 F8 04", "cmp         eax,4")                     # not finished: not equal
    a.jcc_short("je", "runout_fin")
    a.raw("C3", "ret")
    a.label("runout_fin")
    a.raw("55", "push        ebp")
    a.raw("52", "push        edx")
    a.call("tune_base")
    a.raw("8B 91 " + _le(CAR_KART), "mov         edx,dword ptr [ecx+%08Xh]" % CAR_KART)
    a.raw("83 FA %02X" % KARTS_MAX, "cmp         edx,%s" % _imm(KARTS_MAX))
    a.jcc_short("jae", "runout_brake")
    km_op(a, "D9", 0, "km_run", "fld         dword ptr %s", idx="edx")
    t_mem(a, "D8", 3, "runout_m", "fcomp       dword ptr %s")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "runout_brake")                          # RUNOUT_M metres or more
    a.raw("D9 81 B4 02 00 00", "fld         dword ptr [ecx+000002B4h]")   # |velocity|
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 81 B8 02 00 00", "fld         dword ptr [ecx+000002B8h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 81 BC 02 00 00", "fld         dword ptr [ecx+000002BCh]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    a.raw("D8 8C 24 98 00 00 00", "fmul        dword ptr [esp+00000098h]")  # the frame time (8Ch + 4 + 8)
    km_op(a, "D8", 0, "km_run", "fadd        dword ptr %s", idx="edx")
    km_op(a, "D9", 3, "km_run", "fstp        dword ptr %s", idx="edx")
    a.raw("83 C8 01", "or          eax,1")                     # drive on: not equal
    a.jmp_short("runout_done")
    a.label("runout_brake")
    a.raw("33 C0", "xor         eax,eax")                      # brake: equal
    a.label("runout_done")
    a.raw("5A", "pop         edx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # ... and its throttle: at most RUNOUT_THR for a finished kart (a float compared as an int:
    # both signed, the cap positive). In place of ai_thr's call at 0x43AB69 (esi = the
    # controller, the throttle at +14h), then on into ai_thr with the same stack.
    a.label("ai_out")
    a.raw("50", "push        eax")
    a.raw("8B 46 10", "mov         eax,dword ptr [esi+10h]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ai_out_done")
    a.raw("83 B8 %s 03" % _le(CAR_PHASE), "cmp         dword ptr [eax+%08Xh],3" % CAR_PHASE)
    a.jcc_short("je", "ai_out_cap")
    a.raw("83 B8 %s 04" % _le(CAR_PHASE), "cmp         dword ptr [eax+%08Xh],4" % CAR_PHASE)
    a.jcc_short("jne", "ai_out_done")
    a.label("ai_out_cap")
    thr = struct.unpack("<i", struct.pack("<f", RUNOUT_THR))[0]
    a.raw("81 7E 14 " + _le(thr), "cmp         dword ptr [esi+14h],%s" % _imm(thr))
    a.jcc_short("jle", "ai_out_done")
    a.raw("C7 46 14 " + _le(thr), "mov         dword ptr [esi+14h],%s" % _imm(thr))
    a.label("ai_out_done")
    a.raw("58", "pop         eax")
    a.jmp("ai_thr")


def emit_standings(a):
    """The championship of all karts: its start (kart_champ) and the points after a race
    (kres_points)."""
    # The race start of a championship's first race (kart_champ, called for kart 0; ebp = tune_T):
    # no points, no time, and the standings the reverse of the kart numbers (the first grid).
    a.label("kart_champ")
    a.raw("60", "pushad")
    a.call(GP_GET)
    a.raw("8B 48 1C", "mov         ecx,dword ptr [eax+1Ch]")
    a.raw("83 F9 01", "cmp         ecx,1")
    a.jcc_short("je", "kart_champ_mode")
    a.raw("83 F9 03", "cmp         ecx,3")
    a.jcc_short("jne", "kart_champ_done")                 # not a championship
    a.label("kart_champ_mode")
    a.raw("83 78 %02X 00" % GP_CHAMP_RACE, "cmp         dword ptr [eax+%s],0" % _imm(GP_CHAMP_RACE))
    a.jcc_short("jne", "kart_champ_done")                 # not its first race
    t_lea(a, "edi", "km_pts")
    a.raw("B9 " + _le(2 * KARTS_MAX), "mov         ecx,%s" % _imm(2 * KARTS_MAX))   # km_pts, km_tot
    a.raw("33 C0", "xor         eax,eax")
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.label("kart_champ_order")
    t_mov(a, "ecx", "km_n")
    a.raw("49", "dec         ecx")
    a.raw("2B C8", "sub         ecx,eax")
    km_op(a, "89", 1, "km_order", "mov         dword ptr %s,ecx", "eax")
    a.raw("40", "inc         eax")
    t_mem(a, "3B", 0, "km_n", "cmp         eax,dword ptr %s")
    a.jcc_short("jb", "kart_champ_order")
    a.label("kart_champ_rest")                            # fewer than 7 karts: places km_n..6 get
    a.raw("83 F8 07", "cmp         eax,7")                # karts km_n..6, no human, no points
    a.jcc_short("jae", "kart_champ_done")
    km_op(a, "89", 0, "km_order", "mov         dword ptr %s,eax", "eax")
    a.raw("40", "inc         eax")
    a.jmp_short("kart_champ_rest")
    a.label("kart_champ_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # In place of the call of fn 0x421220 (the result page's "Weiter", 0x421C04): every kart gets
    # the points of its place (kart_points) and its time; the standings sorted by
    # points, then time (insertion sort, so equal karts keep the order of their numbers); slots
    # 0..6 into the game's arrays, the first 7 of the standings into +1FCh (the trophy page and
    # the patch's statistics read it). Ends in the game's own save of settings.dat.
    a.label("kres_points")
    a.raw("83 EC 40", "sub         esp,40h")
    for r in ("53", "55", "56", "57"):
        a.raw(r, "push        %s" % {"53": "ebx", "55": "ebp", "56": "esi", "57": "edi"}[r])
    a.call("tune_base")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("kres_points_add")
    km_op(a, "8B", 0, "km_rank", "mov         eax,dword ptr %s", "ebx")
    km_op(a, "D9", 0, "km_tot", "fld         dword ptr %s", "eax")
    km_op(a, "D8", 0, "km_time", "fadd        dword ptr %s", "eax")
    km_op(a, "D9", 3, "km_tot", "fstp        dword ptr %s", "eax")
    a.raw("8B F0", "mov         esi,eax")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("kart_points")
    km_op(a, "01", 0, "km_pts", "add         dword ptr %s,eax", "esi")
    a.raw("43", "inc         ebx")
    t_mem(a, "3B", 3, "km_n", "cmp         ebx,dword ptr %s")
    a.jcc_short("jb", "kres_points_add")
    a.raw("33 C0", "xor         eax,eax")
    a.label("kres_points_init")
    km_op(a, "89", 0, "km_order", "mov         dword ptr %s,eax", "eax")
    a.raw("40", "inc         eax")
    t_mem(a, "3B", 0, "km_n", "cmp         eax,dword ptr %s")
    a.jcc_short("jb", "kres_points_init")
    a.raw("BE 01 00 00 00", "mov         esi,1")
    a.label("kres_points_sort")                           # esi = i, edi = the kart at i, ebx = j
    km_op(a, "8B", 7, "km_order", "mov         edi,dword ptr %s", "esi")
    a.raw("8B DE", "mov         ebx,esi")
    a.label("kres_points_shift")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "kres_points_put")
    km_op(a, "8B", 2, "km_order", "mov         edx,dword ptr %s", "ebx", adj=-4)
    km_op(a, "8B", 0, "km_pts", "mov         eax,dword ptr %s", "edi")
    km_op(a, "3B", 0, "km_pts", "cmp         eax,dword ptr %s", "edx")
    a.jcc_short("jg", "kres_points_move")
    a.jcc_short("jl", "kres_points_put")
    km_op(a, "D9", 0, "km_tot", "fld         dword ptr %s", "edi")
    km_op(a, "D8", 3, "km_tot", "fcomp       dword ptr %s", "edx")
    fpu_flags(a, 0x01)
    a.jcc_short("je", "kres_points_put")                  # not less time
    a.label("kres_points_move")
    km_op(a, "89", 2, "km_order", "mov         dword ptr %s,edx", "ebx")
    a.raw("4B", "dec         ebx")
    a.jmp_short("kres_points_shift")
    a.label("kres_points_put")
    km_op(a, "89", 7, "km_order", "mov         dword ptr %s,edi", "ebx")
    a.raw("46", "inc         esi")
    t_mem(a, "3B", 6, "km_n", "cmp         esi,dword ptr %s")
    a.jcc_short("jb", "kres_points_sort")
    a.call(GP_GET)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("kres_points_gp")
    for label, off in (("km_pts", GP_CHAMP_POINTS), ("km_tot", GP_CHAMP_TIME), ("km_order", GP_CHAMP_ORDER)):
        km_op(a, "8B", 0, label, "mov         eax,dword ptr %s", "ebx")
        a.raw("89 84 9E " + _le(off), "mov         dword ptr [esi+ebx*4+%08Xh],eax" % off)
    a.raw("43", "inc         ebx")
    a.raw("83 FB 07", "cmp         ebx,7")
    a.jcc_short("jb", "kres_points_gp")
    t_store(a, "km_page", 0)
    a.jmp(CHAMP_POINTS_SAVE)


# The frame of the row filler (kres_rows): a text buffer, a temporary std::string, the loop's values
RF_BUF, RF_TMP, RF_R, RF_C, RF_ROW, RF_LO, RF_HI, RF_HL, RF_K, RF_H, RF_GP, RF_N = (
    0, 0x80, 0xA0, 0xA4, 0xA8, 0xAC, 0xB0, 0xB4, 0xB8, 0xBC, 0xC0, 0xC4)
RF = 0xC8


def rf(a, op, r, off, text):
    if off == 0:                                          # [esp]: no displacement
        a.raw("%s %02X 24" % (op, 0x04 | r << 3), text % "[esp]")
    else:
        esp_op(a, op, r, off, text)


def rf_cell(a, cell):
    """kres_cell into cell `cell` of the row (eax = the text)."""
    rf(a, "8B", 1, RF_ROW, "mov         ecx,dword ptr %s")
    if cell:
        a.raw("83 C1 %02X" % (0x1C * cell), "add         ecx,%s" % _imm(0x1C * cell))
    rf(a, "8B", 2, RF_HL, "mov         edx,dword ptr %s")
    a.call("kres_cell_name" if cell == 1 else "kres_cell")


def emit_result_rows(a):
    """The rows of the result pages (kres_race, kres_stand, kres_cell)."""
    # The name cell: as kres_cell, but from 10 karts on behind RES_NAME_PAD (the game's place
    # column has room for one digit, and <scale> has no effect in a cell).
    a.label("kres_cell_name")
    a.raw("56", "push        esi")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("50", "push        eax")
    t_mov(a, "ecx", "km_n")
    a.raw("83 F9 0A", "cmp         ecx,0Ah")
    a.jcc_short("jb", "kres_cell_plain")
    t_lea(a, "eax", "kres_f_name")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "kres_cell_fmt")
    t_lea(a, "eax", "kres_f_namehl")
    a.jmp_short("kres_cell_fmt")

    # A cell of a row: eax = its text, ecx = the row's std::string, edx = 1 for a human player
    # (highlighted). ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("kres_cell")
    a.raw("56", "push        esi")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("50", "push        eax")
    a.label("kres_cell_plain")
    t_lea(a, "eax", "kres_f_plain")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "kres_cell_fmt")
    t_lea(a, "eax", "kres_f_hl")
    a.label("kres_cell_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call(STR_FORMAT)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("54", "push        esp")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(STR_ASSIGN)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # In place of the fillers of the 7 rows (5 strings of 1Ch each, rows 8Ch apart; thiscall,
    # ecx = menu, [esp+4] = the rows): the race page (call of fn 0x421000 at 0x424196: place,
    # name, time, "+ points of the place", points so far) and the standings (call of fn 0x4216F0
    # at 0x424977: place, name, total time, empty, points). The rows: every human player and the
    # computer karts km_page * (7 - h) .. + 7 - h in the order of the page.
    a.label("kres_race")
    a.raw("60", "pushad")
    a.raw("33 DB", "xor         ebx,ebx")
    a.jmp_short("kres_rows")
    a.label("kres_stand")
    a.raw("60", "pushad")
    a.raw("BB 01 00 00 00", "mov         ebx,1")
    a.label("kres_rows")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("81 EC " + _le(RF), "sub         esp,%s" % _imm(RF))
    rf(a, "8B", 0, RF + 0x24, "mov         eax,dword ptr %s")
    rf(a, "89", 0, RF_ROW, "mov         dword ptr %s,eax")
    a.call(GP_GET)
    rf(a, "89", 0, RF_GP, "mov         dword ptr %s,eax")
    a.call("kart_h")
    rf(a, "89", 0, RF_H, "mov         dword ptr %s,eax")
    a.raw("B9 07 00 00 00", "mov         ecx,7")
    a.raw("2B C8", "sub         ecx,eax")
    t_mov(a, "eax", "km_page")
    a.raw("0F AF C1", "imul        eax,ecx")
    rf(a, "89", 0, RF_LO, "mov         dword ptr %s,eax")
    a.raw("03 C1", "add         eax,ecx")
    rf(a, "89", 0, RF_HI, "mov         dword ptr %s,eax")
    a.raw("33 C0", "xor         eax,eax")
    for off in (RF_R, RF_C, RF_N):
        rf(a, "89", 0, off, "mov         dword ptr %s,eax")
    t_lea(a, "edi", "km_rank")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "kres_rows_loop")
    t_lea(a, "edi", "km_order")
    a.label("kres_rows_loop")
    rf(a, "8B", 0, RF_R, "mov         eax,dword ptr %s")
    t_mem(a, "3B", 0, "km_n", "cmp         eax,dword ptr %s")
    a.jcc_near("jae", "kres_rows_done")
    a.raw("8B 04 87", "mov         eax,dword ptr [edi+eax*4]")
    rf(a, "89", 0, RF_K, "mov         dword ptr %s,eax")
    a.raw("33 D2", "xor         edx,edx")
    rf(a, "3B", 0, RF_H, "cmp         eax,dword ptr %s")
    a.jcc_short("jb", "kres_rows_human")
    rf(a, "8B", 1, RF_C, "mov         ecx,dword ptr %s")
    rf(a, "FF", 0, RF_C, "inc         dword ptr %s")
    rf(a, "3B", 1, RF_LO, "cmp         ecx,dword ptr %s")
    a.jcc_near("jl", "kres_rows_next")
    rf(a, "3B", 1, RF_HI, "cmp         ecx,dword ptr %s")
    a.jcc_near("jge", "kres_rows_next")
    a.jmp_short("kres_rows_show")
    a.label("kres_rows_human")
    a.raw("42", "inc         edx")
    a.label("kres_rows_show")
    rf(a, "89", 2, RF_HL, "mov         dword ptr %s,edx")
    a.raw("83 BC 24 %s 07" % _le(RF_N), "cmp         dword ptr [esp+%08Xh],7" % RF_N)
    a.jcc_near("jae", "kres_rows_next")
    # the place
    rf(a, "8B", 0, RF_R, "mov         eax,dword ptr %s")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    k_printf(a, "kres_f_rank", RF_BUF, 1)
    rf(a, "8D", 0, RF_BUF, "lea         eax,%s")
    rf_cell(a, 0)
    # the name: a human player's slot's driver; a computer kart's character with its number
    # among the karts of that character from 2 on ("Hank 2"; kart_name)
    rf(a, "8B", 0, RF_K, "mov         eax,dword ptr %s")
    rf(a, "3B", 0, RF_H, "cmp         eax,dword ptr %s")
    a.jcc_short("jb", "kres_rows_slot")
    a.call("kart_name")
    a.raw("83 FA 01", "cmp         edx,1")
    a.jcc_short("jne", "kres_rows_copy")
    a.label("kres_rows_slot")
    a.raw("6B C0 1C", "imul        eax,eax,1Ch")
    rf(a, "8B", 1, RF_GP, "mov         ecx,dword ptr %s")
    a.raw("8D 8C 01 " + _le(GP_KART_NAME), "lea         ecx,[ecx+eax+%08Xh]" % GP_KART_NAME)
    a.call(STR_CSTR)
    a.jmp_short("kres_rows_name")
    a.label("kres_rows_copy")
    a.raw("52", "push        edx")                     # the number
    a.raw("6B C0 1C", "imul        eax,eax,1Ch")
    rf(a, "8B", 1, RF_GP + 4, "mov         ecx,dword ptr %s")
    a.raw("8D 8C 01 " + _le(GP_KART_NAME), "lea         ecx,[ecx+eax+%08Xh]" % GP_KART_NAME)
    a.call(STR_CSTR)
    a.raw("50", "push        eax")                     # the slot's name
    k_printf(a, "kres_f_copy", RF_BUF, 2)
    rf(a, "8D", 0, RF_BUF, "lea         eax,%s")
    a.label("kres_rows_name")
    rf_cell(a, 1)
    # the time: of the race, or all races so far
    rf(a, "8B", 0, RF_K, "mov         eax,dword ptr %s")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "kres_rows_race_t")
    km_op(a, "FF", 6, "km_tot", "push        dword ptr %s", "eax")
    a.jmp_short("kres_rows_time")
    a.label("kres_rows_race_t")
    km_op(a, "FF", 6, "km_time", "push        dword ptr %s", "eax")
    a.label("kres_rows_time")
    rf(a, "8D", 0, RF_TMP + 4, "lea         eax,%s")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    rf_cell(a, 2)
    rf(a, "8D", 1, RF_TMP, "lea         ecx,%s")
    a.call(STR_DTOR)
    # the race page: the points of the place
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("jne", "kres_rows_points")
    rf(a, "8B", 1, RF_R, "mov         ecx,dword ptr %s")
    a.call("kart_points")
    a.raw("50", "push        eax")
    k_printf(a, "kres_f_plus", RF_BUF, 1)
    rf(a, "8D", 0, RF_BUF, "lea         eax,%s")
    rf_cell(a, 3)
    # the points (before this race's on the race page)
    a.label("kres_rows_points")
    rf(a, "8B", 0, RF_K, "mov         eax,dword ptr %s")
    km_op(a, "FF", 6, "km_pts", "push        dword ptr %s", "eax")
    k_printf(a, "kres_f_num", RF_BUF, 1)
    rf(a, "8D", 0, RF_BUF, "lea         eax,%s")
    rf_cell(a, 4)
    a.raw("81 84 24 %s 8C 00 00 00" % _le(RF_ROW), "add         dword ptr [esp+%08Xh],8Ch" % RF_ROW)
    rf(a, "FF", 0, RF_N, "inc         dword ptr %s")
    a.label("kres_rows_next")
    rf(a, "FF", 0, RF_R, "inc         dword ptr %s")
    a.jmp("kres_rows_loop")
    a.label("kres_rows_done")
    a.raw("81 C4 " + _le(RF), "add         esp,%s" % _imm(RF))
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")


def emit_result_data(a):
    """The formats of the result rows and the points tables (data: behind all code of the part,
    so dumpbin stays in step)."""
    a.label("kart_points_tab")
    a.data(b"".join(bytes(p) + bytes(CHAMP_POINTS_ROW - len(p)) for _, p in CHAMP_POINTS_TABLES),
           "the championship points of places 1..%d, one row per number of karts" % CHAMP_POINTS_ROW)
    for label, text in (("kres_f_rank", b"%d."),  ("kres_f_copy", b"%s %d"), ("kres_f_plus", b"+ %d"),
                        ("kres_f_num", b"%d"), ("kres_f_plain", b"%s"),
                        ("kres_f_hl", b"<color " + RES_HL.encode() + b">%s</color>"),
                        ("kres_f_name", RES_NAME_PAD.encode() + b"%s"),
                        ("kres_f_namehl", b"<color " + RES_HL.encode() + b">" + RES_NAME_PAD.encode() + b"%s</color>")):
        a.label(label)
        a.data(text + b"\0", "'%s'" % text.decode())


def push_text_id(a, text_id):
    a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))


def emit_result_pages(a):
    """The page number of the result pages, an arrow item turned by left / right (kres_build,
    kres_update)."""
    # In place of page_build (Menu::SetPage, 0x413E20; ecx = menu, [esp+4] = address of the page):
    # the result pages 10h..12h get the page number below the rows when there is more than one page: "1 / 3" between two orange
    # arrows, as in the head of the lists of levels (user 2026-12-28), an arrow item for the mouse only (kres_update).
    a.label("kres_build")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")
    a.raw("83 E8 %02X" % RES_PAGES[0], "sub         eax,%s" % _imm(RES_PAGES[0]))
    a.raw("83 F8 %02X" % (RES_PAGES[1] - RES_PAGES[0]), "cmp         eax,%s" % _imm(RES_PAGES[1] - RES_PAGES[0]))
    a.jcc_near("ja", "page_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call("page_build")
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.call("kart_pages")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_near("jbe", "kres_build_done")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("50", "push        eax")                         # the pages
    t_mov(a, "eax", "km_page")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    push_text_id(a, TXT_RES_PAGE)
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")   # the items so far:
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")   # the arrow item's number
    a.raw("99", "cdq")
    a.raw("B9 %s" % _le(MENU_ITEM_SIZE), "mov         ecx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("F7 F9", "idiv        eax,ecx")
    t_mem(a, "89", 0, "km_btn", "mov         dword ptr %s,eax")
    a.raw("68 " + _le(RES_Y), "push        %s" % _imm(RES_Y))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.raw("C7 00 03 00 00 00", "mov         dword ptr [eax],3")   # an arrow item (like "Qualität")
    t_store(a, "km_reshover", 0)
    t_mov(a, "eax", "km_sel")                                # after a page turn: the button selected before
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kres_build_sel")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    t_store(a, "km_sel", 0)
    a.label("kres_build_sel")
    ins(a, f"mov eax,[esi+0x148]; mov [ebp+{at(a, 'km_resbtn')}],eax")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.label("kres_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # In place of result_update (0x4149CC; ecx = menu, [esp+4] = the frame time): left / right, or a click on an arrow of the page number, turn
    # the page (not past the first or the last) and build it again; everything else goes to the game's input of the result pages.
    # The page number is never selected (menu rule 30): after the game's input the selection goes back to the button that had it (km_resbtn). With the
    # mouse on it (km_reshover) the game gets it as the selection for its next look at the mouse, which so stays quiet and keeps the arrow clicked.
    page, sel, arrow, mouse = "[esi+0x140]", "[esi+0x148]", "[esi+0x14C]", "[esi+0x150]"
    btn, last, hover, shown = (f"[ebp+{at(a, name)}]" for name in ("km_btn", "km_resbtn", "km_reshover", "km_page"))
    ins(a, f"kres_update:; mov eax,[ecx+0x140]; sub eax,{RES_PAGES[0]}; cmp eax,{RES_PAGES[1] - RES_PAGES[0]}; ja. result_update",
        "push esi; push ebp; mov esi,ecx; call tune_base; call kart_pages; cmp eax,1; jbe. kres_update_game; push eax")
    for name, step in ((STR_MENU_LEFT, -1), (STR_MENU_RIGHT, 1)):
        t_lea(a, "eax", name)
        ins(a, f"call tune_pressed; mov edx,{step}; je. kres_update_turn")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne. kres_update_run; call ch_click; je kres_update_key",
        f"cmp {hover},0; je kres_update_run; mov edx,{arrow}; lea edx,[edx+edx-3]; cmp edx,1; je kres_update_click; cmp edx,-1; jne. kres_update_done",       # (a click on the number does nothing)
        "kres_update_click:; mov byte [esi+0x19D],1; jmp. kres_update_turn",                                           # (the mouse stays on the arrow)
        # Enter: for the button selected, wherever the mouse rests
        f"kres_update_key:; mov {hover},0; cmp {mouse},0; jle kres_update_run; mov {mouse},0x358637BD",
        # the game's input; [esp] = the page, +4 = the mouse was on the page number
        f"kres_update_run:; pop eax; push {hover}; cmp {hover},0; je kres_update_call; mov eax,{btn}; mov {sel},eax",
        f"kres_update_call:; push {page}; push [esp+20]; mov ecx,esi; call result_update; pop ecx; pop edx; cmp ecx,{page}; jne. kres_update_out",
        f"push eax; mov {hover},0; mov eax,{sel}; cmp eax,{btn}; je kres_update_own; test eax,eax; js. kres_update_back; mov {last},eax; jmp. kres_update_back",
        f"kres_update_own:; cmp {mouse},0; jg kres_update_mouse; test edx,edx; jne kres_update_back; cmp {last},0; mov {last},0; jne kres_update_back; mov eax,{btn}",
        # up from the first button came to the page number, the last item: on to the last button; down from that one: to the first
        f"kres_update_up:; dec eax; imul ecx,eax,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; test [ecx],1; je kres_update_up; mov {last},eax; jmp kres_update_back",
        f"kres_update_mouse:; mov {hover},1", f"kres_update_back:; mov eax,{last}; mov {sel},eax; pop eax", "kres_update_out:; pop ebp; pop esi; ret 4",
        # edx = -1 back, +1 forward
        f"kres_update_turn:; mov [ebp+{at(a, NAV_PEND)}],0; mov eax,{shown}; add eax,edx; js kres_update_done; cmp eax,[esp]; jae kres_update_done; mov {shown},eax",
        f"mov eax,{last}; mov [ebp+{at(a, 'km_sel')}],eax; call play_toggle; push {hover}; push {page}; mov ecx,esi")          # (play_toggle: the sound of the value arrows)
    a.call(PAGE_SET)
    ins(a, f"pop edx; mov {hover},edx", "kres_update_done:; pop eax; pop ebp; pop esi; mov eax,-99; ret 4",                          # (no page change of the game's own)
        "kres_update_game:; mov ecx,esi; pop ebp; pop esi; jmp. result_update")


def emit_trophy_place(a):
    """The trophy page with the place among all karts (kart_place, kart_place_title,
    kart_place_comment, kart_place_text)."""
    # In place of the game's search of kart 0 (and kart 1 in a championship of two) in the 7
    # places of +1FCh (0x41431C, back to 0x414371): eax = the human players' best place in
    # km_order (also into km_place). Keeps the other registers.
    a.label("kart_place")
    for r in ("53", "51", "55"):
        a.raw(r, "push        %s" % {"53": "ebx", "51": "ecx", "55": "ebp"}[r])
    a.call("tune_base")
    a.call("kart_h")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("33 C0", "xor         eax,eax")
    a.label("kart_place_loop")
    km_op(a, "8B", 1, "km_order", "mov         ecx,dword ptr %s", "eax")
    a.raw("3B CB", "cmp         ecx,ebx")
    a.jcc_short("jb", "kart_place_found")
    a.raw("40", "inc         eax")
    t_mem(a, "3B", 0, "km_n", "cmp         eax,dword ptr %s")
    a.jcc_short("jb", "kart_place_loop")
    a.raw("33 C0", "xor         eax,eax")
    a.label("kart_place_found")
    t_mem(a, "89", 0, "km_place", "mov         dword ptr %s,eax")
    for r in ("5D", "59", "5B"):
        a.raw(r, "pop         %s" % {"5D": "ebp", "59": "ecx", "5B": "ebx"}[r])
    a.raw("C3", "ret")

    # The place's text (0x4143DA, edi = the place): the game's 230h + place up to the seventh,
    # then TXT_KART_PLACE ("... %d. Platz!", filled in by kart_place_text).
    a.label("kart_place_title")
    a.raw("8D 87 " + _le(TXT_PLACE0), "lea         eax,[edi+%08Xh]" % TXT_PLACE0)
    a.raw("83 FF 07", "cmp         edi,7")
    a.jcc_short("jb", "kart_place_title_ok")
    a.raw("B8 " + _le(TXT_KART_PLACE), "mov         eax,%s" % _imm(TXT_KART_PLACE))
    a.label("kart_place_title_ok")
    a.raw("C3", "ret")

    # The comment below it (0x41444F): from the seventh place on the seventh's ("Kein Kommentar...").
    a.label("kart_place_comment")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("83 F8 06", "cmp         eax,6")
    a.jcc_short("jbe", "kart_place_comment_ok")
    a.raw("B8 06 00 00 00", "mov         eax,6")
    a.label("kart_place_comment_ok")
    a.raw("05 " + _le(TXT_COMMENT0), "add         eax,%s" % _imm(TXT_COMMENT0))
    a.raw("C3", "ret")

    # In place of the trophy page's GetText of the place (0x414409; thiscall, [esp+4] = out,
    # [esp+8] = id, [esp+0Ch] = line, ret 0Ch): TXT_KART_PLACE gets the place's number.
    a.label("kart_place_text")
    a.raw("81 7C 24 08 " + _le(TXT_KART_PLACE), "cmp         dword ptr [esp+8],%s" % _imm(TXT_KART_PLACE))
    a.jcc_near("jne", GET_TEXT)
    for _ in range(3):
        a.raw("FF 74 24 0C", "push        dword ptr [esp+0Ch]")
    a.call(GET_TEXT)
    a.raw("60", "pushad")
    a.raw("8B 74 24 24", "mov         esi,dword ptr [esp+24h]")
    a.call("tune_base")
    a.raw("81 EC A0 00 00 00", "sub         esp,0A0h")       # [esp] the text, [esp+80h] a std::string
    a.raw("8B CE", "mov         ecx,esi")
    a.call(STR_CSTR)
    t_mov(a, "ecx", "km_place")
    a.raw("41", "inc         ecx")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("54", "push        esp")
    a.raw("8D 8C 24 84 00 00 00", "lea         ecx,[esp+00000084h]")
    a.call(STR_CTOR)
    a.raw("8D 84 24 80 00 00 00", "lea         eax,[esp+00000080h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(STR_ASSIGN)
    a.raw("8D 8C 24 80 00 00 00", "lea         ecx,[esp+00000080h]")
    a.call(STR_DTOR)
    a.raw("81 C4 A0 00 00 00", "add         esp,0A0h")
    a.raw("61", "popad")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("C2 0C 00", "ret         0Ch")


def emit_crash_log(a):
    """Test aid: a vectored exception handler that writes the first KART_VEH_MAX exceptions of
    the system (code C0000000h and up) to log.txt, with the registers and 16 dwords of the stack;
    the game itself closes without a word on a crash. Installed at the first race start."""
    a.label("kart_veh_install")                         # ebp = tune_T
    a.raw("60", "pushad")
    t_lea(a, "eax", "upd_kernel32")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_LOADLIBRARY)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_veh_none")
    t_lea(a, "ecx", "kart_veh_name")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_GETPROCADDRESS)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "kart_veh_none")
    t_lea(a, "ecx", "kart_veh")
    a.raw("51", "push        ecx")
    a.raw("6A 01", "push        1")
    a.raw("FF D0", "call        eax")                     # AddVectoredExceptionHandler(1, kart_veh)
    a.label("kart_veh_none")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    a.label("kart_veh")                                 # stdcall (EXCEPTION_POINTERS*)
    a.raw("60", "pushad")
    a.raw("8B 74 24 24", "mov         esi,dword ptr [esp+24h]")
    a.raw("8B 1E", "mov         ebx,dword ptr [esi]")       # the record
    a.raw("8B 76 04", "mov         esi,dword ptr [esi+4]")  # the context
    a.raw("81 3B 00 00 00 C0", "cmp         dword ptr [ebx],0C0000000h")
    a.jcc_near("jb", "kart_veh_pass")
    a.call("tune_base")
    t_cmp_imm8(a, "km_veh_n", KART_VEH_MAX)
    a.jcc_near("jae", "kart_veh_pass")
    t_mem(a, "FF", 0, "km_veh_n", "inc         dword ptr %s")
    for off in (0xC4, 0xB4, 0x9C, 0xA0, 0xA4, 0xA8, 0xAC, 0xB0):   # esp ebp edi esi ebx edx ecx eax
        a.raw("FF B6 " + _le(off), "push        dword ptr [esi+%08Xh]" % off)
    a.raw("FF 73 18", "push        dword ptr [ebx+18h]")       # the address read or written
    a.raw("FF B6 B8 00 00 00", "push        dword ptr [esi+000000B8h]")   # eip
    a.raw("FF 33", "push        dword ptr [ebx]")           # the code
    t_lea(a, "eax", "kart_veh_fmt")
    a.raw("50", "push        eax")
    a.call(LOG_PRINTF)
    a.raw("83 C4 30", "add         esp,30h")
    a.raw("8B BE C4 00 00 00", "mov         edi,dword ptr [esi+000000C4h]")
    a.raw("B9 10 00 00 00", "mov         ecx,10h")
    a.label("kart_veh_stack")                           # 16 dwords of the stack, last first
    a.raw("FF 74 8F FC", "push        dword ptr [edi+ecx*4-4]")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "kart_veh_stack")
    t_lea(a, "eax", "kart_veh_stk")
    a.raw("50", "push        eax")
    a.call(LOG_PRINTF)
    a.raw("83 C4 44", "add         esp,44h")
    a.label("kart_veh_pass")
    a.raw("61", "popad")
    a.raw("33 C0", "xor         eax,eax")                 # EXCEPTION_CONTINUE_SEARCH
    a.raw("C2 04 00", "ret         4")
    a.label("kart_veh_name")
    a.data(b"AddVectoredExceptionHandler\0", "'AddVectoredExceptionHandler'")
    a.label("kart_veh_fmt")
    a.data(b"KARTS exception %08X at %08X addr %08X eax %08X ecx %08X edx %08X ebx %08X esi %08X "
           b"edi %08X ebp %08X esp %08X\n\0", "the crash line")
    a.label("kart_veh_stk")
    a.data(b"KARTS stack" + b" %08X" * 16 + b"\n\0", "the stack line")
