# -*- coding: utf-8 -*-
"""Tách nền lô 6 (bản làm lại): key + khử ám xanh vừa phải + cân màu da theo
từng clip + LUT nhẹ cho toàn khung. Xuất bản trung gian 1080x1920."""
import json, os, subprocess, sys
import os
import cfg

SRC = cfg.SRC
W = cfg.W
OUT = W + "/prep"
BG = cfg.BG
BG_BLUR = "gblur=sigma=2.6,"   # lam mo hau canh cho chu va nguoi noi len
KEY = cfg.KEY
SIM, BLEND = 0.080, 0.06
# Lam sach mat na truoc khi ghep: median xoa dom ban tren phong, erosion/dilation
# (phep "mo") xoa cac mang nho, du mot lan erosion de an vien den quanh nguoi,
# gblur lam mem vien cho khoi bi cat nhu dan hinh.
ALPHA = ("median=radius=4," + "erosion," * 5 + "dilation," * 4 + "gblur=sigma=0.80")
CAL = json.load(open(W + "/skincal.json", encoding="utf-8"))
SHARP = "unsharp=9:9:0.30:9:9:0,unsharp=5:5:0.40:5:5:0"


def prescale(path):
    """Clip quay ra nho hon 1080 thi phong len TRUOC khi key, de cac buoc
    lam sach mat na (tinh bang diem anh) chay dung ti le."""
    w = (subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width", "-of", "csv=p=0", path],
                       capture_output=True, text=True).stdout.split() or [""])[0].strip(",")
    if w and int(w) < 1080:
        return "scale=1080:1920:flags=lanczos,"
    return ""


def build(n, srcfile):
    os.makedirs(OUT, exist_ok=True)
    r, g, b = CAL[str(n)]
    fc = ("[1:v]scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920," + BG_BLUR + "setsar=1[bg];"
          "[0:v]" + prescale("%s/%s" % (SRC, srcfile)) + "format=rgba,chromakey=%s:similarity=%.3f:blend=%.3f,"
          "format=rgba,split=2[k1][k2];"
          "[k1]alphaextract,%s,format=gray[al];"
          "[k2][al]alphamerge,format=rgba,"
          "despill=type=green:mix=0.5:expand=0,"
          "colorchannelmixer=rr=%.4f:gg=%.4f:bb=%.4f,"          # can mau da tung clip
          "scale=1080:1920:flags=lanczos,setsar=1[k];"
          "[bg][k]overlay=0:0:shortest=1,lut3d=ds_key.cube,%s[v]"
          % (KEY[n], SIM, BLEND, ALPHA, r, g, b, SHARP))
    subprocess.run(["ffmpeg", "-v", "error", "-i", "%s/%s" % (SRC, srcfile),
                    "-loop", "1", "-i", BG, "-filter_complex", fc,
                    "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "16",
                    "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-b:a", "256k", "-y",
                    "%s/clip%d.mp4" % (OUT, n)], check=True, cwd=W)
    print("clip%d xong" % n, flush=True)


if __name__ == "__main__":
    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".mov"))
    for a in (sys.argv[1:] or [str(i) for i in range(1, cfg.NCLIPS + 1)]):
        build(int(a), files[int(a) - 1])
