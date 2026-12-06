"""Shared setup of the tests: the patcher's package on sys.path, the fixtures, the original exe."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
FIXTURES = os.path.join(ROOT, "tests", "fixtures")
SANDBOX_FIXTURES = os.path.join(ROOT, ".claude", "sandbox", "fixtures")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)


def original_exe():
    """The original MHK2-XXL.exe named in .claude/sandbox/local.json, or None (no game files on
    this PC: the tests that need it are skipped)."""
    try:
        with open(os.path.join(ROOT, ".claude", "sandbox", "local.json"), encoding="utf-8") as f:
            path = json.load(f).get("original_exe")
    except (OSError, ValueError):
        return None
    return path if path and os.path.isfile(path) else None
