"""Lop bao ve he thong (v1.5): chay quyen SYSTEM qua tac vu NamLinhShieldSystem.

Vi sao can: ban 1.4 chay trong tai khoan cua con, khong co quyen Administrator, nen
- file hosts va chinh sach cap may chi duoc ghi mot lan luc cai, sau do khong cap nhat;
- con dong cua so hoac tat tien trinh la mat het giam sat.

Lop nay chay ngoai phien cua con, con khong tat duoc bang Task Manager (khong co quyen), va:
1. Ghi file hosts + chinh sach Chrome/Edge (HKLM) moi khi danh sach chan thay doi.
2. Bat tim kiem an toan, che do gio hoc (chi cho vao trang da duyet).
3. Dong game bi chan va trinh duyet khac Chrome/Edge trong gio hoc.
4. Khi het gio hoac ngoai khung gio ma man hinh van mo qua 60 giay (lop trong phien bi tat),
   ngat phien de Windows ve man hinh dang nhap.
"""
import hashlib
import json
import logging
import os
import time
from datetime import datetime

from . import __version__
from . import accounts as A
from . import blocklist
from . import config as C
from . import games
from . import health as H
from . import hostsfile
from . import platform_win as W
from . import policy
from . import rules
from . import safesearch as SS
from .usage import UsageStore

TICK = 5
WEB_EVERY = 60
ENFORCE_EVERY = 15
HEARTBEAT_EVERY = 30
GRACE_SECONDS = 60
DISCONNECT_COOLDOWN = 60

# Trinh duyet khong nhan chinh sach Chrome/Edge: dong trong gio hoc de khong lach duoc.
OTHER_BROWSERS = {"firefox.exe", "browser.exe", "opera.exe", "brave.exe", "vivaldi.exe",
                  "chromium.exe", "waterfox.exe", "librewolf.exe", "tor.exe", "yandex.exe"}


def study_active(cfg: dict, now: datetime) -> bool:
    if not cfg.get("study_mode") or not cfg.get("study_sites"):
        return False
    window = {str(now.weekday()): {"start": cfg["study_start"], "end": cfg["study_end"]}}
    return rules.allowed_now(now, window)


def web_plan(cfg: dict, data_dir: str, now: datetime) -> dict:
    """Ke hoach chan web (thuan, test duoc): danh sach cho trinh duyet, cho hosts, che do gio hoc."""
    active = study_active(cfg, now)
    return {
        "policy_domains": blocklist.domains_for(cfg, data_dir),
        "hosts_domains": blocklist.domains_for(cfg, data_dir, limit=10**9),
        "overrides": SS.host_overrides(cfg),
        "allow": list(cfg.get("study_sites", [])) if active else None,
        "safe_search": bool(cfg.get("safe_search", True)),
        "study_active": active,
    }


def plan_signature(plan: dict) -> str:
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest()


def should_disconnect(status: str, session, is_child: bool, bad_since, now: float, last_disconnect: float):
    """Tra ve (ngat_phien, bad_since_moi). Chi ngat khi tinh trang xau keo dai qua GRACE_SECONDS."""
    open_screen = bool(session) and session.get("active") and session.get("unlocked")
    if status == "ok" or not open_screen or not is_child:
        return False, None
    if bad_since is None:
        return False, now
    if now - bad_since >= GRACE_SECONDS and now - last_disconnect >= DISCONNECT_COOLDOWN:
        return True, None
    return False, bad_since


class SystemAgent:
    def __init__(self, data_dir: str):
        self.base = data_dir
        self.cfg_path = os.path.join(data_dir, "config.json")
        self.usage = UsageStore(os.path.join(data_dir, "usage.json"))
        self.last_sig = None
        self.last_web = 0.0
        self.last_enforce = 0.0
        self.last_hb = 0.0
        self.bad_since = None
        self.last_disconnect = 0.0
        self.state = {"hosts_entries": 0, "safe_search": None, "study_active": False, "error": None}

    def apply_web(self, cfg, now: datetime, force: bool = False) -> bool:
        plan = web_plan(cfg, self.base, now)
        sig = plan_signature(plan)
        hosts_ok = hostsfile.has_section(hostsfile.read_text())
        if not force and sig == self.last_sig and hosts_ok:
            return False
        policy.sync_machine_full(plan["policy_domains"], allow=plan["allow"],
                                 safe_search=plan["safe_search"], doh_off=True)
        count = hostsfile.apply(plan["hosts_domains"], overrides=plan["overrides"])
        self.last_sig = sig
        self.state.update(hosts_entries=count, safe_search=plan["safe_search"],
                          study_active=plan["study_active"], error=None)
        logging.info("Da ap chan web: %d dong hosts, %d ten mien trinh duyet, gio hoc=%s",
                     count, len(plan["policy_domains"]), plan["study_active"])
        return True

    def enforce(self, cfg, now: datetime) -> None:
        today = now.strftime("%Y-%m-%d")
        u = self.usage.today(today)
        status, _ = rules.decide(now, cfg, u["seconds"], u["bonus_minutes"])
        session = W.console_session()
        is_child = bool(session) and A.is_child(cfg.get("child_user", ""), session.get("user", ""))[0]
        go, self.bad_since = should_disconnect(status, session, is_child, self.bad_since,
                                               time.time(), self.last_disconnect)
        if go:
            logging.info("Het gio/ngoai gio ma man hinh van mo: ngat phien %s", session.get("id"))
            if W.disconnect_session(session["id"]):
                self.last_disconnect = time.time()

    def tick(self) -> None:
        now = datetime.now()
        if C.apply_pending(self.base):
            logging.info("Da ap cai dat moi tu app/dien thoai")
            self.last_web = 0.0  # ap chan web ngay
        cfg = C.load(self.cfg_path)
        t = time.time()
        if t - self.last_web >= WEB_EVERY:
            self.last_web = t
            try:
                self.apply_web(cfg, now)
            except Exception as e:
                self.state["error"] = f"Không ghi được danh sách chặn: {e}"
                logging.exception("Ap chan web that bai")
        killed = games.kill_blocked(cfg["blocked_games"]) if cfg["blocked_games"] else []
        killed += games.kill_named(cfg.get("blocked_names", []))
        if self.state.get("study_active"):
            killed += games.kill_blocked(OTHER_BROWSERS)
        for name in killed:
            logging.info("Da dong: %s", name)
        if t - self.last_enforce >= ENFORCE_EVERY:
            self.last_enforce = t
            try:
                self.enforce(cfg, now)
            except Exception:
                logging.exception("Kiem tra khoa may that bai")
        if t - self.last_hb >= HEARTBEAT_EVERY:
            self.last_hb = t
            H.write(self.base, H.SYSTEM_FILE, dict(self.state, version=__version__))


def run(data_dir: str) -> None:
    logging.basicConfig(filename=os.path.join(data_dir, "log_system.txt"), level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")
    if not W.acquire_global_mutex():
        return
    try:
        from . import admin
        admin.secure_data_dir(data_dir)
    except Exception:
        logging.exception("Khong khoa duoc thu muc du lieu")
    agent = SystemAgent(data_dir)
    logging.info("Lop he thong bat dau (phien ban %s)", __version__)
    while True:
        try:
            agent.tick()
        except Exception:
            logging.exception("Loi vong lap he thong")
        time.sleep(TICK)


def cleanup_machine() -> None:
    """Go file hosts va chinh sach Nam Linh (trinh go cai dat goi)."""
    try:
        hostsfile.remove()
    except OSError:
        pass
    policy.clear_all()
