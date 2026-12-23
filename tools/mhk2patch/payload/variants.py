"""The variants of the items (1.14, VAR_MAX in consts/tuning.py): their blocks in settings.dat (vars_defaults,
vars_copy, vars_equal), an item's variants expanded and written back (var_load, var_save), all of them at the
race start (vars_race), the steps of a strength and of a share, a share in percent, a variant more and one less. The model's functions
of the same names say what each one does. The race side is in items.py, the page in variants_page.py.
"""
from ..consts import *
from .common import *
from .ops import at, ins

CELLS, SPECIAL0 = ITEM_CELL_VALUES, ITEM_CELL_VALUES + 4 * ITEMS_N       # the cells; those of the column "Spezial"
W0 = 4                                                                   # (an expanded item: the first variant)


def emit_vars_store(a):
    """The blocks: zeros in a save from before (vars_defaults), a list's entry and the values now (vars_copy,
    vars_equal), whether they count (vars_on), whether they make the race one of own settings (vars_custom)."""
    # eax = GameParameters. Keeps every register.
    ins(a, "vars_defaults:", f"cmp [eax+{VAR_MARK}],{VAR_MAGIC}; je vars_defaults_out",
        "push eax; push ecx; push edx; push edi; mov edx,eax; xor eax,eax")
    for run in VAR_RUNS:
        ins(a, f"lea edi,[edx+{run}]; mov ecx,{VAR_RUN_SIZE // 4}; rep stosd")
    ins(a, f"mov [edx+{VAR_MARK}],{VAR_MAGIC}", "pop edi; pop edx; pop ecx; pop eax", "vars_defaults_out:; ret")

    # Do the blocks count? "not equal": no (a save without them; the variants are not open yet). eax = GameParameters.
    # Keeps every register.
    ins(a, "vars_on:", f"cmp [eax+{VAR_MARK}],{VAR_MAGIC}; jne vars_on_out")
    t_tour(a, TOUR_VARS)
    ins(a, "jb vars_on_no; cmp eax,eax", "vars_on_out:; ret", "vars_on_no:; test esp,esp; ret")

    # edi = the block of entry eax of the list of "Items" (an own slot, a built-in preset with variants), 0 for another
    # one. ebx = GameParameters, ebp = tune_T.
    tab = at(a, "item_preset_vars", -ITEMS_VAR0 * VAR_BLOCK)
    ins(a, "vars_ptr:", f"push eax; xor edi,edi; cmp eax,{ITEMS_VAR0}; jb vars_ptr_out; cmp eax,{ITML_N}; jae vars_ptr_slot",
        f"imul eax,eax,{VAR_BLOCK}; lea edi,[ebp+eax+{tab}]; jmp vars_ptr_out",
        f"vars_ptr_slot:; sub eax,{LIST_OWN0 - 1}; jle vars_ptr_out",
        "mov edi,eax; shr edi,1; imul edi,edi,%d" % VAR_RUN_STEP, f"and eax,1; imul eax,eax,{VAR_BLOCK}",
        f"add edi,eax; lea edi,[ebx+edi+{VAR_RUNS[0]}]", "vars_ptr_out:; pop eax; ret")

    # vars_choose: the block of entry eax becomes the one of the values now (zeros for one without variants); vars_store:
    # the other way; vars_clear: the entry's becomes zeros. ebx = GameParameters. Keep every register.
    ins(a, "vars_choose:; pushad; call vars_ptr; mov esi,edi", f"lea edi,[ebx+{var_block(0)}]",
        "vars_copy:", f"mov ecx,{VAR_BLOCK // 4}; test esi,esi; je vars_copy_none", "rep movsd; popad; ret",
        "vars_copy_none:; xor eax,eax; rep stosd; popad; ret",
        "vars_store:; pushad; call vars_ptr", f"lea esi,[ebx+{var_block(0)}]; jmp vars_copy",
        "vars_clear:; pushad; call vars_ptr; xor esi,esi; jmp vars_copy")

    # Is the block of entry eax that of the values now? "equal" if so. ebx = GameParameters. Keeps every register.
    ins(a, "vars_equal:; pushad; call vars_ptr; xor ecx,ecx",
        "vars_equal_next:", f"mov eax,[ebx+ecx*4+{var_block(0)}]; test edi,edi; jne vars_equal_own",
        "test eax,eax; jne vars_equal_out; jmp vars_equal_same", "vars_equal_own:; cmp eax,[edi+ecx*4]; jne vars_equal_out",
        "vars_equal_same:", f"inc ecx; cmp ecx,{VAR_BLOCK // 4}; jb vars_equal_next; cmp eax,eax",
        "vars_equal_out:; popad; ret")

    # "not equal": an item has changed variants that a kart can draw (model.vars_custom). eax = GameParameters. Keeps
    # every register.
    ins(a, "vars_custom:; pushad; call vars_on; jne vars_custom_no", f"lea esi,[eax+{var_block(0)}]; mov edi,{ITEMS_N}",
        f"vars_custom_item:; movzx ecx,byte [esi]; and ecx,{VAR_COUNT_MASK}; lea edx,[esi+2]",
        "vars_custom_var:; dec ecx; jle vars_custom_next; cmp byte [edx],0; jne vars_custom_out",
        f"add edx,{VAR_REC}; jmp vars_custom_var",
        "vars_custom_next:", f"add esi,{VAR_ITEM}; dec edi; jne vars_custom_item",
        "vars_custom_no:; cmp eax,eax", "vars_custom_out:; popad; ret")


def emit_var_load(a):
    """An item's variants into memory (var_load) and back (var_save)."""
    std, top = "0x%08X" % cell_std(a), "0x%08X" % (cell_std(a) - 4)
    cells, mult, steps = at(a, "var_cells"), at(a, "var_mult"), at(a, "item_steps")
    # eax = the item, edi = VAR_W bytes for it. While the variants are not open, and for an item whose block is empty,
    # the two of model.var_default; with km_varstd from the game's strengths and km_special. Keeps every register.
    # (std: the game's values of the cells in tune_rows, top: the largest ones)
    ins(a, "var_load:; pushad; call tune_base; mov esi,eax")
    t_mov(a, "ebx", GP_POINTER)
    ins(a, f"push edi; xor eax,eax; mov ecx,{VAR_W // 4}; rep stosd; pop edi",
        "xor ecx,ecx",                                                   # the strengths of "Normal" and "Spezial"
        "var_load_str:; lea eax,[ecx+esi*4]", f"movzx eax,byte [ebp+eax+{cells}]; cmp eax,{len(ITEM_CELLS)}; jae. var_load_str_next",
        f"mov edx,[ebx+eax*4+{CELLS}]; cmp [ebp+{at(a, 'km_varstd')}],0; je var_load_own",
        f"movsx edx,word [ebp+eax*8+{std}]", "var_load_own:")
    t_tour(a, TOUR_VARS)
    ins(a, "jae var_load_open; push ebx", f"movzx ebx,word [ebp+eax*4+{steps}]; test ebx,ebx; je var_load_low",
        "cmp edx,ebx; jle var_load_low; mov edx,ebx", "var_load_low:; pop ebx", "var_load_open:",
        f"mov [edi+ecx*4+{W0 + 8}],edx", f"push ecx; movzx ecx,byte [ebp+eax+{mult}]; imul edx,ecx",
        f"movzx ecx,word [ebp+eax*8+{top}]; cmp edx,ecx; jle var_load_mult; mov edx,ecx",
        "var_load_mult:", f"pop ecx; mov [edi+ecx*4+{W0 + VAR_V + 8}],edx",
        "var_load_str_next:", f"inc ecx; cmp ecx,{VAR_STRENGTHS}; jb. var_load_str",
        f"mov [edi+{W0}],100", f"mov [edi+{W0 + 4}],{VAR_LOOK_STD}",
        f"cmp [ebp+{at(a, 'km_varstd')}],0; je var_load_block; mov eax,[ebp+{at(a, 'km_special')}]; jmp var_load_two",
        "var_load_block:; mov eax,ebx; call vars_on; jne var_load_def",
        f"imul edx,esi,{VAR_ITEM}; lea edx,[ebx+edx+{var_block(0)}]",
        f"movzx ecx,byte [edx]; and ecx,{VAR_COUNT_MASK}; lea eax,[ecx-1]; cmp eax,{VAR_MAX}; jb var_load_own_vars",
        "var_load_def:", f"mov eax,[ebx+esi*4+{SPECIAL0}]",
        "var_load_two:", f"mov [edi+{W0 + VAR_V}],eax; mov [edi+{W0 + VAR_V + 4}],{VAR_LOOK_SPECIAL}",
        f"sub [edi+{W0}],eax; mov [edi],2; jmp. var_load_out")
    # the player's own: ecx = how many, edx = the item's part of the block. The share of "Normal": what the others leave of
    # 100, unless the first byte has it
    ins(a, "var_load_own_vars:", f"mov [edi],ecx; movzx eax,byte [edx+1]; mov [edi+{W0 + 4}],eax; movzx eax,byte [edx]; push eax",
        "add edx,2; mov esi,ecx; mov ecx,edi",
        f"xor eax,eax; push edi; push ecx; lea edi,[edi+{W0 + VAR_V}]; mov ecx,{VAR_V // 4}; rep stosd; pop ecx; pop edi",
        "var_load_rec:", f"dec esi; jle. var_load_share; add ecx,{VAR_V}",
        f"movzx eax,byte [edx]; mov [ecx+{W0}],eax; sub [edi+{W0}],eax", f"movzx eax,byte [edx+1]; mov [ecx+{W0 + 4}],eax")
    for s in range(VAR_STRENGTHS):
        ins(a, f"movzx eax,word [edx+{2 + 2 * s}]; mov [ecx+{W0 + 8 + 4 * s}],eax")
    ins(a, f"add edx,{VAR_REC}; jmp var_load_rec",
        f"var_load_share:; pop eax; shr eax,{VAR_SHARE_SHIFT}; je var_load_out; imul eax,eax,{SHARE_ROW[2]}; sub eax,{SHARE_ROW[2]}; mov [edi+{W0}],eax",
        "var_load_out:; popad; ret")

    # eax = the item, edi = its variants: into the cells and the block (model.var_save), ebx = GameParameters,
    # ebp = tune_T. Then the chosen entry of the list follows. Keeps every register.
    ins(a, "var_save:; pushad; mov esi,eax; xor ecx,ecx",
        "var_save_str:; lea eax,[ecx+esi*4]", f"movzx eax,byte [ebp+eax+{cells}]; cmp eax,{len(ITEM_CELLS)}; jae var_save_next",
        f"mov edx,[edi+ecx*4+{W0 + 8}]; mov [ebx+eax*4+{CELLS}],edx",
        "var_save_next:", f"inc ecx; cmp ecx,{VAR_STRENGTHS}; jb var_save_str",
        f"imul edx,esi,{VAR_ITEM}; lea edx,[ebx+edx+{var_block(0)}]",
        f"push edi; mov edi,edx; mov ecx,{VAR_ITEM // 2}; xor eax,eax", "var_save_zero:; mov word [edi],eax; add edi,2; dec ecx; jne var_save_zero",
        "pop edi",
        # as the item has them by itself?
        f"cmp [edi],2; jne. var_save_own; cmp [edi+{W0 + 4}],{VAR_LOOK_STD}; jne. var_save_own",
        f"cmp [edi+{W0 + VAR_V + 4}],{VAR_LOOK_SPECIAL}; jne. var_save_own; mov eax,[edi+{W0}]; add eax,[edi+{W0 + VAR_V}]; cmp eax,100; jne var_save_own; xor ecx,ecx",
        "var_save_cmp:; lea eax,[ecx+esi*4]", f"movzx eax,byte [ebp+eax+{cells}]; cmp eax,{len(ITEM_CELLS)}; jae var_save_cmp_next",
        f"push edx; push ecx; mov edx,[edi+ecx*4+{W0 + 8}]; movzx ecx,byte [ebp+eax+{mult}]; imul edx,ecx",
        f"movzx ecx,word [ebp+eax*8+{top}]; cmp edx,ecx; jle var_save_mult; mov edx,ecx",
        "var_save_mult:", f"pop ecx; mov eax,edx; pop edx; cmp eax,[edi+ecx*4+{W0 + VAR_V + 8}]; jne var_save_own",
        "var_save_cmp_next:", f"inc ecx; cmp ecx,{VAR_STRENGTHS}; jb var_save_cmp",
        f"mov eax,[edi+{W0 + VAR_V}]; mov [ebx+esi*4+{SPECIAL0}],eax; jmp var_save_out",
        "var_save_own:", f"and [ebx+esi*4+{SPECIAL0}],0; mov ecx,[edi]; push edx; push esi; mov eax,100; mov edx,ecx; mov esi,edi",
        f"var_save_rest:; dec edx; jle var_save_share; add esi,{VAR_V}; sub eax,[esi+{W0}]; jmp var_save_rest",
        # "Normal": 0 when it has the rest of 100 (the bytes of before), else its share
        f"var_save_share:; mov edx,[edi+{W0}]; sub eax,edx; je var_save_count; mov eax,edx; xor edx,edx; mov esi,{SHARE_ROW[2]}; div esi; inc eax; shl eax,{VAR_SHARE_SHIFT}",
        "var_save_count:; pop esi; pop edx; or eax,ecx; mov byte [edx],al",
        f"mov eax,[edi+{W0 + 4}]; mov byte [edx+1],al; add edx,2",
        "var_save_rec:", f"dec ecx; jle var_save_out; add edi,{VAR_V}",
        f"mov eax,[edi+{W0}]; mov byte [edx],al; mov eax,[edi+{W0 + 4}]; mov byte [edx+1],al")
    for s in range(VAR_STRENGTHS):
        ins(a, f"mov eax,[edi+{W0 + 8 + 4 * s}]; mov word [edx+{2 + 2 * s}],eax")
    ins(a, f"add edx,{VAR_REC}; jmp var_save_rec", "var_save_out:; call itml_match; popad; ret")


def emit_vars_race(a):
    """The variants of this race (vars_race)."""
    # From items_on (ebp = tune_T; km_peritem and km_special are set): every item's variants into km_var, "Liegezeit"
    # of each in s into km_life. Clobbers eax, ecx, edx, edi.
    ins(a, "vars_race:", f"mov eax,[ebp+{at(a, 'km_peritem')}]; xor eax,1; mov [ebp+{at(a, 'km_varstd')}],eax",
        f"xor eax,eax; lea edi,[ebp+{at(a, 'km_var')}]",
        "vars_race_item:; call var_load", f"add edi,{VAR_W}; inc eax; cmp eax,{ITEMS_N}; jb vars_race_item",
        f"mov [ebp+{at(a, 'km_varstd')}],0",
        "xor ecx,ecx; xor edx,edx", "vars_race_life:")
    for item in ITEM_COL_ITEMS[ITEM_COL_LIFE]:
        field = var_field(item, ITEM_CELLS.index((ITEM_COL_LIFE, item)))
        ins(a, f"fild [ebp+edx+{at(a, 'km_var', field)}]; fstp [ebp+ecx+{at(a, 'km_life', 4 * item)}]")
    ins(a, f"add edx,{VAR_V}; add ecx,{4 * ITEMS_N}; cmp ecx,{4 * ITEMS_N * VAR_MAX}; jb vars_race_life; ret")

    # eax = what an element or a kart holds as its variant: 0 when it is none. Flags: of test eax,eax.
    ins(a, "var_clamp:", f"cmp eax,{VAR_MAX}; jb var_clamp_ok; xor eax,eax", "var_clamp_ok:; test eax,eax; ret")

    # A kart is about to be hit (pu_hit<kind>): eax = the element's variant, edx = the car (0: none). Clobbers all but
    # esp (its caller has them on the stack).
    ins(a, "hit_var:; call tune_base; call var_clamp; test edx,edx; je hit_var_out",
        f"mov ecx,[edx+{CAR_INDEX}]; cmp ecx,{KARTS_MAX}; jae hit_var_out; mov byte [ebp+ecx+{at(a, 'km_hitv')}],al",
        "hit_var_out:; ret")

    # ecx = 32 x the variant of the item in use by the car esi (an index into km_throw). ebp = tune_T.
    ins(a, "throw_var:", f"mov ecx,[esi+{CAR_KART}]; cmp ecx,{KARTS_MAX}; jae throw_var_none",
        f"movzx ecx,byte [ebp+ecx+{at(a, 'km_spact')}]; shl ecx,5; ret", "throw_var_none:; xor ecx,ecx; ret")
    assert 4 * ITEMS_N == 32


def emit_var_steps(a):
    """The steps on the page of the variants and on the grid's: a strength or a share (str_step), a share in percent
    (var_pct), a variant more (var_add) or less (var_delete)."""
    # A strength or a share: eax = its value, edx = +1 or -1, edi = its row ("Alle Items" in %) -> eax = the next one
    # (model.item_step). ebp = tune_T. Keeps the other registers.
    steps = at(a, "item_steps", -4 * ROW_ITEM_CELL0)
    ins(a, "str_step:; push ebx; push ecx; push edx; push esi; mov esi,edx",
        f"movzx ecx,word [ebp+edi*8+{at(a, 'tune_rows', -4)}]",
        f"movzx ebx,word [ebp+edi*4+{steps}]; test ebx,ebx; je str_step_low",
        "test esi,esi; js str_step_down; cmp eax,ebx; jl str_step_low; jmp str_step_high",
        "str_step_down:; cmp eax,ebx; jle str_step_low", "str_step_high:")
    t_tour(a, TOUR_VARS)
    ins(a, "jae str_step_far; mov eax,ebx; jmp. str_step_out",
        "str_step_far:", f"movzx ecx,word [ebp+edi*4+{at(a, 'item_steps', 2 - 4 * ROW_ITEM_CELL0)}]; jmp str_step_go",
        "str_step_low:; xor ebx,ebx", "str_step_go:; test esi,esi; jns str_step_div; lea eax,[eax+ecx-1]",
        "str_step_div:; xor edx,edx; div ecx; add eax,esi; imul eax,ecx",
        "cmp eax,ebx; jge str_step_min; mov eax,ebx",
        "str_step_min:", f"movzx ecx,word [ebp+edi*8+{at(a, 'tune_rows', -6)}]; cmp eax,ecx; jle str_step_out; mov eax,ecx",
        "str_step_out:; pop esi; pop edx; pop ecx; pop ebx; ret")

    # Variant eax of the item at edi: its part of all the shares in %, rounded (model.var_pct; "Normal" 100 while every share is
    # 0). -> eax. Keeps the other registers.
    ins(a, f"var_pct:; push ebx; push ecx; push edx; mov ebx,eax; xor ecx,ecx; mov edx,[edi]; imul eax,edx,{VAR_V}",
        f"var_pct_sum:; dec edx; jl var_pct_div; sub eax,{VAR_V}; add ecx,[edi+eax+{W0}]; jmp var_pct_sum",
        "var_pct_div:; xor eax,eax; test ecx,ecx; jne var_pct_share; test ebx,ebx; jne var_pct_out; mov eax,100; jmp var_pct_out",
        f"var_pct_share:; imul eax,ebx,{VAR_V}; imul eax,[edi+eax+{W0}],100; mov edx,ecx; shr edx,1; add eax,edx; xor edx,edx; div ecx",
        "var_pct_out:; pop edx; pop ecx; pop ebx; ret")

    # A further variant for the item at edi (fewer than VAR_MAX): model.var_add. Keeps every register.
    ins(a, f"var_add:; pushad; mov eax,[edi]; imul ecx,eax,{VAR_V}; lea edx,[edi+ecx+{W0}]; inc [edi]")
    for off in range(8, VAR_V, 4):
        ins(a, f"mov eax,[edx+{off - VAR_V}]; mov [edx+{off}],eax")
    ins(a, f"mov [edx],{VAR_SHARE_NEW}; xor ebx,ebx",
        "var_add_look:", f"movzx eax,byte [ebp+ebx+{at(a, 'var_new_looks')}]; inc ebx; lea ecx,[edi+{W0}]",
        f"var_add_look_next:; cmp ecx,edx; jae var_add_look_ok; cmp [ecx+4],eax; je var_add_look; add ecx,{VAR_V}; jmp var_add_look_next",
        "var_add_look_ok:; mov [edx+4],eax; popad; ret")

    # Variant eax (1..) of the item at edi goes: model.var_delete. Keeps every register.
    ins(a, f"var_delete:; pushad; imul ecx,eax,{VAR_V}; lea ecx,[edi+ecx+{W0}]",
        f"dec [edi]; mov esi,[edi]; sub esi,eax; imul esi,esi,{VAR_V // 4}",
        f"var_delete_next:; test esi,esi; jle var_delete_out; mov eax,[ecx+{VAR_V}]; mov [ecx],eax; add ecx,4; dec esi; jmp var_delete_next",
        "var_delete_out:; popad; ret")
