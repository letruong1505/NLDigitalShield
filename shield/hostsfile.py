"""Chan ten mien o cap he dieu hanh qua file hosts (khong bi gioi han 1000 muc nhu chinh sach trinh duyet).

Chi viet mot doan co danh dau trong file hosts, cac dong khac cua nguoi dung duoc giu nguyen.
Can quyen Administrator. Han che: hosts khong ho tro ky tu dai dien, nen chi chan ten mien
va www.<ten mien>; subdomain khac (m.xxx, ...) phai nam trong danh sach rieng.
"""
import os
import re
import subprocess

BEGIN = "# >>> NamLinhShield BEGIN (khong sua doan nay)"
END = "# <<< NamLinhShield END"
SINK = "0.0.0.0"
_DOMAIN_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def hosts_path(system_root: str = None) -> str:
    root = system_root or os.environ.get("SystemRoot", r"C:\Windows")
    return os.path.join(root, "System32", "drivers", "etc", "hosts")


def valid_domain(domain: str) -> bool:
    return bool(_DOMAIN_RE.match(domain))


_IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def build_section(domains, overrides=None) -> list:
    """Cac dong hosts cho danh sach ten mien (da loai trung, bo ten mien khong hop le).

    overrides: cac cap (ip, ten mien) tro ten mien toi dia chi khac (vi du tim kiem an toan).
    Ten mien da co trong overrides thi khong bi chan nua.
    """
    lines = [BEGIN]
    seen = set()
    for ip, raw in overrides or []:
        host = str(raw).strip().lower().rstrip(".")
        if _IP_RE.match(str(ip)) and valid_domain(host) and host not in seen:
            seen.add(host)
            lines.append(f"{ip} {host}")
    for raw in domains:
        d = str(raw).strip().lower().rstrip(".")
        if d.startswith("www."):
            d = d[4:]
        if not valid_domain(d):
            continue
        for host in (d, "www." + d):
            if host not in seen:
                seen.add(host)
                lines.append(f"{SINK} {host}")
    lines.append(END)
    return lines


def merge(existing_text: str, section: list) -> str:
    """Thay doan cu (neu co) bang doan moi, giu nguyen cac dong khac."""
    kept = []
    skipping = False
    for line in existing_text.splitlines():
        s = line.strip()
        if s == BEGIN:
            skipping = True
            continue
        if s == END:
            skipping = False
            continue
        if not skipping:
            kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    return "\r\n".join(kept + [""] + section) + "\r\n"


def read_text(path: str = None) -> str:
    try:
        with open(path or hosts_path(), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def has_section(text: str) -> bool:
    return BEGIN in (text or "")


def remove(path: str = None) -> bool:
    """Xoa doan cua Nam Linh khoi file hosts (dung khi go cai dat). Tra ve True neu co doan de xoa."""
    path = path or hosts_path()
    existing = read_text(path)
    if not has_section(existing):
        return False
    kept = merge(existing, [])
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(kept)
    _flush()
    return True


def _flush():
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.run(["ipconfig", "/flushdns"], capture_output=True, creationflags=flags)


def apply(domains, path: str = None, overrides=None) -> int:
    """Ghi doan chan vao file hosts. Tra ve so dong chan (khong tinh dong danh dau)."""
    path = path or hosts_path()
    existing = read_text(path)
    section = build_section(domains, overrides)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(merge(existing, section))
    _flush()
    return len(section) - 2
