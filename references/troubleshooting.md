# Danh mục lỗi đã gặp thật

Mỗi mục: **triệu chứng** -> nguyên nhân thật -> cách sửa. Những lỗi này đều đã
làm hỏng ít nhất một lô giao cho khách, nên đáng đọc trước khi tự chẩn đoán.

## Mục lục
1. Tách nền
2. Chữ trên màn hình
3. Đo khớp hình tiếng
4. Cắt và phụ đề
5. B-roll
6. Âm thanh
7. Những chỗ dễ sập của pipeline

---

## 1. Tách nền

**Mặt xanh lè, tóc bạc màu.** Khử ám xanh (despill) để quá mạnh (mix 0.9). Nó
kéo cả tóc về xám mà da vẫn ám xanh. Dùng despill mix=0.5 rồi **cân tông da
riêng cho từng clip** (calib.py): đo tông da thật trên khung đã key (lấy mẫu
chỗ alpha > 200; đừng ghép lên nền hồng rồi đo — cách đó cho ra khung hồng
toàn bộ), so với một tông da tham chiếu rồi ra hệ số colorchannelmixer.

**Viền tối quanh người, trông như dán hình cắt rời.** Mép mặt nạ còn một dải
pixel xanh bị tối đi. Xử lý trên kênh alpha, không phải trên màu: tách alpha
ra, lọc median, làm phép "mở" (erosion rồi dilation), **dư một lần erosion** để
ăn hết viền, rồi gblur làm mềm mép. Công thức đang dùng:
median=radius=4 + erosion x5 + dilation x4 + gblur=sigma=0.80.

**Đốm đen lấm tấm rải khắp nền.** Tấm phông xanh có vết bẩn màu nâu — không
phải màu xanh nên chromakey giữ lại. Phép "mở" ở trên xoá được các mảng nhỏ.
Vết to hơn thì tăng số vòng erosion/dilation, nhưng giữ cân bằng để không ăn tóc.

**alphaextract báo "could not choose their formats".** Sau chromakey, luồng ra
là yuva420p. Phải chèn format=rgba ngay sau chromakey rồi mới split và
alphaextract, và format=gray ở cuối chuỗi xử lý alpha.

**Ghép thử một khung ra toàn ảnh nền, không thấy người.** Khi lấy khung bằng
-ss thì mốc thời gian của luồng video khác 0, còn ảnh nền -loop 1 bắt đầu từ 0,
nên overlay chưa ghép. Thêm setpts=PTS-STARTPTS sau khi đọc video.

**Clip quay ra nhỏ hơn 1080.** Phóng lên 1080x1920 **trước khi** key. Các bước
làm sạch mặt nạ tính bằng pixel, chạy trên khung 576 hay 720 thì ăn nhiều gấp
rưỡi đến gấp đôi so với dự tính. Dù vậy vẫn phải nói với người dùng là clip đó
mềm hơn hẳn — cắt 1:1 hai khuôn mặt cạnh nhau cho họ thấy.

---

## 2. Chữ trên màn hình

**Thẻ danh sách che miệng người nói.** Đừng đặt thẻ ở vị trí cố định. Đo cằm
từng clip (chin.py) rồi đặt mép trên thẻ ngay dưới đó, đồng thời tự thu nhỏ cỡ
chữ mục cho tới khi thẻ lọt giữa cằm và phụ đề.

**chin.py trả về vị trí vô lý (ví dụ 10% hay 18%).** Hai nguyên nhân:

- Đo trên bản đã ghép nền **ấm màu gỗ** -> mặt nạ "da" bắt nhầm cả hậu cảnh.
  Đo trên **file gốc phông xanh**, ở đó da và nền khác nhau rõ ràng.
- Khung gốc nhỏ hơn 1080x1920 -> toạ độ chia cho 1920 thành sai. Ép
  scale=1080:1920 trước khi đo.

**Chữ bị cắt mất chữ cuối.** Hai kiểu, phân biệt bằng bề ngang thẻ đo được:

- Thẻ **tràn ra ngoài khung 1080** -> hạ giới hạn bề ngang chữ.
- Thẻ **phình tới mức tối đa (~1004 px) và chữ tràn ra khỏi thẻ** -> cũng hạ
  giới hạn, nhưng ovcheck.py phải bắt bằng cách so bề ngang với ngưỡng 1000 px;
  kiểm "có chạm mép khung không" sẽ không thấy gì.

**Vì sao giới hạn là 720 chứ không phải 844.** Hàm ước lượng bề ngang chữ tiếng
Việt (vnwrap.text_px) đo hụt khoảng 11%. Đã hiệu chỉnh bằng 15 thẻ render thật:
bề ngang thật = 1,11 x ước lượng + 158, sai lệch lớn nhất 36 px. Từ đó suy ra
ngưỡng an toàn. Đổi font hoặc đổi padding của thẻ thì phải hiệu chỉnh lại:
render vài thẻ, đo bề ngang alpha, khớp lại đường thẳng.

**Câu ngắt dòng lệch hẳn về một bên.** vnwrap phạt nặng việc kết dòng ở nửa đầu
một từ ghép (danh sách BINDERS). Đôi khi phạt nhầm — ví dụ "sai" nằm trong
BINDERS vì "sai lầm", nên "LÀM THẾ LÀ SAI VÀ NGUY HIỂM" bị chẻ thành
"LÀM THẾ | LÀ SAI VÀ NGUY HIỂM". Cách rẻ nhất là **đổi câu chữ** (thêm dấu
phẩy: "LÀM THẾ LÀ SAI, RẤT NGUY HIỂM") thay vì sửa BINDERS dùng chung.

---

## 3. Đo khớp hình tiếng

**Đừng tin một con số đo đơn lẻ.** remeasure_dense.py in kèm số điểm mẫu và sai
số chuẩn. Quy tắc đọc:

- Dưới ~8 điểm, hoặc sai số chuẩn > 50 ms -> **số rác**, bỏ đi.
- Đã gặp: báo -283 ms với 2 điểm (sai số 198 ms) và -163 ms với 5 điểm (sai số
  154 ms). Cả hai thực tế đều chỉ lệch dưới 20 ms.

**Cách lấy thêm điểm mẫu.** Phép đo chỉ cắt vùng mặt phía trên cằm
(CROP = crop=520:400:280:540), nên thẻ chữ ở dưới **không ảnh hưởng**. Né toàn
bộ khoảng có thẻ là tự vứt đi phần lớn mẫu — với clip ngắn 25 giây chỉ còn 3-5
điểm. Chỉ cần né 0,35 giây lúc thẻ bay vào, và lấy mẫu mỗi 0,35 giây.

**Kiểm tra chéo khi nghi ngờ.** Chạy subcheck.py trước và sau khi ghép b-roll.
Phụ đề cháy vào hình nên nếu hình xê dịch so với tiếng thì con số này đổi theo.
Hai lần đo chênh nhau vài ms nghĩa là hình không hề xê dịch, và con số đo mặt
kia là nhiễu.

**Bù dưới một khung không có tác dụng.** Nhánh "hình đi trước" bù bằng cách
nhân bản khung đầu (tpad), mà một khung ở 30fps là 33 ms. Đặt avdelay = -16 thì
làm tròn thành 0, đo lại vẫn y nguyên. Nhánh "hình đi sau" trễ âm thanh bằng
adelay, chính xác tới mili giây.

**Giá trị trong avdelay.json chính là con số script in ra**, không đổi dấu.

**Clip ngắn (8–15 s) đo ra 0–1 điểm.** Phép đo so vùng miệng–cằm
(CROP y 540–940); thẻ danh sách ở 41,5% nằm đè đúng vùng đó, cộng thêm lần
phóng to, nên gần như mọi khung bị loại. Cách làm (lô MVI_1244-1246): dựng
**bản dò** bằng chính final.build nhưng tắt thẻ chữ (`final.OV` trỏ tới thư mục
rỗng — thẻ chỉ là lớp phủ, không đổi thời gian), rồi gọi avsync.run trực tiếp
với bước 0,07 s. Clip 3 ra +36 ms / 17 điểm → avdelay −36 → đo lại +1 ms. Lưu ý:
cùng đường xử lý, clip 2 chỉ +19 ms — mỗi file nguồn có thể lệch khác nhau,
không suy từ clip này sang clip kia.

---

## 4. Cắt và phụ đề

**Mất tiếng đầu câu.** Mốc bắt đầu từ của Whisper thường trễ 0,3-0,5 giây so
với âm thật. Phải tinh chỉnh biên theo năng lượng (refine_keeps trong build.py)
chứ không cắt thẳng theo mốc Whisper.

**Một clip không cắt được đoạn nào (0 cuts).** Nền mic ồn (-44 dB) làm mọi
khung đều trông như có tiếng nói. Ngưỡng phải tính theo nền thật của từng clip,
không dùng hằng số: lấy phân vị 95 và phân vị 10 của mức dB rồi suy ra.

**Phụ đề chạy chậm hơn giọng cả 0,75 giây và mất đuôi câu.** Một số file .mov
giữ start_time khác 0 trong container; aselect cắt theo mốc đó nên lệch so với
mốc phiên âm. Luôn đặt asetpts=PTS-STARTPTS **trước** aselect.

**Whisper bịa câu kết.** Hay bịa "đừng quên like share và đăng ký kênh",
"hẹn gặp lại các bạn" ở cuối file hoặc trên đoạn im lặng. clean.py loại bỏ
segment có quá nửa số từ dài 0 giây. Khi nhận lại một đoạn để kiểm tra, nếu kết
quả là câu outro kiểu YouTube thì đó là bịa — đừng tin.

---

## 5. B-roll

**BR_LEN phải bằng độ dài thật của clip b-roll.** Hệ số tua tính từ hằng số
này. Nguồn 8 giây mà để BR_LEN = 10 thì khe dài hơn 8 giây sẽ hụt hình ở cuối.
Kiểm ffprobe một file rồi đặt lại trong config.json.

**Clip b-roll có nhiều cảnh.** Công cụ tạo video hay ghép 2-3 cảnh trong một
clip. Nếu cảnh đầu đúng ý còn cảnh sau lạc đề, khe ngắn hơn cảnh đầu thì tự
nhiên không dùng tới phần sau. Nếu không, cắt bớt bằng mục trim trong map.json.

**Nhân vật già hơn yêu cầu.** Prompt ghi 45-55 nhưng công cụ hay cho ra 65-75,
nhất là ở cảnh cận bàn tay. Siết prompt: nói rõ tuổi hai lần, thêm "smooth skin
on the hands, no wrinkles, definitely not an old person", và với cảnh cận thì
yêu cầu "no face" để tránh lộ tuổi. Vẫn phải xem lại từng clip và báo cho người
dùng cái nào lệch.

**Không chèn tiếng whoosh b-roll khi chưa có b-roll.** sfx.json gắn whoosh
theo khe; nếu file b-roll chưa về thì final không có cảnh trượt vào mà vẫn nghe
tiếng vút. Để riêng `sfx_cho_broll.json`, chỉ đổi tên thành sfx.json khi b-roll
đã ghép.

**Luôn soi b-roll trước khi render.** Lấy 2-3 khung mỗi clip ghép thành bảng.
Việc này bắt được: nhầm nội dung, nhân vật sai tuổi, chữ hay logo lọt vào
khung, cảnh thừa.

---

## 6. Âm thanh

Xem audio.md. Hai cái bẫy lớn nhất:

**Bộ nén chỉnh cho nguồn thu nhỏ sẽ phá nguồn thu to.** Ngưỡng -24 dB tỉ số 3:1
hợp với file thu ở -33 LUFS. Đưa file thu sẵn ở -18 LUFS vào thì nó ép giọng
xuống sát tiếng ồn: khoảng cách giọng trên ồn từ 7 dB còn 1,4 dB, nghe như
tiếng phòng trào lên mỗi lần ngắt câu.

**afftdn đoán mò tiếng ồn.** Để mạnh thì nó ăn mất 8,6 dB ở dải 2,5-6 kHz, tức
là nuốt phụ âm. Nếu có mẫu phòng im (kể cả đoạn nghỉ giữa hai lần quay), dùng
denoise.py — trừ phổ với mẫu thật, hiệu quả hơn hẳn mà không đụng dải tiếng nói.

---

## 7. Những chỗ dễ sập của pipeline

**Lỗi bị nuốt mất.** Chạy kiểu "python final.py | tail -5" sẽ nuốt mã thoát,
bước sau chạy tiếp trên file cũ và giao nhầm bản hỏng. Luôn bật pipefail và ghi
log ra file. Đã mất một lô vì chuyện này: KeyError giữa chừng, hai clip đầu
lệch tiếng nặng mà vẫn giao đi.

**zoompan tua lại thời gian.** Nó sinh khung theo nhịp riêng, làm clip dài thêm
khoảng 10% và lệch tiếng cả giây. Đặt fps=30 **trước** zoompan.

**crop động không chạy được** ("Changing video frame properties on the fly").
Muốn phóng to dần thì dùng zoompan, không dùng crop với biểu thức theo t.

**File .mov có cờ xoay.** Có file ghi 1920x1080 nhưng kèm rotation=-90, thực tế
phát ra là 1080x1920 — đã là dọc sẵn. Kiểm bằng
ffprobe -show_entries stream_side_data=rotation và xem kích thước PNG xuất ra,
đừng tin mỗi width và height. Cắt dọc một file như vậy là phá khung hình.

## 8. Thumbnail

**Xem TOÀN KHUNG, không chỉ vùng mặt.** Khung trước khi bắt đầu nói thường đẹp
nhất (miệng khép, nhìn ống kính), nhưng đó cũng là lúc người quay còn chỉnh
máy: đã gặp bàn tay mờ lọt góc dưới. Chọn khung bằng điểm mốc mặt (miệng khép,
mắt mở, nhìn thẳng) rồi xem nguyên khung 9:16 trước khi chốt.

**Tiêu đề không được tách từ ghép.** thumbs.wrap chia 1–3 dòng cân đối theo
BINDERS (chung với vnwrap); nếu ở cỡ chữ lớn buộc phải tách thì fit tự thu nhỏ
cỡ chữ (đã gặp "TRÀO NGƯỢC DẠ / DÀY", "THUỐC DÂN / GIAN" với cách nhồi chữ cũ).


## 9. Chèn feedback khách hàng

**Cắt theo khoảng lặng thật, không theo mốc transcript.** Mốc "hết câu" của
Whisper lệch 0,1–0,4 s; cắt thẳng vào đó đã từng rơi giữa chữ ("phía").
feedback_insert.pause_cuts tìm khoảng lặng gần mốc nhất (năng lượng 20 ms,
ngưỡng median−8 dB, ≥ 80 ms; phòng có vang lặng chỉ ~ −26..−31 dB nên ngưỡng
median−12 bỏ sót), đặt chuyển cảnh 0,25 s nằm trong khoảng lặng, và tắt tiếng
chính ngoài khoảng lặng (fade 30 ms) để khoảng lặng ngắn hơn 0,25 s cũng không
lộ đầu chữ kế tiếp hay lặp đuôi câu trước.

**Thẻ chữ mở ý sau đoạn chèn phải bắt đầu ≥ điểm cắt ra + 0,05 s.** Nếu bắt đầu
trước, thẻ lóe lên trong cảnh trượt đi rồi biến mất, sau đoạn feedback mới hiện
lại. Script in "CANH BAO" kèm thời điểm nên dời tới; dời thẻ trong overlays.json,
dời theo tiếng tick của thẻ trong sfx.json, render lại thẻ rồi dựng lại.

**Phụ đề câu sau hiện sớm trước đoạn chèn.** Whisper đặt chữ đầu câu sau ngay
sau chữ cuối câu trước (sớm 0,3–0,5 s), nên dòng mới hiện trong khoảng lặng rồi
cảnh mới trượt sang feedback. Đã gặp ở 6/7 điểm chèn của lô VID_234. Chạy
sub_hold.py trước lần final.py cuối: chữ bị hiện sớm được dời ra sau điểm cắt
(mỗi chữ ≥ 0,12 s, các chữ sau dồn theo). Không được xóa chữ đó: đã kiểm bằng
cách nghe tách đoạn, "VÀ nếu…" nằm SAU khoảng lặng dù Whisper xếp nó trước.

**SRT giao kèm phải theo bản đã chèn.** srt.py xuất theo bản chưa chèn → sau đoạn
chèn đầu, phụ đề lệch đúng bằng độ dài feedback (~10 s). Dùng srt_fb.py.

