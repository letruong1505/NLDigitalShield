import json
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import snapshot as SN  # noqa: E402


class CurrentAppTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.cfg = {"game_quota_minutes": 0}

    def test_fresh_app_is_reported(self):
        SN.save_current(self.dir, "chrome.exe")
        snap = SN.build(self.dir, "2026-11-29", self.cfg)
        self.assertEqual(snap["current_app"], {"name": "chrome.exe"})

    def test_empty_name_when_locked_is_not_reported(self):
        SN.save_current(self.dir, "")
        self.assertIsNone(SN.build(self.dir, "2026-11-29", self.cfg)["current_app"])

    def test_stale_app_is_not_reported(self):
        with open(os.path.join(self.dir, SN.CURRENT_FILE), "w", encoding="utf-8") as f:
            json.dump({"name": "game.exe", "at": time.time() - 3600}, f)
        self.assertIsNone(SN.build(self.dir, "2026-11-29", self.cfg)["current_app"])

    def test_missing_file_is_safe(self):
        self.assertIsNone(SN.build(self.dir, "2026-11-29", self.cfg)["current_app"])


if __name__ == "__main__":
    unittest.main()
