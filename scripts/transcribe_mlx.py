# -*- coding: utf-8 -*-
"""Nhan giong ca lo bang mlx-whisper (GPU Apple Silicon) — cung dinh dang vN.json voi transcribe.py.

Do 05/10/2026 tren M4 Pro, 120 s giong Anh Duc, large-v3, co moc tung tu: mlx 18 s / faster-whisper CPU int8 547 s;
khop chu voi ban soat tay 92,8 % / 83,6 %, lech moc dau tu nhu nhau (trung vi 0,02 s). Chay bang venv rieng
~/AI/ds-video-vertical/.venv-mlx (mlx-whisper keo theo torch/numba, khong tron vao .venv chinh).
mlx-whisper khong co VAD -> hallucination_silence_threshold bo cau bia tren khoang lang dai ("Hay subscribe...").
Dung: .venv-mlx/bin/python transcribe_mlx.py <thu_muc_lo> [N ...]   (doc audio/vN.wav, ghi vN.json; da co thi bo qua)
"""
import fcntl, glob, json, os, sys, time, wave
import mlx_whisper

REPO = "mlx-community/whisper-large-v3-mlx"
# dung chung khoa GPU voi nghe_lai.py (nhieu tien trinh mlx cung luc lam het bo nho chung -> may treo). Giu cho TUNG CLIP roi nha
# (lo lo-3010 31/10: giu suot ca lo 41 clip lam ~17 viec nghe lai cua lo dang dung cho hang gio)
def giu_cho():
    while True:
        for ten in (".gpu_whisper.lock",):   # MOT cho (2 cho -> may treo 31/10 09:28)
            f = open(os.path.expanduser("~/AI/ds-video-vertical/" + ten), "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
            except BlockingIOError:
                f.close()
        time.sleep(0.5)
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
    lk = giu_cho(); t0 = time.time()
    r = mlx_whisper.transcribe(wav, path_or_hf_repo=REPO, language="vi", word_timestamps=True,
                               condition_on_previous_text=False, hallucination_silence_threshold=2.0)
    segs = [{"start": s["start"], "end": s["end"], "text": s["text"].strip(),
             "words": [{"w": w["word"], "s": w["start"], "e": w["end"]} for w in s.get("words", [])]}
            for s in r["segments"]]
    with wave.open(wav) as w:
        dur = w.getnframes() / w.getframerate()   # do dai THAT cua tieng (build.py dung de cat doan cuoi)
    json.dump({"file": name, "duration": dur, "segments": segs}, open(dst + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(dst + ".tmp", dst)   # day_chuyen.py bat dau soan ngay khi thay vN.json -> ghi tron mot lan
    lk.close()
    time.sleep(3)   # nhuong cho viec nghe lai ngan dang xep hang
    print("done %s: %d doan, %.0f s" % (name, len(segs), time.time() - t0), file=sys.stderr)
