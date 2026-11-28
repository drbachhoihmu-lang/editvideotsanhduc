# -*- coding: utf-8 -*-
"""Chen doan video feedback khach hang vao ban dung (video chuyen gia trao gia tri).

Chay SAU final.py (+ sfx_layer.py), TRUOC evenout.py. Doc feedback.json trong lo:

    {"1": [{"at": 26.2, "src": "<kho_feedback>/goc/fb01.mp4",
            "start": 336.6, "end": 349.6, "label": "KHÁCH HÀNG CHIA SẺ", "top": 3.5}]}

- at    : giay tren ban dung (dong thoi gian tl.py) — dat o KHOANG NGAT giua 2 cau;
          script tu dich toi diem yen nhat trong +-0,35 s.
- start/end : doan trich trong video feedback (giay goc). Lay tu kho
          <kho_feedback>/INDEX.md (xem references/kenh-*.md) (da danh dau san doan dung duoc).
- label : the chu bao chuyen sang loi khach (render bang Remotion PhraseV3 — cung kieu
          the cua kenh). "" = khong gan the. top = vi tri the (% chieu cao).
          label_dur = the chi hien bay nhieu giay dau (mac dinh 3,5) roi an — tranh che
          mat khach khi khung mat khach hien ra o goc tren.

- sub_on: (tuy chon) giay goc luc PHU DE CHAY CHU cua cau dau tien hien ra. Video
          feedback "thanh pham" co phu de doi cham hon tieng 0,3-0,5 s -> neu cat tu start
          thi vai khung dau con dinh phu de cau truoc. Tieng van chay tu start; hinh dung o
          khung sub_on cho toi luc do (phan lon nam trong luc truot chuyen canh).
- crop  : (tuy chon) "W:H:X:Y" — cat vung hinh truoc khi xu ly. Dung cho ban xuat doc co
          video ngang nam giua va khoang den tren/duoi (vd kho feedback 10/2026: CÔ XUÂN 1
          crop 1080:868:0:526, CÔ QUỚI 1 crop 1080:706:0:637). Sau khi cat, tinh lai huong.

Video ngang (16:9) -> dat giua khung doc tren nen chinh no lam mo; video doc -> vua khung.
Am thanh feedback duoc can ve cung do to giong chuyen gia (do LUFS ban dung).
Chuyen canh: truot ngang 0,25 s + tieng "fast whoosh" nho (kho sfx).
Luon ghep tu ban CHUA chen (final/clipN.prefb.mp4) -> chay lai khong bi chen chong.
Do khop hinh-tieng (remeasure/subcheck) phai lam TRUOC buoc nay: sau khi chen,
dong thoi gian ban cuoi khong con khop ban ghi loi cua chuyen gia.

Dung: python feedback_insert.py [so_clip ...]
"""
import hashlib, json, os, re, shutil, subprocess, sys
import numpy as np
import cfg

W = cfg.W
TAG = "feedback_insert"
FPS = 30
XF = 0.25                 # do dai chuyen canh truot
WHOOSH = "fast whoosh.MP3"
WHOOSH_LUFS = -30.0


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation:format=duration",
                        "-of", "json", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    j = json.loads(r.stdout)
    s = j["streams"][0]
    w, h = int(s["width"]), int(s["height"])
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) == 90:
        w, h = h, w
    return w, h, float(j["format"]["duration"])


def lufs(path, a=None, b=None):
    pre = (["-ss", str(a), "-to", str(b)] if a is not None else [])
    e = subprocess.run(["ffmpeg", "-nostats"] + pre + ["-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])


def quiet_point(path, t, reach=0.35, hi=None):
    """Diem yen nhat quanh t (de cat dung khoang ngat cau). hi = khong cat sau moc nay
    (luc the chu ke tiep bat dau) — cat sau do thi the bi loe 1 nhip roi mat (loi da gap 10/2026)."""
    hi = t + reach if hi is None else max(t, min(t + reach, hi))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % max(0, t - reach), "-t", "%.3f" % (hi - max(0, t - reach)),
                          "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, "<i2").astype(float)
    k = 160                                            # 20 ms
    if len(x) < 4 * k:
        return t
    e = np.sqrt((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1))
    e = np.convolve(e, np.ones(5) / 5, mode="same")
    i = int(np.argmin(e))
    return round((max(0, t - reach) + (i + 0.5) * 0.02) * FPS) / FPS


def pause_cuts(path, t, look=1.0):
    """Tim khoang lang that quanh moc t (do do to 20 ms), tra ve (cat_ra, cat_vao):
    doan chinh truoc ket thuc XF+0,02 s SAU khi het tieng, doan chinh sau bat dau XF+0,02 s
    TRUOC khi noi lai -> vung tron tieng 0,25 s cua chuyen canh luon nam tren khoang lang,
    khong lam nho chu cuoi/chu dau cau (loi da gap 10/2026: quang nghi giua 2 cau chi ~0,3 s).
    Neu khoang lang ngan hon 2*XF thi vai khung lang bi lap lai — bi canh truot che di."""
    a = max(0.0, t - look)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % a, "-t", "%.3f" % (2 * look),
                          "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, "<i2").astype(float) / 32768
    k = 160
    if len(x) < 10 * k:
        return t, t, (t, t)
    db = 20 * np.log10(np.sqrt((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1)) + 1e-9)
    db = np.convolve(db, np.ones(3) / 3, mode="same")
    thr = max(-48.0, float(np.median(db)) - 8.0)      # lang trong phong co vang ~ -26..-31 dB, giong ~ -13..-20
    quiet = db < thr
    runs, s = [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and s is None:
            s = i
        elif not q and s is not None:
            if i - s >= 4:                                 # >= 80 ms (bo cho hut hoi giua chu)
                runs.append((a + s * 0.02, a + i * 0.02))
            s = None
    if not runs:
        return t, t, (t, t)
    pe, no = min(runs, key=lambda r: 0 if r[0] - 0.05 <= t <= r[1] + 0.05 else min(abs(r[0] - t), abs(r[1] - t)))
    snap = lambda v: round(v * FPS) / FPS
    return snap(pe + XF + 0.02), snap(max(0.0, no - XF - 0.02)), (pe, no)


def tagged(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() == TAG


def render_label(text, dur, top, dst):
    """The chu Remotion PhraseV3 (ProRes 4444 co alpha) — cung kieu the cua kenh."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import vnwrap
    lines, fp = vnwrap.fit(text, 720)
    props = {"text": text, "lines": lines, "fontSize": fp, "durationSec": round(dur, 3),
             "top": top, "step": ""}
    run(["npx", "remotion", "render", "src/index.ts", "PhraseV3", dst, "--codec=prores",
         "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png",
         "--log=error", "--props=" + json.dumps(props, ensure_ascii=False)], cwd=cfg.RM, shell=(os.name == "nt"))


def prep_insert(ins, k, target_lufs, tmp):
    """Cat + dinh dang doan feedback -> 1080x1920, 30 fps, am stereo 48k da can do to."""
    src, a, b = ins["src"], float(ins["start"]), float(ins["end"])
    w, h, _ = probe(src)
    crop = ins.get("crop")
    if crop:
        cw, ch = (int(v) for v in crop.split(":")[:2])
        w, h = cw, ch
    dur = b - a
    gain = target_lufs - lufs(src, a, b)
    hold = max(0.0, float(ins.get("sub_on", a)) - a)
    pre = ("crop=%s," % crop) if crop else ""
    head = ("[0:v]%strim=start=%.3f,setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration=%.3f[vin];"
            % (pre, hold, hold)) if hold > 0 else ("[0:v]%snull[vin];" % pre)
    if w / h > 0.75:      # ngang / vuong: dat giua tren nen mo
        vf = (head + "[vin]split=2[bg][fg];"
              "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
              "boxblur=30:2,eq=brightness=-0.08:saturation=0.8[bgb];"
              "[fg]scale=1080:-2:flags=lanczos[fgs];"
              "[bgb][fgs]overlay=0:(H-h)/2,setsar=1,fps=%d[v0]" % FPS)
    else:
        vf = (head + "[vin]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
              "crop=1080:1920,setsar=1,fps=%d[v0]" % FPS)
    inputs = ["-ss", "%.3f" % a, "-t", "%.3f" % dur, "-i", src]
    label = ins.get("label", "KHÁCH HÀNG CHIA SẺ")
    if label:
        ldur = min(dur, float(ins.get("label_dur", 3.5)))
        top = float(ins.get("top", 3.5))
        key = hashlib.md5(("%s|%.3f|%.2f" % (label, ldur, top)).encode("utf-8")).hexdigest()[:10]
        ov = "%s/fb_label_%s.mov" % (tmp, key)        # khoa theo noi dung nhan (khoa theo so thu tu da lam lo nhan giua cac clip)
        if not os.path.exists(ov):
            render_label(label, ldur, top, ov)
        inputs += ["-i", ov]
        vf += ";[1:v]format=yuva444p10le,setpts=PTS-STARTPTS[lb];[v0][lb]overlay=0:0:eof_action=pass[v]"
    else:
        vf += ";[v0]null[v]"
    af = ("[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asetpts=N/SR/TB,"
          "volume=%.2fdB,afade=t=in:d=0.08,afade=t=out:st=%.3f:d=0.12[a]" % (gain, max(0, dur - 0.12)))
    dst = "%s/fb_ins_%d.mp4" % (tmp, k)
    run(["ffmpeg", "-v", "error", "-y"] + inputs +
        ["-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]", "-t", "%.3f" % dur,
         "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "pcm_s16le", dst])
    print("  chen %d: %s %.1f-%.1fs (%.1fs, %s, am %+.1f dB)"
          % (k, os.path.basename(src), a, b, dur, "ngang" if w / h > 0.75 else "doc", gain), flush=True)
    return dst, dur


def build(n, inserts):
    dst = "%s/final/clip%d.mp4" % (W, n)
    base = "%s/final/clip%d.prefb.mp4" % (W, n)
    if not tagged(dst):
        shutil.copy(dst, base)
    tmp = "%s/fbtmp" % W
    os.makedirs(tmp, exist_ok=True)
    _, _, total = probe(base)
    target = lufs(base)
    inserts = sorted(inserts, key=lambda x: float(x["at"]))
    # 1) cac doan chinh, cat o diem yen nhat quanh moi moc "at"
    ovp = "%s/overlays.json" % W
    starts = sorted(float(o["t"]) for o in json.load(open(ovp, encoding="utf-8")).get(str(n), [])) if os.path.exists(ovp) else []
    def next_card(t):
        nx = [c for c in starts if c >= t - 0.01]
        return (nx[0] - 0.05) if nx else None
    pc = [pause_cuts(base, float(i["at"])) for i in inserts]
    cuts = [c[0] for c in pc]
    for (co, ci, (pe, no)), ins in zip(pc, inserts):
        print("  moc %.2f -> lang that %.2f..%.2f, cat ra %.2f / vao %.2f" % (float(ins["at"]), pe, no, co, ci), flush=True)
        for c in starts:
            if ci - 0.05 < c < co + 0.05:
                print("  CANH BAO: the chu bat dau %.2f truoc diem cat ra %.2f -> se loe truoc chuyen canh, doi the ra sau %.2f" % (c, co, co + 0.1), flush=True)
    seg = [0.0]
    for co, ci, _ in pc:
        seg += [co, ci]
    seg.append(total)
    parts = []
    for j in range(len(seg) // 2):
        s0, s1 = seg[2 * j], seg[2 * j + 1]
        p = "%s/fb_main_%d.mp4" % (tmp, j)
        # tieng chinh chi duoc nghe trong khoang lang: tat tieng truoc diem bat dau lang (dau doan sau)
        # va sau diem het lang (cuoi doan truoc) -> khong lap lai / loe dau chu khi khoang lang ngan hon XF
        af = "aformat=sample_rates=48000:channel_layouts=stereo"
        if j > 0:
            af += ",afade=t=in:st=%.3f:d=0.03" % max(0.0, pc[j - 1][2][0] - s0)
        if j < len(inserts):
            af += ",afade=t=out:st=%.3f:d=0.03" % max(0.0, pc[j][2][1] - s0 - 0.03)
        run(["ffmpeg", "-v", "error", "-y", "-ss", "%.4f" % s0, "-to", "%.4f" % s1,
             "-i", base, "-vf", "fps=%d,setsar=1" % FPS, "-af", af,
             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
             "-c:a", "pcm_s16le", p])
        parts.append((p, s1 - s0))
        if j < len(inserts):
            parts.append(prep_insert(inserts[j], j + 1, target, tmp))
    # 2) noi bang truot ngang + tieng whoosh o moi cho chuyen
    inputs, fv, fa = [], [], []
    for i, (p, _) in enumerate(parts):
        inputs += ["-i", p]
    cur_v, cur_a, acc = "0:v", "0:a", parts[0][1]
    trans = []
    for i in range(1, len(parts)):
        off = acc - XF
        direction = "slideleft" if i % 2 else "slideright"
        fv.append("[%s][%d:v]xfade=transition=%s:duration=%.3f:offset=%.3f[v%d]" % (cur_v, i, direction, XF, off, i))
        fa.append("[%s][%d:a]acrossfade=d=%.3f:c1=tri:c2=tri[a%d]" % (cur_a, i, XF, i))
        cur_v, cur_a = "v%d" % i, "a%d" % i
        trans.append(off)
        acc = acc + parts[i][1] - XF
    wf = os.path.join(cfg.SFXDIR, WHOOSH)
    if os.path.exists(wf):
        gain = WHOOSH_LUFS - lufs(wf)
        m = len(parts)
        mix = ["[%s]" % cur_a]
        for k, t in enumerate(trans):
            inputs += ["-i", wf]
            ms = int(max(0, t + XF / 2 - 0.37) * 1000)       # dinh tieng whoosh (0,37 s) giua chuyen canh
            fa.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=%.2fdB,adelay=%d|%d[w%d]"
                      % (m + k, gain, ms, ms, k))
            mix.append("[w%d]" % k)
        fa.append("%samix=inputs=%d:duration=first:normalize=0[aout]" % ("".join(mix), len(mix)))
        cur_a = "aout"
    out = dst + ".tmp.mp4"
    run(["ffmpeg", "-v", "error", "-y"] + inputs +
        ["-filter_complex", ";".join(fv + fa), "-map", "[%s]" % cur_v, "-map", "[%s]" % cur_a,
         "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-metadata", "comment=" + TAG,
         "-movflags", "+faststart", out])
    os.replace(out, dst)
    _, _, newdur = probe(dst)
    print("clip%d: chen %d doan feedback tai %s -> %.1fs (goc %.1fs)"
          % (n, len(inserts), ", ".join("%.2fs" % c for c in cuts), newdur, total), flush=True)
    json.dump({"cuts": cuts, "resume": [c[1] for c in pc], "xf": XF, "transitions": trans}, open("%s/final/clip%d.fbmap.json" % (W, n), "w"))


if __name__ == "__main__":
    F = json.load(open(W + "/feedback.json", encoding="utf-8"))
    for a in (sys.argv[1:] or sorted(F, key=int)):
        build(int(a), F[str(a)])
