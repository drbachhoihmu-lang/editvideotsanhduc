# -*- coding: utf-8 -*-
"""ĐIỀU PHỐI một lô từ lúc đã có chữ tới lúc dựng xong — phần việc trước đây người dùng nhắn "làm hàng đợi" để Claude làm
trong chat. Chạy nền, làm theo file đánh dấu nên dừng giữa chừng rồi chạy lại vẫn tiếp tục đúng chỗ.

  1. đồng bộ bảng chữ kho cảnh + kho nhạc (đọc Sheet công khai), cân màu (prep_mau.py), sinh hướng dẫn (tao_huongdan.py)
  2. bật dây chuyền máy (day_chuyen.py: làm đẹp, soạn sẵn, máy kiểm, dựng)
  3. mỗi video: máy soạn xong → gọi AI BIÊN TẬP (nao.py, theo bt/huongdan_clipN.md) → ghi cảnh thiếu (gom_canh_thieu.py)
     → máy kiểm xong → gọi AI XEM LẠI (kiemtra/huongdan_xemlai_cN.md) → đánh dấu kiemtra/xemlai_cN.done
  4. lô "chờ cảnh": không thiếu cảnh nào (hoặc mọi cảnh chờ đã có link) → tự mở khoá dựng; còn thiếu → chờ người dùng
     (nút "Đã tạo xong cảnh" / "Dựng bằng cảnh tạm" trong ứng dụng)
  5. dây chuyền dựng xong → cập nhật báo cáo. GIAO lên Drive là việc người dùng bấm trong ứng dụng (cần đăng nhập Google).

Ghi: kiemtra/dp/dieu_phoi.log (nhật ký), kiemtra/dp/trang_thai.json (ứng dụng đọc), kiemtra/dp/ai_*.log (AI in ra),
     kiemtra/dc/pid_dieu_phoi.txt. Một video AI làm hỏng 2 lần → kiemtra/dp/bt_hong_N.txt / xl_hong_N.txt (bỏ qua video đó).
Dùng: python dieu_phoi.py <thư mục lô (…/lo)>
"""
import contextlib, json, os, re, subprocess, sys, time

W = os.path.abspath(sys.argv[1]).replace("\\", "/") if len(sys.argv) > 1 else ""
if not os.path.exists(W + "/config.json"):
    sys.exit(__doc__)
os.environ["DSV_BATCH"] = W
import cfg, may, nao, gf  # noqa: E402

HERE = may.HERE
DP, DC, KT = W + "/kiemtra/dp", W + "/kiemtra/dc", W + "/kiemtra"
for d in (DP, DC, W + "/bt"):
    os.makedirs(d, exist_ok=True)
CD = may.cai_dat()
TU_MO_KHOA = CD.get("tu_mo_khoa_canh", True)
MOT_BUOC = may.so_cung_luc() == 1   # ô "Chạy từng video một" (người dùng 5/12/2026: "1 bước 1 tập 1 lúc"): máy và AI không chạy chồng nhau
buoc = lambda: may.giu("buoc") if MOT_BUOC else contextlib.nullcontext()   # cùng khoá "buoc" mà day_chuyen.py giữ cho mỗi bước máy
co = lambda p: os.path.exists(W + "/" + p)
doc = lambda p, md=None: json.load(open(W + "/" + p, encoding="utf-8")) if co(p) else md
clips = sorted(int(k) for k in doc("clips.json", {}))
_log = open(DP + "/dieu_phoi.log", "a", buffering=1, encoding="utf-8")
TT = {"viec": "", "ai": "", "cho_ban": "", "loi": [], "xong": False, "dung_cho_canh": False}


def ghi(m):
    _log.write(time.strftime("%H:%M:%S ") + m + "\n")
    try:
        print(m, flush=True)
    except OSError:
        pass


def tt(**kw):
    TT.update(kw, cap_nhat=time.time(), pid=os.getpid())
    json.dump(TT, open(DP + "/trang_thai.json.tam", "w", encoding="utf-8"), ensure_ascii=False)
    for lan in range(20):                                   # Windows: ứng dụng đang đọc file đúng lúc → Access denied; chờ chút rồi thử lại
        try:                                                # (1/12/2026: MVI_3942 dừng hẳn vì lỗi này)
            os.replace(DP + "/trang_thai.json.tam", DP + "/trang_thai.json")
            return
        except PermissionError:
            time.sleep(0.25)


def chay(script, *a, bat_loi=True):
    """Chạy một script của bộ công cụ cho lô này. → (mã thoát, chữ in ra)."""
    r = subprocess.run([may.PY, HERE + "/" + script] + [str(x) for x in a], cwd=W, env=dict(os.environ, DSV_BATCH=W),
                       capture_output=True, text=True, creationflags=may.KHONG_CUA_SO)
    ra = (r.stdout + r.stderr).strip()
    if r.returncode and bat_loi:
        ghi("LỖI %s %s: %s" % (script, " ".join(map(str, a)), ra[-400:]))
    return r.returncode, ra


def dem_hong(ten, n, them=False):
    p = "%s/%s_dem_%d.txt" % (DP, ten, n)
    k = int(open(p).read() or 0) if os.path.exists(p) else 0
    if them:
        k += 1; open(p, "w").write(str(k))
    return k


# ------------------------------------------------------------------ 1. chuẩn bị
def chuan_bi():
    tt(viec="Đồng bộ kho cảnh và kho nhạc từ Google Sheet")
    ma, ra = chay("dong_bo_kho.py", bat_loi=False)
    ghi("kho cảnh: " + (ra.split("\n")[-1] if not ma else "CHƯA đồng bộ được (%s) — dùng bảng chữ đang có trên máy" % ra[-200:]))
    chay("khop_canh.py", "--nap", bat_loi=False)          # bản chép kho cho bước máy khớp cảnh chạy trong hộp cát (không mạng) của AI
    if not os.path.exists(may.NHAC_CAT):
        ma, ra = chay("dong_bo_nhac.py", bat_loi=False)
        ghi("kho nhạc: " + ra.split("\n")[-1][:200])
    if not cfg.C.get("music_bed") and may.nhac_mac_dinh():   # lô tạo trước khi có kho nhạc
        cfg.save(music_bed=may.nhac_mac_dinh())
    thieu = [n for n in clips if not co("prep_mau/clip%d.mp4" % n)]
    if thieu:
        tt(viec="Cân màu %d video (bước đầu, mỗi video vài phút)" % len(thieu))
        for n in thieu:
            with buoc(), may.giu("nang"):                   # nhiều video chạy cùng lúc: mỗi lúc một việc nặng
                ma, ra = chay("prep_mau.py", n)
                if ma:                                      # thử thêm một lần (prep_mau.py tự tạo lại bảng màu nếu bị cụt)
                    ma, ra = chay("prep_mau.py", n)
            ghi(ra.split("\n")[-1][:300] if not ma else "cân màu video %d lỗi" % n)
            if ma:
                # 5/12/2026 (MVI_3994): cân màu lỗi mà không ai biết → video đi tiếp không có bước Chỉnh màu rồi kẹt mãi trước bước dựng.
                # Đánh dấu lỗi ở cột Chỉnh màu để bảng hiện đỏ; bấm “Thử lại video lỗi” / ▶ Chạy là cân màu lại.
                open("%s/lamdep_%d.out" % (DC, n), "w", encoding="utf-8").write("can mau loi: " + ra[-600:])
                open("%s/lamdep_loi_%d.done" % (DC, n), "w").close()
    can = [n for n in clips if not co("bt/huongdan_clip%d.md" % n) and co("audio/v%d.wav" % n)]
    if can:
        chay("tao_huongdan.py", *can)


# ------------------------------------------------------------------ 2. dây chuyền máy
def bat_day_chuyen():
    if may.tien_trinh_song(may.pid_that(DC + "/pid_day_chuyen.txt")):
        return None
    ghi("bật dây chuyền máy cho video %d–%d" % (clips[0], clips[-1]))
    return subprocess.Popen([may.PY, HERE + "/day_chuyen.py", "%d-%d" % (clips[0], clips[-1])], cwd=W, env=dict(os.environ, DSV_BATCH=W),
                            stdout=open(DC + "/day_chuyen.out", "a", encoding="utf-8"), stderr=subprocess.STDOUT, creationflags=may.KHONG_CUA_SO)


# ------------------------------------------------------------------ 3. AI
def _ai(*a, **kw):
    """Gọi AI trong khoá chung: nhiều video chạy song song nhưng mỗi lúc chỉ một phiên AI (đỡ hết lượt, đỡ nghẽn máy)."""
    with buoc(), may.giu("ai"):                            # bật "Chạy từng video một": chờ bước máy đang chạy xong mới gọi AI
        return nao.chay_vai(*a, **kw)


def nop_ho(n):
    """AI đã ghi xong bt/tmpN/clipN.json nhưng không tự nộp được (hộp cát của Antigravity lúc được lúc không cho lệnh Python ghi vào
    bt/ — 30/11/2026: MVI_3947, MVI_3950 hỏng 2 lần vì vậy) → bộ điều phối chạy nop_bt.py ngoài hộp cát. → True nếu đã nộp."""
    bt, tam = W + "/bt/clip%d.json" % n, W + "/bt/tmp%d/clip%d.json" % (n, n)
    if os.path.exists(bt):
        return True
    if not os.path.exists(tam):
        return False
    ma, ra = chay("nop_bt.py", n, bat_loi=False)
    if os.path.exists(bt):
        ghi("video %d: AI không tự nộp được (hộp cát chặn ghi) — máy đã nộp hộ: %s" % (n, ra.strip().split("\n")[-1][:200]))
        return True
    ghi("video %d: máy thử nộp hộ bài AI để lại nhưng chưa đạt: %s" % (n, ra[-300:]))
    return False


def ai_bien_tap(n):
    bt, hd = W + "/bt/clip%d.json" % n, W + "/bt/huongdan_clip%d.md" % n
    os.makedirs(W + "/bt/tmp%d" % n, exist_ok=True)
    open(KT + "/da_giao_bientap.txt", "a").write("%d\n" % n)
    tt(viec="AI đang biên tập video %d" % n, ai="biên tập video %d" % n)
    ten = _ai("bien_tap", hd, W, "%s/ai_bientap_%d.log" % (DP, n), lambda ma, ra: nop_ho(n), ghi=lambda m: ghi("video %d: %s" % (n, m)))
    tt(ai="")
    if not ten:
        if dem_hong("bt", n, them=True) >= 2:
            open("%s/bt_hong_%d.txt" % (DP, n), "w", encoding="utf-8").write("AI biên tập không ra kết quả sau 2 lần — xem ai_bientap_%d.log" % n)
            ghi("video %d: BỎ QUA — AI biên tập không ra kết quả sau 2 lần" % n)
        return
    json.dump(dict(doc("kiemtra/dp/ai_da_lam.json", {}), **{"bt%d" % n: ten}), open(DP + "/ai_da_lam.json", "w"))
    chon_canh(n)
    gom_canh(n)


def chon_canh(n):
    """15/12/2026: máy lọc 3 cảnh gần nhất trong kho cho mỗi khe, hỏi AI chọn 1 trong 3 hoặc "không cảnh nào hợp" (chon_canh_ai.py)."""
    tt(viec="AI đang chọn cảnh minh hoạ video %d" % n, ai="chọn cảnh video %d" % n)
    ma, ra = chay("chon_canh_ai.py", n, bat_loi=False)
    tt(ai="")
    dong = [l for l in ra.splitlines() if l.startswith("clip%d:" % n)]
    ghi("video %d: chọn cảnh: %s" % (n, (dong[-1] if dong else ra[-300:]).replace("\n", " | ")))


def gom_canh(n=None):
    """Ghi cảnh thiếu lên tab Kho Thần Kinh (cần đăng nhập Google); chưa đăng nhập thì script tự nhớ lại trong máy."""
    ma, ra = chay("gom_canh_thieu.py", *([n] if n else []), bat_loi=False)
    if ma == 3:
        ghi("cảnh thiếu%s: %s" % (" video %d" % n if n else "", (ra.strip().splitlines() or ["CHƯA ghi được lên Sheet (đã nhớ trong máy)"])[-1][:300]))
    elif ma:
        ghi("gom cảnh thiếu lỗi: " + ra[-300:])
        open(W + "/kiemtra/gom_canh_loi.txt", "w", encoding="utf-8").write(ra[-600:])   # chưa biết video có thiếu cảnh không -> KHÔNG tự mở khoá dựng
    if not ma and os.path.exists(W + "/kiemtra/gom_canh_loi.txt"):
        os.remove(W + "/kiemtra/gom_canh_loi.txt")
    elif "Không có cảnh thiếu mới" not in ra:
        ghi("cảnh thiếu: " + ra.replace("\n", " | ")[-400:])


def sua_loi_may(n):
    """Bước máy kiểm báo lỗi trên bản biên tập (vd chữ vắt qua mép cắt): trả bản về cho AI sửa MỘT lần rồi kiểm lại."""
    if dem_hong("sua", n) >= 1:
        return False
    dem_hong("sua", n, them=True)
    out = open("%s/tudong_%d.out" % (DC, n), encoding="utf-8", errors="replace").read()[-2500:] if os.path.exists("%s/tudong_%d.out" % (DC, n)) else ""
    tmp = W + "/bt/tmp%d" % n; os.makedirs(tmp, exist_ok=True)
    os.replace(W + "/bt/clip%d.json" % n, tmp + "/clip%d.json" % n)
    hd = tmp + "/sua_loi.md"
    open(hd, "w", encoding="utf-8").write(
        "SỬA BẢN BIÊN TẬP clip %d — bản bạn nộp làm bước máy kiểm (ap_kiemchung.py / kiem_tu_dong.py) dừng với lỗi sau:\n\n%s\n\n"
        "Việc cần làm: đọc lại hướng dẫn gốc %s/bt/huongdan_clip%d.md (cách chạy công cụ, dạng file), sửa bt/tmp%d/clip%d.json cho hết lỗi trên "
        "(thường là chữ nằm vắt qua mép drop, nhóm va_tu sai mốc, hoặc JSON sai dạng) — KHÔNG làm lại từ đầu, chỉ sửa chỗ lỗi — rồi nộp lại "
        "bằng lệnh nop_bt.py như hướng dẫn gốc.\nTrả lời cuối: đã sửa gì.\n" % (n, out, W, n, n, n), )
    for f in ("tudong_loi_%d.done" % n, "tudong_%d.out" % n):
        if os.path.exists(DC + "/" + f):
            os.remove(DC + "/" + f)
    tt(viec="AI đang sửa bản biên tập video %d theo lỗi máy báo" % n, ai="sửa bản biên tập video %d" % n)
    bt = W + "/bt/clip%d.json" % n
    ten = _ai("bien_tap", hd, W, "%s/ai_bientap_%d.log" % (DP, n), lambda ma, ra: nop_ho(n), ghi=lambda m: ghi("video %d (sửa lỗi): %s" % (n, m)))
    tt(ai="")
    if not ten:                                             # không sửa được: trả bản cũ về để người dùng xem, đánh dấu hỏng
        if os.path.exists(tmp + "/clip%d.json" % n) and not os.path.exists(bt):
            os.replace(tmp + "/clip%d.json" % n, bt)
        open("%s/tudong_loi_%d.done" % (DC, n), "w").close()
        return False
    gom_canh(n)
    return True


def xem_lai_xong(n, ma, ra):
    """AI xem lại coi là XONG khi thoát êm và: có chữ OK / CẦN SỬA trong câu trả lời cuối, HOẶC đã ghi file đề xuất / file nghe kiểm
    chứng của bước này, HOẶC có báo cáo dài. (29/11/2026: Gemini làm đủ việc nhưng trả lời bằng bản tóm tắt không có chữ "OK" →
    bị tính là hỏng, máy gọi tiếp Claude rồi GPT làm lại việc đã xong.)"""
    if ma != 0:
        return False
    cuoi = ra[-6000:]
    if "OK" in cuoi or "CẦN SỬA" in cuoi.upper():
        return True
    da_ghi = any(os.path.exists("%s/%s" % (KT, f)) for f in ("mep_c%d_dexuat.json" % n, "phude_c%d_dexuat_khe.json" % n,
                                                              "phude_c%d_dexuat_va_tu.json" % n, "xl_c%d_kq.jsonl" % n))
    return da_ghi or len(ra.strip()) > 400


def ai_xem_lai(n):
    hd = "%s/huongdan_xemlai_c%d.md" % (KT, n)
    tt(viec="AI đang xem lại video %d" % n, ai="xem lại video %d" % n)
    ten = _ai("xem_lai", hd, W, "%s/ai_xemlai_%d.log" % (DP, n),
                       lambda ma, ra: xem_lai_xong(n, ma, ra), ghi=lambda m: ghi("video %d: %s" % (n, m)))
    tt(ai="")
    for f in ("mep_c%d_dexuat.json" % n, "phude_c%d_dexuat_khe.json" % n, "phude_c%d_dexuat_va_tu.json" % n):   # đề xuất hỏng dạng thì bỏ, đừng để kẹt bước dựng
        p = KT + "/" + f
        if os.path.exists(p):
            try:
                json.load(open(p, encoding="utf-8"))
            except ValueError:
                os.replace(p, p + ".hong"); ghi("video %d: bỏ file đề xuất hỏng dạng %s" % (n, f))
    if not ten and dem_hong("xl", n, them=True) < 2:
        return
    if not ten:
        ghi("video %d: AI xem lại không ra kết quả sau 2 lần — dựng theo bản biên tập + kết quả máy kiểm" % n)
        open("%s/xl_hong_%d.txt" % (DP, n), "w", encoding="utf-8").write("AI xem lại không ra kết quả; đã dựng không qua xem lại.")
    soat_phu_de(n)
    open("%s/xemlai_c%d.done" % (KT, n), "w").close()


def soat_phu_de(n):
    """Trước khi chữ được gắn vào video: Gemini soát chính tả phụ đề + áp bảng từ mặc định (soat_phu_de.py). Lỗi thì bỏ qua, không chặn dựng."""
    tt(viec="Gemini đang soát chính tả phụ đề video %d" % n, ai="soát chính tả phụ đề video %d" % n)
    try:
        with buoc(), may.giu("ai"):
            ma, ra = chay("soat_phu_de.py", n, bat_loi=False)
        ghi("video %d: %s" % (n, re.sub(r"^clip\d+: ", "", ra.strip().split("\n")[-1])[:300] if not ma else "soát phụ đề lỗi (bỏ qua): " + ra[-200:]))
    except Exception as e:                                   # noqa: BLE001
        ghi("video %d: soát phụ đề lỗi (bỏ qua): %s" % (n, str(e)[:200]))
    tt(ai="")


# ------------------------------------------------------------------ 4. cảnh thiếu
def canh_thieu():
    """(số cảnh chờ chưa có trên kho, số cảnh thiếu chưa ghi được lên Sheet)."""
    import kho_tk
    try:
        ma = kho_tk.theo_ma()
    except RuntimeError:
        ma = {}
    cho = doc("kiemtra/canh_cho.json", {})
    return sum(1 for c in cho.values() if c["tk"] not in ma), len(doc("kiemtra/canh_thieu_chua_ghi.json", []))


def co_san():
    """Chế độ “Chỉ dùng cảnh có sẵn” (Cài đặt, 15/12/2026): không chờ tạo cảnh mới — khe thiếu cảnh thì bỏ, cảnh thiếu vẫn ghi lên kho."""
    return bool(may.cai_dat().get("dung_canh_co_san"))


def mo_khoa(tam=False):
    ma, ra = chay("dong_bo_kho.py", "--mo-khoa", *(["--thieu-van-dung"] if tam else []), bat_loi=False)
    dong = ra.split("\n")[-1][:300]
    if dong != mo_khoa.cu:                                 # 9/12/2026: lỗi kho lặp 10 giây một lần suốt 47 phút, ghi 298 dòng giống nhau mà ngoài bảng không thấy gì
        ghi("mở khoá dựng: " + dong); mo_khoa.cu = dong
    KHO_LOI = "kho cảnh lỗi, chưa dựng tiếp được — "
    loi = [x for x in TT.get("loi", []) if not x.startswith(KHO_LOI)]
    if ma:
        tt(viec="Kho cảnh lỗi — chưa dựng tiếp được", loi=loi + [KHO_LOI + dong[:160]])   # hiện ô LỖI đỏ ở thanh trên
    elif loi != TT.get("loi", []):
        tt(loi=loi)
    return ma == 0


mo_khoa.cu = ""


def cho_o_dia(buoc):
    """Ổ gần đầy: đứng chờ (báo ở thanh trên), có chỗ là tự làm tiếp — không để video lỗi hàng loạt."""
    da_bao = False
    while True:
        m = may.o_dia_thieu(W, buoc)
        if not m:
            if da_bao:
                ghi("ổ đĩa đã có chỗ — làm tiếp"); tt(cho_ban="")
            return
        try:
            if not da_bao:
                ghi(m); da_bao = True
            tt(viec="Chờ chỗ trống trên ổ đĩa", cho_ban=m)
        except OSError:                                    # đầy tới mức không ghi nổi cả dòng báo
            pass
        time.sleep(20)


def dang_dung(n):
    """Bước dựng của video n đang chạy? (dòng cuối của day_chuyen.log về bước dựng là "bat dau")"""
    try:
        d = [l for l in open(DC + "/day_chuyen.log", encoding="utf-8", errors="replace") if "dung clip%d " % n in l]
    except OSError:
        return False
    return bool(d) and "bat dau" in d[-1]


# ------------------------------------------------------------------ vòng chính
def main():
    open(DC + "/pid_dieu_phoi.txt", "w").write(str(os.getpid()))
    import luot
    L = luot.Luot(W, os.path.basename(os.path.dirname(W)))   # MỖI LÚC MỘT VIDEO (người dùng 1/12/2026): xin lượt trước khi làm
    if os.path.exists(L.ok):
        os.remove(L.ok)
    L.lay(lambda m: tt(viec=m, cho_ban=""))
    ghi("=== điều phối bắt đầu: %d video, AI theo thứ tự %s ===" % (len(clips), " → ".join(nao.TEN[t] for t in nao.thu_tu("bien_tap")) or "(chưa có AI nào dùng được)"))
    if not any(co("prep_dep/clip%d.mp4" % n) for n in clips):
        cho_o_dia("dau")
    chuan_bi()
    dc = bat_day_chuyen()
    done = lambda k, n: os.path.exists("%s/%s_%d.done" % (DC, k, n))
    lan_kho, da_bao_cho = 0, False
    while True:
        cho_o_dia("it")
        viec_ai = False
        for n in clips:
            if os.path.exists("%s/bt_hong_%d.txt" % (DP, n)):
                continue
            if done("soan", n) and not co("bt/clip%d.json" % n) and nao.thu_tu("bien_tap"):
                ai_bien_tap(n); viec_ai = True; break
            if done("tudong_loi", n) and co("bt/clip%d.json" % n) and dem_hong("sua", n) < 1:
                sua_loi_may(n); viec_ai = True; break
            if done("tudong", n) and not co("kiemtra/xemlai_c%d.done" % n):
                ai_xem_lai(n); viec_ai = True; break
        if viec_ai:
            continue                                       # xong một việc AI: xét lại ngay từ đầu
        hong = lambda n: (os.path.exists("%s/bt_hong_%d.txt" % (DP, n)) or any(done(k + "_loi", n) for k in ("soan", "lamdep", "dung"))
                          or (done("tudong_loi", n) and dem_hong("sua", n) >= 1))
        xong = [n for n in clips if done("dung", n)]
        loi = [n for n in clips if hong(n)]
        san = [n for n in clips if co("kiemtra/xemlai_c%d.done" % n) and done("tudong", n)]
        con = [n for n in clips if n not in xong and n not in loi]
        cho_nguoi = cfg.C.get("cho_canh") and not co("kiemtra/canh_du.done") and san and all(n in san or n in loi for n in clips)
        if cho_nguoi and all(done("lamdep", n) or done("lamdep_loi", n) for n in clips):
            if L.f:                                        # dừng chờ người dùng tạo cảnh: nhường lượt cho video kế tiếp
                L.tha(); ghi("nhường lượt cho video kế tiếp trong lúc chờ bạn tạo cảnh")
        elif not L.giu():                                      # đã mở khoá cảnh (hoặc còn việc): xin lại lượt để làm tiếp
            L.lay(lambda m: tt(viec=m, cho_ban="")); ghi("tới lượt — làm tiếp")
        if cho_nguoi:
            if co("kiemtra/canh_thieu_chua_ghi.json") and gf.trang_thai()["ok"]:
                gom_canh()                                 # vừa đăng nhập Google xong: ghi nốt cảnh thiếu lên Sheet
            if time.time() - lan_kho > 180:                # 3 phút xem lại Sheet một lần: người dùng có thể vừa dán link cảnh mới
                chay("dong_bo_kho.py", bat_loi=False); lan_kho = time.time()
            thieu, chua_ghi = canh_thieu()
            can_tao = bool(doc("kiemtra/canh_cho.json", {})) or bool(chua_ghi)   # video này có nhờ người dùng tạo cảnh mới
            if co("kiemtra/gom_canh_loi.txt"):              # lần gom cảnh thiếu trước bị lỗi: thử lại, vẫn lỗi thì coi như còn cảnh phải tạo
                gom_canh(); thieu, chua_ghi = canh_thieu()
                can_tao = bool(doc("kiemtra/canh_cho.json", {})) or bool(chua_ghi) or co("kiemtra/gom_canh_loi.txt")
            if co_san():                                   # chế độ dùng cảnh có sẵn: không chờ — khe thiếu cảnh bỏ trống, dựng luôn
                if not da_bao_cho:
                    ghi("chế độ dùng cảnh có sẵn: còn %d cảnh thiếu đã ghi vào kho — dựng luôn, đoạn không có cảnh hợp thì bỏ" % (thieu + chua_ghi))
                    da_bao_cho = True
                mo_khoa(tam=True)
            elif not can_tao and TU_MO_KHOA:
                mo_khoa()                                  # không cần cảnh mới nào: tự dựng tiếp
            else:                                          # có cảnh phải tạo: LUÔN chờ người dùng bấm "Đã tạo xong cảnh" (29/11/2026),
                if not da_bao_cho:                         # kể cả khi link đã xuất hiện trên Sheet — không tự dựng lúc người dùng còn đang làm cảnh
                    ghi(("CHỜ BẠN: còn %d cảnh chưa có trên kho%s — tạo cảnh rồi bấm “Đã tạo xong cảnh — chạy tiếp”, hoặc bấm “Dựng bằng cảnh tạm”"
                         % (thieu + chua_ghi, " (%d cảnh chưa ghi được lên Sheet vì chưa đăng nhập Google)" % chua_ghi if chua_ghi else ""))
                        if thieu or chua_ghi or can_tao else "CHỜ BẠN: đã chọn cảnh xong — bấm “Đã tạo xong cảnh — chạy tiếp” để dựng")
                    da_bao_cho = True
                tt(viec="Chờ bạn tạo cảnh", cho_ban="Còn %d cảnh minh hoạ chưa có — xem mục “Cảnh cần tạo”" % (thieu + chua_ghi))
                if all(done("lamdep", n) or done("lamdep_loi", n) for n in clips):
                    # DỪNG HẲN ở bước tạo cảnh (người dùng 1/12/2026): không để tiến trình nào sống chờ. Bấm "Đã tạo xong cảnh — chạy tiếp"
                    # thì ứng dụng mở khoá rồi bật lại bộ điều phối để dựng.
                    L.tha()
                    may.dung_cay(may.pid_that(DC + "/pid_day_chuyen.txt"))
                    ghi("=== ĐÃ DỪNG ở bước tạo cảnh — không còn tiến trình nào chạy cho video này; bấm “Đã tạo xong cảnh — chạy tiếp” để dựng ===")
                    tt(viec="Đã dừng — chờ bạn tạo cảnh", ai="", dung_cho_canh=True)
                    return
        elif con:
            day = may.o_dia_thieu(W, "dung") if san and co("kiemtra/canh_du.done") and not any(os.path.exists("%s/dung_%d.out" % (DC, n)) and dang_dung(n) for n in san) else ""
            tt(viec="Chờ chỗ trống trên ổ đĩa" if day else "Máy đang chạy dây chuyền (%d/%d video dựng xong)" % (len(xong), len(clips)), cho_ban=day)
        tt(loi=["video %d" % n for n in loi])
        if not con:
            break
        if dc is not None and dc.poll() is not None and not may.tien_trinh_song(may.pid_that(DC + "/pid_day_chuyen.txt")):
            dc = bat_day_chuyen()                          # dây chuyền tự thoát giữa chừng (lỗi lạ) mà còn việc → bật lại
            if dc is None:
                time.sleep(30)
        if not nao.thu_tu("bien_tap") and any(done("soan", n) and not co("bt/clip%d.json" % n) for n in con):
            tt(viec="Dừng chờ AI", cho_ban="Chưa có AI nào dùng được để biên tập — mở mục Kết nối AI")
        time.sleep(8)
    L.tha()                                                 # xong / lỗi: trả lượt cho video kế tiếp
    pid = may.pid_that(DC + "/pid_day_chuyen.txt")
    if may.tien_trinh_song(pid):                            # hết việc (xong / hỏng): dây chuyền không được sống tiếp
        may.dung_cay(pid)
    if os.path.exists(os.path.dirname(os.path.normpath(cfg.OUT_FINAL)) + "/BAO-CAO.md"):
        chay("bao_cao_lo.py", bat_loi=False)
    ghi("=== điều phối xong: %d video dựng xong%s ===" % (len(xong), ", %d video lỗi (%s)" % (len(loi), ", ".join(map(str, loi))) if loi else ""))
    tt(viec="Xong: %d/%d video đã dựng%s" % (len(xong), len(clips), " — %d video lỗi" % len(loi) if loi else ""), xong=True, ai="", cho_ban="")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                                   # noqa: BLE001 — ghi lại lý do rồi mới thoát, ứng dụng hiện lên cho người dùng
        import traceback
        ghi("ĐIỀU PHỐI DỪNG VÌ LỖI: %s" % traceback.format_exc()[-1500:])
        tt(viec="Điều phối dừng vì lỗi: %s" % str(e)[:200], xong=True)
        sys.exit(1)
    finally:                                                 # video này thôi làm → bật video đang xếp hàng (mỗi lúc chỉ một video có tiến trình)
        try:
            import luot
            ke = luot.goi_ke_tiep(tru=os.path.basename(os.path.dirname(W)))
            if ke:
                ghi("đã gọi video kế tiếp trong hàng: %s" % ke)
        except Exception as e:                               # noqa: BLE001
            ghi("không gọi được video kế tiếp: %s" % str(e)[:200])
