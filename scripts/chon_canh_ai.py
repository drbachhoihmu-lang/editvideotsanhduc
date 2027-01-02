# -*- coding: utf-8 -*-
"""CHỌN CẢNH MINH HOẠ: MÁY LỌC 3, AI CHỌN 1 (người dùng 15/12/2026 — thay cho việc AI đọc cả danh mục hơn 1.000 cảnh).

Sau khi AI biên tập nộp bt/clipN.json (mỗi khe có "can" = mô tả cảnh cần), script này:
  1. máy chấm điểm cả kho (khop_canh.cham) và lấy 3 cảnh CÓ SẴN gần nhất cho từng khe (chưa khe nào khác trong video giữ);
  2. gửi AI MỘT câu hỏi ngắn cho cả video: lời nói ở khe + mô tả cảnh cần + 3 cảnh (tên, mô tả) → chọn 1, 2, 3 hoặc 0 (không hợp);
     hỏi ở mức nỗ lực thấp, không cho dùng công cụ — vài nghìn token thay vì cả trăm nghìn;
  3. chọn được → "clip" = cảnh đó; 0 → khe THIẾU ("thieu" = mô tả của AI, gom_canh_thieu.py ghi vào Kho Thần Kinh) và KHÔNG
     dùng cảnh tạm (clip "") — dựng thì bỏ khe đó, có cảnh mới sau này thì dựng lại sẽ chèn vào.
AI nào cũng lỗi → giữ nguyên kết quả máy đã khớp lúc nộp (khop_canh.py). Khe đã chọn xong ("ai_chon_xong") không hỏi lại.
Nhật ký câu hỏi / trả lời: kiemtra/dp/chon_canh_N.log.
Dùng: python chon_canh_ai.py N [--xem]      (DSV_BATCH = lô; --xem = chỉ in câu hỏi, không gọi AI, không ghi)
"""
import json, os, re, sys, time
import cfg, may
import khop_canh

W = cfg.W
SAN = 0.12                                                    # điểm tối thiểu để một cảnh được đưa vào 3 ứng viên
SO_UV = 3


def loi_noi(words, a, b):
    return " ".join(w["w"].strip() for w in words if a - 0.05 <= w["s"] < b).strip()


def main():
    n = int(next(x for x in sys.argv[1:] if x.isdigit()))
    xem = "--xem" in sys.argv
    p = "%s/bt/clip%d.json" % (W, n)
    bt = json.load(open(p, encoding="utf-8"))
    slots = [s for s in bt.get("slots", []) if isinstance(s, dict) and khop_canh._can_hop_le(s.get("can")) and not s.get("ai_chon_xong")]
    if not slots:
        print("clip%d: không có khe nào cần chọn cảnh" % n); return
    import tim_canh
    kho, idf = tim_canh.nap_kho()
    ng = khop_canh.nguong()
    pv = "%s/v%d.json" % (W, n)
    words = [w for sg in json.load(open(pv, encoding="utf-8"))["segments"] for w in sg.get("words", [])] if os.path.exists(pv) else []
    giu = {str(s.get("clip")) for s in bt["slots"] if s not in slots and s.get("clip")}   # cảnh các khe khác đã giữ
    so_lan = lambda u: int(u["so_lan"]) if str(u.get("so_lan") or "").isdigit() else 0
    hoi, uv_cua = [], {}
    for i, s in enumerate(slots, 1):
        bxh = sorted(({"d": khop_canh.cham(s["can"], c, idf, tim_canh), **c["tt"]} for c in kho), key=lambda u: -u["d"])[:20]
        co = [u for u in bxh if u["trang_thai"] == "co" and u["so"] and str(u["so"]) not in giu and u["d"] >= SAN]
        uv = sorted(co[:SO_UV], key=lambda u: -u["d"])
        ct = [u for u in bxh if u["trang_thai"] == "cho_tao" and u["d"] >= ng]
        uv_cua[i] = (s, uv, ct)
        if uv:
            a = float(s["src_a"])
            hoi.append("KHE %d — lời đang nói: “%s”\n  cảnh cần: %s — %s\n%s" % (
                i, loi_noi(words, a, a + 9) or s.get("ly_do") or "(không rõ)", s["can"]["ten"], s["can"]["mo_ta"],
                "\n".join("  %d) %s — %s" % (k, u["ten"], u["mo_ta"]) for k, u in enumerate(uv, 1))))
    chon = {}
    if hoi:
        cau = ("Bạn chọn cảnh minh hoạ (b-roll, mỗi cảnh chạy 8 giây) cho video sức khoẻ tinh thần của Thạc sĩ Anh Đức, người xem 35–65 tuổi.\n"
               "Mỗi KHE dưới đây có lời đang nói, cảnh biên tập viên cần, và tối đa 3 cảnh có sẵn trong kho. Chọn cảnh mà người xem thấy KHỚP "
               "NGHĨA với lời đang nói (đúng đối tượng, đúng tình huống/triệu chứng); không có cảnh nào khớp thì trả 0 — thà bỏ trống còn hơn "
               "cảnh lệch nghĩa. Mỗi cảnh chỉ dùng cho MỘT khe.\n\n" + "\n\n".join(hoi) +
               "\n\nCHỈ trả lời một dòng JSON, khoá là số khe, giá trị là số cảnh chọn (1–3) hoặc 0. Ví dụ: {\"1\": 2, \"2\": 0}")
        log = open("%s/kiemtra/dp/chon_canh_%d.log" % (W, n), "a", encoding="utf-8")
        log.write("\n===== %s =====\n%s\n" % (time.strftime("%d/%m %H:%M:%S"), cau))
        if xem:
            print(cau); return
        import nao
        for ten in nao.thu_tu("bien_tap"):
            try:
                tl = nao.hoi(ten, cau, gio=300, effort="low")
                m = re.search(r"\{[^{}]*\}", tl)
                chon = {int(k): int(v) for k, v in json.loads(m.group(0)).items()} if m else {}
                log.write("--- %s trả lời: %s\n" % (nao.TEN[ten], tl.strip()[:500]))
                if chon:
                    print("clip%d: %s chọn cảnh" % (n, nao.TEN[ten])); break
            except Exception as e:                         # noqa: BLE001
                log.write("--- %s lỗi: %s\n" % (nao.TEN[ten], str(e)[:300]))
        if not chon:
            print("clip%d: không AI nào trả lời được — giữ cảnh máy đã khớp" % n); return
    dung, thieu = 0, 0
    for i, (s, uv, ct) in uv_cua.items():
        k = chon.get(i, 0) if uv else 0
        u = uv[k - 1] if 1 <= k <= len(uv) and str(uv[k - 1]["so"]) not in giu else None
        for x in ("clip", "thieu", "khop", "goi_y"):
            s.pop(x, None)
        if u:
            s["clip"] = str(u["so"]); giu.add(s["clip"]); dung += 1
            s["khop"] = {"so": s["clip"], "tk": u["tk"], "ten": u["ten"], "diem": round(u["d"], 2), "ai_chon": True}
        else:
            thieu += 1
            s["thieu"] = {x: s["can"][x].strip() for x in ("ten", "tu_khoa", "mo_ta")}
            if ct:                                         # kho đã có dòng chờ tạo đúng ý: dùng lại dòng đó
                s["thieu"]["tk"] = ct[0]["tk"]
            s["clip"] = ""                                 # AI đã chê cả 3 cảnh gần nhất: không dùng cảnh tạm
            s["goi_y"] = [{"so": str(x["so"]), "tk": x["tk"], "ten": x["ten"], "mo_ta": x["mo_ta"], "diem": round(x["d"], 2)} for x in uv]
        s["khop_xong"] = s["ai_chon_xong"] = True
    # Trong lúc hỏi AI, bước máy kiểm (va_tu.py) có thể đã đánh dấu "da_ap" vào file này: đọc lại, chỉ thay phần cảnh
    # (31/12/2026, MVI_4158: ghi đè bản cũ làm mất dấu, lúc dựng vá chữ lần hai nên báo lỗi)
    moi = json.load(open(p, encoding="utf-8")); moi["slots"] = bt["slots"]
    json.dump(moi, open(p + ".tam", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(p + ".tam", p)
    print("clip%d: %d khe — %d khe dùng cảnh có sẵn (AI chọn trong 3), %d khe không có cảnh hợp (ghi vào kho để tạo sau)" % (n, len(uv_cua), dung, thieu))


if __name__ == "__main__":
    main()
