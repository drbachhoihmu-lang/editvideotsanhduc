# -*- coding: utf-8 -*-
"""Cap nhat BAO-CAO.md cua thu muc giao (cfg.OUT_FINAL/..) tu ket qua day chuyen: bang tung clip (tieu de, do dai, nhac,
hinh-tieng, phu de, trang thai) lay tu dong "XONG clipN" trong kiemtra/dc/day_chuyen.log + bt/clipN.json; muc (5) "can nghe
lai / y khoa" cua bao_cao nguoi bien tap; ghi chu tay cua dieu phoi trong kiemtra/ghi_chu_bao_cao.md (neu co).
Giu nguyen phan dau file (truoc bang) va cot File goc / Dai goc cua bang cu. Dung: python bao_cao_lo.py
"""
import json, os, re
import cfg

W = cfg.W
OUT = os.path.dirname(os.path.normpath(cfg.OUT_FINAL))
P = OUT + "/BAO-CAO.md"
cu = open(P, encoding="utf-8").read()
dau = cu.split("| Clip |")[0].rstrip() + "\n\n"
goc = {}
for l in cu.split("\n"):
    m = re.match(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \|(.*)$", l)
    if m:
        goc[int(m.group(1))] = (m.group(2).strip(), m.group(3).strip(), l)

xong = {}
log = W + "/kiemtra/dc/day_chuyen.log"
for l in open(log, encoding="utf-8", errors="replace"):
    m = re.search(r"XONG clip(\d+): (\{.*\})", l)
    if m:
        try:
            xong[int(m.group(1))] = json.loads(m.group(2))
        except ValueError:
            pass

def ms(v):
    return "—" if v is None else ("%+d ms" % v).replace("-", "−")

def phut(s):
    return "%d:%02d" % (int(s) // 60, round(s) % 60) if s else "—"

dong, nghe = [], []
for n in sorted(goc):
    fg, dg, l_cu = goc[n]
    bp = "%s/bt/clip%d.json" % (W, n)
    bt = json.load(open(bp, encoding="utf-8")) if os.path.exists(bp) else {}
    r = xong.get(n)
    if r is None and "XONG" in l_cu:   # clip dung tay truoc day chuyen (vd clip 1 ban thu) -> giu dong cu
        dong.append(l_cu)
    else:
        tt = (bt.get("title") or {}).get("text", "—") if bt else "—"
        if r:
            pd = re.search(r"trung binh ([+-]?\d+) ms", r.get("phu_de", ""))
            av = r.get("av_sau") if r.get("av_sau") is not None else r.get("av_truoc")
            nhac = os.path.splitext(r.get("nhac") or "—")[0]
            tr = "XONG" if os.path.exists("%s/clip%d.mp4" % (cfg.OUT_FINAL, n)) else "đã dựng"
            dong.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (n, fg, dg, tt, phut(r.get("dai_s")), nhac, ms(av),
                                                                       ms(int(pd.group(1))) if pd else "—", tr))
        else:
            dc = W + "/kiemtra/dc/%s_%d.done"
            tr = ("đang dựng" if os.path.exists(W + "/kiemtra/dc/dung_%d.out" % n) else
                  "chờ dựng" if os.path.exists(W + "/kiemtra/xemlai_c%d.done" % n) else
                  "đang xem lại" if os.path.exists(dc % ("tudong", n)) else
                  "máy đang kiểm" if bt else "đang biên tập")
            dong.append("| %d | %s | %s | %s | — | — | — | — | %s |" % (n, fg, dg, tt, tr))
    bc = bt.get("bao_cao", "") if bt else ""
    m5 = re.search(r"\(5\)(.*)$", bc, re.S)
    if m5:
        nghe.append("- **Clip %d:** %s" % (n, m5.group(1).strip()))

ra = dau + "| Clip | File gốc | Dài gốc | Tiêu đề | Dài | Nhạc | Hình–tiếng | Phụ đề | Trạng thái |\n" \
          "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(dong) + "\n"
so = sum(1 for l in dong if l.split("|")[-2].strip().startswith("XONG"))
ra += "\n**Đã xong %d/%d video.**\n" % (so, len(dong))
gc = W + "/kiemtra/ghi_chu_bao_cao.md"
if os.path.exists(gc):
    ra += "\n" + open(gc, encoding="utf-8").read().strip() + "\n"
ra += "\n## Chỗ cần nghe lại + khẳng định y khoa (ghi chú của người biên tập từng clip)\n\n" + "\n".join(nghe) + "\n"
open(P + ".tmp", "w", encoding="utf-8").write(ra)
os.replace(P + ".tmp", P)
print("BAO-CAO.md: %d/%d xong, %d clip co ghi chu nghe lai" % (so, len(dong), len(nghe)))
