# -*- coding: utf-8 -*-
"""Áp bảng sửa lỗi nghe nhầm lên transcript (giữ nguyên timestamp)."""
import json, sys, re, unicodedata

def key(s):
    s = unicodedata.normalize("NFC", s).lower()
    return re.sub(r"[^\w\s]", "", s, flags=re.UNICODE).strip()

def apply_fixes(jpath, fixes):
    d = json.load(open(jpath, encoding="utf-8"))
    n_applied = 0
    for seg in d["segments"]:
        words = seg["words"]
        if not words:
            continue
        i = 0
        out = []
        while i < len(words):
            hit = None
            for wrong, right in fixes:
                wk = key(wrong).split()
                if not wk:
                    continue
                cand = [key(words[j]["w"]) for j in range(i, min(i+len(wk), len(words)))]
                if cand == wk:
                    hit = (wrong, right, len(wk))
                    break
            if hit:
                _, right, n = hit
                s0, e0 = words[i]["s"], words[i+n-1]["e"]
                toks = right.split()
                if len(toks) == n:
                    # cung so tu: chi doi chu, GIU moc tung tu (moc da do / va_tu). Chia lai theo ky tu se de moc do,
                    # va khoa tu khop lai chinh no ('Thạc sĩ Đức', 'gaba'...) bi chia lai moi lan ghep_bt (lo 04/10 clip 3).
                    for w, t in zip(words[i:i+n], toks):
                        out.append(dict(w, w=t))
                    n_applied += 1
                    i += n
                    continue
                span = max(0.01, e0 - s0)
                total = sum(len(t) for t in toks) or 1
                acc = s0
                for t in toks:
                    dur = span * len(t) / total
                    out.append({"w": t, "s": round(acc, 3), "e": round(acc+dur, 3)})
                    acc += dur
                n_applied += 1
                i += n
            else:
                out.append(words[i]); i += 1
        seg["words"] = out
        seg["text"] = " ".join(w["w"] for w in out)
    json.dump(d, open(jpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return n_applied

if __name__ == "__main__":
    fixmap = json.load(open(sys.argv[2], encoding="utf-8"))
    fixes = [(k, v) for k, v in fixmap.items()]
    fixes.sort(key=lambda kv: -len(kv[0].split()))   # cụm dài ưu tiên trước
    n = apply_fixes(sys.argv[1], fixes)
    print(f"{sys.argv[1]}: {n} chỗ đã sửa")
