# -*- coding: utf-8 -*-
"""LƯỢT CHẠY — mỗi lúc chỉ MỘT video được làm (người dùng 1/12/2026: "chạy từng tập một, chạy xong tập này mới tới tập khác").

Bộ điều phối của mỗi video (dieu_phoi.py) xin lượt trước khi làm (cân màu, AI biên tập, máy kiểm, xem lại, dựng) và trả lượt khi:
xong / lỗi / dừng ở bước CHỜ BẠN TẠO CẢNH (lúc đó video kế tiếp được làm). Bấm "Đã tạo xong cảnh" thì video đó xin lượt lại để dựng.
Thứ tự: video thêm trước làm trước (theo lúc tạo thư mục làm việc). Dây chuyền máy của video (day_chuyen.py) chỉ bắt đầu việc mới khi
có file <lam-viec>/kiemtra/dc/luot.ok — bộ điều phối tạo file này khi giữ lượt, xoá khi trả lượt.
Tuỳ chọn: cai-dat.json "tung_video" (ô tick ở mục Cài đặt, mặc định bật). Tắt thì nhiều video cùng chạy như trước (việc nặng và
AI vẫn lần lượt nhờ khoá "nang" / "ai").
Lượt = khoá file (msvcrt / fcntl) nên tiến trình chết là lượt tự nhả. Hàng chờ: <dữ liệu>/.luot/<thứ tự>_<video>.json (pid).
"""
import json, os, subprocess, time
import may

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


def goi_ke_tiep(tru=None):
    """Không còn video nào đang làm (trừ `tru` = video sắp thoát) → bật video xếp hàng trước nhất. Trả tên video vừa bật."""
    mot = may.cai_dat().get("tung_video", True)
    if mot and dang_lam(tru):
        return None
    kq = None
    for ten in hang_cho():
        if ten == tru or not bo_xep(ten):                   # bỏ dấu được = mình giành quyền bật (ứng dụng và bộ điều phối có thể cùng gọi)
            continue
        bat(ten); kq = ten
        if mot:
            break
    return kq


class Luot:
    def __init__(self, W, ten):
        self.W, self.ten, self.f = W, ten, None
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
        try:
            return open(THU_MUC + "/dang_lam.txt", encoding="utf-8").read().strip()
        except OSError:
            return ""

    def lay(self, bao=None):
        """Chờ tới lượt (bao(chuỗi) được gọi định kỳ để hiện "đang chờ video X"). Đã giữ lượt thì thôi."""
        if self.f:
            return
        if not may.cai_dat().get("tung_video", True):       # Cài đặt: cho nhiều video cùng chạy (như trước 1/12/2026) → không xếp lượt
            if not os.path.exists(self.ok):
                open(self.ok, "w").close()
            return
        os.makedirs(THU_MUC, exist_ok=True)
        json.dump({"pid": os.getpid(), "video": self.ten}, open(self.ve, "w", encoding="utf-8"))
        lan_bao = 0
        while True:
            ds = self._dang_cho()
            dau = ds[0] if ds else os.path.basename(self.ve)
            if dau == os.path.basename(self.ve):
                f = open(THU_MUC + "/luot.lock", "a")
                try:
                    may.khoa(f, cho=False)
                    self.f = f
                    break
                except BlockingIOError:
                    f.close()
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
        open(THU_MUC + "/dang_lam.txt", "w", encoding="utf-8").write(self.ten)
        open(self.ok, "w").close()

    def giu(self):
        """Đang được phép làm? (giữ lượt, hoặc chế độ nhiều video cùng chạy)"""
        return bool(self.f) or os.path.exists(self.ok)

    def tha(self):
        """Trả lượt (xong / lỗi / dừng chờ người dùng tạo cảnh)."""
        if os.path.exists(self.ok):
            os.remove(self.ok)
        if not self.f:
            return
        try:
            if self.nguoi_giu() == self.ten:
                os.remove(THU_MUC + "/dang_lam.txt")
        except OSError:
            pass
        self.f.close(); self.f = None
