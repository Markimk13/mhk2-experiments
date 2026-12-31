"""The walkthrough (user 2026-12-19): the settings of the patch open step by step, each by winning a
championship with what the step before opened. Where the player is (tour_state), whether a step is open
(tour_open, asked by the pages and by everything in the race that reads a setting), a championship won
(tour_win), the page that presents a step (tour_build, tour_update), the line with the next goal
(tour_goal), the short tuning page (tour_tune_page, tour_pick_build) and the second step's (tour_pick_mid,
edit_short).
"""
import struct

from ..asm import _imm, _le
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins


def or_bit(a, off, bit):                # or dword ptr [ebx+off],1 << bit (ebx = GameParameters)
    a.raw("81 8B %s %s" % (_le(off), _le(1 << bit)), "or          dword ptr [ebx+%08Xh],%s" % (off, _imm(1 << bit)))


def done_test(a, bit):                  # test dword ptr [ebx+TOUR_DONE],1 << bit
    a.raw("F7 83 %s %s" % (_le(TOUR_DONE), _le(1 << bit)), "test        dword ptr [ebx+%08Xh],%s" % (TOUR_DONE, _imm(1 << bit)))


def cmp_gp(a, off, value):              # cmp dword ptr [ebx+off],value
    if -0x80 <= value < 0x80:
        a.raw("83 BB %s %02X" % (_le(off), value & 0xFF), "cmp         dword ptr [ebx+%08Xh],%s" % (off, _imm(value)))
    else:
        a.raw("81 BB %s %s" % (_le(off), _le(value)), "cmp         dword ptr [ebx+%08Xh],%s" % (off, _imm(value)))


def emit_tour_state(a):
    """How far the player is: tour_state, tour_open, tour_init, tour_due."""
    # eax = GameParameters -> edx = the step reached (0..TOUR_STEPS), ecx = the bits of TOUR_DONE
    # (model.tour_start for a save without the marker: one that has the tuning class keeps everything
    # open, one with a championship won starts behind the first step; model.tour_convert for the first
    # order of the steps, until tour_init has converted the save).
    a.label("tour_state")
    a.raw("8B 90 " + _le(TOUR_STEP), "mov         edx,dword ptr [eax+%08Xh]" % TOUR_STEP)
    a.raw("8B 88 " + _le(TOUR_DONE), "mov         ecx,dword ptr [eax+%08Xh]" % TOUR_DONE)
    a.raw("81 B8 %s %s" % (_le(TOUR_MARK), _le(TOUR_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (TOUR_MARK, _imm(TOUR_MAGIC)))
    a.jcc_short("je", "tour_state_done")
    ins(a, f"cmp [eax+{TOUR_MARK}],{TOUR_MAGIC2}; je tour_convert2")
    a.raw("81 B8 %s %s" % (_le(TOUR_MARK), _le(TOUR_MAGIC_OLD)),
          "cmp         dword ptr [eax+%08Xh],%s" % (TOUR_MARK, _imm(TOUR_MAGIC_OLD)))
    a.jcc_short("jne", "tour_state_none")
    a.raw("83 FA %02X" % TOUR_OLD_ITEMS, "cmp         edx,%d" % TOUR_OLD_ITEMS)
    a.jcc_short("jne", "tour_state_done")
    a.raw("42", "inc         edx")
    a.raw("C3", "ret")
    # A save from before the variants (model.tour_convert2): with everything open (step edx, bits ecx) it has them
    # too. "equal" when it has not.
    ins(a, f"tour_convert2:; cmp edx,{TOUR_STEPS}; jb tour_convert2_no; push ecx; and ecx,{TOUR_DONE_OLD}; cmp ecx,{TOUR_DONE_OLD}; pop ecx",
        f"jne tour_convert2_no; or ecx,{1 << TOUR_VARS}; ret", "tour_convert2_no:; cmp eax,eax; ret")
    a.label("tour_state_none")
    a.raw("BA " + _le(TOUR_STEPS), "mov         edx,%s" % _imm(TOUR_STEPS))
    a.raw("B9 " + _le(TOUR_DONE_START), "mov         ecx,%s" % _imm(TOUR_DONE_START))
    a.raw("83 B8 08 FD 00 00 05", "cmp         dword ptr [eax+0000FD08h],5")
    a.jcc_short("jge", "tour_state_done")
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F6 80 0C FD 00 00 1F", "test        byte ptr [eax+0000FD0Ch],1Fh")    # championship 2 open: one was won
    a.jcc_short("je", "tour_state_done")
    a.raw("42", "inc         edx")
    a.label("tour_state_done")
    a.raw("C3", "ret")

    # Is step [esp+4] open (1..TOUR_STEPS, TOUR_TUNE the tuning class, TOUR_TUNE_MORE, TOUR_TUNE_ALL its page, TOUR_VARS, TOUR_CH, CH_STAGES)?
    # "below" if it is not (model.tour_open); "Alles freigeschaltet" opens everything. Keeps every
    # register, takes its argument from the stack.
    a.label("tour_open")
    a.raw("60", "pushad")
    a.raw("A1 " + _le(GP_POINTER), "mov         eax,dword ptr ds:[%08Xh]" % GP_POINTER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "tour_open_no")
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))
    a.jcc_near("je", "tour_open_done")                   # (equal: not below)
    a.call("tour_state")
    a.raw("8B 5C 24 24", "mov         ebx,dword ptr [esp+24h]")
    a.raw("83 FB %02X" % TOUR_STEPS, "cmp         ebx,%s" % _imm(TOUR_STEPS))
    a.jcc_near("ja", "tour_open_tune")
    a.raw("3B D3", "cmp         edx,ebx")
    a.jmp("tour_open_done")
    # The challenges: the class that opens them or their bit; a stage: a bit from its own on, or its group's first level or a later one's
    # (km_lvopen, as lv_look or lv_scan saw it last)
    near(a, f"tour_open_ch:; jne tour_open_stage; cmp [eax+0xFD08],{TOUR_CH_LEVEL}; jae tour_open_done; test ecx,{1 << TOUR_CH}; jne tour_open_done; jmp tour_open_no",
         "tour_open_stage:; mov edx,ecx; mov ecx,ebx; shr edx,cl; test edx,edx; jne tour_open_done; call tune_base",
         f"tour_open_group:; test byte [ebp+ebx+{at(a, 'km_lvopen', -TOUR_CH)}],1; jne tour_open_done; inc ebx; cmp ebx,{CH_STAGES[-1]}; jbe tour_open_group; jmp tour_open_no")
    a.label("tour_open_tune")
    ins(a, f"cmp ebx,{TOUR_CH}; jae tour_open_ch")
    a.raw("83 FB %02X" % TOUR_TUNE, "cmp         ebx,%s" % _imm(TOUR_TUNE))
    a.jcc_near("jne", "tour_open_whole")
    a.raw("83 B8 08 FD 00 00 05", "cmp         dword ptr [eax+0000FD08h],5")      # (the class follows the level)
    a.jmp("tour_open_done")
    a.label("tour_open_whole")
    ins(a, f"cmp ebx,{TOUR_VARS}; mov ebx,{1 << TOUR_VARS}; je tour_open_bits; mov ebx,[esp+0x24]")
    a.raw("83 FB %02X" % TOUR_TUNE_ALL, "cmp         ebx,%s" % _imm(TOUR_TUNE_ALL))
    a.raw("BB " + _le(1 << TOUR_TUNE_ALL), "mov         ebx,%s" % _imm(1 << TOUR_TUNE_ALL))
    a.jcc_near("je", "tour_open_bits")
    both = 1 << TOUR_TUNE_ALL | 1 << TOUR_TUNE_MORE
    a.raw("BB " + _le(both), "mov         ebx,%s" % _imm(both))
    a.label("tour_open_bits")
    a.raw("85 CB", "test        ebx,ecx")                  # (not below)
    a.jcc_near("jne", "tour_open_done")
    a.label("tour_open_no")
    a.raw("F9", "stc")
    a.label("tour_open_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The save gets the marker and its fields once. The tips count as seen by a player who has
    # achievements or records already. ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("tour_init")
    a.raw("60", "pushad")
    cmp_gp(a, TOUR_MARK, TOUR_MAGIC)
    a.jcc_near("je", "tour_init_done")
    cmp_gp(a, TOUR_MARK, TOUR_MAGIC2)
    a.jcc_near("je", "tour_init_2")
    cmp_gp(a, TOUR_MARK, TOUR_MAGIC_OLD)
    a.jcc_near("je", "tour_init_old")
    a.call("st_init")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("tour_state")
    a.raw("8B 83 " + _le(ST["ach"]), "mov         eax,dword ptr [ebx+%08Xh]" % ST["ach"])
    a.raw("0B 83 " + _le(ST["ach2"]), "or          eax,dword ptr [ebx+%08Xh]" % ST["ach2"])
    a.jcc_short("je", "tour_init_rec")
    a.raw("81 C9 " + _le(1 << TOUR_TIP_ACH), "or          ecx,%s" % _imm(1 << TOUR_TIP_ACH))
    a.label("tour_init_rec")
    cmp_gp(a, ST["records"], 0)
    a.jcc_short("je", "tour_init_set")
    a.raw("81 C9 " + _le(1 << TOUR_TIP_REC), "or          ecx,%s" % _imm(1 << TOUR_TIP_REC))
    a.label("tour_init_set")
    a.raw("89 93 " + _le(TOUR_STEP), "mov         dword ptr [ebx+%08Xh],edx" % TOUR_STEP)
    a.raw("89 8B " + _le(TOUR_DONE), "mov         dword ptr [ebx+%08Xh],ecx" % TOUR_DONE)
    a.raw("83 A3 %s 00" % _le(TOUR_PEND), "and         dword ptr [ebx+%08Xh],0" % TOUR_PEND)
    ins(a, f"cmp [ebx+{ST['ch']}],0; je tour_init_mark")   # challenges driven before: they stay open, and nothing of them is new
    or_bit(a, TOUR_DONE, TOUR_CH)
    a.call("ch_seen")
    a.label("tour_init_mark")
    a.raw("C7 83 %s %s" % (_le(TOUR_MARK), _le(TOUR_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (TOUR_MARK, _imm(TOUR_MAGIC)))
    a.label("tour_init_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")
    # The first order of the steps (model.tour_convert). The bits of the two pages change their places;
    # step 3 ("Items") becomes 4, which opens "Pro Fahrer" too, with its page and the preset it starts with.
    a.label("tour_init_old")
    a.raw("8B 8B " + _le(TOUR_PEND), "mov         ecx,dword ptr [ebx+%08Xh]" % TOUR_PEND)
    both = 1 << TOUR_OLD_ITEMS | 1 << TOUR_OLD_CHARS
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("83 E0 %02X" % both, "and         eax,%s" % _imm(both))
    a.jcc_short("je", "tour_init_old_step")               # none of them waits
    a.raw("83 F8 %02X" % both, "cmp         eax,%s" % _imm(both))
    a.jcc_short("je", "tour_init_old_step")               # both
    a.raw("83 F1 %02X" % both, "xor         ecx,%s" % _imm(both))
    a.label("tour_init_old_step")
    cmp_gp(a, TOUR_STEP, TOUR_OLD_ITEMS)
    a.jcc_short("jne", "tour_init_old_set")
    a.raw("C7 83 %s %s" % (_le(TOUR_STEP), _le(TOUR_ITEMS)),
          "mov         dword ptr [ebx+%08Xh],%s" % (TOUR_STEP, _imm(TOUR_ITEMS)))
    a.raw("83 C9 %02X" % (1 << TOUR_CHARS), "or          ecx,%s" % _imm(1 << TOUR_CHARS))
    a.raw("BE " + _le(TOUR_CHARS), "mov         esi,%s" % _imm(TOUR_CHARS))
    a.call("tour_first")
    a.label("tour_init_old_set")
    a.raw("89 8B " + _le(TOUR_PEND), "mov         dword ptr [ebx+%08Xh],ecx" % TOUR_PEND)
    # Everything open before there were variants: they open too, with their page
    ins(a, f"tour_init_2:; mov edx,[ebx+{TOUR_STEP}]; mov ecx,[ebx+{TOUR_DONE}]; call tour_convert2; je. tour_init_mark",
        f"mov [ebx+{TOUR_DONE}],ecx")
    or_bit(a, TOUR_PEND, TOUR_VARS)
    a.jmp("tour_init_mark")

    # Step esi opens: "Pro Fahrer" and "Pro Item" start with a preset chosen that shows what they do, where
    # "Standard" was chosen. ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("tour_first")
    a.raw("60", "pushad")
    a.call("tune_defaults")                               # (a save without the fields of "Fahrer", "Items")
    for step, preset, std, first, choose in ((TOUR_CHARS, CHARS_PRESET_VALUE, CHARS_STD, CHARS_EQUAL, "figl_choose"),
                                             (TOUR_PERITEM, ITEM_PRESET_VALUE, ITEMS_STD, ITEMS_EQUAL, "itml_choose")):
        a.raw("83 FE %02X" % step, "cmp         esi,%d" % step)
        a.jcc_short("jne", "tour_first_no%d" % step)
        cmp_gp(a, preset, std)
        a.jcc_short("jne", "tour_first_no%d" % step)
        a.raw("B8 " + _le(first), "mov         eax,%s" % _imm(first))
        a.call(choose)
        a.label("tour_first_no%d" % step)
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Which page of the walkthrough is to be shown now, in place of the main menu? Returns eax = its
    # number (km_tour too), 0: none. One per visit of the main menu (km_tseen; the next race start
    # clears it), none while "Alles freigeschaltet" is on. Here the tuning class, the first
    # achievement and the first record are noticed. ebp = tune_T. Keeps the other registers.
    a.label("tour_due")
    a.raw("53", "push        ebx")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    t_mov(a, "ebx", GP_POINTER)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "tour_due_done")
    a.call("tour_init")
    a.call("st_init")
    cmp_gp(a, UNLOCK_MARK, UNLOCK_MAGIC)
    a.jcc_near("je", "tour_due_done")
    cmp_gp(a, 0xFD08, 5)
    a.jcc_short("jl", "tour_due_notune")
    done_test(a, TOUR_TUNE)
    a.jcc_short("jne", "tour_due_notune")
    or_bit(a, TOUR_DONE, TOUR_TUNE)
    or_bit(a, TOUR_PEND, TOUR_TUNE)
    a.label("tour_due_notune")
    # The challenges: their page for who has driven none yet
    cmp_gp(a, 0xFD08, TOUR_CH_LEVEL)
    a.jcc_short("jl", "tour_due_noch")
    done_test(a, TOUR_CH)
    a.jcc_short("jne", "tour_due_noch")
    or_bit(a, TOUR_DONE, TOUR_CH)
    cmp_gp(a, ST["ch"], 0)
    a.jcc_short("jne", "tour_due_ch_old")
    or_bit(a, TOUR_PEND, TOUR_CH)
    a.jmp_short("tour_due_noch")
    a.label("tour_due_ch_old")
    a.call("ch_seen")
    a.label("tour_due_noch")
    done_test(a, TOUR_TIP_ACH)
    a.jcc_short("jne", "tour_due_noach")
    a.raw("8B 93 " + _le(ST["ach"]), "mov         edx,dword ptr [ebx+%08Xh]" % ST["ach"])
    a.raw("0B 93 " + _le(ST["ach2"]), "or          edx,dword ptr [ebx+%08Xh]" % ST["ach2"])
    a.jcc_short("je", "tour_due_noach")
    or_bit(a, TOUR_DONE, TOUR_TIP_ACH)
    or_bit(a, TOUR_PEND, TOUR_TIP_ACH)
    a.label("tour_due_noach")
    done_test(a, TOUR_TIP_REC)
    a.jcc_short("jne", "tour_due_norec")
    cmp_gp(a, ST["records"], 0)
    a.jcc_short("je", "tour_due_norec")
    or_bit(a, TOUR_DONE, TOUR_TIP_REC)
    or_bit(a, TOUR_PEND, TOUR_TIP_REC)
    a.label("tour_due_norec")
    t_mem(a, "39", 0, "km_tseen", "cmp         dword ptr %s,eax")
    a.jcc_short("jne", "tour_due_done")
    a.raw("0F BC 8B " + _le(TOUR_PEND), "bsf         ecx,dword ptr [ebx+%08Xh]" % TOUR_PEND)
    a.jcc_short("je", "tour_due_done")
    a.raw("0F B3 8B " + _le(TOUR_PEND), "btr         dword ptr [ebx+%08Xh],ecx" % TOUR_PEND)
    a.raw("8D 51 FF", "lea         edx,[ecx-1]")          # (a damaged save: only the pages there are)
    a.raw("83 FA %02X" % TOUR_PAGES, "cmp         edx,%s" % _imm(TOUR_PAGES))
    a.jcc_short("jae", "tour_due_done")
    a.raw("8B C1", "mov         eax,ecx")
    t_mem(a, "89", 0, "km_tour", "mov         dword ptr %s,eax")
    t_store(a, "km_tseen", 1)
    a.label("tour_due_done")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_tour_win(a):
    """A championship won by player 1 (tour_win, from trophy_build, once per championship)."""
    # The next step opens when this championship had a changed value of the step reached (model.tour_win);
    # in the tuning class a built-in preset opens every preset and two rows of "Bearbeiten", then values that
    # equal no built-in preset the whole page (model.tour_win_tune). While "Alles
    # freigeschaltet" is on, a win counts too (as for the classes), without a page.
    # ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("tour_win")
    a.raw("60", "pushad")
    a.call("tour_init")
    a.raw("8B C3", "mov         eax,ebx")
    a.raw("8B B3 " + _le(TOUR_STEP), "mov         esi,dword ptr [ebx+%08Xh]" % TOUR_STEP)
    a.raw("85 F6", "test        esi,esi")
    a.jcc_near("je", "tour_win_yes")                      # the first win of all
    for step in (TOUR_OPP, TOUR_KARTS, TOUR_CHARS, TOUR_ITEMS):
        a.raw("83 FE %02X" % step, "cmp         esi,%d" % step)
        a.jcc_near("je", "tour_win_%d" % step)
    a.raw("83 FE %02X" % TOUR_PERITEM, "cmp         esi,%d" % TOUR_PERITEM)
    a.jcc_near("jne", "tour_win_vars")                    # (every step is open)
    a.call("items_peritem")                               # "Pro Item" with a preset
    a.jcc_near("jne", "tour_win_tune")
    cmp_gp(a, ITEM_PRESET_VALUE, ITEMS_STD)
    a.jcc_near("je", "tour_win_tune")
    a.jmp("tour_win_yes")
    a.label("tour_win_%d" % TOUR_OPP)                     # "Verbesserte Fahrer", or "Tempo" faster than the
    cmp_gp(a, STD_MARK, STD_MAGIC)                        # class's own (model.tour_faster)
    a.jcc_near("jne", "tour_win_tune")
    a.call("opp_perchar")                                 # (both rows hidden: no effect, so they do not count)
    a.jcc_near("je", "tour_win_tune")
    cmp_gp(a, NEW_VALUE, 0)
    a.jcc_near("jne", "tour_win_yes")
    a.raw("8B 4B 10", "mov         ecx,dword ptr [ebx+10h]")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_near("ja", "tour_win_tune")
    a.call("opp_tempo")                                   # ("Standard": the class's own)
    disp = tdisp(a, "opp_class_tempo")
    a.raw("0F BE 8C 0D " + _le(disp), "movsx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_near("jg", "tour_win_yes")
    a.jmp("tour_win_tune")
    a.label("tour_win_%d" % TOUR_KARTS)                   # "Computer-Karts", "Startplatz", "Abkürzungen"
    a.call("kart_setting")
    a.raw("83 F9 %02X" % KARTS_STOCK, "cmp         ecx,%s" % _imm(KARTS_STOCK))
    a.jcc_near("jne", "tour_win_yes")
    cmp_gp(a, STARTPOS_MARK, STARTPOS_MAGIC)
    a.jcc_near("jne", "tour_win_tune")
    cmp_gp(a, STARTPOS_VALUE, 0)
    a.jcc_near("jne", "tour_win_yes")
    cmp_gp(a, ROUTES_MARK, ROUTES_MAGIC)
    a.jcc_near("jne", "tour_win_tune")
    cmp_gp(a, ROUTES_VALUE, 0)
    a.jcc_near("jne", "tour_win_yes")
    a.jmp("tour_win_tune")
    a.label("tour_win_%d" % TOUR_ITEMS)                   # "Neue Box", "Spezial-Items"
    cmp_gp(a, ITEMS_MARK, ITEMS_MAGIC)
    a.jcc_near("jne", "tour_win_tune")
    cmp_gp(a, ITEM_RESPAWN_VALUE, RESPAWN_STD)
    a.jcc_short("jne", "tour_win_yes")
    a.call("items_peritem")                               # ("Spezial-Items" hidden)
    a.jcc_near("je", "tour_win_tune")
    cmp_gp(a, ITEM_SPECIAL_VALUE, 0)
    a.jcc_short("jne", "tour_win_yes")
    a.jmp("tour_win_tune")
    a.label("tour_win_%d" % TOUR_CHARS)                   # "Pro Fahrer" with a preset
    a.call("opp_perchar")
    a.jcc_near("jne", "tour_win_tune")
    cmp_gp(a, CHARS_PRESET_VALUE, CHARS_STD)
    a.jcc_near("je", "tour_win_tune")
    a.label("tour_win_yes")
    a.raw("46", "inc         esi")
    a.raw("89 B3 " + _le(TOUR_STEP), "mov         dword ptr [ebx+%08Xh],esi" % TOUR_STEP)
    cmp_gp(a, UNLOCK_MARK, UNLOCK_MAGIC)
    a.jcc_short("je", "tour_win_tune")
    a.raw("0F AB B3 " + _le(TOUR_PEND), "bts         dword ptr [ebx+%08Xh],esi" % TOUR_PEND)
    a.call("tour_first")
    a.jmp("tour_win_tune")
    # every step is open: "Pro Item" with own values, no built-in preset, opens the variants (model.tour_win_vars)
    a.label("tour_win_vars")
    done_test(a, TOUR_VARS)
    a.jcc_short("jne", "tour_win_tune")
    a.call("items_peritem")
    a.jcc_short("jne", "tour_win_tune")
    ins(a, f"mov eax,[ebx+{ITEM_PRESET_VALUE}]; dec eax; cmp eax,{LIST_OWN0 - 1}; jb tour_win_tune")
    or_bit(a, TOUR_DONE, TOUR_VARS)
    cmp_gp(a, UNLOCK_MARK, UNLOCK_MAGIC)
    a.jcc_short("je", "tour_win_tune")
    or_bit(a, TOUR_PEND, TOUR_VARS)
    a.label("tour_win_tune")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "tour_win_done")
    done_test(a, TOUR_TUNE_ALL)
    a.jcc_short("jne", "tour_win_done")
    a.call("tune_match")
    done_test(a, TOUR_TUNE_MORE)
    a.jcc_short("jne", "tour_win_whole")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jae", "tour_win_done")                   # (none: -1)
    a.raw("BE " + _le(TOUR_TUNE_MORE), "mov         esi,%s" % _imm(TOUR_TUNE_MORE))
    a.jmp_short("tour_win_tune_set")
    a.label("tour_win_whole")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jb", "tour_win_done")
    a.raw("BE " + _le(TOUR_TUNE_ALL), "mov         esi,%s" % _imm(TOUR_TUNE_ALL))
    a.label("tour_win_tune_set")
    a.raw("0F AB B3 " + _le(TOUR_DONE), "bts         dword ptr [ebx+%08Xh],esi" % TOUR_DONE)
    cmp_gp(a, UNLOCK_MARK, UNLOCK_MAGIC)
    a.jcc_short("je", "tour_win_done")
    a.raw("0F AB B3 " + _le(TOUR_PEND), "bts         dword ptr [ebx+%08Xh],esi" % TOUR_PEND)
    a.label("tour_win_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")


def emit_tour_page(a):
    """The page of a step (tour_build in place of the main menu, tour_update), the goal's line
    (tour_goal), a hidden item (tour_hide)."""
    # ecx = menu, [esp+4] = the address of the page number, which becomes PAGE_TOUR (Menu::SetPage reads
    # it again behind its builders). km_tour = the page of the walkthrough. Item 0 "Weiter", 1 the text,
    # 2 the title.
    a.label("tour_build")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("C7 00 " + _le(PAGE_TOUR), "mov         dword ptr [eax],%s" % _imm(PAGE_TOUR))
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.raw("B8 " + _le(TXT_NEXT), "mov         eax,%s" % _imm(TXT_NEXT))
    a.raw("BA " + _le(TOUR_Y_NEXT), "mov         edx,%s" % _imm(TOUR_Y_NEXT))
    a.call("tune_button")
    t_mov(a, "eax", "km_tour")
    a.raw("05 " + _le(TXT_TOUR_TEXT0 - 1), "add         eax,%s" % _imm(TXT_TOUR_TEXT0 - 1))
    a.raw("BA " + _le(TOUR_Y_TEXT), "mov         edx,%s" % _imm(TOUR_Y_TEXT))
    a.call("tune_label")
    t_mov(a, "eax", "km_tour")
    a.raw("05 " + _le(TXT_TOUR_TITLE0 - 1), "add         eax,%s" % _imm(TXT_TOUR_TITLE0 - 1))
    a.call("tune_title")
    select_item(a, 0)
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # ecx = menu, [esp+4] = frame time: "Weiter" and back lead to the main menu.
    a.label("tour_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    on_key(a, STR_MENU_BACK, "je", "tour_update_next", near=False)
    on_key(a, STR_MENU_SELECT, "jne", "tune_out")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")
    a.jcc_near("jne", "tune_out")
    a.label("tour_update_next")
    open_page(a, 0)
    a.jmp("tune_out")

    # Item eax of the page becomes an empty label (the keys and the mouse skip it, the items keep
    # their numbers). esi = menu. Clobbers eax, ecx, edx.
    a.label("tour_hide")
    a.raw("50", "push        eax")
    a.raw("6A 00", "push        0")
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("6B C0 %02X" % MENU_ITEM_SIZE, "imul        eax,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 86 34 01 00 00", "add         eax,dword ptr [esi+00000134h]")
    a.raw("83 20 00", "and         dword ptr [eax],0")
    a.raw("C3", "ret")

    # The text id of the next goal (model.tour_goal): in the tuning class its own two while its page is
    # not whole, else the step's; TXT_TUNING_HIDDEN (empty) when everything is open. ebx = GameParameters.
    # Returns eax. Clobbers ecx, edx.
    a.label("tour_goal")
    a.raw("B8 " + _le(TXT_TOUR_GOAL_TUNE), "mov         eax,%s" % _imm(TXT_TOUR_GOAL_TUNE))
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "tour_goal_step")
    t_tour(a, TOUR_TUNE_MORE)
    a.jcc_short("jb", "tour_goal_done")
    a.raw("40", "inc         eax")
    t_tour(a, TOUR_TUNE_ALL)
    a.jcc_short("jb", "tour_goal_done")
    a.label("tour_goal_step")
    a.raw("B8 " + _le(TXT_TUNING_HIDDEN), "mov         eax,%s" % _imm(TXT_TUNING_HIDDEN))
    t_tour(a, TOUR_VARS)
    a.jcc_short("jae", "tour_goal_done")
    a.raw("B8 " + _le(TXT_TOUR_GOAL_VARS), "mov         eax,%s" % _imm(TXT_TOUR_GOAL_VARS))
    t_tour(a, TOUR_STEPS)
    a.jcc_short("jae", "tour_goal_done")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("tour_state")
    a.raw("8D 82 " + _le(TXT_TOUR_GOAL0), "lea         eax,[edx+%08Xh]" % TXT_TOUR_GOAL0)
    a.label("tour_goal_done")
    a.raw("C3", "ret")


def emit_tour_tuning(a):
    """The short tuning page (TOUR_PRESETS only, one column, a sentence instead of the values):
    tour_tune_page, tour_pick_build, tour_pick_text, tour_preset, tour_pick_target."""
    presets = tdisp(a, "tour_presets")
    # Which of TOUR_PRESETS is preset eax? Returns edx = its index, len(TOUR_PRESETS) if none. Clobbers ecx.
    a.label("tour_preset")
    a.raw("33 D2", "xor         edx,edx")
    a.label("tour_preset_next")
    a.raw("0F B6 8C 15 " + _le(presets), "movzx       ecx,byte ptr [ebp+edx+%08Xh]" % presets)
    a.raw("3B C8", "cmp         ecx,eax")
    a.jcc_short("je", "tour_preset_done")
    a.raw("42", "inc         edx")
    a.raw("83 FA %02X" % len(TOUR_PRESETS), "cmp         edx,%d" % len(TOUR_PRESETS))
    a.jcc_short("jb", "tour_preset_next")
    a.label("tour_preset_done")
    a.raw("C3", "ret")

    # The tuning page is about to be built: with the short page the values of 250 cc (a first visit)
    # become the first of TOUR_PRESETS (km_tnew: the cursor goes to "Weiter"). Other values can only
    # come from the whole page (under "Alles freigeschaltet"): it opens for good. In the second step the
    # player changes two values: the whole page opens only for an own preset, or when the other six are no
    # built-in preset's (tour_tune_two). ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx, edi.
    a.label("tour_tune_page")
    t_store(a, "km_tnew", 0)
    t_tour(a, TOUR_TUNE_ALL)
    a.jcc_short("jae", "tour_tune_page_done")
    a.call("tune_match")
    t_tour(a, TOUR_TUNE_MORE)
    a.jcc_short("jae", "tour_tune_page_mid")
    a.call("tour_preset")
    a.raw("83 FA %02X" % len(TOUR_PRESETS), "cmp         edx,%d" % len(TOUR_PRESETS))
    a.jcc_short("jb", "tour_tune_page_done")
    a.raw("83 F8 %02X" % TUNE_PRESET_DEFAULT, "cmp         eax,%d" % TUNE_PRESET_DEFAULT)
    a.jcc_short("je", "tour_tune_page_first")
    a.label("tour_tune_page_whole")
    a.call("tour_init")
    or_bit(a, TOUR_DONE, TOUR_TUNE_ALL)
    a.label("tour_tune_page_done")
    a.raw("C3", "ret")
    a.label("tour_tune_page_mid")
    a.raw("50", "push        eax")
    a.call("edit_own")                                    # the values come from an own preset
    a.raw("58", "pop         eax")
    a.jcc_short("jns", "tour_tune_page_whole")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jb", "tour_tune_page_done")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("jne", "tour_tune_page_whole")             # ... or equal one
    a.call("tour_tune_two")
    a.jcc_short("jne", "tour_tune_page_whole")
    a.raw("C3", "ret")
    a.label("tour_tune_page_first")
    t_store(a, "km_tnew", 1)
    a.label("tour_tune_first")                            # (also "Standard" with the short page)
    a.raw("B8 " + _le(TOUR_PRESETS[0]), "mov         eax,%s" % _imm(TOUR_PRESETS[0]))
    a.call("tune_preset_ptr")
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.jmp("preset_load")

    # Are the values behind the first TOUR_EDIT_ROWS those of a built-in preset (model.tour_keeps_values)?
    # Returns "equal" if so. ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx, edi.
    a.label("tour_tune_two")
    a.raw("33 C0", "xor         eax,eax")
    a.label("tour_tune_two_preset")
    a.call("tune_preset_ptr")
    a.raw("B9 " + _le(TOUR_EDIT_ROWS), "mov         ecx,%s" % _imm(TOUR_EDIT_ROWS))
    a.call("tune_equal_next")                             # (compares from value ecx on)
    a.jcc_short("je", "tour_tune_two_done")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jb", "tour_tune_two_preset")
    a.raw("85 C0", "test        eax,eax")                  # ("not equal")
    a.label("tour_tune_two_done")
    a.raw("C3", "ret")

    # The tuning page is built: the short one keeps only TOUR_PRESETS, in one column, without the
    # headings and "Bearbeiten"; the second step's: tour_pick_mid. esi = menu, ebp = tune_T. Keeps every register.
    a.label("tour_pick_build")
    t_tour(a, TOUR_TUNE_MORE)
    a.jcc_short("jb", "tour_pick_build_go")
    t_tour(a, TOUR_TUNE_ALL)
    a.jcc_near("jb", "tour_pick_mid")
    a.raw("C3", "ret")
    a.label("tour_pick_build_go")
    a.raw("60", "pushad")
    ys = tdisp(a, "tour_pick_y")
    a.raw("33 FF", "xor         edi,edi")
    a.label("tour_pick_build_item")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("8B 8C BD " + _le(ys), "mov         ecx,dword ptr [ebp+edi*4+%08Xh]" % ys)
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "tour_pick_build_shown")
    a.call("tour_hide")
    a.jmp_short("tour_pick_build_next")
    a.label("tour_pick_build_shown")
    a.raw("6B C0 %02X" % MENU_ITEM_SIZE, "imul        eax,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 86 34 01 00 00", "add         eax,dword ptr [esi+00000134h]")
    a.raw("83 60 24 00", "and         dword ptr [eax+24h],0")
    a.raw("89 48 28", "mov         dword ptr [eax+28h],ecx")
    a.label("tour_pick_build_next")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % PICK_N, "cmp         edi,%s" % _imm(PICK_N))
    a.jcc_short("jb", "tour_pick_build_item")
    for item in (PICK_ITEM_EDIT,) + tuple(range(PICK_ITEM_HEADS, PICK_ITEM_VALUES)):
        a.raw("B8 " + _le(item), "mov         eax,%s" % _imm(item))
        a.call("tour_hide")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    for item, x in zip((PICK_ITEM_RANDOM, PICK_ITEM_NEXT, PICK_ITEM_BACK), TOUR_PICK_X_BUTTONS):
        item_float(a, item, 0x24, x)
    t_mov(a, "eax", "km_tnew")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "tour_pick_build_done")
    select_item(a, PICK_ITEM_NEXT)
    a.label("tour_pick_build_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The page of the second step: no own presets. "Geändert" stands alone in their column; while it is not
    # shown, the column goes and the other three move to the middle. esi = menu. Keeps every register.
    a.label("tour_pick_mid")
    changed = next(k for k, (p, _, _) in enumerate(PICK_ENTRIES) if p == PICK_CHANGED)
    assert changed == OWN_SLOTS and [c for _, c, _ in PICK_ENTRIES[:changed + 2]] == [0] * (changed + 1) + [1]
    a.raw("60", "pushad")
    a.raw("33 FF", "xor         edi,edi")
    a.label("tour_pick_mid_slot")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tour_hide")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % OWN_SLOTS, "cmp         edi,%s" % _imm(OWN_SLOTS))
    a.jcc_short("jb", "tour_pick_mid_slot")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    item_float(a, changed, 0x28, PICK_Y0)
    a.raw("83 B8 %s 00" % _le(changed * MENU_ITEM_SIZE), "cmp         dword ptr [eax+%08Xh],0" % (changed * MENU_ITEM_SIZE))
    a.jcc_short("jne", "tour_pick_mid_done")
    a.raw("B8 " + _le(PICK_ITEM_HEADS), "mov         eax,%s" % _imm(PICK_ITEM_HEADS))
    a.call("tour_hide")
    shift_items(a, "tour_pick_mid", ((changed + 1, PICK_N - changed - 1), (PICK_ITEM_HEADS + 1, len(PICK_X) - 1)), TOUR_PICK_SHIFT)
    a.label("tour_pick_mid_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The edit page in the second step: without the captions, "Speichern" and what belongs to an own preset;
    # "Zurücksetzen" and "Zurück" in one line. esi = menu. Clobbers eax, ecx, edx.
    a.label("edit_short")
    t_tour(a, TOUR_TUNE_ALL)
    a.jcc_short("jae", "edit_short_done")
    for item in (EDIT_ITEM_SAVE, EDIT_ITEM_RENAME, EDIT_ITEM_DELETE, EDIT_ITEM_CAPTIONS, EDIT_ITEM_CAPTIONS + 1):
        a.raw("B8 " + _le(item), "mov         eax,%s" % _imm(item))
        a.call("tour_hide")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    for item, x in zip((EDIT_ITEM_RESET, EDIT_ITEM_BACK), EDIT_X_SHORT):
        item_float(a, item, 0x24, x)
        item_float(a, item, 0x28, EDIT_Y_UPPER)
    a.label("edit_short_done")
    a.raw("C3", "ret")

    # The sentence of the entry under the cursor (on the buttons: of the preset the values equal) in
    # place of its eight values. esi = menu, ebx = GameParameters, ebp = tune_T. Keeps every register.
    a.label("tour_pick_text")
    a.raw("60", "pushad")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_short("jae", "tour_pick_text_now")
    tab = tdisp(a, "pick_tab")
    a.raw("0F B6 84 85 " + _le(tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % tab)
    a.jmp_short("tour_pick_text_have")
    a.label("tour_pick_text_now")
    a.call("tune_match")
    a.label("tour_pick_text_have")
    a.call("tour_preset")
    a.raw("83 FA %02X" % len(TOUR_PRESETS), "cmp         edx,%d" % len(TOUR_PRESETS))
    a.jcc_short("jae", "tour_pick_text_done")
    a.raw("81 C2 " + _le(TXT_TOUR_PICK0), "add         edx,%s" % _imm(TXT_TOUR_PICK0))
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "52", "push        edx")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("B8 " + _le(PICK_ITEM_VALUES), "mov         eax,%s" % _imm(PICK_ITEM_VALUES))
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.label("tour_pick_text_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Where the keys lead on the tuning page (pick_target), on the short one by its own table.
    a.label("tour_pick_target")
    t_tour(a, TOUR_TUNE_MORE)
    a.jcc_near("jae", "pick_target")
    nav_target(a, "tour_target", "tour_nav", PICK_NAV_N, PICK_LAST_ITEM, PICK_ITEM_EDIT)


def emit_tour_data(a):
    """The walkthrough's tables."""
    a.label("tour_presets")
    a.data(bytes(TOUR_PRESETS), "the presets of the short tuning page")
    a.label("tour_pick_y")
    a.data(struct.pack("<%df" % PICK_N, *tour_pick_ys()), "short tuning page: the y of each entry (0: hidden)")
    a.label("tour_nav")
    a.data(tour_nav(), "short tuning page: the item up, down, left, right of each item (FEh: the entry selected last)")
    a.label("ach_need")
    a.data(bytes(ACH_NEED.get(key, 0) for key, _ in ACHIEVEMENTS), "per achievement the step that shows it (0: always shown)")
