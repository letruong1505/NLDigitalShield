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


# Nhom chan co san (v1.5). Thu tu = thu tu uu tien khi cat theo gioi han 1000 muc cua trinh duyet.
CATEGORY_FILES = [
    ("block_adult", "adult.txt"),
    ("block_social", "social.txt"),
    ("block_video", "video.txt"),
    ("block_game_web", "games_web.txt"),
]

MAX_POLICY_ENTRIES = 1000  # Chrome/Edge bo qua ca chinh sach neu danh sach vuot gioi han


def domains_for(cfg: dict, data_dir: str, limit: int = MAX_POLICY_ENTRIES) -> list:
    """Tra ve danh sach ten mien da loai trung, theo cai dat trong cfg, toi da `limit` muc.

    Thu tu uu tien: YouTube/Shorts, danh sach bo sung cua phu huynh, cuoi cung la web ca do.
    """
    domains = []
    if cfg.get("block_youtube", True):
        domains += YOUTUBE_DOMAINS
    elif cfg.get("block_shorts", True):
        domains += SHORTS_PATHS
    domains += [d for d in cfg.get("blocked_sites", []) if isinstance(d, str)]
    domains += read_domains(os.path.join(data_dir, EXTRA_FILE))
    for key, fname in CATEGORY_FILES:
        if cfg.get(key, False):
            domains += read_domains(os.path.join(HERE, "data", fname))
    if cfg.get("block_gambling", True):
        domains += read_domains(os.path.join(HERE, "data", "gambling.txt"))

    seen = set()
    result = []
    for d in domains:
        if d not in seen:
            seen.add(d)
            result.append(d)
    return result[:limit]


def total_available(cfg: dict, data_dir: str) -> int:
    """So ten mien muon chan truoc khi cat theo gioi han (de bao cho phu huynh biet)."""
    return len(domains_for(cfg, data_dir, limit=10**9))
