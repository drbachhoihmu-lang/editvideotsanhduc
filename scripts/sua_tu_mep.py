# -*- coding: utf-8 -*-
"""Sửa lỗi dựng "tu ngoai keep+drop" (ap_kiemchung.py): chữ Whisper đặt lấn sang khoảng lặng mà bước xem lại vừa cắt
(drop_moi) nên không còn nằm trọn trong đoạn giữ nào. Script dời mốc từng chữ đó vào TRỌN đoạn giữ nó lấn nhiều nhất (đầu chữ
không sớm hơn chỗ tiếng thật vào theo RMS), thêm một nhóm va_tu "doi" vào bt/clipN.json, rồi xoá kiemtra/dc/dung_loi_N.done
để dây chuyền dựng lại. Gặp ở lô 22-11-3 (clip 2, 7) và 23-11 (clip 1) — trước đây sửa tay.
Dùng: DSV_BATCH=<lô> python sua_tu_mep.py N [N ...]
"""
import json, os, re, sys, wave
import numpy as np
import cfg

W = cfg.W


def rms_db(a, sr, t, dt=0.02):
    s = a[int(t * sr):int((t + dt) * sr)]
    return 20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9) if len(s) else -99


def run(n):
    log = open(W + "/kiemtra/dc/day_chuyen.log", encoding="utf-8").read()
    m = re.findall(r"clip%d: tu ngoai keep\+drop: (\[.*?\])" % n, log)
    if not m:
        print("clip%d: không thấy lỗi tu ngoai keep+drop trong log" % n); return
    lost = eval(m[-1])                                     # [('Và', 83.02), ...] do chính ap_kiemchung in ra
    keeps = json.load(open("%s/v%d.meta.json" % (W, n)))["keeps"]
    words = [w for s in json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))["segments"] for w in s["words"]]
    x = wave.open("%s/audio/v%d.wav" % (W, n)); sr = x.getframerate()
    a = np.frombuffer(x.readframes(x.getnframes()), "<i2").astype(float) / 32768
    doi = []
    for ten, t in lost:
        i = min(range(len(words)), key=lambda k: abs(words[k]["s"] - t)); w = words[i]
        s, e = w["s"], w["e"]
        k = max(keeps, key=lambda kb: min(e, kb[1]) - max(s, kb[0]))          # đoạn giữ chữ lấn nhiều nhất
        lan = min(e, k[1]) - max(s, k[0])
        if 0 < lan < 0.4 * (e - s) and e > k[1]:                             # chữ chủ yếu nằm trong lặng đã cắt (thường là chữ
            ns = round(k[1] + 0.04, 2)                                        # của lần nói bị bỏ) -> đẩy trọn vào vùng bỏ
            doi.append([ten, round(s, 2), ns, round(ns + 0.12, 2)]); continue
        if min(e, k[1]) - max(s, k[0]) <= 0:                                  # nằm hẳn trong lặng -> đoạn giữ kế tiếp
            k = min((kb for kb in keeps if kb[0] >= s), key=lambda kb: kb[0], default=keeps[-1])
        a0, b0 = k[0] + 0.02, k[1] - 0.02
        ns = max(s, a0)
        t2 = ns
        while t2 < min(b0, ns + 0.6) and rms_db(a, sr, t2) < -38:              # đầu chữ = chỗ tiếng thật vào
            t2 += 0.02
        ns = round(min(t2, b0 - 0.06), 2)
        ne = round(min(max(e, ns + 0.06), b0), 2)
        if ne - ns < 0.05:
            ns = round(ne - 0.06, 2)
        doi.append([ten, round(s, 2), ns, ne])
        nx = words[i + 1] if i + 1 < len(words) else None                    # chữ sau bị đè thì dời theo
        if nx and nx["s"] < ne:
            doi.append([nx["w"].strip(), round(nx["s"], 2), ne, round(max(nx["e"], ne + 0.06), 2)])
    p = "%s/bt/clip%d.json" % (W, n); b = json.load(open(p, encoding="utf-8"))
    b["va_tu"].append({"doi": doi, "ly_do": "sua_tu_mep.py: chữ lấn vào lặng đã cắt (lỗi tu ngoai keep+drop) -> dời trọn vào đoạn giữ theo RMS"})
    json.dump(b, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)
    loi = "%s/kiemtra/dc/dung_loi_%d.done" % (W, n)
    if os.path.exists(loi):
        os.remove(loi)
    print("clip%d: dời %d chữ %s -> dựng lại" % (n, len(doi), [d[:3] for d in doi]))


if __name__ == "__main__":
    for x in sys.argv[1:]:
        run(int(x))
