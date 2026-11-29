import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import pairqr as P  # noqa: E402


class PayloadTest(unittest.TestCase):
    def test_roundtrip(self):
        text = P.build_payload("https://relay.test", "12345678", "ABCDEFGHIJKLMNOP", "K7M2-PX9Q")
        data = P.parse_payload(text)
        self.assertEqual(data["relay"], "https://relay.test")
        self.assertEqual(data["code"], "12345678")
        self.assertEqual(data["totp"], "ABCDEFGHIJKLMNOP")
        self.assertEqual(data["uk"], "K7M2-PX9Q")

    def test_rejects_other_text_and_missing_fields(self):
        for bad in ("hello", "[]", '{"v":2,"relay":"x","code":"1","totp":"a","uk":"b"}',
                    '{"v":1,"relay":"x","code":"1","totp":"","uk":"b"}', None):
            with self.assertRaises(ValueError, msg=str(bad)):
                P.parse_payload(bad)

    def test_qr_image_is_produced(self):
        try:
            import qrcode  # noqa: F401
        except ImportError:
            self.skipTest("chua cai qrcode")
        img = P.make_qr_image(P.build_payload("https://relay.test", "12345678", "A" * 16, "K7M2-PX9Q"))
        self.assertGreater(img.size[0], 100)


if __name__ == "__main__":
    unittest.main()
