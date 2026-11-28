# -*- coding: utf-8 -*-
"""LUT cho video phong kham that (rem xam, ao blouse trang bi am do nhe).
Do duoc: ao trang R225 G210 B213 -> can lai cho trung tinh, them tuong phan nhe."""
import numpy as np
import os
import cfg

N = 33
OUT = cfg.W + "/bs_room.cube"

WB = np.array([0.962, 1.028, 1.012])   # khu am do/hong tren ao trang
GAMMA = 0.96                            # nang rat nhe trung tinh
CONTRAST = 0.16                         # cong chu S vua phai, anh goc hoi bet
SAT = 1.12
SKIN_SAT = 1.02                         # da da du am, khong day them
BLACK = 0.010


def s_curve(x, k):
    return x + k * (x * x * (3 - 2 * x) - x)


def grade(rgb):
    x = np.clip(rgb * WB, 0, 1)
    luma = x @ np.array([0.2126, 0.7152, 0.0722])
    l2 = s_curve(np.power(np.clip(luma, 1e-6, 1), GAMMA), CONTRAST)
    x = x * (l2 / np.clip(luma, 1e-6, None))[..., None]
    mx, mn = x.max(-1), x.min(-1)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
    skin = np.exp(-((hue - 25.0) / 18.0) ** 2) * ((mx - mn) > 0.04)
    s = SAT + (SKIN_SAT - SAT) * skin
    l3 = x @ np.array([0.2126, 0.7152, 0.0722])
    x = l3[..., None] + (x - l3[..., None]) * s[..., None]
    x[..., 0] += 0.004 * skin
    x = BLACK + x * (1 - BLACK)
    return np.clip(x, 0, 1)


if __name__ == "__main__":
    idx = np.linspace(0, 1, N)
    g = np.stack(np.meshgrid(idx, idx, idx, indexing="ij"), -1)   # [b][g][r]
    grid = g.reshape(-1, 3)[:, ::-1]        # cube doc theo thu tu r nhanh nhat
    out = grade(grid)
    with open(OUT, "w") as f:
        f.write("TITLE \"bs room\"\nLUT_3D_SIZE %d\n" % N)
        for v in out:
            f.write("%.6f %.6f %.6f\n" % tuple(v))
    print("xong", OUT, len(out), "diem")
