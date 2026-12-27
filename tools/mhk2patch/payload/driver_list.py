"""The view "Pro Fahrer" of the time trial's highscores (1.14, #45): the best time of each driver on a track, from the own-... files of driver_trial.py.

The page (18h) is the game's. Its row "Rangliste" / "Pro Fahrer" (item 2) stands where the dead button "Lade Phantom Kart" was. In the view of the
drivers hsb_view_rows writes seven rows in place of the game's six; the best lap under the table stays. The game builds the page anew when the track,
the class or the view changes, so the files are read then and not in every frame.
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .ops import at, ins

# the frame of hsb_view_rows: a std::string, what tt_name reads of a header (track, class, driver), the preset, the track's phantom, the list's row, the
# seven times, a cell's text with its look, the file's name or the row's rank
TEXT, HDR, PRESET, ENTRY, ROW, TIMES, BUF, NAME, FRAME = 0, 0x20, 0x2C, 0x30, 0x34, 0x40, 0x60, 0xE0, 0x120
NONE, DONE = 0x7F000000, 0x7FFFFFFF         # no time, a row that is written: above every time


def emit_driver_list(a):
    m = lambda name, off=0: at(a, name, off)
    SEL_BACK = {"click": 0x0041ED55, "left": 0x0041EF04, "right": 0x0041EF7D}

    # The other view, with the menu's sound. Keeps every register.
    ins(a, f"hsb_view_turn:; pushad; call tune_base; xor [ebp+{m('km_hsview')}],1; push 1; push {STR_MENU_TOGGLE}")
    a.call(SOUNDMGR_GET)
    ins(a, "mov ecx,eax")
    a.call(FIND_SOUND)
    near(a, "test eax,eax; je hsb_view_turned; mov edx,[eax]; mov ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    ins(a, "hsb_view_turned:; popad; ret")

    # A click on the row's arrows (the page's jump table: +14Ch is 1 or 2), left and right on it (eax = the item - 1). esi = the menu.
    ins(a, "hsb_view_click:; mov eax,[esi+0x14C]; dec eax; cmp eax,1; ja hsb_view_click_no; call hsb_view_turn")
    a.jmp(SEL_BACK["click"])
    a.label("hsb_view_click_no")
    a.jmp(0x0041EE5B)
    for side, row, out in (("left", 0x0041EE91, 0x0041EF14), ("right", 0x0041EF4A, 0x0041F678)):
        ins(a, f"hsb_view_{side}:; dec eax; je hsb_view_{side}_class; dec eax; jne hsb_view_{side}_out; call hsb_view_turn")
        a.jmp(SEL_BACK[side])
        a.label(f"hsb_view_{side}_class")
        a.jmp(row)
        a.label(f"hsb_view_{side}_out")
        a.jmp(out)

    # The build of the page (esi = the menu, ebx = 0): the row itself ...
    ins(a, f"hsb_view_item:; pushad; call tune_base; mov eax,[ebp+{m('km_hsview')}]; add eax,{TXT_HS_VIEW}; push {HS_Y_VIEW}; sub esp,0x1C; mov edx,esp; call ch_text; push [esp+0x1C]; push eax; mov ecx,esi")
    a.call(ADD_BUTTON)
    ins(a, "mov [eax],3; mov ecx,esp")                                      # a row with arrows
    a.call(STR_DTOR)
    ins(a, "add esp,0x20; popad")
    a.jmp(0x0041C192)
    # ... the heads: "Fahrer" in place of "Spieler", none for the character
    ins(a, f"hsb_view_head:; pushad; call tune_base; cmp [ebp+{m('km_hsview')}],0; popad; jne hsb_view_head_own; push {0x173}")
    a.jmp(0x0041C296)
    ins(a, f"hsb_view_head_own:; push {TXT_HS_DRIVER}")
    a.jmp(0x0041C296)
    ins(a, f"hsb_view_char:; pushad; call tune_base; cmp [ebp+{m('km_hsview')}],0; popad; jne hsb_view_char_no; push ebx; lea eax,[esp+{0x93C}]")
    a.jmp(0x0041C333)
    a.label("hsb_view_char_no")
    a.jmp(0x0041C37C)
    # ... and the rows. The game goes on with ebp = 10h.
    ins(a, f"hsb_view_table:; pushad; call tune_base; cmp [ebp+{m('km_hsview')}],0; je hsb_view_table_game; call hsb_view_rows; popad; mov ebp,16")
    a.jmp(0x0041C75F)
    ins(a, f"hsb_view_table_game:; popad; lea edx,[esp+{0xBD8}]; mov [esp+0x14],edx")
    a.jmp(0x0041C3DB)

    # The seven rows, the fastest driver on top, those without a time below in grey. esi = the menu, ebp = tune_T. Clobbers all others.
    ins(a, f"hsb_view_rows:; sub esp,{FRAME}; mov eax,[esi+{0x1A4}]; inc eax; mov [esp+{HDR}],eax; mov ecx,eax; mov eax,[esi+{0x1AC}]; call hs_row; add eax,ecx; imul eax,eax,{PHANTOM_SIZE}")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"lea eax,[ebx+eax+{PHANTOM_TABLE - PHANTOM_SIZE}]; mov [esp+{ENTRY}],eax",
        # class 0..4: its files; 6..: the preset class - 1; HS_OTHER: those of the tuning class with other values
        f"mov eax,[esi+{0x1AC}]; xor ecx,ecx; cmp eax,5; jb hsb_view_class; lea ecx,[eax-1]; cmp eax,{HS_OTHER}; mov eax,5; jne hsb_view_class; xor ecx,ecx",
        f"hsb_view_class:; mov [esp+{HDR + 4}],eax; mov [esp+{PRESET}],ecx; xor edi,edi")
    # the time of driver edi: that of the own file, or the track's phantom when it is the driver's and the player's own (a run of an older build)
    near(a, f"hsb_view_time:; mov [esp+{HDR + 8}],edi; push esi; lea esi,[esp+{HDR + 4 - 0x4C}]; lea edx,[esp+{NAME + 4}]; mov eax,[esp+{PRESET + 4}]; call tt_name_as; pop esi",
         f"lea eax,[esp+{NAME}]; call tt_time; test eax,eax; jne hsb_view_have; mov eax,{NONE}", f"hsb_view_have:; mov [esp+edi*4+{TIMES}],eax",
         f"mov ebx,[esp+{ENTRY}]; cmp [ebx+0x4C],0; je hsb_view_next; cmp edi,[ebx+0x54]; jne hsb_view_next; push edi; mov edi,ebx; call tt_mine; pop edi; jne hsb_view_next",
         f"mov eax,[ebx+0x58]; cmp eax,[esp+edi*4+{TIMES}]; jae hsb_view_next; mov [esp+edi*4+{TIMES}],eax",
         f"hsb_view_next:; inc edi; cmp edi,{CHARS}; jb hsb_view_time; mov [esp+{ROW}],0")
    # a row: the fastest that is left
    near(a, f"hsb_view_row:; xor edi,edi; mov ecx,1", f"hsb_view_least:; mov eax,[esp+ecx*4+{TIMES}]; cmp eax,[esp+edi*4+{TIMES}]; jae hsb_view_least_next; mov edi,ecx",
         f"hsb_view_least_next:; inc ecx; cmp ecx,{CHARS}; jb hsb_view_least; mov ebx,[esp+edi*4+{TIMES}]; mov [esp+edi*4+{TIMES}],{DONE}")
    # its rank, name and time; without a time "--" twice
    near(a, f"cmp ebx,{NONE}; je hsb_view_no_rank; mov eax,[esp+{ROW}]; inc eax; push eax; lea eax,[ebp+{m('hsb_rank_fmt')}]; push eax; lea eax,[esp+{NAME + 8}]; push eax")
    t_call_import(a, IMP_WSPRINTF)
    near(a, f"add esp,12; lea eax,[esp+{NAME}]; jmp hsb_view_rank", f"hsb_view_no_rank:; lea eax,[ebp+{m('hsb_none')}]", "hsb_view_rank:; mov edx,100; lea ecx,[esp+%d]; call hsb_view_cell" % BUF)
    ins(a, f"lea eax,[edi+{0x136}]; mov edx,esp; call ch_text; mov edx,170; lea ecx,[esp+{BUF}]; call hsb_view_cell; mov ecx,esp")
    a.call(STR_DTOR)
    near(a, f"lea eax,[ebp+{m('hsb_none')}]; cmp ebx,{NONE}; je hsb_view_no_time; push ebx; lea eax,[esp+4]; push eax")
    a.call(TIME_TEXT)
    ins(a, "mov ecx,eax")
    a.call(STR_CSTR)
    ins(a, f"mov edx,450; lea ecx,[esp+{BUF}]; call hsb_view_cell; mov ecx,esp")
    a.call(STR_DTOR)
    near(a, "jmp hsb_view_row_next", f"hsb_view_no_time:; mov edx,450; lea ecx,[esp+{BUF}]; call hsb_view_cell",
         f"hsb_view_row_next:; inc [esp+{ROW}]; cmp [esp+{ROW}],{CHARS}; jb hsb_view_row; add esp,{FRAME}; ret")

    # The text eax at x edx in the row, in the game's look, grey without a time (ebx). ecx = the frame's BUF. Keeps ebx, esi, edi, ebp.
    near(a, f"hsb_view_cell:; push edx; push [ecx+{ROW - BUF}]; push ecx; push eax; lea eax,[ebp+{m('hsb_cell')}]; cmp ebx,{NONE}; jne hsb_view_white; lea eax,[ebp+{m('hsb_cell_grey')}]", "hsb_view_white:; push eax; push ecx")
    t_call_import(a, IMP_WSPRINTF)
    ins(a, f"add esp,12; pop eax; pop ecx; imul ecx,ecx,{HS_VIEW_STEP}; add ecx,{HS_VIEW_Y0}; pop edx; push ecx; push edx; push eax; mov ecx,esi")
    a.call(ADD_LABEL_XY)
    ins(a, "ret")
