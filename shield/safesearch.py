"""Tim kiem an toan bat buoc cho Google, Bing va YouTube.

Hai lop:
- File hosts: tro www.google.com/www.bing.com/www.youtube.com toi dia chi "an toan" ma Google va
  Microsoft cong bo (forcesafesearch.google.com, strict.bing.com, restrictmoderate.youtube.com).
  Lop nay co tac dung voi moi trinh duyet, ke ca Coc Coc va Firefox.
- Chinh sach Chrome/Edge (ForceGoogleSafeSearch, ForceYouTubeRestrict, ForceBingSafeSearch).
Neu Google/Microsoft doi dia chi, lop chinh sach van con hieu luc voi Chrome va Edge.
"""

GOOGLE_SAFE_IP = "216.239.38.120"      # forcesafesearch.google.com
BING_STRICT_IP = "204.79.197.220"      # strict.bing.com
YOUTUBE_MODERATE_IP = "216.239.38.119"  # restrictmoderate.youtube.com

GOOGLE_HOSTS = ["www.google.com", "google.com", "www.google.com.vn", "google.com.vn"]
BING_HOSTS = ["www.bing.com", "bing.com"]
YOUTUBE_HOSTS = ["www.youtube.com", "m.youtube.com", "youtubei.googleapis.com",
                 "youtube.googleapis.com", "www.youtube-nocookie.com"]


def host_overrides(cfg: dict) -> list:
    """Cac cap (ip, ten mien) ghi vao hosts. YouTube bi chan han thi khong can tro sang ban an toan."""
    if not cfg.get("safe_search", True):
        return []
    # Bing (cua Microsoft) khong ghi vao hosts: Windows Defender co the coi viec tro ten mien Microsoft
    # trong hosts la doc hai va xoa ca file. Edge da bat Bing an toan bang chinh sach ForceBingSafeSearch.
    out = [(GOOGLE_SAFE_IP, h) for h in GOOGLE_HOSTS]
    if not cfg.get("block_youtube", True) and not cfg.get("block_video", False):
        out += [(YOUTUBE_MODERATE_IP, h) for h in YOUTUBE_HOSTS]
    return out


# Gia tri DWORD cho chinh sach trinh duyet.
CHROME_VALUES = {"ForceGoogleSafeSearch": 1, "ForceYouTubeRestrict": 1}
EDGE_VALUES = {"ForceGoogleSafeSearch": 1, "ForceYouTubeRestrict": 1, "ForceBingSafeSearch": 2}
