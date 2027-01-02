# -*- coding: utf-8 -*-
"""Ứng dụng dựng video Thạc sĩ Anh Đức — trang chạy trên máy (http://127.0.0.1:8770), mở trong cửa sổ riêng bằng app_gui.py.
Bản ĐỘC LẬP (28/11/2026): không còn điều khiển bằng chat Claude desktop. Thêm video (link Drive hoặc file trên máy) → máy tải,
chuyển giọng thành chữ → nút "Chạy" gọi scripts/dieu_phoi.py: dây chuyền máy + AI biên tập / xem lại qua CLI Claude, GPT
(Codex), Gemini (scripts/nao.py, chọn ở mục Cài đặt) → chờ cảnh → dựng → nút "Giao lên Drive".
Xem video nào đang ở bước nào, thiếu mấy cảnh, cài đặt của lô; nút dọn lô (CHỈ dọn khi bấm), xoá file kho nhạc / hiệu ứng.

  python app.py            mở server (trình duyệt / kiểm thử)        python app_gui.py   mở cửa sổ riêng (biểu tượng Desktop)
Dữ liệu đọc thẳng từ thư mục lô (<dữ liệu>/lo/<lô>/lo): config.json, clips.json, bt/, kiemtra/, kiemtra/dc/, kiemtra/dp/.
Xoá = đưa vào Thùng rác (lấy lại được); riêng file tạm của Remotion trên ổ C thì xoá hẳn (don_tam).
"""
import hashlib, json, mimetypes, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, S)
import may   # noqa: E402 — đặt UTF-8 cho Windows + đường dẫn của máy (phải import trước các module khác của scripts/)
import claude_lam, gf, hang_doi, kho_tk, luot, nao   # noqa: E402

HOME = may.HOME
LO = may.LO                                             # BTD_LO: trỏ sang thư mục lô thử khi kiểm thử
NHAC, SFX = may.NHAC, may.SFX
CUA_SO = None                                           # app_gui.py gán cửa sổ pywebview vào đây (hộp chọn file)
HANG_DOI = os.path.join(LO, "hang_doi.json")
CONG = int(os.environ.get("BTD_CONG") or 8770)
SHEET_DS, TAB_DS = "13Zd7uRkbGXCXurEIhPvqWInO6fjb0u4Tdi8S5fw46Rs", "THẠC SĨ ANH ĐỨC"   # sheet "DANH SÁCH VIDEO oke"
LINK_DS = "https://docs.google.com/spreadsheets/d/%s/edit#gid=878385632" % SHEET_DS
DESKTOP, GIAO_TEN = os.path.realpath(may.GIAO), "Video Thac si Anh Duc - LO "   # thư mục giao: <may.GIAO>/<GIAO_TEN…> (mặc định Desktop)
_khoa_viec = threading.Lock()
D = {"kho": [], "ds": [], "du": {}, "giao": {}, "google": {"ok": False, "email": "", "loi": "chưa kiểm tra"}, "luc": 0}   # dữ liệu nền (mạng, du)
VIEC = {}                                                # việc chạy nền: {tên: {"dang", "log", "ket_qua"}}
_dem = {}


def dem(khoa, ttl, ham):
    c = _dem.get(khoa)
    if c and time.time() - c[0] < ttl:
        return c[1]
    v = ham(); _dem[khoa] = (time.time(), v)
    return v


def doc_json(p, mac_dinh=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return mac_dinh


def tep(p):
    return "/tep?p=" + urllib.parse.quote(p)


def chi_muc():
    """Bảng chữ của kho cảnh (kho_tk.chi_muc), đọc qua bộ đệm 15 giây; file hỏng thì trang vẫn chạy với bảng trống
    (các script dựng sẽ báo lỗi rõ khi đụng tới)."""
    def doc():
        try:
            return kho_tk.chi_muc()
        except RuntimeError:
            return {}
    return dem("chi_muc", 15, doc)


def day_chuyen_dang_chay(moi=False):
    """Các thư mục lô đang có tiến trình của skill chạy (dây chuyền, dựng, làm đẹp…) — đọc biến DSV_BATCH của tiến trình."""
    return may.lo_dang_chay() if moi else dem("ps", 3, may.lo_dang_chay)


# ------------------------------------------------------------------ nền: Sheet + dung lượng
def lam_moi_mang():
    g = gf.trang_thai()                                   # ok = đã đăng nhập (ghi Sheet / tải lên Drive được)
    try:
        hang = gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG)     # Sheet kho chia sẻ công khai: chưa đăng nhập vẫn đọc được
        D["kho"] = kho_tk.tu_hang(hang); g["doc_kho"] = True
    except Exception as e:                                # noqa: BLE001 — mất mạng: trang vẫn chạy bằng dữ liệu trên máy
        g["doc_kho"] = False; g["loi"] = (g.get("loi") or "") + " · không đọc được Kho Thần Kinh: " + str(e)[:200]
        hang = None
    try:
        D["ds"] = gf.doc_vung(SHEET_DS, "'%s'!A1:I" % TAB_DS)
    except Exception:                                     # noqa: BLE001 — sheet danh sách video riêng tư: cần đăng nhập
        pass
    D["google"] = g
    if hang is not None:
        try:
            kho_tk.dong_bo(hang)                          # bảng chữ của kho luôn theo Sheet (cảnh mới có link được cấp số)
        except Exception as e:                            # noqa: BLE001 — lỗi ghi bảng chữ không phải lỗi Google
            D["google"]["loi"] = "Chưa cập nhật được bảng chữ của kho cảnh: %s" % str(e)[:200]
    D["luc"] = time.time()


def lam_moi_du():
    ds = [NHAC, SFX]
    for ten in ds_lo():
        goc = os.path.join(LO, ten); c = doc_json(goc + "/lam-viec/config.json", {})
        ds += [goc + "/goc", goc + "/lam-viec"] + ([c["deliver"]] if c.get("deliver") else [])
    for p in ds:
        if os.path.isdir(p):
            D["du"][p] = may.dung_luong_gb(p)


def lam_moi_giao():
    """Liệt kê thư mục giao của từng lô (thường nằm ở Desktop). Làm ở luồng nền vì lần đầu macOS hỏi quyền đọc Desktop và
    lệnh đọc đứng chờ tới khi người dùng trả lời — trang vẫn chạy, chỉ báo "chưa đọc được thư mục giao"."""
    for ten in ds_lo():
        g = (doc_json("%s/%s/lam-viec/config.json" % (LO, ten)) or {}).get("deliver")
        if g:
            try:
                D["giao"][g] = {"final": os.listdir(g + "/final") if os.path.isdir(g + "/final") else [],
                                "thumb": set(os.listdir(g + "/thumb")) if os.path.isdir(g + "/thumb") else set(), "cam": False}
            except OSError:
                D["giao"][g] = {"final": [], "thumb": set(), "cam": True}


def nen(ham, nghi):
    while True:
        ham()
        time.sleep(nghi)


# ------------------------------------------------------------------ đọc lô
DA_GIAO = may.DA_GIAO                                      # hồ sơ nhỏ của video đã giao + đã dọn


def _ds(goc, tep):
    try:
        return {t: os.path.getmtime("%s/%s/%s" % (goc, t, tep)) for t in os.listdir(goc) if os.path.exists("%s/%s/%s" % (goc, t, tep))}
    except OSError:
        return {}


def ds_lo():
    """Tên thư mục của mọi video: đang làm (<video>/lam-viec) và đã dọn (hồ sơ ở da-giao). Mới trước."""
    x = dict(_ds(DA_GIAO, "ho_so.json"), **_ds(LO, "lam-viec/config.json"))
    return sorted(x, key=x.get, reverse=True)


def cai_dat_lo(c):
    """Phần cài đặt đáng xem của config.json (bỏ đường dẫn dài)."""
    ten = lambda p: os.path.basename(p) if p else ""
    ngang = "Ngang 16:9 (1920×1080)" if c.get("vuong") is False else "Vuông 1:1 (1080×1080) — dựng ngang rồi đóng vào khung vuông"
    return {"khung": ngang if c.get("khung") == "ngang" else "Dọc 9:16 (1080×1920)", "toc_do": c.get("speed", 1.0),
            "cat": c.get("cut", {}), "phu_de": c.get("sub", {}), "nhac_mac_dinh": ten(c.get("music_bed")), "nhac_muc": c.get("music_rel"),
            "nhac_ha": c.get("music_duck_ratio"), "nhac_tung_video": {k: ten(v) for k, v in c.get("music_map", {}).items()},
            "sfx": c.get("sfx_map", {}), "sfx_cach": c.get("sfx_broll_gap"), "canh_dai": c.get("broll_len"), "canh_chuyen": c.get("broll_trans"),
            "canh_nen": c.get("broll_fit"), "cho_canh": bool(c.get("cho_canh")), "mot_viec_nang": bool(c.get("mot_viec_nang"))}


SOAN_TAM = {"soan_kq.jsonl", "soan_viec.json", "tudong_va_tu.json"}   # file máy soạn sẵn ghi vào bt/tmpN (không phải dấu hiệu AI đang biên tập)
TEN_BUOC = {"soan": "soạn sẵn bản lời", "lamdep": "chỉnh màu", "tudong": "máy kiểm bản cắt", "dung": "dựng video"}


def nhat_ky(W, so_dong=8):
    """Mấy việc gần nhất của dây chuyền (kiemtra/dc/day_chuyen.log), viết lại bằng lời thường: [{"gio", "chu", "loi"}]."""
    try:
        dong = open(W + "/kiemtra/dc/day_chuyen.log", encoding="utf-8", errors="replace").read().split("\n")[-300:]
    except OSError:
        return []
    kq = []
    for l in dong:
        m = re.match(r"(\d\d:\d\d):\d\d (\w+) clip(\d+) (bat dau|xong|LOI)", l)
        if m and m.group(2) in TEN_BUOC:
            viec = {"bat dau": "bắt đầu ", "xong": "xong ", "LOI": "LỖI khi "}[m.group(4)] + TEN_BUOC[m.group(2)]
            kq.append({"gio": m.group(1), "chu": "Video %s: %s" % (m.group(3), viec), "loi": m.group(4) == "LOI"})
        elif re.match(r"\d\d:\d\d:\d\d ", l):
            for mau, chu in (("CHO TAO CANH", "Video dừng trước bước dựng, chờ bạn tạo cảnh"), ("=== bat dau", "Dây chuyền bắt đầu chạy"),
                             ("=== HET ===", "Dây chuyền chạy xong"), ("TAM DUNG", "Tạm dừng theo yêu cầu của bạn")):
                if mau in l:
                    kq.append({"gio": l[:5], "chu": chu, "loi": False})
    try:
        for l in open(W + "/kiemtra/dp/dieu_phoi.log", encoding="utf-8", errors="replace").read().split("\n")[-120:]:
            m = re.match(r"(\d\d:\d\d):\d\d (.+)", l)
            if m and not m.group(2).startswith(("kho cảnh:", "kho nhạc:", "clip")):
                kq.append({"gio": m.group(1), "chu": m.group(2)[:260], "loi": "LỖI" in l or "BỎ QUA" in l or "chưa ra kết quả" in l})
    except OSError:
        pass
    kq.sort(key=lambda e: e["gio"])
    return kq[-so_dong:][::-1]


def dieu_phoi_info(W):
    """Tình trạng bộ điều phối của một lô (scripts/dieu_phoi.py ghi kiemtra/dp/trang_thai.json)."""
    d = doc_json(W + "/kiemtra/dp/trang_thai.json", {}) or {}
    chay = may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_dieu_phoi.txt"))
    chua_ghi = doc_json(W + "/kiemtra/canh_thieu_chua_ghi.json", []) or []
    dung_cho = bool(d.get("dung_cho_canh")) and not chay and not os.path.exists(W + "/kiemtra/canh_du.done")   # đã dừng hẳn ở bước tạo cảnh
    return {"chay": chay, "dung_cho_canh": dung_cho,
            "viec": d.get("viec", "") if chay or d.get("xong") or dung_cho else ("Đã dừng giữa chừng — bấm Chạy để làm tiếp" if d else ""),
            "ai": d.get("ai", "") if chay else "", "cho_ban": d.get("cho_ban", "") if chay or dung_cho else "", "loi": d.get("loi", []), "xong": bool(d.get("xong")),
            "da_chay": bool(d), "chua_ghi": chua_ghi, "ai_da_lam": doc_json(W + "/kiemtra/dp/ai_da_lam.json", {}) or {}}


def lo_info(ten):
    goc = os.path.join(LO, ten); W = goc + "/lam-viec"
    if not os.path.exists(W + "/config.json"):
        hs = doc_json("%s/%s/ho_so.json" % (DA_GIAO, ten))
        if hs:
            hs.update(da_don=True, thu_muc="%s/%s" % (DA_GIAO, ten), trang_thai="Đã dọn — video ở trên Drive")
        return hs
    c, clips = doc_json(W + "/config.json", {}), doc_json(W + "/clips.json", {})
    co = lambda p: os.path.exists(W + "/" + p)
    dc = "kiemtra/dc/"
    hang, cho = doc_json(W + "/kiemtra/sheet_hang.json", {}), doc_json(W + "/kiemtra/canh_cho.json", {})
    cho_canh, mo = bool(c.get("cho_canh")), co("kiemtra/canh_du.done")
    do = {}
    try:
        for l in open(W + "/" + dc + "day_chuyen.log", encoding="utf-8", errors="replace"):
            m = re.search(r"XONG clip(\d+): (\{.*\})", l)
            if m:
                try:
                    do[m.group(1)] = json.loads(m.group(2))
                except ValueError:
                    pass
    except OSError:
        pass
    doc_tap = lambda p: set(open(W + "/" + p).read().split()) if co(p) else set()
    da_bt, da_len = doc_tap("kiemtra/da_giao_bientap.txt"), doc_tap("kiemtra/da_giao_drive.txt")
    giao_dir = c.get("deliver", ""); final = giao_dir + "/final"
    g = D["giao"].get(giao_dir) or {"final": [], "thumb": set(), "cam": bool(giao_dir)}   # luồng nền đọc (xem lam_moi_giao)
    ds_final, cam = g["final"], g["cam"]
    chay = os.path.realpath(W) in day_chuyen_dang_chay()
    dp = dieu_phoi_info(W)
    dang_chu = any(m.get("lo") == ten and m["trang_thai"] == "dang_chu" for m in hang_doi.doc(HANG_DOI))   # máy đang chuyển giọng thành chữ cho lô này
    tam_dung = open(W + "/kiemtra/tam_dung.txt", encoding="utf-8").read().strip() if co("kiemtra/tam_dung.txt") else ""
    mt = lambda p: os.path.getmtime(W + "/" + p) if co(p) else 0
    dang = lambda k, n: chay and co(dc + "%s_%s.out" % (k, n)) and not co(dc + "%s_%s.done" % (k, n)) and not co(dc + "%s_loi_%s.done" % (k, n))

    def bt_dang(n):
        """AI đang biên tập video n: bộ điều phối đang chạy và đã giao biên tập, hoặc bt/tmpN có file mới hơn lúc máy soạn xong."""
        if not dp["chay"]:
            return False
        try:
            moi = max((e.stat().st_mtime for e in os.scandir("%s/bt/tmp%s" % (W, n)) if e.name not in SOAN_TAM), default=0)
        except OSError:
            moi = 0
        return n in da_bt or moi > mt(dc + "soan_%s.done" % n) + 1
    cm, ds = chi_muc(), D["ds"]; theo_ma = kho_tk.theo_ma(cm)
    theo_tieu_de = {kho_tk.khong_dau(r[1]): i for i, r in enumerate(ds, 1) if len(r) > 4 and r[4].strip()}   # video giao trước khi có sheet_hang.json
    giao_json = doc_json(W + "/kiemtra/giao_drive.json", {})
    cl_ds = claude_lam.doc(W)                              # ô "Claude làm": video nào là bản thô, Claude làm tới đâu
    videos = []
    for n in sorted(clips, key=int):
        mvi = clips[n]; so = hang_doi.ma_nguon(mvi)
        f_giao = next((f for f in ds_final if f.startswith(so + " - ")), None)
        bt = doc_json("%s/bt/clip%s.json" % (W, n)) or {}
        b = {"tai": os.path.exists(os.path.join(c.get("src", ""), mvi)), "chu": co("v%s.json" % n), "soan": co(dc + "soan_%s.done" % n),
             "lam_dep": co(dc + "lamdep_%s.done" % n), "bien_tap": bool(bt), "kiem_may": co(dc + "tudong_%s.done" % n),
             "xem_lai": co("kiemtra/xemlai_c%s.done" % n), "dung": co(dc + "dung_%s.done" % n), "giao": n in da_len}
        loi = next((k for k in ("lamdep", "soan", "tudong", "dung") if co(dc + "%s_loi_%s.done" % (k, n))), "")
        canh = []
        for s in bt.get("slots", []):
            clip, t, th = s.get("clip") or "", s.get("thieu"), None
            if t:
                tk = cho.get("%s|%s" % (n, kho_tk.khong_dau(t["ten"])), {}).get("tk") or t.get("tk") or ""
                f = theo_ma.get(tk)
                th = {"ten": t["ten"], "tk": tk, "co": bool(f), "tam": clip}
                clip = f or clip
            khung = "%s/canh/khung/%s.jpg" % (W, clip)     # dải khung có khi cảnh đã tải về lô (tai_canh.py)
            canh.append({"giay": s.get("src_a"), "so": clip, "ten": " — ".join(t for t in (cm.get(clip, {}).get("ten"), cm.get(clip, {}).get("mo_ta")) if t), "ly_do": (s.get("ly_do") or "")[:400], "thieu": th,
                         "khung": tep(khung) if clip and os.path.exists(khung) else ""})
        thieu = sum(1 for x in canh if x["thieu"] and not x["thieu"]["co"])
        if b["giao"]:
            buoc, muc = "Đã giao lên Drive", 8
        elif b["dung"]:
            buoc, muc = "Dựng xong" if n in cl_ds and cl_ds[n]["tt"] != "xong" and claude_lam.ban_moi(giao_dir, n) else \
                {"cho": "Dựng xong — chờ Claude làm", "lay": "Claude đang làm"}.get((cl_ds.get(n) or {}).get("tt"), "Dựng xong — chờ giao"), 7
        elif co(dc + "dung_%s.out" % n) and loi != "dung":
            buoc, muc = "Đang dựng video", 6
        elif loi == "dung":
            buoc, muc = "Lỗi khi dựng", 5
        elif b["xem_lai"] and b["kiem_may"]:
            buoc, muc = ("Chờ làm đẹp hình" if not b["lam_dep"] else ("Đã dừng — chờ bạn tạo cảnh" if not dp["chay"] else "Chờ tạo cảnh") if cho_canh and not mo else "Chờ tới lượt dựng"), 5
        elif b["bien_tap"]:
            buoc, muc = ("Đang xem lại" if b["kiem_may"] else "Máy đang kiểm bản cắt"), 4
        elif b["soan"]:
            buoc, muc = ("Đang biên tập" if bt_dang(n) else "Chờ biên tập"), 3
        elif b["chu"]:
            buoc, muc = ("Máy đang soạn sẵn" if chay else "Đã chuyển thành chữ — bấm Chạy để làm tiếp"), 2
        elif b["tai"]:
            buoc, muc = "Chuyển giọng nói thành chữ", 1
        else:
            buoc, muc = "Chờ tải về", 0
        if tam_dung and not b["giao"]:
            buoc = "Tạm dừng"
        # 8 cột của bảng Theo dõi: xong | dang (đang làm) | ban (chờ bạn) | loi | cho (chưa tới) | bo (không cần)
        o = lambda xong, dg, k="": "loi" if k and loi == k else "xong" if xong else "dang" if dg and not tam_dung else "cho"
        kiem_xong = b["xem_lai"] and b["kiem_may"]
        cot = [o(b["chu"], dang_chu), o(b["soan"], dang("soan", n), "soan"), o(b["lam_dep"], dang("lamdep", n), "lamdep"),
               "loi" if os.path.exists("%s/kiemtra/dp/bt_hong_%s.txt" % (W, n)) else o(b["bien_tap"], b["soan"] and bt_dang(n)),
               o(kiem_xong, b["bien_tap"] and (chay or dp["chay"]), "tudong"),
               # mở khoá cảnh là theo CẢ LÔ — video chưa xem lại xong (chưa chọn cảnh) thì chưa được tích xanh
               "bo" if not cho_canh else "xong" if b["dung"] or (mo and kiem_xong) else "ban" if kiem_xong else "cho",   # đã dựng rồi (kể cả dựng bằng cảnh tạm) thì không còn "dừng chờ bạn"
               o(b["dung"], dang("dung", n), "dung"), o(b["giao"], False)]
        tieu_de = f_giao[len(so) + 3:-4] if f_giao else (bt.get("title") or {}).get("text", "")
        dong = hang.get(n) or (theo_tieu_de.get(kho_tk.khong_dau(tieu_de)) if f_giao else None)
        r = ds[dong - 1] if dong and dong <= len(ds) else []
        bia = "%s/thumb/clip%s.jpg" % (giao_dir, n); co_bia = "clip%s.jpg" % n in g["thumb"]
        f_xem = "clip%s.mp4" % n if n in cl_ds else f_giao or "clip%s.mp4" % n   # để Claude làm: nút Xem video đã dựng luôn mở bản thô
        cl = dict(cl_ds[n]) if n in cl_ds and b["dung"] else None
        if cl:
            # 30/12/2026: có video của Claude là xem được ngay, không đợi báo "xong" (báo "xong" là gửi lên Drive luôn)
            ra = cl["out"] if cl["tt"] == "xong" else claude_lam.ban_moi(giao_dir, n)
            cl["xem"] = tep(ra) + "&t=%d" % os.path.getmtime(ra) if ra and os.path.exists(ra) else ""
            cl["cho_duyet"] = cl["tt"] != "xong" and bool(ra)
        videos.append({"n": int(n), "mvi": mvi, "ma": so, "buoc": buoc, "muc": muc, "loi": loi, "cac_buoc": b, "cot": cot, "dang_kiem": dang("tudong", n),
                       "tieu_de": tieu_de, "dai": (do.get(n) or {}).get("dai_s") or (giao_json.get(n) or {}).get("dai"), "nhac": bt.get("nhac", ""), "canh": canh, "thieu": thieu, "do": do.get(n),
                       "bao_cao": (bt.get("bao_cao") or "")[:1500], "soat": doc_json("%s/kiemtra/soat_phude_c%s.json" % (W, n)), "bia": tep(bia) if co_bia else "",
                       # thêm giờ sửa file vào địa chỉ: file đổi (sửa màu / dựng lại) thì địa chỉ đổi, trình phát không dùng lại bản cũ
                       "xem": (tep(os.path.join(final, f_xem)) + "&t=%d" % os.path.getmtime(os.path.join(final, f_xem))) if f_xem in ds_final else "", "claude": cl,
                       "giao": {"ten": f_giao, "tep": os.path.join(final, f_giao), "link": r[4] if len(r) > 4 else "",
                                "ngay": r[7] if len(r) > 7 else "", "dong": dong} if f_giao else None})
    het = bool(videos) and all(v["cac_buoc"]["giao"] for v in videos)
    cho_ds = [dict(e, co=e["tk"] in theo_ma) for e in cho.values()]
    if cam:
        tt = "Chưa đọc được thư mục video đã edit: %s" % giao_dir
    elif het:
        tt = "Đã giao hết — có thể dọn"
    elif tam_dung:
        tt = "Tạm dừng — " + tam_dung
    elif cho_canh and not mo and any(v["muc"] == 5 for v in videos):
        tt = "Chờ tạo cảnh (%d cảnh chưa có)" % sum(1 for e in cho_ds if not e["co"])
    else:
        tt = "Đang làm"
    return {"ten": ten, "thu_muc": goc, "da_don": False, "trang_thai": tt, "da_giao_het": het, "so_video": len(videos),
            "khung": c.get("khung", "doc"), "cai_dat": cai_dat_lo(c), "giao_dir": giao_dir, "videos": videos,
            "cho_canh": {"bat": cho_canh, "mo": mo, "canh": cho_ds, "dung_lai": _can_dung_lai(W, cho_ds, mo)}, "day_chuyen": chay or dp["chay"], "dieu_phoi": dp, "tam_dung": tam_dung, "nhat_ky": nhat_ky(W, 14),
            "dung_luong": {"goc": D["du"].get(goc + "/goc", 0), "lam_viec": D["du"].get(W, 0), "giao": D["du"].get(giao_dir, 0)}}


def canh_can_tao(los):
    """Gộp cảnh chờ của mọi lô theo mã TK, kèm tình trạng trên Sheet."""
    theo_tk, kq = {d["tk"]: d for d in D["kho"]}, {}
    for lo in los:
        if lo.get("da_don"):                               # video đã giao + đã dọn: không còn chờ cảnh nào
            continue
        for e in (lo.get("cho_canh") or {}).get("canh", []):
            d = theo_tk.get(e["tk"], {})
            x = kq.setdefault(e["tk"], {"tk": e["tk"], "ten": re.sub(r"\.mp4$", "", e["ten"]), "tu_khoa": d.get("tu_khoa") or e.get("tu_khoa", ""), "mo_ta": d.get("mo_ta") or e.get("mo_ta", ""),
                                        "dong": d.get("dong"), "co_link": bool(d.get("link")), "co": e["co"], "can": [], "goi_y": []})
            if not x["goi_y"] and e.get("goi_y"):
                x["goi_y"] = e["goi_y"]
            x["can"].append({"lo": lo["ten"], "clip": e["clip"], "giay": e["src_a"], "tam": e["tam"]})
    return sorted(kq.values(), key=lambda x: x["tk"])


def nguon_cua_lo():
    """Lô → thư mục Drive gốc bạn gửi (đọc từ hàng đợi): {"link", "ten"}. Mục Theo dõi gom các lô theo thư mục này."""
    kq = {}
    for m in hang_doi.doc(HANG_DOI):
        if m.get("lo") and m.get("nguon"):
            x = kq.setdefault(m["lo"], {"link": m["nguon"], "ten": []})
            if m.get("thu_muc") and m["thu_muc"] not in x["ten"]:
                x["ten"].append(m["thu_muc"])
    return {lo: {"link": x["link"], "ten": ", ".join(x["ten"])} for lo, x in kq.items()}


def ds_lo_info():
    """Thông tin mọi lô; một lô hỏng dữ liệu không làm sập cả trang."""
    kq, nguon = [], nguon_cua_lo()
    hang_mau = sua_mau_hang()
    for t in ds_lo():
        try:
            x = lo_info(t)
        except Exception as e:                            # noqa: BLE001
            x = {"ten": t, "thu_muc": os.path.join(LO, t), "da_don": False, "trang_thai": "Lỗi đọc thư mục video: %s" % str(e)[:200], "da_giao_het": False,
                 "so_video": 0, "khung": "doc", "cai_dat": {}, "giao_dir": "", "videos": [], "cho_canh": {"bat": False, "mo": False, "canh": []},
                 "day_chuyen": False, "dieu_phoi": {"chay": False, "viec": "", "ai": "", "cho_ban": "", "loi": [], "xong": False, "da_chay": False, "chua_ghi": [], "ai_da_lam": {}},
                 "dung_luong": {"goc": 0, "lam_viec": 0, "giao": 0}}
        if x:
            x["nguon"] = x.get("nguon") or nguon.get(t)        # lô đã dọn giữ nguồn trong ho_so.json
            if x["nguon"] and x["nguon"].get("link") and not x["nguon"].get("goc"):
                x["nguon"] = dict(x["nguon"], goc=ten_goc(x["nguon"]["link"]))   # tên thư mục Drive bạn dán → tên thư mục khi giao
            p = "%s/%s/lam-viec/kiemtra/tam_ngung.txt" % (LO, t)
            x["tam_ngung"] = bool(x.get("dieu_phoi", {}).get("chay")) and os.path.exists(p)
            x["xep_hang"] = not x.get("dieu_phoi", {}).get("chay") and os.path.exists("%s/%s/lam-viec/%s" % (LO, t, luot.DAU_HANG))
            x["sua_mau"] = sua_mau_tt("%s/%s/lam-viec" % (LO, t))
            x["sua_mau_duoc"] = bool(_sua_mau_clips("%s/%s/lam-viec" % (LO, t))) and not x.get("dieu_phoi", {}).get("chay")
            x["sua_mau_cho"] = t in hang_mau
            kq.append(x)
    # Thứ tự hiện = thứ tự máy làm, TỪ TRÊN XUỐNG (người dùng 04/12/2026): video thêm trước đứng trên — đúng thứ tự
    # luot.hang_cho() gọi video kế tiếp. Trước đây xếp theo giờ sửa config.json nên video nào vừa được làm là đổi chỗ, nhìn như làm lung tung.
    def luc_tao(x):
        for p in ("%s/%s/lam-viec/clips.json" % (LO, x["ten"]), "%s/%s/lam-viec/config.json" % (LO, x["ten"]), "%s/%s/ho_so.json" % (DA_GIAO, x["ten"])):
            try:
                return os.path.getctime(p)
            except OSError:
                pass
        return 0
    tao = {x["ten"]: luc_tao(x) for x in kq}
    kq.sort(key=lambda x: (tao[x["ten"]], x["ten"]))
    return kq


_goc = {}


def ten_goc(link):
    """Tên thư mục Drive của link bạn đã dán (vd "[12vid]18/11/2026"): lấy từ danh sách link đã dán, không có thì hỏi Drive một lần."""
    fid = gf.id_thu_muc(link or "")
    if not fid:
        return ""
    for x in doc_json(LINK_P, []) or []:
        if gf.id_thu_muc(x.get("link", "")) == fid and x.get("ten"):
            return x["ten"]
    if fid not in _goc:
        try:
            _goc[fid] = gf.ten_thu_muc(fid) if gf.trang_thai()["ok"] else ""
        except Exception:                                 # noqa: BLE001 — không đọc được thì thôi, người dùng tự gõ tên
            _goc[fid] = ""
    return _goc[fid]


TEN_VIEC = {"hang_doi": "Lấy video", "mo_khoa": "Cảnh", "don_nhom": "Dọn máy", "dong_bo_kho": "Kho cảnh", "dong_bo_nhac": "Kho nhạc",
            "google": "Google", "giao": "Giao Drive", "don": "Dọn máy", "ai": "Kết nối AI", "dn": "Đăng nhập AI"}


def nhat_ky_chung(los):
    """MỘT danh sách nhật ký cho cả ứng dụng (khung Nhật ký ở đáy cửa sổ), cũ ở trên, mới ở dưới:
    việc của máy và AI theo từng video (dây chuyền + điều phối) + các việc chạy nền do người dùng bấm (lấy video, giao Drive…)."""
    kq = []
    for lo in los:
        if lo.get("da_don"):
            continue
        for e in nhat_ky("%s/%s/lam-viec" % (LO, lo["ten"]), 60):
            kq.append({"gio": e["gio"], "nguon": lo["ten"], "chu": e["chu"], "loi": e["loi"]})
    for k, v in VIEC.items():
        loai = k.split(":")[0]
        if loai in ("dn",):                                 # đăng nhập AI đã có dòng trạng thái riêng trong mục Kết nối AI
            continue
        nguon = TEN_VIEC.get(loai, loai) + (" " + k.split(":", 1)[1] if ":" in k and loai == "giao" else "")
        for chu, gio in zip(v["log"][-80:], (v.get("gio") or [""] * len(v["log"]))[-80:]):
            if chu.strip() and "Redirects are currently" not in chu:
                kq.append({"gio": gio[:5] or "", "nguon": nguon, "chu": chu[:400], "loi": chu.startswith("✗") or "LOI" in chu or "LỖI" in chu})
    kq.sort(key=lambda e: e["gio"])                         # sắp theo giờ (cùng giờ thì giữ thứ tự ghi)
    return kq[-400:]


def trang_thai():
    los = ds_lo_info()
    return {"lo": los, "nhat_ky_chung": nhat_ky_chung(los), "canh_can_tao": canh_can_tao(los), "google": D["google"], "cap_nhat": D["luc"], "viec": VIEC, "ai": ai_tom_tat(), "may": cai_dat_may(), "mau": mau_tom_tat(), "am": am_tom_tat(),
            "hang_doi": hang_doi.doc(HANG_DOI), "hd_tam_dung": os.path.exists(HD_TAM), "hd_cho_bat_dau": os.path.exists(HD_TAM) and open(HD_TAM, encoding="utf-8").read().strip() == HD_CHO, "link_da_dan": doc_json(LINK_P, []) or [], "link_kho": kho_tk.SHEET_URL, "link_ds": LINK_DS,
            "kho_may": {"canh": len(chi_muc()), "nhac": D["du"].get(NHAC, 0), "sfx": D["du"].get(SFX, 0)}}


# ------------------------------------------------------------------ thùng rác + đường dẫn được phép
def trong(p, goc):
    p, goc = os.path.realpath(p), os.path.realpath(goc)
    return p == goc or p.startswith(goc + os.sep)


def duoc_xem(p):
    return trong(p, HOME) or trong(p, LO) or trong(p, SFX) or os.path.realpath(p).startswith(DESKTOP + os.sep + GIAO_TEN)


def giao_hop_le(giao_dir, goc_lo, ten):
    """Thư mục giao được phép dọn: thư mục RIÊNG của lô — ~/Desktop/"Video Thac si Anh Duc - LO …" hoặc nằm trong chính
    thư mục lô — và không lô nào khác dùng chung (config.json sai / chép từ lô khác không được kéo theo thư mục lạ)."""
    r = os.path.realpath(giao_dir)
    rieng = (os.path.dirname(r) == DESKTOP and os.path.basename(r).startswith(GIAO_TEN)) or (r != os.path.realpath(goc_lo) and trong(r, goc_lo))
    chung = [t for t in ds_lo() if t != ten and os.path.realpath((doc_json("%s/%s/lam-viec/config.json" % (LO, t)) or {}).get("deliver") or "/-") == r]
    return rieng and not chung


def vao_thung_rac(p):
    """Đưa file/thư mục vào Thùng rác (lấy lại được)."""
    may.thung_rac(p)


def chay_nen(ten, ham, *a):
    with _khoa_viec:                                       # hai lần bấm sát nhau không được chạy đè
        if VIEC.get(ten, {}).get("dang"):
            return {"ok": False, "msg": "Việc này đang chạy rồi."}
        v = VIEC[ten] = {"dang": True, "log": [], "gio": [], "ket_qua": ""}

    def ghi(m):
        v["log"].append(m); v["gio"].append(time.strftime("%H:%M:%S"))

    def lam():
        try:
            ham(ghi, *a); v["ket_qua"] = "ok"
        except Exception as e:                            # noqa: BLE001 — báo lỗi lên trang thay vì chết thread
            ghi("✗ " + str(e)); v["ket_qua"] = "loi"
        v["dang"] = False
    threading.Thread(target=lam, daemon=True, name=ten).start()
    return {"ok": True, "msg": "Đã bắt đầu."}


# ------------------------------------------------------------------ dọn lô (chỉ khi người dùng bấm nút)
def don_lo(ghi, ten):
    """Lô đã đánh dấu giao hết: lưu hồ sơ nhỏ vào <lô>/ho_so rồi đưa video gốc, file trung gian, video đã edit vào Thùng rác.
    Người dùng 20/11/2026: "không cần đối chiếu từng video, cứ xoá đi là được" → không hỏi lại Drive / sheet."""
    lam_moi_giao()                                        # đọc lại thư mục giao ngay lúc bấm, không dựa vào bản đệm
    info = lo_info(ten)
    if not info or info.get("da_don"):
        raise RuntimeError("Video này đã dọn rồi.")
    goc = info["thu_muc"]; W = goc + "/lam-viec"; giao_dir = info["giao_dir"]
    log_dc = W + "/kiemtra/dc/day_chuyen.log"
    if os.path.realpath(W) in day_chuyen_dang_chay(moi=True) or (os.path.exists(log_dc) and time.time() - os.path.getmtime(log_dc) < 90):
        raise RuntimeError("Video này đang chạy (hoặc vừa chạy trong 90 giây qua) — chưa dọn được.")
    if not info["videos"] or not info["da_giao_het"]:      # không dựa vào việc nút trên trang bị khoá
        raise RuntimeError("KHÔNG dọn — video này chưa giao lên Drive.")
    if not giao_hop_le(giao_dir, goc, ten):
        raise RuntimeError("KHÔNG dọn — thư mục giao lạ hoặc dùng chung với video khác: %s" % giao_dir)
    if (D["giao"].get(giao_dir) or {}).get("cam"):
        raise RuntimeError("Chưa đọc được thư mục video đã edit: %s" % giao_dir)
    hs = "%s/%s" % (DA_GIAO, ten); os.makedirs(hs + "/bia", exist_ok=True); os.makedirs(hs + "/bt", exist_ok=True); os.makedirs(hs + "/khung", exist_ok=True)
    for v in info["videos"]:
        for c in v["canh"]:                               # dải khung của cảnh đã dùng: chép vào hồ sơ, cảnh tải về thì đi cùng lô
            khung = "%s/canh/khung/%s.jpg" % (W, c["so"])
            if os.path.exists(khung):
                shutil.copy(khung, hs + "/khung/"); c["khung"] = tep("%s/khung/%s.jpg" % (hs, c["so"]))
            else:
                c["khung"] = ""
        bia = "%s/thumb/clip%d.jpg" % (giao_dir, v["n"])
        if os.path.exists(bia):
            shutil.copy(bia, "%s/bia/clip%d.jpg" % (hs, v["n"])); v["bia"] = tep("%s/bia/clip%d.jpg" % (hs, v["n"]))
        if os.path.exists("%s/bt/clip%d.json" % (W, v["n"])):
            shutil.copy("%s/bt/clip%d.json" % (W, v["n"]), hs + "/bt/")
        if v["giao"]:
            v["giao"]["tep"] = ""
        v["buoc"], v["muc"] = "Đã giao lên Drive", 8
    for f in ("config.json", "clips.json", "kiemtra/giao_drive.json", "kiemtra/sheet_hang.json", "kiemtra/canh_cho.json", "kiemtra/dc/day_chuyen.log"):
        if os.path.exists(W + "/" + f):
            shutil.copy(W + "/" + f, hs + "/" + os.path.basename(f))
    if os.path.exists(giao_dir + "/TITLE-HASHTAG.txt"):
        shutil.copy(giao_dir + "/TITLE-HASHTAG.txt", hs + "/")
    gb = sum(info["dung_luong"].values())
    json.dump({"ten": ten, "so_video": info["so_video"], "khung": info["khung"], "cai_dat": info["cai_dat"], "videos": info["videos"],
               "ngay_don": time.strftime("%d/%m/%Y %H:%M"), "da_don_gb": round(gb, 1), "da_giao_het": True,
               "cho_canh": info["cho_canh"], "giao_dir": "", "dung_luong": {"goc": 0, "lam_viec": 0, "giao": 0}, "day_chuyen": False,
               "nguon": nguon_cua_lo().get(ten)},
              open(hs + "/ho_so.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    may.cap_quyen(goc)
    try:
        try:
            vao_thung_rac(goc)                            # CẢ thư mục của video (gốc + file làm việc + bản đã dựng) → Thùng rác, không để sót gì
        except OSError:
            # file do GPT (Codex) tạo trong "hộp cát" thuộc tài khoản khác nên máy không xoá được: nhờ chính Codex mở quyền rồi thử lại
            if not (may.WIN and nao.tim_lenh("codex")):
                raise
            ghi("Có file do GPT tạo mà máy chưa được phép xoá — đang nhờ GPT mở quyền (khoảng 1 phút)…")
            nguoi = ("%s\\%s" % (os.environ.get("USERDOMAIN", ""), os.environ.get("USERNAME", ""))).strip("\\")
            nao.tac_tu("codex", 'Chạy đúng MỘT lệnh sau trong thư mục hiện tại rồi báo kết quả, không làm gì khác:\n'
                                'icacls . /grant "%s:(OI)(CI)F" /T /C /Q\n' % nguoi, goc)
            vao_thung_rac(goc)
    except OSError as e:
        shutil.rmtree(hs, ignore_errors=True)             # chưa dọn được: bỏ hồ sơ vừa ghi để video vẫn hiện là "chưa dọn"
        raise RuntimeError("Chưa đưa được thư mục “%s” vào Thùng rác (%s). Đóng mọi cửa sổ đang mở file trong thư mục đó rồi bấm lại." % (ten, str(e)[:120]))
    hang_doi.sua(HANG_DOI, lambda muc: muc.__setitem__(slice(None), [m for m in muc if m.get("lo") != ten]))
    lam_moi_du()
    ghi("Đã đưa cả thư mục “%s” (%.1f GB: video gốc, file làm việc, video đã dựng) vào Thùng rác. Đổ Thùng rác thì ổ đĩa mới thật sự trống." % (ten, gb))


_khoa_don = threading.Lock()                             # nút dọn từng lô và nút dọn cả thư mục Drive không chạy đè lên nhau


def don_lo_khoa(ghi, ten):
    with _khoa_don:
        don_lo(ghi, ten)


TAM_REMOTION = re.compile(r"^(remotion-v\d[\w.]*-assets|remotion-webpack-bundle-|react-motion-render)")   # tên do Remotion đặt trong thư mục tạm


def don_tam(ghi, goc=None, gio=24):
    """File tạm Remotion để lại trong thư mục tạm của máy (ổ C): xoá HẲN, chỉ thư mục đúng tên của Remotion và không có gì
    thay đổi trong `gio` giờ qua (không đụng video đang dựng, kể cả của dự án khác). Người dùng chọn ngày 31/12/2026."""
    goc = goc or tempfile.gettempdir(); han = time.time() - gio * 3600; so = tong = 0
    for x in list(os.scandir(goc)):
        if not TAM_REMOTION.match(x.name) or x.is_symlink() or x.is_junction() or not x.is_dir(follow_symlinks=False):
            continue
        try:
            moi, nang = x.stat(follow_symlinks=False).st_mtime, 0
            for d, cac_d, cac_f in os.walk(x.path):
                for f in cac_d + cac_f:
                    st = os.lstat(os.path.join(d, f)); moi = max(moi, st.st_mtime); nang += st.st_size if f in cac_f else 0
            if moi > han:
                continue
            os.rename(x.path, x.path + ".xoa")             # Windows không cho đổi tên khi có file bên trong đang mở → bỏ qua
            shutil.rmtree(x.path + ".xoa"); so += 1; tong += nang
        except OSError:
            continue
    if so:
        ghi("Đã xoá %d thư mục tạm dựng hiệu ứng trên ổ C (%.1f GB)." % (so, tong / 1024 ** 3))
    return so


def don_nhom(ghi, ds):
    """Nút ở mục Theo dõi: dọn lần lượt các lô đã giao hết của một thư mục Drive (mỗi lô vẫn qua đủ kiểm tra của don_lo).
    Một lô chưa dọn được không chặn các lô còn lại."""
    loi = 0
    for ten in ds:
        ghi("— %s" % ten)
        try:
            don_lo_khoa(ghi, ten)
        except Exception as e:                            # noqa: BLE001 — ghi lý do rồi làm tiếp lô sau
            ghi("✗ %s" % e); loi += 1
    try:
        don_tam(ghi)
    except OSError as e:                                  # không đọc được thư mục tạm: không tính là lỗi dọn video
        ghi("Chưa dọn được file tạm trên ổ C: %s" % str(e)[:120])
    if loi:
        raise RuntimeError("%d video chưa dọn được — xem lý do ở trên." % loi)


# ------------------------------------------------------------------ kho trên máy
def dem_dung(los):
    """Số lần mỗi file kho được dùng trong các lô + tập file đang được lô CHƯA giao hết dùng (không cho xoá)."""
    lan, ban = {}, set()
    for lo in los:
        dang = not lo.get("da_giao_het")
        cd = lo.get("cai_dat", {})
        ds = [("canh", c["so"]) for v in lo["videos"] for c in v["canh"] if c["so"]]
        ds += [("nhac", t) for t in list(cd.get("nhac_tung_video", {}).values()) + [cd.get("nhac_mac_dinh")] + [v["nhac"] + ".mp3" for v in lo["videos"] if v.get("nhac")] if t]
        ds += [("sfx", x[0]) for x in cd.get("sfx", {}).values() if x]
        for k in ds:
            lan[k] = lan.get(k, 0) + 1
            if dang:
                ban.add(k)
    return lan, ban


def kho_may(loai):
    los = ds_lo_info()
    lan, ban = dem_dung(los)
    mb = lambda p: round(os.path.getsize(p) / 1048576, 1)
    kq = []
    if loai == "canh":                                    # cảnh nằm ở Drive, máy chỉ giữ bảng chữ (kho_tk.chi_muc)
        theo_tk = {d["tk"]: d for d in D["kho"]}
        for so, x in chi_muc().items():
            kq.append({"ten": x["file"], "ma": so, "tk": x["ma"], "mo_ta": " — ".join(t for t in (x["ten"], x["mo_ta"]) if t), "tu_khoa": x["tu_khoa"],
                       "lan": int(float(theo_tk.get(x["ma"], {}).get("so_lan") or 0)) if x["ma"] in theo_tk else lan.get(("canh", so), 0),
                       "ban": ("canh", so) in ban, "link": "https://drive.google.com/file/d/%s/view" % x["drive_id"]})
    elif loai == "nhac":
        cat = {os.path.basename(v["file"]): v for v in (doc_json(NHAC + "/kho/prep/catalog.json") or {}).values()}
        for thu_muc, nhan in (("", "bản đang dùng làm mặc định"), ("kho/prep", "đã cắt gọt, dùng để ghép"), ("kho", "bản gốc tải từ Suno")):
            d = os.path.join(NHAC, thu_muc)
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                if f.lower().endswith((".mp3", ".wav", ".m4a")):
                    kq.append({"ten": os.path.join(thu_muc, f), "ma": f, "mo_ta": (cat.get(f, {}).get("mo_ta") if thu_muc == "kho/prep" else "") or nhan,
                               "mb": mb(os.path.join(d, f)), "lan": lan.get(("nhac", f), 0), "ban": ("nhac", f) in ban,
                               "khung": "", "xem": tep(os.path.join(d, f))})
    else:
        for f in sorted(os.listdir(SFX)):
            if f.lower().endswith((".wav", ".mp3")):
                kq.append({"ten": f, "ma": f, "mo_ta": "tiếng hiệu ứng tự tạo", "mb": mb(SFX + "/" + f), "lan": lan.get(("sfx", f), 0),
                           "ban": ("sfx", f) in ban, "khung": "", "xem": tep(SFX + "/" + f)})
    return {"ok": True, "ds": kq}


def api_kho_xoa(d):
    goc = {"nhac": NHAC, "sfx": SFX}.get(d.get("loai"))    # cảnh minh hoạ không còn nằm trên máy
    ten = str(d.get("ten") or "")
    p = os.path.join(goc or "", ten)
    if not goc or not ten or not trong(p, goc) or not os.path.isfile(p):
        return {"ok": False, "msg": "Không thấy file này trong kho."}
    x = next((x for x in kho_may(d["loai"])["ds"] if x["ten"] == ten), None)
    if x is None:
        return {"ok": False, "msg": "File này không thuộc danh sách kho."}
    if x["ban"]:
        return {"ok": False, "msg": "File đang được một video chưa giao xong dùng — giao xong video đó rồi mới xoá được."}
    vao_thung_rac(p)
    return {"ok": True, "msg": "Đã đưa “%s” vào Thùng rác." % os.path.basename(ten)}


# ------------------------------------------------------------------ lấy danh sách video + hàng đợi
def da_co():
    """{id file Drive hoặc tên file gốc: lý do} của các video đã làm / đang làm."""
    kq = {}
    for r in D["ds"]:
        fid = kho_tk.drive_id(r[2]) if len(r) > 2 else None
        if fid:
            kq[fid] = "đã có trên sheet" + (" (đã edit)" if len(r) > 4 and r[4].strip() else " (chưa có link edit)")
    for ten in ds_lo():
        W = "%s/%s/lam-viec" % (LO, ten)
        for f in (doc_json(W + "/clips.json") or {}).values():
            kq[f] = "đang làm (" + ten + ")"
        for v in (doc_json("%s/%s/ho_so.json" % (DA_GIAO, ten)) or {}).get("videos", []):
            kq[v["mvi"]] = "đã làm và giao rồi (" + ten + ")"
    for m in hang_doi.doc(HANG_DOI):
        kq[m["id"]] = "đang trong hàng đợi"
        if m.get("duong_dan"):
            kq[os.path.basename(m["duong_dan"])] = "đang trong hàng đợi"
    return kq


LINK_P = HOME + "/link_da_dan.json"                        # các link Drive / Sheet đã dán vào ô lấy video (mới nhất trước)


def luu_link(link, ten, so):
    ds = [x for x in (doc_json(LINK_P, []) or []) if x.get("link") != link]
    ds.insert(0, {"link": link, "ten": ten, "so": so, "luc": time.strftime("%d/%m/%Y %H:%M")})
    json.dump(ds[:40], open(LINK_P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    _dem.pop("link", None)


def api_link_bo(d):
    ds = [x for x in (doc_json(LINK_P, []) or []) if x.get("link") != d.get("link")]
    json.dump(ds, open(LINK_P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return {"ok": True, "msg": ""}


def api_doc_nguon(d):
    link = str(d.get("link") or "").strip()
    co = da_co()
    try:
        if "/spreadsheets/" in link:
            sid, _ = gf.id_sheet(link)
            if sid != SHEET_DS:
                return {"ok": False, "msg": "Chỉ đọc được sheet DANH SÁCH VIDEO oke (tab %s)." % TAB_DS}
            lam_moi_mang(); ds, ten = [], "Sheet DANH SÁCH VIDEO oke — các dòng có VIDEO GỐC, chưa có VIDEO EDIT"
            for i, r in enumerate(D["ds"], 1):
                fid = kho_tk.drive_id(r[2]) if len(r) > 2 else None
                if fid and not (len(r) > 4 and r[4].strip()):
                    m = gf.drive().files().get(fileId=fid, fields="name, size, videoMediaMetadata", supportsAllDrives=True).execute()
                    v = m.get("videoMediaMetadata", {})
                    ds.append({"id": fid, "ten": m["name"], "thu_muc": "dòng %d: %s" % (i, r[1] if len(r) > 1 else ""), "kich_thuoc": int(m.get("size", 0)),
                               "dai": round(int(v.get("durationMillis", 0)) / 1000, 1), "rong": v.get("width", 0), "cao": v.get("height", 0)})
            co = {k: v for k, v in co.items() if not v.startswith("đã có trên sheet")}
        else:
            fid = gf.id_thu_muc(link)
            if not fid:
                return {"ok": False, "msg": "Dán link thư mục Google Drive hoặc link sheet DANH SÁCH VIDEO oke."}
            ten, ds = gf.ten_thu_muc(fid), gf.liet_ke(fid)
    except Exception as e:                                # noqa: BLE001
        return {"ok": False, "msg": "Không đọc được: %s" % str(e)[:300]}
    for x in ds:
        x["da_lam"] = co.get(x["id"]) or co.get(x["ten"]) or ("nằm trong thư mục done" if "done" in x["thu_muc"].lower().split("/") else "")
        x["ngang"] = x["rong"] > x["cao"]
    try:
        luu_link(link, ten, len(ds))
    except OSError:
        pass
    return {"ok": True, "ten": ten, "ds": ds, "msg": "%d video, %d chưa làm." % (len(ds), sum(1 for x in ds if not x["da_lam"]))}


def api_them_hang_doi(d):
    def them(muc):
        co, n = {m["id"] for m in muc}, 0
        for x in d.get("ds", []):
            fid = str(x.get("id") or "")
            ten = os.path.basename(str(x.get("ten") or "").replace("\\", "/")).strip()   # tên file trên Drive có thể chứa "/" hay ".." -> chỉ giữ tên
            tep_may = str(x.get("duong_dan") or "")
            if tep_may and not (fid.startswith("tep-") and os.path.isfile(tep_may) and tep_may.lower().endswith((".mp4", ".mov"))):
                continue                                   # file trên máy: phải còn đó và là video
            if (tep_may or re.fullmatch(r"[\w-]{20,}", fid)) and ten.strip(".") and fid not in co:
                muc.append(dict(id=fid, ten=ten, thu_muc=str(x.get("thu_muc", "")), dai=x.get("dai", 0),
                                ngang=bool(x.get("ngang")) if x.get("rong") or tep_may else None,   # None = chưa biết chiều quay (Drive công khai): xem sau khi tải
                                nguon=str(d.get("nguon", "")), duong_dan=tep_may,
                                them_luc=time.strftime("%d/%m %H:%M"), trang_thai="cho", lo="", loi=""))
                co.add(fid); n += 1
        return n
    dang_lam_hang = luot.lay_theo_luot()                   # hàng đang được làm lần lượt: video mới chỉ việc nối vào cuối
    n = hang_doi.sua(HANG_DOI, them)
    if not n:
        return {"ok": False, "msg": "Không có video mới để thêm."}
    if os.path.exists(HD_TAM):
        return {"ok": True, "msg": "Đã thêm %d video — chưa chạy. Thêm tiếp link khác nếu cần, đủ rồi thì bấm ▶ Bắt đầu ở bảng bên dưới." % n}
    if not _hd_dang_chay() and not dang_lam_hang:
        # 8/12/2026: thêm xong KHÔNG tự chạy — chờ người dùng dán thêm link / thêm video khác rồi mới bấm ▶ Bắt đầu (nút hd_tiep)
        open(HD_TAM, "w", encoding="utf-8").write(HD_CHO)
        return {"ok": True, "msg": "Đã thêm %d video — chưa chạy. Thêm tiếp link khác nếu cần, đủ rồi thì bấm ▶ Bắt đầu ở bảng bên dưới." % n}
    if cai_dat_may()["tu_chay"]:
        return {"ok": True, "msg": "Đã thêm %d video vào cuối hàng — tới lượt máy tự làm." % n}
    chay_nen("hang_doi", lam_hang_doi)                     # máy đang lấy video dở: video mới nối vào hàng
    return {"ok": True, "msg": "Đã thêm %d video. Máy đang lấy video và chuyển giọng nói thành chữ; xong thì bấm ▶ Chạy ở bảng bên dưới." % n}


def api_hang_doi_bo(d):
    def bo(muc):
        truoc = len(muc)
        muc[:] = [m for m in muc if not (m["id"] == d.get("id") and m["trang_thai"] in ("cho", "loi", "san_sang"))]
        return truoc - len(muc)
    da_bo = hang_doi.sua(HANG_DOI, bo)
    return {"ok": bool(da_bo), "msg": "Đã bỏ khỏi hàng đợi." if da_bo else "Mục đang chạy, chưa bỏ được."}


HD_TAM = luot.HD_TAM                                       # có file này = người dùng đang tạm dừng khâu lấy video
HD_CHO = "cho_bat_dau"                                    # nội dung file trên khi video mới thêm đang chờ người dùng bấm ▶ Bắt đầu (chưa phải tạm dừng giữa chừng)
_HD = {"p": None, "ngat": False}


def chay_script(ghi, lenh, them_env=None, giu=None):
    """Chạy một script của skill, đưa từng dòng in ra lên trang."""
    p = subprocess.Popen(lenh, cwd=S, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                         env=dict(os.environ, BTD_LO=LO, **(them_env or {})), creationflags=may.KHONG_CUA_SO,
                         start_new_session=not may.WIN)     # đóng cửa sổ app thì script vẫn chạy nốt (script tự bỏ qua lỗi in ra)
    if giu is not None:
        giu["p"] = p
    for l in p.stdout:
        if l.strip() and "FutureWarning" not in l and "warnings.warn" not in l and "Redirects are currently" not in l:
            ghi(l.rstrip()[:300])
    if p.wait():
        raise RuntimeError("script dừng với mã %d" % p.returncode)


def lam_hang_doi(ghi):
    """Bấm ▶ Bắt đầu. Bật "tự chạy": làm xong hẳn từng video rồi mới lấy video kế (luot.goi_ke_tiep). Tắt: chỉ lấy hết video về, chờ bấm ▶ Chạy."""
    if os.path.exists(HD_TAM):
        ghi("Khâu lấy video đang tạm dừng — bấm ▶ Lấy tiếp."); return
    if cai_dat_may()["tu_chay"]:
        for ten in sorted({m["lo"] for m in hang_doi.doc(HANG_DOI) if m.get("lo") and m["trang_thai"] == "san_sang"}):
            W = "%s/%s/lam-viec" % (LO, ten)
            if os.path.exists(W + "/config.json") and not os.path.exists(W + "/kiemtra/dp/trang_thai.json"):
                ghi(api_chay_lo({"lo": ten})["msg"])
        with _khoa_chay:
            luot.goi_ke_tiep()
        return
    _HD["ngat"] = False
    try:
        chay_script(ghi, [may.PY, S + "/chuan_bi_lo.py"], giu=_HD)
    except RuntimeError:
        if _HD["ngat"]:                                    # người dùng bấm Tạm dừng / Dừng: không phải lỗi
            ghi("Đã dừng lấy video theo lệnh của bạn."); return
        raise


# ------------------------------------------------------------------ chạy / dừng lô, cảnh, giao
def _W(d):
    ten = str(d.get("lo") or "")
    W = "%s/%s/lam-viec" % (LO, ten)
    if ten not in ds_lo() or not os.path.exists(W + "/config.json"):
        raise RuntimeError("Không có video này (hoặc đã dọn).")
    return ten, W


_hd_dang_chay = luot.dang_lay                              # chuan_bi_lo.py còn giữ khoá hàng đợi không


def api_hang_doi_dung(d):
    """Khâu LẤY VIDEO (tải về + chuyển giọng thành chữ): Tạm dừng (giữ danh sách, video đã tải không phải tải lại) hoặc Dừng hẳn (bo=True:
    bỏ mọi video chưa lấy xong khỏi danh sách). Video đã "sẵn sàng" không bị đụng tới."""
    bo = bool(d.get("bo"))
    _HD["ngat"] = True
    open(HD_TAM, "w", encoding="utf-8").write(time.strftime("%H:%M %d/%m"))   # ghi TRƯỚC khi tắt: không thì vòng nền lại gọi lấy video kế
    if _hd_dang_chay():
        p = _HD.get("p")
        may.dung_cay(p.pid if p is not None and p.poll() is None else may.pid_that(HANG_DOI + ".pid"))
        for _ in range(40):
            if not _hd_dang_chay():
                break
            time.sleep(0.25)
        else:
            return {"ok": False, "msg": "Chưa dừng được khâu lấy video — thử lại sau vài giây."}
    tam, xoa = os.path.join(LO, "_tai"), []

    def sua(muc):
        n = 0
        for m in list(muc):
            do = m["trang_thai"] in ("dang_tai", "da_tai", "dang_chu")
            if not (do or m["trang_thai"] == "cho"):
                continue
            lo = m.get("lo")
            if do and lo:
                goc = os.path.join(LO, lo, "goc", os.path.basename(m["ten"]))
                if not bo and m["trang_thai"] != "dang_tai" and os.path.isfile(goc):   # đã tải xong: cất lại, lần sau khỏi tải
                    cho = os.path.join(tam, m["id"][:40]); os.makedirs(cho, exist_ok=True)
                    shutil.move(goc, os.path.join(cho, os.path.basename(goc))); m["da_tai"] = os.path.join(cho, os.path.basename(goc))
                xoa.append(lo)
            if bo:
                if m.get("da_tai") and os.path.dirname(os.path.dirname(os.path.abspath(m["da_tai"]))) == os.path.abspath(tam):
                    shutil.rmtree(os.path.dirname(m["da_tai"]), ignore_errors=True)
                muc.remove(m)
            else:
                m.update(trang_thai="cho", lo="", loi="")
            n += 1
        return n
    n = hang_doi.sua(HANG_DOI, sua)
    if bo and os.path.exists(HD_TAM):
        os.remove(HD_TAM)
    giu = {m.get("lo") for m in hang_doi.doc(HANG_DOI)}
    for lo in xoa:                                         # thư mục video làm dở (chưa có chữ, chưa chạy gì) → bỏ, lần sau tạo lại sạch
        p = os.path.join(LO, lo)
        if lo and lo not in giu and os.path.isdir(p) and not os.path.exists(p + "/lam-viec/kiemtra/dp"):
            shutil.rmtree(p, ignore_errors=True)
    _dem.pop("ps", None)
    return {"ok": True, "msg": ("Đã dừng lấy video và bỏ %d video chưa lấy khỏi danh sách." % n) if bo
            else "Đã tạm dừng lấy video (%d video còn chờ). Bấm ▶ Lấy tiếp để làm tiếp." % n}


def api_hang_doi_tiep(_d):
    if os.path.exists(HD_TAM):
        os.remove(HD_TAM)
    if not any(m["trang_thai"] == "cho" for m in hang_doi.doc(HANG_DOI)):
        return {"ok": False, "msg": "Không còn video nào chờ lấy."}
    r = chay_nen("hang_doi", lam_hang_doi)
    if r["ok"] and cai_dat_may()["tu_chay"]:
        return {"ok": True, "msg": "Đã bắt đầu — máy làm xong video này mới lấy video kế tiếp."}
    return {"ok": True, "msg": "Đang lấy tiếp các video còn chờ." if r["ok"] else "Khâu lấy video đang chạy rồi."}


def api_tam_ngung_lo(d):
    """TẠM DỪNG một video đang chạy: mọi tiến trình của nó đứng yên (không chiếm CPU), bấm Tiếp tục thì chạy tiếp đúng chỗ đang dở."""
    ten, W = _W(d)
    dau = W + "/kiemtra/tam_ngung.txt"
    pids = [may.pid_that("%s/kiemtra/dc/pid_%s.txt" % (W, k)) for k in ("dieu_phoi", "day_chuyen")]
    if d.get("tiep"):
        if os.path.exists(dau):
            for pid in reversed(pids):
                may.ngung_cay(pid, tiep=True)
            os.remove(dau)
        return {"ok": True, "msg": "Video %s chạy tiếp từ chỗ đang dở." % ten}
    if os.path.exists(dau):
        return {"ok": True, "msg": "Video %s đang tạm dừng rồi." % ten}
    if not may.tien_trinh_song(pids[0]):
        return {"ok": False, "msg": "Video %s không chạy nên không có gì để tạm dừng." % ten}
    for pid in pids:
        may.ngung_cay(pid)
    open(dau, "w", encoding="utf-8").write(time.strftime("%H:%M %d/%m"))
    return {"ok": True, "msg": "Đã tạm dừng video %s — máy không làm gì cho video này cho tới khi bạn bấm ▶ Tiếp tục." % ten}


def api_chay_lo(d):
    ten, W = _W(d)
    song = may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_dieu_phoi.txt"))
    if os.path.exists(W + "/kiemtra/tam_ngung.txt"):
        r = api_tam_ngung_lo({"lo": ten, "tiep": True})
        if song:
            return r                                       # tiến trình còn đứng yên → chạy tiếp; đã tắt từ lâu (17/12/2026: 18 video) → bật lại ở dưới
    if song:
        return {"ok": False, "msg": "Video %s đang chạy rồi." % ten}
    if (sua_mau_tt(W) or {}).get("chay"):
        return {"ok": False, "msg": "Video %s đang được sửa màu — chờ xong (vài phút) rồi bấm lại." % ten}
    if os.path.exists(W + "/" + luot.DAU_HANG) and luot.dang_lam(tru=ten):
        return {"ok": True, "msg": "Video %s đang xếp hàng rồi — tới lượt sẽ tự chạy." % ten}
    if os.path.exists(W + "/kiemtra/tam_dung.txt"):
        os.remove(W + "/kiemtra/tam_dung.txt")
    os.makedirs(W + "/kiemtra/dp", exist_ok=True)
    if not d.get("giu_loi"):                               # bấm ▶ Chạy = làm lại cả video lỗi (30/11/2026: bấm Chạy mà dấu "AI hỏng 2 lần" còn đó
        api_thu_lai({"lo": ten})                           # nên máy bỏ qua ngay, người dùng tưởng Chạy không có tác dụng)
    may.dung_cay(may.pid_that(W + "/kiemtra/dc/pid_day_chuyen.txt"))   # dây chuyền cũ còn sót (bộ điều phối đã tắt) → bật lại cho sạch
    with _khoa_chay, luot.xet_cho():
        dang = luot.dang_lam(tru=ten)
        if len(dang) + luot.dang_lay() >= may.so_cung_luc():   # đủ số video chạy cùng lúc (Cài đặt x1–x4) → chỉ xếp hàng, không bật tiến trình nào
            luot.xep(ten)
            return {"ok": True, "msg": "Video %s đã xếp hàng — đang làm %s, tới lượt sẽ tự chạy." % (ten, dang[0] if dang else "video đang lấy về")}
        luot.bo_xep(ten)
        luot.bat(ten)
    return {"ok": True, "msg": "Đã bắt đầu chạy video %s (máy + AI). Đóng ứng dụng thì máy vẫn chạy tiếp." % ten}


_khoa_chay = threading.Lock()


def lam_xep_hang():
    """Vài giây một lần: không còn video nào đang làm mà hàng còn video → bật video kế tiếp (phòng khi video đang làm bị bấm Dừng)."""
    try:
        with _khoa_chay:
            luot.goi_ke_tiep()
    except Exception:                                      # noqa: BLE001
        pass
    try:
        lam_sua_mau_hang()
    except Exception:                                      # noqa: BLE001
        pass


def api_dung_lo(d):
    ten, W = _W(d)
    luot.bo_xep(ten)                                       # đang xếp hàng thì rời hàng
    api_mau_bo_hang({"lo": ten})                           # đang chờ sửa màu thì rời hàng sửa màu
    for k in ("dieu_phoi", "day_chuyen", "sua_mau"):
        may.dung_cay(may.pid_that("%s/kiemtra/dc/pid_%s.txt" % (W, k)))
    open(W + "/kiemtra/tam_dung.txt", "w", encoding="utf-8").write("bạn bấm Dừng lúc %s" % time.strftime("%H:%M %d/%m"))
    if os.path.exists(W + "/kiemtra/tam_ngung.txt"):
        os.remove(W + "/kiemtra/tam_ngung.txt")
    _dem.pop("ps", None)
    return {"ok": True, "msg": "Đã dừng video %s. Bấm Chạy để làm tiếp từ chỗ đang dở." % ten}


def api_thu_lai(d):
    """Xoá dấu lỗi của lô (AI hỏng, bước máy lỗi) để lần Chạy tới làm lại các video đó."""
    ten, W = _W(d)
    n = 0
    for thu_muc, mau in ((W + "/kiemtra/dp", r"(bt_hong|xl_hong|bt_dem|xl_dem|sua_dem)_\d+\.txt"), (W + "/kiemtra/dc", r"\w+_loi_\d+\.done")):
        for f in os.listdir(thu_muc) if os.path.isdir(thu_muc) else []:
            if re.fullmatch(mau, f):
                os.remove(os.path.join(thu_muc, f)); n += 1
    return {"ok": True, "msg": "Đã xoá %d dấu lỗi của video %s — bấm Chạy để làm lại." % (n, ten)}


def _can_dung_lai(W, cho_ds, mo):
    """Các video ĐÃ DỰNG (bằng cảnh tạm / bỏ khe) mà nay cảnh thật đã có link → dựng lại được. Dấu: video có cảnh chờ đã có link,
    đã có kiemtra/dc/dung_N.done, và lô đang khoá chờ cảnh (hoặc mới mở khoá sau lần dựng đó)."""
    kq = set()
    for c in cho_ds:
        d = "%s/kiemtra/dc/dung_%s.done" % (W, c.get("clip"))
        if c.get("co") and os.path.exists(d) and (not mo or os.path.getmtime(W + "/kiemtra/canh_du.done") > os.path.getmtime(d)):
            kq.add(int(c["clip"]))
    return sorted(kq)


def dung_lai(ghi, ten, W):
    """Tải cảnh mới về + mở khoá, xoá dấu "đã dựng" của các video có cảnh mới, rồi chạy lô: máy ghép cảnh thật vào và dựng lại."""
    cho = doc_json(W + "/kiemtra/canh_cho.json", {}) or {}
    clips = sorted({int(c["clip"]) for c in cho.values() if os.path.exists("%s/kiemtra/dc/dung_%s.done" % (W, c.get("clip")))})
    if not clips:
        ghi("Không có video nào cần dựng lại."); return
    chay_script(ghi, [may.PY, S + "/dong_bo_kho.py", "--mo-khoa"], {"DSV_BATCH": W})
    if not os.path.exists(W + "/kiemtra/canh_du.done"):
        ghi("Chưa dựng lại: vẫn còn cảnh chưa có link (hoặc link tải lỗi) — xem dòng báo ở trên."); return
    for n in clips:
        for f in ("dung_%d.done" % n, "dung_loi_%d.done" % n):
            if os.path.exists("%s/kiemtra/dc/%s" % (W, f)):
                os.remove("%s/kiemtra/dc/%s" % (W, f))
    ghi("Dựng lại video %s với cảnh mới: %s" % (", ".join(map(str, clips)), api_chay_lo({"lo": ten})["msg"]))


def api_dung_lai(d):
    ten, W = _W(d)
    if may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_dieu_phoi.txt")):
        return {"ok": False, "msg": "Video %s đang chạy — chờ xong rồi bấm lại." % ten}
    return chay_nen("mo_khoa", dung_lai, ten, W)


def mo_khoa_nhom(ghi, ds, tam):
    """Người dùng báo đã tạo xong cảnh: với từng video đang dừng chờ cảnh — tải cảnh mới về, mở khoá, rồi cho chạy tiếp các bước sau
    (dựng). Video nào còn cảnh chưa có link thì báo rõ và vẫn dừng (trừ khi tam=True: dựng bằng cảnh tạm)."""
    xong = con = 0
    for ten in ds:
        W = "%s/%s/lam-viec" % (LO, ten)
        ghi("— %s" % ten)
        try:
            if os.path.exists(W + "/kiemtra/canh_thieu_chua_ghi.json"):   # cảnh thiếu chưa ghi được lên Sheet (lúc đó chưa đăng nhập Google): ghi nốt
                chay_script(ghi, [may.PY, S + "/gom_canh_thieu.py"], {"DSV_BATCH": W})
        except RuntimeError as e:
            ghi("✗ %s" % e)
        try:
            chay_script(ghi, [may.PY, S + "/dong_bo_kho.py", "--mo-khoa"] + (["--thieu-van-dung"] if tam else []), {"DSV_BATCH": W})
        except RuntimeError as e:
            ghi("✗ %s" % e)
        if not os.path.exists(W + "/kiemtra/canh_du.done"):
            con += 1
            continue
        xong += 1
        if not may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_dieu_phoi.txt")):   # bộ điều phối của video đã tắt (dừng tay / tắt máy): bật lại để dựng
            ghi(api_chay_lo({"lo": ten})["msg"])
    ghi("Xong: %d video chạy tiếp sang bước dựng%s." % (xong, ", %d video CÒN THIẾU CẢNH nên vẫn dừng — dán link cảnh vào Kho Thần Kinh rồi bấm lại, hoặc bấm “Dựng bằng cảnh tạm”" % con if con else ""))


def api_mo_khoa_nhom(d):
    ds = [t for t in (d.get("los") or []) if t in ds_lo() and os.path.exists("%s/%s/lam-viec/config.json" % (LO, t))]
    if not ds:
        return {"ok": False, "msg": "Không có video nào đang chờ cảnh."}
    return chay_nen("mo_khoa", mo_khoa_nhom, ds, bool(d.get("tam")))


def api_canh_dung_san(d):
    """Cảnh máy báo THIẾU nhưng kho đã có cảnh dùng được: người dùng chọn một cảnh gợi ý → các khe đang chờ cảnh mới đó dùng
    luôn cảnh có sẵn (bỏ khỏi danh sách chờ tạo); dòng trên Kho Thần Kinh (chưa có link) ghi chú "không cần tạo"."""
    tk_thieu, so = str(d.get("tk") or ""), str(d.get("so") or "")
    if not so or not tk_thieu:
        return {"ok": False, "msg": "Thiếu thông tin cảnh."}
    sua, ten_cs = 0, ""
    for c in d.get("can") or []:
        ten, W = _W({"lo": c.get("lo")})
        n, giay = int(c.get("clip") or 1), float(c.get("giay") or 0)
        p = "%s/bt/clip%d.json" % (W, n)
        bt = doc_json(p)
        if not bt:
            continue
        for s in bt.get("slots", []):
            if s.get("thieu") and abs(float(s.get("src_a", -1)) - giay) < 0.06:
                g = next((x for x in s.get("goi_y") or [] if str(x.get("so")) == so), {"so": so})
                ten_cs = g.get("ten", "")
                s["clip"] = so; s["khop"] = {"so": so, "tk": g.get("tk", ""), "ten": ten_cs, "diem": g.get("diem"), "nguoi_chon": True}
                s.pop("thieu", None); s.pop("goi_y", None); sua += 1
        json.dump(bt, open(p + ".tam", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tam", p)
        pc = W + "/kiemtra/canh_cho.json"
        cho = doc_json(pc, {}) or {}
        cho = {k: v for k, v in cho.items() if not (int(v.get("clip", 0)) == n and abs(float(v.get("src_a", -1)) - giay) < 0.06)}
        json.dump(cho, open(pc, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not sua:
        return {"ok": False, "msg": "Không tìm thấy khe nào đang chờ cảnh này."}
    con_can = any(e.get("tk") == tk_thieu for l in ds_lo() for e in (doc_json("%s/%s/lam-viec/kiemtra/canh_cho.json" % (LO, l), {}) or {}).values())
    ghi_chu = ""
    if not con_can:                                        # không video nào còn chờ dòng này: ghi chú trên Sheet để khỏi tạo thừa
        try:
            hang = kho_tk.tu_hang(gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG))
            r = next((x for x in hang if x["tk"] == tk_thieu and not x["link"]), None)
            if r:
                gf.ghi_vung(kho_tk.SHEET_ID, "'%s'!I%d" % (kho_tk.TAB, r["dong"]), [["Không cần tạo – đã dùng cảnh có sẵn %s %s (%s)" % (so, ten_cs, time.strftime("%d/%m/%Y"))]])
                ghi_chu = " Đã ghi chú dòng %s trên Kho Thần Kinh là không cần tạo." % tk_thieu
        except Exception as e:                            # noqa: BLE001
            ghi_chu = " (Chưa ghi chú được lên Sheet: %s)" % str(e)[:100]
    _dem.clear()
    return {"ok": True, "msg": "Đã dùng cảnh có sẵn %s cho %d khe.%s" % (so, sua, ghi_chu)}


def api_mo_khoa(d):
    ten, W = _W(d)
    lenh = [may.PY, S + "/dong_bo_kho.py", "--mo-khoa"] + (["--thieu-van-dung"] if d.get("tam") else [])
    return chay_nen("mo_khoa", chay_script, lenh, {"DSV_BATCH": W})


def giao_lo(ghi, W, thu_muc, ghi_chu, ds):
    gf.can_dang_nhap("giao video lên Drive")
    for n in ds:
        ghi("— video %s" % n)
        chay_script(ghi, [may.PY, S + "/giao_drive.py", str(n), "--thu-muc", thu_muc, "--ghi-chu", ghi_chu], {"DSV_BATCH": W})
        try:
            chay_script(ghi, [may.PY, S + "/cong_lan_dung.py", str(n)], {"DSV_BATCH": W})
        except RuntimeError as e:                          # cộng số lần dùng lỗi không làm hỏng việc giao
            ghi("  (chưa cộng được số lần dùng cảnh: %s)" % e)


def api_giao(d):
    ten, W = _W(d)
    thu_muc, ghi_chu = str(d.get("thu_muc") or "").strip(), str(d.get("ghi_chu") or "").strip()
    thu_muc = thu_muc or ten_goc((nguon_cua_lo().get(ten) or {}).get("link", ""))   # mặc định: tên thư mục Drive của link video gốc
    ghi_chu = ghi_chu or thu_muc
    if not thu_muc or not ghi_chu:
        return {"ok": False, "msg": "Cần tên thư mục trên Drive và ghi chú cho sheet."}
    tt = gf.trang_thai()
    if not tt["ok"]:
        return {"ok": False, "msg": "Chưa đăng nhập Google — mở Cài đặt → Đăng nhập Google rồi giao lại."}
    if tt.get("dich_vu"):
        return {"ok": False, "msg": "Chưa giao được: ứng dụng đang dùng “tài khoản máy” — loại này Google không cho tải video lên Drive. "
                                    "Mở Cài đặt → Kết nối Google → Đăng nhập Google bằng Gmail của bạn rồi giao lại."}
    da = set(open(W + "/kiemtra/da_giao_drive.txt").read().split()) if os.path.exists(W + "/kiemtra/da_giao_drive.txt") else set()
    ds = [str(n) for n in (d.get("ds") or sorted(int(k) for k in doc_json(W + "/clips.json", {})))
          if os.path.exists("%s/kiemtra/dc/dung_%s.done" % (W, n)) and (str(n) not in da or d.get("giao_lai"))]
    cl = claude_lam.doc(W)
    cho_claude = [n for n in ds if n in cl and cl[n]["tt"] != "xong"]
    ds = [n for n in ds if n not in cho_claude]
    if cho_claude and not ds:
        return {"ok": False, "msg": "Video %s để Claude làm: chưa có video của Claude nên không gửi lên Drive." % ten}
    if not ds:
        return {"ok": False, "msg": "Không có video nào dựng xong mà chưa giao."}
    return chay_nen("giao:" + ten, giao_lo, W, thu_muc, ghi_chu, ds)


# ------------------------------------------------------------------ ô "Claude làm": Claude (khung chat) lấy bản thô, làm xong báo lại
def api_claude_ds(_d):
    """Các video đã dựng bản thô, đang chờ Claude làm (hoặc Claude đang làm dở) + đường dẫn file cần dùng."""
    ds = []
    for ten in ds_lo():
        W = "%s/%s/lam-viec" % (LO, ten); giao_dir = (doc_json(W + "/config.json") or {}).get("deliver", "")
        for n, x in claude_lam.doc(W).items():
            if x["tt"] != "xong" and os.path.exists("%s/kiemtra/dc/dung_%s.done" % (W, n)):
                ds.append({"lo": ten, "n": n, "tt": x["tt"], "luc": x["luc"], "video": "%s/final/clip%s.mp4" % (giao_dir, n), "phu_de": "%s/final/clip%s.srt" % (giao_dir, n),
                           "moc_canh": claude_lam.tep_moc(giao_dir + "/final", n), "tep_ra": claude_lam.tep_ra(giao_dir, n)})
    return {"ok": True, "ds": ds, "msg": ""}


def api_claude_muc(d):
    """Claude báo tiến độ một video: hanh = "lay" (đã lấy, đang làm) | "xong" (video mới nằm ở tep_ra) → tự gửi bản đó lên Drive."""
    ten, W = _W(d)
    n, hanh, cl = str(d.get("n") or "1"), d.get("hanh"), claude_lam.doc(W)
    if hanh not in ("lay", "xong"):
        return {"ok": False, "msg": "hanh phải là lay hoặc xong."}
    if n not in cl or not os.path.exists("%s/kiemtra/dc/dung_%s.done" % (W, n)):
        return {"ok": False, "msg": "Video %s chưa dựng xong hoặc không phải video để Claude làm." % ten}
    if VIEC.get("giao:" + ten, {}).get("dang"):
        return {"ok": False, "msg": "Đang gửi video %s lên Drive, đợi xong đã." % ten}
    if hanh == "lay":
        claude_lam.dat(W, n, "lay")
        return {"ok": True, "msg": "Đã ghi: Claude đang làm video %s." % ten}
    if cl[n]["tt"] == "cho":                               # chưa lấy, hoặc vừa dựng lại / sửa màu sau khi Claude lấy
        return {"ok": False, "msg": "Video %s có bản dựng mới mà Claude chưa lấy — báo lay rồi làm từ bản mới." % ten}
    ra = claude_lam.tep_ra((doc_json(W + "/config.json") or {}).get("deliver", ""), n)
    if not os.path.exists(ra):
        return {"ok": False, "msg": "Không thấy video của Claude ở %s" % ra}
    claude_lam.dat(W, n, "xong", ra)
    r = api_giao({"lo": ten, "ds": [n], "giao_lai": True})
    return {"ok": True, "msg": "Claude đã làm xong video %s. %s" % (ten, "Đang gửi lên Drive." if r["ok"] else "Chưa gửi lên Drive: " + r["msg"])}


# ------------------------------------------------------------------ chọn file trên máy
def hop_chon_tep(nhieu=True, loai=("Video (*.mp4;*.mov)",)):
    """Mở hộp chọn file của hệ điều hành → danh sách đường dẫn (rỗng nếu người dùng bấm Huỷ)."""
    if CUA_SO is not None:
        import webview
        kq = CUA_SO.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=nhieu, file_types=loai)
        return [p.replace("\\", "/") for p in (kq or [])]
    import tkinter
    from tkinter import filedialog
    goc = tkinter.Tk(); goc.withdraw(); goc.attributes("-topmost", True)
    kieu = [(t.split(" (")[0], t.split("(")[1].rstrip(")").replace(";", " ")) for t in loai]
    kq = filedialog.askopenfilenames(parent=goc, filetypes=kieu) if nhieu else [filedialog.askopenfilename(parent=goc, filetypes=kieu)]
    goc.destroy()
    return [p.replace("\\", "/") for p in kq if p]


def api_chon_tep(_d):
    co, ds = da_co(), []
    for p in hop_chon_tep():
        w, h, dai = may.thong_tin_video(p)
        if not w:
            continue
        ten = os.path.basename(p)
        ds.append({"id": "tep-" + hashlib.md5(p.encode("utf-8")).hexdigest()[:16], "ten": ten, "thu_muc": os.path.dirname(p), "duong_dan": p,
                   "kich_thuoc": os.path.getsize(p), "dai": dai, "rong": w, "cao": h, "ngang": w > h, "da_lam": co.get(ten, "")})
    if not ds:
        return {"ok": False, "msg": ""}
    return {"ok": True, "ten": "File trên máy", "ds": ds, "msg": "%d video." % len(ds)}


# ------------------------------------------------------------------ cài đặt: AI, Google, máy
def cai_dat_may():
    cd = may.cai_dat()
    return {"du_lieu": HOME, "thu_muc_giao": may.GIAO, "tu_chay": cd.get("tu_chay", True), "so_video_cung_luc": may.so_cung_luc(), "tu_mo_khoa_canh": cd.get("tu_mo_khoa_canh", True), "dung_canh_co_san": cd.get("dung_canh_co_san", False), "an_tieu_de": cd.get("an_tieu_de", False), "claude_lam": cd.get("claude_lam", False),
            "nguoi_edit": cd.get("nguoi_edit", "Hải Claude"), "kho_ma": may.GOC,
            "soat_bat": (cd.get("soat_phu_de") or {}).get("bat", True),
            "soat_tu": "; ".join("%s = %s" % kv for kv in ((cd.get("soat_phu_de") or {}).get("tu_mac_dinh", {"Thạc sĩ Đức": "Thạc sĩ Anh Đức"})).items())}


def api_may_luu(d):
    cd = may.cai_dat()
    for k in ("tu_chay", "tu_mo_khoa_canh", "dung_canh_co_san", "an_tieu_de", "claude_lam"):
        if k in d:
            cd[k] = bool(d[k])
    if str(d.get("so_video_cung_luc") or "") in ("1", "2", "3", "4"):
        cd["so_video_cung_luc"] = int(d["so_video_cung_luc"])
    if str(d.get("nguoi_edit") or "").strip():
        cd["nguoi_edit"] = str(d["nguoi_edit"]).strip()[:60]
    if "soat_bat" in d or "soat_tu" in d:                  # soát chính tả phụ đề: bật/tắt AI + bảng từ mặc định "sai = đúng; sai = đúng"
        sp = dict(cd.get("soat_phu_de") or {})
        if "soat_bat" in d:
            sp["bat"] = bool(d["soat_bat"])
        if "soat_tu" in d:
            tu = {}
            for cap in re.split(r"[;\n]", str(d["soat_tu"])):
                if "=" in cap:
                    a, b = (x.strip() for x in cap.split("=", 1))
                    if a and b and a != b:
                        tu[a[:60]] = b[:80]
            sp["tu_mac_dinh"] = tu
            sp["ten_dung"] = sorted(set(tu.values())) or sp.get("ten_dung") or ["Thạc sĩ Anh Đức"]
        cd["soat_phu_de"] = sp
    may.luu_cai_dat(cd)
    if "claude_lam" in d:
        return {"ok": True, "msg": "Claude làm: các video dựng từ bây giờ sẽ không có phụ đề, không có tiếng hiệu ứng và chờ Claude làm xong mới gửi lên Drive." if cd["claude_lam"]
                else "Trở lại như thường: các video dựng từ bây giờ có đủ phụ đề và tiếng hiệu ứng."}
    return {"ok": True, "msg": "Đã lưu."}


# ------------------------------------------------------------------ chỉnh màu tổng thể (bước "Chỉnh màu" của dây chuyền — scripts/chinh_mau.py)
MAU_MAC_DINH = {"bat": True, "sang": 12, "tuong_phan": 8, "suc_song": 12, "nhiet": 0, "trang": 35, "vung_toi": 0, "cay": 0,   # "Màu B": màu máy Mac bớt hồng — người dùng duyệt trên video MVI_4243, 02/01/2027
                "mat_bat": True, "mat_hong": -10, "mat_am": 4, "mat_sang": 6}                            # chỉnh riêng da mặt (5/12/2026)
KHOANG_MAU = {"sang": (-100, 100), "tuong_phan": (-100, 100), "suc_song": (-100, 100), "nhiet": (-100, 100), "trang": (0, 100), "vung_toi": (0, 100), "cay": (0, 100),
              "mat_hong": (-100, 100), "mat_am": (-100, 100), "mat_sang": (-100, 100)}


def _mau_sach(d):
    """Chỉ giữ 4 thông số chỉnh màu tổng thể (+ bật/tắt), kẹp trong khoảng cho phép."""
    kq = dict(MAU_MAC_DINH)
    if d:                                                    # số lưu từ trước khi có hai thanh mới: coi như 0
        kq.update(vung_toi=0, cay=0)
    else:
        return kq
    for k, (a, b) in KHOANG_MAU.items():
        try:
            kq[k] = int(max(a, min(b, round(float((d or {}).get(k, kq[k]))))))
        except (TypeError, ValueError):
            pass
    kq["bat"] = bool((d or {}).get("bat", True))
    kq["mat_bat"] = bool((d or {}).get("mat_bat", False))
    return kq


def mau_tom_tat():
    return {"tham": _mau_sach(may.cai_dat().get("lam_dep")), "mac_dinh": MAU_MAC_DINH}


def api_mau_luu(d):
    cd = may.cai_dat(); cd["lam_dep"] = _mau_sach(d.get("tham")); may.luu_cai_dat(cd)
    return {"ok": True, "msg": "Đã lưu thông số chỉnh màu. Các video làm từ bây giờ sẽ dùng thông số này."}


def api_mau_xem(d):
    """Ảnh TRƯỚC | SAU của một khung hình với thông số đang chỉnh (chưa cần lưu) — chinh_mau.py --preview, vài giây."""
    ten, W = _W(d)
    n = int(d.get("clip") or 1)
    src = "%s/prep_mau/clip%d.mp4" % (W, n)
    if not os.path.exists(src):
        return {"ok": False, "msg": "Video này chưa qua bước cân màu nên chưa xem thử được — chờ thêm vài phút."}
    try:
        giay = max(0.0, float(d.get("giay") or 5))
    except (TypeError, ValueError):
        giay = 5.0
    ra = "%s/kiemtra/xem_mau.png" % W
    r = subprocess.run([may.PY, S + "/chinh_mau.py", src, ra, "--preview", "%.2f" % giay], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=W, creationflags=may.KHONG_CUA_SO, timeout=300,
                       env=dict(os.environ, DSV_LAM_DEP=json.dumps(_mau_sach(d.get("tham"))), PYTHONUTF8="1"))
    if r.returncode or not os.path.exists(ra):
        return {"ok": False, "msg": "Không tạo được ảnh xem thử: %s" % (r.stdout + r.stderr).strip()[-300:]}
    day = os.path.splitext(ra)[0] + "_day.jpg"              # cả khung hình trước | sau — bấm vào ảnh xem thử để mở
    return {"ok": True, "anh": tep(ra) + "&t=%d" % time.time(), "day": tep(day) + "&t=%d" % time.time() if os.path.exists(day) else "", "msg": ""}


def am_tom_tat():
    import am_thanh
    return {"tham": am_thanh.sach(may.cai_dat().get("am_thanh")), "mac_dinh": am_thanh.MAC_DINH}


def api_am_luu(d):
    import am_thanh
    cd = may.cai_dat(); cd["am_thanh"] = am_thanh.sach(d.get("tham")); may.luu_cai_dat(cd)
    return {"ok": True, "msg": "Đã lưu âm lượng. Các video dựng từ bây giờ sẽ dùng mức này."}


def _nhac_cua(W, n):
    c = doc_json(W + "/config.json", {}) or {}
    return (c.get("music_map") or {}).get(str(n)) or c.get("music_bed") or ""


def api_am_nghe(d):
    """Trộn thử 25 giây của một video ĐÃ DỰNG với mức âm lượng đang chỉnh (chưa cần lưu) → file để nghe ngay trong ứng dụng."""
    import am_thanh
    ten, W = _W(d)
    n = int(d.get("clip") or 1)
    if not os.path.exists("%s/final/clip%d.mp4" % (W, n)):
        return {"ok": False, "msg": "Video này chưa dựng xong nên chưa nghe thử được — chọn một video đã dựng."}
    try:
        giay = max(0.0, float(d.get("giay") or 20))
    except (TypeError, ValueError):
        giay = 20.0
    ra = "%s/kiemtra/nghe_thu.m4a" % W
    r = subprocess.run([may.PY, S + "/music_bed.py", "--nghe", str(n), _nhac_cua(W, n), "%.1f" % giay, ra], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=W, creationflags=may.KHONG_CUA_SO, timeout=300,
                       env=dict(os.environ, DSV_BATCH=W, DSV_AM_THANH=json.dumps(am_thanh.sach(d.get("tham"))), PYTHONUTF8="1"))
    if r.returncode or not os.path.exists(ra):
        return {"ok": False, "msg": "Không tạo được đoạn nghe thử: %s" % (r.stdout + r.stderr).strip()[-300:]}
    return {"ok": True, "tieng": tep(ra) + "&t=%d" % time.time(), "nhac": os.path.splitext(os.path.basename(_nhac_cua(W, n)))[0], "msg": ""}


def api_am_lam_lai(d):
    """Dựng lại một video theo mức âm lượng ĐÃ LƯU (bước dựng trộn lại nhạc + chuẩn hoá độ to)."""
    ten, W = _W(d)
    if may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_dieu_phoi.txt")) or os.path.realpath(W) in day_chuyen_dang_chay(moi=True):
        return {"ok": False, "msg": "Video %s đang chạy — bấm ■ Dừng trước, rồi bấm lại." % ten}
    co = False
    for n in (doc_json(W + "/clips.json") or {}):
        for f in ("dung_%s.done" % n, "dung_loi_%s.done" % n):
            if os.path.exists("%s/kiemtra/dc/%s" % (W, f)):
                os.remove("%s/kiemtra/dc/%s" % (W, f)); co = True
    if not co:
        return {"ok": False, "msg": "Video %s chưa dựng — khi dựng nó sẽ tự dùng mức âm lượng đã lưu." % ten}
    them = " Video này đã giao lên Drive — dựng xong bấm ⬆ Giao để thay bản trên Drive." if os.path.exists(W + "/kiemtra/da_giao_drive.txt") else ""
    return {"ok": True, "msg": "Dựng lại %s với âm lượng đã lưu: %s%s" % (ten, api_chay_lo({"lo": ten})["msg"], them)}


def sua_mau_tt(W):
    """Tiến độ lần "chỉ sửa màu" gần nhất của một video (sua_mau.py ghi kiemtra/sua_mau.json); chưa từng chạy → None."""
    d = doc_json(W + "/kiemtra/sua_mau.json")
    if not d:
        return None
    chay = bool(may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_sua_mau.txt")))
    if not chay and not d.get("xong"):                     # tiến trình tắt giữa chừng (bấm Dừng, tắt máy)
        d = dict(d, loi="bị dừng giữa chừng — bấm lại để làm lại", xong=os.path.getmtime(W + "/kiemtra/sua_mau.json"))
    return {"chay": chay, "buoc": d.get("buoc") or "", "bat_dau": d.get("bat_dau"), "xong": d.get("xong"), "loi": d.get("loi")}


def _sua_mau_clips(W):
    """Các clip của một video ĐÃ DỰNG XONG, đủ file để chỉ sửa màu (sua_mau.py); chưa đủ → []."""
    try:
        clips = sorted(int(n) for n in (doc_json(W + "/clips.json") or {}))
    except ValueError:
        return []
    du = all(os.path.exists("%s/kiemtra/dc/dung_%d.done" % (W, n)) and os.path.exists("%s/final_ok/clip%d.mp4" % (W, n))
             and os.path.exists("%s/prep_mau/clip%d.mp4" % (W, n)) and os.path.exists("%s/prep_dn/clip%d.mp4" % (W, n)) for n in clips)
    return clips if du else []


SUA_MAU_HANG = HOME + "/.sua_mau_hang.json"                 # tên các video chờ sửa màu, theo thứ tự (giữ qua lần mở ứng dụng)
_khoa_sua_mau = threading.Lock()


def sua_mau_hang():
    return [t for t in (doc_json(SUA_MAU_HANG, []) or []) if isinstance(t, str)]


def _ghi_sua_mau_hang(ds):
    json.dump(ds, open(SUA_MAU_HANG, "w", encoding="utf-8"), ensure_ascii=False)


def lam_sua_mau_hang():
    """Hàng chờ sửa màu: mỗi lúc MỘT video. Không video nào đang sửa màu mà hàng còn → bật video đầu hàng."""
    with _khoa_sua_mau:
        ds = sua_mau_hang()
        if not ds:
            return
        for t in ds_lo():
            if (sua_mau_tt("%s/%s/lam-viec" % (LO, t)) or {}).get("chay"):
                return
        ten = ds.pop(0); _ghi_sua_mau_hang(ds)
        try:
            api_mau_lam_lai({"lo": ten, "chi_nhanh": True})
        except Exception:                                  # noqa: BLE001 — video đã bị xoá/dọn: bỏ qua, lần sau làm video kế
            pass


def api_mau_nhieu(d):
    """Sửa màu NHIỀU video đã dựng xong: xếp vào hàng chờ, máy làm lần lượt từng video (người dùng 04/12/2026)."""
    co, bo = [], []
    with _khoa_sua_mau:
        ds = sua_mau_hang()
        for ten in d.get("ds") or []:
            W = "%s/%s/lam-viec" % (LO, ten)
            if ten not in ds_lo() or not _sua_mau_clips(W) or may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_dieu_phoi.txt")):
                bo.append(ten); continue
            if ten not in ds and not (sua_mau_tt(W) or {}).get("chay"):
                ds.append(ten)
            co.append(ten)
        _ghi_sua_mau_hang(ds)
    lam_sua_mau_hang()
    if not co:
        return {"ok": False, "msg": "Không video nào sửa màu được: chỉ sửa được video đã dựng xong và không đang chạy."}
    return {"ok": True, "msg": "Đã xếp %d video vào hàng sửa màu — máy làm lần lượt, mỗi video khoảng 4–5 phút (tổng khoảng %d phút).%s"
            % (len(co), round(len(co) * 4.7), " Bỏ qua %d video chưa dựng xong hoặc đang chạy." % len(bo) if bo else "")}


def api_mau_bo_hang(d):
    """Bỏ các video CHƯA tới lượt khỏi hàng sửa màu (video đang sửa vẫn làm nốt). Có "lo" thì chỉ bỏ video đó."""
    with _khoa_sua_mau:
        ds = sua_mau_hang()
        con = [t for t in ds if d.get("lo") and t != d.get("lo")]
        _ghi_sua_mau_hang(con)
    return {"ok": True, "msg": "Đã bỏ %d video khỏi hàng sửa màu." % (len(ds) - len(con))}


def api_mau_lam_lai(d):
    """Làm lại bước Làm đẹp hình (và dựng lại nếu đã dựng) cho một video theo thông số ĐÃ LƯU."""
    ten, W = _W(d)
    if may.tien_trinh_song(may.pid_that(W + "/kiemtra/dc/pid_dieu_phoi.txt")) or os.path.realpath(W) in day_chuyen_dang_chay(moi=True):
        return {"ok": False, "msg": "Video %s đang chạy — bấm ■ Dừng trước, rồi bấm lại." % ten}
    if (sua_mau_tt(W) or {}).get("chay"):
        return {"ok": False, "msg": "Video %s đang được sửa màu rồi — chờ xong đã." % ten}
    clips = _sua_mau_clips(W)
    if clips:
        # video ĐÃ DỰNG XONG: chỉ làm lại lớp hình người nói rồi ghép lại (sua_mau.py) — không cắt lại, không đo kiểm lại (04/12/2026)
        if os.path.exists(W + "/kiemtra/sua_mau.json"):
            os.remove(W + "/kiemtra/sua_mau.json")
        p = subprocess.Popen([may.PY, "-X", "utf8", S + "/sua_mau.py"] + [str(n) for n in clips], cwd=S,
                             env=dict(os.environ, DSV_BATCH=W, PYTHONUTF8="1"), stdin=subprocess.DEVNULL,
                             stdout=open(W + "/kiemtra/sua_mau.out", "a", encoding="utf-8"), stderr=subprocess.STDOUT,
                             creationflags=may.KHONG_CUA_SO, start_new_session=not may.WIN)
        open(W + "/kiemtra/dc/pid_sua_mau.txt", "w").write(str(p.pid))
        them = " Video này đã giao lên Drive — sửa xong bấm ⬆ Giao để thay bản trên Drive." if os.path.exists(W + "/kiemtra/da_giao_drive.txt") else ""
        return {"ok": True, "nhanh": True, "msg": "Đang sửa màu video %s theo thông số đã lưu — chỉ làm lại phần hình, khoảng 4–5 phút.%s" % (ten, them)}
    if d.get("chi_nhanh"):
        return {"ok": False, "msg": "Video %s chưa dựng xong nên chưa sửa màu nhanh được." % ten}
    n_xoa = 0
    for n in (doc_json(W + "/clips.json") or {}):
        for f in ("lamdep_%s.done" % n, "lamdep_loi_%s.done" % n, "dung_%s.done" % n, "dung_loi_%s.done" % n):
            if os.path.exists("%s/kiemtra/dc/%s" % (W, f)):
                os.remove("%s/kiemtra/dc/%s" % (W, f)); n_xoa += 1
    if os.path.exists(W + "/kiemtra/da_giao_drive.txt"):
        return {"ok": True, "msg": "Đã đánh dấu làm lại màu cho %s. Video này đã giao lên Drive — bấm ▶ Chạy để dựng lại, rồi giao lại để thay bản trên Drive." % ten}
    return {"ok": True, "msg": "Làm lại màu cho %s theo thông số đã lưu: %s" % (ten, api_chay_lo({"lo": ten})["msg"])}


AI_KQ_P = HOME + "/ai_kq.json"                              # kết quả "Kiểm tra kết nối" gần nhất của từng AI (giữ qua các lần mở ứng dụng)
AI_KQ = doc_json(AI_KQ_P, {}) or {}
AI_MODEL = {}                                              # {"gemini": [[mã, tên]]} — model gợi ý ở ô model (agy models), nạp một lần lúc mở
AI_DANG = set()                                            # AI đang được hỏi thử lúc này
AI_CU = 6 * 3600                                           # kết quả cũ hơn 6 giờ thì lúc mở ứng dụng tự kiểm tra lại


def _ai_mac_dinh(cd, vai):
    """AI thực sự sẽ làm một vai: AI đầu tiên trong thứ tự (đang bật, đã cài) mà lần kiểm tra gần nhất trả lời được.
    Chưa AI nào kiểm tra đạt → AI đầu tiên chưa kiểm tra ("chac": False). Không có → None."""
    ds = nao.thu_tu(vai, cd)
    tot = next((t for t in ds if (AI_KQ.get(t) or {}).get("ok")), None)
    if tot:
        return {"ten": tot, "chac": True}
    chua = next((t for t in ds if t not in AI_KQ), None)
    return {"ten": chua, "chac": False} if chua else None


def ai_tom_tat():
    def doc():
        cd = nao.cai_dat()
        return {"thu_tu": cd["thu_tu"], "vai": cd["vai"], "phut_toi_da": cd.get("phut_toi_da", 45), "ten_vai": nao.VAI,
                "mac_dinh": {v: _ai_mac_dinh(cd, v) for v in nao.VAI},
                "uu_tien": {v: ([t for t in (cd["vai"].get(v) or []) if t in nao.TEN] + cd["thu_tu"])[0] for v in nao.VAI},
                "dang_kiem": sorted(AI_DANG),
                "ds": [{"ten": t, "nhan": nao.TEN[t], "co": bool(nao.tim_lenh(t, cd)), "lenh": nao.tim_lenh(t, cd), "bat": cd[t].get("bat", True),
                        "agy": t == "gemini" and nao.la_agy(nao.tim_lenh(t, cd)), "models": AI_MODEL.get(t, []),
                        "model": cd[t].get("model", ""), "effort": cd[t].get("effort", ""), "model_dung": (nao._model_codex(cd) if t == "codex" else nao._model_gemini(cd) if t == "gemini" else cd[t].get("model", "")),
                        "co_khoa": bool(cd[t].get("api_key")) if t == "gemini" else None, "kq": AI_KQ.get(t),
                        "dn": {"url": AI_DN[t]["url"], "da_gui": AI_DN[t]["da_gui"],
                               "con": max(0, int(AI_DN[t]["han"] - time.time())) if AI_DN[t]["han"] else None} if t in AI_DN else None} for t in cd["thu_tu"]]}
    return dem("ai", 2, doc)


def ai_kiem_tra(ghi, ten):
    ghi("Đang hỏi thử %s (có thể mất 10–60 giây)…" % nao.TEN[ten])
    AI_DANG.add(ten); _dem.pop("ai", None)
    try:
        kq = nao.kiem_tra(ten)
    finally:
        AI_DANG.discard(ten)
    kq.update(luc=time.strftime("%H:%M %d/%m"), ts=time.time()); AI_KQ[ten] = kq; _dem.pop("ai", None)
    try:
        json.dump(AI_KQ, open(AI_KQ_P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except OSError:
        pass
    ghi("✓ %s trả lời được sau %d giây (model %s)." % (kq["nhan"], kq["giay"], kq["model"]) if kq["ok"] else "✗ %s chưa dùng được: %s" % (kq["nhan"], kq["loi"]))


def ai_kiem_tra_tat_ca(ghi):
    cd = nao.cai_dat()
    can = [t for t in cd["thu_tu"] if nao.tim_lenh(t, cd) and cd[t].get("bat", True)]
    AI_DANG.update(can)                                    # cả loạt hiện "đang kiểm tra" ngay, xong cái nào bỏ cái đó
    try:
        for t in cd["thu_tu"]:
            if t in can:
                ai_kiem_tra(ghi, t)
            else:
                AI_KQ.pop(t, None)
    finally:
        AI_DANG.difference_update(can)
    _dem.pop("ai", None)


AI_DN = {}                                                 # đăng nhập đang chờ: {tên AI: {"url": trang đăng nhập, "p": tiến trình}}
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07")


_MA_GOOGLE = re.compile(r"4/[\w-]{20,300}")                  # dạng mã đăng nhập Google đưa ra ở trang "dán mã vào ứng dụng"


def _bang_tam():
    """Chữ đang nằm trong bộ nhớ tạm (clipboard); không đọc được → ""."""
    if not may.WIN:
        try:
            return subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=3).stdout[:1000]
        except (OSError, subprocess.SubprocessError):
            return ""
    import ctypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.GetClipboardData.restype = k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    if not u.OpenClipboard(None):
        return ""
    try:
        h = u.GetClipboardData(13)                           # CF_UNICODETEXT
        if not h:
            return ""
        c = k.GlobalLock(h)
        try:
            return (ctypes.wstring_at(c) if c else "")[:1000]
        finally:
            k.GlobalUnlock(h)
    except Exception:                                        # noqa: BLE001
        return ""
    finally:
        u.CloseClipboard()


def _gui_ma(ten, ma):
    x = AI_DN.get(ten)
    if not x or x["p"].poll() is not None:
        return False
    try:
        if x.get("console"):                                 # agy: chỉ nhận mã "gõ" vào cửa sổ lệnh (ẩn) của nó
            r = subprocess.run([may.PY, S + "/go_console.py", str(x["p"].pid), ma], stdin=subprocess.DEVNULL, capture_output=True,
                               creationflags=may.KHONG_CUA_SO, timeout=20)
            if r.returncode:
                return False
        else:
            x["vao"].write(ma + "\n"); x["vao"].flush()
        x["da_gui"] = True; _dem.pop("ai", None)
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def ai_dang_nhap(ghi, ten, doi):
    """Đăng nhập một AI mà KHÔNG hiện cửa sổ lệnh: chạy lệnh đăng nhập của CLI ở chế độ ẩn, CLI tự mở trình duyệt tới
    trang đăng nhập (Google / ChatGPT / Claude) và tự nhận kết quả. Bắt được địa chỉ trang đăng nhập thì giữ lại để người
    dùng mở lại nếu trình duyệt không tự bật. Xong (hoặc quá 5 phút) thì tự kiểm tra kết nối."""
    cd = nao.cai_dat(); nhan = nao.TEN[ten]
    env = dict(nao._env(ten, cd), NO_COLOR="1", TERM="dumb")
    if doi:
        lx = nao.lenh_dang_xuat(ten, cd)
        if lx:
            subprocess.run(lx, capture_output=True, stdin=subprocess.DEVNULL, env=env, creationflags=may.KHONG_CUA_SO, timeout=60)
        AI_KQ.pop(ten, None); _dem.pop("ai", None)
        ghi("Đã đăng xuất tài khoản %s cũ trên máy này." % nhan)
    lenh = nao.lenh_dang_nhap(ten, cd); tep = vao = None
    if ten == "gemini" and may.WIN:
        # agy bỏ qua mã đưa qua ống: cho nó một cửa sổ lệnh riêng nhưng ẨN (đọc mã từ đó), chữ nó in ra thì ghi vào tệp tạm để ứng dụng đọc
        tep = os.path.join(tempfile.gettempdir(), "dsv_dang_nhap_%d.txt" % os.getpid()); open(tep, "w").close()
        lenh[-1] = "Reply with exactly one word: ok"
        an = subprocess.STARTUPINFO(); an.dwFlags |= subprocess.STARTF_USESHOWWINDOW; an.wShowWindow = 0
        p = subprocess.Popen('cmd.exe /d /s /c "%s > "%s" 2>&1 < CON"' % (subprocess.list2cmdline(lenh), tep), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, cwd=os.path.expanduser("~"),
                             creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=an)
    else:
        dau_vao = subprocess.PIPE
        if ten == "gemini":                                  # Mac: agy cũng chỉ nhận mã "gõ" từ cửa sổ lệnh → cho nó một cửa sổ lệnh giả (pty)
            import pty
            chu, dau_vao = pty.openpty(); vao = os.fdopen(chu, "w")
        p = subprocess.Popen(lenh, stdin=dau_vao, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace", env=env, cwd=os.path.expanduser("~"), creationflags=may.KHONG_CUA_SO)
        if vao:
            os.close(dau_vao)
    AI_DN[ten] = {"url": "", "p": p, "han": 0, "da_gui": False, "console": bool(tep), "vao": vao or p.stdin}; _dem.pop("ai", None)

    def dong():
        if not tep:
            yield from p.stdout
            return
        with open(tep, encoding="utf-8", errors="replace") as f:
            while True:
                l = f.readline()
                if l:
                    yield l
                elif p.poll() is not None:
                    yield from f.readlines()
                    return
                else:
                    time.sleep(0.2)
    tam_cu = _bang_tam().strip()
    ghi(("Đang kiểm tra đăng nhập %s… Nếu chưa đăng nhập, trình duyệt sẽ mở trang Google để bạn chọn Gmail." if ten == "gemini" and not doi else
         "Đang mở trang đăng nhập %s trong trình duyệt… Chọn tài khoản rồi bấm Cho phép / Allow. Xong thì quay lại đây, ứng dụng tự cập nhật.") % nhan)
    da_tra_loi = []; sai_ma = []

    def doc():
        for l in dong():
            l = _ANSI.sub("", l).strip()
            if "invalid_grant" in l or "authentication failed:" in l:
                sai_ma.append(1)
            u = re.search(r"https://[^\s\"'<>]+", l)
            if u and not AI_DN[ten]["url"] and any(k in u.group(0) for k in ("oauth", "auth", "login", "signin", "accounts.google")):
                AI_DN[ten]["url"] = u.group(0); _dem.pop("ai", None)
                if ten == "gemini":                         # agy chỉ in đường dẫn ("Open this link in a browser…") → ứng dụng mở giúp
                    may.mo(u.group(0))
            elif re.search(r"timeout (\d+)s", l):               # agy: "Waiting for authentication (timeout 60s)" — chỉ chờ mã chừng đó giây
                AI_DN[ten]["han"] = time.time() + int(re.search(r"timeout (\d+)s", l).group(1)); _dem.pop("ai", None)
            elif l.lower().strip(".! ") == "ok":
                da_tra_loi.append(1)
    t = threading.Thread(target=doc, daemon=True); t.start()
    het = time.time() + 300
    while p.poll() is None and time.time() < het:
        time.sleep(0.5)
        if ten == "gemini" and AI_DN[ten]["url"] and not AI_DN[ten]["da_gui"]:
            tam = _bang_tam().strip()                        # người dùng bấm "sao chép mã" trên trang Google → ứng dụng tự nhận, khỏi dán
            if tam != tam_cu and _MA_GOOGLE.fullmatch(tam) and _gui_ma(ten, tam):
                ghi("Đã tự nhận mã vừa sao chép, đang xác nhận với Google…")
    qua_gio = p.poll() is None
    if qua_gio:
        may.dung_cay(p.pid)
    t.join(5); AI_DN.pop(ten, None); _dem.pop("ai", None)
    if vao:
        vao.close()
    if tep:
        try:
            os.remove(tep)
        except OSError:
            pass
    if qua_gio:
        ghi("Chờ 5 phút chưa thấy đăng nhập xong nên đã dừng. Bấm lại nút khi sẵn sàng.")
    ai_kiem_tra(ghi, ten)
    if ten == "gemini" and not qua_gio and not (AI_KQ.get(ten) or {}).get("ok"):
        ghi("Google không nhận mã này (mã chỉ dùng được một lần, cho đúng lượt đăng nhập vừa mở). Bấm “Đăng nhập lại” để lấy mã mới." if sai_ma else
            "Chưa đăng nhập được: Google chỉ chờ mã trong 1 phút. Bấm “Đăng nhập lại”, chọn Gmail, bấm Cho phép rồi bấm nút sao chép mã ngay — ứng dụng tự nhận mã.")
    if not doi and da_tra_loi and (AI_KQ.get(ten) or {}).get("ok"):
        ghi("%s vẫn đang đăng nhập sẵn nên không cần đăng nhập lại. Muốn dùng Gmail / tài khoản khác thì bấm “Đổi tài khoản”." % nhan)


def api_mo_dn(d):
    u = next((x["url"] for x in AI_DN.values() if x["url"] and x["url"] == d.get("url")), "")
    if u:
        may.mo(u)
    return {"ok": bool(u), "msg": "" if u else "Trang đăng nhập này đã hết hạn — bấm Đăng nhập lại."}


def api_ai_dang_nhap_ma(d):
    """Trang đăng nhập đưa ra một MÃ (thay vì tự quay về): dán mã vào ứng dụng → chuyển cho lệnh đăng nhập đang chờ."""
    ten = str(d.get("ten")); ma = str(d.get("ma") or "").strip()
    if not ma or len(ma) > 600 or "\n" in ma or "\r" in ma:
        return {"ok": False, "msg": "Chưa có mã. Bấm nút sao chép mã trên trang đăng nhập rồi dán vào ô."}
    if not _gui_ma(ten, ma):
        return {"ok": False, "msg": "Lượt đăng nhập này đã kết thúc — bấm Đăng nhập lại để lấy mã mới (mã cũ không dùng lại được)."}
    return {"ok": True, "msg": "Đã nhận mã, đang xác nhận…"}


def api_ai_dang_nhap_huy(d):
    x = AI_DN.get(str(d.get("ten")))
    if x:
        may.dung_cay(x["p"].pid)
    return {"ok": True, "msg": "Đã huỷ đăng nhập." if x else ""}


def api_ai_dang_nhap(d):
    ten = str(d.get("ten"))
    if ten not in nao.TEN or not nao.tim_lenh(ten):
        return {"ok": False, "msg": "AI này chưa cài trên máy."}
    return chay_nen("dn:" + ten, ai_dang_nhap, ten, bool(d.get("doi")))


def ai_nap_model():
    """Danh sách model của Antigravity CLI để gợi ý ở ô model của Gemini (chạy nền một lần lúc mở ứng dụng)."""
    ds = nao.ds_model_agy()
    if ds:
        AI_MODEL["gemini"] = [list(x) for x in ds if x[0].startswith("gemini")]; _dem.pop("ai", None)


def ai_kiem_tra_luc_mo():
    """Mở ứng dụng: AI nào chưa có kết quả kiểm tra, hoặc kết quả đã cũ, thì tự kiểm tra lại ở nền (mỗi AI một câu hỏi ngắn)."""
    cd = nao.cai_dat()
    can = [t for t in cd["thu_tu"] if nao.tim_lenh(t, cd) and cd[t].get("bat", True)
           and time.time() - (AI_KQ.get(t) or {}).get("ts", 0) > AI_CU]
    if can:
        chay_nen("ai:tat_ca", ai_kiem_tra_tat_ca)


def api_ai_luu(d):
    cd = nao.cai_dat()
    if isinstance(d.get("thu_tu"), list):
        cd["thu_tu"] = [t for t in d["thu_tu"] if t in nao.TEN]
    for vai in nao.VAI:
        if isinstance((d.get("vai") or {}).get(vai), list):
            cd["vai"][vai] = [t for t in d["vai"][vai] if t in nao.TEN]
    for t in nao.TEN:
        x = (d.get("ai") or {}).get(t)
        if isinstance(x, dict):
            if "bat" in x:
                cd[t]["bat"] = bool(x["bat"])
            if "model" in x:
                cu = cd[t].get("model", ""); cd[t]["model"] = str(x["model"]).strip()[:80]
                if cd[t]["model"] != cu:                   # đổi model: bỏ kết quả kiểm tra cũ, không thì trang vẫn hiện tên model cũ
                    AI_KQ.pop(t, None)
            if x.get("effort") in nao.MUC_NO_LUC + ("",):
                cd[t]["effort"] = x["effort"]
            if t == "gemini" and x.get("api_key"):          # khoá chỉ lưu trong cai-dat.json trên máy này; để trống = giữ khoá cũ
                cd[t]["api_key"] = str(x["api_key"]).strip()
            if t == "gemini" and x.get("xoa_khoa"):
                cd[t]["api_key"] = ""
    if d.get("phut_toi_da"):
        cd["phut_toi_da"] = max(5, min(180, int(d["phut_toi_da"])))
    nao.luu_cai_dat({k: v for k, v in cd.items()})
    _dem.pop("ai", None)
    return {"ok": True, "msg": "Đã lưu cài đặt AI."}


def google_dang_nhap(ghi):
    ghi("Đang mở trình duyệt để đăng nhập Google (chờ tối đa 5 phút)…")
    ghi("✓ Đã đăng nhập: %s" % gf.dang_nhap())
    lam_moi_mang()
    for ten in ds_lo():                                       # cảnh thiếu còn "nợ" (lúc chưa đăng nhập) → ghi lên Sheet ngay bây giờ
        W = "%s/%s/lam-viec" % (LO, ten)
        if os.path.exists(W + "/kiemtra/canh_thieu_chua_ghi.json"):
            ghi("Ghi các cảnh thiếu của video %s lên Sheet…" % ten)
            chay_script(ghi, [may.PY, S + "/gom_canh_thieu.py"], {"DSV_BATCH": W})


def api_google_client(_d):
    ds = hop_chon_tep(False, ("JSON (*.json)",))
    if not ds:
        return {"ok": False, "msg": ""}
    try:
        j = json.load(open(ds[0], encoding="utf-8"))
        if not (j.get("installed") or {}).get("client_id"):
            return {"ok": False, "msg": "File này không phải OAuth client loại “Desktop app” (thiếu mục installed.client_id)."}
    except (OSError, ValueError):
        return {"ok": False, "msg": "Không đọc được file JSON này."}
    shutil.copy(ds[0], gf.CLIENT)
    lam_moi_mang()
    return {"ok": True, "msg": "Đã nhận file. Bấm “Đăng nhập Google” để tiếp tục."}


def api_google_dang_xuat(_d):
    gf.dang_xuat(); lam_moi_mang()
    return {"ok": True, "msg": "Đã đăng xuất Google trên máy này."}


def api_mo(d):
    if d.get("url"):
        if not re.match(r"https://(drive|docs|console\.cloud)\.google\.com/", d["url"]):
            return {"ok": False, "msg": "Chỉ mở link Google Drive / Sheet."}
        may.mo(d["url"])
    else:
        p = str(d.get("p") or "")
        if not os.path.exists(p) or not duoc_xem(p):
            return {"ok": False, "msg": "Không thấy trên máy (đã dọn?): %s" % p}
        may.mo(p, chi_ra=True)
    return {"ok": True}


def api_bang_tam(_d):
    """Nút "Dán" cạnh ô link Drive: trả chữ đang nằm trong bộ nhớ tạm."""
    chu = _bang_tam().strip()
    if not chu:
        return {"ok": False, "msg": "Bộ nhớ tạm đang trống — hãy sao chép link Drive trước."}
    return {"ok": True, "chu": chu}


def api_lam_moi(_d):
    lam_moi_mang(); threading.Thread(target=lam_moi_du, daemon=True).start()
    g = D["google"]
    return {"ok": bool(g.get("doc_kho")), "msg": "Đã cập nhật từ Google Sheet." if g.get("doc_kho") else "Không đọc được Google Sheet: " + g.get("loi", "")}


API = {"/api/kho_xoa": api_kho_xoa, "/api/doc_nguon": api_doc_nguon, "/api/mau_luu": api_mau_luu, "/api/am_luu": api_am_luu, "/api/am_nghe": api_am_nghe, "/api/am_lam_lai": api_am_lam_lai, "/api/mau_xem": api_mau_xem, "/api/mau_lam_lai": api_mau_lam_lai, "/api/mau_nhieu": api_mau_nhieu, "/api/mau_bo_hang": api_mau_bo_hang, "/api/link_bo": api_link_bo, "/api/them_hang_doi": api_them_hang_doi, "/api/hang_doi_bo": api_hang_doi_bo, "/api/hang_doi_dung": api_hang_doi_dung, "/api/hang_doi_tiep": api_hang_doi_tiep, "/api/tam_ngung_lo": api_tam_ngung_lo,
       "/api/mo": api_mo, "/api/lam_moi": api_lam_moi, "/api/bang_tam": api_bang_tam,
       "/api/don_lo": lambda d: chay_nen("don:" + str(d.get("lo")), don_lo_khoa, str(d.get("lo"))) if str(d.get("lo")) in ds_lo() else {"ok": False, "msg": "Không có video này."},
       "/api/don_nhom": lambda d: chay_nen("don_nhom", don_nhom, [t for t in d["los"] if t in ds_lo()]) if isinstance(d.get("los"), list) and d["los"] else {"ok": False, "msg": "Không có lô nào để dọn."},
       "/api/dong_bo_kho": lambda d: chay_nen("dong_bo_kho", chay_script, [may.PY, S + "/dong_bo_kho.py"]),
       "/api/dong_bo_nhac": lambda d: chay_nen("dong_bo_nhac", chay_script, [may.PY, S + "/dong_bo_nhac.py"]),
       "/api/chay_lo": api_chay_lo, "/api/dung_lo": api_dung_lo, "/api/thu_lai": api_thu_lai, "/api/mo_khoa": api_mo_khoa, "/api/canh_dung_san": api_canh_dung_san, "/api/mo_khoa_nhom": api_mo_khoa_nhom, "/api/dung_lai": api_dung_lai, "/api/giao": api_giao, "/api/claude_ds": api_claude_ds, "/api/claude_muc": api_claude_muc,
       "/api/chon_tep": api_chon_tep, "/api/may_luu": api_may_luu, "/api/ai_luu": api_ai_luu,
       "/api/ai_kiem_tra": lambda d: (chay_nen("ai:tat_ca", ai_kiem_tra_tat_ca) if d.get("ten") == "tat_ca" else
                                      chay_nen("ai:" + str(d.get("ten")), ai_kiem_tra, str(d.get("ten"))) if d.get("ten") in nao.TEN else {"ok": False, "msg": "Không có AI này."}),
       "/api/ai_dang_nhap": api_ai_dang_nhap, "/api/ai_dang_nhap_huy": api_ai_dang_nhap_huy, "/api/ai_dang_nhap_ma": api_ai_dang_nhap_ma, "/api/mo_dn": api_mo_dn,
       "/api/google_dang_nhap": lambda d: chay_nen("google", google_dang_nhap), "/api/google_client": api_google_client,
       "/api/google_dang_xuat": api_google_dang_xuat}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def gui(self, ma, than, loai="application/json; charset=utf-8", them=()):
        self.send_response(ma); self.send_header("Content-Type", loai); self.send_header("Content-Length", str(len(than)))
        self.send_header("Cache-Control", "no-store")
        for k, v in them:
            self.send_header(k, v)
        self.end_headers(); self.wfile.write(than)

    def js(self, d, ma=200):
        self.gui(ma, json.dumps(d, ensure_ascii=False).encode("utf-8"))

    def chu_nha(self):
        """Chỉ phục vụ khi trình duyệt gọi đúng địa chỉ máy này (chặn trang web lạ trỏ tên miền về 127.0.0.1)."""
        if self.headers.get("Host") in ("127.0.0.1:%d" % CONG, "localhost:%d" % CONG):
            return True
        self.js({"ok": False, "msg": "từ chối"}, 403)
        return False

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if not self.chu_nha():
            return
        try:
            if u.path == "/":
                self.gui(200, open(HERE + "/web/index.html", "rb").read(), "text/html; charset=utf-8")
            elif u.path == "/icon.png":
                self.gui(200, open(HERE + "/icon.png", "rb").read(), "image/png")
            elif u.path == "/api/state":
                self.js(dem("state", 1.5, trang_thai))
            elif u.path == "/api/kho":
                self.js(kho_may(q.get("loai", ["canh"])[0]))
            elif u.path == "/tep":
                self.gui_tep(q.get("p", [""])[0])
            else:
                self.js({"ok": False, "msg": "không có"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:                            # noqa: BLE001
            self.js({"ok": False, "msg": str(e)[:300]}, 500)

    def gui_tep(self, p):
        """Gửi ảnh / video / âm thanh trong các thư mục được phép; hỗ trợ Range (trình phát video cần)."""
        if not p or not os.path.isfile(p) or not duoc_xem(p):
            return self.js({"ok": False, "msg": "không có"}, 404)
        size = os.path.getsize(p); loai = mimetypes.guess_type(p)[0] or "application/octet-stream"
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        a, b = 0, size - 1
        if m and (m.group(1) or m.group(2)):
            a = int(m.group(1)) if m.group(1) else max(0, size - int(m.group(2)))
            b = min(int(m.group(2)), size - 1) if m.group(1) and m.group(2) else size - 1
            if a > b:
                return self.gui(416, b"", loai, [("Content-Range", "bytes */%d" % size)])
        self.send_response(206 if m else 200); self.send_header("Content-Type", loai); self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")       # 6/12/2026: sửa màu xong bấm Xem vẫn ra bản cũ vì cửa sổ app giữ bản đã xem
        self.send_header("Content-Length", str(b - a + 1))
        if m:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (a, b, size))
        self.end_headers()
        with open(p, "rb") as f:
            f.seek(a); con = b - a + 1
            while con > 0:
                khuc = f.read(min(1 << 20, con))
                if not khuc:
                    break
                self.wfile.write(khuc); con -= len(khuc)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        if not self.chu_nha():
            return
        if self.headers.get("Origin") not in (None, "http://127.0.0.1:%d" % CONG, "http://localhost:%d" % CONG):
            return self.js({"ok": False, "msg": "từ chối"}, 403)   # chỉ nhận lệnh từ chính trang này
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            ham = API.get(u.path)
            kq = ham(d) if ham else {"ok": False, "msg": "không có"}
            _dem.pop("state", None)
            self.js(kq)
        except Exception as e:                            # noqa: BLE001
            self.js({"ok": False, "msg": str(e)[:300]}, 500)


def make_server():
    httpd = ThreadingHTTPServer(("127.0.0.1", CONG), H)
    threading.Thread(target=nen, args=(lam_moi_mang, 60), daemon=True, name="nen-mang").start()   # Sheet: mỗi phút
    threading.Thread(target=nen, args=(lam_moi_du, 600), daemon=True, name="nen-du").start()      # đo dung lượng (chậm): 10 phút
    threading.Thread(target=nen, args=(lam_moi_giao, 4), daemon=True, name="nen-giao").start()
    threading.Thread(target=nen, args=(lam_xep_hang, 5), daemon=True, name="nen-xep-hang").start()
    threading.Thread(target=ai_kiem_tra_luc_mo, daemon=True, name="ai-luc-mo").start()
    threading.Thread(target=ai_nap_model, daemon=True, name="ai-model").start()
    return httpd, "http://127.0.0.1:%d" % CONG


if __name__ == "__main__":
    httpd, url = make_server()
    print("Ứng dụng dựng video Anh Đức: " + url, flush=True)
    httpd.serve_forever()
