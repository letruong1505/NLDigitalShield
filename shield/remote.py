"""Lien lac voi Cloudflare Worker (relay): dong bo trang thai, nhan lenh, gui yeu cau xin gio.

Chi gui trang thai tong quat (da dung bao nhieu phut, dang khoa hay khong).
Khong gui lich su web, tu khoa tim kiem hay anh man hinh.
"""
import json
import os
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
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def new_device_credentials() -> dict:
    return {"device_id": "dev-" + uuid.uuid4().hex[:12], "secret": secrets.token_urlsafe(32)}


def _request(url: str, body: dict = None, headers: dict = None, method: str = "POST") -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"content-type": "application/json", "user-agent": "NamLinhShield/1.1", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        raise RemoteError(f"HTTP {e.code}", status=e.code) from e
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
        self.last_response = {}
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
        self.last_response = resp
        return resp.get("commands", [])

    def create_pair_code(self) -> dict:
        """Xin ma ghep 8 so de app phu huynh quet QR (dung 1 lan, het han sau 10 phut)."""
        return _request(self.base_url + "/api/device/pair-code", {}, self._headers())

    # ---- Dat lai mat khau phu huynh: phu huynh duyet tren dien thoai ----

    def reset_request(self) -> dict:
        """Tao (hoac lay lai) yeu cau dang cho. Tra ve {id, expires_in}."""
        resp = _request(self.base_url + "/api/device/reset-request", {}, self._headers())
        return {"id": str(resp.get("id", "")), "expires_in": int(resp.get("expires_in", 0))}

    def reset_status(self, request_id: str) -> str:
        resp = _request(self.base_url + "/api/device/reset-status?id=" + request_id, None, self._headers(),
                        method="GET")
        return str(resp.get("status", "unknown"))

    def reset_consume(self, request_id: str) -> bool:
        try:
            resp = _request(self.base_url + "/api/device/reset-consume", {"id": request_id}, self._headers())
        except RemoteError as e:
            if e.status == 409:
                return False
            raise
        return bool(resp.get("ok"))

    # ---- Khoa TOTP nam tren relay: may con chi hoi, khong bao gio nhan khoa ----

    def totp_status(self) -> bool:
        """Relay da co khoa TOTP cho may nay chua."""
        resp = _request(self.base_url + "/api/device/totp-status", None, self._headers(), method="GET")
        return bool(resp.get("has_totp"))

    def emergency_code(self) -> str:
        """Ma khan cap 8 so hien tai (doi moi 5 phut). Loi mang thi nem RemoteError."""
        resp = _request(self.base_url + "/api/device/emergency-code", None, self._headers(), method="GET")
        code = str(resp.get("code", ""))
        if len(code) != 8 or not code.isdigit():
            raise RemoteError("ma khan cap khong hop le")
        return code

    def verify_uninstall(self, code: str) -> bool:
        """Xac minh ma 6 so go cai dat. Sai thi False; bi khoa tam thoi thi nem RemoteError."""
        try:
            resp = _request(self.base_url + "/api/device/verify-uninstall", {"code": code}, self._headers())
        except RemoteError as e:
            if e.status == 403:
                return False
            if e.status == 429:
                raise RemoteError("Nhập sai nhiều lần. Thử lại sau vài phút.", status=429) from e
            raise
        return bool(resp.get("ok"))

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


def client_from_config(data_dir: str):
    """Tao Remote tu remote.json trong thu muc du lieu. Chua ghep thi tra ve None."""
    rc = load_config(os.path.join(data_dir, CONFIG_FILE))
    if not rc or not rc.get("url") or not rc.get("device_id") or not rc.get("secret"):
        return None
    return Remote(rc["url"], rc["device_id"], rc["secret"])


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


def policy_to_config(cfg: dict, policy: dict) -> dict:
    """Ghep chinh sach tu dien thoai vao cau hinh may con. Lich giong nhau cho ca 7 ngay."""
    new = dict(cfg)
    new["daily_limit_minutes"] = policy["daily_limit_minutes"]
    new["game_quota_minutes"] = policy["game_quota_minutes"]
    new["blocked_games"] = list(policy.get("blocked_apps", []))  # ten .exe, dong khi dang chay
    new["blocked_sites"] = list(policy.get("blocked_sites", []))
    new["block_youtube"] = policy["block_youtube"]
    new["block_shorts"] = policy["block_shorts"]
    new["block_gambling"] = policy["block_gambling"]
    new["track_apps"] = policy["track_apps"]
    new["blocked_names"] = list(policy.get("blocked_names", []))
    for key in ("block_adult", "block_social", "block_video", "block_game_web", "safe_search"):
        if key in policy:  # relay cu chua gui cac nhom nay: giu nguyen cai dat tren may
            new[key] = bool(policy[key])
    new["schedule"] = {str(i): {"start": policy["start"], "end": policy["end"]} for i in range(7)}
    return new
