"""Vong lap chinh: lich, gioi han, game, chinh sach trinh duyet, canh bao, va dong bo relay."""
import logging
import os
import threading
import time
from datetime import datetime

from . import blocklist
from . import config as C
from . import games
from . import platform_win as W
from . import policy
from . import remote as R
from . import rules
from . import screenshot as S
from .usage import UsageStore

TICK_SECONDS = 5
LOCK_COOLDOWN = 30
REMOTE_EVERY = 30
POLICY_EVERY = 300


def setup_logging(data_dir: str) -> None:
    logging.basicConfig(
        filename=os.path.join(data_dir, "log.txt"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        encoding="utf-8",
    )


def _remote_sync(data_dir, usage, today, cfg, u, status, pending_acks):
    """Tra ve danh sach ack con can gui o lan sau. Loi mang khong lam dung vong lap."""
    rc = R.load_config(os.path.join(data_dir, R.CONFIG_FILE))
    if not rc:
        return pending_acks
    state_path = os.path.join(data_dir, R.STATE_FILE)
    try:
        client = R.Remote(rc["url"], rc["device_id"], rc["secret"])
        rstatus = {
            "date": today,
            "used_minutes": int(u["seconds"] // 60),
            "limit_minutes": cfg["daily_limit_minutes"] + u["bonus_minutes"],
            "state": status,
        }
        commands = client.sync(rstatus, pending_acks)
        state = R.load_state(state_path)
        new_acks = R.apply_commands(commands, state, usage, today, W.lock_screen, logging.info)
        R.save_state(state_path, state)
        return new_acks
    except R.RemoteError as e:
        logging.warning("Khong dong bo duoc voi relay: %s", e)
        return pending_acks


def _sync_policy(data_dir, cfg):
    domains = blocklist.domains_for(cfg, data_dir)
    if policy.sync_user(domains):
        logging.info("Da cap nhat chinh sach chan (%d ten mien)", len(domains))


def _screenshot_tick(data_dir, cfg, state):
    """Khi game duoc theo doi dang chay, chup va gui anh theo chu ky.

    Chup o luong rieng de khong lam tre vong lap. state["last"] la thoi diem chup gan nhat.
    """
    running = S.game_running(cfg["screenshot_games"]) and not W.is_locked()
    if not running:
        state["last"] = 0.0  # lan choi sau se chup ngay tu dau
        return
    if state.get("thread") and state["thread"].is_alive():
        return
    if time.time() - state["last"] < cfg["screenshot_every_minutes"] * 60:
        return
    if S.load_config(data_dir) is None:
        return
    state["last"] = time.time()
    # Bao cho con biet truoc khi chup, dung la thong bao da hua trong quy dinh.
    W.notify_corner("Nam Linh Digital Shield",
                    "Màn hình đang được chụp gửi phụ huynh theo cài đặt. Cảm ơn con.")
    caption = f"Nam Linh: {datetime.now().strftime('%H:%M %d/%m/%Y')}"
    t = threading.Thread(target=S.snap_and_send, args=(data_dir, caption), daemon=True)
    state["thread"] = t
    t.start()


def run(data_dir: str, once: bool = False) -> None:
    cfg_path = os.path.join(data_dir, "config.json")
    usage = UsageStore(os.path.join(data_dir, "usage.json"))
    last_lock = 0.0
    last_remote = 0.0
    last_policy = 0.0
    pending_acks = []
    warned = False
    shot_state = {"last": 0.0, "thread": None}

    while True:
        try:
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            cfg = C.load(cfg_path)
            u = usage.today(today)
            status, remaining = rules.decide(now, cfg, u["seconds"], u["bonus_minutes"])

            if cfg["blocked_games"]:
                for name in games.kill_blocked(cfg["blocked_games"]):
                    logging.info("Da dong game bi chan: %s", name)

            if time.time() - last_policy >= POLICY_EVERY:
                last_policy = time.time()
                _sync_policy(data_dir, cfg)

            if status == "ok":
                if not W.is_locked():
                    usage.add_seconds(today, TICK_SECONDS)
                threshold = cfg["warn_before_minutes"] * 60
                if remaining > threshold:
                    warned = False  # duoc cong them gio thi canh bao lai o lan sau
                elif not warned:
                    W.notify_corner("Nam Linh Digital Shield",
                                    f"Còn khoảng {int(remaining // 60)} phút dùng máy hôm nay. "
                                    "Hết giờ máy sẽ tự khóa.")
                    logging.info("Canh bao: con %d giay", remaining)
                    warned = True
            else:
                if (time.time() - last_lock) > LOCK_COOLDOWN and not W.is_locked():
                    logging.info("Khoa may: %s", status)
                    W.lock_screen()
                    last_lock = time.time()

            if cfg["screenshot_games"]:
                _screenshot_tick(data_dir, cfg, shot_state)

            if time.time() - last_remote >= REMOTE_EVERY:
                last_remote = time.time()
                u = usage.today(today)
                pending_acks = _remote_sync(data_dir, usage, today, cfg, u, status, pending_acks)
        except Exception:
            logging.exception("Loi trong vong lap")

        if once:
            break
        time.sleep(TICK_SECONDS)
