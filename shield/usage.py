"""Luu thoi gian su dung theo ngay. Tu dong reset khi sang ngay moi."""
import json
import os


class UsageStore:
    def __init__(self, path: str):
        self.path = path

    def _read(self) -> dict:
        if not os.path.exists(self.path):
            return {}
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

    def today(self, day: str) -> dict:
        data = self._read()
        if data.get("date") != day:
            return {"date": day, "seconds": 0.0, "bonus_minutes": 0}
        return {
            "date": day,
            "seconds": float(data.get("seconds", 0.0)),
            "bonus_minutes": int(data.get("bonus_minutes", 0)),
        }

    def add_seconds(self, day: str, seconds: float) -> None:
        u = self.today(day)
        u["seconds"] += seconds
        self._write(u)

    def add_bonus(self, day: str, minutes: int) -> None:
        u = self.today(day)
        u["bonus_minutes"] += minutes
        self._write(u)
