# -*- coding: utf-8 -*-
"""CHỈ SỬA MÀU một video ĐÃ DỰNG XONG theo thông số chỉnh màu đã lưu (tab Chỉnh màu) — người dùng 04/12/2026.

Không phủ màu lên bản cuối (màu mới sẽ chồng lên màu cũ, nhuộm luôn phụ đề / cảnh minh hoạ / thẻ chữ). Làm lại đúng lớp hình
người nói rồi ghép lại với mọi thứ đã có:
  chinh_mau (prep_mau -> prep_dep mới) -> ghép hình mới với TIẾNG ĐÃ LỌC ỒN cũ (prep_dn, không lọc ồn lại) -> thumb_cuaso
  -> final.py (cắt, cảnh, thẻ chữ, phụ đề như cũ) -> lấy TIẾNG của bản cuối cũ (final_ok: nhạc + độ to đã chuẩn) ghép vào hình mới
  -> vuong (nếu khung vuông) -> chép ra thư mục giao.
Bỏ hẳn các bước đo kiểm (avsync, remeasure_dense, clickcheck, envsync, soat_cuoi, srt): mốc cắt và tiếng không đổi nên kết quả
đo lần dựng đầu vẫn đúng; avdelay.json của lần đó final.py vẫn dùng.
Tiến độ ghi vào kiemtra/sua_mau.json (ứng dụng đọc). Dùng: DSV_BATCH=<lam-viec> python sua_mau.py N [N ...]
"""
import json, os, shutil, subprocess, sys, time
import cfg, may, claude_lam

HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; W = cfg.W
TT = W + "/kiemtra/sua_mau.json"
T0 = time.time()


def ghi(**k):
    d = {"bat_dau": T0, "buoc": "", "xong": None, "loi": None}
    d.update(k)
    json.dump(d, open(TT + ".tam", "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(TT + ".tam", TT)


def sh(args, cwd=None):
    r = subprocess.run([PY, os.path.join(HERE, args[0])] + [str(a) for a in args[1:]], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=cwd, env=dict(os.environ, DSV_BATCH=W, PYTHONUTF8="1"))
    if r.returncode:
        raise RuntimeError("%s: %s" % (args[0], (r.stdout + r.stderr).strip()[-600:]))
    return r.stdout


def ff(args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError("ffmpeg: %s" % r.stderr.strip()[-600:])


def do(p, luong, muc):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", luong, "-show_entries", "stream=" + muc, "-of", "csv=p=0", p],
                       capture_output=True, text=True).stdout.split()
    try:
        return float((r or ["0"])[0].strip(","))
    except ValueError:
        return 0.0


def run(n, i, tong):
    nhan = lambda s: ghi(buoc=("Video %d/%d: " % (i, tong) if tong > 1 else "") + s)
    mau, dep, dn = ["%s/%s/clip%d.mp4" % (W, d, n) for d in ("prep_mau", "prep_dep", "prep_dn")]
    ok = "%s/final_ok/clip%d.mp4" % (W, n)
    for p in (mau, dn, ok):
        if not os.path.exists(p):
            raise RuntimeError("thiếu %s — video này chưa dựng xong, dùng cách dựng lại đầy đủ" % os.path.relpath(p, W))
    nhan("chỉnh màu hình người nói (1/3)")
    moi = "%s/prep_dep/clip%d.moi.mp4" % (W, n)
    os.makedirs(W + "/prep_dep", exist_ok=True)
    sh(["chinh_mau.py", mau, moi], cwd=W)
    dn_moi = "%s/prep_dn/clip%d.moi.mp4" % (W, n)
    ff(["-i", moi, "-i", dn, "-map", "0:v", "-map", "1:a", "-c", "copy", dn_moi])   # hình mới + tiếng đã lọc ồn của lần dựng trước
    if abs(do(dn_moi, "a:0", "start_time") - do(dn, "a:0", "start_time")) > 0.03 or abs(do(dn_moi, "v:0", "duration") - do(dn, "v:0", "duration")) > 0.1:
        os.remove(dn_moi); os.remove(moi)
        raise RuntimeError("hình mới không khớp mốc thời gian của hình cũ — giữ nguyên video, dùng cách dựng lại đầy đủ")
    if os.path.exists(dep):
        os.makedirs(W + "/prep_dep_cu", exist_ok=True); os.replace(dep, "%s/prep_dep_cu/clip%d.mp4" % (W, n))
    os.replace(moi, dep)
    link = "%s/prep/clip%d.mp4" % (W, n)
    if os.path.islink(link) or os.path.exists(link):
        os.unlink(link)                                    # nối cứng tới prep_dn cũ: gỡ trước khi thay file
    os.replace(dn_moi, dn)
    os.makedirs(W + "/prep", exist_ok=True); may.noi(dn, link)
    nhan("ghép lại cảnh, thẻ chữ, phụ đề (2/3)")
    sh(["thumb_cuaso.py", n])                              # ảnh bìa lấy từ hình người nói → theo màu mới
    sh(["final.py", n])
    nhan("xuất file (3/3)")
    hinh = "%s/final/clip%d.mp4" % (W, n); ok_moi = "%s/final_ok/clip%d.moi.mp4" % (W, n)
    ff(["-i", hinh, "-i", ok, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", ok_moi])   # tiếng bản cuối cũ: nhạc + độ to giữ nguyên
    if abs(do(ok_moi, "v:0", "duration") - do(ok, "v:0", "duration")) > 0.07:
        os.remove(ok_moi)
        raise RuntimeError("bản mới dài khác bản cũ (%.2f s so với %.2f s) — giữ nguyên bản cũ, dùng cách dựng lại đầy đủ"
                           % (do(hinh, "v:0", "duration"), do(ok, "v:0", "duration")))
    os.makedirs(W + "/final_ok_cu", exist_ok=True); os.replace(ok, "%s/final_ok_cu/clip%d.mp4" % (W, n))
    os.replace(ok_moi, ok)
    src = ok
    if cfg.VUONG:
        sh(["vuong.py", n]); src = "%s/final_vuong/clip%d.mp4" % (W, n)
    os.makedirs(cfg.OUT_FINAL, exist_ok=True); shutil.copy(src, "%s/clip%d.mp4" % (cfg.OUT_FINAL, n))
    if claude_lam.ban_tho(W, n):                           # bản thô đổi màu rồi: Claude phải làm lại từ bản mới
        claude_lam.dat(W, n, "cho"); claude_lam.xuat(n)
    print("XONG sua mau clip%d: %.0f giay" % (n, time.time() - T0), flush=True)


if __name__ == "__main__":
    ds = [int(a) for a in sys.argv[1:]]
    try:
        ghi(buoc="chờ máy rảnh (đang dựng video khác)")
        with may.giu("nang"):                              # mỗi lúc một việc nặng, như dây chuyền
            for i, n in enumerate(ds, 1):
                run(n, i, len(ds))
        ghi(buoc="xong", xong=time.time())
    except Exception as e:                                 # noqa: BLE001
        ghi(buoc="lỗi", loi=str(e)[:500], xong=time.time())
        print("LOI sua mau: %s" % e, flush=True)
        sys.exit(1)
