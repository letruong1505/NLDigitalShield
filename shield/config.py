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
    "blocked_names": [],  # ten game/ung dung phu huynh tu nhap; dong tien trinh co ten chua chuoi nay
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
    # v1.5: chan theo nhom va tim kiem an toan (ap o lop he thong, xem sysagent.py)
    "block_adult": True,
    "block_social": False,
    "block_video": False,
    "block_game_web": False,
    "safe_search": True,
    # Che do gio hoc: trong khung gio nay chi cho vao cac trang trong study_sites
    "study_mode": False,
    "study_start": "08:00",
    "study_end": "11:00",
    "study_sites": [],
    "password": None,
}

CATEGORY_KEYS = ("block_adult", "block_social", "block_video", "block_game_web", "safe_search", "study_mode")


def validate(cfg: dict) -> dict:
    if not isinstance(cfg.get("daily_limit_minutes"), int) or cfg["daily_limit_minutes"] < 0:
        raise ValueError("daily_limit_minutes phai la so nguyen >= 0")
    for key in ("block_youtube", "block_shorts", "block_gambling", "track_apps", "track_dns") + CATEGORY_KEYS:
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
    parse_hm(cfg.get("study_start", "08:00"))
    parse_hm(cfg.get("study_end", "11:00"))
    sites = cfg.get("study_sites")
    if not isinstance(sites, list) or not all(isinstance(x, str) for x in sites):
        raise ValueError("study_sites phai la danh sach ten mien")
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


# ---- v1.5: luu cau hinh khi config.json bi khoa (chi Administrator ghi duoc) ----
PENDING_FILE = "config_pending.json"


def save_or_queue(path: str, cfg: dict) -> str:
    """Luu config.json; neu khong co quyen ghi thi de lai file cho, lop he thong (SYSTEM) ap trong vai giay.

    Ban 1.4 bao loi o day, nen cai dat tu dien thoai va tu app khong bao gio duoc ap sau khi da
    khoa thu muc du lieu. Tra ve "saved" hoac "queued".
    """
    validate(cfg)
    try:
        save(path, cfg)
        return "saved"
    except PermissionError:
        pending = os.path.join(os.path.dirname(path), PENDING_FILE)
        tmp = pending + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, pending)
        return "queued"


def apply_pending(data_dir: str) -> bool:
    """Lop he thong goi: ap file cho vao config.json. File hong thi bo."""
    pending = os.path.join(data_dir, PENDING_FILE)
    if not os.path.exists(pending):
        return False
    try:
        with open(pending, encoding="utf-8") as f:
            new = json.load(f)
        cfg = copy.deepcopy(DEFAULT)
        cfg.update(new)
        save(os.path.join(data_dir, "config.json"), validate(cfg))
        return True
    except (OSError, ValueError, TypeError, KeyError):
        return False
    finally:
        try:
            os.remove(pending)
        except OSError:
            pass
