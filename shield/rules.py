"""Logic thuan (khong I/O) cho lich dung may va gioi han thoi gian."""
from datetime import datetime


def parse_hm(text):
    """'07:30' -> 450. Nem ValueError neu sai dinh dang."""
    h, m = text.split(":")
    h, m = int(h), int(m)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(f"Gio khong hop le: {text}")
    return h * 60 + m


def _inside(current: int, day_rules) -> bool:
    start = parse_hm(day_rules["start"])
    end = parse_hm(day_rules["end"])
    if start <= end:
        return start <= current < end
    # Khung qua dem, vi du 22:00 -> 06:00: phan dau thuoc ngay hom nay.
    return current >= start


def allowed_now(now: datetime, schedule: dict) -> bool:
    """Kiem tra gio hien tai co nam trong khung cho phep hay khong.

    Khung qua dem cua ngay hom qua can duoc tinh them vao phan sang cua hom nay.
    """
    current = now.hour * 60 + now.minute
    today = schedule.get(str(now.weekday()))
    if today and _inside(current, today):
        return True

    yesterday = schedule.get(str((now.weekday() - 1) % 7))
    if yesterday:
        start = parse_hm(yesterday["start"])
        end = parse_hm(yesterday["end"])
        if start > end and current < end:
            return True
    return False


def decide(now: datetime, cfg: dict, used_seconds: float, bonus_minutes: int = 0):
    """Tra ve (trang_thai, so_giay_con_lai).

    trang_thai: "ok" | "outside_hours" | "limit_reached"
    """
    if not allowed_now(now, cfg["schedule"]):
        return "outside_hours", 0
    limit_seconds = (cfg["daily_limit_minutes"] + bonus_minutes) * 60
    remaining = max(0, limit_seconds - used_seconds)
    if remaining <= 0:
        return "limit_reached", 0
    return "ok", remaining
