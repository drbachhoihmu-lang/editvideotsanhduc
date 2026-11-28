# -*- coding: utf-8 -*-
"""To mau tu khoa trong phu de karaoke (references/ads-style.md muc 5):
DO = noi dau / con so, TRANG = cac chu con lai, VANG = chu dang doc (giu nguyen).

emph.json: {"3": ["TÁI PHÁT", "ĐẮNG MIỆNG", "30 PHÚT"]}  (cum nhieu chu duoc, khong phan biet hoa thuong)
Khong co emph.json hoac clip khong co danh sach -> dung DEFAULT (tu chi trieu chung + moi con so).
Chay sau build.py/sub_hold.py, truoc final.py: python sub_emph.py N [N ...]   (ban luu lan dau: vN.ass.emph.bak)
"""
import json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cfg

RED = r"{\c&H3C3CFF&}"        # BGR -> #FF3C3C
HL = r"{\c&H28D6FF&}"
BASE = r"{\c&HFFFFFF&}"
DEFAULT = ["ĐAU", "NÓNG RÁT", "Ợ CHUA", "Ợ HƠI", "ĐẦY HƠI", "CHƯỚNG BỤNG", "ĐẮNG MIỆNG", "TÁI PHÁT",
           "KHÓ CHỊU", "MẤT NGỦ", "NGHẸN", "BUỒN NÔN", "TRÀO NGƯỢC", "VIÊM LOÉT", "MỆT MỎI", "KÉO DÀI"]
TAG = re.compile(r"(\{\\c&H[0-9A-Fa-f]{6}&\})")


def run(n):
    p = "%s/emph.json" % cfg.W
    words = json.load(open(p, encoding="utf-8")).get(str(n)) if os.path.exists(p) else None
    phrases = [w.upper().split() for w in (words or DEFAULT)]
    ass = "%s/v%d.ass" % (cfg.W, n)
    if not os.path.exists(ass + ".emph.bak"):
        shutil.copy(ass, ass + ".emph.bak")
    # bo mau do cu roi to lai -> chay lai khong cong don, khong mat thay doi cua sub_hold
    src = open(ass, encoding="utf-8").read().replace(RED, BASE).split("\n")
    out, hit = [], 0
    for L in src:
        if L.startswith("Dialogue"):
            head, body = L.split(",,", 1)[0], L.split(",,", 1)[1]
            pre, txt = body.rsplit(",,", 1) if body.count(",,") else ("", body)
            parts = TAG.split(txt)              # ['', tag, word, tag, word ...]
            toks = [(parts[i], parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
            if toks:
                plain = [w.strip().upper().strip(",.?!") for _, w in toks]
                red = [False] * len(toks)
                for ph in phrases:
                    for i in range(len(plain) - len(ph) + 1):
                        if plain[i:i + len(ph)] == ph:
                            for j in range(i, i + len(ph)):
                                red[j] = True
                for i, w in enumerate(plain):
                    if re.search(r"\d", w):
                        red[i] = True
                new = []
                for (tag, w), r in zip(toks, red):
                    if r and tag == BASE:
                        tag = RED
                        hit += 1
                    new.append(tag + w)
                txt = "".join(new)
                L = head + ",," + (pre + ",," if pre else "") + txt
        out.append(L)
    open(ass, "w", encoding="utf-8", newline="").write("\n".join(out))
    print("clip%d: to do %d chu (%s)" % (n, hit, "emph.json" if words else "danh sach mac dinh"), flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        run(int(a))
