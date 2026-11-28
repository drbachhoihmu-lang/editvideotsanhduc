# -*- coding: utf-8 -*-
"""Đo vị trí cằm của từng clip để đặt thẻ danh sách xuống dưới miệng.

Ghi ra chin.json: {"1": 53.2, ...} = vị trí đặt mép trên thẻ, tính theo % chiều cao.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
import os
import cfg

W = cfg.W
SRC = cfg.SRC
# Do tren FILE GOC (phong xanh): nen moi mau go am nen mat na da bat nham ca nen.
TIMES = (8, 15, 22, 29)
GAP = 30            # cách cằm bao nhiêu điểm ảnh
SUB_TOP = 1415      # mép trên của phụ đề, thẻ không được chạm vào


def chin_y(path, t):
    # ep ve 1080x1920: co clip quay ra nho hon, neu khong toa do se sai
    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1",
                    "-vf", "scale=1080:1920", "-update", "1", "-y", W + "/chin.png"],
                   check=True)
    a = np.asarray(Image.open(W + "/chin.png").convert("RGB")).astype(float)
    band = a[:, 300:780]
    m = (band[:, :, 0] > band[:, :, 2] + 28) & (band[:, :, 0] > 95) & (band[:, :, 0] < 240)
    rows = np.where(m.sum(axis=1) > 60)[0]
    if not len(rows):
        return None
    gaps = np.where(np.diff(rows) > 25)[0]
    return int(rows[gaps[0]] if len(gaps) else rows[-1])


if __name__ == "__main__":
    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".mov"))
    out = {}
    for n in range(1, len(files) + 1):
        p = "%s/%s" % (SRC, files[n - 1])
        ys = [y for y in (chin_y(p, t) for t in TIMES) if y]
        y = int(np.median(ys))
        top = (y + GAP) / 1920.0 * 100.0
        out[str(n)] = round(top, 1)
        print("clip%d: cam y=%d -> dat the o %.1f%%" % (n, y, top))
    json.dump(out, open(W + "/chin.json", "w"), indent=1)
