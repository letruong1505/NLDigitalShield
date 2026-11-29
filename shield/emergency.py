"""Khoa khan cap: doi mat khau Windows cua tai khoan con thanh ma 8 so, ma doi moi 5 phut.

- Mat khau goc do phu huynh nhap tren may (tab Phu huynh) va luu bang DPAPI.
- Ma khan cap tinh tu khoa TOTP (ca may con va app phu huynh deu tinh ra cung ma),
  nen khong can gui ma qua relay.
- Dung NetUserChangePassword (khong can quyen admin, chi can mat khau cu).
Chi chay tren Windows.
"""
import base64
import ctypes
import hashlib
import hmac
import json
import logging
import os
import struct
from ctypes import wintypes

WINDOW_SECONDS = 300
DIGITS = 8
STATE_FILE = "emergency.json"
LOGON32_LOGON_INTERACTIVE = 2
LOGON32_PROVIDER_DEFAULT = 0


def emergency_code(secret: str, t: float) -> str:
    """Ma 8 so cho cua so 5 phut chua thoi diem t (giay). Khop voi Totp.emergencyCode trong app Android."""
    key = base64.b32decode(secret.upper() + "=" * (-len(secret) % 8))
    counter = int(t // WINDOW_SECONDS)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(value % (10 ** DIGITS)).zfill(DIGITS)


def seconds_left(t: float) -> int:
    return int(WINDOW_SECONDS - (t % WINDOW_SECONDS))


# ---- DPAPI (ma hoa theo tai khoan Windows dang chay agent) ----

class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data: bytes, protect: bool) -> bytes:
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    src = _Blob(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_char)))
    dst = _Blob()
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(dst)):
        raise OSError("DPAPI that bai")
    try:
        return ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        kernel32.LocalFree(dst.pbData)


def _state_path(data_dir: str) -> str:
    return os.path.join(data_dir, STATE_FILE)


def load_state(data_dir: str) -> dict:
    try:
        with open(_state_path(data_dir), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_state(data_dir: str, state: dict) -> None:
    tmp = _state_path(data_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, _state_path(data_dir))


def stored_password(state: dict) -> str:
    blob = base64.b64decode(state["pw"])
    return _dpapi(blob, protect=False).decode("utf-8")


# ---- Windows account helpers ----

def verify_password(user: str, password: str) -> bool:
    """Kiem tra mat khau dung voi tai khoan, khong doi mat khau."""
    advapi = ctypes.windll.advapi32
    token = wintypes.HANDLE()
    ok = advapi.LogonUserW(user, None, password, LOGON32_LOGON_INTERACTIVE,
                           LOGON32_PROVIDER_DEFAULT, ctypes.byref(token))
    if ok:
        ctypes.windll.kernel32.CloseHandle(token)
    return bool(ok)


def change_password(user: str, old: str, new: str) -> bool:
    rc = ctypes.windll.netapi32.NetUserChangePassword(None, user, old, new)
    if rc != 0:
        logging.warning("Doi mat khau khan cap that bai (ma loi %s)", rc)
    return rc == 0


# ---- Cac thao tac chinh ----

def save_password(data_dir: str, user: str, password: str) -> bool:
    """Luu mat khau goc cua tai khoan con. Tra ve False neu mat khau khong dung."""
    if not user or not password or not verify_password(user, password):
        return False
    blob = _dpapi(password.encode("utf-8"), protect=True)
    state = load_state(data_dir)
    state.update({"user": user, "pw": base64.b64encode(blob).decode("ascii")})
    _save_state(data_dir, state)
    return True


def has_password(data_dir: str) -> bool:
    return bool(load_state(data_dir).get("pw"))


def start(data_dir: str, secret: str, now: float, lock_fn) -> bool:
    """Khoa khan cap: doi mat khau sang ma hien tai roi khoa man hinh."""
    state = load_state(data_dir)
    if not state.get("pw") or not state.get("user"):
        logging.warning("Chua luu mat khau Windows cua con, bo qua khoa khan cap")
        return False
    if state.get("active"):
        lock_fn()
        return True
    code = emergency_code(secret, now)
    if not change_password(state["user"], stored_password(state), code):
        return False
    state.update({"active": True, "code": code})
    _save_state(data_dir, state)
    logging.info("Khoa khan cap: da doi mat khau theo ma")
    lock_fn()
    return True


def rotate(data_dir: str, secret: str, now: float) -> None:
    """Goi moi chu ky: neu da sang cua so 5 phut moi thi doi sang ma moi."""
    state = load_state(data_dir)
    if not state.get("active"):
        return
    code = emergency_code(secret, now)
    if code == state.get("code"):
        return
    if change_password(state["user"], state["code"], code):
        state["code"] = code
        _save_state(data_dir, state)


def stop(data_dir: str) -> bool:
    """Mo khoa: khoi phuc mat khau goc. Neu that bai thi giu nguyen de thu lai sau."""
    state = load_state(data_dir)
    if not state.get("active"):
        return True
    if not change_password(state["user"], state["code"], stored_password(state)):
        return False
    state.update({"active": False, "code": ""})
    _save_state(data_dir, state)
    logging.info("Mo khoa khan cap: da khoi phuc mat khau goc")
    return True
