# -*- coding: utf-8 -*-
"""AI biên tập NỘP kết quả: kiểm bt/tmpN/clipN.json rồi mới chuyển sang bt/clipN.json (dây chuyền xử lý ngay khi file xuất
hiện, nên file phải đủ và đúng dạng ngay từ đầu). Lỗi → in từng lỗi, KHÔNG nộp, mã thoát 1 (sửa file tạm rồi chạy lại).
Dùng: python nop_bt.py N    (DSV_BATCH = lô)
"""
import json, os, sys
import cfg, kho_tk, lam_mau, may, noi_lai

W = cfg.W; n = int(sys.argv[1])
tam, dich = "%s/bt/tmp%d/clip%d.json" % (W, n, n), "%s/bt/clip%d.json" % (W, n)
if not os.path.exists(tam):
    sys.exit("Chưa có %s — ghi kết quả biên tập vào đó trước." % tam)
try:
    bt = json.load(open(tam, encoding="utf-8"))
except ValueError as e:
    sys.exit("File không phải JSON hợp lệ: %s" % e)
loi, nhac_nho = [], []
so = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
for k, kieu in (("fixes", dict), ("va_tu", list), ("drops", list), ("title", dict), ("cta", list), ("slots", list),
                ("nhac", str), ("title_hashtag", str), ("bao_cao", str)):
    if not isinstance(bt.get(k), kieu):
        loi.append('thiếu hoặc sai kiểu trường "%s" (cần %s)' % (k, kieu.__name__))
if not loi:
    bt["clip"] = n
    vj = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))
    dai = vj.get("duration", 1e9)
    tu_goc = [w for s in vj.get("segments", []) for w in s.get("words", [])]
    f_nl = "%s/bt/tmp%d/noi_lai.json" % (W, n)             # câu nói lại bị Whisper nuốt (soan_san.py): máy tự cắt lần nói dở
    try:
        them = noi_lai.ap(bt, json.load(open(f_nl, encoding="utf-8"))) if os.path.exists(f_nl) else []
    except (ValueError, TypeError, KeyError, IndexError) as e:
        them = []; nhac_nho.append("không áp được chỗ nói lại máy bắt (%s)" % e)
    if them:
        nhac_nho.append("máy tự cắt %d chỗ nói lại: %s" % (len(them), "; ".join(them)))
    truoc = -1.0
    for d in sorted(bt["drops"], key=lambda d: d[0] if isinstance(d, list) and d and so(d[0]) else 0):
        if not (isinstance(d, list) and len(d) >= 2 and so(d[0]) and so(d[1]) and 0 <= d[0] < d[1] <= dai + 1):
            loi.append("drop sai dạng [a, b, lý do] hoặc ngoài độ dài clip: %r" % (d,)); continue
        if d[0] < truoc - 0.001:
            loi.append("drop chồng nhau quanh %.2f s" % d[0])
        truoc = d[1]
    t = bt["title"]
    if not (isinstance(t.get("text"), str) and t["text"].strip()):
        loi.append('title.text rỗng')
    if not (isinstance(t.get("lines"), list) and 1 <= len(t["lines"]) <= 4):
        loi.append('title.lines cần 2–3 dòng')
    if not so(t.get("het_cau_src")):
        loi.append('title.het_cau_src phải là số giây')
    if cfg.VUONG and not (isinstance(t.get("vuong"), list) and len(t["vuong"]) == 2):
        loi.append('lô quay ngang (khung vuông): title.vuong cần đúng 2 câu')
    try:
        cm = kho_tk.chi_muc()
    except RuntimeError:
        cm = {}
    for i, s in enumerate(bt["slots"], 1):
        if not (isinstance(s, dict) and so(s.get("src_a"))):
            loi.append("slot %d: thiếu src_a" % i); continue
        mau = lam_mau.kiem_khe(tu_goc, float(s["src_a"]))
        if mau:                                            # người dùng 30/11/2026: cảnh minh hoạ không được che lúc người nói tự làm động tác
            loi.append('slot %d (giây %.1f): che ĐOẠN LÀM MẪU (lời: "%s") — người nói đang tự làm / hướng dẫn động tác, cảnh minh hoạ sẽ che mất. '
                       'Dời khe sang đoạn GIẢI THÍCH (tác dụng, cơ chế, hậu quả) hoặc bỏ khe này' % (i, float(s["src_a"]), mau))
        cn = s.get("can")
        if cn is not None and not (isinstance(cn, dict) and all(isinstance(cn.get(k), str) and cn[k].strip() for k in ("ten", "tu_khoa", "mo_ta"))):
            loi.append('slot %d: "can" cần đủ ten, tu_khoa, mo_ta (đúng ba cột Tên clip / Từ khoá / Mô tả cảnh của kho)' % i)
        if cn:                                             # chọn cảnh mù: máy sẽ khớp kho, không cần clip / thieu
            continue
        c = s.get("clip", "")
        if c and cm and c not in cm:
            loi.append('slot %d: cảnh "%s" không có trong bảng chữ của kho (ghi đúng SỐ cảnh trong bảng)' % (i, c))
        th = s.get("thieu")
        if th is not None and not (isinstance(th, dict) and all(isinstance(th.get(k), str) and th[k].strip() for k in ("ten", "tu_khoa", "mo_ta"))):
            loi.append('slot %d: "thieu" cần đủ ten, tu_khoa, mo_ta' % i)
        if not c and not th:
            loi.append('slot %d: "clip" rỗng thì phải có "thieu"' % i)
    for c in bt["cta"]:
        if not (isinstance(c, dict) and c.get("type") in ("like", "follow") and so(c.get("src"))):
            loi.append("cta sai dạng: %r" % (c,))
    try:
        cat = json.load(open(may.NHAC_CAT, encoding="utf-8"))
    except (OSError, ValueError):
        cat = {}
    if cat and bt["nhac"] and not any(kho_tk.khong_dau(k) == kho_tk.khong_dau(bt["nhac"]) for k in cat):
        loi.append('"nhac": "%s" không có trong kho nhạc — chọn một trong: %s' % (bt["nhac"], " | ".join(cat)))
    if len(bt["slots"]) > 14:   # 15/12/2026: khong con gioi han 5 canh — so canh theo do dai (~1 canh / 15–18 s)
        nhac_nho.append("có %d cảnh b-roll — kiểm tra lại có cảnh nào gượng ép không" % len(bt["slots"]))
if not loi and any(isinstance(s, dict) and s.get("can") for s in bt["slots"]):
    import khop_canh                                       # chọn cảnh mù: máy so mô tả của AI với kho, điền cảnh có sẵn hoặc đánh dấu thiếu
    try:
        khop_canh.khop(bt)
    except Exception as e:                                 # noqa: BLE001 — không đọc được kho: không nộp, để chạy lại
        loi.append("máy chưa đọc được kho cảnh để khớp (%s) — chạy lại nop_bt.py sau ít phút" % str(e)[:200])
if loi:
    print("CHƯA NỘP — sửa %s rồi chạy lại:" % tam)
    for l in loi:
        print("  - " + l)
    sys.exit(1)
json.dump(bt, open(dich + ".tam", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.replace(dich + ".tam", dich)
print("ĐÃ NỘP bt/clip%d.json: %d drop, %d nhóm va_tu, %d cảnh (%d THIẾU — máy đã ghi nhận, bạn không cần làm gì thêm), nhạc “%s”, tiêu đề “%s”%s"
      % (n, len(bt["drops"]), len(bt["va_tu"]), len(bt["slots"]), sum(1 for s in bt["slots"] if s.get("thieu")), bt["nhac"], bt["title"]["text"],
         "".join(" | lưu ý: " + x for x in nhac_nho)))
