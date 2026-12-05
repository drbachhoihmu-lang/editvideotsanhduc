# -*- coding: utf-8 -*-
"""KHỚP CẢNH MINH HOẠ bằng máy (người dùng 29/11/2026: "chọn cảnh mù" — AI biên tập không xem kho nữa).

AI biên tập chỉ MÔ TẢ cảnh cần cho mỗi khe, đúng ba cột của tab Kho Thần Kinh:
  "can": {"ten": "Tên clip / ảnh", "tu_khoa": "từ khoá, cách nhau dấu phẩy", "mo_ta": "Mô tả cảnh (1 câu)"}
Máy chấm điểm CẢ BỘ mô tả đó với từng cảnh trong kho (cham(): từ khoá + tên + mô tả, hai chiều) rồi điền khe:
  - khớp đủ chắc → "clip" = số cảnh trong kho (nhiều cảnh ngang nhau thì lấy cảnh ÍT DÙNG hơn; mỗi cảnh ≤ 1 lần / video);
  - kho đã có DÒNG chờ tạo khớp → "thieu" = mô tả + "tk" của dòng đó (không sinh dòng trùng);
  - không khớp → "thieu" = đúng mô tả của AI (gom_canh_thieu.py ghi lên Sheet), "clip" = cảnh tạm gần nhất nếu đủ gần, không thì "".
Mỗi khe còn ghi "khop" (cảnh đã chọn + điểm) hoặc "goi_y" (3 cảnh có sẵn gần nhất) để ứng dụng hiện cho người dùng
— người dùng có thể bấm "Dùng cảnh này" thay vì tạo cảnh mới.
Ngưỡng điểm tự nhận một cảnh: cai-dat.json "khop_canh_nguong" (mặc định 0.35 — nâng 1/12/2026 sau 52 khe thật: từ 0,35 trở lên gần như đều đúng ý, 0,25–0,34 phần lớn lệch nghĩa; trọng số 0,45 / 0,10 / 0,45 — chọn 30/11/2026 trên 15 khe thật của MVI_3935/3937/3938: nhận 12, đúng ý 10, lệch 2, sót 2).

Dùng:  python khop_canh.py N [--xem] [--lai]     (DSV_BATCH = thư mục làm việc của video)
       --xem: chỉ in, không ghi · --lai: khớp lại cả các khe đã khớp trước đó
nop_bt.py gọi khop(bt) trước khi nộp nên thường không cần chạy tay.
"""
import json, os, sys
import may
import kho_tk

NGUONG_TAM = 0.15                                              # điểm tối thiểu để dùng làm cảnh TẠM (khi khe thiếu)


def nguong():
    try:
        return float(may.cai_dat().get("khop_canh_nguong", 0.35))
    except (TypeError, ValueError):
        return 0.35


def _can_hop_le(c):
    return isinstance(c, dict) and all(isinstance(c.get(k), str) and c[k].strip() for k in ("ten", "tu_khoa", "mo_ta"))


def _tag_khop(q, t):
    """Mức giống của hai cụm từ khoá (đã bỏ dấu): 1 trùng / 0.8 chứa nhau / tỉ lệ từ chung."""
    if q == t:
        return 1.0
    if len(q) >= 4 and len(t) >= 4 and (q in t or t in q) and min(len(q), len(t)) / max(len(q), len(t)) >= 0.45:
        return 0.8
    a, b = set(q.split()), set(t.split())
    j = len(a & b) / len(a | b) if a and b else 0.0
    return 0.7 * j if j >= 0.5 else 0.0


def cham(can, c, idf, tim_canh):
    """Điểm 0–1 một cảnh kho so với mô tả "can" của AI — so CẢ BỘ, hai chiều:
    45 % phần từ khoá của AI có trong từ khoá cảnh · 10 % phần chữ của AI (tên + mô tả + từ khoá) có trong chữ cảnh ·
    45 % phần chữ đặc trưng của CẢNH (tên + từ khoá) có trong chữ của AI — để một cảnh chỉ trùng một từ chung không lọt."""
    qt = [kho_tk.khong_dau(t) for t in tim_canh.tach(can["tu_khoa"]) + [can["ten"]] if kho_tk.khong_dau(t)]
    w = lambda t: sum(idf.get(x, 3.0) for x in t.split()) or 1.0
    tag = sum(w(q) * max([_tag_khop(q, t) for t in c["tags_kd"]] or [0]) for q in qt) / (sum(w(q) for q in qt) or 1)
    qw = set(tim_canh.tu(" ".join([can["ten"], can["tu_khoa"], can["mo_ta"]])))
    xuoi = sum(idf.get(x, 0) for x in qw if x in c["tu"]) / (sum(idf.get(x, 3.0) for x in qw) or 1)
    cw = set(tim_canh.tu(" ".join(c["tags_kd"]) + " " + c["tt"].get("ten", "")))
    nguoc = sum(idf.get(x, 0) for x in cw if x in qw) / (sum(idf.get(x, 3.0) for x in cw) or 1)
    return 0.45 * tag + 0.10 * xuoi + 0.45 * nguoc


def khop(bt, lai=False, in_ra=print):
    """Điền "clip" / "thieu" cho các khe có "can". Sửa thẳng bt["slots"]. → số khe đã khớp lần này."""
    import tim_canh
    slots = [s for s in bt.get("slots", []) if isinstance(s, dict) and _can_hop_le(s.get("can")) and (lai or not s.get("khop_xong"))]
    if not slots:
        return 0
    kho, idf = tim_canh.nap_kho()
    ng = nguong()
    da_dung = {str(s.get("clip")) for s in bt.get("slots", []) if s not in slots and s.get("clip")}   # cảnh các khe khác đã giữ
    so_lan = lambda u: int(u["so_lan"]) if str(u.get("so_lan") or "").isdigit() else 0
    for s in slots:
        for k in ("clip", "thieu", "khop", "goi_y"):
            s.pop(k, None)
        bxh = sorted(({"d": cham(s["can"], c, idf, tim_canh), **c["tt"]} for c in kho), key=lambda u: -u["d"])[:12]
        co = [u for u in bxh if u["trang_thai"] == "co" and u["so"] and str(u["so"]) not in da_dung]
        dat = [u for u in co if u["d"] >= ng]
        if dat:                                            # nhiều cảnh gần ngang nhau (lệch < 0,05) → lấy cảnh ít dùng hơn
            u = sorted([x for x in dat if x["d"] >= dat[0]["d"] - 0.05], key=lambda x: (so_lan(x), -x["d"]))[0]
            s["clip"] = str(u["so"]); da_dung.add(s["clip"])
            s["khop"] = {"so": s["clip"], "tk": u["tk"], "ten": u["ten"], "diem": round(u["d"], 2)}
            in_ra("  khe %.1fs “%s” → cảnh %s %s “%s” (điểm %.2f, đã dùng %s lần)" % (float(s["src_a"]), s["can"]["ten"], s["clip"], u["tk"], u["ten"][:50], u["d"], u["so_lan"] or "0"))
        else:
            s["thieu"] = {k: s["can"][k].strip() for k in ("ten", "tu_khoa", "mo_ta")}
            ct = [u for u in bxh if u["trang_thai"] == "cho_tao" and u["d"] >= ng]
            if ct:                                         # kho đã có dòng chờ tạo đúng ý: dùng lại dòng đó, không sinh dòng trùng
                s["thieu"]["tk"] = ct[0]["tk"]
            tam = [u for u in co if u["d"] >= NGUONG_TAM]
            s["clip"] = str(tam[0]["so"]) if tam else ""
            s["goi_y"] = [{"so": str(u["so"]), "tk": u["tk"], "ten": u["ten"], "mo_ta": u["mo_ta"], "diem": round(u["d"], 2)} for u in co[:3]]
            in_ra("  khe %.1fs “%s” → THIẾU%s%s" % (float(s["src_a"]), s["can"]["ten"], " (dùng dòng chờ tạo %s)" % s["thieu"]["tk"] if s["thieu"].get("tk") else "",
                                                   " — cảnh tạm %s" % s["clip"] if s["clip"] else " — không có cảnh tạm"))
        s["khop_xong"] = True
    return len(slots)


if __name__ == "__main__":
    if "--nap" in sys.argv:                                # chỉ đọc lại kho từ Sheet để làm mới bản chép trên máy (bộ điều phối gọi lúc
        import tim_canh                                    # bắt đầu — AI chạy nop_bt.py trong hộp cát không có mạng sẽ dùng bản chép này)
        print("đã làm mới bản chép kho: %d cảnh" % len(tim_canh.nap_kho()[0])); sys.exit(0)
    import cfg
    n = int(next(a for a in sys.argv[1:] if a.isdigit()))
    p = "%s/bt/clip%d.json" % (cfg.W, n)
    bt = json.load(open(p, encoding="utf-8"))
    so = khop(bt, lai="--lai" in sys.argv)
    print("clip%d: khớp %d khe — %d khe dùng cảnh có sẵn, %d khe THIẾU" % (n, so, sum(1 for s in bt["slots"] if s.get("khop")), sum(1 for s in bt["slots"] if s.get("thieu"))))
    if so and "--xem" not in sys.argv:
        json.dump(bt, open(p + ".tam", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(p + ".tam", p)
