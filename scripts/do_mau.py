# -*- coding: utf-8 -*-
"""Do mau tung vung (nen, da mat, moi, rang) tren nhieu khung de chinh mau theo video mau.
Vung lay tu MediaPipe (selfie_multiclass + face_landmarker, giong beauty.py). Ket qua: trung vi CIE Lab
(L 0-100, a + = do, b + = vang), chroma, do sang theo ban kinh (vignette), do min da (nang luong chi tiet nho).

Dung: python do_mau.py <video> <giay1,giay2,...> [--json ra.json]
"""
import json, os, subprocess, sys
import numpy as np
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beauty import LIPS_IN, LIPS_OUT, MODELS


def _wh(path):
    r = (subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split() or [""])[0].split(",")
    return (1920, 1080) if int(r[0]) > int(r[1]) else (1080, 1920)   # nguon ngang (lo 18-11) giu khung ngang


def frame(path, t):
    fw, fh = _wh(path)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1",
                          "-vf", "scale=%d:%d" % (fw, fh), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(fh, fw, 3).copy()


def lab(rgb, m):
    px = rgb[m > 0.5]
    if len(px) < 30:
        return None
    L = cv2.cvtColor(px.reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    L[:, 0] *= 100 / 255.0
    L[:, 1:] -= 128
    return L


def measure(path, times):
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=MODELS + "/selfie_multiclass_256x256.tflite"),
        output_confidence_masks=True))
    lmk = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODELS + "/face_landmarker.task")))
    acc = {k: [] for k in ("nen", "da", "moi", "rang")}
    vig, smooth = [], []
    for t in times:
        rgb = frame(path, t)
        fh, fw = rgb.shape[:2]
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.resize(rgb, (fw // 2, fh // 2)))
        cm = [cv2.resize(m.numpy_view(), (fw, fh)) for m in seg.segment(img).confidence_masks]
        r = lmk.detect(img)
        if not r.face_landmarks:
            continue
        p = np.array([[q.x * fw, q.y * fh] for q in r.face_landmarks[0]], np.float32)
        lips = np.zeros((fh, fw), np.float32); inner = np.zeros_like(lips)
        cv2.fillPoly(lips, [np.round(p[LIPS_OUT]).astype(np.int32)], 1.0)
        cv2.fillPoly(inner, [np.round(p[LIPS_IN]).astype(np.int32)], 1.0)
        lips = cv2.erode(np.clip(lips - inner, 0, 1), np.ones((5, 5)))
        v = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)[..., 2] / 255.0
        teeth = cv2.erode(inner, np.ones((5, 5))) * (v > 0.55)
        face = cm[3] * (1 - cv2.dilate(lips + inner, np.ones((25, 25))))
        bg = cm[0].copy(); bg[:200] = 0; bg[-200:] = 0
        for k, m in (("nen", bg), ("da", face), ("moi", lips), ("rang", teeth)):
            L = lab(rgb, m)
            if L is not None:
                acc[k].append(np.median(L, 0))
        # vignette: do sang nen o goc tren so voi giua (cung chieu cao)
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
        band = slice(250, 650)
        edge = np.median(np.concatenate([g[band, :120][cm[0][band, :120] > .5], g[band, -120:][cm[0][band, -120:] > .5]]))
        mid = np.median(g[band, 300:780][cm[0][band, 300:780] > .5]) if (cm[0][band, 300:780] > .5).sum() > 50 else np.nan
        vig.append(edge / mid if mid == mid else np.nan)
        # do min da: nang luong Laplacian tren vung da mat (cang nho cang min)
        fm = face > 0.8
        smooth.append(float(np.abs(cv2.Laplacian(g, cv2.CV_32F))[fm].mean()) if fm.sum() > 500 else np.nan)
    out = {}
    for k, v in acc.items():
        if v:
            a = np.median(np.array(v), 0)
            out[k] = {"L": round(float(a[0]), 1), "a": round(float(a[1]), 1), "b": round(float(a[2]), 1),
                      "chroma": round(float(np.hypot(a[1], a[2])), 1), "n": len(v)}
    out["vignette_goc/giua"] = round(float(np.nanmedian(vig)), 3)
    out["chi_tiet_da"] = round(float(np.nanmedian(smooth)), 2)
    return out


if __name__ == "__main__":
    res = measure(sys.argv[1], [float(x) for x in sys.argv[2].split(",")])
    print(json.dumps(res, ensure_ascii=False))
    if "--json" in sys.argv:
        json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), ensure_ascii=False, indent=1)
