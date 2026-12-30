[← Overview](../README.md) · [All documents](README.md)

# Building the patch yourself

## Other versions of the exe

The patch is made for one game file: the **German V1.0** from the *10 Jahre Moorhuhn* CD. Other
versions can have a different `MHK2-XXL.exe`, for example the first German release, the V1.1
update or the English version. Nobody has tested the patch with them.

To check your exe:

1. Open PowerShell in the game folder.
2. Run this command:

   ```powershell
   Get-FileHash MHK2-XXL.exe
   ```

3. Run this command:

   ```powershell
   (Get-Item MHK2-XXL.exe).Length
   ```

The patch is made for the size 2,244,608 bytes and a SHA-256 that starts with
`272bfad50336ec4c`. The patcher also shows both values when it refuses an exe.

If your exe is different:

- **Try the exe from the zip.** The exe has no game data. The tracks, karts and texts come
  from `data\mhk2-00.dat`, and from `mhk2-01.dat` with the V1.1 update. On a German game, the
  exe from the zip can work. Keep your own exe, and copy it back if something is wrong. If the
  V1.1 update came with its own exe, its changes to the exe are missing then. Its changes in
  `mhk2-01.dat` stay when you switch on *Settings → V1.1 data* (*Einstellungen → V1.1-Daten*).
- **English version:** its `data\mhk2-00.dat` works with the exe from the zip (tested
  2026-12-01). It has the same text numbers as the German one, and the V1.1 track data built in,
  so *V1.1 data* (*V1.1-Daten*) is always on there. All texts are in the language of *Settings → Language* (*Einstellungen → Sprache*). In
  English, the game's own texts stay the original ones. The English exe is not tested.
- **Tell us about it.** Open an [issue](https://github.com/Markimk13/mhk2-experiments/issues).
  Give the file size, the SHA-256 and the file version (Properties → Details). Also tell us
  where the game comes from: CD or box, edition, update, language. Do not upload the exe.

**For developers: the patch on another exe.** This is possible, but there is no switch for it.
Every patch site checks the bytes that it replaces. So the patcher never writes into an exe
that it does not know. An exe built from slightly different source code has the same code at
other addresses. Somebody must find each patch site again, and each game address that the new
code uses, and give the patcher a second set of addresses. Nobody has done this for another
build.

## Building it yourself

You can apply the patch to your own original exe instead of using the zip. You need Python 3
and no other packages.

```powershell
py tools\patch_200cc.py "<game folder>\MHK2-XXL.exe" out
```

- This writes `out\MHK2-XXL.exe` and a text file for each language: `out\data\MK2\text-de.csv`, `text-en.csv` and so on.
- The script needs the folder `tools\mhk2patch` next to it. This folder holds the patcher's code,
  and its `__init__.py` lists the modules.
- `--check-text FILE` checks the text file of a language ([Languages](translating.md#check-your-file)).
- The script accepts only the original exe. It refuses an exe that is already patched.
- It checks every byte that it replaces, and it never writes next to its input file.
- `--listing FILE` writes the added code and all patch sites into a file.
- `--factor`, `--pull`, `--factor-250` and `--pull-250` change the gearing and the pull of
  200 cc and 250 cc.

The [commands](../README.md#commands-build-the-exe-unlock-the-classes) that change
`settings.dat` use the same script: `--unlock`, `--unlock-tuning`, `--lock`, `--physics60`,
`--v11-data` and `--player-name`.

`--debug-hud on|off settings.dat` switches the debug display in the race. It shows player 1's
values and the counters of the stats, live ([How it works](how-it-works.md#stats-and-achievements)).
No menu has this switch. The game reads `settings.dat` at its start and writes it at its end, so
close the game before you use it:

```powershell
py tools\patch_200cc.py --debug-hud on settings.dat
```

The unit tests need only Python. They check the patcher's assembler, the challenge draws, the
texts and the `settings.dat` commands. With an original exe named in `sandbox\local.json`,
they also build the exe and check it:

```powershell
py -m unittest discover -s tests
```

The other test tools need more files and programs, for example the game data and Visual Studio's C++
tools. [First setup for contributors](../.claude/CONTRIBUTOR-SETUP.md) lists them.

## Release zip

```powershell
py tools\make_release.py "<game folder>\MHK2-XXL.exe" "<mhk2-01.dat of the V1.1 update>"
```

This builds the release zip into `dist\`, with the texts of all languages. The zip also gets the
V1.1 `mhk2-01.dat` as `data\mhk2-01.dat`. The script checks its SHA-256 (it starts with
`f73c0c9d811617df`). It refuses to build when `CHANGELOG.md` has no section for the release, or no *In short* line in it.
