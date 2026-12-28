# -*- coding: utf-8 -*-
"""Tao thu muc lam viec cho mot lo moi.

Dung: python newbatch.py <thu_muc_lo> --src <thu_muc_mov> --deliver <thu_muc_giao>
      [--clips N] [--bg anh_nen.png] [--music nhac.mp3] [--sfx thu_muc_sfx]
      [--remotion thu_muc_rm] [--kieu anhduc] [--khung ngang]

Sau khi chay, dat bien moi truong DSV_BATCH tro toi thu muc lo (hoac cd vao do)
roi chay cac buoc trong SKILL.md.
"""
import argparse, json, os, shutil, sys
import may

HERE = os.path.dirname(os.path.abspath(__file__))

# Kieu dung theo kenh -> ghi vao config.json, cac script doc tu do. Thong so do tu video mau:
# anhduc = Thac si Anh Duc, reel "4 loai thit..." (references/kenh-thac-si-anh-duc.md, 03/10/2026).
KIEU = {
    "anhduc": {
        "sub": {"font": "Montserrat Black", "size": 115, "scale_x": 100, "spacing": 0, "outline": 5,
                "shadow": 2, "margin_v": 363, "margin_lr": 40, "hl": "#EDFE06", "max_words": 3, "max_chars": 16},
        "broll_fit": "blurfill", "broll_trans": "zoomblur", "cut_xf": 0.067, "zoom": "punch",
        # nguoi dung 05/10/2026: moi canh b-roll chay tron ~8 s (kho Anh Duc: clip 8,00 s), chi 4-5 canh/video
        "broll_len": 8.0, "broll_full": True,
        "cover": True,         # 3 khung bia = thumb/clipN.jpg do thumb_cuaso.py tao (giong reel mau)
        # tieng hieu ung tu tong hop (tao_sfx.py) -> --sfx tro toi thu muc do; [file, LUFS dich, lech giay]
        # nhip: nguoi dung chon phuong an B (03/10/2026) cho series "Chua lanh": giong that 1,0, giu nhip tho cuoi cau
        # toi 0,45 s (4,3 tu/giay). Video danh sach kieu "4 loai thit" co the --speed 1.1 va cut max_gap 0.30.
        "speed": 1.00,
        # 17/12/2026 người dùng: bản dựng nghe nhanh quá (5,07 tu/giay, goc 4,46) -> mức "Vừa": chỉ cắt nghỉ > 0,8 s, còn lại 0,6 s (~4,66)
        "cut": {"max_gap": 0.80, "noi": 0.60, "pad_head": 0.10, "pad_tail": 0.16, "edge_head": 0.06, "edge_tail": 0.10,
                "edge_reach": 0.9, "min_keep": 0.30},
        # nhac nen: ban da CAT 2 s im dau bai (bai goc mo dau im -> moi noi lap lom 11 dB), muc -1 dB + duck 3
        "music_bed": may.nhac_mac_dinh(),
        "music_rel": -1.0, "music_duck_ratio": 3,
        # video chua lanh: nguoi dung che SFX qua nhieu (04/10/2026) -> tieng nho hon, "pling" b-roll cach nhau >= 20 s
        "sfx_map": {"title": ["vut_tieu_de.wav", -30.0, 0.17], "broll": ["ting_broll.wav", -32.0, -0.03],
                    "like": ["ting_like.wav", -25.0, 0.0], "follow": ["click_follow.wav", -26.0, 0.0]},
        "sfx_broll_gap": 20.0,
        # nguoi dung 20/11/2026: ca lo cho tao xong canh thieu moi dung; 18/11/2026: moi luc mot viec nang (xem day_chuyen.py)
        "cho_canh": True, "mot_viec_nang": True,
    },
}
# video quay NGANG 16:9 (lo 18-11): phu de nho hon, sat day, dong dai hon (cfg.NGANG lo phan khung hinh)
SUB_NGANG = {"size": 78, "outline": 4, "margin_v": 70, "margin_lr": 120, "max_words": 6, "max_chars": 30}

ap = argparse.ArgumentParser()
ap.add_argument("batch")
ap.add_argument("--src", required=True)
ap.add_argument("--deliver", required=True)
ap.add_argument("--clips", type=int, default=0)
ap.add_argument("--bg", default="")
ap.add_argument("--music", default="")
# kho sound effect: --sfx hoac bien moi truong DSV_SFX_DIR (xem SKILL.md muc "Kho sound effect")
ap.add_argument("--sfx", default=os.environ.get("DSV_SFX_DIR", ""))
ap.add_argument("--remotion", default="")
ap.add_argument("--speed", type=float, default=None)   # mac dinh 1.10, kieu kenh co the dat khac
ap.add_argument("--broll-len", type=float, default=10.0)
ap.add_argument("--kieu", choices=sorted(KIEU), default=None, help="kieu dung theo kenh")
ap.add_argument("--khung", choices=["doc", "ngang"], default="doc", help="ngang = video quay ngang, xuat 1920x1080")
a = ap.parse_args()
for _k in ("src", "deliver", "bg", "music", "sfx", "remotion"):
    if getattr(a, _k):
        setattr(a, _k, os.path.abspath(getattr(a, _k)))
if not a.sfx or not os.path.isdir(a.sfx):
    sys.exit("Can kho sound effect: --sfx <thu_muc> hoac dat DSV_SFX_DIR (xem SKILL.md)")

os.makedirs(a.batch, exist_ok=True)
for d in ("audio", "out"):
    os.makedirs(os.path.join(a.batch, d), exist_ok=True)

n = a.clips or len([f for f in os.listdir(a.src) if f.lower().endswith((".mov", ".mp4"))])
if not a.music:
    # khong dung nhac nen trong final.py (nhac ghep sau bang music_bed.py neu can) -> file im lang
    a.music = os.path.join(os.path.abspath(a.batch), "nhac_tam_im_lang.mp3")
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-t", "600", "-c:a", "libmp3lame", "-b:a", "64k", a.music], check=True)
cfg = {
 "src": a.src.replace("\\", "/"),
 "deliver": a.deliver.replace("\\", "/"),
 "clips": n,
 "background": a.bg.replace("\\", "/"),
 "music": a.music.replace("\\", "/"),
 "sfx_dir": a.sfx.replace("\\", "/"),
 "remotion": a.remotion.replace("\\", "/"),
 "speed": a.speed if a.speed is not None else 1.10,
 "broll_len": a.broll_len,
 "key": {},
}
if a.kieu:
    cfg.update(KIEU[a.kieu])
    if a.speed is not None:
        cfg["speed"] = a.speed
    cfg["kieu"] = a.kieu
if a.khung == "ngang":
    cfg["khung"] = "ngang"
    cfg["sub"] = dict(cfg.get("sub", {}), **SUB_NGANG)
json.dump(cfg, open(os.path.join(a.batch, "config.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

for f in ("ds_key.cube",):
    s = os.path.join(HERE, f)
    if os.path.exists(s):
        shutil.copy(s, os.path.join(a.batch, f))
for f, body in (("drops.json", "{}"), ("fixes.json", "{}"), ("avdelay.json", "{}")):
    p = os.path.join(a.batch, f)
    if not os.path.exists(p):
        open(p, "w", encoding="utf-8").write(body)

for d in ("final", "sub", "thumb", "broll"):
    os.makedirs(os.path.join(a.deliver, d), exist_ok=True)

print("Da tao lo: %s  (%d clip)" % (a.batch, n))
print("Chay tiep:  set DSV_BATCH=%s   roi theo cac buoc trong SKILL.md" % a.batch)
