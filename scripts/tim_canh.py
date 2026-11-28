# -*- coding: utf-8 -*-
"""Dò cảnh minh hoạ trong kho bằng ĐÚNG bộ dò của phần mềm Ghép video Flow (minh_hoa.khop_tu_khoa): 4 mức
1 trùng hẳn từ khoá → 2 chứa nhau → 3 gần giống → 4 cùng nghĩa (vector câu chạy trên máy). Không mức nào khớp = THIẾU.
Kho dò = tab "Kho Thần Kinh" (cột Từ khoá, Tên, Mô tả) + kho cũ 001–087 và cảnh mã MH (chữ trong bảng broll-anhduc/chi_muc.json).
Chỉ dò trên CHỮ — video nằm ở Drive. Bộ dò chỉ ĐƯA ỨNG VIÊN và kết luận thiếu; người biên tập tải các ứng viên định chọn
(PYGF tai_canh.py <số> …) rồi xem dải khung <lô>/canh/khung/<số>.jpg mới chốt.

Chạy bằng python của Ghép video Flow (gf.PYGF):
  PYGF tim_canh.py viec.json [kq.json]   viec = [{"id": "a", "de_xuat": ["trằn trọc nửa đêm", "nhìn đồng hồ"], "cau": "lời nói 8 s"}]
  PYGF tim_canh.py "từ khoá 1" "từ khoá 2"     (tra nhanh một cảnh)
Mỗi kết quả: {"id", "thieu", "muc", "giai_thich", "ung_vien": [{"so", "tk", "ten", "mo_ta", "tu_khoa", "diem", "trang_thai", "so_lan"}]}
trang_thai: "co" = cảnh có trên Drive, dùng được (ghi số `so` vào khe; tải về bằng tai_canh.py khi cần xem) |
"cho_tao" = đã có dòng trên Sheet nhưng chưa ai tạo cảnh (ghi "tk" đó vào thieu của khe, đừng thêm dòng mới).
"""
import json, os, re, sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")                # model đã tải sẵn trong máy, khỏi hỏi mạng
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
import gf, kho_tk
import minh_hoa, vector_kho
import transformers

transformers.utils.logging.disable_progress_bar()

vector_kho.CACHE_DIR = Path(kho_tk.BROLL_DIR)                 # vector của kho Anh Đức để riêng, không ghi vào thư mục Ghép video Flow
vector_kho.CACHE = vector_kho.CACHE_DIR / "vector_kho.npz"
SO_GAN = 5                                                    # số cảnh gần nghĩa nhất in kèm để tham khảo


def nap_kho():
    """Đồng bộ bảng chữ từ Sheet rồi -> (danh sách Clip cho bộ dò, {id clip: thông tin hiển thị})."""
    hang = gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG)
    cm, _ = kho_tk.dong_bo(hang)
    ma, clips, tt = kho_tk.theo_ma(cm), [], {}
    tach = lambda t: [x.strip() for x in re.split(r"[,;/|]", t) if x.strip()]
    for d in kho_tk.tu_hang(hang):
        f = ma.get(d["tk"])                              # số cảnh; None = dòng chưa có link (chờ tạo)
        if not tach(d["tu_khoa"]):
            continue
        clips.append(minh_hoa._lap_clip(dict(id=d["tk"], ten=d["ten"], tags=tach(d["tu_khoa"]), mo_ta=d["mo_ta"], loai="video", thoi_luong=8.0), d["link"]))
        tt[d["tk"]] = {"so": f or "", "tk": d["tk"], "ten": re.sub(r"\.mp4$", "", d["ten"]), "mo_ta": d["mo_ta"],
                       "tu_khoa": d["tu_khoa"], "so_lan": d["so_lan"], "trang_thai": "co" if f else "cho_tao"}
    for so, x in cm.items():                                   # cảnh không thuộc tab Kho Thần Kinh: kho cũ 001–087 + cảnh mã MH
        if x["ma"].startswith("TK"):
            continue
        chu = " — ".join(t for t in (x["ten"], x["mo_ta"]) if t)
        tags = tach(x["tu_khoa"]) or tach(re.sub(r"\(.*?\)", "", chu))
        clips.append(minh_hoa._lap_clip(dict(id="L" + so, ten=x["ten"] if x["tu_khoa"] else "", tags=tags, mo_ta=chu, loai="video", thoi_luong=8.0), ""))
        tt["L" + so] = {"so": so, "tk": x["ma"], "ten": x["ten"], "mo_ta": x["mo_ta"], "tu_khoa": x["tu_khoa"], "so_lan": "", "trang_thai": "co"}
    return clips, tt


def do(viec, clips, tt):
    kq = []
    for v in viec:
        dx, cau = [x for x in v.get("de_xuat", []) if x.strip()], v.get("cau", "")
        k = minh_hoa.khop_tu_khoa(dx, clips, van_ban=cau)
        diem = {}
        for q in dx:                                           # điểm nghĩa của từng cảnh (lấy cao nhất qua các đề xuất) -> danh sách tham khảo
            for cid, s in vector_kho.diem_tung_clip(q, clips).items():
                diem[cid] = max(diem.get(cid, 0.0), s)
        khop = [c.id for c in k["clips"]] if k else []
        gan = [cid for cid, _ in sorted(diem.items(), key=lambda x: -x[1]) if cid not in khop][:SO_GAN]
        uv = [dict(tt[cid], diem=round(diem.get(cid, 0.0), 2), khop=cid in khop) for cid in khop + gan]
        kq.append({"id": v.get("id", ""), "de_xuat": dx, "thieu": k is None, "muc": k["muc"] if k else None,
                   "giai_thich": k["giai_thich"] if k else "không mức nào khớp", "ung_vien": uv})
    return kq


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    la_file = a[0].endswith(".json") and os.path.exists(a[0])
    viec = json.load(open(a[0], encoding="utf-8")) if la_file else [{"id": "tra", "de_xuat": a}]
    clips, tt = nap_kho()
    kq = do(viec, clips, tt)
    if la_file and len(a) > 1:
        json.dump(kq, open(a[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in kq:
        print("== %s %s → %s" % (r["id"], r["de_xuat"], "THIẾU (%s)" % r["giai_thich"] if r["thieu"] else "mức %d: %s" % (r["muc"], r["giai_thich"])))
        for u in r["ung_vien"]:
            print("   %s %-4s %-6s %.2f  %-9s dùng %-2s %s — %s" % ("✔" if u["khop"] else " ", u["so"] or "—", u["tk"], u["diem"], u["trang_thai"], u["so_lan"] or "?", u["ten"][:60], u["mo_ta"][:70]))
