# -*- coding: utf-8 -*-
"""Do lai day hon: chua co b-roll nen lay mau tren toan bo clip,
chi tranh cua so co text animation."""
import json, subprocess, sys
import numpy as np
import avsync
import os
import cfg

W = cfg.W
def times(n, dur, step=0.35):
    busy = [(float(o["t"]) - 0.05, float(o["t"]) + 0.35)   # chi tranh luc the chu bay vao
            for o in json.load(open(W + "/overlays.json", encoding="utf-8")).get(str(n), [])]
    out, t = [], 1.2
    while t < dur - 1.5:
        if not any(a <= t <= b for a, b in busy):
            out.append(round(t, 2))
        t += step
    return out


if __name__ == "__main__":
    res = {}
    for n in (int(x) for x in (sys.argv[1:] or range(1, cfg.NCLIPS + 1))):
        dur = float(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", "%s/final/clip%d.mp4" % (W, n)],
            capture_output=True, text=True).stdout.strip())
        ds = avsync.run(n, times(n, dur))
        if not ds:
            continue
        arr = np.array(ds)
        lo, hi = np.percentile(arr, [20, 80])
        core = arr[(arr >= lo) & (arr <= hi)]
        if len(core) == 0:
            core = arr
        res[n] = round(float(core.mean()) * -1000)
        print("  clip%d: %d diem, bu %+d ms, sai so chuan %.0f ms"
              % (n, len(arr), res[n], arr.std() / max(1, len(arr)) ** 0.5 * 1000),
              flush=True)
    print("== ket qua ==")
    for k, v in sorted(res.items()):
        print("  clip%d: %+d ms" % (k, v))
    json.dump(res, open(W + "/avdelay_dense.json", "w"), indent=1)
