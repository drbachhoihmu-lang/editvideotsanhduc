# -*- coding: utf-8 -*-
"""Ô "Claude làm" — Claude dựng bản hoàn chỉnh từ bản thô.

Bản thô (giao/final/clipN.mp4) + phụ đề kiểu kênh (lam-viec/vN.ass) + lớp hiệu ứng Remotion (remotion/src/claude) + tiếng
→ giao/claude/clipN.mp4, một lần nén, giữ 30 khung/giây và độ dài.
30/12/2026 người dùng chê bản đầu "cảnh xuất hiện không có tiếng, remotion thưa thớt đơn giản": nay CẢNH NÀO VÀO CŨNG CÓ TIẾNG
(giờ lấy ở kiemtra/moc_canh_cN.json) và chuyển cảnh, cứ 4-6 giây có một hiệu ứng, thay kiểu liên tục.

Dùng:  python scripts/claude_dung.py <thư mục video> <n> <the.json> [--ra <file khác>] [--chi-lop]
the.json = {"canh": [["nhãn cảnh", "icon"], …đúng thứ tự cảnh trong moc_canh…], "the": [thẻ, …]}
Mỗi thẻ: "t" giây ước chừng, "khi" (nên có) mấy chữ thạc sĩ nói — máy dò đúng giây trong phụ đề quanh t; "dai" giây; "kieu":
  buoc      {"so":1,"tong":3,"chu","icon"}         bước / nguyên nhân thứ mấy
  y         {"chu","icon"}                          một ý
  canh_bao  {"chu"[,"icon"]}                        dấu hiệu cần đi khám
  dung_sai  {"sai","dung"[,"tre":1.2]}              nên / không nên (mỗi vế <= 26 chữ cái)
  noi       {"a":[icon,chữ],"b":[icon,chữ][,"vong":true]}   hai thứ gắn với nhau; vong = vòng luẩn quẩn
  day       {"muc":[[icon,chữ,"khi"],…]}            2-4 biểu tượng hiện lần lượt đúng lúc nói
  so        {"so":"1–2","duoi":"phút","nhan"}       con số
  dan       {"chu":"dòng 1|dòng 2","icon","ben":"trai"|"phai"[,"do":true]}  nhãn cạnh đầu, chỉ khi thạc sĩ đang ngồi nói
  binh_luan {"go":".","chu"}                        ô bình luận tự gõ
  follow / like
icon: xem tên ở remotion/src/claude/Icon.tsx.
"""
import hashlib, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import may      # noqa: E402
import phu_de_sach   # noqa: E402
import vnwrap   # noqa: E402


def nhe_may():
    """Chừa máy cho người dùng (30/12/2026 bị báo CPU 100 %): ưu tiên thấp, chỉ dùng khoảng 60 % số luồng; tiến trình con theo luôn."""
    if os.name != "nt":
        os.nice(10)                                        # Mac không ghim được số luồng, chỉ hạ ưu tiên
        return
    import ctypes
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)
    n = max(2, int((os.cpu_count() or 4) * 0.6))
    k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t((1 << n) - 1))


T0 = time.time()
nhe_may()
GOC = os.path.dirname(HERE)
L = os.path.abspath(sys.argv[1]).replace("\\", "/")
N = str(sys.argv[2])
KB = json.load(open(sys.argv[3], encoding="utf-8"))
W = L + "/lam-viec"
C = json.load(open(W + "/config.json", encoding="utf-8"))
GIAO = C.get("deliver") or L + "/giao"
SRC = "%s/final/clip%s.mp4" % (GIAO, N)
OUT = os.path.abspath(sys.argv[sys.argv.index("--ra") + 1]) if "--ra" in sys.argv else "%s/claude/clip%s.mp4" % (GIAO, N)
RM = C.get("remotion") or GOC + "/remotion"
SF = (C.get("sfx_dir") or GOC + "/sfx-anhduc") + "/"
OV = W + "/claude_ov"
os.makedirs(OV, exist_ok=True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
DAI = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout)
moc = json.load(open("%s/kiemtra/moc_canh_c%s.json" % (W, N), encoding="utf-8"))

# ---- phụ đề: dọn chữ; bỏ dòng nằm trong thẻ máy đã đặt ở chỗ phụ đề
gio = phu_de_sach.gio
dong, ghi = phu_de_sach.sach(open("%s/v%s.ass" % (W, N), encoding="utf-8-sig").read().split("\n"), SRC)
for g in ghi:
    print("  phụ đề:", g, flush=True)
che = [(x["bat_dau"], x["het"]) for x in moc["the"] if x.get("che_phu_de")]
tu, giu = [], []                                             # tu = [(chữ, giây)] để dò "khi"
for ln in dong:
    if ln.startswith("Dialogue:"):
        p = ln.split(",", 9); a, b = gio(p[1]), gio(p[2])
        w = next((y for y in p[9].split(" ") if phu_de_sach.VANG in y), "")
        if w:
            tu.append((phu_de_sach.tok(w), a))
        if any(a < e and b > s for s, e in che):
            continue
    giu.append(ln)
ASS = "v%s.claude.ass" % N
open(W + "/" + ASS, "w", encoding="utf-8").write("\n".join(giu))


def do_khi(cau, t):
    """Giây thạc sĩ bắt đầu nói cụm chữ, gần t nhất (trong 8 s)."""
    k = [phu_de_sach.tok(x) for x in cau.split()]
    co = [tu[i][1] for i in range(len(tu) - len(k) + 1) if [x[0] for x in tu[i:i + len(k)]] == k and abs(tu[i][1] - t) <= 8]
    if not co:
        sys.exit("Không thấy cụm '%s' quanh %.1f s" % (cau, t))
    return min(co, key=lambda x: abs(x - t))


from PIL import ImageFont    # noqa: E402
_phong = {}


def rong_chu(s, co):
    """Bề ngang thật (px) của chữ Montserrat ExtraBold."""
    if co not in _phong:
        _phong[co] = ImageFont.truetype(GOC + "/fonts/Montserrat-ExtraBold.ttf", co)
    return _phong[co].getlength(s)


def vua(chu, px, cac_co):
    """Ngắt tối đa 2 dòng, cỡ to nhất mà mọi dòng đo thật đều <= px. "|" trong chữ = chỗ ngắt Claude chọn; không có thì ưu tiên sau dấu phẩy."""
    for co in cac_co:
        if "|" in chu:
            d = [x.strip() for x in chu.split("|")]
            if all(rong_chu(x, co) <= px for x in d):
                return d, co
            continue
        ds = [[chu]] if rong_chu(chu, co) <= px else []
        for m in re.finditer(r"[,:] ", chu):
            d = [chu[:m.end()].strip(), chu[m.end():]]
            if 0.4 < rong_chu(d[0], co) / rong_chu(d[1], co) < 2.5:
                ds.append(d)
        ds.append(vnwrap.wrap(chu, px * 1.25, co))
        w = chu.split(" ")
        ds += [[" ".join(w[:i]), " ".join(w[i:])] for i in sorted(range(1, len(w)), key=lambda i: abs(rong_chu(" ".join(w[:i]), co) - rong_chu(" ".join(w[i:]), co)))[:2]]
        for d in ds:
            if len(d) <= 2 and all(rong_chu(x, co) <= px for x in d):
                return d, co
    sys.exit("Chữ quá dài cho thẻ: " + chu)


# ---- thẻ
TREN = {"buoc", "y", "canh_bao", "dung_sai", "noi", "day", "so"}
canh = moc["canh"]
the, tieng = [], []                                          # tieng = [(file, giây, đỉnh dBFS)]
for i, c in enumerate(canh):
    nhan, icon = (KB["canh"][i] if i < len(KB["canh"]) else ("", "tim"))
    the.append({"kieu": "canh", "t": max(0, c["bat_dau"] - 0.2), "dai": c["het"] - c["bat_dau"] + 0.4, "dong": [nhan] if nhan else None, "icon": icon})
    tieng.append((SF + "cl_canh%d.wav" % (i % 3 + 1), c["bat_dau"] - 0.12, -13.0))
# chỉ khung tiêu đề chiếm chỗ trên; like/follow máy đã đặt sẵn nằm nửa dưới: giữ hình, thêm tiếng (MVI_4239, MVI_4246)
vung = {"tren": max([0] + [x["het"] for x in moc["the"] if x["loai"] == "title"]), "giua": 0.0}
san = [x for x in moc["the"] if x["loai"] in ("like", "follow") and x["bat_dau"] < DAI - 0.3]
ds = []
for o in KB["the"]:
    o = dict(o)
    if o.get("khi"):
        o["t"] = max(0.0, do_khi(o["khi"], o["t"]) - 0.1)
    ds.append(o)
for i, o in enumerate(sorted(ds, key=lambda x: x["t"])):
    k, t, het = o["kieu"], o["t"], o["t"] + o["dai"]
    if het > DAI:
        o["dai"] = DAI - t; het = DAI
    if k == "dan":
        for c in canh:                                       # sát cảnh minh hoạ: lui ra sau / rút ngắn cho khỏi đè
            if c["bat_dau"] <= t < c["het"] + 0.1 and c["het"] - t < 1.3:
                t = c["het"] + 0.12; o["t"] = t; het = max(het, t + 1.6); o["dai"] = het - t
            if t < c["bat_dau"] < het + 0.2 and c["bat_dau"] - 0.25 - t >= 1.2:
                het = c["bat_dau"] - 0.25; o["dai"] = het - t
            if t < c["het"] and het > c["bat_dau"]:
                sys.exit("Nhãn '%s' (%.1f-%.1f) đè cảnh %.1f-%.1f" % (o["chu"], t, het, c["bat_dau"], c["het"]))
        o["dong"] = o["chu"].split("|"); o["co"] = min(40, int(40 * 246 / max(rong_chu(x, 40) for x in o["dong"]))); tieng.append((SF + "cl_bup2.wav", t + 0.03, -24.0))
    else:
        v = "tren" if k in TREN else "giua"
        if t < vung[v] - 0.02:
            sys.exit("Thẻ %s %s lúc %.2f chồng thẻ trước (hết %.2f)" % (k, o.get("chu", ""), t, vung[v]))
        if v == "giua" and any(t < x["het"] and het > x["bat_dau"] for x in san):
            sys.exit("Thẻ %s lúc %.2f đè hình like/follow máy đã đặt sẵn" % (k, t))
        vung[v] = het
    rong = {"buoc": 640 if o.get("icon") else 770, "y": 770, "canh_bao": 750}.get(k)
    if rong:
        o["dong"], o["co"] = vua(o["chu"], rong, (62, 58, 54, 50, 46, 42))
    if k == "buoc":
        tieng.append((SF + "cl_buoc.wav", t + 0.08, -17.0))
    elif k == "canh_bao":
        tieng.append((SF + "cl_canh_bao.wav", t + 0.08, -17.0))
    elif k in ("y", "noi", "so"):
        if k == "so" and rong_chu(o.get("nhan", ""), 46) > 714:   # khung tối đa 1000 px, trừ lề và hình
            sys.exit("Thẻ số lúc %.2f: dòng “%s” dài quá khung, viết ngắn lại" % (t, o["nhan"]))
        tieng.append((SF + "cl_bup.wav", t + 0.03, -18.0))
    elif k == "dung_sai":
        o["co"] = min(52, int(52 * 800 / max(rong_chu(o["sai"], 52), rong_chu(o["dung"], 52))))
        tieng += [(SF + "cl_bup.wav", t + 0.12, -18.0), (SF + "cl_dung.wav", t + 0.2 + float(o.get("tre", 1.2)), -18.0)]
    elif k == "day":
        muc = []
        for ic, chu, khi in o["muc"]:
            s = max(0.1, do_khi(khi, t + 2) - 0.1 - t) if isinstance(khi, str) else khi
            muc.append([ic, chu, round(s, 2)]); tieng.append((SF + "cl_bup2.wav", t + s, -19.0))
        o["muc"] = muc
    elif k == "binh_luan":
        o["dong"] = [o["chu"]]
        tieng += [(SF + "cl_bup.wav", t + 0.03, -18.0), (SF + "cl_go.wav", t + 0.75, -22.0), (SF + "cl_gui.wav", t + 2.1, -17.0)]
    elif k in ("follow", "like"):
        tieng.append((SF + ("click_follow.wav" if k == "follow" else "ting_like.wav"), t + (0.9 if k == "follow" else 0), -14.0))
    the.append(o)
    print("  %6.2f %-9s %s" % (t, k, o.get("chu") or o.get("sai") or o.get("nhan") or ""), flush=True)
tieng += [(SF + ("click_follow.wav" if x["loai"] == "follow" else "ting_like.wav"), x["bat_dau"], -14.0) for x in san]
canh_t = [x[1] for x in tieng[:len(canh)]]                   # tiếng thẻ sát tiếng vào cảnh thì nhường tiếng cảnh
tieng = tieng[:len(canh)] + [x for x in tieng[len(canh):] if all(abs(x[1] - c) > 0.45 for c in canh_t)]

props = {"durationSec": DAI, "the": the}
json.dump(props, open(OV + "/lop.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if "--chi-lop" in sys.argv:
    sys.exit(0)
van = json.dumps(props, sort_keys=True) + "".join(open("%s/src/claude/%s" % (RM, f), encoding="utf-8").read() for f in ("Lop.tsx", "Icon.tsx"))
ma = hashlib.md5(van.encode()).hexdigest(); MOV = OV + "/lop.mov"
if not (os.path.exists(MOV) and os.path.exists(OV + "/lop.ma") and open(OV + "/lop.ma").read() == ma):
    if os.path.exists(OV + "/lop.ma"):
        os.remove(OV + "/lop.ma")
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "ClaudeLop", MOV, "--codec=prores", "--prores-profile=4444",
                    "--pixel-format=yuva444p10le", "--image-format=png", "--concurrency=%d" % max(2, int((os.cpu_count() or 4) * 0.5)),
                    "--log=error", "--props=" + OV + "/lop.json"], cwd=RM, check=True, shell=(os.name == "nt"))
    open(OV + "/lop.ma", "w").write(ma)
print("  lớp hiệu ứng xong (%.0f s)" % (time.time() - T0), flush=True)

# ---- ghép
_dinh = {}


def dinh(p):
    if p not in _dinh:
        err = subprocess.run(["ffmpeg", "-nostats", "-i", p, "-af", "volumedetect", "-f", "null", "-"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        _dinh[p] = float(re.findall(r"max_volume: (-?[\d.]+) dB", err)[-1])
    return _dinh[p]


try:
    fonts = os.path.relpath(GOC + "/fonts", W).replace("\\", "/")   # ffmpeg hiểu sai dấu ":" của ổ đĩa nên phải dùng đường dẫn tương đối
except ValueError:                                         # dữ liệu nằm ở ổ khác với app: chép phông sang cạnh video
    shutil.copytree(GOC + "/fonts", OV + "/phong", dirs_exist_ok=True); fonts = "claude_ov/phong"
# bản thô có chèn 3 khung ảnh bìa ở đầu (bia_vao_video) thì giữ nguyên 0,1 s đó
BIA = 0.1 if C.get("bia_vao_video", may.cai_dat().get("bia_vao_video", False)) else 0.0
inp = ["-i", SRC, "-i", MOV]
f = ["[0:v]split[v0][vc]", "[v0][1:v]overlay=0:0:eof_action=pass[s0]", "[s0]ass=%s:fontsdir=%s[s1]" % (ASS, fonts),
     "[s1][vc]overlay=0:0:enable='lt(t,%.3f)',setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709[v]" % BIA]
mix = ["[0:a]"]
for j, (sf, t, db) in enumerate(tieng):
    inp += ["-i", sf]
    ms = int(max(0.0, t) * 1000)
    f.append("[%d:a]aresample=48000,volume=%.1fdB,adelay=%d|%d[t%d]" % (j + 2, db - dinh(sf), ms, ms, j))
    mix.append("[t%d]" % j)
f.append("%samix=inputs=%d:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.89:level=false[a]" % ("".join(mix), len(mix)))


TAM = OUT[:-4] + ".dang-lam.mp4"                           # nén xong mới đổi tên: ứng dụng thấy file là cho xem ngay, không được thấy file dở


def nen(ma_hoa):
    return subprocess.run(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]"] + ma_hoa +
                          ["-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "30",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                           "-map_metadata", "-1", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", TAM], cwd=W).returncode


# nén bằng card đồ hoạ cho nhẹ CPU; máy không có thì x264
r = nen(["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "26", "-b:v", "0", "-spatial-aq", "1", "-bf", "3"])
if r:
    r = nen(["-c:v", "libx264", "-preset", "medium", "-crf", "20"])
if r:
    sys.exit("LOI ffmpeg (ma %d)" % r)
for lan in range(30):                                      # đang mở xem bản cũ trong ứng dụng thì chờ
    try:
        os.replace(TAM, OUT); break
    except PermissionError:
        time.sleep(1)
else:
    sys.exit("LOI: không thay được %s (đang mở xem?) — bản mới ở %s" % (OUT, TAM))
print("xong (%.0f s): %d cảnh, %d thẻ, %d tiếng -> %s" % (time.time() - T0, len(canh), len(the) - len(canh), len(tieng), OUT), flush=True)
