import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shield import service as SV  # noqa: E402


class LockProcessTest(unittest.TestCase):
    def test_lock_processes_listed(self):
        self.assertIn("lockapp.exe", SV.LOCK_PROCESSES)
        self.assertIn("logonui.exe", SV.LOCK_PROCESSES)


if __name__ == "__main__":
    unittest.main()
