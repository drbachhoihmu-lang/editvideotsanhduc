# -*- coding: utf-8 -*-
"""In loi noi cua clip theo truc BAN DUNG (de chon cho dat b-roll / the): moi cau mot dong "dung | goc | loi",
kem moc het the tieu de, the CTA va khe b-roll hien tai. Dung: python in_loi_dung.py N   (DSV_BATCH = lo, sau ghep_bt)
"""
import json, sys
import cfg

n = int(sys.argv[1]); W = cfg.W
k = json.load(open("%s/v%d.meta.json" % (W, n)))["keeps"]
def remap(t):
    acc = 0.0
    for a, b in k:
        if t < a: return acc / cfg.SPEED
        if t <= b: return (acc + t - a) / cfg.SPEED
        acc += b - a
    return acc / cfg.SPEED
d = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))
ws = [w for s in d["segments"] for w in s["words"] if any(a - 0.02 <= w["s"] <= b for a, b in k)]
tot = sum(b - a for a, b in k) / cfg.SPEED
ov = json.load(open(W + "/overlays.json", encoding="utf-8")).get(str(n), [])
print("clip%d: ban dung %.1f s | the: %s" % (n, tot, ", ".join("%s %.2f-%.2f" % (o["type"], o["t"], o["t"] + o["dur"]) for o in ov)))
line, t0, s0 = [], None, None
for w in ws:
    txt = w["w"].strip()
    if not line: t0, s0 = remap(w["s"]), w["s"]
    line.append(txt)
    if txt.endswith((".", "?", "!")) or (len(line) >= 14 and txt.endswith(",")) or len(line) >= 22:
        print("%6.2f | goc %7.2f | %s" % (t0, s0, " ".join(line))); line = []
if line: print("%6.2f | goc %7.2f | %s" % (t0, s0, " ".join(line)))
bt = json.load(open("%s/bt/clip%d.json" % (W, n), encoding="utf-8"))
print("khe cu:", "; ".join("%s @goc %.1f (%s)" % (s["clip"], s["src_a"], s.get("ly_do", "")[:60]) for s in bt.get("slots", [])))
