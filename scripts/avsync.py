# -*- coding: utf-8 -*-
"""Đo lệch hình-tiếng THẬT:
- hình: dò frame bản cuối trong file nguồn -> giây nguồn của HÌNH
- tiếng: dò sóng âm bản cuối trong âm thanh nguồn -> giây nguồn của TIẾNG
Hai con số cùng một mốc output, hiệu số chính là độ lệch thật.
"""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image
import os
import cfg

W = cfg.W
TMP = W + "/synctmp/%d" % os.getpid()   # rieng tung tien trinh: 2 dung.py chay song song tung de chung fa.wav/sa.wav (lo 04/10)
SPEED = cfg.SPEED
SR = 16000
CROP = "crop=520:400:280:540"   # chi lay vung mat, tranh the chu o duoi cam
if cfg.NGANG:                   # khung ngang 1920x1080: mat o giua tren (lo 18-11: mat x~880-1170, y~135-470)
    CROP = "crop=520:400:700:120"


def wav(path):
    w = wave.open(path)
    return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32)


def extract_audio(src, dst, tempo=None, keep_offset=False):
    # chi giu dai tan giong noi -> nhac nen va sfx khong lam nhieu
    af = "highpass=f=260,lowpass=f=3600,aresample=%d" % SR
    if keep_offset:
        # GIU offset cua ranh audio -> cung moc thoi gian voi hinh
        af = "aresample=async=1:first_pts=0," + af
    if tempo:
        af = "atempo=%.4f," % tempo + af
    subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1",
                    "-af", af, "-ar", str(SR), "-c:a", "pcm_s16le", "-y", dst],
                   check=True)
    return wav(dst)


def grab(src, t, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.4f" % t, "-i", src,
                    "-frames:v", "1", "-vf", CROP + ",scale=140:124,format=gray",
                    "-update", "1", "-y", dst], check=True)
    return np.asarray(Image.open(dst)).astype(np.float32)


def grab_many(src, t0, count):
    """Lay lien count frame tu t0 trong MOT lan goi ffmpeg."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.4f" % t0, "-i", src,
                        "-frames:v", str(count),
                        "-vf", CROP + ",scale=140:124,format=gray",
                        "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                       capture_output=True)
    n = 140 * 124
    buf = np.frombuffer(r.stdout, dtype=np.uint8)
    k = len(buf) // n
    return buf[:k * n].reshape(k, 124, 140).astype(np.float32)


def model_src_time(t_out, keeps):
    x = t_out * SPEED
    acc = 0.0
    for a, b in keeps:
        ln = b - a
        if x <= acc + ln:
            return a + (x - acc)
        acc += ln
    return keeps[-1][1]


def audio_src_time(fa, sa, t_out, ta_guess, win=1.0, span=1.5):
    """Dò đoạn âm quanh t_out của bản cuối trong âm nguồn, trả về giây nguồn thật."""
    # bản cuối đã tăng tốc -> kéo chậm lại bằng cách lấy đoạn rồi so trên nguồn
    i0 = int((t_out - win / 2) * SR)
    seg = fa[max(0, i0): max(0, i0) + int(win * SR)]
    if len(seg) < 100:
        return None
    seg = seg - seg.mean()
    j0 = int(max(0.0, ta_guess - span) * SR)
    j1 = int((ta_guess + span) * SR)
    ref = sa[j0:j1]
    if len(ref) < len(seg) + 10:
        return None
    ref = ref - ref.mean()
    n = len(ref)
    N = 1 << int(np.ceil(np.log2(n + len(seg))))
    c = np.fft.irfft(np.fft.rfft(ref, N) * np.conj(np.fft.rfft(seg, N)), N)
    valid = c[:n - len(seg) + 1]
    lag = int(np.argmax(valid))
    # do tin cay: dinh tuong quan chuan hoa theo nang luong hai doan
    w = ref[lag:lag + len(seg)]
    den = np.linalg.norm(w) * np.linalg.norm(seg) + 1e-9
    conf = float(valid[lag] / den)
    return j0 / SR + lag / SR + win / 2, conf


def run(n, times):
    os.makedirs(TMP, exist_ok=True)
    keeps = json.load(open("%s/v%d.meta.json" % (W, n), encoding="utf-8"))["keeps"]
    fin = "%s/final/clip%d.mp4" % (W, n)
    key = "%s/prep/clip%d.mp4" % (W, n)
    # âm bản cuối kéo chậm về tốc độ gốc để so được với nguồn
    fa = extract_audio(fin, "%s/fa.wav" % TMP, tempo=1.0 / SPEED)
    sa = extract_audio(key, "%s/sa.wav" % TMP, keep_offset=True)
    print("clip%d" % n)
    print("  %-7s %-10s %-10s %s" % ("t_out", "hinh@", "tieng@", "lech (hinh-tieng)"))
    ds = []
    for t in times:
        g = model_src_time(t, keeps)
        ref = grab(fin, t, "%s/r.png" % TMP)
        base = round(g * 30.0)
        t0 = max(0.0, (base - 36) / 30.0)
        cands = grab_many(key, t0, 73)
        if len(cands) == 0:
            continue
        errs = ((cands - ref[None, :, :]) ** 2).mean(axis=(1, 2))
        bi = int(np.argmin(errs))
        bt = t0 + bi / 30.0
        # khop phai ro rang hon han phan con lai, neu khong thi bo
        if errs[bi] > 0.35 * float(np.median(errs)):
            print("  %-7.2f (bo: hinh khong khop ro)" % t)
            continue
        # vị trí trên trục âm của bản cuối (đã kéo chậm) = t * SPEED
        r = audio_src_time(fa, sa, t * SPEED, g)
        if r is None:
            continue
        at, conf = r
        if conf < 0.55:
            print("  %-7.2f (bo: tieng khong khop ro, conf %.2f)" % (t, conf))
            continue
        d = bt - at
        ds.append(d)
        print("  %-7.2f %-10.3f %-10.3f %+.3f s" % (t, bt, at, d))
    if ds:
        print("  => hinh %s tieng %.0f ms (trung binh)"
              % ("CHAM hon" if np.mean(ds) < 0 else "SOM hon", abs(np.mean(ds)) * 1000))
    return ds


def lech_goc(n):
    """Tiếng của prep/clipN.mp4 lệch bao nhiêu giây so với FILE GỐC, cả hai giữ mốc tiếng–hình của chính file (dương = tiếng
    của prep đi SỚM hơn hình). run() chỉ so bản cuối với prep nên prep đã lệch sẵn thì không thấy (lô 22/11/2026: lọc ồn làm
    mất khoảng trễ 0,77 s của tiếng, run() vẫn báo 10 ms). Trả (giây, số điểm đo); không có clips.json / file gốc -> None."""
    try:
        goc = os.path.join(cfg.SRC, json.load(open(W + "/clips.json", encoding="utf-8"))[str(n)])
    except (OSError, ValueError, KeyError):
        return None
    if not os.path.exists(goc):
        return None
    os.makedirs(TMP, exist_ok=True)
    ga = extract_audio(goc, "%s/ga.wav" % TMP, keep_offset=True)
    pa = extract_audio("%s/prep/clip%d.mp4" % (W, n), "%s/pa.wav" % TMP, keep_offset=True)
    dai, ds = len(ga) / SR, []
    for k in range(1, 10):                                # 9 điểm rải đều theo chiều dài clip
        t = dai * k / 10
        r = audio_src_time(ga, pa, t, t, win=4.0, span=3.0)
        if r and r[1] >= 0.55:
            ds.append(t - r[0])
    return (float(np.median(ds)), len(ds)) if ds else None


if __name__ == "__main__":
    if sys.argv[1] == "--goc":                            # python avsync.py --goc N: prep có còn khớp tiếng–hình với file gốc không
        n = int(sys.argv[2]); kq = lech_goc(n)
        print("clip%d: tieng cua prep so voi file goc: %+d ms (%d diem)" % (n, round(kq[0] * 1000), kq[1]) if kq
              else "clip%d: khong do duoc voi file goc (khong co clips.json / file goc / tieng khong khop)" % n)
    else:
        run(int(sys.argv[1]), [float(x) for x in sys.argv[2:]])
