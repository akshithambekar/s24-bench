import tempfile
import unittest

from s24bench.sandbox import run_python
from s24bench.workspace import Workspace


class WorkspaceTests(unittest.TestCase):
    def test_snapshot_restores_hash_verified_private_files(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one, two = Workspace(first), Workspace(second)
            one.write("notes", "learned")
            saved = one.snapshot()
            two.write("notes", "other agent")
            two.write("stale", "later state")
            with open(second + "/outside", "w", encoding="utf-8") as handle:
                handle.write("preserve")
            two.restore(saved)
            self.assertEqual(two.read("notes"), "learned")
            self.assertIsNone(two.read("stale"))
            with open(second + "/outside", encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "preserve")
            self.assertEqual(one.read("notes"), "learned")

    def test_restore_rejects_tampering_and_escape(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Workspace(root)
            with self.assertRaises(ValueError):
                workspace.write("../secret", "x")
            with self.assertRaises(ValueError):
                workspace.restore({"files": {"memo": {"text": "changed", "sha256": "bad"}}})

    def test_computation_allows_only_bounded_arithmetic(self):
        self.assertEqual(run_python("(2 + 3) * 4"), 20)
        for expression in ("__import__('os')", "2 ** 100", "1 / 0", "x + 1"):
            with self.assertRaises(ValueError):
                run_python(expression)

    def test_workspace_quota(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Workspace(root, max_bytes=3)
            workspace.write("small", "123")
            with self.assertRaises(ValueError):
                workspace.write("large", "1234")


if __name__ == "__main__":
    unittest.main()
