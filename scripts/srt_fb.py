# -*- coding: utf-8 -*-
"""Xuat SRT theo truc thoi gian cua ban da chen feedback (final/clipN.fbmap.json).

srt.py xuat theo ban dung chua chen -> sau doan chen dau tien phu de lech dung bang do dai doan
feedback. Script nay gom cum giong srt.py, giu cau sau den dung diem cat ra (nhu sub_hold), roi doi
moc tung cum sang truc thoi gian cuoi. Khoang feedback de trong (video da co phu de chay chu cua khach).
Chay sau feedback_insert.py: python srt_fb.py N [N ...]
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cfg
from build import group_cues

NL = chr(10)


def t(x):
    h = int(x // 3600)
    m = int(x % 3600 // 60)
    s = x % 60
    return ("%02d:%02d:%06.3f" % (h, m, s)).replace('.', ',')


def run(n):
    W = cfg.W
    mp = "%s/final/clip%d.fbmap.json" % (W, n)
    fb = json.load(open(W + "/feedback.json", encoding="utf-8")).get(str(n), [])
    d = json.load(open(W + "/v%d.json" % n, encoding="utf-8"))
    keeps = json.load(open(W + "/v%d.meta.json" % n, encoding="utf-8"))["keeps"]
    cues = group_cues(d["segments"], keeps)
    raw = []
    for i, c in enumerate(cues, 1):
        nxt = cues[i][0][1] if i < len(cues) else 1e9
        end = min(c[-1][2] + 0.18, nxt - 0.01)
        if end <= c[0][1]:
            end = c[0][1] + 0.06
        raw.append([c[0][1], end, " ".join(x[0] for x in c)])
    if fb and os.path.exists(mp):
        m = json.load(open(mp))
        co, ci, tr = m["cuts"], m["resume"], m["transitions"]
        ats = sorted(float(x["at"]) for x in fb)
        for at, c in zip(ats, co):                    # cau sau bi hien som -> doi ra sau diem cat
            for r in raw:
                if at - 0.02 <= r[0] < c:
                    r[0] = c + 0.01
        out = []
        for a, b, txt in raw:
            j = sum(1 for c in co if c <= a)          # thuoc doan chinh thu j
            sh = 0.0 if j == 0 else tr[2 * j - 1] - ci[j - 1]
            if j < len(co):
                b = min(b, co[j] - 0.01)
            if b - a < 0.06:
                b = a + 0.06
            out.append((a + sh, b + sh, txt))
    else:
        out = [tuple(r) for r in raw]
    out.sort()
    for k in range(len(out) - 1):                     # khong de cum chong len cum sau
        if out[k][1] > out[k + 1][0] - 0.01:
            out[k] = (out[k][0], max(out[k][0] + 0.06, out[k + 1][0] - 0.01), out[k][2])
    os.makedirs(cfg.OUT_SUB, exist_ok=True)
    body = NL.join("%d%s%s --> %s%s%s%s" % (i, NL, t(a), t(b), NL, x, NL) for i, (a, b, x) in enumerate(out, 1))
    open(cfg.OUT_SUB + "/clip%d.srt" % n, "w", encoding="utf-8").write(body)
    print("clip%d.srt: %d dong%s" % (n, len(out), " (theo ban chen feedback)" if fb else ""))


if __name__ == "__main__":
    for a in sys.argv[1:]:
        run(int(a))
