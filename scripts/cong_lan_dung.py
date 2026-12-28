# -*- coding: utf-8 -*-
"""Cộng cột "Số lần dùng" trên tab Kho Thần Kinh cho các cảnh mà video VỪA GIAO đã dùng — để bộ dò (tim_canh.py) và người
biên tập ưu tiên cảnh ít dùng, xoay vòng cảnh giữa các video (giống Ghép video Flow). Lấy cảnh thật sự đã dựng từ map.json
(không phải từ bt), tra mã TK của từng số cảnh trong bảng chữ (kho_tk.chi_muc); cảnh kho cũ 001–087 và cảnh mã MH không có
trên tab Kho Thần Kinh thì bỏ qua. Video đã cộng được nhớ trong kiemtra/da_cong_lan_dung.json — chạy lại không cộng hai lần.
Dùng: PYGF cong_lan_dung.py N [N ...] [--xem]     (DSV_BATCH = lô; chạy ngay sau khi giao video N lên Drive)
"""
import json, os, re, sys
import cfg, gf, kho_tk

W = cfg.W
XEM = "--xem" in sys.argv
p_da = W + "/kiemtra/da_cong_lan_dung.json"
da = json.load(open(p_da)) if os.path.exists(p_da) else []
m = json.load(open(W + "/map.json", encoding="utf-8"))
cm = kho_tk.chi_muc()
kho = kho_tk.tu_hang(gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG))
theo_tk = {d["tk"]: d for d in kho}
cong = {}
for n in [int(a) for a in sys.argv[1:] if a.isdigit()]:
    if n in da:
        print("clip%d: đã cộng lần trước, bỏ qua" % n); continue
    for k, manh in m.items():
        if re.fullmatch(r"%d_\d+" % n, k):
            tk = cm.get(manh.split("_")[0], {}).get("ma")
            if tk in theo_tk:
                cong[tk] = cong.get(tk, 0) + 1
    da.append(n)
for tk, c in sorted(cong.items()):
    d = theo_tk[tk]; cu = int(float(d["so_lan"] or 0))
    print("%s %s: %d → %d" % (tk, d["ten"], cu, cu + c))
    if not XEM:
        gf.ghi_vung(kho_tk.SHEET_ID, "'%s'!H%d" % (kho_tk.TAB, d["dong"]), [[cu + c]])
if not XEM:
    json.dump(da, open(p_da, "w"))
print("(--xem: chưa ghi gì)" if XEM else "Đã cộng số lần dùng cho %d cảnh." % len(cong))
