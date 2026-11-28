XEM LẠI SAU KIỂM TỰ ĐỘNG — lô {LO}, clip {N} (kênh Thạc sĩ Anh Đức). Python: "{PY}" với DSV_BATCH={LO}.
Thay cho 2 agent kiểm chứng cũ: máy ĐÃ đo + nghe lại toàn bản dựng (scripts/kiem_tu_dong.py) — bạn chỉ xác minh các mục nó đánh dấu.
KHÔNG kill/pkill tiến trình nào ngoài tiến trình chính bạn chạy (dây chuyền nền day_chuyen.py + các bước của nó đang chạy; lo-3010 31/10: cả dây chuyền chết không log ~15:27).
KHÔNG sửa file của lô; chỉ ghi vào {LO}/kiemtra/ (hậu tố _c{N}). Làm gọn, ~10 phút.

CHỜ MÁY KIỂM XONG: nếu chưa có {LO}/kiemtra/dc/tudong_{N}.done thì chờ (until [ -f … ]; do sleep 15; done) rồi mới đọc.
ĐỌC: kiemtra/tudong_c{N}.txt (mỗi dòng: [mức] giây bản dựng | giây gốc | loại | chi tiết | đề xuất máy / nghe v2 / phụ đề quanh đó),
bt/clip{N}.json (drops có lý do, title, slots, va_tu), v{N}.json (từ, giây GỐC). Nghe thêm nếu cần:
  {PYMLX} {S}/nghe_lai.py {LO}/audio/v{N}.wav kiemtra/xl_c{N}_viec.json kiemtra/xl_c{N}_kq.jsonl   (giây GỐC; có khoá GPU, cứ chờ)
  hoặc trên âm bản dựng kiemtra/tudong_c{N}_bandung.wav (giây BẢN DỰNG). KHÔNG tự import mlx_whisper / faster_whisper.
Mức âm: RMS 20 ms của audio/v{N}.wav; "có giọng" > −22 dB, nền −27…−33 dB.

Xử lý từng loại:
- mat_tu / cat_do (lỗi): chữ nằm ngoài keep → hoặc chữ đó thật sự đã bị cắt (dời mép drop: "doi_drop") hoặc mốc chữ sai.
- mep_*_con_tieng: soi ±0,3 s; nếu cắt vào chữ (hay gặp: đuôi mũi "-ng/-n") → doi_drop để mép rơi vào chỗ trũng thật.
- noi_lang: dùng de_xuat_drop của máy nếu hai mép mới ≤ −27 dB (kiểm), nếu không thì bỏ qua.
- giong_trong_khoang_cat: nghe khúc "nghe" (v3+v2); ra chữ thật → muốn giữ thì "them" + doi_drop, muốn bỏ thì drop_moi khai báo.
- lang_trong_keep: lặng thật (≤ −30 dB) ≥ 0,45 s bên trong đoạn giữ — Whisper kéo mốc chữ trùm qua nên build không cắt. Dùng
  de_xuat_drop (drop_moi) + de_xuat_doi_nhom (thành MỘT nhóm va_tu "doi") nếu mép ≤ −27 dB và không cắt chữ nói nhỏ; nhịp mục tiêu
  ≥ 5 từ/giây, không nghỉ > 0,45 s.
- to_ngan / dau_tu_tren_lang: dùng de_xuat_doi của máy (giữ thứ tự chữ, không chữ nào < 0,05 s).
- nghe_khac_phu_de: PHẦN LỚN là Whisper nghe nhầm (thình/tình, mạch/bạch, Thạc sĩ/Thầy xin, câu bịa cuối bài) → bỏ qua. Chỉ sửa khi
  v3 VÀ v2 cùng cho thấy: (a) phụ đề có chữ mà tiếng không có (chữ đã bị cắt / chữ ma) → va_tu "xoa"; (b) tiếng có chữ mà phụ đề
  thiếu ("cái", "thì", "ấy", "đấy ạ"…) → va_tu "them" với mốc đo bằng RMS; (c) lời sai nghĩa rõ ràng → va_tu xoa+them. Chữ "anh" trong
  "cô chú anh chị" là quy ước kênh — giữ.
Thêm 2 việc nhanh (không có trong file máy): thẻ tiêu đề (overlays.json["{N}"] title: chữ đúng câu mở đầu, tắt khi hết câu) và 4–5 khe
b-roll (slots.json["{N}"], giây bản dựng): in lời trong 8 s mỗi khe, xem dải khung {LO}/canh/khung/<số>.jpg (cảnh nằm trên Drive; chưa có dải khung thì
tải: DSV_BATCH={LO} "{PYGF}" {S}/tai_canh.py <số> …) —
lệch nghĩa rõ → đề xuất đổi clip / dời src_a. Khe có "thieu" trong bt/clip{N}.json = đang CHỜ người dùng tạo cảnh mới, "clip" chỉ là cảnh tạm
(khe "clip" rỗng chưa hiện trong slots.json): chỉ kiểm vị trí src_a; đừng đề xuất bỏ khe hay đổi cảnh tạm trừ khi cảnh tạm lệch nghĩa rõ.

GHI ĐỀ XUẤT (người điều phối áp tự động bằng scripts/ap_kiemchung.py; mốc theo v{N}.json HIỆN TẠI; chỉ ghi phương án bạn KHUYÊN):
- kiemtra/mep_c{N}_dexuat.json: {"drop_moi": [[a,b,"lý do"]], "doi_drop": [[a_cũ,b_cũ,a_mới,b_mới,"lý do"]], "bo_drop": [[a,b]],
  "va_tu": [{"muc":"A"|"B","ten":"..","xoa":[..],"them":[..],"doi":[..],"ly_do":".."}]}
- kiemtra/phude_c{N}_dexuat_khe.json (chỉ khi cần): {"doi": [{"stt": i, "src_a"?: .., "clip"?: "057", "ly_do"}], "bo": [i],
  "them": [{"src_a": .., "clip": "002", "ly_do"}]} (thêm khe khi clip < 4 b-roll và có khoảng ≥ 25 s không b-roll hợp nghĩa)
Thử trước trên bản sao (chép config.json, v{N}.json, bt/clip{N}.json vào kiemtra/xl_c{N}_sim, thêm nhóm, `va_tu.py {N} --thu` không lỗi).
Nếu chạy ghep_bt/ap_kiemchung trên bản sao: đổi "deliver" trong config bản sao sang thư mục trong bản sao (kẻo ghi đè TITLE-HASHTAG.txt thật).
Trả lời cuối: OK / CẦN SỬA; mỗi mục đã xử lý một dòng (giây bản dựng, loại, kết luận, đề xuất); điểm cần người nghe lại; liều lượng /
khẳng định y khoa đáng chú ý nếu thấy trong lời.
KẾT THÚC: luôn tạo file rỗng {LO}/kiemtra/xemlai_c{N}.done (kể cả khi không có đề xuất) — dây chuyền thấy file này sẽ tự áp
đề xuất và dựng video (lô chờ cảnh: dựng sau khi người điều phối mở khoá kiemtra/canh_du.done).
