# -*- coding: utf-8 -*-
"""Bảng theo dõi dựng video Thạc sĩ Anh Đức — trang web chạy trên máy (http://127.0.0.1:8770), bố cục giống Ghép video Flow.
Người dùng 20/11/2026: mở lên xem video nào đang ở bước nào, thiếu mấy cảnh, cài đặt nhạc/phụ đề của lô, danh sách video đã
edit xong; có nút dọn lô (CHỈ dọn khi bấm nút; bấm là dọn, không đối chiếu lại với Drive) và nút xoá từng
file trong kho cảnh / nhạc / tiếng hiệu ứng. Việc biên tập vẫn do Claude làm trong chat — trang này không có nút "Chạy".

Chạy bằng python của Ghép video Flow (gf.PYGF: có thư viện Google + pywebview); server chỉ dùng thư viện chuẩn.
  PYGF app.py            mở server (dùng cho trình duyệt / kiểm thử)      PYGF app_gui.py   mở cửa sổ riêng (biểu tượng Desktop)
Dữ liệu đọc thẳng từ thư mục lô (~/AI/ds-video-vertical/lo/<lô>/lo): config.json, clips.json, bt/, kiemtra/, kiemtra/dc/.
Xoá = đưa vào Thùng rác (lấy lại được), không bao giờ xoá hẳn.
"""
import json, mimetypes, os, re, shutil, subprocess, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, S)
import gf, hang_doi, kho_tk   # noqa: E402

HOME = os.path.expanduser("~/AI/ds-video-vertical")
LO = os.environ.get("BTD_LO") or HOME + "/lo"          # BTD_LO: trỏ sang thư mục lô thử khi kiểm thử
NHAC, SFX = HOME + "/nhac", HOME + "/sfx-anhduc"
HANG_DOI = os.path.join(LO, "hang_doi.json")
CONG = int(os.environ.get("BTD_CONG") or 8770)
SHEET_DS, TAB_DS = "13Zd7uRkbGXCXurEIhPvqWInO6fjb0u4Tdi8S5fw46Rs", "THẠC SĨ ANH ĐỨC"   # sheet "DANH SÁCH VIDEO oke"
LINK_DS = "https://docs.google.com/spreadsheets/d/%s/edit#gid=878385632" % SHEET_DS
DESKTOP, GIAO_TEN = os.path.realpath(os.path.expanduser("~/Desktop")), "Video Thac si Anh Duc - LO "   # thư mục giao: ~/Desktop/<GIAO_TEN…>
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
    def doc():
        r = subprocess.run(["ps", "eww", "-axo", "command"], capture_output=True, text=True).stdout
        return {os.path.realpath(m.group(1)) for l in r.split("\n") if "ds-video-vertical/scripts/" in l
                for m in [re.search(r"DSV_BATCH=(\S+)", l)] if m}
    return doc() if moi else dem("ps", 5, doc)


# ------------------------------------------------------------------ nền: Sheet + dung lượng
def lam_moi_mang():
    try:
        import drive_len
        hang = gf.doc_vung(kho_tk.SHEET_ID, kho_tk.VUNG)
        D["kho"] = kho_tk.tu_hang(hang)
        D["ds"] = gf.doc_vung(SHEET_DS, "'%s'!A1:I" % TAB_DS)
        D["google"] = {"ok": True, "email": drive_len.trang_thai().get("email", ""), "loi": ""}
    except Exception as e:                                # noqa: BLE001 — mất mạng / chưa đăng nhập: trang vẫn chạy bằng dữ liệu trên máy
        D["google"] = {"ok": False, "email": "", "loi": str(e)[:300]}
    else:
        try:
            kho_tk.dong_bo(hang)                          # bảng chữ của kho luôn theo Sheet (cảnh mới có link được cấp số)
        except Exception as e:                            # noqa: BLE001 — lỗi ghi bảng chữ không phải lỗi Google
            D["google"]["loi"] = "Chưa cập nhật được bảng chữ của kho cảnh: %s" % str(e)[:200]
    D["luc"] = time.time()


def lam_moi_du():
    ds = [NHAC, SFX]
    for ten in ds_lo():
        goc = os.path.join(LO, ten); c = doc_json(goc + "/lo/config.json", {})
        ds += [goc + "/goc", goc + "/lo"] + ([c["deliver"]] if c.get("deliver") else [])
    for p in ds:
        if os.path.isdir(p):
            r = subprocess.run(["du", "-sk", p], capture_output=True, text=True).stdout.split()
            D["du"][p] = round(int(r[0]) / 1048576, 2) if r else 0


def lam_moi_giao():
    """Liệt kê thư mục giao của từng lô (thường nằm ở Desktop). Làm ở luồng nền vì lần đầu macOS hỏi quyền đọc Desktop và
    lệnh đọc đứng chờ tới khi người dùng trả lời — trang vẫn chạy, chỉ báo "chưa đọc được thư mục giao"."""
    for ten in ds_lo():
        g = (doc_json("%s/%s/lo/config.json" % (LO, ten)) or {}).get("deliver")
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
def ds_lo():
    try:
        return sorted((t for t in os.listdir(LO) if os.path.exists("%s/%s/lo/config.json" % (LO, t)) or os.path.exists("%s/%s/ho_so/ho_so.json" % (LO, t))), reverse=True)
    except OSError:
        return []


def cai_dat_lo(c):
    """Phần cài đặt đáng xem của config.json (bỏ đường dẫn dài)."""
    ten = lambda p: os.path.basename(p) if p else ""
    ngang = "Ngang 16:9 (1920×1080)" if c.get("vuong") is False else "Vuông 1:1 (1080×1080) — dựng ngang rồi đóng vào khung vuông"
    return {"khung": ngang if c.get("khung") == "ngang" else "Dọc 9:16 (1080×1920)", "toc_do": c.get("speed", 1.0),
            "cat": c.get("cut", {}), "phu_de": c.get("sub", {}), "nhac_mac_dinh": ten(c.get("music_bed")), "nhac_muc": c.get("music_rel"),
            "nhac_ha": c.get("music_duck_ratio"), "nhac_tung_video": {k: ten(v) for k, v in c.get("music_map", {}).items()},
            "sfx": c.get("sfx_map", {}), "sfx_cach": c.get("sfx_broll_gap"), "canh_dai": c.get("broll_len"), "canh_chuyen": c.get("broll_trans"),
            "canh_nen": c.get("broll_fit"), "cho_canh": bool(c.get("cho_canh")), "mot_viec_nang": bool(c.get("mot_viec_nang"))}


SOAN_TAM = {"soan_kq.jsonl", "soan_viec.json", "tudong_va_tu.json"}   # file máy soạn sẵn ghi vào bt/tmpN (không phải dấu hiệu Claude đang biên tập)
TEN_BUOC = {"soan": "soạn sẵn bản lời", "lamdep": "làm đẹp hình", "tudong": "máy kiểm bản cắt", "dung": "dựng video"}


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
            for mau, chu in (("CHO TAO CANH", "Lô dừng trước bước dựng, chờ bạn tạo cảnh"), ("=== bat dau", "Dây chuyền bắt đầu chạy"),
                             ("=== HET ===", "Dây chuyền chạy xong cả lô"), ("TAM DUNG", "Tạm dừng theo yêu cầu của bạn")):
                if mau in l:
                    kq.append({"gio": l[:5], "chu": chu, "loi": False})
    return kq[-so_dong:][::-1]


def lo_info(ten):
    goc = os.path.join(LO, ten); W = goc + "/lo"
    if not os.path.exists(W + "/config.json"):
        hs = doc_json(goc + "/ho_so/ho_so.json")
        if hs:
            do = [f for f in os.listdir(goc) if f.startswith("da-don-")]
            hs.update(da_don=True, thu_muc=goc, trang_thai="Dọn dở: thư mục “%s” còn nằm trong lô, chưa vào Thùng rác — kéo nó vào Thùng rác bằng tay" % do[0]
                      if do else "Đã dọn — video ở trên Drive")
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
    tam_dung = open(W + "/kiemtra/tam_dung.txt", encoding="utf-8").read().strip() if co("kiemtra/tam_dung.txt") else ""
    mt = lambda p: os.path.getmtime(W + "/" + p) if co(p) else 0
    dang = lambda k, n: chay and co(dc + "%s_%s.out" % (k, n)) and not co(dc + "%s_%s.done" % (k, n)) and not co(dc + "%s_loi_%s.done" % (k, n))

    def bt_dang(n):
        """Claude đang biên tập video n: đã đánh dấu giao biên tập, hoặc bt/tmpN có file mới hơn lúc máy soạn xong."""
        try:
            moi = max((e.stat().st_mtime for e in os.scandir("%s/bt/tmp%s" % (W, n)) if e.name not in SOAN_TAM), default=0)
        except OSError:
            moi = 0
        return n in da_bt or moi > mt(dc + "soan_%s.done" % n) + 1
    cm, ds = chi_muc(), D["ds"]; theo_ma = kho_tk.theo_ma(cm)
    theo_tieu_de = {kho_tk.khong_dau(r[1]): i for i, r in enumerate(ds, 1) if len(r) > 4 and r[4].strip()}   # video giao trước khi có sheet_hang.json
    giao_json = doc_json(W + "/kiemtra/giao_drive.json", {})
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
            buoc, muc = "Dựng xong — chờ giao", 7
        elif co(dc + "dung_%s.out" % n) and loi != "dung":
            buoc, muc = "Đang dựng video", 6
        elif loi == "dung":
            buoc, muc = "Lỗi khi dựng", 5
        elif b["xem_lai"] and b["kiem_may"]:
            buoc, muc = ("Chờ làm đẹp hình" if not b["lam_dep"] else "Chờ tạo cảnh" if cho_canh and not mo else "Chờ tới lượt dựng"), 5
        elif b["bien_tap"]:
            buoc, muc = ("Đang xem lại" if b["kiem_may"] else "Máy đang kiểm bản cắt"), 4
        elif b["soan"]:
            buoc, muc = ("Đang biên tập" if bt_dang(n) else "Chờ biên tập"), 3
        elif b["chu"]:
            buoc, muc = ("Máy đang soạn sẵn" if chay else "Đã chuyển thành chữ — chờ Claude làm tiếp"), 2
        elif b["tai"]:
            buoc, muc = "Chuyển giọng nói thành chữ", 1
        else:
            buoc, muc = "Chờ tải về", 0
        if tam_dung and not b["giao"]:
            buoc = "Tạm dừng"
        # 8 cột của bảng Theo dõi: xong | dang (đang làm) | ban (chờ bạn) | loi | cho (chưa tới) | bo (không cần)
        o = lambda xong, dg, k="": "loi" if k and loi == k else "xong" if xong else "dang" if dg and not tam_dung else "cho"
        kiem_xong = b["xem_lai"] and b["kiem_may"]
        cot = [o(b["chu"], False), o(b["soan"], dang("soan", n), "soan"), o(b["lam_dep"], dang("lamdep", n), "lamdep"),
               o(b["bien_tap"], b["soan"] and bt_dang(n)), o(kiem_xong, b["bien_tap"], "tudong"),
               # mở khoá cảnh là theo CẢ LÔ — video chưa xem lại xong (chưa chọn cảnh) thì chưa được tích xanh
               "bo" if not cho_canh else "xong" if mo and (kiem_xong or b["dung"]) else "ban" if kiem_xong else "cho",
               o(b["dung"], dang("dung", n), "dung"), o(b["giao"], False)]
        tieu_de = f_giao[len(so) + 3:-4] if f_giao else (bt.get("title") or {}).get("text", "")
        dong = hang.get(n) or (theo_tieu_de.get(kho_tk.khong_dau(tieu_de)) if f_giao else None)
        r = ds[dong - 1] if dong and dong <= len(ds) else []
        bia = "%s/thumb/clip%s.jpg" % (giao_dir, n); co_bia = "clip%s.jpg" % n in g["thumb"]
        videos.append({"n": int(n), "mvi": mvi, "ma": so, "buoc": buoc, "muc": muc, "loi": loi, "cac_buoc": b, "cot": cot, "dang_kiem": dang("tudong", n),
                       "tieu_de": tieu_de, "dai": (do.get(n) or {}).get("dai_s") or (giao_json.get(n) or {}).get("dai"), "nhac": bt.get("nhac", ""), "canh": canh, "thieu": thieu, "do": do.get(n),
                       "bao_cao": (bt.get("bao_cao") or "")[:1500], "bia": tep(bia) if co_bia else "",
                       "giao": {"ten": f_giao, "tep": os.path.join(final, f_giao), "link": r[4] if len(r) > 4 else "",
                                "ngay": r[7] if len(r) > 7 else "", "dong": dong} if f_giao else None})
    het = bool(videos) and all(v["cac_buoc"]["giao"] for v in videos)
    cho_ds = [dict(e, co=e["tk"] in theo_ma) for e in cho.values()]
    if cam:
        tt = "Chưa đọc được thư mục video đã edit trên Desktop — nếu macOS hỏi quyền, bấm Cho phép"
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
            "cho_canh": {"bat": cho_canh, "mo": mo, "canh": cho_ds}, "day_chuyen": chay, "tam_dung": tam_dung, "nhat_ky": nhat_ky(W),
            "dung_luong": {"goc": D["du"].get(goc + "/goc", 0), "lam_viec": D["du"].get(W, 0), "giao": D["du"].get(giao_dir, 0)}}


def canh_can_tao(los):
    """Gộp cảnh chờ của mọi lô theo mã TK, kèm tình trạng trên Sheet."""
    theo_tk, kq = {d["tk"]: d for d in D["kho"]}, {}
    for lo in los:
        for e in (lo.get("cho_canh") or {}).get("canh", []):
            d = theo_tk.get(e["tk"], {})
            x = kq.setdefault(e["tk"], {"tk": e["tk"], "ten": re.sub(r"\.mp4$", "", e["ten"]), "tu_khoa": d.get("tu_khoa") or e.get("tu_khoa", ""), "mo_ta": d.get("mo_ta") or e.get("mo_ta", ""),
                                        "dong": d.get("dong"), "co_link": bool(d.get("link")), "co": e["co"], "can": []})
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
    for t in ds_lo():
        try:
            x = lo_info(t)
        except Exception as e:                            # noqa: BLE001
            x = {"ten": t, "thu_muc": os.path.join(LO, t), "da_don": False, "trang_thai": "Lỗi đọc lô: %s" % str(e)[:200], "da_giao_het": False,
                 "so_video": 0, "khung": "doc", "cai_dat": {}, "giao_dir": "", "videos": [], "cho_canh": {"bat": False, "mo": False, "canh": []},
                 "day_chuyen": False, "dung_luong": {"goc": 0, "lam_viec": 0, "giao": 0}}
        if x:
            x["nguon"] = x.get("nguon") or nguon.get(t)        # lô đã dọn giữ nguồn trong ho_so.json
            kq.append(x)
    return kq


def trang_thai():
    los = ds_lo_info()
    return {"lo": los, "canh_can_tao": canh_can_tao(los), "google": D["google"], "cap_nhat": D["luc"], "viec": VIEC,
            "hang_doi": hang_doi.doc(HANG_DOI), "link_kho": kho_tk.SHEET_URL, "link_ds": LINK_DS,
            "kho_may": {"canh": len(chi_muc()), "nhac": D["du"].get(NHAC, 0), "sfx": D["du"].get(SFX, 0)}}


# ------------------------------------------------------------------ thùng rác + đường dẫn được phép
def trong(p, goc):
    p, goc = os.path.realpath(p), os.path.realpath(goc)
    return p == goc or p.startswith(goc + os.sep)


def duoc_xem(p):
    return trong(p, HOME) or trong(p, LO) or os.path.realpath(p).startswith(DESKTOP + os.sep + GIAO_TEN)


def giao_hop_le(giao_dir, goc_lo, ten):
    """Thư mục giao được phép dọn: thư mục RIÊNG của lô — ~/Desktop/"Video Thac si Anh Duc - LO …" hoặc nằm trong chính
    thư mục lô — và không lô nào khác dùng chung (config.json sai / chép từ lô khác không được kéo theo thư mục lạ)."""
    r = os.path.realpath(giao_dir)
    rieng = (os.path.dirname(r) == DESKTOP and os.path.basename(r).startswith(GIAO_TEN)) or (r != os.path.realpath(goc_lo) and trong(r, goc_lo))
    chung = [t for t in ds_lo() if t != ten and os.path.realpath((doc_json("%s/%s/lo/config.json" % (LO, t)) or {}).get("deliver") or "/-") == r]
    return rieng and not chung


def vao_thung_rac(p):
    """Đưa file/thư mục vào Thùng rác (lấy lại được). Không ghi được ~/.Trash thì nhờ Finder."""
    rac = os.path.expanduser("~/.Trash"); dich = os.path.join(rac, os.path.basename(p))
    if os.path.exists(dich):
        goc, duoi = os.path.splitext(dich); dich = "%s %s%s" % (goc, time.strftime("%H.%M.%S"), duoi)
    try:
        shutil.move(p, dich)
    except OSError:
        q = p.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.run(["osascript", "-e", 'tell application "Finder" to delete (POSIX file "%s")' % q], check=True, capture_output=True, timeout=120)


def chay_nen(ten, ham, *a):
    with _khoa_viec:                                       # hai lần bấm sát nhau không được chạy đè
        if VIEC.get(ten, {}).get("dang"):
            return {"ok": False, "msg": "Việc này đang chạy rồi."}
        v = VIEC[ten] = {"dang": True, "log": [], "ket_qua": ""}

    def lam():
        try:
            ham(v["log"].append, *a); v["ket_qua"] = "ok"
        except Exception as e:                            # noqa: BLE001 — báo lỗi lên trang thay vì chết thread
            v["log"].append("✗ " + str(e)); v["ket_qua"] = "loi"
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
        raise RuntimeError("Lô này đã dọn rồi.")
    goc = info["thu_muc"]; W = goc + "/lo"; giao_dir = info["giao_dir"]
    log_dc = W + "/kiemtra/dc/day_chuyen.log"
    if os.path.realpath(W) in day_chuyen_dang_chay(moi=True) or (os.path.exists(log_dc) and time.time() - os.path.getmtime(log_dc) < 90):
        raise RuntimeError("Dây chuyền của lô đang chạy (hoặc vừa chạy trong 90 giây qua) — chưa dọn được.")
    if not info["videos"] or not info["da_giao_het"]:      # không dựa vào việc nút trên trang bị khoá
        raise RuntimeError("KHÔNG dọn — lô chưa có video, hoặc còn video chưa giao lên Drive.")
    if not giao_hop_le(giao_dir, goc, ten):
        raise RuntimeError("KHÔNG dọn — thư mục giao lạ hoặc dùng chung với lô khác: %s" % giao_dir)
    if (D["giao"].get(giao_dir) or {}).get("cam"):
        raise RuntimeError("Chưa đọc được thư mục video đã edit trên Desktop — bấm Cho phép khi macOS hỏi quyền rồi bấm lại nút này.")
    hs = goc + "/ho_so"; os.makedirs(hs + "/bia", exist_ok=True); os.makedirs(hs + "/bt", exist_ok=True); os.makedirs(hs + "/khung", exist_ok=True)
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
    ghi("Đã lưu hồ sơ nhỏ vào %s" % hs)
    gom = "%s/da-don-%s-%s" % (goc, ten, time.strftime("%Y%m%d_%H%M%S")); os.makedirs(gom)   # gom một chỗ rồi đưa cả thư mục vào Thùng rác
    for p, ten_moi in ((goc + "/goc", "video-goc"), (W, "file-lam-viec"), (giao_dir, "video-da-edit")):
        if os.path.isdir(p):
            shutil.move(p, os.path.join(gom, ten_moi))
    vao_thung_rac(gom)
    lam_moi_du()
    ghi("Đã đưa video gốc, file trung gian và video đã edit (%.1f GB) vào Thùng rác: “%s”. Đổ Thùng rác thì ổ đĩa mới thật sự trống." % (gb, os.path.basename(gom)))


_khoa_don = threading.Lock()                             # nút dọn từng lô và nút dọn cả thư mục Drive không chạy đè lên nhau


def don_lo_khoa(ghi, ten):
    with _khoa_don:
        don_lo(ghi, ten)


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
    if loi:
        raise RuntimeError("%d lô chưa dọn được — xem lý do ở trên." % loi)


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
        return {"ok": False, "msg": "File đang được một lô chưa giao xong dùng — giao xong lô đó rồi mới xoá được."}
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
        W = "%s/%s/lo" % (LO, ten)
        for f in (doc_json(W + "/clips.json") or {}).values():
            kq[f] = "đang ở lô " + ten
        for v in (doc_json("%s/%s/ho_so/ho_so.json" % (LO, ten)) or {}).get("videos", []):
            kq[v["mvi"]] = "đã làm ở lô " + ten
    for m in hang_doi.doc(HANG_DOI):
        kq[m["id"]] = "đang trong hàng đợi"
    return kq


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
    return {"ok": True, "ten": ten, "ds": ds, "msg": "%d video, %d chưa làm." % (len(ds), sum(1 for x in ds if not x["da_lam"]))}


def api_them_hang_doi(d):
    def them(muc):
        co, n = {m["id"] for m in muc}, 0
        for x in d.get("ds", []):
            fid = str(x.get("id") or "")
            ten = os.path.basename(str(x.get("ten") or "").replace("\\", "/")).strip()   # tên file trên Drive có thể chứa "/" hay ".." -> chỉ giữ tên
            if re.fullmatch(r"[\w-]{20,}", fid) and ten.strip(".") and fid not in co:
                muc.append(dict(id=fid, ten=ten, thu_muc=str(x.get("thu_muc", "")), dai=x.get("dai", 0), ngang=bool(x.get("ngang")), nguon=str(d.get("nguon", "")),
                                them_luc=time.strftime("%d/%m %H:%M"), trang_thai="cho", lo="", loi=""))
                co.add(fid); n += 1
        return n
    n = hang_doi.sua(HANG_DOI, them)
    if not n:
        return {"ok": False, "msg": "Không có video mới để thêm."}
    chay_nen("hang_doi", chay_script, [gf.PYGF, S + "/chuan_bi_lo.py"])
    return {"ok": True, "msg": "Đã thêm %d video. Máy đang tải về và chuyển giọng nói thành chữ; xong thì nhắn Claude “làm hàng đợi”." % n}


def api_hang_doi_bo(d):
    def bo(muc):
        truoc = len(muc)
        muc[:] = [m for m in muc if not (m["id"] == d.get("id") and m["trang_thai"] in ("cho", "loi", "san_sang"))]
        return truoc - len(muc)
    da_bo = hang_doi.sua(HANG_DOI, bo)
    return {"ok": bool(da_bo), "msg": "Đã bỏ khỏi hàng đợi (file đã tải, nếu có, vẫn nằm trong thư mục lô)." if da_bo else "Mục đang chạy, chưa bỏ được."}


def chay_script(ghi, lenh):
    """Chạy một script của skill, đưa từng dòng in ra lên trang."""
    p = subprocess.Popen(lenh, cwd=S, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, BTD_LO=LO),
                         start_new_session=True)            # đóng cửa sổ app thì script vẫn chạy nốt (script tự bỏ qua lỗi in ra)
    for l in p.stdout:
        if l.strip() and "FutureWarning" not in l and "warnings.warn" not in l and "Redirects are currently" not in l:
            ghi(l.rstrip()[:300])
    if p.wait():
        raise RuntimeError("script dừng với mã %d" % p.returncode)


def api_mo(d):
    if d.get("url"):
        if not re.match(r"https://(drive|docs)\.google\.com/", d["url"]):
            return {"ok": False, "msg": "Chỉ mở link Google Drive / Sheet."}
        subprocess.Popen(["open", d["url"]])
    else:
        p = str(d.get("p") or "")
        if not os.path.exists(p) or not duoc_xem(p):
            return {"ok": False, "msg": "Không thấy trên máy (đã dọn?): %s" % p}
        subprocess.Popen(["open", "-R", p] if os.path.isfile(p) else ["open", p])
    return {"ok": True}


def api_lam_moi(_d):
    lam_moi_mang(); threading.Thread(target=lam_moi_du, daemon=True).start()
    return {"ok": D["google"]["ok"], "msg": "Đã cập nhật từ Google Sheet." if D["google"]["ok"] else "Không đọc được Google: " + D["google"]["loi"]}


API = {"/api/kho_xoa": api_kho_xoa, "/api/doc_nguon": api_doc_nguon, "/api/them_hang_doi": api_them_hang_doi, "/api/hang_doi_bo": api_hang_doi_bo,
       "/api/mo": api_mo, "/api/lam_moi": api_lam_moi,
       "/api/don_lo": lambda d: chay_nen("don:" + str(d.get("lo")), don_lo_khoa, str(d.get("lo"))) if str(d.get("lo")) in ds_lo() else {"ok": False, "msg": "Không có lô này."},
       "/api/don_nhom": lambda d: chay_nen("don_nhom", don_nhom, [t for t in d["los"] if t in ds_lo()]) if isinstance(d.get("los"), list) and d["los"] else {"ok": False, "msg": "Không có lô nào để dọn."},
       "/api/dong_bo_kho": lambda d: chay_nen("dong_bo_kho", chay_script, [gf.PYGF, S + "/dong_bo_kho.py"])}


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
    return httpd, "http://127.0.0.1:%d" % CONG


if __name__ == "__main__":
    httpd, url = make_server()
    print("Bảng theo dõi Anh Đức: " + url, flush=True)
    httpd.serve_forever()
