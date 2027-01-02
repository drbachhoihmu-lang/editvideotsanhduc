# -*- coding: utf-8 -*-
"""CHỈNH MÀU TỔNG THỂ cả khung hình — thay cho bước làm đẹp theo khuôn mặt (beauty.py) từ 29/11/2026.

Người dùng chọn bỏ dò khuôn mặt (quá nặng: ~0,13–0,4 giây mỗi khung) và chỉ chỉnh màu cả khung. Bốn thông số (tab "Chỉnh màu",
cai-dat.json mục "lam_dep"): sang (độ sáng), tuong_phan, suc_song (độ rực), nhiet (âm = lạnh, dương = ấm) — đều -100…100, 0 = không đổi.
Thêm 30/12/2026: vung_toi (nâng riêng vùng tối), cay (lá cây tươi hơn), 0…100. Mặc định khớp theo video mẫu 1230.mp4.

Cách làm: gói 4 thông số thành một bảng màu 3D (.cube), ffmpeg áp bảng màu lên cả video rồi nén bằng card đồ hoạ (NVIDIA / chip Apple; không có
thì libx264). Không xử lý từng khung bằng Python nên chỉ mất khoảng thời gian nén video.

Dùng:
  python chinh_mau.py <vao.mp4> <ra.mp4>                    # cả video (tiếng chép nguyên)
  python chinh_mau.py <vao.mp4> <ra.png> --preview 20,75    # ảnh TRƯỚC | SAU tại các giây
Biến môi trường DSV_LAM_DEP (JSON) ghi đè thông số — nút "Xem thử" của ứng dụng dùng để xem số chưa lưu.
"""
import json, os, shutil, subprocess, sys, time
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MAC_DINH = {"bat": True, "sang": 12, "tuong_phan": 8, "suc_song": 12, "nhiet": 0, "trang": 35, "vung_toi": 0, "cay": 0,   # "Màu B": màu máy Mac bớt hồng — người dùng duyệt trên video MVI_4243, 02/01/2027
            # CHỈNH DA MẶT (5/12/2026, người dùng: "mặt nhợt nhạt quá"): chỉ vùng mặt + cổ, chỉ các điểm có màu da.
            "mat_bat": True, "mat_hong": -10, "mat_am": 4, "mat_sang": 6}
MAT_O = ("mat_hong", "mat_am", "mat_sang")


def tham_so():
    t = dict(MAC_DINH)
    try:
        if os.environ.get("DSV_LAM_DEP"):
            t.update(json.loads(os.environ["DSV_LAM_DEP"]))
        else:
            import may
            luu = may.cai_dat().get("lam_dep")
            if luu:                                          # số đã lưu từ trước khi có hai thanh mới: coi như 0, không tự đổi màu của máy đó
                t.update({"vung_toi": 0, "cay": 0, "mat_bat": False}); t.update(luu)
    except Exception:                                        # noqa: BLE001 — cài đặt hỏng: dùng mặc định
        pass
    so = lambda k: float(np.clip(float(t.get(k) or 0), -100, 100))
    kq = {"bat": bool(t.get("bat", True)), "sang": so("sang"), "tuong_phan": so("tuong_phan"), "suc_song": so("suc_song"), "nhiet": so("nhiet"), "trang": max(0.0, so("trang")),
          "vung_toi": max(0.0, so("vung_toi")), "cay": max(0.0, so("cay")),
          "mat_bat": bool(t.get("mat_bat", False))}
    kq.update({k: so(k) for k in MAT_O})
    return kq


T = tham_so()


def co_chinh():
    return T["bat"] and any(T[k] for k in ("sang", "tuong_phan", "suc_song", "nhiet", "trang", "vung_toi", "cay"))


def co_mat():
    return T["mat_bat"] and any(T[k] for k in MAT_O)


# ------------------------------------------------------------------ chỉnh da mặt
def _muot(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def do_da(rgb):
    """Mức "là màu da" 0…1 của từng điểm (rgb float 0…1, màu GỐC trước khi chỉnh): sắc đỏ-cam, đủ đậm màu, không quá tối.
    Ngưỡng đo trên video thật 5/12/2026: da H 11–16° S 0,48–0,57; tường kem H 28° S 0,2; áo trắng S 0,18 — tường và áo phải nằm ngoài.
    Nhờ vậy trong vùng mặt thì tóc, gọng kính, tròng mắt, răng gần như không bị đổi màu."""
    hsv = cv2.cvtColor(np.ascontiguousarray(rgb, dtype=np.float32), cv2.COLOR_RGB2HSV)
    h = np.where(hsv[..., 0] > 180.0, hsv[..., 0] - 360.0, hsv[..., 0])
    return (_muot(h, -30.0, -8.0) * (1.0 - _muot(h, 25.0, 40.0)) * _muot(hsv[..., 1], 0.26, 0.40) * (1.0 - _muot(hsv[..., 1], 0.80, 0.95))
            * _muot(hsv[..., 2], 0.16, 0.36))


def nen_f(rgb, toi=1.0):
    """Chỉnh màu cả khung trên ảnh float 0…1 (tắt chỉnh màu thì giữ nguyên)."""
    rgb = np.ascontiguousarray(rgb, dtype=np.float32)
    if not co_chinh():
        return rgb
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    L, A, B = chinh(lab[..., 0], lab[..., 1], lab[..., 2], toi)
    return np.clip(cv2.cvtColor(np.stack([np.clip(L, 0, 100), A, B], -1).astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)


def mat_f(rgb):
    """Màu DÀNH CHO VÙNG MẶT của ảnh float 0…1: chỉnh cả khung như thường, rồi riêng các điểm màu da thì thêm hồng hào / ấm / sáng.
    Hồng hào: đẩy về phía hồng (a*) và đậm màu hơn chút. Ấm: thêm vàng (b*). Sáng: nâng vùng sáng vừa, không cháy chỗ đã sáng."""
    rgb = np.ascontiguousarray(rgb, dtype=np.float32)
    g = nen_f(rgb)
    lab = cv2.cvtColor(nen_f(rgb, TOI_MAT) if T["vung_toi"] else g, cv2.COLOR_RGB2LAB)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    h, a, s = T["mat_hong"] / 100.0, T["mat_am"] / 100.0, T["mat_sang"] / 100.0
    A = A * (1.0 + 0.22 * h) + 9.0 * h + 2.0 * a
    B = B * (1.0 + 0.22 * h) + 10.0 * a
    L = L + 14.0 * s * 4.0 * (L / 100.0) * (1.0 - L / 100.0)
    m = np.clip(cv2.cvtColor(np.stack([np.clip(L, 0, 100), A, B], -1).astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)
    w = do_da(rgb)[..., None]
    return g + w * (m - g)


def tay_w(rgb):
    """Mức "là da tay" 0…1: màu da nhưng KHÔNG phải mặt bàn đỏ. Đo 02/01/2027 (Lab, MVI_4239/4243/4250): bàn góc màu 20–33°, L khoảng 55;
    tay góc 38–55°, hoặc lòng bàn tay hồng nhưng sáng hơn bàn (L trên 65)."""
    rgb = np.ascontiguousarray(rgb, dtype=np.float32)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    goc = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
    return do_da(rgb) * np.maximum(_muot(goc, 32.0, 41.0), _muot(lab[..., 0], 60.0, 68.0))


def khung_f(rgb):
    """Màu cho phần NGOÀI mặt: chỉnh cả khung, riêng da tay theo cùng thông số da mặt (người dùng chê tay vẫn hồng dù mặt đã bớt, 02/01/2027)."""
    g = nen_f(rgb)
    if not co_mat():
        return g
    return g + tay_w(rgb)[..., None] * (mat_f(rgb) - g)


_LM = []


def do_mat(rgb):
    """Hộp (xa, ya, xb, yb) theo TỈ LỆ khung hình của khuôn mặt to nhất trong ảnh rgb uint8; không thấy mặt → None."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    if not _LM:
        mo_hinh = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "face_landmarker.task")
        _LM.append(vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=mo_hinh), num_faces=3, min_face_detection_confidence=0.3)))
    r = _LM[0].detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    hop = []
    for p in r.face_landmarks:
        xs = [q.x for q in p]; ys = [q.y for q in p]
        hop.append((min(xs), min(ys), max(xs), max(ys)))
    return max(hop, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])) if hop else None


NA_W = 320                                                   # mặt nạ vùng mặt vẽ ở cỡ nhỏ rồi phóng lên: viền tự mềm, nhẹ máy


def ve_na(hop, W, H):
    """Mặt nạ mềm (uint8, cỡ nhỏ NA_W) của vùng mặt + cổ: hình bầu dục quanh hộp mặt, kéo xuống dưới cằm, viền nhoè rộng."""
    w, h = NA_W, max(2, int(round(NA_W * H / W / 2)) * 2)
    na = np.zeros((h, w), np.uint8)
    if hop is None:
        return na
    xa, ya, xb, yb = hop
    fw, fh = (xb - xa) * w, (yb - ya) * h
    cv2.ellipse(na, (int(round((xa + xb) / 2 * w)), int(round((ya + yb) / 2 * h + 0.08 * fh))), (max(1, int(round(0.60 * fw))), max(1, int(round(0.74 * fh)))),
                0, 0, 360, 255, -1)
    k = max(3, int(fw * 0.22) | 1)
    return cv2.GaussianBlur(na, (k, k), 0)


def ghi_bang(duong, ham, n=33):
    """Bảng màu 3D (.cube) của hàm màu `ham` (ảnh float 0…1 → ảnh float 0…1) để ffmpeg (lut3d) áp."""
    g = np.linspace(0.0, 1.0, n, dtype=np.float32)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")           # file .cube: R chạy nhanh nhất, rồi G, rồi B
    ra = np.clip(ham(np.stack([r, gg, b], -1).reshape(1, -1, 3)), 0, 1).reshape(-1, 3)
    with open(duong, "w", encoding="ascii") as f:
        f.write("LUT_3D_SIZE %d\n" % n)
        f.write("\n".join("%.6f %.6f %.6f" % tuple(x) for x in ra) + "\n")


def theo_mat(src, W, H, n, fps):
    """Dò mặt THƯA (2 lần mỗi giây, ảnh thu nhỏ) suốt video rồi nội suy ra hộp mặt cho từng khung — người nói ngồi gần như yên nên
    không cần dò từng khung (bản beauty.py cũ dò từng khung: quá nặng). Trả về danh sách n hộp; không thấy mặt nào → None."""
    w, h = 640, max(2, int(round(640 * H / W / 2)) * 2)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=2,scale=%d:%d" % (w, h), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    hop = []
    while True:
        raw = p.stdout.read(w * h * 3)
        if len(raw) < w * h * 3:
            break
        hop.append(do_mat(np.frombuffer(raw, np.uint8).reshape(h, w, 3)))
    p.wait()
    co = [i for i, x in enumerate(hop) if x is not None]
    print("do mat: %d/%d moc thay mat" % (len(co), len(hop)), flush=True)
    if not co:
        return None
    a = np.array([hop[min(co, key=lambda j: abs(j - i))] for i in range(len(hop))], np.float64)   # mốc không thấy mặt: mượn mốc gần nhất
    if len(a) >= 3:                                         # lọc trung vị 3 mốc (bỏ một lần dò lệch) rồi làm mượt nhẹ
        b = np.vstack([a[:1], a, a[-1:]])
        a = np.median(np.stack([b[:-2], b[1:-1], b[2:]]), 0)
        b = np.vstack([a[:1], a, a[-1:]])
        a = (b[:-2] + 2 * b[1:-1] + b[2:]) / 4.0
    t = (np.arange(n) / float(fps)) * 2.0                   # mốc thứ i ở giây i/2
    x = np.arange(len(a))
    return np.stack([np.interp(t, x, a[:, k]) for k in range(4)], 1)


# ------------------------------------------------------------------ đưa mọi video về cùng một nền màu trước khi chỉnh
# 02/01/2027: người dùng chọn màu trên ảnh của MVI_4239/4236 nhưng video MVI_4250 ra tối và vàng hơn hẳn ("làm ra video lại khác màu số 4"): cùng thông số,
# mà hình quay của MVI_4243–4252 tối hơn (da L 52 so với 60) và vàng hơn. Đo màu da của từng video rồi kéo về mức chuẩn này TRƯỚC khi áp thông số.
DA_CHUAN = (60.0, 23.0, 22.0)                                # Lab của da trong hình chưa chỉnh: trung bình MVI_4239 và MVI_4236
CAN = []                                                     # [mũ độ sáng, bù a*, bù b*] của video đang làm; rỗng = không bù


def do_can(src, W, H, nv, fps):
    """Đo màu da ở 5 chỗ trong video → đặt CAN. Không thấy mặt → không bù. Mức bù có chặn để một lần đo lệch không làm hỏng màu."""
    CAN.clear()
    dai = (nv / fps) if nv and fps else 0
    do = []
    for k in (0.15, 0.3, 0.5, 0.7, 0.85):
        f = grab(src, "%.2f" % (dai * k), W, H)
        hop = do_mat(f)
        if hop is None:
            continue
        x0, y0, c = vung_mat(hop, W, H)                     # ô quanh mặt gồm cả cổ: riêng khuôn mặt thì bên sáng bên tối làm số đo lệch
        x = f[y0:y0 + c, x0:x0 + c].astype(np.float32) / 255.0
        m = do_da(x) > 0.6
        if m.sum() > 500:
            do.append(cv2.cvtColor(np.ascontiguousarray(x), cv2.COLOR_RGB2LAB)[m].mean(0))
    if len(do) < 2:
        print("dua ve mau chuan: khong du khung thay mat -> khong bu", flush=True); return
    L, A, B = np.median(do, 0)
    # bù 70 % độ sáng, 40 % sắc hồng: bù hết thì áo sáng bị cháy và ngả hồng (MVI_4243)
    CAN.extend([float(np.clip(1.0 + 0.7 * (np.log(DA_CHUAN[0] / 100.0) / np.log(L / 100.0) - 1.0), 0.75, 1.2)),
                float(np.clip(0.4 * (DA_CHUAN[1] - A), -2, 2)), float(np.clip(DA_CHUAN[2] - B, -5, 5))])
    print("dua ve mau chuan: da %.1f %.1f %.1f -> bu sang mu %.3f, a %+.1f, b %+.1f" % ((L, A, B) + tuple(CAN)), flush=True)


def ve_chuan(rgb):
    """Áp mức bù CAN lên ảnh float 0…1 (màu đen giữ nguyên là đen)."""
    if not CAN:
        return rgb
    lab = cv2.cvtColor(np.ascontiguousarray(rgb, dtype=np.float32), cv2.COLOR_RGB2LAB)
    L = lab[..., 0]; w = _muot(L, 3.0, 30.0)
    lab = np.stack([100.0 * np.clip(L / 100.0, 0, 1) ** CAN[0], lab[..., 1] + CAN[1] * w, lab[..., 2] + CAN[2] * w], -1)
    return np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)


# Đường cong nâng vùng tối ở mức 70: luôn dốc lên (độ dốc nhỏ nhất ~0,7) để áo, tay, mặt không bị bệt mất khối
TOI_VAO, TOI_RA = (0, 7, 11, 18, 35, 50, 65, 80, 100), (0, 12.7, 20, 32, 52, 63, 74, 85, 100)
TOI_MAT = 0.35      # da mặt chỉ nhận chừng này phần nâng vùng tối: giữ bóng đổ, sống mũi, gò má


def chinh(L, A, B, toi=1.0):
    """Chỉnh màu trong Lab (công thức giữ nguyên như bản cũ): vùng tối → cây xanh → nhiệt độ màu → độ rực → tương phản → độ sáng."""
    if T["vung_toi"] and toi:                               # NÂNG VÙNG TỐI (30/12/2026, theo video mẫu 1230.mp4): áo, tán cây sáng lên, đen vẫn là đen
        k = toi * T["vung_toi"] / 70.0                      # màu đậm lên theo độ sáng để không bị bạc
        Lm = L + k * (np.interp(L, TOI_VAO, TOI_RA).astype(np.float32) - L)
        he = (Lm / np.maximum(L, 1.0)) ** 0.7
        L = Lm; A = A * he; B = B * he
    if T["cay"]:                                            # CÂY XANH TƯƠI (30/12/2026): chỉ các điểm có sắc lá cây; da, áo, tường không đổi
        g = np.degrees(np.arctan2(B, A)); c = np.sqrt(A * A + B * B)
        xanh = _muot(g, 88.0, 108.0) * (1.0 - _muot(g, 160.0, 185.0)) * _muot(c, 3.0, 10.0) * T["cay"] / 100.0
        he = 1.0 + 0.6 * xanh
        A = A * he; B = B * he
    if T["nhiet"]:                                          # dương = ấm (vàng), âm = lạnh (xanh)
        B = B + 0.14 * T["nhiet"]; A = A + 0.03 * T["nhiet"]
    if T["trang"]:                                          # LÀM TRẮNG (4/12/2026, 0…100): rút bớt sắc vàng (chỉ phần ngả vàng, chỗ đã trắng / ngả xanh
        k = T["trang"] / 100.0                              # giữ nguyên), nâng sáng vùng giữa — da và nền trắng lên mà không cháy chỗ sáng
        B = np.where(B > 0, B * (1.0 - 0.55 * k), B)
        L = L + 12.0 * k * 4.0 * (L / 100.0) * (1.0 - L / 100.0)
    if T["suc_song"]:                                       # tăng mạnh ở chỗ màu còn nhạt, nhẹ ở chỗ đã rực (không làm da cháy đỏ)
        c = np.sqrt(A * A + B * B)
        he = 1.0 + (T["suc_song"] / 100.0) * 0.6 * (np.clip(1.0 - c / 70.0, 0.15, 1.0) if T["suc_song"] > 0 else 1.0)
        A = A * he; B = B * he
    if T["tuong_phan"]:
        L = 50.0 + (L - 50.0) * (1.0 + 0.5 * T["tuong_phan"] / 100.0)
    if T["sang"]:
        L = L + 0.2 * T["sang"]
    return L, A, B


def ma_hoa():
    """Nén bằng card đồ hoạ (may.NEN_GPU) nếu dùng được (cai-dat.json "nen_gpu": false để ép CPU), không thì libx264 chất lượng cao như cũ."""
    try:
        import may
        bat, nv = may.cai_dat().get("nen_gpu", True), may.NEN_GPU
    except Exception:                                        # noqa: BLE001
        bat, nv = False, []
    if bat and not subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=640x360:d=0.2:r=30"] + nv + ["-f", "null", "-"],
                                  capture_output=True).returncode:
        return nv
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p"]


def probe(path):
    """(rộng, cao, số khung, khung/giây) của luồng hình."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames,r_frame_rate", "-of", "json", path],
                       capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    a, _, b = (s.get("r_frame_rate") or "30/1").partition("/")
    return int(s["width"]), int(s["height"]), int(s.get("nb_frames") or 0), float(a) / float(b or 1)


def grab(path, t, W, H):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()


def vung_mat(hop, W, H):
    """Ô vuông (x0, y0, cạnh) quanh hộp mặt `hop` (tỉ lệ khung): mặt nằm giữa theo chiều ngang, hơi cao hơn giữa để thấy cả vai.
    Không có mặt → ô vuông giữa khung, lệch lên trên."""
    c = min(W, H)
    if hop is None:
        print("khong do duoc khuon mat -> cat giua khung", flush=True)
        return (W - c) // 2, max(0, min(H - c, int(H * 0.08))), c
    xa, ya, xb, yb = hop[0] * W, hop[1] * H, hop[2] * W, hop[3] * H
    c = int(max(360, min(c, 2.6 * max(xb - xa, yb - ya))))
    x0 = int(max(0, min(W - c, (xa + xb) / 2 - c / 2)))
    y0 = int(max(0, min(H - c, (ya + yb) / 2 - c * 0.45)))
    print("khuon mat: x %d-%d, y %d-%d -> cat o %d tai (%d, %d)" % (xa, xb, ya, yb, c, x0, y0), flush=True)
    return x0, y0, c


def ap_khung(f, hop):
    """Một khung hình rgb uint8 sau khi chỉnh: cả khung theo thông số chung, riêng vùng mặt (hộp `hop`) theo thông số da mặt."""
    H, W = f.shape[:2]
    x = ve_chuan(f.astype(np.float32) / 255.0)
    g = nen_f(x)
    if co_mat() and hop is not None:
        g = khung_f(x)
        na = cv2.resize(ve_na(hop, W, H), (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255.0
        g = g + na * (mat_f(x) - g)
    return np.clip(g * 255.0 + 0.5, 0, 255).astype(np.uint8)


def preview(src, dst, times):
    W, H, nv, fps = probe(src)
    if T["bat"]:
        try:
            do_can(src, W, H, nv, fps)
        except Exception as e:                              # noqa: BLE001
            print("do mau da loi (%s) -> khong bu" % str(e)[:120], flush=True)
    rows, day = [], []
    for t in times:
        f = grab(src, t, W, H)
        try:
            hop = do_mat(f)                                 # dò khuôn mặt trên đúng khung này (người dùng 04/12/2026)
        except Exception as e:                              # noqa: BLE001 — xem thử không được phép hỏng vì bước dò mặt
            print("do khuon mat loi (%s)" % str(e)[:120], flush=True); hop = None
        g = ap_khung(f, hop)
        x0, y0, c = vung_mat(hop, W, H)
        cat = lambda im: cv2.resize(im[y0:y0 + c, x0:x0 + c], (720, 720), interpolation=cv2.INTER_AREA if c > 720 else cv2.INTER_CUBIC)
        rows.append(np.hstack([cat(f), cat(g)]))
        day.append(np.hstack([f, g]))
    cv2.imwrite(dst, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
    # bản CẢ KHUNG (trước | sau) để bấm vào ảnh xem thử là xem được toàn cảnh
    cv2.imwrite(os.path.splitext(dst)[0] + "_day.jpg", cv2.cvtColor(np.vstack(day), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 93])
    print("xong", dst, flush=True)


def run(src, dst):
    t0 = time.time()
    src, dst = os.path.abspath(src), os.path.abspath(dst)
    W, H, nv, fps = probe(src)
    hop = None
    if co_mat():                                            # chỉnh da mặt: dò mặt thưa trước; không thấy mặt nào thì chỉ chỉnh cả khung
        try:
            hop = theo_mat(src, W, H, nv, fps)
        except Exception as e:                              # noqa: BLE001 — thiếu thư viện / mô hình: bỏ phần mặt, không làm hỏng cả bước
            print("do mat loi (%s) -> bo phan chinh da mat" % str(e)[:160], flush=True)
        if hop is None:
            print("khong chinh da mat cho video nay", flush=True)
    if not co_chinh() and hop is None:                      # tắt / mọi thông số = 0: giữ nguyên hình đã cân màu
        shutil.copyfile(src, dst + ".part"); os.replace(dst + ".part", dst)
        print("chinh mau dang TAT (hoac moi thong so = 0) -> giu nguyen hinh: %s" % dst, flush=True); return
    if hop is not None:                                     # có mặt thì mới đo được màu da để đưa về màu chuẩn
        try:
            do_can(src, W, H, nv, fps)
        except Exception as e:                              # noqa: BLE001
            CAN.clear(); print("do mau da loi (%s) -> khong bu" % str(e)[:120], flush=True)
    thu_muc = os.path.dirname(dst)
    bang = "chinh_mau_%d.cube" % os.getpid()                 # đặt cạnh file ra, gọi bằng tên trần (khỏi thoát ký tự đường dẫn Windows trong bộ lọc)
    bang_mat = "chinh_mat_%d.cube" % os.getpid()
    loi = os.path.join(thu_muc, "chinh_mau_%d.loi" % os.getpid())
    ma = ma_hoa()
    ra = os.path.basename(dst) + ".part.mp4"
    try:
        ghi_bang(os.path.join(thu_muc, bang), lambda x: (nen_f if hop is None else khung_f)(ve_chuan(x)))
        if hop is None:
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a?", "-vf", "lut3d=%s:interp=tetrahedral" % bang]
                               + ma + ["-c:a", "copy", "-movflags", "+faststart", ra], cwd=thu_muc, capture_output=True, text=True)
            if r.returncode:
                sys.exit("ffmpeg loi: %s" % r.stderr[-400:])
        else:
            # Hai bảng màu (cả khung / dành cho mặt) áp lên cùng video, trộn theo mặt nạ vùng mặt do Python vẽ (cỡ nhỏ) đưa vào qua ống.
            ghi_bang(os.path.join(thu_muc, bang_mat), lambda x: mat_f(ve_chuan(x)))
            nw, nh = ve_na(None, W, H).shape[::-1]
            loc = ("[0:v]split[a][b];[a]lut3d=%s:interp=tetrahedral,format=gbrp[g];[b]lut3d=%s:interp=tetrahedral,format=gbrp[f];"
                   "[1:v]scale=%d:%d:flags=bilinear,format=gbrp[m];[g][f][m]maskedmerge[o]" % (bang, bang_mat, W, H))
            with open(loi, "w", encoding="utf-8", errors="replace") as fl:
                p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (nw, nh),
                                      "-framerate", "%.6f" % fps, "-i", "-", "-filter_complex", loc, "-map", "[o]", "-map", "0:a?"]
                                     + (["-frames:v", str(nv)] if nv else []) + ma + ["-c:a", "copy", "-movflags", "+faststart", ra], cwd=thu_muc, stdin=subprocess.PIPE, stderr=fl)
                try:
                    for i in range(nv + 60):                # dư vài khung: video hết trước thì ffmpeg tự đóng ống
                        p.stdin.write(cv2.cvtColor(ve_na(hop[min(i, nv - 1)], W, H), cv2.COLOR_GRAY2RGB).tobytes())
                    p.stdin.close()
                except (BrokenPipeError, OSError):
                    pass
                p.wait()
            if p.returncode:
                sys.exit("ffmpeg loi: %s" % open(loi, encoding="utf-8", errors="replace").read()[-400:])
        os.replace(dst + ".part.mp4", dst)
    finally:
        for f in (os.path.join(thu_muc, bang), os.path.join(thu_muc, bang_mat), dst + ".part.mp4", loi):
            if os.path.exists(f):
                os.remove(f)
    nr = probe(dst)[2]
    if nv and nr and nv != nr:
        sys.exit("so khung lech: vao %d, ra %d" % (nv, nr))
    print("xong %s (%d khung, %.0f giay, nen bang %s%s)" % (dst, nr, time.time() - t0, "card do hoa" if "libx264" not in ma else "CPU",
                                                          ", co chinh da mat" if hop is not None else ""), flush=True)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:]]
    if "--khop" in a:                                        # tham số của bước làm đẹp cũ: bỏ qua
        k = a.index("--khop"); del a[k:k + 2]
    print("thong so: %s" % json.dumps(T, ensure_ascii=False), flush=True)
    if "--preview" in a:
        k = a.index("--preview")
        preview(a[0], a[1], [float(x) for x in a[k + 1].split(",")])
    else:
        run(a[0], a[1])
