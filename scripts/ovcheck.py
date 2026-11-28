# -*- coding: utf-8 -*-
"""Kiem tra khong co the chu nao tran ra ngoai khung 1080."""
import os, subprocess, sys
import numpy as np
from PIL import Image
import cfg

W = cfg.W
OV, T = W + "/ov", W + "/ovbox"
EDGE = 8          # phai cach mep it nhat bao nhieu diem anh
CAP = 1000        # the cau nhan phinh toi da ~1004 -> cham nguong la chu bi cat
import json
# the tieu de cua so (kieu Anh Duc) co dinh rong 1033 px, chu tu thu co ben trong -> khong ap CAP
WIDE_OK = {"title"}

if __name__ == "__main__":
    os.makedirs(T, exist_ok=True)
    bad = []
    ovj = json.load(open(W + "/overlays.json", encoding="utf-8")) if os.path.exists(W + "/overlays.json") else {}
    kind = {"c%s_%d" % (c, i): o.get("type") for c, L in ovj.items() for i, o in enumerate(L, 1)}
    # chi kiem clip duoc chi dinh (python ovcheck.py 3 4): hai tien trinh dung song song cung ghi ovbox/*.png -> anh hong
    only = {"c%s_" % a for a in sys.argv[1:]}
    for f in sorted(x for x in os.listdir(OV) if x.endswith(".mov") and (not only or any(x.startswith(o) for o in only))):
        p = "%s/%s.png" % (T, f[:-4])
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.2", "-i", "%s/%s" % (OV, f),
                        "-frames:v", "1", "-y", p], check=True)
        a = np.asarray(Image.open(p).convert("RGBA"))
        cols = np.where((a[..., 3] > 30).any(axis=0))[0]
        if not len(cols):
            continue
        x0, x1 = int(cols[0]), int(cols[-1])
        w = x1 - x0
        # >= CAP nghia la the da phinh het co cho phep -> chu ben trong bi cat
        cap = 1081 if kind.get(f[:-4]) in WIDE_OK else CAP
        if x0 < EDGE or x1 > 1080 - EDGE or w >= cap:
            bad.append((f[:-4], x0, x1))
            print("LOI   %-10s x %4d..%4d rong %4d%s"
                  % (f[:-4], x0, x1, w, "  (chu bi cat)" if w >= cap else ""))
    print("xong: %d the tran" % len(bad))
    sys.exit(1 if bad else 0)
