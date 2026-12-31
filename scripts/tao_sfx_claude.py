# -*- coding: utf-8 -*-
"""Tự tổng hợp bộ tiếng nhẹ cho ô "Claude làm" (30/12/2026: người dùng muốn cảnh nào vào cũng có tiếng, thẻ nào cũng có tiếng).
Cùng cách làm với tao_sfx.py, không lấy tiếng của ai.  Dùng: python scripts/tao_sfx_claude.py sfx-anhduc"""
import os, sys
import numpy as np
from tao_sfx import SR, RNG, fade, noise_sweep, partials, save, vut_ngan


def chong(y, z, t, k=1.0):
    i = int(t * SR); n = min(len(z), len(y) - i); y[i:i + n] += k * z[:n]; return y


def canh(notes, gio):                                        # vào cảnh: gió nhẹ + 2-3 nốt chuông
    y = partials(1.1, [(f, a, tau, d) for f, a, tau, d in notes])
    g = noise_sweep(0.42, lambda t: 700 + 2600 * t, lambda t: 1500, lambda t: np.sin(np.pi * min(1, t)) ** 2)
    return fade(chong(y, g, 0, gio), 2, 120)


def bup(f0, f1, d=0.13):                                     # "bụp" tròn: cao độ trượt nhanh
    t = np.arange(int(d * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.02)
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035), 2, 20)


def go():
    y = np.zeros(int(0.7 * SR))
    for t in (0.0, 0.13, 0.24, 0.38, 0.49):
        c = RNG.normal(0, 1, int(0.012 * SR)) * np.exp(-np.arange(int(0.012 * SR)) / (0.002 * SR))
        chong(y, c, t, 0.7 + 0.3 * RNG.random())
    return fade(y, 1, 20)


TIENG = {
    "cl_canh1": lambda: canh([(1047, 1.0, 0.30, 0.10), (1568, 0.7, 0.35, 0.18), (3136, 0.18, 0.15, 0.18)], 0.45),
    "cl_canh2": lambda: canh([(880, 1.0, 0.30, 0.10), (1319, 0.7, 0.35, 0.18), (2637, 0.18, 0.15, 0.18)], 0.45),
    "cl_canh3": lambda: canh([(1175, 0.9, 0.28, 0.10), (1760, 0.7, 0.32, 0.17), (2349, 0.35, 0.3, 0.24)], 0.45),
    "cl_bup": lambda: bup(900, 420),
    "cl_bup2": lambda: bup(1250, 640),
    "cl_buoc": lambda: fade(partials(0.8, [(784, 1.0, 0.16, 0), (1568, 0.3, 0.08, 0), (1175, 0.9, 0.22, 0.11), (2349, 0.25, 0.1, 0.11)]), 2, 60),
    "cl_dung": lambda: fade(partials(0.8, [(1319, 1.0, 0.14, 0), (1976, 0.9, 0.25, 0.09)]), 2, 60),
    "cl_canh_bao": lambda: fade(partials(0.8, [(587, 1.0, 0.13, 0), (1175, 0.3, 0.08, 0), (587, 1.0, 0.18, 0.2), (1175, 0.3, 0.1, 0.2)]), 2, 60),
    "cl_go": go,
    "cl_gui": lambda: fade(chong(partials(0.6, [(1568, 0.8, 0.18, 0.07)]), bup(500, 1300, 0.12), 0, 0.9), 2, 60),
}
if __name__ == "__main__":
    for ten, f in TIENG.items():
        save(os.path.join(sys.argv[1], ten + ".wav"), f())
