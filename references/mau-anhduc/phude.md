Kiểm chứng PHỤ ĐỀ + THẺ + B-ROLL — lô {LO}, clip {N} (kênh Thạc sĩ Anh Đức). Python: "{PY}" với DSV_BATCH={LO}.
KHÔNG sửa file của lô; chỉ ghi vào {LO}/kiemtra/ (hậu tố _c{N}). Không kết thúc lượt trả lời khi tác vụ nền còn chạy.
NGHE LẠI bằng công cụ chung: {PYMLX} {S}/nghe_lai.py <wav 16 kHz> kiemtra/phude_c{N}_viec.json kiemtra/phude_c{N}_kq.jsonl
(nghe lại toàn bản dựng: nối các keep thành wav trong kiemtra/ rồi chia khúc ~25 s). Có KHOÁ GPU (xếp hàng, cứ chờ);
KHÔNG tự import mlx_whisper / faster_whisper (nhiều tiến trình cùng nạp mô hình làm treo máy).

Dữ liệu: v{N}.json, v{N}.meta.json (keeps, làm tròn 30 fps), v{N}.ass (giây bản dựng), overlays.json["{N}"], slots.json["{N}"],
map.json, bt/clip{N}.json. fix.py giữ mốc từng từ khi cụm sửa cùng số từ; cụm khác số từ bị chia theo ký tự → soát kỹ.
1. Phụ đề: mọi Dialogue Start = remap(s) ± 0,03 s; không chữ nào của drop lên phụ đề; mọi từ giữ xuất hiện đúng 1:1, đúng THỨ TỰ (đọc
   từng cụm); ≤ 3 từ/cụm; không chồng dòng; chữ tô < 0,05 s → canh_bao. Đối chiếu với tiếng THẬT (nghe lại bản dựng + RMS/phụ âm đầu):
   chữ tô sớm/trễ ≥ 0,1 s, chữ tô trên lặng, cả cụm lệch một âm tiết → đề xuất va_tu "doi" (giữ thứ tự).
2. Thẻ tiêu đề: t = 0, dur hết đúng câu tiêu đề (tắt cứng, không đè từ sau); mọi chữ trên thẻ có trong lời; like/follow (nếu có) đúng
   chữ "thả/chia/theo/đăng"; xác nhận không bỏ sót lời kêu gọi like/follow.
3. B-roll (kiểu trọn 8 s): số cảnh theo độ dài, khoảng 1 cảnh mỗi 15–18 s (không giới hạn trên; người dùng 15/12/2026), mỗi cảnh ≈ 8 s, cách nhau ≥ 6 s, không che thẻ tiêu đề/CTA/câu chốt quan trọng. In lời đang nói
   suốt 8 s của mỗi cảnh và xem dải khung {LO}/canh/khung/<số>.jpg (tải bằng scripts/tai_canh.py nếu chưa có): cảnh nào
   lệch nghĩa ở bất kỳ đoạn nào trong 8 s → canh_bao + đề xuất cảnh thay bằng MÔ TẢ "can" {ten, tu_khoa, mo_ta} (máy tự tìm trong kho —
   KHÔNG mở danh mục kho KHO.md, người dùng 15/12/2026) hoặc dời src_a. Mép khe đã được tự khớp với cú cắt.
4. map.json: khe "{N}_i" có file, trim [0, ~8].
ĐỀ XUẤT DẠNG MÁY ĐỌC (người điều phối áp tự động bằng scripts/ap_kiemchung.py):
- kiemtra/phude_c{N}_dexuat_va_tu.json = danh sách nhóm va_tu [{"muc": A bắt buộc / B nên / C tuỳ chọn, "ten", "doi"/"them"/"xoa",
  "ly_do"}] theo mốc v{N}.json HIỆN TẠI, đã mô phỏng `va_tu.py --thu` + ghep_bt trên bản sao trong kiemtra/phude_c{N}_sim/;
- kiemtra/phude_c{N}_dexuat_khe.json (chỉ khi cần) = {"doi": [{"stt": thứ tự khe trong bt (1..), "src_a"?: giây gốc mới, "clip"?: "057",
  "ly_do"}], "bo": [stt, ...]}.
Trả lời cuối: OK/KHÔNG OK; findings [mức, giây gốc / giây bản dựng, chi tiết, đề xuất]; số liệu; tóm tắt 3–5 câu.
