import os
import tempfile
import unittest

from shield import blocklist
from shield import config as C
from shield import gamescan as G
from shield import games as GM
from shield import remote as R


class ExeFromIconTest(unittest.TestCase):
    def test_extracts_exe_name(self):
        self.assertEqual(G.exe_from_icon('"C:\\Program Files\\Zalo\\Zalo.exe",0'), "Zalo.exe")
        self.assertEqual(G.exe_from_icon("C:\\x\\unins000.exe"), "unins000.exe")
        self.assertEqual(G.exe_from_icon("C:\\x\\app.ico"), "")
        self.assertEqual(G.exe_from_icon(""), "")

    def test_app_entries_keep_exe(self):
        out = G.scan_uninstall_entries([{"DisplayName": "Zalo", "DisplayIcon": "C:\\Z\\Zalo.exe,0"}])
        self.assertEqual(out[0]["exe"], "Zalo.exe")


class ProtectedTest(unittest.TestCase):
    def test_protected_names_are_never_targets(self):
        self.assertIn("explorer.exe", GM.PROTECTED)
        self.assertIn("namlinhshield.exe", GM.PROTECTED)


class PolicyMappingTest(unittest.TestCase):
    POLICY = {
        "daily_limit_minutes": 90, "start": "08:00", "end": "20:30", "game_quota_minutes": 0,
        "blocked_apps": ["Roblox.exe"], "blocked_sites": ["facebook.com"],
        "block_youtube": True, "block_shorts": True, "block_gambling": True, "track_apps": True,
    }

    def test_maps_apps_and_sites(self):
        new = R.policy_to_config(dict(C.DEFAULT), self.POLICY)
        self.assertEqual(new["blocked_games"], ["Roblox.exe"])
        self.assertEqual(new["blocked_sites"], ["facebook.com"])

    def test_sites_are_in_domain_list(self):
        cfg = dict(C.DEFAULT, blocked_sites=["facebook.com"], block_gambling=False)
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("facebook.com", blocklist.domains_for(cfg, d))


if __name__ == "__main__":
    unittest.main()
