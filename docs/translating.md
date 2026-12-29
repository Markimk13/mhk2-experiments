[← Overview](../README.md) · [All documents](README.md)

# Languages

The whole game is in German, English, Spanish, French, Italian, Swedish or Japanese: the texts of the patch and the game's own
ones. You can also translate the game into another language. You need only a text editor.

## Where to find it

*Main Menu → Settings → Language* (*Einstellungen → Sprache*). The change works at once.

| Setting | Values | Default | What it does |
| --- | --- | --- | --- |
| *Language* (*Sprache*) | *Deutsch*, *English*, *Español*, *Français*, *Italiano*, *Svenska*, *にほんご* (Japanese), and each language that you add | The language of Windows, or else English | Sets the language of all texts. The voices and sounds stay as they are in your game. |

If your game data is in the language that you choose, the game's own texts stay the original ones.

**Japanese for learners.** The Japanese texts have only hiragana and katakana, no kanji. Spaces between the words make them easier to read.
*にほんご* is the last value of the row, so press left once on *Deutsch* to get there. To change it back, look for
the row *ことば* (*Language*) in *せってい* (*Settings*), the third button of the main menu.

**Help with the translations.** No native speaker has read the Spanish, French, Italian, Swedish and Japanese texts yet. Did you
find a mistake or a better word? Open an [issue](https://github.com/Markimk13/mhk2-experiments/issues) and write
the number of the text and your correction. The numbers are in the file of the language, for example `data\MK2\text-fr.csv`.

## Add a language

1. Copy `data\MK2\text-en.csv` in your game folder.
2. Give the copy the name `text-xx.csv`. For `xx`, use the two letters of your language, for example `text-pt.csv` for Portuguese.
3. Open the copy in a text editor. Translate the texts.
4. Write the name of your language into text 1399, in your language: `1399;Português`.
   The languages stand in the order of these names, after German and English. A name in another script, such as Cyrillic, comes last.
5. Save the file with the encoding *ANSI* (Windows-1252), not UTF-8.
6. Start the game. Choose your language in *Settings → Language*.

You can start with a few texts. The game shows a text that your file does not have in English. If Windows has your
language, the game takes your file at its first start.

## The format

Each line is one text: its number, a semicolon, the text.

```
203;Settings
```

- **Numbers.** Do not change them. The game ignores a number that is not in `text-en.csv`.
- **Placeholders.** The game puts a number in place of `%d` and a word in place of `%s`. Others are `%u`, `%02d` and `%03u`.
  Keep all of them, in the same order. Otherwise, the game shows the English text.
- **Percent sign.** Write `%%` where the English text has `%%`.
- **Tags.** Words in `<…>` set the size, the color or the place of the text. Copy them as they are. `<br>` starts a new
  line, and you can put it where your text needs it.
- **Smaller text.** If a text is too long for its place, put it between `<scale 0.8>` and `</scale>`. 1 is the normal
  size. In a row with a colon, write `</scale>` before the colon: `<scale 0.8>Long name</scale>: %s`. If the English text
  already has a `<scale …>`, change its number.
- **Semicolons.** A semicolon ends the text. Put a text with a semicolon in quotation marks: `203;"one; two"`.
  Write `""` for one quotation mark inside.
- **Notes.** A line that starts with `#` is a note for you. The game ignores it.
- **Encoding.** A language that Windows-1252 does not have names its encoding in the first line, for example
  `# encoding: windows-1250` for Polish. Possible are `windows-1250` to `windows-1258`. The fonts of the game do not have
  the letters of these languages yet, see [below](#the-characters).
- **The credits.** Text 270 has many lines. Each line with this number is one line of the credits.

## The characters

The game's fonts have these characters:

- all letters from A to Z, the numbers, and the space
- `! $ % & / ( ) ? + ' - . , ; : < > [ ] "`
- `ä ö ü ß å æ œ ç ñ ÿ` and `à á â ã è é ê ë ì í î ï ò ó ô õ ù ú û`
- `Ä Ö Ü Å Æ Œ Ç Ñ Ÿ` and `À Á Â Ã È É Ê Ë Ì Í Î Ï Ò Ó Ô Õ Ù Ú Û`
- `¿ ¡`

The large headings also have `°`, but no `< > [ ]`.

The fonts have no other characters. For example, `ø`, `ý`, `ł`, `č` and `=` are not there, and
neither are Greek or Cyrillic letters. Use a letter without the accent instead. The character `*` shows as the star of the medals (★).

Japanese is different. The patch has its own kana for the file `text-ja.csv`, which has the encoding Shift-JIS (`# encoding: shift_jis`).
It can have hiragana, katakana, `ー 、 。 「 」 ・` and the characters above without accents, but no kanji. While the game is in Japanese, it shows an accented
letter in a name that you typed as a kana, except `ä ö ü ß é è`.

## Check your file

The patcher finds the most frequent errors. You need Python 3. Run this command in the game folder:

```powershell
py tools\patch_200cc.py --check-text data\MK2\text-pt.csv
```

It lists the texts that are missing, wrong placeholders and tags, characters that the fonts do not have, and texts that
are too long for the game. Correct these before you share the file. It does not check if a text fits on the page, so look at every page
in the game.

## Good to know

- **Length.** Try to stay as short as the English text. The names of the rows on the left side of a page have the least
  room, for example in *Settings*.
- **An older patch.** The game no longer reads `text-20.csv` and other files with a number. You can delete them.
- **Changes to a file of the patch.** An update of the patch replaces `text-de.csv`, `text-en.csv`, `text-es.csv`, `text-fr.csv`,
  `text-it.csv`, `text-sv.csv` and `text-ja.csv`. Make a copy of your changes first.
- **The race recorder.** Its window has only German and English texts.
- **Share your language.** Open an [issue](https://github.com/Markimk13/mhk2-experiments/issues) and add your file.

How the patch does it: [How it works](how-it-works.md#texts).
