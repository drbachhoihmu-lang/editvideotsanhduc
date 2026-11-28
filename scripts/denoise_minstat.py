# -*- coding: utf-8 -*-
"""Khu on nen deu (quat/dieu hoa, tieng u) khi KHONG co doan phong im that.

Pho on = trung vi cua 10% khung YEN NHAT trai khap clip (thong ke cuc tieu), bo cac
khung im tuyet doi (< -55 dBFS, vd may quay chua thu luc dau file). Trung vi cua
phan bo mu = 0.69 x trung binh -> chia 0.69 ra muc on that. Thuat toan Wiener
(decision-directed) cua scripts/denoise.py.

Dung: python denoise_minstat.py <so_clip> [ALPHA] [FLOOR_DB] [ra.wav]
  doc  prep/clipN.mp4  -> dn/rawN.wav  -> ghi dn/cleanN.wav
Chon muc bang phep nhan lai loi (xem references/audio.md): lo MVI_1275 chot
ALPHA 1.2, FLOOR -12 (2.0/-16 lam Whisper nghe kem 629 -> 537 tu).
"""
import os, subprocess, sys, wave
import numpy as np
import cfg
import denoise as D

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
ALPHA = float(sys.argv[2]) if len(sys.argv) > 2 else 1.2
FLOOR_DB = float(sys.argv[3]) if len(sys.argv) > 3 else -12.0
os.makedirs(cfg.W + "/dn", exist_ok=True)
RAW = "%s/dn/raw%d.wav" % (cfg.W, n)
OUT = sys.argv[4] if len(sys.argv) > 4 else "%s/dn/clean%d.wav" % (cfg.W, n)

if not os.path.exists(RAW):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "%s/prep/clip%d.mp4" % (cfg.W, n),
                    "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", RAW], check=True)
x, sr = D.read_wav(RAW)
S, win = D.stft(x)
mag2 = np.abs(S) ** 2
e = mag2.sum(1)
rms_db = 10 * np.log10(e / (D.NFFT * (win ** 2).sum() / 2) + 1e-20)
ok = rms_db > -55.0                                 # bo khung im tuyet doi
quiet = ok & (e <= np.percentile(e[ok], 10))
N = np.maximum(np.median(mag2[quiet], axis=0) / 0.69 * ALPHA, 1e-14)
print("clip%d: mau on %d khung (%.1f s)" % (n, quiet.sum(), quiet.sum() * D.HOP / sr))

floor = 10 ** (FLOOR_DB / 20)
G_prev = np.ones(S.shape[1]); gam_prev = np.ones(S.shape[1])
G = np.empty_like(mag2)
for i in range(S.shape[0]):
    gam = mag2[i] / N
    xi = D.BETA * (G_prev ** 2) * gam_prev + (1 - D.BETA) * np.maximum(gam - 1, 0)
    g = np.maximum(xi / (1 + xi), floor)
    G[i] = g; G_prev, gam_prev = g, gam
k = np.array([0.25, 0.5, 0.25])
for i in range(G.shape[0]):
    G[i] = np.convolve(G[i], k, mode="same")
y = np.clip(D.istft(S * G, win, len(x)), -1, 1)
with wave.open(OUT, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((y * 32767).astype(np.int16).tobytes())
print("xong", OUT)
