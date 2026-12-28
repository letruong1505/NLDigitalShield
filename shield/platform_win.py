"""Cac thao tac rieng cho Windows. Tren he dieu hanh khac thi no-op de test duoc."""
import base64
import os
import subprocess
import sys
import threading

IS_WIN = sys.platform == "win32"
_mutex_handle = None


def is_locked() -> bool:
    """Man hinh dang khoa neu khong mo duoc desktop nhap lieu."""
    if not IS_WIN:
        return False
    import ctypes
    user32 = ctypes.windll.user32
    DESKTOP_SWITCHDESKTOP = 0x0100
    handle = user32.OpenInputDesktop(0, False, DESKTOP_SWITCHDESKTOP)
    if not handle:
        return True
    user32.CloseDesktop(handle)
    return False


def lock_screen() -> None:
    if IS_WIN:
        import ctypes
        ctypes.windll.user32.LockWorkStation()


def is_admin() -> bool:
    if not IS_WIN:
        return hasattr(os, "geteuid") and os.geteuid() == 0
    import ctypes
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def balloon_script(title: str, text: str) -> str:
    """Script PowerShell hien thong bao o goc man hinh (khay he thong), tu dong an sau 9 giay."""
    t = title.replace("'", "''")
    x = text.replace("'", "''")
    return (
        "Add-Type -AssemblyName System.Windows.Forms;"
        "Add-Type -AssemblyName System.Drawing;"
        "$n=New-Object System.Windows.Forms.NotifyIcon;"
        "$n.Icon=[System.Drawing.SystemIcons]::Warning;"
        "$n.Visible=$true;"
        f"$n.ShowBalloonTip(8000,'{t}','{x}',[System.Windows.Forms.ToolTipIcon]::Warning);"
        "Start-Sleep -Seconds 9;$n.Dispose();"
    )


def notify_corner(title: str, text: str) -> None:
    """Thong bao kieu Windows o goc phai man hinh. Chay nen, khong chan vong lap."""
    if not IS_WIN:
        print(f"[{title}] {text}")
        return
    encoded = base64.b64encode(balloon_script(title, text).encode("utf-16-le")).decode("ascii")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(
        ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
         "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
        creationflags=flags,
    )


def notify(title: str, text: str) -> None:
    """Hop thoai canh bao (giu lai de tuong thich). Uu tien notify_corner."""
    if not IS_WIN:
        print(f"[{title}] {text}")
        return

    def _show():
        import ctypes
        MB_OK = 0x0
        MB_ICONWARNING = 0x30
        MB_TOPMOST = 0x40000
        ctypes.windll.user32.MessageBoxW(0, text, title, MB_OK | MB_ICONWARNING | MB_TOPMOST)

    threading.Thread(target=_show, daemon=True).start()


def acquire_single_instance(name: str = "Local\\NamLinhShieldService") -> bool:
    """Tra ve False neu da co mot dich vu khac dang chay. Tranh dem gio hai lan."""
    global _mutex_handle
    if not IS_WIN:
        return True
    import ctypes
    kernel32 = ctypes.windll.kernel32
    ERROR_ALREADY_EXISTS = 183
    _mutex_handle = kernel32.CreateMutexW(None, False, name)
    return kernel32.GetLastError() != ERROR_ALREADY_EXISTS


# ---- v1.5: cac thao tac cua lop he thong (chay quyen SYSTEM, ngoai phien cua con) ----
WTS_CURRENT_SERVER = 0
WTS_USERNAME = 5
WTS_SESSION_INFO_EX = 25
WTS_ACTIVE = 0
WTS_SESSIONSTATE_UNLOCK = 1


def console_session():
    """Phien dang ngoi truoc may: {'id', 'user', 'active', 'unlocked'} hoac None.

    Dung WTSQuerySessionInformationW; khong can phien cua con dang chay chuong trinh nao.
    """
    if not IS_WIN:
        return None
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    wts = ctypes.windll.wtsapi32
    sid = k32.WTSGetActiveConsoleSessionId()
    if sid == 0xFFFFFFFF:
        return None

    query = wts.WTSQuerySessionInformationW
    query.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_int,
                      ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.DWORD)]
    query.restype = wintypes.BOOL
    free = wts.WTSFreeMemory
    free.argtypes = [ctypes.c_void_p]

    def _query(cls):
        buf = ctypes.c_void_p()
        size = wintypes.DWORD()
        if not query(None, sid, cls, ctypes.byref(buf), ctypes.byref(size)) or not buf.value:
            return None, 0
        return buf, size.value

    user = ""
    buf, _ = _query(WTS_USERNAME)
    if buf is not None:
        user = ctypes.wstring_at(buf.value)
        free(buf)
    active = unlocked = None
    buf, size = _query(WTS_SESSION_INFO_EX)
    if buf is not None:
        try:
            if size >= 16:
                # WTSINFOEXW: DWORD Level; WTSINFOEX_LEVEL1_W { ULONG SessionId; INT SessionState; LONG SessionFlags; ... }
                state = ctypes.c_int.from_address(buf.value + 8).value
                flags = ctypes.c_long.from_address(buf.value + 12).value
                active = state == WTS_ACTIVE
                unlocked = flags == WTS_SESSIONSTATE_UNLOCK
        finally:
            free(buf)
    return {"id": sid, "user": user, "active": active, "unlocked": unlocked}


def disconnect_session(session_id: int) -> bool:
    """Ngat phien tren man hinh (Windows ve man hinh dang nhap, phien van giu nguyen).

    Chay duoc tu quyen SYSTEM, khac LockWorkStation chi chay trong phien cua nguoi dung.
    """
    if not IS_WIN:
        return False
    import ctypes
    return bool(ctypes.windll.wtsapi32.WTSDisconnectSession(None, session_id, False))


def acquire_global_mutex(name: str = "Global\\NamLinhShieldSystem") -> bool:
    return acquire_single_instance(name)
