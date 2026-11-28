# -*- coding: utf-8 -*-
"""Đồng bộ BẢNG CHỮ của kho cảnh (broll-anhduc/chi_muc.json) từ tab "Kho Thần Kinh": tên, từ khoá, mô tả, link; cấp số cho
cảnh mới đã có link. KHÔNG tải video (người dùng 22/11/2026: máy chỉ giữ chữ, video ở Drive — tai_canh.py tải khi cần).
Rồi báo tình trạng các cảnh lô đang chờ và (khi được bảo) mở khoá cho dây chuyền dựng (quy trình chờ cảnh, 20/11/2026).
Dùng: PYGF dong_bo_kho.py [--mo-khoa] [--thieu-van-dung]
  DSV_BATCH = lô (không bắt buộc): in tình trạng cảnh chờ theo kiemtra/canh_cho.json.
  --mo-khoa         : mọi cảnh chờ của lô đã có link → tải các cảnh đó về <lô>/canh (link hỏng thì biết ngay) rồi tạo
                      kiemtra/canh_du.done (day_chuyen.py mới dựng).
  --thieu-van-dung  : mở khoá kể cả khi còn cảnh chưa có (khe đó dùng cảnh tạm, hoặc bỏ khe nếu không có cảnh tạm).
CHỈ chạy --mo-khoa sau khi người dùng báo đã tạo xong cảnh (cả lô chờ người dùng gật, kể cả video không thiếu cảnh).
"""
import json, os, sys
import gf, kho_tk


def lo(cm):
    """Tình trạng cảnh chờ của lô + mở khoá."""
    import cfg, tai_canh
    W = cfg.W; p = W + "/kiemtra/canh_cho.json"
    cho = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    ma = kho_tk.theo_ma(cm)
    thieu, co = [], []
    for k, c in sorted(cho.items(), key=lambda x: (x[1]["clip"], x[1]["src_a"])):
        f = ma.get(c["tk"])                             # có số trong bảng chữ = dòng TK đó đã có link trên Sheet
        (co if f else thieu).append(f or c)
        print("  clip %d @%.1fs %s %s → %s%s" % (c["clip"], c["src_a"], c["tk"], c["ten"], "ĐÃ CÓ %s" % f if f else "CHƯA TẠO",
                                             "" if f else " (cảnh tạm: %s)" % (c["tam"] or "không có, bỏ khe")))
    print("Lô %s: %d cảnh chờ, còn thiếu %d." % (W, len(cho), len(thieu)))
    if "--mo-khoa" in sys.argv:
        loi = tai_canh.tai(co)
        for l in loi:
            print("  LỖI tải " + l)
        if (thieu or loi) and "--thieu-van-dung" not in sys.argv:
            print("CHƯA mở khoá: còn %d cảnh chưa có, %d cảnh tải lỗi. Xong rồi chạy lại, hoặc thêm --thieu-van-dung để dựng bằng cảnh tạm." % (len(thieu), len(loi)))
            sys.exit(2)
        open(W + "/kiemtra/canh_du.done", "w").close()
        print("ĐÃ MỞ KHOÁ: kiemtra/canh_du.done — dây chuyền sẽ dựng các clip đã xem lại xong.")


if __name__ == "__main__":
    hang = gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG)
    cm, moi = kho_tk.dong_bo(hang)
    for x in moi:
        print("  cảnh mới %s ← %s %s" % (x["so"], x["ma"], x["ten"]), flush=True)
    print("Bảng chữ của kho: %d cảnh (%d mới)." % (len(cm), len(moi)))
    if os.environ.get("DSV_BATCH") or os.path.exists("config.json"):
        lo(cm)
