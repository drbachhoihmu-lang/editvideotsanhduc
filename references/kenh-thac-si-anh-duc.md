# Hồ sơ kênh: Thạc sĩ Anh Đức

Học từ reel mẫu người dùng gửi 03/10/2026: "4 loại thịt nằm trong danh sách đen của dạ dày" (142 s,
720x1280). File mẫu, tấm khung hình, lời thoại, số đo: `~/AI/ds-video-vertical/hoc-mau/thac-si-anh-duc/`.
Hồ sơ này thắng mọi mặc định của skill. **Từ 03/10/2026 máy này làm cho kênh Anh Đức** — tạo lô bằng:

```bash
python scripts/newbatch.py <thu_muc_lo> --src <mov> --deliver <giao> --sfx <kho_sfx> \
  --remotion ~/AI/ds-video-vertical/the-chu-remotion --kieu anhduc [--music <bai_nhac>]
```
`--kieu anhduc` ghi vào config.json: phụ đề Montserrat, b-roll nền mờ, cắt cứng, zoom "punch", 3 khung bìa đầu
video = thumbnail do `thumb_cuaso.py` tạo. Mọi thông số dưới đây đã đo trên bản mẫu (toạ độ quy về khung 1080x1920).

## 1. Nhân vật và giọng
- Bác sĩ trẻ, blouse trắng + polo xanh rêu đậm, ngồi sau bàn, phòng làm việc tông nâu ấm, kệ sách mờ phía sau,
  khung trung cận (đầu ở 1/3 trên). Quay phòng thật, không phông xanh → SKILL.md bước 3b (`references/realroom.md`).
- Xưng "Đức" / "Thạc sĩ Đức", gọi "cô chú", "cô chú anh chị". Câu chốt kênh: "theo dõi kênh của Thạc sĩ Đức để cùng
  Thạc sĩ Đức bảo vệ sức khỏe, chuẩn y khoa mỗi ngày"; kết bằng lời chúc "… sống trọn niềm vui".
- Chủ đề: dinh dưỡng – tiêu hoá cho người trung niên, dạng "danh sách N thứ"; và series tâm lý **"Chữa lành nỗi
  đau"** (lô MVI_3485: "Dọn dẹp tinh thần", áo polo navy, mic cài áo, phòng kệ sách tường be — không blouse).
- Clip máy Canon (MVI_xxxx.MP4): 1920x1080 + cờ xoay 90° = đã dọc sẵn, 25 hình/giây → prep đổi 30. **Mic cài áo chỉ
  vào kênh PHẢI** (trái là mic máy, −36 LUFS tiếng vọng) — `kenh_mic.py` / `final.py` tự xử lý, đừng `-ac 1`.
- Màu phòng tường be (lô MVI_3485): LUT makelut WB [1.05, 1.0, 0.92], GAMMA 0.86, CONTRAST 0.16, SAT 1.10,
  SKIN_SAT 1.0 + `vignette=angle=PI/6` → ấm, sáng da gần video mẫu mà không ngả vàng (lo/lut_a.cube).
- **Chưa biết — hỏi người dùng trước lô đầu:** chức danh / nơi công tác (nếu cần băng tên), điều cấm nói (bài mẫu
  có nói "dẫn đến ung thư", "WHO xếp vào nhóm gây ung thư" — có in chữ đó lên màn hình không?), bài nhạc nền,
  kho sound effect, kho sticker hoạt hình.

## 2. Cấu trúc bài (theo giây của reel mẫu)
| Giây | Đoạn | Hình |
|---|---|---|
| 0–2,5 | Đọc đúng câu tiêu đề | thẻ tiêu đề cửa sổ, KHÔNG phụ đề |
| 2,5–4 | Hook 2: "cô chú có mê đến mấy cũng phải kiêng ngay" | phụ đề bắt đầu |
| 4–8 | Đồng cảm: món quen trong mâm cơm | b-roll món ăn |
| 8–29 | "Dưới góc nhìn của Đức…" nêu vấn đề, khuếch đại (dù tập thể dục, ngủ sớm vẫn…) | b-roll dày: 6 cảnh / 20 s, sticker dạ dày |
| 30–83 | 4 ý "Đầu tiên / Thứ 2 / Thứ 3 / Cuối cùng", mỗi ý ~13 s: tên ý + b-roll 2–3 s, rồi giải thích cơ chế | nói trước ống kính |
| 83–125 | Giải pháp "quy tắc vàng" | gần như chỉ nói, 1 b-roll |
| 125–142 | CTA: thả tim + chia sẻ → theo dõi kênh → lời chúc | nhãn like, nút FOLLOW |

## 3. Thẻ tiêu đề (overlay `"title"`)
```json
{"type": "title", "t": 0, "dur": 2.53, "text": "4 loại thịt nằm trong danh sách đen của dạ dày"}
```
- Remotion `TitleWindow`: cửa sổ viền navy #1C3A76 7 px bo góc 44, nền kem #FDFAE6, tấm vàng #FCF298 dưới thanh
  3 chấm #92C1E4 / #EB9EC4 / #FEF599; chữ Montserrat ExtraBold #0A0A0A cỡ 83, in hoa, 3 dòng cân
  (`vnwrap.balance`), giãn dòng 1,27; nằm ngang ngực y 1227–1718, x 22–1055.
- Nhịp: 3 khung đầu = ảnh thumbnail (mục 3b), 3–4 khung thẻ trống, từng chữ cái bay rải rác rồi ráp xong ở ~0,6 s,
  đứng yên, **tắt cứng** đúng lúc hết câu tiêu đề (mẫu: 2,53 s). Phụ đề tự tắt
  trong lúc có thẻ (`final.py` MUTE_SUB). Muốn tự ngắt dòng: thêm `"lines": [...]`.
- Viết tiêu đề = câu bác sĩ nói mở đầu, 6–11 từ, có con số. Khuôn của mẫu: "[SỐ] [NHÓM MÓN / THÓI QUEN] NẰM TRONG
  DANH SÁCH ĐEN CỦA [CƠ QUAN]".

## 3b. Thumbnail (học từ ảnh thumbnail người dùng gửi 03/10/2026)
- Thiết kế: **chỉ một khung hình bác sĩ + thẻ tiêu đề cửa sổ đã ráp đủ**, đúng vị trí như trong video (ngang ngực).
  Không thêm chữ, mũi tên, khung, zoom mặt; màu giữ nguyên như video. Ảnh này cũng là 3 khung bìa đầu video.
- Khung được chọn: lúc **vừa đọc xong câu tiêu đề** (mẫu: giây 2,3) — cười tươi hé răng, mắt mở nhìn thẳng ống
  kính, đầu thẳng, tay đan yên trên bàn (không mờ chuyển động), mặt nét.
- Lệnh (chạy sau `build.py` + có overlays.json, TRƯỚC `final.py`):
  `python scripts/thumb_cuaso.py [N]` → `<giao>/thumb/clipN.jpg`. Tự chấm điểm từng khung (cười, mắt mở, nhìn
  thẳng, nét, tay đứng yên, gần lúc hết câu tiêu đề — hiệu chỉnh trên reel mẫu: top 3 = 2,17–2,30 s, người edit
  chọn 2,30 s). 5 ứng viên tốt nhất ở `thumbtmp/chon_N.jpg`. Không có khung cười quanh câu tiêu đề → tự tìm tới
  +10 s và in CANH BAO. Muốn chọn tay: `thumbs.json` `{"N": [giây_trên_prep, ""]}`.
- KHÔNG dùng `make_thumbs.py` / `thumbs.py` (khung xanh gradient của Bác sĩ Hội) cho kênh này.

## 3c. Màu (khớp theo video mẫu — `beauty.py --khop`)
Đo bằng `do_mau.py` (trung vị Lab, 20 khung nói của reel mẫu → `hoc-mau/thac-si-anh-duc/mau_mau.json`):
nền L 18 a 7 b 8,5 (nâu ấm, rất tối); da mặt L 60,6 a 18 b 21 (sáng, hồng hào); môi L 46,7 a 30 b 17 (hồng đậm);
góc tối rất nhẹ (0,96). Răng trong mẫu đo lẫn lợi/môi → không khớp, chỉ làm trắng (a≈2, b≈4).
Quy trình phòng thật: prep = LUT nhẹ (makelut) + unsharp 0,30, KHÔNG vignette → rồi
`python scripts/beauty.py prep/clipN.mp4 prep_dep/clipN.mp4 --khop <mau_mau.json> [--manh 0.85]`:
đo 12 khung của clip, chỉnh riêng từng vùng trong Lab (nền tối dần như ánh đèn rọi chủ thể, mép mặt nạ mềm 18 px,
mượt theo thời gian), làm mịn da 40 % (bilateral, chỉ vùng da mặt, chừa môi/mắt). Giới hạn mỗi vùng trong
`GIOI_HAN` để không lố. Luôn xem trước full khung + cận mặt 1:1 trước khi chạy cả video (~3 khung/giây).

## 4. Phụ đề
Montserrat Black, libass cỡ 115 (cụm 3 từ ≈ 50–73 % bề ngang), trắng, viền đen 5 + bóng 2, **chữ đang đọc vàng
chanh #EDFE06**, tâm y ≈ 1490 (78 % khung), tối đa 3 từ / 16 ký tự mỗi cụm, in hoa, một dòng. Chạy cả trên
b-roll. Bản mẫu không có màu thứ ba → KHÔNG chạy `sub_emph.py`. (Đo 14 cụm: sai số bề ngang so với Montserrat 1,7 px.)

## 5. Nhịp dựng
- **Cắt nhảy cứng** (2 khung), trung bình 5–8 s một cú; lời nói liền, gần như không còn khoảng lặng.
- Cỡ cảnh gần như cố định (±2 %). 3–4 lần **phóng đột ngột 5–9 %** ngay tại một cú cắt, giữ 6–12 s rồi về ở cú cắt
  sau — `final.py` zoom "punch" tự chọn theo mốc cắt, tránh b-roll.
- **B-roll** 2–3 s mỗi cảnh, đặt đúng danh từ (từng món thịt, "tập thể dục", "ngủ sớm", "truyền dịch"…). Mẫu có
  ~16 cảnh / 142 s: dày ở 30 s đầu và ở tên từng ý, thưa ở phần giải pháp.
  - Clip ngang 16:9: giữ nguyên khung ở giữa, nền là chính clip đó phóng to làm mờ, đẩy zoom chậm
    (`mapbroll.py` "blurfill"). Clip dọc: phủ kín.
  - Vào bằng zoom-blur 3 khung, ra cắt cứng (`final.py` "zoomblur"). Tắt tiếng b-roll.
- Sticker hoạt hình minh hoạ (dạ dày buồn + vòng đỏ nhấp nháy ở câu "hệ tiêu hoá dễ đổ bệnh") — chưa có kho sticker.

## 5b. Nhịp — số đo và cách đạt (03/10/2026, lô MVI_3485)
Video mẫu đo bằng Whisper: **5,9 từ/giây, không còn khoảng nghỉ nào > 0,3 s** (p50 0,06 s, p90 0,10 s). Bản dựng đầu
của lô này ở tốc độ 1,1 với tham số cắt cũ: 4,5 từ/giây, 18 khoảng nghỉ > 0,3 s (tổng 11,7 s) — người dùng chê "chậm,
còn khoảng nghỉ". Nguyên nhân trong code: mỗi cú cắt chừa 0,34 s (PAD 0,12 + 0,22); bước dò năng lượng nới mép ra tới
0,9 s theo ngưỡng "soft" nên tiếng thở (−24…−29 dB với mic thu to) được giữ nguyên; `build.py` ghi cứng SPEED 1,10.
Cách đạt (đã vào `--kieu anhduc`): speed 1,20; cut max_gap 0,30, pad 0,08/0,10; mép chỉ nới RA NGOÀI theo ngưỡng
đỉnh − 18 dB, mép còn to (> đỉnh − 20 dB) thì lùi thêm 60 ms; không bao giờ cắt vào trong mốc Whisper (phụ âm mềm
"V", "H" chỉ −30 dB, thấp hơn tiếng thở). Kết quả: 5,2 từ/giây (nhanh hơn mẫu ~6 % theo cách đo của agent kiểm chứng),
khoảng nghỉ dài nhất 0,32 s, 718/718 từ còn nguyên, 21 đoạn. Đổi speed → build.py đọc config nên phụ đề tự khớp.
Khi đổi mốc cắt sau khi đã viết overlays/slots: quy đổi giây-ra-cũ → giây gốc → giây-ra-mới (cả hai bản keeps),
đừng sửa tay. Mốc drop phải đặt ĐÚNG ranh giới từ (đuôi "rằng" + 0,1 s), không đặt sát.
Kiểm chứng trước khi dựng (workflow 5 agent, ~8 phút): mép cắt theo năng lượng, mất từ, Whisper nghe lại từng mép,
phụ đề/thẻ/khe theo trục mới, nhịp so với mẫu — bắt được thẻ tiêu đề đè 0,07 s lên từ sau và mốc drop sát đuôi từ.

**NHỊP HIỆN HÀNH (người dùng chốt 17/12/2026, nghe thử MVI_3487):** mức "Vừa" — giọng thật 1,0, chỉ cắt khoảng lặng > 0,8 s, mỗi chỗ nối
còn ~0,6 s (config "cut": max_gap 0,80, noi 0,60; build.noi_nghi) → ~4,66 từ/giây, gần giọng gốc 4,46. Thay cho mức 0,45 s dưới đây: mức đó
làm 32 video ra 5,07 từ/giây, người dùng chê nhanh quá.

**Phương án nhịp cũ (03/10/2026, sau khi xem A/B):** B — giọng thật 1,0, cắt khoảng lặng > 0,45 s,
pad 0,10/0,16 → 4,3 từ/giây, 2:46 cho 719 từ. Lý do: người 40–70 mất ngủ/lo âu nghe lời tăng tốc kém (phụ âm bị
nén); giảm 11 % tốc độ nói làm người nghe thấy thấu cảm hơn (Wharton). Bản 1,2 (5,2 từ/giây) bị chê "hơi nhanh".
Giữ nguyên: không khoảng lặng chết, cắt sát theo mốc Whisper; chỉ khác là KHÔNG tăng tốc và giữ nhịp thở cuối câu.
**Nhạc nền:** "Sân Nhà Chiều Mẹ" — người dùng tự tạo trên Suno (không lo bản quyền), đưa 03/10/2026, 60 s, −14 LUFS;
hợp series mất ngủ / lo âu của Anh Đức (bên Bác sĩ Hội gỡ chỉ vì không hợp phong cách kênh đó). Bài gốc mở đầu ~2 s im → lặp bằng
acrossfade bị lõm 11 dB ở mỗi mối nối (59 s, 117 s) và 2 s đầu video không có nhạc → dùng bản `(cat 2s dau).mp3`
(58 s, vào nhạc ngay). `music_bed.py` với config `music_rel −1.0`, `music_duck_ratio 3` → đo bằng cách tách nhạc
(bản trộn − g·bản chỉ giọng): nhạc thấp hơn giọng 15,4 dB lúc nói, 12,7 dB lúc nghỉ (nổi lên 2,6 dB), có nhạc từ
giây 0 dưới thẻ tiêu đề. Lưu tại `~/AI/ds-video-vertical/nhac/`. (Hồ sơ Bác sĩ Hội ghi bài này
"đã gỡ khỏi mọi video" — đó là kênh khác; với Anh Đức người dùng chủ động yêu cầu.)
**Lọc ồn:** mic lav Canon nền −32 dB lúc nghỉ → trừ phổ với MẪU ỒN THẬT (đoạn không nói ≥ 3 s, tìm bằng cửa sổ
yên nhất), ALPHA 1,3, FLOOR −14 trên KÊNH MICRO (không downmix): nền −32 → −45 dB, giọng −0,6 dB, Whisper giữ
đủ chữ. Ghép lại vào prep (`prep_dn/`) rồi mới final.py.
**Tiếng cười / đoạn pha:** `python scripts/soat_cuoi.py N` sau build và trên bản cuối — Whisper không ghi tiếng
cười, gộp vào từ bên cạnh (từ dài > 0,8 s). Lô MVI_3485 lọt 2 s cười ở câu quay lại → thay bằng vế sạch của lần
quay 1 ("Và có người thì lớn lên ở trong một gia đình") nối vào lần 2.

**Lô 9 clip 04/10/2026 — bài học dây chuyền (`ghep_bt.py` + `dung.py` + workflow biên tập/kiểm chứng từng clip):**
- `aselect` cắt tiếng theo KHUNG AAC 1024 mẫu (21 ms) → mỗi mép lệch ±10 ms, 19 mép cộng dồn thành tiếng trôi +45 ms cuối clip.
  Sửa: `asetnsamples=n=64` trước `aselect` trong final.py → trôi 0 ms (đo envsync clip 3: +18/+45 → 0/−5).
- Agent biên tập hay đặt mốc bỏ sát mốc Whisper → cụt đuôi từ ("thôi", "ấy"); `ghep_bt.py` tự nới mốc theo từ kề (+/−60 ms).
  Nhưng Whisper đặt mốc từ sai thì nới cũng sai (clip 3: "chuyện" 146,24–147,36 thật ra ở 146,78–147,16 → bị coi là lắp và cắt mất).
  Kiểm chứng bằng Whisper large-v2 trên đoạn 3–4 s là cách bắt được.
- Whisper large-v3 BỎ TRỐNG cả đoạn lời (clip 3: 150,8–168 s) và bịa "Hãy subscribe…" đè lên 168–184 s; khúc 6 s vẫn bịa, phải
  chia 1,5–2 s. Khi vá bản ghi bằng chunk, giữ nguyên các từ ngoài vùng vá (lần đầu tôi lọc theo `end <= 150.7` làm mất 2 câu).
- Từ bắt đầu ngay sau mép cuối keep (s = b + 0,02) vẫn lọt vào phụ đề → `group_cues` giờ đòi s ≤ b − 0,05.
- Hai `dung.py` chạy song song cùng ghi `ovbox/*.png` qua `ovcheck.py` → ảnh hỏng; `ovcheck.py N` chỉ kiểm thẻ của clip N.
- Mảnh keep < 0,3 s không chứa từ (do drop cắt để lại) → bỏ trong build.py (tránh 3 jump cut trong 0,3 s).

**Bài học lô test-0310 (9 clip, 04/10/2026):**
- Whisper large-v3 hỏng ĐUÔI một cách có hệ thống: 4/4 clip dài (3, 6, 7, 8) bỏ trống 6–8 s lời thật ở ~190 s rồi bịa "Hãy
  subscribe cho kênh Ghiền Mì Gõ…" đè lên 20–25 s cuối (từ "kênh"/"dẫn" dài 7–10 s). Agent biên tập PHẢI nghe lại 40 s cuối
  theo khúc 5–7 s (vad tắt, lọc 120/6000 Hz, large-v2 nếu v3 bịa) và trả danh sách từ + mốc; người điều phối vá `vN.json`
  bằng regex `(\S+) (\d+,\d+)–(\d+,\d+)` — bỏ ghi chú trong ngoặc TRƯỚC khi parse (lần đầu "(im 200,6–204,95)" thành một
  "từ" 4,3 s), kẹp lại các từ chồng mốc sau khi dời, và chỉ xoá từ trong vùng vá.
- Mốc bỏ của agent đặt tại cuối từ Whisper thường rơi vào ĐẦU từ của lần nói lại (đang lên −17 dB) hoặc giữ lại tiếng bật môi
  −9 dB; đo RMS 20 ms quanh mép và cắt đúng chỗ trũng (clip 5: 129,10→129,17 "là|mỗi" — nghe thành "và mỗi lần"; clip 7:
  106,63→106,47 tiếng bật, 108,47→108,41). Agent kiểm chứng "mép-từ" báo "mép còn tiếng −11…−19 dB" là tín hiệu để đo.
- Nghe lại mép bằng Whisper large-v3 CPU mất ~80 s/mép → agent kiểm chứng bị cắt ở ~9/18 mép; chạy script của nó
  (`kiemtra/nghe_mep_cN.py`) nền tới hết rồi đọc log. Mép "bịa" ở cả cửa sổ 2 s lẫn 3 s = mép cắt trong im lặng, không phải lỗi.
- Nhận giọng nền: 4 clip/1 lệnh vượt giới hạn 2 giờ của tác vụ nền → ≤ 3 clip mỗi lệnh (hoặc 1 clip/lệnh khi máy đang dựng).
- `soat_cuoi.py` điểm 0,6–0,75 trong lô này đều là cười mỉm khi đang nói (câu chúc cuối, "hàng xóm sẽ…") → chỉ nghe lại điểm
  > 0,75 hoặc điểm rơi vào khoảng không có từ.
- Chữ rất ngắn/bị nuốt trong bản gốc ("theo" 60 ms, "trí" −25 dB) Whisper không nghe ra ở mép dù cắt đúng — không có take khác thì
  chấp nhận, ghi vào báo cáo.
- Whisper BỎ SÓT cụm ngắn giữa hai câu ("Đấy,", "Đúng không ạ?") → `build.py` coi là im và CẮT MẤT lời thật mà kiểm tra "không mất từ"
  vẫn báo sạch (clip 9: 3 chỗ). Phải quét khoảng hở ≥ 0,25 s giữa hai từ tìm chuỗi > −22 dB ≥ 0,08 s rồi nghe lại trong ngữ cảnh.
- Ngưỡng "có giọng" phải TUYỆT ĐỐI −22 dB (2 khung 20 ms liền): nền phòng lô này −27…−33 dB nên p95−18 (≈ −30 dB) bắt cả nền —
  tôi từng "giữ" 3 mốc đầu câu sai vì ngưỡng này. Whisper ghi đầu câu sớm 0,2–0,5 s sau lặng → chỗ nối còn 0,5–0,7 s lặng.
- Dời s của một từ mà không dời từ kề → ĐẢO CHỮ trên phụ đề ("CHIA HAY SẺ", "ĐƯỢC CÓ"). Mọi sửa từ đi qua `scripts/va_tu.py`
  (bt/clipN.json "va_tu": xoa/them/doi, từ chối nếu thứ tự chữ đổi, báo từ < 0,03 s = từ ma), không sửa tay vN.json.
- Hai kênh tiếng NGƯỢC PHA (micro cài + micro máy, tương quan −0,58, lệch < 10 LU) → `kenh_mic.py` cũ trộn, triệt tiêu giọng; nay
  chỉ trộn khi tương quan > −0,3.

**Bài học lô lo-0410 (15 clip, 04/10/2026):**
- `fix.py` chạy SAU va_tu trong ghep_bt và từng chia lại mốc cụm sửa theo số ký tự → đè mốc đã đo (chữ "CHO" tô 0,04 s), và khóa tự khớp
  lại chính nó ("Thạc sĩ Đức", "gaba", "sức khỏe, khoa học") bị chia lại mỗi lần ghép. Nay: cụm sửa CÙNG số từ chỉ đổi chữ, giữ mốc;
  chỉ chia theo ký tự khi số từ khác (vd "cô chuyên trị" → "cô chú anh chị") — và sau đó kiểm phụ đề bù bằng va_tu.
- `va_tu.py`: kiểm thứ tự theo DANH TÍNH từ (giữ tham chiếu từ gốc, không để id() bị tái dùng); nhóm đã áp đánh "da_ap" → thêm nhóm
  mới của kiểm chứng rồi chạy lại chỉ áp nhóm mới.
- `final.py` làm tròn mép về khung 30 fps (vd 4,18 → 4,1667): mép đặt sát âm tiết có thể lọt 10–20 ms tiếng → kiểm mép SAU làm tròn.
- Phụ đề / thẻ / khe tính theo keeps CHƯA làm tròn, còn final.py cắt hình + tiếng theo keeps ĐÃ làm tròn → phụ đề trễ dần so với tiếng,
  cộng dồn tới 80–90 ms cuối clip (lô test-0310 cũng bị; envsync KHÔNG bắt được vì nó so tiếng với kế hoạch đã làm tròn). Nay build.py
  làm tròn keeps ngay khi ghi meta → mọi thứ dùng một bộ mốc.
- Kiểm chứng phụ đề lô này bắt đều: nhãn like đặt ở đầu câu thay vì ở chữ "chia sẻ" (sớm 0,6 s); chữ tô < 0,05 s; chữ tô sớm 0,2–0,3 s
  trên lặng giữa câu (bài học c chỉ xử lý lặng ≥ 0,4 s). Agent biên tập nên đặt CTA src = đầu chữ "chia/thả/theo", và dời mọi đầu từ
  trên lặng ≥ 0,18 s.
- Lô lớn: ≤ 6 tiến trình Whisper cùng lúc (mỗi agent nạp model riêng; 10–11 cùng lúc làm mỗi khúc 3 s mất 30–40 s). Máy khởi động lại
  giữa chừng (10:35) giết mọi tiến trình và XÓA thư mục scratchpad → để mẫu hướng dẫn/kế hoạch trong thư mục lô (`kiemtra/_mau/`),
  khôi phục agent bằng SendMessage (giữ ngữ cảnh).
- Nội dung lô này lẫn chủ đề (ăn tối/giảm cân, thức uống, mất ngủ, lo âu) → hướng dẫn biên tập không được mặc định series tâm lý.
- Kho b-roll thiếu: vận động/đi bộ/đạp xe/bơi/thiền, sữa ấm/trà hoa cúc/hạt sen, đồng hồ đêm, trà/cà phê.
- `locon.py` (khử ồn) từng lấy kênh micro từ config, MẶC ĐỊNH FR → clip micro ở FL (lô này clip 7–15) sẽ khử ồn trên kênh câm. Nay dùng
  `kenh_mic.mic_channel` từng clip. Và cửa sổ mẫu ồn được chọn theo "max thấp nhất" có thể chứa lời Whisper bỏ sót (clip 3: đỉnh −10,6 dB)
  → mẫu ồn lẫn giọng, khử ồn chỉ được 1 dB và trừ cả giọng. Nay loại cửa sổ có khung > −25 dB, thử 2,5 → 1,5 → 1,0 s rồi mới dự phòng.
  Dấu hiệu: dòng "nen: A -> B dB" của dung.py giảm < 6 dB.
- Kho b-roll ít → trong một clip có 3 cảnh lau khung ảnh / 2 cảnh giấy khen; cần thêm b-roll hoặc giới hạn mỗi mô-típ ≤ 2 lần/clip.
- Kiểm chứng mép bắt được lỗi mà biên tập + kiểm phụ đề bỏ qua, gần như clip nào cũng có: chữ thật nằm trong drop nhưng phụ đề vẫn
  hiện (va_tu dò âm tiết RMS gán lệch MỘT âm tiết quanh chỗ cắt: "kỹ", "là", "cái"); chữ có tiếng mà Whisper sót ("ấy", "bị", "đấy ạ",
  "hễ"); lời sai ("đập thất thường" thật là "đập chậm bất thường"); mép cụt đuôi mũi "-ng" (trũng chỉ −28 dB khi nói liền); câu lặp dở
  ("Và chỉ khi… chỉ khi đó"). → luôn chạy CẢ hai kiểm chứng; đề xuất của hai bên có thể đụng cùng từ (va_tu báo "không tìm thấy") —
  gộp tay, ưu tiên mốc của kiểm phụ đề, nội dung/drop của kiểm mép.
- Thêm drop mới ngay sát mép khe b-roll → khe lộ 1–3 khung mặt trước/sau cú cắt: sau khi thêm drop, dời src_a/src_b khe vào TRONG drop.
- `avsync.py` từng dùng chung `synctmp/fa.wav` → 2 `dung.py` chạy song song làm hỏng đo của nhau (LOI remeasure_dense). Nay thư mục tạm
  theo pid; chạy 2 luồng dung.py song song an toàn (~8 phút/clip/luồng).
- Phiên Claude bị ngắt giữa chừng (16:10) → agent nền "stopped"; SendMessage cho từng agent để chạy tiếp từ file kết quả đã có.
- Lô lo-0510 (35 clip): 12 agent cùng chạy nghe_lai.py → 12 tiến trình mlx nạp large-v3/v2 (~3 GB mỗi model) → hết 24 GB bộ nhớ
  chung, macOS JetsamEvent 20:03 rồi TREO MÁY ~3 giờ (không file nào được ghi). Nay nghe_lai.py + transcribe_mlx.py giữ khoá
  `~/AI/ds-video-vertical/.gpu_whisper.lock` (một tiến trình GPU một lúc; việc ngắn nên xếp hàng nhanh); hướng dẫn cấm agent tự import Whisper.
- SFX: xem mục 7 — người dùng chê "pling" mỗi b-roll là nhiều; cả lô (và lô test-0310) render lại với `sfx_broll_gap` 20 s.

**Đo kiểm khi cắt sát (bài học 03/10/2026):**
- `remeasure_dense.py` với kiểu này thường ra **bù ≈ −40 ms** (hình sớm ~1 khung) → ghi `avdelay.json`, dựng lại,
  đo lại: lô MVI_3485 từ −41 → +12 ms. Tiếng còn trôi sớm dần ~25 ms/140 s do `atempo` (bản 138,43 s thay vì
  138,50) — đầu video hình chậm ~30, cuối hình sớm ~45 ms, chấp nhận được; chưa sửa gốc.
- `subcheck.py` (Whisper) báo phụ đề +47 ms SAI: cắt sát khiến Whisper đặt mốc đầu từ sớm. Kiểm bằng
  `python scripts/envsync.py N` (đường bao năng lượng, ±2 ms): −4 ms (đầu +5, cuối −19) → phụ đề đạt.
- `python scripts/clickcheck.py N`: 0/20 mép có tiếng cạch dù cắt sát (aselect cắt thẳng mẫu).

## 5b'. B-roll trọn 8 s (người dùng 05/10/2026 — thay kiểu 15–16 khe 2–3 s)
"Muốn mỗi cảnh b-roll để nguyên độ dài khoảng 8 giây cho trọn vẹn cảm xúc người xem… 1 video chỉ cần 4–5 b-roll là đủ."
`newbatch.py --kieu anhduc` ghi `broll_len: 8`, `broll_full: true`: bt chỉ cần `src_a` + `clip`; ghep_bt tự cho khe dài đúng 8 s
trên bản dựng, cắt trước thẻ CTA / cuối video, và khớp mép khe với cú cắt nhảy trong 0,15 s (hết lỗi lộ 1–3 khung mặt). Clip chạy
từ giây 0 (trim [0, 8]). Bản thử: lô demo-broll8 clip 14 (5 cảnh, render 4,3 phút thay vì ~8).

## 5b''. Dây chuyền nhanh (30/10/2026 — người dùng: "edit 1 video mà lâu thế, tối ưu lại")
Máy làm phần đo/nghe, agent chỉ quyết định. Mỗi clip:
1. `soan_san.py N` (~40 s): dời sẵn mốc đầu từ trên lặng (va_tu trong bt/tmpN/tudong_va_tu.json), dò + NGHE LẠI (v3+v2) mọi chỗ nghi,
   gợi ý câu nói lại / nói với người quay → kiemtra/soan_cN.txt.
2. Agent biên tập (bt/huongdan_clipN.md) đọc soan_cN.txt, quyết drops/fixes/vá lời/tiêu đề/b-roll/nhạc → bt/clipN.json.
3. `ap_kiemchung.py N` (va_tu + ghep_bt + kiểm mất từ) → `kiem_tu_dong.py N` (~1 phút: đo mép/lặng/chữ mất + nghe lại TOÀN bản dựng,
   so từng chữ với phụ đề) → kiemtra/tudong_cN.txt.
4. MỘT agent xem lại (kiemtra/huongdan_xemlai_cN.md, model nhẹ) chỉ xác minh các mục bị đánh dấu → đề xuất máy đọc.
5. `ap_kiemchung.py N` → `dung.py N` (~5 phút).
Thay cho 2 agent kiểm tay (mep, phude) — mẫu cũ vẫn giữ ở references/mau-anhduc/{mep,phude}.md. Thử kiem_tu_dong trên lo-0410 clip 14 (đã
kiểm tay): 65 s; so mốc bằng Whisper trên bản cắt sát cho toàn nhiễu (lệch 0,15–0,4 s có hệ thống) → chỉ so CHỮ, mốc đo bằng RMS.

**Viền đen trên da (người dùng 30/10/2026, lô lo-0510 clip 1):** `beauty.py --khop` từng làm tối nền theo reel mẫu (nền nâu
tối) — với tường hồng sáng hệ số Lx chạm giới hạn 0,55 (tối 45 %), mặt nạ nền lại NỚI 5 px vào người rồi làm mềm → mép má/tai/cổ tối
dL −34 (giữa mặt −6). Giới hạn 15 % + thu mặt nạ thì sinh quầng sáng quanh đầu/vai. Nay GIỮ NỀN THẬT (nen Lx/da/db = 0), khớp màu chỉ
còn da/môi/răng; mặt nạ nền thu vào (BG_GROW −4). prep_dep làm trước 30/10 phải làm lại (xoá cả prep_dn/clipN.mp4 để locon chạy lại).

**Treo máy lần 2 (31/10/2026 09:28, chạy song song lo-0510 + lo-3010):** vừa cho 2 chỗ GPU (2 tiến trình mlx cùng lúc) và vừa
SIGSTOP/SIGCONT các ffmpeg h264_videotoolbox của lô sau để nhường CPU → 4 phút sau khi CONT máy đứng hẳn tới khi khởi động lại (không
log nào được ghi). Nay: GPU MỘT chỗ (transcribe_mlx giữ khoá TỪNG CLIP rồi nhả, không giữ cả lô); KHÔNG tạm dừng tiến trình đang dùng
GPU / videotoolbox — muốn nhường máy thì để dây chuyền lô sau chạy `--lamdep 1` hoặc chờ. `ap_kiemchung.py` ghi `kc_da_ap` (băm các file
đề xuất) vào bt → dựng bị ngắt rồi chạy lại không áp đề xuất lần 2. day_chuyen chờ prep_mau/vN.json từng clip → lô mới chạy cuốn chiếu.

## 5c. Kho b-roll của kênh — video trên Drive, máy chỉ giữ chữ (người dùng 22/11/2026)
"Ở máy chỉ lưu từ khoá, tên và mô tả để chọn cảnh; video lưu trên Drive, khi nào cần cái nào mới tải cái đó về."
- Máy: `~/AI/ds-video-vertical/broll-anhduc/` chỉ còn `chi_muc.json` (bảng chữ: số, mã TK/MH, tên, từ khoá, mô tả, id Drive — `scripts/kho_tk.py`),
  `KHO.md` (danh mục đọc bằng mắt) và `vector_kho.npz` (bộ nhớ đệm của bộ dò). KHÔNG chép video kho về đây nữa.
- Nguồn: tab "Kho Thần Kinh" (mọi dòng TK), tab "Kho minh họa" (32 cảnh mã MH), thư mục Drive "VIDEO BROLL THS ANH ĐỨC"
  (1fTzI9gYDmFP2LXMCPWUZTy96IpC8J92y, 74 cảnh kho cũ 001–087). Cảnh mới có link trên tab Kho Thần Kinh tự được cấp số khi đồng bộ.
- Tải khi cần: `DSV_BATCH=<lô> PYGF scripts/tai_canh.py <số|TK> …` (xem trước khi chọn) hoặc `--clip N` (dung.py tự gọi trước khi ghép cảnh)
  → `<lô>/canh/<file>` 720x1280, 30 fps, 8 s + dải 5 khung `<lô>/canh/khung/<số>.jpg`. Thư mục này đi cùng lô khi người dùng bấm dọn lô
  (dải khung của cảnh đã dùng được chép vào `<lô>/ho_so/khung`). Cần mạng + đăng nhập Google của Ghép video Flow lúc biên tập và lúc dựng.
- Kho cũ 001–087: hai diễn viên lặp lại (phụ nữ ~50, đàn ông ~45); KHÔNG có cảnh trẻ em. Kiểu trọn 8 s dùng trim [0, 8]; clip dọc phủ kín khung.

## 5d. Chờ tạo cảnh + Kho Thần Kinh + bảng theo dõi (người dùng 20/11/2026)
Người dùng: "khi gửi danh sách video, làm tới bước chọn cảnh; cảnh nào còn thiếu thì điền vào kho trước, đợi tôi tạo cảnh đó xong mới
edit tiếp" — CẢ LÔ chờ người dùng báo (kể cả video không thiếu cảnh). Video "ngắn" MVI cũng có thể quay NGANG (MVI_3977 lô 21/11: 1920x1080 không có thẻ xoay; Drive không cho biết) → sau khi tải, `ffprobe` xem
thẻ rotate: không có = quay ngang → config `"khung": "ngang"` + phụ đề SUB_NGANG, thư mục giao thêm " NGANG". **Nguồn quay ngang → bản giao
là khung VUÔNG 1:1** (người dùng 22/11/2026, chốt mẫu 125 %): dựng như thường ra bản ngang 1920x1080 (`final_ok/`), bước cuối `vuong.py`
đóng vào 1080x1080 — video phóng 125 % nằm giữa (cắt 10 % mỗi mép trái/phải), hai dải màu `#1E3A2F` trên/dưới mỗi dải 160 px (15 %)
chứa tiêu đề suốt video (câu trên / câu dưới = `title.vuong` trong bt, từ khoá `title.nhan` tô vàng; chữ Montserrat Black trắng viền đen,
mỗi câu tự thu cho vừa). Vì thế `final.py` bỏ thẻ tiêu đề cửa sổ đầu video + ảnh bìa 3 khung đầu, và nén bản ngang kỹ hơn (crf 16).
Mọi thứ nằm trong video (phụ đề, thẻ chữ) phải ở trong 80 % giữa bề ngang (x 192–1728). Muốn giao bản ngang 16:9: config `"vuong": false`.
Ghi chú sheet của video vuông: thêm "(VUÔNG 1:1)". Lô `--kieu anhduc` tự có `"cho_canh": true` và
`"mot_viec_nang": true` (day_chuyen.py: chỉ dựng khi có `kiemtra/canh_du.done`; mỗi lúc một việc nặng, dựng tối đa 1).
`PYGF` = `~/bachoiAI/GetLinktoText/venv/bin/python` (python của phần mềm Ghép video Flow; `scripts/gf.py` dùng lại đăng nhập Google
và bộ dò cảnh của nó — không cài thêm gì; tài khoản đó sửa được 2 Sheet và thêm file được vào thư mục giao).
Kho cảnh = tab "Kho Thần Kinh" của Sheet "Kho video minh họa" (`scripts/kho_tk.py`, xem 5c); tên file của cảnh `<số>_TK_<TKid>.mp4`
(TK081+ = số TK + 98; TK001–080 cấp sau = 900+; tra theo đuôi tên file). Mã cảnh 3 chữ số → tới TK902 phải mở rộng.

Trình tự một lô:
1. `PYGF scripts/dong_bo_kho.py` — cập nhật bảng chữ của kho từ Sheet (không tải video; bộ dò tim_canh.py cũng tự làm việc này).
2. Biên tập (mẫu `bientap.md` bước 7): dò kho bằng `PYGF scripts/tim_canh.py viec.json kq.json` (4 mức như Ghép video Flow, in kèm
   số lần dùng), tải ứng viên định chọn về lô bằng `tai_canh.py` để xem dải khung rồi mới chốt; khe cần cảnh riêng mà kho không có → thêm `"thieu": {"ten","tu_khoa","mo_ta"}` vào khe, `"clip"` = cảnh tạm hoặc "".
3. Ngay sau mỗi bản biên tập: `DSV_BATCH=<lô> PYGF scripts/gom_canh_thieu.py N` → thêm dòng TK mới vào Sheet (cột Ghi chú ghi video cần),
   nhớ vào `kiemtra/canh_cho.json`; chạy lại không ghi trùng (`--xem` = chỉ in). Xem lại + làm đẹp vẫn chạy trong lúc chờ.
4. DỪNG, báo người dùng danh sách cảnh thiếu. Khi người dùng nói đã tạo xong: `DSV_BATCH=<lô> PYGF scripts/dong_bo_kho.py --mo-khoa`
   (tải thử các cảnh vừa tạo về lô; còn thiếu hoặc link hỏng thì từ chối; `--thieu-van-dung` chỉ khi người dùng đồng ý dựng bằng cảnh tạm). ghep_bt.py tự thay cảnh tạm bằng cảnh mới.
5. Giao từng video bằng `DSV_BATCH=<lô> PYGF scripts/giao_drive.py N --thu-muc "<ngày thư mục gốc, vd 20/11/2026>" --ghi-chu "<tên thư mục gốc>"`
   (từ 21/11/2026, thay cách tải qua Chrome: đổi tên, tải lên Drive bằng đăng nhập của Ghép video Flow, ghi dòng Sheet, `--xem` = chỉ in).
   Script tự GIỮ ĐỦ 3 file để bảng theo dõi + nút dọn lô đọc: `kiemtra/da_giao_drive.txt` (số clip đã lên Drive),
   `kiemtra/sheet_hang.json` ({clip: dòng sheet}), `kiemtra/giao_drive.json`; file giao đặt tên "<số MVI> - <tiêu đề>.mp4" trong
   `<deliver>/final`. Sau khi giao: `DSV_BATCH=<lô> PYGF scripts/cong_lan_dung.py N` (cộng cột "Số lần dùng" cho cảnh đã dựng).

Bảng theo dõi "Theo dõi video Anh Đức" (`~/Applications/Theo dõi video Anh Đức.app`, lối tắt trên Desktop + ô ở Dock → `app/mo_app.sh` → `app/app_gui.py` + `app/app.py`, cổng 8770, chạy
bằng PYGF): Theo dõi (bước từng video, cảnh đã chọn, cảnh thiếu) · Thêm video · Cảnh cần tạo · Đã edit xong · Kho cảnh · nhạc · Cài đặt.
- Mục Theo dõi (làm lại 22/11/2026, người dùng: "sửa lại theo dõi video xem rõ ràng hơn"): khung "Lúc này" (máy đang làm
  gì · Claude đang làm gì · việc của người dùng), bảng mỗi video một hàng × 8 bước (✓ xong / ● đang làm / ! chờ bạn / ✕ lỗi), nhật ký dưới bảng.
  "Claude đang biên tập" tự nhận ra khi bt/tmpN có file mới hơn lúc máy soạn xong. Lô tạm dừng: ghi lý do vào `<lô>/lo/kiemtra/tam_dung.txt`
  (xoá file đó khi làm tiếp).
  GOM THEO THƯ MỤC DRIVE NGƯỜI DÙNG GỬI, không tách theo lô đặt tên theo ngày (người dùng 22/11/2026: "phần theo dõi là tính theo lô video
  driver tôi gửi không chia ra theo ngày"): mỗi thư mục Drive = một thẻ + một bảng gồm video của mọi lô lấy từ thư mục đó (nguồn đọc ở
  `lo/hang_doi.json`: `nguon` + `thu_muc` + `lo`; lô không có bản ghi nguồn tự thành một nhóm theo tên lô). Video ĐÃ GIAO VẪN NẰM trong
  bảng ("khi nào ấn xoá video đã tải lên driver thì video đó mới không cần theo dõi nữa"): nút "🗑 Xoá video đã tải lên Drive" ngay ở đầu
  bảng (`/api/don_nhom`) dọn các lô đã giao hết của thư mục đó, lô chưa giao hết (vd lô tạm dừng) giữ nguyên và tiếp tục được theo dõi.
- Thêm video: người dùng dán link thư mục Drive / sheet, tick, "Thêm vào hàng đợi" → `scripts/chuan_bi_lo.py` tải về, tạo lô
  `lo/lo-<ngày><tháng>` (+ `nguon.json`), tách tiếng, chuyển giọng thành chữ rồi dừng (`lo/hang_doi.json`: trạng thái `san_sang`).
  Người dùng nhắn "làm hàng đợi" → Claude làm tiếp từ cân màu (LUT, prep_mau) và `day_chuyen.py`.
- Dọn lô: KHÔNG tự dọn sau khi tải lên (người dùng 20/11/2026: "có nút xoá video đã tải lên Drive ở đây thì mới xoá"). Bấm là dọn, KHÔNG
  đối chiếu lại với Drive / sheet (người dùng 20/11/2026: "không cần đối chiếu từng video, cứ xoá đi là được") — chỉ cần lô đã đánh dấu
  giao hết trong `kiemtra/da_giao_drive.txt` và dây chuyền không chạy: lưu `<lô>/ho_so/` (bìa, bt, config) rồi đưa
  video gốc + file trung gian + thư mục giao vào Thùng rác. Claude không tự xoá lô — để người dùng bấm.
- Kho cảnh · nhạc: cảnh minh hoạ là danh sách CHỮ của kho trên Drive (ô tìm, nút mở trên Drive; app tự đồng bộ bảng chữ mỗi phút);
  nhạc / tiếng hiệu ứng vẫn là file trên máy, không tự dọn, người dùng xoá từng file trên trang (vào Thùng rác).
- Bẫy macOS: tiến trình chưa được cấp quyền đọc Desktop sẽ ĐỨNG ở lệnh đọc thư mục giao (hộp thoại xin quyền) → app đọc Desktop
  ở luồng nền; kiểm thử server bằng cửa sổ lệnh, đừng bằng khung xem trước. File .app THẬT phải nằm ngoài Desktop (đang ở
  `~/Applications`): để trên Desktop thì lần mở đầu xin quyền được, các lần mở sau macOS chặn im lặng (đọc file trên Desktop báo
  "Operation not permitted", trang hiện "Chưa đọc được thư mục…", mục Đã edit xong trống) — đã gặp 20/11/2026.
- Bẫy lệch khuôn miệng (lô 22/11/2026, 5 clip điện thoại đã giao rồi mới biết): file quay điện thoại có thể có TIẾNG BẮT ĐẦU TRỄ
  hơn hình (~0,77 s; `ffprobe` rãnh tiếng `start_time`). Mốc làm việc của cả quy trình là mốc tiếng (audio/vN.wav, vN.json, drops,
  keeps); `final.py` bù hình bằng `audio_offset(prep)`. Bước nào tách tiếng ra wav rồi ghép lại phải GIỮ khoảng trễ đó
  (`locon.py`: `-itsoffset tre_tieng(src)`), nếu không tiếng đi sớm hơn miệng đúng bằng khoảng trễ. `dung.py` chặn trước khi
  dựng bằng `avsync.py --goc N` (tiếng của prep so với FILE GỐC, lệch > 40 ms thì dừng) — số "lệch hình–tiếng" của remeasure
  chỉ so bản cuối với prep nên KHÔNG bắt được lỗi này. Giao xong vẫn nên tự xem khuôn miệng vài đoạn.

## 6. Kêu gọi cuối video
```json
{"type": "like", "t": <đầu câu "thả tim">, "dur": 3.5},
{"type": "follow", "t": <đầu câu "theo dõi kênh">, "dur": 3.0}
```
- `like`: ngón cái xanh (#B0C3F5, viền #3B5BB4) bật ra, tim hồng nảy lên góc phải, tâm y 65 %.
- `follow`: nút FOLLOW chữ trắng, nhấp nháy xanh #3588E6 (to) / vàng #F6C123 (nhỏ) mỗi 8 khung, tâm y 67,8 %,
  ngay trên phụ đề.
- Bản mẫu không có băng tên, không có số điện thoại.

## 7. Âm thanh
- Bản mẫu −14,4 LUFS (dùng `evenout.py` như thường lệ).
- Có **nhạc nền nhẹ suốt bài**, thấp hơn giọng ~12–15 dB (sau từ cuối vẫn còn nền ~−30 dB, thiên âm trầm) →
  hỏi người dùng bài nào, ghép bằng `music_bed.py`.
- **Có tiếng hiệu ứng** (soi phổ 03/10/2026 — lần đầu dò ở khoảng lặng nên bỏ sót, SFX nằm ĐÈ lên lời):
  "vút" ~1,1 s lúc chữ tiêu đề bay (0,17–1,3 s, nhiễu dải rộng + vệt ~3,5 kHz); "pling" lúc vào b-roll (hoạ âm
  2,2 / 3,5 / 5,0 / 5,8 / 7 kHz vào lệch nhau, tắt 0,1–0,5 s; có lần là "vụt" 0,12 s); chuông ở nhãn like (hoạ âm
  2,9 / 5,8 / 8,7 / 14,5 kHz); "click" đúp ở nút FOLLOW. Nhạc nền rõ dần từ ~24 s.
- Bộ tiếng tự tổng hợp mô phỏng đúng đặc điểm trên (không lấy tiếng của video khác):
  `python scripts/tao_sfx.py ~/AI/ds-video-vertical/sfx-anhduc` → truyền `--sfx` thư mục đó khi tạo lô.
  `--kieu anhduc` ghi `sfx_map` vào config: tiêu đề −30 LUFS (+0,17 s), vào b-roll −32, like −25, follow −26,
  và `sfx_broll_gap: 20` (chỉ "pling" khi cách tiếng b-roll trước ≥ 20 s → 3–6 tiếng/clip thay vì 15–16).
  Bỏ tiếng một thẻ: `"sfx": false`.
- **Người dùng (04/10/2026): video chữa lành KHÔNG cần nhiều SFX** — lô lo-0410 bị chê "sound effect nhiều quá" khi
  mỗi b-roll đều "pling" ở −27 LUFS; đã render lại cả lô theo mức trên. Đừng thêm tiếng hiệu ứng ở chỗ khác.

## 8. Không học theo (lỗi trong bản mẫu)
- Khung 4–6 còn sót tiêu đề của video khác ("MAGIE - NGƯỜI BẠN THẦM LẶNG CỦA GIẤC NGỦ") — dùng lại mẫu CapCut.
- Phụ đề rơi một chữ xuống dòng ("CÙNG PHÒNG / TRÁNH", "CÙNG THẠC SĨ ANH / ĐỨC") — skill giữ một dòng, ≤ 3 từ.
- B-roll người nước ngoài (cụ bà da trắng tập máy, cô gái bịt mắt ngủ) — ưu tiên nhân vật Việt / châu Á.

## 9. Từ hay nghe nhầm (giọng Anh Đức, khởi đầu `fixes.json`)
"kêu ngay"→"kiêng ngay", "lạp sữa"→"lạp xưởng", "xô xích"→"xúc xích", "hôn khói"→"hun khói",
"đổ phạm"→"độc hại", "mụi đen"→"muội đen", "mạng dạ dày"→"màng dạ dày", "tế bảo"→"tế bào",
"mở toan"→"mở toang", "viêm lét"→"viêm loét", "ổ hạt"→"ồ ạt", "kho nhà"→"kho nhạt", "chất sơ"→"chất xơ",
"chiếc chổ"→"chiếc chổi", "hút chậm"→"nuốt chậm", "thả tin"→"thả tim", "như chô xa mi"→"nitrosamine",
"điểm mặt trí tiết"→"điểm mặt chỉ tên".
Anh Đức nói rất nhanh "cô chú anh chị" → máy nghe thành "cô chuyên trì/trị", "cựu chú ý", "cô chú Nhi", "có 3 anh
chị"; "Đức" → "Tức"/"đứt"; "Chữa lành" → "Chữa Nành"; "từng nút thắt" → "từ nốt thắt"; "lộ trình" → "độ trình";
"từng trường hợp" → "tình trường hợp"; "Thấy chưa" → "Thế chưa". Có lúc nói "cô bác anh chị" — đừng đổi hết thành
"cô chú". **Whisper bịa "Hãy subscribe cho kênh Ghiền Mì Gõ…" đè lên lời thật** (lô MVI_3485, 130–164 s): đo âm
lượng đoạn đó, có giọng thì nhận lại từng khúc 6–12 s (lọc highpass 120 + lowpass 6000, vad tắt).
Vẫn soát toàn bộ bản ghi như SKILL.md bước 2.

## 9b. Kết quả lô MVI_3485 (03/10/2026) — chuẩn tham chiếu cho lô sau
`beauty.py --khop mau_mau.json --manh 0.85` trên prep (LUT nhẹ, không vignette) đưa bản cuối về:
nền L 23,9 (mẫu 18; gốc 42), da L 59,6 a 17 b 20 (mẫu 60,6/18/21), môi a 29 (mẫu 30), răng a 3,5 b 7,5 (gốc 4/3
→ đã trắng, vẫn tự nhiên), chi tiết da 2,65 (gốc 3,0; mẫu 1,7 — mịn vừa, chưa mịn bằng mẫu). Thời gian: ~9 phút/
3,7 phút video trên CPU M4 Pro. Mép mặt nạ nền: BG_GROW 5 + BG_FEATHER 6 (18 để lại quầng sáng quanh đầu/vai).
Người dùng yêu cầu (03/10/2026): "nền, da, môi, răng đều chỉnh cho đẹp nhưng vẫn tự nhiên", "kèm sound effect".

## 10. Đã kiểm thử
03/10/2026, lô thử `~/AI/ds-video-vertical/lo-thu/anhduc-test` (đoạn 92–128 s của reel mẫu làm clip thô):
newbatch → transcribe → fix → build → mapbroll → render_ov → ovcheck → final chạy hết; hình lệch 0–1 khung
(trung bình +23 ms), không cộng dồn qua 4 cú cắt.
