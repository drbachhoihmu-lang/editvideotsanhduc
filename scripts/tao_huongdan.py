# -*- coding: utf-8 -*-
"""Sinh huong dan cho AI bien tap + AI xem lai sau kiem_tu_dong.py (kieu Anh Duc; mep/phude = kiem tay cu)
tu mau references/mau-anhduc/*.md.
-> <lo>/bt/huongdan_clipN.md, <lo>/kiemtra/huongdan_xemlai_cN.md, <lo>/kiemtra/huongdan_{mep,phude}_cN.md
Goi y nhac: xoay vong theo thu tu clip de hai clip ke khong trung bai (AI duoc doi neu cam xuc khong hop, ghi ly do).
Dung: python tao_huongdan.py N [N ...]   (DSV_BATCH = lo; can clips.json + audio/vN.wav)
"""
import json, os, sys, wave
import cfg, kho_tk, may

HERE = may.HERE
MAU = may.GOC + "/references/mau-anhduc"
UU_TIEN = ["sang gia dinh", "san nha chieu me", "rainy night dan ty ba", "sang vuon cong b 60s cham"]   # vòng xoay đã dùng ở máy cũ
try:
    _cat = list(json.load(open(may.NHAC_CAT, encoding="utf-8")))
except (OSError, ValueError):
    _cat = []
VONG = [t for u in UU_TIEN for t in _cat if kho_tk.khong_dau(t) == u] or _cat

clips = json.load(open(cfg.W + "/clips.json", encoding="utf-8"))
q = lambda p: '"%s"' % p
for n in [int(a) for a in sys.argv[1:]]:
    with wave.open("%s/audio/v%d.wav" % (cfg.W, n)) as w:
        dai = w.getnframes() / w.getframerate()
    goi_y = ""
    if VONG:
        goi_y = ("Gợi ý xoay vòng cho clip này: \"%s\" (clip kề: \"%s\" / \"%s\") — đổi nếu cảm xúc không hợp, ghi lý do."
                 % (VONG[(n - 1) % len(VONG)], VONG[(n - 2) % len(VONG)], VONG[n % len(VONG)]))
    chay0 = "%s %s" % (q(may.PY), q(HERE + "/chay.py"))
    sub = {"{N}": str(n), "{LO}": cfg.W, "{GOC}": clips[str(n)], "{DAI}": "%.0f" % dai, "{S}": HERE, "{PY}": q(may.PY),
           "{CHAY0}": chay0, "{CHAY}": "%s %s" % (chay0, q(cfg.W)), "{HO_SO}": may.GOC + "/references",
           "{KHO_MD}": may.KHO_MD, "{NHAC_MD}": may.NHAC_MD, "{NHAC_CAT}": may.NHAC_CAT, "{NHAC_GOI_Y}": goi_y,
           # mẫu kiểm tay cũ (mep / phude) còn dùng tên cũ
           "{PYMLX}": q(may.PY_WHISPER), "{PYGF}": may.PY_GOOGLE}
    for mau, dst in (("bientap", "bt/huongdan_clip%d.md"), ("xemlai", "kiemtra/huongdan_xemlai_c%d.md"),
                     ("mep", "kiemtra/huongdan_mep_c%d.md"), ("phude", "kiemtra/huongdan_phude_c%d.md")):
        s = open(os.path.join(MAU, mau + ".md"), encoding="utf-8").read()
        for k, v in sub.items():
            s = s.replace(k, v)
        p = os.path.join(cfg.W, dst % n); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(s)
    print("clip%d: bt/huongdan_clip%d.md + kiemtra/huongdan_{xemlai,mep,phude}_c%d.md" % (n, n, n))
