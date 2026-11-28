# Âm thanh

## Chuẩn giao hàng

−14 LUFS, trần đỉnh −1,5 dBTP, chuẩn hoá **hai lượt** (đo thật rồi áp chính
xác, `linear=true` kèm `alimiter ... level=disabled`). Một lượt `loudnorm` là
bộ nén động: nó kéo mọi thứ về cùng một mức, làm tiếng ồn trong quãng nghỉ to
ngang giọng nói. Dùng một lượt cũng khiến mọi phép đo sau đó vô nghĩa.

`evenout.py` lo việc này. Kết quả thường rơi vào −14,0 đến −14,6 LUFS.

## Đo trước khi quyết định làm gì

Luôn đo trước. Con số cần biết là **khoảng cách giữa giọng và nền**:

```
nền  = phân vị 5 của mức RMS theo cửa sổ 0,2 giây
giọng = phân vị 90
```

- **Trên 40 dB** — bản thu tốt. Không khử nhiễu. Đây là mức của footage quay
  phông xanh bằng mic cài áo (đo được 55-57 dB).
- **20-40 dB** — chấp nhận được, chỉ cần lọc thông cao nhẹ.
- **Dưới 20 dB** — ồn thật, phải xử lý. Đã gặp một bản 7 dB.

## Bộ nén phải khớp với mức thu của nguồn

Đây là cái bẫy đã làm hỏng một lần giao hàng. Chuỗi xử lý giọng mặc định được
chỉnh cho footage thu nhỏ (−33 LUFS, phải kéo lên 15 dB):

```
acompressor=threshold=-24dB:ratio=3:attack=8:release=140:makeup=3dB
```

Đưa một file thu sẵn ở −18 LUFS vào chuỗi này thì bộ nén ép giọng xuống 6 dB
trong khi tiếng ồn đứng yên — khoảng cách giọng/ồn từ 7 dB tụt còn 1,4 dB.
Người nghe thấy tiếng phòng trào lên mỗi lần ngắt câu, và tưởng là lỗi khử
nhiễu. Với nguồn thu to, dùng:

```
acompressor=threshold=-16dB:ratio=2.2:attack=10:release=180:makeup=1dB
```

Quy tắc: xem `voice_gain()` tính ra bao nhiêu. Nếu nó gần 0 dB thì nguồn đã to
sẵn, phải nới ngưỡng nén.

## Khử nhiễu

**Trước hết tìm mẫu phòng im.** Đoạn trước khi bắt đầu nói, hoặc quãng nghỉ
giữa hai lần quay (thường có, vì người nói dừng lại rồi nói lại). Chỉ cần 10
giây. Có mẫu thật thì khử nhiễu chính xác hơn hẳn mọi cách đoán mò.

**Có mẫu — dùng `denoise.py`** (trừ phổ, ước lượng SNR kiểu decision-directed).
Nó lấy phổ của đoạn im làm chuẩn nên trừ đúng tần số cần trừ. Tham số:

- `ALPHA` 2.0 — hệ số trừ thêm
- `FLOOR_DB` −16 — không hạ quá mức này, giữ chút hơi phòng cho tự nhiên
- `BETA` 0.975 — làm mượt theo thời gian, càng cao càng ít tiếng rột rạt

Kết quả đo được trên một bản thu ồn: tiếng ồn trong quãng nghỉ giảm 9-16 dB,
dải tiếng nói chỉ suy giảm 0,3-1,7 dB. Chạy xong thì gắn file sạch vào bản
prep (`-map 0:v -map 1:a`) để các bước sau dùng.

**Không có mẫu — `afftdn` với `nf` thấp.** Để `nf=-48` trở xuống. Để `nf=-28`
cho mạnh thì nó ăn mất 8,6 dB ở dải 2,5-6 kHz, nuốt phụ âm, giọng nghe như bị
bịt. Lợi ích thu được chỉ khoảng 0,4 dB nên không đáng.

**Cổng nhiễu phải đo theo RMS.** `agate` mặc định đo theo đỉnh; đỉnh của tiếng
ồn vẫn vượt ngưỡng nên cổng không bao giờ đóng. Dùng `detection=rms` thì mới
ăn. Ngưỡng 0,09 với `ratio=5:range=0.14` hạ được quãng nghỉ thêm vài dB.

**Bẫy: "mẫu phòng im" có thể là im tuyệt đối.** Đã gặp (MVI_1275): 6 giây đầu
file máy quay ở −67 dB — không phải tiếng phòng mà là máy chưa thu. Lấy làm mẫu
thì bộ khử không làm gì cả (giảm 0,0 dB). Luôn đo RMS mẫu trước khi dùng: phải
xấp xỉ mức nền lúc đang nói (ở đây −32 dB).

**Bẫy: đo quãng lặng 0,3–0,5 s rồi kết luận "chỉ là tiếng vang".** Quãng lặng
ngắn bị đuôi câu và tiếng vang lấn át, phổ giống hệt giọng → tưởng không có ồn.
Cách đúng: **thống kê cực tiểu** — lấy 10% khung năng lượng thấp nhất trải khắp
video, trung vị từng dải tần (chia 0,69 để ra mức trung bình thật). Lô MVI_1275
lộ ra ồn quạt/điều hoà đều mọi dải, chỉ thấp hơn giọng 20–23 dB, cộng tiếng ù
188 Hz. Người dùng nghe ra ngay sau khi EQ tăng độ rõ và chuẩn hoá −14 LUFS.
Script: `scripts/denoise_minstat.py`.

**Mức trừ phải chọn bằng phép nhận lại lời, không chọn bằng mức giảm ồn.**
Cùng file, Whisper đếm từ khớp: gốc 629 · ALPHA 2.0/sàn −16 → **537** ·
1.5/−15 → 617 · **1.2/−12 → 630 (ồn −10,9 dB)** · 1.0/−10 → 641 (ồn −8,8 dB).
Chọn mức mạnh nhất mà số từ khớp không thấp hơn bản gốc.

## Luôn kiểm tra sau khi khử nhiễu

Hai phép kiểm, cả hai đều rẻ:

1. **Đo dải tiếng nói trên các quãng nói liên mạch** (chọn cửa sổ không có
   khoảng lặng — dùng mốc từ trong transcript để tìm). So trước/sau theo từng
   dải: 150-400, 400-900, 900-2500, 2500-6000 Hz. Suy giảm dưới 2 dB ở ba dải
   trên là ổn. Nếu đo trên cửa sổ có cả khoảng lặng thì sẽ thấy "suy giảm"
   3-5 dB giả tạo — đó là tiếng ồn bị xoá, không phải giọng bị hỏng.

2. **Cho máy nhận lại lời** (`subcheck.py`). Số từ khớp không được giảm. Trên
   một bản thu ồn, sau khi khử nhiễu máy còn nghe **rõ hơn** bản gốc — đó là
   dấu hiệu tốt.

## Gửi người dùng nghe thử

Khi đã xử lý âm thanh, dựng một file so sánh: 20 giây bản gốc, 1 giây im, 20
giây bản đã xử lý, **cân về cùng mức giọng** để so cho công bằng (đo RMS một
quãng nói liên mạch rồi bù volume, đừng dùng loudnorm một lượt). Tai người
quyết định, không phải con số.

## Nhạc nền

Mặc định −19 dB thấp hơn giọng khoảng 16 dB — gần như không nghe thấy trên
video nói liên tục. Nếu người dùng muốn nghe rõ nhạc thì −14 dB (thấp hơn
giọng khoảng 11 dB) là mức dễ chịu. Luôn giữ ducking (`sidechaincompress`) để
nhạc tự lùi khi có tiếng nói.

## Khi người dùng bảo giữ tiếng gốc

Bỏ hết: khử nhiễu, lọc thông cao, EQ, cổng nhiễu, bộ nén. Chỉ giữ một mức
khuếch đại phẳng để về −14 LUFS cho đúng chuẩn nền tảng. Đặt `DENOISE = {}` và
`VOICE_FX = "anull"` (không để chuỗi rỗng — chuỗi lọc sẽ sai cú pháp). Nói rõ
với người dùng thứ duy nhất còn tác động là mức khuếch đại.

**Video có chèn feedback → nhạc ghép SAU cùng bằng `scripts/music_bed.py`** (để
config music = file im cho final.py): nhạc phủ cả đoạn feedback, lặp + nối mềm 2 s nếu
bài ngắn, ducking theo chính tiếng bản dựng, hạ thêm 6 dB trong đoạn feedback. Mức chốt
(lô VID_1): MUSIC_REL −4 + ducking ratio 2 → nhạc thấp hơn giọng 13,7 dB khi nói. Lần
đầu đặt −10 + ratio 3 thì đo ra 22 dB — gần như mất nhạc. Luôn đo hiệu số thật.

## Sound effect

Kho: thư mục `sfx_dir` trong config.json (`--sfx` / `DSV_SFX_DIR`; tên file cần có: xem SKILL.md). Hai lớp:

1. **Tiếng thẻ chữ** — final.py tự gắn: `woosh.MP3` cho thẻ câu nhấn (kho không
   có `swish.MP3`), `pop whoosh.MP3` cho thẻ danh sách và thẻ số. Khi đổi file thì
   phải đổi luôn SFX_TRIM và SFX_NORM (= LUFS đo thật của file), nếu không mức
   tiếng sẽ lệch. Đo: `ffmpeg -i f -af ebur128 -f null -`.
2. **Điểm nhấn** — `scripts/sfx_layer.py` theo `sfx.json`, chạy sau final.py,
   trước evenout.py. Mỗi hiệu ứng tự canh **đỉnh âm** của file vào đúng giây
   chuyển động (đo sẵn, ví dụ `fast whoosh` đỉnh ở 0,37 s, `ding` ở 0,06 s).

Mức đã dùng (giọng sau final.py ~ −15,5 LUFS): whoosh b-roll −30, ding −29,
chuông −31, click −27 LUFS — nghe rõ nhưng không lấn giọng.

Nơi đặt điểm nhấn: số chạy xong (ding), b-roll trượt vào (fast whoosh, **bỏ**
khe nào trùng giây với thẻ chữ vì thẻ đã có tiếng), thẻ cảnh báo đi khám
(chuông nhỏ), dòng kêu gọi nhắn tin (click mouse). Kênh y khoa giữ điềm tĩnh:
không dùng `boring`, `wrong answer`, `tu choi`, `im suprised` — tiếng meme làm
mất uy tín chuyên môn.

