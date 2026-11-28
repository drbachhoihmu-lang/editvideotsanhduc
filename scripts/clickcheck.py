# -*- coding: utf-8 -*-
"""Do tieng "cach" (click) tai moi mep cat tren BAN CUOI: final.py noi am thanh bang aselect (cat thang mau),
cat sat tieng noi (kieu Anh Duc, pad 0,08/0,10 s) co the de lai buoc nhay bien do nghe duoc.

Cach do: tai moi moc cat tren ban dung (tong keep truoc / SPEED), lay 3 ms hai ben, tinh |x[t+] - x[t-]| so voi
bien do RMS cua 50 ms quanh do. Ti so > CLICK_RATIO -> "nghi cach". In danh sach, thoat 1 neu co.
Dung: python clickcheck.py [N ...]
"""
import json, subprocess, sys
import numpy as np
import cfg

SR = 48000
CLICK_RATIO = 4.0


def wav(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").astype(np.float32) / 32768


def run(n):
    keeps = json.load(open("%s/v%d.meta.json" % (cfg.W, n), encoding="utf-8"))["keeps"]
    x = wav("%s/final/clip%d.mp4" % (cfg.W, n))
    cuts, acc = [], 0.0
    for a, b in keeps[:-1]:
        acc += (b - a) / cfg.SPEED
        cuts.append(acc)
    bad = []
    for t in cuts:
        i = int(t * SR)
        w = x[max(0, i - int(0.025 * SR)):i + int(0.025 * SR)]
        rms = float(np.sqrt((w ** 2).mean()) + 1e-6)
        # buoc nhay lon nhat trong ±3 ms quanh moc (moc thuc co the lech vai mau)
        seg = x[max(0, i - int(0.003 * SR)):i + int(0.003 * SR)]
        jump = float(np.abs(np.diff(seg)).max()) if len(seg) > 1 else 0.0
        r = jump / rms
        flag = r > CLICK_RATIO and jump > 0.01
        print("  %7.3f s  nhay %.4f / rms %.4f = %4.1f%s" % (t, jump, rms, r, "   <- NGHI CACH" if flag else ""))
        if flag:
            bad.append(t)
    print("clip%d: %d moc cat, %d nghi cach" % (n, len(cuts), len(bad)))
    return bad


if __name__ == "__main__":
    bad = []
    for a in (sys.argv[1:] or range(1, cfg.NCLIPS + 1)):
        bad += run(int(a))
    sys.exit(1 if bad else 0)
