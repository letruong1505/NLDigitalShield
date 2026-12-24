"""Giao dien dong lenh.

Phu huynh:  set-password, grant, set-limit, block-game, unblock-game, status, pair, unpair
Con/may:    run (dich vu), request <phut> (xin them gio)
"""
import argparse
import getpass
import logging
import os
import socket
import sys
from datetime import datetime

from . import config as C
from . import platform_win as W
from . import remote as R
from . import service
from .usage import UsageStore


def data_dir() -> str:
    base = os.environ.get("NLS_DATA_DIR") or os.path.join(
        os.environ.get("PROGRAMDATA", os.path.dirname(os.path.abspath(sys.argv[0]))),
        "NamLinhShield",
    )
    os.makedirs(base, exist_ok=True)
    return base


def require_password(cfg: dict) -> None:
    if not cfg.get("password"):
        sys.exit("Chua dat mat khau. Chay: NamLinhShield.exe set-password")
    pw = getpass.getpass("Mat khau phu huynh: ")
    if not C.check_password(pw, cfg["password"]):
        sys.exit("Sai mat khau.")


def _uninstall_prompt() -> int:
    """Hop thoai nhap ma 6 so. Tra ve 0 neu ma dung, 1 neu huy hoac sai."""
    import tkinter as tk
    from tkinter import messagebox, simpledialog

    from . import device as D

    root = tk.Tk()
    root.withdraw()
    try:
        code = simpledialog.askstring(
            "Gỡ cài đặt Nam Linh Digital",
            "Nhập mã 6 số hiện trên app phụ huynh:", parent=root)
        if code is None:
            return 1
        if D.check_uninstall(data_dir(), code.strip()):
            return 0
        messagebox.showerror("Gỡ cài đặt",
                             "Mã không đúng hoặc máy chưa được liên kết với app phụ huynh.")
        return 1
    finally:
        root.destroy()


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        # Nhan dup file exe khong kem tham so: mo giao dien.
        from . import gui
        try:
            base = data_dir()
        except OSError:
            sys.exit("Khong tao duoc thu muc du lieu. Chay lai voi quyen Administrator.")
        gui.launch(base)
        return

    ap = argparse.ArgumentParser(prog="NamLinhShield")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="Chay dich vu giam sat (trong tai khoan cua con)")
    sub.add_parser("system-agent", help="Lop bao ve he thong (chay quyen SYSTEM, do trinh cai dat tao)")
    sub.add_parser("cleanup-machine", help="Go file hosts va chinh sach trinh duyet (dung khi go cai dat)")
    cu = sub.add_parser("check-uninstall", help="Kiem tra ma go cai dat (thoat 0 neu dung, 1 neu sai)")
    cu.add_argument("code")
    sub.add_parser("uninstall-prompt", help="Hop thoai nhap ma go cai dat (dung boi trinh go cai dat)")
    sub.add_parser("status", help="Xem thoi gian da dung hom nay")
    sub.add_parser("set-password", help="Dat hoac doi mat khau phu huynh")
    g = sub.add_parser("grant", help="Cong them phut cho hom nay (tai may)")
    g.add_argument("minutes", type=int)
    s = sub.add_parser("set-limit", help="Dat gioi han phut moi ngay")
    s.add_argument("minutes", type=int)
    b = sub.add_parser("block-game", help="Them ten tien trinh game vao danh sach chan")
    b.add_argument("exe")
    u = sub.add_parser("unblock-game", help="Bo ten tien trinh khoi danh sach chan")
    u.add_argument("exe")
    p = sub.add_parser("pair", help="Ghep may voi relay Cloudflare (phu huynh nhap token)")
    p.add_argument("url", help="Dia chi Worker, vi du https://namlinh-shield-relay.<ten>.workers.dev")
    sub.add_parser("unpair", help="Huy ghep may voi relay (can mat khau phu huynh)")
    sub.add_parser("admin-setup", help="Chay bang Administrator: khoa thu muc du lieu va ap chinh sach chan cap may")
    r = sub.add_parser("request", help="Xin them gio tu may con (gui cho phu huynh duyet)")
    r.add_argument("minutes", type=int)
    args = ap.parse_args(argv)

    if args.cmd == "check-uninstall":
        from . import device as D
        sys.exit(0 if D.check_uninstall(data_dir(), args.code) else 1)

    if args.cmd == "uninstall-prompt":
        sys.exit(_uninstall_prompt())

    base = data_dir()
    cfg_path = os.path.join(base, "config.json")
    remote_path = os.path.join(base, R.CONFIG_FILE)
    cfg = C.load(cfg_path)

    if args.cmd == "run":
        from . import accounts as A
        from . import health as H
        service.setup_logging(base)
        user = A.current_user()
        ok, reason = A.is_child(cfg.get("child_user", ""), user)
        if not ok:
            # Ban 1.4 thoat im lang o day nen phu huynh khong biet vi sao khong chan. Gio ghi lai ly do.
            logging.warning("Khong giam sat: %s", reason)
            H.write(base, H.USER_FILE, {"running": False, "user": user, "reason": reason})
            return
        if not W.acquire_single_instance():
            return
        logging.info("Bat dau giam sat: %s", reason)
        service.run(base, reason=reason)
    elif args.cmd == "system-agent":
        from . import sysagent
        sysagent.run(base)
    elif args.cmd == "cleanup-machine":
        from . import sysagent
        sysagent.cleanup_machine()
    elif args.cmd == "status":
        u_now = UsageStore(os.path.join(base, "usage.json")).today(
            datetime.now().strftime("%Y-%m-%d"))
        limit = cfg["daily_limit_minutes"] + u_now["bonus_minutes"]
        print(f"Da dung hom nay: {int(u_now['seconds'] // 60)} phut / {limit} phut")
    elif args.cmd == "set-password":
        pw1 = getpass.getpass("Mat khau moi: ")
        pw2 = getpass.getpass("Nhap lai: ")
        if pw1 != pw2 or len(pw1) < 6:
            sys.exit("Mat khau khong khop hoac qua ngan (toi thieu 6 ky tu).")
        if cfg.get("password"):
            require_password(cfg)
        cfg["password"] = C.hash_password(pw1)
        C.save(cfg_path, cfg)
        print("Da dat mat khau.")
    elif args.cmd == "grant":
        require_password(cfg)
        UsageStore(os.path.join(base, "usage.json")).add_bonus(
            datetime.now().strftime("%Y-%m-%d"), args.minutes)
        print(f"Da cong them {args.minutes} phut hom nay.")
    elif args.cmd == "set-limit":
        require_password(cfg)
        cfg["daily_limit_minutes"] = args.minutes
        C.save(cfg_path, cfg)
        print(f"Gioi han moi: {args.minutes} phut/ngay.")
    elif args.cmd == "block-game":
        require_password(cfg)
        if args.exe.lower() not in {x.lower() for x in cfg["blocked_games"]}:
            cfg["blocked_games"].append(args.exe)
        C.save(cfg_path, cfg)
        print(f"Da chan: {args.exe}")
    elif args.cmd == "unblock-game":
        require_password(cfg)
        cfg["blocked_games"] = [x for x in cfg["blocked_games"]
                                if x.lower() != args.exe.lower()]
        C.save(cfg_path, cfg)
        print(f"Da bo chan: {args.exe}")
    elif args.cmd == "pair":
        if not cfg.get("password"):
            sys.exit("Hay dat mat khau truoc: NamLinhShield.exe set-password")
        require_password(cfg)
        parent_token = getpass.getpass("Token phu huynh (nhap tren relay): ")
        creds = R.new_device_credentials()
        name = f"{os.environ.get('USERNAME', 'may-con')}@{socket.gethostname()}"[:60]
        try:
            R.register(args.url, parent_token, creds["device_id"], creds["secret"], name)
        except R.RemoteError as e:
            sys.exit(f"Ghep doi that bai: {e}")
        R.save_config(remote_path, {"url": args.url.rstrip("/"), **creds})
        print(f"Da ghep doi. Ma may: {creds['device_id']}")
    elif args.cmd == "unpair":
        require_password(cfg)
        if os.path.exists(remote_path):
            os.remove(remote_path)
        print("Da huy ghep doi.")
    elif args.cmd == "admin-setup":
        from . import admin
        try:
            admin.secure_data_dir(base)
            count = admin.apply_machine_policy(base, cfg)
        except PermissionError as e:
            sys.exit(str(e))
        print(f"Da khoa thu muc du lieu va ap chinh sach chan {count} ten mien cho Chrome va Edge.")
        print("Khoi dong lai trinh duyet de chinh sach co hieu luc.")
    elif args.cmd == "request":
        rc = R.load_config(remote_path)
        if not rc:
            sys.exit("May chua ghep doi voi relay. Nho phu huynh chay: NamLinhShield.exe pair <url>")
        try:
            R.Remote(rc["url"], rc["device_id"], rc["secret"]).request_minutes(args.minutes)
        except (R.RemoteError, ValueError) as e:
            sys.exit(f"Gui yeu cau that bai: {e}")
        print(f"Da gui yeu cau xin {args.minutes} phut. Cho phu huynh duyet.")


if __name__ == "__main__":
    main()
