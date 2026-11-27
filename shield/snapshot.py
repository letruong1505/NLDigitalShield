"""Tom tat trang thai may con de gui len relay (cho app phu huynh xem).

Chi gom so lieu da ghi: thoi gian ung dung, ten mien khop danh sach, quota game, danh sach game.
Gioi han kich thuoc de payload nho.
"""
import json
import os

from . import appusage as AU
from . import dnswatch as DW
from . import gamequota as GQ

GAMES_FILE = "games.json"
MAX_APPS = 10
MAX_HOSTS = 20
MAX_GAMES = 100


def _read_json(path: str, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_games(data_dir: str, games: list) -> None:
    path = os.path.join(data_dir, GAMES_FILE)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump([{"name": g["name"], "source": g.get("source", "")} for g in games[:MAX_GAMES]],
                  f, ensure_ascii=False)
    os.replace(tmp, path)


def build(data_dir: str, today: str, cfg: dict) -> dict:
    apps = AU.AppUsage(data_dir).today(today)
    top_apps = [{"name": k, "minutes": round(v / 60, 1)} for k, v in list(apps.items())[:MAX_APPS]]

    hits = _read_json(os.path.join(data_dir, DW.FILE), {})
    host_list = []
    if hits.get("date") == today:
        for host, e in list(hits.get("hosts", {}).items())[:MAX_HOSTS]:
            host_list.append({"host": host[:253], "count": int(e.get("count", 0)),
                              "first": str(e.get("first", ""))[:5], "last": str(e.get("last", ""))[:5]})

    gq_used = GQ.GameQuota(data_dir).used_seconds(today)
    limit = int(cfg.get("game_quota_minutes", 0))
    games = _read_json(os.path.join(data_dir, GAMES_FILE), [])

    return {
        "top_apps": top_apps,
        "dns_hits": host_list,
        "game_quota": {
            "limit_minutes": limit,
            "used_minutes": round(gq_used / 60, 1),
        },
        "games": [{"name": str(g.get("name", ""))[:120], "source": str(g.get("source", ""))[:20]}
                  for g in games[:MAX_GAMES]],
    }
