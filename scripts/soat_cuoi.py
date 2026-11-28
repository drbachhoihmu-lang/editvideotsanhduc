# -*- coding: utf-8 -*-
"""Tim doan CUOI / pha / am la ma buoc soat loi thoai khong bat duoc (Whisper khong ghi tieng cuoi; no gop tieng cuoi
vao tu ben canh -> tu "dai" bat thuong). Lo MVI_3485 (03/10/2026): anh Duc bat cuoi 2 s ngay sau cau noi vap, Whisper
ghi 'nguoi' dai 2,12 s, ban giao hang con nguyen tieng cuoi -> nguoi dung phat hien.

Hai phep do, chay TRUOC final.py (sau build.py) hoac tren ban cuoi:
1. Tu dai > LONG_WORD trong doan giu (v1.json + v1.meta.json) -> in kem giay goc de nghe lai.
2. Mat tren ban cuoi (final_ok/clipN.mp4 hoac final/): MediaPipe blendshapes 10 khung/giay, bo khe b-roll (slots.json),
   diem = 0,6 x cuoi + 0,4 x nheo mat; doan > p92 keo dai >= 0,3 s -> liet ke (giay ban dung + giay goc).
   Cuoi mim luc mo bai / CTA la binh thuong; cuoi to + nheo mat 1 s giua bai la nghi pham.
Dung: python soat_cuoi.py [N ...]
"""
import json, os, subprocess, sys
import numpy as np
import cfg

LONG_WORD = 0.8
MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def unmap_factory(keeps, sp):
    def unmap(t_out):
        acc = t_out * sp
        for a, b in keeps:
            if acc <= b - a:
                return a + acc
            acc -= b - a
        return keeps[-1][1]
    return unmap


def run(n):
    d = json.load(open("%s/v%d.json" % (cfg.W, n), encoding="utf-8"))
    keeps = json.load(open("%s/v%d.meta.json" % (cfg.W, n), encoding="utf-8"))["keeps"]
    W = [w for s in d["segments"] for w in s["words"] if any(a - 0.02 <= w["s"] <= b + 0.02 for a, b in keeps)]
    longw = [w for w in W if w["e"] - w["s"] > LONG_WORD]
    print("clip%d: %d tu dai > %.1f s trong doan giu%s" % (n, len(longw), LONG_WORD, ":" if longw else ""))
    for w in longw:
        print("   '%s' %.2f-%.2f (%.2f s) -> nghe lai: ffplay -ss %.1f -t %.1f <nguon>" % (w["w"].strip(), w["s"], w["e"], w["e"] - w["s"], w["s"] - 0.5, w["e"] - w["s"] + 1))
    fin = "%s/final_ok/clip%d.mp4" % (cfg.W, n)
    if not os.path.exists(fin):
        fin = "%s/final/clip%d.mp4" % (cfg.W, n)
    if not os.path.exists(fin):
        print("   (chua co ban cuoi -> bo qua quet mat)")
        return
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODELS + "/face_landmarker.task"), output_face_blendshapes=True))
    FW, FH, FPS = 270, 480, 10
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", fin, "-vf", "fps=%d,scale=%d:%d" % (FPS, FW, FH),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, FH, FW, 3)
    sp = "%s/slots.json" % cfg.W
    slots = json.load(open(sp)).get(str(n), []) if os.path.exists(sp) else []
    rows = []
    for i, f in enumerate(fr):
        t = i / FPS
        if any(a - 0.05 <= t <= b + 0.05 for a, b in slots):
            continue
        r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(f)))
        if not r.face_blendshapes:
            continue
        bs = {c.category_name: c.score for c in r.face_blendshapes[0]}
        rows.append((t, (bs["mouthSmileLeft"] + bs["mouthSmileRight"]) / 2, max(bs["eyeSquintLeft"], bs["eyeSquintRight"])))
    a = np.array(rows)
    score = a[:, 1] * 0.6 + a[:, 2] * 0.4
    hi = score > np.percentile(score, 92)
    unmap = unmap_factory(keeps, cfg.SPEED)
    segs, s0 = [], None
    for k in range(len(a)):
        if hi[k] and s0 is None:
            s0 = k
        if (not hi[k] or k == len(a) - 1) and s0 is not None:
            if a[k - 1, 0] - a[s0, 0] >= 0.3:
                segs.append((a[s0, 0], a[k - 1, 0], float(score[s0:k].mean())))
            s0 = None
    segs.sort(key=lambda x: -x[2])
    print("   doan cuoi/nheo mat ro nhat tren ban cuoi (giay ban dung -> giay goc):")
    for t0, t1, sc in segs[:6]:
        print("     %6.1f-%6.1f s (%.1f s, diem %.2f) -> goc %.1f-%.1f" % (t0, t1, t1 - t0, sc, unmap(t0), unmap(t1)))


if __name__ == "__main__":
    for x in (sys.argv[1:] or range(1, cfg.NCLIPS + 1)):
        run(int(x))
