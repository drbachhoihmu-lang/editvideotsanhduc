# -*- coding: utf-8 -*-
"""Ghep quyet dinh bien tap cua tung clip (bt/clipN.json, do agent/nguoi viet theo GIAY NGUON) thanh cac file lo
va dung ban cat: fixes.json (gop), drops.json, fix.py + build.py tung clip, roi quy doi giay nguon -> giay ban dung
cho overlays.json (title + cta) va slots.json, viet map.json (clip b-roll + trim), TITLE-HASHTAG.txt. In thong ke tung
clip: tu/giay, khoang nghi, tu mat, tu dai (nghi tieng cuoi).

bt/clipN.json = {"fixes": {"nghe nham": "dung"}, "drops": [[a, b, "ly do"]], "title": {"text": "...", "lines": [..]?,
  "het_cau_src": giay cuoi tu cuoi cau tieu de}, "cta": [{"type": "like"|"follow", "src": giay tu dau, "dur": 3.5}],
  "slots": [{"src_a": a, "src_b": b, "clip": "057", "ly_do": "..."}] (config broll_full: chi can src_a, khe dai broll_len;
  khe co "thieu": {"ten", "tu_khoa", "mo_ta"} = dang cho canh moi: canh da nhap ve may (kiemtra/canh_cho.json + file
  <so>_TK_<TKid>.mp4) thi dung canh moi, chua co thi dung canh tam "clip", "clip" rong thi bo khe), "nhac": "<ten trong nhac/kho/prep/catalog.json>",
  "title_hashtag": "...", "bao_cao": "..."}
Dung: python ghep_bt.py [N ...]
"""
import itertools, json, os, subprocess, sys
import cfg, kho_tk, may

HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; W = cfg.W
BROLL_DIR = W + "/canh"   # cảnh minh hoạ tải từ Drive về riêng cho lô (tai_canh.py; dung.py tự gọi trước khi ghép cảnh)


def load(p, default):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def save(p, d):
    # ghi ra file tạm rồi thay một lần — không bao giờ để lại file JSON ghi dở
    json.dump(d, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)


def remap_factory(keeps, sp):
    def remap(t):
        acc = 0.0
        for a, b in keeps:
            if t < a: return acc / sp
            if t <= b: return (acc + t - a) / sp
            acc += b - a
        return acc / sp
    return remap


def main(clips):
    fixes = load(W + "/fixes.json", {}); drops = load(W + "/drops.json", {})
    overlays = load(W + "/overlays.json", {}); slots = load(W + "/slots.json", {})
    m = load(W + "/map.json", {"dir": BROLL_DIR, "trim": {}}); m["dir"] = BROLL_DIR; m.setdefault("trim", {})
    bt_all = {n: json.load(open("%s/bt/clip%d.json" % (W, n), encoding="utf-8")) for n in clips}
    for n, bt in bt_all.items():
        for k, v in bt.get("fixes", {}).items():
            if k in fixes and fixes[k] != v:
                print("  fixes: '%s' da co -> '%s', clip%d muon '%s' (giu cai cu)" % (k, fixes[k], n, v))
            fixes.setdefault(k, v)
        drops[str(n)] = [[round(float(a), 2), round(float(b), 2)] for a, b, *_ in bt.get("drops", [])]
    save(W + "/fixes.json", fixes)
    # noi moc drop ra khoi tu duoc giu: dau drop >= cuoi tu giu truoc do + 0,06; cuoi drop <= dau tu giu sau do - 0,06
    # (agent/nguoi hay dat moc sat mot Whisper, trong khi nguyen am con ngan them ~0,1 s -> cut chu "thoi", lo test-0310)
    for n in bt_all:
        d = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8")); words = sorted((w for s in d["segments"] for w in s["words"]), key=lambda w: w["s"])
        new = []
        for x, y in drops[str(n)]:
            inside = [w for w in words if x - 0.05 <= w["s"] and w["e"] <= y + 0.05]
            prev = [w for w in words if w["e"] <= x + 0.1 and w not in inside]; nxt = [w for w in words if w["s"] >= y - 0.1 and w not in inside]
            x2, y2 = x, y
            if prev:
                lim = (inside[0]["s"] - 0.02) if inside else y
                x2 = min(max(x, prev[-1]["e"] + 0.06), max(x, lim))
            if nxt:
                lim = (inside[-1]["e"] + 0.02) if inside else x2
                y2 = max(min(y, nxt[0]["s"] - 0.06), min(y, lim))
            if abs(x2 - x) > 0.01 or abs(y2 - y) > 0.01:
                print("  clip%d: drop [%.2f, %.2f] -> [%.2f, %.2f]" % (n, x, y, x2, y2))
            new.append([round(x2, 2), round(y2, 2)])
        drops[str(n)] = new
    save(W + "/drops.json", drops)
    cm = kho_tk.chi_muc(); files, theo_ma = kho_tk.file_chi_muc(cm), kho_tk.theo_ma(cm)   # mọi cảnh trong bảng chữ — có thể chưa tải về
    if not files:
        sys.exit("Chua co bang chu cua kho canh (%s) -> chay PYGF scripts/dong_bo_kho.py" % kho_tk.CHI_MUC)
    cho = load(W + "/kiemtra/canh_cho.json", {})   # gom_canh_thieu.py: {"<clip>|<ten canh khong dau>": {"tk": "TK279", ...}}
    for n, bt in bt_all.items():
        subprocess.run([PY, HERE + "/fix.py", "%s/v%d.json" % (W, n), W + "/fixes.json"], check=True, capture_output=True)
        r = subprocess.run([PY, HERE + "/build.py", "%s/v%d.json" % (W, n), "%s/v%d.ass" % (W, n), "%s/v%d.meta.json" % (W, n)],
                           capture_output=True, text=True, env=dict(os.environ, DSV_BATCH=W))
        keeps = json.load(open("%s/v%d.meta.json" % (W, n)))["keeps"]; remap = remap_factory(keeps, cfg.SPEED)
        d = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))
        words = [w for s in d["segments"] for w in s["words"]]
        kept = [w for w in words if any(a - 0.02 <= w["s"] <= b + 0.02 for a, b in keeps)]
        # title
        t = bt["title"]; het = float(t["het_cau_src"])
        nxt = min((w["s"] for w in kept if w["s"] > het + 0.05), default=het + 1.0)
        dur = round(min(remap(het) + 0.15, remap(nxt) - 0.02), 2)
        ov = [{"type": "title", "t": 0.0, "dur": dur, "text": t["text"].upper(),
               **({"lines": [l.upper() for l in t["lines"]]} if t.get("lines") else {})}]   # the tieu de luon IN HOA
        for c in bt.get("cta", []):
            ov.append({"type": c["type"], "t": round(remap(float(c["src"])), 2), "dur": float(c.get("dur", 3.5))})
        overlays[str(n)] = ov
        # slots: quy doi, cat theo the tieu de / cta, bo khe < 1.5 s, bo khe trung drop
        busy = [(0.0, dur + 0.3)] + [(o["t"] - 0.3, o["t"] + o["dur"] + 0.3) for o in ov[1:]]
        # broll_full: khe dai dung BR_LEN tu src_a (src_b bo qua) -> nguoi bien tap chi chon cho bat dau; mep khe cach cu cat
        # nhay < 0,15 s thi dat trung cu cat (a ngay truoc, b ngay sau) de khoi lo 1-3 khung mat (lo lo-0410: kiem phu de
        # phai doi tay 5-10 mep khe moi clip)
        full = cfg.C.get("broll_full", False)
        total = sum(b - a for a, b in keeps) / cfg.SPEED
        cuts = list(itertools.accumulate((b - a) / cfg.SPEED for a, b in keeps))[:-1]
        def snap(t, side):
            c = min(cuts, key=lambda c: abs(c - t), default=None)
            return c + side * 0.01 if c is not None and abs(c - t) < 0.15 else t
        sl, mp = [], []
        for s in bt.get("slots", []):
            clip = s.get("clip") or ""
            if s.get("thieu"):   # khe cho canh moi (quy trinh cho canh 20/11/2026)
                moi = theo_ma.get(cho.get("%d|%s" % (n, kho_tk.khong_dau(s["thieu"]["ten"])), {}).get("tk") or s["thieu"].get("tk"))
                if moi:
                    clip = moi
                elif not clip or may.cai_dat().get("dung_canh_co_san"):   # 15/12/2026: chế độ dùng cảnh có sẵn -> không dùng cảnh tạm lệch nghĩa
                    print("  clip%d: khe %.1f cho canh moi '%s' chua co, khong co canh tam -> bo khe" % (n, float(s["src_a"]), s["thieu"]["ten"])); continue
                else:
                    print("  clip%d: khe %.1f cho canh moi '%s' chua co -> dung canh tam %s" % (n, float(s["src_a"]), s["thieu"]["ten"], clip))
            a = remap(float(s["src_a"]))
            if full:
                a = snap(a, -1)
                b = min([snap(a + cfg.BR_LEN, +1), total - 0.3] + [x for x, y in busy if x > a])
            else:
                b = remap(float(s["src_b"]))
            if b - a < 1.5 or any(a < y and x < b for x, y in busy) or (sl and a < sl[-1][1] + 0.3):
                print("  clip%d: bo khe %.1f-%.1f (%s)" % (n, a, b, clip)); continue
            if clip not in files:
                print("  clip%d: khong co b-roll %s" % (n, clip)); continue
            sl.append([round(a, 2), round(b, 2)]); mp.append(files[clip][:10])
        slots[str(n)] = sl
        for k in [k for k in list(m) if k.startswith("%d_" % n)]:
            del m[k]; m["trim"].pop(k, None)
        # broll_full (nguoi dung 05/10/2026): moi canh chay tron ~8 s tu giay 0 cua clip, so canh theo do dai video (~1 canh / 15-18 s, nguoi dung 15/12/2026; truoc la 4-5 canh/video), thay vi 15-16 khe
        # 2-3 s (do chuyen dong 05/10: giay dau khong tinh, nhieu clip kho co 2-3 canh noi ben trong)
        for i, (frag, (a, b)) in enumerate(zip(mp, sl), 1):
            m["%d_%d" % (n, i)] = frag
            m["trim"]["%d_%d" % (n, i)] = ([0.0, round(min(cfg.BR_LEN, (b - a) + 0.3), 2)] if full
                                           else [1.0, round(1.0 + (b - a) + 0.3, 2)])
        # thong ke
        out = [(remap(w["s"]), remap(w["e"])) for w in kept]; tot = sum(b - a for a, b in keeps) / cfg.SPEED
        gaps = [out[i + 1][0] - out[i][1] for i in range(len(out) - 1)]; big = [g for g in gaps if g > 0.5]
        longw = [w["w"].strip() for w in kept if w["e"] - w["s"] > 0.8]
        print("clip%d: %s | %d tu / %.0f s = %.2f tu/s | %d doan | nghi >0.5s: %d (max %.2f) | tu dai>0.8s: %s | %d b-roll | tieu de %.2fs"
              % (n, r.stdout.strip().split("|")[0].split(":")[-1].strip(), len(kept), tot, len(kept) / tot, len(keeps), len(big),
                 max(gaps) if gaps else 0, longw or "-", len(sl), dur))
    save(W + "/overlays.json", overlays); save(W + "/slots.json", slots); save(W + "/map.json", m)
    # nhac rieng tung clip -> config "music_map"
    catp = may.NHAC_CAT
    if os.path.exists(catp):
        catalog = json.load(open(catp, encoding="utf-8")); c = json.load(open(W + "/config.json", encoding="utf-8"))
        mm = c.get("music_map", {})
        for n, bt in bt_all.items():
            nm = bt.get("nhac")
            nm = next((k for k in catalog if kho_tk.khong_dau(k) == kho_tk.khong_dau(nm or "")), nm)   # AI có thể gõ tên không dấu
            if nm in catalog:
                mm[str(n)] = catalog[nm]["file"]
            elif nm:
                print("  clip%d: khong co bai '%s' trong kho -> dung nhac mac dinh" % (n, nm))
        c["music_map"] = mm; save(W + "/config.json", c)
    th = cfg.DELIVER + "/TITLE-HASHTAG.txt"
    blocks = load(W + "/bt/_title_hashtag.json", {})
    for n, bt in bt_all.items():
        blocks[str(n)] = bt.get("title_hashtag", "").strip()
    save(W + "/bt/_title_hashtag.json", blocks)
    os.makedirs(cfg.DELIVER, exist_ok=True)
    open(th, "w", encoding="utf-8").write("\n\n".join(blocks[k] for k in sorted(blocks, key=int)) + "\n")


if __name__ == "__main__":
    # dây chuyền có thể chạy kiểm máy nhiều clip cùng lúc (biên tập song song, 23/11/2026): các file chung
    # fixes/drops/overlays/slots/map.json được đọc–sửa–ghi lại -> khoá cả lô, mỗi lần chỉ một clip ghép
    khoa = open(W + "/.ghep_bt.lock", "w"); may.khoa(khoa)
    main([int(a) for a in sys.argv[1:]] or sorted(int(f[4:-5]) for f in os.listdir(W + "/bt") if f.startswith("clip")))
