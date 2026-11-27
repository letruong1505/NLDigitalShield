import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import appusage as A  # noqa: E402
from shield import dnswatch as DW  # noqa: E402


class AppUsageTest(unittest.TestCase):
    def test_accumulates_and_sorts(self):
        with tempfile.TemporaryDirectory() as d:
            u = A.AppUsage(d)
            u.add("2026-11-27", "Chrome.exe", 30)
            u.add("2026-11-27", "chrome.exe", 30)
            u.add("2026-11-27", "Zalo.exe", 20)
            self.assertEqual(list(u.today("2026-11-27").items()),
                             [("chrome.exe", 60.0), ("zalo.exe", 20.0)])

    def test_new_day_resets(self):
        with tempfile.TemporaryDirectory() as d:
            u = A.AppUsage(d)
            u.add("2026-11-27", "a.exe", 5)
            self.assertEqual(u.today("2026-11-28"), {})
            u.add("2026-11-28", "b.exe", 7)
            self.assertEqual(u.today("2026-11-28"), {"b.exe": 7.0})


class DnsTest(unittest.TestCase):
    BLOCKED = {"youtube.com", "bet365.com", "nhacaiab.vn"}

    def test_matches_domain_and_subdomain(self):
        self.assertTrue(DW.matches("m.youtube.com", self.BLOCKED))
        self.assertTrue(DW.matches("youtube.com.", self.BLOCKED))
        self.assertTrue(DW.matches("cdn.bet365.com", self.BLOCKED))
        self.assertFalse(DW.matches("notyoutube.com", self.BLOCKED))
        self.assertFalse(DW.matches("vnexpress.net", self.BLOCKED))

    def test_parse_cache_skips_noise(self):
        text = "youtube.com\n\nCHROME-ABC\nvnexpress.net\n  \n"
        self.assertEqual(DW.parse_cache(text), ["youtube.com", "vnexpress.net"])

    def test_records_only_matches_and_counts(self):
        with tempfile.TemporaryDirectory() as d:
            h = DW.DnsHits(d)
            found = h.record("2026-11-27", ["vnexpress.net", "m.youtube.com", "bet365.com"],
                             self.BLOCKED, now="10:00")
            self.assertEqual(found, ["m.youtube.com", "bet365.com"])
            h.record("2026-11-27", ["m.youtube.com"], self.BLOCKED, now="10:05")
            data = h._read()
            self.assertEqual(set(data["hosts"]), {"m.youtube.com", "bet365.com"})
            self.assertEqual(data["hosts"]["m.youtube.com"]["count"], 2)
            self.assertNotIn("vnexpress.net", data["hosts"])


if __name__ == "__main__":
    unittest.main()
