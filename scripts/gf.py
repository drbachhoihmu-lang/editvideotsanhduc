# -*- coding: utf-8 -*-
"""Google Drive + Sheets cho bộ công cụ (bản độc lập — không còn mượn đăng nhập của phần mềm "Ghép video Flow").

Hai mức:
1. ĐÃ ĐĂNG NHẬP (nút "Đăng nhập Google" ở mục Cài đặt của ứng dụng, hoặc `python gf.py dang-nhap`): dùng API chính thức —
   đọc / ghi Sheet, tải lên Drive, đọc thư mục riêng tư. Cần file <dữ liệu>/google/client_secret.json (OAuth "Desktop app"
   tạo một lần trên Google Cloud); mã đăng nhập lưu ở <dữ liệu>/google/token.json.
2. CHƯA ĐĂNG NHẬP: vẫn ĐỌC được những gì chia sẻ công khai ("ai có link cũng xem được") — Sheet kho cảnh / nhạc (xuất CSV),
   tải cảnh, nhạc, video gốc theo link (gdown), liệt kê thư mục Drive công khai. Mọi việc GHI (thêm dòng cảnh thiếu, giao video
   lên Drive, ghi sheet danh sách) báo lỗi rõ "chưa đăng nhập Google".
"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request, warnings, threading
import may

warnings.filterwarnings("ignore", category=FutureWarning)
PYGF = may.PY_GOOGLE                                        # tên cũ, các script khác còn dùng
THU_MUC = "application/vnd.google-apps.folder"
PHAM_VI = ["https://www.googleapis.com/auth/drive", "https://www.googleapis.com/auth/spreadsheets"]
CLIENT, TOKEN = may.GOOGLE + "/client_secret.json", may.GOOGLE + "/token.json"
# Tài khoản dịch vụ (service account): KHÔNG cần đăng nhập bằng trình duyệt. Nó chỉ làm được trên Sheet / thư mục nào đã chia sẻ
# quyền Chỉnh sửa cho địa chỉ email của nó; không tải file lên "Drive của tôi" được (không có dung lượng riêng).
DICH_VU = may.GOOGLE + "/service_account.json"
# tab → gid của các Sheet hay đọc (xuất CSV công khai cần gid; thêm tab mới thì ghi vào <dữ liệu>/google/gid.json)
GID = {("1n_rCUBFRCLi5NlDZovoDvHZd3ETCLtjKeLNPxHOAqUY", "Kho Thần Kinh"): 1568548307,
       ("1n_rCUBFRCLi5NlDZovoDvHZd3ETCLtjKeLNPxHOAqUY", "Nhạc Nền TSAnhDuc"): 119417575,
       ("1n_rCUBFRCLi5NlDZovoDvHZd3ETCLtjKeLNPxHOAqUY", "Kho minh họa"): 0,
       ("1n_rCUBFRCLi5NlDZovoDvHZd3ETCLtjKeLNPxHOAqUY", "Âm thanh hiệu ứng"): 1214731593,
       ("13Zd7uRkbGXCXurEIhPvqWInO6fjb0u4Tdi8S5fw46Rs", "THẠC SĨ ANH ĐỨC"): 878385632}
_dv = {}
_rieng = threading.local()                                 # kết nối Drive / Sheet của từng luồng


class ChuaDangNhap(RuntimeError):
    pass


# ------------------------------------------------------------------ đăng nhập
def _creds():
    """Mã đăng nhập còn dùng được, hoặc None."""
    if "c" in _dv:
        return _dv["c"]
    c = None
    if os.path.exists(TOKEN):
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            c = Credentials.from_authorized_user_file(TOKEN, PHAM_VI)
            if not c.valid:
                if c.refresh_token:
                    c.refresh(Request()); open(TOKEN, "w", encoding="utf-8").write(c.to_json())
                else:
                    c = None
        except Exception:                                    # noqa: BLE001 — mã hỏng / bị thu hồi / mất mạng: coi như chưa đăng nhập
            c = None
    if not c and os.path.exists(DICH_VU):
        try:
            from google.oauth2 import service_account
            c = service_account.Credentials.from_service_account_file(DICH_VU, scopes=PHAM_VI); _dv["dich_vu"] = True
        except Exception:                                    # noqa: BLE001
            c = None
    _dv["c"] = c
    return c


def can_dang_nhap(viec="việc này"):
    c = _creds()
    if not c:
        raise ChuaDangNhap("Chưa đăng nhập Google nên chưa làm được %s — mở ứng dụng → Cài đặt → Đăng nhập Google." % viec)
    return c


def dang_nhap():
    """Mở trình duyệt cho người dùng đăng nhập + đồng ý quyền Drive / Sheets; lưu token. → email."""
    if not os.path.exists(CLIENT):
        raise RuntimeError("Chưa có file %s — tạo OAuth client loại “Desktop app” trên Google Cloud rồi tải JSON về đặt vào đó "
                           "(hướng dẫn: HUONG-DAN-GOOGLE.md)." % CLIENT)
    from google_auth_oauthlib.flow import InstalledAppFlow
    c = InstalledAppFlow.from_client_secrets_file(CLIENT, PHAM_VI).run_local_server(port=0, open_browser=True, timeout_seconds=300,
                                                                                     success_message="Đăng nhập xong — đóng tab này và quay lại ứng dụng.")
    open(TOKEN, "w", encoding="utf-8").write(c.to_json())
    _dv.clear()
    return trang_thai()["email"]


def dang_xuat():
    if os.path.exists(TOKEN):
        os.remove(TOKEN)
    _dv.clear()


def trang_thai():
    """{"ok": đã đăng nhập, "email", "co_client": đã có client_secret.json, "loi"}."""
    kq = {"ok": False, "email": "", "co_client": os.path.exists(CLIENT), "loi": ""}
    if not _creds():
        kq["loi"] = "chưa đăng nhập Google (chỉ đọc được dữ liệu chia sẻ công khai)"
        return kq
    try:
        if "email" not in _dv:
            _dv["email"] = drive().about().get(fields="user(emailAddress)").execute()["user"]["emailAddress"]
        kq.update(ok=True, email=_dv["email"], dich_vu=bool(_dv.get("dich_vu")))
    except Exception as e:                                   # noqa: BLE001
        kq["loi"] = str(e)[:200]
    return kq


def _ket_noi(ten, ban, viec):
    """Mỗi luồng một kết nối Google riêng. 30/12/2026: các luồng của ứng dụng dùng chung một kết nối (httplib2 không cho phép)
    nên lúc mở app thỉnh thoảng bị văng, hoặc báo lỗi SSL."""
    c = can_dang_nhap(viec)
    cu = getattr(_rieng, ten, None)
    if not cu or cu[0] is not c:                             # đăng nhập lại / đăng xuất thì mã đổi → tạo kết nối mới
        from googleapiclient.discovery import build
        cu = (c, build(ten, ban, credentials=c, cache_discovery=False)); setattr(_rieng, ten, cu)
    return cu[1]


def drive():
    return _ket_noi("drive", "v3", "việc trên Google Drive")


def sheets():
    return _ket_noi("sheets", "v4", "việc trên Google Sheet")


# ------------------------------------------------------------------ link
def id_thu_muc(link):
    m = re.search(r"/folders/([\w-]{20,})", link or "") or re.search(r"[?&]id=([\w-]{20,})", link or "") or re.fullmatch(r"\s*([\w-]{25,})\s*", link or "")
    return m.group(1) if m else None


def id_tep(link):
    m = re.search(r"/d/([\w-]{20,})", link or "") or re.search(r"[?&]id=([\w-]{20,})", link or "")
    return m.group(1) if m else None


def id_sheet(link):
    """Link Google Sheet -> (id, gid)."""
    m = re.search(r"/spreadsheets/d/([\w-]{20,})", link or "")
    g = re.search(r"[#?&]gid=(\d+)", link or "")
    return (m.group(1) if m else None), (int(g.group(1)) if g else None)


def lit(s):
    """Chuỗi trong câu truy vấn Drive."""
    return "'%s'" % str(s).replace("\\", "\\\\").replace("'", "\\'")


# ------------------------------------------------------------------ Drive
def liet_ke(fid, duong=""):
    """Mọi video trong thư mục Drive (kể cả thư mục con) -> [{id, ten, thu_muc, kich_thuoc, dai, rong, cao}].
    Chưa đăng nhập: thư mục công khai đọc qua gdown (không có độ dài / kích thước; tối đa 50 file mỗi thư mục)."""
    if not _creds():
        return _liet_ke_cong_khai(fid)
    dr, kq, token = drive(), [], None
    while True:
        r = dr.files().list(q="'%s' in parents and trashed = false" % fid, pageSize=200, pageToken=token, orderBy="name",
                            fields="nextPageToken, files(id, name, mimeType, size, videoMediaMetadata)",
                            supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
        for f in r.get("files", []):
            if f["mimeType"] == THU_MUC:
                kq += liet_ke(f["id"], (duong + "/" + f["name"]).strip("/"))
            elif f["mimeType"].startswith("video/") or f["name"].lower().endswith((".mp4", ".mov")):
                v = f.get("videoMediaMetadata", {})
                kq.append({"id": f["id"], "ten": f["name"], "thu_muc": duong, "kich_thuoc": int(f.get("size", 0)),
                           "dai": round(int(v.get("durationMillis", 0)) / 1000, 1), "rong": v.get("width", 0), "cao": v.get("height", 0)})
        token = r.get("nextPageToken")
        if not token:
            return kq


def _liet_ke_cong_khai(fid):
    import gdown
    try:
        ds = gdown.download_folder(id=fid, skip_download=True, quiet=True, use_cookies=False)
    except Exception as e:                                   # noqa: BLE001
        raise ChuaDangNhap("Không đọc được thư mục Drive này khi chưa đăng nhập Google (thư mục riêng tư hoặc quá 50 file): %s" % str(e)[:150])
    kq = []
    for f in ds or []:
        duong = str(getattr(f, "path", "")).replace("\\", "/")
        if duong.lower().endswith((".mp4", ".mov")):
            kq.append({"id": f.id, "ten": os.path.basename(duong), "thu_muc": os.path.dirname(duong), "kich_thuoc": 0, "dai": 0, "rong": 0, "cao": 0})
    return kq


def ten_thu_muc(fid):
    if not _creds():
        return "Thư mục Drive %s…" % fid[:8]
    return drive().files().get(fileId=fid, fields="name", supportsAllDrives=True).execute()["name"]


def tai_ve(fid, dich):
    """Tải một file Drive về máy; ghi .part rồi đổi tên. Đã đăng nhập: API. Chưa: link công khai (gdown)."""
    tam = dich + ".part"
    try:
        if _creds():
            from googleapiclient.http import MediaIoBaseDownload
            with io.FileIO(tam, "wb") as f:
                tai = MediaIoBaseDownload(f, drive().files().get_media(fileId=fid, supportsAllDrives=True), chunksize=16 * 1024 * 1024)
                xong = False
                while not xong:
                    _, xong = tai.next_chunk(num_retries=5)
        else:
            import gdown
            if not gdown.download(id=fid, output=tam, quiet=True, use_cookies=False) or not os.path.exists(tam):
                raise ChuaDangNhap("file không chia sẻ công khai — cần đăng nhập Google")
            if os.path.getsize(tam) < 20000 and open(tam, "rb").read(200).lstrip().lower().startswith((b"<!doctype", b"<html")):
                raise ChuaDangNhap("Drive trả về trang web thay vì file (file riêng tư hoặc bị giới hạn tải) — cần đăng nhập Google")
    except BaseException:                                    # tải lỗi / bị ngắt: không để lại file .part dở
        if os.path.exists(tam):
            os.remove(tam)
        raise
    os.replace(tam, dich)


def tai_len(tep, thu_muc_id, ten):
    """Tải một file lên thư mục Drive; đã có file cùng tên trong thư mục thì ĐÈ nội dung (giữ link). → {"id", "de"}."""
    from googleapiclient.http import MediaFileUpload
    d = drive()
    co = d.files().list(q="'%s' in parents and trashed=false and name=%s" % (thu_muc_id, lit(ten)), fields="files(id)", pageSize=5,
                        supportsAllDrives=True, includeItemsFromAllDrives=True).execute().get("files", [])
    media = MediaFileUpload(str(tep), mimetype="video/mp4", resumable=True, chunksize=16 * 1024 * 1024)
    if co:
        yc = d.files().update(fileId=co[0]["id"], media_body=media, fields="id", supportsAllDrives=True)
    else:
        yc = d.files().create(body={"name": ten, "parents": [thu_muc_id]}, media_body=media, fields="id", supportsAllDrives=True)
    kq = None
    while kq is None:
        _, kq = yc.next_chunk(num_retries=5)
    return {"id": kq["id"], "de": bool(co)}


# ------------------------------------------------------------------ Sheet
def _tach_vung(vung):
    """"'Tab'!A1:I" -> (tab, cột cuối tính từ 1 hoặc None)."""
    m = re.fullmatch(r"'?(.+?)'?!([A-Z]+)(\d*)(?::([A-Z]+)(\d*))?", vung)
    if not m:
        raise ValueError("Vùng sheet lạ: %s" % vung)
    so = lambda c: sum((ord(x) - 64) * 26 ** i for i, x in enumerate(reversed(c)))
    return m.group(1), so(m.group(4) or m.group(2))


def _gid(sid, tab):
    if (sid, tab) in GID:
        return GID[(sid, tab)]
    try:
        return json.load(open(may.GOOGLE + "/gid.json", encoding="utf-8"))["%s|%s" % (sid, tab)]
    except (OSError, ValueError, KeyError):
        raise ChuaDangNhap("Chưa đăng nhập Google và chưa biết gid của tab “%s” để đọc công khai." % tab)


def _doc_cong_khai(sid, vung):
    tab, cot = _tach_vung(vung)
    url = "https://docs.google.com/spreadsheets/d/%s/export?format=csv&gid=%d" % (sid, _gid(sid, tab))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
            loai, than = r.headers.get("Content-Type", ""), r.read()
    except Exception as e:                                   # noqa: BLE001
        raise ChuaDangNhap("Không đọc được Sheet khi chưa đăng nhập Google (%s)." % str(e)[:120])
    if "text/csv" not in loai:
        raise ChuaDangNhap("Sheet này không chia sẻ công khai — cần đăng nhập Google.")
    hang = []
    for r in csv.reader(io.StringIO(than.decode("utf-8"))):
        r = r[:cot]
        while r and not r[-1].strip():
            r.pop()
        hang.append(r)
    while hang and not hang[-1]:
        hang.pop()
    return hang


def chay(yc):
    """yc.execute() có thử lại: Google giới hạn số lần đọc / ghi Sheet MỖI PHÚT (lỗi 429). 10/12/2026: giao ~30 video cùng lúc
    (mỗi video còn cộng số lần dùng cảnh) -> 19 video dừng ở bước ghi Sheet dù video đã lên Drive. Gặp 429 / 5xx thì chờ rồi
    làm lại (tổng tối đa ~5 phút — hạn mức tính theo phút nên chờ là qua)."""
    import random
    from googleapiclient.errors import HttpError
    for lan, cho in enumerate((10, 20, 30, 45, 60, 60, 60, None)):
        try:
            return yc.execute()
        except HttpError as e:
            ma = getattr(e, "status_code", None) or getattr(getattr(e, "resp", None), "status", 0)
            if cho is None or int(ma) not in (429, 500, 502, 503):
                raise
            print("  (Google báo bận / quá hạn mức %s — chờ %d giây rồi thử lại, lần %d)" % (ma, cho, lan + 1), flush=True)
            time.sleep(cho + random.uniform(0, 5))


def doc_vung(sid, vung):
    if not _creds():
        return _doc_cong_khai(sid, vung)
    return chay(sheets().spreadsheets().values().get(spreadsheetId=sid, range=vung)).get("values", [])


def ghi_vung(sid, vung, hang):
    can_dang_nhap("ghi vào Google Sheet")
    chay(sheets().spreadsheets().values().update(spreadsheetId=sid, range=vung, valueInputOption="RAW", body={"values": hang}))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["dang-nhap"]:
        print("Đã đăng nhập Google: %s" % dang_nhap())
    elif a[:1] == ["dang-xuat"]:
        dang_xuat(); print("Đã đăng xuất Google trên máy này.")
    else:
        print(json.dumps(trang_thai(), ensure_ascii=False))
