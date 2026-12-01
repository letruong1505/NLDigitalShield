import hashlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from shield import updater as U

GOOD_URL = U.PUBLIC_BASE + "NamLinhShield-Setup-1.4.50.exe"


class ParseTest(unittest.TestCase):
    def test_compare_numeric_parts(self):
        self.assertTrue(U.is_newer("1.4.50", "1.4.9"))
        self.assertFalse(U.is_newer("1.4.9", "1.4.50"))
        self.assertFalse(U.is_newer("1.4.44", "1.4.44"))

    def test_invalid_version_raises(self):
        with self.assertRaises(U.UpdateError):
            U.parse_version("abc")


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class ManifestTest(unittest.TestCase):
    def _manifest(self, **over):
        data = {"version": "1.4.50", "installer": GOOD_URL, "sha256": "a" * 64}
        data.update(over)
        return json.dumps(data).encode()

    def test_valid_manifest(self):
        with mock.patch.object(U, "_open", return_value=FakeResponse(self._manifest())):
            info = U.fetch_manifest()
        self.assertEqual(info["version"], "1.4.50")

    def test_rejects_foreign_installer_host(self):
        body = self._manifest(installer="https://evil.example/setup.exe")
        with mock.patch.object(U, "_open", return_value=FakeResponse(body)):
            with self.assertRaises(U.UpdateError):
                U.fetch_manifest()

    def test_rejects_missing_hash(self):
        body = self._manifest(sha256="xyz")
        with mock.patch.object(U, "_open", return_value=FakeResponse(body)):
            with self.assertRaises(U.UpdateError):
                U.fetch_manifest()

    def test_rejects_other_manifest_url(self):
        with self.assertRaises(U.UpdateError):
            U.fetch_manifest("https://evil.example/latest.json")


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.payload = b"MZ-fake-installer" * 1000
        self.sha = hashlib.sha256(self.payload).hexdigest()

    def test_good_hash_is_kept(self):
        info = {"installer": GOOD_URL, "sha256": self.sha}
        with mock.patch.object(U, "_open", return_value=FakeResponse(self.payload)):
            path = U.download(info, self.tmp)
        self.assertTrue(os.path.exists(path))
        self.assertFalse(os.path.exists(path + ".part"))

    def test_bad_hash_is_removed(self):
        info = {"installer": GOOD_URL, "sha256": "0" * 64}
        with mock.patch.object(U, "_open", return_value=FakeResponse(self.payload)):
            with self.assertRaises(U.UpdateError):
                U.download(info, self.tmp)
        self.assertEqual(os.listdir(self.tmp), [])


class LaunchTest(unittest.TestCase):
    def test_runs_silent_detached(self):
        calls = []
        U.launch_installer("C:/x/setup.exe", "C:/x/log.txt", run=lambda a, **kw: calls.append((a, kw)))
        args, kw = calls[0]
        self.assertIn("/VERYSILENT", args)
        self.assertIn("/NORESTART", args)
        self.assertTrue(kw["creationflags"] & U.DETACHED_PROCESS)


if __name__ == "__main__":
    unittest.main()
