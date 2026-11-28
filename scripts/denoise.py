# -*- coding: utf-8 -*-
"""Khu tieng on bang tru pho (Wiener, uoc luong SNR kieu decision-directed).

Khac voi afftdn: o day minh CO mau tieng on that - doan 168-182 giay trong file
goc la luc anh ay ngoi im giua hai lan quay. Lay pho cua doan do lam chuan nen
tru dung cai can tru, khong dung vao dai phu am 2-6 kHz.
"""
import subprocess, sys, wave
import numpy as np
import os
import cfg

SRC_V = cfg.W + "/prep/clip1.mp4"
RAW = cfg.W + "/dn/raw48.wav"
OUT = cfg.W + "/dn/clean48.wav"
NOISE_FROM, NOISE_TO = 168.0, 182.0     # doan phong im trong file goc

NFFT, HOP = 1024, 256
ALPHA = 2.0        # he so tru them (1 = tru dung bang pho on)
FLOOR_DB = -16.0   # khong ha qua muc nay, de con "hoi phong" cho tu nhien
BETA = 0.975       # muot SNR theo thoi gian, cang cao cang it tieng rot rach


def read_wav(p):
    w = wave.open(p)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    return x, w.getframerate()


def stft(x):
    win = np.hanning(NFFT + 1)[:-1]
    n = 1 + (len(x) - NFFT) // HOP
    out = np.empty((n, NFFT // 2 + 1), dtype=complex)
    for i in range(n):
        out[i] = np.fft.rfft(x[i * HOP:i * HOP + NFFT] * win)
    return out, win


def istft(S, win, length):
    x = np.zeros(length)
    wsum = np.zeros(length)
    for i in range(S.shape[0]):
        seg = np.fft.irfft(S[i], NFFT) * win
        a = i * HOP
        x[a:a + NFFT] += seg
        wsum[a:a + NFFT] += win ** 2
    nz = wsum > 1e-8
    x[nz] /= wsum[nz]
    return x


if __name__ == "__main__":
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC_V,
                    "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", RAW], check=True)
    x, sr = read_wav(RAW)
    S, win = stft(x)
    mag2 = np.abs(S) ** 2

    f0, f1 = int(NOISE_FROM * sr / HOP), int(NOISE_TO * sr / HOP)
    N = np.median(mag2[f0:f1], axis=0) * ALPHA
    N = np.maximum(N, 1e-14)

    floor = 10 ** (FLOOR_DB / 20)
    G_prev = np.ones(S.shape[1])
    gam_prev = np.ones(S.shape[1])
    G = np.empty_like(mag2)
    for i in range(S.shape[0]):
        gam = mag2[i] / N
        xi = BETA * (G_prev ** 2) * gam_prev + (1 - BETA) * np.maximum(gam - 1, 0)
        g = xi / (1 + xi)
        g = np.maximum(g, floor)
        G[i] = g
        G_prev, gam_prev = g, gam
    # muot nhe theo tan so de bot tieng "lanh canh"
    k = np.array([0.25, 0.5, 0.25])
    for i in range(G.shape[0]):
        G[i] = np.convolve(G[i], k, mode="same")

    y = istft(S * G, win, len(x))
    y = np.clip(y, -1, 1)
    with wave.open(OUT, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((y * 32767).astype(np.int16).tobytes())
    print("xong: %s  (%.2fs -> %.2fs)" % (OUT, len(x) / sr, len(y) / sr))
