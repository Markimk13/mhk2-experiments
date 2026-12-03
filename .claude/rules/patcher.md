---
paths:
  - "tools/patch_200cc.py"
  - ".claude/sandbox/tools/*.asm"
---

# Patcher rules

- Every patch site checks the original bytes. New code is position independent and may not
  overlap a relocation. Compare every new instruction with dumpbin's disassembly before the exe
  is used: skill [patch-check](../skills/patch-check/SKILL.md).
- Menu layout: text keeps clear space to lines, buttons and other text, about as much as the
  game's own pages (≥ 20 units of 800 x 600 between a text and a line, buttons evenly spaced).
  A label's y is its top, and a text with `<br>` grows downward. Check every changed page on a
  screenshot of a test build before showing it, in each state that changes the height (one or
  two lines, German and English).
- A button with `<scale>` needs `<marker>` tags around its text, or the menu draws its » « at
  full size and far out. Numbers: [Menu extras](../notes/mhk2-menu-extras.md), "Spacing",
  "The <marker> tag".
