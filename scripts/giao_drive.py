# -*- coding: utf-8 -*-
"""Giao MỘT video đã dựng của kênh Thạc sĩ Anh Đức (thay cách tải qua Chrome): đổi tên "<mã video gốc> - <tiêu đề>.mp4" (hang_doi.ma_nguon: số MVI hoặc 8 ký tự đầu của clip điện thoại) trong
<deliver>/final, tải lên thư mục con của "EDIT VIDEO THS ANH ĐỨC AI 2026" bằng đăng nhập Google của Ghép video Flow, ghi một
dòng vào Sheet DANH SÁCH VIDEO oke (tab THẠC SĨ ANH ĐỨC: B tiêu đề, C video gốc, E video edit, G người edit, H ngày up,
I ghi chú), rồi cập nhật ba file bảng theo dõi đọc: kiemtra/da_giao_drive.txt, sheet_hang.json, giao_drive.json.
Chạy lại cho cùng video (dựng lại rồi giao lại): đè lên đúng file Drive cũ (giữ link); dòng Sheet tìm theo id file ở cột VIDEO EDIT
và chỉ sửa tiêu đề + link (giữ ngày up, ghi chú, link gốc) — không sinh bản trùng, không ghi nhầm dòng người khác vừa thêm.
Dùng: DSV_BATCH=<lô> PYGF giao_drive.py N --thu-muc "20/11/2026" --ghi-chu "[17 vid]20/11/2026" [--xem]
  --thu-muc = tên thư mục con trên Drive (ngày của thư mục video gốc; chưa có thì tạo)
  --ghi-chu = phần đầu cột Ghi chú; script tự nối " - ngắn" (bản dựng < 3 phút) hoặc " - dài"
"""
import json, os, re, shutil, subprocess, sys, time
import may
import cfg, gf, hang_doi, claude_lam

CHA = "1Vs600Tjjx1dvyVwABxiOsZvTnc_ZFX5D"                  # thư mục "EDIT VIDEO THS ANH ĐỨC AI 2026"
SHEET, TAB = "13Zd7uRkbGXCXurEIhPvqWInO6fjb0u4Tdi8S5fw46Rs", "THẠC SĨ ANH ĐỨC"
W, FINAL = cfg.W, cfg.OUT_FINAL
XEM = "--xem" in sys.argv
lay = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else ""
n, thu_muc, ghi_chu = sys.argv[1], lay("--thu-muc"), lay("--ghi-chu")
if not (n.isdigit() and thu_muc and ghi_chu):
    sys.exit(__doc__)
doc = lambda p, md: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else md
ghi = lambda p, d: json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
probe = lambda *a: subprocess.run(["ffprobe", "-v", "error", *a], capture_output=True, text=True).stdout.strip()

mvi = doc(W + "/clips.json", {})[n]
tieu_de = re.sub(r"[?:/\\]", "", doc("%s/bt/clip%s.json" % (W, n), {})["title"]["text"]).strip()
if not tieu_de:
    sys.exit("bt/clip%s.json chưa có tiêu đề (title.text) -> không đặt được tên file." % n)
tieu_de = tieu_de[0].upper() + tieu_de[1:]
ten = "%s - %s.mp4" % (hang_doi.ma_nguon(mvi), tieu_de)
tho, dich = "%s/clip%s.mp4" % (FINAL, n), os.path.join(FINAL, ten)
tep = tho if os.path.exists(tho) else dich               # dựng lại sau khi đã giao: clipN.mp4 mới thay bản đã đổi tên
ban_claude = claude_lam.ban_tho(W, n)                      # ô "Claude làm": chỉ giao video của Claude, không bao giờ giao bản thô
if ban_claude:
    x = claude_lam.doc(W)[n]
    if x["tt"] != "xong" or not os.path.exists(x["out"]):
        sys.exit("Video này để Claude làm: chưa có video của Claude nên không gửi lên Drive.")
    tep = x["out"]
if not os.path.exists(tep):
    sys.exit("Không thấy %s (chưa dựng xong?)" % tho)
dai = float(probe("-show_entries", "format=duration", "-of", "csv=p=0", tep))
khung = int(probe("-select_streams", "v", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", tep) or 0)
if khung < dai * 30 * 0.98:
    sys.exit("LỖI clip%s: hình %.1f s < tiếng %.1f s -> không giao" % (n, khung / 30, dai))
nguon = {str(x["n"]): x["id"] for x in doc(os.path.dirname(W) + "/nguon.json", [])}
link_goc = "https://drive.google.com/file/d/%s/view" % nguon[n] if n in nguon else None
G = doc(W + "/kiemtra/giao_drive.json", {}); cu = G.get(n, {})   # cu: lần giao trước của chính video này (dựng lại rồi giao lại)
ghi_chu_day_du = "%s - %s" % (ghi_chu, "ngắn" if dai < 180 else "dài")


def dong_cua(o_sheet, fid):
    """Dòng Sheet đang giữ video này = dòng có id file Drive ở cột VIDEO EDIT (không tin số dòng đã nhớ: người khác có thể
    đã chèn / xoá / sắp xếp dòng). Không có -> None."""
    return next((i for i, r in enumerate(o_sheet, 1) if fid and len(r) > 4 and fid in str(r[4])), None)


doc_sheet = lambda: gf.doc_vung(SHEET, "'%s'!A1:I" % TAB)
o = doc_sheet(); dong = dong_cua(o, cu.get("drive_id"))
print("clip%s: “%s” (%.1f s) → Drive “%s”, Sheet %s, ghi chú “%s”, video gốc %s"
      % (n, ten, dai, thu_muc, "dòng %d (giao lại: chỉ sửa tiêu đề + link)" % dong if dong else "dòng mới ~%d" % (len(o) + 1), ghi_chu_day_du,
         link_goc or "(không có nguon.json)"))
if XEM:
    print("(--xem: chưa làm gì)"); sys.exit(0)

d = gf.drive()
fid = cu.get("thu_muc")                                     # giao lại: vào đúng thư mục lần trước để đè lên file cũ (giữ link)
if not fid:
    # Tìm / tạo thư mục trong khoá chung: 6/12/2026 giao 10 video cùng lúc, mỗi video tự tạo một thư mục trùng tên "[24vid]23/11/2026".
    with open(os.path.dirname(os.path.dirname(W)) + "/.giao_drive.lock", "w") as khoa_tm:
        may.khoa(khoa_tm)
        q = "'%s' in parents and trashed=false and mimeType='%s' and name=%s" % (CHA, gf.THU_MUC, gf.lit(thu_muc))
        co = d.files().list(q=q, fields="files(id,createdTime)", orderBy="createdTime", pageSize=50, supportsAllDrives=True, includeItemsFromAllDrives=True).execute().get("files", [])
        fid = co[0]["id"] if co else d.files().create(body={"name": thu_muc, "mimeType": gf.THU_MUC, "parents": [CHA]}, fields="id",
                                                      supportsAllDrives=True).execute()["id"]   # tự tạo: tên có dấu "/" (tao_thu_muc của Ghép Flow sẽ đổi "/" thành cách)
        if not co:
            time.sleep(3)                                   # chờ Drive kịp liệt kê thư mục mới trước khi nhả khoá cho video kế
if ban_claude:
    shutil.copy(tep, dich)                                  # giữ bản gốc của Claude và bản thô để còn làm lại
elif tep != dich:
    os.replace(tep, dich)
kq = gf.tai_len(dich, fid, ten)   # quyền xem kế thừa thư mục cha, không tự mở chia sẻ
link = "https://drive.google.com/file/d/%s/view" % kq["id"]
ghi_o = lambda vung, gia_tri, kieu: gf.chay(gf.sheets().spreadsheets().values().update(spreadsheetId=SHEET, range="'%s'!%s" % (TAB, vung),
                                                                                      valueInputOption=kieu, body={"values": [gia_tri]}))   # chay: tự thử lại khi Google báo quá hạn mức mỗi phút (429)
with open(os.path.dirname(os.path.dirname(W)) + "/.giao_drive.lock", "w") as khoa:   # hai lần giao sát nhau không được lấy trùng một dòng
    may.khoa(khoa)
    o = doc_sheet(); dong = dong_cua(o, kq["id"])           # đọc lại NGAY trước khi ghi (tải lên mất vài phút, Sheet có thể đã đổi)
    if dong:                                                # giao lại: chỉ sửa tiêu đề + link, giữ ngày up / ghi chú / link gốc người dùng đã sửa
        ghi_o("B%d:E%d" % (dong, dong), [tieu_de, None, None, link], "RAW")
    else:                                                   # None = không đụng ô đó (D phân loại, F trạng thái)
        dong = len(o) + 1
        ghi_o("B%d:I%d" % (dong, dong), [tieu_de, link_goc, None, link, None, may.cai_dat().get("nguoi_edit", "Hải Claude"), None, ghi_chu_day_du], "RAW")   # RAW: chữ không bị hiểu thành công thức
        ghi_o("H%d" % dong, [time.strftime("%d/%m/%Y")], "USER_ENTERED")                                                      # ngày: để Sheet nhận là ngày thật
hang = doc(W + "/kiemtra/sheet_hang.json", {}); hang[n] = dong; ghi(W + "/kiemtra/sheet_hang.json", hang)
G[n] = {"ten": ten, "tieu_de": tieu_de, "mvi": mvi, "dai": round(dai, 1), "drive_id": kq["id"], "link": link, "thu_muc": fid}
ghi(W + "/kiemtra/giao_drive.json", G)
da = set(open(W + "/kiemtra/da_giao_drive.txt").read().split()) if os.path.exists(W + "/kiemtra/da_giao_drive.txt") else set()
open(W + "/kiemtra/da_giao_drive.txt", "w").write("\n".join(sorted(da | {n}, key=int)) + "\n")
print("ĐÃ GIAO clip%s%s: %s | Sheet dòng %d" % (n, " (đè bản cũ trên Drive)" if kq["de"] else "", link, dong))
