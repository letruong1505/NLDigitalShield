import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import gamescan as G  # noqa: E402


class SteamTest(unittest.TestCase):
    def test_reads_libraries_and_manifests(self):
        with tempfile.TemporaryDirectory() as root:
            steam = os.path.join(root, "Steam")
            lib2 = os.path.join(root, "Games2")
            os.makedirs(os.path.join(steam, "steamapps"))
            os.makedirs(os.path.join(lib2, "steamapps"))
            with open(os.path.join(steam, "steamapps", "libraryfolders.vdf"), "w", encoding="utf-8") as f:
                f.write('"libraryfolders"{ "1" { "path" "%s" } }' % lib2.replace("\\", "\\\\"))
            with open(os.path.join(lib2, "steamapps", "appmanifest_730.acf"), "w", encoding="utf-8") as f:
                f.write('"AppState"{ "name" "Counter-Strike 2" "installdir" "Counter-Strike Global Offensive" }')
            games = G.scan_steam(steam)
            self.assertEqual(len(games), 1)
            self.assertEqual(games[0]["name"], "Counter-Strike 2")
            self.assertEqual(games[0]["source"], "steam")
            self.assertTrue(games[0]["install_dir"].startswith(lib2))


class EpicTest(unittest.TestCase):
    def test_reads_item_files_and_skips_bad(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.item"), "w", encoding="utf-8") as f:
                json.dump({"DisplayName": "Fortnite", "InstallLocation": "D:/F",
                           "LaunchExecutable": "FortniteGame.exe"}, f)
            with open(os.path.join(d, "bad.item"), "w", encoding="utf-8") as f:
                f.write("{not json")
            games = G.scan_epic(d)
            self.assertEqual([g["name"] for g in games], ["Fortnite"])
            self.assertEqual(games[0]["exe"], "FortniteGame.exe")

    def test_missing_dir_returns_empty(self):
        self.assertEqual(G.scan_epic("/nonexistent/manifests"), [])


class MergeTest(unittest.TestCase):
    def test_uninstall_entries_dedupe_and_sort(self):
        entries = [{"DisplayName": "Zalo"}, {"DisplayName": "roblox"}, {"DisplayName": ""},
                   {"DisplayName": "Roblox"}]
        games = G.dedupe(G.scan_uninstall_entries(entries))
        self.assertEqual([g["name"] for g in games], ["roblox", "Zalo"])


class OnlineTest(unittest.TestCase):
    def _psutil(self, conns_by_pid):
        class NoSuch(Exception):
            pass

        class Denied(Exception):
            pass

        def Process(pid):
            m = mock.MagicMock()
            m.net_connections.return_value = conns_by_pid.get(pid, [])
            return m

        return SimpleNamespace(Process=Process, NoSuchProcess=NoSuch, AccessDenied=Denied)

    def test_known_online_name_counts(self):
        ps = self._psutil({})
        self.assertEqual(G.online_check({"roblox.exe": [], "robloxplayerbeta.exe": [1]}, ps),
                         ["robloxplayerbeta.exe"])

    def test_public_established_connection_counts(self):
        conn = SimpleNamespace(status="ESTABLISHED", raddr=SimpleNamespace(ip="34.120.10.5"))
        ps = self._psutil({7: [conn]})
        self.assertEqual(G.online_check({"mygame.exe": [7]}, ps), ["mygame.exe"])

    def test_private_or_listening_connection_does_not_count(self):
        lan = SimpleNamespace(status="ESTABLISHED", raddr=SimpleNamespace(ip="192.168.1.20"))
        listen = SimpleNamespace(status="LISTEN", raddr=None)
        ps = self._psutil({7: [lan, listen]})
        self.assertEqual(G.online_check({"mygame.exe": [7]}, ps), [])


if __name__ == "__main__":
    unittest.main()


class LooksLikeGameTest(unittest.TestCase):
    def test_steam_and_epic_are_games(self):
        self.assertTrue(G.looks_like_game({"name": "Anything", "source": "steam"}))
        self.assertTrue(G.looks_like_game({"name": "Anything", "source": "epic"}))

    def test_installed_program_needs_game_hint(self):
        self.assertTrue(G.looks_like_game({"name": "Roblox Player", "source": "installed"}))
        self.assertTrue(G.looks_like_game({"name": "Liên Quân Mobile", "source": "installed"}))
        self.assertFalse(G.looks_like_game({"name": "Google Chrome", "source": "installed"}))
        self.assertFalse(G.looks_like_game({"name": "Git", "source": "installed"}))

    def test_launchers_and_empty_names_are_not_games(self):
        self.assertFalse(G.looks_like_game({"name": "Steam", "source": "installed"}))
        self.assertFalse(G.looks_like_game({"name": "", "source": "steam"}))
