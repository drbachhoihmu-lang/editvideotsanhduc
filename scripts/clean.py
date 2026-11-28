# -*- coding: utf-8 -*-
"""Bo cac segment ao: qua nua so tu co do dai bang 0."""
import json
import os
import cfg

for n in range(1, cfg.NCLIPS + 1):
    p = "v%d.json" % n
    d = json.load(open(p, encoding="utf-8"))
    keep = []
    for s in d["segments"]:
        ws = s.get("words") or []
        zero = sum(1 for w in ws if w["e"] - w["s"] < 0.005)
        if ws and zero > 0.5 * len(ws):
            print("clip%d: bo doan ao -> %s" % (n, s["text"][:70]))
            continue
        keep.append(s)
    d["segments"] = keep
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
