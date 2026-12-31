"""The tab "Täglich" of the challenges, page 32h: the daily challenges of this week or of the last one as a list, Monday to Sunday, below
them the sum of their times.

The best times are in a file of their own (STR_WK_FILE; km_wk is its content): one slot per day % WK_SLOTS, so two weeks stay and a wrong clock costs nothing
until a race is driven with it. A run belongs to the day of its challenge, and what counts depends on the day it began on (km_runday, set
at each start and restart): the day's best time when that day is in the same week (wk_open), the streak, "Eine Woche" and the days with
gold only when it is that very day (st_challenge). A day to come shows nothing but its date, and is never drawn.

The rows, buttons, tabs and the driver have the item numbers of the other lists (CHL_ITEM_*), the picker of the week that of the list of
"Level" (LV_ITEM_LIST).
"""
from ..consts import *
from .challenge_levels import near
from .challenge_list_keys import SEL, list_input
from .challenge_rows import FRAME, REC, R_LABEL, R_NAME, R_NUM, R_PRESET, R_STARS, R_TAG, R_TIME, R_TRACK, add_text
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_week(a):
    """The days, the file, the way back from a race."""
    m = lambda name, off=0: at(a, name, off)
    wk = lambda off: f"[ebp+{m('km_wk', off)}]"
    day, today, last = (f"[ebp+{m(name)}]" for name in ("km_wkday", "km_wktoday", "km_wklast"))
    SUM = WK_BYTES - 4
    # eax = a day: eax = the Monday of its week, edx = the weekday, 0..6 (challenge_week). Clobbers ecx.
    ins(a, f"wk_monday:; push eax; xor edx,edx; mov ecx,{WK_DAYS}; div ecx; pop eax; sub eax,edx; ret")
    # "below": the day eax can be driven for its week on the day ecx (challenge_week_open). Clobbers nothing.
    ins(a, f"wk_open:; push eax; push ecx; push edx; mov eax,ecx; xor edx,edx; mov ecx,{WK_DAYS}; div ecx; mov ecx,[esp+4]; sub ecx,[esp+8]; inc edx; cmp ecx,edx; pop edx; pop ecx; pop eax; ret")
    # eax = a day: ecx -> its slot. Clobbers edx.
    ins(a, f"wk_slot:; push eax; xor edx,edx; mov ecx,{WK_SLOTS}; div ecx; pop eax; lea ecx,[ebp+edx*8+{m('km_wk', WK_HEAD)}]; ret")
    # eax = a day: eax = its best time (its bits), 0 for none. Clobbers ecx, edx.
    near(a, "wk_time:; call wk_slot; call wk_tag; cmp [ecx],eax; mov eax,[ecx+4]; je wk_time_out; xor eax,eax", "wk_time_out:; ret")
    # eax = a day: as its slot has it, with WK_SHORT when its stretch is a short one (challenge_week_tag). Clobbers edx.
    ins(a, f"wk_tag:; push ecx; push eax; call ch_daily_seed; call seed_ver; pop ecx; cmp eax,{CH_SHORT_VERSION}; mov eax,ecx; jne wk_tag_out; or eax,{WK_SHORT}", "wk_tag_out:; pop ecx; ret")
    # eax = the checksum (challenge_week_sum). Clobbers ecx.
    near(a, f"wk_sum:; mov eax,{TRAP_SUM_START}; xor ecx,ecx", f"wk_sum_next:; xor eax,[ebp+ecx*4+{m('km_wk')}]; imul eax,eax,{TRAP_SUM_MUL}; inc ecx; cmp ecx,{SUM // 4}; jb wk_sum_next; ret")

    # The file into km_wk; one that is missing or damaged, or of another draw, is an empty one. The best time of the day that a build without this file
    # left in settings.dat (DAILY_ENTRY) goes into its slot, unless that has a time of this or a later day. Keeps every register.
    empty = f"xor eax,eax; mov ecx,{WK_BYTES // 4}; lea edi,{wk(0)}; rep stosd"
    near(a, f"wk_read:; pushad; {empty}; lea eax,[ebp+{m('wk_file')}]; mov edx,{OPEN_EXISTING}; call file_open; cmp eax,-1; je wk_read_new; mov esi,eax",
         f"push 0; mov ecx,esp; push 0; push ecx; push {WK_BYTES}; lea eax,{wk(0)}; push eax; push esi")
    t_call_import(a, IMP_READFILE)
    near(a, f"mov eax,esi; call chl_close; pop edi; cmp edi,{WK_BYTES}; jne wk_read_bad; call wk_sum; cmp eax,{wk(SUM)}; jne wk_read_bad; cmp {wk(0)},{WK_MAGIC}; jne wk_read_bad; cmp {wk(4)},{CH_DRAW_VERSION}; je wk_read_old",
         f"wk_read_bad:; {empty}", f"wk_read_new:; mov {wk(0)},{WK_MAGIC}; mov {wk(4)},{CH_DRAW_VERSION}", "wk_read_old:")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"cmp [ebx+{DAILY_ENTRY}],{DAILY_MAGIC}; jne wk_read_out; mov esi,[ebx+{DAILY_ENTRY + 8}]; test esi,esi; je wk_read_out; mov eax,[ebx+{DAILY_ENTRY + 4}]; call wk_slot; cmp [ecx],eax; jae wk_read_out; mov [ecx],eax; mov [ecx+4],esi",
         "wk_read_out:; popad; ret")
    # km_wk into the file. Keeps every register.
    near(a, f"wk_write:; pushad; call wk_sum; mov {wk(SUM)},eax; lea eax,[ebp+{m('wk_file')}]; mov edx,{OPEN_ALWAYS}; call file_open; cmp eax,-1; je wk_write_out; mov esi,eax",
         f"push 0; mov ecx,esp; push 0; push ecx; push {WK_BYTES}; lea eax,{wk(0)}; push eax; push esi")
    t_call_import(a, IMP_WRITEFILE)
    near(a, "pop ecx; mov eax,esi; call chl_close", "wk_write_out:; popad; ret")

    # CH_BEST is a new best time of the daily challenge drawn: its day gets it, when the run began in the same week. Keeps every register.
    near(a, f"wk_put:; pushad; call wk_read; mov eax,[ebp+{m(CH_DAY)}]; mov ecx,[ebp+{m('km_runday')}]; call wk_open; jae wk_put_out; call wk_slot; call wk_tag; mov [ecx],eax; mov eax,[ebp+{m(CH_BEST)}]; mov [ecx+4],eax; call wk_write",
         "wk_put_out:; popad; ret")
    # "equal": the run just driven counts nowhere: a day of another week than the one it began in (a restart after the week's end), and no saved one.
    # Clobbers eax, ecx.
    near(a, f"wk_run:; mov eax,[ebp+{m(CH_DAY)}]; test eax,eax; je wk_run_yes; cmp [ebp+{m(CH_SAVED)}],0; jge wk_run_yes; mov ecx,[ebp+{m('km_runday')}]; call wk_open; jb wk_run_yes; xor eax,eax; ret", "wk_run_yes:; or eax,1; ret")

    # eax = the first day of the week shown. Clobbers ecx, edx.
    near(a, f"wk_base:; mov eax,{today}; call wk_monday; cmp {last},0; je wk_base_out; sub eax,{WK_DAYS}", "wk_base_out:; ret")
    # Draws the day km_wkday, with its best time. ebx = GameParameters. Keeps every register.
    ins(a, f"wk_load:; pushad; mov eax,{day}; mov [ebp+{m(CH_DAY)}],eax; mov [ebp+{m(CH_VER)}],{CH_DRAW_VERSION}; call ch_daily_seed; call ch_draw; call chl_find; popad; ret")
    # Selects place eax of the week and draws it. Keeps every register.
    ins(a, f"wk_goto:; pushad; mov esi,eax; call wk_base; add eax,esi; mov {day},eax; call wk_load; popad; ret")
    # The other choice of the week: eax = 0 this one, today selected, 1 the last one, its Monday. Keeps every register.
    near(a, f"wk_show:; pushad; mov {last},eax; xor edx,edx; test eax,eax; jne wk_show_go; mov eax,{today}; call wk_monday", "wk_show_go:; mov eax,edx; call wk_goto; popad; ret")

    # The tab opens: this week with today selected; the first time in a new week the last one, when something was driven in it. A
    # faster time that a saved one of these days has goes into its slot. Keeps every register.
    #   esi the day, edi the Monday
    near(a, f"wk_enter:; pushad; call lv_off; call ch_arm; call ch_today; mov {today},eax; mov [ebp+{m('km_runday')}],eax; call wk_monday; mov edi,eax; mov esi,eax",
         f"wk_enter_day:; mov {day},esi; call wk_load; mov eax,esi; call wk_time; cmp eax,[ebp+{m(CH_BEST)}]; je wk_enter_next; call wk_put", f"wk_enter_next:; inc esi; cmp esi,{today}; jbe wk_enter_day",
         f"call wk_read; xor ebx,ebx; cmp {wk(8)},edi; je wk_enter_show; lea esi,[edi-{WK_DAYS}]", "wk_enter_last:; mov eax,esi; call wk_time; or ebx,eax; inc esi; cmp esi,edi; jb wk_enter_last",
         f"test ebx,ebx; je wk_enter_show; mov {wk(8)},edi; call wk_write; mov ebx,1", "wk_enter_show:; mov eax,ebx")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "call wk_show; popad; ret")

    # Back from the race of a day: it is selected, in the last week when a new one began meanwhile (which has then shown it, but not when "Nächster Tag" goes on at once). With a clock that
    # was set the tab opens anew. ebx = GameParameters. Keeps every register.
    near(a, f"wk_return:; pushad; call ch_today; mov {today},eax; mov esi,[ebp+{m(CH_DAY)}]; mov {day},esi; mov {last},0; mov ecx,eax; mov eax,esi; call wk_open; jb wk_return_load",
         f"mov eax,ecx; call wk_monday; mov edi,eax; sub eax,esi; dec eax; cmp eax,{WK_DAYS}; jae wk_return_new; mov {last},1; cmp [ebp+{m('km_chnext')}],0; jne wk_return_load; call wk_read; mov {wk(8)},edi; call wk_write",
         "wk_return_load:; call wk_load; popad; ret", "wk_return_new:; call wk_enter; popad; ret")

    # What "Nächster Tag" starts is a day: the one behind the day driven, also the Monday behind a Sunday, once it is there. wk_after: eax = that day; "below": it
    # can be driven now. Clobbers ecx, edx.
    ins(a, f"wk_after:; call ch_today; mov ecx,eax; mov eax,[ebp+{m(CH_DAY)}]; inc eax; jmp. wk_open")
    # wk_after_take (from ch_after_take, behind wk_return; eax = the day): this week with it drawn. No longer there (the clock was set): nothing starts.
    near(a, f"wk_after_take:; mov ecx,{today}; call wk_open; jae wk_after_take_no; mov {day},eax; mov {last},0; jmp wk_load", f"wk_after_take_no:; mov [ebp+{m('km_chnext')}],0; ret")


def emit_week_page(a):
    m = lambda name, off=0: at(a, name, off)
    today, last = f"[ebp+{m('km_wktoday')}]", f"[ebp+{m('km_wklast')}]"
    # the frame of challenge_rows, from 40h on: the first day, the sum of the times (hundredths), how many there are, the medals (none, bronze, silver, gold)
    DAY, CENTS, N, CNT = 0x40, 0x44, 0x48, 0x50
    rec = f"mov edx,[esp+{REC}]"

    def text(field, text_id, *args):             # a text into a field of the row's record. Clobbers eax, ecx, edx.
        for arg in reversed(args):
            ins(a, f"push {arg}")
        ins(a, f"push {text_id}; mov edx,[esp+{REC + 4 * len(args) + 4}]; add edx,{field}; push edx; call tune_printf; add esp,{4 * len(args) + 8}")

    # The page (ecx = menu). The selection is on "Weiter" (wk_next); whoever opens it may choose another item.
    ins(a, "wk_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    near(a, f"sub esp,{FRAME}; call wk_read; xor eax,eax", *(f"mov [esp+{off}],eax" for off in (CENTS, N, *(CNT + 4 * k for k in range(4)))), f"call wk_base; mov [esp+{DAY}],eax; xor edi,edi",
         # a day: its name; one to come only that
         f"wk_build_row:; call ch_row_at; mov [esp+{REC}],edx; lea eax,[edx+{R_NAME}]; mov [edx+{R_NUM}],eax; mov byte [edx+{R_TIME}],0; mov byte [edx+{R_STARS}],0; mov [edx+{R_LABEL}],0; mov eax,[esp+{DAY}]; add eax,edi; call ch_date; mov edx,eax; lea eax,[edi+{TXT_WK_DAY0}]")
    text(R_NAME, "eax", "edx", "ecx")
    near(a, f"mov eax,[esp+{DAY}]; add eax,edi; cmp eax,{today}; jbe wk_build_known; {rec}; mov [edx+{R_LABEL}],1; lea eax,[ebp+{m('lv_tag_grey')}]; mov [edx+{R_TAG}],eax; mov [edx+{R_TRACK}],{TXT_WK_HIDDEN - TXT_TRACK0}")
    text(R_PRESET, TXT_WK_HIDDEN)
    # one that is there: drawn, for its track, its preset and its medal times
    near(a, "jmp wk_build_next", f"wk_build_known:; xor ecx,ecx; cmp eax,[ebp+{m('km_wkday')}]; jne wk_build_tag; lea ecx,[ebp+{m('lv_tag_on')}]", f"wk_build_tag:; {rec}; mov [edx+{R_TAG}],ecx; mov [ebp+{m(CH_DAY)}],eax; call ch_daily_seed; call ch_draw",
         f"{rec}; mov eax,[ebx+0x20]; mov [edx+{R_TRACK}],eax; add edx,{R_PRESET}; call ch_preset_text; mov eax,[ebp+{m(CH_DAY)}]; call wk_time; test eax,eax; je wk_build_next",
         f"push eax; call tp_cents; add [esp+{CENTS + 4}],eax; inc [esp+{N + 4}]; mov eax,[esp]; call lv_medal; inc [esp+eax*4+{CNT + 4}]; call lv_tag; mov ecx,eax; pop eax; call ch_row_time",
         f"wk_build_next:; inc edi; cmp edi,{WK_DAYS}; jb wk_build_row; call wk_load",
         # the last row, a label without a name: how many days have a time, and their sum
         f"call ch_row_at; mov [esp+{REC}],edx; lea eax,[edx+{R_NAME}]; mov [edx+{R_NUM}],eax; mov byte [eax],0; mov byte [edx+{R_TIME}],0; mov byte [edx+{R_STARS}],0; mov [edx+{R_LABEL}],1; mov [edx+{R_TAG}],0; mov [edx+{R_TRACK}],{TXT_OPT_EMPTY - TXT_TRACK0}; mov eax,[esp+{N}]")
    text(R_PRESET, TXT_WK_DAYS, "eax")
    near(a, f"mov eax,[esp+{CENTS}]; test eax,eax; je wk_build_rows; xor edx,edx; mov ecx,6000; div ecx; push eax; mov eax,edx; xor edx,edx; mov ecx,100; div ecx; mov ecx,eax; pop eax")       # eax minutes, ecx seconds, edx hundredths
    text(R_TIME, TXT_WK_TIME, "eax", "ecx", "edx")
    # the four buttons, as on the tab Level; in the last week "Weiter" is a grey label
    near(a, f"wk_build_rows:; mov eax,{TXT_WK_ROW}; call ch_rows; call seed_button; mov eax,{f32(CH_X_BOTTOM[0])}; call st_last_x",
         f"mov edx,{CH_Y_BOTTOM}; mov eax,{TXT_CH_SAVED}; push eax; call sv_saved; pop eax; jns wk_build_nosave; mov eax,{TXT_LV_NOSAVE}; call sv_open; jb wk_build_nosave; mov eax,{TXT_CH_SAVE}; call tune_button; jmp wk_build_go", "wk_build_nosave:; call tune_label",
         f"wk_build_go:; mov eax,{f32(CH_X_BOTTOM[1])}; call st_last_x; mov edx,{CH_Y_BOTTOM}; cmp {last},0; jne wk_build_over; mov eax,{TXT_NEXT}; call tune_button; jmp wk_build_back",
         f"wk_build_over:; mov eax,{TXT_WK_OVER}; call tune_label", f"wk_build_back:; mov eax,{f32(CH_X_BOTTOM[2])}; call st_last_x",
         f"mov eax,{TXT_BACK}; mov edx,{CH_Y_BACK}; call tune_button; mov eax,{CH_TAB_DAILY}; call ch_tabs; mov edx,{CH_Y_DRIVER}; mov eax,1; call ch_row_label",
         # the head: the week, the medals of its days
         f"mov eax,{TXT_WK_THIS}; add eax,{last}")
    add_text(a, "eax", [], CH_Y_HEAD, 3, LV_X_LIST)
    ins(a, f"xor eax,eax; mov edx,{CH_Y_PRESET}; call ch_row_label", f"mov eax,[esp+{CNT + 12}]; mov ecx,[esp+{CNT + 8}]; mov edx,[esp+{CNT + 4}]; call ch_counts",
        f"call ch_lines; call ch_row_cells; mov eax,{TXT_CH_TITLE}; call tune_title; call ch_news; mov eax,{PAGE_WK}; call tab_place; call hot_hint", f"call wk_next; mov {SEL},eax; add esp,{FRAME}; popad; ret 4")
    assert TXT_WK_LAST == TXT_WK_THIS + 1

    # eax = "Weiter", or "Zurück" in the last week. Clobbers nothing else.
    near(a, f"wk_next:; mov eax,{CHL_ITEM_NEXT}; cmp {last},0; je wk_next_out; mov eax,{CHL_ITEM_BACK}", "wk_next_out:; ret")
    # What list_input asks for: the days to come are no places. From top to bottom: the tabs, the choice of the week, the rows, the buttons (the driver is a label).
    near(a, f"wk_cur:; wk_row:; push ecx; push edx; mov eax,[ebp+{m('km_wkday')}]; call wk_monday; mov eax,edx; pop edx; pop ecx; ret",
         f"wk_total:; mov eax,{WK_DAYS}; cmp {last},0; jne wk_total_out; push ecx; push edx; mov eax,{today}; call wk_monday; lea eax,[edx+1]; pop edx; pop ecx", "wk_total_out:; ret",
         f"wk_first:; wk_under:; wk_head:; mov eax,{LV_ITEM_LIST}; ret", f"wk_over:; wk_lift:; mov eax,{CHL_ITEM_TAB0 + CH_TAB_DAILY}; ret", "wk_above:; jmp wk_row")


def emit_week_input(a):
    m = lambda name, off=0: at(a, name, off)
    list_input(a, "wk", PAGE_WK, CH_TAB_DAILY)
    near(a, f"wk_update_save:; call sel_keep; call ch_save; call play_toggle; mov eax,{CHL_ITEM_DELETE}; jmp wk_update_show",
         # the choice of the week: two, so both arrows take the other one (menu rule 16)
         f"wk_update_list:; call play_toggle; mov eax,[ebp+{m('km_wklast')}]; xor eax,1; call wk_show; mov eax,{LV_ITEM_LIST}; jmp wk_update_show",
         "wk_update_enter:; call wk_next; jmp wk_update_to",
         # the race: when the week ended while the page was open (or the clock was set), the tab opens anew
         f"wk_update_go:; cmp [ebp+{m('km_wklast')}],0; jne wk_update_out; call ch_today; mov ecx,eax; mov eax,[ebp+{m('km_wkday')}]; call wk_open; jae wk_tab; mov eax,{PAGE_WK}; call ch_start; jmp wk_update_out")

    # The tab "Täglich" chosen (from ch_tab_go, with the registers of a page's input pushed).
    ins(a, f"wk_tab:; mov eax,{TOUR_CH_DAILY}; call tour_seen; call wk_enter")
    open_page(a, PAGE_WK)
    select_item(a, CHL_ITEM_TAB0 + CH_TAB_DAILY)
    ins(a, "call ch_keep; jmp. tune_out")
