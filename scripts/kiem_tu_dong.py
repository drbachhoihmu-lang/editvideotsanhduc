# -*- coding: utf-8 -*-
"""Kiem chung TU DONG sau ghep_bt (thay phan "do + nghe" ma 2 agent kiem chung lo lo-0410 lam tay ~15-25 phut/clip).

Do tren am goc + keeps:  tu ngoai keep/drop, tu bi cat do, mep keep con tieng (> -22 dB trong 60 ms), cho noi lang
> 0,35 s, giong trong khoang cat ngoai drop (loi bi sot?), chu to < 0,05 s, dau tu dat tren lang (phu de som).
Nghe lai (GPU, nghe_lai.py): ca BAN DUNG large-v3 theo khuc ~20 s cat o cho lang, so tung chu voi phu de
(difflib) -> chu phu de khong nghe ra / tieng co ma phu de thieu; vung lech nghe them large-v2.
Ra kiemtra/tudong_cN.json + kiemtra/tudong_cN.txt (chi cac cho can xem, theo giay ban dung + giay goc).
Agent xem lai CHI doc file .txt, xac minh tung muc va ghi de xuat (ap bang ap_kiemchung.py).
Dung: python kiem_tu_dong.py N   (DSV_BATCH = lo, sau ghep_bt)
"""
import difflib, json, os, re, subprocess, sys, unicodedata, wave
import numpy as np
import cfg

HERE = os.path.dirname(os.path.abspath(__file__)); W = cfg.W; SR = 16000; FR = 320   # khung 20 ms
import may
PYMLX = may.PY_WHISPER
CO_GIONG = -22.0
# nhịp nghỉ của lô (build.noi_nghi): có "noi" thì chỉ báo chỗ lặng dài hơn hẳn mức đó và đề xuất chừa lại đúng mức đó; không có = mức cũ
_CUT = cfg.C.get("cut", {}); NOI = float(_CUT.get("noi", 0) or 0)
LANG_NOI, LANG_KEEP = (NOI + 0.15, float(_CUT.get("max_gap", 0.8)) + 0.1) if NOI else (0.35, 0.45)
CHUA_D, CHUA_H = (NOI * 0.6, NOI * 0.4) if NOI else (0.12, 0.10)

n = int(sys.argv[1])
keeps = json.load(open("%s/v%d.meta.json" % (W, n)))["keeps"]
drops = json.load(open(W + "/drops.json")).get(str(n), [])
words = [w for s in json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))["segments"] for w in s["words"]]
words.sort(key=lambda w: w["s"])
with wave.open("%s/audio/v%d.wav" % (W, n)) as f:
    x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768.0
nf = len(x) // FR
db = 20 * np.log10(np.sqrt((x[:nf * FR].reshape(nf, FR) ** 2).mean(1)) + 1e-9)

def remap(t):
    acc = 0.0
    for a, b in keeps:
        if t < a: return acc
        if t <= b: return acc + t - a
        acc += b - a
    return acc

def unmap(T):
    acc = 0.0
    for a, b in keeps:
        if T <= acc + (b - a): return a + T - acc
        acc += b - a
    return keeps[-1][1]

def fr(t): return min(max(int(t * SR / FR), 0), nf - 1)
def maxdb(a, b): return float(db[fr(a):max(fr(b), fr(a) + 1)].max())
def tok(s): return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", s).lower())
inkeep = lambda t: any(a - 0.02 <= t <= b for a, b in keeps)
kept = [w for w in words if inkeep(w["s"])]
flags = []
def flag(muc, loai, t_goc, chi_tiet, **kw):
    flags.append(dict(muc=muc, loai=loai, goc=round(t_goc, 2), dung=round(remap(t_goc), 2), chi_tiet=chi_tiet, **kw))

# 1. tu ngoai keep + drop, tu bi cat do
for w in words:
    ink = any(a - 0.05 <= w["s"] and w["e"] <= b + 0.05 for a, b in keeps)
    ind = any(x0 - 0.05 <= w["s"] and w["e"] <= y0 + 0.05 for x0, y0 in drops)
    if not ink and not ind:
        part = any(a - 0.02 <= w["s"] <= b for a, b in keeps)
        flag("loi", "cat_do" if part else "mat_tu", w["s"], "'%s' %.2f-%.2f %s" % (
            w["w"].strip(), w["s"], w["e"], "bi cat giua chung" if part else "khong nam trong keep lan drop"))

# 2. mep keep con tieng; 3. cho noi lang dai
def voiced_first(a, b, nguong=CO_GIONG):
    i0, i1 = fr(a), fr(b)
    for i in range(i0, i1 - 1):
        if db[i] > nguong and db[i + 1] > nguong: return i * FR / SR
    return None
def voiced_last(a, b, nguong=CO_GIONG):
    i0, i1 = fr(a), fr(b)
    for i in range(i1 - 1, i0, -1):
        if db[i] > nguong and db[i - 1] > nguong: return (i + 1) * FR / SR
    return None
near = lambda t: min(words, key=lambda w: min(abs(w["s"] - t), abs(w["e"] - t)))["w"].strip() if words else ""
for k, (a, b) in enumerate(keeps):
    if k > 0 and maxdb(a, a + 0.06) > CO_GIONG:
        flag("canh_bao", "mep_dau_con_tieng", a, "dau keep %d %.3f: %.1f dB trong 60 ms, tu gan '%s'" % (k, a, maxdb(a, a + 0.06), near(a)))
    if k < len(keeps) - 1 and maxdb(b - 0.06, b) > CO_GIONG:
        flag("canh_bao", "mep_cuoi_con_tieng", b, "cuoi keep %d %.3f: %.1f dB trong 60 ms, tu gan '%s'" % (k, b, maxdb(b - 0.06, b), near(b)))
    if k < len(keeps) - 1:
        a2, b2 = keeps[k + 1]
        # nguong -27 (khong phai -22): chu yeu cuoi cau ~-25 dB ("cá" lo-0510 clip 2) khong duoc tinh la lang -> de xuat khong cat mat chu
        vl = voiced_last(max(a, b - 1.0), b, -27); vf = voiced_first(a2, min(b2, a2 + 1.0), -27)
        tail = b - vl if vl is not None else 0.0; head = vf - a2 if vf is not None else 0.0
        if tail + head > LANG_NOI:
            de = []
            if tail > CHUA_D + 0.08: de.append([round(vl + CHUA_D, 3), round(b, 3)])
            if head > CHUA_H + 0.10: de.append([round(a2, 3), round(vf - CHUA_H, 3)])
            flag("canh_bao", "noi_lang", b, "noi keep %d|%d: lang %.2f s (duoi %.2f + dau %.2f)" % (k, k + 1, tail + head, tail, head),
                 de_xuat_drop=[[p, q, "thu lang noi"] for p, q in de if q - p > 0.05])
# 4. giong trong khoang cat ngoai drop
cuts = [(keeps[k][1], keeps[k + 1][0]) for k in range(len(keeps) - 1)]
for p, q in cuts:
    i0, i1 = fr(p), fr(q); run = 0
    for i in range(i0, i1 + 1):
        t = i * FR / SR
        indrop = any(x0 <= t <= y0 for x0, y0 in drops)
        if db[i] > CO_GIONG and not indrop: run += 1
        else:
            if run * FR / SR >= 0.08:
                t0 = (i - run) * FR / SR
                flag("canh_bao", "giong_trong_khoang_cat", t0, "%.2f-%.2f s co giong (%.1f dB) trong khoang cat %.2f-%.2f ngoai drop" % (
                    t0, t, maxdb(t0, t), p, q), nghe=[round(max(0, t0 - 1.5), 2), round(t + 1.5, 2)])
            run = 0
# 5. chu to < 0,05 s; dau tu tren lang
for i, w in enumerate(kept):
    d = remap(w["e"]) - remap(w["s"])
    if d < 0.05:
        flag("canh_bao", "to_ngan", w["s"], "'%s' to %.3f s" % (w["w"].strip(), d))
    vf = voiced_first(w["s"], w["e"])
    if vf is not None and vf - w["s"] >= 0.15 and maxdb(w["s"], vf) < -27:
        flag("canh_bao", "dau_tu_tren_lang", w["s"], "'%s' s=%.2f nhung giong bat dau %.2f (som %.2f s)" % (w["w"].strip(), w["s"], vf, vf - w["s"]),
             de_xuat_doi=[w["w"].strip(), w["s"], round(vf, 2), round(max(w["e"], vf + 0.06), 2)])

# 5b. lang THAT nam trong keep (Whisper keo moc tu trum qua lang nen build khong thay khoang ho): lo lo-0510 cac agent xem lai
#     deu bao 10-20 cho 0,45-0,7 s / clip, nhip chi ~4,7 tu/s. De xuat drop giu ~0,22 s + doi moc cac tu chong len doan bo.
for a, b in keeps:
    i, i1 = fr(a), fr(b)
    while i < i1:
        if db[i] > -30:
            i += 1; continue
        j = i
        while j < i1 and db[j] <= -30: j += 1
        t0, t1 = i * FR / SR, j * FR / SR
        if t1 - t0 >= LANG_KEEP and t0 > a + 0.05 and t1 < b - 0.05:
            pa, pb = round(t0 + CHUA_D, 3), round(t1 - CHUA_H, 3)
            doi = []
            for w in kept:
                if w["s"] < pb and w["e"] > pa:
                    if voiced_first(w["s"], t0) is not None:      # tieng cua tu nam truoc doan lang -> rut e
                        doi.append([w["w"].strip(), w["s"], w["s"], round(min(w["e"], pa), 2)])
                    else:                                          # tieng nam sau -> day s qua doan bo
                        doi.append([w["w"].strip(), w["s"], round(pb + 0.01, 2), round(max(w["e"], pb + 0.08), 2)])
            flag("canh_bao", "lang_trong_keep", t0, "lang %.2f s (%.2f-%.2f, <= -30 dB) trong keep, build khong cat" % (t1 - t0, t0, t1),
                 de_xuat_drop=[[pa, pb, "thu lang trong keep %.2f -> ~%.2f s" % (t1 - t0, CHUA_D + CHUA_H)]], **({"de_xuat_doi_nhom": doi} if doi else {}))
        i = j

# 6. nghe lai ban dung (v3), so tung chu voi phu de
kt = os.path.join(W, "kiemtra"); os.makedirs(kt, exist_ok=True)
bd = np.concatenate([x[int(a * SR):int(b * SR)] for a, b in keeps])
bwav = "%s/tudong_c%d_bandung.wav" % (kt, n)
with wave.open(bwav, "w") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(bd, -1, 1) * 32767).astype(np.int16).tobytes())
sub = [(remap(w["s"]), remap(w["e"]), w["w"].strip()) for w in kept]
tot = len(bd) / SR
cut_at, t0 = [0.0], 0.0
while tot - t0 > 26:   # cat khuc ~20 s o khoang ho lon nhat giua hai chu phu de
    cand = [(sub[i + 1][0] - sub[i][1], (sub[i][1] + sub[i + 1][0]) / 2) for i in range(len(sub) - 1) if t0 + 16 <= sub[i][1] <= t0 + 24]
    t0 = max(cand)[1] if cand else t0 + 20
    cut_at.append(round(t0, 2))
cut_at.append(tot)
# KHONG prompt: lo lo-3010 (phong moi) v3 + prompt "Thac si Duc, co chu anh chi" bia "Hay subscribe..." o 6/10 khuc, nghe lai chi khop
# 20-70 % chu (lo-0510 ~90 %); cac agent xem lai deu thay bo prompt thi v3 nghe dung hon (31/10)
jobs = [{"id": "k%d" % i, "a": cut_at[i], "b": cut_at[i + 1], "model": "v3"} for i in range(len(cut_at) - 1)]
def nghe(jobs, ten):
    jf, kq = "%s/tudong_c%d_%s.json" % (kt, n, ten), "%s/tudong_c%d_%s.jsonl" % (kt, n, ten)
    json.dump(jobs, open(jf, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([PYMLX, HERE + "/nghe_lai.py", bwav, jf, kq], check=True, capture_output=True)
    return [json.loads(l) for l in open(kq, encoding="utf-8")]
heard = [(w[1], w[2], w[0]) for r in nghe(jobs, "v3") for w in r["words"] if tok(w[0])]
A = [tok(s[2]) for s in sub]; B = [tok(h[2]) for h in heard]
sm = difflib.SequenceMatcher(a=A, b=B, autojunk=False)
# (khong so moc bang Whisper: tren ban cat sat Whisper dat dau tu som/tre 0,15-0,4 s co he thong — thu tren lo-0410 clip 14
#  da kiem tay: 70 chu "lech" deu la nhieu; moc phu de do bang RMS o muc 5)
vung = []
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        continue
    T0 = sub[i1][0] if i1 < len(sub) else (heard[j1][0] if j1 < len(heard) else tot)
    T1 = sub[i2 - 1][1] if i2 > i1 else (heard[j2 - 1][1] if j2 > j1 else T0)
    vung.append(dict(op=op, dung=[round(T0, 2), round(T1, 2)], phu_de=" ".join(s[2] for s in sub[i1:i2]),
                     nghe_v3=" ".join(h[2] for h in heard[j1:j2])))
# vung lech: nghe them large-v2 (+-1,5 s) de biet la Whisper nham hay phu de sai
if vung:
    r2 = nghe([{"id": "v%d" % i, "a": round(max(0, v["dung"][0] - 1.5), 2), "b": round(min(tot, v["dung"][1] + 1.5), 2), "model": "v2"}
               for i, v in enumerate(vung)], "v2")
    for v, r in zip(vung, r2):
        v["nghe_v2_rong"] = r["text"]
        v["phu_de_rong"] = " ".join(s[2] for s in sub if v["dung"][0] - 1.5 <= s[0] <= v["dung"][1] + 1.5)
def phu(a, b):   # ti le chu cua a nghe thay (dung thu tu) trong b
    a, b = [tok(t) for t in a.split() if tok(t)], [tok(t) for t in b.split() if tok(t)]
    return sum(m.size for m in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks()) / len(a) if a else 1.0
for v in vung:
    # (1) cung so chu <= 2 (thình/tình, magie/maze) = Whisper nghe nham; (2) v3 bia/nghe sot ca doan nhung v2 nghe ra >= 70 % chu
    # phu de theo dung thu tu (lo-0510 clip 1: v3 "Hay subscribe..." de len 15 s loi that) -> ghi_chu; con lai canh_bao
    nhe = v["op"] == "replace" and len(v["phu_de"].split()) == len(v["nghe_v3"].split()) <= 2
    v2_khop = v["op"] != "insert" and "nghe_v2_rong" in v and phu(v["phu_de"], v["nghe_v2_rong"]) >= 0.7
    v2_khong_them = v["op"] == "insert" and "nghe_v2_rong" in v and phu(v["nghe_v3"], v["nghe_v2_rong"]) < 0.5
    flag("ghi_chu" if (nhe or v2_khop or v2_khong_them) else "canh_bao", "nghe_khac_phu_de", unmap(v["dung"][0]),
         "%s: phu de '%s' | v3 '%s'%s" % (v["op"], v["phu_de"], v["nghe_v3"], " (v2 nghe khop phu de -> Whisper v3 nham)" if v2_khop else ""),
         **{k: v[k] for k in ("nghe_v2_rong", "phu_de_rong") if k in v})
flags.sort(key=lambda f: f["dung"])
so = {m: sum(f["muc"] == m for f in flags) for m in ("loi", "canh_bao", "ghi_chu")}
json.dump({"clip": n, "ban_dung_s": round(tot, 2), "so": so, "flags": flags}, open("%s/tudong_c%d.json" % (kt, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open("%s/tudong_c%d.txt" % (kt, n), "w", encoding="utf-8") as f:
    f.write("clip%d: ban dung %.1f s, %d tu phu de, nghe lai v3 %d tu (khop %d) | loi %d, canh_bao %d, ghi_chu %d\n" % (
        n, tot, len(sub), len(heard), sum(b.size for b in sm.get_matching_blocks()), so["loi"], so["canh_bao"], so["ghi_chu"]))
    for g in flags:
        f.write("[%s] dung %6.2f | goc %7.2f | %s | %s%s\n" % (g["muc"], g["dung"], g["goc"], g["loai"], g["chi_tiet"],
                 "".join(" | %s: %s" % (k, g[k]) for k in ("de_xuat_drop", "de_xuat_doi", "de_xuat_doi_nhom", "nghe", "nghe_v2_rong", "phu_de_rong") if k in g)))
print(open("%s/tudong_c%d.txt" % (kt, n), encoding="utf-8").readline().strip())
