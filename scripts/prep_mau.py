# -*- coding: utf-8 -*-
"""Bước "cân màu" của lô phòng thật kiểu Anh Đức (trước đây Claude gõ tay trong chat): từ video gốc ra prep_mau/clipN.mp4 đúng
khung lô (1080x1920 hoặc 1920x1080), 30 hình/giây, LUT nhẹ + làm nét 0,30, KHÔNG vignette. Sau bước này day_chuyen.py mới làm
đẹp (beauty.py --khop) được.

LUT mặc định = thông số đã chốt cho phòng tường be (hồ sơ kênh mục 1): WB [1.05, 1.0, 0.92], GAMMA 0.86, CONTRAST 0.16,
SAT 1.10, SKIN_SAT 1.0. Đổi / tắt trong cai-dat.json: "mau": {"lut": true, "wb": [..], "gamma": .., "contrast": .., "sat": ..}
hoặc đặt sẵn file <lô>/lut_a.cube (có thì dùng luôn, không sinh lại).
Nguồn iPhone HDR (HLG) được đổi về SDR. Tiếng giữ nguyên 2 kênh (locon.py / final.py tự chọn kênh micro).
Dùng: python prep_mau.py [N ...]    (DSV_BATCH = lô; không ghi N = mọi clip chưa có prep_mau)
"""
import json, os, subprocess, sys
import numpy as np
import cfg, may

W = cfg.W
MAU = dict({"lut": True, "wb": [1.05, 1.0, 0.92], "gamma": 0.86, "contrast": 0.16, "sat": 1.10, "skin_sat": 1.0}, **may.cai_dat().get("mau", {}))
LUT = W + "/lut_a.cube"


def tao_lut():
    import makelut
    makelut.WB, makelut.GAMMA, makelut.CONTRAST = np.array(MAU["wb"], float), float(MAU["gamma"]), float(MAU["contrast"])
    makelut.SAT, makelut.SKIN_SAT = float(MAU["sat"]), float(MAU["skin_sat"])
    idx = np.linspace(0, 1, makelut.N)
    g = np.stack(np.meshgrid(idx, idx, idx, indexing="ij"), -1)
    out = makelut.grade(g.reshape(-1, 3)[:, ::-1])
    with open(LUT + ".tam", "w") as f:                       # ghi ra file tạm rồi mới đổi tên: tắt ứng dụng giữa chừng không để lại bảng màu cụt
        f.write("TITLE \"anh duc\"\nLUT_3D_SIZE %d\n" % makelut.N)
        for v in out:
            f.write("%.6f %.6f %.6f\n" % tuple(v))
    os.replace(LUT + ".tam", LUT)


def lut_hong():
    """Bảng màu có đủ số dòng theo LUT_3D_SIZE không. 5/12/2026: MVI_3994 bị tắt app lúc đang ghi → bảng cụt → cân màu lỗi, video mất bước màu."""
    try:
        n, dem = 0, 0
        for l in open(LUT, encoding="utf-8", errors="replace"):
            l = l.strip()
            if l.startswith("LUT_3D_SIZE"):
                n = int(l.split()[1])
            elif l and (l[0].isdigit() or l[0] in "-."):
                if len(l.split()) != 3:
                    return True
                dem += 1
        return not n or dem != n ** 3
    except (OSError, ValueError):
        return True


def hdr(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer", "-of", "csv=p=0", src],
                       capture_output=True, text=True).stdout.strip()
    return r in ("arib-std-b67", "smpte2084")


def mot(n, clips):
    src = os.path.join(cfg.SRC, clips[str(n)]); dst = "%s/prep_mau/clip%d.mp4" % (W, n)
    if os.path.exists(dst):
        return
    vf = []
    if hdr(src):
        vf.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    vf.append("scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos,crop=%d:%d,setsar=1" % (cfg.FW, cfg.FH, cfg.FW, cfg.FH))
    if MAU["lut"]:
        vf.append("lut3d=lut_a.cube")
    vf += ["unsharp=5:5:0.30:5:5:0", "fps=30"]
    tam = dst[:-4] + ".tam.mp4"
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-vf", ",".join(vf), "-c:v", "libx264", "-preset", "fast", "-crf", "16",
                        "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "256k",
                        "-map", "0:v:0", "-map", "0:a:0?", "-dn", "-write_tmcd", "0", tam], cwd=W, capture_output=True, text=True)
    if r.returncode:
        if os.path.exists(tam):
            os.remove(tam)
        sys.exit("LOI prep_mau clip%d: %s" % (n, r.stderr.strip()[-400:]))
    os.replace(tam, dst)
    print("clip%d: prep_mau xong (%s%s)" % (n, "co LUT" if MAU["lut"] else "khong LUT", ", HDR->SDR" if "zscale" in vf[0] else ""), flush=True)


if __name__ == "__main__":
    clips = json.load(open(W + "/clips.json", encoding="utf-8"))
    os.makedirs(W + "/prep_mau", exist_ok=True)
    if MAU["lut"] and (not os.path.exists(LUT) or lut_hong()):
        if os.path.exists(LUT):
            print("bang mau lut_a.cube bi cut/hong -> tao lai", flush=True)
        tao_lut()
    for n in [int(a) for a in sys.argv[1:]] or sorted(int(k) for k in clips):
        mot(n, clips)
