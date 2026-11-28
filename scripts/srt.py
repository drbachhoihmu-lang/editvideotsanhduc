# -*- coding: utf-8 -*-
"""Xuất SRT theo cụm (dùng chung cách gom cụm với bản burn sub)."""
import json, os, sys
import cfg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.makedirs(cfg.OUT_SUB, exist_ok=True)
from build import group_cues

NL = chr(10)


def t(x):
    h = int(x // 3600)
    m = int(x % 3600 // 60)
    s = x % 60
    return ("%02d:%02d:%06.3f" % (h, m, s)).replace('.', ',')


n = sys.argv[1]
d = json.load(open(cfg.W + '/v%s.json' % n, encoding='utf-8'))
keeps = json.load(open(cfg.W + '/v%s.meta.json' % n, encoding='utf-8'))['keeps']
cues = group_cues(d['segments'], keeps)

out = []
for i, c in enumerate(cues, 1):
    nxt = cues[i][0][1] if i < len(cues) else 1e9
    end = min(c[-1][2] + 0.18, nxt - 0.01)      # không đè lên cụm sau
    if end <= c[0][1]:
        end = c[0][1] + 0.06
    text = ' '.join(x[0] for x in c)
    out.append("%d%s%s --> %s%s%s%s" % (i, NL, t(c[0][1]), t(end), NL, text, NL))

open(cfg.OUT_SUB + '/clip%s.srt' % n, 'w', encoding='utf-8').write(NL.join(out))
print("clip%s.srt: %d dong" % (n, len(cues)))
