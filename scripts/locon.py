# -*- coding: utf-8 -*-
"""Loc on bang tru pho voi MAU ON THAT tu chon (kieu Anh Duc, mic lav Canon nen -32 dB luc nghi).

Cach lam (lo MVI_3485, 03/10/2026): tim cua so NGHI dai >= MIN_S s yen nhat trong audio/vN.wav (loai moi khung co tu Whisper,
bo 5 s dau vi may hay chua thu), lay pho trung vi doan do lam nen; thuat toan Wiener decision-directed cua denoise.py,
ALPHA 1.3, FLOOR -14 (giu chut hoi phong). Chay tren KENH MICRO (kenh_mic.mic_channel; config "mic_channel" chi de ep tay),
ghep lai thanh prep_dn/clipN.mp4 (video copy tu prep_dep/ neu co, khong thi prep_mau/ hoac prep/; tieng giu dung khoang tre
so voi hinh cua file nguon — xem tre_tieng).
Ket qua: nen -32 -> -45 dB, giong -0,6 dB, Whisper giu du chu. Khong co doan nghi >= MIN_S thi roi ve denoise_minstat.

Dung: python locon.py N [N ...]   (sau transcribe/clean, truoc final.py; roi tro prep -> prep_dn)
"""
import json, os, subprocess, sys, wave
import numpy as np
import cfg
import denoise as D

ALPHA, FLOOR_DB, MIN_S = 1.3, -14.0, 2.5
MIC = cfg.C.get("mic_channel")    # ep tay; mac dinh do tung clip bang kenh_mic (lo 04/10: clip 7-15 micro o FL)
LOUD_DB = -25.0                   # cua so mau on co khung to hon -> co tieng noi Whisper bo sot (lo 04/10 clip 3)


def quiet_window(n):
    w = wave.open("%s/audio/v%d.wav" % (cfg.W, n)); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
    k = int(sr * 0.05); m = len(x) // k
    db = 20 * np.log10(np.sqrt((x[:m * k].reshape(m, k) ** 2).mean(1)) + 1e-9)
    d = json.load(open("%s/v%d.json" % (cfg.W, n), encoding="utf-8"))
    speech = np.zeros(m, bool)
    for s in d["segments"]:
        for wd in s["words"]:
            speech[max(0, int(wd["s"] / 0.05) - 4):int(wd["e"] / 0.05) + 5] = True
    for dur in (MIN_S, 1.5, 1.0):    # cua so ngan dan neu clip it cho nghi
        W = int(dur / 0.05); best = None
        for i in range(int(5 / 0.05), m - W, 5):
            if speech[i:i + W].any():
                continue
            seg = db[i:i + W]
            if seg.max() < -55 or seg.max() > LOUD_DB:   # im tuyet doi (chua thu) / co tieng noi -> khong phai tieng phong
                continue
            cand = (seg.max(), i * 0.05)
            if best is None or cand < best:
                best = cand
        if best:
            return (best[1], best[1] + dur, best[0])
    return None


def tre_tieng(path):
    """Tiếng của file bắt đầu trễ hơn hình bao nhiêu giây (mốc của rãnh tiếng trong file; cùng cách đo với final.audio_offset)."""
    r = (subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=start_time", "-of", "csv=p=0", path],
                        capture_output=True, text=True).stdout.split() or [""])[0].strip(",")
    try:
        return max(0.0, float(r))
    except ValueError:
        return 0.0


def run(n):
    src = None
    for d in ("prep_dep", "prep_mau", "prep"):
        p = "%s/%s/clip%d.mp4" % (cfg.W, d, n)
        if os.path.exists(p) and not os.path.islink(p) or (os.path.exists(p) and d == "prep"):
            src = p; break
    if src is None:
        sys.exit("clip%d: khong thay prep" % n)
    os.makedirs(cfg.W + "/dn", exist_ok=True); os.makedirs(cfg.W + "/prep_dn", exist_ok=True)
    raw = "%s/dn/raw%d.wav" % (cfg.W, n); out = "%s/dn/clean%d.wav" % (cfg.W, n)
    ch = (subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", src],
                         capture_output=True, text=True).stdout.split() or [""])[0].strip(",")
    import kenh_mic
    mic = MIC or (kenh_mic.mic_channel(src) if ch == "2" else None)
    af = "pan=mono|c0=%s" % mic if mic else "anull"     # None = 2 kenh deu co giong, cung pha -> tron (-ac 1)
    print("clip%d: kenh micro %s" % (n, mic or "tron 2 kenh"), flush=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-af", af, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", raw], check=True)
    qw = quiet_window(n)
    x, sr = D.read_wav(raw)
    S, win = D.stft(x); mag2 = np.abs(S) ** 2
    if qw:
        f0, f1 = int(qw[0] * sr / D.HOP), int(qw[1] * sr / D.HOP)
        N = np.maximum(np.median(mag2[f0:f1], axis=0) * ALPHA, 1e-14)
        print("clip%d: mau on %.1f-%.1f s (max %.1f dB)" % (n, qw[0], qw[1], qw[2]), flush=True)
    else:
        e = mag2.sum(1); rms_db = 10 * np.log10(e / (D.NFFT * (win ** 2).sum() / 2) + 1e-20)
        ok = rms_db > -55.0; quiet = ok & (e <= np.percentile(e[ok], 10))
        N = np.maximum(np.median(mag2[quiet], axis=0) / 0.69 * ALPHA, 1e-14)
        print("clip%d: khong co doan nghi >= %.1f s -> thong ke cuc tieu" % (n, MIN_S), flush=True)
    floor = 10 ** (FLOOR_DB / 20); G_prev = np.ones(S.shape[1]); gam_prev = np.ones(S.shape[1]); G = np.empty_like(mag2)
    for i in range(S.shape[0]):
        gam = mag2[i] / N
        xi = D.BETA * (G_prev ** 2) * gam_prev + (1 - D.BETA) * np.maximum(gam - 1, 0)
        g = np.maximum(xi / (1 + xi), floor); G[i] = g; G_prev, gam_prev = g, gam
    k = np.array([0.25, 0.5, 0.25])
    for i in range(G.shape[0]):
        G[i] = np.convolve(G[i], k, mode="same")
    y = np.clip(D.istft(S * G, win, len(x)), -1, 1)
    with wave.open(out, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype(np.int16).tobytes())
    lv = lambda s, a, b: 20 * np.log10(np.sqrt((s[int(a * sr):int(b * sr)] ** 2).mean()) + 1e-9)
    if qw:
        print("   nen: %.1f -> %.1f dB" % (lv(x, qw[0], qw[1]), lv(y, qw[0], qw[1])), flush=True)
    dst = "%s/prep_dn/clip%d.mp4" % (cfg.W, n)
    # GIỮ khoảng trễ của tiếng so với hình: file wav không mang mốc thời gian, ghép thẳng thì tiếng bị kéo về giây 0 trong khi
    # final.py bù hình theo đúng khoảng trễ này (audio_offset) -> tiếng đi sớm hơn khuôn miệng (lô 22/11/2026: 5 clip điện
    # thoại tiếng bắt đầu trễ 0,77 s, giao rồi mới biết lệch).
    tre = tre_tieng(src)
    tam = dst[:-4] + ".tam.mp4"                             # ghi ra file tạm rồi mới đổi tên: ổ đầy giữa chừng để lại file cụt, lần sau dung.py tưởng đã xong (MVI_4131, 30/12/2026)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-itsoffset", "%.6f" % tre, "-i", out, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", tam])
    if r.returncode:
        if os.path.exists(tam):
            os.remove(tam)
        sys.exit("clip%d: ghep tieng da loc on loi (ma %d)" % (n, r.returncode))
    os.replace(tam, dst)
    con = tre_tieng(dst)
    if abs(con - tre) > 0.03:
        os.remove(dst)
        sys.exit("clip%d: ghep xong tieng tre %.3f s, file nguon tre %.3f s -> mat khoang tre, se lech khuon mieng" % (n, con, tre))
    print("   -> %s (hinh tu %s, tieng tre %.3f s nhu nguon)" % (dst, os.path.basename(os.path.dirname(src)), tre), flush=True)


if __name__ == "__main__":
    for a in (sys.argv[1:] or range(1, cfg.NCLIPS + 1)):
        run(int(a))
