# -*- coding: utf-8 -*-
"""SOÁT CHÍNH TẢ PHỤ ĐỀ bằng AI (Gemini trước) TRƯỚC KHI gắn chữ vào video — người dùng 29/11/2026: "trước khi sub gắn vào
video thì gửi lên Gemini check lỗi chính tả, ví dụ Thạc sĩ Anh Đức nói nhanh quá bị mất chữ Anh".

Việc làm: lấy chữ phụ đề của video N (vN.json, bỏ các đoạn đã cắt trong bt/clipN.json "drops"), gửi cho AI kèm danh sách tên riêng
đúng của kênh; AI trả về các chỗ sai dạng [{"sai", "dung", "ly_do"}]. Chỗ nào hợp lệ thì ghi vào bt/clipN.json "fixes"
(ghep_bt.py + fix.py áp lên chữ ngay trước khi dựng, giữ nguyên mốc thời gian). Kết quả ghi ở kiemtra/soat_phude_cN.json
để ứng dụng hiện cho người dùng xem. AI không trả lời được thì bỏ qua bước này (không chặn việc dựng).

Ngoài AI còn có BẢNG TỪ MẶC ĐỊNH (người dùng 29/11/2026): gặp chữ bên trái là LUÔN sửa thành chữ bên phải, không cần hỏi AI —
mặc định "Thạc sĩ Đức" → "Thạc sĩ Anh Đức". Bảng này áp cả khi tắt AI soát hoặc AI không trả lời.

Cài đặt (cai-dat.json): "soat_phu_de": {"bat": true, "ten_dung": ["Thạc sĩ Anh Đức"], "tu_mac_dinh": {"Thạc sĩ Đức": "Thạc sĩ Anh Đức"}}
Dùng: python soat_phu_de.py N [--xem]     (DSV_BATCH = thư mục làm việc của video; --xem = chỉ in, không ghi)
"""
import json, os, re, sys, time
import may
import cfg, nao
from fix import key

W = cfg.W
XEM = "--xem" in sys.argv
n = int(next(a for a in sys.argv[1:] if a.isdigit()))
cd = dict({"bat": True, "ten_dung": ["Thạc sĩ Anh Đức"], "tu_mac_dinh": {"Thạc sĩ Đức": "Thạc sĩ Anh Đức"}}, **(may.cai_dat().get("soat_phu_de") or {}))
P_KQ = "%s/kiemtra/soat_phude_c%d.json" % (W, n)
P_BT = "%s/bt/clip%d.json" % (W, n)

DE_BAI = """Bạn là người soát lỗi chính tả phụ đề tiếng Việt cho video sức khoẻ của kênh "{kenh}".
Dưới đây là phụ đề do máy nghe (Whisper) ghi lại từ lời nói, mỗi dòng một câu. Chữ sẽ được in thẳng lên video.

HÃY TÌM các chỗ SAI RÕ RÀNG:
- sai chính tả, sai dấu, từ bị nghe nhầm thành từ khác vô nghĩa trong câu (vd "o mê ga ba" phải là "omega 3");
- tên riêng bị thiếu chữ hoặc viết sai. Tên riêng ĐÚNG của kênh: {ten}. Ví dụ người nói nhanh nên máy ghi thiếu chữ:
  "Thạc sĩ Đức" phải là "Thạc sĩ Anh Đức";
- thuật ngữ y khoa / tên chất viết sai (vd "o mê ga", "vi ta min").

KHÔNG sửa: cách nói miệng, từ đệm, câu lủng củng, lặp từ, ngữ pháp, văn phong; KHÔNG thêm bớt ý; KHÔNG đổi từ đúng thành từ đồng nghĩa.
Không chắc thì ĐỪNG sửa.

TRẢ LỜI CHỈ BẰNG MỘT MẢNG JSON, không giải thích thêm:
[{{"sai": "<cụm chữ sai, chép ĐÚNG NGUYÊN VĂN từ phụ đề, 1–6 từ liền nhau>", "dung": "<cụm chữ đúng>", "ly_do": "<ngắn gọn>"}}]
Lưu ý: mỗi mục sẽ được thay ở MỌI chỗ cụm "sai" xuất hiện, nên từ ngắn / hay gặp thì phải kèm 1–2 từ bên cạnh cho đủ ngữ cảnh.
Không có lỗi nào thì trả về [].

PHỤ ĐỀ:
{chu}
"""


def chu_phu_de():
    """Các câu phụ đề còn lại sau khi cắt (theo segment của Whisper)."""
    d = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))
    bt = json.load(open(P_BT, encoding="utf-8")) if os.path.exists(P_BT) else {}
    drops = [(float(a), float(b)) for a, b, *_ in bt.get("drops", [])]
    cau = []
    for s in d["segments"]:
        ws = [w["w"].strip() for w in s["words"] if not any(a - 0.05 <= w["s"] and w["e"] <= b + 0.05 for a, b in drops)]
        if ws:
            cau.append(" ".join(ws))
    return cau


def doc_mang(tra_loi):
    a, b = tra_loi.find("["), tra_loi.rfind("]")
    if not 0 <= a < b:
        raise ValueError("AI không trả về mảng JSON")
    return json.loads(tra_loi[a:b + 1])


def loc(ds, cau):
    """Chỉ giữ đề xuất an toàn để áp tự động. → (nhận, bỏ kèm lý do)."""
    tat_ca = " " + " ".join(key(c) for c in cau) + " "
    co_san = {key(k) for k in (json.load(open(P_BT, encoding="utf-8")).get("fixes") or {})} if os.path.exists(P_BT) else set()
    nhan, bo = [], []
    for x in ds if isinstance(ds, list) else []:
        if not isinstance(x, dict):
            continue
        sai, dung, ly = str(x.get("sai") or "").strip(), str(x.get("dung") or "").strip(), str(x.get("ly_do") or "").strip()[:200]
        ks, kd = key(sai), key(dung)
        so = tat_ca.count(" " + ks + " ") if ks else 0
        muc = {"sai": sai, "dung": dung, "ly_do": ly}
        if not ks or not kd or (ks == kd and sai == dung):
            continue
        if so == 0:
            bo.append(dict(muc, bo="không thấy cụm này trong phụ đề"))
        elif len(ks.split()) > 6 or len(kd.split()) > 8 or abs(len(kd.split()) - len(ks.split())) > 3:
            bo.append(dict(muc, bo="sửa quá dài — để người xem quyết"))
        elif len(ks.split()) == 1 and (len(ks) < 4 or so > 2):
            bo.append(dict(muc, bo="từ quá ngắn / xuất hiện %d lần — thiếu ngữ cảnh, không áp tự động" % so))
        elif ks in co_san or any(ks == key(y["sai"]) for y in nhan):
            continue
        else:
            nhan.append(dict(muc, so_cho=so))
    return nhan, bo


def mac_dinh(cau):
    """Bảng từ mặc định: cụm bên trái có trong phụ đề thì luôn sửa thành cụm bên phải."""
    tat_ca = " " + " ".join(key(c) for c in cau) + " "
    kq = []
    for sai, dung in (cd.get("tu_mac_dinh") or {}).items():
        so = tat_ca.count(" " + key(sai) + " ") if key(sai) else 0
        if so and key(sai) != key(dung):
            kq.append({"sai": sai, "dung": dung, "ly_do": "từ mặc định trong Cài đặt", "so_cho": so, "mac_dinh": True})
    return kq


def ghi_kq(nhan, bo, ai="", so_cau=0, loi=()):
    for x in nhan:
        print("  SỬA  “%s” → “%s”  (%d chỗ) — %s" % (x["sai"], x["dung"], x["so_cho"], x["ly_do"]))
    for x in bo:
        print("  bỏ   “%s” → “%s” — %s" % (x["sai"], x["dung"], x["bo"]))
    if XEM:
        print("(--xem: chưa ghi gì)"); return
    if nhan and os.path.exists(P_BT):
        bt = json.load(open(P_BT, encoding="utf-8"))
        fx = bt.setdefault("fixes", {})
        for x in nhan:
            fx.setdefault(x["sai"], x["dung"])
        json.dump(bt, open(P_BT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"clip": n, "ai": ai, "so_cau": so_cau, "sua": nhan, "bo": bo, "loi": list(loi), "luc": time.strftime("%d/%m %H:%M")},
              open(P_KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    cau = chu_phu_de()
    if not cau:
        print("clip%d: không có chữ phụ đề" % n); return
    san = mac_dinh(cau)                                       # bảng từ mặc định: áp trước, không phụ thuộc AI
    if not cd.get("bat", True):
        ghi_kq(san, [], so_cau=len(cau))
        print("clip%d: AI soát phụ đề đang TẮT trong cài đặt — chỉ áp bảng từ mặc định (%d chỗ)" % (n, len(san))); return
    ten_dung = [t for t in cd.get("ten_dung") or [] if str(t).strip()]
    de = DE_BAI.format(kenh=ten_dung[0] if ten_dung else "sức khoẻ", ten=", ".join('"%s"' % t for t in ten_dung) or "(không có)", chu="\n".join(cau))
    thu = ["gemini"] + [t for t in nao.thu_tu("xem_lai") if t != "gemini"]      # Gemini trước; không dùng được thì AI kế tiếp
    ds = ai = None; loi = []
    for t in thu:
        if not nao.tim_lenh(t):
            continue
        try:
            ds = doc_mang(nao.hoi(t, de, gio=300)); ai = t
            break
        except Exception as e:                                # noqa: BLE001 — AI lỗi / trả sai dạng: thử AI kế
            loi.append("%s: %s" % (nao.TEN[t], str(e)[:150]))
    if ds is None:
        ghi_kq(san, [], so_cau=len(cau), loi=loi)
        print("clip%d: AI KHÔNG soát được phụ đề (%s) — chỉ áp bảng từ mặc định (%d chỗ)" % (n, " | ".join(loi) or "không có AI nào", len(san)))
        return
    nhan, bo = loc(ds, cau)
    nhan = san + [x for x in nhan if key(x["sai"]) not in {key(y["sai"]) for y in san}]
    ghi_kq(nhan, bo, ai=nao.TEN[ai], so_cau=len(cau))
    print("clip%d: %s soát %d câu phụ đề — sửa %d chỗ (%d theo bảng từ mặc định), bỏ qua %d đề xuất" % (n, nao.TEN[ai], len(cau), len(nhan), len(san), len(bo)))


main()
