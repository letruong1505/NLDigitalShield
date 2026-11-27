import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shield import policy  # noqa: E402


class FakeWinreg:
    HKEY_CURRENT_USER = "HKCU"
    HKEY_LOCAL_MACHINE = "HKLM"
    REG_SZ = 1

    def __init__(self):
        self.store = {}

    def CreateKey(self, root, path):
        self.store.setdefault((root, path), {})
        return (root, path)

    def EnumValue(self, key, index):
        names = list(self.store[key].keys())
        if index >= len(names):
            raise OSError("no more data")
        return names[index], self.store[key][names[index]], self.REG_SZ

    def DeleteValue(self, key, name):
        del self.store[key][name]

    def SetValueEx(self, key, name, reserved, kind, value):
        self.store[key][name] = value

    def CloseKey(self, key):
        pass


class DohTest(unittest.TestCase):
    def test_sets_off_for_chrome_and_edge_in_hkcu(self):
        wr = FakeWinreg()
        self.assertTrue(policy.set_doh_off(wr=wr))
        for path in policy.DOH_KEYS:
            self.assertEqual(wr.store[("HKCU", path)], {"DnsOverHttpsMode": "off"})

    def test_machine_variant_uses_hklm(self):
        wr = FakeWinreg()
        policy.set_doh_off(wr=wr, root_name="HKEY_LOCAL_MACHINE")
        self.assertIn(("HKLM", policy.DOH_KEYS[0]), wr.store)
        self.assertNotIn(("HKCU", policy.DOH_KEYS[0]), wr.store)

    def test_non_windows_without_fake_is_noop(self):
        if sys.platform == "win32":
            self.skipTest("chi kiem tren may khong phai Windows")
        self.assertFalse(policy.set_doh_off())


if __name__ == "__main__":
    unittest.main()
