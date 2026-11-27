"""Lien ket may con voi dien thoai phu huynh va khoa go cai dat.

- Ma lien ket: 6 so, dung 1 lan, het han sau 10 phut. Hien tren may con de phu huynh nhap.
- Khoa go: TOTP (xem totp.py). Chi kiem tra tren may con; khong gui ma di dau.
"""
import json
import os
import secrets
import time

from . import totp

DEVICE_FILE = "device.json"  # nam trong PROTECTED_FILES (chi Administrator doc duoc)
PAIR_TTL_SECONDS = 600


def load_device(data_dir: str):
    try:
        with open(os.path.join(data_dir, DEVICE_FILE), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not data.get("secret"):
        return None
    return data


# Khoa go rieng 8 ky tu (bo cac ky tu de nham: 0/O, 1/I/L). Tre phai nhap khoa nay truoc khi nhap TOTP.
KEY_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
KEY_LENGTH = 8


def new_uninstall_key() -> str:
    raw = "".join(secrets.choice(KEY_ALPHABET) for _ in range(KEY_LENGTH))
    return f"{raw[:4]}-{raw[4:]}"


def _norm_key(key: str) -> str:
    return (key or "").replace("-", "").replace(" ", "").strip().upper()


def _save(data_dir: str, data: dict) -> None:
    path = os.path.join(data_dir, DEVICE_FILE)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def ensure_device(data_dir: str, name: str) -> dict:
    """Tao khoa go neu chua co. Khoa cu duoc giu nguyen de khong mat lien ket.

    May cai tu ban cu chua co khoa go rieng: them vao, khong doi khoa TOTP.
    """
    existing = load_device(data_dir)
    if existing:
        if not existing.get("uninstall_key"):
            existing["uninstall_key"] = new_uninstall_key()
            _save(data_dir, existing)
        return existing
    data = {"name": name, "secret": totp.new_secret(), "uninstall_key": new_uninstall_key()}
    _save(data_dir, data)
    return data


def check_uninstall_key(data_dir: str, key: str) -> bool:
    """Buoc 1 de go: khoa go rieng. Thieu device.json thi khong cho."""
    dev = load_device(data_dir)
    if not dev or not dev.get("uninstall_key"):
        return False
    return secrets.compare_digest(_norm_key(dev["uninstall_key"]), _norm_key(key))


class Pairing:
    """Ma lien ket mot lan. Giu trong bo nho, het han sau PAIR_TTL_SECONDS."""

    def __init__(self):
        self.code = None
        self.expires = 0.0

    def new(self, now: float = None) -> str:
        now = time.time() if now is None else now
        self.code = f"{secrets.randbelow(10**6):06d}"
        self.expires = now + PAIR_TTL_SECONDS
        return self.code

    def consume(self, code: str, now: float = None) -> bool:
        """Dung ma nay mot lan. Sai hoac het han thi tra ve False."""
        now = time.time() if now is None else now
        if not self.code or now > self.expires:
            self.code = None
            return False
        ok = secrets.compare_digest(self.code, (code or "").strip())
        if ok:
            self.code = None  # dung 1 lan
        return ok


def uninstall_allowed(secret: str, code: str, now: float = None) -> bool:
    """Chi cho go cai dat khi nhap dung ma hien tren app phu huynh."""
    if not secret:
        return False
    return totp.verify(secret, code, now)


def check_uninstall(data_dir: str, code: str, now: float = None) -> bool:
    """Buoc 2 de go: ma TOTP. Dung cho lenh check-uninstall. Thieu device.json thi KHONG cho go."""
    dev = load_device(data_dir)
    if not dev:
        return False
    return uninstall_allowed(dev["secret"], code, now)
