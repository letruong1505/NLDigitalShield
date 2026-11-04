"""Giao dien dong lenh. Phu huynh dung cac lenh status / grant / set-limit / block-game.
Chay dich vu:  NamLinhShield.exe run
"""
import argparse
import getpass
import os
import sys
from datetime import datetime

from . import config as C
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


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="NamLinhShield")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="Chay dich vu giam sat")
    sub.add_parser("status", help="Xem thoi gian da dung hom nay")
    sub.add_parser("set-password", help="Dat hoac doi mat khau phu huynh")
    g = sub.add_parser("grant", help="Cong them phut cho hom nay")
    g.add_argument("minutes", type=int)
    s = sub.add_parser("set-limit", help="Dat gioi han phut moi ngay")
    s.add_argument("minutes", type=int)
    b = sub.add_parser("block-game", help="Them ten tien trinh game vao danh sach chan")
    b.add_argument("exe")
    u = sub.add_parser("unblock-game", help="Bo ten tien trinh khoi danh sach chan")
    u.add_argument("exe")
    args = ap.parse_args(argv)

    base = data_dir()
    cfg_path = os.path.join(base, "config.json")
    cfg = C.load(cfg_path)

    if args.cmd == "run":
        service.setup_logging(base)
        service.run(base)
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


if __name__ == "__main__":
    main()
