"""Tu cap nhat Nam Linh Digital tren Windows.

Luong: doc latest.json tren R2 -> so sanh phien ban -> tai installer ve -> kiem tra sha256
-> chay installer im lang. Chi nhan installer tu dung thu muc R2 cua minh.
"""
import hashlib
import json
import os
import re
import subprocess
import urllib.request

PUBLIC_BASE = "https://pub-ccfe83f2b7834443814836e1985185b3.r2.dev/digitalshield-windows/"
UPDATE_URL = PUBLIC_BASE + "latest.json"
MAX_INSTALLER_BYTES = 200 * 1024 * 1024
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


class UpdateError(Exception):
    pass


def current_version() -> str:
    try:
        from .buildinfo import VERSION  # ghi boi CI luc build
        return VERSION
    except ImportError:
        from . import __version__
        return __version__


def parse_version(v) -> tuple:
    parts = re.findall(r"\d+", str(v or ""))
    if not parts:
        raise UpdateError("Phiên bản không hợp lệ")
    return tuple(int(p) for p in parts)


def is_newer(remote: str, local: str) -> bool:
    return parse_version(remote) > parse_version(local)


def _open(url: str, timeout: int):
    req = urllib.request.Request(url, headers={"User-Agent": "NamLinhShield-Updater"})
    return urllib.request.urlopen(req, timeout=timeout)


def fetch_manifest(url: str = UPDATE_URL) -> dict:
    if not url.startswith(PUBLIC_BASE):
        raise UpdateError("Nguồn cập nhật không hợp lệ")
    try:
        with _open(url, 15) as r:
            info = json.loads(r.read(64 * 1024).decode("utf-8"))
    except (OSError, ValueError) as ex:
        raise UpdateError(f"Không đọc được thông tin cập nhật: {ex}") from ex
    version = info.get("version")
    installer = info.get("installer", "")
    sha = str(info.get("sha256", "")).lower()
    parse_version(version)
    if not installer.startswith(PUBLIC_BASE) or not installer.lower().endswith(".exe"):
        raise UpdateError("Đường dẫn cài đặt không hợp lệ")
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise UpdateError("Thiếu mã kiểm tra sha256")
    return {"version": str(version), "installer": installer, "sha256": sha}


def download(info: dict, dest_dir: str) -> str:
    """Tai installer ve dest_dir, kiem tra sha256. Tra ve duong dan file, hoac nem UpdateError."""
    os.makedirs(dest_dir, exist_ok=True)
    final = os.path.join(dest_dir, "NamLinhShield-Setup-update.exe")
    tmp = final + ".part"
    digest = hashlib.sha256()
    total = 0
    try:
        with _open(info["installer"], 120) as r, open(tmp, "wb") as f:
            while True:
                chunk = r.read(256 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_INSTALLER_BYTES:
                    raise UpdateError("File cài đặt quá lớn")
                digest.update(chunk)
                f.write(chunk)
    except OSError as ex:
        _remove(tmp)
        raise UpdateError(f"Tải cài đặt thất bại: {ex}") from ex
    except UpdateError:
        _remove(tmp)
        raise
    if digest.hexdigest() != info["sha256"]:
        _remove(tmp)
        raise UpdateError("File tải về sai mã kiểm tra, đã hủy")
    os.replace(tmp, final)
    return final


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def launch_installer(path: str, log_path: str, run=subprocess.Popen) -> None:
    """Chay installer im lang, tach khoi tien trinh agent. Installer se tu dong dong agent cu va cai de len."""
    args = [path, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={log_path}"]
    run(args, creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
