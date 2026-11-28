# -*- coding: utf-8 -*-
"""Do mau xanh cua phong tung clip de chon mau key."""
import os, subprocess
import numpy as np
from PIL import Image
import cfg

SRC = cfg.SRC
T = cfg.W + "/kp"

if __name__ == "__main__":
    os.makedirs(T, exist_ok=True)
    found = {}
    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".mov"))
    for n, f in enumerate(files, 1):
        cols = []
        for t in (8, 18, 30):
            p = "%s/%d_%d.png" % (T, n, t)
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "%s/%s" % (SRC, f),
                            "-frames:v", "1", "-y", p], check=True)
            a = np.asarray(Image.open(p).convert("RGB")).astype(float)
            # vung chac chan la phong: dai tren cung + hai coc tren
            z = np.concatenate([a[30:200, 30:1050].reshape(-1, 3),
                                a[200:700, 20:150].reshape(-1, 3),
                                a[200:700, 930:1060].reshape(-1, 3)])
            g = z[(z[:, 1] > z[:, 0] + 40) & (z[:, 1] > z[:, 2] + 30)]
            cols.append(np.median(g, axis=0))
        m = np.median(np.array(cols), axis=0)
        r, g, b = (int(round(x)) for x in m)
        found["%d" % n] = "0x%02X%02X%02X" % (r, g, b)
        print("clip%d  R%3d G%3d B%3d  -> 0x%02X%02X%02X   (%s)"
              % (n, r, g, b, r, g, b, f[:16]))
    cfg.save(key=found)
    print("")
    print("Da ghi mau key vao config.json")
