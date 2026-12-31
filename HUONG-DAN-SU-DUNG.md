# Ứng dụng Dựng video Anh Đức (bản độc lập)

Từ 28/11/2026 bộ công cụ này không còn điều khiển bằng chat trong Claude desktop. Mọi việc bấm trong **một ứng dụng**;
phần "suy nghĩ" (biên tập, xem lại) do AI làm qua chương trình dòng lệnh cài trên máy: **Claude**, **GPT (Codex)**, **Gemini**.

## Mở ứng dụng

Bấm đúp biểu tượng **Dựng video Anh Đức** trên Desktop (hoặc file `Mo App Dung Video.pyw` trong thư mục này).
Đóng cửa sổ là tắt ứng dụng; video đang chạy vẫn chạy tiếp ở nền, mở lại ứng dụng là thấy.

## Làm video

Thêm video và theo dõi nằm chung trên **một màn hình "Video"** (màn hình mở đầu).

1. Bấm **＋ Thêm video từ máy…** rồi chọn các file video gốc — chọn xong là vào hàng đợi luôn, không phải tick lại.
   Hoặc dán link thư mục Drive vào ô bên cạnh → **Lấy từ Drive** → tick video cần làm → **Thêm các video đã tick**.
   Máy chép / tải video, tách tiếng, chuyển giọng nói thành chữ; video đang lấy về hiện ngay dưới thanh thêm video,
   xong thì thành một hàng trong bảng theo dõi bên dưới.
   Nhiều video thì máy làm lần lượt theo mức "Số video chạy cùng lúc" (x1–x4) ở Cài đặt: có chỗ trống mới tải video kế tiếp.
2. Xong bước đó video **tự chạy** (tắt được ở Cài đặt; khi tắt thì bấm **▶ Chạy** ở bảng). Máy và AI làm lần lượt:
   cân màu → làm đẹp hình → soạn sẵn bản lời → **AI biên tập** (cắt câu nói lại, sửa chữ, chọn cảnh, nhạc, tiêu đề)
   → máy kiểm bản cắt → **AI xem lại** → chờ cảnh → dựng video.
3. **Cảnh cần tạo**: nếu AI đánh dấu cảnh thiếu, tạo cảnh, dán link vào Kho Thần Kinh rồi bấm **Đã tạo xong cảnh — dựng tiếp**
   (hoặc **Dựng bằng cảnh tạm**). Video không thiếu cảnh nào thì tự dựng luôn.
4. Dựng xong: bấm **▶ Xem** ở cuối hàng để xem ngay trong ứng dụng, rồi **⬆ Giao lên Drive** (cần đăng nhập Google — xem `HUONG-DAN-GOOGLE.md`).
5. Giao hết rồi mới bấm **🗑 Xoá video đã tải lên Drive** để dọn máy (vào Thùng rác, lấy lại được).

**Để Claude làm phần cuối:** tick ô **Claude làm** cạnh chỗ dán link. Video dựng từ lúc đó không có phụ đề, không có tiếng hiệu ứng và
không gửi được lên Drive; cạnh video có file `clip1.moc-canh.txt` ghi mốc từng cảnh. Nhắn Claude "làm các video đang chờ Claude";
Claude làm xong thì ứng dụng hiện **▶ Bản Claude** để bạn xem; bạn đồng ý thì Claude gửi lên Drive.
Cách làm chi tiết cho Claude: `HUONG-DAN-CLAUDE-LAM-VIDEO.md`.

Nút **■ Dừng** ngắt video giữa chừng; **▶ Chạy** làm tiếp từ chỗ dở. Video lỗi: xem nhật ký, bấm **↻ Thử lại video lỗi**.

## Mục Kết nối AI

- Khung **Đang dùng** ở trên cùng cho biết AI nào đang làm việc biên tập, việc xem lại, và model nào.
- Mỗi AI một ô: đã kết nối hay chưa, model đang dùng, lúc kiểm tra gần nhất, lý do nếu chưa kết nối được. Ô viền xanh có nhãn ★ là AI đang dùng mặc định.
- Mở ứng dụng là máy tự kiểm tra kết nối (kết quả cũ hơn 6 giờ thì kiểm lại); bấm **↻ Kiểm tra lại tất cả** hoặc **Kiểm tra kết nối** để kiểm ngay.
- AI đứng trước được gọi trước; lỗi hoặc không ra kết quả thì tự chuyển AI kế tiếp. **Đặt làm mặc định** đưa một AI lên đầu.
- Đăng nhập từng AI làm bằng lệnh của chính nó (ứng dụng không giữ mật khẩu):
  - Claude: `claude auth login`
  - GPT: `codex login` (đăng nhập ChatGPT). Model để trống thì ứng dụng tự chọn model tài khoản dùng được.
  - Gemini: đi qua **Antigravity CLI** (lệnh `agy`) — cùng cách với ứng dụng YouTube Comment Studio, đăng nhập chung
    tài khoản Google với Antigravity. Chưa đăng nhập thì mở cửa sổ lệnh gõ `agy`. Model để trống thì ứng dụng dùng
    `gemini-4-neon-high`; ô model có gợi ý danh sách model tài khoản dùng được.
    Máy không có `agy` thì ứng dụng mới dùng lệnh `gemini` cũ, khi đó cần dán khoá API (lệnh này không còn nhận tài khoản cá nhân).
- Chọn riêng AI cho việc *biên tập* và việc *xem lại* nếu muốn (ví dụ Claude biên tập, GPT xem lại).

## Dữ liệu nằm ở đâu

| Thứ | Chỗ |
|---|---|
| Video đang làm — MỖI video một thư mục mang tên video, chứa `goc/` (video gốc), `lam-viec/` (file sinh ra khi làm), `giao/` (bản đã dựng) | `du-lieu/video/<tên video>/` |
| Hồ sơ nhỏ của video đã giao và đã dọn (ảnh bìa, tiêu đề, link) | `du-lieu/da-giao/<tên video>/` |
| Các link Drive đã dán vào ô lấy video | `du-lieu/link_da_dan.json` |
| Video đã dựng | Desktop → `Video Thac si Anh Duc - LO …` |
| Nhạc nền (tải từ tab "Nhạc Nền TSAnhDuc") | `du-lieu/nhac/kho/` |
| Bảng chữ kho cảnh (video cảnh nằm trên Drive) | `du-lieu/broll-anhduc/` |
| Cài đặt của máy (AI, tên người edit…) | `cai-dat.json` |
| Đăng nhập Google | `du-lieu/google/` |

`du-lieu/` và `cai-dat.json` không đưa lên GitHub.

## Chạy bằng dòng lệnh (khi cần)

```powershell
python scripts\nao.py kiem-tra
```

```powershell
python scripts\dieu_phoi.py du-lieu\video\<tên video>\lam-viec
```

```powershell
python scripts\kiemtra.py remotion sfx-anhduc
```

## Khác với bản chạy bằng chat trên máy Mac

- Bộ dò cảnh so **chữ** (từ khoá, tên, mô tả), không còn mức "cùng nghĩa" bằng mô hình vector của Ghép video Flow; AI vẫn tải cảnh về xem dải khung trước khi chọn.
- Số cảnh của TK001–TK080 được cấp lại từ 900 trên máy này (bảng số cũ chỉ có ở máy Mac). Không ảnh hưởng video mới; **đừng** chép `chi_muc.json` từ máy Mac đè lên sau khi đã làm video ở đây.
- File số đo màu mẫu `mau_mau.json` được chép lại từ số trong hồ sơ kênh. Có file gốc từ máy Mac thì đặt vào `du-lieu/hoc-mau/thac-si-anh-duc/mau_mau.json`.
- LUT cân màu dùng thông số phòng tường be đã ghi trong hồ sơ kênh; phòng quay khác thì chỉnh mục `"mau"` trong `cai-dat.json`.

## Dọn máy sau khi giao

Giao lên Drive xong, bấm **🗑 Dọn video đã giao khỏi máy**: CẢ thư mục `du-lieu/video/<tên video>/` vào Thùng rác (lấy lại được
cho tới khi đổ Thùng rác), không để sót file nào; chỉ giữ một hồ sơ nhỏ ở `du-lieu/da-giao/`. Bản trên Drive không bị đụng tới.
