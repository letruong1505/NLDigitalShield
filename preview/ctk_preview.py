"""Ban thu giao dien Nam Linh Digital Shield bang CustomTkinter (theo he thong sang/toi).

Chay: python preview/ctk_preview.py   (du lieu la gia, chua noi voi dich vu)
"""
import customtkinter as ctk

ACCENT = "#7C3AED"
ACCENT_HOVER = "#6D28D9"
MUTED = ("#6B7280", "#9CA3AF")
CARD = ("#FFFFFF", "#1F2937")
BG = ("#F5F3FF", "#111827")
OK = "#059669"
WARN = "#D97706"
DANGER = "#DC2626"

ctk.set_appearance_mode("system")  # theo cai dat sang/toi cua Windows
ctk.set_default_color_theme("blue")


class Card(ctk.CTkFrame):
    def __init__(self, master, title, value, sub, progress=None, **kw):
        super().__init__(master, corner_radius=16, fg_color=CARD, **kw)
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=15, weight="bold")).pack(
            anchor="w", padx=20, pady=(18, 0))
        ctk.CTkLabel(self, text=value, font=ctk.CTkFont(size=30, weight="bold"),
                     text_color=ACCENT).pack(anchor="w", padx=20, pady=(4, 0))
        ctk.CTkLabel(self, text=sub, text_color=MUTED, font=ctk.CTkFont(size=13)).pack(
            anchor="w", padx=20, pady=(0, 10))
        if progress is not None:
            bar = ctk.CTkProgressBar(self, progress_color=ACCENT, height=8)
            bar.set(progress)
            bar.pack(fill="x", padx=20, pady=(0, 18))


class ParentHome(ctk.CTkFrame):
    def __init__(self, master, on_child):
        super().__init__(master, fg_color=BG)
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=28, pady=(24, 8))
        ctk.CTkLabel(head, text="Nam Linh Digital Shield", font=ctk.CTkFont(size=22, weight="bold")).pack(side="left")
        ctk.CTkButton(head, text="Xem màn hình con", width=150, fg_color="transparent",
                      border_width=1, border_color=ACCENT, text_color=ACCENT,
                      hover_color=("#EDE9FE", "#312E81"), command=on_child).pack(side="right")

        ctk.CTkLabel(self, text="Máy: Máy bé Na  ·  Hôm nay, 22:30", text_color=MUTED).pack(anchor="w", padx=28)

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=20, pady=16)
        grid.grid_columnconfigure((0, 1), weight=1, uniform="c")
        Card(grid, "Thời gian dùng máy", "1 giờ 20 phút", "Giới hạn 2 giờ · còn 40 phút", progress=0.67
             ).grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        Card(grid, "Chơi game", "35 / 60 phút", "Còn 25 phút hôm nay", progress=0.58
             ).grid(row=0, column=1, padx=8, pady=8, sticky="nsew")
        Card(grid, "Web bị chặn hôm nay", "2 trang", "bet365.com (3 lần) · m.youtube.com (1 lần)"
             ).grid(row=1, column=0, padx=8, pady=8, sticky="nsew")
        Card(grid, "Ứng dụng dùng nhiều", "Chrome · 48 phút", "Roblox · 30 phút · Zalo · 12 phút"
             ).grid(row=1, column=1, padx=8, pady=8, sticky="nsew")

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=28, pady=(0, 24))
        ctk.CTkButton(actions, text="+ 15 phút", width=120, fg_color=ACCENT, hover_color=ACCENT_HOVER).pack(side="left", padx=(0, 10))
        ctk.CTkButton(actions, text="Khóa máy ngay", width=140, fg_color=DANGER, hover_color="#B91C1C").pack(side="left", padx=(0, 10))
        ctk.CTkButton(actions, text="Cài đặt", width=110, fg_color="transparent", border_width=1,
                      border_color=MUTED, text_color=("#111827", "#F9FAFB")).pack(side="right")


class SetupStep(ctk.CTkFrame):
    def __init__(self, master, on_done):
        super().__init__(master, fg_color=BG)
        box = ctk.CTkFrame(self, corner_radius=20, fg_color=CARD)
        box.pack(expand=True, padx=40, pady=40, fill="both")
        ctk.CTkLabel(box, text="Bước 2 / 4", text_color=MUTED).pack(anchor="w", padx=30, pady=(26, 0))
        bar = ctk.CTkProgressBar(box, progress_color=ACCENT, height=8)
        bar.set(0.5)
        bar.pack(fill="x", padx=30, pady=(8, 18))
        ctk.CTkLabel(box, text="Đặt mật khẩu phụ huynh", font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w", padx=30)
        ctk.CTkLabel(box, text="Mật khẩu này dùng để thay đổi cài đặt và xin gỡ phần mềm.",
                     text_color=MUTED, wraplength=460, justify="left").pack(anchor="w", padx=30, pady=(4, 16))
        ctk.CTkEntry(box, placeholder_text="Mật khẩu mới (ít nhất 6 ký tự)", show="•", height=40).pack(fill="x", padx=30, pady=6)
        ctk.CTkEntry(box, placeholder_text="Nhập lại mật khẩu", show="•", height=40).pack(fill="x", padx=30, pady=6)
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=30, pady=(24, 26))
        ctk.CTkButton(row, text="Quay lại", width=110, fg_color="transparent", border_width=1,
                      border_color=MUTED, text_color=("#111827", "#F9FAFB")).pack(side="left")
        ctk.CTkButton(row, text="Tiếp tục", width=140, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=on_done).pack(side="right")


class ChildScreen(ctk.CTkFrame):
    def __init__(self, master, on_back):
        super().__init__(master, fg_color=BG)
        ctk.CTkLabel(self, text="Còn 40 phút dùng máy hôm nay", font=ctk.CTkFont(size=26, weight="bold")).pack(pady=(70, 6))
        ctk.CTkLabel(self, text="Hết giờ máy sẽ tự khóa. Con có thể xin thêm giờ.",
                     text_color=MUTED, font=ctk.CTkFont(size=15)).pack(pady=(0, 30))
        ctk.CTkButton(self, text="Xin thêm 15 phút", width=220, height=44, fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, font=ctk.CTkFont(size=15, weight="bold")).pack(pady=8)
        ctk.CTkLabel(self, text="Màn hình đang được theo dõi theo cài đặt của phụ huynh.",
                     text_color=MUTED, font=ctk.CTkFont(size=12)).pack(side="bottom", pady=18)
        ctk.CTkButton(self, text="Về màn hình phụ huynh", width=170, fg_color="transparent",
                      text_color=MUTED, command=on_back).pack(side="bottom")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Nam Linh Digital Shield")
        self.geometry("960x640")
        self.minsize(820, 560)
        self.show("parent")

    def show(self, name):
        for w in self.winfo_children():
            w.destroy()
        if name == "parent":
            ParentHome(self, on_child=lambda: self.show("child")).pack(fill="both", expand=True)
        elif name == "setup":
            SetupStep(self, on_done=lambda: self.show("parent")).pack(fill="both", expand=True)
        else:
            ChildScreen(self, on_back=lambda: self.show("parent")).pack(fill="both", expand=True)


if __name__ == "__main__":
    App().mainloop()
