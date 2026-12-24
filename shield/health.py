"""Tinh trang bao ve: cac lop chan ghi "nhip tim" vao thu muc du lieu, giao dien doc lai de bao
cho phu huynh biet lop nao dang chay. Ham checks() la logic thuan de test duoc.
"""
import json
import os
import time

USER_FILE = "health_user.json"
SYSTEM_FILE = "health_system.json"
USER_STALE_S = 120
SYSTEM_STALE_S = 180


def write(data_dir: str, filename: str, data: dict) -> None:
    path = os.path.join(data_dir, filename)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(data, ts=time.time()), f, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError:
        pass  # khong ghi duoc nhip tim thi khong lam dung vong lap chinh


def read(data_dir: str, filename: str):
    try:
        with open(os.path.join(data_dir, filename), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def checks(user_hb, sys_hb, hosts_text: str, now: float = None) -> list:
    """Danh sach (ten, dat, chi_tiet) de hien tren man hinh "Tinh trang bao ve"."""
    now = time.time() if now is None else now
    out = []

    if not user_hb:
        out.append(("Giám sát trên tài khoản của con", False,
                     "Chưa chạy lần nào. Đăng nhập tài khoản của con hoặc khởi động lại máy."))
    elif not user_hb.get("running", True):
        out.append(("Giám sát trên tài khoản của con", False, user_hb.get("reason", "Đã dừng")))
    elif now - float(user_hb.get("ts", 0)) > USER_STALE_S:
        out.append(("Giám sát trên tài khoản của con", False,
                     "Không thấy hoạt động trong 2 phút. Máy sẽ tự chạy lại trong 1 phút."))
    else:
        out.append(("Giám sát trên tài khoản của con", True, user_hb.get("reason", "Đang chạy")))

    if not sys_hb or now - float(sys_hb.get("ts", 0)) > SYSTEM_STALE_S:
        out.append(("Lớp bảo vệ hệ thống", False,
                     "Chưa chạy. Cài lại Nam Linh Digital bằng quyền Administrator."))
    else:
        err = sys_hb.get("error")
        out.append(("Lớp bảo vệ hệ thống", not err, err or "Đang chạy với quyền hệ thống"))

    marker = "NamLinhShield BEGIN"
    has_hosts = marker in (hosts_text or "")
    count = int((sys_hb or {}).get("hosts_entries", 0))
    out.append(("Chặn web cho mọi trình duyệt", has_hosts,
                f"{count} tên miền đang bị chặn" if has_hosts else "Chưa ghi danh sách chặn vào máy"))

    if sys_hb and sys_hb.get("safe_search") is not None:
        on = bool(sys_hb.get("safe_search"))
        out.append(("Tìm kiếm an toàn Google, Bing, YouTube", on, "Đang bật" if on else "Đang tắt"))
    if sys_hb and sys_hb.get("study_active"):
        out.append(("Chế độ giờ học", True, "Đang trong giờ học: chỉ mở được các trang đã cho phép"))
    return out


def all_ok(items) -> bool:
    return all(ok for _, ok, _ in items)
