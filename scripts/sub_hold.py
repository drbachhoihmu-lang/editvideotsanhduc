# -*- coding: utf-8 -*-
"""Giu phu de khong "loe" dong moi truoc diem chen feedback.

Whisper hay dat dau chu dau tien cua cau sau ngay sau chu cuoi cau truoc (som 0,3-0,5 s so voi
tieng that), nen dong phu de moi hien len trong khoang lang, roi canh truot sang doan feedback,
quay lai moi nghe cau do. Script nay doi cac su kien phu de bat dau trong [at, diem cat ra) cua
moi doan chen (feedback.json) ra sau diem cat ra (moi chu toi thieu 0,12 s, day cac chu sau cho khoi chong).

Chay SAU khi da co ban dung (final/clipN.mp4 chua chen, hoac final/clipN.prefb.mp4) va TRUOC
lan dung lai final.py: python sub_hold.py N [N ...]
Lam lai nhieu lan khong sao (su kien da o sau diem cat thi giu nguyen). Ban goc: vN.ass.bak.
"""
import json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feedback_insert as F

W = F.W
MIN_WORD = 0.12        # moi chu bi doi giu it nhat 0,12 s de mat kip doc


def ts(s):
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def fmt(t):
    cs = int(round(t * 100))
    return "%d:%02d:%02d.%02d" % (cs // 360000, cs // 6000 % 60, cs // 100 % 60, cs % 100)


def comment(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout.strip()


def hold(n):
    fb = json.load(open("%s/feedback.json" % W, encoding="utf-8")).get(str(n), [])
    if not fb:
        print("clip%d: khong co doan chen" % n)
        return
    fin, pre = "%s/final/clip%d.mp4" % (W, n), "%s/final/clip%d.prefb.mp4" % (W, n)
    src = fin if not comment(fin) else pre          # ban dung moi chua gan tag -> cung truc thoi gian
    cuts = []
    for ins in fb:
        at = float(ins["at"])
        co, ci, (pe, no) = F.pause_cuts(src, at)
        cuts.append((at, co))
    ass = "%s/v%d.ass" % (W, n)
    if not os.path.exists(ass + ".bak"):
        shutil.copy(ass, ass + ".bak")
    lines = open(ass, encoding="utf-8").read().split("\n")
    ev = [i for i, L in enumerate(lines) if L.startswith("Dialogue")]
    moved = 0
    for at, co in cuts:
        cur = None                                   # moc thoi gian tiep theo con trong sau diem cat
        for i in ev:
            p = lines[i].split(",", 9)
            a, b = ts(p[1]), ts(p[2])
            if at - 0.02 <= a < co:                  # chu cua cau sau bi hien som -> doi ra sau diem cat
                a2 = co + 0.01 if cur is None else cur
            elif cur is not None and a < cur:        # day cac chu ke tiep cho khoi chong len nhau
                a2 = cur
            else:
                if cur is not None:
                    break
                continue
            b2 = max(b, a2 + min(MIN_WORD, max(0.06, b - a)))
            p[1], p[2] = fmt(a2), fmt(b2)
            lines[i] = ",".join(p)
            cur, moved = b2, moved + 1
    open(ass, "w", encoding="utf-8", newline="").write("\n".join(lines))
    print("clip%d: %s | doi %d su kien phu de (nguon do: %s)"
          % (n, ", ".join("%.2f->%.2f" % c for c in cuts), moved, os.path.basename(src)), flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        hold(int(a))
