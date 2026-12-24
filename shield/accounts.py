"""Xac dinh tai khoan Windows dang dung co phai tai khoan cua con hay khong.

Ban 1.4 so ten dang nhap voi o "tai khoan cua con" mot cach cung nhac va tu thoat ma khong ghi log,
nen khi phu huynh nhap ten hien thi (vi du "Truc Linh") thay vi ten dang nhap ("truclinh") thi
khong co gi bi chan. Tu 1.5: chuan hoa ten, bo phan ten mien, va luon ghi ly do.
"""
import getpass
import unicodedata


def current_user() -> str:
    try:
        return getpass.getuser()
    except Exception:
        return ""


def normalize(name: str) -> str:
    """'MAY\\Truc Linh ' -> 'truclinh' (bo ten mien/may, dau, khoang trang, chu hoa)."""
    s = (name or "").strip()
    if "\\" in s:
        s = s.rsplit("\\", 1)[1]
    if "@" in s:
        s = s.split("@", 1)[0]
    s = unicodedata.normalize("NFKD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s.lower() if not c.isspace())


def is_child(child_user: str, user: str):
    """Tra ve (co_giam_sat, ly_do). Chua dat tai khoan con thi giam sat moi tai khoan."""
    if not (child_user or "").strip():
        return True, "Giám sát mọi tài khoản (chưa chọn tài khoản riêng của con)"
    if normalize(child_user) == normalize(user):
        return True, f"Đang giám sát tài khoản {user}"
    return False, (f"Tài khoản đang dùng là '{user}', còn cài đặt ghi tài khoản của con là "
                   f"'{child_user}'. Vào Cài đặt sửa lại tên tài khoản của con.")
