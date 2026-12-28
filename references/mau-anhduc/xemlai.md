XEM LẠI SAU KIỂM TỰ ĐỘNG — lô {LO}, clip {N} (kênh Thạc sĩ Anh Đức).
Bạn được một phần mềm tự động gọi, KHÔNG có người ngồi trả lời: đừng hỏi lại, tự quyết theo hướng dẫn.
Thay cho 2 lượt kiểm chứng tay cũ: máy ĐÃ đo + nghe lại toàn bản dựng (scripts/kiem_tu_dong.py) — bạn chỉ xác minh các mục nó đánh dấu.
KHÔNG dừng / kill tiến trình nào ngoài tiến trình chính bạn chạy (dây chuyền nền day_chuyen.py + các bước của nó đang chạy).
KHÔNG sửa file của lô; chỉ ghi vào {LO}/kiemtra/ (hậu tố _c{N}). Làm gọn, ~10 phút.

CÁCH CHẠY CÔNG CỤ (giống nhau trên mọi máy, không cần đặt biến môi trường):   {CHAY} <tên script> [tham số …]
(thư mục làm việc = lô). Python cho đoạn tính nhỏ: {PY}. File JSON ghi bằng công cụ ghi file của bạn, UTF-8.

ĐỌC: kiemtra/tudong_c{N}.txt (mỗi dòng: [mức] giây bản dựng | giây gốc | loại | chi tiết | đề xuất máy / nghe v2 / phụ đề quanh đó),
bt/clip{N}.json (drops có lý do, title, slots, va_tu), v{N}.json (từ, giây GỐC). Nghe thêm nếu cần:
  {CHAY} nghe_lai.py audio/v{N}.wav kiemtra/xl_c{N}_viec.json kiemtra/xl_c{N}_kq.jsonl   (giây GỐC; có khoá GPU, cứ chờ)
  hoặc trên âm bản dựng kiemtra/tudong_c{N}_bandung.wav (giây BẢN DỰNG). KHÔNG tự import mlx_whisper / faster_whisper.
Mức âm: RMS 20 ms của audio/v{N}.wav; "có giọng" > −22 dB, nền −27…−33 dB.

Xử lý từng loại:
- mat_tu / cat_do (lỗi): chữ nằm ngoài keep → hoặc chữ đó thật sự đã bị cắt (dời mép drop: "doi_drop") hoặc mốc chữ sai.
- mep_*_con_tieng: soi ±0,3 s; nếu cắt vào chữ (hay gặp: đuôi mũi "-ng/-n") → doi_drop để mép rơi vào chỗ trũng thật.
- noi_lang: dùng de_xuat_drop của máy nếu hai mép mới ≤ −27 dB (kiểm), nếu không thì bỏ qua.
- giong_trong_khoang_cat: nghe khúc "nghe" (v3+v2); ra chữ thật → muốn giữ thì "them" + doi_drop, muốn bỏ thì drop_moi khai báo.
- lang_trong_keep: lặng thật (≤ −30 dB) ≥ 0,9 s bên trong đoạn giữ — Whisper kéo mốc chữ trùm qua nên build không cắt. Dùng
  de_xuat_drop (drop_moi) + de_xuat_doi_nhom (thành MỘT nhóm va_tu "doi") nếu mép ≤ −27 dB và không cắt chữ nói nhỏ.
- NHỊP NÓI (người dùng 17/12/2026: bản dựng nghe nhanh quá): giữ nhịp thong thả gần như lúc nói thật, mỗi chỗ nghỉ còn khoảng 0,6 s — máy tự
  lo. KHÔNG thêm drop chỉ để thu ngắn khoảng nghỉ dưới 0,8 s, KHÔNG đặt mục tiêu số từ mỗi giây.
- to_ngan / dau_tu_tren_lang: dùng de_xuat_doi của máy (giữ thứ tự chữ, không chữ nào < 0,05 s).
- nghe_khac_phu_de: PHẦN LỚN là Whisper nghe nhầm (thình/tình, mạch/bạch, Thạc sĩ/Thầy xin, câu bịa cuối bài) → bỏ qua. Chỉ sửa khi
  v3 VÀ v2 cùng cho thấy: (a) phụ đề có chữ mà tiếng không có (chữ đã bị cắt / chữ ma) → va_tu "xoa"; (b) tiếng có chữ mà phụ đề
  thiếu ("cái", "thì", "ấy", "đấy ạ"…) → va_tu "them" với mốc đo bằng RMS; (c) lời sai nghĩa rõ ràng → va_tu xoa+them. Chữ "anh" trong
  "cô chú anh chị" là quy ước kênh — giữ.
Thêm 2 việc nhanh (không có trong file máy): thẻ tiêu đề (overlays.json["{N}"] title: chữ đúng câu mở đầu, tắt khi hết câu) và các khe
Cảnh b-roll CHE ĐOẠN LÀM MẪU (người dùng 30/11/2026): khe nào rơi đúng lúc người nói tự làm / hướng dẫn động tác (lời "như thế này",
"cô bác đặt tay lên…", "cổ tay này", "hít vào, thở ra"…) → đề xuất BỎ khe đó (ghi vào đề xuất của bạn, nêu lời nói làm bằng chứng).
b-roll (slots.json["{N}"], giây bản dựng): in lời trong 8 s mỗi khe, MỞ XEM dải khung {LO}/canh/khung/<số>.jpg (cảnh nằm trên Drive; chưa có dải khung thì
tải: {CHAY} tai_canh.py <số> …) —
lệch nghĩa rõ → đề xuất đổi clip / dời src_a. Khe có "thieu" trong bt/clip{N}.json = đang CHỜ người dùng tạo cảnh mới, "clip" chỉ là cảnh tạm
(khe "clip" rỗng chưa hiện trong slots.json): chỉ kiểm vị trí src_a; đừng đề xuất bỏ khe hay đổi cảnh tạm trừ khi cảnh tạm lệch nghĩa rõ.

GHI ĐỀ XUẤT (phần mềm áp tự động bằng scripts/ap_kiemchung.py; mốc theo v{N}.json HIỆN TẠI; chỉ ghi phương án bạn KHUYÊN):
- kiemtra/mep_c{N}_dexuat.json: {"drop_moi": [[a,b,"lý do"]], "doi_drop": [[a_cũ,b_cũ,a_mới,b_mới,"lý do"]], "bo_drop": [[a,b]],
  "va_tu": [{"muc":"A"|"B","ten":"..","xoa":[..],"them":[..],"doi":[..],"ly_do":".."}]}
- kiemtra/phude_c{N}_dexuat_khe.json (chỉ khi cần): {"doi": [{"stt": i, "src_a"?: .., "can"?: {"ten","tu_khoa","mo_ta"}, "ly_do"}], "bo": [i],
  "them": [{"src_a": .., "can": {"ten","tu_khoa","mo_ta"}, "ly_do"}]} (thêm khe khi có khoảng ≥ 25 s không b-roll mà lời minh họa được).
  Cảnh ghi bằng MÔ TẢ "can" như lúc biên tập — máy tự tìm trong kho; KHÔNG mở danh mục kho KHO.md (người dùng 15/12/2026).
Thử trước trên bản sao: chép config.json, v{N}.json vào kiemtra/xl_c{N}_sim, bt/clip{N}.json vào kiemtra/xl_c{N}_sim/bt/, thêm nhóm,
  {CHAY0} "{LO}/kiemtra/xl_c{N}_sim" va_tu.py {N} --thu      phải không lỗi.
Nếu chạy ghep_bt/ap_kiemchung trên bản sao: đổi "deliver" trong config bản sao sang thư mục trong bản sao (kẻo ghi đè TITLE-HASHTAG.txt thật).
Trả lời cuối: dòng đầu tiên là "OK" hoặc "CẦN SỬA"; mỗi mục đã xử lý một dòng (giây bản dựng, loại, kết luận, đề xuất); điểm cần người
nghe lại; liều lượng / khẳng định y khoa đáng chú ý nếu thấy trong lời.
KẾT THÚC: KHÔNG cần tạo file đánh dấu — phần mềm tự ghi kiemtra/xemlai_c{N}.done khi bạn trả lời xong, rồi dây chuyền tự áp
đề xuất và dựng video (lô chờ cảnh: dựng sau khi người dùng mở khoá).
