# -*- coding: utf-8 -*-
"""Soan san cho agent bien tap (thay phan do + do tim ma agent lo lo-0410 lam tay 15-25 phut/clip).

1. Doi MOC dau tu dat tren lang ve khung giong dau (> -22 dB, 2 khung 20 ms) trong chinh khoang cua tu -> nhom va_tu
   san (bt/tmpN/tudong_va_tu.json). Chi doi trong khoang [s, e) cua chinh tu, khong dam sang tu sau -> khong dao thu tu.
2. Do tim cho nghi va NGHE LAI ngay (GPU, nghe_lai.py, v3 + v2): khoang > 1,5 s khong co tu, tu dai > 0,8 s, khoang ho
   >= 0,25 s co giong >= 0,08 s (Whisper bo sot chu dem), cau Whisper hay bia ("subscribe", "dang ky kenh", "hen gap lai"...).
3. Goi y: cum lap lai trong 25 s (nghi noi lai -> drop), loi noi ngoai le voi nguoi quay ("ok", "quay lai", "keo xuong"...).
Ra kiemtra/soan_cN.txt: loi noi theo cau (giay GOC) + muc can xem + ket qua nghe lai. Dung: python soan_san.py N
"""
import json, os, re, subprocess, sys, unicodedata, wave
import numpy as np
import cfg, noi_lai

HERE = os.path.dirname(os.path.abspath(__file__)); W = cfg.W; SR = 16000; FR = 320
import may
PYMLX = may.PY_WHISPER
n = int(sys.argv[1])
d = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))
ws = sorted([w for s in d["segments"] for w in s["words"]], key=lambda w: w["s"])
with wave.open("%s/audio/v%d.wav" % (W, n)) as f:
    x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768.0
nf = len(x) // FR; dur = len(x) / SR
db = 20 * np.log10(np.sqrt((x[:nf * FR].reshape(nf, FR) ** 2).mean(1)) + 1e-9)
fr = lambda t: min(max(int(t * SR / FR), 0), nf - 1)
maxdb = lambda a, b: float(db[fr(a):max(fr(b), fr(a) + 1)].max())
tok = lambda s: re.sub(r"[^\w]", "", unicodedata.normalize("NFC", s).lower())
def voiced_first(a, b):
    for i in range(fr(a), fr(b) - 1):
        if db[i] > -22 and db[i + 1] > -22: return i * FR / SR
    return None
tmp = "%s/bt/tmp%d" % (W, n); kt = W + "/kiemtra"; os.makedirs(tmp, exist_ok=True); os.makedirs(kt, exist_ok=True)

# 1. doi moc dau tu
def sau_lang(a, b):
    """Dau tu Whisper dat tren DUOI tu truoc roi qua lang (lo lo-0510 clip 6: 69 cho "Và/Thì" dồn trái 1 âm tiết, build khong
    thay khoang ho nen giu lang 0,45-0,7 s): trong [a, b) co <= 0,2 s giong, roi lang >= 0,15 s (< -27 dB), roi giong -> tra dau giong sau."""
    i, i1 = fr(a), fr(b)
    while i < i1 and db[i] > -27: i += 1
    if (i - fr(a)) * FR / SR > 0.2: return None
    j = i
    while j < i1 and db[j] <= -27: j += 1
    if (j - i) * FR / SR < 0.15: return None
    return voiced_first(j * FR / SR, b)
doi = []
for i, w in enumerate(ws):
    nxt = ws[i + 1]["s"] if i + 1 < len(ws) else dur
    b = max(w["e"], min(w["e"] + 0.25, nxt))   # giong that hay bat dau sat/qua e cua Whisper -> tim rong them toi tu sau
    vf = voiced_first(w["s"], b)
    if not (vf is not None and vf - w["s"] >= 0.12 and maxdb(w["s"], vf) < -27):
        vf = sau_lang(w["s"], b)
    if vf is not None and vf - w["s"] >= 0.12 and vf + 0.06 < nxt:
        doi.append([w["w"].strip(), w["s"], round(vf, 2), round(min(max(w["e"], vf + 0.06), nxt), 2)])
nhom = [{"doi": doi[k:k + 40], "ly_do": "tu dong (soan_san): doi dau tu dat tren lang ve khung giong dau, trong khoang cua chinh tu"}
        for k in range(0, len(doi), 40)]
json.dump(nhom, open(tmp + "/tudong_va_tu.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 2. cho nghi + nghe lai
muc = []
prev = 0.0
for w in ws + [{"s": dur, "e": dur, "w": ""}]:
    if w["s"] - prev > 1.5 and maxdb(prev, w["s"]) > -22:
        muc.append(("khoang_trong_co_giong", prev, w["s"], "%.1f s khong co tu nhung co giong (max %.1f dB)" % (w["s"] - prev, maxdb(prev, w["s"]))))
    elif 0.25 <= w["s"] - prev <= 1.5:
        run, best = 0, 0
        for i in range(fr(prev + 0.03), fr(w["s"] - 0.03)):
            run = run + 1 if db[i] > -22 else 0; best = max(best, run)
        if best * FR / SR >= 0.08:
            muc.append(("giong_giua_hai_tu", prev, w["s"], "khoang ho %.2f s co giong %.2f s (Whisper bo sot chu dem?)" % (w["s"] - prev, best * FR / SR)))
    prev = max(prev, w["e"])
for w in ws:
    if w["e"] - w["s"] > 0.8:
        muc.append(("tu_dai", w["s"], w["e"], "'%s' dai %.2f s (cuoi? ngap ngung? Whisper gop?)" % (w["w"].strip(), w["e"] - w["s"])))
BIA = r"subscribe|đăng ký kênh|đăng kí kênh|hẹn gặp lại|ghiền mì gõ|one more time|cảm ơn các bạn đã|like và share|lalaschool"
for s in d["segments"]:
    if re.search(BIA, s["text"].lower()):
        muc.append(("cau_nghi_bia", s["start"], s["end"], "Whisper hay bia: '%s'" % s["text"][:80]))
muc.sort(key=lambda m: m[1])
jobs = []
for k, (loai, a, b, _) in enumerate(muc):
    a2, b2 = max(0, a - 1.5), min(dur, b + 1.5)
    if b2 - a2 > 28: b2 = a2 + 28
    jobs += [{"id": "m%d" % k, "a": round(a2, 2), "b": round(b2, 2), "model": "v3"},
             {"id": "m%d" % k, "a": round(a2, 2), "b": round(b2, 2), "model": "v2", "prompt": "Thạc sĩ Đức, cô chú anh chị"}]
cum = noi_lai.cum_tieng(x); jobs += noi_lai.viec(cum)      # 30/12/2026: nghe riêng từng cụm để bắt câu nói lại bị Whisper nuốt
kq = {}
if jobs:
    jf, out = tmp + "/soan_viec.json", tmp + "/soan_kq.jsonl"
    json.dump(jobs, open(jf, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([PYMLX, HERE + "/nghe_lai.py", "%s/audio/v%d.wav" % (W, n), jf, out], check=True, capture_output=True)
    for l in open(out, encoding="utf-8"):
        r = json.loads(l); kq.setdefault(r["id"], {})[r["model"]] = r

nuot = noi_lai.tim(cum, ws, {k: r["v3"]["words"] for k, r in kq.items() if k[0] == "c" and "v3" in r})
json.dump(nuot, open(tmp + "/noi_lai.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 3. goi y noi lai / ngoai le
toks = [(tok(w["w"]), w["s"]) for w in ws]
lap = []
for i in range(len(toks) - 3):
    g = tuple(t for t, _ in toks[i:i + 3])
    if not all(g): continue
    for j in range(i + 3, len(toks) - 2):
        if toks[j][1] - toks[i][1] > 25: break
        if tuple(t for t, _ in toks[j:j + 3]) == g:
            lap.append((toks[i][1], toks[j][1], " ".join(g))); break
NGOAI = r"\b(ok|okay|oke|quay lại|kéo xuống|kéo lên|đếm ngược|nói lại|cắt|nhanh quá|chậm quá|được chưa|lại nhé|lại nha)\b"
ngoai = [(s["start"], s["text"]) for s in d["segments"] if re.search(NGOAI, s["text"].lower())]

with open("%s/soan_c%d.txt" % (kt, n), "w", encoding="utf-8") as f:
    f.write("clip%d — soan san tu dong (giay GOC). Dai %.1f s, %d tu.\n" % (n, dur, len(ws)))
    f.write("DA SOAN: %d tu dat dau tren lang -> %d nhom va_tu trong bt/tmp%d/tudong_va_tu.json (chep nguyen vao 'va_tu', khong can do lai).\n"
            % (len(doi), len(nhom), n))
    f.write("\n== LOI NOI THEO CAU ==\n")
    for s in d["segments"]:
        f.write("%7.2f-%7.2f | %s\n" % (s["start"], s["end"], s["text"]))
    f.write("\n== CHO CAN XEM (da nghe lai v3 + v2, giay goc) ==\n")
    for k, (loai, a, b, ct) in enumerate(muc):
        r = kq.get("m%d" % k, {})
        f.write("[%s] %.2f-%.2f | %s\n" % (loai, a, b, ct))
        for m in ("v3", "v2"):
            if m in r:
                f.write("    %s: %s | %s\n" % (m, r[m]["text"], " ".join("%s@%.2f" % (w[0], w[1]) for w in r[m]["words"])[:400]))
    f.write("\n== MAY DA BAT: NOI LAI BI WHISPER NUOT (may tu cat luc nop, KHONG can lam gi; neu chac chan khong phai noi lai thi ghi \"giu_noi_lai\": [giay dau]) ==\n")
    for m in nuot:
        f.write("%.2f-%.2f bo: %s\n" % (m["drop"][0], m["drop"][1], m["drop"][2]))
    f.write("\n== NGHI NOI LAI (cum 3 tu lap trong 25 s) ==\n")
    for a, b, g in lap:
        f.write("%.2f va %.2f: '%s'\n" % (a, b, g))
    f.write("\n== NGHI NOI NGOAI LE VOI NGUOI QUAY ==\n")
    for t, s in ngoai:
        f.write("%.2f: %s\n" % (t, s))
print("clip%d: doi moc %d tu, %d cho nghi (da nghe lai), %d cum lap, %d cho noi lai bi nuot, %d cau ngoai le -> kiemtra/soan_c%d.txt"
      % (n, len(doi), len(muc), len(lap), len(nuot), len(ngoai), n))
