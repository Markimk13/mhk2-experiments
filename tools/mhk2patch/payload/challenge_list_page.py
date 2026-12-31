"""The page of the saved challenges: its rows and its input, the seed typed on the name page,
the result list of a challenge.
"""
from ..asm import _imm, _le
from ..consts import *
from .challenge_levels import near
from .challenge_list_keys import list_input
from .challenge_rows import FRAME, REC, R_LABEL, R_NUM, R_PRESET, R_STARS, R_TAG, R_TIME, R_TRACK, add_text
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_list_page(a):
    """The list page of the saved challenges (chl_build) and what it uses: an entry is drawn
    (chl_load), "Speichern" / "Gespeichert" (ch_save_text), a label from the text file (tune_label)."""
    # Draws the saved challenge CHL_SEL of the list page (the oldest first): its day, its seed, its version, its preset (sv_best), CH_SAVED and
    # CH_BEST. ebx = GameParameters, ebp = tune_T. Keeps all registers.
    ins(a, f"chl_load:; pushad; call lv_off; call ch_arm; call sv_read; call sv_levels; mov eax,[ebp+{at(a, CHL_SEL)}]; call sv_head; test eax,eax; je. chl_load_done; mov esi,eax",
        f"movzx eax,byte [esi+0x1D]; mov [ebp+{at(a, CH_VER)}],eax; mov eax,[ebp+{at(a, CHL_SEL)}]; call sv_best; mov [ebp+{at(a, CH_PRESET)}],eax; mov eax,[esi]; mov [ebp+{at(a, CH_DAY)}],eax; mov eax,[esi+4]; call ch_draw; call chl_find; mov [ebp+{at(a, 'km_mix')}],0; call sv_mixes", "chl_load_done:; popad; ret")

    # Item ecx of the page (esi = menu) says "Speichern" or, once the challenge is saved (sv_saved),
    # "Gespeichert", a label then. ebp = tune_T. Keeps all registers.
    ins(a, f"ch_save_text:; pushad; mov edi,ecx; imul ecx,ecx,{MENU_ITEM_SIZE}; add ecx,[esi+0x134]; mov [ecx],1; call sv_saved; mov eax,{TXT_CH_SAVE}; js ch_save_text_open; mov [ecx],0; mov eax,{TXT_CH_SAVED}; jmp ch_save_text_set", f"ch_save_text_open:; call sv_open; jae ch_save_text_set; mov [ecx],0; mov eax,{TXT_LV_NOSAVE}")
    a.label("ch_save_text_set")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B C7", "mov         eax,edi")
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A label with a text from the text file. eax = text id, edx = y, esi = menu.
    a.label("tune_label")
    a.raw("52", "push        edx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text(a, "50", "push        eax")
    a.raw("FF 74 24 1C", "push        dword ptr [esp+1Ch]")          # y
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("C3", "ret")

    # The list page (ecx = menu): CHL_ROWS rows from CHL_TOP (challenge_rows: buttons, empty labels behind the last entry), "Seed eingeben",
    # "Löschen", "Weiter", "Zurück", the tab row, the row of the driver, the pager, the preset, then the lines of the challenge drawn (the selected
    # one), the other columns of the rows and the title. The frame of challenge_rows, from 40h on: the place, the number of places, the seed, the
    # day and the preset drawn before; +60h a preset's name, from ENTRY on the day, the seed and the preset of the row. For its best time and its colour each one is drawn (ch_draw, chl_find),
    # and the challenge drawn before is drawn again after the rows.
    m = lambda name, off=0: at(a, name, off)
    PLACE, COUNT, SEED, DAY, PRE, WHAT = 0x40, 0x44, 0x48, 0x4C, 0x50, 0x60
    ENTRY = FRAME
    e = lambda field: ENTRY + 4 * ("day", "seed", "preset").index(field)
    best = f"[ebp+{m(CH_BEST)}]"
    day, preset = f"[ebp+{m(CH_DAY)}]", f"[ebp+{m(CH_PRESET)}]"
    ins(a, "chl_build:; pushad; mov esi,ecx; call tune_base")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, "lea ecx,[esi+0x130]")
    a.call(ITEMS_CLEAR)
    near(a, f"sub esp,{FRAME + CHL_ENTRY}; call sv_read; call sv_levels; mov eax,[ebp+{m('km_svp')}]; mov [esp+{COUNT}],eax; mov [ebp+{m(CHL_COUNT)}],eax",
         f"mov eax,[ebp+{m(CH_SEED0)}]; mov [esp+{SEED}],eax; mov eax,{day}; mov [esp+{DAY}],eax; mov eax,{preset}; mov [esp+{PRE}],eax; cmp [ebp+{m(CH_ACTIVE)}],0; jne chl_build_sel; or eax,-1", f"chl_build_sel:; mov [ebp+{m('km_svsel')}],eax; xor edi,edi",
         f"chl_build_row:; call ch_row_at; mov [esp+{REC}],edx; mov [edx+{R_NUM}],0; mov ecx,[ebp+{m(CHL_TOP)}]; add ecx,edi; mov [esp+{PLACE}],ecx; cmp ecx,[esp+{COUNT}]; jae chl_build_next",
         f"lea eax,[ecx+1]; mov [edx+{R_NUM}],eax; mov byte [edx+{R_TIME}],0; mov byte [edx+{R_STARS}],0; mov [edx+{R_LABEL}],0; xor eax,eax; cmp ecx,[ebp+{m(CHL_SEL)}]; jne chl_build_tag; lea eax,[ebp+{m('lv_tag_on')}]", f"chl_build_tag:; mov [edx+{R_TAG}],eax",
         f"mov eax,ecx; call sv_head; mov ecx,[eax]; mov [esp+{e('day')}],ecx; mov ecx,[eax+4]; mov [esp+{e('seed')}],ecx; mov edx,[esp+{REC}]; mov ecx,[eax+{CHL_E_TRACK}]; mov [edx+{R_TRACK}],ecx; mov eax,[esp+{PLACE}]; call sv_shown; mov [esp+{e('preset')}],eax",
         # one with a preset that no challenge has (an older or damaged file) is drawn with 250 cc: its row says so, without its time
         f"call ch_known; jb chl_build_known; test eax,eax; jns chl_build_other; cmp [esp+{e('day')}],0; jne chl_build_known",
         f"chl_build_other:; mov [esp+{e('preset')}],{TUNE_PRESET_DEFAULT}; jmp chl_build_preset", f"chl_build_known:; cmp [ebp+{m(CH_ACTIVE)}],0; je chl_build_preset",
         f"mov eax,[esp+{e('day')}]; mov {day},eax; mov eax,[esp+{e('preset')}]; mov {preset},eax; mov eax,[esp+{e('seed')}]; call ch_draw; call chl_find; cmp {best},0; je chl_build_preset; lea eax,[ebp+{m(CH_BEST)}]; call ch_tags; mov ecx,eax; mov eax,{best}; call ch_row_time",
         # the preset's name; of a daily one with its day behind it, always with the year (2000 to 2099)
         f"chl_build_preset:; mov edx,[esp+{REC}]; add edx,{R_PRESET}; cmp [esp+{e('day')}],0; je chl_build_name; lea edx,[esp+{WHAT}]", f"chl_build_name:; mov eax,[esp+{e('preset')}]; test eax,eax; js chl_build_set; call ch_preset_name; jmp chl_build_day", "chl_build_set:; call ch_set_name",
         f"chl_build_day:; mov eax,[esp+{e('day')}]; test eax,eax; je chl_build_next; call ch_date; sub edx,2000; push edx; push ecx; push eax; lea edx,[esp+{WHAT + 12}]; push edx; push {TXT_CHL_DAY}; mov edx,[esp+{REC + 20}]; add edx,{R_PRESET}; push edx; call tune_printf; add esp,24",
         f"chl_build_next:; inc edi; cmp edi,{CHL_ROWS}; jb chl_build_row; cmp [esp+{COUNT}],0; je chl_build_names; cmp [ebp+{m(CH_ACTIVE)}],0; je chl_build_names",
         f"call chl_counts; mov eax,[esp+{DAY}]; mov {day},eax; mov eax,[esp+{PRE}]; mov {preset},eax; mov eax,[esp+{SEED}]; call ch_draw; call chl_find", f"chl_build_names:; mov eax,{TXT_CHL_ROW}; call ch_rows")
    for k, text_id in enumerate((TXT_CHL_SEED, TXT_CHL_DELETE, TXT_NEXT)):                  # items CHL_ROWS..
        ins(a, f"mov eax,{text_id}; mov edx,{CH_Y_BOTTOM}; call tune_button" if k else "call seed_button")
        if k:                                                              # no entry: "Löschen" and "Weiter" are grey
            ins(a, f"cmp [esp+{COUNT}],0; jne chl_build_use{k}; call grey_last; chl_build_use{k}:")
        ins(a, f"mov eax,{f32(CH_X_BOTTOM[k])}; call st_last_x")
    near(a, f"mov eax,{TXT_BACK}; mov edx,{CH_Y_BACK}; call tune_button; mov eax,{CH_TAB_LIST}; call ch_tabs; cmp [esp+{COUNT}],0; jne chl_build_have")
    add_text(a, TXT_CHL_EMPTY, [], CH_Y_ROW0)                                  # no entry at all
    ins(a, "call chl_none; mov [esi+0x148],eax")
    # CHL_ITEM_DRIVER, CHL_ITEM_PRESET (where Level has the choice of its list), LV_ITEM_PAGER
    near(a, "jmp chl_build_title", f"chl_build_have:; mov eax,1; mov edx,{CH_Y_DRIVER}; call ch_row_add; xor eax,eax; mov edx,{CH_Y_PRESET}; call ch_row_add",
         f"mov eax,[ebp+{m(CHL_TOP)}]; mov ecx,[esp+{COUNT}]; call ch_pager; cmp [ebp+{m(CH_ACTIVE)}],0; je chl_build_cells; mov eax,[ebp+{m('km_svcnt', 12)}]; mov ecx,[ebp+{m('km_svcnt', 8)}]; mov edx,[ebp+{m('km_svcnt', 4)}]; call ch_counts; call ch_lines", "chl_build_cells:; call ch_row_cells")
    select_item(a, CHL_ITEM_NEXT)                        # as on the other pages; whoever opens it may choose another item
    ins(a, f"chl_build_title:; mov eax,{TXT_CH_TITLE}; call tune_title; call ch_news; mov eax,{PAGE_CHL}; call tab_place; call hot_hint; add esp,{FRAME + CHL_ENTRY}; popad; ret 4")


def emit_list_input(a):
    """The list page's input: list_input with its own ways, "Löschen", "Weiter", "Seed eingeben"."""
    m = lambda name, off=0: at(a, name, off)
    count = f"[ebp+{m(CHL_COUNT)}]"
    # What list_input asks for: the list, the oldest first. No entry (chl_none): "Seed eingeben", all that works then, or "Zurück" while that is locked. Clobbers ecx.
    near(a, f"chl_cur:; mov eax,[ebp+{m(CHL_SEL)}]; ret", f"chl_total:; mov eax,{count}; ret",
         f"chl_goto:; pushad; mov [ebp+{m(CHL_SEL)}],eax; and eax,{-CHL_ROWS}; mov [ebp+{m(CHL_TOP)}],eax; call chl_load; popad; ret",
         f"chl_none:; mov eax,{CHL_ITEM_SEED}; push {TOUR_CH_SEED}; call tour_open; jae chl_none_out; mov eax,{CHL_ITEM_BACK}", "chl_none_out:; ret",
         f"chl_row:; call chl_none; cmp {count},0; je chl_row_out; mov eax,[ebp+{m(CHL_SEL)}]; sub eax,[ebp+{m(CHL_TOP)}]", "chl_row_out:; ret",
         f"chl_next:; mov eax,{CHL_ITEM_NEXT}; ret", f"chl_above:; cmp {count},0; jne chl_row", f"chl_tab:; mov eax,{CHL_ITEM_TAB0 + CH_TAB_LIST}; ret", f"chl_over:; mov eax,{CHL_ITEM_PRESET}; ret",
         # below the tabs the preset, then the driver, then the rows; for a daily one, whose day fixes both, only the row and the tab
         f"chl_driver:; cmp {count},0; je chl_driver_none; mov ecx,[esi+0x134]; cmp [ecx+{CHL_ITEM_DRIVER * MENU_ITEM_SIZE}],3; mov eax,{CHL_ITEM_DRIVER}; ret", "chl_driver_none:; or eax,1; ret",
         "chl_first:; call chl_driver; jne chl_row; jmp chl_over", "chl_under:; jmp chl_row", "chl_lift:; chl_head:; call chl_driver; jne chl_tab; ret")
    # The newest place: eax (0 without one). Clobbers ecx, edx.
    near(a, f"chl_newest:; call sv_read; mov eax,[ebp+{m('km_svp')}]; test eax,eax; je chl_newest_out; dec eax", "chl_newest_out:; ret")
    list_input(a, "chl", PAGE_CHL, CH_TAB_LIST)
    ins(a, "jmp. chl_update_delete", "chl_update_enter:; call chl_next; jmp. chl_update_to")          # Enter on a row: "Weiter"
    a.label("chl_update_go")
    disp = tdisp(a, CHL_COUNT)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "tune_out")
    t_active(a)
    a.jcc_near("je", "tune_out")
    ins(a, f"mov eax,{PAGE_CHL}; call ch_start; jmp. tune_out")
    a.label("chl_update_delete")                         # "Löschen": the question first (conf_update)
    disp = tdisp(a, CHL_COUNT)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "tune_out")
    t_store(a, CONF_KIND, CONF_CHL)
    open_page(a, PAGE_CONF)
    a.jmp("tune_out")
    # from conf_update: the place CHL_SEL goes, the next one takes its place and its number
    near(a, f"chl_delete_yes:; cmp {count},0; je tune_out; mov ecx,[ebp+{m(CHL_SEL)}]; call chl_delete; call play_toggle; dec {count}; je chl_delete_show; mov eax,[ebp+{m(CHL_SEL)}]; cmp eax,{count}; jb chl_delete_goto; dec eax",
         "chl_delete_goto:; call chl_goto", "chl_delete_show:; call chl_row; jmp chl_update_show")
    a.label("chl_update_seed")                           # the game's name page takes the seed (ch_update comes here too)
    ins(a, f"mov eax,{TOUR_CH_SEED}; call tour_seen; mov eax,[esi+0x140]; mov [ebp+{at(a, 'km_chseed')}],eax")
    open_page(a, PAGE_NAME)
    a.raw("C7 83 %s %s" % (_le(OWN_FLAG), _le(OWN_FLAG_SEED)),
          "mov         dword ptr [ebx+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_SEED)))
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    t_lea(a, "edx", "ch_no_file")                            # an empty field
    a.call("str_setc")
    a.raw("C7 86 74 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000174h],0")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    for text_id, item in ((TXT_CHL_SEED_TITLE, 3), (TXT_CHL_SEED_PROMPT, 2)):   # the title, the prompt
        a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.call("tune_printf")
        a.raw("83 C4 08", "add         esp,8")
        a.raw("B8 %s" % _le(item), "mov         eax,%s" % _imm(item))
        a.raw("8B D4", "mov         edx,esp")
        a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")


def emit_seed_page(a):
    """The name page while it takes a seed (seed_update), and the result list of a challenge
    (chres_update)."""
    # The name page while it takes a seed (from result_update; ebx = GameParameters, esi = menu):
    # "Weiter" draws the random challenge of the typed seed and shows it on the challenge page;
    # "menu back" (or an empty field) returns to the tab it came from, on "Seed eingeben"; after a text that is no seed
    # (ch_parse) the prompt says so in orange (TXT_CHL_SEED_BAD) and the text stays to be corrected. Typing is left to
    # the game, which takes only digits and spaces here (name_char). Space is "menu select" too, which leads from the field to
    # "Weiter": when the text grew with it, the field stays selected, so "341 720" can be typed as the pages show it.
    a.label("seed_update")
    on_key(a, STR_MENU_BACK, "je", "seed_update_back")
    on_key(a, STR_MENU_SELECT, "jne", "rename_game")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # "Weiter"
    a.jcc_near("jne", "seed_update_field")
    a.raw("83 BE 90 01 00 00 00", "cmp         dword ptr [esi+00000190h],0")   # nothing typed
    a.jcc_near("je", "seed_update_back")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.call("ch_parse")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "seed_update_bad")
    ins(a, f"cmp [ebp+{at(a, 'km_chseed')}],{PAGE_TP}; je. tp_seed")
    t_mem(a, "89", 2, CH_VER, "mov         dword ptr %s,edx")
    a.raw("50", "push        eax")
    t_store(a, CH_DAY, 0)
    a.call("lv_off")
    a.call("ch_arm")
    a.raw("58", "pop         eax")
    a.call("ch_pick_new")
    a.call("ch_draw")
    a.call("chl_find")
    open_page(a, PAGE_CH)
    a.jmp("tune_out")
    ins(a, "seed_update_field:; mov edi,[esi+0x190]; push [esp+0x14]; mov ecx,esi")          # the text's length; the frame time
    a.call(RESULT_UPDATE)
    ins(a, "cmp [esi+0x190],edi; jbe. tune_out; mov [esi+0x148],1; jmp. tune_out")
    a.label("seed_update_bad")                             # no seed: the prompt says so, the text stays
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("68 " + _le(TXT_CHL_SEED_BAD), "push        %s" % _imm(TXT_CHL_SEED_BAD))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B8 02 00 00 00", "mov         eax,2")                 # the prompt
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")
    a.label("seed_update_back")
    ins(a, f"push [ebp+{at(a, 'km_chseed')}]; mov ecx,esi")
    a.call(PAGE_SET)
    ins(a, f"mov eax,{CH_ITEM_SEED}; cmp [ebp+{at(a, 'km_chseed')}],{PAGE_CH}; je seed_update_from; mov eax,{CHL_ITEM_SEED}",
        "seed_update_from:; mov [esi+0x148],eax")
    a.jmp("tune_out")

    # The result list of a challenge (page 0Fh, from result_update): "menu select" on item 1
    # (the game's "Phantom Kart übertragen", which says "Speichern" in a challenge) saves it.
    a.label("chres_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_active(a)
    a.jcc_short("je", "chres_update_game")
    # two players without time for another try: "Rennen wiederholen" is grey, the way out is selected (the page selects item 0)
    ins(a, "mov eax,[esi+0x148]; mov ecx,[esi+0x134]; or eax,[ecx]; jne chres_update_one")
    select_item(a, RESULT_ITEM_MENU)
    a.label("chres_update_one")
    a.raw("83 BE 48 01 00 00 01", "cmp         dword ptr [esi+00000148h],1")
    a.jcc_short("jne", "chres_update_game")
    on_key(a, STR_MENU_SELECT, "jne", "chres_update_game", near=False)
    a.call("chres_save")
    a.jmp("tune_out")
    a.label("chres_save")
    t_mov(a, "ebx", GP_POINTER)
    a.call("ch_save")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.call("ch_save_text")
    a.call("play_toggle")
    a.jmp("sel_keep")
    # In place of what the game did on item 1, the upload window (UPLOAD_SITE; ebp = menu): the game's page moves the selection to the mouse before it
    # looks at the click, so a click in the frame in which the mouse comes onto the button gets here and not above. It saves a challenge too.
    a.label("chres_click")
    ins(a, "pushad; mov esi,ebp")
    a.call("tune_base")
    t_active(a)
    ins(a, "je. chres_click_out; call chres_save", "chres_click_out:; popad")
    a.jmp(UPLOAD_BACK)
    a.label("chres_update_game")
    # with a next one (km_chnextk) the game leaves the race from item 2: to start that one. Item 3 leaves it too, to the challenges.
    # The game's page moves the selection to what a click hits, so the item counts behind it.
    ins(a, f"cmp [ebp+{at(a, 'km_chnextk')}],0; je. chres_update_all")
    t_active(a)
    ins(a, "je. chres_update_all; xor ebx,ebx")
    t_lea(a, "eax", STR_MENU_SELECT)
    ins(a, "call tune_pressed; jne chres_update_page; inc ebx", "chres_update_page:; push [esp+0x14]; mov ecx,esi")
    a.call(RESULT_UPDATE)
    ins(a, f"test ebx,ebx; je chres_update_out; mov ecx,[esi+0x148]; cmp ecx,{RESULT_ITEM_NEXT}; jne chres_update_way; call ch_after_press; jmp chres_update_leave",
        f"chres_update_way:; cmp ecx,{RESULT_ITEM_OUT}; jne chres_update_out", "chres_update_leave:; mov eax,1", "chres_update_out:; pop ebp; pop edi; pop esi; pop ebx; ret 4")
    a.label("chres_update_all")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(RESULT_UPDATE)
