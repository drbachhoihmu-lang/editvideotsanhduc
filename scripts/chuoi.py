# -*- coding: utf-8 -*-
"""Chạy lần lượt mấy script của bộ công cụ, cái trước lỗi thì dừng (thay `sh -c "A && B"` — Windows không có sh).
Dùng: python chuoi.py ap_kiemchung.py 3 -- kiem_tu_dong.py 3     (DSV_BATCH lấy từ môi trường)
"""
import os, subprocess, sys
import may  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
nhom, cur = [], []
for a in sys.argv[1:]:
    if a == "--":
        nhom.append(cur); cur = []
    else:
        cur.append(a)
nhom.append(cur)
for g in [g for g in nhom if g]:
    ma = subprocess.call([sys.executable, os.path.join(HERE, g[0])] + g[1:])
    if ma:
        sys.exit(ma)
