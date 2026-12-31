# -*- coding: utf-8 -*-
"""LƯỢT CHẠY — mỗi lúc chỉ N video được làm, N = 1–4 chọn trong Cài đặt (cai-dat.json "so_video_cung_luc", 17/12/2026; mặc định 1).

Bộ điều phối của mỗi video (dieu_phoi.py) xin lượt trước khi làm (cân màu, AI biên tập, máy kiểm, xem lại, dựng) và trả lượt khi:
xong / lỗi / dừng ở bước CHỜ BẠN TẠO CẢNH (lúc đó video kế tiếp được làm). Bấm "Đã tạo xong cảnh" thì video đó xin lượt lại để dựng.
Thứ tự: video thêm trước làm trước (theo lúc tạo thư mục làm việc). Dây chuyền máy của video (day_chuyen.py) chỉ bắt đầu việc mới khi
có file <lam-viec>/kiemtra/dc/luot.ok — bộ điều phối tạo file này khi giữ lượt, xoá khi trả lượt.
N video = N chỗ (luot.lock, luot_2.lock…). Việc nặng và AI còn qua khoá "nang" / "ai" (may.so_cho). Ô "tung_video" cũ đã bỏ: tắt nó là
bật hết cả hàng (17/12/2026: 70 video cùng chạy mà không nhanh hơn).
Lượt = khoá file (msvcrt / fcntl) nên tiến trình chết là lượt tự nhả. Hàng chờ: <dữ liệu>/.luot/<thứ tự>_<video>.json (pid).
"""
import contextlib, json, os, subprocess, time
import hang_doi, may

THU_MUC = may.HOME + "/.luot"


# ------------------------------------------------------------------ XẾP HÀNG (3/12/2026): video chưa tới lượt KHÔNG có tiến trình nào
# Người dùng: "làm từng video 1 … không phải luôn theo dõi cả 11 video". Bấm Chạy khi đang có video khác làm → chỉ ghi dấu
# <lam-viec>/kiemtra/xep_hang.txt. Video đang làm xong / lỗi / dừng chờ tạo cảnh → bộ điều phối của nó gọi goi_ke_tiep() bật video
# xếp trước nhất (ứng dụng cũng gọi vài giây một lần, phòng khi video đang làm bị bấm Dừng).
DAU_HANG = "kiemtra/xep_hang.txt"


def _W(ten):
    return "%s/%s/%s" % (may.LO, ten, may.TRONG)


def _ds():
    try:
        return [t for t in os.listdir(may.LO) if os.path.exists(_W(t) + "/config.json")]
    except OSError:
        return []


def dang_lam(tru=None):
    """Các video đang có bộ điều phối sống (đang làm, hoặc đang tạm dừng giữa chừng)."""
    return [t for t in _ds() if t != tru and may.tien_trinh_song(may.pid_that(_W(t) + "/kiemtra/dc/pid_dieu_phoi.txt"))]


def hang_cho():
    """Video đang xếp hàng, thêm trước đứng trước."""
    ds = []
    for t in _ds():
        if os.path.exists(_W(t) + "/" + DAU_HANG):
            try:
                ds.append((os.path.getctime(_W(t) + "/clips.json"), t))
            except OSError:
                ds.append((time.time(), t))
    return [t for _, t in sorted(ds)]


def xep(ten):
    os.makedirs(_W(ten) + "/kiemtra", exist_ok=True)
    open(_W(ten) + "/" + DAU_HANG, "w", encoding="utf-8").write(time.strftime("%H:%M %d/%m"))


def bo_xep(ten):
    try:
        os.remove(_W(ten) + "/" + DAU_HANG)
        return True
    except OSError:
        return False


def bat(ten):
    """Bật bộ điều phối cho một video (tiến trình riêng, đóng ứng dụng vẫn chạy)."""
    W = _W(ten)
    os.makedirs(W + "/kiemtra/dp", exist_ok=True); os.makedirs(W + "/kiemtra/dc", exist_ok=True)
    env = dict(os.environ, BTD_LO=may.LO, PYTHONUTF8="1"); env.pop("DSV_BATCH", None)
    p = subprocess.Popen([may.PY, "-X", "utf8", may.HERE + "/dieu_phoi.py", W], cwd=may.HERE, env=env,
                         stdout=open(W + "/kiemtra/dp/dieu_phoi.out", "a", encoding="utf-8"), stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, creationflags=may.KHONG_CUA_SO, start_new_session=not may.WIN)
    open(W + "/kiemtra/dc/pid_dieu_phoi.txt", "w").write(str(p.pid))   # ghi ngay: lệnh Chạy kế tiếp thấy đã có video đang làm
    return p


# ------------------------------------------------------------------ LẤY VIDEO cũng theo lượt (31/12/2026)
# Người dùng: "bấm bắt đầu 27 video, muốn làm từng video 1, không chiếm CPU để đợi". Trước đây chuan_bi_lo.py tải + chuyển chữ một mạch cả
# hàng rồi mới biên tập. Nay (khi bật "tự chạy") mỗi lần nó chỉ lấy MỘT video rồi thoát; còn chỗ thì goi_ke_tiep() gọi lấy video kế.
HANG_DOI = may.LO + "/hang_doi.json"
HD_TAM = may.LO + "/hang_doi_tam_dung.txt"                  # có file này = khâu lấy video đang tạm dừng / chờ bấm ▶ Bắt đầu


@contextlib.contextmanager
def xet_cho():
    """Đếm chỗ trống + bật video phải làm liền một mạch: ứng dụng và các bộ điều phối cùng xét một lúc thì bật thừa video."""
    os.makedirs(THU_MUC, exist_ok=True)
    with open(THU_MUC + "/xet_cho.lock", "a") as f:
        may.khoa(f)
        yield


def dang_lay():
    """chuan_bi_lo.py đang lấy video (còn giữ khoá hàng đợi)? Tính là chiếm một chỗ."""
    try:
        with open(HANG_DOI + ".lock", "a") as f:
            may.khoa(f, cho=False)
        return False
    except BlockingIOError:
        return True
    except OSError:
        return False


def lay_theo_luot():
    """Có video chờ lấy mà máy được tự lấy (bật "tự chạy", không tạm dừng)?"""
    return (may.cai_dat().get("tu_chay", True) and not os.path.exists(HD_TAM)
            and any(m["trang_thai"] == "cho" for m in hang_doi.doc(HANG_DOI)))


def het_cho():
    """Video đang làm + đang xếp hàng đã đủ số chỗ? (chuan_bi_lo.py hỏi lại ngay trước khi lấy một video)"""
    with xet_cho():
        return len(dang_lam()) + len(hang_cho()) >= may.so_cung_luc()


def bat_lay():
    """Lấy một video kế tiếp về (tiến trình riêng, đóng ứng dụng vẫn chạy). Chờ nó giữ khoá hàng đợi rồi mới trả về, để người xét sau thấy."""
    env = dict(os.environ, BTD_LO=may.LO, PYTHONUTF8="1"); env.pop("DSV_BATCH", None)
    p = subprocess.Popen([may.PY, "-X", "utf8", may.HERE + "/chuan_bi_lo.py"], cwd=may.HERE, env=env,
                     stdout=open(THU_MUC + "/lay_video.out", "a", encoding="utf-8"), stderr=subprocess.STDOUT,
                     stdin=subprocess.DEVNULL, creationflags=may.KHONG_CUA_SO, start_new_session=not may.WIN)
    het = time.time() + 8
    while time.time() < het and p.poll() is None and not dang_lay():
        time.sleep(0.1)


def goi_ke_tiep(tru=None):
    with xet_cho():
        return _goi_ke_tiep(tru)


def _goi_ke_tiep(tru):
    """Còn chỗ (số video đang làm + đang lấy về, trừ `tru` = video sắp thoát, < so_cung_luc) → bật các video xếp trước nhất cho đủ; hết video
    xếp hàng mà vẫn còn chỗ → lấy video kế tiếp về. Trả tên các video vừa bật."""
    dang = dang_lam(tru)
    if tru is None and dang and all(os.path.exists(_W(t) + "/kiemtra/tam_ngung.txt") for t in dang):
        return None                                        # người dùng đang TẠM DỪNG hết: không tự gọi thêm (17/12/2026)
    lay = dang_lay()
    trong = may.so_cung_luc() - len(dang) - lay
    kq = []
    for ten in hang_cho() if trong > 0 else []:
        if len(kq) >= trong:
            break
        if ten == tru or not bo_xep(ten):                   # bỏ dấu được = mình giành quyền bật (ứng dụng và bộ điều phối có thể cùng gọi)
            continue
        bat(ten); kq.append(ten)
    if len(kq) < trong and not lay and lay_theo_luot():    # khâu lấy video chỉ có một tiến trình
        bat_lay()
    return ", ".join(kq) or None


class Luot:
    def __init__(self, W, ten):
        self.W, self.ten, self.f, self.cho = W, ten, None, 0
        self.ok = W + "/kiemtra/dc/luot.ok"
        try:
            self.thu_tu = os.path.getctime(W + "/clips.json")   # video thêm trước làm trước
        except OSError:
            self.thu_tu = time.time()
        self.ve = "%s/%017.6f_%s.json" % (THU_MUC, self.thu_tu, ten)

    def _dang_cho(self):
        """Các video đang chờ lượt (tiến trình còn sống), xếp theo thứ tự."""
        ds = []
        for f in sorted(os.listdir(THU_MUC)):
            p = os.path.join(THU_MUC, f)
            try:
                pid = json.load(open(p, encoding="utf-8"))["pid"]
            except (OSError, ValueError, KeyError):
                continue
            if may.tien_trinh_song(pid):
                ds.append(f)
            else:
                try:
                    os.remove(p)
                except OSError:
                    pass
        return ds

    def nguoi_giu(self):
        ds = []
        for k in range(1, 5):
            try:
                ds.append(open("%s/dang_lam_%d.txt" % (THU_MUC, k), encoding="utf-8").read().strip())
            except OSError:
                pass
        return ", ".join(x for x in ds if x)

    def _gianh(self):
        """Giành một chỗ còn trống trong so_cung_luc() chỗ. → True nếu được."""
        for k in range(1, may.so_cung_luc() + 1):
            f = open(THU_MUC + ("/luot.lock" if k == 1 else "/luot_%d.lock" % k), "a")
            try:
                may.khoa(f, cho=False)
            except BlockingIOError:
                f.close(); continue
            self.f, self.cho = f, k
            return True
        return False

    def lay(self, bao=None):
        """Chờ tới lượt (bao(chuỗi) được gọi định kỳ để hiện "đang chờ video X"). Đã giữ lượt thì thôi."""
        if self.f:
            return
        os.makedirs(THU_MUC, exist_ok=True)
        json.dump({"pid": os.getpid(), "video": self.ten}, open(self.ve, "w", encoding="utf-8"))
        lan_bao = 0
        while True:
            ds = self._dang_cho()
            dau = ds[0] if ds else os.path.basename(self.ve)
            if dau == os.path.basename(self.ve):
                if self._gianh():
                    break
            if bao and time.time() - lan_bao > 20:
                g = self.nguoi_giu()
                vi_tri = ds.index(os.path.basename(self.ve)) + 1 if os.path.basename(self.ve) in ds else 1
                bao("Chờ tới lượt — %s%s" % ("đang làm %s" % g if g else "video khác đang chạy", ", còn %d video xếp trước" % (vi_tri - 1) if vi_tri > 1 else ""))
                lan_bao = time.time()
            time.sleep(3)
        try:
            os.remove(self.ve)
        except OSError:
            pass
        open("%s/dang_lam_%d.txt" % (THU_MUC, self.cho), "w", encoding="utf-8").write(self.ten)
        open(self.ok, "w").close()

    def giu(self):
        """Đang được phép làm?"""
        return bool(self.f) or os.path.exists(self.ok)

    def tha(self):
        """Trả lượt (xong / lỗi / dừng chờ người dùng tạo cảnh)."""
        if os.path.exists(self.ok):
            os.remove(self.ok)
        if not self.f:
            return
        try:
            os.remove("%s/dang_lam_%d.txt" % (THU_MUC, self.cho))
        except OSError:
            pass
        self.f.close(); self.f = None
