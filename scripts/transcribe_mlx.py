# -*- coding: utf-8 -*-
"""Nhan giong ca lo tren GPU (nghe_may.py: mlx-whisper tren Mac Apple Silicon, faster-whisper tren Windows/NVIDIA) — cung dinh
dang vN.json voi transcribe.py. Ten file giu "mlx" vi cac tai lieu cu goi theo ten nay.

Khong dung VAD -> bo_bia=2.0 bo cau Whisper bia tren khoang lang dai ("Hay subscribe...").
Dung: python transcribe_mlx.py <thu_muc_lo> [N ...]   (doc audio/vN.wav, ghi vN.json; da co thi bo qua)
"""
import glob, json, os, sys, time, wave
import may, nghe_may  # noqa: F401

outdir = sys.argv[1]
only = {int(a) for a in sys.argv[2:]}
wavs = sorted(glob.glob(os.path.join(outdir, "audio", "v*.wav")), key=lambda p: int("".join(c for c in os.path.basename(p) if c.isdigit())))
for wav in wavs:
    name = os.path.splitext(os.path.basename(wav))[0]
    if only and int(name[1:]) not in only:
        continue
    dst = os.path.join(outdir, name + ".json")
    if os.path.exists(dst):
        print("skip", name, file=sys.stderr); continue
    lk = nghe_may.giu_gpu(toi_da=3600); t0 = time.time()   # chuyển chữ cả video: video khác có thể đang chuyển chữ lâu → chờ tối đa 1 giờ   # giu khoa GPU cho TUNG CLIP roi nha (viec nghe lai ngan cua lo khac chen vao duoc)
    r = nghe_may.nhan("v3", wav, bo_bia=2.0)
    segs = [{"start": s["start"], "end": s["end"], "text": s["text"],
             "words": [{"w": w["word"], "s": w["start"], "e": w["end"]} for w in s.get("words", [])]}
            for s in r["segments"]]
    with wave.open(wav) as w:
        dur = w.getnframes() / w.getframerate()   # do dai THAT cua tieng (build.py dung de cat doan cuoi)
    json.dump({"file": name, "duration": dur, "segments": segs}, open(dst + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(dst + ".tmp", dst)   # day_chuyen.py bat dau soan ngay khi thay vN.json -> ghi tron mot lan
    lk.close()
    time.sleep(1)   # nhuong cho viec nghe lai ngan dang xep hang
    print("done %s: %d doan, %.0f s" % (name, len(segs), time.time() - t0), file=sys.stderr)
