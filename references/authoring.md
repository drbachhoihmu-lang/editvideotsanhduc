# Quy ước viết nội dung

Phần này là việc của người dựng, không tự động được. Mục tiêu: xem trên điện
thoại, không bật tiếng, vẫn nắm được ý chính.

## Thẻ chữ (overlays.json)

Mốc thời gian lấy từ `tl.py` — đó là dòng thời gian **sau khi đã cắt và tăng
tốc**, không phải giây trên file gốc.

```json
{"1": [
  {"t": 0.3, "type": "phrase", "text": "CÂU HOOK", "dur": 3.0},
  {"t": 12.3, "type": "list", "title": "TIÊU ĐỀ", "items": ["Ý 1", "Ý 2"], "dur": 6.0},
  {"t": 25.0, "type": "count", "label": "NHÃN", "value": 115, "suffix": " PHÚT", "dur": 3.0}
]}
```

Ba kiểu thẻ:

- **phrase** — một câu nhấn. Dùng cho hook, cho kết luận, cho cảnh báo.
- **list** — danh sách đánh số. Dùng khi người nói liệt kê.
- **count** — số chạy tăng dần. Dùng cho con số đáng nhớ: 115, 140/90, 30 phút.
  Số chạy bắt mắt hơn số đứng yên nên để dành cho con số thật sự quan trọng.

Thêm `"step": "2/4"` khi câu chuyện có các bước đánh số — thanh tiến trình vàng
giúp người xem biết còn bao nhiêu nữa, giữ chân họ ở lại.

**Mật độ.** Khoảng một thẻ cho mỗi 5-6 giây. Clip 30 giây thì 4-5 thẻ, clip
70 giây thì 6-7 thẻ. Dày quá thì rối, thưa quá thì đơn điệu. Không để thẻ nào
chồng lên thẻ kế tiếp — kiểm bằng cách so `t + dur` với `t` của thẻ sau.

**Kiểu thẻ phía trên (bắt buộc, người dùng chốt 10/2026):** Montserrat ExtraBold,
navy #051B3A, dòng cuối TO HƠN các dòng trên (≈1/0,72), gạch chân vàng #FFC107 bo
tròn dưới dòng cuối, nền trắng bo góc. Đã cài trong PhraseV3 (Remotion) — thẻ tự đo bề
ngang sau khi tải phông và tự thu cỡ, không cần chỉnh PHRASE_PX. Viết câu sao cho
**dòng cuối là phần cần nhấn** (vnwrap chia đôi câu; ý quan trọng nên nằm nửa sau).

**Chữ viết hoa toàn bộ, ngắn gọn.** Thẻ phrase nên dưới 40 ký tự. Dài hơn thì
tự xuống hai dòng, cỡ chữ nhỏ lại, khó đọc trên điện thoại.

## Khe b-roll (slots.json)

```json
{"1": [[0.3, 8.2], [12.5, 17.0]]}
```

Khoảng 30% thời lượng là b-roll, chia thành 4-6 khe mỗi clip. Mỗi khe 3-8 giây;
ngắn hơn 2,5 giây thì hiệu ứng trượt vào trượt ra chiếm gần hết, trông giật.

**Không che những lúc người nói đang làm mẫu.** Nếu trong lời có "cô chú xem
tôi làm mẫu" hay "làm theo tôi" thì đoạn đó phải thấy mặt người nói.

## Prompt b-roll

Gửi người dùng dưới dạng **văn bản thuần, mỗi dòng một clip, đúng thứ tự khe**,
dán thẳng trong khung chat để họ copy. Không đánh số, không bảng, không giải
thích xen giữa — họ dán cả khối vào công cụ tạo video.

Mỗi dòng gồm: mô tả cảnh + (mệnh đề tuổi nếu có người) + đuôi cố định.

```
<mô tả cảnh>, the person is middle-aged, around 45-55 years old, not elderly,
no grey hair, Vietnamese setting, warm natural light, soft realistic lighting,
documentary style, shallow depth of field, calm and respectful tone,
no text overlays, no captions
```

Cảnh không có người thì bỏ mệnh đề tuổi. Cảnh cận bàn tay vẫn phải ghi tuổi,
kèm "smooth skin on the hands, no wrinkles" — nếu không thì ra tay cụ già.

Lưu bản sao vào `<deliver>/broll/PROMPT-FLOW-COPY.txt`.

### Prompt cho dải bối cảnh 1/3 trên (strips.json — references/ads-style.md)
Viết thành một khối riêng, tiêu đề `=== DẢI TRÊN — VIDEO N ===`, mỗi dòng một danh từ được minh hoạ, theo
thứ tự xuất hiện. Thêm vào đuôi cố định: `wide 16:9 framing, subject centered, clean uncluttered
background, 3 seconds`. Nên là ảnh/cảnh vật, đồ vật, triệu chứng (bàn tay ôm ngực, đĩa thức ăn, gói thuốc,
dược liệu, mô hình dạ dày 3D…) hơn là cảnh người đi lại. Danh sách → mỗi ý một dòng (0,8–1,7 s mỗi ảnh khi dựng).
Clip dọc vẫn dùng được: final.py cắt dải ở 30 % chiều cao (`"focus"` 0–1 để chỉnh từng clip).
KHÔNG viết prompt giả làm "bệnh nhân thật của bác sĩ" — chỗ đó cần cảnh thật từ người dùng.

## Thumbnail (thumbs.json)

```json
{"1": [35.0, "Mang theo thứ này khi đi tái khám huyết áp"]}
```

Số là giây lấy hình trên bản **đã chỉnh màu, chưa có phụ đề**. Chọn lúc mặt
người nói rõ, biểu cảm tự nhiên, không đang há miệng kỳ cục.

Tiêu đề 6-10 chữ, là câu hỏi hoặc lời cảnh báo, không phải tên chủ đề. "Mặt đỏ
có phải huyết áp đang lên?" tốt hơn "Về huyết áp và sắc mặt".

## Tiêu đề và hashtag đăng bài

Lưu vào `<deliver>/TITLE-HASHTAG.txt`, mỗi clip một khối:

```
CLIP 1
<Tiêu đề: một câu, có thể kèm 1 emoji cuối>
<2-3 câu tóm tắt nội dung, nêu đúng những ý người nói đã nói>
<Nếu có quà tặng hay kêu gọi bình luận thì nhắc lại ở đây>
#duocsiquang #chude1 #chude2 #chude3
```

**4 hashtag cho mỗi bài**, tập trung, không rải. Một cái cố định cho kênh, ba
cái bám chủ đề clip.

Tiêu đề nên bắt đúng chỗ người xem thấy mình trong đó: thói quen họ đang làm,
nỗi lo họ đang có, hoặc một con số bất ngờ. Tránh hứa chữa khỏi bệnh.

**Luôn kiểm lại nội dung tóm tắt so với lời nói thật trong clip.** Không thêm
lợi ích mà người nói không nêu — đây là nội dung sức khoẻ, viết quá tay là hại
người xem và hại kênh.

## Nhắc việc cho người dùng

Khi trong clip có hứa tặng tài liệu ("bình luận chữ thực đơn để nhận..."), nhắc
người dùng chuẩn bị tài liệu đó trước khi đăng. Dễ quên, mà quên thì người xem
bình luận rồi không nhận được gì.

Khi clip gắn với một ngày kỷ niệm (Ngày Tim mạch Thế giới 29/9, Ngày Đột quỵ
Thế giới 29/10, Ngày Đái tháo đường Thế giới 14/11, Trung thu...), ghi rõ ngày
nên đăng ngay cạnh tiêu đề trong TITLE-HASHTAG.txt.
