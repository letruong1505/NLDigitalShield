import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import config as C  # noqa: E402
from shield import screenshot as S  # noqa: E402

SECRET_TOKEN = "123456:SECRET-TOKEN-VALUE"


class ConfigFileTest(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            S.save_config(d, " " + SECRET_TOKEN + " ", " 987 ")
            self.assertEqual(S.load_config(d), {"token": SECRET_TOKEN, "chat_id": "987"})

    def test_missing_or_incomplete_returns_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(S.load_config(d))
            with open(os.path.join(d, S.CONFIG_FILE), "w", encoding="utf-8") as f:
                json.dump({"token": SECRET_TOKEN}, f)
            self.assertIsNone(S.load_config(d))


class ValidationTest(unittest.TestCase):
    def test_defaults_are_valid(self):
        cfg = C.load("/nonexistent/c.json")
        self.assertEqual(cfg["screenshot_every_minutes"], 5)
        self.assertEqual(cfg["screenshot_games"], [])

    def test_interval_bounds(self):
        cfg = C.load("/nonexistent/c.json")
        cfg["screenshot_every_minutes"] = 0
        with self.assertRaises(ValueError):
            C.validate(cfg)
        cfg["screenshot_every_minutes"] = 61
        with self.assertRaises(ValueError):
            C.validate(cfg)

    def test_games_must_be_list_of_strings(self):
        cfg = C.load("/nonexistent/c.json")
        cfg["screenshot_games"] = "roblox.exe"
        with self.assertRaises(ValueError):
            C.validate(cfg)


class MultipartTest(unittest.TestCase):
    def test_body_contains_fields_and_photo(self):
        body, ctype = S._multipart({"chat_id": "987", "caption": "hi"}, "shot.jpg", b"JPEGDATA")
        self.assertTrue(ctype.startswith("multipart/form-data; boundary="))
        boundary = ctype.split("boundary=")[1].encode()
        self.assertIn(b'name="chat_id"\r\n\r\n987', body)
        self.assertIn(b'name="caption"\r\n\r\nhi', body)
        self.assertIn(b'name="photo"; filename="shot.jpg"', body)
        self.assertIn(b"JPEGDATA", body)
        self.assertTrue(body.rstrip().endswith(b"--" + boundary + b"--"))


class SendTest(unittest.TestCase):
    def test_success_returns_true(self):
        resp = mock.MagicMock(status=200)
        resp.__enter__.return_value = resp
        with mock.patch("urllib.request.urlopen", return_value=resp) as op:
            self.assertTrue(S.send_photo(SECRET_TOKEN, "987", b"x", "cap"))
            req = op.call_args[0][0]
            self.assertIn(SECRET_TOKEN, req.full_url)

    def test_http_error_does_not_leak_token_into_log(self):
        url = S.API.format(token=SECRET_TOKEN)
        err = urllib.error.HTTPError(url, 401, "Unauthorized", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertLogs(level="WARNING") as logs:
                self.assertFalse(S.send_photo(SECRET_TOKEN, "987", b"x", "cap"))
        self.assertIn("401", "\n".join(logs.output))
        self.assertNotIn(SECRET_TOKEN, "\n".join(logs.output))

    def test_network_error_returns_false(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertLogs(level="WARNING"):
                self.assertFalse(S.send_photo(SECRET_TOKEN, "987", b"x", "cap"))


class SnapAndSendTest(unittest.TestCase):
    def test_no_config_does_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(S, "capture_jpeg") as cap:
                self.assertFalse(S.snap_and_send(d, "cap"))
                cap.assert_not_called()

    def test_sends_captured_image(self):
        with tempfile.TemporaryDirectory() as d:
            S.save_config(d, SECRET_TOKEN, "987")
            with mock.patch.object(S, "capture_jpeg", return_value=b"IMG"), \
                    mock.patch.object(S, "send_photo", return_value=True) as sp:
                self.assertTrue(S.snap_and_send(d, "cap"))
                sp.assert_called_once_with(SECRET_TOKEN, "987", b"IMG", "cap")


class GameRunningTest(unittest.TestCase):
    def test_empty_list_is_false(self):
        self.assertFalse(S.game_running([]))

    def test_matches_process_name_case_insensitive(self):
        fake = mock.MagicMock()
        fake.info = {"name": "Roblox.EXE"}
        with mock.patch("psutil.process_iter", return_value=[fake]):
            self.assertTrue(S.game_running(["roblox.exe"]))
            self.assertFalse(S.game_running(["minecraft.exe"]))


if __name__ == "__main__":
    unittest.main()
