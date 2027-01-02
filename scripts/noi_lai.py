# -*- coding: utf-8 -*-
"""Bắt câu NÓI LẠI mà Whisper NUỐT MẤT (người dùng 30/12/2026, MVI_4124: "Tôi muốn kể … Tôi muốn kể cho cô chú nghe" — bản chữ chỉ có
một lần, chữ "cô" bị kéo dài 1,8 s đè lên lần nói thứ hai, nên AI biên tập không biết mà cắt, video giao ra bị lặp).

Nghe cả câu thì Whisper tự gộp hai lần làm một; nghe RIÊNG từng cụm tiếng đứng sau một chỗ ngừng thì ra đúng chữ. Vì vậy:
  1. chia âm gốc thành các cụm tiếng cách nhau >= NGUNG giây lặng;
  2. nghe riêng tối đa 2,2 s đầu của từng cụm (nghe_lai.py, v3);
  3. cụm mở đầu bằng >= 2 chữ trùng với chữ vừa nói ngay trước chỗ ngừng mà bản chữ không ghi ở cụm đó -> nói lại bị nuốt.
Kết quả mỗi chỗ: bỏ lần nói ĐẦU (nói dở rồi ngừng), dời các chữ đó sang lần nói sau. soan_san.py ghi bt/tmpN/noi_lai.json;
nop_bt.py tự đưa vào bản biên tập (ap()) nên không phụ thuộc AI có nhớ chép hay không.
"""
import re, unicodedata
import numpy as np

SR, FR = 16000, 320              # khung 20 ms
NGUNG = 0.40                     # lặng ít nhất chừng này mới tính là ngừng
XA = 6.0                         # lần nói trước cách không quá chừng này
tok = lambda s: re.sub(r"[^\w]", "", unicodedata.normalize("NFC", s).lower())


def cum_tieng(x):
    """[(đầu, cuối)] các cụm có tiếng, cách nhau >= NGUNG giây lặng."""
    n = len(x) // FR
    db = 20 * np.log10(np.sqrt((x[:n * FR].reshape(n, FR) ** 2).mean(1)) + 1e-9)
    co = db > max(-38.0, float(np.percentile(db, 10)) + 8.0, float(np.percentile(db, 95)) - 22.0)
    ra, s0 = [], None
    for i in range(n + 1):
        v = i < n and co[i]
        if v and s0 is None:
            s0 = i
        elif not v and s0 is not None:
            if i - s0 >= 3:                                  # < 60 ms: tiếng chép miệng, va chạm
                a, b = s0 * FR / SR, i * FR / SR
                if ra and a - ra[-1][1] < NGUNG:
                    ra[-1][1] = b
                else:
                    ra.append([a, b])
            s0 = None
    return [(round(a, 2), round(b, 2)) for a, b in ra if b - a >= 0.2]


def viec(cum):
    """Việc nghe lại cho nghe_lai.py: mỗi cụm đứng sau một chỗ ngừng ngắn."""
    return [{"id": "c%d" % i, "a": round(max(0, a - 0.12), 2), "b": round(min(b + 0.12, a + 2.2), 2), "model": "v3"}
            for i, (a, b) in enumerate(cum) if i and a - cum[i - 1][1] <= XA]


def tim(cum, ws, nghe):
    """ws = các chữ của vN.json xếp theo giờ; nghe = {id: [[chữ, s, e, xác suất]]}. -> [{"cau", "drop", "doi"}]"""
    ra = []
    for i in range(1, len(cum)):
        kq = [w for w in nghe.get("c%d" % i, []) if tok(w[0])]
        if len(kq) < 2:
            continue
        a, b = cum[i]; truoc_b = cum[i - 1][1]
        cu = [w for w in ws if w["s"] < truoc_b - 0.04 and w["s"] > a - XA - 3]     # chữ bắt đầu trước chỗ ngừng
        tcu, tm = [tok(w["w"]) for w in cu], [tok(w[0]) for w in kq]
        for k in range(min(len(cu), len(tm), 8), 1, -1):
            # lần đầu là câu nói dở: các chữ ngay trước chỗ ngừng (cho phép dư tối đa 2 chữ Whisper đặt nhầm mốc sang trái)
            du = next((d for d in range(3) if len(cu) - d - k >= 0 and tcu[len(cu) - d - k:len(cu) - d] == tm[:k]), None)
            if du is not None:
                break
        else:
            continue
        p = len(cu) - du - k
        # bản chữ đã ghi lần nói lại rồi (Whisper nghe đủ cả hai lần) -> việc của AI, không phải chỗ bị nuốt
        o_cum = [tok(w["w"]) for w in ws if a - 0.25 <= w["s"] <= b + 0.1]
        if o_cum[:2] == tm[:2] or (len(o_cum) >= 2 and " ".join(tm[:k]) in " ".join(o_cum)):
            continue
        dau = cu[p]["s"]
        for ca, cb in cum[:i]:                               # đầu tiếng THẬT của lần nói đầu (Whisper hay đặt sớm trên lặng)
            if ca - 0.5 <= dau <= cb:
                dau = max(dau, ca) if dau < ca else dau
        # chữ nào mang mốc của lần nói sau: thường là chính các chữ của lần đầu (bản chữ chỉ có một lần); nếu bản chữ đã ghi cả hai
        # lần mà đặt lần sau đè lên chỗ ngừng (MVI_3592 "và insulin và insulin") thì dời bản thứ hai, bản đầu nằm lại trong đoạn bỏ
        i0 = next(q for q, w in enumerate(ws) if w is cu[p])
        # bản chữ có đủ hai lần mà GIỮA hai lần còn chữ khác -> hai câu khác nhau cùng mở bằng cụm đó, không phải nói lại
        # (MVI_4232 "… trộn tinh bột nghệ vàng. Tinh bột nghệ đã lọc …": chữ "Tinh" sau bị Whisper kéo dài đè lên chỗ ngừng)
        if any([tok(w["w"]) for w in ws[i0 + k + g:i0 + 2 * k + g]] == tm[:k] for g in (1, 2)):
            continue
        hai = [tok(w["w"]) for w in ws[i0 + k:i0 + 2 * k]] == tm[:k]
        chu = ws[i0 + k:i0 + 2 * k] if hai else cu[p:p + k]
        moc, doi = [], []
        for j in range(k):                                   # chữ của lần đầu -> mốc của lần sau
            s = min(max(kq[j][1], a), b - 0.05 * (k - j)); s = max(s, moc[-1] + 0.05) if moc else max(a, min(s, a + 0.15))
            moc.append(s)
        het = moc[-1] + 0.06
        for j in range(k):
            e = moc[j + 1] if j + 1 < k else min(max(kq[j][2], het), b + 0.1)
            doi.append([chu[j]["w"].strip(), chu[j]["s"], round(moc[j], 2), round(e, 2)])
        # chữ kế tiếp mà mốc đang nằm trong đoạn sắp bỏ / đè lên lần nói sau -> đẩy ra sau lần nói sau
        cuoi = doi[-1][3]
        sau = [w for w in ws if w["s"] > chu[-1]["s"] + 0.005 and w["s"] < cuoi]
        kt = next((w for w in ws if w["s"] >= cuoi), None)
        if sau:
            sang = next((c for c, _ in cum[i + 1:]), None)
            t0 = max(cuoi, sang) if b - cuoi < 0.25 and sang and sang - b < XA else cuoi
            t1 = kt["s"] if kt and kt["s"] > t0 + 0.05 * len(sau) else t0 + 0.12 * len(sau)
            if kt and t1 > kt["s"]:                          # không đủ chỗ (mốc Whisper chen nhau): lui đầu quãng lại
                t1 = kt["s"]; t0 = max(cuoi, t1 - 0.06 * len(sau))
            buoc = (t1 - t0) / len(sau)
            if buoc < 0.03:
                continue
            for j, w in enumerate(sau):
                doi.append([w["w"].strip(), w["s"], round(t0 + j * buoc, 2), round(t0 + (j + 1) * buoc, 2)])
        ra.append({"cau": " ".join(w[0] for w in kq[:k]), "doi": doi,
                   "drop": [round(max(0, dau - 0.05), 2), round(a - 0.1, 2),
                            "máy bắt: nói lại '%s' (lần đầu nói dở rồi ngừng, bản chữ nuốt mất lần sau) — giữ lần sau %.2f s" % (" ".join(w[0] for w in kq[:k]), a)]})
    return ra


def ap(bt, ds):
    """Đưa các chỗ nói lại vào bản biên tập (sửa tại chỗ). bt["giu_noi_lai"] = [giây đầu drop, ...]: AI nghe thấy không phải nói lại."""
    log = []
    giu = [float(t) for t in bt.get("giu_noi_lai") or [] if isinstance(t, (int, float))]
    xoa = {(tok(t), round(float(s), 2)) for g in bt["va_tu"] for t, s, *_ in g.get("xoa", [])}
    for m in ds:
        a, b, ly = m["drop"]
        if any(abs(t - a) < 1.0 for t in giu):
            continue
        if any(x[0] <= b + 0.05 and x[1] >= b + 0.4 for x in bt["drops"]):   # AI đã tự bỏ lần nói sau
            continue
        khoa = {(tok(d[0]), round(float(d[1]), 2)) for d in m["doi"]}
        for g in bt["va_tu"]:                                # nhóm dời mốc có sẵn của cùng chữ -> thay bằng mốc mới
            if g.get("doi") and not g.get("da_ap"):
                g["doi"] = [d for d in g["doi"] if (tok(d[0]), round(float(d[1]), 2)) not in khoa]
        doi = [d for d in m["doi"] if (tok(d[0]), round(float(d[1]), 2)) not in xoa]
        if doi:
            bt["va_tu"].append({"doi": doi, "ly_do": "máy bắt nói lại '%s': dời chữ sang lần nói sau" % m["cau"]})
        chong = [x for x in bt["drops"] if x[0] < b and x[1] > a]
        bt["drops"] = [x for x in bt["drops"] if x not in chong]
        bt["drops"].append([min([a] + [x[0] for x in chong]), max([b] + [x[1] for x in chong]),
                            " | ".join([ly] + [str(x[2]) for x in chong if len(x) > 2])])
        bt["drops"].sort(key=lambda d: d[0])
        log.append("%s @%.2f" % (m["cau"], a))
    bt["va_tu"] = [g for g in bt["va_tu"] if g.get("xoa") or g.get("them") or g.get("doi")]
    return log
