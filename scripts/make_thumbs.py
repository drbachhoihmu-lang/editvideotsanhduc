# -*- coding: utf-8 -*-
"""Thumbnail: lay hinh tu ban da chinh mau (chua co sub) roi dan tieu de."""
import json, os, sys
import cfg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thumbs

PREP = cfg.W + "/prep"
OUT = cfg.OUT_THUMB
# thumbs.json: {"1": [giay_lay_hinh, "Tieu de tren thumbnail"], ...}
B4 = {int(k): (float(v[0]), v[1])
      for k, v in json.load(open(cfg.W + "/thumbs.json", encoding="utf-8")).items()}


def run(todo=None):
    tmp = cfg.W + "/thumbtmp"
    os.makedirs(tmp, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    for n in (todo or sorted(B4)):
        t, title = B4[n]
        f = thumbs.frame("%s/clip%d.mp4" % (PREP, n), t, "%s/f%d.png" % (tmp, n))
        thumbs.make(f, title, "%s/clip%d.jpg" % (OUT, n))


if __name__ == "__main__":
    run([int(a) for a in sys.argv[1:]] or None)
