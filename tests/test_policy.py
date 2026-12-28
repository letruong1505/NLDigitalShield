import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import blocklist  # noqa: E402
from shield import config as C  # noqa: E402
from shield import platform_win as W  # noqa: E402
from shield import policy  # noqa: E402


class FakeWinreg:
    """Gia lap winreg de test tren Linux: luu gia tri theo (hive, duong dan)."""
    HKEY_CURRENT_USER = "HKCU"
    HKEY_LOCAL_MACHINE = "HKLM"
    REG_SZ = 1

    def __init__(self):
        self.store = {}

    def CreateKey(self, root, path):
        self.store.setdefault((root, path), {})
        return (root, path)

    def EnumValue(self, key, index):
        values = self.store[key]
        names = list(values.keys())
        if index >= len(names):
            raise OSError("no more data")
        return names[index], values[names[index]], self.REG_SZ

    def DeleteValue(self, key, name):
        del self.store[key][name]

    def SetValueEx(self, key, name, reserved, kind, value):
        self.store[key][name] = value

    def CloseKey(self, key):
        pass


class PolicyTest(unittest.TestCase):
    def test_writes_both_browsers_and_numbers_entries(self):
        wr = FakeWinreg()
        policy.sync_user(["youtube.com", "a.com"], wr=wr)
        chrome = wr.store[("HKCU", policy.CHROME_KEY)]
        edge = wr.store[("HKCU", policy.EDGE_KEY)]
        self.assertEqual(chrome, {"1": "youtube.com", "2": "a.com"})
        self.assertEqual(edge, chrome)

    def test_resync_replaces_old_entries(self):
        wr = FakeWinreg()
        policy.sync_user(["a.com", "b.com", "c.com"], wr=wr)
        policy.sync_user(["x.com"], wr=wr)
        self.assertEqual(wr.store[("HKCU", policy.CHROME_KEY)], {"1": "x.com"})

    def test_empty_list_clears(self):
        wr = FakeWinreg()
        policy.sync_user(["a.com"], wr=wr)
        policy.sync_user([], wr=wr)
        self.assertEqual(wr.store[("HKCU", policy.CHROME_KEY)], {})

    def test_machine_policy_uses_hklm(self):
        wr = FakeWinreg()
        policy.sync_machine(["youtube.com"], wr=wr)
        self.assertIn(("HKLM", policy.CHROME_KEY), wr.store)
        self.assertNotIn(("HKCU", policy.CHROME_KEY), wr.store)

    def test_non_windows_without_fake_is_noop(self):
        if sys.platform == "win32":
            self.skipTest("chi kiem tren may khong phai Windows")
        self.assertFalse(policy.sync_user(["a.com"]))


class BlocklistTest(unittest.TestCase):
    def test_youtube_and_gambling_included_by_default(self):
        with tempfile.TemporaryDirectory() as d:
            doms = blocklist.domains_for(C.load("/nonexistent/c.json"), d)
            self.assertIn("youtube.com", doms)
            self.assertIn("youtu.be", doms)
            self.assertLessEqual(len(doms), blocklist.MAX_POLICY_ENTRIES)
            self.assertEqual(len(doms), blocklist.MAX_POLICY_ENTRIES)
            self.assertGreater(blocklist.total_available(C.load("/nonexistent/c.json"), d), 4000)

    def test_youtube_survives_the_cap(self):
        with tempfile.TemporaryDirectory() as d:
            doms = blocklist.domains_for(C.load("/nonexistent/c.json"), d)
            self.assertEqual(doms[:3], ["youtube.com", "youtu.be", "youtube-nocookie.com"])

    def test_shorts_only_mode_keeps_youtube_open(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = C.load("/nonexistent/c.json")
            cfg["block_youtube"] = False
            cfg["block_gambling"] = False
            cfg["block_shorts"] = True
            doms = blocklist.domains_for(cfg, d)
            self.assertIn("youtube.com/shorts", doms)
            self.assertNotIn("youtube.com", doms)
            self.assertNotIn("youtu.be", doms)

    def test_full_block_already_covers_shorts(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = C.load("/nonexistent/c.json")
            cfg["block_gambling"] = False
            doms = blocklist.domains_for(cfg, d)
            self.assertIn("youtube.com", doms)
            self.assertNotIn("youtube.com/shorts", doms)

    def test_switches_disable_each_source(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = C.load("/nonexistent/c.json")
            cfg["block_youtube"] = False
            cfg["block_shorts"] = False
            cfg["block_gambling"] = False
            cfg["block_adult"] = False  # v1.5: nhom nguoi lon bat mac dinh
            self.assertEqual(blocklist.domains_for(cfg, d), [])

    def test_extra_file_is_merged_and_deduplicated(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "extra_blocklist.txt"), "w", encoding="utf-8") as f:
                f.write("# ghi chu\nYouTube.com\nexample.com\n")
            cfg = C.load("/nonexistent/c.json")
            cfg["block_gambling"] = False
            doms = blocklist.domains_for(cfg, d)
            self.assertEqual(doms.count("youtube.com"), 1)
            self.assertIn("example.com", doms)
            self.assertNotIn("# ghi chu", doms)


class NotificationTest(unittest.TestCase):
    def test_balloon_script_escapes_quotes(self):
        s = W.balloon_script("Nam Linh", "Con 5 phut, can 'gap'")
        self.assertIn("ShowBalloonTip", s)
        self.assertIn("Con 5 phut, can ''gap''", s)

    def test_config_rejects_non_bool_switch(self):
        cfg = C.load("/nonexistent/c.json")
        cfg["block_youtube"] = "yes"
        with self.assertRaises(ValueError):
            C.validate(cfg)


if __name__ == "__main__":
    unittest.main()
