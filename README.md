# Nam Linh Digital Shield - v1.0 (Windows, cục bộ)

Phiên bản hiện tại: 1.3.0. Hướng dẫn thử nghiệm chi tiết: xem `TESTING.md`.

Thay đổi v1.3:
- Chặn YouTube và web cá độ trong Chrome, Edge qua chính sách trình duyệt (URLBlocklist).
- Cần chạy `NamLinhShield.exe admin-setup` bằng Administrator một lần để ghi chính sách cấp máy (HKLM) và khóa cấu hình.
- Thông báo góc màn hình khi còn 5 phút (thay cho hộp thoại).
- Danh sách bổ sung: `extra_blocklist.txt` trong thư mục dữ liệu, không cần build lại.

Thay đổi v1.2:
- Giao diện tkinter: nhấp đúp `NamLinhShield.exe` để mở. Thiết lập lần đầu, tab xin giờ cho con, tab cài đặt cho phụ huynh (có mật khẩu).
- Tự khởi động khi con đăng nhập, không cần gõ `schtasks`.
- Chỉ một dịch vụ chạy tại một thời điểm (tránh đếm giờ hai lần).

Thay đổi v1.1:
- Ghép đôi với relay Cloudflare Worker (`cloudflare/`), không cần VPS. Phụ huynh duyệt yêu cầu xin giờ, cộng giờ, khóa máy từ trang web trên điện thoại.
- Lệnh mới: `pair <url>`, `unpair`, `request <phút>`.
- Hỗ trợ khung giờ qua đêm, ví dụ 22:00 đến 06:00. Phần sáng của khung đêm hôm trước vẫn được tính.
- GitHub Actions tự chạy kiểm thử và build `NamLinhShield.exe` cho mỗi lần push lên `main` (xem `.github/workflows/build-windows.yml`). File exe nằm ở mục Artifacts của lần chạy.

Phạm vi v1.0 (vẫn có):
- Khóa máy theo lịch từng ngày trong tuần.
- Giới hạn tổng thời gian dùng máy mỗi ngày.
- Chặn game theo tên tiến trình (ví dụ `Roblox.exe`).
- Cảnh báo khi còn ít thời gian (mặc định 5 phút).
- Phụ huynh cộng thêm giờ trong ngày, bảo vệ bằng mật khẩu.
- Nhật ký lưu cục bộ.

Chưa có trong v1.0: giới hạn YouTube theo phút, chặn web, duyệt xin giờ từ xa, license.

## Kiểm thử (trên máy phát triển)
    python -m unittest discover -s tests -v

## Build exe (trên máy Windows có Python 3.10+)
    build_exe.bat
Kết quả: `dist\NamLinhShield.exe`.

## Cài đặt trên máy con
1. Tạo thư mục dữ liệu và khóa quyền ghi (chạy bằng quyền Administrator):
       mkdir "%PROGRAMDATA%\NamLinhShield"
       icacls "%PROGRAMDATA%\NamLinhShield" /inheritance:r /grant:r "SYSTEM:(OI)(CI)F" "Administrators:(OI)(CI)F" "Users:(OI)(CI)R"
   Như vậy tài khoản con chỉ đọc được cấu hình, không sửa được.
2. Đặt mật khẩu phụ huynh:
       NamLinhShield.exe set-password
3. Đặt lịch và giới hạn (sửa `config.json` hoặc dùng lệnh `set-limit`, `block-game`).
4. Cho dịch vụ tự chạy khi con đăng nhập (chạy bằng tài khoản con, quyền thường):
       schtasks /Create /TN "NamLinhShield" /TR "\"C:\Program Files\NamLinh\NamLinhShield.exe\" run" /SC ONLOGON /RL LIMITED /RU <tên_tài_khoản_con>

## Lệnh phụ huynh
- `status`: xem đã dùng bao nhiêu phút hôm nay.
- `grant 30`: cộng thêm 30 phút hôm nay (cần mật khẩu).
- `set-limit 90`: đặt 90 phút mỗi ngày (cần mật khẩu).
- `block-game Roblox.exe` / `unblock-game Roblox.exe`.

## Giới hạn đã biết (v1.0)
- Chạy trong phiên của tài khoản con, nên con có thể tắt tiến trình `NamLinhShield.exe` từ Task Manager. Muốn chống tắt cần chạy dạng dịch vụ hệ thống, sẽ làm ở bản sau.
- Khóa màn hình dùng `LockWorkStation`. Con vẫn có thể mở lại nếu biết mật khẩu Windows của mình, nên không thay thế được việc quản lý tài khoản.
- Không có trang cảnh báo khi chặn web (phần này chưa làm ở v1.0).
