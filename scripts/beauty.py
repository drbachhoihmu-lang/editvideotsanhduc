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

# ---- THÔNG SỐ NGƯỜI DÙNG CHỈNH (tab "Chỉnh màu" của ứng dụng; lưu ở cai-dat.json mục "lam_dep") ----
# khop: mức khớp màu da/môi/răng theo video mẫu của kênh (0–100; 85 = như trước giờ) · min_da: làm mịn da (0–100; 40 = như trước giờ)
# trang: làm trắng da thêm (0–100) · son: tô son thêm (0–100), son_mau: hong / do / cam
# cả khung: suc_song (độ rực màu), sang (độ sáng), tuong_phan, nhiet (âm = lạnh, dương = ấm) — đều -100…100, 0 = không đổi
THAM_MAC_DINH = {"bat": True, "khop": 85, "min_da": 45, "trang": 45, "son": 10, "son_mau": "hong", "suc_song": 25, "sang": 0, "tuong_phan": 8, "nhiet": 0}   # mức người dùng chọn 29/11/2026 (mức D, son 10)
SON = {"hong": (9.0, -3.0), "do": (11.0, 3.0), "cam": (8.0, 8.0)}     # (a, b) cộng vào môi khi son = 100


def tham_so():
    """Thông số đang dùng: biến môi trường DSV_LAM_DEP (JSON — nút "Xem thử" của ứng dụng) > cai-dat.json "lam_dep" > mặc định."""
    t = dict(THAM_MAC_DINH)
    try:
        if os.environ.get("DSV_LAM_DEP"):
            t.update(json.loads(os.environ["DSV_LAM_DEP"]))
        else:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import may
            t.update(may.cai_dat().get("lam_dep") or {})
    except Exception:                                        # noqa: BLE001 — file cài đặt hỏng: dùng mặc định
        pass
    so = lambda k, a, b: float(np.clip(float(t.get(k) or 0), a, b))
    return {"bat": bool(t.get("bat", True)), "khop": so("khop", 0, 100), "min_da": so("min_da", 0, 100), "trang": so("trang", 0, 100),
            "son": so("son", 0, 100), "son_mau": t.get("son_mau") if t.get("son_mau") in SON else "hong",
            "suc_song": so("suc_song", -100, 100), "sang": so("sang", -100, 100), "tuong_phan": so("tuong_phan", -100, 100),
            "nhiet": so("nhiet", -100, 100)}


THAM = tham_so()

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


_GPU = {}


def loc_min(f):
    """Lọc bilateral làm mịn da. Có card đồ hoạ (OpenCL) thì chạy trên card — đo 29/11/2026 trên GTX 1660 SUPER: 3 ms so với 27–60 ms
    trên CPU, kết quả lệch tối đa 1/255. Card lỗi / không có thì tự quay về CPU. cai-dat.json "loc_gpu": false để ép dùng CPU."""
    if "ok" not in _GPU:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import may
            bat = may.cai_dat().get("loc_gpu", True)
        except Exception:                                    # noqa: BLE001
            bat = True
        _GPU["ok"] = bool(bat and cv2.ocl.haveOpenCL())
        if _GPU["ok"]:
            cv2.ocl.setUseOpenCL(True)
    if _GPU["ok"]:
        try:
            return cv2.bilateralFilter(cv2.UMat(np.ascontiguousarray(f)), 0, 22, 5).get()
        except cv2.error:
            _GPU["ok"] = False
    return cv2.bilateralFilter(f, 0, 22, 5)


def co_toan_khung():
    return any(THAM[k] for k in ("nhiet", "suc_song", "tuong_phan", "sang"))


def toan_khung(L, A, B):
    """Chỉnh màu CẢ KHUNG trong Lab theo thông số người dùng: nhiệt độ màu → độ rực → tương phản → độ sáng. Hàm thuần màu-vào → màu-ra
    (không phụ thuộc vị trí điểm ảnh) nên gói được thành bảng màu 3D."""
    T = THAM
    if T["nhiet"]:                                          # dương = ấm (vàng), âm = lạnh (xanh)
        B = B + 0.14 * T["nhiet"]; A = A + 0.03 * T["nhiet"]
    if T["suc_song"]:                                       # tăng mạnh ở chỗ màu còn nhạt, nhẹ ở chỗ đã rực (không làm da cháy đỏ)
        c = np.sqrt(A * A + B * B)
        he = 1.0 + (T["suc_song"] / 100.0) * 0.6 * (np.clip(1.0 - c / 70.0, 0.15, 1.0) if T["suc_song"] > 0 else 1.0)
        A = A * he; B = B * he
    if T["tuong_phan"]:
        L = 50.0 + (L - 50.0) * (1.0 + 0.5 * T["tuong_phan"] / 100.0)
    if T["sang"]:
        L = L + 0.2 * T["sang"]
    return L, A, B


def ghi_bang_mau(duong, n=33):
    """Ghi bảng màu 3D (.cube) tương đương toan_khung() để ffmpeg (lut3d) áp lúc nén — nhanh hơn nhiều so với tính từng khung trong Python."""
    g = np.linspace(0.0, 1.0, n, dtype=np.float32)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")           # file .cube: R chạy nhanh nhất, rồi G, rồi B
    rgb = np.stack([r, gg, b], -1).reshape(1, -1, 3)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    L, A, B = toan_khung(lab[..., 0], lab[..., 1], lab[..., 2])
    ra = np.clip(cv2.cvtColor(np.stack([np.clip(L, 0, 100), A, B], -1).astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1).reshape(-1, 3)
    with open(duong, "w", encoding="ascii") as f:
        f.write("LUT_3D_SIZE %d\n" % n)
        f.write("\n".join("%.6f %.6f %.6f" % tuple(x) for x in ra) + "\n")


_MA = {}


def ma_hoa():
    """Tham số nén video trung gian: card đồ hoạ (may.NEN_GPU, chất lượng cố định cao) nếu dùng được — CPU để dành cho việc dò mặt;
    không có card / lỗi thì libx264 như cũ. cai-dat.json "nen_gpu": false để ép dùng CPU."""
    if "x" not in _MA:
        _MA["x"] = ["-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p"]
        if os.environ.get("DSV_LAMDEP_CON"):                 # đoạn con chạy song song: nén bằng CPU, ít luồng (card chỉ cho vài phiên nén cùng lúc)
            _MA["x"] = ["-threads", "2"] + _MA["x"]
            if sys.platform != "darwin":                     # chip Apple nén được nhiều phiên cùng lúc nên đoạn con vẫn dùng
                return _MA["x"]
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import may
            bat, nv = may.cai_dat().get("nen_gpu", True), may.NEN_GPU
        except Exception:                                    # noqa: BLE001
            bat, nv = False, []
        if bat and not subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=640x360:d=0.2:r=30"] + nv + ["-f", "null", "-"],
                                      capture_output=True).returncode:
            _MA["x"] = nv
    return _MA["x"]


class Beauty:
    def __init__(self, video=True, khop=None, toan_khung=None):
        self.video = video
        self.toan_khung = (not video) if toan_khung is None else toan_khung   # video: phần cả khung do ffmpeg áp bằng bảng màu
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
        if box is not None:                                 # mặt nạ môi / miệng chỉ khác 0 trong khung miệng → chỉ trừ ở đó
            bx0, by0, bx1, by1 = box
            v = skin[by0:by1, bx0:bx1]
            v -= np.clip(lips[by0:by1, bx0:bx1] * 1.5 + inner[by0:by1, bx0:bx1], 0, 1)
            np.clip(v, 0, 1, out=v)
        return skin, lips, inner, box

    @staticmethod
    def _bao(mat_na, nguong, le=8, buoc=4):
        """Khung bao (y0, y1, x0, x1) của vùng mặt nạ > ngưỡng, dò trên lưới thưa (mỗi 4 điểm) cho nhanh rồi nới thêm lề."""
        t = mat_na[::buoc, ::buoc] > nguong
        ys, xs = np.flatnonzero(t.any(1)), np.flatnonzero(t.any(0))
        if not len(ys):
            return None
        H, W = mat_na.shape
        return (max(0, int(ys[0]) * buoc - le), min(H, (int(ys[-1]) + 1) * buoc + le),
                max(0, int(xs[0]) * buoc - le), min(W, (int(xs[-1]) + 1) * buoc + le))

    def apply_khop(self, rgb, ts_ms):
        skin, lips, inner, box = self.masks(rgb, ts_ms)
        d, T = self.khop, THAM
        out = rgb.copy()
        # ---- làm mịn da: lọc bilateral trong khung mặt, trộn theo mặt nạ da mặt ----
        bm = self._bao(self.face, 0.3, le=4) if T["min_da"] else None
        if bm:
            y0, y1, x0, x1 = bm
            f = out[y0:y1, x0:x1]
            sm = loc_min(f)
            mk = self.face[y0:y1, x0:x1] * (1 - np.clip(lips[y0:y1, x0:x1] * 2 + inner[y0:y1, x0:x1], 0, 1))
            mk *= T["min_da"] / 100.0
            ff = f.astype(np.float32)
            dl = sm.astype(np.float32); dl -= ff; dl *= mk[..., None]; ff += dl
            out[y0:y1, x0:x1] = cv2.convertScaleAbs(ff)
        # ---- đổi màu da / môi / răng trong Lab: chỉ trong KHUNG BAO vùng da + miệng (ngoài đó mặt nạ = 0 nên y như tính cả khung) ----
        nen = d.get("nen") or {}
        doi_nen = abs(nen.get("Lx", 1.0) - 1) > 1e-6 or abs(nen.get("da", 0)) > 1e-6 or abs(nen.get("db", 0)) > 1e-6
        if doi_nen or self.toan_khung:
            y0, y1, x0, x1 = 0, rgb.shape[0], 0, rgb.shape[1]
        else:
            bs = self._bao(skin, 0.004)
            if bs is None and box is None:
                return out
            y0, y1, x0, x1 = bs if bs else (box[1], box[3], box[0], box[2])
            if box is not None:                             # gộp khung miệng
                y0, y1, x0, x1 = min(y0, box[1]), max(y1, box[3]), min(x0, box[0]), max(x1, box[2])
        sub = out[y0:y1, x0:x1].astype(np.float32); sub *= 1.0 / 255.0
        L, A, B = cv2.split(cv2.cvtColor(sub, cv2.COLOR_RGB2LAB))
        if doi_nen:
            mb = self.bg[y0:y1, x0:x1]
            L *= 1 + (nen["Lx"] - 1) * mb
            A += nen["da"] * mb
            B += nen["db"] * mb
        kt, ks = T["trang"] / 100.0, T["son"] / 100.0
        sa, sb = SON[T["son_mau"]]
        da, moi = d.get("da") or {"dL": 0, "da": 0, "db": 0}, d.get("moi") or {"dL": 0, "da": 0, "db": 0}
        sk = np.ascontiguousarray(skin[y0:y1, x0:x1])
        for kenh, he in ((L, da["dL"] + 12.0 * kt), (A, da["da"] - 2.0 * kt), (B, da["db"] - 4.0 * kt)):   # da: khớp màu + trắng da
            if he:
                cv2.scaleAdd(sk, float(he), kenh, kenh)
        if box is not None:                                 # môi + răng: chỉ trong khung miệng (mặt nạ môi / miệng bằng 0 ở ngoài)
            bx0, by0, bx1, by1 = box
            v0, v1, u0, u1 = by0 - y0, by1 - y0, bx0 - x0, bx1 - x0
            lp, inn = lips[by0:by1, bx0:bx1], inner[by0:by1, bx0:bx1]
            L[v0:v1, u0:u1] += (moi["dL"] - 2.0 * ks) * lp
            A[v0:v1, u0:u1] += (moi["da"] + sa * ks) * lp
            B[v0:v1, u0:u1] += (moi["db"] + sb * ks) * lp
            if "rang" in d:
                v = rgb[by0:by1, bx0:bx1].max(-1) / 255.0
                tm = inn * np.clip((v - 0.45) / 0.20, 0, 1)
                A[v0:v1, u0:u1] += d["rang"]["da"] * tm; B[v0:v1, u0:u1] += d["rang"]["db"] * tm
        if self.toan_khung:                                 # ảnh xem thử: chỉnh cả khung ngay tại đây (video thì ffmpeg áp bằng bảng màu)
            L, A, B = toan_khung(L, A, B)
        np.clip(L, 0, 100, out=L)
        res = cv2.cvtColor(cv2.merge([L, A, B]), cv2.COLOR_LAB2RGB)
        out[y0:y1, x0:x1] = cv2.convertScaleAbs(np.clip(res, 0, 1, out=res), alpha=255.0)
        return out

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


NONG = 20                # số khung chạy "làm nóng" trước mỗi đoạn (mặt nạ được làm mượt theo thời gian nên cần vài khung để ổn định)


def run(src, dst, khop=None, doan=None):
    """Làm đẹp cả video, hoặc chỉ một ĐOẠN khung [a, b) (doan=(a, b)) — đoạn thì không kèm tiếng, để run_song_song nối lại."""
    W, H, fps, nb = probe(src)
    bt = Beauty(video=True, khop=khop)
    a, b = doan if doan else (0, None)
    a0 = max(0, a - NONG)
    loc = ["-vf", "trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS" % (a0, b)] if doan else []
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src] + loc + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    vao = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "%g" % fps, "-i", "-"]
    ma = ma_hoa() + ["-r", "%g" % fps]
    src, dst = os.path.abspath(src), os.path.abspath(dst)
    thu_muc = os.path.dirname(dst)
    if khop is not None and co_toan_khung():                 # chỉnh màu cả khung: ffmpeg áp bảng màu lúc nén (đặt cạnh file ra, gọi bằng tên trần
        bang = "lamdep_lut_%d.cube" % os.getpid()            # để khỏi phải thoát ký tự đường dẫn Windows trong bộ lọc)
        ghi_bang_mau(os.path.join(thu_muc, bang))
        ma = ["-vf", "lut3d=%s:interp=tetrahedral" % bang] + ma
    else:
        bang = None
    enc = subprocess.Popen(vao + (["-map", "0:v"] + ma + [dst] if doan else ["-i", src, "-map", "0:v", "-map", "1:a"] + ma + ["-c:a", "copy", dst]),
                           stdin=subprocess.PIPE, cwd=thu_muc)
    sz, i, ghi = W * H * 3, 0, 0
    while True:
        buf = dec.stdout.read(sz)
        if len(buf) < sz:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        g = bt.apply(f, int((a0 + i) * 1000 / fps))
        if a0 + i >= a:                                      # khung làm nóng chỉ để ổn định mặt nạ, không ghi ra
            enc.stdin.write(g.tobytes()); ghi += 1
        i += 1
        if not doan and i % 300 == 0:
            print("  %d/%d khung" % (i, nb), flush=True)
    enc.stdin.close()
    enc.wait(); dec.wait()
    if bang and os.path.exists(os.path.join(thu_muc, bang)):
        os.remove(os.path.join(thu_muc, bang))
    if enc.returncode:
        sys.exit("ffmpeg loi %d" % enc.returncode)
    print("xong %s (%d khung, nen bang %s)" % (dst, ghi, "card do hoa" if "libx264" not in ma else "CPU"), flush=True)


def so_luong():
    """Số đoạn chạy song song: cai-dat.json "lam_dep_luong" (0 / thiếu = tự chọn; 1 = chạy một luồng như cũ).
    Đo 29/11/2026 trên i5-12400F (6 nhân / 12 luồng), đoạn 1.200 khung: 1 đoạn 258 giây; 3, 4, 5, 6 đoạn đều ~160 giây (CPU mới bận
    55–66 %, không giảm xung — có một giới hạn chung chưa rõ, nghi do cấp phát bộ nhớ lớn mỗi khung) → mặc định 3 đoạn là đủ."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import may
        n = int(may.cai_dat().get("lam_dep_luong") or 0)
    except Exception:                                        # noqa: BLE001
        n = 0
    return n if n > 0 else max(1, min(3, (os.cpu_count() or 4) // 2 - 1))


def run_song_song(src, dst, khop, so):
    """Chia video thành `so` đoạn bằng nhau, mỗi đoạn một tiến trình beauty.py riêng (mỗi tiến trình chỉ dùng ~1,5 luồng CPU nên chạy
    một mình thì máy 12 luồng bỏ không 3/4), rồi nối các đoạn + ghép lại tiếng gốc. Kết quả giống chạy một luồng, trừ vài khung đầu mỗi
    đoạn có mặt nạ làm mượt từ 20 khung làm nóng thay vì từ đầu video."""
    import tempfile, time
    W, H, fps, nb = probe(src)
    if so <= 1 or nb < 900:
        return run(src, dst, khop)
    t0 = time.time()
    tam = tempfile.mkdtemp(prefix="lamdep_", dir=os.path.dirname(os.path.abspath(dst)))
    try:
        json.dump(khop, open(tam + "/khop.json", "w"))
        moc = [round(nb * i / so) for i in range(so + 1)]
        env = dict(os.environ, DSV_LAM_DEP=json.dumps(THAM), DSV_LAMDEP_CON=str(so), PYTHONUTF8="1")   # UTF-8 sẵn: tiến trình con khỏi tự khởi động lại khi nạp may.py
        ps = []
        for i in range(so):
            phan = "%s/p%02d.mp4" % (tam, i)
            env["DSV_LAMDEP_I"] = str(i)
            ps.append((phan, subprocess.Popen([sys.executable, os.path.abspath(__file__), src, phan, "--khop-san", tam + "/khop.json",
                                               "--doan", str(moc[i]), str(moc[i + 1])], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)))
        print("  chia %d khung thanh %d doan chay song song" % (nb, so), flush=True)
        for phan, q in ps:
            ra = q.communicate()[0].decode("utf-8", "replace")
            if q.returncode or not os.path.exists(phan):
                for _, r in ps:
                    r.kill()
                sys.exit("doan %s loi: %s" % (os.path.basename(phan), ra[-400:]))
        open(tam + "/ds.txt", "w", encoding="utf-8").write("".join("file '%s'\n" % os.path.basename(x) for x, _ in ps))
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", tam + "/ds.txt", "-i", src, "-map", "0:v", "-map", "1:a?",
                            "-c", "copy", dst], capture_output=True, text=True)
        if r.returncode:
            sys.exit("noi doan loi: %s" % r.stderr[:700])
        ra_nb = probe(dst)[3]
        if ra_nb != nb:
            sys.exit("noi doan: %d khung, can %d khung" % (ra_nb, nb))
        print("xong %s (%d khung, %d doan song song, %.0f giay)" % (dst, nb, so, time.time() - t0), flush=True)
    finally:
        import shutil
        shutil.rmtree(tam, ignore_errors=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    khop = None
    if not THAM["bat"] and "--preview" not in a:           # tắt làm đẹp trong tab Chỉnh màu: giữ nguyên hình đã cân màu
        import shutil
        shutil.copyfile(a[0], a[1]); print("lam dep dang TAT -> giu nguyen hinh: %s" % a[1], flush=True); sys.exit(0)
    if "--doan" in a:                                      # tiến trình con của run_song_song: một đoạn khung, độ chỉnh màu đã tính sẵn
        k = a.index("--doan")
        _so, _i, _n = max(1, int(os.environ.get("DSV_LAMDEP_CON") or 1)), int(os.environ.get("DSV_LAMDEP_I") or 0), os.cpu_count() or 4
        cv2.setNumThreads(max(1, _n // _so))                # chia luồng OpenCV cho các đoạn
        if os.name == "nt" and _n >= _so and os.environ.get("DSV_LAMDEP_GHIM", "0") == "1":   # ghim luồng: đo không thấy nhanh hơn nên mặc định tắt
            # ghim mỗi đoạn vào nhóm luồng CPU riêng: bộ dò mặt (MediaPipe) tự mở nhiều luồng, không ghim thì các đoạn giành nhau cả máy
            try:
                import ctypes
                moi = _n // _so
                mat_na = sum(1 << c for c in range(_i * moi, _n if _i == _so - 1 else (_i + 1) * moi))
                k32 = ctypes.windll.kernel32
                k32.GetCurrentProcess.restype = ctypes.c_void_p
                k32.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
                k32.SetProcessAffinityMask(k32.GetCurrentProcess(), mat_na)
            except Exception:                                # noqa: BLE001
                pass
        run(a[0], a[1], json.load(open(a[a.index("--khop-san") + 1])), (int(a[k + 1]), int(a[k + 2])))
        sys.exit(0)
    print("thong so: %s" % json.dumps(THAM, ensure_ascii=False), flush=True)
    if "--khop" in a:
        manh = float(a[a.index("--manh") + 1]) if "--manh" in a else THAM["khop"] / 100.0
        khop = load_khop(a[0], a[a.index("--khop") + 1], manh if THAM["bat"] else 0.0)
    if "--preview" in a:
        k = a.index("--preview")
        preview(a[0], a[1], [float(x) for x in a[k + 1].split(",")], khop)
    elif khop is not None:
        run_song_song(a[0], a[1], khop, int(a[a.index("--luong") + 1]) if "--luong" in a else so_luong())
    else:
        run(a[0], a[1], khop)
