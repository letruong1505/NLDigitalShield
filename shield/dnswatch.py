"""Kiem tra ten mien da duoc phan giai (DNS cache) so voi danh sach lua dao/ca do.

Chi ghi lai ten mien KHOP danh sach, kem so lan va thoi diem. Ten mien khac bi bo qua.
"""
import json
import os
import subprocess
from datetime import datetime

FILE = "dns_hits.json"
MAX_HOSTS = 500


def matches(domain: str, blocked: set) -> bool:
    """Ten mien hoac mot ten mien cha nam trong danh sach thi tinh la khop."""
    parts = domain.lower().rstrip(".").split(".")
    for i in range(len(parts) - 1):
        if ".".join(parts[i:]) in blocked:
            return True
    return False


def parse_cache(text: str) -> list:
    """Doc danh sach ten mien tu dau ra (moi dong mot ten mien)."""
    out = []
    for line in text.splitlines():
        s = line.strip().lower().rstrip(".")
        if s and " " not in s and "." in s:
            out.append(s)
    return out


def read_dns_cache() -> list:
    """Lay DNS cache cua Windows bang PowerShell. Tra ve [] neu khong chay duoc."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Get-DnsClientCache | Select-Object -ExpandProperty Entry"],
            capture_output=True, text=True, timeout=20, creationflags=flags,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_cache(out.stdout)


class DnsHits:
    def __init__(self, data_dir: str):
        self.path = os.path.join(data_dir, FILE)

    def _read(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def record(self, day: str, domains, blocked: set, now: str = None) -> list:
        """Ghi cac ten mien khop danh sach. Tra ve danh sach ten mien khop trong lan nay."""
        now = now or datetime.now().strftime("%H:%M")
        data = self._read()
        if data.get("date") != day:
            data = {"date": day, "hosts": {}}
        hosts = data.setdefault("hosts", {})
        found = []
        for d in domains:
            if not matches(d, blocked):
                continue
            found.append(d)
            if d not in hosts and len(hosts) >= MAX_HOSTS:
                continue
            entry = hosts.setdefault(d, {"count": 0, "first": now, "last": now})
            entry["count"] += 1
            entry["last"] = now
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, self.path)
        return found
