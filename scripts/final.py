# -*- coding: utf-8 -*-
"""Dựng bản cuối loạt 2, một lượt encode:
cắt (mờ chồng trong khoảng lặng) -> tăng tốc 1.1x -> b-roll -> text animation
-> burn sub -> nhạc nền + sfx.
Nguồn hình là bản ĐÃ tách nền ở bước key.py.
"""
import json, os, re, subprocess, sys
import os
import cfg, may, claude_lam
import kenh_mic


def cong(terms):
    """Nối các số hạng bằng dấu + thành biểu thức cho ffmpeg. ffmpeg (bản 9) báo "Cannot allocate memory" khi quá 100 số hạng
    nối liền nhau (7/12/2026: MVI_4029 có 104 đoạn giữ -> lỗi dựng) -> trên 20 số hạng thì gom thành từng nhóm trong ngoặc."""
    terms = list(terms)
    if len(terms) <= 20:
        return "+".join(terms)
    k = (len(terms) + 19) // 20
    return "+".join("(" + cong(terms[i:i + k]) + ")" for i in range(0, len(terms), k))

W = cfg.W
KEYED = W + "/prep"
BROLL = cfg.BROLL
OV = W + "/ov"
MUSIC = cfg.MUSIC
SFXDIR = cfg.SFXDIR
# tiếng khớp với kiểu chuyển động của chữ
SFX_PHRASE = SFXDIR + "/woosh.MP3"        # 0.44s, quét ngang nhẹ - hợp gạch chân chạy qua chữ
SFX_LIST   = SFXDIR + "/pop whoosh.MP3"   # 1.85s, cắt còn 0.9s - hợp card trượt vào
SFX_TRIM   = {"phrase": 0.44, "list": 0.90, "count": 0.47}
# mỗi file to nhỏ khác nhau -> chuẩn về cùng một mức rồi mới hạ
SFX_NORM   = {"phrase": -22.1, "list": -18.8, "count": -20.7}   # LUFS do that cua tung file (woosh / pop whoosh)

SPEED = cfg.SPEED
CUT_XF_MAX = float(cfg.C.get("cut_xf", 0.22))   # kieu Anh Duc: 0.067 = 2 khung, coi nhu cat cung
BR_XF = 0.12          # mo chong rat ngan, chuyen canh chinh la truot ngang
BR_SLIDE = 0.35       # thoi gian truot vao/ra
ZOOM_AMT = 0.06       # phong to nhe khi nhan manh
ZOOM_MAX = 3          # moi clip nhieu nhat bao nhieu lan phong
# "punch" (kieu Anh Duc): phong DOT NGOT PUNCH_AMT ngay tai mot cu cat nhay, giu 6-12 s, ve lai tai cu cat sau
ZOOM_MODE = cfg.C.get("zoom", "smooth")
PUNCH_AMT, PUNCH_MIN, PUNCH_MAX, PUNCH_GAP, PUNCH_N = 0.07, 6.0, 12.0, 15.0, 4
# b-roll vao/ra: "slide" truot ngang (mac dinh) | "zoomblur" phong 130%->100% mo trong 3 khung roi cat cung ra
BR_TRANS = cfg.C.get("broll_trans", "slide")
# the khong co tieng hieu ung (reel mau Anh Duc khong dung SFX cho the)
NO_SFX = {"title", "like", "follow"}
MUTE_SUB = {"lower", "title"}     # the nam o dai phu de -> tat phu de trong luc the hien
# Tieng hieu ung theo kieu kenh: config "sfx_map" {"<loai the>"|"broll": [file trong kho sfx, LUFS dich, lech giay]}
# (kieu Anh Duc do tu pho reel mau: tieu de "vut", vao b-roll "pling", like chuong, follow click — tao_sfx.py).
# Loai the co trong map thi khong di duong tieng cu (SFX_PHRASE/SFX_LIST); the {"sfx": false} thi bo tieng.
SFX_MAP = cfg.C.get("sfx_map", {})


def mapped_sfx(overlays, brolls):
    ev = []
    for o in overlays:
        m = SFX_MAP.get(o.get("type"))
        if m and o.get("sfx", True):
            ev.append((SFXDIR + "/" + m[0], float(o["t"]) + m[2], m[1]))
    m = SFX_MAP.get("broll")
    if m:
        # video chua lanh: "pling" moi lan vao b-roll (15-16 lan/clip) bi nguoi dung che qua nhieu (04/10/2026)
        # -> chi danh tieng khi cach tieng b-roll truoc >= sfx_broll_gap giay
        gap, last = float(cfg.C.get("sfx_broll_gap", 0)), -1e9
        for _, st, _, _ in brolls:
            if st - last >= gap:
                ev.append((SFXDIR + "/" + m[0], st + m[2], m[1])); last = st
    for f, _, _ in ev:
        if not os.path.exists(f):
            print("  CANH BAO: thieu %s -> bo tieng" % f, flush=True)
    return [e for e in ev if os.path.exists(e[0])]
BR_LEN = cfg.BR_LEN
MAX_SLOW = 1.25


def ghi_moc(n, overlays, brolls):
    """Ô "Claude làm": mốc cảnh và thẻ chữ theo giây của video cuối -> kiemtra/moc_canh_cN.json (claude_lam.xuat viết ra file chữ).
    "đặt tiếng" = đúng chỗ máy vẫn đặt tiếng ở bản thường (sfx_map có độ lệch riêng cho từng loại)."""
    tre = max(0, -int(AV_DELAY.get(str(n), 0))) / 1000.0     # hình bị kéo chậm lại (tpad) thì cảnh cũng hiện muộn hơn chừng đó
    lech = lambda loai: (SFX_MAP.get(loai) or [0, 0, 0.0])[2]
    moc = lambda loai, t, dai: {"bat_dau": round(t + tre, 2), "tieng": round(max(0.0, t + tre + lech(loai)), 2), "het": round(t + tre + dai, 2)}
    canh = [dict(moc("broll", st, dai), khe=int(re.search(r"_(\d+)\.mp4$", f).group(1)),
                 kieu="phóng to rồi thu về" if BR_TRANS == "zoomblur" else "trượt ngang") for f, st, dai, _ in brolls]
    the = [dict(moc(o["type"], float(o["t"]), float(o["dur"])), loai=o["type"], chu=o.get("text", ""),
                che_phu_de=o["type"] in MUTE_SUB and o.get("mute_sub", True)) for o in overlays]
    json.dump({"canh": canh, "the": the}, open("%s/kiemtra/moc_canh_c%d.json" % (W, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


MUSIC_DB = -19.0          # nhac -15 LUFS -> nen ~-34 LUFS, thap hon giong ~16 dB
SFX_DB = -12.0
SFX_LEAD = 0.10          # tiếng đi trước hiệu ứng chữ một nhịp rất ngắn
FADE_IN, FADE_OUT = 1.5, 2.5
AV_DELAY = (json.load(open(cfg.W + "/avdelay.json", encoding="utf-8"))
            if os.path.exists(cfg.W + "/avdelay.json") else {})


# file nao co offset trong container sai (do dac that khac han) thi ghi de o day
AOFF_OVERRIDE = {}
# clip thu am bi u nen (quat/dieu hoa) -> khu on truoc khi nang giong
DENOISE = {}      # lo nay chua clip nao can khu nhieu rieng

FPS = 30.0

# Dai boi canh 1/3 tren (strips.json, xem references/ads-style.md): canh chinh doi xuong STRIP_SHIFT px,
# anh/clip minh hoa phu STRIP_H px tren cung, mep duoi mo dan STRIP_FEATHER px, doi anh bang zoom-blur.
STRIP_H, STRIP_SHIFT, STRIP_FEATHER = 620, 250, 90
STRIP_ZOOM_F = 5               # so khung zoom-blur khi anh vao (0,15 s)
STRIP_SFX = "clik.MP3"         # tieng nho moi lan doi anh (kho sound effect cua nguoi dung)
STRIP_SFX_LUFS = -30.0
COVER_DUR = 0.1                # 3 khung dau = thumbnail -> anh xem truoc tren Reels/TikTok
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")


def q(t):
    """Ep ve dung bien frame."""
    return round(t * FPS) / FPS


def plan_cuts(keeps):
    """Moc cat deu nam tren bien frame, va do dai mo chong la SO CHAN frame
    -> nua mo chong cung tron frame, hinh va tieng cat cung mot cho."""
    kq = [(q(a), q(b)) for a, b in keeps]
    n = len(kq)
    D = []
    for j in range(n - 1):
        gap_f = int(round((kq[j + 1][0] - kq[j][1]) * FPS))
        d_f = min(int(CUT_XF_MAX * FPS), int(gap_f * 0.9))
        d_f -= d_f % 2                 # chan frame
        d_f = max(d_f, 2)
        d_f = min(d_f, gap_f - (gap_f % 2))
        d_f = max(d_f, 2)   # gap 1 frame -> d_f 0 -> xfade duration=0 cat het hinh tu do (lo-1711 clip 9: hinh dung o 57 s)
        D.append(d_f / FPS)
    segs = []
    for j, (a, b) in enumerate(kq):
        s0 = a - (D[j - 1] / 2 if j > 0 else 0.0)
        e0 = b + (D[j] / 2 if j < n - 1 else 0.0)
        segs.append((q(s0), q(e0) - q(s0)))
    return segs, D, kq


def audio_offset(path):
    """Offset cua ranh audio trong container. ffmpeg dua audio vao filter voi
    moc t=0 (bo offset), con video giu moc container -> phai bu vao cho hinh."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0",
                        "-show_entries", "stream=start_time",
                        "-of", "default=nw=1:nk=1", path],
                       capture_output=True, text=True)
    try:
        return max(0.0, float(r.stdout.strip()))
    except ValueError:
        return 0.0


VOICE_LUFS = -18.0       # moi clip dua giong ve cung muc nay truoc khi tron
VOICE_FX = ("highpass=f=75,"
            "equalizer=f=250:t=q:w=1.0:g=-2,"      # bot u am
            "equalizer=f=3200:t=q:w=1.2:g=3,"      # ro chu
            "equalizer=f=9000:t=h:w=0.7:g=1.5,"    # them do trong
            "acompressor=threshold=-24dB:ratio=3:attack=8:release=140:makeup=3dB")
# nguon thu to san (can bu < LOUD_SRC_DB) -> bo nen nhe, neu khong giong bi ep xuong con tieng phong trao len
# o moi cho ngat cau (references/audio.md "Bo nen phai khop voi muc thu cua nguon")
LOUD_SRC_DB = 6.0
VOICE_FX_LOUD = VOICE_FX.replace("acompressor=threshold=-24dB:ratio=3:attack=8:release=140:makeup=3dB",
                                 "acompressor=threshold=-16dB:ratio=2.2:attack=10:release=180:makeup=1dB")
DUCK = "sidechaincompress=threshold=0.04:ratio=5:attack=25:release=450:makeup=1"


def voice_gain(n):
    """Do LUFS giong goc tung clip (chenh nhau toi 15 dB) -> gain can bu."""
    import re as _re
    err = subprocess.run(["ffmpeg", "-nostats", "-i", "%s/audio/v%d.wav" % (W, n),
                          "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    i = float(_re.findall(r"I:\s+(-?\d+\.\d+)\s+LUFS", err)[-1])
    return VOICE_LUFS - i, i


def zoom_windows(overlays, brolls, total):
    """Chon vai cau nhan de phong hinh len mot chut. Tranh doan dang chay b-roll."""
    busy = [(st, st + tg) for _, st, tg, _ in brolls]
    out = []
    for o in overlays:
        if o.get("type") not in ("phrase", "count"):
            continue
        a = max(0.0, float(o["t"]) - 0.3)
        b = min(total, a + float(o["dur"]) + 1.2)
        if any(a < y and x < b for x, y in busy):
            continue
        if out and a - out[-1][1] < 5.0:
            continue
        out.append((a, b))
        if len(out) >= ZOOM_MAX:
            break
    if len(out) >= 2:
        return out
    # neu cac cau nhan deu roi vao doan co b-roll: chon nhung khoang con thay mat
    free, cur_t = [], 1.0
    for x, y in sorted(busy):
        if x - cur_t >= 4.5:
            free.append((cur_t, x))
        cur_t = max(cur_t, y)
    if total - 1.5 - cur_t >= 4.5:
        free.append((cur_t, total - 1.5))
    out = []
    for x, y in free:
        a = x + 0.6
        b = min(y - 0.3, a + 3.4)
        if b - a < 2.2:
            continue
        if out and a - out[-1][1] < 6.0:
            continue
        out.append((a, b))
        if len(out) >= ZOOM_MAX:
            break
    return out


def punch_windows(cut_times, brolls, total):
    """Khoang phong dot ngot: bat dau va ket thuc dung cu cat nhay (mat khong thay giat), tranh b-roll."""
    busy = [(st - 0.3, st + tg + 0.3) for _, st, tg, _ in brolls]
    cts = [c for c in cut_times if 1.0 < c < total - 1.0]
    out = []
    for i, a in enumerate(cts):
        if out and a - out[-1][1] < PUNCH_GAP:
            continue
        ends = [b for b in cts[i + 1:] if PUNCH_MIN <= b - a <= PUNCH_MAX]
        ends = [b for b in ends if not any(a < y and x < b for x, y in busy)]
        if ends:
            out.append((a, ends[-1]))
            if len(out) >= PUNCH_N:
                break
    return out


def zoom_expr(wins, punch=False):
    """z theo so frame (zoompan dung 'in'): len tu tu 0.8s, giu, roi ve trong 0.5s.
    punch=True: nhay thang len PUNCH_AMT trong ca khoang, khong chuyen tu tu."""
    if not wins:
        return None
    terms = ["1"]
    for a, b in wins:
        if punch:
            terms.append("%.4f*between(in/%d,%.3f,%.3f)" % (PUNCH_AMT, int(FPS), a, b))
        else:
            terms.append("%.4f*max(0,min(1,min((in/%d-%.3f)/0.8,(%.3f-in/%d)/0.5)))"
                         % (ZOOM_AMT, int(FPS), a, b, int(FPS)))
    return cong(terms)


_LUFS = {}
_FACE = None


def ass_t(s):
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def file_lufs(path):
    import re as _re
    if path not in _LUFS:
        err = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        _LUFS[path] = float(_re.findall(r"I:\s+(-?\d+\.\d+)\s+LUFS", err)[-1])
    return _LUFS[path]


# clip iPhone quay HDR (HLG/PQ) -> doi ve SDR bt709, khong thi len hinh bi bac mau
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def is_hdr(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                        "-of", "csv=p=0", f], capture_output=True, text=True)
    return r.stdout.strip() in ("arib-std-b67", "smpte2084")


def focus_default(f, ss, dur, H):
    """Vi tri cat doc cua dai (0 = mep tren, 1 = mep duoi). Co mat nguoi -> dat mat o ~45 % chieu cao dai;
    khong co mat (do vat, mon an, thuoc) -> cat giua. Clip 30 % tren cung bi cat dau, giua thi mat do vat."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", f], capture_output=True, text=True)
    try:
        w, h = (int(x) for x in r.stdout.split()[0].split(",")[:2])
    except ValueError:
        return 0.5
    sh = h * 1080.0 / w                       # chieu cao sau khi co ve ngang 1080
    if sh <= H + 2:
        return 0.5                            # anh ngang/rong: khong co gi de chon
    try:
        import numpy as np
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
        global _FACE
        if _FACE is None:
            models = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
            _FACE = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=models + "/face_landmarker.task"),
                num_faces=3, min_face_detection_confidence=0.65, min_face_presence_confidence=0.65))
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % (ss + min(dur, 4.0) / 2), "-i", f,
                              "-frames:v", "1", "-vf", "scale=540:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True).stdout
        gh = len(raw) // (540 * 3)
        img = np.ascontiguousarray(np.frombuffer(raw[:540 * 3 * gh], np.uint8).reshape(gh, 540, 3))
        res = _FACE.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=img))
        if not res.face_landmarks:
            return 0.5
        # mat to nhat (nhieu diem trai rong nhat)
        best = max(res.face_landmarks, key=lambda L: max(p.y for p in L) - min(p.y for p in L))
        cy = sum(p.y for p in best) / len(best) * sh
        return max(0.0, min(1.0, (cy - 0.45 * H) / (sh - H)))
    except Exception:
        return 0.5


def strip_items(n):
    """strips.json -> [(file, a, b, ss, sfx_file_or_None, focus)], shift, h, feather, cac khoang [t0, t1]."""
    p = W + "/strips.json"
    blocks = json.load(open(p, encoding="utf-8")).get(str(n), []) if os.path.exists(p) else []
    out, wins = [], []
    if not blocks:
        return out, STRIP_SHIFT, STRIP_H, STRIP_FEATHER, wins
    S = int(blocks[0].get("shift", STRIP_SHIFT))
    H = int(blocks[0].get("h", STRIP_H))
    F = min(int(blocks[0].get("feather", STRIP_FEATHER)), max(30, H - S))   # mep mo phai nam duoi vung den do doi canh
    for b in blocks:
        t0, t1 = float(b["t0"]), float(b["t1"])
        wins.append((t0, t1))
        its = sorted(b["items"], key=lambda x: float(x["t"]))
        sfx = b.get("sfx", STRIP_SFX)
        for k, it in enumerate(its):
            a = max(t0, float(it["t"]))
            e = min(t1, float(its[k + 1]["t"]) if k + 1 < len(its) else t1)
            if e - a < 0.2:
                continue
            f = it["src"]
            if os.name == "nt" and re.match(r"^/[a-zA-Z]/", f):     # duong dan kieu Git Bash /d/... -> D:/...
                f = f[1].upper() + ":" + f[2:]
            if not os.path.isabs(f):
                f = W + "/" + f
            if not os.path.exists(f):
                sys.exit("strips.json: khong thay %s" % f)
            s = it.get("sfx", sfx)
            ss = float(it.get("ss", 0.0))
            fy = float(it["focus"]) if "focus" in it else focus_default(f, ss, e - a, H)
            out.append((f, a, e, ss, (SFXDIR + "/" + s) if s else None, fy, is_hdr(f)))
    return out, S, H, F, wins


def build(n):
    src = "%s/clip%d.mp4" % (KEYED, n)
    keeps = json.load(open("%s/v%d.meta.json" % (W, n), encoding="utf-8"))["keeps"]
    segs, D, keeps = plan_cuts(keeps)
    aoff = AOFF_OVERRIDE.get(n, audio_offset(src))
    slots = json.load(open(W + "/slots.json", encoding="utf-8")).get(str(n), [])
    overlays = json.load(open(W + "/overlays.json", encoding="utf-8")).get(str(n), [])

    brolls = []
    for i, (st, en) in enumerate(slots, 1):
        f = "%s/c%d_%d.mp4" % (BROLL, n, i)
        if os.path.exists(f):
            target = min(float(en) - float(st), BR_LEN * MAX_SLOW)
            brolls.append((f, float(st), target, max(1.0, target / BR_LEN)))

    bo = lambda o: (cfg.VUONG or cfg.C.get("an_tieu_de", may.cai_dat().get("an_tieu_de", False))) and o["type"] == "title"   # khung vuông: tiêu đề nằm ở hai dải suốt video (vuong.py);
    # "an_tieu_de" (người dùng 21/12/2026, ô "Không hiện tiêu đề đầu video" trong Cài đặt): video không hiện khung tiêu đề —
    # vẫn giữ thẻ trong overlays.json cho ảnh bìa / tên file
    ovs = []
    for i, o in enumerate(overlays, 1):
        f = "%s/c%d_%d.mov" % (OV, n, i)
        if os.path.exists(f) and not bo(o):
            ovs.append((f, float(o["t"]), float(o["dur"]), o["type"]))
    overlays = [o for o in overlays if not bo(o)]         # bỏ luôn tiếng, lần phóng và quãng tắt phụ đề của thẻ đó
    tho = claude_lam.ban_tho(W, n)                        # ô "Claude làm": không phụ đề, không tiếng hiệu ứng — Claude tự thêm theo mốc
    if tho:
        ghi_moc(n, overlays, brolls)

    inputs = ["-i", src]
    for s, ln in segs:
        inputs += ["-ss", "%.4f" % (s + aoff), "-t", "%.4f" % ln, "-i", src]
    for f, _, _, _ in brolls:
        inputs += ["-i", f]
    for f, _, _, _ in ovs:
        inputs += ["-i", f]
    inputs += ["-i", MUSIC]
    ov_sfx = [] if tho else [m for m, (_, _, _, ty) in enumerate(ovs) if ty not in NO_SFX and ty not in SFX_MAP]
    for m in ov_sfx:
        ty = ovs[m][3]
        sf = SFX_PHRASE if ty == "phrase" else SFX_LIST       # the "lower" dung tieng cua the danh sach
        if os.path.exists(sf):
            inputs += ["-i", sf]
        else:                                                 # kho thieu file -> tieng im, khong dung ca ban dung
            print("  CANH BAO: thieu %s -> bo tieng the" % os.path.basename(sf), flush=True)
            inputs += ["-f", "lavfi", "-t", "1", "-i", "anullsrc=r=48000:cl=stereo"]

    nseg = len(segs)
    # fps=30 sau setpts: ffmpeg 7 bo toc do khung qua setpts -> xfade bao "rate 1/0" neu thieu
    p = ["[%d:v]setpts=PTS-STARTPTS,fps=30[t%d]" % (k + 1, k) for k in range(nseg)]

    cur, acc = "t0", segs[0][1]
    for j in range(nseg - 1):
        p.append("[%s][t%d]xfade=transition=fade:duration=%.3f:offset=%.3f[x%d]"
                 % (cur, j + 1, D[j], acc - D[j], j))
        acc = acc + segs[j + 1][1] - D[j]
        cur = "x%d" % j

    p.append("[%s]setpts=PTS/%.4f[base]" % (cur, SPEED))
    cur = "base"

    total_out = sum(b - a for a, b in keeps) / SPEED
    if ZOOM_MODE == "punch":
        cut_times, acc_k = [], 0.0
        for a_k, b_k in keeps[:-1]:
            acc_k += (b_k - a_k) / SPEED
            cut_times.append(acc_k)
        zw = punch_windows(cut_times, brolls, total_out)
    else:
        zw = zoom_windows(overlays, brolls, total_out)
    ze = zoom_expr(zw, punch=ZOOM_MODE == "punch")
    if ze:
        p.append("[%s]fps=30,zoompan=z='%s':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                 "d=1:s=%dx%d:fps=30,setsar=1[zm]" % (cur, ze, cfg.FW, cfg.FH))
        cur = "zm"

    sitems, S, H, F, swins = strip_items(n)
    if sitems:
        en = cong("between(t,%.3f,%.3f)" % w for w in swins)
        p.append("[%s]split=2[sxa][sxb];[sxb]crop=1080:%d:0:0,pad=1080:1920:0:%d:black[sxs];"
                 "[sxa][sxs]overlay=0:0:enable='%s'[sx]" % (cur, 1920 - S, S, en))
        cur = "sx"
        for k, (f, a, e, ss, _, fy, hdr) in enumerate(sitems):
            dur = e - a
            idx = inputs.count("-i")
            if f.lower().endswith(IMG_EXT):
                inputs += ["-loop", "1", "-framerate", "30", "-t", "%.3f" % (dur + 0.1), "-i", f]
            else:
                inputs += ["-ss", "%.3f" % ss, "-t", "%.3f" % (dur + 0.1), "-i", f]
            # vao bang zoom-blur: 130% -> 100% trong STRIP_ZOOM_F khung, mo trong luc phong
            p.append(("[%d:v]" % idx) + (TONEMAP if hdr else "") +
                     ("scale=1080:%d:force_original_aspect_ratio=increase,crop=1080:%d:(iw-1080)/2:(ih-%d)*%.2f,setsar=1,fps=30,"
                      "zoompan=z='if(lt(on,%d),1.3-0.3*on/%d,1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                      "d=1:s=1080x%d:fps=30,boxblur=6:1:enable='lt(t,%.3f)',"
                      "tpad=stop_mode=clone:stop_duration=%.3f,trim=0:%.3f,"
                      "format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(Y,%d),255,255*(%d-Y)/%d)',"
                      "setpts=PTS-STARTPTS+%.3f/TB[st%d]"
                      % (H, H, H, fy, STRIP_ZOOM_F, STRIP_ZOOM_F, H, (STRIP_ZOOM_F - 1) / FPS,
                         dur, dur, H - F, H, F, a, k)))
            p.append("[%s][st%d]overlay=0:0:eof_action=pass:enable='between(t,%.3f,%.3f)'[so%d]"
                     % (cur, k, a, e, k))
            cur = "so%d" % k
        for _, st_, du_, ty_ in ovs:
            if any(st_ < y and x < st_ + du_ for x, y in swins):
                print("  CANH BAO: the %s %.2f-%.2f trung dai boi canh -> doi the ra ngoai dai" % (ty_, st_, st_ + du_),
                      flush=True)

    for m, (f, st, target, factor) in enumerate(brolls):
        idx = 1 + nseg + m
        if BR_TRANS == "zoomblur":
            p.append("[%d:v]scale=%d:%d:force_original_aspect_ratio=increase,"
                     "crop=%d:%d,setsar=1,fps=30,setpts=(PTS-STARTPTS)*%.5f,trim=0:%.3f,"
                     "zoompan=z='if(lt(on,3),1.3-0.1*on,1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                     "d=1:s=%dx%d:fps=30,boxblur=8:1:enable='lt(t,0.1)',setpts=PTS+%.3f/TB[b%d]"
                     % (idx, cfg.FW, cfg.FH, cfg.FW, cfg.FH, factor, target, cfg.FW, cfg.FH, st, m))
            p.append("[%s][b%d]overlay=0:0:eof_action=pass:enable='between(t,%.3f,%.3f)'[ob%d]"
                     % (cur, m, st, st + target, m))
            cur = "ob%d" % m
            continue
        p.append(("[%d:v]scale={0}:{1}:force_original_aspect_ratio=increase,".format(cfg.FW, cfg.FH) +
                  "crop={0}:{1},setsar=1,fps=30,setpts=(PTS-STARTPTS)*%.5f,".format(cfg.FW, cfg.FH) +
                  "trim=0:%.3f,format=yuva420p,fade=t=in:st=0:d=%.2f:alpha=1,"
                  "fade=t=out:st=%.3f:d=%.2f:alpha=1,setpts=PTS+%.3f/TB[b%d]")
                 % (idx, factor, target, BR_XF, max(0.0, target - BR_XF),
                    BR_XF, st, m))
        en = st + target
        # truot vao tu phai, truot ra sang trai
        xexpr = ("if(lt(t,%.3f), (1-(t-%.3f)/%.3f)*W, "
                 "if(gt(t,%.3f), -((t-%.3f)/%.3f)*W, 0))"
                 % (st + BR_SLIDE, st, BR_SLIDE,
                    en - BR_SLIDE, en - BR_SLIDE, BR_SLIDE))
        p.append("[%s][b%d]overlay=x='%s':y=0:eof_action=pass:"
                 "enable='between(t,%.3f,%.3f)'[ob%d]"
                 % (cur, m, xexpr, st, en, m))
        cur = "ob%d" % m

    for m, (f, st, dur, ty) in enumerate(ovs):
        idx = 1 + nseg + len(brolls) + m
        if cfg.NGANG and ty == "title":      # the ve tren khung doc -> cat vung the, thu nho, dat giua duoi
            tf, tx, ty_ = cfg.title_place()
            p.append("[%d:v]format=yuva444p10le,%s,setpts=PTS-STARTPTS+%.3f/TB[g%d]" % (idx, tf, st, m))
            ox, oy = tx, ty_
        else:
            p.append("[%d:v]format=yuva444p10le,setpts=PTS-STARTPTS+%.3f/TB[g%d]"
                     % (idx, st, m))
            ox, oy = 0, 0
        p.append("[%s][g%d]overlay=%d:%d:eof_action=pass:"
                 "enable='between(t,%.3f,%.3f)'[og%d]"
                 % (cur, m, ox, oy, st, st + dur, m))
        cur = "og%d" % m

    ass = "v%d.ass" % n
    mutes = [(float(o["t"]), float(o["t"]) + float(o["dur"])) for o in overlays
             if o.get("type") in MUTE_SUB and o.get("mute_sub", True)]
    if mutes:                     # bang ten bac si nam o dai phu de -> tat phu de trong luc do
        keep = []
        for L in open(W + "/" + ass, encoding="utf-8").read().split("\n"):
            if L.startswith("Dialogue"):
                pp = L.split(",", 9)
                a_, b_ = ass_t(pp[1]), ass_t(pp[2])
                if any(a_ < y and x < b_ for x, y in mutes):
                    continue
            keep.append(L)
        ass = "v%d.final.ass" % n
        open(W + "/" + ass, "w", encoding="utf-8", newline="").write("\n".join(keep))
    cov = "%s/clip%d.jpg" % (cfg.OUT_THUMB, n)
    # Ảnh bìa là khung hình ở cuối câu mở đầu (~giây 2,7): chèn vào 3 khung đầu thì hình + tiêu đề chớp lên rồi nhảy ngược về đầu câu,
    # người xem thấy như bị lặp (người dùng 30/12/2026, MVI_4106). Mặc định KHÔNG chèn nữa; ảnh vẫn nằm ở giao/thumb để chọn làm bìa lúc đăng.
    use_cov = bool(cfg.C.get("bia_vao_video", may.cai_dat().get("bia_vao_video", False))) and os.path.exists(cov) and not cfg.VUONG
    vout = "vs" if use_cov else "v"
    dly = int(AV_DELAY.get(str(n), 0))
    gan_sub = "null" if tho else "ass=%s%s" % (ass, may.phong_cho_lo(W))
    if dly < 0:
        # hinh dang di truoc -> keo hinh cham lai bang cach chen frame dau
        p.append("[%s]tpad=start_mode=clone:start_duration=%.3f,"
                 "%s[%s]" % (cur, -dly / 1000.0, gan_sub, vout))
    else:
        p.append("[%s]%s[%s]" % (cur, gan_sub, vout))
    if use_cov:
        idx = inputs.count("-i")
        inputs += ["-loop", "1", "-framerate", "30", "-t", "%.3f" % COVER_DUR, "-i", cov]
        p.append(("[%d:v]scale={0}:{1}:force_original_aspect_ratio=increase,crop={0}:{1},setsar=1,format=yuv420p[cov];".format(cfg.FW, cfg.FH) +
                  "[vs][cov]overlay=0:0:eof_action=pass:enable='lt(t,%.3f)'[v]") % (idx, COVER_DUR))

    p.append("[v]%s[vhd]" % cfg.MAU_HD)                     # chuẩn màu HD: video thật giống ảnh "Xem thử"
    sel = cong("between(t,%.3f,%.3f)" % (a, b) for a, b in keeps)
    vg, vin = voice_gain(n)
    # asetpts=PTS-STARTPTS: ep moc am thanh ve 0 = dung moc cua ban phien am.
    # Co file ffmpeg giu nguyen offset trong container -> aselect cat lech ca 0.8s.
    # micro chi vao mot kenh -> dua kenh do ra ca hai tai (kenh_mic.py)
    # asetnsamples=64: aselect giu/bo theo KHUNG am thanh (AAC 1024 mau = 21 ms) -> moi mep lech ngau nhien ±10 ms,
    # 19 mep cong don thanh tieng troi +45 ms cuoi clip (clip 3 lo test-0310). Chia khung 64 mau -> chinh xac 1,3 ms.
    p.append("[0:a]%sasetpts=PTS-STARTPTS,asetnsamples=n=64:p=0,aselect='%s',asetpts=N/SR/TB,atempo=%.4f,%svolume=%.2fdB,%s,"
             "asplit=2[voice][vkey]" % (kenh_mic.pan_filter(src), sel, SPEED, DENOISE.get(n, ""), vg,
                                        VOICE_FX if vg >= LOUD_SRC_DB else VOICE_FX_LOUD))

    mi = 1 + nseg + len(brolls) + len(ovs)
    total = sum(b - a for a, b in keeps) / SPEED
    p.append("[%d:a]atrim=0:%.3f,asetpts=N/SR/TB,volume=%.1fdB,"
             "afade=t=in:st=0:d=%.2f,afade=t=out:st=%.3f:d=%.2f[mraw]"
             % (mi, total, MUSIC_DB, FADE_IN, max(0.0, total - FADE_OUT), FADE_OUT))
    p.append("[mraw]aresample=48000[mr48];[vkey]aresample=48000[vk48];"
             "[mr48][vk48]%s[mus]" % DUCK)

    mixin = ["[voice]", "[mus]"]
    for j, m in enumerate(ov_sfx):
        f, st, dur, ty = ovs[m]
        si = mi + 1 + j
        ms = int(max(0.0, st - SFX_LEAD) * 1000)
        gain = SFX_DB - (SFX_NORM.get(ty, SFX_NORM["list"]) + 20.0)   # dua ve cung muc roi ha
        tr = SFX_TRIM.get(ty, SFX_TRIM["list"])
        p.append("[%d:a]aresample=48000,atrim=0:%.2f,asetpts=N/SR/TB,"
                 "afade=t=out:st=%.2f:d=0.12,volume=%.1fdB,adelay=%d|%d[s%d]"
                 % (si, tr, tr - 0.12, gain, ms, ms, m))
        mixin.append("[s%d]" % m)
    for k, (f, a, e, ss, sf, _, _h) in enumerate(sitems):
        if tho or not sf or not os.path.exists(sf):
            continue
        idx = inputs.count("-i")
        inputs += ["-i", sf]
        ms = int(max(0.0, a - 0.03) * 1000)
        p.append("[%d:a]aresample=48000,asetpts=N/SR/TB,volume=%.1fdB,adelay=%d|%d[ss%d]"
                 % (idx, STRIP_SFX_LUFS - file_lufs(sf), ms, ms, k))
        mixin.append("[ss%d]" % k)
    for k, (sf, at, lufs) in enumerate([] if tho else mapped_sfx(overlays, brolls)):
        idx = inputs.count("-i")
        inputs += ["-i", sf]
        ms = int(max(0.0, at) * 1000)
        p.append("[%d:a]aresample=48000,asetpts=N/SR/TB,volume=%.1fdB,adelay=%d|%d[sm%d]"
                 % (idx, lufs - file_lufs(sf), ms, ms, k))
        mixin.append("[sm%d]" % k)

    p.append("%samix=inputs=%d:duration=first:dropout_transition=0:normalize=0,"
             "adelay=%d|%d:all=1,"
             "loudnorm=I=-14:TP=-1.5:LRA=11[a]"
             % ("".join(mixin), len(mixin), max(0, dly), max(0, dly)))

    os.makedirs(W + "/final", exist_ok=True)
    dst = "%s/final/clip%d.mp4" % (W, n)
    cmd = (["ffmpeg", "-v", "error"] + inputs +
           ["-filter_complex", ";".join(p), "-map", "[vhd]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "16" if cfg.VUONG else "21",   # vuông: bản ngang còn nén thêm một lần ở vuong.py
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "30"] + cfg.NHAN_HD +
           ["-map_metadata", "-1", "-metadata", "comment=",   # 19/12/2026: video gốc là bản đã dựng (clip1–9) mang dấu "music_bed" -> music_bed.py tưởng đã ghép nhạc
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            "-y", dst])
    ma = subprocess.run(cmd, cwd=W).returncode
    if ma:   # không in lại cả câu lệnh (dài hàng chục nghìn ký tự): nó đẩy dòng lỗi thật của ffmpeg ra khỏi phần app hiển thị
        sys.exit("LOI ffmpeg khi xuat clip%d (ma %d) — dong loi cua ffmpeg nam ngay phia tren" % (n, ma))
    print("clip%d: %d doan | %d b-roll | %d text | %d anh dai tren | %d lan phong | giong %.1f LUFS (%+.1f dB) | bu offset %.3fs -> %s"
          % (n, nseg, len(brolls), len(ovs), len(sitems), len(zw), vin, vg, aoff, os.path.basename(dst)),
          flush=True)


if __name__ == "__main__":
    for a in (sys.argv[1:] or [str(i) for i in range(1, cfg.NCLIPS + 1)]):
        build(int(a))
