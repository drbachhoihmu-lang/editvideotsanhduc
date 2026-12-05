# -*- coding: utf-8 -*-
"""Chuẩn hoá âm lượng bằng loudnorm HAI LƯỢT: đo thật rồi áp chính xác.
Bảo đảm cả mức nghe (-14 LUFS) lẫn trần đỉnh (-1.5 dBTP). Không đụng vào hình.
"""
import json, re, subprocess, os, sys
import os
import cfg
import am_thanh

W = cfg.W
SRCDIR = W + "/final"
DST = W + "/final_ok"
I, TP, LRA = round(am_thanh.muc_lufs(-14.0), 1), -1.5, 11.0   # độ to: tab Âm thanh "tiếng video gốc" (100 % = −14 LUFS)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stderr


def measure(path):
    """Lượt 1: loudnorm in ra JSON các chỉ số đo được."""
    err = run(["ffmpeg", "-nostats", "-i", path, "-af",
               "loudnorm=I=%.1f:TP=%.1f:LRA=%.1f:print_format=json" % (I, TP, LRA),
               "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    return json.loads(m.group(0))


def truepeak(path):
    err = run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true",
               "-f", "null", "-"])
    i = re.findall(r"I:\s+(-?\d+\.\d+)\s+LUFS", err)
    p = re.findall(r"Peak:\s+(-?\d+\.\d+)\s+dBFS", err)
    return float(i[-1]), float(p[-1])


os.makedirs(DST, exist_ok=True)
for n in (int(x) for x in (sys.argv[1:] or range(1, cfg.NCLIPS + 1))):
    src = "%s/clip%d.mp4" % (SRCDIR, n)
    d = measure(src)
    af = ("loudnorm=I=%.1f:TP=%.1f:LRA=%.1f:"
          "measured_I=%s:measured_LRA=%s:measured_TP=%s:measured_thresh=%s:"
          "offset=%s:linear=true:print_format=summary"
          # loudnorm linear chi doi am luong, khong ha dinh -> chan dinh rieng.
          # level=disabled la bat buoc: neu khong alimiter tu keo gain len lai.
          ",alimiter=limit=0.813:attack=5:release=60:level=disabled"
          % (I, TP, LRA, d["input_i"], d["input_lra"], d["input_tp"],
             d["input_thresh"], d["target_offset"]))
    out = "%s/clip%d.mp4" % (DST, n)
    subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-af", af,
                    "-map", "0:v", "-map", "0:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-y", out], check=True)
    li, lp = truepeak(out)
    print("clip%d: %s -> %.1f LUFS | dinh %+.1f dBTP"
          % (n, d["input_i"], li, lp))
