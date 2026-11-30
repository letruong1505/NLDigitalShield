import os
import sys
import tempfile
import unittest
from unittest import mock
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import remote as R  # noqa: E402
from shield.usage import UsageStore  # noqa: E402


class _FakeUsage:
    def __init__(self):
        self.bonus = []

    def add_bonus(self, day, minutes):
        self.bonus.append((day, minutes))


class ApplyCommandsTest(unittest.TestCase):
    def test_grant_applied_once_even_if_redelivered(self):
        usage = _FakeUsage()
        state = {"applied": []}
        cmds = [{"id": "c1", "type": "grant_minutes", "minutes": 15}]
        acks1 = R.apply_commands(cmds, state, usage, "2026-11-04", lambda: None)
        acks2 = R.apply_commands(cmds, state, usage, "2026-11-04", lambda: None)
        self.assertEqual(acks1, ["c1"])
        self.assertEqual(acks2, ["c1"])
        self.assertEqual(usage.bonus, [("2026-11-04", 15)], "khong duoc cong hai lan")

    def test_lock_now_calls_lock(self):
        called = []
        R.apply_commands([{"id": "c2", "type": "lock_now"}], {"applied": []},
                         _FakeUsage(), "2026-11-04", lambda: called.append(1))
        self.assertEqual(called, [1])

    def test_invalid_minutes_ignored_but_acked(self):
        usage = _FakeUsage()
        acks = R.apply_commands([{"id": "c3", "type": "grant_minutes", "minutes": 9999}],
                                {"applied": []}, usage, "2026-11-04", lambda: None)
        self.assertEqual(acks, ["c3"])
        self.assertEqual(usage.bonus, [])

    def test_unknown_type_acked_not_applied(self):
        usage = _FakeUsage()
        acks = R.apply_commands([{"id": "c4", "type": "wipe_disk"}],
                                {"applied": []}, usage, "2026-11-04", lambda: None)
        self.assertEqual(acks, ["c4"])
        self.assertEqual(usage.bonus, [])

    def test_applied_list_is_capped(self):
        state = {"applied": []}
        cmds = [{"id": f"x{i}", "type": "lock_now"} for i in range(R.MAX_APPLIED + 50)]
        R.apply_commands(cmds, state, _FakeUsage(), "2026-11-04", lambda: None)
        self.assertEqual(len(state["applied"]), R.MAX_APPLIED)

    def test_grant_writes_to_real_usage_store(self):
        with tempfile.TemporaryDirectory() as d:
            store = UsageStore(os.path.join(d, "usage.json"))
            R.apply_commands([{"id": "c5", "type": "grant_minutes", "minutes": 30}],
                             {"applied": []}, store, "2026-11-04", lambda: None)
            self.assertEqual(store.today("2026-11-04")["bonus_minutes"], 30)


class ConfigFileTest(unittest.TestCase):
    def test_credentials_format(self):
        c = R.new_device_credentials()
        self.assertRegex(c["device_id"], r"^dev-[a-f0-9]{12}$")
        self.assertGreaterEqual(len(c["secret"]), 32)

    def test_save_and_load_config(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "remote.json")
            R.save_config(p, {"url": "https://x.test", "device_id": "dev-000000000000", "secret": "s" * 43})
            self.assertEqual(R.load_config(p)["url"], "https://x.test")
            self.assertIsNone(R.load_config(os.path.join(d, "missing.json")))

    def test_request_minutes_validates_range(self):
        r = R.Remote("https://x.test", "dev-000000000000", "s" * 43)
        with self.assertRaises(ValueError):
            r.request_minutes(0)
        with self.assertRaises(ValueError):
            r.request_minutes(R.MAX_MINUTES + 1)


@unittest.skipUnless(os.environ.get("NLS_E2E_URL"),
                     "Dat NLS_E2E_URL va NLS_E2E_PARENT_TOKEN de chay test voi relay that/local")
class EndToEndTest(unittest.TestCase):
    """Chay khi relay dang chay (xem cloudflare/test/local-server.mjs hoac wrangler dev)."""

    def test_full_flow(self):
        base = os.environ["NLS_E2E_URL"]
        parent = os.environ["NLS_E2E_PARENT_TOKEN"]
        creds = R.new_device_credentials()
        R.register(base, parent, creds["device_id"], creds["secret"], "e2e")
        client = R.Remote(base, creds["device_id"], creds["secret"])

        client.request_minutes(15)
        req = urllib.request.Request(base + "/api/parent/devices",
                                     headers={"authorization": "Bearer " + parent})
        import json
        devices = json.loads(urllib.request.urlopen(req).read())["devices"]
        mine = [d for d in devices if d["id"] == creds["device_id"]][0]
        request_id = mine["requests"][0]["id"]

        cmd_body = json.dumps({"device_id": creds["device_id"], "type": "grant_minutes",
                               "minutes": 15, "request_id": request_id}).encode()
        urllib.request.urlopen(urllib.request.Request(
            base + "/api/parent/command", data=cmd_body, method="POST",
            headers={"authorization": "Bearer " + parent, "content-type": "application/json"}))

        commands = client.sync({"date": "2026-11-04", "used_minutes": 0, "limit_minutes": 120, "state": "ok"}, [])
        self.assertEqual([c["type"] for c in commands], ["grant_minutes"])
        after = client.sync({"date": "2026-11-04"}, [commands[0]["id"]])
        self.assertEqual(after, [])



class TotpEndpointsTest(unittest.TestCase):
    def _client(self):
        return R.Remote("https://relay.test", "dev-1", "sec")

    def test_emergency_code_uses_get_and_checks_format(self):
        with mock.patch.object(R, "_request", return_value={"code": "12345678"}) as req:
            self.assertEqual(self._client().emergency_code(), "12345678")
            self.assertEqual(req.call_args.kwargs.get("method") or req.call_args.args[-1], "GET")
        with mock.patch.object(R, "_request", return_value={"code": "12"}):
            with self.assertRaises(R.RemoteError):
                self._client().emergency_code()

    def test_totp_status(self):
        with mock.patch.object(R, "_request", return_value={"has_totp": True}):
            self.assertTrue(self._client().totp_status())

    def test_verify_uninstall_maps_403_to_false_and_429_to_error(self):
        with mock.patch.object(R, "_request", side_effect=R.RemoteError("HTTP 403", status=403)):
            self.assertFalse(self._client().verify_uninstall("123456"))
        with mock.patch.object(R, "_request", side_effect=R.RemoteError("HTTP 429", status=429)):
            with self.assertRaises(R.RemoteError) as cm:
                self._client().verify_uninstall("123456")
            self.assertEqual(cm.exception.status, 429)
        with mock.patch.object(R, "_request", return_value={"ok": True}):
            self.assertTrue(self._client().verify_uninstall("123456"))


if __name__ == "__main__":
    unittest.main()
