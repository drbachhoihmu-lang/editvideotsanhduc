# -*- coding: utf-8 -*-
"""Kiem tra may da du de chay skill ds-video-vertical chua.
Dung: python kiemtra.py [thu_muc_remotion] [thu_muc_sfx]
In tung muc DAT / THIEU kem cach sua. Khong sua gi tren may.
"""
import importlib, os, shutil, subprocess, sys
import may  # UTF-8 cho Windows (phai truoc moi lenh in)

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
ok_all = True


def bao(ok, ten, sua=""):
    global ok_all
    ok_all &= ok
    print(("  DAT   " if ok else "  THIEU ") + ten + ("" if ok or not sua else "\n         -> " + sua))


print("== Phan mem")
ff = shutil.which("ffmpeg")
bao(bool(ff), "ffmpeg", "cai ffmpeg ban full: winget install Gyan.FFmpeg" if may.WIN else "cai ffmpeg ban full (co libass, zscale) - xem SETUP.md")
if ff:
    flt = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    for f, why in (("ass", "phu de karaoke"), ("zscale", "doi mau HDR iPhone"), ("loudnorm", "chuan am luong"),
                   ("xfade", "noi canh"), ("zoompan", "zoom-blur dai boi canh"), ("geq", "mep mo dai boi canh")):
        bao(" %s " % f in flt, "ffmpeg co bo loc %s (%s)" % (f, why), "can ffmpeg ban full (gyan.dev full_build)")
    bao("libx264" in enc, "ffmpeg co libx264", "can ffmpeg ban full")
bao(bool(shutil.which("ffprobe")), "ffprobe")
bao(sys.version_info >= (3, 10), "Python >= 3.10 (dang %s)" % sys.version.split()[0])
bao(bool(shutil.which("node")), "Node.js", "cai Node 18+ tu nodejs.org")
gb = r"C:\Program Files\Git\bin\bash.exe"
bao(os.path.exists(gb) or bool(shutil.which("bash")), "Git Bash" if may.WIN else "bash", "cai Git for Windows")

print("== Thu vien Python")
for m, pip in (("numpy", "numpy"), ("PIL", "pillow"), ("faster_whisper", "faster-whisper"), ("cv2", "opencv-python"),
               ("mediapipe", "mediapipe"), ("pillow_heif", "pillow-heif")):
    try:
        importlib.import_module(m)
        bao(True, m)
    except Exception:
        bao(False, m, "pip install %s" % pip)
try:
    import ctranslate2
    n = ctranslate2.get_cuda_device_count()
    mlx = not may.WIN and not subprocess.run([may.PY_WHISPER, "-c", "import mlx_whisper"], capture_output=True).returncode
    print("  ...   GPU cho nhan giong: %s" % ("co (%d)" % n if n else "co (chip Apple)" if mlx else "khong -> chay CPU, cham hon"))
except Exception:
    pass

print("== Tep trong skill")
for f in ("models/face_landmarker.task", "models/selfie_multiclass_256x256.tflite", "scripts/final.py",
          "references/kenh-bac-si-hoi.md", "remotion/src/Root.tsx"):
    bao(os.path.exists(os.path.join(SKILL, f)), f, "tai lai goi skill day du")
font = "C:/Windows/Fonts/seguibl.ttf" if os.name == "nt" else os.path.expanduser("~/Library/Fonts/BeVietnamPro-Black.ttf")
bao(os.path.exists(font) or bool(os.environ.get("DSV_THUMB_FONT")), "phong %s (phu de, thumbnail)" % os.path.basename(font),
    "dat DSV_THUMB_FONT=<file .ttf dam co tieng Viet>; phu de: sua Style trong scripts/build.py")
for f in ("Montserrat-Black.ttf", "Montserrat-ExtraBold.ttf"):
    bao(os.path.exists(os.path.join(SKILL, "fonts", f)) or os.path.exists(os.path.expanduser("~/Library/Fonts/" + f)), "phong %s (kieu Anh Duc)" % f,
        "tai tu github.com/JulietaUla/Montserrat (fonts/ttf) vao thu muc fonts/ cua bo cong cu")
print("== AI (bo nao bien tap / xem lai)")
try:
    sys.path.insert(0, HERE)
    import nao
    for t in nao.TEN:
        p = nao.tim_lenh(t)
        print("  %s %s%s" % ("CO   " if p else "CHUA ", nao.TEN[t], " -> " + p if p else " (chua cai CLI)"))
    print("  ...   thu ket noi that: python scripts/nao.py kiem-tra")
except Exception as e:
    print("  ...   khong doc duoc cai dat AI: %s" % e)

if len(sys.argv) > 1:
    print("== Du an Remotion: %s" % sys.argv[1])
    rm = sys.argv[1]
    bao(os.path.isdir(os.path.join(rm, "node_modules")), "da npm install", "cd %s && npm install" % rm)
    bao(os.path.exists(os.path.join(rm, "src", "overlays", "LowerThird.tsx")), "co thanh phan the chu",
        "chep thu muc remotion/ cua skill")
if len(sys.argv) > 2:
    sfx = sys.argv[2]
    print("== Kho sound effect: %s" % sfx)
    can = ["woosh.MP3", "pop whoosh.MP3", "fast whoosh.MP3", "UI check.MP3", "ding.MP3", "correct ding.MP3",
           "clik.MP3", "camerashut.MP3", "click mouse.MP3"]
    if os.path.exists(os.path.join(sfx, "vut_tieu_de.wav")):   # kho rieng cua kenh Anh Duc: chi dung 4 tieng tu tao (9 ten kia la cua kenh Bac si Hoi)
        can = ["vut_tieu_de.wav", "ting_broll.wav", "ting_like.wav", "click_follow.wav"]
    co = {f.lower() for f in os.listdir(sfx)} if os.path.isdir(sfx) else set()
    for f in can:
        bao(f.lower() in co, f, "them file hoac doi ten file tuong duong thanh '%s'" % f)

print("\nKET LUAN: %s" % ("may da san sang" if ok_all else "con thieu - sua cac muc THIEU o tren"))
