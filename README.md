# editvideotsanhduc

Bộ công cụ dựng video dọc 9:16 cho kênh Thạc sĩ Anh Đức (skill `ds-video-vertical` của Claude Code).

- `scripts/` — các bước dựng: chuyển giọng thành chữ, cắt khoảng lặng, phụ đề, cảnh minh hoạ, nhạc, giao lên Drive.
- `app/` — bảng theo dõi video (chạy ở máy, cổng 8770).
- `remotion/` — thẻ chữ động.
- `sfx-anhduc/` — hiệu ứng âm thanh tự tạo (tiêu đề bay vào, ting cảnh minh hoạ, thả tim, theo dõi).
- `models/` — mô hình tách nền / dò mặt của MediaPipe.

Video gốc, video đã dựng và file trung gian KHÔNG nằm trong kho này.
