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

## Giới hạn đã biết (v1.1)

- **Tài khoản con đọc được `remote.json`.** Khóa máy nằm trong file này. Nếu con đọc được, con có thể gửi trạng thái giả lên relay. Đây là giới hạn của việc chạy dịch vụ dưới tài khoản con. Khắc phục đầy đủ cần chạy như dịch vụ hệ thống, làm ở bản sau.
- **Con có thể tắt `run_shield.py` trong Task Manager.** Cùng nguyên nhân như trên.
- **Chưa có tự động hủy thiết bị trên server** khi `unpair`. Xem D3.
- **Độ trễ 30 đến 60 giây** giữa thao tác trên điện thoại và máy con.
- **Không có giới hạn tốc độ** trên Worker. Cần theo dõi mức dùng miễn phí của Cloudflare.
- **Ghi đè đồng thời:** nếu hai thao tác của phụ huynh gửi cùng lúc cho một máy, một trong hai có thể bị mất. Cần thao tác tuần tự.
- **Dữ liệu trạng thái đi qua Cloudflare** (số phút đã dùng, trạng thái, thời điểm yêu cầu). Không có lịch sử web hay ảnh.
