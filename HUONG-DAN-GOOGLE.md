# Đăng nhập Google cho ứng dụng Dựng video Anh Đức

Ứng dụng **đọc** được kho cảnh, kho nhạc và tải cảnh mà không cần đăng nhập (các thứ đó đang chia sẻ công khai).
Đăng nhập chỉ cần cho các việc **ghi**:

- thêm dòng "cảnh thiếu" vào tab **Kho Thần Kinh**
- **giao video** lên thư mục Drive "EDIT VIDEO THS ANH ĐỨC AI 2026" và ghi sheet **DANH SÁCH VIDEO oke**
- đọc thư mục video gốc **riêng tư** trên Drive

Máy cũ (Mac) mượn đăng nhập của phần mềm "Ghép video Flow". Máy này không có phần mềm đó nên ứng dụng dùng đăng nhập riêng.
Cần làm **một lần** các bước sau (khoảng 10 phút), bằng chính tài khoản Google đang sửa được hai sheet trên.

## 1. Tạo "OAuth client" trên Google Cloud

1. Mở <https://console.cloud.google.com/> → đăng nhập → bấm ô chọn dự án ở trên cùng → **New project** → đặt tên (ví dụ `dung-video-anh-duc`) → **Create**.
2. Menu ☰ → **APIs & Services → Library**: tìm và bấm **Enable** cho hai thứ:
   - **Google Drive API**
   - **Google Sheets API**
3. Menu ☰ → **APIs & Services → OAuth consent screen** (hoặc "Google Auth Platform"):
   - loại người dùng **External** → điền tên ứng dụng và email của mình → lưu.
   - mục **Audience / Test users**: bấm **Add users**, thêm đúng email Google sẽ dùng để đăng nhập.
   - Nếu để ở chế độ "Testing" thì đăng nhập hết hạn sau 7 ngày, phải bấm Đăng nhập lại. Muốn khỏi đăng nhập lại: bấm **Publish app** (chuyển sang "In production"; vì chỉ mình dùng nên bỏ qua bước xác minh, lúc đăng nhập bấm "Advanced → Go to … (unsafe)").
4. Menu ☰ → **APIs & Services → Credentials** → **Create credentials → OAuth client ID** → Application type: **Desktop app** → **Create** → **Download JSON**.

## 2. Đưa file vào ứng dụng

1. Mở ứng dụng → **Cài đặt** → khung **Kết nối Google** → bấm **1. Chọn file OAuth client (JSON)…** → chọn file vừa tải.
2. Bấm **Đăng nhập Google** → trình duyệt mở ra → chọn tài khoản → đồng ý hai quyền (Drive, Sheets).
3. Quay lại ứng dụng: khung Kết nối Google hiện "✓ đã đăng nhập <email>".

File được chép vào `du-lieu/google/client_secret.json`, mã đăng nhập lưu ở `du-lieu/google/token.json`.
Hai file này chỉ nằm trên máy, không đưa lên GitHub. Muốn thôi dùng: bấm **Đăng xuất** trong ứng dụng.

## Kiểm tra bằng dòng lệnh (không bắt buộc)

```powershell
python scripts\gf.py
```

In ra `"ok": true` và email là đã đăng nhập xong.
