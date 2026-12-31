# editvideotsanhduc

> **Claude đọc trước:** được nhờ "làm các video đang chờ Claude", edit tiếp video của ứng dụng hoặc giao lên Drive thì làm theo
> [`HUONG-DAN-CLAUDE-LAM-VIDEO.md`](HUONG-DAN-CLAUDE-LAM-VIDEO.md).

**Bản độc lập (28/11/2026):** mở bằng biểu tượng Desktop "Dựng video Anh Đức" (`Mo App Dung Video.pyw`), không còn điều khiển
bằng chat Claude desktop. AI biên tập / xem lại gọi qua CLI Claude, GPT (Codex), Gemini — xem `HUONG-DAN-SU-DUNG.md`
và `HUONG-DAN-GOOGLE.md`.

Bộ công cụ dựng video dọc 9:16 cho kênh Thạc sĩ Anh Đức (skill `ds-video-vertical` của Claude Code).

- `scripts/` — các bước dựng: chuyển giọng thành chữ, cắt khoảng lặng, phụ đề, cảnh minh hoạ, nhạc, giao lên Drive.
- `app/` — bảng theo dõi video (chạy ở máy, cổng 8770).
- `remotion/` — thẻ chữ động.
- `sfx-anhduc/` — hiệu ứng âm thanh tự tạo (tiêu đề bay vào, ting cảnh minh hoạ, thả tim, theo dõi).
- `models/` — mô hình tách nền / dò mặt của MediaPipe.

Video gốc, video đã dựng và file trung gian KHÔNG nằm trong kho này.
