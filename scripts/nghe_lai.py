# -*- coding: utf-8 -*-
"""Nghe lai nhieu khuc ngan bang Whisper tren GPU (nghe_may.py: mlx tren Mac, faster-whisper tren Windows/NVIDIA) — cong cu
chung cho AI bien tap / xem lai, thay cho viec moi agent tu viet script Whisper (nhieu tien trinh nap mo hinh cung luc lam
tran bo nho va treo may).

viec.json: [{"id": "j12", "a": 61.2, "b": 64.0, "model": "v3"|"v2", "prompt": "Thac si Duc" (tuy chon)}, ...]
Moi model nap 1 lan; khuc cat thang tu wav 16 kHz (khong goi ffmpeg). Ket qua (moi dong 1 viec, giay GOC):
{"id", "a", "b", "model", "prompt", "text", "words": [[chu, s, e, xac_suat], ...]}
Dung: python nghe_lai.py <audio/vN.wav> <viec.json> <ket_qua.jsonl>
"""
import json, sys, wave
import numpy as np
import may, nghe_may  # noqa: F401

wav, jobs, out = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
with wave.open(wav) as w:
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
assert sr == 16000, "can wav 16 kHz mono (audio/vN.wav)"
lk = nghe_may.giu_gpu()   # MOT tien trinh GPU mot luc (viec ngan ~1-2 s/khuc nen xep hang khong ton nhieu)
with open(out, "w", encoding="utf-8") as f:
    for model in ("v3", "v2"):   # gom theo model -> moi model nap mot lan
        for j in [j for j in jobs if j.get("model", "v3") == model]:
            a, b = float(j["a"]), float(j["b"])
            seg = x[int(a * sr):int(b * sr)]
            r = nghe_may.nhan(model, seg, prompt=j.get("prompt")) if len(seg) > sr * 0.05 else {"text": "", "segments": []}
            words = [[w["word"].strip(), round(a + w["start"], 3), round(a + w["end"], 3), round(w.get("probability", 0), 2)]
                     for s in r["segments"] for w in s.get("words", [])]
            f.write(json.dumps({"id": j.get("id"), "a": a, "b": b, "model": model, "prompt": j.get("prompt"),
                                "text": r["text"].strip(), "words": words}, ensure_ascii=False) + "\n")
            f.flush()
lk.close()
print("xong %d viec -> %s" % (len(jobs), out))
