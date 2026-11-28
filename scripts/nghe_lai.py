# -*- coding: utf-8 -*-
"""Nghe lai nhieu khuc ngan bang mlx-whisper (GPU) — cong cu chung cho agent bien tap / kiem chung, thay cho viec moi
agent tu viet script faster-whisper CPU (lo lo-0410: moi lan nghe lai 20-50 phut, 6-7 tien trinh tranh CPU).

viec.json: [{"id": "j12", "a": 61.2, "b": 64.0, "model": "v3"|"v2", "prompt": "Thac si Duc" (tuy chon)}, ...]
Moi model nap 1 lan; khuc cat thang tu wav 16 kHz (khong goi ffmpeg). Ket qua (moi dong 1 viec, giay GOC):
{"id", "a", "b", "model", "prompt", "text", "words": [[chu, s, e, xac_suat], ...]}
Dung: .venv-mlx/bin/python nghe_lai.py <audio/vN.wav> <viec.json> <ket_qua.jsonl>
"""
import fcntl, json, os, sys, wave
import numpy as np
import mlx_whisper

REPO = {"v3": "mlx-community/whisper-large-v3-mlx", "v2": "mlx-community/whisper-large-v2-mlx"}

wav, jobs, out = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
with wave.open(wav) as w:
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
assert sr == 16000, "can wav 16 kHz mono (audio/vN.wav)"
# MOT tien trinh GPU mot luc: 12 agent cung nap large-v3/v2 (~3 GB moi model) lam het 24 GB bo nho chung -> may treo
# (lo lo-0510, 09/10 20:03 JetsamEvent, treo toi khi khoi dong lai). Viec ngan (~1-2 s/khuc) nen xep hang khong ton nhieu.
# Lo lo-3010 31/10: thu 2 cho GPU (2 tien trinh mlx cung luc + ma hoa videotoolbox) -> may TREO 09:28, khoi dong lai 11:22.
# Quay ve MOT cho.
lk = open(os.path.expanduser("~/AI/ds-video-vertical/.gpu_whisper.lock"), "w"); fcntl.flock(lk, fcntl.LOCK_EX)
with open(out, "w", encoding="utf-8") as f:
    for model in ("v3", "v2"):   # gom theo model -> moi model nap mot lan
        for j in [j for j in jobs if j.get("model", "v3") == model]:
            a, b = float(j["a"]), float(j["b"])
            seg = x[int(a * sr):int(b * sr)]
            r = mlx_whisper.transcribe(seg, path_or_hf_repo=REPO[model], language="vi", word_timestamps=True,
                                       condition_on_previous_text=False, initial_prompt=j.get("prompt"))
            words = [[w["word"].strip(), round(a + w["start"], 3), round(a + w["end"], 3), round(w.get("probability", 0), 2)]
                     for s in r["segments"] for w in s.get("words", [])]
            f.write(json.dumps({"id": j.get("id"), "a": a, "b": b, "model": model, "prompt": j.get("prompt"),
                                "text": r["text"].strip(), "words": words}, ensure_ascii=False) + "\n")
            f.flush()
print("xong %d viec -> %s" % (len(jobs), out))
