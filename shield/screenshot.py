"""Chup man hinh khi con choi game va gui anh cho phu huynh qua Telegram Bot API.

Token va chat_id nam trong telegram.json (quyen Administrator, xem admin.PROTECTED_FILES).
Anh duoc chup, gui, roi xoa ngay; loi gui khong bao gio lam dung vong lap chinh.
Khong ghi token vao log: thong bao loi chi ghi ma HTTP, vi URL co chua token.
"""
import io
import json
import logging
import os
import secrets
import urllib.error
import urllib.request

CONFIG_FILE = "telegram.json"
API = "https://api.telegram.org/bot{token}/sendPhoto"
TIMEOUT = 20


def load_config(data_dir: str):
    """Tra ve dict {token, chat_id} hoac None neu chua cau hinh."""
    path = os.path.join(data_dir, CONFIG_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not data.get("token") or not data.get("chat_id"):
        return None
    return {"token": str(data["token"]), "chat_id": str(data["chat_id"])}


def save_config(data_dir: str, token: str, chat_id: str) -> None:
    path = os.path.join(data_dir, CONFIG_FILE)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"token": token.strip(), "chat_id": chat_id.strip()}, f)
    os.replace(tmp, path)


def capture_jpeg() -> bytes:
    """Chup toan man hinh, nen JPEG chat luong vua phai de gui nhanh, it dung luong."""
    from PIL import ImageGrab  # import tre: chi can tren Windows

    img = ImageGrab.grab(all_screens=False).convert("RGB")
    img.thumbnail((1600, 1600))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=60)
    return buf.getvalue()


def _multipart(fields: dict, filename: str, payload: bytes):
    boundary = secrets.token_hex(16)
    parts = []
    for name, value in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        )
    parts.append(
        (f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{filename}"\r\n'
         "Content-Type: image/jpeg\r\n\r\n").encode()
    )
    parts.append(payload)
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def send_photo(token: str, chat_id: str, jpeg: bytes, caption: str) -> bool:
    body, ctype = _multipart({"chat_id": chat_id, "caption": caption}, "shot.jpg", jpeg)
    req = urllib.request.Request(
        API.format(token=token), data=body, headers={"Content-Type": ctype}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status == 200
    except urllib.error.HTTPError as e:
        # Khong ghi e (chua URL co token), chi ghi ma loi.
        logging.warning("Telegram tra ve loi HTTP %s khi gui anh", e.code)
    except (urllib.error.URLError, OSError):
        logging.warning("Khong gui duoc anh len Telegram (mang loi)")
    return False


def snap_and_send(data_dir: str, caption: str) -> bool:
    """Chup, gui, roi xoa. Tra ve True neu gui thanh cong."""
    cfg = load_config(data_dir)
    if not cfg:
        return False
    try:
        jpeg = capture_jpeg()
    except Exception:
        logging.exception("Chup man hinh that bai")
        return False
    ok = send_photo(cfg["token"], cfg["chat_id"], jpeg, caption)
    # Anh chi ton tai trong bo nho, khong ghi ra dia nen khong can xoa file.
    if ok:
        logging.info("Da gui anh man hinh cho phu huynh")
    return ok


def game_running(names) -> bool:
    """Co tien trinh nao trong danh sach dang chay khong."""
    if not names:
        return False
    import psutil

    targets = {n.lower() for n in names}
    for proc in psutil.process_iter(["name"]):
        try:
            if (proc.info.get("name") or "").lower() in targets:
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False
