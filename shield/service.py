"""Vong lap chinh: kiem tra lich, gioi han, game moi vai giay."""
import logging
import os
import time
from datetime import datetime

from . import config as C
from . import games
from . import platform_win as W
from . import rules
from .usage import UsageStore

TICK_SECONDS = 5
LOCK_COOLDOWN = 30


def setup_logging(data_dir: str) -> None:
    logging.basicConfig(
        filename=os.path.join(data_dir, "log.txt"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        encoding="utf-8",
    )


def run(data_dir: str, once: bool = False) -> None:
    cfg_path = os.path.join(data_dir, "config.json")
    usage = UsageStore(os.path.join(data_dir, "usage.json"))
    last_lock = 0.0
    warned_day = None
    warned = False

    while True:
        try:
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            cfg = C.load(cfg_path)
            u = usage.today(today)
            status, remaining = rules.decide(now, cfg, u["seconds"], u["bonus_minutes"])

            if cfg["blocked_games"]:
                killed = games.kill_blocked(cfg["blocked_games"])
                for name in killed:
                    logging.info("Da dong game bi chan: %s", name)

            if status == "ok":
                if not W.is_locked():
                    usage.add_seconds(today, TICK_SECONDS)
                if warned_day != today:
                    warned_day, warned = today, False
                if (not warned) and remaining <= cfg["warn_before_minutes"] * 60:
                    W.notify("Nam Linh Digital Shield",
                             f"Còn khoảng {int(remaining // 60)} phút dùng máy hôm nay.")
                    logging.info("Canh bao: con %d giay", remaining)
                    warned = True
            else:
                if (time.time() - last_lock) > LOCK_COOLDOWN and not W.is_locked():
                    logging.info("Khoa may: %s", status)
                    W.lock_screen()
                    last_lock = time.time()
        except Exception:
            logging.exception("Loi trong vong lap")

        if once:
            break
        time.sleep(TICK_SECONDS)
