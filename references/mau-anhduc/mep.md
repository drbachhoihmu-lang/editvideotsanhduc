Kiểm chứng MÉP CẮT + LỜI BỊ SÓT + KHÔNG MẤT TỪ — lô {LO}, clip {N} (kênh Thạc sĩ Anh Đức). Python: "{PY}" với DSV_BATCH={LO}.
KHÔNG sửa file của lô; chỉ ghi vào {LO}/kiemtra/ (tên file có hậu tố _c{N}). Không kết thúc lượt trả lời khi tác vụ nền còn chạy.
NGHE LẠI: dùng công cụ chung (GPU), không tự viết script Whisper:
  {PYMLX} {S}/nghe_lai.py {LO}/audio/v{N}.wav kiemtra/mep_c{N}_viec.json kiemtra/mep_c{N}_kq.jsonl
  (viec.json = [{"id","a","b","model":"v3"|"v2","prompt"?}], giây GỐC; kết quả words [[chữ, s, e, xác_suất]] theo giây gốc).
  Có KHOÁ GPU (xếp hàng, cứ chờ); KHÔNG tự import mlx_whisper / faster_whisper (nhiều tiến trình cùng nạp mô hình làm treo máy).
  Nghe được cả ÂM BẢN DỰNG: cắt các keep nối liền thành wav 16 kHz trong kiemtra/ rồi chạy nghe_lai trên file đó.

Dữ liệu: v{N}.json (từ, giây GỐC, đã áp va_tu); v{N}.meta.json "keeps" (đã làm tròn khung 30 fps); drops.json["{N}"]; bt/clip{N}.json;
audio/v{N}.wav (micro 16 kHz mono, đúng kênh). remap(t) = (tổng keep trước + t − a_keep) / SPEED. Mức âm: RMS 20 ms; "có giọng" = khung
> −22 dB (nền phòng −27…−33 dB). Đề xuất sửa từ theo cấu trúc va_tu {"xoa","them","doi","ly_do"}; sửa cắt = drop mới [a, b, "lý do"]
hoặc "đổi drop [a,b] → [a',b']".

1. Mỗi keep [a,b]: mức lớn nhất trong 60 ms phía trong mỗi mép; > −22 dB → soi ±0,3 s, nói rõ cắt vào đuôi/đầu từ nào (đuôi mũi "-ng"
   hay bị cụt), đề xuất mốc trũng. NGHE LẠI mọi mép có từ sát mép ≤ 0,10 s hoặc khung > −26 dB (cửa sổ 1,5 s mỗi bên, nghe cả âm
   gốc và âm bản dựng): mép nào thiếu/cụt chữ → "loi".
2. Mỗi khoảng bị cắt KHÔNG nằm trọn trong drop: chuỗi khung > −22 dB dài ≥ 0,08 s → nghe lại ±1,5 s (v3+v2); ra chữ → "loi" (khai drop
   hoặc "them"); không ra chữ → ghi_chu.
3. Mỗi từ phải nằm trong keep hoặc drop. ĐẾM ÂM TIẾT hai phía mỗi mép (RMS/đỉnh nguyên âm) và nghe riêng phần giữ: chữ phụ đề đang hiện
   mà tiếng đã bị cắt, hoặc cả cụm lệch một âm tiết → "loi" + va_tu. Liệt kê nguyên văn chữ trong từng drop (nghe lại âm gốc) và xác
   nhận đúng là nói lại / ngoài lề / im.
4. Chỗ nối: lặng > 0,8 s hoặc tiếng hít to → canh_bao + drop thu lặng (còn ~0,6 s, mép ≤ −27 dB). Câu lặp ngắn còn sót trong keep → "loi".
5. Chữ có tiếng mà v{N}.json thiếu (nghe v3+v2 ≥ 2 lượt và có âm tiết RMS) → canh_bao + va_tu "them".
GHI ĐỀ XUẤT DẠNG MÁY ĐỌC (người điều phối áp tự động bằng scripts/ap_kiemchung.py) vào kiemtra/mep_c{N}_dexuat.json:
{"drop_moi": [[a, b, "lý do"]], "doi_drop": [[a_cũ, b_cũ, a_mới, b_mới, "lý do"]], "bo_drop": [[a, b]],
 "va_tu": [{"muc": "A"|"B"|"C", "ten": "F1", "xoa": [..], "them": [..], "doi": [..], "ly_do": ".."}]}
(A = lỗi phải sửa, B = nên, C = tuỳ chọn; mốc theo v{N}.json HIỆN TẠI; chỉ ghi phương án bạn KHUYÊN, không ghi phương án thay thế;
đã thử trên bản sao: chép config.json, v{N}.json, bt/clip{N}.json vào kiemtra/mep_c{N}_sim, thêm nhóm rồi `va_tu.py {N} --thu` không lỗi).
Trả lời cuối: OK/KHÔNG OK; findings [mức loi|canh_bao|ghi_chu, giây gốc / giây bản dựng, chi tiết, đề xuất]; số liệu (tổng từ, giữ, trong
drop, mất, cắt dở, mép còn tiếng, lời bị sót, chỗ nối lặng); tóm tắt 3–5 câu.
