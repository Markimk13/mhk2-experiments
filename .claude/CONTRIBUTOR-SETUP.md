# First setup for contributors

The repository holds no game files. A clone needs the files below from your own game, and some
tools. You do the same steps by hand or with an AI assistant.

## Build the patch

You need these two things:

- [Python 3](https://www.python.org/downloads/). The patcher needs no other packages.
- The original German `MHK2-XXL.exe`, version V1.0 (SHA-256 starts with `272bfad50336ec4c`,
  2 244 608 bytes). Nobody has tested the patch with other versions of the exe; see
  [Other versions of the exe](../docs/building.md#other-versions-of-the-exe).

Then run:

```powershell
py tools\patch_200cc.py "<original MHK2-XXL.exe>" out
```

The command writes `out\MHK2-XXL.exe` and `out\data\MK2\text-20.csv`. `--lang en` writes the
English texts.

## Set up the sandbox for tests

The test tools in `sandbox\tools\` need more files:

1. Make `.claude\sandbox\local.json`. Git ignores it. It names the game files on your PC; see
   [Rebuilding it](README.md#rebuilding-it) for the format. Only `original_exe` is required.
2. Install Visual Studio's C++ tools ("Desktop development with C++"). `setup_sandbox.py`
   needs `dumpbin.exe` for the disassembly, and the check of new patcher code needs it too.
   `ml.exe` builds the `.asm` files. `paths.py` finds both in any Visual Studio version.
3. Run `py .claude\sandbox\tools\setup_sandbox.py`. It builds `output\`, `work\`, `game\` and
   the test builds. Without `dumpbin.exe` it skips the disassembly, and `dis.py` does not work.

Some tools need more programs. You do not need them for the other tools:

| Program | Used by |
| --- | --- |
| A JDK 9 or newer | `ManagerCheck.java`, `build_manager_jar.py` (this one also needs a checkout of [mhk2_manager](https://github.com/Markimk13/mhk2_manager) next to this repository) |
| [ffmpeg](https://ffmpeg.org/) | `race_recorder.py --video` / `--audio`, `cut_video.py`, `video_scenes.py` |

## English game data (optional)

The English game has its own `data\mhk2-00.dat` (144 124 736 bytes). It has the English
`text.csv` and logo, and the V1.1 track files built in. There is no English exe. The patch
still uses the German V1.0 exe with this data file. Details:
[mhk2-public-release.md](memory/mhk2-public-release.md), "English game data".

`local.json` has no entry for this file, and `setup_sandbox.py` does not use it. To test with it:

1. Copy the folder `.claude\sandbox\game` to `.claude\sandbox\game_en`.
2. Replace `game_en\data\mhk2-00.dat` with the English file.
3. Start the tests with the environment variable `MHK2_GAME=game_en`, for example
   `$env:MHK2_GAME = "game_en"; py .claude\sandbox\tools\classtest.py v11`. With the English
   data file, this scenario checks that *V1.1-Daten* is always on.
