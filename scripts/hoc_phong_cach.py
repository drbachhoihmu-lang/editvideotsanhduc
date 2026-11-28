# -*- coding: utf-8 -*-
"""Trich du lieu de hoc cach edit tu cac reel mau:
- cat canh (ffmpeg scene) -> pt/<id>.cuts.json
- loi thoai co moc tu (faster-whisper large-v3) -> pt/<id>.words.json + .txt
- tam khung hinh: moi 2 s + ngay sau moi diem cat, co ghi giay -> pt/<id>_sheetN.jpg
- am thanh: LUFS, muc nen trong khoang lang (co nhac nen?), so diem "dap" trong khoang lang (SFX)
Dung: python hoc_phong_cach.py <thu_muc_video_mau>   (moi file .mp4 trong thu muc; ma = ten file bo "reel_")
Chay lai duoc: video da co pt/<ma>.stats.json thi bo qua. Xem references/ads-style.md muc 10.
"""
import glob, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if hasattr(os, "add_dll_directory"):
    for _sub in ("cublas/bin", "cudnn/bin", "cuda_nvrtc/bin"):
        for _p in Path(sys.prefix, "Lib/site-packages/nvidia").glob(_sub):
            os.add_dll_directory(str(_p))
            os.environ["PATH"] = str(_p) + os.pathsep + os.environ["PATH"]

if len(sys.argv) < 2:
    sys.exit(__doc__)
os.chdir(sys.argv[1])
FILES = {os.path.basename(f)[:-4].replace("reel_", "", 1): f for f in sorted(glob.glob("*.mp4"))}
ORDER = list(FILES)
os.makedirs("pt", exist_ok=True)


def _font(size):
    for f in ("C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


FONT = _font(22)


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                capture_output=True, text=True).stdout)


def cuts(f):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", f, "-an", "-vf", "scale=240:-2,select='gt(scene,0.27)',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def frame(f, t, w=270):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", f, "-frames:v", "1",
                          "-vf", "scale=%d:%d" % (w, w * 16 // 9), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    h = w * 16 // 9
    if len(raw) < w * h * 3:
        return Image.new("RGB", (w, h))
    return Image.fromarray(np.frombuffer(raw[:w * h * 3], np.uint8).reshape(h, w, 3))


def sheets(f, rid, D, cl):
    ts = set(round(x, 1) for x in np.arange(0.5, D, 2.0))
    ts |= set(round(c + 0.2, 1) for c in cl if c + 0.2 < D)
    ts = sorted(ts)
    marks = set(round(c + 0.2, 1) for c in cl)
    cols, rows, w = 8, 3, 270
    h = w * 16 // 9
    per = cols * rows
    out = []
    for s in range(0, len(ts), per):
        im = Image.new("RGB", (cols * w, rows * (h + 28)), "white")
        d = ImageDraw.Draw(im)
        for k, t in enumerate(ts[s:s + per]):
            x, y = (k % cols) * w, (k // cols) * (h + 28)
            im.paste(frame(f, t, w), (x, y + 28))
            d.text((x + 6, y + 2), ("%.1fs" % t) + (" CUT" if t in marks else ""), fill="red" if t in marks else "black", font=FONT)
        p = "pt/%s_sheet%d.jpg" % (rid, s // per + 1)
        im.save(p, quality=80)
        out.append(p)
    return out


def audio_stats(f, words):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, "<i2").astype(float) / 32768
    k = 320  # 20 ms
    n = len(x) // k
    db = 20 * np.log10(np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1)) + 1e-9)
    speech = np.zeros(n, bool)
    for w in words:
        speech[int(w["s"] / 0.02):int(w["e"] / 0.02) + 1] = True
    gap = ~speech
    # dien tap: khoang trong >= 0,3 s
    floor = float(np.median(db[gap])) if gap.sum() > 50 else None
    # diem dap trong khoang khong noi: tang > 12 dB so voi 100 ms truoc
    hits = []
    for i in range(5, n):
        if gap[i] and db[i] - db[i - 5:i].mean() > 12 and db[i] > -35:
            if not hits or i * 0.02 - hits[-1] > 0.4:
                hits.append(round(i * 0.02, 2))
    lufs = subprocess.run(["ffmpeg", "-v", "info", "-i", f, "-af", "ebur128", "-f", "null", "-"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", lufs)
    return {"lufs": float(I[-1]) if I else None, "gap_floor_db": floor, "speech_db": float(np.median(db[speech])) if speech.any() else None,
            "gap_hits": hits}


def main():
    from faster_whisper import WhisperModel
    try:
        m = WhisperModel("large-v3", device="cuda", compute_type="float16")
    except Exception:
        m = WhisperModel("large-v3", device="cpu", compute_type="int8")
    for i, rid in enumerate(ORDER, 1):
        f = FILES[rid]
        if os.path.exists("pt/%s.stats.json" % rid):
            continue
        D = dur(f)
        cl = cuts(f)
        json.dump(cl, open("pt/%s.cuts.json" % rid, "w"))
        segs, _ = m.transcribe(f, language="vi", word_timestamps=True, vad_filter=True, beam_size=5)
        segs = list(segs)
        words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]
        json.dump(words, open("pt/%s.words.json" % rid, "w", encoding="utf-8"), ensure_ascii=False)
        with open("pt/%s.txt" % rid, "w", encoding="utf-8") as fo:
            for s in segs:
                fo.write("[%6.1f-%6.1f] %s\n" % (s.start, s.end, s.text.strip()))
        sh = sheets(f, rid, D, cl)
        st = audio_stats(f, words)
        st.update({"stt": i, "dur": round(D, 1), "n_cuts": len(cl), "cuts_per_10s": round(len(cl) / D * 10, 2), "sheets": sh})
        json.dump(st, open("pt/%s.stats.json" % rid, "w"), indent=1)
        print("%2d %s: %.0fs, %d cat canh, LUFS %s, nen lang %s dB, %d diem dap" %
              (i, rid, D, len(cl), st["lufs"], None if st["gap_floor_db"] is None else round(st["gap_floor_db"], 1), len(st["gap_hits"])), flush=True)
    print("HET", flush=True)


if __name__ == "__main__":
    main()
