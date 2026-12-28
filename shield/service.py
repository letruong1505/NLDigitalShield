"""Vong lap chinh: lich, gioi han, game, chinh sach trinh duyet, canh bao, va dong bo relay."""
import logging
import os
import threading
import time
from datetime import datetime

from . import appusage as AU
from . import blocklist
from . import device as DV
from . import emergency as EM
from . import config as C
from . import dnswatch as DW
from . import gamequota as GQ
from . import gamescan as GS
from . import games
from . import platform_win as W
from . import policy
from . import remote as R
from . import rules
from . import screenshot as S
from . import snapshot as SN
from .usage import UsageStore

TICK_SECONDS = 5
LOCK_PROCESSES = {"lockapp.exe", "logonui.exe"}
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


def _relay_code_fn(data_dir):
    """Ham lay ma khan cap 8 so tu relay (khoa TOTP nam tren server). Loi thi tra ve None."""
    def fetch(now):
        client = R.client_from_config(data_dir)
        if client is None:
            return None
        try:
            return client.emergency_code()
        except R.RemoteError as e:
            logging.warning("Khong lay duoc ma khan cap: %s", e)
            return None
    return fetch


def _emergency_handlers(data_dir):
    return {
        "emergency_lock": lambda: EM.start(data_dir, _relay_code_fn(data_dir), time.time(), W.lock_screen),
        "emergency_unlock": lambda: EM.stop(data_dir),
        "scan_games": lambda: _scan_games_now(data_dir),
    }


def _scan_games_now(data_dir):
    """Phu huynh bam Quet ung dung: quet va day danh sach moi len relay o lan dong bo tiep theo."""
    try:
        SN.save_games(data_dir, GS.app_list())
        logging.info("Phu huynh yeu cau quet game")
        return True
    except Exception:
        logging.exception("Quet game theo lenh that bai")
        return False


def _emergency_tick(data_dir):
    try:
        EM.rotate(data_dir, _relay_code_fn(data_dir), time.time())
    except Exception:
        logging.exception("Doi ma khan cap that bai")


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
            "snapshot": SN.build(data_dir, today, cfg),
        }
        commands = client.sync(rstatus, pending_acks)
        state = R.load_state(state_path)
        _apply_remote_policy(data_dir, client.last_response, state)
        new_acks = R.apply_commands(commands, state, usage, today, W.lock_screen, logging.info,
                                    handlers=_emergency_handlers(data_dir))
        R.save_state(state_path, state)
        try:
            DV.migrate_totp(data_dir, client)  # may cu: xoa khoa TOTP khoi may sau khi relay da co
        except Exception:
            logging.exception("Chuyen khoa TOTP len relay that bai")
        return new_acks
    except R.RemoteError as e:
        logging.warning("Khong dong bo duoc voi relay: %s", e)
        return pending_acks


def _apply_remote_policy(data_dir, resp, state):
    """Ap chinh sach moi tu dien thoai. Chi ap khi phien ban moi hon phien ban da ap."""
    policy = resp.get("policy")
    version = int(resp.get("policy_version") or 0)
    if not policy or version <= int(state.get("policy_version") or 0):
        return
    cfg_path = os.path.join(data_dir, "config.json")
    try:
        new = R.policy_to_config(C.load(cfg_path), policy)
        how = C.save_or_queue(cfg_path, C.validate(new))
        state["policy_version"] = version
        logging.info("Da nhan chinh sach tu dien thoai (phien ban %s, %s)", version, how)
    except (ValueError, OSError) as ex:
        logging.warning("Khong ap duoc chinh sach tu dien thoai: %s", ex)


def _sync_policy(data_dir, cfg):
    domains = blocklist.domains_for(cfg, data_dir)
    if policy.sync_user(domains):
        logging.info("Da cap nhat chinh sach chan (%d ten mien)", len(domains))
    if cfg["track_dns"] and policy.set_doh_off():
        logging.info("Da tat DNS qua HTTPS trong Chrome/Edge")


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
    W.notify_corner("Nam Linh Digital",
                    "Màn hình đang được chụp gửi phụ huynh theo cài đặt. Cảm ơn con.")
    caption = f"Nam Linh: {datetime.now().strftime('%H:%M %d/%m/%Y')}"
    t = threading.Thread(target=S.snap_and_send, args=(data_dir, caption), daemon=True)
    state["thread"] = t
    t.start()


def _game_quota_tick(data_dir, cfg, today, state):
    """Dem gio choi game va canh bao/khoa khi het quota. state giu cache thu muc game va co canh bao."""
    if cfg["game_quota_minutes"] <= 0:
        return "off"
    if time.time() - state.get("dirs_at", 0) > 300:
        state["dirs"] = GS.collect_install_dirs()
        state["dirs_at"] = time.time()
    quota = GQ.GameQuota(data_dir)
    playing = bool(GS.running_game_procs(state["dirs"])) and not W.is_locked()
    if playing:
        quota.add_seconds(today, TICK_SECONDS)
    used = quota.used_seconds(today)
    st, remaining = GQ.status(cfg["game_quota_minutes"], cfg["game_warn_minutes"], used)
    if st == "warn" and not state.get("warned"):
        state["warned"] = True
        W.notify_corner("Nam Linh Digital",
                        f"Còn khoảng {int(remaining // 60)} phút chơi game hôm nay. Hết giờ máy sẽ khóa.")
        logging.info("Canh bao quota game: con %d giay", remaining)
    if st == "ok":
        state["warned"] = False
    if st == "exhausted" and playing and (time.time() - state.get("locked_at", 0)) > LOCK_COOLDOWN:
        logging.info("Het quota game, khoa man hinh")
        W.lock_screen()
        state["locked_at"] = time.time()
    return st


def _tracking_tick(data_dir, cfg, today, state):
    """Ghi thoi gian dung ung dung (khi may mo, khong bi khoa) va kiem tra DNS theo chu ky 60 giay."""
    if cfg["track_apps"]:
        locked = W.is_locked()
        name = "" if locked else AU.foreground_process_name()
        # Man hinh khoa cua Windows (LockApp, LogonUI) khong phai ung dung cua con: khong tinh gio.
        if name.lower() in LOCK_PROCESSES:
            locked = True
            name = ""
        if not locked and name:
            AU.AppUsage(data_dir).add(today, name, TICK_SECONDS)
        SN.save_current(data_dir, name)
    if cfg["track_dns"] and time.time() - state.get("dns_at", 0) >= 60:
        state["dns_at"] = time.time()
        blocked = set(blocklist.domains_for(cfg, data_dir, limit=10**9))
        domains = DW.read_dns_cache()
        if domains:
            found = DW.DnsHits(data_dir).record(today, domains, blocked)
            if found:
                logging.info("Ten mien trong danh sach da duoc phan giai: %d muc", len(set(found)))


def run(data_dir: str, once: bool = False, reason: str = "Đang chạy") -> None:
    from . import accounts as A
    from . import health as H
    user = A.current_user()
    last_hb = 0.0
    cfg_path = os.path.join(data_dir, "config.json")
    usage = UsageStore(os.path.join(data_dir, "usage.json"))
    last_lock = 0.0
    last_remote = 0.0
    last_status = None
    last_policy = 0.0
    pending_acks = []
    warned = False
    shot_state = {"last": 0.0, "thread": None}
    game_state = {"dirs": [], "dirs_at": 0.0, "warned": False, "locked_at": 0.0}
    track_state = {"dns_at": 0.0}

    while True:
        try:
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            cfg = C.load(cfg_path)
            u = usage.today(today)
            status, remaining = rules.decide(now, cfg, u["seconds"], u["bonus_minutes"])
            if status != last_status:
                # Doi trang thai (vi du het gio): bao phu huynh ngay, khong doi chu ky 30 giay.
                last_status = status
                last_remote = 0.0

            if cfg["blocked_games"]:
                for name in games.kill_blocked(cfg["blocked_games"]):
                    logging.info("Da dong game bi chan: %s", name)
            for name in games.kill_named(cfg.get("blocked_names", [])):
                logging.info("Da dong ung dung theo ten phu huynh nhap: %s", name)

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
                    W.notify_corner("Nam Linh Digital",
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

            _game_quota_tick(data_dir, cfg, today, game_state)
            _tracking_tick(data_dir, cfg, today, track_state)
            _emergency_tick(data_dir)

            if time.time() - game_state.get("games_at", 0) >= 300:
                game_state["games_at"] = time.time()
                try:
                    SN.save_games(data_dir, GS.app_list())
                except Exception:
                    logging.exception("Quet game that bai")

            if time.time() - last_remote >= REMOTE_EVERY:
                last_remote = time.time()
                u = usage.today(today)
                pending_acks = _remote_sync(data_dir, usage, today, cfg, u, status, pending_acks)
        except Exception:
            logging.exception("Loi trong vong lap")

        if time.time() - last_hb >= 30:
            last_hb = time.time()
            H.write(data_dir, H.USER_FILE, {"running": True, "user": user, "reason": reason})

        if once:
            break
        time.sleep(TICK_SECONDS)
