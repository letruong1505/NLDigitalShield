"""Cac thao tac can quyen Administrator: khoa thu muc du lieu va ap chinh sach cap may."""
import os
import subprocess

from . import blocklist
from . import hostsfile
from . import platform_win as W
from . import policy

PROTECTED_FILES = ["config.json", "remote.json", "telegram.json", "device.json", "recovery.json", "extra_blocklist.txt"]


def secure_data_dir(base: str) -> None:
    """Thu muc: tai khoan con duoc sua (de ghi usage, log). File cau hinh: chi doc.

    Gioi han: tai khoan con van co quyen xoa file trong thu muc. Xem TESTING.md.
    """
    if os.name != "nt":
        return
    subprocess.run(
        ["icacls", base, "/inheritance:r",
         "/grant:r", "SYSTEM:(OI)(CI)F", "Administrators:(OI)(CI)F", "Users:(OI)(CI)M"],
        check=True, capture_output=True,
    )
    for name in PROTECTED_FILES:
        path = os.path.join(base, name)
        if os.path.exists(path):
            subprocess.run(
                ["icacls", path, "/inheritance:r",
                 "/grant:r", "SYSTEM:F", "Administrators:F", "Users:R"],
                check=True, capture_output=True,
            )


def apply_machine_policy(base: str, cfg: dict) -> int:
    """Ap chinh sach chan cap may. Tra ve so ten mien da ap dung."""
    if not W.is_admin():
        raise PermissionError("Can chay bang quyen Administrator.")
    domains = blocklist.domains_for(cfg, base)
    policy.sync_machine(domains)
    # File hosts: chan tat ca ten mien (khong gioi han 1000 nhu chinh sach trinh duyet).
    hostsfile.apply(blocklist.domains_for(cfg, base, limit=10**9))
    return len(domains)
