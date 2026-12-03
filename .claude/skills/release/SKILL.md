---
name: release
description: Steps for a release of the patch (docs sync, CHANGELOG In short line, make_release.py, PATCH_RELEASE, tag, release notes). Use when the user asks to make or prepare a release.
---

# Release

- Run the checklist of the skill [public-docs](../public-docs/SKILL.md) over `README.md`,
  `docs/*.md` and `CHANGELOG.md` and fill every gap since the last release (user, 2026-11-24;
  the 1.9 sync missed parts).
- In the release's section of `CHANGELOG.md`, write the *In short* line, sort the bullets in its
  order and merge bullets that are not worth two (user, 2026-12-02).
- `make_release.py` refuses without a CHANGELOG section for the release, and it builds the
  two-digit number. Then set `PATCH_RELEASE` to it and tag the release commit `v<release>`.
- The release notes for the GitHub release page (`dist\release-<release>.md`, ignored by git)
  hold the *In short* line of the release's section in `CHANGELOG.md` and link to that section
  at the tag (user, 2026-11-26 and 2026-12-02), for example
  `https://github.com/Markimk13/mhk2-experiments/blob/v1.10/CHANGELOG.md#110`.
  `make_release.py` writes them and refuses without the *In short* line.
