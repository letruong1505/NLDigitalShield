"""Tu chay khi con dang nhap Windows.

Tao file .bat trong thu muc Startup cua nguoi dung hien tai. Khong can quyen Administrator.
"""
import os

BAT_NAME = "NamLinhShield.bat"


def startup_folder(appdata=None) -> str:
    base = appdata if appdata is not None else os.environ.get("APPDATA", "")
    return os.path.join(base, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")


def bat_path(folder: str) -> str:
    return os.path.join(folder, BAT_NAME)


def bat_content(exe_path: str, data_dir: str) -> str:
    return (
        "@echo off\r\n"
        f'set "NLS_DATA_DIR={data_dir}"\r\n'
        f'start "" /min "{exe_path}" run\r\n'
    )


def install(folder: str, exe_path: str, data_dir: str) -> str:
    os.makedirs(folder, exist_ok=True)
    encoding = "mbcs" if os.name == "nt" else "utf-8"
    with open(bat_path(folder), "w", encoding=encoding, newline="") as f:
        f.write(bat_content(exe_path, data_dir))
    return bat_path(folder)


def remove(folder: str) -> bool:
    path = bat_path(folder)
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


def is_installed(folder: str) -> bool:
    return os.path.exists(bat_path(folder))
