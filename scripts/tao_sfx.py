# -*- coding: utf-8 -*-
"""Tu tong hop bo tieng hieu ung cho kieu Anh Duc (references/kenh-thac-si-anh-duc.md muc 7).
Mo phong dac diem do tren pho reel mau 03/10/2026 — KHONG lay tieng tu video cua nguoi khac:
- vut_tieu_de: "vut" ~1,1 s, nhieu dai rong (manh duoi 3 kHz) + vet sang ~3,5 kHz, luc chu tieu de bay vao
- ting_broll : "pling" — hoa am 2,2 / 3,5 / 5,0 / 5,8 / 7 kHz vao lech nhau vai chuc ms, tat 0,1-0,5 s,
               lot "vut" ngan 0,15 s — luc vao b-roll (reel mau: 4,95 / 11,9 / 75,0 s)
- ting_like  : chuong sang — hoa am 2,9 / 5,8 / 8,7 / 14,5 kHz tat ~0,8 s, hai nhip — nhan like
- click_follow: "click" dup cach 75 ms — nut FOLLOW
Dung: python tao_sfx.py <thu_muc_ra>     (wav 48 kHz stereo; file ngan duoc dem im toi 0,6 s de do LUFS)
"""
import os, sys, wave
import numpy as np

SR = 48000
RNG = np.random.default_rng(7)


def noise_sweep(dur, center, width, env):
    """Nhieu loc dai thong thay doi theo thoi gian (tong hop STFT, pha ngau nhien).
    center/width/env: ham cua t (0..1) -> Hz / Hz / bien do."""
    n_fft, hop = 2048, 512
    frames = int(dur * SR / hop) + 4
    freqs = np.fft.rfftfreq(n_fft, 1 / SR)
    out = np.zeros(frames * hop + n_fft)
    win = np.hanning(n_fft)
    for i in range(frames):
        t = min(1.0, i * hop / (dur * SR))
        mag = np.exp(-0.5 * ((freqs - center(t)) / max(50.0, width(t))) ** 2) * env(t)
        spec = mag * np.exp(1j * RNG.uniform(0, 2 * np.pi, len(freqs)))
        out[i * hop:i * hop + n_fft] += np.fft.irfft(spec) * win
    out = out[:int(dur * SR)]
    return out / (np.abs(out).max() + 1e-9)


def partials(dur, spec, onset=0.0):
    """spec: [(tan so, bien do, thoi gian tat 1/e, tre vao)]"""
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros_like(t)
    for f, a, tau, d in spec:
        tt = t - onset - d
        y += np.where(tt >= 0, a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / tau) * np.minimum(1, tt / 0.002), 0)
    return y


def fade(y, ms_in=3, ms_out=20):
    i, o = int(SR * ms_in / 1000), int(SR * ms_out / 1000)
    y = y.copy()
    y[:i] *= np.linspace(0, 1, i)
    y[-o:] *= np.linspace(1, 0, o)
    return y


def save(path, y, min_dur=0.6):
    if len(y) < min_dur * SR:
        y = np.concatenate([y, np.zeros(int(min_dur * SR) - len(y))])
    y = 0.89 * y / (np.abs(y).max() + 1e-9)
    st = np.stack([y, y], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())
    print("->", path, "%.2f s" % (len(y) / SR))


def vut_tieu_de():
    d = 1.15
    body = noise_sweep(d, lambda t: 900 + 2600 * np.sin(np.pi * t) ** 1.5, lambda t: 1400 + 2500 * t,
                       lambda t: min(1, t / 0.06) * (1 - t) ** 1.2)
    shimmer = partials(d, [(3500, 0.25, 0.5, 0.05), (3520, 0.18, 0.45, 0.12)])
    return fade(body + shimmer, 2, 60)


def vut_ngan(d=0.16):
    return noise_sweep(d, lambda t: 2500 + 5500 * np.sin(np.pi * t), lambda t: 2500,
                       lambda t: min(1, t / 0.15) * (1 - t))


def ting_broll():
    y = partials(0.6, [(2200, 1.0, 0.22, 0.0), (3500, 0.45, 0.06, 0.015), (5000, 0.55, 0.09, 0.03),
                       (5800, 0.45, 0.07, 0.045), (7000, 0.30, 0.05, 0.06)])
    w = np.zeros_like(y)
    s = vut_ngan()
    w[:len(s)] = 0.35 * s
    return fade(y + w, 1, 40)


def ting_like():
    nhip = lambda o: partials(1.1, [(2900, 1.0, 0.35, 0), (5800, 0.5, 0.25, 0), (8700, 0.35, 0.18, 0),
                                    (14500, 0.18, 0.10, 0)], onset=o)
    return fade(nhip(0.0) + 0.7 * nhip(0.13), 1, 80)


def click_follow():
    def click():
        c = RNG.normal(0, 1, int(0.004 * SR)) * np.exp(-np.arange(int(0.004 * SR)) / (0.0008 * SR))
        return c + 0.6 * partials(0.012, [(2000, 1.0, 0.003, 0)])[:len(c)]
    y = np.zeros(int(0.12 * SR))
    a = click(); y[:len(a)] += a
    b = click(); k = int(0.075 * SR); y[k:k + len(b)] += 0.8 * b
    return y


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, fn in (("vut_tieu_de", vut_tieu_de), ("ting_broll", ting_broll), ("ting_like", ting_like),
                     ("click_follow", click_follow)):
        save(os.path.join(out, name + ".wav"), fn())
