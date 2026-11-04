import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import config as C  # noqa: E402
from shield import settings as S  # noqa: E402
from shield import startup as SU  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_games_split_and_dedupe(self):
        self.assertEqual(S.parse_games("Roblox.exe\nminecraft.exe, Roblox.EXE;"),
                         ["Roblox.exe", "minecraft.exe"])

    def test_games_reject_paths_and_non_exe(self):
        for bad in ["C:\\Games\\a.exe", "../x.exe", "abc", "rm -rf /.exe"]:
            with self.assertRaises(ValueError, msg=bad):
                S.parse_games(bad)

    def test_empty_games_ok(self):
        self.assertEqual(S.parse_games("  \n "), [])

    def test_limit_bounds(self):
        self.assertEqual(S.parse_limit(" 90 "), 90)
        for bad in ["abc", "-1", "1441", ""]:
            with self.assertRaises(ValueError, msg=bad):
                S.parse_limit(bad)

    def test_bonus_bounds(self):
        self.assertEqual(S.parse_bonus("15"), 15)
        for bad in ["0", "241", "x"]:
            with self.assertRaises(ValueError, msg=bad):
                S.parse_bonus(bad)


class PasswordTest(unittest.TestCase):
    def test_mismatch_and_short(self):
        with self.assertRaises(ValueError):
            S.check_new_password("abcdef", "abcdeg")
        with self.assertRaises(ValueError):
            S.check_new_password("abc", "abc")
        S.check_new_password("abcdef", "abcdef")


class ScheduleTest(unittest.TestCase):
    def test_same_window_all_days(self):
        sched = S.build_schedule("07:00", "21:00")
        self.assertEqual(sorted(sched.keys()), [str(i) for i in range(7)])
        self.assertEqual(sched["3"], {"start": "07:00", "end": "21:00"})

    def test_overnight_allowed_equal_rejected(self):
        self.assertEqual(S.build_schedule("22:00", "06:00")["0"]["start"], "22:00")
        with self.assertRaises(ValueError):
            S.build_schedule("10:00", "10:00")
        with self.assertRaises(ValueError):
            S.build_schedule("25:00", "10:00")

    def test_apply_changes_end_to_end(self):
        cfg = C.load("/nonexistent/config.json")
        new = S.apply_changes(cfg, "60", "08:00", "20:00", "Roblox.exe")
        self.assertEqual(new["daily_limit_minutes"], 60)
        self.assertEqual(new["blocked_games"], ["Roblox.exe"])
        self.assertEqual(new["schedule"]["0"]["end"], "20:00")
        # cfg goc khong bi sua
        self.assertEqual(cfg["daily_limit_minutes"], 120)

    def test_apply_changes_failure_leaves_original(self):
        cfg = C.load("/nonexistent/config.json")
        with self.assertRaises(ValueError):
            S.apply_changes(cfg, "abc", "08:00", "20:00", "")
        self.assertEqual(cfg["blocked_games"], [])


class StartupTest(unittest.TestCase):
    def test_install_writes_bat_and_remove_deletes(self):
        with tempfile.TemporaryDirectory() as d:
            folder = SU.startup_folder(appdata=d)
            self.assertFalse(SU.is_installed(folder))
            path = SU.install(folder, r"C:\Program Files\NamLinh\NamLinhShield.exe", r"C:\ProgramData\NamLinhShield")
            self.assertTrue(SU.is_installed(folder))
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertIn('start "" /min "C:\\Program Files\\NamLinh\\NamLinhShield.exe" run', text)
            self.assertIn('set "NLS_DATA_DIR=C:\\ProgramData\\NamLinhShield"', text)
            self.assertTrue(SU.remove(folder))
            self.assertFalse(SU.is_installed(folder))
            self.assertFalse(SU.remove(folder))

    def test_startup_folder_path(self):
        p = SU.startup_folder(appdata="X")
        self.assertTrue(p.endswith(os.path.join("Start Menu", "Programs", "Startup")))


if __name__ == "__main__":
    unittest.main()
