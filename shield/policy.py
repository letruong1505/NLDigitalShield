"""Chinh sach trinh duyet Chrome va Edge qua registry (URLBlocklist).

- Nhanh HKCU: ghi duoc khi chay bang tai khoan con (khong can quyen Administrator).
- Nhanh HKLM: chi ghi duoc khi chay bang Administrator. Con khong sua duoc, nen day la lop
  chan cung. Chrome/Edge gop ca hai nhanh, nen xoa nhanh HKCU khong mo duoc cac trang da chan o HKLM.
"""
import sys

CHROME_KEY = r"SOFTWARE\Policies\Google\Chrome\URLBlocklist"
EDGE_KEY = r"SOFTWARE\Policies\Microsoft\Edge\URLBlocklist"
KEYS = [CHROME_KEY, EDGE_KEY]


def _winreg():
    import winreg
    return winreg


def write_key(wr, root, path: str, domains: list) -> None:
    key = wr.CreateKey(root, path)
    try:
        while True:
            try:
                name, _data, _kind = wr.EnumValue(key, 0)
            except OSError:
                break
            wr.DeleteValue(key, name)
        for i, domain in enumerate(domains, start=1):
            wr.SetValueEx(key, str(i), 0, wr.REG_SZ, domain)
    finally:
        wr.CloseKey(key)


def _sync(root_name: str, domains: list, wr) -> None:
    root = getattr(wr, root_name)
    for path in KEYS:
        write_key(wr, root, path, domains)


def sync_user(domains: list, wr=None) -> bool:
    """Ghi chinh sach cho tai khoan dang dang nhap (HKCU). Khong can quyen Administrator."""
    if wr is None:
        if sys.platform != "win32":
            return False
        wr = _winreg()
    _sync("HKEY_CURRENT_USER", domains, wr)
    return True


def sync_machine(domains: list, wr=None) -> bool:
    """Ghi chinh sach cho ca may (HKLM). Chi chay duoc khi la Administrator."""
    if wr is None:
        if sys.platform != "win32":
            return False
        wr = _winreg()
    _sync("HKEY_LOCAL_MACHINE", domains, wr)
    return True


# Tat DNS qua HTTPS (DoH) trong Chrome va Edge. Neu khong tat, trinh duyet phan giai ten mien
# qua HTTPS ben ngoai DNS cache cua Windows, khi do kiem tra ten mien se bi bo sot.
DOH_KEYS = [r"SOFTWARE\Policies\Google\Chrome", r"SOFTWARE\Policies\Microsoft\Edge"]
DOH_VALUE = "DnsOverHttpsMode"


def set_doh_off(wr=None, root_name: str = "HKEY_CURRENT_USER") -> bool:
    """Dat DnsOverHttpsMode = off cho Chrome va Edge. Nhanh HKLM can quyen Administrator."""
    if wr is None:
        if sys.platform != "win32":
            return False
        wr = _winreg()
    root = getattr(wr, root_name)
    for path in DOH_KEYS:
        key = wr.CreateKey(root, path)
        try:
            wr.SetValueEx(key, DOH_VALUE, 0, wr.REG_SZ, "off")
        finally:
            wr.CloseKey(key)
    return True


# ---- v1.5: lop he thong (sysagent chay quyen SYSTEM ghi nhanh HKLM) ----
CHROME_BASE = r"SOFTWARE\Policies\Google\Chrome"
EDGE_BASE = r"SOFTWARE\Policies\Microsoft\Edge"
ALLOW_KEYS = [CHROME_BASE + r"\URLAllowlist", EDGE_BASE + r"\URLAllowlist"]


def _set_dwords(wr, root, path: str, values: dict) -> None:
    key = wr.CreateKey(root, path)
    try:
        for name, val in values.items():
            wr.SetValueEx(key, name, 0, getattr(wr, "REG_DWORD", 4), int(val))
    finally:
        wr.CloseKey(key)


def _delete_values(wr, root, path: str, names) -> None:
    try:
        key = wr.CreateKey(root, path)
    except OSError:
        return
    try:
        for name in names:
            try:
                wr.DeleteValue(key, name)
            except (OSError, KeyError):  # gia tri chua co
                pass
    finally:
        wr.CloseKey(key)


def sync_machine_full(domains: list, allow=None, safe_search: bool = True, doh_off: bool = True, wr=None) -> bool:
    """Ghi toan bo chinh sach cap may cho Chrome va Edge.

    allow: danh sach ten mien duoc phep (che do gio hoc). Khi co, chan "*" va chi mo cac trang nay.
    """
    from . import safesearch as SS
    if wr is None:
        if sys.platform != "win32":
            return False
        wr = _winreg()
    root = wr.HKEY_LOCAL_MACHINE
    if allow is not None:
        for path in KEYS:
            write_key(wr, root, path, ["*"])
        for path in ALLOW_KEYS:
            write_key(wr, root, path, list(allow))
    else:
        for path in KEYS:
            write_key(wr, root, path, domains)
        for path in ALLOW_KEYS:
            write_key(wr, root, path, [])
    if safe_search:
        _set_dwords(wr, root, CHROME_BASE, SS.CHROME_VALUES)
        _set_dwords(wr, root, EDGE_BASE, SS.EDGE_VALUES)
    else:
        _delete_values(wr, root, CHROME_BASE, SS.CHROME_VALUES)
        _delete_values(wr, root, EDGE_BASE, SS.EDGE_VALUES)
    if doh_off:
        set_doh_off(wr, "HKEY_LOCAL_MACHINE")
    return True


def clear_all(wr=None, root_names=("HKEY_LOCAL_MACHINE", "HKEY_CURRENT_USER")) -> bool:
    """Go moi chinh sach Nam Linh da ghi (dung khi go cai dat)."""
    from . import safesearch as SS
    if wr is None:
        if sys.platform != "win32":
            return False
        wr = _winreg()
    for root_name in root_names:
        root = getattr(wr, root_name)
        for path in KEYS + ALLOW_KEYS:
            try:
                write_key(wr, root, path, [])
            except OSError:
                pass
        _delete_values(wr, root, CHROME_BASE, list(SS.CHROME_VALUES) + [DOH_VALUE])
        _delete_values(wr, root, EDGE_BASE, list(SS.EDGE_VALUES) + [DOH_VALUE])
    return True
