# -*- coding: utf-8 -*-
"""Hàng đợi (ứng dụng → "Thêm vào hàng đợi") → lô mới: lấy video gốc (tải từ Drive hoặc chép file trên máy), tạo lô kiểu
anhduc, tách tiếng, chuyển giọng nói thành chữ rồi DỪNG. Phần còn lại (cân màu, dây chuyền, AI biên tập, xem lại, chờ cảnh,
dựng) do dieu_phoi.py làm — ứng dụng tự gọi, hoặc người dùng bấm "Chạy" ở lô đó.
Mỗi lần chạy gom các mục "cho" cùng chiều quay (ngang / dọc) thành một lô lo-<ngày><tháng>[-2,-3…]; ghi <lô>/nguon.json
(id Drive / đường dẫn từng video) và cập nhật trạng thái từng mục trong hang_doi.json:
cho → dang_tai → da_tai → dang_chu → san_sang (hoặc loi).
Bật "tự chạy": mỗi lần chạy chỉ lấy MỘT video, xếp nó vào hàng biên tập rồi thoát; luot.goi_ke_tiep() gọi lấy video kế khi còn chỗ (31/12/2026).
Mục trong hàng đợi: {"id", "ten", "ngang" (None = chưa biết, xem sau khi tải), "nguon", "duong_dan" (file trên máy, nếu có)}.
Dùng: python chuan_bi_lo.py    (ứng dụng tự gọi; BTD_LO = thư mục lô khác khi kiểm thử)
"""
import builtins, json, os, re, shutil, subprocess, sys, time, unicodedata
import may, gf, hang_doi, luot

LO = may.LO
HANG_DOI = os.path.join(LO, "hang_doi.json")
HERE = may.HERE
TAM = os.path.join(LO, "_tai")                              # video tải về trước khi biết chiều quay


def print(*a, **kw):
    """Ứng dụng đọc dòng in ra qua ống; người dùng đóng app giữa chừng thì ống gãy — vẫn phải làm nốt việc."""
    try:
        builtins.print(*a, **kw)
    except OSError:
        pass


def dat(ids, **kw):
    """Đổi trạng thái các mục (hang_doi.sua giữ khoá, đọc lại bản mới nhất vì ứng dụng có thể vừa thêm mục)."""
    hang_doi.sua(HANG_DOI, lambda muc: [m.update(kw) for m in muc if m["id"] in ids])


def chay(lenh, cwd):
    r = subprocess.run(lenh, cwd=cwd, capture_output=True, text=True, creationflags=may.KHONG_CUA_SO)
    if r.returncode:
        raise RuntimeError("%s lỗi: %s" % (os.path.basename(lenh[1]), (r.stdout + r.stderr).strip()[-300:]))
    return r.stdout


def lay_ve(m, dich):
    """Đưa video gốc của một mục về `dich`: chép file trên máy, hoặc tải từ Drive."""
    if m.get("duong_dan"):
        if not os.path.isfile(m["duong_dan"]):
            raise RuntimeError("không còn thấy file %s" % m["duong_dan"])
        shutil.copy2(m["duong_dan"], dich + ".part"); os.replace(dich + ".part", dich)
    else:
        gf.tai_ve(m["id"], dich)


def tai_truoc(muc):
    """Mục chưa biết chiều quay (thư mục Drive công khai đọc khi chưa đăng nhập: không có số đo): tải về chỗ tạm rồi xem
    bằng ffprobe. Mục đã biết thì để mot_lo tải."""
    for m in muc:
        if m.get("ngang") is not None:
            continue
        dat({m["id"]}, trang_thai="dang_tai")
        p = os.path.join(TAM, m["id"][:40]); os.makedirs(p, exist_ok=True)
        tep = os.path.join(p, os.path.basename(m["ten"]) or "video.mp4")
        try:
            if not os.path.exists(tep):
                lay_ve(m, tep)
            w, h, dai = may.thong_tin_video(tep)
            if not w:
                raise RuntimeError("không đọc được video")
        except Exception as e:                            # noqa: BLE001
            dat({m["id"]}, trang_thai="loi", loi="tải lỗi: %s" % str(e)[:200]); m["trang_thai"] = "loi"
            print("  LỖI tải %s: %s" % (m["ten"], e), flush=True); continue
        m.update(ngang=w > h, dai=dai, da_tai=tep)
        dat({m["id"]}, ngang=w > h, dai=dai, da_tai=tep, trang_thai="cho")


def ten_thu_muc(m):
    """Tên thư mục của một video = tên file gốc, bỏ dấu và ký tự lạ (đường dẫn sạch cho ffmpeg): "MVI_3931", "Video-hat-chia"…
    Trùng với video đang làm / đã giao thì thêm -2, -3."""
    goc = os.path.splitext(os.path.basename(m["ten"].replace("\\", "/")))[0].replace("đ", "d").replace("Đ", "D")
    goc = unicodedata.normalize("NFD", goc).encode("ascii", "ignore").decode()
    goc = re.sub(r"[^A-Za-z0-9_]+", "-", goc).strip("-")[:60] or "video-" + re.sub(r"\W", "", m["id"])[:8]
    ten, i = goc, 1
    while os.path.exists(os.path.join(LO, ten)) or os.path.exists(os.path.join(may.DA_GIAO, ten)):
        i += 1; ten = "%s-%d" % (goc, i)
    return ten


def mot_lo(muc):
    """Một video → một thư mục riêng mang tên video: <video>/{goc, lam-viec, giao}. Mọi file sinh ra khi làm video nằm trong đó."""
    ngang = muc[0]["ngang"]; muc = [m for m in muc if m["ngang"] == ngang]
    ten = ten_thu_muc(muc[0])
    goc, W = os.path.join(LO, ten, "goc"), os.path.join(LO, ten, may.TRONG)
    os.makedirs(goc)
    may.cap_quyen(os.path.join(LO, ten))                  # để lúc dọn xoá được cả file do AI (hộp cát) tạo
    print("Video %s: quay %s" % (ten, "ngang" if ngang else "dọc"), flush=True)
    dat({m["id"] for m in muc}, lo=ten)
    tot = []
    for m in sorted(muc, key=lambda m: m["ten"]):
        dat({m["id"]}, trang_thai="dang_tai")
        m["ten"] = os.path.basename(m["ten"].replace("\\", "/")).strip() or m["id"][:12] + ".mp4"   # không để tên file dẫn ra ngoài thư mục lô
        if m["ten"].startswith(".") or os.path.exists(os.path.join(goc, m["ten"])):                # trùng tên ở hai thư mục con -> thêm mã
            m["ten"] = m["id"][-6:] + "_" + m["ten"].lstrip(".")
        try:
            if m.get("da_tai") and os.path.exists(m["da_tai"]):
                shutil.move(m["da_tai"], os.path.join(goc, m["ten"])); shutil.rmtree(os.path.dirname(m["da_tai"]), ignore_errors=True)
            else:
                lay_ve(m, os.path.join(goc, m["ten"]))
        except Exception as e:                            # noqa: BLE001 — một video lỗi không chặn cả lô
            dat({m["id"]}, trang_thai="loi", loi="tải lỗi: %s" % str(e)[:200]); print("  LỖI tải %s: %s" % (m["ten"], e), flush=True); continue
        dat({m["id"]}, trang_thai="da_tai"); tot.append(m); print("  đã có %s" % m["ten"], flush=True)
    if not tot:                                           # không lấy được video nào: bỏ thư mục lô rỗng vừa tạo
        os.rmdir(goc); os.rmdir(os.path.dirname(goc))
        return
    giao = os.path.join(LO, ten, "giao")                  # video đã dựng cũng nằm trong thư mục của video
    ids = {m["id"] for m in tot}
    dat(ids, trang_thai="dang_chu")
    try:
        chay([may.PY, HERE + "/newbatch.py", W, "--src", goc, "--deliver", giao, "--clips", str(len(tot)), "--sfx", may.SFX,
              "--remotion", may.REMOTION, "--kieu", "anhduc"] + (["--khung", "ngang"] if ngang else []), HERE)
        json.dump({str(i): m["ten"] for i, m in enumerate(tot, 1)}, open(W + "/clips.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump([{"n": i, "id": "" if m.get("duong_dan") else m["id"], "ten": m["ten"], "nguon": m.get("nguon", ""), "duong_dan": m.get("duong_dan", "")}
                   for i, m in enumerate(tot, 1)], open(os.path.join(LO, ten, "nguon.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for i, m in enumerate(tot, 1):
            chay([may.PY, HERE + "/kenh_mic.py", os.path.join(goc, m["ten"]), "audio/v%d.wav" % i], W)
        print("  đang chuyển giọng nói thành chữ (%d video)…" % len(tot), flush=True)
        chay([may.PY_WHISPER, HERE + "/transcribe_mlx.py", W], W)
    except Exception as e:                                # noqa: BLE001
        dat(ids, trang_thai="loi", loi=str(e)[:300]); print("  LỖI: %s" % e, flush=True); return
    dat(ids, trang_thai="san_sang")
    print("Video %s sẵn sàng biên tập." % ten, flush=True)


if __name__ == "__main__":
    os.makedirs(LO, exist_ok=True)
    may.cap_quyen(LO)
    khoa = open(HANG_DOI + ".lock", "w")
    for lan in range(10):                                   # luot.dang_lay() thử khoá này trong chớp mắt: bị giữ thì thử lại vài lần
        try:
            may.khoa(khoa, cho=False); break
        except BlockingIOError:
            time.sleep(0.3)
    else:
        sys.exit("Hàng đợi đang được xử lý ở tiến trình khác.")
    tung_video = may.cai_dat().get("tu_chay", True)
    if tung_video and luot.het_cho():
        sys.exit(0)
    open(HANG_DOI + ".pid", "w").write(str(os.getpid()))    # ứng dụng đọc để Tạm dừng / Dừng khâu lấy video
    # lần chạy trước bị ngắt giữa chừng (tắt máy, lỗi): mục còn dở chuyển thành lỗi để người dùng bỏ rồi thêm lại
    hang_doi.sua(HANG_DOI, lambda muc: [m.update(trang_thai="loi", loi="lần trước bị ngắt giữa chừng — bấm bỏ rồi thêm lại")
                                        for m in muc if m["trang_thai"] in ("dang_tai", "da_tai", "dang_chu")])
    while True:
        cho = [m for m in hang_doi.doc(HANG_DOI) if m["trang_thai"] == "cho"]
        if not cho:
            break
        if tung_video:
            cho = [min(cho, key=lambda m: m["ten"])]
        tai_truoc(cho)
        cho = [m for m in cho if m.get("trang_thai") != "loi" and m.get("ngang") is not None]
        for m in sorted(cho, key=lambda m: m["ten"]):       # mỗi video một thư mục riêng
            mot_lo([m])
        if tung_video and cho:
            m = next((m for m in hang_doi.doc(HANG_DOI) if m["id"] == cho[0]["id"]), {})
            if m.get("trang_thai") == "san_sang":           # lấy được một video: xếp vào hàng biên tập rồi thoát (lỗi thì thử video kế)
                luot.xep(m["lo"]); break
    khoa.close()
    if tung_video:
        luot.goi_ke_tiep()
