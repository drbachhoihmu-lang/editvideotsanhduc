# Cài đặt skill ds-video-vertical (Windows)

Skill dùng với Claude Code. Sau khi cài, chỉ cần nói với Claude: "edit giúp tôi video này" kèm file
hoặc thư mục clip — Claude tự chạy cả quy trình theo `SKILL.md`.

## 1. Cài skill
- Claude Code: chép thư mục `ds-video-vertical` vào `%USERPROFILE%\.claude\skills\`
  (hoặc trong Claude Code gõ: "cài skill <đường dẫn tới ds-video-vertical.skill>").

## 2. Phần mềm cần có
| Thứ | Ghi chú |
|---|---|
| ffmpeg bản **full** (gyan.dev "full_build") | cần libass (phụ đề), zscale (đổi màu HDR iPhone), libx264. `winget install Gyan.FFmpeg` |
| Python 3.10+ | `pip install -r requirements.txt` (trong thư mục skill) |
| Git for Windows | các script chạy lâu được gọi qua Git Bash (`C:\Program Files\Git\bin\bash.exe`) |
| Node.js 18+ | để render thẻ chữ bằng Remotion |
| (tuỳ chọn) card NVIDIA + driver | nhận giọng nhanh; không có thì chạy CPU (chậm hơn nhiều) |

## 3. Dự án Remotion cho thẻ chữ
```bash
xcopy /E /I "%USERPROFILE%\.claude\skills\ds-video-vertical\remotion" D:\the-chu-remotion
cd D:\the-chu-remotion
npm install
npx remotion still src/index.ts LowerThird thu.png --frame=60     # thử: phải ra ảnh băng tên
```
Đường dẫn này đưa vào `--remotion` khi tạo lô (`scripts/newbatch.py`).

## 4. Kho sound effect
Một thư mục chứa các file theo tên trong `SKILL.md` (mục "Kho sound effect"). Đặt biến môi trường
`DSV_SFX_DIR=<thư mục>` hoặc truyền `--sfx` khi tạo lô.

## 5. Hồ sơ kênh
Mở `references/kenh-bac-si-hoi.md`. Kênh khác: chép thành `references/kenh-<ten>.md`, sửa tên chuyên gia,
chức danh (băng tên), điều cấm nói, kiểu thẻ, đường dẫn kho feedback / kho cảnh thật của mình. Nội dung băng
tên mặc định nằm ở `scripts/render_ov.py` (nhánh `"lower"`) — đổi theo kênh hoặc ghi `name`/`title` trong
`overlays.json` từng video.

## 6. Kiểm tra máy
```bash
python "%USERPROFILE%\.claude\skills\ds-video-vertical\scripts\kiemtra.py" D:\the-chu-remotion "<thư mục sfx>"
```
In ra từng mục ĐẠT / THIẾU kèm cách sửa.

## 7. Ghi chú
- Font phụ đề: Segoe UI Black (có sẵn trên Windows). Thumbnail: Segoe UI Black, hoặc đặt `DSV_THUMB_FONT`.
- Video nguồn iPhone HDR (HLG) được tự đổi về SDR khi dùng làm dải bối cảnh.
- Mục lục kho feedback / kho cảnh thật chứa thông tin khách hàng: KHÔNG gửi kèm skill khi chia sẻ.
