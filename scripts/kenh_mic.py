# -*- coding: utf-8 -*-
"""Micro cai ao thuong chi vao MOT kenh (may Canon: mic ngoai -> kenh phai, kenh trai la mic may quay
chi co tieng vang phong). Tron xuong mono se nho di 6 dB va lan tieng vang vao giong; giu stereo thi
ban cuoi chi keu MOT ben tai nghe (lo MVI_3485, 03/10/2026: trai -55,8 / phai -16,4 LUFS).

mic_channel(path) -> "FL" / "FR" khi hai kenh lech > LECH_LU, nguoc lai None (hai kenh deu co giong).
Dung: python kenh_mic.py <video_nguon> <ra.wav>   -> wav 16 kHz mono cho buoc nhan giong (SKILL.md buoc 1).
"""
import re, subprocess, sys

LECH_LU = 10.0


def _lufs(path, ch):
    e = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-vn", "-af", "pan=mono|c0=%s,ebur128" % ch,
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    v = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    return float(v[-1]) if v else -99.0


def _corr(path, ss=30, t=30):
    import numpy as np
    def ch(c):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(t), "-i", path, "-vn", "-af",
                              "pan=mono|c0=%s" % c, "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.int16).astype(np.float32)
    l, r = ch("FL"), ch("FR")
    n = min(len(l), len(r))
    return float(np.corrcoef(l[:n], r[:n])[0, 1]) if n > 16000 else 1.0


def mic_channel(path):
    ch = (subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels",
                         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split() or [""])[0].strip(",")
    if ch != "2":
        return None
    l, r = _lufs(path, "FL"), _lufs(path, "FR")
    # hai kenh nguoc pha (lo 04/10 MVI_3501: FL -24 / FR -18,6 LUFS, tuong quan -0,58) -> tron se triet tieu giong
    if abs(l - r) <= LECH_LU and _corr(path) > -0.3:
        return None
    return "FL" if l > r else "FR"


def pan_filter(path):
    """Tien to bo loc ffmpeg: dua kenh co micro ra ca hai tai (rong neu khong can)."""
    c = mic_channel(path)
    return "pan=stereo|c0=%s|c1=%s," % (c, c) if c else ""


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    c = mic_channel(src)
    af = ("pan=mono|c0=%s" % c) if c else "anull"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-af", af, "-ac", "1", "-ar", "16000",
                    "-c:a", "pcm_s16le", dst], check=True)
    print("%s -> %s (%s)" % (src, dst, "chi lay kenh %s co micro" % c if c else "tron 2 kenh"))
