"""Lien lac voi Cloudflare Worker (relay): dong bo trang thai, nhan lenh, gui yeu cau xin gio.

Chi gui trang thai tong quat (da dung bao nhieu phut, dang khoa hay khong).
Khong gui lich su web, tu khoa tim kiem hay anh man hinh.
"""
import json
import secrets
import urllib.error
import urllib.request
import uuid

TIMEOUT = 10
CONFIG_FILE = "remote.json"
STATE_FILE = "remote_state.json"
MAX_APPLIED = 200
MAX_MINUTES = 240


class RemoteError(Exception):
    pass


def new_device_credentials() -> dict:
    return {"device_id": "dev-" + uuid.uuid4().hex[:12], "secret": secrets.token_urlsafe(32)}


def _request(url: str, body: dict, headers: dict) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"content-type": "application/json", "user-agent": "NamLinhShield/1.1", **headers},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        raise RemoteError(f"HTTP {e.code}") from e
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise RemoteError(str(e)) from e


def register(base_url: str, parent_token: str, device_id: str, secret: str, name: str) -> dict:
    return _request(
        base_url.rstrip("/") + "/api/device/register",
        {"device_id": device_id, "secret": secret, "name": name},
        {"authorization": "Bearer " + parent_token},
    )


class Remote:
    def __init__(self, base_url: str, device_id: str, secret: str):
        self.base_url = base_url.rstrip("/")
        self.device_id = device_id
        self.secret = secret

    def _headers(self) -> dict:
        return {"authorization": "Bearer " + self.secret, "x-device-id": self.device_id}

    def sync(self, status: dict, acks: list) -> list:
        """Gui trang thai va ack; tra ve danh sach lenh dang cho."""
        resp = _request(
            self.base_url + "/api/device/sync",
            {"status": status, "acks": acks},
            self._headers(),
        )
        return resp.get("commands", [])

    def create_pair_code(self) -> dict:
        """Xin ma ghep 8 so de app phu huynh quet QR (dung 1 lan, het han sau 10 phut)."""
        return _request(self.base_url + "/api/device/pair-code", {}, self._headers())

    def request_minutes(self, minutes: int) -> dict:
        if not (1 <= minutes <= MAX_MINUTES):
            raise ValueError(f"So phut phai tu 1 den {MAX_MINUTES}")
        return _request(self.base_url + "/api/device/request", {"minutes": minutes}, self._headers())


def load_config(path: str):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save_config(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_state(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"applied": []}


def save_state(path: str, state: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f)


def apply_commands(commands: list, state: dict, usage, today: str, lock_fn, log=lambda m: None,
                   handlers=None) -> list:
    """Ap dung cac lenh chua thuc hien. Tra ve danh sach id can gui ack.

    Lenh da ap dung duoc ghi vao state["applied"] de tranh cong gio hai lan
    neu server gui lai lenh (vi du khi ack bi mat mang).
    """
    applied = list(state.get("applied", []))
    acks = []
    for cmd in commands:
        cid = cmd.get("id")
        if not cid:
            continue
        if cid not in applied:
            kind = cmd.get("type")
            if kind == "grant_minutes":
                minutes = int(cmd.get("minutes", 0))
                if 1 <= minutes <= MAX_MINUTES:
                    usage.add_bonus(today, minutes)
                    log(f"Phu huynh cong them {minutes} phut")
            elif kind == "lock_now":
                log("Phu huynh yeu cau khoa may")
                lock_fn()
            elif kind in (handlers or {}):
                # Lenh nao that bai thi khong xac nhan, server gui lai o lan dong bo sau.
                if handlers[kind]() is False:
                    log(f"Lenh {kind} chua thuc hien duoc, se thu lai")
                    continue
            else:
                log(f"Bo qua lenh khong ho tro: {kind}")
            applied.append(cid)
        acks.append(cid)
    state["applied"] = applied[-MAX_APPLIED:]
    return acks
