"""Nothing in the patcher that nobody uses any more: constants, imports, functions."""
import ast
import collections
import io
import re
import tokenize
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "tools" / "mhk2patch"
# Unused on purpose: a name in a tuple or a range that needs its place.
KEPT = {"RT_FREE", "KEY_SEND", "UPD_IDLE", "VARS_ITEM_HEADS", "ERW_ITEM_NAME", "PAGE_"}


def names(source):
    """How often each name stands in the code (f-strings included), comments and plain strings left out."""
    count = collections.Counter()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.NAME:
            count[token.string] += 1
        elif token.type == tokenize.STRING and re.match(r"(?i)r?f", token.string):      # before Python 3.12 one token
            count.update(re.findall(r"[A-Za-z_]\w*", token.string))
    return count


class Unused(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folders = (ROOT / "tools", ROOT / "tests", ROOT / "sandbox" / "tools")
        cls.sources = {p: p.read_text(encoding="utf-8") for f in folders for p in f.rglob("*.py") if p != Path(__file__).resolve()}
        cls.count = {p: names(s) for p, s in cls.sources.items()}
        cls.total = sum(cls.count.values(), collections.Counter())
        cls.package = [p for p in cls.sources if PACKAGE in p.parents]

    def test_constants_and_functions(self):
        unused = []
        for path in self.package:
            for node in ast.parse(self.sources[path]).body:
                found = [node.name] if isinstance(node, ast.FunctionDef) else [
                    n.id for target in getattr(node, "targets", ()) for n in ast.walk(target) if isinstance(n, ast.Name)]
                unused += [f"{path.name}: {name}" for name in found if self.total[name] == 1 and name not in KEPT]
        self.assertEqual(unused, [])

    def test_imports(self):
        unused = []
        for path in self.package:
            if path.name == "__init__.py":           # they pass names on
                continue
            for node in ast.walk(ast.parse(self.sources[path])):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    unused += [f"{path.name}: {name}" for name in ((a.asname or a.name).split(".")[0] for a in node.names)
                               if name != "*" and self.count[path][name] == 1]
        self.assertEqual(unused, [])


if __name__ == "__main__":
    unittest.main()
