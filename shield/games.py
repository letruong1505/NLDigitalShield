"""Dong cac tien trinh game nam trong danh sach chan."""


# Tien trinh he thong va phan mem Nam Linh: khong bao gio dong, du phu huynh co chon chan.
PROTECTED = {
    "explorer.exe", "svchost.exe", "system", "csrss.exe", "winlogon.exe", "lsass.exe",
    "services.exe", "smss.exe", "wininit.exe", "dwm.exe", "fontdrvhost.exe", "sihost.exe",
    "lockapp.exe", "logonui.exe", "namlinhshield.exe", "python.exe", "pythonw.exe",
}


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
