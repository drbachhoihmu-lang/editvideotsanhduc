# Ô "Claude làm" — Claude edit tiếp bản thô của ứng dụng

Người dùng tick **Claude làm** ở mục Video (29/12/2026, giống app Ghép video Flow) thì máy dựng **bản thô**: đã cắt, chỉnh màu,
ghép cảnh, tiêu đề, nhạc nền; **chưa có phụ đề và tiếng hiệu ứng**. Khi người dùng nói "làm các video đang chờ Claude":

1. Lấy danh sách (ứng dụng phải đang mở):
   `curl -s -X POST -d '{}' http://127.0.0.1:8770/api/claude_ds`
   Mỗi mục có `lo`, `n`, `video` (bản thô), `phu_de` (.srt đã soát chính tả), `moc_canh` (file chữ), `tep_ra` (nơi đặt bản làm xong).
2. Báo đã lấy: `curl -s -X POST -d '{"lo":"<lo>","n":"<n>","hanh":"lay"}' http://127.0.0.1:8770/api/claude_muc`
3. Đọc `moc_canh`, gắn phụ đề và tiếng hiệu ứng lên `video`, xuất ra đúng `tep_ra`.
   - Giữ nguyên độ dài, khung hình, 30 khung/giây; không ghi đè bản thô.
   - Tiếng: pop ngắn, dứt khoát, tối đa 1 giây, đặt ở mốc "đặt tiếng"; không dùng tiếng vút / whoosh kéo dài.
   - Thẻ ghi "đừng hiện phụ đề trong lúc này" thì bỏ phụ đề ở quãng đó.
   - Xem lại vài khung hình và nghe lại trước khi báo xong.
4. Báo xong: như bước 2 với `"hanh":"xong"`. **Lệnh này gửi video lên Drive và ghi Sheet ngay**, nên chỉ gọi khi bản đã đạt.

Ứng dụng từ chối "xong" nếu video vừa được dựng lại hoặc sửa màu: lấy bản mới rồi làm lại từ bước 2.
Mã nguồn: `scripts/claude_lam.py` (trạng thái, file mốc), `scripts/final.py` (`tho`), `app/app.py` (`api_claude_ds`, `api_claude_muc`).
