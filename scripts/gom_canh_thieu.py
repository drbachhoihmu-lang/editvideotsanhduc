# -*- coding: utf-8 -*-
"""Gom các cảnh CÒN THIẾU của lô rồi ghi vào tab "Kho Thần Kinh" để người dùng tạo cảnh (quy trình chờ cảnh, 20/11/2026).
Người biên tập đánh dấu khe cần cảnh mới ngay trong bt/clipN.json:
  "slots": [{"src_a": 61.2, "clip": "057" (cảnh tạm, "" nếu không có cảnh nào tạm được), "ly_do": "...",
             "thieu": {"ten": "tên cảnh ngắn", "tu_khoa": "a, b, c", "mo_ta": "1 câu", "tk": "TK280" (chỉ khi Sheet đã có dòng chờ tạo)}}]
Script: cảnh đã có dòng trên Sheet (theo "tk" hoặc trùng tên) thì dùng lại dòng đó và ghi thêm video cần nó vào cột Ghi chú;
chưa có thì thêm dòng TK mới. Nhớ vào kiemtra/canh_cho.json {"<clip>|<tên cảnh không dấu>": {tk, ten, tu_khoa, mo_ta, clip, src_a, tam}} — chạy lại không ghi trùng.
ghep_bt.py đọc file này: cảnh đã có link trên Sheet và được cấp số (dong_bo_kho.py) thì tự thay cảnh tạm.
Dùng: PYGF gom_canh_thieu.py [N ...] [--xem]     (DSV_BATCH = lô; --xem = chỉ in, không ghi gì)
"""
import json, os, re, sys
import may
import cfg, gf, hang_doi, kho_tk

W = cfg.W
XEM = "--xem" in sys.argv
so = [int(a) for a in sys.argv[1:] if a.isdigit()] or sorted(int(f[4:-5]) for f in os.listdir(W + "/bt") if re.fullmatch(r"clip\d+\.json", f))
p_cho = W + "/kiemtra/canh_cho.json"
cho = json.load(open(p_cho, encoding="utf-8")) if os.path.exists(p_cho) else {}
ten_lo = os.path.basename(os.path.dirname(W)) if os.path.basename(W) in ("lo", may.TRONG) else os.path.basename(W)
goc = json.load(open(W + "/clips.json", encoding="utf-8"))

khoa = open(kho_tk.BROLL_DIR + "/.gom_canh_thieu.lock", "w")             # hai lô gom cùng lúc không được cấp trùng mã TK / trùng dòng
may.khoa(khoa)
hang = gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG)                         # đọc trực tiếp: số dòng + mã TK mới nhất
kho = kho_tk.tu_hang(hang)
theo_tk = {d["tk"]: d for d in kho}
theo_ten = {kho_tk.khong_dau(d["ten"]): d["tk"] for d in kho}
so_max, dong_cuoi = max(int(d["tk"][2:]) for d in kho), len(hang)   # ghi SAU dòng có chữ cuối cùng của tab, không đè ghi chú nằm dưới
moi, ghi_them, bao = [], {}, []
for n in so:
    bt = json.load(open("%s/bt/clip%d.json" % (W, n), encoding="utf-8"))
    for s in bt.get("slots", []):
        t = s.get("thieu")
        khoa = "%d|%s" % (n, kho_tk.khong_dau(t["ten"])) if t else ""
        if not t or khoa in cho:
            continue
        can = "%s: clip %d (%s) %.1fs" % (ten_lo, n, hang_doi.ma_nguon(goc[str(n)]), s["src_a"])
        tk = t.get("tk") if t.get("tk") in theo_tk else theo_ten.get(kho_tk.khong_dau(t["ten"]))
        if tk:
            if not theo_tk[tk]["link"] and can not in theo_tk[tk]["ghi_chu"]:   # chạy lại sau khi bị ngắt: không nối trùng ghi chú
                ghi_them.setdefault(tk, []).append(can)
            bao.append("%s (dòng đã có%s) %s — %s" % (tk, "" if theo_tk[tk]["link"] else ", chưa có link", theo_tk[tk]["ten"], can))
        else:
            so_max += 1; dong_cuoi += 1; tk = "TK%03d" % so_max
            d = dict(tk=tk, ten=re.sub(r"\.mp4$", "", t["ten"].strip()) + ".mp4", tu_khoa=t["tu_khoa"].strip(), mo_ta=t["mo_ta"].strip(),
                     loai="video", thoi_luong="8", link="", so_lan="0", ghi_chu="Thiếu – cần tạo | " + can, dong=dong_cuoi)
            moi.append(d); theo_tk[tk] = d; theo_ten[kho_tk.khong_dau(d["ten"])] = tk
            bao.append("%s (MỚI, dòng %d) %s — %s" % (tk, dong_cuoi, d["ten"], can))
        cho[khoa] = {"tk": tk, "ten": theo_tk[tk]["ten"], "tu_khoa": theo_tk[tk]["tu_khoa"], "mo_ta": theo_tk[tk]["mo_ta"],
                     "clip": n, "src_a": s["src_a"], "tam": s.get("clip") or "", "goi_y": s.get("goi_y") or []}

if not bao:
    print("Không có cảnh thiếu mới (clip %s)." % " ".join(map(str, so)))
    sys.exit(0)
print("\n".join(bao))
if XEM:
    print("(--xem: chưa ghi gì)")
    sys.exit(0)
p_chua = W + "/kiemtra/canh_thieu_chua_ghi.json"


def nho_trong_may(ly_do):
    """Không ghi được Sheet -> nhớ cảnh thiếu trong máy để ứng dụng hiện ở mục "Cảnh cần tạo" và video DỪNG CHỜ (không tự dựng bằng cảnh
    tạm); ghi được rồi thì chạy lại script này là lên Sheet (canh_cho.json CHƯA ghi nên lần sau vẫn coi là cảnh thiếu mới). Mã thoát 3."""
    json.dump([{"clip": c["clip"], "src_a": c["src_a"], "ten": c["ten"], "tu_khoa": c["tu_khoa"], "mo_ta": c["mo_ta"], "tam": c["tam"]}
               for k, c in cho.items() if c["tk"] in {d["tk"] for d in moi} | set(ghi_them)],
              open(p_chua, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists(W + "/kiemtra/canh_du.done"):
        os.remove(W + "/kiemtra/canh_du.done")
    print("CHƯA GHI Sheet: %s. Đã nhớ %d cảnh thiếu trong máy (%s)." % (ly_do, len(moi) + len(ghi_them), p_chua))
    sys.exit(3)


if (moi or ghi_them) and not gf.trang_thai()["ok"]:
    nho_trong_may("chưa đăng nhập Google")
try:
    # 4/12/2026: Sheet trả lỗi 403 lúc ghi -> script văng, không cảnh thiếu nào được nhớ -> bộ điều phối tưởng "không thiếu cảnh" và tự dựng
    # 3 video bằng cảnh tạm. Từ nay ghi Sheet lỗi kiểu gì cũng nhớ trong máy và bắt video chờ.
    if moi:
        gf.ghi_vung(kho_tk.SHEET_ID, "'%s'!A%d:I%d" % (kho_tk.TAB, moi[0]["dong"], moi[-1]["dong"]), [[d[c] for c in kho_tk.COT] for d in moi])
    for tk, ds in ghi_them.items():
        d = theo_tk[tk]
        if d not in moi:                                                      # dòng cũ đang chờ tạo: nối thêm video cần cảnh này
            gf.ghi_vung(kho_tk.SHEET_ID, "'%s'!I%d" % (kho_tk.TAB, d["dong"]), [[(d["ghi_chu"] + " ; " if d["ghi_chu"] else "Thiếu – cần tạo | ") + " ; ".join(ds)]])
except Exception as e:                                                        # noqa: BLE001
    nho_trong_may("Google Sheet báo lỗi khi ghi (%s)" % " ".join(str(e).split())[-160:])
if os.path.exists(p_chua):
    os.remove(p_chua)
json.dump(cho, open(p_cho, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if os.path.exists(W + "/kiemtra/canh_du.done"):                          # lô đã mở khoá mà lại có cảnh thiếu mới -> khoá lại, chờ người dùng
    os.remove(W + "/kiemtra/canh_du.done")
    print("LƯU Ý: lô đã mở khoá trước đó — đã KHOÁ LẠI (xoá kiemtra/canh_du.done) vì có cảnh thiếu mới.")
print("Đã ghi Sheet: %d dòng mới, %d dòng cũ thêm ghi chú. Mở: %s" % (len(moi), len([t for t in ghi_them if theo_tk[t] not in moi]), kho_tk.SHEET_URL))
