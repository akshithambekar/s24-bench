import tempfile
import unittest

from s24bench.sandbox import SandboxUnavailable, run_python
from s24bench.workspace import Workspace


class WorkspaceTests(unittest.TestCase):
    def test_snapshot_restores_hash_verified_private_files(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one, two = Workspace(first), Workspace(second)
            one.write("notes", "learned")
            saved = one.snapshot()
            two.write("notes", "other agent")
            two.restore(saved)
            self.assertEqual(two.read("notes"), "learned")
            self.assertEqual(one.read("notes"), "learned")

    def test_restore_rejects_tampering_and_escape(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Workspace(root)
            with self.assertRaises(ValueError):
                workspace.write("../secret", "x")
            with self.assertRaises(ValueError):
                workspace.restore({"files": {"memo": {"text": "changed", "sha256": "bad"}}})

    def test_computation_fails_closed_without_isolation(self):
        with self.assertRaises(SandboxUnavailable):
            run_python("print('unsafe')")


if __name__ == "__main__":
    unittest.main()
