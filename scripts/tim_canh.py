# -*- coding: utf-8 -*-
"""Dò cảnh minh hoạ trong kho theo CHỮ (bản độc lập — không còn dùng bộ dò của phần mềm Ghép video Flow). 4 mức:
1 trùng hẳn từ khoá → 2 chứa nhau → 3 gần giống (gõ khác vài chữ / đảo từ) → 4 gần nghĩa theo các từ chung với tên, từ khoá,
mô tả của cảnh (trọng số theo độ hiếm của từ). Không mức nào khớp = THIẾU.
Kho dò = tab "Kho Thần Kinh" (cột Từ khoá, Tên, Mô tả) + cảnh không thuộc tab đó trong bảng chữ broll-anhduc/chi_muc.json.
Chỉ dò trên CHỮ — video nằm ở Drive. Bộ dò chỉ ĐƯA ỨNG VIÊN và kết luận thiếu; người biên tập tải các ứng viên định chọn
(tai_canh.py <số> …) rồi xem dải khung <lô>/canh/khung/<số>.jpg mới chốt.

  python tim_canh.py viec.json [kq.json]   viec = [{"id": "a", "de_xuat": ["trằn trọc nửa đêm", "nhìn đồng hồ"], "cau": "lời nói 8 s"}]
  python tim_canh.py "từ khoá 1" "từ khoá 2"     (tra nhanh một cảnh)
Mỗi kết quả: {"id", "thieu", "muc", "giai_thich", "ung_vien": [{"so", "tk", "ten", "mo_ta", "tu_khoa", "diem", "trang_thai", "so_lan"}]}
trang_thai: "co" = cảnh có trên Drive, dùng được (ghi số `so` vào khe; tải về bằng tai_canh.py khi cần xem) |
"cho_tao" = đã có dòng trên Sheet nhưng chưa ai tạo cảnh (ghi "tk" đó vào thieu của khe, đừng thêm dòng mới).
"""
import difflib, json, math, os, re, sys
import gf, kho_tk, may  # noqa: F401

SO_GAN = 5                                                    # số cảnh gần nghĩa nhất in kèm để tham khảo
NGUONG_GAN, NGUONG_NGHIA = 0.82, 0.45
BO = set("va la cua cho co khi thi ma o de roi rat nhung cac mot nhieu it trong tren duoi ra vao dang da se bi duoc nguoi "
         "canh co chu trung nien viet nam anh sang tu nhien dieu nhe".split())   # từ quá chung trong mô tả cảnh
tach = lambda t: [x.strip() for x in re.split(r"[,;/|]", t or "") if x.strip()]
tu = lambda s: [w for w in kho_tk.khong_dau(s).split() if len(w) > 1 and w not in BO]


def nap_kho():
    """Đồng bộ bảng chữ từ Sheet rồi -> [cảnh {id, tags, tags_kd, tu (tập từ), tt (thông tin hiển thị)}]."""
    luu = os.path.join(kho_tk.BROLL_DIR, "kho_than_kinh_hang.json")   # bản chép các dòng của tab Kho Thần Kinh lần đọc được gần nhất
    try:
        hang = gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG)
        try:
            json.dump(hang, open(luu + ".tam", "w", encoding="utf-8"), ensure_ascii=False); os.replace(luu + ".tam", luu)
        except OSError:                                        # trong hộp cát của AI không ghi được: bỏ qua
            pass
    except Exception:                                          # noqa: BLE001 — không có mạng (vd trong hộp cát của AI): dùng bản chép gần nhất
        if not os.path.exists(luu):
            raise
        hang = json.load(open(luu, encoding="utf-8"))
        print("  (không đọc được Sheet — dùng bản chép kho lúc %s)" % __import__("time").strftime("%H:%M %d/%m", __import__("time").localtime(os.path.getmtime(luu))), file=sys.stderr)
        return _nap_tu(hang, kho_tk.chi_muc())
    cm, _ = kho_tk.dong_bo(hang)
    return _nap_tu(hang, cm)


def _nap_tu(hang, cm):
    """Dựng danh sách cảnh để dò từ các dòng của Sheet + bảng chữ trên máy."""
    ma, kho = kho_tk.theo_ma(cm), []

    def them(cid, tags, chu, tt):
        kho.append({"id": cid, "tags_kd": [kho_tk.khong_dau(t) for t in tags if kho_tk.khong_dau(t)], "tu": set(tu(" ".join(tags) + " " + chu)), "tt": tt})
    for d in kho_tk.tu_hang(hang):
        f = ma.get(d["tk"])                              # số cảnh; None = dòng chưa có link (chờ tạo)
        if not tach(d["tu_khoa"]):
            continue
        them(d["tk"], tach(d["tu_khoa"]), d["ten"] + " " + d["mo_ta"],
             {"so": f or "", "tk": d["tk"], "ten": re.sub(r"\.mp4$", "", d["ten"]), "mo_ta": d["mo_ta"], "tu_khoa": d["tu_khoa"],
              "so_lan": d["so_lan"], "trang_thai": "co" if f else "cho_tao"})
    for so, x in cm.items():                                   # cảnh không thuộc tab Kho Thần Kinh: kho cũ + cảnh mã MH
        if x.get("ma", "").startswith("TK"):
            continue
        chu = " — ".join(t for t in (x.get("ten"), x.get("mo_ta")) if t)
        them("L" + so, tach(x.get("tu_khoa")) or tach(re.sub(r"\(.*?\)", "", chu)), chu,
             {"so": so, "tk": x.get("ma", ""), "ten": x.get("ten", ""), "mo_ta": x.get("mo_ta", ""), "tu_khoa": x.get("tu_khoa", ""), "so_lan": "", "trang_thai": "co"})
    df = {}
    for c in kho:
        for w in c["tu"]:
            df[w] = df.get(w, 0) + 1
    n = max(1, len(kho))
    return kho, {w: math.log(1 + n / k) for w, k in df.items()}


def _muc(q, c):
    """Mức khớp chữ của một đề xuất (không dấu) với một cảnh: 1 / 2 / 3 hoặc 0."""
    tot = 0
    for t in c["tags_kd"]:
        if q == t:
            return 1
        if len(q) >= 4 and len(t) >= 4 and (q in t or t in q) and min(len(q), len(t)) / max(len(q), len(t)) >= 0.45:
            tot = 2
        elif not tot and (difflib.SequenceMatcher(None, q, t).ratio() >= NGUONG_GAN or
                          (len(q.split()) > 1 and set(q.split()) == set(t.split()))):
            tot = 3
    return tot


def _diem(ws, c, idf):
    """Điểm gần nghĩa 0–1: phần trọng số các từ của đề xuất có trong chữ của cảnh."""
    tong = sum(idf.get(w, 3.0) for w in ws)
    return sum(idf.get(w, 0) for w in ws if w in c["tu"]) / tong if tong else 0.0


def do(viec, kho, idf):
    kq = []
    for v in viec:
        dx, cau = [x for x in v.get("de_xuat", []) if x.strip()], v.get("cau", "")
        muc, diem = {}, {}
        for q in dx:
            qk, ws = kho_tk.khong_dau(q), tu(q)
            for c in kho:
                m = _muc(qk, c)
                if m:
                    muc[c["id"]] = min(muc.get(c["id"], 9), m)
                diem[c["id"]] = max(diem.get(c["id"], 0.0), _diem(ws, c, idf))
        ws_cau = tu(cau)
        for c in kho:                                          # lời nói trong 8 s chỉ cộng nhẹ, không tự làm một cảnh "khớp"
            diem[c["id"]] = min(1.0, diem.get(c["id"], 0.0) + 0.15 * _diem(ws_cau, c, idf))
        tot = min(muc.values()) if muc else None
        khop = sorted((cid for cid, m in muc.items() if m == tot), key=lambda cid: -diem[cid])[:8] if tot else []
        giai = {1: "trùng hẳn từ khoá", 2: "từ khoá chứa nhau", 3: "từ khoá gần giống"}.get(tot, "")
        if not khop:
            khop = [cid for cid, s in sorted(diem.items(), key=lambda x: -x[1]) if s >= NGUONG_NGHIA][:5]
            if khop:
                tot, giai = 4, "gần nghĩa theo từ chung (điểm ≥ %.2f) — PHẢI xem dải khung trước khi dùng" % NGUONG_NGHIA
        gan = [cid for cid, _ in sorted(diem.items(), key=lambda x: -x[1]) if cid not in khop][:SO_GAN]
        tt = {c["id"]: c["tt"] for c in kho}
        uv = [dict(tt[cid], diem=round(diem.get(cid, 0.0), 2), khop=cid in khop) for cid in khop + gan]
        kq.append({"id": v.get("id", ""), "de_xuat": dx, "thieu": not khop, "muc": tot if khop else None,
                   "giai_thich": giai if khop else "không mức nào khớp", "ung_vien": uv})
    return kq


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    la_file = a[0].endswith(".json") and os.path.exists(a[0])
    viec = json.load(open(a[0], encoding="utf-8")) if la_file else [{"id": "tra", "de_xuat": a}]
    kho, idf = nap_kho()
    kq = do(viec, kho, idf)
    if la_file and len(a) > 1:
        json.dump(kq, open(a[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in kq:
        print("== %s %s → %s" % (r["id"], r["de_xuat"], "THIẾU (%s)" % r["giai_thich"] if r["thieu"] else "mức %d: %s" % (r["muc"], r["giai_thich"])))
        for u in r["ung_vien"]:
            print("   %s %-4s %-6s %.2f  %-9s dùng %-2s %s — %s" % ("✔" if u["khop"] else " ", u["so"] or "—", u["tk"], u["diem"], u["trang_thai"], u["so_lan"] or "?", u["ten"][:60], u["mo_ta"][:70]))
