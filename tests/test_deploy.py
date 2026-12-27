"""When the post-commit hook makes a build (sandbox/tools/deploy_build.py, build_needed): only for changes under tools/."""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "sandbox", "tools"))
import deploy_build as D                                       # noqa: E402


class BuildNeeded(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo, self.old = self.tmp.name, D.paths.REPO
        D.paths.REPO = self.repo
        self.marker = os.path.join(self.repo, "deployed.txt")
        for args in (("init", "-q"), ("config", "user.name", "t"), ("config", "user.email", "t@example.com"),
                     ("config", "core.hooksPath", "none"), ("config", "commit.gpgsign", "false")):
            subprocess.run(["git", *args], cwd=self.repo, check=True)
        self.first = self.commit("tools/a.py", "1")

    def tearDown(self):
        D.paths.REPO = self.old
        self.tmp.cleanup()

    def write(self, name, text):
        path = os.path.join(self.repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def commit(self, name, text):
        self.write(name, text)
        subprocess.run(["git", "add", "--", name], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-q", "-m", name], cwd=self.repo, check=True)
        return D.git("rev-parse", "HEAD")

    def deployed(self, commit):
        with open(self.marker, "w") as f:
            f.write(commit + "\n")

    def test_unknown(self):
        self.assertTrue(D.build_needed(self.marker))
        self.deployed("0" * 40)
        self.assertTrue(D.build_needed(self.marker))

    def test_only_tools(self):
        self.deployed(self.first)
        self.commit("docs/x.md", "1")
        self.write("tools/a.py", "unfinished")                  # the work of another session
        self.commit("tests/t.py", "1")
        self.assertFalse(D.build_needed(self.marker))
        self.commit("tools/a.py", "2")
        self.assertTrue(D.build_needed(self.marker))

    def test_held_back(self):
        """A build that failed is made up for by the next commit, but not with unfinished work in tools/."""
        self.deployed(self.first)
        self.commit("tools/a.py", "2")
        self.commit("docs/x.md", "1")
        self.assertTrue(D.build_needed(self.marker))
        self.write("tools/a.py", "unfinished")
        self.assertFalse(D.build_needed(self.marker))


if __name__ == "__main__":
    unittest.main()
