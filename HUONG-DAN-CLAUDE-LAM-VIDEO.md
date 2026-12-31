# Hướng dẫn cho Claude: lấy video từ ứng dụng, làm phần cuối, giao lên Drive

File này viết cho một Claude (Claude Code / ứng dụng Claude desktop) chưa biết gì về dự án. Đọc hết một lượt rồi làm theo thứ tự.
Người dùng thường nói: *"làm các video đang chờ Claude"*, *"app dựng xong rồi, lấy lên edit đi"*, *"giao lên Drive đi"*.

## Tóm tắt

| Bước | Ai làm | Kết quả |
|---|---|---|
| 1. Dựng bản thô | Ứng dụng | đã cắt, chỉnh màu, cảnh minh hoạ, tiêu đề, nhạc; **chưa có phụ đề, chưa có tiếng hiệu ứng** |
| 2. Lấy việc | Claude hỏi ứng dụng | danh sách video đang chờ + đường dẫn file |
| 3. Đọc, viết file thẻ | Claude | `claude_the_c<n>.json`: thẻ gì, chữ gì, bật lúc nào |
| 4. Dựng | `scripts/claude_dung.py` trên máy này | `giao/claude/clip<n>.mp4` |
| 5. Kiểm tra | `scripts/claude_xem.py` + Claude xem ảnh | đạt / phải sửa |
| 6. Người dùng duyệt | nút **▶ Bản Claude** trong ứng dụng | đồng ý giao |
| 7. Giao | Claude báo `xong` | ứng dụng tự tải lên Drive và ghi Sheet |

Claude chỉ nghĩ và viết file thẻ. Phần dựng hình chạy trên **chính máy có ứng dụng**, vì video nằm ở đó, không nằm trên GitHub.

## Luật phải giữ

- **Báo `xong` = tải lên Drive và ghi Sheet ngay lập tức.** Chỉ gọi khi người dùng đã đồng ý giao.
- Không tự tải file lên Drive bằng cách khác, không giao bản thô.
- Làm một video trước cho người dùng xem. Họ ưng mới làm các video còn lại.
- Dựng **từng video một**; script đã tự chừa khoảng 40 % CPU cho người dùng.
- Chữ trên thẻ lấy từ lời thạc sĩ nói, ngắn. Không thêm lời hứa sức khỏe. Không làm băng tên.
- Không sửa độ dài video, giữ 30 khung/giây.
- Nói với người dùng bằng tiếng Việt, ngắn, dễ hiểu; không mở cửa sổ dòng lệnh trên màn hình của họ.

## 0. Chuẩn bị máy (một lần)

Máy đã dùng được ứng dụng thì bỏ qua mục này. Máy mới: làm theo `SETUP.md`, rồi `HUONG-DAN-GOOGLE.md` (đăng nhập Google là việc của
người dùng, Claude không nhập mật khẩu). Tối thiểu cần ffmpeg bản full, Python 3.10+ (`pip install -r requirements.txt`), Node.js 18+
(`npm install` trong thư mục `remotion`).

```bash
python scripts/kiemtra.py remotion sfx-anhduc   # phần mềm
python scripts/gf.py                            # "ok": true = đã đăng nhập Google
```

Mọi lệnh trong file này chạy ở **thư mục gốc của dự án**, viết cho Git Bash.
Video nằm ở `du-lieu/video/<lo>`; máy nào đổi chỗ dữ liệu thì lấy đường dẫn thật ở `moc_canh` / `video` của bước 1.

Ô **Claude làm** (cạnh chỗ dán link ở mục Video) phải được tick **trước khi** video bắt đầu dựng. Video dựng lúc chưa tick là video
thường: đã có phụ đề sẵn và không hiện trong danh sách chờ.

## 1. Lấy danh sách video đang chờ

Ứng dụng phải đang mở (biểu tượng "Dựng video Anh Đức" trên Desktop, máy chủ ở cổng 8770). Không kết nối được thì nhờ người dùng mở.

```bash
curl -s -X POST -d '{}' http://127.0.0.1:8770/api/claude_ds
```

Mỗi mục trong `ds`:

| Trường | Là gì |
|---|---|
| `lo`, `n` | tên video (vd `MVI_4113-2`) và số thứ tự, thường là `1` |
| `tt` | `cho` = chưa ai lấy, `lay` = Claude đang làm dở |
| `video` | bản thô |
| `phu_de` | lời nói `.srt`, đã soát chính tả, khớp giờ với bản thô |
| `moc_canh` | file chữ: từng cảnh minh hoạ bắt đầu / hết lúc nào, cảnh gì |
| `tep_ra` | nơi đặt video làm xong |

Danh sách rỗng = không có video nào chờ (chưa dựng xong, hoặc ô Claude làm chưa tick).

## 2. Báo đã lấy

```bash
curl -s -X POST -d '{"lo":"MVI_4113-2","n":"1","hanh":"lay"}' http://127.0.0.1:8770/api/claude_muc
```

Nếu sau đó người dùng dựng lại hoặc sửa màu, video quay về `cho`: phải báo `lay` lại và làm từ bản mới.

## 3. Viết file thẻ

Đọc hết `phu_de`, đọc `moc_canh`, trích vài khung hình của từng cảnh để biết cảnh đang chiếu gì. Rồi ghi
`du-lieu/video/<lo>/lam-viec/claude_the_c<n>.json`:

```json
{"canh": [["Ăn uống rất giữ gìn", "bat"], ["Trục não – ruột", "nao"]],
 "the": [
  {"kieu":"dan","t":4.3,"khi":"đau dạ dày","dai":1.75,"chu":"Đau dạ dày","icon":"da_day","ben":"trai"},
  {"kieu":"y","t":17.0,"khi":"vội cắt bỏ","dai":3.2,"chu":"Khoan vội cắt bỏ thêm món nào","icon":"bat"},
  {"kieu":"noi","t":56.7,"khi":"càng lo thì","dai":4.5,"a":["nao","Càng lo"],"b":["da_day","Bụng càng khó chịu"],"vong":true},
  {"kieu":"dung_sai","t":61.5,"khi":"chúng ta tự ép","dai":4.5,"sai":"Ép mình hết lo ngay","dung":"Tập vài bước nhỏ","tre":2.2},
  {"kieu":"buoc","t":79.0,"khi":"viết ra giấy","dai":4.0,"so":2,"tong":3,"chu":"Viết ra giấy điều đang lo","icon":"but"},
  {"kieu":"follow","t":134.5,"dai":5.5}
 ]}
```

**`canh`**: đúng số cảnh và đúng thứ tự trong `moc_canh`; mỗi cảnh một tên ngắn (khoảng 3–6 chữ) và một icon.

**`the`**: mỗi thẻ có `t` (giây ước chừng), `dai` (dài bao lâu), `kieu`, và nên có `khi`.
`khi` = 2–4 chữ thạc sĩ nói **liền nhau, chép đúng như trong phụ đề**; máy dò chỗ đó trong khoảng 8 giây quanh `t` để thẻ bật đúng lúc.

| `kieu` | Dùng khi | Trường riêng | `dai` hay dùng |
|---|---|---|---|
| `dan` | nhãn cạnh đầu, chỉ lúc thạc sĩ đang ngồi nói (không đè cảnh) | `chu` (`\|` xuống dòng), `icon`, `ben` `trai`/`phai`, `do` `true` = màu đỏ | 1,5–2,2 |
| `y` | một ý | `chu`, `icon` | 2,5–3,2 |
| `buoc` | bước / nguyên nhân thứ mấy | `so`, `tong`, `chu`, `icon` | 3–4 |
| `canh_bao` | dấu hiệu cần đi khám | `chu`, `icon` (không bắt buộc) | 4 |
| `dung_sai` | nên / không nên | `sai`, `dung` (mỗi vế ≤ 26 chữ cái), `tre` = giây hiện vế sau | 4–4,5 |
| `noi` | hai thứ gắn với nhau | `a`, `b` = `[icon, chữ]`; `vong` `true` = vòng luẩn quẩn | 4,5–5 |
| `day` | 2–4 biểu tượng lần lượt | `muc` = `[[icon, chữ, "khi"], …]` | đến mục cuối + 1,7 |
| `so` | con số | `so`, `duoi` (đơn vị), `nhan`, `icon` (không bắt buộc) | 3,4–4 |
| `binh_luan` | mời bình luận | `go` (chữ tự gõ), `chu`, `icon` | 5 |
| `follow`, `like` | mời theo dõi / thả tim | không có | 5–5,5 |

Icon: `da_day nao dien_thoai tat_dien_thoai gio but trang tim canh_bao dong_ho di_bo coc ly lua bat thuoc kham nguoi nha giuong giay
lich hoi la ca chuoi khuan x v` (hình vẽ ở `remotion/src/claude/Icon.tsx`). Viết sai tên icon thì máy không báo lỗi mà vẽ hình trái tim.

Cách làm người dùng đã duyệt (video mẫu 4113, 2 phút 20 giây có 27 thẻ và 6 cảnh):

- Cứ 4–6 giây có một hiệu ứng, **đổi kiểu liên tục**; không dùng một kiểu nhiều lần liền.
- Đầu video đang có khung tiêu đề (xem mục THẺ CHỮ trong `moc_canh`): chờ tiêu đề hết rồi mới đặt thẻ trên cao.
- `binh_luan`, `follow`, `like` nằm ở nửa dưới, cùng vùng với nhãn tên cảnh: đừng đặt trùng lúc cảnh đang hiện nhãn.
- Kết video: bộ thực đơn / quà tặng → `binh_luan` → `follow`, theo đúng lời thạc sĩ mời.

## 4. Dựng

```bash
V=du-lieu/video/MVI_4113-2
python scripts/claude_dung.py $V 1 $V/lam-viec/claude_the_c1.json --chi-lop   # thử giờ, vài giây, chưa dựng
python scripts/claude_dung.py $V 1 $V/lam-viec/claude_the_c1.json             # dựng thật
```

Dựng thật mất khoảng 5 phút cho video 2 phút 20 giây (khoảng 1 phút nếu lớp hiệu ứng không đổi), nên chạy nền.
Script tự lo: phụ đề, tiếng ở mọi cảnh và mọi thẻ, dải chuyển cảnh, sửa tên Tazoki và chữ lặp trong phụ đề, nén hình.
Xong là ứng dụng hiện nút **▶ Bản Claude**; lúc này **chưa có gì gửi lên Drive**.

| Script báo | Sửa |
|---|---|
| `Không thấy cụm '…' quanh … s` | chép lại `khi` đúng từng chữ trong phụ đề, hoặc chỉnh `t` |
| `Thẻ … chồng thẻ trước` | rút `dai` của thẻ trước, hoặc bỏ bớt một thẻ |
| `Nhãn '…' đè cảnh …` | dời thẻ `dan` ra ngoài khoảng cảnh, hoặc đổi sang kiểu `y` |
| `Chữ quá dài cho thẻ` | viết ngắn lại |
| `không thay được … (đang mở xem?)` | đóng video đang xem trong ứng dụng rồi chạy lại |

## 5. Kiểm tra trước khi đưa người dùng

```bash
python scripts/claude_xem.py $V 1
```

Lệnh này đo độ dài, hệ màu, âm lượng, tiếng ở từng cảnh (phải ĐẠT hết), và ghép ảnh các thẻ vào
`lam-viec/claude_ov/xem_c1_1.jpg`, `_2.jpg`… **Mở từng ảnh ra xem**: thẻ che mặt, chữ tràn khung, thẻ đè phụ đề hay đè nhãn cảnh,
sai chính tả. Hỏng thì sửa file thẻ rồi dựng lại. Tiếng chỉ mới được đo, chưa ai nghe: nói rõ điều đó với người dùng.

Rồi báo người dùng bấm **▶ Bản Claude** để xem, và hỏi có giao lên Drive không.

## 6. Giao lên Drive (chỉ khi người dùng đồng ý)

```bash
curl -s -X POST -d '{"lo":"MVI_4113-2","n":"1","hanh":"xong"}' http://127.0.0.1:8770/api/claude_muc
```

Phải trả về "Đang gửi lên Drive." Ứng dụng tự: đặt tên file `<mã video> - <tiêu đề>.mp4`, tải lên thư mục ngày trên Drive, ghi một dòng
vào Sheet (tiêu đề, link gốc, link video, ngày). Có nhiều video thì giao **lần lượt**, xong video này mới tới video kia.

Biết đã xong khi có đủ:

- `du-lieu/video/<lo>/lam-viec/kiemtra/da_giao_drive.txt` có số `n`
- `kiemtra/giao_drive.json` có `link` của video, `kiemtra/sheet_hang.json` có số dòng Sheet
- nhật ký việc giao: `viec["giao:<lo>"]` trong `http://127.0.0.1:8770/api/state`, dòng cuối "ĐÃ GIAO clip…"

| Ứng dụng báo | Nghĩa là |
|---|---|
| "có bản dựng mới mà Claude chưa lấy" | bản thô đã đổi: báo `lay`, dựng lại từ bước 4 |
| "Không thấy video của Claude" | chưa dựng xong, hoặc đặt sai chỗ (`tep_ra`) |
| "Chưa đăng nhập Google" | nhờ người dùng vào Cài đặt → Đăng nhập Google, rồi gọi `xong` lại |
| "chưa dựng xong hoặc không phải video để Claude làm" | sai tên video, hoặc video dựng lúc chưa tick ô |

**Sửa lại video đã giao:** báo `lay`, dựng lại, kiểm tra, hỏi người dùng, báo `xong`. Bản mới đè lên đúng file cũ (giữ link) **nếu tiêu đề
không đổi**. Drive tìm file theo tên: đổi `title.text` trong `lam-viec/bt/clip<n>.json` sẽ sinh ra file thứ hai và dòng Sheet thứ hai.
Video đã đăng lên mạng thì bài đăng vẫn là bản cũ.

**Dọn máy:** chỉ người dùng bấm nút 🗑 Dọn, Claude không tự xoá thư mục video. Dọn rồi thì muốn sửa phải lấy lại từ Thùng rác hoặc dựng lại.

## Mã nguồn liên quan

`scripts/claude_lam.py` (trạng thái, file mốc) · `scripts/claude_dung.py` (dựng) · `scripts/claude_xem.py` (kiểm tra) ·
`scripts/phu_de_sach.py` (dọn phụ đề) · `scripts/giao_drive.py` (tải Drive, ghi Sheet) · `remotion/src/claude/` (hình các thẻ) ·
`app/app.py`: `api_claude_ds`, `api_claude_muc`
