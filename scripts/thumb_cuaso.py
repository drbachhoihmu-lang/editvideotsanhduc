# -*- coding: utf-8 -*-
"""Thumbnail kieu kenh Thac si Anh Duc (references/kenh-thac-si-anh-duc.md muc 3):
khung bac si cuoi tuoi, mat mo nhin thang, tay dung yen + the tieu de cua so da rap du, KHONG them gi khac.
Reel mau lay khung o giay 2,3 = ngay luc doc xong cau tieu de; anh nay cung la 3 khung bia dau video
(final.py chen thumb/clipN.jpg khi config "cover" = true).

Tieu de: the "title" dau tien trong overlays.json (hoac "lines" cua the do).
Khung: tu chon trong khoang [0,3 s ; het the tieu de + 1,5 s] cua ban dung, uu tien gan luc doc xong tieu de.
thumbs.json {"N": [giay_nguon, ""]} -> ep dung giay do tren prep/clipN.mp4 (bo qua tu chon).
Dung: python thumb_cuaso.py [N ...]   -> <deliver>/thumb/clipN.jpg + thumbtmp/chon_N.jpg (5 ung vien)
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cfg, vnwrap
from render_ov import WIN_TITLE_PX, WIN_TITLE_SIZE

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(os.path.dirname(HERE), "models")
W, H, FPS = cfg.FW, cfg.FH, 30.0
SW, SH = (960, 540) if cfg.NGANG else (540, 960)   # khung nho de cham diem
TMP = cfg.W + "/thumbtmp"
STEP = 2            # xet moi 2 khung
TITLE_FRAME = 60    # khung Remotion da rap xong chu (chu bay xong o ~khung 22)
# trong so chon khung; hieu chinh 03/10/2026 tren reel mau: top 3 = 2,17-2,30 s, nguoi edit chon 2,30 s
W_SMILE, W_EYES, W_YAW, W_SHARP, W_MOTION, W_NEAR = 1.2, 0.8, 1.5, 0.3, 1.5, 0.3
SMILE_MIN, WIDE_S = 0.25, 10.0   # khung tot nhat cuoi < 0,25 -> tim them toi het the tieu de + 10 s


def q(t):
    return round(t * FPS) / FPS


def out_to_src(n, t):
    keeps = [(q(a), q(b)) for a, b in json.load(open("%s/v%d.meta.json" % (cfg.W, n), encoding="utf-8"))["keeps"]]
    acc = t * cfg.SPEED
    for a, b in keeps:
        if acc <= b - a:
            return a + acc
        acc -= b - a
    return keeps[-1][1]


def frames(src, t0, t1, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t0, "-to", "%.3f" % t1, "-i", src,
                          "-vf", "scale=%d:%d" % (w, h), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def score_frames(src, t0, t1, prefer, w_near=W_NEAR):
    """Diem moi khung: cuoi + mat mo + nhin thang + net - tay dong, cong them neu gan moc 'prefer'."""
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODELS + "/face_landmarker.task"),
        output_face_blendshapes=True))
    fr = frames(src, t0, t1, SW, SH)
    gray = fr.mean(3)
    out = []
    for i in range(2, len(fr) - 2, STEP):
        r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(fr[i])))
        if not r.face_landmarks:
            continue
        bs = {c.category_name: c.score for c in r.face_blendshapes[0]}
        p = r.face_landmarks[0]
        smile = (bs["mouthSmileLeft"] + bs["mouthSmileRight"]) / 2
        eyes = 1 - max(bs["eyeBlinkLeft"], bs["eyeBlinkRight"])
        ex = (p[33].x + p[263].x) / 2
        yaw = abs(p[1].x - ex) / max(1e-3, abs(p[263].x - p[33].x))      # mui lech khoi giua hai mat
        xs = [pt.x * SW for pt in p]; ys = [pt.y * SH for pt in p]
        face = gray[i, int(min(ys)):int(max(ys)), int(min(xs)):int(max(xs))].astype(np.float32)
        sharp = float(cv2.Laplacian(face, cv2.CV_32F).var()) if face.size else 0.0
        motion = float(np.abs(gray[i + 2, SH // 2:] - gray[i - 2, SH // 2:]).mean())   # nua duoi: tay
        t = t0 + i / FPS
        out.append({"t": round(t, 3), "smile": smile, "eyes": eyes, "yaw": yaw, "sharp": sharp,
                    "motion": motion, "near": abs(t - prefer)})
    if not out:
        sys.exit("khong thay mat trong khoang %.1f-%.1f s cua %s" % (t0, t1, src))
    sh = np.array([o["sharp"] for o in out]); mo = np.array([o["motion"] for o in out])
    for o in out:
        o["score"] = (W_SMILE * o["smile"] + W_EYES * o["eyes"] - W_YAW * o["yaw"]
                      + W_SHARP * (o["sharp"] / (sh.max() + 1e-6)) - W_MOTION * (o["motion"] / (mo.max() + 1e-6))
                      - w_near * o["near"])
    return sorted(out, key=lambda o: -o["score"])


def title_png(lines, size, dst):
    props = json.dumps({"lines": lines, "fontSize": size, "durationSec": 3, "cover": False}, ensure_ascii=False)
    subprocess.run(["npx", "remotion", "still", "src/index.ts", "TitleWindow", dst, "--frame=%d" % TITLE_FRAME,
                    "--log=error", "--props=" + props], cwd=cfg.RM, check=True, shell=(os.name == "nt"))
    return dst


def contact(src, picks, dst):
    tiles = []
    for o in picks:
        im = Image.fromarray(frames(src, o["t"], o["t"] + 1 / FPS, SW // 2, SH // 2)[0])
        ImageDraw.Draw(im).text((6, 6), "%.2fs cuoi %.2f mat %.2f" % (o["t"], o["smile"], o["eyes"]), fill="red")
        tiles.append(im)
    sheet = Image.new("RGB", (SW // 2 * len(tiles), SH // 2))
    for k, im in enumerate(tiles):
        sheet.paste(im, (SW // 2 * k, 0))
    sheet.save(dst, quality=85)


def run(n):
    src = "%s/prep/clip%d.mp4" % (cfg.W, n)
    ov = json.load(open(cfg.W + "/overlays.json", encoding="utf-8")).get(str(n), [])
    tt = next((o for o in ov if o.get("type") == "title"), None)
    forced = {}
    if os.path.exists(cfg.W + "/thumbs.json"):
        forced = json.load(open(cfg.W + "/thumbs.json", encoding="utf-8"))
    if tt is None and str(n) not in forced:
        sys.exit("clip%d: chua co the 'title' trong overlays.json" % n)
    text = (tt or {}).get("text") or forced[str(n)][1]
    lines = (tt or {}).get("lines") or vnwrap.balance(text.upper(), WIN_TITLE_PX, WIN_TITLE_SIZE)
    if str(n) in forced and forced[str(n)][0] is not None:
        t = float(forced[str(n)][0])
    else:
        end = float(tt["t"]) + float(tt["dur"])
        a, b, pref = out_to_src(n, 0.3), out_to_src(n, end + 1.5), out_to_src(n, end - 0.2)
        ranked = score_frames(src, a, b, pref)
        if ranked[0]["smile"] < SMILE_MIN:
            # quanh cau tieu de khong co luc nao cuoi -> tim rong ra, van uu tien gan cuoi cau tieu de
            wide = score_frames(src, a, out_to_src(n, end + WIDE_S), pref, w_near=0.03)
            if wide[0]["smile"] > ranked[0]["smile"]:
                ranked = wide
            print("  CANH BAO clip%d: khong co khung cuoi luc doc tieu de -> lay khung %.2f s (cuoi %.2f);"
                  " xem thumbtmp/chon_%d.jpg, can thi ep giay bang thumbs.json" % (n, ranked[0]["t"], ranked[0]["smile"], n),
                  flush=True)
        contact(src, ranked[:5], "%s/chon_%d.jpg" % (TMP, n))
        t = ranked[0]["t"]
        print("clip%d: chon %.2f s nguon (cuoi %.2f, mat mo %.2f, lech dau %.2f)"
              % (n, t, ranked[0]["smile"], ranked[0]["eyes"], ranked[0]["yaw"]), flush=True)
    base = Image.fromarray(frames(src, t, t + 1 / FPS, W, H)[0]).convert("RGBA")
    card = Image.open(title_png(lines, (tt or {}).get("size", WIN_TITLE_SIZE), "%s/the_%d.png" % (TMP, n))).convert("RGBA")
    os.makedirs(cfg.OUT_THUMB, exist_ok=True)
    dst = "%s/clip%d.jpg" % (cfg.OUT_THUMB, n)
    if cfg.NGANG:      # the ve tren khung doc -> cat vung the, thu nho, dat giua duoi (cung vi tri nhu trong video)
        cx, cy, cw, ch = cfg.TITLE_CROP
        _, tx, ty = cfg.title_place()
        c2 = card.crop((cx, cy, cx + cw, cy + ch))
        c2 = c2.resize((int(cw * cfg.TITLE_SCALE) // 2 * 2, int(ch * cfg.TITLE_SCALE) // 2 * 2), Image.LANCZOS)
        card = Image.new("RGBA", base.size, (0, 0, 0, 0)); card.paste(c2, (tx, ty))
    Image.alpha_composite(base, card).convert("RGB").save(dst, quality=95)
    print("-> %s | %s" % (dst, " / ".join(lines)), flush=True)


if __name__ == "__main__":
    os.makedirs(TMP, exist_ok=True)
    for a in (sys.argv[1:] or range(1, cfg.NCLIPS + 1)):
        run(int(a))
