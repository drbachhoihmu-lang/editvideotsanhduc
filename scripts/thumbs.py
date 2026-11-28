# -*- coding: utf-8 -*-
"""Tạo thumbnail 1080x1920 cho từng video: frame sạch + khung xanh bo góc + chữ."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def _font():
    """Phong tieu de thumbnail: DSV_THUMB_FONT > Segoe UI Black (Windows) > phong dam co san khac."""
    for f in (os.environ.get("DSV_THUMB_FONT", ""), "C:/Windows/Fonts/seguibl.ttf", "C:/Windows/Fonts/arialbd.ttf",
              os.path.expanduser("~/Library/Fonts/BeVietnamPro-Black.ttf"),
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if f and os.path.exists(f):
            return f
    sys.exit("Khong tim thay phong dam cho thumbnail - dat DSV_THUMB_FONT=<file .ttf ho tro tieng Viet>")


FONT = _font()          # mac dinh Segoe UI Black
W, H = 1080, 1920

# --- khung xanh: gradient toả tâm, sáng giữa đậm rìa
C_IN = (64, 205, 252)
C_OUT = (10, 58, 235)

BOX_W = 960                 # bề ngang khung
BOX_Y = 0.575               # vị trí đỉnh khung, theo phần trăm chiều cao
RADIUS = 30
BORDER = 5
PAD_X, PAD_Y = 64, 44
LINE_GAP = 32
FS = 80                     # cỡ chữ


def gradient_box(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w / 2.0, h * 0.42
    # ellip: toả ngang nhiều hơn dọc
    d = np.sqrt(((xx - cx) / (w * 0.62)) ** 2 + ((yy - cy) / (h * 1.5)) ** 2)
    d = np.clip(d, 0, 1) ** 1.05
    img = np.zeros((h, w, 3), dtype=np.float64)
    for i in range(3):
        img[:, :, i] = C_IN[i] + (C_OUT[i] - C_IN[i]) * d
    return Image.fromarray(img.clip(0, 255).astype("uint8"))


def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    return m


def _greedy(draw, words, font, maxw):
    lines, cur = [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if draw.textlength(t, font=font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = wd
    if cur:
        lines.append(cur)
    return lines


def wrap(draw, text, font, maxw, max_lines=3):
    """Chia 1-3 dong can doi, KHONG tach tu ghep ("DẠ / DÀY", "DÂN / GIAN").
    Dung chung danh sach BINDERS voi vnwrap (the chu). Nhoi chu kieu cu
    (greedy) da tung ra "TRÀO NGƯỢC DẠ / DÀY NHIỀU NĂM"."""
    from itertools import combinations
    from vnwrap import BINDERS
    words = text.split()
    best, best_score = None, None
    for n in range(1, min(max_lines, len(words)) + 1):
        for cuts in combinations(range(1, len(words)), n - 1):
            idx = (0,) + cuts + (len(words),)
            lines = [" ".join(words[a:b]) for a, b in zip(idx, idx[1:])]
            ws = [draw.textlength(l, font=font) for l in lines]
            if max(ws) > maxw:
                continue
            score = n * 300 + (max(ws) - min(ws)) * 0.6
            for l in lines[:-1]:
                last = l.split()[-1].lower().strip(",.!?:;\"'")
                if last in BINDERS:
                    score += 500              # dong ket thuc o nua dau tu ghep
                if l[-1:] in ",:;":
                    score -= 200              # ngat ngay sau dau phay thi de doc
            if n > 1 and len(lines[-1].split()) == 1 and len(words) > 3:
                score += 250                  # chu le o dong cuoi
            if best_score is None or score < best_score:
                best, best_score = lines, score
    return best or _greedy(draw, words, font, maxw)


def clean(lines):
    """True neu khong dong nao (tru dong cuoi) ket thuc o nua dau tu ghep."""
    from vnwrap import BINDERS
    return not any(l.split()[-1].lower().strip(",.!?:;\"'") in BINDERS for l in lines[:-1])


def fit(draw, text, maxw, max_lines=3, fs_hi=80, fs_lo=54):
    """Tu co co chu cho den khi vua max_lines dong."""
    # uu tien co chu LON NHAT ma ngat dong sach (khong tach tu ghep); neu khong
    # co co nao sach thi lay co lon nhat vua so dong
    first, last = None, None
    for fs in range(fs_hi, fs_lo - 1, -2):
        f = ImageFont.truetype(FONT, fs)
        ls = wrap(draw, text, f, maxw)
        if len(ls) <= max_lines:
            if clean(ls):
                return f, ls, fs
            first = first or (f, ls, fs)
        last = (f, ls, fs)
    return first or last


def make(frame_path, title, out_path):
    base = Image.open(frame_path).convert("RGB").resize((W, H), Image.LANCZOS)
    d0 = ImageDraw.Draw(base)
    font, lines, fs = fit(d0, title.upper(), BOX_W - 2 * PAD_X)

    lh = fs + LINE_GAP
    box_h = len(lines) * lh - LINE_GAP + 2 * PAD_Y
    bx = (W - BOX_W) // 2
    by = int(H * BOX_Y)

    grad = gradient_box(BOX_W, box_h)
    mask = rounded_mask(BOX_W, box_h, RADIUS)

    sh = Image.new("L", (BOX_W + 60, box_h + 60), 0)
    ImageDraw.Draw(sh).rounded_rectangle(
        [30, 34, BOX_W + 29, box_h + 33], radius=RADIUS, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    base.paste(Image.new("RGB", sh.size, (0, 0, 0)), (bx - 30, by - 30), sh)

    base.paste(grad, (bx, by), mask)

    dd = ImageDraw.Draw(base)
    dd.rounded_rectangle([bx, by, bx + BOX_W - 1, by + box_h - 1],
                         radius=RADIUS, outline=(255, 255, 255), width=BORDER)

    y = by + PAD_Y
    for ln in lines:
        tw = dd.textlength(ln, font=font)
        x = bx + (BOX_W - tw) / 2
        dd.text((x + 2, y + 3), ln, font=font, fill=(6, 30, 90))
        dd.text((x, y), ln, font=font, fill=(255, 255, 255))
        y += lh

    base.save(out_path, quality=95)
    print("-> %-11s co %d | %s" % (os.path.basename(out_path), fs, " / ".join(lines)))


def frame(src, t, dst, grade=None):
    vf = "scale=%d:%d" % (W, H)
    if grade:
        vf = grade + "," + vf
    subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", src,
                    "-frames:v", "1", "-vf", vf, "-update", "1", "-y", dst],
                   check=True)
    return dst
