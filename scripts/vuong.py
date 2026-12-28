# -*- coding: utf-8 -*-
"""Đóng bản dựng NGANG 16:9 đã xong (final_ok/clipN.mp4) vào khung VUÔNG 1:1 — bước cuối của dung.py khi cfg.VUONG
(người dùng 22/11/2026: nguồn quay ngang thì edit như thường ra video ngang, khúc cuối mới đưa vào tỷ lệ 1:1).

Bố cục 1080x1080: video phóng PHONG lần (125 %) nằm giữa, cắt đều hai mép trái/phải (mất 10 % mỗi bên); hai dải màu NEN
trên/dưới (mỗi dải ~15 %) chứa tiêu đề suốt video: câu 1 ở dải trên, câu 2 ở dải dưới, chữ trắng viền đen, từ khoá tô màu
nhấn của phụ đề. Phụ đề, cảnh minh hoạ, nhạc đã nằm sẵn trong bản ngang nên đi theo video.

Hai câu tiêu đề lấy từ bt/clipN.json: title.vuong = ["CÂU TRÊN", "CÂU DƯỚI"] (người biên tập tách theo ý), title.nhan =
["TỪ KHOÁ", ...] (tô màu; không có thì chữ trắng hết). Thiếu title.vuong: dòng đầu của title.lines ở trên, các dòng còn lại
nối thành câu dưới; chỉ có một dòng thì chia đôi theo số chữ.

Ra: final_vuong/clipN.mp4 + ảnh bìa vuông <deliver>/thumb/clipN.jpg. Dùng: python vuong.py N [N ...]   (DSV_BATCH = lô)
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import cfg, may

S, PHONG, NEN = 1080, 1.25, "#1E3A2F"          # cạnh khung vuông, độ phóng video ngang, màu hai dải
LE, CHU_MAX, VIEN = 50, 0.42, 4                # lề trái/phải của chữ (px), chữ cao tối đa so với dải, viền chữ (px)
VH = round(S * 9 / 16 * PHONG / 2) * 2         # chiều cao video trong khung (760)
DAI = (S - VH) // 2                            # độ dày mỗi dải (160)


def hai_cau(t):
    """Tiêu đề của bt/clipN.json -> (câu trên, câu dưới), in hoa."""
    if len(t.get("vuong") or []) == 2:
        return [x.strip().upper() for x in t["vuong"]]
    lines = [x.strip() for x in t.get("lines") or [] if x.strip()]
    if len(lines) >= 2:
        return lines[0].upper(), " ".join(lines[1:]).upper()
    tu = t["text"].split(); k = (len(tu) + 1) // 2
    return " ".join(tu[:k]).upper(), " ".join(tu[k:]).upper()


def manh(cau, nhan):
    """Tách câu thành các mảnh (chữ, có tô màu không) theo danh sách từ khoá."""
    kq, i = [], 0
    while i < len(cau):
        k = next((x for x in nhan if x and cau.startswith(x, i)), None)
        if k:
            kq.append((k, True)); i += len(k)
        else:
            j = min([cau.find(x, i) for x in nhan if x and cau.find(x, i) > i] or [len(cau)])
            kq.append((cau[i:j], False)); i = j
    return kq


def ve_chu(n, t):
    """Ảnh trong suốt 1080x1080 chỉ có hai câu tiêu đề (hai dải màu do ffmpeg tô)."""
    st = cfg.C.get("sub", {})
    font = may.phong(st.get("font", "Montserrat Black"))
    nhan = sorted((x.strip().upper() for x in t.get("nhan") or []), key=len, reverse=True)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); co_ds = []
    if cfg.C.get("an_tieu_de", may.cai_dat().get("an_tieu_de", False)):   # 21/12/2026: Cài đặt "Không hiện tiêu đề" -> hai dải để trống
        p = "%s/final_vuong/chu%d.png" % (cfg.W, n); im.save(p)
        return p, [0, 0]
    for cau, cy in zip(hai_cau(t), (DAI / 2, S - DAI / 2)):
        co = int(DAI * CHU_MAX)                # mỗi câu tự thu nhỏ cho vừa bề ngang
        while co > 20 and d.textlength(cau, font=ImageFont.truetype(font, co)) > S - 2 * LE:
            co -= 1
        f = ImageFont.truetype(font, co); x = (S - d.textlength(cau, font=f)) / 2; co_ds.append(co)
        for chu, to in manh(cau, nhan):
            d.text((x, cy), chu, font=f, fill=st.get("hl", "#EDFE06") if to else "white", anchor="lm", stroke_width=VIEN, stroke_fill="black")
            x += d.textlength(chu, font=f)
    p = "%s/final_vuong/chu%d.png" % (cfg.W, n); im.save(p)
    return p, co_ds


def run(n):
    src = "%s/final_ok/clip%d.mp4" % (cfg.W, n); dst = "%s/final_vuong/clip%d.mp4" % (cfg.W, n)
    os.makedirs(cfg.W + "/final_vuong", exist_ok=True)
    t = json.load(open("%s/bt/clip%d.json" % (cfg.W, n), encoding="utf-8"))["title"]
    chu, co_ds = ve_chu(n, t)
    fc = ("[0:v]scale=-2:%d:flags=lanczos,crop=%d:%d,pad=%d:%d:0:%d:color=%s,setsar=1[n];[n][1:v]overlay=0:0:format=auto,%s[v]"
          % (VH, S, VH, S, S, DAI, NEN.replace("#", "0x"), cfg.MAU_HD))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", chu, "-filter_complex", fc, "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "30"] + cfg.NHAN_HD +
                   ["-c:a", "copy", "-movflags", "+faststart", dst], check=True)
    dem = lambda p: int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                                        "stream=nb_read_packets", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip() or 0)
    a, b = dem(src), dem(dst)
    if abs(a - b) > 1:
        sys.exit("clip%d: ban vuong %d khung, ban ngang %d khung -> hong" % (n, b, a))
    os.makedirs(cfg.OUT_THUMB, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", dst, "-frames:v", "1", "-q:v", "3", "%s/clip%d.jpg" % (cfg.OUT_THUMB, n)], check=True)
    print("clip%d: khung vuong %dx%d, video %d%% cao %d px, moi dai %d px, chu tieu de %d / %d px -> %s"
          % (n, S, S, round(PHONG * 100), VH, DAI, co_ds[0], co_ds[1], dst), flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        run(int(a))
