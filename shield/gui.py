"""Giao dien Windows (tkinter) cho phu huynh va con.

- Lan dau: thiet lap mat khau, gioi han, gio, game, ghep relay (tuy chon), tu khoi dong.
- Tab "Xin them gio": con gui yeu cau, khong can mat khau.
- Tab "Phu huynh": mo khoa bang mat khau, luu cai dat, cong gio, doi mat khau, huy ghep.
"""
import os
import subprocess
import sys
import webbrowser
from datetime import datetime

import tkinter as tk
from tkinter import messagebox, ttk

from . import config as C
from . import remote as R
from . import settings as S
from . import startup as SU
from .usage import UsageStore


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


class App(tk.Tk):
    def __init__(self, base: str):
        super().__init__()
        self.base = base
        self.cfg_path = os.path.join(base, "config.json")
        self.remote_path = os.path.join(base, R.CONFIG_FILE)
        self.usage = UsageStore(os.path.join(base, "usage.json"))
        self.cfg = C.load(self.cfg_path)
        self.unlocked = False

        self.title("Nam Linh Digital Shield")
        self.geometry("480x620")
        self.minsize(440, 520)
        self.body = ttk.Frame(self, padding=12)
        self.body.pack(fill="both", expand=True)

        if self.cfg.get("password"):
            self.show_home()
        else:
            self.show_setup()

    # ---------- tien ich ----------
    def _clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def _field(self, parent, label, default="", show=""):
        ttk.Label(parent, text=label).pack(anchor="w", pady=(8, 0))
        var = tk.StringVar(value=default)
        ttk.Entry(parent, textvariable=var, show=show).pack(fill="x")
        return var

    def _remote_config(self):
        return R.load_config(self.remote_path)

    def _used_text(self) -> str:
        today = datetime.now().strftime("%Y-%m-%d")
        u = self.usage.today(today)
        limit = self.cfg["daily_limit_minutes"] + u["bonus_minutes"]
        return f"Đã dùng {int(u['seconds'] // 60)} / {limit} phút hôm nay"

    def _pc_name(self) -> str:
        import socket
        return f"{os.environ.get('USERNAME', 'may-con')}@{socket.gethostname()}"[:60]

    # ---------- lan dau ----------
    def show_setup(self):
        self._clear()
        ttk.Label(self.body, text="Thiết lập lần đầu", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        ttk.Label(self.body,
                  text="Lần đầu cần chạy với quyền Administrator (chuột phải > Run as administrator) "
                       "để tạo thư mục dữ liệu.",
                  foreground="#666", wraplength=440).pack(anchor="w")
        self.v_p1 = self._field(self.body, "Mật khẩu phụ huynh (tối thiểu 6 ký tự)", show="*")
        self.v_p2 = self._field(self.body, "Nhập lại mật khẩu", show="*")
        self.v_limit = self._field(self.body, "Giới hạn dùng máy mỗi ngày (phút)", str(self.cfg["daily_limit_minutes"]))
        start, end = S.first_schedule_times(self.cfg)
        self.v_start = self._field(self.body, "Giờ bắt đầu cho phép (HH:MM)", start)
        self.v_end = self._field(self.body, "Giờ kết thúc (HH:MM)", end)
        ttk.Label(self.body, text="Game cần chặn (mỗi dòng một tên, ví dụ Roblox.exe)").pack(anchor="w", pady=(8, 0))
        self.t_games = tk.Text(self.body, height=4)
        self.t_games.pack(fill="x")
        ttk.Separator(self.body).pack(fill="x", pady=8)
        ttk.Label(self.body, text="Ghép với điện thoại phụ huynh (có thể bỏ qua, ghép sau trong tab Phụ huynh)").pack(anchor="w")
        self.v_url = self._field(self.body, "Địa chỉ relay (https://...)")
        self.v_token = self._field(self.body, "Token phụ huynh", show="*")
        self.v_startup = tk.BooleanVar(value=_exe_path() is not None)
        ttk.Checkbutton(self.body, text="Tự chạy khi con đăng nhập Windows (chỉ dùng file exe)",
                        variable=self.v_startup).pack(anchor="w", pady=6)
        self.msg = ttk.Label(self.body, text="", foreground="#b91c1c", wraplength=440)
        self.msg.pack(anchor="w")
        ttk.Button(self.body, text="Hoàn tất", command=self.finish_setup).pack(anchor="e", pady=8)

    def finish_setup(self):
        try:
            S.check_new_password(self.v_p1.get(), self.v_p2.get())
            cfg = S.apply_changes(self.cfg, self.v_limit.get(), self.v_start.get(),
                                  self.v_end.get(), self.t_games.get("1.0", "end"))
            cfg["password"] = C.hash_password(self.v_p1.get())
            C.save(self.cfg_path, cfg)
            self.cfg = cfg
        except PermissionError:
            self.msg.config(text="Không ghi được thư mục dữ liệu. Chạy lại với quyền Administrator.")
            return
        except ValueError as e:
            self.msg.config(text=str(e))
            return

        relay_note = ""
        url, token = self.v_url.get().strip(), self.v_token.get().strip()
        if url and token:
            try:
                creds = R.new_device_credentials()
                R.register(url, token, creds["device_id"], creds["secret"], self._pc_name())
                R.save_config(self.remote_path, {"url": url.rstrip("/"), **creds})
            except R.RemoteError as e:
                relay_note = f"\n\nChưa ghép được relay ({e}). Bạn có thể ghép lại trong tab Phụ huynh."

        from . import admin
        from . import platform_win as PW
        if PW.is_admin():
            # Chay bang quyen Administrator: khoa thu muc du lieu va ap chinh sach cap may.
            # Dich vu phai chay trong tai khoan con, nen KHONG khoi dong o day.
            try:
                admin.secure_data_dir(self.base)
                count = admin.apply_machine_policy(self.base, self.cfg)
                admin_note = f"Đã áp chính sách chặn cho {count} tên miền."
            except (PermissionError, subprocess.CalledProcessError) as e:
                admin_note = f"Chưa áp được chính sách cấp máy: {e}"
            messagebox.showinfo(
                "Xong",
                admin_note + "\n\nBây giờ đăng nhập tài khoản con và mở lại app để bật dịch vụ." + relay_note,
            )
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
        nb = ttk.Notebook(self.body)
        nb.pack(fill="both", expand=True)
        child = ttk.Frame(nb, padding=12)
        parent = ttk.Frame(nb, padding=12)
        nb.add(child, text="Xin thêm giờ")
        nb.add(parent, text="Phụ huynh")
        self._build_child(child)
        self._build_parent(parent)
        if select_parent:
            nb.select(parent)

    def _build_child(self, f):
        ttk.Label(f, text=self._used_text(), font=("Segoe UI", 12)).pack(anchor="w")
        ttk.Label(f, text="Xin thêm giờ (phút, tối đa 240). Phụ huynh sẽ duyệt trên điện thoại.",
                  foreground="#666", wraplength=430).pack(anchor="w", pady=(10, 0))
        v = tk.StringVar(value="15")
        ttk.Entry(f, textvariable=v).pack(fill="x", pady=4)
        msg = ttk.Label(f, text="", wraplength=430)
        msg.pack(anchor="w", pady=6)

        def send():
            try:
                minutes = S.parse_bonus(v.get())
                rc = self._remote_config()
                if not rc:
                    raise ValueError("Máy này chưa ghép với điện thoại phụ huynh.")
                R.Remote(rc["url"], rc["device_id"], rc["secret"]).request_minutes(minutes)
                msg.config(text=f"Đã gửi yêu cầu xin {minutes} phút. Chờ phụ huynh duyệt.")
            except (ValueError, R.RemoteError) as e:
                msg.config(text=str(e))

        ttk.Button(f, text="Gửi yêu cầu", command=send).pack(anchor="e")

    def _build_parent(self, f):
        if not self.unlocked:
            pw = self._field(f, "Mật khẩu phụ huynh", show="*")
            err = ttk.Label(f, text="", foreground="#b91c1c")
            err.pack(anchor="w")

            def unlock():
                if C.check_password(pw.get(), self.cfg.get("password")):
                    self.unlocked = True
                    self.show_home(select_parent=True)
                else:
                    err.config(text="Sai mật khẩu.")

            ttk.Button(f, text="Mở khóa", command=unlock).pack(anchor="e", pady=8)
            return

        start, end = S.first_schedule_times(self.cfg)
        v_limit = self._field(f, "Giới hạn mỗi ngày (phút)", str(self.cfg["daily_limit_minutes"]))
        v_start = self._field(f, "Giờ bắt đầu (HH:MM)", start)
        v_end = self._field(f, "Giờ kết thúc (HH:MM)", end)
        ttk.Label(f, text="Game cần chặn (mỗi dòng một tên)").pack(anchor="w", pady=(8, 0))
        t_games = tk.Text(f, height=4)
        t_games.pack(fill="x")
        t_games.insert("1.0", "\n".join(self.cfg["blocked_games"]))
        v_yt = tk.BooleanVar(value=self.cfg.get("block_youtube", True))
        v_shorts = tk.BooleanVar(value=self.cfg.get("block_shorts", True))
        v_gb = tk.BooleanVar(value=self.cfg.get("block_gambling", True))
        ttk.Checkbutton(f, text="Chặn YouTube hoàn toàn (tắt nếu chỉ muốn chặn Shorts)",
                        variable=v_yt).pack(anchor="w", pady=(6, 0))
        ttk.Checkbutton(f, text="Chặn YouTube Shorts", variable=v_shorts).pack(anchor="w")
        ttk.Checkbutton(f, text="Chặn trang web cá độ", variable=v_gb).pack(anchor="w")
        msg = ttk.Label(f, text="", wraplength=430)

        def save():
            try:
                new = S.apply_changes(self.cfg, v_limit.get(), v_start.get(), v_end.get(),
                                      t_games.get("1.0", "end"))
                new["block_youtube"] = bool(v_yt.get())
                new["block_shorts"] = bool(v_shorts.get())
                new["block_gambling"] = bool(v_gb.get())
                self.cfg = C.validate(new)
                C.save(self.cfg_path, self.cfg)
                msg.config(text="Đã lưu cài đặt. Chính sách trình duyệt sẽ cập nhật trong vài phút.")
            except (ValueError, PermissionError) as e:
                msg.config(text=str(e))

        ttk.Button(f, text="Lưu cài đặt", command=save).pack(anchor="e", pady=6)

        def apply_admin():
            from . import admin
            try:
                count = admin.apply_machine_policy(self.base, self.cfg)
                msg.config(text=f"Đã áp chính sách cấp máy cho {count} tên miền. Khởi động lại trình duyệt.")
            except (PermissionError, subprocess.CalledProcessError) as e:
                msg.config(text="Cần chạy app bằng quyền Administrator để áp chính sách cấp máy.")

        ttk.Button(f, text="Áp chính sách cấp máy (cần Administrator)", command=apply_admin).pack(anchor="e")

        ttk.Separator(f).pack(fill="x", pady=8)
        ttk.Label(f, text="Cộng thêm giờ hôm nay").pack(anchor="w")
        row = ttk.Frame(f)
        row.pack(fill="x")
        v_bonus = tk.StringVar(value="15")
        ttk.Entry(row, textvariable=v_bonus, width=8).pack(side="left")
        ttk.Label(row, text="phút").pack(side="left", padx=4)

        def grant():
            try:
                minutes = S.parse_bonus(v_bonus.get())
                self.usage.add_bonus(datetime.now().strftime("%Y-%m-%d"), minutes)
                msg.config(text=f"Đã cộng {minutes} phút hôm nay.")
            except ValueError as e:
                msg.config(text=str(e))

        ttk.Button(row, text="Cộng", command=grant).pack(side="left", padx=6)

        ttk.Separator(f).pack(fill="x", pady=8)
        ttk.Label(f, text="Ghép điện thoại phụ huynh").pack(anchor="w")
        rc = self._remote_config()
        ttk.Label(f, text=("Đã ghép: " + rc["url"]) if rc else "Chưa ghép", foreground="#666",
                  wraplength=430).pack(anchor="w")
        v_url = self._field(f, "Địa chỉ relay (https://...)", rc["url"] if rc else "")
        v_token = self._field(f, "Token phụ huynh", show="*")

        def pair():
            url, token = v_url.get().strip(), v_token.get().strip()
            if not url or not token:
                msg.config(text="Nhập đủ địa chỉ relay và token.")
                return
            try:
                creds = R.new_device_credentials()
                R.register(url, token, creds["device_id"], creds["secret"], self._pc_name())
                R.save_config(self.remote_path, {"url": url.rstrip("/"), **creds})
                msg.config(text="Đã ghép đôi. Mở trang phụ huynh để duyệt yêu cầu.")
            except R.RemoteError as e:
                msg.config(text=f"Ghép thất bại: {e}")

        def unpair():
            if not rc:
                return
            if messagebox.askyesno("Hủy ghép", "Máy này sẽ không còn nhận lệnh từ điện thoại phụ huynh. Tiếp tục?"):
                if os.path.exists(self.remote_path):
                    os.remove(self.remote_path)
                msg.config(text="Đã hủy ghép trên máy này.")

        row2 = ttk.Frame(f)
        row2.pack(fill="x", pady=4)
        ttk.Button(row2, text="Ghép", command=pair).pack(side="left")
        ttk.Button(row2, text="Hủy ghép", command=unpair).pack(side="left", padx=6)
        if rc:
            ttk.Button(row2, text="Mở trang phụ huynh", command=lambda: webbrowser.open(rc["url"])).pack(side="left")

        ttk.Separator(f).pack(fill="x", pady=8)
        v_startup = tk.BooleanVar(value=SU.is_installed(SU.startup_folder()))
        def toggle_startup():
            if not _exe_path():
                msg.config(text="Tự khởi động chỉ dùng được với file exe.")
                v_startup.set(False)
                return
            if v_startup.get():
                SU.install(SU.startup_folder(), _exe_path(), self.base)
                msg.config(text="Đã bật tự khởi động.")
            else:
                SU.remove(SU.startup_folder())
                msg.config(text="Đã tắt tự khởi động.")
        ttk.Checkbutton(f, text="Tự chạy khi con đăng nhập Windows", variable=v_startup,
                        command=toggle_startup).pack(anchor="w")

        ttk.Separator(f).pack(fill="x", pady=8)
        ttk.Label(f, text="Đổi mật khẩu phụ huynh").pack(anchor="w")
        n1 = self._field(f, "Mật khẩu mới", show="*")
        n2 = self._field(f, "Nhập lại", show="*")

        def change_pw():
            try:
                S.check_new_password(n1.get(), n2.get())
                self.cfg["password"] = C.hash_password(n1.get())
                C.save(self.cfg_path, self.cfg)
                msg.config(text="Đã đổi mật khẩu.")
            except (ValueError, PermissionError) as e:
                msg.config(text=str(e))

        ttk.Button(f, text="Đổi mật khẩu", command=change_pw).pack(anchor="e", pady=4)
        f.pack_propagate(True)
        msg.pack(anchor="w", pady=4)


def launch(base: str) -> None:
    app = App(base)
    app.mainloop()
