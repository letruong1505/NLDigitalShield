import os
import sys
import tempfile
import unittest
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import config as C  # noqa: E402
from shield import rules  # noqa: E402
from shield.usage import UsageStore  # noqa: E402


def cfg(limit=120, schedule=None):
    c = C.load("/nonexistent/config.json")
    c["daily_limit_minutes"] = limit
    if schedule is not None:
        c["schedule"] = schedule
    return c


class RulesTest(unittest.TestCase):
    def test_inside_window_with_time_left(self):
        now = datetime(2026, 11, 4, 10, 0)  # Wednesday = 2
        status, rem = rules.decide(now, cfg(120), used_seconds=600)
        self.assertEqual(status, "ok")
        self.assertEqual(rem, 120 * 60 - 600)

    def test_outside_hours(self):
        now = datetime(2026, 11, 4, 6, 59)
        self.assertEqual(rules.decide(now, cfg(), 0)[0], "outside_hours")
        now = datetime(2026, 11, 4, 21, 0)  # end is exclusive
        self.assertEqual(rules.decide(now, cfg(), 0)[0], "outside_hours")

    def test_day_not_allowed(self):
        sched = C.load("/nonexistent/config.json")["schedule"]
        sched["2"] = None
        now = datetime(2026, 11, 4, 10, 0)
        self.assertEqual(rules.decide(now, cfg(schedule=sched), 0)[0], "outside_hours")

    def test_limit_reached_and_bonus(self):
        now = datetime(2026, 11, 4, 10, 0)
        self.assertEqual(rules.decide(now, cfg(60), 3600)[0], "limit_reached")
        self.assertEqual(rules.decide(now, cfg(60), 3600, bonus_minutes=15)[0], "ok")

    def test_overnight_window_evening_and_morning(self):
        sched = C.load("/nonexistent/config.json")["schedule"]
        sched["2"] = {"start": "22:00", "end": "06:00"}  # Thu Tu (weekday 2)
        sched["3"] = None  # Thu Nam (weekday 3) khong co khung
        # Toi thu Tu: trong khung
        self.assertTrue(rules.allowed_now(datetime(2026, 11, 4, 23, 0), sched))
        # Sang thu Nam: phan sang cua khung dem thu Tu van hop le
        self.assertTrue(rules.allowed_now(datetime(2026, 11, 5, 5, 30), sched))
        # Sang thu Nam, sau 06:00 va ngay do khong co khung: khong duoc dung
        self.assertFalse(rules.allowed_now(datetime(2026, 11, 5, 6, 0), sched))
        # Giua ngay: khong duoc dung
        self.assertFalse(rules.allowed_now(datetime(2026, 11, 4, 12, 0), sched))

    def test_overnight_limit_applies(self):
        c = cfg(60)
        c["schedule"]["2"] = {"start": "22:00", "end": "06:00"}
        self.assertEqual(rules.decide(datetime(2026, 11, 4, 23, 0), c, 3600)[0], "limit_reached")

    def test_parse_hm_validates(self):
        self.assertEqual(rules.parse_hm("07:30"), 450)
        with self.assertRaises(ValueError):
            rules.parse_hm("25:00")


class ConfigTest(unittest.TestCase):
    def test_password_roundtrip(self):
        stored = C.hash_password("abc123")
        self.assertTrue(C.check_password("abc123", stored))
        self.assertFalse(C.check_password("abc124", stored))
        self.assertFalse(C.check_password("abc123", None))

    def test_validate_rejects_bad_limit(self):
        c = C.load("/nonexistent/config.json")
        c["daily_limit_minutes"] = -5
        with self.assertRaises(ValueError):
            C.validate(c)

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "config.json")
            c = C.load(p)
            c["blocked_games"] = ["Roblox.exe"]
            C.save(p, c)
            self.assertEqual(C.load(p)["blocked_games"], ["Roblox.exe"])


class UsageTest(unittest.TestCase):
    def test_accumulates_and_resets_next_day(self):
        with tempfile.TemporaryDirectory() as d:
            s = UsageStore(os.path.join(d, "usage.json"))
            s.add_seconds("2026-11-04", 5)
            s.add_seconds("2026-11-04", 5)
            s.add_bonus("2026-11-04", 10)
            u = s.today("2026-11-04")
            self.assertEqual(u["seconds"], 10)
            self.assertEqual(u["bonus_minutes"], 10)
            self.assertEqual(s.today("2026-11-05")["seconds"], 0)


if __name__ == "__main__":
    unittest.main()
