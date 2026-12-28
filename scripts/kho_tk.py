# -*- coding: utf-8 -*-
"""Kho cảnh minh hoạ của kênh Anh Đức. Người dùng 22/11/2026: "ở máy chỉ lưu từ khoá, tên và mô tả để chọn cảnh; video lưu
trên Drive, khi nào cần cái nào mới tải cái đó về" → máy KHÔNG giữ video kho nữa, chỉ giữ BẢNG CHỮ broll-anhduc/chi_muc.json:
  {"<số 3 chữ số>": {so, ma (TKnnn | MHnnn | "" = kho cũ), ten, tu_khoa, mo_ta, dai, drive_id, file}}
Số cảnh là cố định (bt/clipN.json, map.json ghi theo số): cảnh đã có giữ nguyên số; cảnh mới trên tab "Kho Thần Kinh" được
cấp số khi đồng bộ (dong_bo): TK081 trở lên = số TK + 98, còn lại lấy số trống đầu tiên từ 900. Dòng Sheet ↔ cảnh tra theo MÃ (theo_ma).
Video chỉ tải về thư mục <lô>/canh/ khi cần xem hoặc cần dựng (tai_canh.py) và đi cùng lô khi người dùng bấm dọn lô.
Chỉ dùng thư viện chuẩn -> chạy được bằng python nào cũng được; đọc / ghi Sheet thì dùng gf.py (python của Ghép video Flow).
"""
import json, os, re, shutil, unicodedata
import may

SHEET_ID = "1n_rCUBFRCLi5NlDZovoDvHZd3ETCLtjKeLNPxHOAqUY"
TAB, GID = "Kho Thần Kinh", 1568548307
SHEET_URL = "https://docs.google.com/spreadsheets/d/%s/edit#gid=%d" % (SHEET_ID, GID)
BROLL_DIR = may.BROLL_DIR
VUNG = "'%s'!A1:I" % TAB
CHI_MUC = BROLL_DIR + "/chi_muc.json"
MUC_KHO_MD = "## KHO THẦN KINH — cấp số tự động (kho_tk.dong_bo)"
COT = ["tk", "ten", "tu_khoa", "mo_ta", "loai", "thoi_luong", "link", "so_lan", "ghi_chu"]   # cột A..I của tab


def tu_hang(hang):
    """Các dòng thô của tab (dòng 1 = tiêu đề) -> [{tk, ten, tu_khoa, mo_ta, loai, thoi_luong, link, so_lan, ghi_chu, dong}]."""
    return [dict(zip(COT, [str(c).strip() for c in r] + [""] * len(COT)), dong=i)
            for i, r in enumerate(hang, 1) if r and re.fullmatch(r"TK\d+", str(r[0]).strip())]


def khong_dau(s):
    """Chữ thường, bỏ dấu, bỏ đuôi .mp4 và ký tự lạ -> so tên cảnh không phân biệt cách gõ."""
    s = unicodedata.normalize("NFD", re.sub(r"\.mp4$", "", (s or "").strip().lower())).replace("đ", "d")
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).split())


def drive_id(link):
    m = re.search(r"/d/([\w-]{20,})", link or "") or re.search(r"[?&]id=([\w-]{20,})", link or "")
    return m.group(1) if m else None


def chi_muc():
    """Bảng chữ của kho: {số: {so, ma, ten, tu_khoa, mo_ta, dai, drive_id, file}} ({} nếu chưa lập bao giờ).
    File có mà không đọc được thì BÁO LỖI chứ không coi như bảng trống: id Drive của kho cũ 001–087 và cảnh mã MH chỉ nằm ở
    đây, đồng bộ đè lên một bảng "trống" sẽ làm mất chúng (bản trước mỗi lần ghi: chi_muc.json.bak)."""
    if not os.path.exists(CHI_MUC):
        return {}
    try:
        cm = json.load(open(CHI_MUC, encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RuntimeError("Không đọc được %s (%s) — chép lại từ %s.bak rồi chạy lại." % (CHI_MUC, e, CHI_MUC))
    if not cm:
        raise RuntimeError("%s rỗng — chép lại từ %s.bak rồi chạy lại." % (CHI_MUC, CHI_MUC))
    return cm


def file_chi_muc(cm=None):
    """{số: tên file} của MỌI cảnh trong bảng chữ (file có thể chưa tải về máy)."""
    return {so: x["file"] for so, x in (chi_muc() if cm is None else cm).items()}


def theo_ma(cm=None):
    """{mã TK / MH: số cảnh} — tra cảnh của một dòng Sheet theo MÃ (cảnh TK001–080 mang tên file `…_Chinh_MH….mp4`
    nên không tra theo tên file được)."""
    return {x["ma"]: so for so, x in (chi_muc() if cm is None else cm).items() if x.get("ma")}


def so_moi(tk, da_dung):
    """Số cho một cảnh mới: TK081 trở lên = số TK + 98 (TK200 -> 298); TK001–080 = số trống đầu tiên từ 900.
    TK802 trở lên = số trống đầu tiên từ 1000 (4 chữ số). Mã cảnh trong tên file = phần trước dấu gạch dưới đầu tiên — KHÔNG cắt 3 ký tự đầu."""
    n = int(tk[2:])
    so = n + 98 if n >= 81 else 900
    if n >= 81 and so >= 900:
        so = 1000                            # 9/12/2026: kho lên tới TK982; vùng 900–979 đã thuộc TK001–080 -> từ TK802 dùng số 4 chữ số (1000 trở lên)
    while "%03d" % so in da_dung:
        so += 1
    return "%03d" % so                       # trên 999 thành 4 chữ số


def dong_bo(hang):
    """Cập nhật bảng chữ từ các dòng thô của tab Kho Thần Kinh (gf.doc_vung(SHEET_ID, VUNG)): sửa tên / từ khoá / mô tả /
    link của cảnh đã có, cấp số cho cảnh mới ĐÃ CÓ LINK (dòng chưa có link = đang chờ người dùng tạo, chưa vào bảng).
    Thêm dòng mô tả cảnh mới vào KHO.md. -> (bảng chữ, [mục mới])."""
    with open(BROLL_DIR + "/.chi_muc.lock", "w") as khoa:
        may.khoa(khoa)                       # hai tiến trình đồng bộ cùng lúc không được cấp trùng số
        cm = chi_muc(); ma = theo_ma(cm); moi = []
        for d in tu_hang(hang):
            fid = drive_id(d["link"])
            if not fid:
                continue
            if d["tk"] in ma:
                x = cm[ma[d["tk"]]]
            else:
                so = so_moi(d["tk"], cm)
                x = cm[so] = {"so": so, "file": "%s_TK_%s.mp4" % (so, d["tk"])}
                ma[d["tk"]] = so; moi.append(x)
            x.update(ma=d["tk"], ten=re.sub(r"\.mp4$", "", d["ten"]), tu_khoa=d["tu_khoa"], mo_ta=d["mo_ta"], dai=d["thoi_luong"], drive_id=fid)
        chu = json.dumps(dict(sorted(cm.items())), ensure_ascii=False, indent=0)
        if not os.path.exists(CHI_MUC) or open(CHI_MUC, encoding="utf-8").read() != chu:   # bảng theo dõi đồng bộ mỗi phút: chỉ ghi khi có thay đổi
            tam = CHI_MUC + ".tam"
            with open(tam, "w", encoding="utf-8") as f:
                f.write(chu); f.flush(); os.fsync(f.fileno())
            if os.path.exists(CHI_MUC):
                shutil.copy(CHI_MUC, CHI_MUC + ".bak")
            os.replace(tam, CHI_MUC)
        if moi:
            kho_md = BROLL_DIR + "/KHO.md"
            s = open(kho_md, encoding="utf-8").read() if os.path.exists(kho_md) else "# Kho cảnh minh hoạ kênh Thạc sĩ Anh Đức (chỉ là CHỮ — video nằm trên Drive)\n"
            if MUC_KHO_MD not in s:
                s = s.rstrip("\n") + "\n\n" + MUC_KHO_MD + "\n"
            s = s.rstrip("\n") + "\n" + "\n".join("- %s %s — %s (%s; từ khoá: %s)" % (x["so"], x["ten"], x["mo_ta"], x["ma"], x["tu_khoa"]) for x in moi) + "\n"
            open(kho_md, "w", encoding="utf-8").write(s)
    return cm, moi
