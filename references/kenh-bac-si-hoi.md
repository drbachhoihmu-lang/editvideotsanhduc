# Hồ sơ kênh: Bác sĩ Hội (BS.CKI Nguyễn Bách Hội — Trung tâm Tiêu hóa, BV Ung bướu Hưng Việt)

Hồ sơ này thắng mọi mặc định của skill. Kênh khác: chép file này thành `kenh-<ten>.md` rồi sửa từng mục.

## 1. Loại video
- **Chuyên gia trao giá trị** (bác sĩ nói, 2–3 phút): dựng trọn gói, phong cách lồng ghép bối cảnh
  (`ads-style.md`), chèn 2–3 đoạn feedback khách hàng, mỗi đoạn một khách khác nhau.
- **Clip quảng cáo ngắn** (8–15 s): không chèn feedback.
- Bản người dùng đã duyệt làm chuẩn ("giữ nguyên phong cách như vậy"): video chuyên gia 2–3–4 (10/2026) +
  MVI_1258 — thẻ chữ trên, phụ đề karaoke, dải bối cảnh, băng tên, 3 feedback, không nhạc.

## 2. DNA thương hiệu — KHÔNG được
- Hứa "khỏi 100%", "khỏi hẳn", "không bao giờ tái phát"; bác sĩ tự hứa mốc thời gian ("7–10 ngày", "2–3 tuần")
  hay in to các mốc đó. Lời khách tự kể kết quả thì được giữ (vd "giảm 8–9 phần").
- Doạ ung thư / biến chứng nặng (chữ "ung thư" trên phụ đề, ảnh tế bào ác tính).
- Nêu tên hay chê bệnh viện, bác sĩ, sản phẩm thuốc của nơi khác.
- Số điện thoại / sticker hotline trên video (người dùng chốt 03/10/2026). CTA chỉ bằng lời + thẻ
  "NHẮN TIN CHO BÁC SĨ HỘI".
- Dùng ảnh/clip AI giả làm bệnh nhân thật của phòng khám.
Nên dùng: "phục hồi ổn định", "hạn chế tái phát", "cải thiện bền vững", "theo sát, điều chỉnh theo cơ địa".

## 3. Hình thức đã chốt
- **Thẻ chữ trên** (mọi câu nhấn, nhãn feedback): Montserrat ExtraBold in hoa, navy #051B3A, dòng cuối to hơn
  (dòng trên ≈ 0,72×), gạch chân vàng #FFC107 nét đều bo tròn chạy trái → phải, thẻ trắng bo góc bóng nhẹ
  (`remotion/overlays/PhraseV3.tsx`). Không quay lại kiểu bút dạ quang cũ.
- **Băng tên** (`LowerThird`): "BS.CKI NGUYỄN BÁCH HỘI" + 2 dòng vàng "Trung tâm Tiêu hóa" /
  "Bệnh viện Ung bướu Hưng Việt" (mặc định của render_ov.py).
- **Thumbnail**: khung xanh gradient, chữ trắng viền tối, câu hỏi của video; khung bìa 0,1 s đầu = thumbnail.
- **Nhạc nền**: mặc định KHÔNG nhạc. Không dùng bài "Sân Nhà Chiều Mẹ" — đã gỡ khỏi mọi video vì phong cách nhạc
  không hợp kênh Bác sĩ Hội (KHÔNG phải vấn đề bản quyền: bài do người dùng tự tạo trên Suno; bài này dùng cho kênh
  Thạc sĩ Anh Đức).
  Muốn nhạc thì hỏi người dùng bài nào, ghép bằng music_bed.py.
- **Làm đẹp**: sáng da, môi hồng, răng trắng nhẹ, tự nhiên (beauty.py, mức mặc định).

## 4. Kho tư liệu (trên máy của kênh)
- **Feedback khách hàng** (khách đã đồng ý cho dùng): `D:\HONGHAI\kho-feedback\` — `goc\`, `ghi_loi\`,
  `bo_cuc.json` (crop cho bản có khoảng đen), `INDEX.md` (đoạn hay đã chọn sẵn + danh sách tránh).
  Nhãn: "KHÁCH Ở <TỈNH>" nếu biết tỉnh, không thì "KHÁCH HÀNG CHIA SẺ". Soát lời trên phụ đề cháy chữ;
  phụ đề cháy chữ thường trễ 0,3–0,8 s → `sub_on`.
- **Cảnh khám thật** (dải bối cảnh "bác sĩ đồng hành sát", cầu nối trước feedback): `D:\HONGHAI\kho-phong-kham\`
  — `goc\` (iPhone HDR, final.py tự đổi màu), `mo_ta\`, `INDEX.md` (★ = không lộ mặt bệnh nhân). Chỉ dùng đoạn ★
  trừ khi người dùng xác nhận bệnh nhân đồng ý. Không dùng 2 clip cùng một buổi khám trong một video.
- **B-roll AI** (người dùng tạo bằng Flow/Veo từ prompt của mình, mỗi prompt vài bản): nhân vật 45–55 tuổi,
  không tóc bạc, tay không nhăn (xem authoring.md).
- Mục lục kho chứa thông tin cá nhân khách hàng → KHÔNG chép vào skill khi chia sẻ.

## 5. Giao hàng
- Thư mục trên Desktop: `Video Bac si Hoi - <tên>\` gồm `final\`, `thumb\`, `sub\` (SRT theo bản đã chèn —
  srt_fb.py), `broll\PROMPT-FLOW-COPY.txt`, `TITLE-HASHTAG.txt` (tiêu đề + mô tả + 4 hashtag, có #bacsihoi).
- Báo người dùng bằng con số (độ dài, lệch hình–tiếng, LUFS) và nêu rõ mọi giả định về chữ nghe không rõ.
