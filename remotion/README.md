# Dự án Remotion: thẻ chữ + băng tên cho skill ds-video-vertical

```bash
npm install
npx remotion still src/index.ts LowerThird thu.png --frame=60   # thử
npx remotion studio                                             # xem / chỉnh trực quan (tuỳ chọn)
```
Đường dẫn thư mục này → `--remotion` của `scripts/newbatch.py` (hoặc khoá "remotion" trong config.json của lô).

Composition (scripts/render_ov.py gọi theo id, render ProRes 4444 có alpha):
- `PhraseV3`: thẻ câu phía trên — Montserrat ExtraBold navy, dòng cuối to, gạch chân vàng bo tròn.
- `ListV3`: thẻ danh sách đánh số (đặt dưới cằm).
- `CountV3`: thẻ số chạy.
- `LowerThird`: băng tên chuyên gia — quả cầu sáng, băng navy vát, tên + chức danh nhiều dòng (ngăn bằng \n).
Đổi màu/phông theo kênh: sửa hằng số đầu mỗi file trong `src/overlays/`.
