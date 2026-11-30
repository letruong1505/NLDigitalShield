import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shield import emergency as EM  # noqa: E402

SECRET = "JBSWY3DPEHPK3PXP"


class EmergencyCodeTest(unittest.TestCase):
    def test_eight_digits(self):
        code = EM.emergency_code(SECRET, 1_700_000_000)
        self.assertEqual(len(code), 8)
        self.assertTrue(code.isdigit())

    def test_same_within_window(self):
        start = 1_700_000_100  # dau cua so 5 phut
        self.assertEqual(EM.emergency_code(SECRET, start), EM.emergency_code(SECRET, start + 299))

    def test_changes_next_window(self):
        start = 1_700_000_100
        self.assertNotEqual(EM.emergency_code(SECRET, start), EM.emergency_code(SECRET, start + 300))

    def test_seconds_left(self):
        self.assertEqual(EM.seconds_left(1_700_000_100), 300)
        self.assertEqual(EM.seconds_left(1_700_000_399), 1)

    def test_window_index(self):
        self.assertEqual(EM.window_index(1_700_000_100), EM.window_index(1_700_000_399))
        self.assertNotEqual(EM.window_index(1_700_000_399), EM.window_index(1_700_000_400))

    def test_vector_matches_android(self):
        # Gia tri nay phai khop voi Totp.emergencyCode trong app Android (test/TotpCheck.java).
        self.assertEqual(EM.emergency_code(SECRET, 1_700_000_000), "67588998")


class FakeFlow(unittest.TestCase):
    """Kiem tra logic khoa/doi ma khi khong can Windows (thay the cac ham Windows bang gia lap)."""

    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp()
        self.changes = []
        self._orig_change = EM.change_password
        self._orig_stored = EM.stored_password
        EM.change_password = lambda user, old, new: (self.changes.append(new) or True)
        EM.stored_password = lambda state: "orig"
        EM._save_state(self.dir, {"user": "con", "pw": "x", "active": False})

    def tearDown(self):
        EM.change_password = self._orig_change
        EM.stored_password = self._orig_stored

    def test_start_without_code_does_nothing(self):
        locked = []
        self.assertFalse(EM.start(self.dir, lambda t: None, 1_700_000_100, lambda: locked.append(1)))
        self.assertEqual(self.changes, [])
        self.assertEqual(locked, [])

    def test_start_then_rotate_only_on_new_window(self):
        calls = []

        def code_fn(t):
            calls.append(t)
            return EM.emergency_code(SECRET, t)

        locked = []
        self.assertTrue(EM.start(self.dir, code_fn, 1_700_000_100, lambda: locked.append(1)))
        self.assertEqual(len(locked), 1)
        EM.rotate(self.dir, code_fn, 1_700_000_200)  # cung cua so: khong goi relay
        self.assertEqual(len(calls), 1)
        EM.rotate(self.dir, code_fn, 1_700_000_400)  # cua so moi: doi ma
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(self.changes), 2)

    def test_rotate_failure_retries_next_tick(self):
        EM._save_state(self.dir, {"user": "con", "pw": "x", "active": True, "code": "11111111",
                                   "window": EM.window_index(1_700_000_100)})
        EM.rotate(self.dir, lambda t: None, 1_700_000_400)  # relay loi
        self.assertEqual(EM.load_state(self.dir)["window"], EM.window_index(1_700_000_100))
        EM.rotate(self.dir, lambda t: "22222222", 1_700_000_500)
        self.assertEqual(EM.load_state(self.dir)["code"], "22222222")


if __name__ == "__main__":
    unittest.main()
