"""Lien ket may con voi dien thoai phu huynh va khoa go cai dat.

- Ma lien ket: 6 so, dung 1 lan, het han sau 10 phut. Hien tren may con de phu huynh nhap.
- Khoa go: gom khoa go rieng (8 ky tu, luu tren may) va ma TOTP 6 so.
  Khoa TOTP nam tren relay va app phu huynh, may con KHONG giu. Ma duoc xac minh tren relay
  (co gioi han so lan thu sai), nen go cai dat can mang.
- May cu con khoa TOTP trong device.json: phu huynh dong bo khoa len relay (qua app), sau do
  migrate_totp() xoa khoa khoi may.
"""
import json
import os
import secrets
import time

from . import remote as R

DEVICE_FILE = "device.json"  # nam trong PROTECTED_FILES (chi Administrator doc duoc)
PAIR_TTL_SECONDS = 600


def load_device(data_dir: str):
    try:
        with open(os.path.join(data_dir, DEVICE_FILE), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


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
    """Tao khoa go rieng neu chua co. Khoa cu duoc giu nguyen de khong mat lien ket."""
    existing = load_device(data_dir)
    if existing:
        if not existing.get("uninstall_key"):
            existing["uninstall_key"] = new_uninstall_key()
            _save(data_dir, existing)
        return existing
    data = {"name": name, "uninstall_key": new_uninstall_key()}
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


def check_uninstall(data_dir: str, code: str, client=None) -> bool:
    """Buoc 2 de go: ma TOTP, xac minh tren relay. Thieu device.json hoac chua ghep thi KHONG cho go."""
    if not load_device(data_dir):
        return False
    client = client or R.client_from_config(data_dir)
    if client is None:
        return False
    try:
        return client.verify_uninstall((code or "").strip())
    except R.RemoteError:
        return False


def migrate_totp(data_dir: str, client=None) -> bool:
    """May cu con khoa TOTP trong device.json. Khi relay da co khoa, xoa khoa khoi may.

    Tra ve True neu da xoa. Loi mang thi giu nguyen de thu lai lan sau.
    """
    dev = load_device(data_dir)
    if not dev or "secret" not in dev:
        return False
    client = client or R.client_from_config(data_dir)
    if client is None:
        return False
    try:
        if not client.totp_status():
            return False
    except R.RemoteError:
        return False
    dev.pop("secret", None)
    _save(data_dir, dev)
    return True
