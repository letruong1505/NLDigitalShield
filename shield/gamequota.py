"""Quota thoi gian choi game rieng, moi ngay mot con so phut.

Chi dem khi co tien trinh game dang chay (do gamescan.running_game_procs xac dinh).
Tong gio dung may van do usage.py quan ly song song.
"""
import json
import os

FILE = "game_usage.json"


class GameQuota:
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
            json.dump(data, f)
        os.replace(tmp, self.path)

    def used_seconds(self, day: str) -> float:
        data = self._read()
        return float(data.get("seconds", 0.0)) if data.get("date") == day else 0.0

    def add_seconds(self, day: str, seconds: float) -> float:
        """Cong them giay choi game cho ngay `day`. Tra ve tong moi."""
        data = self._read()
        if data.get("date") != day:
            data = {"date": day, "seconds": 0.0}
        data["seconds"] = float(data.get("seconds", 0.0)) + seconds
        self._write(data)
        return data["seconds"]


def status(limit_minutes: int, warn_minutes: int, used_seconds: float):
    """Tra ve (trang_thai, con_lai_giay). trang_thai: 'off' | 'ok' | 'warn' | 'exhausted'."""
    if limit_minutes <= 0:
        return "off", 0
    remaining = max(0, limit_minutes * 60 - used_seconds)
    if remaining <= 0:
        return "exhausted", 0
    if remaining <= warn_minutes * 60:
        return "warn", remaining
    return "ok", remaining
