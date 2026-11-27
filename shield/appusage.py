"""Thoi gian dung tung ung dung (theo ten tien trinh dang o foreground), theo ngay.

Chi ghi ten tien trinh va so giay. Khong doc noi dung cua ung dung.
"""
import json
import os

FILE = "app_usage.json"
MAX_APPS = 200  # gioi han so ung dung luu trong 1 ngay


class AppUsage:
    def __init__(self, data_dir: str):
        self.path = os.path.join(data_dir, FILE)

    def _read(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _write(self, data: dict) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, self.path)

    def add(self, day: str, app: str, seconds: float) -> None:
        data = self._read()
        if data.get("date") != day:
            data = {"date": day, "apps": {}}
        apps = data.setdefault("apps", {})
        key = (app or "unknown").lower()
        if key not in apps and len(apps) >= MAX_APPS:
            key = "khac"
        apps[key] = apps.get(key, 0.0) + seconds
        self._write(data)

    def today(self, day: str) -> dict:
        """Tra ve {ten_app: giay} cua ngay `day`, sap xep giam dan."""
        data = self._read()
        if data.get("date") != day:
            return {}
        return dict(sorted(data.get("apps", {}).items(), key=lambda kv: -kv[1]))


def foreground_process_name() -> str:
    """Ten tien trinh dang o cua so foreground (chi Windows). Tra ve '' neu khong xac dinh duoc."""
    try:
        import ctypes
        import ctypes.wintypes as wt

        import psutil
    except ImportError:
        return ""
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return ""
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name()
    except Exception:
        return ""
