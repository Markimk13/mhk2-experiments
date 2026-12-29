---
name: mhk2-languages
description: "The languages (1.14, `payload/language.py`, `game_texts.py`, `text_check.py`): one text file per language with every text, the game's text loader and the patch's three passes, original texts where the data is in the language, the row Sprache and its place in settings.dat, a new save follows Windows, the fonts' characters, how the tests set the language, `language_test.py`, Japanese in kana (`kana.py`, `kana_glyphs.py`, Shift-JIS file, one byte per kana)"
---

# Languages (1.14, 2026-12-28)

User: "ist es möglich alle texte auszulagern (auch die originalen) und und language picker in settings anbieten, sodass es zum
einen keinen mix mehr an sprachen gibt und man weitere sprachen unterstützen kann?"

## The game's loader

- `TextManager::Load` (0x4918C0) reads `text.csv` of the archive, then the loop over NN = 1..99 builds `text-NN.csv` (0x491A96, format
  `%s-%02d.%s`), parses it if it exists (0x491B0F -> 0x491480) and ends at `cmp eax,64h` (0x491C7E). The patch has these three places:
  the loop has 3 passes, and numbered files are not read any more. So a `text-20.csv` of an older patch cannot mix in.
- It is called at every change between menu and race, and it can be called again at any time: the row *Sprache* does.
- The parser: `#` starts a comment line, `"` toggles quoting, `""` is a quotation mark, `;` ends the text, a line has at most 9999 bytes.
  The texts are a `map<int, string>` at the manager's +4 (`language_test.texts_of` reads all of it).
- The archives (German, English) have the same 189 ids. 23 ids are no words (`GAME_NO_TEXT`) and in no file.

## The three passes (`payload/language.py`)

1. The chosen file only as a probe: is text 203 the same as in the archive? Then `km_langkeep` = 1, and the game's own texts
   (`LANG_OWN`, a bit per id; the credits too) stay the original ones.
2. `text-en.csv`: nothing can be missing.
3. The chosen file (not for English). `lang_filter` drops an id that English does not have and a text with other placeholders (`lang_sig`), which
   `printf` would read from the wrong arguments.

## The setting

- `LANG_MARK` = gp+0x2BE8 (file 0x2BE4), behind `TP_SET`, before `ACH_MIX` (the Mix presets of an achievement): low word the two letters (`en` = 0x656E), high word `LG`. Any other high word: no
  choice yet, then Windows (GetLocaleInfoA, `LOCALE_SISO639LANGNAME`), if it has a file, else English. An old save has 120.0f there (the default of the
  unused entry), not 0.
- The row is item `OPTIONS_ITEM_LANG` (7), the first of the group *Spiel*. The items behind it moved by one: tests use `P.OPTIONS_ITEM_*`.
- `lang_step`: FindFirstFileA over `text-??.csv`, only two small letters; the next one in the order German, English, then the alphabet of the languages' own names
  (`lang_key`: text 1399 of each file, lstrcmpiA; last the names that start with two bytes >= 0x80, another script: Japanese, a player's Russian). The row goes round (47ce6e7): when none lies in the direction, the one furthest on the other side.

## The texts

- **Never copy the wording of the game's `text.csv`** into git. `game_texts.py` has the patch's own words. Many single words are the same
  (*Zurück*, *Rennmodus*), because there is only one word for them.
- Texts that are one sentence of the patch in several places (*Du hast die … freigeschaltet!*, the places, the lap times) are computed.
- A new text goes into both languages of `TEXTS` and into `lang/*.py`; `test_language.py` finds a missing one, other placeholders, characters that the fonts lack.
- The game's fonts lack accented capitals except É and Î, `¿`, `ì`, `ã`, `ø`, `=`; the patch adds the letters of `font_letters.py`: `FONT_CHARS`, `HEADING_CHARS` in `text_check.py`.
- `patch_200cc.py --check-text FILE` is the check for translators (`docs/translating.md`).

## Tests

- A test game's language: `MHK2_LANG=de` or `en`, else English for the folder `game_en` and German for all others. `ghosttest.restore()` writes it into
  `settings.dat`, so the tests do not follow Windows. `gametexts.py` puts a build's files into the folder and takes them out.
- `language_test.py`: `first`, `switch`, `files`; `pages_de`, `pages_en`, then `same`.
- **Trap:** opening pages 09h.. (0Ah, 0Bh) by number is for races: the menu goes black. Championship highscores are page 19h.
- The user's folder for the English game: `deploy_build.py` copies both files. A save without a choice follows Windows (German), so the English folder needs
  *Einstellungen → Sprache* once.

## Spanish, French, Italian, Swedish (built 2026-12-28)

- **Texts:** `lang/<code>.py`. `languages.filled` puts English where a text is missing. French gets its space before a colon from `spaced()`; code that writes a raw `": "`
  in the exe (`changes.py`) has none.
- **Letters:** `payload/font_letters.py`. `font_scan` stands in for the scan of the picture (call at 0x48C1B5) and adds the glyphs behind the game's own; `font_pack` (0x48C242)
  packs with the old number for the width of the space, so German and English stay the same. The glyphs come from the player's own game at the start; no file is needed.
- **The star:** `*` is the star of the medals (a0ee981): one more drawn glyph like the kana, but for every language (`star_glyph.py`, written by `sandbox/tools/star_font.py`; `FONT_STAR`, `DRAWN` in `font_letters.py`).
- **Not read by native speakers.** Four independent proofreading passes were done by Claude.

## Japanese in kana (built 2026-12-28)

- **No further file.** The post-commit hook copies only the exe and `text-??.csv`, so the kana are in the exe: `kana_glyphs.py` (about 50 KB, run lengths, 13 steps
  without a colour), written by `sandbox/tools/kana_font.py --table` out of Dela Gothic One. `kana_draw` takes the colours from the H of each of the game's fonts.
- **Licence:** SIL OFL 1.1, no Reserved Font Name. `tools/mhk2patch/OFL.txt` is in git and in the release zip; the first lines of `text-ja.csv` name font and licence.
- **Bytes:** `text-ja.csv` is Shift-JIS (`lang.ENCODINGS`, `game_texts.text_bytes`). `kana_pack` turns it after the parser into one byte per kana from 0x82 on, 0x80 = ゛, 0x81 = ゜.
  `äöüÄÖÜßéè` stay free for typed names. Other accented letters in a typed name show as kana while the game is in Japanese; the save is not changed.
- **A voiced kana** is two bytes and one glyph (`font_find` looks at the next byte); the mark takes back its spacing (`font_width`).
- **Always loaded:** the kana are in the four menu fonts in every language (the fonts stay when the language changes): texture 1024 x 512, before 512 x 512. They are looked up only with
  `km_lang == LANG_JA`.
- **Trap:** `debug.bmp` has the same 111 characters, but is lower. The first build crashed there. `font_scan` takes only pictures of `FONT_HEIGHT` 50.
- **Texts:** `lang/ja.py`, `*word*` = orange, spaces between words; `languages.filled` adds the space behind 、 and 。. No lone `%`: write パーセント.
  No native speaker has read them.
- **Tests:** a string read from the game's memory is in kana bytes: `kana.unpack` (`language_test.shown`). `challenge_two.py`, `items_pause_look.py` and others compare
  the raw text, so with `MHK2_LANG=ja` they say FAIL at texts; use them only for pictures. `hud_look.py` needs `--exe` of the new build.
  `text_test.py` needs a sandbox game that runs.

## More languages (the check on 2026-12-28)

User: "kann die sprachauswahl auch prüfen, ob Französisch, Italienisch, Spanisch möglich sind, ggf. weitere weit verbreitete Sprachen?" and
"Japanisch wär natürlich noch cool weil ich damit gleich etwas Japanisch lernen könnte" (kana only).

- **How the game reads a font:** a PNG (8 bit RGBA) with all glyphs in a row and a text file with `charset`. The scan 0x48B1F0 splits the picture at 3 or
  more empty columns; the count must be that of the charset. 0x489EF0 packs the glyphs into a texture that grows as needed. A letter is one byte, 20h to FFh, looked up in
  the charset (0x48A2B0); without a glyph it is left out ("Resolucin"). The path strings: 0x5963A4 white, 0x59633C, 0x596370, 0x596304;
  the countdown font (0x5962CC) has only `321GO!`.
- **A font of our own** (not used: the glyphs are in the exe, see Japanese)**:** the archive wins over a loose file of the same name, but under another folder name the game reads loose files, the text one not
  encrypted. So a font per language is a small change of the path.
- **Letters with accents:** `font_accents.py` puts all letters of French, Italian, Spanish and Portuguese together from the game's glyphs, in all four colors; Spanish
  checked in the game with its output. For players it has to run in the game or the patcher, because the glyphs are the game's (never in git).
- **Outside Windows-1252:** the file names its encoding (`# encoding: windows-1250`, `text_check.encoding`); the game skips the line.
- **Kana** (as tried then; built: see Japanese)**:** 118 glyphs with ゛ and ゜ as characters of their own (a negative kerning puts them on the letter), 141 bytes are free beside A-Z, a-z, digits and signs. With a glyph
  for each voiced kana it is 170: too many. 24 short texts were on average 15 % narrower than the English ones. Shown in the game with a Windows font
  (not free: only for the trial). Free ones (SIL OFL): Dela Gothic One, M PLUS Rounded 1c, Mochiy Pop One.
- **Room:** tight are the rows on the left of *Einstellungen* (about 395 of 800), the tabs *Gegner* and *Strecke* (about 340), the item table (about 293), and the tabs of
  *Challenge*. `<scale 0.8>` in the file helps, but not in the item table.
