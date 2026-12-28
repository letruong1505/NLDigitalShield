"""Dong cac tien trinh game nam trong danh sach chan."""


# Tien trinh he thong va phan mem Nam Linh: khong bao gio dong, du phu huynh co chon chan.
PROTECTED = {
    "explorer.exe", "svchost.exe", "system", "csrss.exe", "winlogon.exe", "lsass.exe",
    "services.exe", "smss.exe", "wininit.exe", "dwm.exe", "fontdrvhost.exe", "sihost.exe",
    "lockapp.exe", "logonui.exe", "namlinhshield.exe", "python.exe", "pythonw.exe",
}


def _norm(text: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    return "".join(ch for ch in t if ch.isalnum() and not unicodedata.combining(ch))


def name_matches(process_name: str, names) -> bool:
    """Ten phu huynh tu nhap (vd. "Tài Xỉu", "sunwin") khop voi ten tien trinh (vd. TaiXiuClub.exe).

    Bo dau, khoang trang, phan .exe; can it nhat 3 ky tu de tranh chan nham."""
    if (process_name or "").lower() in PROTECTED:
        return False
    stem = _norm(process_name[:-4] if process_name.lower().endswith(".exe") else process_name)
    for n in names or []:
        key = _norm(n[:-4] if n.lower().endswith(".exe") else n)
        if len(key) >= 3 and key in stem:
            return True
    return False


def kill_named(names) -> list:
    """Dong tien trinh co ten chua mot trong cac ten phu huynh tu nhap."""
    import psutil

    killed = []
    if not names:
        return killed
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info.get("name") or ""
            if name_matches(name, names):
                proc.kill()
                killed.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return killed


def kill_blocked(names) -> list:
    """Tra ve danh sach ten tien trinh da dong. Bo qua cac tien trinh duoc bao ve."""
    import psutil

    targets = {n.lower() for n in names if n.lower() not in PROTECTED}
    killed = []
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info.get("name") or ""
            if name.lower() in targets:
                proc.kill()
                killed.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return killed
