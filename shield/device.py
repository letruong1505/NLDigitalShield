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


def ensure_device(data_dir: str, name: str) -> dict:
    """Tao khoa go neu chua co. Khoa cu duoc giu nguyen de khong mat lien ket."""
    existing = load_device(data_dir)
    if existing:
        return existing
    data = {"name": name, "secret": totp.new_secret()}
    path = os.path.join(data_dir, DEVICE_FILE)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, path)
    return data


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
    """Dung cho lenh check-uninstall (goi tu trinh go cai dat). Thieu device.json thi KHONG cho go."""
    dev = load_device(data_dir)
    if not dev:
        return False
    return uninstall_allowed(dev["secret"], code, now)
