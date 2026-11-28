# Footage quay phòng thật (không phông xanh)

Khác với luồng phông xanh ở hai chỗ: không có bước key, và cần một LUT riêng
cho căn phòng đó. Mọi bước còn lại giữ nguyên.

## Kiểm tra khung hình trước

**Xem cờ xoay trước khi kết luận video là ngang hay dọc.**

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height \
  -show_entries stream_side_data=rotation -of default=nw=1 <file>
```

Một file ghi `width=1920 height=1080` kèm `rotation=-90` thực tế phát ra
1080x1920, tức là **đã dọc sẵn**. ffmpeg tự xoay khi giải mã, nên cách chắc
chắn nhất là xuất một khung ra PNG rồi xem kích thước thật của ảnh. Cắt dọc một
file như vậy là phá khung hình.

Nếu footage thật sự ngang 16:9 thì phải hỏi người dùng muốn gì: cắt dọc bám
theo người (mất độ nét vì chỉ còn 608 px bề ngang để phóng lên 1080), hay giữ
ngang.

## Làm LUT cho căn phòng

Đo trước, đừng chỉnh mò. Lấy vài khung rồi đo ba vùng:

- **Vật trắng trong khung** (áo blouse, tường trắng) — cho biết lệch cân bằng
  trắng. Ví dụ đo được R225 G210 B213: thiếu xanh lá, ảnh ám hồng.
- **Da mặt** — cho biết độ sáng và độ ấm.
- **Tường hoặc phông** — cho biết tông chung.

Từ vật trắng suy ra hệ số cân bằng trắng: lấy trung bình ba kênh làm đích rồi
chia. Ví dụ đích 216 thì WB = [216/225, 216/210, 216/213] = [0,960, 1,029, 1,014].

Sửa các hằng số đầu `makelut.py` rồi chạy. Tham số đã dùng cho một phòng khám
(tường xám, áo trắng ám hồng, ảnh hơi bệt):

```
WB = [0.962, 1.028, 1.012]
GAMMA = 0.96        # nâng rất nhẹ, da đã đủ sáng
CONTRAST = 0.16     # cong chữ S vừa phải
SAT = 1.12
SKIN_SAT = 1.02     # da không đẩy thêm, tránh bị cam
BLACK = 0.010
```

LUT tính gamma và độ tương phản trên **luma** rồi áp theo tỉ lệ, nên không lệch
màu. Vùng da được nhận ra theo hue (~25 độ) và được bảo vệ khỏi tăng bão hoà.

Kiểm lại bằng cách đo lại vật trắng sau khi áp LUT — phải về gần trung tính.

## Bước prep

Không có chromakey, chỉ còn:

```
scale=1080:1920:flags=lanczos, setsar=1, lut3d=<lut>.cube,
unsharp=7:7:0.28:7:7:0, unsharp=5:5:0.35:5:5:0, fps=30
```

Nếu nguồn quay ở 25 hình/giây thì đổi về 30 ngay ở bước này cho khớp với các
bước sau.

## Đo cằm

`chin.py` mặc định đo trên file gốc phông xanh. Với phòng thật, trỏ nó vào
`prep/` — nhưng cẩn thận: nền ấm màu gỗ làm mặt nạ da bắt nhầm hậu cảnh. Kiểm
kết quả, giá trị hợp lý thường rơi vào 45-55%. Ra 10-20% là sai, lúc đó đo thủ
công bằng cách xuất một khung rồi nhìn.

**"Hợp lý" chưa chắc đã đúng.** Đã gặp: chin.py ra 47-48% (nằm gọn trong khoảng
hợp lý) nhưng thật ra nó bắt cổ và cổ áo; cằm thật ở ~39%. Luôn kẻ vạch lên khung
hình (drawbox ở các mốc y) rồi nhìn, đừng chỉ đọc con số. Đặt tay vào
chin.json = (y_cằm + 30) / 19.2.

## Làm đẹp nhẹ (tuỳ chọn: sáng da, môi hồng, răng trắng)

Khi người dùng yêu cầu, chạy `scripts/beauty.py` trên bản prep **trước** khi
dựng bản cuối, rồi đổi tên để final.py dùng bản đã làm đẹp:

```bash
python scripts/beauty.py prep/clip1.mp4 look/beauty.png --preview 25,57,140   # xem trước
python scripts/beauty.py prep/clip1.mp4 prep_dep/clip1.mp4                     # ca video
mv prep prep_goc && mv prep_dep prep
```

Mặt nạ lấy từ MediaPipe (model nằm trong `models/`): `selfie_multiclass` tách
da mặt + da người khỏi tường/bàn gỗ cùng tông; `face_landmarker` cho viền môi
trong/ngoài. Răng = điểm **sáng** trong lòng miệng (bỏ lưỡi, khoang tối). Mặt nạ
làm mềm mép và làm mượt theo thời gian để không nhấp nháy.

Mức đã duyệt là tự nhiên (lô MVI_1275): SKIN_LIFT 0.18, SKIN_SAT 0.92,
LIP_SAT 1.14, LIP_HUE −4, LIP_AMT 0.65, TEETH_SAT 0.45, TEETH_VAL 1.07.
**LIP_SAT 1.32 trông như tô son, môi ngả cam** — với nam giới càng lộ. Luôn xem
cận vùng miệng 1:1 trước khi chạy cả video.

Tốc độ ~3 khung/giây trên CPU: video 3 phút mất ~35 phút. Chạy bằng tiến trình
độc lập (Start-Process), đừng để lệnh nền có giới hạn 10 phút giết giữa chừng.

## Video dài

Footage phòng thật hay là video dài 2-4 phút chứ không phải clip 30 giây. Hai
điều chỉnh:

- **Tăng số lần phóng to** (`ZOOM_MAX`) lên 8 thay vì 3. Ba lần phóng trong 160
  giây là quá thưa, nhìn đơn điệu.
- **Nhiều thẻ chữ hơn**, vẫn giữ mật độ một thẻ mỗi 8-10 giây. Đừng để khoảng
  trống 25 giây không có gì xuất hiện.
