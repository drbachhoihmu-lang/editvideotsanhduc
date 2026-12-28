# -*- coding: utf-8 -*-
"""Ghep file b-roll vao dung khe cua tung clip.

Cong cu tao b-roll dat ten moi lan moi kieu (001_..., "Clip 3 - ...", hoac ten
tieng Viet dai). Nen script nay doc map.json trong thu muc lo:

    {"1_1": "manh chuoi nhan dang", "1_2": "...", ...}      # khoa la clip_khe

Gia tri la MOT MANH CHUOI co trong ten file (khong phan biet hoa thuong) va chi
khop dung mot file. Neu b-roll duoc danh so san theo dung thu tu khe thi dung
che do tu dong: them "auto": true vao map.json, script se xep theo ten file.

Dung: python mapbroll.py [thu_muc_broll_nguon] [clip_khe ...]
"""
import json, os, re, subprocess, sys
import cfg

SCALE = ("scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
         "crop=1080:1920,unsharp=5:5:0.4:5:5:0,setsar=1")
# "blurfill" (kieu Anh Duc): clip NGANG giu nguyen khung 16:9 giua man hinh, nen la chinh clip do phong to
# lam mo; ca khung day zoom cham (~+3 %/s, toi da 12 %). Clip doc van phu kin nhu SCALE.
BLURFILL = ("split=2[bg][fg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "gblur=sigma=28,eq=brightness=-0.03[bgb];[fg]scale=1080:-2:flags=lanczos[fgs];"
            "[bgb][fgs]overlay=0:(H-h)/2,"
            "scale=w='trunc(1080*min(1+0.001*n,1.12)/2)*2':h='trunc(1920*min(1+0.001*n,1.12)/2)*2'"
            ":eval=frame:flags=lanczos,crop=1080:1920,unsharp=5:5:0.4:5:5:0,setsar=1")
FIT = cfg.C.get("broll_fit", "crop")
# Khung NGANG 1920x1080 (cfg.NGANG): kho b-roll la clip DOC -> dat clip doc cao het khung o giua, hai ben la chinh
# clip do phong to lam mo; clip ngang thi phu kin. Ca khung zoom cham nhu BLURFILL.
NG_BLUR = ("split=2[bg][fg];[bg]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
           "gblur=sigma=40,eq=brightness=-0.06[bgb];[fg]scale=-2:1080:flags=lanczos[fgs];"
           "[bgb][fgs]overlay=(W-w)/2:0,"
           "scale=w='trunc(1920*min(1+0.001*n,1.08)/2)*2':h='trunc(1080*min(1+0.001*n,1.08)/2)*2'"
           ":eval=frame:flags=lanczos,crop=1920:1080,unsharp=5:5:0.4:5:5:0,setsar=1")
NG_SCALE = ("scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
            "crop=1920:1080,unsharp=5:5:0.4:5:5:0,setsar=1")


def is_landscape(src):
    wh = (subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                         "-of", "csv=p=0", src], capture_output=True, text=True).stdout.split() or [""])[0].split(",")
    return int(wh[0]) > 1.2 * int(wh[1])


def slots():
    s = json.load(open(cfg.W + "/slots.json", encoding="utf-8"))
    return [(int(c), i) for c in sorted(s, key=int) for i in range(1, len(s[c]) + 1)]


def convert(src, dst, trim=None):
    pre = ["-ss", "%.2f" % trim[0], "-to", "%.2f" % trim[1]] if trim else []
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + pre + ["-i", src, "-an",
                    "-vf", ((NG_SCALE if is_landscape(src) else NG_BLUR) if cfg.NGANG else
                            BLURFILL if FIT == "blurfill" and is_landscape(src) else SCALE),
                    "-c:v", "libx264", "-crf", "16",
                    "-preset", "slow", "-pix_fmt", "yuv420p", dst], check=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    srcdir = args[0] if args and os.path.isdir(args[0]) else None
    only = {a for a in args if re.match(r"^\d+_\d+$", a)}
    m = json.load(open(cfg.W + "/map.json", encoding="utf-8"))
    srcdir = srcdir or m.get("dir")
    files = sorted(f for f in os.listdir(srcdir)
                   if f.lower().endswith((".mp4", ".mov", ".webm")))
    need = slots()
    trims = {k: v for k, v in m.get("trim", {}).items()}

    if m.get("auto"):
        if len(files) != len(need):
            raise SystemExit("co %d file nhung can %d khe" % (len(files), len(need)))
        pairs = list(zip(need, files))
    else:
        pairs = []
        for c, i in need:
            frag = m["%d_%d" % (c, i)]
            hits = [f for f in files if f.lower().startswith(frag.lower())] or [f for f in files if frag.lower() in f.lower()]   # uu tien dau ten file: ma canh 4 chu so (1182_...) chua ma 3 chu so (182_...)
            if len(hits) != 1:
                raise SystemExit("manh %r khop %d file: %r" % (frag, len(hits), hits))
            pairs.append(((c, i), hits[0]))

    os.makedirs(cfg.BROLL, exist_ok=True)
    for (c, i), f in pairs:
        key = "%d_%d" % (c, i)
        if only and key not in only:
            continue
        convert(os.path.join(srcdir, f), "%s/c%d_%d.mp4" % (cfg.BROLL, c, i),
                trims.get(key))
        print("c%d_%d <- %s" % (c, i, f[:58]), flush=True)
