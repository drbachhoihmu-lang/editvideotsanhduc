# -*- coding: utf-8 -*-
""""Bộ não" của ứng dụng: gọi AI qua các CLI đã cài trên máy — Claude (claude), GPT (codex), Gemini (gemini) — thay cho việc
người dùng chat với Claude desktop. Hai kiểu gọi:
  hoi(ten, cau)                      hỏi một câu, lấy chữ trả lời (kiểm tra kết nối, việc nhỏ)
  tac_tu(ten, de_bai, cwd, log)      chạy ở chế độ tự làm việc (đọc file, chạy lệnh, ghi file) trong thư mục lô — AI biên tập
                                     và AI xem lại dùng kiểu này, làm theo file hướng dẫn tao_huongdan.py sinh ra.
  chay_vai(vai, …)                   thử lần lượt các AI theo thứ tự cài đặt cho một vai tới khi có kết quả.

Cài đặt ở cai-dat.json → "ai": {"thu_tu": ["claude", "codex", "gemini"], "vai": {"bien_tap": [...], "xem_lai": [...]},
  "claude": {"bat": true, "lenh": "", "model": ""}, "codex": {"bat": true, "lenh": "", "model": "", "hop_cat": "workspace-write"},
  "gemini": {"bat": true, "lenh": "", "model": "", "api_key": "", "dong_co": "tu_dong"}, "phut_toi_da": 45}
"lenh" rỗng = tự tìm (PATH, rồi bản đi kèm tiện ích VS Code). Ứng dụng KHÔNG giữ mật khẩu: mỗi CLI tự đăng nhập bằng lệnh của
nó (claude auth login / codex login / agy).
GEMINI đi qua ANTIGRAVITY CLI (lệnh `agy`) khi máy có cài — đúng cách ứng dụng YouTube Comment Studio đang kết nối: Google không
còn cho lệnh `gemini` đăng nhập bằng tài khoản cá nhân, còn `agy` dùng chung đăng nhập Google với Antigravity. Không có agy thì
mới dùng lệnh `gemini` (cần khoá API ở "api_key"). "dong_co": "tu_dong" | "agy" | "gemini" để ép một trong hai.
Dùng thử: python nao.py kiem-tra [claude|codex|gemini]
"""
import base64, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time
import may

TEN = {"claude": "Claude", "codex": "GPT (Codex)", "gemini": "Gemini"}
MAC_DINH = {"thu_tu": ["claude", "codex", "gemini"], "vai": {"bien_tap": [], "xem_lai": []}, "phut_toi_da": 45,
            "claude": {"bat": True, "lenh": "", "model": "claude-opus-5-6", "effort": "medium"},   # 31/12/2026: người dùng chọn Opus 5.6, nỗ lực vừa
            "codex": {"bat": True, "lenh": "", "model": "", "effort": "high", "hop_cat": "workspace-write"},
            "gemini": {"bat": True, "lenh": "", "model": "", "effort": "high", "api_key": "", "dong_co": "tu_dong"}}
MODEL_AGY = "gemini-4-neon-high"                             # model ứng dụng chọn cho agy khi ô model để trống (agy không cho biết model mặc định của nó)
DE_BAI_O_DAY = "\x00DE_BAI"                                  # chỗ đặt đề bài trong dòng lệnh, với CLI nhận đề bài bằng tham số chứ không đọc stdin
MUC_NO_LUC = ("low", "medium", "high", "xhigh", "max")       # tham số --effort của Claude CLI
VAI = {"bien_tap": "Biên tập (quyết định cắt, sửa chữ, chọn cảnh, nhạc, tiêu đề)", "xem_lai": "Xem lại sau khi máy kiểm bản cắt"}


def cai_dat():
    cd = may.cai_dat().get("ai", {})
    kq = json.loads(json.dumps(MAC_DINH))
    for k, v in cd.items():
        if isinstance(v, dict) and isinstance(kq.get(k), dict):
            kq[k].update(v)
        else:
            kq[k] = v
    kq["thu_tu"] = [t for t in kq["thu_tu"] if t in TEN] + [t for t in TEN if t not in kq["thu_tu"]]
    return kq


def luu_cai_dat(ai):
    d = may.cai_dat(); d["ai"] = ai; may.luu_cai_dat(d)


def _moi_nhat(mau):
    ds = sorted(glob.glob(os.path.expanduser(mau)), key=os.path.getmtime)
    return ds[-1].replace("\\", "/") if ds else ""


def tim_agy():
    """Antigravity CLI (agy) — tìm ở PATH rồi các chỗ cài quen thuộc trên Windows (giống YouTube Comment Studio)."""
    p = shutil.which("agy")
    if p:
        return p.replace("\\", "/")
    local = os.environ.get("LOCALAPPDATA", "")
    for c in ((local + "/agy/bin/agy.exe", local + "/Microsoft/WinGet/Links/agy.exe",
               local + "/Microsoft/WinGet/Packages/Google.AntigravityCLI_Microsoft.Winget.Source_8wekyb3d8bbwe/agy.exe") if local else ()) + (
            os.path.expanduser("~/.gemini/bin/agy.exe"), os.path.expanduser("~/.gemini/bin/agy")):
        if os.path.isfile(c):
            return c.replace("\\", "/")
    return ""


def la_agy(p):
    return os.path.splitext(os.path.basename(p or ""))[0].lower() == "agy"


def tim_lenh(ten, cd=None):
    """Đường dẫn chương trình CLI của một AI ("" = chưa cài)."""
    cd = cd or cai_dat()
    if cd[ten].get("lenh") and os.path.exists(cd[ten]["lenh"]):
        return cd[ten]["lenh"]
    if ten == "gemini" and cd["gemini"].get("dong_co", "tu_dong") != "gemini":
        p = tim_agy()
        if p or cd["gemini"].get("dong_co") == "agy":
            return p
    vs = {"claude": "~/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude" + (".exe" if may.WIN else ""),
          "codex": "~/.vscode/extensions/openai.chatgpt-*/bin/*/codex" + (".exe" if may.WIN else "")}
    p = shutil.which(ten) or ""
    if (not p or p.lower().endswith((".cmd", ".bat", ".ps1"))) and ten in vs:   # bản .exe chạy thẳng, chắc hơn lối .cmd của npm
        p = _moi_nhat(vs[ten]) or p
    return p.replace("\\", "/")


def _goi(p):
    """Lệnh mở đầu để chạy chương trình p (file .cmd / .bat của npm phải qua cmd /c)."""
    return ["cmd", "/c", os.path.normpath(p)] if may.WIN and p.lower().endswith((".cmd", ".bat")) else [p]


def _model_codex(cd):
    """Model cho codex: cài đặt → không thì lấy trong danh sách tài khoản đang được dùng (~/.codex/models_cache.json), vì
    model mặc định trong config.toml có thể không dùng được với tài khoản ChatGPT."""
    if cd["codex"].get("model"):
        return cd["codex"]["model"]
    try:
        d = json.load(open(os.path.expanduser("~/.codex/models_cache.json"), encoding="utf-8"))
        ds = [m.get("slug", "") for m in (d.get("models", d) if isinstance(d, dict) else d) if isinstance(m, dict)]
        ds = [s for s in ds if s and "review" not in s and "reserve" not in s]
        return next((s for s in ds if s.endswith("-sol")), ds[0] if ds else "")
    except (OSError, ValueError, AttributeError):
        return ""


def _model_gemini(cd):
    """Model cho Gemini: ô model trong cài đặt; để trống thì agy dùng MODEL_AGY, lệnh gemini dùng mặc định của nó."""
    return cd["gemini"].get("model") or (MODEL_AGY if la_agy(tim_lenh("gemini", cd)) else "")


def ds_model_agy():
    """Danh sách model tài khoản đang dùng được qua agy: [(mã, tên hiển thị)] — để gợi ý ở ô model. Lỗi → []."""
    p = tim_agy()
    if not p:
        return []
    try:
        r = subprocess.run([p, "models"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                           stdin=subprocess.DEVNULL, creationflags=may.KHONG_CUA_SO)
    except (OSError, subprocess.SubprocessError):
        return []
    return [tuple(x.strip() for x in l.split("\t", 1)) for l in r.stdout.splitlines() if "\t" in l]


def tai_khoan(ten, cd=None):
    """Tài khoản đang đăng nhập của một CLI (email) để hiện ở mục Kết nối AI; không biết → "". Chỉ đọc trên máy, không gửi đi đâu."""
    cd = cd or cai_dat()
    try:
        if ten == "codex":
            tok = (json.load(open(os.path.expanduser("~/.codex/auth.json"), encoding="utf-8")).get("tokens") or {}).get("id_token", "")
            p = tok.split(".")[1]
            return json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))).get("email", "")
        if ten == "claude" and tim_lenh(ten, cd):
            r = subprocess.run(_goi(tim_lenh(ten, cd)) + ["auth", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=25, stdin=subprocess.DEVNULL, creationflags=may.KHONG_CUA_SO)
            m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", r.stdout + r.stderr)
            return m.group(0) if m else ""
    except Exception:                                        # noqa: BLE001 — chỉ là thông tin hiển thị
        pass
    return ""


AGY_KHOA = "gemini:antigravity"                              # tên mục đăng nhập của Antigravity CLI trong Windows Credential Manager


def lenh_dang_xuat(ten, cd=None):
    """Dòng lệnh đăng xuất tài khoản đang dùng của một CLI (để đổi tài khoản); không có → None."""
    cd = cd or cai_dat(); p = tim_lenh(ten, cd)
    if ten == "claude":
        return _goi(p) + ["auth", "logout"]
    if ten == "codex":
        return _goi(p) + ["logout"]
    if la_agy(p) and may.WIN:   # agy không có lệnh đăng xuất ngoài chế độ gõ tay: xoá mục đăng nhập của nó trong Windows
        return ["cmdkey", "/delete:" + AGY_KHOA]
    if la_agy(p) and sys.platform == "darwin":               # Mac: cùng mục đó nằm trong Chùm khoá (Keychain)
        return ["security", "delete-generic-password", "-s", AGY_KHOA.split(":")[0], "-a", AGY_KHOA.split(":")[1]]
    return None


def lenh_dang_nhap(ten, cd=None):
    """Dòng lệnh đăng nhập chạy ẨN (không cần gõ gì): CLI tự mở trình duyệt tới trang đăng nhập và tự nhận kết quả.
    agy: chạy một câu hỏi ở chế độ in — chưa đăng nhập thì nó mở trang đăng nhập Google rồi mới trả lời."""
    cd = cd or cai_dat(); p = tim_lenh(ten, cd)
    if not p:
        raise RuntimeError("Chưa cài %s trên máy này." % TEN[ten])
    if ten == "claude":
        return _goi(p) + ["auth", "login"]
    if ten == "codex":
        return _goi(p) + ["login"]
    if la_agy(p):
        return [p, "--output-format", "text", "--disable-slash-commands", "--print-timeout", "290s", "-p", "Chỉ trả lời đúng một từ: ok"]
    raise RuntimeError("Lệnh gemini không đăng nhập được bằng tài khoản Google cá nhân — cài Antigravity CLI (agy) hoặc dán khoá API.")


def _env(ten, cd):
    e = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT"):   # ứng dụng được mở từ trong một phiên Claude Code: không để CLI con tưởng mình là phiên đó
        e.pop(k, None)
    if ten == "gemini" and cd["gemini"].get("api_key"):
        e["GEMINI_API_KEY"] = cd["gemini"]["api_key"]
    return e


def _lenh(ten, cd, cwd, tac_tu_=True, tep_tra_loi=None, gio=180):
    """Dòng lệnh chạy không cần người trả lời; đề bài đưa qua stdin (khỏi lo dấu nháy, chữ có dấu), riêng agy nhận đề bài
    bằng tham số -p (chỗ DE_BAI_O_DAY, _chay thay vào)."""
    p = tim_lenh(ten, cd)
    if not p:
        raise RuntimeError("Chưa cài %s trên máy này." % TEN[ten])
    m = cd[ten].get("model", "")
    if ten == "claude":
        a = _goi(p) + ["-p", "--output-format", "text", "--strict-mcp-config"]
        if tac_tu_:   # được đọc / ghi file và chạy lệnh trong lô mà không hỏi lại (không có người ngồi bấm đồng ý)
            a += ["--permission-mode", "acceptEdits", "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep",
                  "--add-dir", may.HOME, may.GOC]
        else:
            a += ["--tools", ""]
        e = cd["claude"].get("effort", "")
        # model + mức nỗ lực chỉ truyền bằng tham số cho lần gọi này: không sửa cài đặt chung của Claude Code / Claude desktop
        return a + (["--model", m] if m else []) + (["--effort", e] if e in MUC_NO_LUC else [])
    if ten == "codex":
        m = _model_codex(cd)
        e = cd["codex"].get("effort", "")
        a = _goi(p) + ["exec", "--skip-git-repo-check", "-C", cwd] + (["-m", m] if m else []) +             (["-c", 'model_reasoning_effort="%s"' % e] if e in MUC_NO_LUC else [])   # chỉ cho lần gọi này, không sửa ~/.codex/config.toml
        if tac_tu_:   # ghi được trong thư mục dữ liệu (lô, bảng chữ kho cảnh, khoá GPU) + có mạng để tải cảnh từ Drive
            hc = cd["codex"].get("hop_cat") or "workspace-write"
            a += ["-s", hc]
            if hc == "workspace-write":
                a += ["-c", "sandbox_workspace_write.network_access=true",
                      "-c", "sandbox_workspace_write.writable_roots=%s" % json.dumps([may.HOME, tempfile.gettempdir().replace("\\", "/")])]
        else:
            a += ["-s", "read-only"]
        return a + (["-o", tep_tra_loi] if tep_tra_loi else []) + ["-"]
    if la_agy(p):                                           # Antigravity CLI — cùng kiểu gọi với YouTube Comment Studio
        m = _model_gemini(cd)
        e = cd["gemini"].get("effort", "")
        a = [p, "--output-format", "text", "--print-timeout", "%ds" % max(30, gio - 10)] + (["--model", m] if m else []) +             (["--effort", e] if e in MUC_NO_LUC else [])
        if tac_tu_:   # làm việc trong lô; được đọc thêm thư mục dữ liệu và thư mục bộ công cụ
            a += ["--add-dir", may.HOME, "--add-dir", may.GOC]
        else:
            a += ["--disable-slash-commands"]
        return a + ["-p", DE_BAI_O_DAY]
    a = _goi(p) + ["--skip-trust"] + (["-m", m] if m else [])
    if tac_tu_:
        a += ["--approval-mode", "yolo", "--include-directories", may.HOME, "--include-directories", may.GOC]
    return a + ["-p", "Lam dung va du theo yeu cau o tren."]


def _chay(lenh, de_bai, cwd, env, log=None, gio=600, dung=None):
    """Chạy, đưa đề bài vào stdin, ghi mọi thứ in ra vào file log (nếu có). → (mã thoát, chữ in ra). Quá giờ → dừng cả cây."""
    f = open(log, "a", encoding="utf-8", buffering=1) if log else None
    if DE_BAI_O_DAY in lenh:                                # CLI nhận đề bài bằng tham số (agy)
        lenh = [de_bai if x == DE_BAI_O_DAY else x for x in lenh]; de_bai = ""
    p = subprocess.Popen(lenh, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", creationflags=may.KHONG_CUA_SO)
    ra = []; chua_dn = []

    def doc():
        for l in p.stdout:
            if not l.startswith("[claude-code:"):           # dòng cảnh báo của CLI (vd model mới hơn CLI) không phải câu trả lời: lẫn vào là đọc JSON hỏng
                ra.append(l)
            if f:
                f.write(l)
            if "Authentication required" in l:               # agy chưa đăng nhập: nó sẽ ngồi chờ 60 giây — dừng luôn cho nhanh
                chua_dn.append(1)
    t = threading.Thread(target=doc, daemon=True); t.start()
    try:
        p.stdin.write(de_bai); p.stdin.close()
    except OSError:
        pass
    het = time.time() + gio
    while p.poll() is None:
        if chua_dn:
            may.dung_cay(p.pid); del ra[:]
            ra.append("Lỗi: chưa đăng nhập tài khoản Google cho Gemini (Antigravity) — vào mục Kết nối AI, bấm Đăng nhập lại.\n")
            break
        if time.time() > het or (dung and dung()):
            may.dung_cay(p.pid); ra.append("\n[DỪNG: %s]\n" % ("quá %d phút" % (gio // 60) if time.time() > het else "theo yêu cầu"))
            break
        time.sleep(1)
    t.join(10)
    if f:
        f.close()
    return (p.returncode if p.returncode is not None else -9), "".join(ra)


def hoi(ten, cau, gio=180, effort=None):
    """Hỏi một câu (không cho dùng công cụ). → chữ trả lời; lỗi → ném RuntimeError kèm lý do thật của CLI.
    effort: mức nỗ lực riêng cho lần hỏi này (vd "low" khi chọn cảnh — 15/12/2026), không đổi cài đặt."""
    cd = cai_dat()
    if effort in MUC_NO_LUC and not (ten == "gemini" and la_agy(tim_lenh(ten, cd))):   # agy: model đã kèm mức nỗ lực, truyền thêm thì lỗi
        cd[ten]["effort"] = effort
    tam = tempfile.mkdtemp(prefix="dsv_ai_")
    try:
        tl = os.path.join(tam, "tra_loi.txt") if ten == "codex" else None
        ma, ra = _chay(_lenh(ten, cd, tam, False, tl, gio=gio), cau, tam, _env(ten, cd), gio=gio)
        if tl and os.path.exists(tl):
            chu = open(tl, encoding="utf-8", errors="replace").read().strip()
            if chu:
                return chu
        if ma:
            raise RuntimeError(_ly_do(ra))
        return ra.strip()
    finally:
        shutil.rmtree(tam, ignore_errors=True)


def _ly_do(ra):
    """Rút câu báo lỗi đáng đọc từ đống chữ CLI in ra."""
    dong = [l.strip() for l in ra.split("\n") if l.strip()]
    khoa = ("authenticate", "auth login", "not supported", "no longer supported", "error", "lỗi", "denied", "quota", "limit", "expired", "api key")
    hay = [l for l in dong if any(k in l.lower() for k in khoa)]
    return " | ".join((hay or dong)[-3:])[:500] or "không rõ lý do"


def _hoi_kem_model(ten, cau, gio=180):
    """Hỏi một câu và cho biết MODEL thật đã trả lời (để mục Kết nối AI hiện đúng model đang dùng). → (chữ trả lời, tên model hoặc "").
    Codex: model chính là cái ứng dụng truyền vào. Claude / Gemini: xin CLI trả lời dạng JSON (có kèm tên model); CLI bản nào
    không trả JSON thì coi như chữ thường và không biết tên model."""
    cd = cai_dat()
    if ten == "codex":
        return hoi(ten, cau, gio), _model_codex(cd)
    if ten == "gemini" and la_agy(tim_lenh(ten, cd)):       # agy không báo tên model: model là cái ứng dụng truyền vào
        return hoi(ten, cau, gio), _model_gemini(cd)
    tam = tempfile.mkdtemp(prefix="dsv_ai_")
    try:
        lenh = _lenh(ten, cd, tam, False)
        if ten == "claude":
            lenh[lenh.index("text")] = "json"
        else:
            lenh[-2:-2] = ["-o", "json"]
        ma, ra = _chay(lenh, cau, tam, _env(ten, cd), gio=gio)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    d = None
    a, b = ra.find("{"), ra.rfind("}")
    if 0 <= a < b:
        try:
            d = json.loads(ra[a:b + 1])
        except ValueError:
            d = None
    if not isinstance(d, dict):
        if ma:
            raise RuntimeError(_ly_do(ra))
        return ra.strip(), cd[ten].get("model", "")
    if ten == "claude":
        if d.get("is_error"):
            raise RuntimeError(str(d.get("result") or _ly_do(ra))[:500])
        mu = d.get("modelUsage") or {}
        model = max(mu, key=lambda k: (mu[k] or {}).get("outputTokens", 0) if isinstance(mu[k], dict) else 0) if mu else ""
        return str(d.get("result", "")), model
    if d.get("error"):
        e = d["error"]
        raise RuntimeError(str(e.get("message") if isinstance(e, dict) else e)[:500])
    ms = (d.get("stats") or {}).get("models") or {}
    return str(d.get("response", "")), (next(iter(ms), "") if isinstance(ms, dict) else "")


def kiem_tra(ten):
    """{"ten", "co": đã cài, "lenh", "ok": trả lời được, "loi", "giay"} — bấm "Kiểm tra kết nối" ở mục Cài đặt."""
    cd = cai_dat(); p = tim_lenh(ten, cd)
    kq = {"ten": ten, "nhan": TEN[ten], "co": bool(p), "lenh": p, "ok": False, "loi": "", "giay": 0,
          "model": (_model_codex(cd) if ten == "codex" else _model_gemini(cd) if ten == "gemini" else cd[ten].get("model", "")) or "(mặc định của CLI)"}
    if not p:
        kq["loi"] = "chưa cài CLI này trên máy"
        return kq
    t0 = time.time()
    try:
        kq["tai_khoan"] = tai_khoan(ten, cd)
        tl, model = _hoi_kem_model(ten, "Chỉ trả lời đúng một từ: ok")
        if model:
            kq["model"] = model
        kq["ok"] = "ok" in tl.lower()[-200:]
        if not kq["ok"]:
            kq["loi"] = _ly_do(tl)
    except Exception as e:                                   # noqa: BLE001
        kq["loi"] = str(e)[:500]
    kq["giay"] = round(time.time() - t0)
    return kq


def thu_tu(vai, cd=None):
    """Các AI sẽ thử cho một vai, theo thứ tự: riêng của vai (nếu đặt) rồi thứ tự chung; bỏ AI đã tắt / chưa cài."""
    cd = cd or cai_dat()
    ds = [t for t in (cd["vai"].get(vai) or []) if t in TEN] + cd["thu_tu"]
    kq = []
    for t in ds:
        if t not in kq and cd[t].get("bat", True) and tim_lenh(t, cd):
            kq.append(t)
    return kq


def tac_tu(ten, de_bai, cwd, log=None, dung=None):
    """Chạy một AI ở chế độ tự làm việc trong thư mục cwd. → (mã thoát, chữ in ra)."""
    cd = cai_dat()
    gio = int(cd.get("phut_toi_da", 45)) * 60
    return _chay(_lenh(ten, cd, cwd, True, gio=gio), de_bai, cwd, _env(ten, cd), log=log, gio=gio, dung=dung)


DE_BAI = """Bạn đang được một phần mềm dựng video gọi tự động — không có người ngồi trả lời, đừng hỏi lại.
Hãy MỞ ĐỌC toàn bộ file hướng dẫn dưới đây rồi làm ĐÚNG và ĐỦ mọi việc trong đó: tự đọc file, tự chạy lệnh, tự ghi file kết quả.

File hướng dẫn: {hd}
Thư mục làm việc (lô): {cwd}

Lưu ý về máy: {may}
Mọi file chữ đọc / ghi bằng UTF-8. Chỉ làm trong phạm vi hướng dẫn cho phép; không xoá file, không dừng tiến trình khác.
Xong việc thì trả lời ngắn gọn đúng như mục "trả lời cuối" của file hướng dẫn yêu cầu."""
MAY_WIN = ("Windows. Các lệnh trong hướng dẫn viết dạng \"python.exe\" \"…/chay.py\" \"<lô>\" <script> … — trong bash hoặc cmd gõ nguyên "
           "như vậy; trong PowerShell phải thêm dấu & ở đầu (vd: & \"C:/…/python.exe\" \"…/chay.py\" …). Đường dẫn dùng dấu / đều được.")


def chay_vai(vai, huong_dan, cwd, log, xong, ghi=print, dung=None):
    """Giao một việc (file hướng dẫn) cho AI của vai đó: thử lần lượt tới khi xong(mã thoát, chữ in ra) trả True.
    → tên AI đã làm được, hoặc None."""
    ds = thu_tu(vai)
    if not ds:
        ghi("Không có AI nào dùng được (chưa cài / đã tắt hết) — mở mục Kết nối AI.")
        return None
    de = DE_BAI.format(hd=huong_dan, cwd=cwd, may=MAY_WIN if may.WIN else "macOS, cửa sổ lệnh bash/zsh.")
    for ten in ds:
        if dung and dung():
            return None
        ghi("%s bắt đầu (%s)" % (TEN[ten], vai))
        open(log, "a", encoding="utf-8").write("\n===== %s %s — %s =====\n" % (time.strftime("%d/%m %H:%M:%S"), TEN[ten], vai))
        try:
            ma, ra = tac_tu(ten, de, cwd, log, dung)
        except Exception as e:                               # noqa: BLE001
            ghi("%s lỗi khi khởi chạy: %s" % (TEN[ten], str(e)[:200])); continue
        if xong(ma, ra):
            ghi("%s làm xong (%s)" % (TEN[ten], vai))
            return ten
        ly = _ly_do(ra)
        if any(k in ly.lower() for k in ("failed to authenticate", "auth login", "not logged in", "chưa đăng nhập", "login reached its time limit")):
            ghi("%s CHƯA ĐĂNG NHẬP nên bỏ qua, chuyển sang AI kế tiếp. (Đăng nhập ở mục Kết nối AI, hoặc tắt %s ở đó để khỏi thử.)" % (TEN[ten], TEN[ten]))
        else:
            ghi("%s chưa ra kết quả (mã %s): %s" % (TEN[ten], ma, ly[:300]))
    return None


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["kiem-tra"]:
        for t in (a[1:] or list(TEN)):
            print(json.dumps(kiem_tra(t), ensure_ascii=False), flush=True)
    else:
        print(__doc__)
