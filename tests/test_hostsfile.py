import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shield import hostsfile as H  # noqa: E402


class BuildSectionTest(unittest.TestCase):
    def test_domain_and_www_and_dedupe(self):
        lines = H.build_section(["Bet365.com", "bet365.com", "www.bet365.com"])
        self.assertEqual(lines[0], H.BEGIN)
        self.assertEqual(lines[-1], H.END)
        body = lines[1:-1]
        self.assertEqual(body, ["0.0.0.0 bet365.com", "0.0.0.0 www.bet365.com"])

    def test_invalid_skipped(self):
        body = H.build_section(["ok-site.com", "bad host", "x", "-bad.com", "a..b.com"])[1:-1]
        self.assertEqual(body, ["0.0.0.0 ok-site.com", "0.0.0.0 www.ok-site.com"])


class MergeTest(unittest.TestCase):
    def test_keeps_user_lines_and_replaces_block(self):
        existing = "127.0.0.1 localhost\r\n# may nguoi dung\r\n" + "\r\n".join(
            [H.BEGIN, "0.0.0.0 old.com", H.END]) + "\r\n"
        out = H.merge(existing, H.build_section(["new.com"]))
        self.assertIn("127.0.0.1 localhost", out)
        self.assertIn("# may nguoi dung", out)
        self.assertNotIn("old.com", out)
        self.assertIn("0.0.0.0 new.com", out)
        self.assertEqual(out.count(H.BEGIN), 1)

    def test_apply_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "hosts")
            with open(path, "w", encoding="utf-8") as f:
                f.write("127.0.0.1 localhost\n")
            H.apply(["a-site.com", "b-site.net"], path)
            first = open(path, encoding="utf-8").read()
            H.apply(["a-site.com", "b-site.net"], path)
            second = open(path, encoding="utf-8").read()
            self.assertEqual(first, second)
            self.assertEqual(second.count("0.0.0.0 a-site.com"), 1)

    def test_hosts_path_default(self):
        self.assertTrue(H.hosts_path("C:\\Windows").endswith(os.path.join("drivers", "etc", "hosts")))


if __name__ == "__main__":
    unittest.main()
