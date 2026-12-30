"""The texts of the tabs of "Erweitert" (user 2026-12-22: without the values and the name, which the rows show):
what the tab sets, with a preset what this one does: the list's own text of a built-in one, else the
values that differ from the game's (of changed ones: from the preset they started from), the strongest deviation
first and grouped by character or item (user 2026-12-22), as many as fit ("+ 5 weitere").
"""
from ..asm import _imm, _le
from ..consts import *
from .advanced import cmp_mem
from .common import *
from .ops import at, ins

# The frame of erw_row_*: what the tab sets, the description, the same in grey; where the text goes
ROW_L, ROW_R = OPP_TEXT_BUF, OPP_TEXT_BUF + 0x340
ROW_DST = ROW_R + TAB_TEXT_BUF
ROW_FRAME = ROW_DST + 4
CELLS = ITEM_CELL_VALUES
ROW = 4 * CHG_PROPS                 # the bytes of a subject in km_chgm
SIZE_WORD = 2 * (ROW_CHAR_SIZE - ROW_CHAR_TEMPO)
DU, ALL = CHARS, CHG_SUBJECTS - 1


def emit_change_tools(a):
    """The deviation (chg_ratio, chg_cell), the table of the changed values (chg_start, chg_set), what all share
    (chg_all). ebx = GameParameters, ebp = tune_T in all of them."""
    km = lambda name, off=0: at(a, name, off)
    m = km("km_chgm")
    # eax = a value, ecx = its base -> eax = model.chg_ratio. chg_cell: of column edx of the items (model.chg_item_ratio).
    # Keep the other registers.
    ins(a, f"chg_cell:; cmp edx,{ITEM_COL_LIFE}; jne chg_ratio; cmp eax,ecx; je chg_ratio; test eax,eax; je chg_cell_never",
        f"test ecx,ecx; jne chg_ratio", f"chg_cell_never:; mov eax,{CHG_NEVER}; ret",
        "chg_ratio:; push edx; push ecx; cmp eax,ecx; je chg_ratio_same; jg chg_ratio_go; push eax; mov eax,ecx; pop ecx",
        "chg_ratio_go:; test ecx,ecx; jle chg_ratio_far; imul eax,eax,100; cdq; idiv ecx; cmp eax,101; jge chg_ratio_max; mov eax,101",
        f"chg_ratio_max:; cmp eax,{CHG_FAR}; jle chg_ratio_out", f"chg_ratio_far:; mov eax,{CHG_FAR}; jmp chg_ratio_out",
        "chg_ratio_same:; xor eax,eax", "chg_ratio_out:; pop ecx; pop edx; ret")

    # A new list of kind eax: nothing changed, everybody takes part. Keeps every register.
    n = (KM_SIZE["km_chgm"] + KM_SIZE["km_chgon"] + KM_SIZE["km_chgwas"]) // 4
    ins(a, f"chg_start:; pushad; mov [ebp+{km('km_chgkind')}],eax; xor eax,eax; lea edi,[ebp+{m}]; mov ecx,{n}; rep stosd",
        f"mov [ebp+{km('km_chgout')}],eax; mov [ebp+{km('km_chgnur')}],eax; mov [ebp+{km('km_chgalive')}],eax; popad; ret")

    # Subject esi, property edx: the score eax (0: not changed) and the value ecx. Keeps every register.
    ins(a, f"chg_set:; test eax,eax; je chg_set_out; push edi; imul edi,esi,{ROW}; lea edi,[edi+edx*4]",
        f"mov word [ebp+edi+{m}],eax; mov word [ebp+edi+{km('km_chgm', 2)}],ecx; pop edi", "chg_set_out:; ret")

    # What all who take part and have property edx share: the row "Alle" (model.chg_all). First, for subject esi: eax =
    # what must be the same, or KEY_NONE (it has no such property), KEY_BAD (not changed, or no whole % of its
    # own value). Keeps the other registers.
    none, bad = 0x20000, 0x30000
    ins(a, f"chg_key:; push ecx; push edi; cmp [ebp+{km('km_chgkind')}],{CHG_ITEMS}; jne chg_key_val; cmp edx,{CHG_NUM}; je chg_key_val; lea edi,[esi+edx*8]",
        f"movzx edi,byte [ebp+edi+{at(a, 'chg_cells')}]; cmp edi,{len(ITEM_CELLS)}; jae chg_key_none",
        f"chg_key_val:; imul eax,esi,{ROW}; lea eax,[eax+edx*4]; cmp word [ebp+eax+{m}],0; je chg_key_bad",
        f"movsx eax,word [ebp+eax+{km('km_chgm', 2)}]; cmp [ebp+{km('km_chgkind')}],{CHG_ITEMS}; jne chg_key_out",
        f"cmp edx,{ITEM_COL_SPECIAL}; je chg_key_out; cmp edx,{ITEM_COL_LIFE}; je chg_key_out; cmp edx,{CHG_NUM}; je chg_key_out",
        f"push esi; push edx; mov esi,edi; lea edx,[ebx+edi*4+{CELLS}]; call item_pct_of; push eax; call item_from_pct",
        f"cmp eax,[ebx+edi*4+{CELLS}]; pop eax; pop edx; pop esi; jne chg_key_bad",
        f"cmp edx,{ITEM_COL_DUR}; jne chg_key_out; not eax; jmp chg_key_out",
        f"chg_key_none:; mov eax,{none}; jmp chg_key_out", f"chg_key_bad:; mov eax,{bad}", "chg_key_out:; pop edi; pop ecx; ret")
    # (edi = the number that has it, ecx = the highest score, km_chgkey)
    ins(a, "chg_all:; pushad; xor edx,edx; cmp [ebp+%s],%d; jne chg_all_prop; inc edx" % (km("km_chgkind"), CHG_ITEMS),
        "chg_all_prop:; xor esi,esi; xor ecx,ecx; xor edi,edi",
        f"chg_all_sub:; cmp byte [ebp+esi+{km('km_chgon')}],0; je chg_all_skip; call chg_key",
        f"cmp eax,{none}; je chg_all_skip; cmp eax,{bad}; je chg_all_no; test edi,edi; jne chg_all_cmp; mov [ebp+{km('km_chgkey')}],eax",
        f"chg_all_cmp:; cmp eax,[ebp+{km('km_chgkey')}]; jne chg_all_no; inc edi",
        f"imul eax,esi,{ROW}; lea eax,[eax+edx*4]; movsx eax,word [ebp+eax+{m}]; cmp eax,ecx; jle chg_all_skip; mov ecx,eax",
        f"chg_all_skip:; inc esi; cmp esi,{ALL}; jb chg_all_sub",
        f"test edi,edi; je chg_all_no; cmp edi,1; jne chg_all_yes; cmp [ebp+{km('km_chgalive')}],1; jne chg_all_no",
        f"chg_all_yes:; mov eax,ecx; mov ecx,[ebp+{km('km_chgkey')}]; call chg_set; xor esi,esi",
        f"chg_all_zero:; cmp byte [ebp+esi+{km('km_chgon')}],0; je chg_all_keep; imul eax,esi,{ROW}; lea eax,[eax+edx*4]; and [ebp+eax+{m}],0",
        f"chg_all_keep:; inc esi; cmp esi,{ALL}; jb chg_all_zero",
        f"chg_all_no:; inc edx; mov eax,{len(CHARS_COLS) - 1}; cmp [ebp+{km('km_chgkind')}],{CHG_ITEMS}; jne chg_all_n; mov eax,{CHG_NUM + 1}",
        "chg_all_n:; cmp edx,eax; jb. chg_all_prop; popad; ret")


def base_entry(a, p, preset, std):
    """eax = the entry that the values of a list are compared with: the one "Geändert" started from, else "Standard"."""
    ins(a, f"mov eax,[ebx+{preset}]; test eax,eax; jne chg_{p}_std; call {p}_base; cmp eax,{LIST_OWN0}; jb chg_{p}_entry",
        f"chg_{p}_std:; mov eax,{std}", f"chg_{p}_entry:")


def emit_change_lists(a):
    """The changed values as a list: chg_tune, chg_chars (model.changes_tune, changes_chars), ended by chg_emit."""
    # From edi on, ebx = GameParameters, ebp = tune_T. Clobber eax, ecx, edx; edi = their end.
    km = lambda name, off=0: at(a, name, off)
    ins(a, f"chg_tune:; push esi; push edi; mov eax,{CHG_TUNE}; call chg_start; call tune_match; xor edi,edi; test eax,eax; jns chg_tune_base",
        f"mov eax,[ebx+{TUNE_LAST}]; cmp eax,{len(TUNE_PRESETS)}; jae chg_tune_base; call tune_preset_ptr",
        "chg_tune_base:; xor esi,esi; xor edx,edx",
        f"chg_tune_next:; mov eax,[ebx+edx*4+{TUNE_VALUES}]; push eax; mov ecx,100; test edi,edi; je chg_tune_own",
        "movzx ecx,word [edi+edx*2]; jmp chg_tune_ratio",
        f"chg_tune_own:; test edx,edx; jne chg_tune_ratio; mov eax,{CHG_FIRST}; jmp chg_tune_set",
        "chg_tune_ratio:; call chg_ratio", f"chg_tune_set:; pop ecx; call chg_set; inc edx; cmp edx,{PRESET_VALUES}; jb chg_tune_next",
        "pop edi; pop esi; jmp. chg_emit")

    ins(a, f"chg_chars:; push esi; push edi; mov eax,{CHG_CHARS}; call chg_start")
    base_entry(a, "figl", CHARS_PRESET_VALUE, CHARS_STD)
    on, on_word = CHAR_ON_VALUES, 2 * (ROW_CHAR_ON - ROW_CHAR_TEMPO)
    ins(a, "call figl_ptr; xor esi,esi",
        f"chg_chars_on:; cmp [ebx+esi*4+{on}],0; je chg_chars_was; inc byte [ebp+esi+{km('km_chgon')}]; inc [ebp+{km('km_chgalive')}]",
        f"chg_chars_was:; cmp word [edi+esi*2+{on_word}],0; je chg_chars_on_next; inc byte [ebp+esi+{km('km_chgwas')}]",
        f"chg_chars_on_next:; inc esi; cmp esi,{CHARS}; jb chg_chars_on", "xor esi,esi",
        f"chg_chars_next:; cmp esi,{DU}; je chg_chars_size; cmp byte [ebp+esi+{km('km_chgon')}],0; je. chg_chars_skip",
        # "Tempo": the distance ("Standard" as 100 %); "Verbessert"
        f"mov ecx,[ebx+esi*4+{CHAR_TEMPO_VALUES}]; movsx eax,word [edi+esi*2]; cmp eax,ecx; je chg_chars_smart",
        "push ecx; call chg_tempo; push eax; mov eax,ecx; call chg_tempo; pop ecx; sub eax,ecx; jns chg_chars_tempo; neg eax",
        "chg_chars_tempo:; add eax,100; cmp eax,101; jge chg_chars_tempo_set; mov eax,101",
        "chg_chars_tempo_set:; pop ecx; xor edx,edx; call chg_set",
        f"chg_chars_smart:; mov ecx,[ebx+esi*4+{CHAR_SMART_VALUES}]; movsx eax,word [edi+esi*2+{2 * CHARS}]; cmp eax,ecx; je chg_chars_size",
        f"mov eax,{CHG_SMART}; mov edx,1; call chg_set",
        # "Größe"; "Stärke", "wie Größe" as the size
        f"chg_chars_size:; movzx eax,byte [ebx+esi*4+{CHAR_SIZE_VALUES}]; call size_pct; mov ecx,eax",
        f"movzx eax,byte [edi+esi*2+{SIZE_WORD}]; call size_pct; call chg_ratio",
        "mov edx,2; call chg_set",
        f"mov eax,[ebx+esi*4+{CHAR_SIZE_VALUES}]; call str_pct; mov ecx,eax; movzx eax,word [edi+esi*2+{SIZE_WORD}]; call str_pct",
        f"cmp eax,ecx; je chg_chars_skip; push ecx; push eax",
        f"movzx eax,byte [ebx+esi*4+{CHAR_SIZE_VALUES}]; call size_pct; mov edx,eax; pop eax; test eax,eax; jne chg_chars_str0; mov eax,edx",
        "chg_chars_str0:; test ecx,ecx; jne chg_chars_str1; mov ecx,edx",
        "chg_chars_str1:; call chg_ratio; cmp eax,101; jge chg_chars_str_set; mov eax,101",
        "chg_chars_str_set:; pop ecx; mov edx,3; call chg_set",
        f"chg_chars_skip:; inc esi; cmp esi,{DU}; jbe. chg_chars_next", "call chg_all; pop edi; pop esi; jmp. chg_emit",
        f"chg_tempo:; cmp eax,{OPP_STANDARD}; jne chg_tempo_out; mov eax,100", "chg_tempo_out:; ret")


def emit_change_items(a):
    """The changed settings of the items as a list (chg_items, model.changes_items)."""
    km = lambda name, off=0: at(a, name, off)
    cell_of = f"[ebp+eax+{at(a, 'chg_cells')}]"
    ins(a, f"chg_items:; push esi; push edi; mov eax,{CHG_ITEMS}; call chg_start")
    base_entry(a, "itml", ITEM_PRESET_VALUE, ITEMS_STD)
    ins(a, f"call vars_ptr; mov [ebp+{km('km_chgbvar')}],edi; call itml_ptr; xor esi,esi; xor ecx,ecx; xor edx,edx",
        # the sums of the shares: ecx now, edx in the base; who comes
        f"chg_items_sum:; add ecx,[ebx+esi*4+{CELLS}]; movzx eax,word [edi+esi*2]; add edx,eax; inc esi; cmp esi,{ITEMS_N}; jb chg_items_sum",
        "xor esi,esi", f"chg_items_on:; test ecx,ecx; je chg_items_on_yes; cmp [ebx+esi*4+{CELLS}],0; je chg_items_was",
        f"chg_items_on_yes:; inc byte [ebp+esi+{km('km_chgon')}]; inc [ebp+{km('km_chgalive')}]",
        "chg_items_was:; test edx,edx; je chg_items_was_yes; cmp word [edi+esi*2],0; je chg_items_on_next",
        f"chg_items_was_yes:; inc byte [ebp+esi+{km('km_chgwas')}]",
        f"chg_items_on_next:; inc esi; cmp esi,{ITEMS_N}; jb chg_items_on",
        # "Anteil"
        f"cmp [ebp+{km('km_chgalive')}],1; je. chg_items_each; test ecx,ecx; jne chg_items_shares; test edx,edx; je. chg_items_each",
        f"mov ecx,{CHG_PLACE}", f"chg_items_share_all:; mov esi,{ALL}; mov eax,101; xor edx,edx; call chg_set; jmp. chg_items_each",
        # (km_chgkey: the share of the first one; is there a changed one, are all the same?)
        "chg_items_shares:; push ecx; push edx; xor esi,esi; xor ecx,ecx; xor edx,edx",    # ecx: changed, edx: not all the same
        f"mov [ebp+{km('km_chgkey')}],ecx",
        f"chg_items_look:; cmp byte [ebp+esi+{km('km_chgon')}],0; je chg_items_look_next; push edx; mov eax,[ebx+esi*4+{CELLS}]",
        "movzx edx,word [edi+esi*2]; cmp eax,edx; pop edx; je chg_items_look_same; inc ecx",
        f"chg_items_look_same:; cmp [ebp+{km('km_chgkey')}],0; jne chg_items_look_cmp; mov [ebp+{km('km_chgkey')}],eax",
        f"chg_items_look_cmp:; cmp eax,[ebp+{km('km_chgkey')}]; je chg_items_look_next; inc edx",
        f"chg_items_look_next:; inc esi; cmp esi,{ITEMS_N}; jb chg_items_look",
        "mov eax,edx; pop edx; test ecx,ecx; pop ecx; je. chg_items_each; test eax,eax; jne chg_items_share; mov ecx,%d; jmp chg_items_share_all" % CHG_EQUAL,
        "chg_items_share:; xor esi,esi",
        f"chg_items_share_next:; cmp byte [ebp+esi+{km('km_chgon')}],0; je chg_items_share_skip; push edx; push ecx",
        f"mov eax,[ebx+esi*4+{CELLS}]; test edx,edx; je chg_items_share_fair; movzx ecx,word [edi+esi*2]; jmp chg_items_share_ratio",
        f"chg_items_share_fair:; imul eax,[ebp+{km('km_chgalive')}]",
        "chg_items_share_ratio:; call chg_ratio; pop ecx; push ecx; push eax",
        f"imul eax,[ebx+esi*4+{CELLS}],100; mov edx,ecx; shr edx,1; add eax,edx; xor edx,edx; div ecx; mov ecx,eax",      # share_pct
        "pop eax; xor edx,edx; call chg_set; pop ecx; pop edx",
        f"chg_items_share_skip:; inc esi; cmp esi,{ITEMS_N}; jb chg_items_share_next")
    # each item: its variants when it (or the base) has more than the two of var_default or a "Spezial" that comes has another number,
    # else "Anzahl", "Spezial" and the strengths
    ins(a, "chg_items_each:; xor esi,esi",
        f"chg_items_next:; cmp byte [ebp+esi+{km('km_chgon')}],0; je. chg_items_skip; mov eax,ebx; call vars_on; jne. chg_items_num",
        f"imul eax,esi,{VAR_ITEM}; movzx ecx,byte [ebx+eax+{var_block(0)}]; and ecx,{VAR_COUNT_MASK}; dec ecx; cmp ecx,{VAR_MAX}; jb chg_items_vars",
        f"cmp [ebx+esi*4+{CELLS + 4 * ITEMS_N}],0; mov ecx,[ebp+{km('km_chgbvar')}]; je chg_items_only; movzx edx,byte [ebx+eax+{var_block(0) + 3}]; test ecx,ecx; je chg_items_spec; xor dl,byte [ecx+eax+3]",
        f"chg_items_spec:; test edx,edx; jne chg_items_vars; chg_items_only:; test ecx,ecx; je chg_items_num; cmp byte [ecx+eax],0; je chg_items_num; chg_items_vars:",
        "call chg_vars; jmp. chg_items_skip",
        # "Anzahl" of "Normal" (only without variants in both, or while they are not open)
        f"chg_items_num:; imul eax,esi,{VAR_ITEM}; mov ecx,[ebp+{km('km_chgbvar')}]; xor edx,edx; test ecx,ecx; je chg_items_num_now; movzx edx,byte [ecx+eax]; and edx,{VAR_COUNT_MASK}; jne chg_items_cells; movzx edx,byte [ecx+eax+1]",
        f"chg_items_num_now:; movzx ecx,byte [ebx+eax+{var_block(0)}]; and ecx,{VAR_COUNT_MASK}; mov ecx,0; jne chg_items_num_one; movzx ecx,byte [ebx+eax+{var_block(0) + 1}]",
        f"chg_items_num_one:; mov eax,edx; and eax,{NUM_BITS}; call look_unpack; shr eax,8; inc eax; push eax; mov eax,ecx; and eax,{NUM_BITS}; call look_unpack; shr eax,8; inc eax; pop ecx",
        f"push eax; call chg_ratio; pop ecx; mov edx,{CHG_NUM}; call chg_set",
        f"chg_items_cells:; mov ecx,[ebx+esi*4+{CELLS + 4 * ITEMS_N}]; movzx eax,word [edi+esi*2+{2 * ITEMS_N}]; sub eax,ecx; jns chg_items_special; neg eax",
        f"chg_items_special:; imul eax,eax,3; mov edx,{ITEM_COL_SPECIAL}; call chg_set",
        f"chg_items_col:; inc edx; cmp edx,{len(ITEM_COLS)}; jae chg_items_skip; lea eax,[esi+edx*8]; movzx eax,byte {cell_of}",
        f"cmp eax,{len(ITEM_CELLS)}; jae chg_items_col; movzx ecx,word [edi+eax*2]; mov eax,[ebx+eax*4+{CELLS}]; push eax; call chg_cell",
        "pop ecx; call chg_set; jmp chg_items_col",
        f"chg_items_skip:; inc esi; cmp esi,{ITEMS_N}; jb. chg_items_next", "call chg_all; pop edi; pop esi; jmp. chg_emit")

    # Item esi has variants of its own (edi = the base's values): each that comes, with a strength that is not the game's.
    # Nothing when the base has the same. Keeps every register.
    ins(a, f"chg_vars:; pushad; mov ecx,[ebp+{km('km_chgbvar')}]; test ecx,ecx; je chg_vars_new",
        f"imul eax,esi,{VAR_ITEM}; push esi; push edi; lea edi,[ecx+eax]; lea esi,[ebx+eax+{var_block(0)}]; mov ecx,{VAR_ITEM}; cmp eax,eax",
        "repe cmpsb; pop edi; pop esi; jne chg_vars_new",
        f"mov edx,{ITEM_COL_SPECIAL}", f"chg_vars_cell:; inc edx; cmp edx,{len(ITEM_COLS)}; jae. chg_vars_out",
        f"lea eax,[esi+edx*8]; movzx eax,byte {cell_of}; cmp eax,{len(ITEM_CELLS)}; jae chg_vars_cell",
        f"movzx ecx,word [edi+eax*2]; cmp ecx,[ebx+eax*4+{CELLS}]; je chg_vars_cell",
        "chg_vars_new:; call chg_load; xor edx,edx; xor edi,edi",                          # edi: how many are listed
        "chg_vars_next:; push edx; mov eax,edx; call chg_variant; pop edx; test eax,eax; je chg_vars_skip",
        f"inc edi; lea ecx,[edx+esi*8]; add edx,{CHG_VAR0}; call chg_set; sub edx,{CHG_VAR0}",
        f"chg_vars_skip:; inc edx; cmp edx,[ebp+{km('km_chgv')}]; jb chg_vars_next; test edi,edi; jne chg_vars_out",
        f"lea ecx,[edx+esi*8]; not ecx; mov eax,101; mov edx,{CHG_VAR0}; call chg_set", "chg_vars_out:; popad; ret",
        # the variants of item esi into km_chgv. Keeps every register.
        f"chg_load:; push eax; push edi; mov eax,esi; lea edi,[ebp+{km('km_chgv')}]; call var_load; pop edi; pop eax; ret")
    assert CHG_VAR_VAL == 8

    # Variant eax of item esi in km_chgv: eax = the score with its part of the shares in % (0: nothing to say), ecx = the column of the
    # strength furthest from the game's (CHG_NUM: "Anzahl" is further from 1), edx = its value (model.chg_variant). Keeps the other registers.
    std = "0x%08X" % cell_std(a)
    ins(a, f"chg_variant:; push edi; push esi; push eax; push 0; push 0; push 0; imul edi,eax,{VAR_V}; lea edi,[ebp+edi+{km('km_chgv', 4)}]",
        f"movzx ecx,byte [edi+5]; test ecx,ecx; je chg_variant_one; inc ecx; mov [esp+8],ecx; mov [esp+4],{CHG_NUM}; mov eax,ecx; mov ecx,1; call chg_ratio; mov [esp],eax; chg_variant_one:",
        "shl esi,2; push 0",                      # [esp] the strength's number, +4 the score, +8 the column, +0Ch the value, +10h eax
        f"chg_variant_next:; movzx ecx,byte [ebp+esi+{at(a, 'var_cells')}]; cmp ecx,{len(ITEM_CELLS)}; jae chg_variant_done",
        f"movzx edx,byte [ebp+ecx*2+{at(a, 'itemd_cells')}]; movsx ecx,word [ebp+ecx*8+{std}]",
        "mov eax,[esp]; mov eax,[edi+eax*4+8]; push eax; call chg_cell; pop ecx",
        "cmp eax,[esp+4]; jle chg_variant_skip; mov [esp+4],eax; mov [esp+8],edx; mov [esp+12],ecx",
        f"chg_variant_skip:; inc esi; inc [esp]; cmp [esp],{VAR_STRENGTHS}; jb chg_variant_next",
        f"chg_variant_done:; mov eax,[esp+16]; lea edi,[ebp+{km('km_chgv')}]; call var_pct; pop ecx; pop ecx; imul eax,ecx; test eax,eax; je chg_variant_out; xor edx,edx; mov ecx,100; div ecx; test eax,eax; jne chg_variant_out; inc eax",
        "chg_variant_out:; pop ecx; pop edx; pop esi; pop esi; pop edi; test eax,eax; ret")


def emit_change_texts(a):
    """The pieces of a list: a changed value (chg_fact), a name (chg_name), a piece into the list (chg_put), all of them
    from the table (chg_emit, model.chg_list)."""
    km = lambda name, off=0: at(a, name, off)
    # Text eax with the arguments ecx, edx to esi, which moves to its end. Clobbers eax, ecx, edx.
    ins(a, "chg_str:; push edx; push ecx; push eax; push esi; call tune_printf; add esp,16",
        "chg_str_end:; cmp byte [esi],0; je chg_str_out; inc esi; jmp chg_str_end", "chg_str_out:; ret",
        # the name of subject eax to esi
        f"chg_name:; cmp eax,{ALL}; jne chg_name_one; mov eax,{TXT_CHG_ALL}; jmp. chg_str",
        f"chg_name_one:; cmp [ebp+{km('km_chgkind')}],{CHG_ITEMS}; jne chg_name_char; add eax,{TXT_ITEM_NAME0}; jmp. chg_str",
        f"chg_name_char:; cmp eax,{DU}; jne chg_name_seven; mov eax,{TXT_CHG_DU}; jmp. chg_str",
        f"chg_name_seven:; add eax,{TXT_CH_CHAR0}; jmp. chg_str")

    # Property eax with the value ecx to esi (model.chg_fact). Clobbers eax, ecx, edx.
    ins(a, f"chg_fact:; mov edx,[ebp+{km('km_chgkind')}]; cmp edx,{CHG_CHARS}; je chg_fact_char; ja chg_fact_item",
        f"test eax,eax; je chg_fact_gear; add eax,{TXT_CHG_TUNE0}; jmp. chg_str",
        f"chg_fact_gear:; mov eax,ecx; xor edx,edx; mov ecx,100; div ecx; mov ecx,eax; mov eax,{TXT_CHG_TUNE0}; jmp. chg_str",
        f"chg_fact_char:; test eax,eax; jne chg_fact_char1; cmp ecx,{OPP_STANDARD}; jne chg_fact_char_text; mov eax,{TXT_CHG_TEMPO_STD}; jmp. chg_str",
        f"chg_fact_char1:; test ecx,ecx; jne chg_fact_char_text; cmp eax,1; mov eax,{TXT_CHG_SMART_NO}; je. chg_str; mov eax,{TXT_CHG_STR_SIZE}; jmp. chg_str",
        f"chg_fact_char_text:; add eax,{TXT_CHG_CHAR0}; jmp. chg_str",
        f"chg_fact_item:; cmp eax,{CHG_VAR0}; jae chg_fact_var; test eax,eax; jne chg_fact_dur; test ecx,ecx; jns. chg_fact_item_text",
        f"cmp ecx,{CHG_EQUAL}; mov eax,{TXT_CHG_SHARE_EQUAL}; je. chg_str; mov eax,{TXT_CHG_SHARE_PLACE}; jmp. chg_str",
        f"chg_fact_dur:; cmp eax,{ITEM_COL_DUR}; jne chg_fact_life; test ecx,ecx; jns chg_fact_secs; not ecx; mov eax,{TXT_CHG_DUR_PCT}; jmp. chg_str",
        "chg_fact_secs:; sub esp,32; lea eax,[ecx+5]; xor edx,edx; mov ecx,10; div ecx; mov edx,esp; call items_secs; mov ecx,esp",
        f"mov eax,{TXT_CHG_ITEM0 + ITEM_COL_DUR}; call chg_str; add esp,32; ret",
        f"chg_fact_life:; cmp eax,{ITEM_COL_LIFE}; jne chg_fact_item_text; test ecx,ecx; jne chg_fact_item_text; mov eax,{TXT_CHG_LIFE_NEVER}; jmp. chg_str",
        f"chg_fact_item_text:; add eax,{TXT_CHG_ITEM0}; jmp. chg_str",
        # a variant: "70 % Größe 50 %"
        f"chg_fact_var:; test ecx,ecx; jns chg_fact_var_one; not ecx; and ecx,7; mov eax,{TXT_CHG_VARS}; jmp. chg_str",
        "chg_fact_var_one:; push edi; push esi; mov edi,ecx; and edi,7; mov esi,ecx; shr esi,3; call chg_load; mov eax,edi; call chg_variant",
        f"mov eax,edi; lea edi,[ebp+{km('km_chgv')}]; call var_pct; mov edi,eax; mov eax,ecx; mov ecx,edx; cmp edi,100; jne chg_fact_var_chance",
        "pop esi; call chg_fact; pop edi; ret",                                            # always the same one: no chance
        "chg_fact_var_chance:; sub esp,64; mov esi,esp; call chg_fact; mov edx,esp",
        f"mov ecx,edi; mov esi,[esp+64]; mov eax,{TXT_CHG_VARIANT}; call chg_str",
        "add esp,68; pop edi; ret")

    # The piece at eax to edi, the end of the list, which moves on; when it does not fit any more (km_chgroom), it and all
    # behind it ("Items": in its line) only count (km_chgn). Keeps the other registers but eax.
    ins(a, f"chg_put:; push ecx; push edx; inc [ebp+{km('km_chgout')}]; xor ecx,ecx",
        "chg_put_len:; cmp byte [eax+ecx],0; je chg_put_room; inc ecx; jmp chg_put_len",
        f"chg_put_room:; cmp ecx,[ebp+{km('km_chgroom')}]; jg chg_put_more; sub [ebp+{km('km_chgroom')}],ecx",
        "chg_put_copy:; mov dl,byte [eax]; mov byte [edi],dl; test dl,dl; je chg_put_out; inc eax; inc edi; jmp chg_put_copy",
        f"chg_put_more:; inc [ebp+{km('km_chgn')}]; mov [ebp+{km('km_chgroom')}],-1", "chg_put_out:; pop edx; pop ecx; ret")


def emit_change_emit(a):
    """The table as a list (chg_emit, model.chg_list, chg_only)."""
    km = lambda name, off=0: at(a, name, off)
    m = km("km_chgm")
    names, subj = 0x100, 0x200                   # the frame: the piece, the names of who takes part, the subject
    comma, colon, semi = 0x202C, 0x203A, 0x203B
    ins(a, f"chg_emit:; push esi; sub esp,{subj + 4}; cmp [ebp+{km('km_chgkind')}],{CHG_TUNE}; je. chg_emit_next; xor ecx,ecx",
        f"chg_emit_cmp:; mov al,byte [ebp+ecx+{km('km_chgon')}]; cmp al,byte [ebp+ecx+{km('km_chgwas')}]; jne chg_emit_only",
        f"inc ecx; cmp ecx,{ALL}; jb chg_emit_cmp; jmp. chg_emit_next",
        # who takes part: "Alle Fahrer", "Nur ...", "Ohne ..." (edx = km_chgnur = 1: the names of those who do)
        f"chg_emit_only:; mov ecx,[ebp+{km('km_chgkind')}]; add ecx,{CHARS - CHG_CHARS}; mov eax,[ebp+{km('km_chgalive')}]; xor edx,edx; inc edx",
        f"cmp eax,ecx; jne chg_emit_part; mov [ebp+{km('km_chgnur')}],edx; mov esi,esp; lea eax,[ecx+{TXT_CHG_EVERY0 - CHARS}]; call chg_str; jmp. chg_emit_only_put",
        f"chg_emit_part:; add eax,eax; cmp eax,ecx; jle chg_emit_few; dec edx", f"chg_emit_few:; mov [ebp+{km('km_chgnur')}],edx; lea esi,[esp+{names}]",
        f"cmp [ebp+{km('km_chgkind')}],{CHG_ITEMS}; jne chg_emit_names; cmp [ebp+{km('km_chgon')}],0; jne chg_emit_names",
        f"cmp [ebp+{km('km_chgon', 4)}],{sum(1 << 8 * (i - 4) for i in ITEM_TRAPS)}; jne chg_emit_names; mov eax,{TXT_CHG_TRAPS}; call chg_str; jmp chg_emit_named",
        "chg_emit_names:; push ecx; xor ecx,ecx",                                         # [esp] = how many there are
        f"chg_emit_name:; movzx eax,byte [ebp+ecx+{km('km_chgon')}]; cmp eax,edx; jne chg_emit_name_next; lea eax,[esp+{names + 4}]; cmp esi,eax; je chg_emit_name_one",
        f"mov [esi],{comma}; add esi,2", "chg_emit_name_one:; push ecx; push edx; mov eax,ecx; call chg_name; pop edx; pop ecx",
        "chg_emit_name_next:; inc ecx; cmp ecx,[esp]; jb chg_emit_name; pop ecx",
        f"chg_emit_named:; mov eax,{TXT_CHG_ONLY}; cmp [ebp+{km('km_chgnur')}],0; jne chg_emit_only_text; mov eax,{TXT_CHG_WITHOUT}",
        f"chg_emit_only_text:; lea ecx,[esp+{names}]; mov esi,esp; call chg_str",
        "chg_emit_only_put:; mov eax,esp; call chg_put",
        # the subject with the highest score (the first one), and who has the same row
        "chg_emit_next:; xor ecx,ecx; xor edx,edx",
        f"chg_emit_max:; movsx eax,word [ebp+ecx*4+{m}]; cmp eax,edx; jle chg_emit_max_next; mov edx,eax; mov esi,ecx",
        f"chg_emit_max_next:; inc ecx; cmp ecx,{CHG_SUBJECTS * CHG_PROPS}; jb chg_emit_max; test edx,edx; je. chg_emit_done",
        f"mov eax,esi; xor edx,edx; mov ecx,{CHG_PROPS}; div ecx; mov [esp+{subj}],eax; mov esi,esp",
        f"cmp [ebp+{km('km_chgkind')}],{CHG_TUNE}; je. chg_emit_facts",
        f"cmp [ebp+{km('km_chgnur')}],0; je chg_emit_head; cmp eax,{ALL}; je. chg_emit_colon",               # "Nur Hank: Größe 200 %"
        f"cmp [ebp+{km('km_chgalive')}],1; jne chg_emit_head; cmp byte [ebp+eax+{km('km_chgon')}],0; jne. chg_emit_colon",
        f"chg_emit_head:; cmp [ebp+{km('km_chgout')}],0; je chg_emit_subject; cmp [ebp+{km('km_chgkind')}],{CHG_ITEMS}; je chg_emit_line; mov [esi],{semi}; add esi,2; jmp chg_emit_subject",
        # "Items": a new line, while there is one
        f"chg_emit_line:; mov [esi],0x3E72623C; add esi,4; mov [ebp+{km('km_chgroom')}],{ERW_ITEM_WIDTH + 4}; dec [ebp+{km('km_chgln')}]; jg chg_emit_subject; mov [ebp+{km('km_chgroom')}],-1",
        f"chg_emit_subject:; mov [ebp+{km('km_chgsame')}],1; push eax; call chg_name; pop ecx",
        f"chg_emit_same:; inc ecx; cmp ecx,{CHG_SUBJECTS}; jae chg_emit_colon; mov edx,[esp+{subj}]; call chg_row_same; jne chg_emit_same",
        f"cmp [ebp+{km('km_chgkind')}],{CHG_ITEMS}; jne chg_emit_too; cmp [ebp+{km('km_chgsame')}],{ERW_ITEM_NAMES}; jae chg_emit_colon; inc [ebp+{km('km_chgsame')}]", "chg_emit_too:",
        f"mov [esi],{comma}; add esi,2; push ecx; mov eax,ecx; call chg_name; pop ecx",
        f"push edi; push ecx; imul edi,ecx,{ROW}; lea edi,[ebp+edi+{m}]; xor eax,eax; mov ecx,{CHG_PROPS}; rep stosd; pop ecx; pop edi; jmp chg_emit_same",
        f"chg_emit_colon:; mov [esi],{colon}; add esi,2; mov [ebp+{km('km_chgnur')}],0",
        # its values, the highest score first
        f"chg_emit_facts:; imul edx,[esp+{subj}],{ROW}; lea edx,[ebp+edx+{m}]; xor ecx,ecx; push 0; push 0",      # [esp] score, +4 property
        "chg_emit_fact:; movsx eax,word [edx+ecx*4]; cmp eax,[esp]; jle chg_emit_fact_next; mov [esp],eax; mov [esp+4],ecx",
        f"chg_emit_fact_next:; inc ecx; cmp ecx,{CHG_PROPS}; jb chg_emit_fact; pop ecx; pop eax; test ecx,ecx; je. chg_emit_next",
        "movsx ecx,word [edx+eax*4+2]; and [edx+eax*4],0; call chg_fact; mov eax,esp; call chg_put",
        f"mov esi,esp; mov [esi],{comma}; add esi,2; jmp. chg_emit_facts",
        f"chg_emit_done:; add esp,{subj + 4}; pop esi; ret",
        # do subjects ecx and edx have the same values? "equal" if so; keeps every register
        f"chg_row_same:; pushad; imul esi,ecx,{ROW}; lea esi,[ebp+esi+{m}]; imul edi,edx,{ROW}; lea edi,[ebp+edi+{m}]; mov ecx,{ROW}; repe cmpsb; popad; ret")


def emit_row_names(a):
    """The name behind the other settings (figl_row_name, itml_row_name, tune_row_name): the chosen entry's, "Riesen
    (geändert)" while the values come from a built-in preset, else "Geändert"."""
    # edx = buffer (20h bytes), ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    for p, preset, std in (("figl", CHARS_PRESET_VALUE, CHARS_STD), ("itml", ITEM_PRESET_VALUE, ITEMS_STD)):
        ins(a, f"{p}_row_name:; mov eax,[ebx+{preset}]; test eax,eax; jne. {p}_name; call {p}_base; cmp eax,{LIST_OWN0}; jae {p}_row_plain",
            f"cmp eax,{std}; jne {p}_row_changed", f"{p}_row_plain:; xor eax,eax; jmp. {p}_name",
            f"{p}_row_changed:; push edi; mov edi,edx; sub esp,32; mov edx,esp; call {p}_name; jmp. row_name_changed")
    ins(a, f"tune_row_name:; push edx; call tune_match; pop edx; test eax,eax; jns. tune_preset_name; mov eax,[ebx+{TUNE_LAST}]",
        f"cmp eax,{len(TUNE_PRESETS)}; jae. erw_tune_name; push edi; mov edi,edx; sub esp,32; mov edx,esp; call tune_preset_name",
        f"row_name_changed:; mov ecx,esp; push ecx; push {TXT_CHG_CHANGED}; push edi; call tune_printf; add esp,44; pop edi; ret")


def row_preset(a, p):
    """The start of erw_row_opp / erw_row_items: "Pro Fahrer" / "Pro Item" off: what the tab sets, to esp; a built-in
    preset's description to ROW_L. (The rows show their values and the name: user 2026-12-22.)"""
    on, preset, n, text0, tab = {"opp": ("opp_perchar", CHARS_PRESET_VALUE, len(CHAR_PRESETS), TXT_ERW_D_FIGL0, TXT_OPP_TAB),
                                 "items": ("items_peritem", ITEM_PRESET_VALUE, len(ITEM_PRESETS), TXT_ERW_D_ITML0, TXT_ITEMS_TAB)}[p]
    ins(a, f"mov eax,ebx; call {on}; je erw_row_{p}_on; mov eax,esp; push {tab}; push eax; call tune_printf; add esp,8; jmp. erw_row_join",
        f"erw_row_{p}_on:; mov eax,[ebx+{preset}]; dec eax; cmp eax,{n}; jae erw_row_{p}_list",     # (0: "Geändert", from LIST_OWN0 the own ones)
        f"erw_row_{p}_desc:; add eax,{text0}; lea edx,[esp+{ROW_L}]; push eax; push edx; call tune_printf; add esp,8; jmp. erw_row_join",
        f"erw_row_{p}_list:")


def emit_erw_rows(a):
    """A row's whole text: erw_row_tune, erw_row_opp, erw_row_items (model.erw_row)."""
    # The text of a row into edx (TAB_TEXT_BUF bytes). ebp = tune_T. Clobbers eax, ecx, edx.
    for p in ("tune", "opp", "items"):
        a.label("erw_row_" + p)
        a.raw("53", "push        ebx")
        a.raw("56", "push        esi")
        a.raw("57", "push        edi")
        a.raw("81 EC " + _le(ROW_FRAME), "sub         esp,%s" % _imm(ROW_FRAME))
        a.raw("89 94 24 " + _le(ROW_DST), "mov         dword ptr [esp+%08Xh],edx" % ROW_DST)
        t_mov(a, "ebx", GP_POINTER)
        a.raw("C6 44 24 %02X 00" % ROW_L, "mov         byte ptr [esp+%s],0" % _imm(ROW_L))
        ins(a, f"mov byte [esp],0; mov [ebp+{at(a, 'km_chgwrap')}],0")
        if p != "tune":
            row_preset(a, p)
        # the list in the room there is; when not everything fits, again with room for "+ 5 weitere"
        ins(a, f"mov esi,{ERW_ITEM_WIDTH if p == 'items' else ERW_ROW_WIDTH}")
        for again in (0, 1):
            if p == "items":
                ins(a, f"mov [ebp+{at(a, 'km_chgln')}],{ERW_ITEM_LINES - again}")
            elif again:
                a.raw("83 EE %02X" % ERW_MORE_WIDTH, "sub         esi,%s" % _imm(ERW_MORE_WIDTH))
            t_mem(a, "89", 6, "km_chgroom", "mov         dword ptr %s,esi")
            t_store(a, "km_chgn", 0)
            a.raw("8D 7C 24 %02X" % ROW_L, "lea         edi,[esp+%s]" % _imm(ROW_L))
            a.call("chg_" + {"opp": "chars"}.get(p, p))
            if not again:
                cmp_mem(a, "km_chgn", 0)
                a.jcc_short("je", "erw_row_%s_fits" % p)
        ins(a, f"mov byte [edi],0; lea eax,[esp+{ROW_L}]; cmp edi,eax; je erw_row_{p}_more; " + ("mov [edi],0x3E72623C; add edi,4" if p == "items" else "mov [edi],0x202C; add edi,2"),
            f"erw_row_{p}_more:")
        if p == "items":
            ins(a, f"mov [ebp+{at(a, 'km_chgwrap')}],1")
        t_mov(a, "eax", "km_chgn")
        a.raw("50", "push        eax")
        a.raw("68 " + _le(TXT_CHG_MORE), "push        %s" % _imm(TXT_CHG_MORE))
        a.raw("57", "push        edi")
        a.call("tune_printf")
        a.raw("83 C4 0C", "add         esp,0Ch")
        a.jmp("erw_row_join")
        a.label("erw_row_%s_fits" % p)
        a.raw("8D 44 24 %02X" % ROW_L, "lea         eax,[esp+%s]" % _imm(ROW_L))
        a.raw("3B F8", "cmp         edi,eax")
        if p == "tune":
            a.jmp("erw_row_join")
        else:                                              # (an own preset with the game's values: the text of "Standard")
            if p == "items":
                ins(a, f"mov [ebp+{at(a, 'km_chgwrap')}],1; jne. erw_row_join; mov [ebp+{at(a, 'km_chgwrap')}],0; cmp eax,eax")
            ins(a, "jne. erw_row_join; mov eax,%d; jmp. erw_row_%s_desc" % ((CHARS_STD if p == "opp" else ITEMS_STD) - 1, p))
    # what the tab sets, or the description in grey, then the line break
    a.label("erw_row_join")
    a.raw("8B F4", "mov         esi,esp")
    a.raw("80 7C 24 %02X 00" % ROW_L, "cmp         byte ptr [esp+%s],0" % _imm(ROW_L))
    a.jcc_short("je", "erw_row_out")
    a.raw("8D 44 24 %02X" % ROW_L, "lea         eax,[esp+%s]" % _imm(ROW_L))
    a.raw("8D B4 24 " + _le(ROW_R), "lea         esi,[esp+%08Xh]" % ROW_R)
    ins(a, f"push eax; push {TXT_ERW_ROW_PLAIN}; push esi; call tune_printf; add esp,12")
    a.label("erw_row_out")
    a.raw("8B BC 24 " + _le(ROW_DST), "mov         edi,dword ptr [esp+%08Xh]" % ROW_DST)
    a.call("erw_wrap")
    a.raw("81 C4 " + _le(ROW_FRAME), "add         esp,%s" % _imm(ROW_FRAME))
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")


def emit_erw_wrap(a):
    """The break of a long row: erw_width, erw_wrap (model.erw_width, erw_wrap)."""
    # How wide is the text at esi: its characters without tags, W and M twice? Returns ecx. Clobbers eax.
    a.label("erw_width")
    a.raw("56", "push        esi")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("erw_width_next")
    a.raw("8A 06", "mov         al,byte ptr [esi]")
    a.raw("46", "inc         esi")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("je", "erw_width_done")
    a.raw("3C 3C", "cmp         al,3Ch")
    a.jcc_short("je", "erw_width_tag")
    a.call("erw_width_add")
    a.jmp_short("erw_width_next")
    a.label("erw_width_tag")
    a.raw("8A 06", "mov         al,byte ptr [esi]")
    a.raw("46", "inc         esi")
    a.raw("3C 3E", "cmp         al,3Eh")
    a.jcc_short("jne", "erw_width_tag")
    a.jmp_short("erw_width_next")
    a.label("erw_width_done")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")
    a.label("erw_width_add")
    a.raw("41", "inc         ecx")
    a.raw("3C 57", "cmp         al,57h")
    a.jcc_short("je", "erw_width_wide")
    a.raw("3C 4D", "cmp         al,4Dh")
    a.jcc_short("jne", "erw_width_char")
    a.label("erw_width_wide")
    a.raw("41", "inc         ecx")
    a.label("erw_width_char")
    a.raw("C3", "ret")

    # Has a line of the text at eax (tags do not count) more than edx characters? "not below" if so (model.erw_wide). Keeps every register.
    ins(a, "erw_wide:; pushad; mov esi,eax; xor ecx,ecx",
        "erw_wide_next:; movzx eax,byte [esi]; inc esi; cmp al,1; jb erw_wide_done; cmp al,0x3C; je erw_wide_tag; inc ecx; cmp edx,ecx; jae erw_wide_next; cmp eax,eax; jmp erw_wide_done",
        "erw_wide_tag:; cmp byte [esi],0x62; jne erw_wide_skip; xor ecx,ecx",
        "erw_wide_skip:; movzx eax,byte [esi]; inc esi; cmp al,0x3E; jne erw_wide_skip; jmp erw_wide_next", "erw_wide_done:; popad; ret")
    # The text at esi to edi; wider than ERW_LINE_WIDTH, on lines of about the same width, at most ERW_WRAP_LINE and
    # a word, with <br> for a space (not one before "%" or a digit: "Motorkraft 200 %" stays together). edx = where
    # the next line may end. Clobbers eax, ecx, edx, esi, edi.   [esp] a line's width, +4 the text's
    ins(a, "erw_wrap:; call erw_width; push ecx; push 0; mov edx,0x7FFFFFFF",
        f"cmp [ebp+{at(a, 'km_chgwrap')}],0; jne erw_wrap_copy; cmp ecx,{ERW_LINE_WIDTH}; jbe erw_wrap_copy; lea eax,[ecx+{ERW_WRAP_LINE - 1}]; xor edx,edx; mov ecx,{ERW_WRAP_LINE}; div ecx; mov ecx,eax",
        f"mov eax,[esp+4]; xor edx,edx; div ecx; mov [esp],eax; lea edx,[eax-{ERW_WRAP_EARLY}]", "erw_wrap_copy:")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("erw_wrap_next")
    a.raw("8A 06", "mov         al,byte ptr [esi]")
    a.raw("88 07", "mov         byte ptr [edi],al")
    a.raw("46", "inc         esi")
    a.raw("47", "inc         edi")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("je", "erw_wrap_done")
    a.raw("3C 3C", "cmp         al,3Ch")
    a.jcc_short("je", "erw_wrap_tag")
    a.call("erw_width_add")
    a.raw("3C 20", "cmp         al,20h")
    a.jcc_short("jne", "erw_wrap_next")
    a.raw("3B CA", "cmp         ecx,edx")
    a.jcc_short("jb", "erw_wrap_next")
    a.raw("8A 06", "mov         al,byte ptr [esi]")
    a.raw("3C 25", "cmp         al,25h")
    a.jcc_short("je", "erw_wrap_next")
    a.raw("2C 30", "sub         al,30h")
    a.raw("3C 09", "cmp         al,9")
    a.jcc_short("jbe", "erw_wrap_next")
    a.raw("C7 47 FF " + b"<br>".hex(" ").upper(), "mov         dword ptr [edi-1],3E72623Ch")
    a.raw("83 C7 03", "add         edi,3")
    ins(a, f"add edx,[esp]; mov eax,[esp]; lea eax,[eax+edx+{ERW_WRAP_EARLY}]; cmp eax,[esp+4]; jbe erw_wrap_next; mov edx,0x7FFFFFFF")   # (the last line)
    a.jmp_short("erw_wrap_next")
    a.label("erw_wrap_tag")
    a.raw("8A 06", "mov         al,byte ptr [esi]")
    a.raw("88 07", "mov         byte ptr [edi],al")
    a.raw("46", "inc         esi")
    a.raw("47", "inc         edi")
    a.raw("3C 3E", "cmp         al,3Eh")
    a.jcc_short("jne", "erw_wrap_tag")
    a.jmp_short("erw_wrap_next")
    ins(a, "erw_wrap_done:; add esp,8; ret")
