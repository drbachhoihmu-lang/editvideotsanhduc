# -*- coding: utf-8 -*-
"""Cân màu da sau khi tách nền: đo tông da của từng clip rồi tính hệ số
đưa về đúng tông da của các clip quay trong phòng thật (không phông xanh).
Nhờ vậy 5 clip cùng một tông và hết ám xanh."""
import json, os, subprocess
import numpy as np
from PIL import Image
import os
import cfg

D = cfg.SRC
KEY = cfg.KEY
SIM, BLEND = 0.080, 0.06
DESPILL = "despill=type=green:mix=0.5:expand=0"
REF = np.array([152.0, 114.0, 90.0])     # tông da tham chiếu (lô 4, phòng thật)
TIMES = (8, 18, 28)
FS = sorted(f for f in os.listdir(D) if f.lower().endswith(".mov"))


def skin_rgb(n, t):
    """Xuat frame da tach nen ra PNG co kenh trong suot, chi do tren vung nguoi."""
    vf = ("chromakey=%s:similarity=%.3f:blend=%.3f,%s,"
          "scale=1080:1920:flags=lanczos,format=rgba" % (KEY[n], SIM, BLEND, DESPILL))
    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "%s/%s" % (D, FS[n - 1]),
                    "-vf", vf, "-frames:v", "1", "-update", "1", "-y", "cal.png"], check=True)
    a = np.asarray(Image.open("cal.png").convert("RGBA")).astype(float)[200:1500]
    rgb, al = a[:, :, :3], a[:, :, 3]
    m = (al > 200) & (rgb[:, :, 0] > rgb[:, :, 2] + 25) & (rgb[:, :, 0] > 90) & (rgb[:, :, 0] < 235)
    return rgb[m].mean(0) if m.sum() > 300 else None


if __name__ == "__main__":
    out = {}
    for n in sorted(KEY):
        vals = [v for v in (skin_rgb(n, t) for t in TIMES) if v is not None]
        m = np.mean(vals, axis=0)
        # tach lam 2 phan: can bang mau (giu nguyen do sang) va do sang tong the
        bal = (REF / m) / ((REF.mean() / m.mean()))
        bright = float(np.clip(REF.mean() / m.mean(), 0.88, 1.08))
        s = np.clip(bal, 0.9, 1.1) * bright
        out[str(n)] = [round(float(x), 4) for x in s]
        print("clip%d da do duoc R%.0f G%.0f B%.0f -> he so %.3f %.3f %.3f (do sang %.2f)"
              % (n, *m, *s, bright))
    json.dump(out, open("skincal.json", "w"), indent=1)
