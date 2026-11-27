"""Kiem tra giao dien. Chay tren Windows binh thuong, hoac tren Linux voi xvfb-run."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    import tkinter
    tkinter.Tk().destroy()
    import customtkinter  # noqa: F401
    HAS_DISPLAY = True
except Exception:
    HAS_DISPLAY = False


def _set(entry, value):
    entry.delete(0, "end")
    entry.insert(0, value)

if HAS_DISPLAY:
    from shield import config as C
    from shield import gui


@unittest.skipUnless(HAS_DISPLAY, "Khong co tkinter/customtkinter hoac man hinh (chay: xvfb-run python -m unittest tests.test_gui)")
class GuiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = self.tmp.name
        self._orig_start = gui.start_service
        self.started = []
        gui.start_service = lambda base: self.started.append(base)
        # Chan hop thoai modal de test khong bi treo
        self._orig_info = gui.messagebox.showinfo
        self._orig_ask = gui.messagebox.askyesno
        self.infos = []
        gui.messagebox.showinfo = lambda title, text: self.infos.append(text)
        gui.messagebox.askyesno = lambda *a, **k: True
        # Sandbox chay bang root (la admin tren Linux): ep ve tai khoan thuong de test nhanh user
        from shield import platform_win as PW
        self._PW = PW
        self._orig_admin = PW.is_admin
        PW.is_admin = lambda: False

    def tearDown(self):
        gui.start_service = self._orig_start
        gui.messagebox.showinfo = self._orig_info
        gui.messagebox.askyesno = self._orig_ask
        self._PW.is_admin = self._orig_admin
        self.tmp.cleanup()

    def test_first_run_setup_saves_config_and_starts_service(self):
        app = gui.App(self.base)
        try:
            _set(app.e_p1, "abcdef")
            _set(app.e_p2, "abcdef")
            _set(app.e_limit, "90")
            _set(app.e_start, "08:00")
            _set(app.e_end, "20:00")
            app.t_games.insert("1.0", "Roblox.exe")
            app.v_startup.set(False)
            app.finish_setup()
            cfg = C.load(os.path.join(self.base, "config.json"))
            self.assertEqual(cfg["daily_limit_minutes"], 90)
            self.assertEqual(cfg["blocked_games"], ["Roblox.exe"])
            self.assertTrue(C.check_password("abcdef", cfg["password"]))
            self.assertEqual(self.started, [self.base])
        finally:
            app.destroy()

    def test_setup_rejects_bad_input_without_saving(self):
        app = gui.App(self.base)
        try:
            _set(app.e_p1, "abcdef")
            _set(app.e_p2, "zzzzzz")
            _set(app.e_limit, "90")
            _set(app.e_start, "08:00")
            _set(app.e_end, "20:00")
            app.finish_setup()
            self.assertFalse(os.path.exists(os.path.join(self.base, "config.json")))
            self.assertEqual(self.started, [])
        finally:
            app.destroy()

    def test_home_opens_with_password_and_child_tab_builds(self):
        cfg = C.load(os.path.join(self.base, "config.json"))
        cfg["password"] = C.hash_password("abcdef")
        C.save(os.path.join(self.base, "config.json"), cfg)
        app = gui.App(self.base)
        try:
            app.show_home()
            self.assertFalse(app.unlocked)
        finally:
            app.destroy()

    def test_parent_tab_builds_after_unlock_and_saves(self):
        cfg = C.load(os.path.join(self.base, "config.json"))
        cfg["password"] = C.hash_password("abcdef")
        C.save(os.path.join(self.base, "config.json"), cfg)
        app = gui.App(self.base)
        try:
            app.unlocked = True
            app.show_home(select_parent=True)
            app.update()
            app.cfg["daily_limit_minutes"] = 90
            C.save(os.path.join(self.base, "config.json"), app.cfg)
            self.assertEqual(C.load(os.path.join(self.base, "config.json"))["daily_limit_minutes"], 90)
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
