# -*- coding: utf-8 -*-
"""Dọn phụ đề karaoke (.ass) trước khi Claude gắn vào video (30/12/2026, 20 video 4107–4134):
- "Tazoki" bị Whisper nghe thành Tazuki / Tatsuki / Tansuki;
- chữ ghi thừa ở chỗ ngừng ("TỐI" | "TỐI ĐẶT LƯNG"): lần đầu nằm trên quãng lặng, hoặc hai chữ giống nhau dồn trong < 0,25 s.
Từ láy ("từ từ", "dần dần"…) và "… cho Đức. Đức sẽ gửi" là nói thật, để nguyên."""
import re, subprocess
import numpy as np

TEN = re.compile(r"\bTa[tzns]{1,2}[uo]u?[kc]i\b", re.I)
LAY = set("từ dần chăm nhớ quên kháng đều mãi luôn ngày nhè hay xa lâu thường".split())
SAI = {("dưỡng", "thức"): "thực", ("nội", "tàng"): "tạng"}
VANG = "&H06FEED&"
tok = lambda s: re.sub(r"\{[^}]*\}|[^\w]", "", s).lower()
gio = lambda s: (lambda h, m, x: int(h) * 3600 + int(m) * 60 + float(x))(*s.split(":"))


def sach(dong, src):
    """dong = các dòng .ass; src = video có tiếng. -> (dòng mới, nhật ký)"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-af", "highpass=f=150", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16) / 32768.0
    x = x[:len(x) // 320 * 320].reshape(-1, 320)
    db = 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-6)     # khung 20 ms
    log, ev, nhom = [], [], -1
    truoc = None
    for i, ln in enumerate(dong):
        if not ln.startswith("Dialogue:"):
            continue
        moi = TEN.sub(lambda m: "TAZOKI" if m.group().isupper() else "Tazoki", ln)
        if moi != ln and "TAZOKI" not in ln.upper():
            log.append("tên -> Tazoki @%s" % ln.split(",")[1])
        dong[i] = moi
        p = moi.split(",", 9)
        w = p[9].split(" ")
        k = next((j for j, y in enumerate(w) if VANG in y), None)
        if k is None:
            truoc = None; continue
        khoa = [tok(y) for y in w]
        if khoa != truoc or k == 0 or not ev or k != ev[-1]["k"] + 1:
            nhom += 1
        truoc = khoa
        ev.append({"i": i, "a": gio(p[1]), "b": gio(p[2]), "k": k, "w": khoa[k], "nhom": nhom})
    for j in range(1, len(ev)):                              # cụm Whisper hay nghe sai
        dung = SAI.get((ev[j - 1]["w"], ev[j]["w"]))
        if not dung:
            continue
        for o in ev:
            if o["nhom"] == ev[j]["nhom"]:
                p = dong[o["i"]].split(",", 9); w = p[9].split(" "); v = w[ev[j]["k"]]; c = re.sub(r"\{[^}]*\}", "", v)
                if tok(v) == ev[j]["w"]:
                    w[ev[j]["k"]] = v.replace(c, c.upper().replace(ev[j]["w"].upper(), dung.upper()) if c.isupper() else c.lower().replace(ev[j]["w"], dung))
                    p[9] = " ".join(w); dong[o["i"]] = ",".join(p)
        log.append("'%s %s' -> '%s' @%.2f" % (ev[j - 1]["w"], ev[j]["w"], dung, ev[j]["a"])); ev[j]["w"] = dung
    bo = set()
    for j in range(len(ev) - 1):
        e, s = ev[j], ev[j + 1]
        if not e["w"] or e["w"] != s["w"] or e["w"] in LAY:
            continue
        ke = ev[j + 2]["w"] if j + 2 < len(ev) else ""
        if e["w"] == "đức" and not (j and ev[j - 1]["w"] == "đức"):
            continue
        q = db[int(e["a"] / .02) + 2:max(int(s["a"] / .02) - 2, int(e["a"] / .02) + 3)]
        mot = sum(o["nhom"] == e["nhom"] for o in ev) == 1       # đứng một mình một cụm; "MỘT MÓN ĂN" | "ĂN MỘT LƯỢNG" là nói thật
        lang = mot and s["a"] - e["a"] >= 0.15 and len(q) and float((q < -27).mean()) >= 0.6
        if lang or (s["b"] - e["a"] < 0.25 and e["w"] != "ăn") or (e["w"] == "anh" and ke == "chị"):
            bo.add(j); log.append("bỏ chữ thừa '%s' @%.2f" % (e["w"], e["a"]))
    xoa = {ev[j]["i"] for j in bo}
    for j in bo:
        e = ev[j]
        for o in ev:                                         # các dòng khác của cùng cụm: bỏ chữ đó khỏi cụm
            if o["nhom"] == e["nhom"] and o is not e:
                p = dong[o["i"]].split(",", 9); w = p[9].split(" ")
                del w[e["k"]]
                p[9] = " ".join(w); dong[o["i"]] = ",".join(p)
    return [ln for i, ln in enumerate(dong) if i not in xoa], log


if __name__ == "__main__":                                   # xem thử: python scripts/phu_de_sach.py <thư mục video> ...
    import sys
    for L in sys.argv[1:]:
        d, l = sach(open(L + "/lam-viec/v1.ass", encoding="utf-8-sig").read().split("\n"), L + "/giao/final/clip1.mp4")
        print(L[-10:], "; ".join(l) or "-")
