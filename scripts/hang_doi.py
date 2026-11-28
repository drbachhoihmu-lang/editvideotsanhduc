# -*- coding: utf-8 -*-
"""Đọc / sửa file hàng đợi (lo/hang_doi.json) an toàn khi bảng theo dõi (app/app.py) và chuan_bi_lo.py cùng đụng vào:
mỗi lần sửa giữ khoá file, đọc lại bản mới nhất, sửa, ghi qua file tạm rồi đổi tên. Chỉ dùng thư viện chuẩn."""
import fcntl, json, os, re


def ma_nguon(ten):
    """Mã ngắn của video gốc, dùng làm đầu tên file giao "<mã> - <tiêu đề>.mp4": MVI_3977.MP4 -> "3977"; clip điện thoại
    copy_3752E2FD-E39A-….mov (22/11/2026: không có số MVI) -> "3752E2FD"; tên khác -> dãy số đầu tiên, không có thì tên bỏ đuôi."""
    goc = os.path.splitext(os.path.basename(ten))[0]
    m = re.fullmatch(r"copy_([0-9A-Fa-f]{8})-.*", goc) or re.search(r"(\d+)", goc)
    return m.group(1) if m else goc


def doc(p):
    try:
        return json.load(open(p, encoding="utf-8")).get("muc", [])
    except (OSError, ValueError):
        return []


def sua(p, ham):
    """Gọi ham(muc) — sửa TẠI CHỖ danh sách mục — trong lúc giữ khoá; trả lại giá trị ham trả."""
    with open(p + ".sua.lock", "w") as khoa:
        fcntl.flock(khoa, fcntl.LOCK_EX)
        muc = doc(p); kq = ham(muc)
        json.dump({"muc": muc}, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(p + ".tmp", p)
    return kq
