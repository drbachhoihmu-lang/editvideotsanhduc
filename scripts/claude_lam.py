# -*- coding: utf-8 -*-
"""Ô "Claude làm" (mục Video, người dùng 29/12/2026 — giống ô cùng tên của app Ghép video Flow): máy dựng BẢN THÔ (cắt, màu, cảnh,
tiêu đề, nhạc; KHÔNG phụ đề, KHÔNG tiếng hiệu ứng), ghi mốc từng cảnh cạnh video để Claude làm tiếp; chỉ bản Claude làm mới lên Drive.

Cài đặt chung: cai-dat.json "claude_lam". Từng video ghi lại lúc BẮT ĐẦU dựng ở kiemtra/claude_lam.json — đổi ô tick sau đó không
làm lẫn bản thô với bản thường: {"<n>": {"tt": "cho" | "lay" | "xong", "out": "<video của Claude>", "luc": "29/12 10:05"}}.
Video không có trong file = dựng kiểu thường. Dựng lại / sửa màu thì về "cho": bản Claude cũ làm từ hình cũ nên không dùng nữa.
"""
import contextlib, json, os, shutil, time
import may


@contextlib.contextmanager
def _sua(W):
    """Đọc – sửa – ghi trong khoá: ứng dụng và bước dựng có thể cùng ghi."""
    os.makedirs(W + "/kiemtra", exist_ok=True)
    with open(W + "/kiemtra/claude_lam.lock", "a") as khoa:
        may.khoa(khoa)
        d = doc(W)
        yield d
        p = W + "/kiemtra/claude_lam.json"
        json.dump(d, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)


def doc(W):
    try:
        return json.load(open(W + "/kiemtra/claude_lam.json", encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def dat(W, n, tt, out=""):
    with _sua(W) as d:
        d[str(n)] = {"tt": tt, "out": out, "luc": time.strftime("%d/%m %H:%M")}


def ban_tho(W, n):
    """Video n được dựng kiểu "Claude làm"?"""
    return str(n) in doc(W)


def bat_dau_dung(W, n):
    """Gọi khi bắt đầu dựng: chốt kiểu dựng theo ô tick lúc này. → True nếu là bản thô cho Claude."""
    if may.cai_dat().get("claude_lam"):
        dat(W, n, "cho")
        return True
    if ban_tho(W, n):
        with _sua(W) as d:
            d.pop(str(n), None)
    return False


def tep_moc(final_dir, n):
    return "%s/clip%s.moc-canh.txt" % (final_dir, n)


def tep_ra(deliver, n):
    """Nơi Claude đặt video làm xong."""
    return "%s/claude/clip%s.mp4" % (deliver, n)


def ban_moi(deliver, n):
    """Video Claude làm từ ĐÚNG bản thô hiện tại (mới hơn bản thô) → đường dẫn; chưa có hoặc làm từ bản thô cũ → ""."""
    ra = tep_ra(deliver, n)
    try:
        return ra if os.path.getmtime(ra) >= os.path.getmtime("%s/final/clip%s.mp4" % (deliver, n)) else ""
    except OSError:
        return ""


def xuat(n):
    """Ghi cạnh video hai file cho Claude: clipN.moc-canh.txt (mốc cảnh + thẻ chữ, do final.py tính) và clipN.srt (phụ đề rời)."""
    import cfg, kho_tk
    W = cfg.W
    moc = json.load(open("%s/kiemtra/moc_canh_c%s.json" % (W, n), encoding="utf-8"))
    cm = kho_tk.chi_muc(); m = json.load(open(W + "/map.json", encoding="utf-8"))
    ra = tep_ra(cfg.DELIVER, n)
    L = ["DÀNH CHO CLAUDE — %s" % os.path.basename(os.path.dirname(os.path.normpath(W))),
         "Video này CHƯA có phụ đề và CHƯA có tiếng hiệu ứng; đã có sẵn: cắt, chỉnh màu, cảnh minh hoạ, tiêu đề, nhạc nền.",
         "Video  : %s/clip%s.mp4" % (cfg.OUT_FINAL, n),
         "Phụ đề : %s/clip%s.srt (đã soát chính tả, khớp giờ với video này)" % (cfg.OUT_FINAL, n),
         "Làm xong đặt ở: %s (giữ 30 khung/giây, không đổi độ dài)" % ra,
         "", "MỐC CẢNH (%d cảnh) — giây trong video này:" % len(moc["canh"])]
    for i, c in enumerate(moc["canh"], 1):
        so = str(m.get("%s_%d" % (n, c["khe"]), "")).split("_")[0]
        L.append("%2d. bắt đầu hiện %.2fs · đặt tiếng %.2fs · hết cảnh %.2fs · hiệu ứng vào: %s · cảnh %s %s"
                 % (i, c["bat_dau"], c["tieng"], c["het"], c["kieu"], so, cm.get(so, {}).get("ten", "")))
    L += ["", "THẺ CHỮ (%d thẻ) — đã nằm sẵn trong hình:" % len(moc["the"])]
    for t in moc["the"]:
        L.append(" - %s: hiện %.2fs · đặt tiếng %.2fs · hết %.2fs%s%s"
                 % (t["loai"], t["bat_dau"], t["tieng"], t["het"], " · “%s”" % t["chu"] if t["chu"] else "",
                    " · nằm ở chỗ phụ đề: đừng hiện phụ đề trong lúc này" if t["che_phu_de"] else ""))
    open(tep_moc(cfg.OUT_FINAL, n), "w", encoding="utf-8").write("\n".join(L) + "\n")
    shutil.copy("%s/clip%s.srt" % (cfg.OUT_SUB, n), "%s/clip%s.srt" % (cfg.OUT_FINAL, n))
    os.makedirs(os.path.dirname(ra), exist_ok=True)
    print("clip%s: bản thô cho Claude — đã ghi mốc %d cảnh, %d thẻ chữ" % (n, len(moc["canh"]), len(moc["the"])), flush=True)
