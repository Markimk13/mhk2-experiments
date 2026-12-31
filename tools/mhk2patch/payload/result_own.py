"""The driver chosen in the time trial's result list (page 0Fh, 1.14, #45): the green row, or a seventh one with the driver's best time.

The game lists the five best times and, at its place among them, the track's phantom. A driver who is not among the five had no row of an own. The
best time is that of driver_trial.py (km_ttown: 0 in every other race, then the page stays the game's).
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins

ENTRIES, ENTRY_SIZE, ENTRY_NAME, ENTRY_CHAR = 0x234, 0xB4, 0x50, 0xA0        # a list of the time trial: five times, names (16 bytes), characters
ROW_STRINGS, ROW_SIZE = (0, 0x1C, 0x38, 0x54, 0x70), 0x8C                   # a row of the page: rank, name, time, driver, "NEU"
TEXT, BUF, FRAME = 0, 0x20, 0xA0


def emit_result_own(a):
    m = lambda name, off=0: at(a, name, off)
    # eax = the page's row (0..5) with the best entry of the driver chosen, -1: not among the five, -2: no best time. A name "-" is one of the game's
    # own entries. ebp = tune_T. Keeps every other register.
    near(a, f"rl_find:; push ebx; push ecx; push edx; push esi; push edi; mov eax,-2; cmp [ebp+{m('km_ttown')}],0; je rl_find_out")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"mov eax,[ebx+0x10]; call hs_row; mov ecx,[ebx+0x50]; add eax,[ebx+ecx*4+{GP_TRACK_LIST}]; mov edx,eax; imul edx,edx,{ENTRY_SIZE}; lea esi,[ebx+edx+{ENTRIES}]",
         f"imul eax,eax,{PHANTOM_SIZE}; lea edi,[ebx+eax+{PHANTOM_TABLE}]; xor ecx,ecx",
         f"rl_find_next:; movzx eax,byte [esi+ecx*4+{ENTRY_CHAR}]; cmp eax,[ebx+0x58]; jne rl_find_step; mov eax,ecx; shl eax,4; mov eax,[esi+eax+{ENTRY_NAME}]; and eax,0xFFFF; cmp eax,{ord('-')}; jne rl_find_have",
         "rl_find_step:; inc ecx; cmp ecx,5; jb rl_find_next; mov eax,-1; jmp rl_find_out",
         # the row of the track's phantom stands above the first slower time
         "rl_find_have:; mov eax,[edi+0x58]; cmp eax,[esi+ecx*4]; jae rl_find_row; inc ecx",
         "rl_find_row:; mov eax,ecx", "rl_find_out:; pop edi; pop esi; pop edx; pop ecx; pop ebx; ret")

    # In place of the call that fills the six rows (class, track, the strings): the driver's one in green.
    ins(a, "rl_rows:; push [esp+12]; push [esp+12]; push [esp+12]")
    a.call(TT_ROWS)
    near(a, f"pushad; call tune_base; call rl_find; test eax,eax; js rl_rows_out; imul eax,eax,{ROW_SIZE}; mov esi,[esp+{0x20 + 12}]; add esi,eax")
    for off in ROW_STRINGS:
        ins(a, f"lea ecx,[esi+{off}]; call hsv_green")
    ins(a, "rl_rows_out:; popad; ret 12")

    # The next row's y (ebp) and its strings (ecx); the flags of "is it below the last one". With a seventh row they stand closer.
    ins(a, f"rl_step:; add ecx,{ROW_SIZE}; push ebp; call tune_base; call rl_find; pop ebp; cmp eax,-1; je rl_step_own; add ebp,{RL_STEP}; cmp ebp,{HS_VIEW_Y0 + 6 * RL_STEP}; ret",
        f"rl_step_own:; add ebp,{HS_VIEW_STEP}; cmp ebp,{HS_VIEW_Y0 + 6 * HS_VIEW_STEP}; ret")

    # Behind the six rows (esi = the menu): the seventh, with the driver's best time. The name is the player's, "NEU" stands behind the time of this run.
    near(a, f"rl_own:; pushad; call tune_base; call rl_find; cmp eax,-1; jne rl_own_out; sub esp,{FRAME}")
    ins(a, f"lea eax,[ebp+{m('hsb_none')}]; mov edx,100; call rl_cell")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"cmp [ebx+{NAME_MARK_OFFSET}],{NAME_MARK}; jne rl_own_time; lea eax,[ebx+{NAME_OFFSET}]; mov edx,170; call rl_cell",
        f"rl_own_time:; push [ebp+{m('km_ttown')}]; lea eax,[esp+4]; push eax")
    a.call(TIME_TEXT)
    ins(a, "mov ecx,eax")
    a.call(STR_CSTR)
    ins(a, "mov edx,450; call rl_cell; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, f"mov eax,[ebx+0x58]; add eax,{0x136}; mov edx,esp; call ch_text; mov edx,600; call rl_cell; mov ecx,esp")
    a.call(STR_DTOR)
    t_lea(a, "eax", STR_NEW_PHANTOM)
    near(a, f"call tt_time; cmp eax,[ebp+{m('km_ttown')}]; jne rl_own_old; mov eax,{0x17F}; mov edx,esp; call ch_text; mov edx,720; call rl_cell; mov ecx,esp")
    a.call(STR_DTOR)
    ins(a, f"rl_own_old:; add esp,{FRAME}", "rl_own_out:; popad; push 0x280")          # displaced
    a.jmp(RL_OWN_BACK)
    # The text eax at x edx in that row. esi = the menu, ebp = tune_T, the frame's BUF behind the return address. Keeps ebx, esi, edi, ebp.
    ins(a, f"rl_cell:; push edx; push eax; lea eax,[ebp+{m('rl_look')}]; push eax; lea eax,[esp+{BUF + 16}]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, f"add esp,12; pop edx; lea eax,[esp+{BUF + 4}]; push {HS_VIEW_Y0 + 6 * HS_VIEW_STEP}; push edx; push eax; mov ecx,esi")
    a.call(ADD_LABEL_XY)
    ins(a, "ret")
