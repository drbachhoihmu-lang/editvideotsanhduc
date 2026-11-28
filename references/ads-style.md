# Phong cách "lồng ghép bối cảnh" — học từ 11 reel ads của đội Đàm (03/10/2026)

Nguồn: 11 reel quảng cáo Facebook (106–209 s, chuyên gia tiêu hoá nói) của một đội ads chuyên nghiệp.
Tự học phong cách từ bộ video mẫu khác: mục 10 cuối file (`scripts/hoc_phong_cach.py`).
Áp dụng cho video chuyên gia, GIỮ các quy ước riêng của kênh trong `kenh-<ten>.md`: kiểu thẻ chữ đã chốt,
phụ đề karaoke, kho feedback, DNA thương hiệu (không hứa khỏi, không doạ ung thư…).

## 1. Dải bối cảnh 1/3 trên — kỹ thuật cốt lõi (8/11 reel)
Khi bác sĩ nói một danh từ minh hoạ được (triệu chứng, món ăn/bài thuốc, cơ quan, xét nghiệm, cảnh khám…),
1/3 trên khung hiện hình minh hoạ, bác sĩ vẫn nói ở 2/3 dưới.
- Kích thước: cao 30–35 % khung (khung 1920: ~600–650 px; ảnh 16:9 rộng 1080 = 608 px là vừa), mép dưới
  làm mờ dần 80–100 px, KHÔNG viền cứng.
- Cảnh bác sĩ dời xuống ~250 px (không thu nhỏ) để đỉnh đầu nằm ngay dưới dải — mặt không bị che.
  Phần đáy bị đẩy ra ngoài là bàn/tay, không sao.
- Mốc vào: đầu từ khoá, sớm 0–0,25 s (lấy từ words/tl.py). Ra: cắt cứng về khung đầy đủ khi hết ý.
- Độ dài: danh sách → mỗi ý 0,8–1,7 s, đổi đúng từng danh từ (đổi ảnh bắn liên thanh ở hook: 0,4–0,9 s);
  ý đơn → 2–3,5 s; clip cảnh thật cho câu dài → 2–5 s/clip.
- Đổi ảnh: zoom-blur 0,1–0,15 s (ảnh mới phóng 130 % → 100 % kèm mờ) hoặc cắt cứng; kèm tiếng "clik/pop".
- Đặt cú cắt nhảy của bác sĩ TRÙNG khung đổi ảnh → mắt nhìn ảnh mới, không thấy giật.
- Trong lúc có dải: ẩn thẻ chữ trên của kênh (đụng vùng), phụ đề vẫn chạy ở dưới.
- Nội dung dải:
  * ảnh/clip minh hoạ triệu chứng, món ăn, bài thuốc, cơ quan (AI/stock — KHÔNG để lộ watermark);
  * cảnh THẬT phòng khám (bác sĩ tư vấn, khám bụng, cầm phiếu, phòng nội soi) — chỉ dùng cảnh thật cho ý
    "bệnh nhân của bác sĩ…", "bác sĩ trực tiếp…"; KHÔNG dùng AI giả làm bệnh nhân thật.
- Chỗ nên chèn mà các reel bỏ phí: "tăng tiết acid", "dịch mật trào lên thực quản", "co thắt dạ dày",
  "phục hồi niêm mạc", "chế độ ăn uống", "đêm kê gối cao", "kết quả nội soi gần nhất".
- Công cụ: `strips.json` (xem mục 9) → final.py tự dời cảnh, ghép dải, làm mờ mép, thêm tiếng.

## 2. Cầu nối "lời hứa → cảnh thật → feedback"
Câu "nhiều bệnh nhân của bác sĩ Hội… họ phản hồi rằng…" đi kèm dải trên chiếu 3–4 clip khám THẬT
(2,2–5 s/clip), hết câu thì CẮT THẲNG vào cuộc gọi feedback. Người xem "thấy" phòng khám trước khi nghe
khách. Feedback khớp đúng điều vừa nói (nói về "ở xa" → khách ở xa; nói "sau vài tuần" → khách kể mốc đó).
Bác sĩ hỏi theo thang 10 ("so 10 phần thì đỡ mấy phần?") để khách tự nói con số — dùng lời KHÁCH, bác sĩ
không tự hứa mốc.

## 3. Mở đầu
- Khung bìa: 2–3 khung đầu (0–0,1 s) là ảnh tĩnh đúng chủ đề (thumbnail của kênh) → Reels/TikTok lấy làm
  ảnh xem trước. final.py chèn tự động nếu có `giao/thumb/clipN.jpg` (cover).
- Thẻ hook đứng suốt câu hook (5–7 s), KHÔNG chạy phụ đề cùng lúc (một lớp chữ). Vào bằng zoom-blur/hiện dần
  0,2–0,35 s, ra bằng phóng to + mờ 0,3–0,5 s hoặc tắt cứng cùng cú cắt.
- Nhịp 2 thẻ: thẻ "vấn đề" (0–3 s) → thẻ giữ chân ("XEM HẾT VIDEO ĐỂ…") (3–6,5 s), đổi thẻ có tiếng "ting".
- Thẻ hook dạng danh sách triệu chứng (2 dòng bệnh + 2 ô màu triệu chứng) khớp từng từ câu nói; một cụm
  nhấn đảo màu; có thể có ô "NHƯNG…" để lật vấn đề. Kênh mình vẽ bằng PhraseV3 (Montserrat navy, dòng cuối
  to, gạch chân vàng) — chỉ mượn bố cục ý, không mượn màu đỏ–xanh của họ.
- Lưới 2×2 cảnh khám thật + thẻ câu hỏi ở giữa (reel 4, 11): mở bằng "phòng khám đang đông", lật 3D vào/ra.
  Cần kho cảnh phòng khám thật.
- Hook triệu chứng cắt nhảy dày ~1,5 s/cú; thân bài ~4–5 s/cú, xen punch-in 100 %↔110–115 %.

## 4. Uy tín
- Lower-third khi bác sĩ tự giới thiệu ("Chào cô chú, Bác sĩ Hội đây"): quả cầu sáng → băng navy vát quét ra
  0,7 s → tên đậm → chức danh gõ dần → giữ 6–8 s → tắt; TẮT phụ đề trong lúc đó. (overlays type "lower".)
  Không đặt cùng lúc với thẻ chữ trên (bản thử 03/10 bị 3 lớp chữ cùng lúc ở 51–57 s — rối).
  Nội dung chốt với người dùng (03/10/2026): tên "BS.CKI NGUYỄN BÁCH HỘI", chức danh 2 dòng vàng
  "Trung tâm Tiêu hóa" / "Bệnh viện Ung bướu Hưng Việt" (mặc định trong render_ov.py; ngăn dòng bằng 
).
- Hoặc thay lower-third bằng dải trên chiếu cảnh thật bác sĩ ở phòng nội soi + tiếng màn trập (camerashut).
- Đổi bối cảnh quay theo chương (hook / dẫn chứng / giải thích / CTA) — giữ đồng phục giống nhau.

## 5. Chữ
- Phụ đề: IN HOA, đậm, 1–3 từ/cụm, từ đang nói vàng; ngắt cụm THEO NGHĨA (không tách "BÁC SĨ / HỘI",
  "PHỤC / HỒI"); đặt ≤ 80 % chiều cao (tránh caption/nút của Reels che).
- Mã màu: ĐỎ = nỗi đau/con số; TRẮNG = giải pháp; VÀNG = từ đang nói. Cụm đắt giá tách riêng, to 1,3–2×.
- Lời bệnh nhân kể (trích) → phụ đề ngôi thứ nhất ("TÔI KIÊNG KHEM KỸ LẮM MÀ VẪN ĐAU").
- Liệt kê có đánh số ("THỨ NHẤT / THỨ HAI / THỨ BA") làm điểm neo.
- Phụ đề feedback khác kiểu phụ đề chính (chữ thường / hộp trắng chữ đỏ của kho feedback) → báo "lời khách".
- Lỗi các reel mắc mà kênh phải tránh: phụ đề tự động sai tên ("QUÁ SỢI" = BÁC SĨ HỘI, "ĐỘI 5" = ĐỘI NGŨ,
  "BÁC SĨ MÔI/MỖI") → luôn có fixes.json cho tên riêng; hai lớp phụ đề chồng nhau.

## 6. Âm thanh (mã SFX theo cảm xúc — kho sound effect của người dùng)
| Sự kiện | File |
|---|---|
| đổi ảnh trong dải / ảnh bệnh | `clik.MP3` / `click mouse.MP3` (nhỏ, -30 LUFS) |
| câu lợi ích, giải pháp, CTA, đổi thẻ hook | `correct ding.MP3` / `ding.MP3` |
| hiện cảnh thật của bác sĩ/phòng khám | `camerashut.MP3` |
| chuyển chương lớn, vào/ra feedback | `woosh.MP3` / `fast whoosh.MP3` |
| nhắc tên phác đồ, mở vòng tò mò (1 lần) | `glitter lean slow rise.MP3` / `magic reveal.MP3` |
| đoạn kể khổ, triệu chứng nặng | IM LẶNG (không SFX) |
Nhạc nền thấp hơn giọng 11–13 dB (vài reel chỉ 5 dB — quá to). Đoạn feedback phải cùng độ to với phần còn lại
(một reel to hơn 5 LU — lỗi). Kết: fade đen 0,5–0,7 s, không để đuôi đen dài.

## 7. CTA
- Rào cản thấp, cụ thể: "chỉ cần nhắn triệu chứng + kết quả nội soi gần nhất (nếu có), bác sĩ xem và tư vấn
  hướng phục hồi phù hợp — tiết kiệm thời gian đi lại". Nói 2 lần (giữa bài và cuối).
- Góc máy rộng hơn cho câu CTA. Từ khoá CTA đỏ, to hơn.
- KHÔNG gắn số điện thoại/sticker hotline lên video Bác sĩ Hội (người dùng chốt 03/10/2026), dù reel ads
  có số hotline. CTA chỉ bằng lời + chữ "NHẮN TIN CHO BÁC SĨ HỘI".

## 8. Cách nói an toàn nên mượn / điều không học
Mượn: "phục hồi ổn định", "hạn chế tái phát trong thời gian dài", "điều quan trọng không phải hết đau vài ngày",
"mỗi người một liệu trình riêng", "theo sát, điều chỉnh theo từng giai đoạn".
KHÔNG học: bác sĩ tự hứa mốc ("7–10 ngày", "2–3 tuần", "5–10 ngày") hay in to màu đỏ; "khỏi"; số liệu không
nguồn ("90 %"); doạ biến chứng/ung thư (chữ "ung thư", ảnh tế bào ác tính); chê nơi khác ("đi nhiều viện",
"gói gel", "rắc vàng vào thuốc cũng không khỏi"); ảnh phòng chờ bệnh viện khác; ảnh stock còn watermark;
khung rác/ảnh không liên quan ở 0,1 s đầu; 130 s nói liền không minh hoạ.

## 9. Sản xuất
- Một thân bài, nhiều hook: quay 3–4 câu hook cho mỗi video → xuất 3–4 bản để chạy thử (reel 5/6, 10/11 cùng
  thân khác hook; reel 7 ghép đầu mới vào thân reel 4).
- Khi quay: chừa đầu (đỉnh đầu ở 30–40 % khung) để dải trên không phải dời nhiều.
- Prompt ảnh/clip cho dải trên: tỉ lệ 16:9, chủ thể ở giữa, nền gọn, không chữ, 2–4 s; một prompt cho mỗi
  danh từ được liệt kê (xem authoring.md phần prompt b-roll, thêm nhãn "DẢI TRÊN").
- `strips.json`: `{"<clip>": [{"t0": 54.0, "t1": 69.0, "items": [{"t": 54.0, "src": "strip/c1_a.mp4"},
  {"t": 59.2, "src": "strip/c1_b.jpg", "focus": 0.3}], "shift": 250, "h": 620}]}` — mốc là giây trên bản dựng
  (như overlays). `focus` = vị trí cắt dọc (mặc định 0,3 cho clip dọc, 0,5 cho clip ngang). Mỗi khối có thể đặt
  `"sfx": null` để bỏ tiếng click.
- Phụ đề tô đỏ từ khoá: `emph.json` + `scripts/sub_emph.py N` (chạy sau sub_hold, trước final.py).
- Đã thử trên video 4 (lô VID_234_demo, 03/10/2026): dải 24,4–32,6 s và 58,2–67,55 s, khung bìa, băng tên ở 51,3 s.

## 10. Tự học phong cách từ bộ video mẫu khác
Khi người dùng gửi danh sách video mẫu (link Facebook/TikTok/YouTube, sheet, thư mục):
1. Tải về một thư mục riêng (`pip install yt-dlp`; `python -m yt_dlp -f "bv*+ba/b" --merge-output-format mp4
   -o "reel_%(id)s.%(ext)s" <link>`). Hỏi người dùng trước khi tải nếu chưa được cho phép.
2. `python scripts/hoc_phong_cach.py <thu_muc>` → `pt/<mã>_sheetN.jpg` (khung 2 s/lần + sau mỗi cắt cảnh),
   `pt/<mã>.txt` (lời thoại), `pt/<mã>.stats.json` (LUFS, mức nền khi im → có nhạc nền không, điểm "đập" → SFX).
3. Xem HẾT các tấm khung (mỗi reel 3–5 tấm), soi thêm khung chi tiết ở chỗ lạ; ghi chép theo mẫu 8 mục:
   hook + cấu trúc theo giây, bố cục khung, lồng ghép bối cảnh (loại hình, từ khoá kích hoạt, độ dài, hiệu ứng),
   chữ, nhịp dựng, âm thanh, đáng học (làm lại được), không nên học (vi phạm DNA kênh, lỗi kỹ thuật).
   Nhiều reel thì chia cho vài agent song song, mỗi agent 2–3 reel, cùng một mẫu ghi chép.
4. Tổng hợp những gì lặp lại ở nhiều reel thành thông số dựng cụ thể (kích thước, giây, màu, SFX) rồi mới
   đưa vào skill. Dựng thử trên một video đã giao (để riêng) cho người dùng duyệt trước khi áp dụng.
