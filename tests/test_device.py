import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import device as D  # noqa: E402
from shield import gamequota as GQ  # noqa: E402
from shield import gamescan as GS  # noqa: E402
from shield import totp as T  # noqa: E402

# Khoa test cua RFC 6238 ("12345678901234567890" ma hoa base32)
RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


class TotpTest(unittest.TestCase):
    def test_rfc6238_vector_sha1_last6(self):
        # RFC 6238: T=59 cho ma 8 so 94287082 -> 6 so cuoi la 287082
        self.assertEqual(T.code_at(RFC_SECRET, 59), "287082")

    def test_verify_accepts_current_and_neighbour_window(self):
        code = T.code_at(RFC_SECRET, 1_000_000)
        self.assertTrue(T.verify(RFC_SECRET, code, 1_000_000))
        self.assertTrue(T.verify(RFC_SECRET, T.code_at(RFC_SECRET, 1_000_000 - 30), 1_000_000))
        self.assertFalse(T.verify(RFC_SECRET, T.code_at(RFC_SECRET, 1_000_000 - 90), 1_000_000))

    def test_rejects_malformed(self):
        self.assertFalse(T.verify(RFC_SECRET, "12345", 59))
        self.assertFalse(T.verify(RFC_SECRET, "abcdef", 59))
        self.assertFalse(T.verify(RFC_SECRET, "", 59))

    def test_new_secret_is_base32_and_unique(self):
        a, b = T.new_secret(), T.new_secret()
        self.assertNotEqual(a, b)
        self.assertEqual(len(a), 32)


class DeviceTest(unittest.TestCase):
    def test_ensure_device_keeps_existing_key(self):
        with tempfile.TemporaryDirectory() as d:
            first = D.ensure_device(d, "May con 1")
            second = D.ensure_device(d, "ten khac")
            self.assertEqual(first["uninstall_key"], second["uninstall_key"])
            self.assertEqual(second["name"], "May con 1")
            self.assertNotIn("secret", second)  # may con khong giu khoa TOTP

    def test_pairing_code_single_use_and_expires(self):
        p = D.Pairing()
        code = p.new(now=1000)
        self.assertEqual(len(code), 6)
        self.assertFalse(p.consume(code, now=1000 + D.PAIR_TTL_SECONDS + 1))
        code = p.new(now=1000)
        self.assertTrue(p.consume(code, now=1001))
        self.assertFalse(p.consume(code, now=1002))

    def test_pairing_wrong_code_fails(self):
        p = D.Pairing()
        code = p.new(now=0)
        wrong = "000000" if code != "000000" else "111111"
        self.assertFalse(p.consume(wrong, now=1))



class GameQuotaTest(unittest.TestCase):
    def test_status_transitions(self):
        self.assertEqual(GQ.status(0, 3, 0)[0], "off")
        self.assertEqual(GQ.status(60, 3, 0), ("ok", 3600))
        self.assertEqual(GQ.status(60, 3, 3600 - 180)[0], "warn")
        self.assertEqual(GQ.status(60, 3, 3600)[0], "exhausted")

    def test_accumulates_per_day_and_resets_next_day(self):
        with tempfile.TemporaryDirectory() as d:
            q = GQ.GameQuota(d)
            self.assertEqual(q.add_seconds("2026-11-27", 5), 5)
            self.assertEqual(q.add_seconds("2026-11-27", 5), 10)
            self.assertEqual(q.used_seconds("2026-11-28"), 0.0)
            self.assertEqual(q.add_seconds("2026-11-28", 5), 5)


class RunningGameTest(unittest.TestCase):
    def test_matches_only_processes_inside_install_dirs(self):
        game = SimpleNamespace(pid=10, info={"name": "Game.exe"})
        game.exe = lambda: "D:\\Games\\Cool\\Game.exe"
        browser = SimpleNamespace(pid=11, info={"name": "chrome.exe"})
        browser.exe = lambda: "C:\\Program Files\\Google\\chrome.exe"
        fake = SimpleNamespace(process_iter=lambda attrs: [game, browser],
                               NoSuchProcess=Exception, AccessDenied=PermissionError)
        out = GS.running_game_procs(["D:\\Games\\Cool"], psutil_mod=fake)
        self.assertEqual(out, {"game.exe": [10]})

    def test_no_dirs_returns_empty(self):
        self.assertEqual(GS.running_game_procs([], psutil_mod=SimpleNamespace()), {})

    def test_collect_dirs_is_empty_off_windows(self):
        if sys.platform == "win32":
            self.skipTest("chi kiem tren may khong phai Windows")
        self.assertEqual(GS.collect_install_dirs(), [])


if __name__ == "__main__":
    unittest.main()


class FakeClient:
    """Gia lap relay: chi tra loi xac minh ma go cai dat va trang thai TOTP."""

    def __init__(self, ok=True, has_totp=True, error=None):
        self.ok = ok
        self.has_totp = has_totp
        self.error = error
        self.codes = []

    def verify_uninstall(self, code):
        self.codes.append(code)
        if self.error:
            raise self.error
        return self.ok

    def totp_status(self):
        if self.error:
            raise self.error
        return self.has_totp


class CheckUninstallTest(unittest.TestCase):
    def test_fails_closed_without_device(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(D.check_uninstall(d, "123456", FakeClient()))

    def test_fails_closed_without_relay(self):
        with tempfile.TemporaryDirectory() as d:
            D.ensure_device(d, "May con")
            with mock.patch.object(D.R, "client_from_config", return_value=None):
                self.assertFalse(D.check_uninstall(d, "123456"))

    def test_delegates_to_relay(self):
        with tempfile.TemporaryDirectory() as d:
            D.ensure_device(d, "May con")
            client = FakeClient(ok=True)
            self.assertTrue(D.check_uninstall(d, " 123456 ", client))
            self.assertEqual(client.codes, ["123456"])
            self.assertFalse(D.check_uninstall(d, "123456", FakeClient(ok=False)))

    def test_relay_error_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            D.ensure_device(d, "May con")
            err = D.R.RemoteError("HTTP 429", status=429)
            self.assertFalse(D.check_uninstall(d, "123456", FakeClient(error=err)))


class MigrateTotpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        with open(os.path.join(self.tmp, D.DEVICE_FILE), "w", encoding="utf-8") as f:
            json.dump({"name": "may", "uninstall_key": "ABCD-EFGH", "secret": "JBSWY3DPEHPK3PXP"}, f)

    def _stored(self):
        return D.load_device(self.tmp)

    def test_removes_local_secret_once_relay_has_it(self):
        self.assertTrue(D.migrate_totp(self.tmp, FakeClient(has_totp=True)))
        self.assertNotIn("secret", self._stored())
        self.assertEqual(self._stored()["uninstall_key"], "ABCD-EFGH")

    def test_keeps_secret_when_relay_lacks_it(self):
        self.assertFalse(D.migrate_totp(self.tmp, FakeClient(has_totp=False)))
        self.assertIn("secret", self._stored())

    def test_keeps_secret_on_network_error(self):
        err = D.R.RemoteError("loi mang")
        self.assertFalse(D.migrate_totp(self.tmp, FakeClient(error=err)))
        self.assertIn("secret", self._stored())


class UninstallKeyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_new_key_format_and_alphabet(self):
        key = D.new_uninstall_key()
        self.assertRegex(key, r"^[2-9A-HJ-KM-NP-Z]{4}-[2-9A-HJ-KM-NP-Z]{4}$")

    def test_ensure_device_creates_key(self):
        dev = D.ensure_device(self.tmp, "may")
        self.assertTrue(dev["uninstall_key"])
        again = D.ensure_device(self.tmp, "may")
        self.assertEqual(dev["uninstall_key"], again["uninstall_key"])

    def test_old_device_file_gets_key_and_keeps_existing_fields(self):
        with open(os.path.join(self.tmp, D.DEVICE_FILE), "w", encoding="utf-8") as f:
            json.dump({"name": "may"}, f)
        dev = D.ensure_device(self.tmp, "may")
        self.assertTrue(dev["uninstall_key"])
        self.assertEqual(dev["name"], "may")

    def test_check_key_accepts_normalised_input_only(self):
        dev = D.ensure_device(self.tmp, "may")
        key = dev["uninstall_key"]
        self.assertTrue(D.check_uninstall_key(self.tmp, key.lower()))
        self.assertTrue(D.check_uninstall_key(self.tmp, key.replace("-", "")))
        self.assertFalse(D.check_uninstall_key(self.tmp, "XXXX-XXXX"))
        self.assertFalse(D.check_uninstall_key(self.tmp, ""))

    def test_no_device_file_refuses(self):
        self.assertFalse(D.check_uninstall_key(self.tmp, "ABCD-EFGH"))


if __name__ == "__main__":
    unittest.main()
