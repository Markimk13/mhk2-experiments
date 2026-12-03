---
name: patch-check
description: Check new or changed code in tools/patch_200cc.py against dumpbin's disassembly before the patched exe is used (tested, shown, released). Use after every change to the patcher's assembled code or to an .asm file that goes into it.
---

# Checking new patcher code

The patcher assembles its own x86 code into the section `.mod200`. Before an exe with new code
is used, compare every instruction the patcher meant to write with what dumpbin reads from the
built exe. A mismatch means the patcher's assembler encoded something else than its listing
says.

One command does it all (Git Bash, from the repository root):

```sh
sh .claude/sandbox/tools/build_check.sh [name]
```

It builds into `.claude\sandbox\builds\<name>` (default `new`) and prints the result of the
comparison. The same in three steps, in PowerShell:

```powershell
py tools\patch_200cc.py "<original exe>" .claude\sandbox\builds\new --listing .claude\sandbox\builds\new\listing.txt
```

```powershell
& "<dumpbin.exe>" /disasm /section:.mod200 .claude\sandbox\builds\new\MHK2-XXL.exe > .claude\sandbox\builds\new\mod200.dis.txt
```

```powershell
py .claude\sandbox\tools\verify_listing.py .claude\sandbox\builds\new\listing.txt .claude\sandbox\builds\new\mod200.dis.txt
```

The check passes only with 0 mismatches. The original exe is `original_exe` in
`.claude\sandbox\local.json`. `dumpbin.exe` is in Visual Studio's folder
`VC\Tools\MSVC\<version>\bin\Hostx64\x86`.

The other patcher rules (original bytes at every patch site, position independent code, no
overlap with a relocation) are in `.claude/rules/patcher.md`.
