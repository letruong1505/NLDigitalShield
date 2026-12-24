"""Logic cai dat thuan (khong co giao dien) de test duoc tren moi may."""
import re

from . import config as C
from .rules import parse_hm

MIN_PASSWORD = 6
MAX_LIMIT = 1440
MAX_BONUS = 240
GAME_RE = re.compile(r"^[A-Za-z0-9 _.\-()]{1,80}\.exe$", re.IGNORECASE)


def parse_games(text: str) -> list:
    """Nhan danh sach ten game (moi dong hoac cach bang dau phay). Chi chap nhan dang Ten.exe."""
    items = [x.strip() for x in re.split(r"[\n,;]+", text or "") if x.strip()]
    bad = [x for x in items if not GAME_RE.match(x)]
    if bad:
        raise ValueError("Ten game khong hop le (phai dang Ten.exe): " + ", ".join(bad))
    unique = []
    for x in items:
        if x.lower() not in {u.lower() for u in unique}:
            unique.append(x)
    return unique


def parse_limit(text) -> int:
    try:
        value = int(str(text).strip())
    except ValueError:
        raise ValueError("Gioi han phai la so nguyen (phut)")
    if not 0 <= value <= MAX_LIMIT:
        raise ValueError(f"Gioi han tu 0 den {MAX_LIMIT} phut")
    return value


def parse_bonus(text) -> int:
    try:
        value = int(str(text).strip())
    except ValueError:
        raise ValueError("So phut phai la so nguyen")
    if not 1 <= value <= MAX_BONUS:
        raise ValueError(f"So phut tu 1 den {MAX_BONUS}")
    return value


def check_new_password(p1: str, p2: str) -> None:
    if p1 != p2:
        raise ValueError("Mat khau nhap lai khong khop")
    if len(p1) < MIN_PASSWORD:
        raise ValueError(f"Mat khau toi thieu {MIN_PASSWORD} ky tu")


def build_schedule(start: str, end: str) -> dict:
    """Cung mot khung gio cho ca 7 ngay. Khung qua dem (vi du 22:00-06:00) duoc phep."""
    s, e = start.strip(), end.strip()
    parse_hm(s)
    parse_hm(e)
    if s == e:
        raise ValueError("Gio bat dau va gio ket thuc khong duoc trung nhau")
    return {str(d): {"start": s, "end": e} for d in range(7)}


def apply_changes(cfg: dict, limit_text, start: str, end: str, games_text: str) -> dict:
    new = dict(cfg)
    new["daily_limit_minutes"] = parse_limit(limit_text)
    new["schedule"] = build_schedule(start, end)
    new["blocked_games"] = parse_games(games_text)
    return C.validate(new)


def first_schedule_times(cfg: dict):
    """Lay gio bat dau/ket thuc de hien thi trong giao dien (lay ngay thu Hai)."""
    rules = cfg["schedule"].get("0") or {"start": "07:00", "end": "21:00"}
    return rules["start"], rules["end"]


def parse_domains(text: str) -> list:
    """Danh sach ten mien tu o nhap (mot dong mot ten). Bo http://, duong dan va dong sai."""
    from .hostsfile import valid_domain
    out = []
    for line in (text or "").splitlines():
        d = line.strip().lower()
        for prefix in ("https://", "http://"):
            if d.startswith(prefix):
                d = d[len(prefix):]
        d = d.split("/", 1)[0].rstrip(".")
        if d.startswith("www."):
            d = d[4:]
        if not d:
            continue
        if not valid_domain(d):
            raise ValueError(f"Tên miền không hợp lệ: {line.strip()}")
        if d not in out:
            out.append(d)
    return out
