# -*- coding: utf-8 -*-
"""Cài đặt của MÁY — một chỗ cho mọi script và cho ứng dụng: đường dẫn dữ liệu, python nào chạy việc gì, khoá file,
thùng rác, mở file, phông chữ. Chạy được trên Windows lẫn macOS (bản gốc viết cho macOS: fcntl, ~/AI/ds-video-vertical…).

Cài đặt riêng của máy nằm ở <kho mã>/cai-dat.json (KHÔNG đưa lên git): {"du_lieu": "...", "thu_muc_giao": "...", "ai": {...},
"whisper": {...}}. Không có file thì dùng mặc định: dữ liệu ở <kho mã>/du-lieu (Windows) hoặc ~/AI/ds-video-vertical (máy Mac cũ).

Windows: python mặc định in / đọc bằng bảng mã cp1252 → chữ Việt lỗi. Module này tự chạy lại tiến trình gốc ở chế độ UTF-8
(-X utf8) và đặt PYTHONUTF8=1 cho mọi tiến trình con, nên script nào cũng nên `import may` (cfg.py đã import sẵn).
"""
import contextlib
import json, os, subprocess, sys, time

WIN = os.name == "nt"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
GOC = os.path.dirname(HERE)                                 # thư mục kho mã (có scripts/, app/, remotion/…)
CAI_DAT_P = GOC + "/cai-dat.json"
KHONG_CUA_SO = 0x08000000 if WIN else 0                      # CREATE_NO_WINDOW: tiến trình con không bật cửa sổ đen


def _utf8():
    """Tiến trình gốc trên Windows chưa ở chế độ UTF-8 → chạy lại chính nó với -X utf8 (con cháu thừa hưởng PYTHONUTF8)."""
    if not WIN or sys.flags.utf8_mode:
        return
    os.environ["PYTHONUTF8"] = "1"; os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    a0 = sys.argv[0] if sys.argv else ""
    if a0 and os.path.isfile(a0) and not os.environ.get("DSV_KHONG_CHAY_LAI"):
        sys.exit(subprocess.call([sys.executable, "-X", "utf8"] + sys.argv))
    for f in (sys.stdout, sys.stderr):                       # python -c / REPL: ít nhất in ra không lỗi
        try:
            f.reconfigure(encoding="utf-8", errors="replace")
        except Exception:                                    # noqa: BLE001
            pass


_utf8()


def cai_dat():
    try:
        return json.load(open(CAI_DAT_P, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def luu_cai_dat(d):
    tam = CAI_DAT_P + ".tam"
    json.dump(d, open(tam, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tam, CAI_DAT_P)


_cd = cai_dat()
_mac = os.path.expanduser("~/AI/ds-video-vertical")
duong = lambda p: os.path.abspath(os.path.expanduser(p)).replace("\\", "/")
HOME = duong(os.environ.get("DSV_HOME") or _cd.get("du_lieu") or (_mac if not WIN and os.path.isdir(_mac) else GOC + "/du-lieu"))
LO = duong(os.environ.get("BTD_LO") or HOME + "/video")       # mỗi lô: LO/<tên lô>/{goc, lo, giao?}
BROLL_DIR = HOME + "/broll-anhduc"                           # bảng chữ của kho cảnh (video nằm trên Drive)
NHAC = HOME + "/nhac"                                        # nhạc nền: kho/ (bản gốc) + kho/prep/ (bản ghép) + catalog.json
NHAC_CAT = NHAC + "/kho/prep/catalog.json"
NHAC_MD = NHAC + "/kho/KHO-NHAC.md"
KHO_MD = BROLL_DIR + "/KHO.md"
GOOGLE = HOME + "/google"                                    # client_secret.json + token.json của đăng nhập Google riêng
_co = lambda p, q: p if os.path.exists(p) else q
SFX = _co(HOME + "/sfx-anhduc", GOC + "/sfx-anhduc")
REMOTION = _co(HOME + "/the-chu-remotion/node_modules", GOC + "/remotion/node_modules")[:-len("/node_modules")]
MAU_MAU = _co(HOME + "/hoc-mau/thac-si-anh-duc/mau_mau.json", GOC + "/references/mau-anhduc/mau_mau.json")
FONTS = GOC + "/fonts"                                       # Montserrat-Black.ttf, Montserrat-ExtraBold.ttf (kiểu Anh Đức)
GPU_LOCK = HOME + "/.gpu_whisper.lock"
DESKTOP = duong("~/Desktop")
GIAO = duong(_cd.get("thu_muc_giao") or DESKTOP)             # nơi đặt thư mục "Video Thac si Anh Duc - LO …"
# python: Windows dùng một python cho mọi việc; máy Mac cũ có 3 venv riêng (chính / mlx-whisper / Ghép video Flow)
PY = _co(HOME + "/.venv/bin/python", sys.executable)
PY_WHISPER = PY if WIN else _co(HOME + "/.venv-mlx/bin/python", _co(_mac + "/.venv-mlx/bin/python", PY))   # Mac: nghe bằng GPU Apple; dữ liệu dời chỗ vẫn tìm thấy
# nén video trung gian bằng card đồ hoạ: NVIDIA (Windows) / chip Apple (Mac, q 85 ≈ crf 14 của libx264); nơi gọi thử trước, không được thì libx264
NEN_GPU = (["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "constqp", "-qp", "15", "-pix_fmt", "yuv420p"] if sys.platform != "darwin" else
           ["-c:v", "h264_videotoolbox", "-q:v", "85", "-pix_fmt", "yuv420p"])
PY_GOOGLE = PY if WIN else _co(os.path.expanduser("~/bachoiAI/GetLinktoText/venv/bin/python"), PY)
for _d in (HOME, LO, BROLL_DIR, NHAC + "/kho/prep", GOOGLE):
    os.makedirs(_d, exist_ok=True)


# ------------------------------------------------------------------ khoá file (thay fcntl.flock)
def khoa(f, cho=True):
    """Giữ khoá độc quyền trên file đang mở `f` tới khi đóng file. cho=False: đang bị giữ thì ném BlockingIOError."""
    if WIN:
        import msvcrt
        while True:
            try:
                f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError:
                if not cho:
                    raise BlockingIOError("file đang bị khoá")
                time.sleep(0.2)
    else:
        import fcntl
        fcntl.flock(f, fcntl.LOCK_EX | (0 if cho else fcntl.LOCK_NB))


TRONG = "lam-viec"                                          # thư mục làm việc bên trong thư mục của mỗi video: <video>/{goc, lam-viec, giao}
DA_GIAO = HOME + "/da-giao"                                 # hồ sơ nhỏ của video đã giao + đã dọn (thư mục video thì vào Thùng rác)


def so_cung_luc():
    """Số video chạy cùng lúc, 1–4 (Cài đặt, 17/12/2026 — thay ô "Chạy từng video một": bỏ tick là 70 video cùng bật)."""
    try:
        return min(4, max(1, int(cai_dat().get("so_video_cung_luc", 1))))
    except (TypeError, ValueError):
        return 1


def so_cho(ten):
    """Số việc cùng loại được chạy một lúc: "ai" = bằng số video; "nang" (cân màu, dựng) = 1, từ x3 trở lên là 2; loại khác = 1."""
    n = so_cung_luc()
    return n if ten == "ai" else (2 if n >= 3 else 1) if ten == "nang" else 1


@contextlib.contextmanager
def giu(ten):
    """Khoá chung cả máy theo tên (vd "nang" = việc nặng CPU, "ai" = phiên AI): mỗi lúc chỉ so_cho(ten) việc loại đó chạy;
    việc khác chờ. Đổi số video trong Cài đặt thì việc đang chờ thấy ngay. Nhả khi ra khỏi `with`."""
    f = None
    while f is None:
        for k in range(1, so_cho(ten) + 1):
            g = open("%s/.khoa_%s%s.lock" % (HOME, ten, "" if k == 1 else "_%d" % k), "a")
            try:
                khoa(g, cho=False); f = g
                break
            except BlockingIOError:
                g.close()
        else:
            time.sleep(0.5)
    try:
        yield
    finally:
        f.close()


def cap_quyen(p):
    """Windows: cho tài khoản đang dùng toàn quyền (kế thừa xuống mọi file tạo sau) trên thư mục `p`. Cần vì AI chạy trong
    "hộp cát" tạo file bằng tài khoản khác — thiếu bước này thì lúc dọn không xoá / không đưa vào Thùng rác được."""
    if not WIN:
        return
    try:
        nguoi = ("%s\\%s" % (os.environ.get("USERDOMAIN", ""), os.environ.get("USERNAME", ""))).strip("\\")
        subprocess.run(["icacls", os.path.abspath(p), "/grant", nguoi + ":(OI)(CI)F", "/Q"], capture_output=True, timeout=120,
                       creationflags=KHONG_CUA_SO)
    except Exception:                                        # noqa: BLE001 — không cấp được thì thôi, lúc dọn sẽ báo
        pass


# ------------------------------------------------------------------ hệ điều hành
def thung_rac(p):
    """Đưa file / thư mục vào Thùng rác (lấy lại được)."""
    p = os.path.abspath(p)
    if WIN:
        import ctypes
        from ctypes import wintypes

        class SH(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                        ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL), ("hNameMappings", ctypes.c_void_p),
                        ("lpszProgressTitle", wintypes.LPCWSTR)]
        op = SH(None, 3, p + "\0\0", None, 0x0040 | 0x0010 | 0x0004 | 0x0400, False, None, None)   # FO_DELETE; ALLOWUNDO|NOCONFIRMATION|SILENT|NOERRORUI
        r = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if r or os.path.exists(p):
            raise OSError("Không đưa được vào Thùng rác (mã %d): %s" % (r, p))
        return
    import shutil
    rac = os.path.expanduser("~/.Trash"); dich = os.path.join(rac, os.path.basename(p))
    if os.path.exists(dich):
        goc, duoi = os.path.splitext(dich); dich = "%s %s%s" % (goc, time.strftime("%H.%M.%S"), duoi)
    try:
        shutil.move(p, dich)
    except OSError:
        q = p.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.run(["osascript", "-e", 'tell application "Finder" to delete (POSIX file "%s")' % q], check=True, capture_output=True, timeout=120)


def mo(p, chi_ra=False):
    """Mở link / file / thư mục bằng chương trình mặc định; chi_ra=True: mở thư mục chứa và chọn file đó."""
    if WIN:
        if chi_ra and os.path.isfile(p):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(p)])
        else:
            os.startfile(os.path.normpath(p) if os.path.exists(p) else p)   # noqa: S606
    else:
        subprocess.Popen(["open", "-R", p] if chi_ra and os.path.isfile(p) else ["open", p])


def dung_luong_gb(p):
    """Dung lượng một thư mục (GB)."""
    if not WIN:
        r = subprocess.run(["du", "-sk", p], capture_output=True, text=True).stdout.split()
        return round(int(r[0]) / 1048576, 2) if r else 0
    tong = 0
    for goc, _, tep in os.walk(p):
        for t in tep:
            try:
                tong += os.path.getsize(os.path.join(goc, t))
            except OSError:
                pass
    return round(tong / 1073741824, 2)


def lo_dang_chay():
    """Các thư mục lô (đường dẫn thật) đang có tiến trình của bộ công cụ chạy — đọc file <lô>/kiemtra/dc/pid_*.txt do
    day_chuyen.py / dieu_phoi.py ghi (Windows không đọc được biến môi trường của tiến trình khác như `ps eww`)."""
    kq = set()
    try:
        ds = os.listdir(LO)
    except OSError:
        return kq
    for ten in ds:
        W = "%s/%s/%s" % (LO, ten, TRONG)
        if any(tien_trinh_song(pid_that("%s/kiemtra/dc/pid_%s.txt" % (W, k))) for k in ("day_chuyen", "dieu_phoi")):
            kq.add(os.path.realpath(W))
    return kq


def doc_pid(p):
    try:
        return int(open(p).read().split()[0])
    except (OSError, ValueError, IndexError):
        return 0


def pid_that(p):
    """pid trong file `p` NẾU tiến trình đó đúng là kẻ đã ghi file (sinh ra trước lúc file được ghi); không thì 0.
    Windows cấp lại số pid cũ cho chương trình khác: 3/12/2026 MVI_3957 đã dừng từ lâu vẫn bị coi là "đang chạy" vì pid cũ của nó
    trùng một chương trình lạ — và lệnh Dừng có thể tắt nhầm chương trình đó."""
    pid = doc_pid(p)
    if not pid:
        return 0
    if not WIN:                                              # Mac cũng cấp lại số pid (sau 99.999 hoặc khởi động lại máy)
        if not tien_trinh_song(pid):
            return 0
        r = subprocess.run(["ps", "-o", "etime=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()   # đã chạy [[ngày-]giờ:]phút:giây
        try:
            ngay, gio = r.split("-") if "-" in r else (0, r)
            giay = int(ngay) * 86400 + sum(int(x) * 60 ** i for i, x in enumerate(reversed(gio.split(":"))))
            return pid if time.time() - giay <= os.path.getmtime(p) + 3 else 0
        except (OSError, ValueError):
            return 0
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return 0
    t = [wintypes.FILETIME() for _ in range(4)]
    ok = k.GetProcessTimes(wintypes.HANDLE(h), *[ctypes.byref(x) for x in t]); k.CloseHandle(wintypes.HANDLE(h))
    if not ok:
        return pid
    tao = ((t[0].dwHighDateTime << 32) + t[0].dwLowDateTime) / 1e7 - 11644473600
    try:
        return pid if tao <= os.path.getmtime(p) + 3 else 0
    except OSError:
        return 0


def tien_trinh_song(pid):
    if not pid:
        return False
    if WIN:
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        ma = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(ma)); ctypes.windll.kernel32.CloseHandle(h)
        return ma.value == 259                                # STILL_ACTIVE
    # macOS (5/12/2026, MVI_4044): bấm Dừng xong tiến trình con của ứng dụng thành "xác" (zombie) chưa được dọn — os.kill vẫn
    # thấy nó nên bảng báo mãi "đang làm". Là con của mình mà đã thoát thì dọn luôn và coi như đã tắt.
    try:
        if os.waitpid(pid, os.WNOHANG)[0] == pid:
            return False
    except OSError:                                          # không phải con của tiến trình này: hỏi kiểu thường bên dưới
        pass
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _bao_cay(pid, *tin):
    """Mac: gửi tín hiệu cho `pid` cùng mọi tiến trình con cháu, cha trước con sau. KHÔNG gửi cho cả nhóm khi `pid` chỉ là một thành viên:
    nhóm đó có cả tiến trình đang ra lệnh (31/12/2026: AI quá giờ → bộ điều phối tự tắt chính nó, huỷ đăng nhập AI → tắt cả ứng dụng)."""
    con = {}
    for l in subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True, errors="replace").stdout.splitlines():
        c, cha, lenh = (l.split(None, 2) + [""])[:3]
        if "/dieu_phoi.py" not in lenh and "/chuan_bi_lo.py" not in lenh:   # video KHÁC do video này gọi khi nhường lượt: không đụng tới
            con.setdefault(int(cha), []).append(int(c))
    cay = [pid]
    for p in cay:
        cay += con.get(p, [])
    truong_nhom = os.getpgid(pid) == pid != os.getpgrp()     # đứng đầu nhóm riêng: gửi cả nhóm để không sót con đã mất cha
    for t in tin:
        for p in cay:
            try:
                os.kill(p, t)
            except OSError:
                pass
        if truong_nhom:
            try:
                os.killpg(pid, t)
            except OSError:
                pass
    return len(cay)


def dung_cay(pid):
    """Dừng một tiến trình cùng mọi tiến trình con của nó."""
    if not tien_trinh_song(pid):
        return
    if WIN:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=KHONG_CUA_SO)
    else:
        import signal
        _bao_cay(pid, signal.SIGTERM, signal.SIGCONT)        # SIGCONT: đang tạm dừng thì phải đánh thức nó mới nhận lệnh tắt


def ngung_cay(pid, tiep=False):
    """TẠM NGƯNG (tiep=True: cho chạy tiếp) một tiến trình cùng mọi tiến trình con — không chiếm CPU, việc đang dở giữ nguyên trong bộ nhớ.
    Trả số tiến trình đã đổi. Ngưng cha trước rồi mới dò con (cha không kịp đẻ thêm); chạy tiếp thì con trước, cha sau."""
    if not tien_trinh_song(pid):
        return 0
    if not WIN:
        import signal
        return _bao_cay(pid, signal.SIGCONT if tiep else signal.SIGSTOP)
    import ctypes
    from ctypes import wintypes
    k, nt = ctypes.windll.kernel32, ctypes.windll.ntdll
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.OpenProcess.restype = wintypes.HANDLE
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    nt.NtSuspendProcess.argtypes = nt.NtResumeProcess.argtypes = [wintypes.HANDLE]

    class PE(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_char * 260)]
    k.Process32First.argtypes = k.Process32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(PE)]

    def luc_tao(p):
        h = k.OpenProcess(0x1000, False, p)                  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        t = [wintypes.FILETIME() for _ in range(4)]
        ok = k.GetProcessTimes(wintypes.HANDLE(h), *[ctypes.byref(x) for x in t]); k.CloseHandle(h)
        return (t[0].dwHighDateTime << 32) + t[0].dwLowDateTime if ok else None

    def con_cua(cha):
        """Con THẬT của `cha`: sinh sau cha (pid của cha có thể là pid dùng lại của một tiến trình đã chết — "con" cũ của nó không phải
        con mình). Lúc ngưng thì bỏ qua conhost.exe: đóng băng tiến trình console của Windows làm treo cả ứng dụng (3/12/2026)."""
        snap, kq = k.CreateToolhelp32Snapshot(2, 0), []      # TH32CS_SNAPPROCESS
        e = PE(); e.dwSize = ctypes.sizeof(PE)
        co = k.Process32First(snap, ctypes.byref(e))
        while co:
            if e.th32ParentProcessID == cha and e.th32ProcessID != cha and (tiep or e.szExeFile.lower() != b"conhost.exe"):
                kq.append(e.th32ProcessID)
            co = k.Process32Next(snap, ctypes.byref(e))
        k.CloseHandle(snap)
        t0 = luc_tao(cha)
        return [c for c in kq if t0 is None or (luc_tao(c) or t0) >= t0]

    def doi(p, ham):
        h = k.OpenProcess(0x0800, False, p)                  # PROCESS_SUSPEND_RESUME
        if not h:
            return 0
        ham(h); k.CloseHandle(h)
        return 1

    n, hang, da = 0, [pid], set()
    if tiep:                                                 # gom cả cây (đang ngưng nên đứng yên), rồi mở từ lá lên gốc
        cay = []
        while hang:
            p = hang.pop()
            if p not in da:
                da.add(p); cay.append(p); hang += con_cua(p)
        for p in reversed(cay):
            n += doi(p, nt.NtResumeProcess)
        return n
    while hang:
        p = hang.pop()
        if p in da:
            continue
        da.add(p); n += doi(p, nt.NtSuspendProcess); hang += con_cua(p)
    return n


def _phieu_cho(W):
    os.makedirs(HOME + "/.luot/o_dia", exist_ok=True)
    return "%s/.luot/o_dia/%s.json" % (HOME, os.path.basename(os.path.dirname(os.path.normpath(W))))


def _da_xin_cho(W):
    """Tổng chỗ các video KHÁC đang dựng đã xin (dây chuyền của nó còn sống)."""
    tong, minh = 0, os.path.basename(_phieu_cho(W))
    for f in os.listdir(HOME + "/.luot/o_dia"):
        if f == minh:
            continue
        try:
            x = json.load(open("%s/.luot/o_dia/%s" % (HOME, f), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if tien_trinh_song(x.get("pid")):
            tong += int(x.get("can", 0))
    return tong


def xin_cho_dung(W):
    """Xin chỗ trên ổ cho bước dựng: xét và giữ chỗ trong một khoá, hai video không cùng tính một chỗ trống. → "" = được, hoặc câu báo."""
    _phieu_cho(W)
    with open(HOME + "/.luot/o_dia.lock", "a") as f:
        khoa(f)
        return o_dia_thieu(W, "dung", giu_cho=True)


def tra_cho_dung(W):
    try:
        os.remove(_phieu_cho(W))
    except OSError:
        pass


def o_dia_thieu(W, buoc="dau", giu_cho=False):
    """Ổ đĩa còn đủ chỗ cho bước sắp làm của lô W không? → "" nếu đủ, không thì câu báo cho người dùng.
    30/12/2026: ổ E đầy, MVI_4131 / 4130 hỏng lúc dựng, 4133 / 4134 vừa mở đã chết, file biên tập 4130 bị ghi cụt → thà chờ còn hơn chạy.
    buoc: "dau" = cả video (đo thật: file làm việc ≈ 3,5 lần video gốc) | "dung" = riêng bước dựng | "it" = việc nhỏ (AI, ghi file chữ)."""
    import shutil
    def nang(d):
        try:
            return sum(e.stat().st_size for e in os.scandir(d) if e.is_file())
        except OSError:
            return 0
    G = 1024 ** 3
    can = {"dau": 4 * nang(os.path.dirname(W) + "/goc") + G // 2, "dung": int(1.8 * nang(W + "/prep_dep")) + G // 3}.get(buoc, 0)
    trong = shutil.disk_usage(W).free
    if buoc != "it":
        trong -= _da_xin_cho(W)                             # phần các video khác đang dựng sẽ còn ghi thêm
    if trong >= max(can, G // 2):
        if buoc == "dung" and giu_cho:
            json.dump({"pid": os.getpid(), "can": can, "luc": time.time()}, open(_phieu_cho(W), "w", encoding="utf-8"))
        return ""
    trong = max(0, trong)
    return "Ổ %s gần đầy: còn %.1f GB, cần %.1f GB. Dọn bớt là máy tự chạy tiếp." % (os.path.splitdrive(os.path.abspath(W))[0].rstrip(":") or "đĩa", trong / G, max(can, G // 2) / G)


def noi(src, dst):
    """dst trỏ tới src mà không chép dữ liệu: symlink (macOS) / hardlink (Windows, cùng ổ) / chép (khác ổ)."""
    if os.path.islink(dst) or os.path.exists(dst):
        os.unlink(dst)
    src = os.path.realpath(src)
    try:
        if WIN:
            os.link(src, dst)
        else:
            os.symlink(src, dst)
    except OSError:
        import shutil
        shutil.copy(src, dst)


# ------------------------------------------------------------------ phông chữ
_PHONG = {"montserrat black": "Montserrat-Black.ttf", "montserrat extrabold": "Montserrat-ExtraBold.ttf"}


def phong(ten):
    """Tên phông ("Montserrat Black") → đường dẫn file .ttf: thư mục fonts/ của kho mã, rồi phông đã cài trong máy."""
    f = _PHONG.get((ten or "").strip().lower())
    ung = [FONTS + "/" + f] if f else []
    if f:
        ung += [os.path.expanduser("~/Library/Fonts/" + f), "C:/Windows/Fonts/" + f,
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft/Windows/Fonts", f)]
    ung += ["C:/Windows/Fonts/seguibl.ttf", os.path.expanduser("~/Library/Fonts/BeVietnamPro-Black.ttf"), "C:/Windows/Fonts/arialbd.ttf"]
    for p in ung:
        if os.path.exists(p):
            return p
    if not WIN:
        r = subprocess.run(["fc-match", "-f", "%{file}", ten], capture_output=True, text=True).stdout.strip()
        if r:
            return r
    raise RuntimeError("Không tìm thấy phông %s — đặt file .ttf vào %s" % (ten, FONTS))


def phong_cho_lo(W):
    """libass (phụ đề) tìm phông theo TÊN. Phông kiểu Anh Đức không cài trong Windows → chép vào <lô>/fonts và trả lại
    đuôi ":fontsdir=fonts" để nối vào bộ lọc ass= (ffmpeg chạy với cwd = lô). Không có phông riêng thì trả ""."""
    try:
        ds = [f for f in os.listdir(FONTS) if f.lower().endswith((".ttf", ".otf"))]
    except OSError:
        return ""
    if not ds:
        return ""
    import shutil
    os.makedirs(W + "/fonts", exist_ok=True)
    for f in ds:
        if not os.path.exists("%s/fonts/%s" % (W, f)):
            shutil.copy("%s/%s" % (FONTS, f), "%s/fonts/%s" % (W, f))
    return ":fontsdir=fonts"


# ------------------------------------------------------------------ video
def thong_tin_video(p):
    """(rộng, cao SAU khi xoay theo thẻ rotate, dài giây) của một video; lỗi → (0, 0, 0)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_tags=rotate:stream_side_data=rotation:format=duration", "-of", "json", p],
                       capture_output=True, text=True, creationflags=KHONG_CUA_SO)
    try:
        d = json.loads(r.stdout); s = d["streams"][0]
        xoay = int(float((s.get("tags") or {}).get("rotate") or next((x.get("rotation") for x in s.get("side_data_list", []) if "rotation" in x), 0)))
        w, h = int(s["width"]), int(s["height"])
        if abs(xoay) % 180 == 90:
            w, h = h, w
        return w, h, round(float(d["format"]["duration"]), 1)
    except (ValueError, KeyError, IndexError, TypeError):
        return 0, 0, 0


def nhac_mac_dinh():
    """Bài nhạc nền mặc định của lô mới: bài đầu trong catalog (dong_bo_nhac.py lập từ tab "Nhạc Nền TSAnhDuc"), hoặc bản cũ
    trên máy Mac. Chưa có bài nào → "" (video không nhạc, vẫn dựng được)."""
    cu = NHAC + "/San Nha Chieu Me (cat 2s dau).mp3"
    if os.path.exists(cu):
        return cu
    try:
        cat = json.load(open(NHAC_CAT, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    for ten in ("Sân Nhà Chiều Mẹ",) + tuple(cat):
        if ten in cat and os.path.exists(cat[ten]["file"]):
            return cat[ten]["file"]
    return ""
