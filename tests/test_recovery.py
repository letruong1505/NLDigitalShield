import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shield import recovery as RC  # noqa: E402
from shield import remote as R  # noqa: E402


class RecoveryCodeTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def test_format_and_alphabet(self):
        code = RC.new_code()
        self.assertRegex(code, r"^[2-9A-HJ-KM-NP-Z]{4}(-[2-9A-HJ-KM-NP-Z]{4}){3}$")

    def test_issue_then_check(self):
        code = RC.issue(self.dir)
        self.assertTrue(RC.has_code(self.dir))
        self.assertTrue(RC.check(self.dir, code))
        self.assertTrue(RC.check(self.dir, code.replace("-", "").lower()))
        self.assertFalse(RC.check(self.dir, "AAAA-AAAA-AAAA-AAAA"))

    def test_new_issue_replaces_old_code(self):
        old = RC.issue(self.dir)
        new = RC.issue(self.dir)
        self.assertNotEqual(old, new)
        self.assertFalse(RC.check(self.dir, old))
        self.assertTrue(RC.check(self.dir, new))

    def test_file_stores_hash_only(self):
        code = RC.issue(self.dir)
        with open(os.path.join(self.dir, RC.RECOVERY_FILE), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn(RC.normalize(code), text)

    def test_no_file_fails_closed(self):
        self.assertFalse(RC.has_code(self.dir))
        self.assertFalse(RC.check(self.dir, "ABCD-EFGH-JKMN-PQRS"))


class ResetClientTest(unittest.TestCase):
    def _client(self):
        return R.Remote("https://relay.test", "dev-1", "sec")

    def test_request_returns_id(self):
        with mock.patch.object(R, "_request", return_value={"id": "abc", "expires_in": 600}):
            out = self._client().reset_request()
        self.assertEqual(out, {"id": "abc", "expires_in": 600})

    def test_status_uses_get_with_id(self):
        with mock.patch.object(R, "_request", return_value={"status": "approved"}) as req:
            self.assertEqual(self._client().reset_status("abc"), "approved")
        self.assertIn("?id=abc", req.call_args.args[0])

    def test_consume_409_is_false(self):
        with mock.patch.object(R, "_request", side_effect=R.RemoteError("HTTP 409", status=409)):
            self.assertFalse(self._client().reset_consume("abc"))

    def test_consume_ok(self):
        with mock.patch.object(R, "_request", return_value={"ok": True}):
            self.assertTrue(self._client().reset_consume("abc"))


if __name__ == "__main__":
    unittest.main()
