# -*- coding: utf-8 -*-
"""Hàng đợi (bảng theo dõi → "Thêm vào hàng đợi") → lô mới: tải video gốc từ Drive, tạo lô kiểu anhduc, tách tiếng, chuyển
giọng nói thành chữ rồi DỪNG. Phần còn lại (cân màu LUT + prep_mau, day_chuyen.py, biên tập, xem lại, chờ cảnh, dựng, giao)
do Claude làm khi người dùng nhắn "làm hàng đợi". Mỗi lần chạy gom các mục "cho" cùng chiều quay (ngang / dọc) thành một lô
lo-<ngày><tháng>[b,c…]; ghi <lô>/nguon.json (id Drive từng video) và cập nhật trạng thái từng mục trong hang_doi.json:
cho → dang_tai → da_tai → dang_chu → san_sang (hoặc loi).
Dùng: PYGF chuan_bi_lo.py    (bảng theo dõi tự gọi; BTD_LO = thư mục lô khác khi kiểm thử)
"""
import builtins, fcntl, json, os, subprocess, sys, time
import gf, hang_doi

HOME = os.path.expanduser("~/AI/ds-video-vertical")
LO = os.environ.get("BTD_LO") or HOME + "/lo"
HANG_DOI = os.path.join(LO, "hang_doi.json")
HERE = os.path.dirname(os.path.abspath(__file__))
PY, PYMLX = HOME + "/.venv/bin/python", HOME + "/.venv-mlx/bin/python"


def print(*a, **kw):
    """Bảng theo dõi đọc dòng in ra qua ống; người dùng đóng app giữa chừng thì ống gãy — vẫn phải làm nốt việc."""
    try:
        builtins.print(*a, **kw)
    except OSError:
        pass


def dat(ids, **kw):
    """Đổi trạng thái các mục (hang_doi.sua giữ khoá, đọc lại bản mới nhất vì bảng theo dõi có thể vừa thêm mục)."""
    hang_doi.sua(HANG_DOI, lambda muc: [m.update(kw) for m in muc if m["id"] in ids])


def chay(lenh, cwd):
    r = subprocess.run(lenh, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("%s lỗi: %s" % (os.path.basename(lenh[1]), (r.stdout + r.stderr).strip()[-300:]))
    return r.stdout


def mot_lo(muc):
    ngang = muc[0]["ngang"]; muc = [m for m in muc if m["ngang"] == ngang]
    ten, i = "lo-" + time.strftime("%d%m"), 1
    while os.path.exists(os.path.join(LO, ten)):          # lô thứ hai trong ngày: lo-2011-2, lo-2011-3…
        i += 1; ten = "lo-%s-%d" % (time.strftime("%d%m"), i)
    goc, W = os.path.join(LO, ten, "goc"), os.path.join(LO, ten, "lo")
    os.makedirs(goc)
    print("Lô %s: %d video quay %s" % (ten, len(muc), "ngang" if ngang else "dọc"), flush=True)
    dat({m["id"] for m in muc}, lo=ten)
    tot = []
    for m in sorted(muc, key=lambda m: m["ten"]):
        dat({m["id"]}, trang_thai="dang_tai")
        m["ten"] = os.path.basename(m["ten"].replace("\\", "/")).strip() or m["id"] + ".mp4"   # không để tên file dẫn ra ngoài thư mục lô
        if m["ten"].startswith(".") or os.path.exists(os.path.join(goc, m["ten"])):                # trùng tên ở hai thư mục con -> thêm mã Drive
            m["ten"] = m["id"][:6] + "_" + m["ten"].lstrip(".")
        try:
            gf.tai_ve(m["id"], os.path.join(goc, m["ten"]))
        except Exception as e:                            # noqa: BLE001 — một video lỗi không chặn cả lô
            dat({m["id"]}, trang_thai="loi", loi="tải lỗi: %s" % str(e)[:200]); print("  LỖI tải %s: %s" % (m["ten"], e), flush=True); continue
        dat({m["id"]}, trang_thai="da_tai"); tot.append(m); print("  đã tải %s" % m["ten"], flush=True)
    if not tot:                                           # không tải được video nào: bỏ thư mục lô rỗng vừa tạo
        os.rmdir(goc); os.rmdir(os.path.dirname(goc))
        return
    giao = os.path.join(LO, ten, "giao") if os.environ.get("BTD_LO") else os.path.expanduser(
        "~/Desktop/Video Thac si Anh Duc - LO %s%s" % (time.strftime("%d-%m") + ten[7:], " NGANG" if ngang else ""))   # ten[7:] = "-2" nếu là lô thứ hai trong ngày
    ids = {m["id"] for m in tot}
    dat(ids, trang_thai="dang_chu")
    try:
        chay([PY, HERE + "/newbatch.py", W, "--src", goc, "--deliver", giao, "--clips", str(len(tot)), "--sfx", HOME + "/sfx-anhduc",
              "--remotion", HOME + "/the-chu-remotion", "--kieu", "anhduc"] + (["--khung", "ngang"] if ngang else []), HERE)
        json.dump({str(i): m["ten"] for i, m in enumerate(tot, 1)}, open(W + "/clips.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump([{"n": i, "id": m["id"], "ten": m["ten"], "nguon": m.get("nguon", "")} for i, m in enumerate(tot, 1)],
                  open(os.path.join(LO, ten, "nguon.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for i, m in enumerate(tot, 1):
            chay([PY, HERE + "/kenh_mic.py", os.path.join(goc, m["ten"]), "audio/v%d.wav" % i], W)
        print("  đang chuyển giọng nói thành chữ (%d video)…" % len(tot), flush=True)
        chay([PYMLX, HERE + "/transcribe_mlx.py", W], W)
    except Exception as e:                                # noqa: BLE001
        dat(ids, trang_thai="loi", loi=str(e)[:300]); print("  LỖI: %s" % e, flush=True); return
    dat(ids, trang_thai="san_sang")
    print("Lô %s sẵn sàng biên tập — nhắn Claude “làm hàng đợi”." % ten, flush=True)


if __name__ == "__main__":
    khoa = open(HANG_DOI + ".lock", "w")
    try:
        fcntl.flock(khoa, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Hàng đợi đang được xử lý ở tiến trình khác.")
    # lần chạy trước bị ngắt giữa chừng (tắt máy, lỗi): mục còn dở chuyển thành lỗi để người dùng bỏ rồi thêm lại
    hang_doi.sua(HANG_DOI, lambda muc: [m.update(trang_thai="loi", loi="lần trước bị ngắt giữa chừng — bấm bỏ rồi thêm lại")
                                        for m in muc if m["trang_thai"] in ("dang_tai", "da_tai", "dang_chu")])
    while True:
        cho = [m for m in hang_doi.doc(HANG_DOI) if m["trang_thai"] == "cho"]
        if not cho:
            break
        mot_lo(cho)
