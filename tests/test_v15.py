"""Kiem thu cac sua loi v1.5: tai khoan, nhip tim, lop he thong, hosts, chinh sach, cau hinh cho."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import accounts as A  # noqa: E402
from shield import config as C  # noqa: E402
from shield import health as H  # noqa: E402
from shield import hostsfile as HF  # noqa: E402
from shield import policy  # noqa: E402
from shield import safesearch as SS  # noqa: E402
from shield import settings as S  # noqa: E402
from shield import sysagent as SA  # noqa: E402
from test_policy import FakeWinreg  # noqa: E402


class AccountsTest(unittest.TestCase):
    def test_empty_child_user_means_monitor(self):
        self.assertTrue(A.is_child("", "anyone")[0])

    def test_display_name_and_case_and_domain_match(self):
        self.assertTrue(A.is_child("Trúc Linh", "TrucLinh")[0])
        self.assertTrue(A.is_child("MAY-NHA\\truclinh", "truclinh")[0])
        self.assertTrue(A.is_child("  TRUCLINH ", "truclinh")[0])

    def test_mismatch_gives_reason(self):
        ok, reason = A.is_child("con", "letru")
        self.assertFalse(ok)
        self.assertIn("letru", reason)
        self.assertIn("con", reason)


class HealthTest(unittest.TestCase):
    def test_all_running(self):
        now = 1000.0
        items = H.checks({"running": True, "ts": now - 10, "reason": "x"},
                         {"ts": now - 20, "hosts_entries": 50, "safe_search": True},
                         "# >>> NamLinhShield BEGIN (khong sua doan nay)\n", now)
        self.assertTrue(H.all_ok(items))

    def test_user_not_running_reason_shown(self):
        items = H.checks({"running": False, "reason": "sai tai khoan", "ts": 0}, None, "", 1000.0)
        self.assertFalse(items[0][1])
        self.assertEqual(items[0][2], "sai tai khoan")
        self.assertFalse(H.all_ok(items))

    def test_stale_heartbeats_fail(self):
        items = H.checks({"running": True, "ts": 0}, {"ts": 0}, "", 10_000.0)
        self.assertFalse(items[0][1])
        self.assertFalse(items[1][1])

    def test_write_read_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            H.write(d, H.USER_FILE, {"running": True})
            data = H.read(d, H.USER_FILE)
            self.assertTrue(data["running"])
            self.assertIn("ts", data)


class DisconnectTest(unittest.TestCase):
    SESSION = {"id": 1, "user": "con", "active": True, "unlocked": True}

    def test_ok_status_never_disconnects(self):
        self.assertEqual(SA.should_disconnect("ok", self.SESSION, True, 0, 1000, 0), (False, None))

    def test_grace_period_then_disconnect(self):
        go, since = SA.should_disconnect("limit_reached", self.SESSION, True, None, 1000, 0)
        self.assertFalse(go)
        self.assertEqual(since, 1000)
        go, since = SA.should_disconnect("limit_reached", self.SESSION, True, since, 1030, 0)
        self.assertFalse(go)
        go, since = SA.should_disconnect("limit_reached", self.SESSION, True, 1000, 1061, 0)
        self.assertTrue(go)

    def test_locked_screen_or_other_user_left_alone(self):
        locked = dict(self.SESSION, unlocked=False)
        self.assertFalse(SA.should_disconnect("outside_hours", locked, True, 0, 1000, 0)[0])
        self.assertFalse(SA.should_disconnect("outside_hours", self.SESSION, False, 0, 1000, 0)[0])
        self.assertFalse(SA.should_disconnect("outside_hours", None, True, 0, 1000, 0)[0])

    def test_cooldown(self):
        self.assertFalse(SA.should_disconnect("outside_hours", self.SESSION, True, 0, 1000, 990)[0])


class WebPlanTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.cfg = C.validate(dict(C.DEFAULT))

    def tearDown(self):
        self.dir.cleanup()

    def test_default_blocks_adult_and_safe_search(self):
        plan = SA.web_plan(self.cfg, self.dir.name, datetime(2026, 12, 24, 15, 0))
        self.assertIn("pornhub.com", plan["hosts_domains"])
        self.assertNotIn("facebook.com", plan["hosts_domains"])
        self.assertIn((SS.GOOGLE_SAFE_IP, "www.google.com"), plan["overrides"])
        self.assertIsNone(plan["allow"])

    def test_study_mode_allowlist_only_inside_window(self):
        cfg = dict(self.cfg, study_mode=True, study_start="08:00", study_end="11:00",
                   study_sites=["olm.vn", "hocmai.vn"])
        inside = SA.web_plan(cfg, self.dir.name, datetime(2026, 12, 24, 9, 0))
        outside = SA.web_plan(cfg, self.dir.name, datetime(2026, 12, 24, 12, 0))
        self.assertEqual(inside["allow"], ["olm.vn", "hocmai.vn"])
        self.assertIsNone(outside["allow"])
        self.assertNotEqual(SA.plan_signature(inside), SA.plan_signature(outside))

    def test_categories_opt_in(self):
        cfg = dict(self.cfg, block_social=True, block_game_web=True)
        plan = SA.web_plan(cfg, self.dir.name, datetime(2026, 12, 24, 15, 0))
        self.assertIn("facebook.com", plan["hosts_domains"])
        self.assertIn("roblox.com", plan["hosts_domains"])


class HostsTest(unittest.TestCase):
    def test_overrides_written_and_win_over_block(self):
        lines = HF.build_section(["google.com", "bet.com"], overrides=[(SS.GOOGLE_SAFE_IP, "www.google.com")])
        self.assertIn(f"{SS.GOOGLE_SAFE_IP} www.google.com", lines)
        self.assertNotIn("0.0.0.0 www.google.com", lines)
        self.assertIn("0.0.0.0 google.com", lines)

    def test_bad_override_ignored(self):
        lines = HF.build_section([], overrides=[("not-an-ip", "a.com"), ("1.2.3.4", "bad host")])
        self.assertEqual(lines, [HF.BEGIN, HF.END])

    def test_remove_keeps_user_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "hosts")
            with open(path, "w", encoding="utf-8") as f:
                f.write("127.0.0.1 localhost\r\n")
            HF.apply(["bet.com"], path=path)
            self.assertTrue(HF.has_section(HF.read_text(path)))
            self.assertTrue(HF.remove(path))
            text = HF.read_text(path)
            self.assertFalse(HF.has_section(text))
            self.assertIn("127.0.0.1 localhost", text)
            self.assertFalse(HF.remove(path))


class MachinePolicyTest(unittest.TestCase):
    def test_blocklist_and_safe_search(self):
        wr = FakeWinreg()
        policy.sync_machine_full(["a.com"], wr=wr)
        self.assertEqual(wr.store[("HKLM", policy.CHROME_KEY)], {"1": "a.com"})
        self.assertEqual(wr.store[("HKLM", policy.CHROME_BASE)]["ForceGoogleSafeSearch"], 1)
        self.assertEqual(wr.store[("HKLM", policy.EDGE_BASE)]["ForceBingSafeSearch"], 2)
        self.assertEqual(wr.store[("HKLM", policy.CHROME_BASE)]["DnsOverHttpsMode"], "off")

    def test_study_mode_blocks_all_but_allowlist(self):
        wr = FakeWinreg()
        policy.sync_machine_full(["a.com"], allow=["olm.vn"], wr=wr)
        self.assertEqual(wr.store[("HKLM", policy.EDGE_KEY)], {"1": "*"})
        self.assertEqual(wr.store[("HKLM", policy.ALLOW_KEYS[0])], {"1": "olm.vn"})
        policy.sync_machine_full(["a.com"], allow=None, wr=wr)
        self.assertEqual(wr.store[("HKLM", policy.ALLOW_KEYS[0])], {})

    def test_safe_search_off_removes_values(self):
        wr = FakeWinreg()
        policy.sync_machine_full([], wr=wr)
        policy.sync_machine_full([], safe_search=False, wr=wr)
        self.assertNotIn("ForceGoogleSafeSearch", wr.store[("HKLM", policy.CHROME_BASE)])

    def test_clear_all(self):
        wr = FakeWinreg()
        policy.sync_machine_full(["a.com"], wr=wr)
        policy.sync_user(["b.com"], wr=wr)
        policy.clear_all(wr=wr)
        self.assertEqual(wr.store[("HKLM", policy.CHROME_KEY)], {})
        self.assertEqual(wr.store[("HKCU", policy.CHROME_KEY)], {})
        self.assertNotIn("DnsOverHttpsMode", wr.store[("HKLM", policy.CHROME_BASE)])


class PendingConfigTest(unittest.TestCase):
    def test_queue_when_locked_then_apply(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "config.json")
            cfg = C.validate(dict(C.DEFAULT, daily_limit_minutes=90))
            real_save = C.save

            def locked(p, c):
                raise PermissionError("locked")
            C.save = locked
            try:
                self.assertEqual(C.save_or_queue(path, cfg), "queued")
            finally:
                C.save = real_save
            self.assertTrue(os.path.exists(os.path.join(d, C.PENDING_FILE)))
            self.assertTrue(C.apply_pending(d))
            self.assertEqual(C.load(path)["daily_limit_minutes"], 90)
            self.assertFalse(os.path.exists(os.path.join(d, C.PENDING_FILE)))

    def test_bad_pending_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, C.PENDING_FILE), "w") as f:
                json.dump({"daily_limit_minutes": -5}, f)
            self.assertFalse(C.apply_pending(d))
            self.assertFalse(os.path.exists(os.path.join(d, C.PENDING_FILE)))


class ParseDomainsTest(unittest.TestCase):
    def test_cleans_urls(self):
        self.assertEqual(S.parse_domains("https://www.olm.vn/bai-hoc\nhocmai.vn\n\nolm.vn"),
                         ["olm.vn", "hocmai.vn"])

    def test_rejects_garbage(self):
        with self.assertRaises(ValueError):
            S.parse_domains("khong phai ten mien")


if __name__ == "__main__":
    unittest.main()


class BlockedNamesTest(unittest.TestCase):
    def test_name_matches_without_accents_and_spaces(self):
        from shield import games
        self.assertTrue(games.name_matches("TaiXiuClub.exe", ["Tài Xỉu"]))
        self.assertTrue(games.name_matches("SUNWIN.EXE", ["sunwin"]))
        self.assertTrue(games.name_matches("go88-launcher.exe", ["Go88"]))
        self.assertFalse(games.name_matches("chrome.exe", ["Tài Xỉu"]))
        # Qua ngan thi bo qua de tranh chan nham.
        self.assertFalse(games.name_matches("game.exe", ["ga"]))
        # Tien trinh he thong khong bao gio bi dong.
        self.assertFalse(games.name_matches("explorer.exe", ["explorer"]))

    def test_policy_to_config_maps_names_and_categories(self):
        from shield import config as C, remote as R
        policy = {"daily_limit_minutes": 60, "game_quota_minutes": 0, "blocked_apps": [], "blocked_sites": ["w88.com"],
                  "block_youtube": False, "block_shorts": True, "block_gambling": True, "track_apps": True,
                  "start": "07:00", "end": "21:00", "blocked_names": ["Sunwin"], "block_social": True,
                  "safe_search": False}
        new = R.policy_to_config(dict(C.DEFAULT), policy)
        self.assertEqual(new["blocked_names"], ["Sunwin"])
        self.assertTrue(new["block_social"])
        self.assertFalse(new["safe_search"])
        self.assertTrue(new["block_adult"])  # relay khong gui thi giu nguyen
