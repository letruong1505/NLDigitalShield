"""Doc/ghi cau hinh va mat khau phu huynh."""
import copy
import hashlib
import hmac
import json
import os

from .rules import parse_hm

PBKDF2_ITERATIONS = 200_000

DEFAULT = {
    "daily_limit_minutes": 120,
    "schedule": {str(i): {"start": "07:00", "end": "21:00"} for i in range(7)},
    "blocked_games": [],
    "blocked_sites": [],
    "warn_before_minutes": 5,
    "block_youtube": True,
    "block_shorts": True,
    "block_gambling": True,
    "screenshot_games": [],
    "screenshot_every_minutes": 5,
    "game_quota_minutes": 0,
    "child_user": "",
    "track_apps": True,
    "track_dns": True,
    "game_warn_minutes": 3,
    "password": None,
}


def validate(cfg: dict) -> dict:
    if not isinstance(cfg.get("daily_limit_minutes"), int) or cfg["daily_limit_minutes"] < 0:
        raise ValueError("daily_limit_minutes phai la so nguyen >= 0")
    for key in ("block_youtube", "block_shorts", "block_gambling", "track_apps", "track_dns"):
        if not isinstance(cfg.get(key), bool):
            raise ValueError(f"{key} phai la true hoac false")
    if not isinstance(cfg.get("screenshot_every_minutes"), int) or not 1 <= cfg["screenshot_every_minutes"] <= 60:
        raise ValueError("screenshot_every_minutes phai la so nguyen tu 1 den 60")
    if not isinstance(cfg.get("game_quota_minutes"), int) or not 0 <= cfg["game_quota_minutes"] <= 1440:
        raise ValueError("game_quota_minutes phai la so nguyen tu 0 den 1440 (0 = tat)")
    if not isinstance(cfg.get("game_warn_minutes"), int) or not 1 <= cfg["game_warn_minutes"] <= 10:
        raise ValueError("game_warn_minutes phai la so nguyen tu 1 den 10")
    if not isinstance(cfg.get("child_user"), str):
        raise ValueError("child_user phai la chuoi (ten tai khoan Windows cua con)")
    games = cfg.get("screenshot_games")
    if not isinstance(games, list) or not all(isinstance(g, str) for g in games):
        raise ValueError("screenshot_games phai la danh sach ten tien trinh")
    for day, rules in cfg["schedule"].items():
        if day not in {str(i) for i in range(7)}:
            raise ValueError(f"Ngay khong hop le: {day}")
        if rules is not None:
            parse_hm(rules["start"])
            parse_hm(rules["end"])
    return cfg


def load(path: str) -> dict:
    cfg = copy.deepcopy(DEFAULT)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return validate(cfg)


def save(path: str, cfg: dict) -> None:
    validate(cfg)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def hash_password(password: str) -> dict:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return {"salt": salt.hex(), "hash": dk.hex(), "iter": PBKDF2_ITERATIONS}


def check_password(password: str, stored) -> bool:
    if not stored:
        return False
    dk = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(stored["salt"]), stored["iter"]
    )
    return hmac.compare_digest(dk.hex(), stored["hash"])
