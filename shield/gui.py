"""Giao dien Windows (CustomTkinter, theo sang/toi cua he thong).

- Lan dau: thiet lap mat khau, gioi han, gio, game, ghep relay (tuy chon), tu khoi dong.
- Tab "Con": hien thoi gian con lai va gui yeu cau xin them gio (khong can mat khau).
- Tab "Phu huynh": mo khoa bang mat khau; xem thong ke, sua cai dat, cong gio, ghep relay, doi mat khau.
"""
import os
import socket
import subprocess
import sys
import webbrowser
from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

from . import appusage as AU
from . import config as C
from . import dnswatch as DW
from . import gamequota as GQ
from . import pairqr as P
from . import gamescan as GS
from . import recovery as RC
from . import snapshot as SN
from . import remote as R
from . import settings as S
from . import startup as SU
from .usage import UsageStore

ACCENT = "#2563EB"
ACCENT_HOVER = "#1D4ED8"
PAGES = ["Tổng quan", "Bảo vệ", "Thông báo", "Cài đặt"]
MUTED = ("#64748B", "#64748B")
CARD = ("#FFFFFF", "#FFFFFF")
ERR = "#DC2626"
OK = "#059669"
UNINSTALL_TASK = "NamLinhShieldUninstall"  # tac vu co quyen cao, tao luc cai dat (xem installer)


def _asset_path(name: str) -> str:
    """Duong dan file trong thu muc assets, ca khi chay tu exe (PyInstaller) lan khi chay bang Python."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


def _service_cmd() -> list:
    if getattr(sys, "frozen", False):
        return [sys.executable]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return [sys.executable, os.path.join(root, "run_shield.py")]


def start_service(base: str) -> None:
    """Chay dich vu nen. Neu da co mot dich vu dang chay, dich vu moi tu thoat (xem platform_win)."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    env = dict(os.environ, NLS_DATA_DIR=base)
    subprocess.Popen(_service_cmd() + ["run"], creationflags=flags, env=env)


def _exe_path():
    return sys.executable if getattr(sys, "frozen", False) else None


def _pc_name() -> str:
    return f"{os.environ.get('USERNAME', 'may-con')}@{socket.gethostname()}"[:60]


class App(ctk.CTk):
    def __init__(self, base: str):
        super().__init__()
        ctk.set_appearance_mode("light")  # nen trang, chu xanh theo thiet ke
        self.configure(fg_color="#EFF6FF")
        try:
            self.iconbitmap(_asset_path("app.ico"))
        except Exception:  # khong co file icon thi dung icon mac dinh
            pass
        ctk.set_default_color_theme("blue")
        self.base = base
        self.cfg_path = os.path.join(base, "config.json")
        self.remote_path = os.path.join(base, R.CONFIG_FILE)
        self.usage = UsageStore(os.path.join(base, "usage.json"))
        self.cfg = C.load(self.cfg_path)
        self.unlocked = False

        self.title("Nam Linh Digital")
        self.geometry("900x680")
        self.minsize(760, 560)
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=16, pady=16)

        if self.cfg.get("password"):
            self.show_home()
        else:
            self.show_setup()

    # ---------- tien ich ----------
    def _clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def _entry(self, parent, label="", show="", value=""):
        """Nhan co dinh phia tren, khong dung placeholder (de nguoi dung luon biet o do la gi)."""
        if label:
            ctk.CTkLabel(parent, text=label, text_color=MUTED, font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(6, 0))
        e = ctk.CTkEntry(parent, show=show, height=38)
        if value:
            e.insert(0, value)
        e.pack(fill="x", pady=(2, 6))
        return e

    def _label(self, parent, text, size=13, bold=False, muted=False, **kw):
        font = ctk.CTkFont(size=size, weight="bold" if bold else "normal")
        color = MUTED if muted else None
        lbl = ctk.CTkLabel(parent, text=text, font=font, text_color=color, justify="left", wraplength=640, **kw)
        lbl.pack(anchor="w", pady=(6, 0))
        return lbl

    def _card(self, parent, title, value, sub, progress=None):
        f = ctk.CTkFrame(parent, corner_radius=16, fg_color=CARD)
        ctk.CTkLabel(f, text=title, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=18, pady=(16, 0))
        ctk.CTkLabel(f, text=value, font=ctk.CTkFont(size=26, weight="bold"), text_color=ACCENT).pack(
            anchor="w", padx=18, pady=(2, 0))
        ctk.CTkLabel(f, text=sub, text_color=MUTED, font=ctk.CTkFont(size=12), wraplength=260,
                     justify="left").pack(anchor="w", padx=18, pady=(0, 12))
        if progress is not None:
            bar = ctk.CTkProgressBar(f, progress_color=ACCENT, height=8)
            bar.set(max(0.0, min(1.0, progress)))
            bar.pack(fill="x", padx=18, pady=(0, 16))
        return f

    def _remote_config(self):
        return R.load_config(self.remote_path)

    def _today(self) -> str:
        return datetime.now().strftime("%Y-%m-%d")

    # ---------- lan dau ----------
    def show_setup(self):
        self._clear()
        scroll = ctk.CTkScrollableFrame(self.body, fg_color="transparent")
        scroll.pack(fill="both", expand=True)
        self._label(scroll, "Thiết lập Nam Linh Digital", size=22, bold=True)
        self._label(scroll, "Chỉ cần làm một lần. Lần đầu nên chạy với quyền Administrator "
                            "(chuột phải > Run as administrator).", muted=True)

        self.e_p1 = self._entry(scroll, "Mật khẩu phụ huynh (tối thiểu 6 ký tự)", show="•")
        self.e_p2 = self._entry(scroll, "Nhập lại mật khẩu", show="•")
        from . import accounts as A
        self.e_child = self._entry(scroll, "Tên đăng nhập Windows của con. Máy chỉ có một tài khoản thì giữ nguyên; "
                                           "để trống để giám sát mọi tài khoản.",
                                   value=self.cfg.get("child_user", "") or A.current_user())
        self.e_limit = self._entry(scroll, "Giới hạn dùng máy mỗi ngày (phút)", value=str(self.cfg["daily_limit_minutes"]))
        start, end = S.first_schedule_times(self.cfg)
        self.e_start = self._entry(scroll, "Giờ bắt đầu cho phép (HH:MM)", value=start)
        self.e_end = self._entry(scroll, "Giờ kết thúc (HH:MM)", value=end)
        self._label(scroll, "Game cần chặn (mỗi dòng một tên, ví dụ Roblox.exe)", muted=True)
        self.t_games = ctk.CTkTextbox(scroll, height=80)
        self.t_games.pack(fill="x", pady=(4, 8))

        self._label(scroll, "Điện thoại phụ huynh (có thể bỏ qua, ghép sau)", bold=True)
        self.e_url = self._entry(scroll, "Địa chỉ relay (https://...)")
        self.e_token = self._entry(scroll, "Token phụ huynh", show="•")
        self.v_startup = ctk.BooleanVar(value=_exe_path() is not None)
        ctk.CTkCheckBox(scroll, text="Tự chạy khi con đăng nhập Windows", variable=self.v_startup).pack(anchor="w", pady=8)

        self.msg = ctk.CTkLabel(scroll, text="", text_color=ERR, wraplength=640, justify="left")
        self.msg.pack(anchor="w")
        ctk.CTkButton(scroll, text="Hoàn tất", height=42, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=self.finish_setup).pack(anchor="e", pady=12)

    def finish_setup(self):
        try:
            S.check_new_password(self.e_p1.get(), self.e_p2.get())
            cfg = S.apply_changes(self.cfg, self.e_limit.get(), self.e_start.get(),
                                  self.e_end.get(), self.t_games.get("1.0", "end"))
            cfg["password"] = C.hash_password(self.e_p1.get())
            cfg["child_user"] = self.e_child.get().strip()
            C.save(self.cfg_path, C.validate(cfg))
            self.cfg = cfg
            recovery_code = RC.issue(self.base)
            messagebox.showinfo(
                "Mã khôi phục",
                "Lưu mã này ở nơi an toàn (ví dụ giấy in hoặc ví mật khẩu).\n"
                "Mã dùng để đặt lại mật khẩu phụ huynh khi quên. Mã chỉ hiện MỘT lần:\n\n"
                + recovery_code)
        except PermissionError:
            self.msg.configure(text="Không ghi được thư mục dữ liệu. Chạy lại với quyền Administrator.")
            return
        except ValueError as e:
            self.msg.configure(text=str(e))
            return

        relay_note = ""
        url, token = self.e_url.get().strip(), self.e_token.get().strip()
        if url and token:
            try:
                creds = R.new_device_credentials()
                R.register(url, token, creds["device_id"], creds["secret"], _pc_name())
                R.save_config(self.remote_path, {"url": url.rstrip("/"), **creds})
            except R.RemoteError as e:
                relay_note = f"\n\nChưa ghép được relay ({e}). Bạn có thể ghép lại trong tab Phụ huynh."

        from . import admin
        from . import platform_win as PW
        if PW.is_admin():
            try:
                admin.secure_data_dir(self.base)
                count = admin.apply_machine_policy(self.base, self.cfg)
                admin_note = f"Đã áp chính sách chặn cho {count} tên miền."
            except (PermissionError, subprocess.CalledProcessError) as e:
                admin_note = f"Chưa áp được chính sách cấp máy: {e}"
            from . import accounts as A
            if A.is_child(self.cfg.get("child_user", ""), A.current_user())[0]:
                # Ban 1.4 khong bat giam sat o day, nen may chi co mot tai khoan phai cho lan dang nhap sau.
                start_service(self.base)
                messagebox.showinfo("Xong", admin_note + "\n\nĐã bật giám sát trên tài khoản này." + relay_note)
            else:
                messagebox.showinfo("Xong", admin_note +
                                    "\n\nBây giờ đăng nhập tài khoản con, giám sát sẽ tự bật." + relay_note)
            self.show_home()
            return

        if self.v_startup.get() and _exe_path():
            SU.install(SU.startup_folder(), _exe_path(), self.base)
        start_service(self.base)
        messagebox.showinfo("Xong", "Đã thiết lập. Dịch vụ đang chạy nền." + relay_note)
        self.show_home()

    # ---------- man hinh chinh ----------
    def show_home(self, select_parent=False):
        self._clear()
        self.nav = ctk.CTkSegmentedButton(self.body, values=PAGES, command=self._show_page,
                                          selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
                                          unselected_color=CARD[0], text_color=MUTED[0])
        self.nav.pack(fill="x", pady=(0, 12))
        self.page = ctk.CTkFrame(self.body, fg_color="transparent")
        self.page.pack(fill="both", expand=True)
        self._show_page("Cài đặt" if select_parent else "Tổng quan")

    def _show_page(self, name):
        self.nav.set(name)
        for w in self.page.winfo_children():
            w.destroy()
        if name == "Tổng quan":
            self._build_child(self.page)
        elif name == "Thông báo":
            self._build_notifications(self.page)
        else:
            self._build_parent(self.page, name)

    def _build_health(self, f):
        """The "Tinh trang bao ve": moi lop chan dang chay hay khong (doc nhip tim cua cac lop)."""
        from . import health as H
        from . import hostsfile as HF
        items = H.checks(H.read(self.base, H.USER_FILE), H.read(self.base, H.SYSTEM_FILE), HF.read_text())
        card = ctk.CTkFrame(f, corner_radius=12, fg_color=CARD)
        card.pack(fill="x", pady=(10, 0))
        title = "Đang bảo vệ đầy đủ" if H.all_ok(items) else "Có lớp bảo vệ chưa chạy"
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=OK if H.all_ok(items) else ERR).pack(anchor="w", padx=12, pady=(10, 2))
        for name, ok, detail in items:
            ctk.CTkLabel(card, text=("✓ " if ok else "✗ ") + name + ": " + detail, justify="left",
                         wraplength=640, text_color=None if ok else ERR).pack(anchor="w", padx=12, pady=1)
        ctk.CTkLabel(card, text="").pack(pady=2)

    def _build_notifications(self, f):
        self._label(f, "Thông báo hôm nay", size=18, bold=True)
        hits = self._dns_hits_today()
        if hits:
            self._label(f, "Trang web bị chặn:", bold=True)
            for h in hits:
                self._label(f, "• " + h, muted=True)
        else:
            self._label(f, "Chưa có thông báo mới.", muted=True)

    def _build_child(self, f):
        today = self._today()
        u = self.usage.today(today)
        limit = self.cfg["daily_limit_minutes"] + u["bonus_minutes"]
        used = int(u["seconds"] // 60)
        left = max(0, limit - used)

        self._label(f, f"Còn {left} phút dùng máy hôm nay", size=22, bold=True)
        self._label(f, f"Đã dùng {used} / {limit} phút", muted=True)
        self._build_health(f)

        grid = ctk.CTkFrame(f, fg_color="transparent")
        grid.pack(fill="x", pady=12)
        grid.grid_columnconfigure((0, 1), weight=1)
        self._card(grid, "Giờ chơi game",
                   f"{int(GQ.GameQuota(self.base).used_seconds(today) // 60)} phút",
                   "Chỉ tính khi game đã chọn đang chạy"
                   if self.cfg["game_quota_minutes"] else "Chưa đặt giới hạn game").grid(
            row=0, column=0, padx=6, pady=6, sticky="nsew")
        hits = self._dns_hits_today()
        self._card(grid, "Web bị chặn hôm nay", f"{len(hits)} trang",
                   ", ".join(hits[:3]) if hits else "Chưa có").grid(row=0, column=1, padx=6, pady=6, sticky="nsew")

        ctk.CTkLabel(f, text="Xin thêm giờ (phút, tối đa 240). Phụ huynh sẽ duyệt trên điện thoại.",
                     text_color=MUTED).pack(anchor="w", pady=(10, 4))
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(fill="x")
        e = ctk.CTkEntry(row, width=110, height=38)
        e.insert(0, "15")
        e.pack(side="left")
        msg = ctk.CTkLabel(f, text="", text_color=MUTED)
        msg.pack(anchor="w", pady=6)

        def send():
            try:
                minutes = S.parse_bonus(e.get())
                rc = self._remote_config()
                if not rc:
                    raise ValueError("Máy này chưa ghép với điện thoại phụ huynh.")
                R.Remote(rc["url"], rc["device_id"], rc["secret"]).request_minutes(minutes)
                msg.configure(text=f"Đã gửi yêu cầu xin {minutes} phút. Chờ phụ huynh duyệt.", text_color=OK)
            except (ValueError, R.RemoteError) as ex:
                msg.configure(text=str(ex), text_color=ERR)

        ctk.CTkButton(row, text="Gửi yêu cầu", height=38, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=send).pack(side="left", padx=8)

        # Go cai dat: 2 buoc (khoa go rieng, roi ma TOTP tren dien thoai phu huynh).
        ctk.CTkButton(f, text="Gỡ cài đặt…", height=32, fg_color="transparent", border_width=1,
                      border_color=ERR, text_color=ERR, hover_color=("#FEE2E2", "#3F1D1D"),
                      command=self._uninstall_flow).pack(anchor="e", pady=(18, 0))

    def _uninstall_flow(self):
        from tkinter import messagebox

        from . import device as D

        D.ensure_device(self.base, _pc_name())
        key = ctk.CTkInputDialog(text="Nhập khóa gỡ cài đặt (8 ký tự).\nPhụ huynh xem khóa này trên app điện thoại.",
                                 title="Gỡ cài đặt").get_input()
        if not key:
            return
        if not D.check_uninstall_key(self.base, key):
            messagebox.showerror("Gỡ cài đặt", "Khóa gỡ không đúng.")
            return
        code = ctk.CTkInputDialog(text="Nhập mã 6 số đang hiện trên app phụ huynh.",
                                  title="Gỡ cài đặt").get_input()
        if not code:
            return
        if not D.check_uninstall(self.base, code):
            messagebox.showerror("Gỡ cài đặt", "Mã 6 số không đúng, đã hết hạn, hoặc máy chưa có mạng "
                                               "để kiểm tra. Nếu nhập sai nhiều lần, thử lại sau 10 phút.")
            return
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(["schtasks", "/Run", "/TN", UNINSTALL_TASK], check=True,
                           creationflags=flags, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            messagebox.showerror("Gỡ cài đặt", "Không khởi chạy được trình gỡ. Liên hệ hỗ trợ.")
            return
        messagebox.showinfo("Gỡ cài đặt", "Đang gỡ cài đặt. Bảo vệ sẽ tắt khi hoàn tất.")

    def _dns_hits_today(self):
        import json
        try:
            with open(os.path.join(self.base, DW.FILE), encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return []
        if data.get("date") != self._today():
            return []
        return list(data.get("hosts", {}).keys())

    def _build_parent(self, f, page="Cài đặt"):
        if not self.unlocked:
            self._build_unlock(f, page)
            return

        scroll = ctk.CTkScrollableFrame(f, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        from . import device as D

        dev = D.ensure_device(self.base, _pc_name())
        if page == "Bảo vệ":
            scan_card = ctk.CTkFrame(scroll, corner_radius=12, fg_color=CARD)
            scan_card.pack(fill="x", pady=(0, 12))
            self._label(scan_card, "Quét game", size=14, bold=True)
            self._label(scan_card, "Quét ngay danh sách game đã cài và game online đang chạy, không cần chờ 5 phút.",
                        muted=True)
            scan_msg = ctk.CTkLabel(scan_card, text="", text_color=MUTED)
            scan_msg.pack(anchor="w", padx=12, pady=(0, 4))

            def scan_now():
                try:
                    games = GS.app_list()
                    SN.save_games(self.base, games)
                    scan_msg.configure(text=f"Đã quét: {len(games)} game.", text_color=OK)
                except Exception as ex:
                    scan_msg.configure(text=f"Quét thất bại: {ex}", text_color=ERR)

            ctk.CTkButton(scan_card, text="Quét game ngay", height=36, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          command=scan_now).pack(anchor="w", padx=12, pady=(0, 12))
            self._label(scroll, "Thống kê hôm nay", size=16, bold=True)
            apps = AU.AppUsage(self.base).today(self._today())
            top = list(apps.items())[:3]
            self._card(scroll, "Ứng dụng dùng nhiều",
                       (f"{top[0][0]} · {int(top[0][1] // 60)} phút" if top else "Chưa có dữ liệu"),
                       " · ".join(f"{k} {int(v // 60)} phút" for k, v in top[1:]) if len(top) > 1 else "").pack(
                fill="x", pady=4)

            em_card = ctk.CTkFrame(scroll, corner_radius=12, fg_color=CARD)
            em_card.pack(fill="x", pady=(0, 12))
            self._label(em_card, "Khóa khẩn cấp", size=14, bold=True)
            self._label(em_card, "Nhập mật khẩu Windows của tài khoản con. Khi phụ huynh bấm Khóa khẩn cấp trên điện thoại, "
                                 "mật khẩu sẽ tạm đổi thành mã 8 số (đổi mỗi 5 phút). Mở khóa sẽ khôi phục mật khẩu này.",
                        muted=True)
            from . import emergency as EM
            em_entry = ctk.CTkEntry(em_card, show="*", width=320, placeholder_text="Mật khẩu Windows của con")
            em_entry.pack(anchor="w", padx=12, pady=(4, 6))
            em_msg = ctk.CTkLabel(em_card, text="", text_color=MUTED, wraplength=640, justify="left")
            em_msg.pack(anchor="w", padx=12, pady=(0, 4))

            def save_emergency_password():
                pw = em_entry.get()
                user = os.environ.get("USERNAME", "")
                if EM.save_password(self.base, user, pw):
                    em_entry.delete(0, "end")
                    em_msg.configure(text="Đã lưu. Khóa khẩn cấp đã sẵn sàng.", text_color=ACCENT)
                else:
                    em_msg.configure(text="Mật khẩu không đúng với tài khoản đang đăng nhập.", text_color=MUTED)

            ctk.CTkButton(em_card, text="Lưu mật khẩu", command=save_emergency_password).pack(
                anchor="w", padx=12, pady=(0, 12))

            self._label(scroll, "Cộng thêm giờ hôm nay", size=16, bold=True)
            row = ctk.CTkFrame(scroll, fg_color="transparent")
            row.pack(fill="x")
            e_bonus = ctk.CTkEntry(row, width=110, height=38)
            e_bonus.insert(0, "15")
            e_bonus.pack(side="left")
            ctk.CTkLabel(row, text="phút").pack(side="left", padx=6)

            def grant():
                try:
                    minutes = S.parse_bonus(e_bonus.get())
                    self.usage.add_bonus(self._today(), minutes)
                    msg.configure(text=f"Đã cộng {minutes} phút hôm nay.", text_color=OK)
                except ValueError as ex:
                    msg.configure(text=str(ex), text_color=ERR)

            ctk.CTkButton(row, text="Cộng", height=38, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          command=grant).pack(side="left", padx=8)

            self._label(scroll, "Cài đặt", size=16, bold=True)
            start, end = S.first_schedule_times(self.cfg)
            e_limit = self._entry(scroll, "Giới hạn mỗi ngày (phút)", value=str(self.cfg["daily_limit_minutes"]))
            e_start = self._entry(scroll, "Giờ bắt đầu (HH:MM)", value=start)
            e_end = self._entry(scroll, "Giờ kết thúc (HH:MM)", value=end)
            e_gq = self._entry(scroll, "Giới hạn giờ game mỗi ngày (phút, 0 = tắt)",
                               value=str(self.cfg["game_quota_minutes"]))
            self._label(scroll, "Game cần chặn (mỗi dòng một tên)", muted=True)
            t_games = ctk.CTkTextbox(scroll, height=70)
            t_games.pack(fill="x", pady=(4, 8))
            t_games.insert("1.0", "\n".join(self.cfg["blocked_games"]))

            v_yt = ctk.BooleanVar(value=self.cfg.get("block_youtube", True))
            v_shorts = ctk.BooleanVar(value=self.cfg.get("block_shorts", True))
            v_gb = ctk.BooleanVar(value=self.cfg.get("block_gambling", True))
            v_track = ctk.BooleanVar(value=self.cfg.get("track_apps", True))
            ctk.CTkCheckBox(scroll, text="Chặn YouTube hoàn toàn", variable=v_yt).pack(anchor="w", pady=2)
            ctk.CTkCheckBox(scroll, text="Chặn YouTube Shorts", variable=v_shorts).pack(anchor="w", pady=2)
            ctk.CTkCheckBox(scroll, text="Chặn trang web cá độ", variable=v_gb).pack(anchor="w", pady=2)
            ctk.CTkCheckBox(scroll, text="Ghi thời gian dùng ứng dụng", variable=v_track).pack(anchor="w", pady=2)

            self._label(scroll, "Chặn theo nhóm (mọi trình duyệt)", bold=True)
            cat_vars = {}
            for key, text in [("block_adult", "Trang người lớn"), ("block_social", "Mạng xã hội"),
                              ("block_video", "Trang video và phim"), ("block_game_web", "Game trên web"),
                              ("safe_search", "Bắt buộc tìm kiếm an toàn (Google, Bing, YouTube)")]:
                cat_vars[key] = ctk.BooleanVar(value=self.cfg.get(key, key in ("block_adult", "safe_search")))
                ctk.CTkCheckBox(scroll, text=text, variable=cat_vars[key]).pack(anchor="w", pady=2)

            self._label(scroll, "Chế độ giờ học", bold=True)
            self._label(scroll, "Trong khung giờ này chỉ mở được các trang dưới đây trên Chrome và Edge; "
                                "các trình duyệt khác sẽ bị đóng.", muted=True)
            v_study = ctk.BooleanVar(value=self.cfg.get("study_mode", False))
            ctk.CTkCheckBox(scroll, text="Bật chế độ giờ học", variable=v_study).pack(anchor="w", pady=2)
            e_sstart = self._entry(scroll, "Bắt đầu (HH:MM)", value=self.cfg.get("study_start", "08:00"))
            e_send = self._entry(scroll, "Kết thúc (HH:MM)", value=self.cfg.get("study_end", "11:00"))
            self._label(scroll, "Trang được phép trong giờ học (mỗi dòng một tên miền)", muted=True)
            t_study = ctk.CTkTextbox(scroll, height=70)
            t_study.pack(fill="x", pady=(4, 8))
            t_study.insert("1.0", "\n".join(self.cfg.get("study_sites", [])))

            msg = ctk.CTkLabel(scroll, text="", text_color=MUTED, wraplength=640, justify="left")
            msg.pack(anchor="w", pady=4)

            def save():
                try:
                    new = S.apply_changes(self.cfg, e_limit.get(), e_start.get(), e_end.get(), t_games.get("1.0", "end"))
                    new["block_youtube"] = bool(v_yt.get())
                    new["block_shorts"] = bool(v_shorts.get())
                    new["block_gambling"] = bool(v_gb.get())
                    new["track_apps"] = bool(v_track.get())
                    new["game_quota_minutes"] = int(e_gq.get().strip() or "0")
                    for key, var in cat_vars.items():
                        new[key] = bool(var.get())
                    new["study_mode"] = bool(v_study.get())
                    new["study_start"] = e_sstart.get().strip()
                    new["study_end"] = e_send.get().strip()
                    new["study_sites"] = S.parse_domains(t_study.get("1.0", "end"))
                    self.cfg = C.validate(new)
                    how = C.save_or_queue(self.cfg_path, self.cfg)
                    msg.configure(text="Đã lưu cài đặt. Danh sách chặn sẽ cập nhật trong khoảng 1 phút."
                                  + (" (Lớp bảo vệ hệ thống sẽ áp thay đổi.)" if how == "queued" else ""),
                                  text_color=OK)
                except (ValueError, PermissionError) as ex:
                    msg.configure(text=str(ex), text_color=ERR)

            ctk.CTkButton(scroll, text="Lưu cài đặt", height=40, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          command=save).pack(anchor="e", pady=6)

            def apply_admin():
                from . import admin
                try:
                    count = admin.apply_machine_policy(self.base, self.cfg)
                    msg.configure(text=f"Đã áp chính sách cấp máy cho {count} tên miền. Khởi động lại trình duyệt.",
                                  text_color=OK)
                except (PermissionError, subprocess.CalledProcessError):
                    msg.configure(text="Cần chạy app bằng quyền Administrator để áp chính sách cấp máy.", text_color=ERR)

            ctk.CTkButton(scroll, text="Áp chính sách cấp máy (cần Administrator)", height=36,
                          fg_color="transparent", border_width=1, border_color=ACCENT, text_color=ACCENT,
                          hover_color=("#EDE9FE", "#312E81"), command=apply_admin).pack(anchor="e", pady=4)

        else:
            self._build_update_card(scroll)

            key_card = ctk.CTkFrame(scroll, corner_radius=12, fg_color=CARD)
            key_card.pack(fill="x", pady=(0, 12))
            self._label(key_card, "Khóa gỡ cài đặt", size=14, bold=True)
            self._label(key_card, "Nhập khóa này trên app phụ huynh. Khi trẻ gỡ, cần khóa này và mã 6 số trên điện thoại.",
                        muted=True)
            ctk.CTkLabel(key_card, text=dev.get("uninstall_key", ""), font=ctk.CTkFont(size=22, weight="bold"),
                         text_color=ACCENT).pack(anchor="w", padx=12, pady=(0, 10))
            self._label(key_card, "Mã 6 số để gỡ được tạo trên relay, không lưu trên máy này. Cần có mạng khi gỡ.",
                        muted=True)

            qr_card = ctk.CTkFrame(scroll, corner_radius=12, fg_color=CARD)
            qr_card.pack(fill="x", pady=(0, 12))
            self._label(qr_card, "Ghép điện thoại bằng QR", size=14, bold=True)
            self._label(qr_card, "Trên điện thoại, mở Nam Linh Digital, bấm Quét QR rồi đưa camera vào mã này. "
                                 "Không cần nhập gì thêm.", muted=True)
            qr_img = ctk.CTkLabel(qr_card, text="")
            qr_img.pack(padx=12, pady=6)
            qr_msg = ctk.CTkLabel(qr_card, text="", text_color=MUTED, wraplength=640, justify="left")
            qr_msg.pack(anchor="w", padx=12)

            def make_qr():
                rc = self._remote_config()
                if not rc:
                    qr_msg.configure(text="Máy này chưa ghép với relay. Hãy ghép relay trước.", text_color=ERR)
                    return
                try:
                    pair = R.Remote(rc["url"], rc["device_id"], rc["secret"]).create_pair_code()
                    payload = P.build_payload(rc["url"], pair["code"], dev["uninstall_key"])
                    pil = P.make_qr_image(payload)
                except (R.RemoteError, OSError, ValueError, KeyError) as ex:
                    qr_msg.configure(text=f"Không tạo được mã QR: {ex}", text_color=ERR)
                    return
                qr_image = ctk.CTkImage(light_image=pil, dark_image=pil, size=(260, 260))
                qr_img.configure(image=qr_image, text="")
                qr_img.image = qr_image  # giu tham chieu de khong bi thu hoi
                qr_msg.configure(text="Mã có hiệu lực 10 phút và chỉ dùng được một lần. "
                                      "Tạo mã mới nếu hết hạn.", text_color=MUTED)

            ctk.CTkButton(qr_card, text="Tạo mã QR", height=38, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          command=make_qr).pack(anchor="w", padx=12, pady=(4, 12))

            self._label(scroll, "Điện thoại phụ huynh", size=16, bold=True)
            rc = self._remote_config()
            self._label(scroll, ("Đã ghép: " + rc["url"]) if rc else "Chưa ghép", muted=True)
            e_url = self._entry(scroll, "Địa chỉ relay (https://...)", value=rc["url"] if rc else "")
            e_token = self._entry(scroll, "Token phụ huynh", show="•")

            def pair():
                url, token = e_url.get().strip(), e_token.get().strip()
                if not url or not token:
                    msg.configure(text="Nhập đủ địa chỉ relay và token.", text_color=ERR)
                    return
                try:
                    creds = R.new_device_credentials()
                    R.register(url, token, creds["device_id"], creds["secret"], _pc_name())
                    R.save_config(self.remote_path, {"url": url.rstrip("/"), **creds})
                    msg.configure(text="Đã ghép đôi. Mở trang phụ huynh để duyệt yêu cầu.", text_color=OK)
                except R.RemoteError as ex:
                    msg.configure(text=f"Ghép thất bại: {ex}", text_color=ERR)

            def unpair():
                if not rc:
                    return
                if messagebox.askyesno("Hủy ghép", "Máy này sẽ không còn nhận lệnh từ điện thoại phụ huynh. Tiếp tục?"):
                    if os.path.exists(self.remote_path):
                        os.remove(self.remote_path)
                    msg.configure(text="Đã hủy ghép trên máy này.", text_color=MUTED)

            row2 = ctk.CTkFrame(scroll, fg_color="transparent")
            row2.pack(fill="x", pady=4)
            ctk.CTkButton(row2, text="Ghép", height=36, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          command=pair).pack(side="left")
            ctk.CTkButton(row2, text="Hủy ghép", height=36, fg_color="transparent", border_width=1,
                          border_color=MUTED, text_color=("#111827", "#F9FAFB"), command=unpair).pack(side="left", padx=8)
            if rc:
                ctk.CTkButton(row2, text="Mở trang phụ huynh", height=36, fg_color="transparent",
                              border_width=1, border_color=ACCENT, text_color=ACCENT,
                              command=lambda: webbrowser.open(rc["url"])).pack(side="left")

            self._label(scroll, "Tự khởi động", size=16, bold=True)
            v_startup = ctk.BooleanVar(value=SU.is_installed(SU.startup_folder()))

            def toggle_startup():
                if not _exe_path():
                    msg.configure(text="Tự khởi động chỉ dùng được với file exe.", text_color=ERR)
                    v_startup.set(False)
                    return
                if v_startup.get():
                    SU.install(SU.startup_folder(), _exe_path(), self.base)
                    msg.configure(text="Đã bật tự khởi động.", text_color=OK)
                else:
                    SU.remove(SU.startup_folder())
                    msg.configure(text="Đã tắt tự khởi động.", text_color=MUTED)

            ctk.CTkCheckBox(scroll, text="Tự chạy khi con đăng nhập Windows", variable=v_startup,
                            command=toggle_startup).pack(anchor="w", pady=4)

            self._label(scroll, "Đổi mật khẩu phụ huynh", size=16, bold=True)
            n1 = self._entry(scroll, "Mật khẩu mới", show="•")
            n2 = self._entry(scroll, "Nhập lại", show="•")

            def change_pw():
                try:
                    S.check_new_password(n1.get(), n2.get())
                    self.cfg["password"] = C.hash_password(n1.get())
                    C.save_or_queue(self.cfg_path, self.cfg)
                    msg.configure(text="Đã đổi mật khẩu.", text_color=OK)
                except (ValueError, PermissionError) as ex:
                    msg.configure(text=str(ex), text_color=ERR)

            ctk.CTkButton(scroll, text="Đổi mật khẩu", height=36, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          command=change_pw).pack(anchor="e", pady=6)


    def _build_update_card(self, parent):
        """Kiem tra va cai ban moi. Chi hien o phan Cai dat (sau mat khau phu huynh)."""
        import threading
        from . import emergency as EM
        from . import updater as UPD

        card = ctk.CTkFrame(parent, corner_radius=12, fg_color=CARD)
        card.pack(fill="x", pady=(0, 12))
        self._label(card, "Cập nhật phần mềm", size=14, bold=True)
        self._label(card, f"Phiên bản đang dùng: {UPD.current_version()}", muted=True)
        msg = ctk.CTkLabel(card, text="", text_color=MUTED, wraplength=640, justify="left")
        msg.pack(anchor="w", pady=4)
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", pady=4)
        pending = {}

        def show(text, color=MUTED):
            msg.configure(text=text, text_color=color)

        def on_checked(info, newer):
            if not newer:
                show(f"Bạn đang dùng bản mới nhất ({UPD.current_version()}).", OK)
                btn_install.configure(state="disabled")
                return
            pending["info"] = info
            show(f"Có bản mới {info['version']}. Bấm \"Cài bản mới\" để cập nhật.", ACCENT)
            btn_install.configure(state="normal")

        def check():
            show("Đang kiểm tra...")
            def work():
                try:
                    info = UPD.fetch_manifest()
                    newer = UPD.is_newer(info["version"], UPD.current_version())
                    self.after(0, lambda: on_checked(info, newer))
                except UPD.UpdateError as ex:
                    self.after(0, lambda: show(str(ex), ERR))
            threading.Thread(target=work, daemon=True).start()

        def install():
            info = pending.get("info")
            if not info:
                return
            # Chi chan khi dang o che do khoa khan cap (mat khau dang doi). Khong dung PW2.is_locked():
            # ham do tra ve khoa sai khi app chay tu GUI, nen bo qua.
            if EM.load_state(self.base).get("active"):
                show("Chưa cập nhật: máy đang ở chế độ khóa khẩn cấp. Hãy tắt khóa khẩn cấp rồi thử lại.", ERR)
                return
            show("Đang tải bản cập nhật, vui lòng chờ...")
            def work():
                try:
                    path = UPD.download(info, os.path.join(self.base, "update"))
                    UPD.launch_installer(path, os.path.join(self.base, "update-setup.log"))
                    self.after(0, lambda: show("Đang cài đặt. Ứng dụng sẽ tự khởi động lại sau khi xong.", OK))
                except (UPD.UpdateError, OSError) as ex:
                    self.after(0, lambda: show(str(ex), ERR))
            threading.Thread(target=work, daemon=True).start()

        ctk.CTkButton(row, text="Kiểm tra cập nhật", height=36, fg_color="transparent", border_width=1,
                      border_color=ACCENT, text_color=ACCENT, command=check).pack(side="left")
        btn_install = ctk.CTkButton(row, text="Cài bản mới", height=36, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                    state="disabled", command=install)
        btn_install.pack(side="left", padx=8)

    def _build_unlock(self, f, page="Cài đặt"):
        box = ctk.CTkFrame(f, corner_radius=16, fg_color=CARD)
        box.pack(expand=True, padx=40, pady=40, fill="both")
        self._label(box, "Khu vực phụ huynh", size=20, bold=True)
        self._label(box, "Nhập mật khẩu phụ huynh để xem và thay đổi cài đặt.", muted=True)
        pw = self._entry(box, "Mật khẩu phụ huynh", show="•")
        err = ctk.CTkLabel(box, text="", text_color=ERR)
        err.pack(anchor="w")

        def unlock():
            if C.check_password(pw.get(), self.cfg.get("password")):
                self.unlocked = True
                self._show_page(page)
            else:
                err.configure(text="Sai mật khẩu.")

        ctk.CTkButton(box, text="Mở khóa", height=40, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=unlock).pack(anchor="e", pady=12)
        ctk.CTkButton(box, text="Quên mật khẩu?", height=32, fg_color="transparent", text_color=ACCENT,
                      hover_color=CARD, command=self._open_reset).pack(anchor="e")

    def _open_reset(self):
        """Dat lai mat khau phu huynh: (1) nhap ma khoi phuc, hoac (2) cho phu huynh duyet tren dien thoai."""
        top = ctk.CTkToplevel(self)
        top.title("Đặt lại mật khẩu phụ huynh")
        top.geometry("460x600")
        top.transient(self)
        top.grab_set()
        box = ctk.CTkScrollableFrame(top, fg_color="transparent")
        box.pack(fill="both", expand=True, padx=16, pady=16)
        state = {"poll": None, "req": None}
        msg = ctk.CTkLabel(box, text="", text_color=ERR, wraplength=400, justify="left")
        msg.pack(anchor="w")

        def close():
            if state["poll"]:
                top.after_cancel(state["poll"])
            top.destroy()

        top.protocol("WM_DELETE_WINDOW", close)

        def finish(via, req_id=None):
            """Form mat khau moi, dung sau khi da xac minh bang ma khoi phuc hoac duyet tren dien thoai."""
            form = ctk.CTkFrame(box, fg_color="transparent")
            form.pack(fill="x", pady=(14, 0))
            self._label(form, "Mật khẩu phụ huynh mới", size=14, bold=True)
            n1 = self._entry(form, "Mật khẩu mới", show="•")
            n2 = self._entry(form, "Nhập lại", show="•")

            def save():
                try:
                    S.check_new_password(n1.get(), n2.get())
                except ValueError as ex:
                    msg.configure(text=str(ex))
                    return
                if via == "phone":
                    rc = self._remote_config()
                    try:
                        ok = R.Remote(rc["url"], rc["device_id"], rc["secret"]).reset_consume(req_id)
                    except (R.RemoteError, TypeError, KeyError) as ex:
                        msg.configure(text=f"Không xác nhận được với relay: {ex}")
                        return
                    if not ok:
                        msg.configure(text="Yêu cầu đã hết hạn. Hãy gửi lại.")
                        return
                self.cfg["password"] = C.hash_password(n1.get())
                try:
                    C.save_or_queue(self.cfg_path, self.cfg)
                except OSError:
                    msg.configure(text="Không ghi được thư mục dữ liệu. Chạy lại với quyền Administrator.")
                    return
                new_code = RC.issue(self.base) if via == "code" else None
                close()
                if new_code:
                    messagebox.showinfo("Mã khôi phục mới",
                                        "Mã khôi phục cũ đã hết hiệu lực. Lưu mã mới (chỉ hiện một lần):\n\n"
                                        + new_code)
                self.unlocked = True
                self._show_page("Cài đặt")

            ctk.CTkButton(form, text="Lưu mật khẩu mới", height=40, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          command=save).pack(anchor="e", pady=10)

        # Cach 1: ma khoi phuc
        self._label(box, "Cách 1: nhập mã khôi phục 16 ký tự đã lưu khi cài đặt.", muted=True)
        code_entry = self._entry(box, "Mã khôi phục")

        def use_code():
            if RC.check(self.base, code_entry.get()):
                msg.configure(text="")
                finish("code")
            else:
                msg.configure(text="Mã khôi phục không đúng.")

        ctk.CTkButton(box, text="Dùng mã khôi phục", height=36, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=use_code).pack(anchor="e", pady=(0, 12))

        # Cach 2: phu huynh duyet tren dien thoai
        self._label(box, "Cách 2: gửi yêu cầu tới điện thoại phụ huynh. Mở app và bấm Duyệt (hết hạn sau 10 phút).",
                    muted=True)
        status = ctk.CTkLabel(box, text="", text_color=MUTED, wraplength=400, justify="left")
        status.pack(anchor="w")

        def poll():
            rc = self._remote_config()
            try:
                st = R.Remote(rc["url"], rc["device_id"], rc["secret"]).reset_status(state["req"])
            except (R.RemoteError, TypeError, KeyError):
                state["poll"] = top.after(5000, poll)
                return
            if st == "approved":
                status.configure(text="Phụ huynh đã duyệt.", text_color=OK)
                finish("phone", state["req"])
                return
            if st in ("denied", "expired", "unknown"):
                labels = {"denied": "Phụ huynh đã từ chối.", "expired": "Yêu cầu đã hết hạn.",
                          "unknown": "Không tìm thấy yêu cầu."}
                status.configure(text=labels[st], text_color=ERR)
                return
            state["poll"] = top.after(5000, poll)

        def send_request():
            rc = self._remote_config()
            if not rc:
                msg.configure(text="Máy này chưa ghép với relay, không gửi được yêu cầu.")
                return
            try:
                state["req"] = R.Remote(rc["url"], rc["device_id"], rc["secret"]).reset_request()["id"]
            except (R.RemoteError, KeyError) as ex:
                msg.configure(text=f"Không gửi được yêu cầu: {ex}")
                return
            msg.configure(text="")
            status.configure(text="Đã gửi yêu cầu. Đang chờ phụ huynh duyệt...", text_color=MUTED)
            if state["poll"]:
                top.after_cancel(state["poll"])
            state["poll"] = top.after(5000, poll)

        ctk.CTkButton(box, text="Gửi yêu cầu tới điện thoại", height=36, fg_color="transparent",
                      border_width=1, border_color=ACCENT, text_color=ACCENT,
                      command=send_request).pack(anchor="e", pady=(6, 0))


def launch(base: str) -> None:
    app = App(base)
    app.mainloop()
