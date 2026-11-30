---
name: mhk2-menu-extras
description: "Main menu and runtime-memory extras of patch 1.12: the update check (thread, WinINet, GitHub API, button, switch, test builds without it), the free runtime memory of the _rwdseg page and who uses which part, how tests fake a newer release and stub ShellExecuteA; the plan for saved challenges and for stats / achievements with an in-race popup (user, 2026-11-30)"
metadata:
  type: project
---

## Update check (user, 2026-11-30; built as the first of three 1.12 features)

User: "an 'update available' button on the start page that links to the github page and shows if
e.g. 1.12 is available on the releases page". Asked: every start + an options switch, default on
(the user chose it over "no switch" and "only on a button"). Later: "add a space between beenden
and the update button" -> button at y 515, version line 540 -> 552.

- The exe already imports WinINet (InternetOpenA 0x5955AC, InternetConnectA 0x5955B0,
  HttpOpenRequestA 0x595598, HttpSendRequestA 0x59559C, InternetReadFile 0x5955A0,
  InternetCloseHandle 0x5955A8), ShellExecuteA 0x595334, LoadLibraryA 0x5952F8, GetProcAddress
  0x5952FC. No CreateThread import: found with GetProcAddress(kernel32).
- `upd_start` runs from `main_build` (main menu object only); `upd_thread` GETs
  `api.github.com/repos/Markimk13/mhk2-experiments/releases/latest`, `upd_parse` finds
  `"tag_name":"v` (at about byte 1450 of the answer), compares major.minor with the patch's own
  release (PATCH_VERSION's two numbers; a -preN build counts as its coming release).
  UPD_STATE 0x885200: 0 idle, 1 asking, 2 not newer, 3 newer, 4 failed, 5 switch off, 6 test build.
- `main_update` (page_update dispatch for page 0, main menu object only) rebuilds page 0 once
  state 3 arrives (selection kept) and catches "menu select" on the button (UPD_ITEM).
- Switch: settings marker `NOUP` at gp+UPD_MARK (gp 0x2DA4, file 0x2DA0) means off. Options items
  now 7 unlock, 8 phys, 9 V1.1, 10 update, 11 Zurück (y 438 / 490). Texts 185 on, 186 off, 187 button.
- **Test builds never ask GitHub**: `pu_noinst.apply` zeroes the byte behind `MHK2UPD` in
  .mod200 (`update_check(d, on)`); jobs would otherwise send ~60 requests per run (GitHub allows
  60 per hour without a token).
- `classtest.py update`: fakes state 3 + tag "1.99", checks the button, "menu down" reaches it,
  "menu select" calls a ShellExecuteA stub (VirtualAllocEx in the game, the IAT page made
  writable with VirtualProtectEx; never open a browser in a test: it takes the focus), then one
  real request with `upd_net.exe` (tag 1.11 on 2026-11-30, state 2) and the switch off / on.
  Use `ctypes.WinDLL("kernel32")` for VirtualAllocEx: harness's kernel32 argtypes break it.

## Free runtime memory, _rwdseg page 0x885000..0x885FFF

| Range | User |
| --- | --- |
| 0x884D04..0x884FFF | test builds' slots (.data tail) |
| 0x885100..0x8851AF | challenge block CH_DATA (since 1.12 up to +ACh: CH_BEST, CH_SAVED, list page, CH_LINES_DY) |
| 0x885200..0x88521F | update check |
| 0x885404 | hide_faces counter (tests) |
| 0x885500..0x885FFF | update check: GitHub's answer (used once at startup) |

The rest is free. Check this table before taking memory for saved challenges or stats.

## Next (user, 2026-11-30, one commit each, in this order)

2. **Done (see [[mhk2-challenges]], "Saved challenges").** Save / delete challenges (random and daily), load one by seed; unlimited saves, each with best
   time and phantom; keep the current random one's best and phantom so it can be saved after the
   race; a scrollable list page like the settings page with the details of the selected one below.
3. Stats (playing time, wins, average place, medals) and achievements (championship wins per
   class, over 500 km/h, ...), plus a popup in the race when one is earned. The user wants the
   list proposed first, before code. The HUD speed hook (HUD_SPEED_HOOK) can draw the popup.
   Approved list (2026-11-30): stats as proposed plus the highest average speed with its track;
   achievements as proposed plus items used with success, harder ones (a race without hitting a
   wall, without using or being hit by an item, ...) and winning with the preset Formel 1 (or
   other presets). Popup not in the middle of the screen.
