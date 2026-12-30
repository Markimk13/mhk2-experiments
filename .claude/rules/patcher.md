---
paths:
  - "tools/patch_200cc.py"
  - "tools/mhk2patch/**/*.py"
  - "sandbox/tools/*.asm"
---

# Patcher rules

- Every patch site checks the original bytes. New code is position independent and may not
  overlap a relocation. Compare every new instruction with dumpbin's disassembly before the exe
  is used: skill [patch-check](../skills/patch-check/SKILL.md).
- After every change: `py -m unittest discover -s tests` (about a second, no game run). A change
  that must not change the output (a move, a rename) also passes `build_identical.py`. A new
  pure function in `model.py`, `consts/` or `settings.py` gets a test in `tests/`.
- How menu parts look and behave (tabs, lists, pickers, buttons, greys): [Menu rules](menu-rules.md), the user's decisions.
- Menu layout: text keeps clear space to lines, buttons and other text, about as much as the
  game's own pages (≥ 20 units of 800 x 600 between a text and a line, buttons evenly spaced).
  A label's y is its top, and a text with `<br>` grows downward. Check every changed page on a
  screenshot of a test build before showing it, in each state that changes the height (one or
  two lines, in all languages: `text_widths.py` lists the texts wider than the German and English ones).
- Every text that a player can select and that has a `<scale>` needs two `<marker>` tags inside the
  scale: buttons (» «) and arrow items (◀ ▶, the value cells of a page) alike. Without them the menu
  draws its arrows at full size and far out. `test_scaled_markers` checks every text; put an id into its
  list NOT_SELECTABLE only when no player can select the text. After a new or changed page, add
  its states to `menu_markers.py` and run it (it reads the items in the game), and look at a
  picture of a *selected* cell of each column. Numbers:
  [Menu extras](../notes/mhk2-menu-extras.md), "Spacing", "The <marker> tag".

## Where the code is

`tools/patch_200cc.py` is the command line. The code is the package `tools/mhk2patch/`.

| Module | Content |
| --- | --- |
| `consts/` | Every constant: addresses in the game, offsets, the patch's fields in `settings.dat` and in memory, text ids, page layouts. Eight modules in this order: `tuning`, `challenges`, `presets`, `levels` (the table of the 48 levels), `extras`, `game`, `traps` (the traps of two players), `menu`. Each can use the modules before it. |
| `texts.py` | `TEXTS` (German and English) and `text_overrides()`, the patch's texts. A new text goes into both languages and into every file of `lang/`. |
| `lang/` | One module per further language (`es`, `fr`, `it`, `sv`, `ja`): `TEXTS` with the keys of `texts.py`, `GAME`, `ROLES`, `END` for `game_texts.py`. A missing text is the English one, and `test_language.py` names it. The rules (terms, how to add a language) are in `lang/__init__.py`; `ENCODINGS` there names the encoding of a file that is not Windows-1252. |
| `kana.py`, `kana_glyphs.py`, `OFL.txt` | The bytes of the kana, their pictures (written by `sandbox/tools/kana_font.py --table`, never edit by hand), the font's licence. |
| `game_texts.py` | The game's own texts in the patch's own words (never the game's wording: public repository) and `text_file()`, the content of a `text-XX.csv` |
| `text_check.py` | The checks of a language file: the buffers, placeholders, tags, the fonts' characters |
| `model.py` | What the game computes with the patch's code, in Python: *Am Limit*, the top speed, a challenge's draw and medals. The tests compare the game with these functions. |
| `asm.py` | `Asm` (instruction bytes with their listing text, labels, branches), `_le`, `_imm`, `emit_table` |
| `payload/` | The new code of the section `.mod200`, one module per feature. `payload/ops.py` has `ins(a, "mov eax,[ebx]; jne label", ...)`, a short way to write instructions (`jne. label` is a near jump); its listing goes through the same dumpbin check. `payload/__init__.py` has `build_payload` and the list of the modules. The section grows with the code (`section_size()` in `consts/tuning.py`: the code rounded up to 4 KB); no size to raise by hand. The runtime memory `KART_MEM` (`consts/menu.py`) does not: since 1.14-pre420 its 16 KB (`KART_SECTION_SIZE`) are full to the byte. A new field needs a free one to share, or a larger section. |
| `font_letters.py` | How each letter with an accent is put together from the game's glyphs (numbers only, never a picture). `font_accents.py --table` writes it; never edit it by hand. |
| `geo_driver.py`, `hide_faces.py`, `seam_normal.py` | Code tables that `asm2py.py` writes from the `.asm` files. Never edit them by hand. |
| `sites.py` | `site_patches()`: every change of the exe's own bytes |
| `pe.py`, `settings.py`, `version.py` | The exe file and `patch_exe()`. The commands that change a `settings.dat`. `patch_version()`. |

## Working in `payload/`

- Each module has functions `emit_...(a)`. Such a function writes its routines and labels into
  the `Asm` that it gets. `build_payload` calls all of them, in the order of their addresses.
- Put a new routine into the `emit_` function of its feature. For a new group of routines, write
  a new `emit_` function and call it in `build_payload`. Its place in that list sets only the
  addresses.
- Routines call each other by label, also across modules: `a.call("tune_printf")`. A label can
  be defined further down. `a.later("label")` and `tdisp(a, "label")` give its address in the
  second pass.
- A helper that emits instructions is a function at module level. The `Asm` is its first
  argument: `t_mov(a, "ebx", GP_POINTER)`. Do not define a helper inside an `emit_` function.
  A helper that only formats a text (`esp_rm`) takes no `Asm`.
- A helper that two modules use belongs in `payload/common.py`. Add its name to `__all__` there.
- Menu keys: `on_key(a, STR_..., "je" / "jne", label)` (clobbers eax, ecx, edx); a page: `open_page(a, page)`, its item: `select_item(a, item)` (esi = menu).
- `fpu_flags` clobbers ax: a pointer kept in eax over an x87 compare is lost (crash in `pu_create`, 2026-12-30; found only in the game, not by patch-check).
  A helper of one module stands at the top of that module.
- Every module gets the constants with `from ..consts import *` and the shared helpers with
  `from .common import *`. Import every other name by its name, for example
  `from ..model import limit_table`.
- An `emit_` function does not see the local variables of another one. Compute a value again
  where you need it (`tdisp(a, "pick_tab")`), or make it a constant in `consts/`.
- Keep each `emit_` function below about 300 lines. Split it at a routine's first comment.

- A row of tabs: a row in `TAB_LOOK` (`consts/menu.py`), the texts from `TAB_ON` / `TAB_OFF`, `call tab_place` (eax = page) at the end of the page's build. The places, the lines and *Q / E* come from there. The places count from the middle of the screen; with long names *Q / E* stops at `TAB_X_KEYS_MIN` so that it does not leave the screen.
- A picture on a page of the menu: `payload/pics.py`. Ask for the raster with `pic_tex` each time the page is built, draw it with
  `pic_draw` from the hook `menu_pics`. Never keep a raster over a race. The drivers' and tracks' pictures: from the menu's own
  pointers (`MENU_DRIVER_PICS`, `MENU_TRACK_PICS`), as `ch_lines` does.

## Names for the tools

- The sandbox tools and `make_release.py` use `import patch_200cc as P` and read `P.NAME`.
  `patch_200cc.py` imports the public names of `version`, `consts`, `texts`, `model` and `asm`
  with `*`. It imports the names of `payload`, `sites`, `pe` and `settings` one by one, and every
  name with a leading underscore too. Add a line there when a tool needs a new one of these.
- `P.NAME = value` changes only the name in `patch_200cc`. The package's functions read the
  names of their own module. To replace a function for a tool, set it on that module:
  `from mhk2patch import model`, then `model.challenge_sets = ...`.

## A change that must not change the output

Use this for a move, a rename or a cleanup of patcher code.

1. Run `py sandbox\tools\build_identical.py record --rev HEAD`. It stores the output of
   the committed patcher.
2. Make one step of the change.
3. Run `py sandbox\tools\build_identical.py`. It must print `identical`.
4. Repeat steps 2 and 3 for each step.
