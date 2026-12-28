"""Phantom karts: the files of the new classes and presets, own phantoms, the player's name
in them, and the data version (V1.1).
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .common import *
from .ops import at, ins

# Absolute addresses without relocations: ebp = address of a label in this code.
def pic_base(a, label):
    a.call(label)
    a.label(label)
    a.raw("5D", "pop         ebp")


def ebp_disp(a, label, target):
    return (target - a.labels[label]) & 0xFFFFFFFF


def lea_eax(a, label, target):
    disp = ebp_disp(a, label, target)
    a.raw("8D 85 " + _le(disp), "lea         eax,[ebp+%08Xh]" % disp)


def call_import(a, label, slot):
    disp = ebp_disp(a, label, slot)
    a.raw("FF 95 " + _le(disp), "call        dword ptr [ebp+%08Xh]" % disp)


def stored_name_to(a, reg_hex, reg):    # copy the 12 name bytes at edi to [reg+8]
    for i in range(0, PHANTOM_NAME_LEN, 4):
        a.raw("8B 07" if i == 0 else "8B 47 %02X" % i,
              "mov         eax,dword ptr [edi%s]" % ("+%s" % _imm(i) if i else ""))
        a.raw("89 %s %02X" % (reg_hex, PHANTOM_NAME + i),
              "mov         dword ptr [%s+%s],eax" % (reg, _imm(PHANTOM_NAME + i)))


def table_entry(a, modrm, reg):         # reg = table entry for the class and track of the header at esi; ebx = GameParameters
    a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
    a.raw("8B 4E 4C", "mov         ecx,dword ptr [esi+4Ch]")
    a.call("hs_eax_ecx")
    a.raw("6B C0 6C", "imul        eax,eax,6Ch")
    disp = PHANTOM_TABLE - PHANTOM_SIZE              # track numbers start at 1
    a.raw("8D %s 03 %s" % (modrm, _le(disp)), "lea         %s,[ebx+eax+%08Xh]" % (reg, disp))


def phantom_path(a, pc):                # 40h bytes on the stack: the phantom file of the header at esi (ph_fmt)
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("FF 76 4C", "push        dword ptr [esi+4Ch]")
    a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
    a.call("ph_fmt")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    call_import(a, pc, IMP_WSPRINTF)
    a.raw("83 C4 10", "add         esp,10h")


def emit_header_scan(a):
    """The menu's scan of the phantom files: the slots of the new classes and of the presets
    (phantom_inner_limit, phantom_outer_next) and their file names (ph_scan_fmt, ph_import_fmt)."""
    # -- phantom kart headers: scan phantom-4-NN.mhk2 into slots 160..191, --------
    # phantom-5-NN.mhk2 into slots 96..127 and phantom-6-NN.mhk2 into slots 32..63
    # (file names count classes from 1); then (1.13) one pass of eight tracks per preset from
    # Rakete on, "classes" 7.. (PH_CLASS0), phantom-6-<slug>-NN.mhk2 into the rows of HS_BASES
    a.label("phantom_inner_limit")
    a.raw("83 7C 24 14 04", "cmp         dword ptr [esp+14h],4")
    a.jcc_short("jl", "phantom_inner_normal")
    a.raw("83 7C 24 14 %02X" % PH_CLASS0, "cmp         dword ptr [esp+14h],%s" % _imm(PH_CLASS0))
    a.jcc_short("jl", "phantom_inner_new")
    a.raw("83 F8 08", "cmp         eax,8")      # a preset: eight tracks
    a.jmp_short("phantom_inner_cont")
    a.label("phantom_inner_new")
    a.raw("83 F8 20", "cmp         eax,20h")    # the new classes own 32 slots each
    a.jmp_short("phantom_inner_cont")
    a.label("phantom_inner_normal")
    a.raw("83 F8 40", "cmp         eax,40h")
    a.label("phantom_inner_cont")
    a.raw("C7 44 24 34 0F 00 00 00", "mov         dword ptr [esp+34h],0Fh")
    a.jmp(0x00413059)

    a.label("phantom_outer_next")
    a.raw("8B D7", "mov         edx,edi")
    a.raw("83 F9 03", "cmp         ecx,3")
    a.jcc_near("jl", 0x00412F58)        # classes 1, 2 done: next class
    a.jcc_short("jne", "phantom_outer_last")
    a.raw("8D 97 80 F2 FF FF", "lea         edx,[edi+FFFFF280h]")  # table end - 32 slots
    a.jmp(0x00412F58)                   # class 3 done: extra pass for class 4
    a.label("phantom_outer_last")
    a.raw("83 F9 06", "cmp         ecx,6")
    a.jcc_short("jge", "phantom_outer_preset")
    # class 4 ended at slot 192 and class 5 at slot 128: the next class starts 96 slots lower
    a.raw("8D 97 80 D7 FF FF", "lea         edx,[edi+FFFFD780h]")
    a.jmp(0x00412F58)
    a.label("phantom_outer_preset")             # ecx = the pass done; eax, ebp are free here
    a.raw("83 F9 %02X" % (PH_CLASS0 - 1 + len(HS_BASES)), "cmp         ecx,%s" % _imm(PH_CLASS0 - 1 + len(HS_BASES)))
    a.jcc_near("jge", 0x00413076)       # the last preset done: leave the loop
    a.raw("51", "push        ecx")
    a.call("tune_base")
    a.raw("59", "pop         ecx")
    disp = (tdisp(a, "hs_bases") - (PH_CLASS0 - 1)) & 0xFFFFFFFF
    a.raw("0F B6 94 0D " + _le(disp), "movzx       edx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("6B D2 6C", "imul        edx,edx,6Ch")
    t_mov(a, "eax", GP_POINTER)
    a.raw("8D 94 10 " + _le(PHANTOM_TABLE), "lea         edx,[eax+edx+%08Xh]" % PHANTOM_TABLE)
    a.jmp(0x00412F58)

    # ... its file names: in place of the call that formats them (std::string*, format, class
    # file number, track); the presets' passes get PH_PRESET_FMT and their slug. Also the phantom
    # import (CopyPhantomKart, MHK2-XXL.exe file.mhk2): a header marked as a preset's phantom
    # (bytes 5, 6) goes to that preset's file. Its header is at [esp+58h] there.
    a.label("ph_scan_fmt")
    a.raw("83 7C 24 0C %02X" % PH_CLASS0, "cmp         dword ptr [esp+0Ch],%s" % _imm(PH_CLASS0))
    a.jcc_short("jb", "ph_fmt_stock")
    a.raw("8B 44 24 0C", "mov         eax,dword ptr [esp+0Ch]")
    a.raw("83 E8 %02X" % PH_CLASS0, "sub         eax,%s" % _imm(PH_CLASS0))
    a.jmp_short("ph_fmt_slug")
    a.label("ph_import_fmt")
    a.raw("83 7C 24 0C 06", "cmp         dword ptr [esp+0Ch],6")
    a.jcc_short("jne", "ph_fmt_stock")
    a.raw("80 7C 24 5D %02X" % PH_MARK, "cmp         byte ptr [esp+5Dh],%s" % _imm(PH_MARK))
    a.jcc_short("jne", "ph_fmt_stock")
    a.raw("0F B6 44 24 5E", "movzx       eax,byte ptr [esp+5Eh]")
    a.raw("83 E8 %02X" % HS_PRESETS[0], "sub         eax,%s" % _imm(HS_PRESETS[0]))
    a.raw("83 F8 %02X" % len(HS_PRESETS), "cmp         eax,%s" % _imm(len(HS_PRESETS)))
    a.jcc_short("jae", "ph_fmt_stock")
    a.label("ph_fmt_slug")                      # eax = the preset's index in PH_SLUGS
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("C1 E0 04", "shl         eax,4")
    disp = tdisp(a, "ph_slugs")
    a.raw("8D 84 05 " + _le(disp), "lea         eax,[ebp+eax+%08Xh]" % disp)
    a.raw("89 44 24 10", "mov         dword ptr [esp+10h],eax")
    t_lea(a, "eax", "ph_preset_fmt")
    a.raw("89 44 24 0C", "mov         dword ptr [esp+0Ch],eax")
    a.raw("5D", "pop         ebp")
    a.label("ph_fmt_stock")
    a.jmp(STR_FORMAT)


def emit_stamp_promote(a):
    """A time trial's finish: the phantom header gets the name (phantom_stamp), a faster run
    becomes the phantom of its class, preset or challenge (phantom_promote, ch_promote)."""
    # -- phantom karts ------------------------------------------------------------
    # Time trial finish, just before the header of new-phantom.mhk2 is written.
    # The game has filled in version, id, track, class, character and the times,
    # but bytes 5..31 are still those of the ghost it loaded at the start (in
    # files of other programs: a name and a checksum). esi = header.
    a.label("phantom_stamp")
    a.raw("33 C0", "xor         eax,eax")
    for off in range(4, 0x20, 4):
        a.raw("89 46 %02X" % off, "mov         dword ptr [esi+%s],eax" % _imm(off))
    a.call(GP_GET)
    a.raw("81 B8 %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "cmp         dword ptr [eax+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.jcc_short("jne", "phantom_stamp_done")
    for i in range(0, PHANTOM_NAME_LEN, 4):
        a.raw("8B 88 " + _le(NAME_OFFSET + i), "mov         ecx,dword ptr [eax+%08Xh]" % (NAME_OFFSET + i))
        a.raw("89 4E %02X" % (PHANTOM_NAME + i), "mov         dword ptr [esi+%s],ecx" % _imm(PHANTOM_NAME + i))
    a.label("phantom_stamp_done")
    a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
    a.call("ph_preset")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "phantom_stamp_class")
    a.raw("C6 46 05 %02X" % PH_MARK, "mov         byte ptr [esi+5],%s" % _imm(PH_MARK))   # a preset's phantom
    a.raw("88 46 06", "mov         byte ptr [esi+6],al")
    a.label("phantom_stamp_class")
    a.raw("8B 45 00", "mov         eax,dword ptr [ebp]")     # displaced
    a.raw("6A 6C", "push        6Ch")                          # displaced
    a.jmp(0x00406C6E)

    # Time trial finish, in place of the call that closes new-phantom.mhk2: a run
    # that is faster than the phantom of its track and class replaces it. A track
    # without phantom file has 10:39.99 in the table, so the first run always wins.
    a.label("phantom_promote")
    a.raw("FF 74 24 04", "push        dword ptr [esp+4]")
    a.call(FILE_CLOSE)
    a.raw("60", "pushad")
    a.call("tune_base")
    t_active(a)
    a.jcc_near("jne", "ch_promote")               # a challenge run is no record
    pic_base(a, "promote_pc")
    a.call(GP_GET)
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("8D B3 " + _le(PHANTOM_RUN), "lea         esi,[ebx+%08Xh]" % PHANTOM_RUN)
    table_entry(a, "BC", "edi")
    a.call("tt_run")                              # the driver's own best, before the table changes
    a.raw("D9 46 58", "fld         dword ptr [esi+58h]")
    a.raw("D8 5F 58", "fcomp       dword ptr [edi+58h]")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("80 E4 45", "and         ah,45h")
    a.raw("80 FC 01", "cmp         ah,1")                 # strictly faster
    a.jcc_short("jne", "phantom_promote_done")
    phantom_path(a, "promote_pc")
    a.raw("6A 00", "push        0")                       # replace an existing file
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    lea_eax(a, "promote_pc", STR_NEW_PHANTOM)
    a.raw("50", "push        eax")
    call_import(a, "promote_pc", IMP_COPYFILE)
    a.raw("83 C4 40", "add         esp,40h")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "phantom_promote_done")
    a.call("st_record")
    a.raw("B9 %s" % _le(PHANTOM_SIZE // 4), "mov         ecx,%s" % _imm(PHANTOM_SIZE // 4))
    a.raw("F3 A5", "rep movs    dword ptr es:[edi],dword ptr [esi]")   # the menus read the table, not the file
    a.label("phantom_promote_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # ... a challenge run (ebp = tune_T, inside the pushad above): a run faster than the
    # challenge's best time (or its first) becomes its phantom (ch_phantom_fmt) and CH_BEST; the
    # daily challenge of today also keeps it in DAILY_ENTRY, a saved one in the list file.
    a.label("ch_promote")
    ins(a, f"cmp [ebp+{at(a, 'km_tp')}],0; jne. tp_promote; call dr_run")
    a.call("st_challenge")
    disp = tdisp(a, CH_NEWBEST)
    a.raw("C7 85 %s 00 00 00 00" % _le(disp), "mov         dword ptr [ebp+%08Xh],0" % disp)
    t_mov(a, "ebx", GP_POINTER)
    a.raw("8D B3 " + _le(PHANTOM_RUN), "lea         esi,[ebx+%08Xh]" % PHANTOM_RUN)
    t_mem(a, "8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_promote_save")
    a.raw("D9 46 58", "fld         dword ptr [esi+58h]")
    t_mem(a, "D8", 3, CH_BEST, "fcomp       dword ptr %s")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_near("je", "phantom_promote_done")        # not faster than the best time
    a.label("ch_promote_save")
    a.raw("83 EC 40", "sub         esp,40h")
    a.call("ch_phantom_fmt")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    t_call_import(a, IMP_WSPRINTF)
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("6A 00", "push        0")                       # replace the file
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    t_lea(a, "eax", STR_NEW_PHANTOM)
    a.raw("50", "push        eax")
    t_call_import(a, IMP_COPYFILE)
    a.raw("83 C4 40", "add         esp,40h")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "phantom_promote_done")
    a.raw("8B 46 58", "mov         eax,dword ptr [esi+58h]")
    t_mem(a, "89", 0, CH_BEST, "mov         dword ptr %s,eax")
    a.raw("8B 43 58", "mov         eax,dword ptr [ebx+58h]")             # who drove it
    t_mem(a, "89", 0, CH_BESTCHAR, "mov         dword ptr %s,eax")
    a.raw("C7 85 %s 01 00 00 00" % _le(tdisp(a, CH_NEWBEST)), "mov         dword ptr [ebp+%08Xh],1" % tdisp(a, CH_NEWBEST))
    t_mem(a, "8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_promote_list")
    a.call("ch_today")
    t_mem(a, "3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "ch_promote_list")            # an earlier day's challenge: not the best of today
    a.raw("C7 83 %s %s" % (_le(DAILY_ENTRY), _le(DAILY_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (DAILY_ENTRY, _imm(DAILY_MAGIC)))
    a.raw("89 83 " + _le(DAILY_ENTRY + 4), "mov         dword ptr [ebx+%08Xh],eax" % (DAILY_ENTRY + 4))
    a.raw("8B 46 58", "mov         eax,dword ptr [esi+58h]")
    a.raw("89 83 " + _le(DAILY_ENTRY + 8), "mov         dword ptr [ebx+%08Xh],eax" % (DAILY_ENTRY + 8))
    a.label("ch_promote_list")
    ins(a, f"cmp [ebp+{at(a, CH_DAY)}],0; jne ch_promote_nolevel; mov eax,[ebp+{at(a, CH_BEST)}]; mov edx,[ebp+{at(a, CH_BESTCHAR)}]")
    t_lea(a, "ecx", STR_NEW_PHANTOM)
    ins(a, "call lv_put", "ch_promote_nolevel:")
    disp = tdisp(a, CH_SAVED)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("jl", "phantom_promote_done")
    a.call("chl_set_best")
    a.jmp("phantom_promote_done")


def emit_names(a):
    """The name typed for a highscore goes into the run's phantom (name_confirm, stamp_file), and
    the highscore lists show the phantom's name (phantom_row_name)."""
    # A name was typed for a new time trial highscore (in place of the call that
    # stores the highscore; ecx = menu, [esp+4] = kart). Remember the name for the
    # phantoms of later runs. The phantom of this run is on disk already, without
    # it: write the name into new-phantom.mhk2, and into the track's phantom file
    # if that is this run and no checksum of another program covers its header.
    a.label("name_confirm")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    pic_base(a, "name_pc")
    a.call(GP_GET)
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("83 BE 90 01 00 00 00", "cmp         dword ptr [esi+00000190h],0")   # an empty name: the stored one
    a.jcc_short("jne", "name_confirm_typed")
    a.call("name_prefill")
    a.label("name_confirm_typed")
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")        # time trial, not a duel
    a.jcc_near("jne", "name_confirm_done")
    a.raw("83 7C 24 24 00", "cmp         dword ptr [esp+24h],0")
    a.jcc_near("jne", "name_confirm_done")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.raw("8D BB " + _le(NAME_OFFSET), "lea         edi,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("89 0F", "mov         dword ptr [edi],ecx")
    for off in (4, 8, 12):
        a.raw("89 4F %02X" % off, "mov         dword ptr [edi+%s],ecx" % _imm(off))
    a.raw("6A %02X" % (PHANTOM_NAME_LEN + 1), "push        %s" % _imm(PHANTOM_NAME_LEN + 1))
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    call_import(a, "name_pc", IMP_LSTRCPYN)                  # at most 12 characters, zero padded
    a.raw("C7 83 %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "mov         dword ptr [ebx+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.raw("8D B3 " + _le(PHANTOM_RUN), "lea         esi,[ebx+%08Xh]" % PHANTOM_RUN)
    a.raw("8B 43 74", "mov         eax,dword ptr [ebx+74h]")         # the time this highscore is for
    a.raw("3B 46 58", "cmp         eax,dword ptr [esi+58h]")         # ... is the run the header describes?
    a.jcc_near("jne", "name_confirm_done")
    stored_name_to(a, "46", "esi")
    lea_eax(a, "name_pc", STR_NEW_PHANTOM)
    a.call("stamp_file")
    table_entry(a, "94", "edx")
    a.raw("83 7A 14 00", "cmp         dword ptr [edx+14h],0")        # another program's checksum
    a.jcc_short("jne", "name_confirm_done")
    a.raw("B9 4C 00 00 00", "mov         ecx,4Ch")                   # track, class, character, four times
    a.label("name_confirm_same")
    a.raw("8B 04 0E", "mov         eax,dword ptr [esi+ecx]")
    a.raw("3B 04 0A", "cmp         eax,dword ptr [edx+ecx]")
    a.jcc_short("jne", "name_confirm_done")
    a.raw("83 C1 04", "add         ecx,4")
    a.raw("83 F9 68", "cmp         ecx,68h")
    a.jcc_short("jb", "name_confirm_same")
    stored_name_to(a, "42", "edx")
    phantom_path(a, "name_pc")
    a.raw("8B C4", "mov         eax,esp")
    a.call("stamp_file")
    a.raw("83 C4 40", "add         esp,40h")
    a.label("name_confirm_done")
    a.raw("61", "popad")
    a.jmp(HIGHSCORE_INSERT)

    # Write the stored name into bytes 8..19 of a phantom file.
    # eax = file name, ebx = GameParameters, ebp = name_pc.
    a.label("stamp_file")
    a.raw("57", "push        edi")
    a.raw("6A 00", "push        0")
    a.raw("68 80 00 00 00", "push        80h")
    a.raw("6A 03", "push        3")                       # the file must exist
    a.raw("6A 00", "push        0")
    a.raw("6A 01", "push        1")                       # others may read it meanwhile
    a.raw("68 00 00 00 40", "push        40000000h")      # write access
    a.raw("50", "push        eax")
    call_import(a, "name_pc", IMP_CREATEFILE)
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "stamp_file_done")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("6A 00", "push        0")                       # from the start of the file
    a.raw("6A 00", "push        0")
    a.raw("6A %02X" % PHANTOM_NAME, "push        %s" % _imm(PHANTOM_NAME))
    a.raw("57", "push        edi")
    call_import(a, "name_pc", IMP_SETFILEPOINTER)
    a.raw("6A 00", "push        0")                       # receives the number of bytes written
    a.raw("8B C4", "mov         eax,esp")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    a.raw("6A %02X" % PHANTOM_NAME_LEN, "push        %s" % _imm(PHANTOM_NAME_LEN))
    a.raw("8D 83 " + _le(NAME_OFFSET), "lea         eax,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    call_import(a, "name_pc", IMP_WRITEFILE)
    a.raw("58", "pop         eax")
    a.raw("57", "push        edi")
    call_import(a, "name_pc", IMP_CLOSEHANDLE)
    a.label("stamp_file_done")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # Highscore lists: the phantom's row says "PHANTOM KART". Show the name from its
    # header instead if there is one (in place of the call that sets the row's name;
    # ecx = the row's name string, [esp+4] = "PHANTOM KART", edi = table index).
    a.label("phantom_row_name")
    a.raw("51", "push        ecx")
    a.call(GP_GET)
    a.raw("6B D7 6C", "imul        edx,edi,6Ch")
    disp = PHANTOM_TABLE + PHANTOM_NAME
    a.raw("8D 84 10 " + _le(disp), "lea         eax,[eax+edx+%08Xh]" % disp)
    a.raw("59", "pop         ecx")
    a.raw("83 78 44 00", "cmp         dword ptr [eax+44h],0")        # track 0: no phantom file for this row
    a.jcc_near("je", STR_ASSIGN)
    a.raw("80 38 00", "cmp         byte ptr [eax],0")
    a.jcc_near("je", STR_ASSIGN)
    a.raw("83 EC 2C", "sub         esp,2Ch")                         # 16 bytes of text, then a std::string
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("89 14 24", "mov         dword ptr [esp],edx")
    a.raw("8B 50 04", "mov         edx,dword ptr [eax+4]")
    a.raw("89 54 24 04", "mov         dword ptr [esp+4],edx")
    a.raw("8B 50 08", "mov         edx,dword ptr [eax+8]")
    a.raw("89 54 24 08", "mov         dword ptr [esp+8],edx")
    a.raw("C6 44 24 0C 00", "mov         byte ptr [esp+0Ch],0")      # a 12 character name has no terminator
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8D 4C 24 18", "lea         ecx,[esp+18h]")
    a.call(STR_CTOR)
    a.raw("59", "pop         ecx")
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call(STR_ASSIGN)
    a.raw("8D 4C 24 10", "lea         ecx,[esp+10h]")
    a.call(STR_DTOR)
    a.raw("83 C4 2C", "add         esp,2Ch")
    a.raw("C2 04 00", "ret         4")


def emit_replay(a):
    """The replay at the end of a recording: the kart drives on across the line for
    PHANTOM_RUN_ON s (ph_run_on) along the spline with a reflected last point (ph_reflect)."""
    # fn 0x43B8E0, the clock is at or past the last frame: st0 = 0.0, st1 = clock, edi = last
    # frame, ebx = section, ebp = frame size. Within PHANTOM_RUN_ON s of the last frame, give
    # back frame n-2 (t runs on past 1); else the stock end (clock 0, end flag, frame 0).
    a.label("ph_run_on")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("3B 7B 24", "cmp         edi,dword ptr [ebx+24h]")   # one frame only
    a.jcc_short("jbe", "ph_run_on_end")
    a.raw("D9 07", "fld         dword ptr [edi]")
    run_on = struct.unpack("<I", struct.pack("<f", PHANTOM_RUN_ON))[0]
    a.raw("68 " + _le(run_on), "push        %s" % _imm(run_on))
    a.raw("D8 04 24", "fadd        dword ptr [esp]")
    a.raw("83 C4 04", "add         esp,4")
    a.raw("D8 D9", "fcomp       st(1)")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")                        # last + run on <= clock
    a.jcc_short("jne", "ph_run_on_end")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("2B C5", "sub         eax,ebp")
    a.jmp(PHANTOM_FINDER_RET)
    a.label("ph_run_on_end")
    a.raw("D9 EE", "fldz")
    a.raw("D9 C9", "fxch        st(1)")
    a.raw("DA E9", "fucompp")
    a.raw("DF E0", "fnstsw      ax")
    a.jmp(PHANTOM_FINDER_ZERO)

    # fn 0x43D0C0, mode 5 (replay), the four points are on the stack (x, y, z at esp+4Ch,
    # +58h, +64h, +70h), esi = recorder object: when frame i+2 lies behind the recording,
    # the fourth point becomes 2 * third - second.
    a.label("ph_reflect")
    a.raw("83 C5 0C", "add         ebp,0Ch")
    a.raw("8B 46 08", "mov         eax,dword ptr [esi+8]")
    a.raw("8B 48 1C", "mov         ecx,dword ptr [eax+1Ch]")
    a.raw("8B 56 28", "mov         edx,dword ptr [esi+28h]")
    a.raw("8D 14 4A", "lea         edx,[edx+ecx*2]")
    a.raw("3B 50 28", "cmp         edx,dword ptr [eax+28h]")
    a.jcc_short("jb", "ph_reflect_done")
    for k in (0, 4, 8):
        a.raw("D9 44 24 %02X" % (0x64 + k), "fld         dword ptr [esp+%s]" % _imm(0x64 + k))
        a.raw("D8 C0", "fadd        st,st(0)")
        a.raw("D8 64 24 %02X" % (0x58 + k), "fsub        dword ptr [esp+%s]" % _imm(0x58 + k))
        a.raw("D9 5C 24 %02X" % (0x70 + k), "fstp        dword ptr [esp+%s]" % _imm(0x70 + k))
    a.label("ph_reflect_done")
    a.raw("6A 00", "push        0")
    a.jmp(PHANTOM_REFLECT_VA + 5)


def emit_data_version(a):
    """Which data version is loaded: new phantoms say V1.1 with the V1.1 data (version_detect,
    v11_builtin), and mhk2-01.dat is mounted only with the switch "V1.1-Daten" (v11_mount)."""
    # Startup, after the data files are mounted (in place of the call that loads
    # settings.dat): which data version is this? The game looks files up in the
    # newest mhk2-NN.dat first, so do the same for one that differs between the
    # versions, and let new phantom files say "V1.1" where it applies.
    a.label("version_detect")
    a.raw("60", "pushad")
    pic_base(a, "version_pc")
    a.call(FILEMGR_GET)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("8D 4E 04", "lea         ecx,[esi+4]")
    a.call(ARCHIVE_COUNT)
    a.raw("8B F8", "mov         edi,eax")
    a.label("version_next")
    a.raw("4F", "dec         edi")
    a.jcc_short("js", "version_done")
    a.raw("6B C7 54", "imul        eax,edi,54h")
    a.raw("03 46 08", "add         eax,dword ptr [esi+8]")
    disp = ebp_disp(a, "version_pc", a.later("v11_file"))
    a.raw("8D 95 " + _le(disp), "lea         edx,[ebp+%08Xh]" % disp)
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ARCHIVE_FIND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "version_next")
    a.raw("81 78 6C " + _le(V11_FILE_SIZE), "cmp         dword ptr [eax+6Ch],%s" % _imm(V11_FILE_SIZE))
    a.jcc_short("jne", "version_done")
    disp = ebp_disp(a, "version_pc", VERSION_STRING + 3)
    a.raw("C6 85 %s 31" % _le(disp), "mov         byte ptr [ebp+%08Xh],31h" % disp)   # "V1.0" -> "V1.1"
    a.label("version_done")
    a.raw("61", "popad")
    a.jmp(SETTINGS_LOAD)

    # ZF = 1 when data\mhk2-00.dat (the first archive) has the V1.1 version of V11_FILE itself, as
    # the English game's has (user 2026-12-01): then V1.1 is always on. Keeps all registers.
    a.label("v11_builtin")
    a.raw("60", "pushad")
    pic_base(a, "v11b_pc")
    a.call(FILEMGR_GET)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("8D 4E 04", "lea         ecx,[esi+4]")
    a.call(ARCHIVE_COUNT)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "v11_builtin_no")
    disp = ebp_disp(a, "v11b_pc", a.later("v11_file"))
    a.raw("8D 95 " + _le(disp), "lea         edx,[ebp+%08Xh]" % disp)
    a.raw("52", "push        edx")
    a.raw("FF 76 08", "push        dword ptr [esi+8]")                 # archive 0
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ARCHIVE_FIND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "v11_builtin_no")
    a.raw("81 78 6C " + _le(V11_FILE_SIZE), "cmp         dword ptr [eax+6Ch],%s" % _imm(V11_FILE_SIZE))
    a.raw("61", "popad")
    a.raw("C3", "ret")
    a.label("v11_builtin_no")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("40", "inc         eax")                                    # ZF = 0
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Startup, the loop that mounts data\mhk2-00.dat .. mhk2-99.dat (edi = the number, eax = the
    # FileManager): mhk2-01.dat only while the switch "V1.1-Daten" is on. settings.dat is not
    # loaded yet, so read the switch's dword from the file (no file: off). V1.1 built into
    # mhk2-00.dat: always (for the one file it lacks there).
    a.label("v11_mount")
    a.raw("83 FF %02X" % V11_ARCHIVE, "cmp         edi,%s" % _imm(V11_ARCHIVE))
    a.jcc_short("jne", "v11_mount_go")
    a.call("v11_builtin")
    a.jcc_short("je", "v11_mount_go")
    a.raw("60", "pushad")
    pic_base(a, "v11_pc")
    a.raw("6A 00", "push        0")                       # the dword read
    a.raw("6A 00", "push        0")                       # the number of bytes read
    a.raw("6A 00", "push        0")
    a.raw("68 80 00 00 00", "push        80h")
    a.raw("6A 03", "push        3")                       # the file must exist
    a.raw("6A 00", "push        0")
    a.raw("6A 03", "push        3")                       # others may read and write it meanwhile
    a.raw("68 00 00 00 80", "push        80000000h")      # read access
    lea_eax(a, "v11_pc", 0x00595DBC)                         # "settings.dat"
    a.raw("50", "push        eax")
    call_import(a, "v11_pc", IMP_CREATEFILE)
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "v11_mount_read")
    a.raw("8B F0", "mov         esi,eax")
    a.raw("6A 00", "push        0")                       # from the start of the file
    a.raw("6A 00", "push        0")
    a.raw("68 " + _le(V11_MARK - 4), "push        %s" % _imm(V11_MARK - 4))   # file = object without its vtable pointer
    a.raw("56", "push        esi")
    call_import(a, "v11_pc", IMP_SETFILEPOINTER)
    a.raw("6A 00", "push        0")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("6A 04", "push        4")
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    call_import(a, "v11_pc", IMP_READFILE)
    a.raw("56", "push        esi")
    call_import(a, "v11_pc", IMP_CLOSEHANDLE)
    a.label("v11_mount_read")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("3D " + _le(V11_MAGIC), "cmp         eax,%s" % _imm(V11_MAGIC))
    a.raw("61", "popad")
    a.jcc_near("jne", V11_SKIP)
    a.label("v11_mount_go")
    a.raw("8D 4C 24 28", "lea         ecx,[esp+28h]")   # displaced
    a.raw("8B D8", "mov         ebx,eax")               # displaced
    a.jmp(V11_MOUNT_HOOK + 6)
