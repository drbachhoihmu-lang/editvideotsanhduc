# -*- coding: utf-8 -*-
"""Tải cảnh minh hoạ từ Drive về <lô>/canh/ — CHỈ những cảnh đang cần (người dùng 22/11/2026: máy không giữ video kho,
"khi nào cần cái nào mới tải cái đó về"). Mỗi cảnh: tải bằng tài khoản Google của Ghép video Flow → chuẩn hoá 720x1280,
30 fps, 8 s, không tiếng (clip ngắn hơn thì chạy chậm lại cho đủ 8 s) → <lô>/canh/<tên file trong bảng chữ> và dải 5 khung
<lô>/canh/khung/<số>.jpg (0,8 / 2,4 / 4 / 5,6 / 7,2 s; cạnh đó <số>.id = id Drive của bản đã tải). Cảnh đã có trong lô và link trên
Sheet không đổi thì bỏ qua. Cả thư mục đi cùng lô khi dọn lô.
Dùng (DSV_BATCH = lô):
  PYGF tai_canh.py 187 299 TK279    tải các cảnh này (số hoặc mã TK) để XEM dải khung trước khi chọn
  PYGF tai_canh.py --clip N         tải mọi cảnh bản dựng clip N dùng (map.json) — dung.py tự gọi trước khi ghép cảnh
"""
import fcntl, json, os, re, subprocess, sys
import cfg, gf, kho_tk

DICH = cfg.W + "/canh"
TAM = DICH + "/_tam"


def ff(*a):
    return subprocess.run(a, capture_output=True, text=True)


def chuan_hoa(src, dst, khung):
    dur = float(ff("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src).stdout.strip() or 0)
    if dur <= 0:
        return "không đọc được video"
    pre = ""
    if dur < 7.9:                                              # clip 6 s của Flow -> chậm 1,33 lần cho đủ 8 s
        pre = "setpts=%.4f*PTS," % (1.3334 if 5.8 <= dur <= 6.3 else 8.0 / dur)
    vf = pre + "fps=30,scale=720:1280:force_original_aspect_ratio=increase:flags=lanczos,crop=720:1280,setsar=1,tpad=stop_mode=clone:stop_duration=0.2"
    tam = src[:-4] + ".chuan.mp4"                              # ghi tạm trong _tam, xong mới chuyển ra để mapbroll không thấy file dở
    r = ff("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-an", "-vf", vf, "-t", "8", "-c:v", "libx264", "-crf", "18",
           "-preset", "medium", "-pix_fmt", "yuv420p", "-threads", "2", tam)
    if r.returncode:
        if os.path.exists(tam):
            os.remove(tam)
        return "ffmpeg lỗi: " + r.stderr.strip()[-200:]
    os.replace(tam, dst)
    vao = [x for t in ("0.8", "2.4", "4", "5.6", "7.2") for x in ("-ss", t, "-i", dst)]
    loc = "".join("[%d:v]scale=180:320[k%d];" % (i, i) for i in range(5)) + "".join("[k%d]" % i for i in range(5)) + "hstack=inputs=5"
    ff("ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2", *vao, "-filter_complex", loc, "-frames:v", "1", "-q:v", "3", khung)
    return ""


def tai(ds):
    """Tải các cảnh (số hoặc mã TK) chưa có trong lô. -> danh sách lỗi (rỗng = đủ)."""
    cm = kho_tk.chi_muc()
    if any(a not in cm and a not in kho_tk.theo_ma(cm) for a in ds):    # cảnh người dùng vừa thêm link: đồng bộ bảng chữ rồi tra lại
        cm, _ = kho_tk.dong_bo(gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG))
    ma = kho_tk.theo_ma(cm)
    os.makedirs(DICH + "/khung", exist_ok=True); os.makedirs(TAM, exist_ok=True)
    loi = []
    for a in ds:
        so = a if a in cm else ma.get(a)
        if not so:
            loi.append("%s: không có trong bảng chữ của kho (cảnh chưa có link trên Sheet?)" % a); continue
        x = cm[so]; dst = "%s/%s" % (DICH, x["file"]); khung = "%s/khung/%s.jpg" % (DICH, so); nguon = "%s/khung/%s.id" % (DICH, so)
        with open("%s/%s.lock" % (TAM, so), "w") as khoa:     # dựng + người biên tập cùng cần một cảnh: tải lần lượt, không ghi đè file dở của nhau
            fcntl.flock(khoa, fcntl.LOCK_EX)
            da_co = os.path.exists(dst) and os.path.exists(khung)
            if da_co and os.path.exists(nguon) and open(nguon).read().strip() == x["drive_id"]:
                continue                                       # bản trong lô đúng là bản đang ghi trên Sheet (đổi link cảnh thì tải lại)
            src = "%s/%s.mp4" % (TAM, so)
            try:
                gf.tai_ve(x["drive_id"], src)
                e = chuan_hoa(src, dst, khung)
            except Exception as ex:                             # noqa: BLE001 — một cảnh lỗi không chặn các cảnh khác
                e = "tải lỗi: %s" % str(ex)[:200]
            for f in (src, src + ".part"):
                if os.path.exists(f):
                    os.remove(f)
            if e:
                loi.append("%s %s: %s" % (so, x.get("ten", ""), e)); continue
            open(nguon, "w").write(x["drive_id"])
            print("  đã tải %s %s %s%s" % (so, x.get("ma", ""), x.get("ten", ""), " (bản mới thay bản cũ trong lô)" if da_co else ""), flush=True)
    return loi


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--clip"] and len(a) == 2 and a[1].isdigit():
        m = json.load(open(cfg.W + "/map.json", encoding="utf-8"))
        ds = sorted({v[:3] for k, v in m.items() if re.fullmatch(r"%s_\d+" % a[1], k)})
    else:
        ds = [x for x in a if re.fullmatch(r"\d{3}|TK\d+", x)]
        if not ds or len(ds) != len(a):
            sys.exit(__doc__)
    loi = tai(ds)
    print("Cảnh của lô (%s): cần %d, lỗi %d." % (DICH, len(ds), len(loi)))
    for l in loi:
        print("  LỖI " + l)
    sys.exit(1 if loi else 0)
