# -*- coding: utf-8 -*-
"""Ap cac sua tu (do agent bien tap / kiem chung nghe lai) vao vN.json theo du lieu co cau truc, thay vi doc van xuoi.

bt/clipN.json "va_tu": [
  {"xoa": [["Hay", 65.48], ...],                 # tu (khong phan biet hoa/thuong, bo dau cau) + s hien tai (+-0,03 s)
   "them": [["Hay", 67.28, 67.38], ...],         # tu moi + s + e (chen vao segment cua tu dung truoc no)
   "doi": [["Và", 26.47, 26.82, 26.92], ...],    # tu + s cu -> s moi, e moi
   "ly_do": "..."}, ...]
Moi nhom ap tron goi; mot tu khong khop -> bao loi, khong ghi gi. Sau khi ap: sap theo s, kep e khi chong tu ke,
bao loi neu THU TU chu so voi ban truoc bi dao ngoai cac tu duoc them/xoa (bai hoc lo test-0310: doi s lam dao "CHIA HAY SẺ").
Ban cu luu o bt/tmpN/vN.truoc-va-tu[-k].json; nhom da ap duoc danh "da_ap": true trong bt/clipN.json
(them nhom moi roi chay lai chi ap nhom moi). Dung: python va_tu.py N [--thu]   (--thu: chi in, khong ghi)
"""
import json, os, shutil, sys
import cfg

W = cfg.W


def tok(w):
    return w["w"].strip().strip(",.?!…:;\"'").lower()


def apply(n, dry=False):
    p = "%s/v%d.json" % (W, n); bt = json.load(open("%s/bt/clip%d.json" % (W, n), encoding="utf-8"))
    groups = [g for g in bt.get("va_tu") or [] if not g.get("da_ap")]   # nhom da ap (lan truoc) co "da_ap" -> chay lai an toan
    if not groups:
        print("clip%d: khong co va_tu moi" % n); return 0
    d = json.load(open(p, encoding="utf-8"))
    allw = lambda: [w for s in d["segments"] for w in s["words"]]
    orig = sorted(allw(), key=lambda w: w["s"])   # giu tham chieu: tu bi xoa khong duoc giai phong, id() khong bi tu moi dung lai
    rank = {id(w): i for i, w in enumerate(orig)}   # thu tu goc theo DANH TINH tu
    added, removed, errs = [], [], []

    def find(t, s0):
        m = [w for w in allw() if tok(w) == t.strip(",.?!").lower() and abs(w["s"] - float(s0)) < 0.03]
        return m[0] if len(m) == 1 else None

    for g in groups:
        miss = [x for x in g.get("xoa", []) + [[a, b] for a, b, *_ in g.get("doi", [])] if not find(x[0], x[1])]
        if miss:
            errs.append("%s: khong tim thay %s" % (g.get("ly_do", "")[:40], miss)); continue
        # tim HET cac tu truoc khi doi moc: doi dan dan thi tu vua doi co the nam sat moc cu cua tu cung chu (MVI_4232 "nghệ … nghệ")
        doi = [(find(t, s0), s1, e1) for t, s0, s1, e1 in g.get("doi", [])]
        for t, s0 in g.get("xoa", []):
            w = find(t, s0)
            for s in d["segments"]:
                if w in s["words"]:
                    s["words"].remove(w); removed.append(tok(w)); break
        for w, s1, e1 in doi:
            w["s"], w["e"] = round(float(s1), 2), round(float(e1), 2)
        for t, s1, e1 in g.get("them", []):
            nw = {"w": " " + t, "s": round(float(s1), 2), "e": round(float(e1), 2)}
            prev = [w for w in allw() if w["s"] <= nw["s"]]
            seg = next(s for s in d["segments"] if prev and max(prev, key=lambda w: w["s"]) in s["words"]) if prev else d["segments"][0]
            seg["words"].append(nw); added.append(tok(nw))
    for s in d["segments"]:
        s["words"].sort(key=lambda w: w["s"])
    d["segments"] = [s for s in d["segments"] if s["words"]]
    ws = sorted(allw(), key=lambda w: w["s"]); clamp = 0
    for i in range(len(ws) - 1):
        if ws[i + 1]["s"] < ws[i]["e"] - 0.005 and ws[i + 1]["s"] > ws[i]["s"] + 0.02:
            ws[i]["e"] = ws[i + 1]["s"]; clamp += 1
    for s in d["segments"]:
        s["start"] = s["words"][0]["s"]; s["end"] = s["words"][-1]["e"]; s["text"] = " ".join(w["w"].strip() for w in s["words"])
    # thu tu chu: cac tu goc con lai (theo danh tinh, khong theo chu - lo 04/10 clip 1 vá 126 tu thong dung) phai giu thu tu cu
    alive = {id(w) for w in orig if any(w is x for x in ws)}
    old = [w for w in ws if id(w) in alive]
    bad = [i for i in range(len(old) - 1) if rank[id(old[i])] > rank[id(old[i + 1])]]
    if bad:
        i = bad[0]
        errs.append("thu tu chu bi dao (%d cho), dau tien quanh %.2f s: %s" % (
            len(bad), old[i]["s"], " ".join("%s(%.2f)" % (w["w"].strip(), w["s"]) for w in old[max(0, i - 3):i + 4])))
    short = [(w["w"].strip(), w["s"]) for w in ws if w["e"] - w["s"] < 0.03]
    print("clip%d: %d nhom, them %d, xoa %d, kep %d | tu < 0,03 s: %s" % (n, len(groups), len(added), len(removed), clamp, short or "-"))
    for e in errs:
        print("  LOI", e)
    if errs:
        return 1
    if not dry:
        os.makedirs("%s/bt/tmp%d" % (W, n), exist_ok=True)
        k = len([f for f in os.listdir("%s/bt/tmp%d" % (W, n)) if f.startswith("v%d.truoc-va-tu" % n)])
        shutil.copy(p, "%s/bt/tmp%d/v%d.truoc-va-tu%s.json" % (W, n, n, "-%d" % k if k else ""))
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for g in groups:
            g["da_ap"] = True
        json.dump(bt, open("%s/bt/clip%d.json" % (W, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    dry = "--thu" in sys.argv
    sys.exit(max([apply(int(a), dry) for a in sys.argv[1:] if a != "--thu"] or [0]))
