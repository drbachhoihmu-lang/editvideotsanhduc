# -*- coding: utf-8 -*-
"""Sinh huong dan cho agent bien tap + agent xem lai sau kiem_tu_dong.py (kieu Anh Duc; mep/phude = kiem tay cu)
tu mau references/mau-anhduc/*.md.
-> <lo>/bt/huongdan_clipN.md, <lo>/kiemtra/huongdan_mep_cN.md, <lo>/kiemtra/huongdan_phude_cN.md
Goi y nhac: xoay vong theo thu tu clip de hai clip ke khong trung bai (agent duoc doi neu cam xuc khong hop, ghi ly do).
Dung: python tao_huongdan.py N [N ...]   (DSV_BATCH = lo; can clips.json + audio/vN.wav)
"""
import json, os, sys, wave
import cfg, gf

HERE = os.path.dirname(os.path.abspath(__file__))
MAU = os.path.join(HERE, "..", "references", "mau-anhduc")
HOME = os.path.expanduser("~/AI/ds-video-vertical")
VONG = ["Sang Gia Dinh", "San Nha Chieu Me", "Rainy Night Dan Ty Ba", "Sang Vuon Cong B (60s cham)"]

clips = json.load(open(cfg.W + "/clips.json", encoding="utf-8"))
for n in [int(a) for a in sys.argv[1:]]:
    with wave.open("%s/audio/v%d.wav" % (cfg.W, n)) as w:
        dai = w.getnframes() / w.getframerate()
    goi = VONG[(n - 1) % len(VONG)]
    sub = {"{N}": str(n), "{LO}": cfg.W, "{GOC}": clips[str(n)], "{DAI}": "%.0f" % dai, "{S}": HERE,
           "{PY}": HOME + "/.venv/bin/python", "{PYMLX}": HOME + "/.venv-mlx/bin/python", "{PYGF}": gf.PYGF,
           "{NHAC_GOI_Y}": "Gợi ý xoay vòng cho clip này: \"%s\" (clip kề: \"%s\" / \"%s\") — đổi nếu cảm xúc không hợp, ghi lý do."
                           % (goi, VONG[(n - 2) % len(VONG)], VONG[n % len(VONG)])}
    for mau, dst in (("bientap", "bt/huongdan_clip%d.md"), ("xemlai", "kiemtra/huongdan_xemlai_c%d.md"),
                     ("mep", "kiemtra/huongdan_mep_c%d.md"), ("phude", "kiemtra/huongdan_phude_c%d.md")):
        s = open(os.path.join(MAU, mau + ".md"), encoding="utf-8").read()
        for k, v in sub.items():
            s = s.replace(k, v)
        p = os.path.join(cfg.W, dst % n); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(s)
    print("clip%d: bt/huongdan_clip%d.md + kiemtra/huongdan_{xemlai,mep,phude}_c%d.md" % (n, n, n))
