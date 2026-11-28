# -*- coding: utf-8 -*-
"""In dong thoi gian cua ban da cat + tang toc (chinh la moc dung cho b-roll/overlay)."""
import json, sys
import os
import cfg
SPEED = cfg.SPEED
def remap(t, keeps):
    acc = 0.0
    for a, b in keeps:
        if t < a: return acc / SPEED
        if t <= b: return (acc + (t - a)) / SPEED
        acc += (b - a)
    return acc / SPEED

for n in (int(x) for x in (sys.argv[1:] or range(1, cfg.NCLIPS + 1))):
    d = json.load(open('v%d.json' % n, encoding='utf-8'))
    k = json.load(open('v%d.meta.json' % n, encoding='utf-8'))['keeps']
    tot = sum(b - a for a, b in k) / SPEED
    print('===== clip%d  (dai %.1fs)' % (n, tot))
    for s in d['segments']:
        a, b = remap(s['start'], k), remap(s['end'], k)
        print('  %6.2f-%6.2f  %s' % (a, b, s['text']))
