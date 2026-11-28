# -*- coding: utf-8 -*-
"""Lam dep nhe, tu nhien cho video nguoi noi: sang da, moi hong hon, rang bot vang.

Mat na lay tu MediaPipe:
- selfie_multiclass: da mat + da nguoi (tach khoi tuong go / ban go cung tong mau da)
- face_landmarker:  478 diem -> vien moi ngoai/trong -> mat na moi va long mieng
Mat na duoc lam mem mep va lam muot theo thoi gian de khong nhap nhay.

Dung:
  python beauty.py <vao.mp4> <ra.mp4>                  # ca video
  python beauty.py <vao.mp4> <ra.png> --preview 25,60  # anh truoc/sau tai cac giay
  them --khop <mau.json> [--manh 0.85]: KHOP MAU theo video mau thay cho muc co dinh — do Lab tung vung
  (nen / da / moi / rang) cua video vao bang do_mau.py, so voi mau.json (do_mau.py tren video mau), roi chinh
  rieng tung vung trong Lab, mep mem + muot theo thoi gian; them lam min da nhe. Kieu Anh Duc: nen nau toi,
  da sang hong, moi hong (references/kenh-thac-si-anh-duc.md muc 3c).
"""
import json, os, subprocess, sys
import numpy as np
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")

# ---- muc do (giu nho de nhin tu nhien) ----
SKIN_LIFT = 0.18      # nang trung tinh cua da: x + k*x*(1-x)  (khong day vung sang len chay)
SKIN_SAT = 0.92       # bot ngả vàng/đỏ một chút
LIP_SAT = 1.14       # moi tuoi hon (1.32 trong nhu to son)
LIP_HUE = -4         # keo ve hong do, tranh ngả cam (OpenCV hue 0..180)
LIP_VAL = 1.02
LIP_AMT = 0.65
TEETH_SAT = 0.45      # bot vang rang
TEETH_VAL = 1.07
TEETH_AMT = 0.85
EMA_LM, EMA_SKIN = 0.55, 0.6   # lam muot theo thoi gian (cang lon cang bam khung moi)

LIPS_OUT = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]
LIPS_IN = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95]
SEG_W, SEG_H = 540, 960
# ---- che do khop mau (--khop) ----
KHOP_TIMES = 12          # so khung do tren video vao (rai deu 8%..92%)
TEETH_TARGET = (None, 2.0, 4.0)   # rang: chi lam trang (a, b ve gan trung tinh), do sang giu nguyen
BG_FEATHER = 6           # do mem mep mat na nen (px o khung 540x960); 18 de lai quang sang quanh dau/vai
BG_GROW = -4             # THU mat na nen lui khoi bong nguoi truoc khi lam mem. Truoc day +5 (noi vao nguoi): nen sang (tuong
                         # hong lo-0510) bi lam toi 45 % thi vet toi lan vao mep ma/tai/co 10-20 px -> "da bam vien den" (nguoi
                         # dung che 30/10/2026; do: mep ma dL -34 trong khi giua mat -6)
SMOOTH_AMT = 0.40        # lam min da: tron 40 % ban loc bilateral trong vung da mat
GIOI_HAN = {"nen": {"Lx": (1.0, 1.0), "da": (0, 0), "db": (0, 0)},   # GIU NEN THAT (30/10/2026): lam toi nen 45 % -> vien den tren mep
            # ma; gioi han 15 % + thu mat na -> quang sang quanh dau/vai. Nen chi doi khi quay; khop mau chi con da/moi/rang.
            "da": {"dL": (-5, 5), "da": (-6, 6), "db": (-6, 6)},
            "moi": {"dL": (-5, 3), "da": (-4, 8), "db": (-4, 6)},
            "rang": {"dL": (0, 0), "da": (-6, 1), "db": (-10, 0)}}


def models(video):
    mode = vision.RunningMode.VIDEO if video else vision.RunningMode.IMAGE
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=MODELS + "/selfie_multiclass_256x256.tflite"),
        running_mode=mode, output_confidence_masks=True, output_category_mask=False))
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODELS + "/face_landmarker.task"),
        running_mode=mode, num_faces=1,
        min_face_detection_confidence=0.4, min_tracking_confidence=0.4))
    return seg, lm


def khop_delta(src_stats, ref, manh):
    """Lech Lab can bu tung vung: (dich - nguon) * manh, kep trong GIOI_HAN de giu tu nhien."""
    d = {}
    for k in ("nen", "da", "moi", "rang"):
        s = src_stats.get(k)
        if not s:
            continue
        r = dict(ref.get(k, {}))
        if k == "rang":
            r = {"L": s["L"], "a": TEETH_TARGET[1], "b": TEETH_TARGET[2]}
        if not r:
            continue
        g = GIOI_HAN[k]
        cl = lambda v, key: float(np.clip(v, *g[key]))
        if k == "nen":
            lx = 1 + (r["L"] / max(1.0, s["L"]) - 1) * manh
            d[k] = {"Lx": cl(lx, "Lx"), "da": cl((r["a"] - s["a"]) * manh, "da"), "db": cl((r["b"] - s["b"]) * manh, "db")}
        else:
            d[k] = {"dL": cl((r["L"] - s["L"]) * manh, "dL"), "da": cl((r["a"] - s["a"]) * manh, "da"),
                    "db": cl((r["b"] - s["b"]) * manh, "db")}
    return d


class Beauty:
    def __init__(self, video=True, khop=None):
        self.video = video
        self.seg, self.lm = models(video)
        self.prev_pts = None
        self.prev_skin = None
        self.prev_bg = None
        self.khop = khop          # dict lech Lab tung vung (khop_delta) hoac None = muc co dinh cu

    def masks(self, rgb, ts_ms):
        H, W = rgb.shape[:2]
        small = cv2.resize(rgb, (SEG_W, SEG_H) if H >= W else (SEG_H, SEG_W), interpolation=cv2.INTER_AREA)  # khung ngang: 960x540
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=small)
        if self.video:
            sr = self.seg.segment_for_video(img, ts_ms)
            lr = self.lm.detect_for_video(img, ts_ms)
        else:
            sr = self.seg.segment(img)
            lr = self.lm.detect(img)
        cm = [m.numpy_view() for m in sr.confidence_masks]
        k = np.ones((2 * abs(BG_GROW) + 1, 2 * abs(BG_GROW) + 1), np.uint8)
        bg = (cv2.dilate if BG_GROW > 0 else cv2.erode)(cm[0].astype(np.float32), k)
        bg = cv2.GaussianBlur(bg, (0, 0), BG_FEATHER)
        if self.prev_bg is not None:
            bg = EMA_SKIN * bg + (1 - EMA_SKIN) * self.prev_bg
        self.prev_bg = bg
        self.bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_LINEAR)
        self.face = cv2.resize(cm[3].astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        skin = np.clip(cm[2] + cm[3], 0, 1).astype(np.float32)     # da nguoi + da mat
        if self.prev_skin is not None:
            skin = EMA_SKIN * skin + (1 - EMA_SKIN) * self.prev_skin
        self.prev_skin = skin
        skin = cv2.resize(skin, (W, H), interpolation=cv2.INTER_LINEAR)

        lips = np.zeros((H, W), np.float32)
        inner = np.zeros((H, W), np.float32)
        box = None
        if lr.face_landmarks:
            p = np.array([[q.x * W, q.y * H] for q in lr.face_landmarks[0]], np.float32)
            if self.prev_pts is not None and np.abs(p - self.prev_pts).mean() < 25:
                p = EMA_LM * p + (1 - EMA_LM) * self.prev_pts
            self.prev_pts = p
            outp, inp = p[LIPS_OUT], p[LIPS_IN]
            mw = float(np.linalg.norm(p[61] - p[291]))           # be rong mieng
            cv2.fillPoly(lips, [np.round(outp).astype(np.int32)], 1.0)
            cv2.fillPoly(inner, [np.round(inp).astype(np.int32)], 1.0)
            lips = np.clip(lips - inner, 0, 1)
            sig = max(1.0, mw * 0.035)
            lips = cv2.GaussianBlur(lips, (0, 0), sig)
            inner = cv2.GaussianBlur(inner, (0, 0), max(1.0, mw * 0.02))
            x0, y0 = outp.min(0) - mw * 0.25
            x1, y1 = outp.max(0) + mw * 0.25
            box = (max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1)))
        else:
            self.prev_pts = None
        # da khong tinh vung moi + long mieng
        skin = np.clip(skin - np.clip(lips * 1.5 + inner, 0, 1), 0, 1)
        return skin, lips, inner, box

    def apply_khop(self, rgb, ts_ms):
        skin, lips, inner, box = self.masks(rgb, ts_ms)
        d = self.khop
        out = rgb.copy()
        # lam min da: bilateral trong khung mat, tron theo mat na da mat
        ys, xs = np.where(self.face > 0.3)
        if len(ys):
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            f = out[y0:y1, x0:x1]
            sm = cv2.bilateralFilter(f, 0, 22, 5)
            m = (self.face[y0:y1, x0:x1] * (1 - np.clip(lips[y0:y1, x0:x1] * 2 + inner[y0:y1, x0:x1], 0, 1))
                 * SMOOTH_AMT)[..., None]
            out[y0:y1, x0:x1] = np.clip(f + (sm.astype(np.float32) - f) * m + 0.5, 0, 255).astype(np.uint8)
        lab = cv2.cvtColor(out.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
        L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
        if "nen" in d:
            m = self.bg
            L *= 1 + (d["nen"]["Lx"] - 1) * m
            A += d["nen"]["da"] * m
            B += d["nen"]["db"] * m
        if "da" in d:
            L += d["da"]["dL"] * skin; A += d["da"]["da"] * skin; B += d["da"]["db"] * skin
        if "moi" in d:
            L += d["moi"]["dL"] * lips; A += d["moi"]["da"] * lips; B += d["moi"]["db"] * lips
        if "rang" in d and box is not None:
            v = rgb[..., :].max(-1) / 255.0
            tm = inner * np.clip((v - 0.45) / 0.20, 0, 1)
            A += d["rang"]["da"] * tm; B += d["rang"]["db"] * tm
        res = cv2.cvtColor(np.stack([np.clip(L, 0, 100), A, B], -1), cv2.COLOR_LAB2RGB)
        return np.clip(res * 255.0 + 0.5, 0, 255).astype(np.uint8)

    def apply(self, rgb, ts_ms=0):
        if self.khop is not None:
            return self.apply_khop(rgb, ts_ms)
        skin, lips, inner, box = self.masks(rgb, ts_ms)
        x = rgb.astype(np.float32) / 255.0
        # ---- da: nang trung tinh + bot bao hoa nhe ----
        ys = np.where(skin.max(1) > 0.02)[0]
        if len(ys):
            a, b = ys[0], ys[-1] + 1
            xs, m = x[a:b], skin[a:b, :, None]
            lifted = xs + SKIN_LIFT * xs * (1 - xs)
            l = lifted @ np.array([0.299, 0.587, 0.114], np.float32)
            lifted = l[..., None] + (lifted - l[..., None]) * SKIN_SAT
            x[a:b] = xs + (np.clip(lifted, 0, 1) - xs) * m
        out = np.clip(x * 255.0 + 0.5, 0, 255).astype(np.uint8)
        if box is None:
            return out
        # ---- moi + rang: chi xu ly trong khung quanh mieng ----
        x0, y0, x1, y1 = box
        roi = out[y0:y1, x0:x1]
        hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV).astype(np.float32)
        lm_ = lips[y0:y1, x0:x1] * LIP_AMT
        lip = hsv.copy()
        lip[..., 0] = (lip[..., 0] + LIP_HUE) % 180
        lip[..., 1] = np.clip(lip[..., 1] * LIP_SAT, 0, 255)
        lip[..., 2] = np.clip(lip[..., 2] * LIP_VAL, 0, 255)
        # rang = diem SANG trong long mieng (bo luoi, khoang mieng toi)
        v = hsv[..., 2] / 255.0
        bright = np.clip((v - 0.45) / 0.20, 0, 1)
        tm = inner[y0:y1, x0:x1] * bright * TEETH_AMT
        th = hsv.copy()
        th[..., 1] = th[..., 1] * TEETH_SAT
        th[..., 2] = np.clip(th[..., 2] * TEETH_VAL, 0, 242)
        # ban moi / ban rang o muc day du, roi tron vao anh goc theo mat na (mot lan, trong RGB)
        to_rgb = lambda h: cv2.cvtColor(np.clip(h, 0, 255).astype(np.uint8),
                                        cv2.COLOR_HSV2RGB).astype(np.float32)
        r = roi.astype(np.float32)
        r = r + (to_rgb(lip) - r) * lm_[..., None]
        r = r + (to_rgb(th) - r) * tm[..., None]
        out[y0:y1, x0:x1] = np.clip(r + 0.5, 0, 255).astype(np.uint8)
        return out


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_frames", "-of", "json", path],
                       capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(n) / float(d), int(s.get("nb_frames", 0))


def grab(path, t, W, H):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()


def load_khop(src, ref_path, manh):
    import do_mau
    _, _, _, nb = probe(src)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout)
    times = [dur * (0.08 + 0.84 * i / (KHOP_TIMES - 1)) for i in range(KHOP_TIMES)]
    st = do_mau.measure(src, times)
    d = khop_delta(st, json.load(open(ref_path, encoding="utf-8")), manh)
    print("khop mau: nguon %s" % json.dumps({k: st[k] for k in ("nen", "da", "moi", "rang") if k in st}, ensure_ascii=False))
    print("          chinh %s" % json.dumps(d, ensure_ascii=False), flush=True)
    return d


def preview(src, dst, times, khop=None):
    W, H, _, _ = probe(src)
    bt = Beauty(video=False, khop=khop)
    rows = []
    for t in times:
        f = grab(src, t, W, H)
        g = bt.apply(f)
        # cat vung mat 1:1 de soi ky
        c = lambda im: im[300:1020, 180:900]
        rows.append(np.hstack([c(f), c(g)]))
    cv2.imwrite(dst, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
    print("xong", dst)


def run(src, dst, khop=None):
    W, H, fps, nb = probe(src)
    bt = Beauty(video=True, khop=khop)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", "%dx%d" % (W, H), "-r", "%g" % fps, "-i", "-", "-i", src,
                            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "14", "-pix_fmt", "yuv420p", "-r", "%g" % fps,
                            "-c:a", "copy", dst], stdin=subprocess.PIPE)
    sz, i = W * H * 3, 0
    while True:
        buf = dec.stdout.read(sz)
        if len(buf) < sz:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        enc.stdin.write(bt.apply(f, int(i * 1000 / fps)).tobytes())
        i += 1
        if i % 300 == 0:
            print("  %d/%d khung" % (i, nb), flush=True)
    enc.stdin.close()
    enc.wait(); dec.wait()
    if enc.returncode:
        sys.exit("ffmpeg loi %d" % enc.returncode)
    print("xong %s (%d khung)" % (dst, i), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    khop = None
    if "--khop" in a:
        manh = float(a[a.index("--manh") + 1]) if "--manh" in a else 0.85
        khop = load_khop(a[0], a[a.index("--khop") + 1], manh)
    if "--preview" in a:
        k = a.index("--preview")
        preview(a[0], a[1], [float(x) for x in a[k + 1].split(",")], khop)
    else:
        run(a[0], a[1], khop)
