# -*- coding: utf-8 -*-
"""Kiểm tra phụ đề khớp giọng trên BẢN CUỐI: nhận giọng lại bản cuối bằng Whisper,
so từng từ với mốc phụ đề. Đồng thời liệt kê từ có trong phụ đề mà giọng không có
(dấu hiệu bị cắt mất từ). Dùng: python subcheck.py <thu_muc_lo> <so_clip> [<file_cuoi>]"""
import difflib, json, os, re, statistics, subprocess, sys, unicodedata
import os
import cfg

W, n = sys.argv[1], int(sys.argv[2])
fin = sys.argv[3] if len(sys.argv) > 3 else "%s/final/clip%d.mp4" % (W, n)
sys.path.insert(0, W)
from build import group_cues


def k(s):
    return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", s).lower())


wav = "%s/subchk_%d.wav" % (W, n)
js = "%s/subchk_%d.json" % (W, n)
subprocess.run(["ffmpeg", "-v", "error", "-i", fin, "-vn", "-ac", "1", "-ar", "16000",
                "-c:a", "pcm_s16le", "-y", wav], check=True)
HERE = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, HERE + "/verify.py", wav, js], check=True,
               capture_output=True)
heard = [(k(w), t) for w, t in json.load(open(js, encoding="utf-8"))]
d = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))
keeps = json.load(open("%s/v%d.meta.json" % (W, n), encoding="utf-8"))["keeps"]
sub = [(k(w), s) for c in group_cues(d["segments"], keeps) for (w, s, e) in c]

A, B = [w for w, _ in sub], [w for w, _ in heard]
lags, miss = [], []
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=A, b=B, autojunk=False).get_opcodes():
    if tag == "equal":
        lags += [sub[i1 + x][1] - heard[j1 + x][1] for x in range(i2 - i1)]
    elif tag in ("delete", "replace") and not (tag == "replace" and i2 - i1 == j2 - j1 == 1):
        miss.append("%.1fs: '%s' -> '%s'" % (sub[i1][1], " ".join(A[i1:i2]), " ".join(B[j1:j2])))
med = statistics.median(lags) * 1000 if lags else float("nan")
print("clip%d: khop %d/%d tu | phu de lech giong %+.0f ms (am = sub hien truoc)"
      % (n, len(lags), len(sub), med))
for m in miss:
    print("   nghi mat/khac:", m)
