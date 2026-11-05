# Hướng dẫn thử nghiệm v1.1 (Cloudflare Worker + máy Windows con)

Hướng dẫn chia làm 4 phần. Có thể làm lần lượt A -> B -> C -> D.
- A: kiểm tra code trên máy phát triển (không cần tài khoản Cloudflare).
- B: chạy relay thử cục bộ trên máy tính (không cần Cloudflare).
- C: đưa relay lên Cloudflare thật.
- D: thử trên máy Windows của con và điện thoại của phụ huynh.

---

## A. Kiểm tra code (máy phát triển)

Yêu cầu: Python 3.10+, Node.js 18+.

```
cd digital-shield-win
python -m unittest discover -s tests -v
node --test cloudflare/test/worker.test.mjs
```

Kết quả mong đợi:
- Python: 21 test OK, 1 test bị bỏ qua (`EndToEndTest`, chỉ chạy khi có relay).
- Node: 9 test pass.

Lưu ý: không chạy `node --test cloudflare/test/` vì lệnh này cũng nạp `local-server.mjs` như một file test.

---

## B. Chạy relay cục bộ

Mở một cửa sổ terminal và chạy:

```
node cloudflare/test/local-server.mjs
```

Mặc định cổng là 8787, token phụ huynh là `dev-parent-token`. Đổi bằng biến môi trường nếu cần:

```
set PARENT_TOKEN=token-cua-ban
set PORT=9000
node cloudflare/test/local-server.mjs
```

Mở trình duyệt vào `http://127.0.0.1:8787`. Trang sẽ hỏi token phụ huynh, nhập token đã đặt. Trang hiện "Chưa có máy nào" là đúng.

Chạy test đầu-cuối với relay này (cửa sổ thứ hai):

```
set NLS_E2E_URL=http://127.0.0.1:8787
set NLS_E2E_PARENT_TOKEN=dev-parent-token
python -m unittest tests.test_remote.EndToEndTest -v
```

Mong đợi: 1 test OK.

---

## C. Đưa relay lên Cloudflare

1. Tạo tài khoản Cloudflare miễn phí tại dash.cloudflare.com. Không cần tên miền.
2. Trong thư mục `cloudflare`, đăng nhập Wrangler:
   ```
   cd cloudflare
   npx wrangler login
   ```
   Trình duyệt sẽ mở để bạn xác nhận.
3. Tạo kho KV:
   ```
   npx wrangler kv namespace create NLS_KV
   ```
   Lệnh in ra một `id`. Mở `wrangler.toml`, thay `THAY_BANG_ID_KV` bằng id đó.
4. Đặt token phụ huynh (secret, không lưu trong code):
   ```
   npx wrangler secret put PARENT_TOKEN
   ```
   Nhập một chuỗi dài ít nhất 20 ký tự, chỉ mình phụ huynh biết. Ghi lại vào trình quản lý mật khẩu.
5. Triển khai:
   ```
   npx wrangler deploy
   ```
   Kết quả có dạng `https://namlinh-shield-relay.<ten-tai-khoan>.workers.dev`. Ghi lại địa chỉ này.
6. Kiểm tra: mở địa chỉ trên điện thoại, nhập token. Trang hiện "Chưa có máy nào".

Nếu bị lỗi "binding NLS_KV not found", kiểm tra lại `id` trong `wrangler.toml`.

---

## D. Thử nghiệm trên máy Windows của con

### D0. Chuẩn bị máy con (làm bằng quyền Administrator)

1. Copy thư mục `digital-shield-win` sang máy con. Cài Python 3.10+ và các thư viện:
   ```
   python -m pip install -r requirements.txt
   ```
2. Để thử nghiệm, dùng thư mục dữ liệu riêng để khỏi phải quyền admin:
   ```
   set NLS_DATA_DIR=%USERPROFILE%\NLSTest
   ```
   Khi dùng thật, bỏ dòng này. Dữ liệu sẽ nằm ở `%PROGRAMDATA%\NamLinhShield`.
3. Đặt mật khẩu phụ huynh (tối thiểu 6 ký tự):
   ```
   python run_shield.py set-password
   ```
4. Ghép đôi với relay (dùng địa chỉ Worker ở bước C, hoặc `http://127.0.0.1:8787` nếu test cục bộ):
   ```
   python run_shield.py pair https://namlinh-shield-relay.<ten>.workers.dev
   ```
   Nhập mật khẩu phụ huynh, rồi nhập token relay. Kết quả mong đợi: `Da ghep doi. Ma may: dev-xxxxxxxxxxxx`.

Lưu ý: `remote.json` chứa khóa của máy. Tài khoản con có thể đọc file này (xem phần Giới hạn).

### D1. Khởi chạy dịch vụ

Mở một cửa sổ terminal để chạy dịch vụ:
```
python run_shield.py run
```
Cửa sổ này phải để mở trong suốt lúc thử. Nhật ký ghi ở `log.txt` trong thư mục dữ liệu.

Để thử nhanh chế độ giới hạn thời gian, đặt giới hạn 1 phút (cần mật khẩu):
```
python run_shield.py set-limit 1
```
Sau khoảng 1 phút máy sẽ khóa. Đặt lại thành 120 khi thử xong.

### D2. Các ca thử

Mỗi chu kỳ đồng bộ với relay là 30 giây. Hãy chờ tối đa 60 giây sau mỗi thao tác.

| Ca | Thao tác | Kết quả mong đợi |
|---|---|---|
| T1 Ghép đôi | Chạy `pair` xong, mở trang phụ huynh | Máy hiện tên `<user>@<tên máy>` trong vòng 30 giây. Trạng thái "ok". |
| T2 Xin giờ, duyệt | Trên máy con: `python run_shield.py request 15`. Trên điện thoại: bấm "Duyệt" | Trang báo "Đã duyệt 15 phút". Trong vòng 60 giây, `python run_shield.py status` cho thấy giới hạn tăng thêm 15 phút. |
| T3 Từ chối | Con xin 30 phút, phụ huynh bấm "Từ chối" | Yêu cầu biến mất khỏi trang. Giới hạn không đổi. |
| T4 Cộng giờ trực tiếp | Bấm "+15 phút" | Giới hạn tăng 15 phút sau tối đa 60 giây. |
| T5 Khóa ngay | Bấm "Khóa ngay" | Màn hình khóa trong vòng 60 giây. |
| T6 Không cộng hai lần | Sau T2, chờ thêm 2 chu kỳ | Giới hạn chỉ tăng một lần, không tăng thêm 15 phút nữa. |
| T7 Mất mạng | Tắt Wi-Fi máy con, bấm "+15 phút" trên điện thoại (sẽ không tới được máy), rồi bật lại Wi-Fi | Khi có mạng lại, máy nhận đúng một lần 15 phút. Nhật ký có dòng "Khong dong bo duoc voi relay" trong lúc mất mạng. |
| T8 Khóa cục bộ vẫn chạy khi mất mạng | Tắt Wi-Fi, chạy `set-limit 1` và chờ | Máy vẫn khóa theo giới hạn, không cần relay. |
| T9 Sai token | Xóa token trên điện thoại, nhập token sai | Trang báo "Token sai hoac chua nhap." |
| T10 Hủy ghép | Chạy `python run_shield.py unpair`, nhập mật khẩu | Máy biến mất khỏi trang sau lần đồng bộ tiếp theo (hoặc vẫn còn nếu chưa xóa trên server; xem Ghi chú). |

Kiểm tra log sau khi thử:
```
type %USERPROFILE%\NLSTest\log.txt
```

### D3. Ghi chú về T10

Lệnh `unpair` xóa `remote.json` trên máy nhưng không xóa thiết bị trên server. Thiết bị sẽ vẫn hiện trên trang với trạng thái cũ. Để gỡ hẳn, vào KV và xóa khóa `dev:<device_id>`:
```
npx wrangler kv key delete --binding=NLS_KV "dev:dev-xxxxxxxxxxxx"
```
Chạy lệnh này trong thư mục `cloudflare`.

---

## E. Thử nghiệm giao diện (v1.2) - dành cho phụ huynh

Từ v1.2, phụ huynh không cần gõ lệnh. Chỉ cần mở file `NamLinhShield.exe` bằng cách nhấp đúp.

### E0. Lần đầu (làm một lần trên máy con)

1. Chuột phải `NamLinhShield.exe`, chọn **Run as administrator**. Cần quyền này để tạo thư mục `%PROGRAMDATA%\NamLinhShield`.
2. Cửa sổ "Thiết lập lần đầu" hiện ra. Điền:
   - Mật khẩu phụ huynh (tối thiểu 6 ký tự) và nhập lại.
   - Giới hạn mỗi ngày (phút), giờ bắt đầu và giờ kết thúc (HH:MM).
   - Game cần chặn, mỗi dòng một tên, ví dụ `Roblox.exe`.
   - Địa chỉ relay và token phụ huynh (có thể để trống, ghép sau).
   - Tích "Tự chạy khi con đăng nhập Windows" nếu muốn.
3. Bấm **Hoàn tất**. Dịch vụ chạy nền ngay. Lần đăng nhập sau, dịch vụ tự chạy.

### E1. Các ca thử giao diện

| Ca | Thao tác | Kết quả mong đợi |
|---|---|---|
| G1 Thiết lập | Điền đủ, bấm Hoàn tất | Hiện "Đã thiết lập". Mở lại app thấy 2 tab: "Xin thêm giờ" và "Phụ huynh". |
| G2 Mật khẩu sai | Tab Phụ huynh, nhập sai, bấm Mở khóa | Hiện "Sai mật khẩu." |
| G3 Mở khóa | Nhập đúng, bấm Mở khóa | Hiện form cài đặt: giới hạn, giờ, game, ghép relay, cộng giờ, đổi mật khẩu. |
| G4 Lưu cài đặt | Đổi giới hạn, bấm Lưu | Hiện "Đã lưu cài đặt". Chạy lại `status` thấy giới hạn mới. |
| G5 Cộng giờ | Nhập 15, bấm Cộng | Hiện "Đã cộng 15 phút hôm nay". |
| G6 Xin giờ từ con | Tab "Xin thêm giờ", bấm "Gửi yêu cầu" (cần máy đã ghép relay) | Hiện "Đã gửi yêu cầu". Trang điện thoại hiện yêu cầu. |
| G7 Xin giờ khi chưa ghép | Hủy ghép rồi thử xin giờ | Hiện "Máy này chưa ghép với điện thoại phụ huynh." |
| G8 Ghép relay sau | Tab Phụ huynh, nhập URL và token, bấm Ghép | Hiện "Đã ghép đôi". Máy xuất hiện trên trang điện thoại. |
| G9 Tự khởi động | Tích/bỏ tích ô tự khởi động, đăng xuất rồi đăng nhập lại | Khi bật, dịch vụ tự chạy. File `NamLinhShield.bat` có trong thư mục Startup. |
| G10 Chạy hai lần | Mở thêm một dịch vụ `run` khi đã có một cái chạy | Dịch vụ thứ hai tự thoát, không đếm giờ hai lần. |

Ghi chú G10: nếu muốn kiểm tra thủ công, mở PowerShell chạy `NamLinhShield.exe run` hai lần. Lần thứ hai in "Dich vu da dang chay. Thoat.".

### E2. Test giao diện trên máy phát triển (Linux)

```
xvfb-run -a /usr/bin/python3.12 -m unittest tests.test_gui -v
```
Mong đợi: 3 test OK. Trên Windows có màn hình, chỉ cần `python -m unittest tests.test_gui -v`.

## Giới hạn đã biết (v1.2)

- Lịch hiện đặt chung cho cả 7 ngày. Muốn khác nhau từng ngày, sửa `config.json` trực tiếp.
- Lần đầu phải chạy với quyền Administrator để tạo thư mục dữ liệu.
- Dịch vụ chạy trong phiên của tài khoản con nên con có thể tắt tiến trình trong Task Manager.
- Giao diện chưa được kiểm tra trên Windows thật. Mới test trên Linux với Xvfb.
- Tự khởi động dùng thư mục Startup của người dùng, không chống được việc con xóa file `.bat`. Đây là giới hạn của bản v1.x.

## Giới hạn đã biết (v1.1)

- **Tài khoản con đọc được `remote.json`.** Khóa máy nằm trong file này. Nếu con đọc được, con có thể gửi trạng thái giả lên relay. Đây là giới hạn của việc chạy dịch vụ dưới tài khoản con. Khắc phục đầy đủ cần chạy như dịch vụ hệ thống, làm ở bản sau.
- **Con có thể tắt `run_shield.py` trong Task Manager.** Cùng nguyên nhân như trên.
- **Chưa có tự động hủy thiết bị trên server** khi `unpair`. Xem D3.
- **Độ trễ 30 đến 60 giây** giữa thao tác trên điện thoại và máy con.
- **Không có giới hạn tốc độ** trên Worker. Cần theo dõi mức dùng miễn phí của Cloudflare.
- **Ghi đè đồng thời:** nếu hai thao tác của phụ huynh gửi cùng lúc cho một máy, một trong hai có thể bị mất. Cần thao tác tuần tự.
- **Dữ liệu trạng thái đi qua Cloudflare** (số phút đã dùng, trạng thái, thời điểm yêu cầu). Không có lịch sử web hay ảnh.

## F. Thử nghiệm v1.3: chặn YouTube, cá độ, thông báo góc màn hình

### F0. Cần làm một lần (Administrator, tài khoản phụ huynh)

1. Chuột phải `NamLinhShield.exe` > **Run as administrator**, rồi chạy:
   ```
   NamLinhShield.exe admin-setup
   ```
   Lệnh này làm 2 việc: (a) khóa thư mục dữ liệu để con không sửa được `config.json`; (b) ghi chính sách chặn YouTube và web cá độ vào registry cấp máy (HKLM). Con không gỡ được chính sách này.
2. Khởi động lại Chrome và Edge.

### F1. Ca thử

| Ca | Thao tác | Kết quả mong đợi |
|---|---|---|
| H1 Chặn YouTube | Trên máy con, mở Chrome và Edge, vào youtube.com | Trang báo bị chặn bởi chính sách (ERR_BLOCKED_BY_ADMINISTRATOR). |
| H2 Xem chính sách | Chrome: gõ `chrome://policy`, bấm "Reload policies" | Mục URLBlocklist liệt kê youtube.com, youtu.be, và các tên miền cá độ. Nguồn ghi "Platform" (HKLM). |
| H3 Chặn cá độ | Vào một trang cá độ trong danh sách (ví dụ 11bet.com) | Trang bị chặn. |
| H4 Tắt chặn | Tab Phụ huynh (mở khóa), bỏ tích "Chặn YouTube", Lưu, rồi chạy lại **Áp chính sách cấp máy** bằng Administrator | Sau khi khởi động lại trình duyệt, YouTube vẫn bị chặn vì HKLM còn giữ. Đây là hành vi đúng cho v1.3: muốn mở YouTube phải có quyền Administrator và sửa HKLM. |
| H5 Thông báo 5 phút | Đặt giới hạn là 6 phút (`set-limit 6`), dùng máy đến khi còn 5 phút | Hiện thông báo góc phải dưới màn hình (khay hệ thống) "Còn khoảng 5 phút...". Thông báo tự ẩn sau khoảng 9 giây. |
| H6 Không báo lặp | Chờ thêm sau khi nhận thông báo | Không hiện lại cho đến khi được cộng giờ rồi xuống dưới 5 phút lần nữa. |
| H7 Cộng giờ sau thông báo | Phụ huynh cộng 15 phút | Thông báo 5 phút hiện lại khi còn đúng 5 phút ở lần sau. |
| H8 Danh sách bổ sung | Phụ huynh (Administrator) sửa `extra_blocklist.txt` trong thư mục dữ liệu, thêm một tên miền, rồi chạy lại Áp chính sách | Tên miền mới bị chặn trong Chrome và Edge. |

### F2. Ghi chú quan trọng

- **Con vẫn có thể sửa chính sách HKCU** (nhánh của người dùng). Khi có HKLM thì không mở được trang đã chặn, nên lớp HKLM là lớp chính.
- **Con vẫn có thể xóa file trong thư mục dữ liệu** (do quyền Modify của Users trên thư mục, cần thiết để dịch vụ ghi `usage.json`). Đây là giới hạn đã biết của v1.x.
- Chưa kiểm tra trên Windows thật: việc Chrome và Edge đọc chính sách ghi trực tiếp vào registry cần được xác nhận ở ca H2.
- Chặn theo danh sách dài (hơn 4.000 tên miền) qua chính sách trình duyệt chưa được kiểm chứng về hiệu năng. Nếu H3 không hoạt động ổn định, sẽ chuyển sang DNS.

### F3. Kiểm tra trên máy phát triển

```
python -m unittest discover -s tests -v
xvfb-run -a /usr/bin/python3.12 -m unittest tests.test_gui -v
```
Mong đợi: 46 test (4 bỏ qua trên Linux), và 3 test giao diện đều OK.

### F4. Chỉ chặn Shorts, cho phép xem YouTube (chế độ học tập)

1. Trong tab Phụ huynh, bỏ tích "Chặn YouTube hoàn toàn", giữ tích "Chặn YouTube Shorts", bấm Lưu.
2. Chạy lại **Áp chính sách cấp máy** bằng Administrator, khởi động lại Chrome và Edge.
3. Ca thử: vào `youtube.com/shorts/...` bị chặn; vào `youtube.com/watch?v=...` (video học) mở bình thường.

Lưu ý: chặn Shorts bằng địa chỉ có thể chưa chặn được Shorts nhúng trong trang khác hoặc ứng dụng YouTube trên điện thoại. Cần kiểm tra ca này trên máy thật.
