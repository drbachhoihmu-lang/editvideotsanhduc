# -*- coding: utf-8 -*-
"""Cut dead space + filler, remap word timings, emit .ass karaoke subs + ffmpeg cut expr."""
import json, sys, os, re, unicodedata

SPEED      = 1.10   # tăng tốc phát  (ghi đè bởi config.json "speed" — phải cùng số với final.py)
PAD_HEAD   = 0.12   # giữ lại trước khi nói
PAD_TAIL   = 0.22   # giữ lại sau khi nói (tránh cụt đuôi câu)
MAX_GAP    = 0.55   # khoảng lặng dài hơn mức này thì cắt bớt
MIN_KEEP   = 0.30   # đoạn giữ ngắn hơn thì bỏ
# Mép cắt theo năng lượng (refine_keeps): từ mốc Whisper (± PAD) chỉ nới RA NGOÀI khi còn tiếng nói thật
# (db > STRONG = đỉnh − 18 dB), tối đa EDGE_REACH, không vượt qua mép đoạn kề. Không bao giờ cắt vào trong mốc
# Whisper: phụ âm mềm đầu từ ("V" của "Và", "H" của "Hôm") chỉ −30 dB, thấp hơn cả tiếng thở lúc nghỉ (−24…−29 dB
# với mic thu to, lô MVI_3485) — dò theo năng lượng không phân biệt được, chỉ Whisper biết đó là đầu từ.
# Bản cũ nới theo ngưỡng "soft" (đỉnh − 38) nên tiếng thở/tiếng phòng cũng được giữ, khoảng nghỉ 1,2-1,4 s còn nguyên.
EDGE_HEAD  = 0.08   # chừa thêm trước tiếng đầu tiên (khi phải nới)
EDGE_TAIL  = 0.14   # chừa thêm sau tiếng cuối (khi phải nới)
EDGE_REACH = 0.9    # tối đa nới ra trước/sau mỗi đoạn
STRONG_DB  = 18.0   # ngưỡng tiếng nói thật = đỉnh (p95) − STRONG_DB
NOI        = 0.0    # > 0: nghỉ còn lại ở mỗi chỗ nối (config "cut": {"noi": 0.6}) — xem noi_nghi(); 0 = cách cũ
EDGE_SAFE  = 0.06   # mép còn tiếng to (> đỉnh − 20 dB) thì lùi thêm chừng này (kiểm chứng 03/10/2026)


def _load_params(batch_dir):
    """config.json của lô: "speed" (bắt buộc cùng final.py) và "cut" {max_gap, pad_head, pad_tail, min_keep,
    edge_head, edge_tail, edge_reach} — kiểu Anh Đức đặt chặt hơn (newbatch.py --kieu anhduc)."""
    global SPEED, PAD_HEAD, PAD_TAIL, MAX_GAP, MIN_KEEP, EDGE_HEAD, EDGE_TAIL, EDGE_REACH, NOI
    cp = os.path.join(batch_dir, "config.json")
    if not os.path.exists(cp):
        return
    c = json.load(open(cp, encoding="utf-8"))
    SPEED = float(c.get("speed", SPEED))
    cut = c.get("cut", {})
    PAD_HEAD = float(cut.get("pad_head", PAD_HEAD)); PAD_TAIL = float(cut.get("pad_tail", PAD_TAIL))
    MAX_GAP = float(cut.get("max_gap", MAX_GAP)); MIN_KEEP = float(cut.get("min_keep", MIN_KEEP))
    EDGE_HEAD = float(cut.get("edge_head", EDGE_HEAD)); EDGE_TAIL = float(cut.get("edge_tail", EDGE_TAIL))
    EDGE_REACH = float(cut.get("edge_reach", EDGE_REACH)); NOI = float(cut.get("noi", NOI))


_load_params(os.environ.get("DSV_BATCH") or os.getcwd())   # srt.py/subcheck.py import remap() -> cần đúng SPEED


# Âm tiết hay là nửa đầu của từ ghép -> không nên kết thúc dòng ở đây
BINDERS = set("""có sẽ đã đang vẫn cũng rất không chưa phải nên cần được bị
là thì mà và với của cho để khi nếu dù vì do trong ngoài trên dưới theo
một những các này kia đó mỗi cả mọi tất hay hoặc nhưng còn chỉ vừa mới
cơ tương bình huyết mạch tuần điều tái chẩn đột thói sai con thước cảm
nguy hiệu tác thần triệu phương mục kiểm tiểu định tình trạng
thăng cầu gập duỗi chấn dấu khớp vận chức khả hoạt biên sức bàn cổ
quãng phản chuỗi ánh chuyên nhiệm nỗi bóng giới lập hỗ méo chóng thị
đầu bắt kế liều đánh loại cấp khẩn nghiêm tổn bối hoàn lạo trơn dựng
yên giày lối tốc ổn mốc phẳng biến sưng hệ gợi sinh mô phổ quy kết
tưởng đôi bảo tự-tin nhịp hụt trụ vịn
trào dạ thực ung viêm tiêu nóng lồng tế barrett ợ đau dịch vi hơi
âm nuốt dân phác phục cá lâu mạn trực kê đúng bệnh gần cam chất quan đơn""".split())

FILLERS = {"à","ừ","ờ","ơ","ừm","ầy","ơ kìa","thì","ừ thì"}

def norm(w):
    return re.sub(r"[^\w\s]", "", w.strip().lower(), flags=re.UNICODE)

def build_keeps(segments, duration):
    """Trả về list (start,end) giữ lại, dựa trên word timestamps."""
    words = []
    for s in segments:
        if s["words"]:
            words.extend(s["words"])
        else:
            words.append({"w": s["text"], "s": s["start"], "e": s["end"]})
    if not words:
        return [(0.0, duration)], words

    keeps = []
    cur_s = max(0.0, words[0]["s"] - PAD_HEAD)
    prev_e = words[0]["e"]
    for w in words[1:]:
        gap = w["s"] - prev_e
        if gap > MAX_GAP:
            keeps.append((cur_s, min(duration, prev_e + PAD_TAIL)))
            cur_s = max(0.0, w["s"] - PAD_HEAD)
        prev_e = max(prev_e, w["e"])
    keeps.append((cur_s, min(duration, prev_e + PAD_TAIL)))

    keeps = [(a, b) for a, b in keeps if b - a >= MIN_KEEP]
    # gộp các đoạn kề nhau
    merged = [list(keeps[0])]
    for a, b in keeps[1:]:
        if a - merged[-1][1] < 0.05:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    return [tuple(x) for x in merged], words

# ---- tinh chinh moc cat theo nang luong am thanh that ----
# Whisper hay dat moc dau/cuoi tu lech 0.3-0.5s -> cat dinh vao am tiet dau cau
# (nghe nhu "mat tieng"). Doi chieu voi song am: moc cat chi duoc nam o cho im.
HOP = 0.02
ORPHAN_MIN = 0.30    # cum tieng ro ma Whisper bo sot, dai hon muc nay thi giu lai


def _energy(wav):
    import wave
    import numpy as np
    w = wave.open(wav)
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768
    k = int(sr * HOP)
    n = len(x) // k
    db = 20 * np.log10(np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1)) + 1e-9)
    loud = float(np.percentile(db, 95))
    floor = float(np.percentile(db, 10))   # nen on (mic khong co cong chan on thi nen cao)
    return (db, max(-58.0, loud - 38.0, floor + 6.0),
            max(-45.0, loud - 24.0, floor + 12.0))


def _load_drops(jpath):
    """drops.json: {"4": [[68.0, 76.5]]} = doan quay lai, bo han khong giu tieng."""
    d = os.path.join(os.path.dirname(os.path.abspath(jpath)), "drops.json")
    if not os.path.exists(d):
        return []
    n = "".join(c for c in os.path.basename(jpath) if c.isdigit())
    return [(float(a), float(b)) for a, b in json.load(open(d, encoding="utf-8")).get(n, [])]


def _cut_drops(keeps, drops):
    out = []
    for a, b in keeps:
        segs = [(a, b)]
        for x, y in drops:
            nxt = []
            for p, q in segs:
                if y <= p or x >= q:
                    nxt.append((p, q)); continue
                if p < x:
                    nxt.append((p, x))
                if y < q:
                    nxt.append((y, q))
            segs = nxt
        out += [(p, q) for p, q in segs if q - p >= 0.12]
    return out


def refine_keeps(keeps, wav, duration, drops=()):
    if not os.path.exists(wav):
        return keeps, 0, 0
    import numpy as np
    db, soft, clear = _energy(wav)
    strong = db > max(clear, float(np.percentile(db, 95)) - STRONG_DB)
    n = len(strong)
    fi = lambda t: min(n - 1, max(0, int(t / HOP)))
    out, moved = [], 0
    for k, (a, b) in enumerate(keeps):
        # không nới qua mép của đoạn kề (nếu không hai đoạn nối nhau = giữ nguyên khoảng nghỉ)
        lo = max(0.0, a - EDGE_REACH, (keeps[k - 1][1] + 0.05) if k else 0.0)
        hi = min(duration, b + EDGE_REACH, (keeps[k + 1][0] - 0.05) if k + 1 < len(keeps) else duration)
        i, lim = fi(a), fi(lo)
        while i > lim and strong[i - 1]:       # Whisper đặt mốc đầu muộn -> còn tiếng trước đó -> nới ra
            i -= 1
        na = max(0.0, i * HOP - EDGE_HEAD) if i < fi(a) else a
        j, lim = fi(b), fi(hi)
        while j < lim and j + 1 < n and strong[j + 1]:   # Whisper đặt mốc cuối sớm -> còn tiếng sau đó -> nới ra
            j += 1
        nb = min(duration, (j + 1) * HOP + EDGE_TAIL) if j > fi(b) else b
        # mép vẫn còn tiếng to (> đỉnh − 20 dB: đuôi nguyên âm đang ngân / phụ âm đầu) -> lùi thêm EDGE_SAFE
        loud_edge = float(np.percentile(db, 95)) - 20.0
        if db[max(0, fi(na)):fi(na) + 3].max() > loud_edge:
            na = max(lo, na - EDGE_SAFE)
        if db[max(0, fi(nb) - 3):fi(nb) + 1].max() > loud_edge:
            nb = min(hi, nb + EDGE_SAFE)
        if na < a - 0.02 or nb > b + 0.02:
            moved += 1
        out.append([min(a, na), max(b, nb)])
    # cum tieng ro nam ngoai moi doan (Whisper bo sot ca cum) -> giu lai
    t = np.arange(n) * HOP
    inside = np.zeros(n, bool)
    for a, b in out:
        inside |= (t >= a) & (t <= b)
    for x, y in drops:            # doan da bo thi dung nhat lai
        inside |= (t >= x) & (t <= y)
    loud = (db > max(clear, float(np.percentile(db, 95)) - STRONG_DB - 4.0)) & ~inside
    orphans, s0 = 0, None
    for i, v in enumerate(np.append(loud, False)):
        if v and s0 is None:
            s0 = i
        elif not v and s0 is not None:
            if (i - s0) * HOP >= ORPHAN_MIN:
                out.append([max(0.0, s0 * HOP - EDGE_HEAD - 0.1),
                            min(duration, i * HOP + EDGE_TAIL + 0.1)])
                orphans += 1
            s0 = None
    out.sort()
    merged = [out[0]]
    for a, b in out[1:]:
        if a <= merged[-1][1] + 0.05:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    res = _cut_drops([tuple(x) for x in merged], drops)
    return res, moved, orphans


def noi_nghi(keeps, words, wav):
    """Nhịp nghỉ thong thả (người dùng 17/12/2026: bản dựng nghe nhanh hơn gốc 14 % vì chỗ nghỉ nào cũng còn ~0,26 s).
    Ở mỗi chỗ nối hai đoạn giữ: giữa hai đoạn chỉ là lặng và nghỉ gốc <= MAX_GAP -> nối liền, giữ nguyên nhịp gốc; còn lại thì nới hai mép ra
    phần LẶNG THẬT cho tới khi nghỉ còn NOI giây. Không bao giờ nới chạm vào tiếng nói hay chữ đã bỏ (đoạn nói lỗi vẫn mất như cũ).
    Các drop "thu lặng" của bước xem lại vì vậy không làm nhịp gấp lại được nữa."""
    if NOI <= 0 or len(keeps) < 2 or not os.path.exists(wav):
        return keeps
    import numpy as np
    db = _energy(wav)[0]
    nguong = max(-27.0, float(np.percentile(db, 10)) + 6.0)   # -27: chữ cuối câu nói nhỏ vẫn là tiếng (kiem_tu_dong.py)
    co = db > nguong
    n = len(co); fi = lambda t: min(n, max(0, int(round(t / HOP))))
    trong = lambda w: any(a - 0.02 <= w["s"] <= b + 0.02 for a, b in keeps)
    bo = [w for w in words if not trong(w)]
    def cum(x, y):                                          # các cụm có tiếng >= 0,06 s trong (x, y)
        ra, s0 = [], None
        for i in range(fi(x), fi(y) + 1):
            v = i < fi(y) and co[i]
            if v and s0 is None:
                s0 = i
            elif not v and s0 is not None:
                if (i - s0) * HOP >= 0.06:
                    ra.append((s0 * HOP, i * HOP))
                s0 = None
        return ra
    out = [list(keeps[0])]
    for c, d in keeps[1:]:
        a, b = out[-1]
        t = cum(max(a, b - 1.5), b); h = cum(c, min(d, c + 1.5))
        duoi = b - t[-1][1] if t else 0.0                   # lặng đang có ở cuối đoạn trước / đầu đoạn sau
        dau = h[0][0] - c if h else 0.0
        chan = [(x, y) for x, y in cum(b, c)] + [(w["s"], w["e"]) for w in bo if w["e"] > b and w["s"] < c]
        if not chan and duoi + dau + (c - b) <= MAX_GAP:
            out[-1][1] = d; continue
        can = NOI - duoi - dau
        if can > 0:
            cho_d = max(0.0, (min(x for x, _ in chan) - 0.08 if chan else c - 0.04) - b)
            cho_h = max(0.0, c - (max(y for _, y in chan) + 0.08 if chan else b + 0.04))
            nd = min(max(0.0, NOI * 0.6 - duoi), can, cho_d)
            nh = min(can - nd, cho_h)
            nd += min(can - nd - nh, cho_d - nd)
            if not chan and nd + nh > c - b - 0.04:
                out[-1][1] = d; continue
            out[-1][1] = b + nd; c -= nh
        out.append([c, d])
    return [tuple(x) for x in out]


def remap(t, keeps):
    """Đổi timestamp gốc -> timestamp trên bản đã cắt VÀ đã tăng tốc."""
    acc = 0.0
    for a, b in keeps:
        if t < a:
            return acc / SPEED
        if t <= b:
            return (acc + (t - a)) / SPEED
        acc += (b - a)
    return acc / SPEED

def group_cues(segments, keeps, max_words=4, max_chars=16, max_dur=2.4):
    """Gom từ thành cụm sub. KHÔNG bao giờ gộp qua ranh giới segment
    (mỗi segment của Whisper là một câu/nhịp thở riêng)."""
    cues = []
    for seg in segments:
        cur = []
        for w in (seg["words"] or []):
            # tu phai BAT DAU it nhat 0,05 s truoc mep cuoi keep: tu dau cua cau bi bo (drop bat dau ngay sau tu giu
            # cuoi) co s = mep keep + 0,02 van lot vao phu de (clip 3 lo test-0310: "THI" hien ma khong co tieng)
            if not any(a - 0.02 <= w["s"] <= b - 0.05 for a, b in keeps):
                continue
            ws, we = remap(w["s"], keeps), remap(w["e"], keeps)
            tok = w["w"].strip()
            if not tok:
                continue
            cand_chars = sum(len(x[0]) + 1 for x in cur) + len(tok)
            want_break = cur and (len(cur) >= max_words or cand_chars > max_chars
                                  or we - cur[0][1] > max_dur
                                  or ws - cur[-1][2] > 0.6)
            if want_break:
                # nửa đầu của từ ghép thì đẩy sang cụm sau, đừng để nó lẻ ở cuối dòng
                if len(cur) >= 2 and cur[-1][0].lower().strip(",.!?;:") in BINDERS:
                    carry = cur.pop()
                    cues.append(cur)
                    cur = [carry]
                else:
                    cues.append(cur); cur = []
            cur.append((tok, ws, we))
            if re.search(r"[.!?]$", tok):
                cues.append(cur); cur = []
        if cur:
            cues.append(cur)
    return [c for c in cues if c]

def ts(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"

ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: {play_x}
PlayResY: {play_y}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: KA,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,{scale_x},100,{spacing},0,1,{outline},{shadow},2,{margin_lr},{margin_lr},{margin_v},163

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

# Kieu phu de mac dinh. Lo co khoa "sub" trong config.json thi ghi de tung muc
# (kieu Anh Duc: newbatch.py --kieu anhduc, xem references/kenh-thac-si-anh-duc.md).
SUB_DEFAULT = {"font": "Segoe UI Black" if os.name == "nt" else "Be Vietnam Pro Black",  # macOS: Segoe UI khong co san
               "size": 92, "scale_x": 94, "spacing": 1.0, "outline": 10, "shadow": 0, "margin_v": 400, "margin_lr": 60,
               "hl": "#FFD628", "max_words": 4, "max_chars": 16}
BASE = r"{\c&HFFFFFF&}"     # trắng


def sub_style(jpath):
    cp = os.path.join(os.path.dirname(os.path.abspath(jpath)), "config.json")
    st = dict(SUB_DEFAULT)
    if os.path.exists(cp):
        cf = json.load(open(cp, encoding="utf-8"))
        st.update(cf.get("sub", {}))
        if cf.get("khung") == "ngang":       # video ngang 1920x1080 (cfg.NGANG)
            st.setdefault("play_x", 1920); st.setdefault("play_y", 1080)
    st.setdefault("play_x", 1080); st.setdefault("play_y", 1920)
    return st


def make_ass(cues, path, st):
    r, g, b = st["hl"].lstrip("#")[0:2], st["hl"].lstrip("#")[2:4], st["hl"].lstrip("#")[4:6]
    HL = r"{\c&H%s%s%s&}" % (b, g, r)        # ASS ghi mau theo thu tu BGR
    lines = [ASS_HEAD.format(**st)]
    for idx, c in enumerate(cues):
        toks = [w[0].upper() for w in c]
        # không để cụm này đè lên cụm kế tiếp
        nxt = cues[idx+1][0][1] if idx + 1 < len(cues) else 1e9
        for i, (tok, ws, we) in enumerate(c):
            start = ws
            if i + 1 < len(c):
                end = c[i+1][1]
            else:
                end = min(we + 0.20, nxt - 0.01)
            if end <= start:
                end = start + 0.06
            parts = [(HL if j == i else BASE) + t for j, t in enumerate(toks)]
            lines.append("Dialogue: 0,%s,%s,KA,,0,0,0,,%s"
                         % (ts(start), ts(end), " ".join(parts)))
    open(path, "w", encoding="utf-8-sig").write(chr(10).join(lines) + chr(10))

def main(jpath, assout, meta_out):
    _load_params(os.path.dirname(os.path.abspath(jpath)))
    d = json.load(open(jpath, encoding="utf-8"))
    keeps, words = build_keeps(d["segments"], d["duration"])
    wav = os.path.join(os.path.dirname(os.path.abspath(jpath)), "audio",
                       os.path.splitext(os.path.basename(jpath))[0] + ".wav")
    drops = _load_drops(jpath)
    keeps, moved, orphans = refine_keeps(keeps, wav, d["duration"], drops)
    # manh < MIN_KEEP khong chua tu nao (do drop cat de lai, chi nen phong) -> bo, tranh 2-3 jump cut trong 0,3 s
    allw = [w for s in d["segments"] for w in s["words"]]
    keeps = [(a, b) for a, b in keeps if b - a >= MIN_KEEP or any(a - 0.02 <= w["s"] <= b + 0.02 for w in allw)]
    keeps = noi_nghi(keeps, allw, wav)
    # mep ve bien khung 30 fps NGAY TAI DAY: final.py cat hinh + tieng theo moc lam tron (q), con phu de / the / khe tinh theo
    # meta -> neu meta chua lam tron thi phu de lech dan so voi tieng, cong don toi 83 ms (lo 04/10 clip 4).
    keeps = [(round(a * 30) / 30, round(b * 30) / 30) for a, b in keeps]
    keeps = [(a, b) for a, b in keeps if b > a]
    st = sub_style(jpath)
    cues = group_cues(d["segments"], keeps, max_words=st["max_words"], max_chars=st["max_chars"])
    make_ass(cues, assout, st)
    kept = sum(b - a for a, b in keeps)
    json.dump({"keeps": keeps, "orig": d["duration"], "kept": kept,
               "cuts": len(keeps) - 1, "cues": len(cues)},
              open(meta_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{os.path.basename(jpath)}: {d['duration']:.1f}s -> {kept:.1f}s | "
          f"{len(keeps)-1} cuts | {len(cues)} cues | sua {moved} moc, cuu {orphans} cum")

if __name__ == "__main__":
    main(*sys.argv[1:4])
