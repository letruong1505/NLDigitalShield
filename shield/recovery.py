"""Ma khoi phuc mat khau phu huynh: 16 ky tu, hien mot lan khi cai dat. May chi luu hash.

Mat khau phu huynh la mat khau mo khu vuc phu huynh tren may con (khong phai mat khau Windows cua con).
"""
import json
import os
import secrets

from . import config as C

RECOVERY_FILE = "recovery.json"  # nam trong PROTECTED_FILES (chi Administrator doc duoc)
# Bo cac ky tu de nham (0/O, 1/I/L).
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
GROUPS = 4
GROUP_LEN = 4


def new_code() -> str:
    raw = "".join(secrets.choice(ALPHABET) for _ in range(GROUPS * GROUP_LEN))
    return "-".join(raw[i:i + GROUP_LEN] for i in range(0, len(raw), GROUP_LEN))


def normalize(code: str) -> str:
    return (code or "").replace("-", "").replace(" ", "").strip().upper()


def _path(data_dir: str) -> str:
    return os.path.join(data_dir, RECOVERY_FILE)


def has_code(data_dir: str) -> bool:
    try:
        with open(_path(data_dir), encoding="utf-8") as f:
            return bool(json.load(f).get("hash"))
    except (OSError, ValueError):
        return False


def issue(data_dir: str) -> str:
    """Tao ma moi, thay ma cu. Tra ve ma de hien cho phu huynh (chi lan nay)."""
    code = new_code()
    data = C.hash_password(normalize(code))
    tmp = _path(data_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, _path(data_dir))
    return code


def check(data_dir: str, code: str) -> bool:
    try:
        with open(_path(data_dir), encoding="utf-8") as f:
            stored = json.load(f)
    except (OSError, ValueError):
        return False
    if not stored.get("hash"):
        return False
    return C.check_password(normalize(code), stored)
