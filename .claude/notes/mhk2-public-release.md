---
name: mhk2-public-release
description: this public repo (Markimk13/mhk2-experiments) – how the project became public, what never goes in, the release zips, English texts, the game paths in local.json, version numbers, docs, issues
---

On 2026-11-19 the user decided to share the patch on a Moorhuhn Discord server, as ready-patched
exe zips (the game's 144 MB `mhk2-00.dat` is still needed, so the exe alone is useless). From
2026-11-19 this repository (github.com/Markimk13/mhk2-experiments, MIT license, fresh history)
held the release copy of the patcher and the player docs, while the work went on in the user's
private repository. Later the user made the whole project public: the private repository's
files moved into this one, without its history (first drafted on 2026-11-22, done on
2026-11-26).

- **What moved:** the patcher (it replaced the release copy), TODO, `.claude/` (notes, skills,
  sandbox tools, fixtures). README, `docs/`, CHANGELOG, screenshots and
  `tools/make_release.py` were here already. **Not moved:** the user's game folders (records,
  phantoms, the original exe), `output/` (generated; ignored here), the private repository's
  history (it holds the game files and commits under a personal e-mail address), the private
  one-file README (this repository's README and `docs/` replace it), the issue queue and the user's local hooks
  (ignored here, see `.gitignore`).
- **Recordings** of the race recorder (`tools/race_recorder.py`, in the zip since 1.13) are never committed: `recordings/` and `sandbox/runs/` are ignored. Players attach them to issues, so a recording must hold no personal data: the race .json has game values and file names only (no player name, folder, PC name, pid or window handle), the video films only the game window without the cursor, the sound is only the game's. Keep it so when a column or a field is added.
- **Game files** are never committed (`.gitignore`: `*.exe`, `*.dat`, `output/`, `dist/`; the
  fixture `settings.dat` is the one exception). The sandbox finds them through
  `sandbox/local.json` (ignored), read by `sandbox/tools/paths.py`; on the user's
  PC it points into `mhk2-originals/` in this repository (ignored by git: the original exe,
  `data/mhk2-00.dat`, `data/source/mhk2-01.dat`), copied there on 2026-11-26 from the private
  repository's game folders, so that the private repository can be deleted after 1.10.
- **Fixtures:** `fixtures/Phantom` holds the game's 24 original phantoms (from
  `data\Phantom\source` of the user's game folder; no player name, the developers' ids).
  `fixtures/settings.dat` is the user's save of 2026-11-18 with a second player name replaced by
  "Marki13" (79 name fields of 16 bytes; the file has no checksum), and the tail of the old
  name in seven empty fields (first byte 0, at 0xA050..0xA11C) zeroed. The PC's machine id (registry
  `HKCU\Software\mhk2`, in the phantom header table at +0x28 of each entry, 168 times) is
  replaced by 32 dashes, the placeholder of the game's own phantoms (2026-11-26; the game
  refills that table from the phantom files, classtest and ghosttest pass). ghosttest.py's `main` stamps
  its phantom-3-01 in `game/` (name "Test-200", 21.55 s) because it needs a fast, named ghost.
- **Privacy checks before a commit:** no absolute paths with the user name, no machine id in a
  save or phantom, no player name
  other than "Marki13" in screenshots, fixtures or notes (never write the user's real name), commits under the GitHub noreply address
  (set in this repo's git config). `07-phantom-name.png` had the name replaced by the game's "-".
- **Release:** `py tools\make_release.py "<original exe>"` writes
  `dist\mhk2-patch-<PATCH_VERSION>.zip` (since 1.14 one zip: both language files in `data/MK2`;
  LIESMICH.txt and README.txt with the unlock and build commands;
  `tools/patch_200cc.py` with its package `tools/mhk2patch/` (since the split of 2026-12-06), so
  `py tools\patch_200cc.py --unlock settings.dat` works in the game folder).
  The user copies the release page text from a draft, `dist\release-<version>.md`
  (ignored by git). Since 1.10 (user, 2026-11-26) it links to the release's section of
  `CHANGELOG.md` at the tag; since 2026-12-02 it starts with that section's *In short* line, and
  `make_release.py` writes it; up to 1.9 it repeated the unlock and build commands, which the
  README keeps prominent (2026-11-22). The zips go to a GitHub Release, not into git. `release_check.py` (jobs group
  `release`) builds the zip with `make_release.py` and checks them; `make_release.py` refuses
  to build without a `## <release>` section in CHANGELOG.md, so that check fails on purpose
  until the first commit after a release adds the next section (the changelog grows with each
  commit since 2026-11-26).
- **Related projects** in the README (SKevo's idlemod with its Cheat Engine tables, mhk-os):
  checked on 2026-11-22, the patch took no code or knowledge from them, so
  the section is a courtesy, not a credit.
- **English** (up to 1.13; since 1.14 every text is in both languages, see [[mhk2-languages]]): `--lang en` / `TEXTS["en"]` translated only the patch's ~60 texts; the stock
  texts (menu titles, the stock pages' buttons) stay German. Since 2026-12-01 the patch's pages
  and the engine menu take *Weiter* / *Zurück* from the patch's own texts 125 / 124 (*Next* /
  *Back*); before, they used the stock 392 / 323 and showed German in the English build. The game's own `text.csv` has 383 lines
  (13 KB, `sandbox/work/txt/data/mk2/text.csv`), so a full English overlay in
  `text-20.csv` would be possible (not done). Checked on 2026-11-19: the English texts fit on
  the class menu, tuning, Kart, Welt and own-preset pages.
- **English game data** (user 2026-12-01, `mhk2-originals/data-en/mhk2-00.dat`, 144 124 736
  bytes, dated 2008; no English exe, the patch still needs the German V1.0 exe): the same 1110
  entries as the German archive; 22 differ. 19 of them are the V1.1 files of `mhk2-01.dat`
  (collision borders / drops / objects.txt of levels 1-4, 6-8), built in; only
  `level08\objects\collision_objects.dff` is still V1.0 there. Also `text.csv` (English, the
  same 189 ids as German), `config.txt` (V1.1's plus `online 0`, `dataversion 1.1`; the exe does
  not read them), `misc\fonts\textures8bit\logos.png` (English logo) and the pumpkin's
  `start.anm`. So the patch's text ids line up, and with this archive *V1.1-Daten* off is still
  V1.1 tracks (on adds the last file). Tested 2026-12-01 in the sandbox folder `game_en`
  (`MHK2_GAME=game_en`, a copy of game\ with that archive): with the build of 2026-12-01 (German texts on English
  data, so the stock texts are English): classtest menu 29/29, tt250 31/31, tttune 18/18,
  challenge_saved 59/59, challenge_flow --random 42/45 (the three fails expect stock German
  strings: *Zwei Spieler*, *Rennen wiederholen*, *Fabrik*; no patch fault), classtest v11 7 fails
  before the fix below. User then: "if the 00 already contains the v1.1 fixes, can we show that in
  the settings that the switch is always on and cannot be turned off?" -> `v11_builtin` (see
  [[mhk2-engine-classes]], V1.1 switch); classtest v11 has a branch for it (5/5 on game_en,
  18/18 on German data). The extraction found the text-id clash: 110 and 120 are
  stock (*Falsche Richtung!*, countdown *GO*); the patcher now knows the 189 stock ids
  (`STOCK_TEXT_IDS`) and refuses other overrides.
- The game built `text-NN.csv` with the format `%s-%02d.%s` (call at 0x491A96) in a loop over NN = 1 to 99. Since 1.14
  the patch's loop over the languages is there ([[mhk2-languages]]).

- **Version numbers** (user, 2026-11-22; suffix 2026-11-23: "1.10-pre2 instead of 1.9.2 ... a
  pre-suffix which is removed on release"): `PATCH_RELEASE` in the patcher is the last release
  (tag `v<release>`). `patch_version()` gives `<next release>-preN` (N = `git rev-list --count
  v<PATCH_RELEASE>..HEAD` + 1, the commit the build goes into) in a git checkout, the next
  release anywhere else; `make_release.py` always builds the release number. The version goes
  into the signature in the exe and into text 305, under the main menu's buttons. Releases so
  far: 1.8, 1.9 (2026-11-23). Until the merge the private repository counted from its own tags;
  the tags `v1.8` and `v1.9` of this repository sit on its release commits, so the count here
  starts again from there.
- **Docs** (user, 2026-11-22: "moving all details into a docs folder"; 2026-11-26: skill
  `.claude/skills/public-docs`, "make sure that also non-developers understand it"):
  `README.md` is the overview, the details are in `docs/` (one page per feature, `building.md`,
  `how-it-works.md`, `good-to-know.md`, `docs/README.md` the index), `CHANGELOG.md` has one
  section per release. Every release brings them up to date with all changes since the last one
  (user, 2026-11-24; the 1.9 sync had missed parts). Until the merge the private one-file README
  described the work in progress; what it said about 1.10 is not in `docs/` yet.
- **Issues** (user, 2026-11-22: "instead of having a TODO file, I'd like to create github issues
  in the public repo"): the open points are issues of this repository, written for players (no
  exe addresses, no links into `.claude/`). Labels: type `bug` / `feature` / `question`,
  `area: …` (classes, tuning, computer karts, phantoms & records, tracks, physics, menus), status
  `needs info`, `feedback wanted`, `help wanted`, `duplicate`, `wontfix`. Milestone per release
  (`1.10`: better computer karts #12 with sub-issues #13-15, more opponents #16, tracks #28 with
  sub-issues #29-31). Issues are closed by hand when the release is out. Issue forms in
  `.github/ISSUE_TEMPLATE/` (bug, feature; English, German welcome; blank issues off; questions go
  to the Discord server). Since 2026-11-24 the issue texts follow
  `.claude/writing-style.md`.

**How to apply:** work in this repository; commit and push only when the user says so. Before a
commit, run the privacy checks above. Related: [[mhk2-notes-live-in-repo]],
[[mhk2-user-context]], [[mhk2-engine-classes]].
