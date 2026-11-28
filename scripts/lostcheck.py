# -*- coding: utf-8 -*-
"""Tìm tiếng nói bị cắt mất: vùng có năng lượng giọng thật trong file gốc
nhưng nằm ngoài các đoạn giữ lại (keeps). Whisper bỏ sót từ/cụm từ hoặc
đặt mốc cuối từ quá sớm -> bước cắt khoảng lặng xoá luôn phần có tiếng."""
import json, sys, wave
import numpy as np

HOP = 0.02          # 20 ms


def speech_frames(wav):
    w = wave.open(wav)
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768
    k = int(sr * HOP)
    n = len(x) // k
    r = np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1))
    db = 20 * np.log10(r + 1e-9)
    loud = np.percentile(db, 95)
    floor = np.percentile(db, 10)
    thr = max(-55.0, loud - 32.0, floor + 8.0)   # nen on cao (khong cong chan) thi nang nguong
    return db > thr, db, thr


def runs(mask, min_len):
    out, s = [], None
    for i, v in enumerate(np.append(mask, False)):
        if v and s is None:
            s = i
        elif not v and s is not None:
            if (i - s) * HOP >= min_len:
                out.append((s * HOP, i * HOP))
            s = None
    return out


def check(wav, keeps, min_len=0.08):
    sp, db, thr = speech_frames(wav)
    t = np.arange(len(sp)) * HOP + HOP / 2
    kept = np.zeros(len(sp), bool)
    for a, b in keeps:
        kept |= (t >= a) & (t <= b)
    lost = runs(sp & ~kept, min_len)
    return lost, thr


if __name__ == "__main__":
    W = sys.argv[1]
    ids = [int(a) for a in sys.argv[2:]]
    for n in ids:
        keeps = json.load(open("%s/v%d.meta.json" % (W, n), encoding="utf-8"))["keeps"]
        lost, thr = check("%s/audio/v%d.wav" % (W, n), keeps)
        tot = sum(b - a for a, b in lost)
        print("clip%d: %d cho mat tieng, tong %.2fs (nguong %.0f dB)" % (n, len(lost), tot, thr))
        for a, b in lost:
            print("    %.2f-%.2f (%.2fs)" % (a, b, b - a))
