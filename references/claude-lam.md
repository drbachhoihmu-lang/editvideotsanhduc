# Ô "Claude làm" — Claude edit tiếp bản thô của ứng dụng

Người dùng tick **Claude làm** ở mục Video (29/12/2026, giống app Ghép video Flow) thì máy dựng **bản thô**: đã cắt, chỉnh màu,
ghép cảnh, tiêu đề, nhạc nền; **chưa có phụ đề và tiếng hiệu ứng**. Khi người dùng nói "làm các video đang chờ Claude":

1. Lấy danh sách (ứng dụng phải đang mở):
   `curl -s -X POST -d '{}' http://127.0.0.1:8770/api/claude_ds`
   Mỗi mục có `lo`, `n`, `video` (bản thô), `phu_de` (.srt đã soát chính tả), `moc_canh` (file chữ), `tep_ra` (nơi đặt bản làm xong).
2. Báo đã lấy: `curl -s -X POST -d '{"lo":"<lo>","n":"<n>","hanh":"lay"}' http://127.0.0.1:8770/api/claude_muc`
3. Edit bằng `scripts/claude_dung.py` (kiểu mới 30/12/2026, video mẫu 4113; người dùng chê kiểu trước "cảnh xuất hiện không có tiếng,
   remotion thưa thớt đơn giản").
   - Đọc `phu_de`, xem khung hình từng cảnh minh hoạ, viết `lam-viec/claude_the_c<n>.json` (các kiểu thẻ và cách ghi: đầu file script), rồi:
     `python scripts/claude_dung.py du-lieu/video/<lo> <n> du-lieu/video/<lo>/lam-viec/claude_the_c<n>.json` (thêm `--chi-lop` để thử giờ, chưa dựng).
   - Cứ 4–6 giây có một hiệu ứng, đổi kiểu liên tục (bước số, ý, vòng lặp, nên/không nên, con số, dãy biểu tượng, nhãn cạnh đầu, ô bình luận).
     Ghi `khi` = mấy chữ thạc sĩ nói để thẻ bật đúng lúc. Cảnh minh hoạ nào cũng có tên cảnh ngắn và icon.
   - Chữ lấy từ lời nói, ngắn gọn, không thêm lời hứa sức khỏe. Không làm băng tên. Dấu "|" trong `chu` = chỗ xuống dòng.
   - Script tự lo: tiếng ở MỌI cảnh vào và ở các thẻ, dải chuyển cảnh, dọn phụ đề (tên Tazoki, chữ ghi thừa), chừa CPU, nén bằng card đồ hoạ.
     Khoảng 5 phút cho video 2 phút 20; chạy từng video một.
   - Trích khung hình ở từng thẻ để xem lại (che mặt, tràn khung, đè phụ đề, sai chữ). Đo lại độ dài, âm lượng.
   Dựng xong là ứng dụng hiện nút **▶ Bản Claude** cho người dùng xem ngay, chưa gửi đi đâu.
4. Báo xong: như bước 2 với `"hanh":"xong"`. **Lệnh này gửi video lên Drive và ghi Sheet ngay**, nên chỉ gọi khi bản đã đạt.

Ứng dụng từ chối "xong" nếu video vừa được dựng lại hoặc sửa màu: lấy bản mới rồi làm lại từ bước 2.
Mã nguồn: `scripts/claude_lam.py` (trạng thái, file mốc), `scripts/final.py` (`tho`), `app/app.py` (`api_claude_ds`, `api_claude_muc`).
