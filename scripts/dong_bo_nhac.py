# -*- coding: utf-8 -*-
"""Đồng bộ KHO NHẠC NỀN từ tab "Nhạc Nền TSAnhDuc" của Sheet "Kho video minh họa" (người dùng 28/11/2026: danh sách nhạc mang
từ máy cũ sang): tải bài chưa có về <dữ liệu>/nhac/kho/, cắt khoảng lặng đầu / cuối bài thành bản ghép <dữ liệu>/nhac/kho/prep/
(bài mở đầu im → mỗi chỗ nối lặp bị lõm tiếng), lập catalog.json (ghep_bt.py + AI biên tập chọn nhạc theo tên) và KHO-NHAC.md.
Sheet + file nhạc chia sẻ công khai nên chưa đăng nhập Google vẫn chạy được.
Dùng: python dong_bo_nhac.py [--xem]
"""
import json, os, re, subprocess, sys
import gf, kho_tk, may

SHEET, TAB = kho_tk.SHEET_ID, "Nhạc Nền TSAnhDuc"
XEM = "--xem" in sys.argv
ten_tep = lambda ma, ten: "%s %s.mp3" % (ma, " ".join(w.capitalize() for w in kho_tk.khong_dau(ten).split()))


def dong_bo(ghi=print):
    hang = gf.doc_vung(SHEET, "'%s'!A1:H" % TAB)
    cat, loi = {}, []
    for r in hang[1:]:
        r = [str(c).strip() for c in r] + [""] * 8
        ma, ten, tu_khoa, mo_ta, _, dai, link = r[:7]
        fid = kho_tk.drive_id(link)
        if not re.fullmatch(r"NN\d+", ma) or not ten or not fid:
            continue
        goc, prep = "%s/kho/%s" % (may.NHAC, ten_tep(ma, ten)), "%s/kho/prep/%s" % (may.NHAC, ten_tep(ma, ten))
        if XEM:
            ghi("%s %s (%s s) — %s" % (ma, ten, dai, "đã có" if os.path.exists(prep) else "chưa tải")); continue
        try:
            if not os.path.exists(goc):
                gf.tai_ve(fid, goc); ghi("  đã tải %s %s" % (ma, ten))
            if not os.path.exists(prep):
                lang = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05"
                rr = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", goc, "-af", "%s,areverse,%s,areverse" % (lang, lang),
                                     "-c:a", "libmp3lame", "-b:a", "192k", prep + ".tam.mp3"], capture_output=True, text=True, creationflags=may.KHONG_CUA_SO)
                if rr.returncode:
                    raise RuntimeError(rr.stderr.strip()[-200:])
                os.replace(prep + ".tam.mp3", prep)
        except Exception as e:                               # noqa: BLE001 — một bài lỗi không chặn các bài khác
            loi.append("%s %s: %s" % (ma, ten, str(e)[:200])); continue
        cat[ten] = {"file": prep, "id": ma, "tu_khoa": tu_khoa, "mo_ta": mo_ta, "dai": dai, "drive_id": fid}
    if XEM:
        return cat, loi
    if cat:
        json.dump(cat, open(may.NHAC_CAT + ".tam", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(may.NHAC_CAT + ".tam", may.NHAC_CAT)
        md = "# Kho nhạc nền kênh Thạc sĩ Anh Đức\n\nChọn theo cảm xúc chủ đạo của video; ghi ĐÚNG tên bài vào trường \"nhac\".\n\n"
        md += "\n".join("- **%s** (%s, %s s) — %s Từ khoá: %s." % (t, x["id"], x["dai"], x["mo_ta"], x["tu_khoa"]) for t, x in cat.items()) + "\n"
        open(may.NHAC_MD, "w", encoding="utf-8").write(md)
    ghi("Kho nhạc: %d bài trong catalog, %d lỗi." % (len(cat), len(loi)))
    for l in loi:
        ghi("  LỖI " + l)
    return cat, loi


if __name__ == "__main__":
    _, loi = dong_bo()
    sys.exit(1 if loi else 0)
