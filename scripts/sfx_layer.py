# -*- coding: utf-8 -*-
"""Them lop sound effect diem nhan (ngoai tieng the chu cua final.py) vao ban dung.

Chay SAU final.py, TRUOC evenout.py. Doc sfx.json trong lo:

    {"1": [{"t": 21.7, "file": "ding.MP3", "lufs": -29, "align": "peak"}, ...]}

- t      : giay tren ban cuoi (dong thoi gian sau cat + tang toc, lay tu tl.py)
- file   : ten file trong kho sfx (config "sfx_dir")
- lufs   : do to muc tieu cua rieng hieu ung (mac dinh -30; giong ~ -15,5 sau final.py)
- align  : "peak" = dinh am cua file roi dung t (khop chuyen dong); "start" = file bat dau o t
- trim   : (tuy chon) cat file con bao nhieu giay

Luon tron tu ban CHUA co lop nay (final/clipN.nosfx.mp4) -> chay lai bao nhieu lan
cung khong chong tieng. Ban ra gan metadata comment=sfx_layer de nhan biet.
Dung: python sfx_layer.py [so_clip ...]
"""
import json, os, re, shutil, subprocess, sys
import numpy as np
import cfg

W = cfg.W
TAG = "sfx_layer"
_cache = {}


def measure(path):
    """(LUFS tich hop, giay dat dinh am) cua mot file hieu ung."""
    if path in _cache:
        return _cache[path]
    e = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "8000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, "<i2").astype(float)
    k = 80
    env = np.sqrt((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1))
    _cache[path] = (lufs, env.argmax() * k / 8000.0)
    return _cache[path]


def tagged(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() == TAG


def build(n, events):
    dst = "%s/final/clip%d.mp4" % (W, n)
    src = "%s/final/clip%d.nosfx.mp4" % (W, n)
    if not tagged(dst):                 # ban moi tu final.py -> lam ban goc
        shutil.copy(dst, src)
    if not os.path.exists(src):
        sys.exit("thieu %s" % src)
    inputs, fl, mix = ["-i", src], [], ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v0]"]
    for k, ev in enumerate(events, 1):
        f = os.path.join(cfg.SFXDIR, ev["file"])
        lufs, peak = measure(f)
        start = float(ev["t"]) - (peak if ev.get("align", "peak") == "peak" else 0.0)
        cut = max(0.0, -start)                       # hieu ung bat dau truoc 0 s -> cat dau
        start = max(0.0, start)
        gain = float(ev.get("lufs", -30)) - lufs
        parts = (["start=%.3f" % cut] if cut > 0 else []) + \
                (["end=%.3f" % (cut + float(ev["trim"]))] if "trim" in ev else [])
        trim = ("atrim=%s," % ":".join(parts)) if parts else ""
        ms = int(round(start * 1000))
        inputs += ["-i", f]
        fl.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,%sasetpts=N/SR/TB,"
                  "volume=%.2fdB,adelay=%d|%d[s%d]" % (k, trim, gain, ms, ms, k))
        print("  %6.2fs  %-28s %+5.1f dB (file %.1f LUFS -> %s)"
              % (start, ev["file"], gain, lufs, ev.get("lufs", -30)), flush=True)
    labels = "[v0]" + "".join("[s%d]" % k for k in range(1, len(events) + 1))
    fc = ";".join(mix + fl + ["%samix=inputs=%d:duration=first:dropout_transition=0:normalize=0[a]"
                              % (labels, len(events) + 1)])
    tmp = dst + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs +
                   ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-metadata", "comment=" + TAG,
                    "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, dst)
    print("clip%d: them %d hieu ung -> %s" % (n, len(events), os.path.basename(dst)), flush=True)


if __name__ == "__main__":
    S = json.load(open(W + "/sfx.json", encoding="utf-8"))
    for a in (sys.argv[1:] or sorted(S, key=int)):
        build(int(a), S[str(a)])
