# -*- coding: utf-8 -*-
"""Cầu nối sang phần mềm "Ghép video Flow" trên máy này: dùng lại ĐĂNG NHẬP GOOGLE (Drive + Sheets) và BỘ DÒ CẢNH của nó,
không cài thêm thư viện, không sửa gì bên đó. PHẢI chạy bằng python của Ghép video Flow (hằng PYGF) vì thư viện Google,
torch nằm trong venv đó. Nếu Ghép video Flow đổi tên hàm thì chỉ cần sửa file này.
Tài khoản Google (đăng nhập ở Ghép video Flow → tab Cài đặt) đã kiểm 20/11/2026: sửa được 2 Sheet (DANH SÁCH VIDEO oke,
Kho video minh họa), thêm file được vào thư mục giao "EDIT VIDEO THS ANH ĐỨC AI 2026", đọc được các thư mục video gốc.
"""
import io, os, sys, warnings

warnings.filterwarnings("ignore", category=FutureWarning)   # google báo python 3.11 sắp hết hỗ trợ — không liên quan
GF_DIR = os.path.expanduser("~/bachoiAI/GetLinktoText/GoogleFlowGhepVideo")
PYGF = os.path.expanduser("~/bachoiAI/GetLinktoText/venv/bin/python")
if GF_DIR not in sys.path:
    sys.path.insert(0, GF_DIR)
THU_MUC = "application/vnd.google-apps.folder"


def _creds():
    import drive_len
    c = drive_len.creds(False, log=lambda s: None)
    if not c:
        raise RuntimeError("Chưa đăng nhập Google: mở Ghép video Flow → tab Cài đặt → Đăng nhập Google.")
    return c


def drive():
    import drive_len
    return drive_len._drive(_creds())


def sheets():
    import drive_len
    return drive_len._sheets(_creds())


def id_thu_muc(link):
    import drive_len
    return drive_len.folder_id(link)


def id_sheet(link):
    """Link Google Sheet -> (id, gid)."""
    import drive_len
    return drive_len.sheet_id_gid(link)


def liet_ke(fid, duong=""):
    """Mọi video trong thư mục Drive (kể cả thư mục con) -> [{id, ten, thu_muc, kich_thuoc, dai, rong, cao}]."""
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


def ten_thu_muc(fid):
    return drive().files().get(fileId=fid, fields="name", supportsAllDrives=True).execute()["name"]


def tai_ve(fid, dich):
    """Tải một file Drive về máy bằng tài khoản đã đăng nhập (không bị chặn như gdown); ghi .part rồi đổi tên."""
    from googleapiclient.http import MediaIoBaseDownload
    tam = dich + ".part"
    try:
        with io.FileIO(tam, "wb") as f:
            tai = MediaIoBaseDownload(f, drive().files().get_media(fileId=fid, supportsAllDrives=True), chunksize=16 * 1024 * 1024)
            xong = False
            while not xong:
                _, xong = tai.next_chunk(num_retries=5)
    except BaseException:                                  # tải lỗi / bị ngắt: không để lại file .part dở
        if os.path.exists(tam):
            os.remove(tam)
        raise
    os.replace(tam, dich)


def doc_vung(sid, vung):
    return sheets().spreadsheets().values().get(spreadsheetId=sid, range=vung).execute().get("values", [])


def ghi_vung(sid, vung, hang):
    sheets().spreadsheets().values().update(spreadsheetId=sid, range=vung, valueInputOption="RAW", body={"values": hang}).execute()
