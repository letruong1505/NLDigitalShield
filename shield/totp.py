"""Ma 6 so thay doi theo thoi gian (RFC 6238), dung cho ma go cai dat.

Khoa bi mat (base32) duoc tao khi lien ket, luu tren may con (quyen Administrator)
va tren app phu huynh. Ca hai tinh ra cung mot ma, khong can mang.
"""
import base64
import hashlib
import hmac
import secrets
import struct
import time

STEP_SECONDS = 30
DIGITS = 6


def new_secret() -> str:
    """Khoa 20 byte, ma hoa base32 (de nhap tay neu can)."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii")


def code_at(secret: str, t: float) -> str:
    key = base64.b32decode(secret.upper() + "=" * (-len(secret) % 8))
    counter = int(t // STEP_SECONDS)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(value % (10 ** DIGITS)).zfill(DIGITS)


def verify(secret: str, code: str, t: float = None, window: int = 1) -> bool:
    """Chap nhan ma cua khoang hien tai +/- window (lech dong ho nho)."""
    if t is None:
        t = time.time()
    code = (code or "").strip()
    if len(code) != DIGITS or not code.isdigit():
        return False
    ok = False
    for drift in range(-window, window + 1):
        if hmac.compare_digest(code_at(secret, t + drift * STEP_SECONDS), code):
            ok = True
    return ok
