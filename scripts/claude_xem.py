# -*- coding: utf-8 -*-
"""Kiểm tra bản Claude làm trước khi báo xong (ô "Claude làm", xem HUONG-DAN-CLAUDE-LAM-VIDEO.md).

Dùng:  python scripts/claude_xem.py <thư mục video> <n> [--ra <thư mục đặt ảnh>]
- Ghép ảnh giữa từng thẻ và từng cảnh (số vàng = giây) → <ra>/xem_cN_1.jpg, _2.jpg… (mặc định <thư mục video>/lam-viec/claude_ov) để Claude mở xem bằng mắt.
- Đo: độ dài / số khung so với bản thô, hệ màu, âm lượng, đỉnh, và tiếng thêm vào ở từng cảnh.
Thoát mã 1 nếu có mục đo không đạt. Mục đo đạt KHÔNG thay cho việc xem ảnh.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import may      # noqa: E402,F401 — UTF-8 cho Windows
import numpy as np   # noqa: E402
from PIL import Image, ImageDraw, ImageFont   # noqa: E402

if len(sys.argv) < 3:
    sys.exit(__doc__)
L, N = os.path.abspath(sys.argv[1]).replace("\\", "/"), str(sys.argv[2])
W = L + "/lam-viec"
C = json.load(open(W + "/config.json", encoding="utf-8"))
GIAO = C.get("deliver") or L + "/giao"
THO, XONG = "%s/final/clip%s.mp4" % (GIAO, N), "%s/claude/clip%s.mp4" % (GIAO, N)
RA = os.path.abspath(sys.argv[sys.argv.index("--ra") + 1]) if "--ra" in sys.argv else W + "/claude_ov"
for p in (THO, XONG):
    if not os.path.exists(p):
        sys.exit("Không thấy " + p)
os.makedirs(RA, exist_ok=True)

# ---- ảnh
GIUA = {"dung_sai": 4.0, "dan": 1.3, "binh_luan": 2.6}
the = json.load(open(W + "/claude_ov/lop.json", encoding="utf-8"))["the"]
moc = []
for o in the:
    giua = o["muc"][-1][2] + 0.8 if o["kieu"] == "day" else GIUA.get(o["kieu"], 2.0)
    moc.append(o["t"] + max(0.1, min(o["dai"] - 0.35, giua)))
moc.sort()
RONG, CAO, COT, MOI = 216, 384, 10, 30


def khung(t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.2f" % t, "-i", XONG, "-frames:v", "1", "-vf", "scale=%d:%d" % (RONG, CAO),
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (RONG, CAO), r) if len(r) == RONG * CAO * 3 else Image.new("RGB", (RONG, CAO), "red")


with ThreadPoolExecutor(3) as p:
    anh = list(p.map(khung, moc))
phong = ImageFont.truetype(os.path.dirname(HERE) + "/fonts/Montserrat-ExtraBold.ttf", 13)
for k in range(0, len(anh), MOI):
    q = anh[k:k + MOI]
    to = Image.new("RGB", (COT * (RONG + 2), -(-len(q) // COT) * (CAO + 2)), "white"); d = ImageDraw.Draw(to)
    for i, x in enumerate(q):
        X, Y = i % COT * (RONG + 2), i // COT * (CAO + 2)
        to.paste(x, (X, Y)); d.rectangle((X, Y + CAO - 16, X + 46, Y + CAO), fill="black"); d.text((X + 2, Y + CAO - 16), "%.1f" % moc[k + i], fill="yellow", font=phong)
    f = "%s/xem_c%s_%d.jpg" % (RA, N, k // MOI + 1); to.save(f, quality=86); print("ảnh:", f)

# ---- đo
hong = []


def dat(ok, chu):
    print("  %s  %s" % ("ĐẠT " if ok else "HỎNG", chu))
    if not ok:
        hong.append(chu)


def hinh(f):
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                                   "stream=nb_read_packets,color_space:format=duration", "-of", "json", f], capture_output=True, text=True).stdout)
    return int(d["streams"][0]["nb_read_packets"]), float(d["format"]["duration"]), d["streams"][0].get("color_space")


def tieng(f):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)


a, b = hinh(XONG), hinh(THO)
dat(abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) < 0.1, "độ dài: %d khung / %.2f s (bản thô %d / %.2f)" % (a[0], a[1], b[0], b[1]))
dat(a[2] == "bt709", "hệ màu %s" % a[2])
e = subprocess.run(["ffmpeg", "-nostats", "-i", XONG, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
to, dinh = float(re.findall(r"I:\s+(-?[\d.]+)", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+)", e)[-1])
dat(-19.5 <= to <= -14.5, "âm lượng %.1f LUFS (20 video mẫu khoảng -17)" % to)
dat(dinh <= -0.5, "đỉnh %.1f dBFS" % dinh)
# tiếng thêm vào ở mỗi cảnh = bản xong trừ bản thô (dò lệch vài ms và chênh âm lượng trên 1 giây giữa video)
x, y = tieng(THO), tieng(XONG)
i = min(len(x), len(y)) // 2; w = x[i:i + 48000]
lech = max(range(-1200, 1201), key=lambda k: float(np.dot(w, y[i + k:i + k + 48000])))
y = np.roll(y, -lech); n = min(len(x), len(y)); g = float(np.dot(w, y[i:i + 48000]) / np.dot(w, w)); r = y[:n] - g * x[:n]
for c in json.load(open("%s/kiemtra/moc_canh_c%s.json" % (W, N), encoding="utf-8"))["canh"]:
    k = int(max(0, c["bat_dau"] - 0.12) * 48000); them = 20 * np.log10(abs(r[k:k + 28800]).max() + 1e-9)
    dat(them > -30, "cảnh %.1f s: tiếng vào cảnh, đỉnh %.1f dBFS" % (c["bat_dau"], them))
print("MỤC ĐO %s — còn phải mở ảnh ra xem: che mặt, tràn khung, đè phụ đề, sai chữ." % ("ĐẠT" if not hong else "CÓ %d CHỖ HỎNG" % len(hong)))
sys.exit(1 if hong else 0)
