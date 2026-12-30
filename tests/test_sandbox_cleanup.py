"""sandbox/tools/sandbox_cleanup.py: which pictures and race data of old test runs go."""
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sandbox", "tools"))
import sandbox_cleanup as cleanup  # noqa: E402


class BulkFiles(unittest.TestCase):
    def test_old_pictures_and_data_only(self):
        with tempfile.TemporaryDirectory() as root:
            now = time.time()
            for rel, days in (("runs/a/old.png", 3), ("runs/a/old.csv", 3), ("runs/a/new.csv", 1), ("runs/a/old.log", 3),
                              ("runs/noted/x/old.png", 3), ("runs/noted/x/old.csv", 3), ("runs/kept/old.csv", 3), ("shots/old.png", 3)):
                path = os.path.join(root, *rel.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, "w").close()
                os.utime(path, (now - days * 86400,) * 2)
            found = cleanup.bulk_files(2, ["runs/kept"], root, now, pictures=["runs/noted"])
            self.assertEqual(sorted(f[0] for f in found), ["runs/a/old.csv", "runs/a/old.png", "runs/noted/x/old.csv"])
            self.assertEqual(cleanup.bulk_files(0, [], root, now), [])

    def test_settings(self):
        self.assertEqual(cleanup.settings({"sandbox_cleanup": {"delete_after_days": 7}}), (7, [], 0))
        with self.assertRaises(ValueError):
            cleanup.settings({"sandbox_cleanup": {"bulk_after_days": -1}})


if __name__ == "__main__":
    unittest.main()
