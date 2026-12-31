# -*- coding: utf-8 -*-
"""Day chuyen tu dong cho ca lo (kieu Anh Duc, quy trinh 30/10/2026): chay nen, tu lam cac buoc MAY theo file danh dau,
agent chi lam bien tap (bt/clipN.json) va xem lai (kiemtra/xemlai_cN.done). Moi buoc ghi kiemtra/dc/<buoc>_N.done.

  lamdep   : chinh_mau.py (chinh mau ca khung, bang mau 3D + nen card do hoa) -> prep_dep/clipN.mp4      (toi da LAMDEP song song, CPU)
  soan     : soan_san.py N  -> kiemtra/soan_cN.txt                          (GPU, tuan tu qua khoa)
  tudong   : khi co bt/clipN.json: ap_kiemchung.py N + kiem_tu_dong.py N    (GPU qua khoa)
  dung     : khi co kiemtra/xemlai_cN.done va lamdep xong: ap_kiemchung.py N + dung.py N   (toi da DUNG song song)
config "cho_canh": true (kieu anhduc, nguoi dung 20/11/2026): CA LO chi dung khi co kiemtra/canh_du.done — canh con thieu
  da ghi vao Kho Than Kinh (gom_canh_thieu.py), nguoi dung tao canh xong moi mo khoa (dong_bo_kho.py --mo-khoa).
config "mot_viec_nang": true (nguoi dung 18/11/2026, may 100% CPU): lamdep va dung khong chay cung luc — co clip san sang dung
  thi khong bat them lamdep, lamdep dang chay xong moi dung; moi loai toi da 1. (soan va tudong la viec nhe/GPU ngan, van chay xen.)
chay x1 (cai-dat.json "so_video_cung_luc" = 1; nguoi dung 5/12/2026: "1 buoc 1 tap 1 luc"): moi luc chi MOT buoc — buoc dang chay
  xong moi bat buoc khac; moi buoc giu khoa chung "buoc" (dieu_phoi.py giu cung khoa nay khi goi AI) nen may va AI khong chay chong nhau.
dung loi "tu ngoai keep+drop" (chu lan vao khoang lang vua cat): tu chay sua_tu_mep.py roi dung lai, toi da 2 lan moi video.
Log: kiemtra/dc/day_chuyen.log (dong "XONG clipN: {...}" cua dung.py). Dung: python day_chuyen.py N1-N2 [--lamdep 3 --dung 2]
"""
import glob, json, os, subprocess, sys, time
import cfg, may

HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; W = cfg.W
MAU = may.MAU_MAU
a, b = sys.argv[1].split("-") if "-" in sys.argv[1] else (sys.argv[1], sys.argv[1])
CLIPS = list(range(int(a), int(b) + 1))
opt = lambda k, d: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
LAMDEP, DUNG = opt("--lamdep", 3), opt("--dung", 2)
DC = W + "/kiemtra/dc"; os.makedirs(DC, exist_ok=True)
open(DC + "/pid_day_chuyen.txt", "w").write(str(os.getpid()))   # app đọc file này để biết dây chuyền của lô đang chạy
env = dict(os.environ, DSV_BATCH=W)
log = open(DC + "/day_chuyen.log", "a", buffering=1, encoding="utf-8")
say = lambda m: log.write(time.strftime("%H:%M:%S ") + m + "\n")
done = lambda k, n: os.path.exists("%s/%s_%d.done" % (DC, k, n))
mark = lambda k, n: open("%s/%s_%d.done" % (DC, k, n), "w").close()
chay = {}   # (buoc, n) -> Popen
sua_mep = {}   # n -> so lan da tu sua loi "tu ngoai keep+drop"
CHO_CANH, MOT_VIEC = cfg.C.get("cho_canh", False), cfg.C.get("mot_viec_nang", False)
MOT_BUOC = may.so_cung_luc() == 1   # chạy x1: mỗi lúc một bước, máy và AI không chạy chồng nhau; x2–x4 thì không khoá "buoc" (khoá chung sẽ làm mất chạy song song)
ranh = lambda: not (MOT_BUOC and chay)               # được bật bước mới không (đang có bước chạy thì chờ)
da_bao_cho = False

def bat(buoc, n, cmd, out):
    if MOT_BUOC:                                     # giữ khoá "buoc" suốt bước này; AI của dieu_phoi.py chờ cùng khoá
        cmd = [PY, HERE + "/khoa_chay.py", "buoc", "--"] + cmd
    chay[(buoc, n)] = subprocess.Popen(cmd, cwd=W, env=env, stdout=open(out, "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    say("%s clip%d bat dau" % (buoc, n))

def so(buoc): return sum(1 for (k, _) in chay if k == buoc)

say("=== bat dau, clip %s ===" % sys.argv[1])
day_cu = None
GH = DC + "/gioi_han.json"   # {"lamdep": x, "dung": y} — doi so luong song song khi dang chay, khong phai khoi dong lai
while True:
    if os.path.exists(GH):
        try:
            g = json.load(open(GH))
            if (g.get("lamdep", LAMDEP), g.get("dung", DUNG)) != (LAMDEP, DUNG):
                LAMDEP, DUNG = g.get("lamdep", LAMDEP), g.get("dung", DUNG); say("gioi han moi: lamdep %d, dung %d" % (LAMDEP, DUNG))
        except ValueError:
            pass
    for (buoc, n), p in list(chay.items()):
        if p.poll() is None:
            continue
        del chay[(buoc, n)]
        if buoc == "dung":
            may.tra_cho_dung(W)
        out = open("%s/%s_%d.out" % (DC, buoc, n), encoding="utf-8", errors="replace").read()
        if p.returncode == 0:
            mark(buoc, n); say("%s clip%d xong" % (buoc, n))
            for l in out.split("\n"):
                if l.startswith(("XONG", "clip%d: ban dung" % n, "clip%d: doi moc" % n)): say("  " + l[:600])
        else:
            say("%s clip%d LOI (ma %d): %s" % (buoc, n, p.returncode, out.strip().split("\n")[-1][:300]))
            if buoc == "dung" and "tu ngoai keep+drop: [" in out and sua_mep.get(n, 0) < 2:
                # 12/12/2026: chu phu de lan vao khoang lang vua cat -> may tu doi moc roi dung lai (toi da 2 lan), khong bat nguoi dung sua tay
                sua_mep[n] = sua_mep.get(n, 0) + 1
                r = subprocess.run([PY, HERE + "/sua_tu_mep.py", str(n)], cwd=W, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                say("  tu sua moc chu lan %d: %s" % (sua_mep[n], ((r.stdout + r.stderr).strip().split("\n") or [""])[-1][:300]))
                if r.returncode == 0 and "dựng lại" in r.stdout:
                    continue
            mark(buoc + "_loi", n)
    if not os.path.exists(DC + "/luot.ok") and os.path.exists(DC + "/pid_dieu_phoi.txt"):
        time.sleep(5); continue                            # chưa tới lượt của video này (luot.py): không bắt đầu việc mới
    mo = not CHO_CANH or os.path.exists(W + "/kiemtra/canh_du.done")
    san = [n for n in CLIPS if os.path.exists("%s/kiemtra/xemlai_c%d.done" % (W, n)) and done("tudong", n) and done("lamdep", n)
           and not done("dung", n) and not done("dung_loi", n)]
    if san and not mo and not da_bao_cho:
        say("CHO TAO CANH: %d clip san sang dung, doi kiemtra/canh_du.done (dong_bo_kho.py --mo-khoa)" % len(san)); da_bao_cho = True
    lamdep_max = (0 if so("dung") or (mo and san) else min(LAMDEP, 1)) if MOT_VIEC else LAMDEP
    dung_max = (1 if not so("lamdep") else 0) if MOT_VIEC else DUNG
    for n in CLIPS:
        if (ranh() and not done("lamdep", n) and not done("lamdep_loi", n) and ("lamdep", n) not in chay and so("lamdep") < lamdep_max
                and os.path.exists("%s/prep_mau/clip%d.mp4" % (W, n))):   # lo moi: prep_mau (LUT) lam dan, chay song song
            dst = "%s/prep_dep/clip%d.mp4" % (W, n)
            os.makedirs(W + "/prep_dep", exist_ok=True)   # lo tao tu hang doi (chuan_bi_lo.py) chua co thu muc nay -> beauty.py loi "No such file"
            if os.path.exists(dst):
                os.makedirs(W + "/prep_dep_cu", exist_ok=True); os.replace(dst, "%s/prep_dep_cu/clip%d.mp4" % (W, n))
            for f in glob.glob("%s/prep_dn/clip%d.mp4" % (W, n)):
                os.remove(f)   # locon phai ghep lai tu prep_dep moi
            bat("lamdep", n, [PY, HERE + "/khoa_chay.py", "nang", "--", PY, HERE + "/chinh_mau.py", "prep_mau/clip%d.mp4" % n, "prep_dep/clip%d.mp4" % n],   # chỉnh màu TỔNG THỂ (29/11/2026, bỏ dò khuôn mặt) — thông số: tab Chỉnh màu
                "%s/lamdep_%d.out" % (DC, n))
        if (ranh() and not done("soan", n) and not done("soan_loi", n) and ("soan", n) not in chay and so("soan") < 1
                and os.path.exists("%s/v%d.json" % (W, n))):   # cho nhan giong (transcribe_mlx) xong clip nay
            bat("soan", n, [PY, HERE + "/soan_san.py", str(n)], "%s/soan_%d.out" % (DC, n))
        if ranh() and os.path.exists("%s/bt/clip%d.json" % (W, n)) and not done("tudong", n) and not done("tudong_loi", n) and ("tudong", n) not in chay:
            bat("tudong", n, [PY, HERE + "/chuoi.py", "ap_kiemchung.py", str(n), "--", "kiem_tu_dong.py", str(n)],
                "%s/tudong_%d.out" % (DC, n))
        if ranh() and mo and n in san and ("dung", n) not in chay and so("dung") < dung_max:
            day = may.xin_cho_dung(W)                       # ổ gần đầy: chưa dựng, 10 giây sau xét lại
            if day:
                if day_cu != n:
                    say("CHO O DIA: " + day); day_cu = n
                continue
            day_cu = None
            bat("dung", n, [PY, HERE + "/khoa_chay.py", "nang", "--", PY, HERE + "/chuoi.py", "ap_kiemchung.py", str(n), "--", "dung.py", str(n)],
                "%s/dung_%d.out" % (DC, n))
    if all(done("dung", n) or done("dung_loi", n) for n in CLIPS) and not chay:
        say("=== HET ==="); break
    time.sleep(10)
