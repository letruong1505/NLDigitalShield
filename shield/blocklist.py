"""Danh sach ten mien can chan trong trinh duyet (Chrome, Edge).

Nguon:
- YouTube: danh sach co dinh trong ma nguon.
- Web ca do: data/gambling.txt (lay tu hostsVN Gambling VN).
- Them tu phu huynh: extra_blocklist.txt trong thu muc du lieu (sua duoc khong can build lai).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EXTRA_FILE = "extra_blocklist.txt"

YOUTUBE_DOMAINS = ["youtube.com", "youtu.be", "youtube-nocookie.com"]
# Chi chan Shorts, de con van xem YouTube binh thuong (dung khi block_youtube = false).
SHORTS_PATHS = ["youtube.com/shorts", "www.youtube.com/shorts", "m.youtube.com/shorts"]


def read_domains(path: str) -> list:
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                s = line.strip().lower()
                if s and not s.startswith("#"):
                    out.append(s)
    except OSError:
        pass
    return out


def domains_for(cfg: dict, data_dir: str) -> list:
    """Tra ve danh sach ten mien da loai trung, theo cai dat trong cfg."""
    domains = []
    if cfg.get("block_youtube", True):
        domains += YOUTUBE_DOMAINS
    elif cfg.get("block_shorts", True):
        domains += SHORTS_PATHS
    if cfg.get("block_gambling", True):
        domains += read_domains(os.path.join(HERE, "data", "gambling.txt"))
    domains += read_domains(os.path.join(data_dir, EXTRA_FILE))

    seen = set()
    result = []
    for d in domains:
        if d not in seen:
            seen.add(d)
            result.append(d)
    return result
