# -*- coding: utf-8 -*-
"""Ghep nhac nen PHU TOAN BO ban dung (ke ca doan feedback da chen), co ducking theo giong.

Chay SAU feedback_insert.py (neu co), TRUOC evenout.py. Khi dung buoc nay, de final.py
dung nhac im (config "music" = file im lang) de khong bi hai lop nhac.

- Nhac ngan hon video -> lap lai, noi mem 2 s o moi cho noi (acrossfade).
- Do to: MUSIC_REL dB so voi do to ban dung, TRUOC ducking. Mac dinh -4 -> do thuc te
  (lo VID_1): nhac thap hon giong ~14 dB luc dang noi, ro hon o quang nghi. Luon do lai
  bang hieu so (ban co nhac - clipN.premusic.mp4) chu dung tin con so dat.
- Ducking: sidechaincompress lay chinh tieng ban dung lam khoa -> nhac tu ha khi co tieng noi.
- Trong doan feedback (doc final/clipN.fbmap.json) nhac ha them FB_DUCK dB vi video
  feedback thanh pham thuong da co nhac rieng.
- Vao 1,5 s, ra 2,5 s. Luon tron tu ban CHUA co nhac (clipN.premusic.mp4).

Dung: python music_bed.py [so_clip] [file_nhac]   (mac dinh file nhac = config "music_bed")
"""
import json, math, os, re, shutil, subprocess, sys
import cfg
import am_thanh

W = cfg.W
TAG = "music_bed"
# config.json co the ghi de: "music_rel" (dB so voi ban dung, truoc ducking), "music_duck_ratio".
# Kieu Anh Duc (03/10/2026, do bang cach tach nhac ra khoi ban tron): -1.0 + ratio 3 -> nhac thap hon giong 15 dB
# luc noi, 13 dB luc nghi (tham chieu reel mau 12-15 dB). Mac dinh -4.0 + ratio 2 -> 15-16 dB / ducking chi 1,5 dB.
MUSIC_REL = am_thanh.nhac_rel(float(cfg.C.get("music_rel", -4.0)))   # None = người dùng tắt nhạc nền (tab Âm thanh: 0 %)
FB_DUCK = -6.0
XF = 2.0
FADE_IN, FADE_OUT = 1.5, 2.5
DUCK = "sidechaincompress=threshold=0.04:ratio=%g:attack=30:release=600:makeup=1" % float(am_thanh.doc()["ha_nhac"])


def lufs(path):
    e = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])


def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", path], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)


def tagged(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() == TAG


def build(n, music):
    dst = "%s/final/clip%d.mp4" % (W, n)
    base = "%s/final/clip%d.premusic.mp4" % (W, n)
    if not tagged(dst):
        shutil.copy(dst, base)
    T, L = dur(base), dur(music)
    gain = (lufs(base) + MUSIC_REL) - lufs(music)
    copies = max(1, math.ceil((T + 1) / (L - XF)) if L < T + 1 else 1)
    inputs = ["-i", base] + sum((["-i", music] for _ in range(copies)), [])
    f, cur = [], "1:a"
    for k in range(2, copies + 1):
        f.append("[%s][%d:a]acrossfade=d=%.1f:c1=tri:c2=tri[m%d]" % (cur, k, XF, k))
        cur = "m%d" % k
    # ha them trong cac doan feedback (doc vi tri tu feedback_insert)
    vol = "1"
    fbmap = "%s/final/clip%d.fbmap.json" % (W, n)
    if os.path.exists(fbmap):
        tr = json.load(open(fbmap))["transitions"]
        g = 10 ** (FB_DUCK / 20)
        terms = ["min(max((t-%.3f)/0.4,0),1)*min(max((%.3f-t)/0.4,0),1)" % (a, b + 0.25)
                 for a, b in zip(tr[0::2], tr[1::2])]
        if terms:
            vol = "1-%.4f*(%s)" % (1 - g, "+".join(terms))
    f.append("[%s]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:%.3f,asetpts=N/SR/TB,"
             "volume=%.2fdB,volume='%s':eval=frame,afade=t=in:d=%.1f,afade=t=out:st=%.3f:d=%.1f[mus]"
             % (cur, T, gain, vol, FADE_IN, max(0, T - FADE_OUT), FADE_OUT))
    f.append("[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[main][key]")
    f.append("[mus][key]%s[mduck]" % DUCK)
    f.append("[main][mduck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
    tmp = dst + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs +
                   ["-filter_complex", ";".join(f), "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-metadata", "comment=" + TAG,
                    "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, dst)
    print("clip%d: nhac nen %s (%.0fs, lap %d lan) muc %+.1f dB so voi ban dung, ha %.0f dB trong doan feedback"
          % (n, os.path.basename(music), L, copies, MUSIC_REL, FB_DUCK if vol != "1" else 0), flush=True)


def nghe_thu(n, music, giay, ra, dai=25.0):
    """Trộn thử một đoạn `dai` giây (từ giây `giay`) của video ĐÃ DỰNG với cài đặt âm thanh hiện tại → file .m4a để nghe trong ứng dụng."""
    base = "%s/final/clip%d.premusic.mp4" % (W, n)
    if not os.path.exists(base):
        base = "%s/final/clip%d.mp4" % (W, n)
    I = am_thanh.muc_lufs()
    chuan = "loudnorm=I=%.1f:TP=-1.5:LRA=11,alimiter=limit=0.813:attack=5:release=60:level=disabled" % I
    giay = max(0.0, min(giay, max(0.0, dur(base) - dai)))
    if MUSIC_REL is None or not music:
        vao, f = ["-ss", "%.2f" % giay, "-t", "%.2f" % dai, "-i", base], "[0:a]%s[a]" % chuan
    else:
        gain, L = (lufs(base) + MUSIC_REL) - lufs(music), dur(music)
        vao = ["-ss", "%.2f" % giay, "-t", "%.2f" % dai, "-i", base, "-stream_loop", "-1", "-ss", "%.2f" % (giay % max(1.0, L - dai)), "-t", "%.2f" % dai, "-i", music]
        f = ("[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=%.2fdB[mus];"
             "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[main][key];[mus][key]%s[mduck];"
             "[main][mduck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,%s[a]" % (gain, DUCK, chuan))
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + vao + ["-filter_complex", f, "-map", "[a]", "-vn", "-c:a", "aac", "-b:a", "192k", ra], check=True)
    print("nghe thu clip%d tu giay %.0f: nhac %s, muc %.1f LUFS" % (n, giay, "tat" if MUSIC_REL is None else "%+.1f dB" % MUSIC_REL, I), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--nghe":       # music_bed.py --nghe <clip> <nhạc> <giây> <ra.m4a>
        nghe_thu(int(sys.argv[2]), sys.argv[3], float(sys.argv[4]), sys.argv[5]); sys.exit(0)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    music = sys.argv[2] if len(sys.argv) > 2 else cfg.C.get("music_bed")
    if MUSIC_REL is None:
        print("clip%d: KHONG ghep nhac nen (tab Am thanh: tat nhac nen)" % n, flush=True)
    else:
        build(n, music)
