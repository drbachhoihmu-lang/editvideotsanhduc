# -*- coding: utf-8 -*-
"""Do lech TIENG cua ban cuoi so voi MOC KE HOACH (= moc phu de) bang duong bao nang luong, khong phu thuoc
cao do hay Whisper. Dung khi subcheck.py (Whisper) bao phu de lech ma nghi la sai so do: cat sat (kieu Anh Duc,
pad 0,08 s) lam Whisper dat moc dau tu som ~40-50 ms, trong khi do duong bao cho -4 ms (lo MVI_3485, 03/10/2026).

Ke hoach = cac keep cua prep/clipN.mp4 noi lien roi co 1/SPEED. Tung cua so 10 s: cross-correlation duong bao
RMS 2 ms -> lech (ms, + = tieng ban cuoi MUON hon ke hoach). In ca xu huong dau/cuoi (atempo lam tieng troi som
~0,05 %, ~25 ms/140 s).
Dung: python envsync.py [N ...]   (doc final_ok/clipN.mp4, khong co thi final/clipN.mp4)
"""
import json, os, subprocess, sys
import numpy as np
import cfg

SR, HOP, WIN, PAD = 16000, 0.002, 10.0, 0.15


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").astype(np.float32)


def env(x):
    k = int(SR * HOP); n = len(x) // k
    return np.log10(np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1)) + 1e-5)


def run(n):
    q = lambda t: round(t * 30) / 30
    keeps = [(q(a), q(b)) for a, b in json.load(open("%s/v%d.meta.json" % (cfg.W, n), encoding="utf-8"))["keeps"]]
    fin = "%s/final_ok/clip%d.mp4" % (cfg.W, n)
    if not os.path.exists(fin):
        fin = "%s/final/clip%d.mp4" % (cfg.W, n)
    src = pcm("%s/prep/clip%d.mp4" % (cfg.W, n)); out = pcm(fin)
    plan = env(np.concatenate([src[int(a * SR):int(b * SR)] for a, b in keeps]))
    plan = plan[(np.arange(int(len(plan) / cfg.SPEED)) * cfg.SPEED).astype(int)]
    ef = env(out)
    res = []
    for t0 in np.arange(0.5, min(len(ef), len(plan)) * HOP - WIN, WIN):
        i, m, p = int(t0 / HOP), int(WIN / HOP), int(PAD / HOP)
        a = ef[i:i + m] - ef[i:i + m].mean(); b = plan[i - p:i + m + p] - plan[i - p:i + m + p].mean()
        if len(b) < len(a) + 2 * p - 1:
            break
        res.append((int(t0), round((int(np.argmax(np.correlate(b, a, "valid"))) - p) * HOP * 1000)))
    l = np.array([x for _, x in res])
    print("clip%d: tieng so voi moc phu de: trung binh %+.0f ms (dau %+.0f, cuoi %+.0f, do lech chuan %.0f) | %s"
          % (n, l.mean(), l[:3].mean(), l[-3:].mean(), l.std(), " ".join("%d:%+d" % r for r in res)))
    return float(l.mean())


if __name__ == "__main__":
    for a in (sys.argv[1:] or range(1, cfg.NCLIPS + 1)):
        run(int(a))
