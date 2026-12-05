# -*- coding: utf-8 -*-
"""CÀI ĐẶT ÂM THANH (tab "Âm thanh" của ứng dụng, người dùng 1/12/2026: "nhạc nền bị to mà không có cách nào sửa"; chỉnh bằng dB).

cai-dat.json "am_thanh" = {"nhac_bat": bool, "nhac_db": dB, "giong_db": dB, "ha_nhac": tỉ lệ}:
- nhac_bat: có ghép nhạc nền không.
- nhac_db : NHẠC NỀN to / nhỏ hơn mức cũ của kênh bao nhiêu dB (0 = như trước giờ: config "music_rel" −1 dB; −6 = nhỏ đi một nửa).
- giong_db: TIẾNG VIDEO GỐC = độ to cả video sau chuẩn hoá, lệch so với chuẩn −14 LUFS bao nhiêu dB (0 = −14 LUFS).
- ha_nhac : nhạc tự nhỏ đi khi đang nói (tỉ lệ nén của sidechaincompress: 2 nhẹ, 3 vừa — mức cũ, 6 mạnh).
Nhạc được đặt theo tiếng gốc rồi cả bản trộn mới chuẩn hoá, nên chỉnh "giong_db" không làm đổi tương quan nhạc / giọng.
Biến môi trường DSV_AM_THANH (JSON) ghi đè — dùng cho nút "Nghe thử" khi chưa bấm Lưu.
"""
import json, os
import may

MAC_DINH = {"nhac_bat": True, "nhac_db": 0, "giong_db": 0, "ha_nhac": 3}
KHOANG = {"nhac_db": (-24, 20), "giong_db": (-6, 3), "ha_nhac": (1, 8)}


def sach(d):
    kq = dict(MAC_DINH)
    for k, (a, b) in KHOANG.items():
        try:
            kq[k] = int(max(a, min(b, round(float((d or {}).get(k, kq[k]))))))
        except (TypeError, ValueError):
            pass
    kq["nhac_bat"] = bool((d or {}).get("nhac_bat", True))
    return kq


def doc():
    if os.environ.get("DSV_AM_THANH"):
        return sach(json.loads(os.environ["DSV_AM_THANH"]))
    return sach(may.cai_dat().get("am_thanh"))


def nhac_rel(goc):
    """Mức nhạc (dB so với bản dựng) = mức của video + phần chỉnh dB. None = không ghép nhạc."""
    a = doc()
    return goc + a["nhac_db"] if a["nhac_bat"] else None


def muc_lufs(goc=-14.0):
    return goc + doc()["giong_db"]
