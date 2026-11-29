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

    def test_vector_matches_android(self):
        # Gia tri nay phai khop voi Totp.emergencyCode trong app Android (test/TotpCheck.java).
        self.assertEqual(EM.emergency_code(SECRET, 1_700_000_000), "67588998")


if __name__ == "__main__":
    unittest.main()
