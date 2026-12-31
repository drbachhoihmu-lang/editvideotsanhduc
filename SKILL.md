---
name: ds-video-vertical
description: >
  Dựng video dọc 9:16 (Reels/TikTok/Shorts) cho kênh sức khoẻ / chuyên gia tiếng
  Việt từ footage quay phông xanh hoặc phòng thật: tách nền, cân màu da, làm đẹp
  nhẹ, khử ồn, cắt khoảng lặng và câu quay lại, phụ đề karaoke tiếng Việt (tô màu
  từ khoá), thẻ chữ động, băng tên chuyên gia, b-roll, dải bối cảnh 1/3 trên (lồng
  ghép hình minh hoạ và cảnh thật theo từ khoá), chèn đoạn feedback khách hàng,
  sound effect, nhạc nền tuỳ chọn, rồi đo kiểm hình–tiếng trước khi giao. Dùng
  skill này bất cứ khi nào người dùng đưa một clip .mov/.mp4 quay người nói và bảo
  "làm lô này", "edit video", "dựng video", "làm cho kênh", kể cả khi họ không nói
  rõ muốn phụ đề hay thẻ chữ — quy trình này mặc định làm trọn gói. Cũng dùng khi
  họ hỏi prompt b-roll, tiêu đề/hashtag đăng bài, lồng ghép feedback, học phong
  cách edit từ video mẫu, sửa lỗi tách nền, chữ bị cắt, tiếng ồn, hình tiếng lệch.
  Trên máy này mặc định là kênh Thạc sĩ Anh Đức ("edit cho Anh Đức", "video thạc sĩ Đức").
---

# Dựng video dọc cho kênh sức khoẻ

Quy trình này đã chạy qua hàng chục lô thật. Giá trị của nó không nằm ở chỗ
"gọi ffmpeg", mà ở **thứ tự các bước** và ở **những cái bẫy đã mắc rồi**:
mỗi lần bỏ qua một bước kiểm tra là một lần giao hàng lỗi cho khách.

Trước khi sửa bất cứ thứ gì có vẻ sai, đọc `references/troubleshooting.md` —
phần lớn triệu chứng lạ đã có trong đó kèm nguyên nhân thật.

## Chuẩn bị một lần

Cài đặt chi tiết (Windows, từng bước) ở `SETUP.md`. Tóm tắt: `ffmpeg` bản full
(có libass, zscale, libx264), Python 3.10+ với `requirements.txt`, Node 18+ và dự án
Remotion dựng từ `remotion/` (render thẻ chữ, băng tên). Mô hình mặt/da cho
beauty.py, chin.py và dải bối cảnh nằm sẵn ở `models/`. Kiểm tra máy đủ chưa:
`python scripts/kiemtra.py <thu_muc_remotion> <thu_muc_sfx>`.

**Máy macOS này (cài 03/10/2026)** — đọc trước khi chạy lệnh:
- macOS không có lệnh `python`; python hệ thống là 3.9 (quá cũ). Mọi chỗ ghi `python`
  trong skill → dùng `~/AI/ds-video-vertical/.venv/bin/python` (3.12, đủ requirements).
- Dự án Remotion: `~/AI/ds-video-vertical/the-chu-remotion` (đã `npm install`) → `--remotion`.
- Không có Segoe UI Black: phụ đề (build.py) và thumbnail (thumbs.py) tự dùng
  `Be Vietnam Pro Black` (`~/Library/Fonts/BeVietnamPro-Black.ttf`, đủ dấu tiếng Việt).
- Chưa có kho sound effect và chưa có kho feedback / cảnh thật trên máy này (đường dẫn
  `D:\...` trong hồ sơ kênh là máy Windows) → hỏi người dùng thư mục trước khi tạo lô.
- Không có GPU NVIDIA: Whisper chạy CPU (chậm); lần nhận giọng đầu tiên tự tải mô hình
  large-v3 (~3 GB).
- Phụ đề/thẻ kiểu Anh Đức dùng Montserrat Black / ExtraBold (`~/Library/Fonts/`).

**Hồ sơ kênh.** Quy tắc riêng của từng kênh (giọng thương hiệu, điều cấm nói,
kiểu thẻ chữ đã chốt, nội dung băng tên, có/không nhạc nền, có/không số điện thoại,
kho feedback và kho cảnh thật) nằm ở `references/kenh-<ten>.md`. Có sẵn
`references/kenh-bac-si-hoi.md`; kênh khác thì chép file đó ra sửa. **Đọc hồ sơ
kênh trước khi viết nội dung** — nó thắng mọi mặc định trong skill.

**Từ 03/10/2026 máy này edit cho kênh Thạc sĩ Anh Đức** (người dùng chốt): đọc
`references/kenh-thac-si-anh-duc.md`, tạo lô với `--kieu anhduc` (thẻ tiêu đề cửa sổ `"title"`,
nhãn `"like"` / `"follow"`, phụ đề Montserrat vàng chanh, b-roll nền mờ, cắt cứng, zoom "punch").
Chỉ dùng hồ sơ Bác sĩ Hội khi người dùng nói rõ là video của Bác sĩ Hội.
Lô Anh Đức chạy theo quy trình **chờ tạo cảnh** (cảnh thiếu → Kho Thần Kinh → chờ người dùng → mới dựng) và có **bảng theo dõi**
(`app/`, biểu tượng Desktop "Theo dõi video Anh Đức"): xem mục 5d của hồ sơ kênh trước khi bắt đầu lô.

```bash
python scripts/newbatch.py <thu_muc_lo> \
  --src "<thu muc .mov goc>" --deliver "<thu muc giao hang>" \
  --bg <anh_nen_9x16.png> --music <nhac.mp3> --sfx <thu_muc_sfx> \
  --remotion <thu_muc_remotion> [--kieu anhduc]
export DSV_BATCH=<thu_muc_lo>      # mọi script đọc config.json ở đây
```

Mọi lệnh dưới đây chạy với `DSV_BATCH` đã trỏ đúng lô.

**Kho sound effect** (`--sfx` hoặc biến môi trường `DSV_SFX_DIR`). Các script gọi
file theo tên, nên kho cần có (hoặc đặt tên trùng cho file tương đương):
`woosh.MP3` (thẻ câu, ~0,44 s), `pop whoosh.MP3` (thẻ danh sách), `fast whoosh.MP3`,
`UI check.MP3` (tick từng dòng), `ding.MP3`, `correct ding.MP3` (câu lợi ích/CTA),
`clik.MP3` (đổi ảnh dải bối cảnh), `camerashut.MP3` (hiện cảnh thật),
`click mouse.MP3`. Mức âm lượng chuẩn hoá theo LUFS đo thật, không phụ thuộc file.
Hiệu ứng ngoài thẻ chữ thêm bằng `scripts/sfx_layer.py` theo `sfx.json` — xem
`references/audio.md` mục "Sound effect" và `references/ads-style.md` mục 6.

## Luồng chính

Chạy theo đúng thứ tự. Các bước có dấu ◆ là **cổng kiểm tra** — không bỏ qua,
vì chúng bắt đúng những lỗi mà mắt thường bỏ sót cho tới khi khách phàn nàn.

**1. Âm thanh + nhận giọng**
```bash
for each clip: python scripts/kenh_mic.py <mov> audio/v<N>.wav   # micro chi vao 1 kenh -> chi lay kenh do
# Mac Apple Silicon: nhận giọng trên GPU (~25 s/clip 3 phút; CPU int8 mất ~9 phút/2 phút tiếng, chữ kém hơn — đo 05/10/2026)
~/AI/ds-video-vertical/.venv-mlx/bin/python scripts/transcribe_mlx.py $DSV_BATCH   # máy NVIDIA/không có mlx: scripts/transcribe.py
python scripts/clean.py          # bỏ đoạn Whisper bịa (>50% từ dài 0 giây)
```
Nghe lại khúc ngắn (soát lời, kiểm mép): `.venv-mlx/bin/python scripts/nghe_lai.py audio/vN.wav viec.json kq.jsonl` — nạp
v3/v2 một lần, ~1–2 s/khúc; agent dùng công cụ này, không tự viết script Whisper. Kênh Anh Đức: hướng dẫn cho agent biên tập +
2 agent kiểm chứng sinh bằng `python scripts/tao_huongdan.py N ...` (mẫu ở `references/mau-anhduc/`).

**2. ◆ Soát bản ghi trước khi dựng.** Đọc toàn bộ transcript. Tìm hai thứ:

- **Câu quay lại**: người nói vấp rồi nói lại nguyên câu. Ghi khoảng cần bỏ vào
  `drops.json` (`{"3": [[26.5, 33.6]]}` — giây trên file gốc). Không bỏ thì
  video có hai lần cùng một câu, lỗi nặng nhất và dễ lọt nhất.
- **Nghe nhầm**: Whisper sai nhiều ở thuật ngữ y khoa và tên riêng. Ghi vào
  `fixes.json` dạng `{"chuỗi nghe nhầm": "chuỗi đúng"}`. Khi không chắc, cắt
  đoạn 2–4 giây rồi cho nhận lại (`scripts/verify.py`) thay vì đoán. Đừng tự
  chế thuật ngữ — nếu vẫn không chắc, chọn cách đọc an toàn và **nói với người
  dùng** là mình đã giả định như vậy.

```bash
python scripts/fix.py $DSV_BATCH/v<N>.json $DSV_BATCH/fixes.json
python scripts/build.py $DSV_BATCH/v<N>.json $DSV_BATCH/v<N>.ass $DSV_BATCH/v<N>.meta.json
python scripts/tl.py              # in dòng thời gian bản đã cắt — dùng để đặt thẻ chữ
python scripts/soat_cuoi.py <N>   # ◆ từ dài bất thường = tiếng cười/âm lạ Whisper gộp vào (chạy lại trên bản cuối ở bước 9)
# build.py đọc "speed" và "cut" từ config.json (cùng số với final.py). Đổi mốc cắt sau khi đã viết overlays/slots
# thì quy đổi giây-ra-cũ → giây gốc → giây-ra-mới (xem kenh-thac-si-anh-duc.md 5b), đừng sửa tay.
```

**3a. Phông xanh: tách nền và màu**
```bash
python scripts/keypick.py        # đo màu phông từng clip, ghi vào config.json
python scripts/calib.py          # hệ số cân tông da từng clip -> skincal.json
python scripts/prep2.py          # key + làm sạch mặt nạ + cân da + LUT + làm nét
python scripts/chin.py           # đo cằm -> chin.json (đặt thẻ chữ xuống dưới miệng)
```

**3b. Phòng thật** (không phông xanh — chi tiết, cách chọn mức màu và lỗi đã gặp ở
`references/realroom.md`). Kết quả cuối phải là `prep/clipN.mp4` 1080x1920, 30 fps:
```bash
# màu nhẹ + làm nét + 30 fps (thêm lut3d=<file.cube> nếu đã có LUT cho phòng này;
# cắt mép 1–2 % nếu nguồn có viền tối: scale=1104:1963,crop=1080:1920)
ffmpeg -i src/clipN.mp4 -vf "scale=1080:1920,setsar=1,eq=contrast=1.05:saturation=1.08:gamma=0.98,unsharp=7:7:0.28:7:7:0,unsharp=5:5:0.35:5:5:0,fps=30" \
  -c:v libx264 -crf 16 -pix_fmt yuv420p -r 30 -c:a aac prep_mau/clipN.mp4
ffmpeg -i prep_mau/clipN.mp4 -vn -ac 1 -ar 48000 -c:a pcm_s16le dn/rawN.wav
python scripts/denoise_minstat.py N 1.2 -12       # khử ồn -> dn/cleanN.wav (references/audio.md)
#   kiểu Anh Đức: python scripts/locon.py N  (tự tìm đoạn phòng im làm mẫu ồn, kênh micro, ghép ra prep_dn/clipN.mp4)
ffmpeg -i prep_mau/clipN.mp4 -i dn/cleanN.wav -map 0:v -map 1:a -c:v copy -c:a aac prep_dn/clipN.mp4
python scripts/beauty.py prep_dn/clipN.mp4 prep/clipN.mp4   # tuỳ chọn: sáng da, môi hồng, răng trắng nhẹ
#   kiểu Anh Đức: thêm --khop references/../hoc-mau/thac-si-anh-duc/mau_mau.json (khớp nền/da/môi/răng theo mẫu)
python scripts/chin.py
```

**4. ◆ Nhìn bản đã tách nền.** Ghép 1 khung của mỗi clip cạnh nhau rồi xem. Tìm
viền tối quanh người, đốm lạ trong nền, da ám xanh, màu lệch giữa các clip.
Cắt 1:1 vùng mặt nếu nghi ngờ.

**5. Viết nội dung.** Đây là phần người làm quyết định, không tự động được:

- `overlays.json` — thẻ chữ, mốc thời gian lấy từ `tl.py`
- `slots.json` — khe b-roll
- `thumbs.json` — `{"1": [giây_lấy_hình, "Tiêu đề thumbnail"]}`
- prompt b-roll gửi người dùng tạo

Quy ước viết (số thẻ hợp lý, cách ngắt câu tiếng Việt, cách viết prompt, tiêu
đề + hashtag) nằm trong `references/authoring.md`. Đọc file đó trước khi viết.

Video chuyên gia (phong cách lồng ghép bối cảnh — `references/ads-style.md`, học từ
11 reel quảng cáo thật). Ngoài thẻ chữ và b-roll, viết thêm:
- `strips.json` — dải bối cảnh 1/3 trên, đổi ảnh đúng từ khoá; final.py tự dời
  cảnh bác sĩ xuống, làm mờ mép, thêm tiếng click. Khoảng có dải KHÔNG đặt thẻ chữ.
- thẻ `{"type": "lower", "t": …, "dur": 6.5}` khi bác sĩ tự giới thiệu (băng tên,
  tắt phụ đề trong lúc đó; `"mute_sub": false` + `"top": 63` nếu câu đang nói quan trọng).
- prompt b-roll gắn nhãn "DẢI TRÊN" cho từng danh từ cần minh hoạ (16:9, 2–4 s).
- `emph.json` (tuỳ chọn) rồi `python scripts/sub_emph.py <N>` trước final.py: tô ĐỎ
  từ chỉ nỗi đau/con số trong phụ đề (không có file → danh sách triệu chứng mặc định).
Khung bìa 0,1 s đầu tự lấy `thumb/clipN.jpg` (tắt bằng `"cover": false` trong config).

**6. Thẻ chữ, thumbnail, phụ đề**
```bash
python scripts/render_ov.py      # Remotion -> ov/*.mov (ProRes 4444 có alpha)
python scripts/ovcheck.py        # ◆ bắt thẻ tràn khung / chữ bị cắt
python scripts/make_thumbs.py    # kiểu Anh Đức: python scripts/thumb_cuaso.py (thay make_thumbs)
python scripts/srt.py <N>        # cho từng clip
```

**7. Dựng thử (chưa có b-roll) rồi đo**
```bash
python scripts/final.py
python scripts/remeasure_dense.py     # ◆ lệch hình–tiếng
python scripts/subcheck.py $DSV_BATCH <N>   # ◆ phụ đề so với giọng trên bản cuối
python scripts/envsync.py <N>              # ◆ tiếng so với mốc phụ đề bằng đường bao (tin hơn subcheck khi cắt sát)
python scripts/clickcheck.py <N>           # ◆ tiếng cạch tại mép cắt (cắt sát kiểu Anh Đức)
```

Ngưỡng nhận: **|lệch hình–tiếng| ≤ 30 ms** (một khung ở 30fps là 33 ms) và phụ
đề lệch trong khoảng −70…+30 ms. Nếu cần bù, ghi vào `avdelay.json`
(`{"2": 38}` — đúng con số mà `remeasure_dense.py` in ra), render lại clip đó
rồi đo lại. Cách đọc kết quả đo và khi nào **không** nên tin nó: xem
`references/troubleshooting.md` mục "Đo khớp hình tiếng".

**8. Ghép b-roll, chuẩn âm lượng, giao hàng**
```bash
python scripts/mapbroll.py <thu_muc_broll>   # theo map.json
python scripts/final.py
python scripts/evenout.py                    # loudnorm 2 lượt -> -14 LUFS
python scripts/remeasure_dense.py            # ◆ đo lại lần cuối
cp final_ok/clip*.mp4 <deliver>/final/
```

**8b. Video chuyên gia có chèn feedback khách hàng** (`feedback.json`, kho
feedback khai báo trong hồ sơ kênh). Thứ tự sau khi bản dựng đã qua bước đo ở mục 7:
```bash
python scripts/sub_hold.py <N>        # dời câu sau ra đúng điểm cắt -> rồi final.py lại clip đó
python scripts/sfx_layer.py <N>
python scripts/feedback_insert.py <N> # ◆ đọc "CANH BAO" (thẻ chữ lóe trước chuyển cảnh)
python scripts/music_bed.py <N>
python scripts/evenout.py
python scripts/srt_fb.py <N>          # SRT theo trục thời gian đã chèn (srt.py sẽ lệch)
```
Chi tiết điểm cắt và lỗi đã gặp: `references/troubleshooting.md` mục 9.

**9. ◆ Nhìn bản cuối.** Lấy 4–6 khung mỗi clip (có thẻ chữ, có b-roll, có phụ
đề) ghép thành một tấm rồi xem. Kiểm: thẻ không che miệng, không tràn khung,
b-roll đúng nội dung và đúng độ tuổi nhân vật, phụ đề đọc được.

**10. Tiêu đề + hashtag** vào `<deliver>/TITLE-HASHTAG.txt`. Mẫu trong
`references/authoring.md`.

## Giao hàng

```
<deliver>/
├── final/clip1..N.mp4      # bản đăng
├── sub/clip1..N.srt
├── thumb/clip1..N.jpg
├── broll/                  # clip b-roll đã ghép + PROMPT-FLOW-COPY.txt
└── TITLE-HASHTAG.txt
```

## Báo cáo cho người dùng

Nói bằng con số đo được, không nói "đã tối ưu". Một bảng ngắn: mỗi clip tên nội
dung, độ dài, lệch hình–tiếng. Rồi nêu thẳng những gì đã sửa (câu quay lại đã
cắt, chỗ nghe nhầm đã sửa) và những gì **chưa** đạt — độ phân giải nguồn thấp,
nhân vật b-roll sai độ tuổi, một giả định về thuật ngữ. Người dùng cần biết để
quyết, giấu đi là hại họ.

## Tài liệu kèm theo

- `references/troubleshooting.md` — danh mục lỗi đã gặp: triệu chứng, nguyên
  nhân thật, cách sửa. **Đọc trước khi tự chẩn đoán.**
- `HUONG-DAN-CLAUDE-LAM-VIDEO.md` — ứng dụng dựng bản thô để Claude gắn phụ đề, tiếng hiệu ứng rồi báo lại ("làm các video đang chờ Claude").
- `references/authoring.md` — quy ước viết thẻ chữ, ngắt dòng tiếng Việt,
  prompt b-roll, tiêu đề + hashtag.
- `references/audio.md` — chuẩn âm lượng, khi nào khử nhiễu và khử thế nào,
  chỉnh bộ nén theo mức thu của nguồn.
- `references/realroom.md` — footage phòng thật (không phông xanh).
  Có cả bước làm đẹp nhẹ tuỳ chọn (sáng da, môi hồng, răng trắng) bằng
  `scripts/beauty.py` khi người dùng yêu cầu.
