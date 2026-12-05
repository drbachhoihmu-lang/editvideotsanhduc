# -*- coding: utf-8 -*-
"""Nhận giọng (Whisper) dùng chung cho transcribe_mlx.py và nghe_lai.py — tự chọn bộ máy theo máy đang chạy:
  - Mac Apple Silicon có mlx-whisper  → mlx (GPU Apple)
  - còn lại (Windows + card NVIDIA, hoặc CPU) → faster-whisper (CTranslate2)
Kết quả luôn cùng một dạng: {"text", "segments": [{"start", "end", "text", "words": [{"word", "start", "end", "probability"}]}]}.

Windows + NVIDIA: dòng GTX 16xx tính float16 ra rác → mặc định "int8_float32"; đổi trong cai-dat.json:
  "whisper": {"device": "cuda" | "cpu", "compute": "int8_float32" | "float16" | "int8", "model_v3": "large-v3", "model_v2": "large-v2"}
MỘT tiến trình dùng GPU một lúc: giu_gpu() giữ khoá chung (nhiều tiến trình nạp mô hình cùng lúc làm tràn bộ nhớ card).
"""
import os, sys, time
import may

_cd = may.cai_dat().get("whisper", {})
TEN = {"v3": _cd.get("model_v3", "large-v3"), "v2": _cd.get("model_v2", "large-v2")}
REPO_MLX = {"v3": "mlx-community/whisper-large-v3-mlx", "v2": "mlx-community/whisper-large-v2-mlx"}
try:
    import mlx_whisper                                      # noqa: F401
    MLX = True
except Exception:                                            # noqa: BLE001
    MLX = False
_model = {}


def giu_gpu(cho=True, toi_da=None):
    """Giữ khoá GPU tới khi đóng file trả về (f.close()). Chờ tối đa `toi_da` giây (mặc định: biến môi trường DSV_GPU_CHO, không có
    thì 600) rồi báo lỗi — KHÔNG chờ mãi (29/11/2026: công cụ nghe lại chạy trong hộp cát của AI chờ khoá vô hạn → AI ngồi chờ 45 phút)."""
    toi_da = float(toi_da if toi_da is not None else os.environ.get("DSV_GPU_CHO") or 600)
    het, da_bao, loi_mo = time.time() + toi_da, False, None
    while True:
        try:
            f = open(may.GPU_LOCK, "a")                      # "a": không cắt file — cắt file đang bị tiến trình khác khoá là Windows báo Permission denied
        except OSError as e:
            # Không được phép mở file khoá (30/11/2026: chạy trong HỘP CÁT của AI — file khoá nằm ngoài vùng được ghi). Đừng chờ: chạy
            # luôn không khoá (card 6 GB chứa được 2 mô hình nghe cùng lúc, chỉ chậm hơn). Chờ thì AI tưởng kẹt, tìm cách vượt hộp cát
            # và bị bộ an toàn của Antigravity chặn cả lượt biên tập.
            print("  không mở được file khoá card đồ hoạ (%s) — chạy luôn không khoá" % e.__class__.__name__, flush=True)
            return open(os.devnull, "w")
        if f is not None:
            try:
                may.khoa(f, cho=False)
                return f
            except BlockingIOError:
                f.close()
        if not cho:
            raise BlockingIOError("GPU đang bận")
        if time.time() > het:
            raise RuntimeError("chờ card đồ hoạ quá %d giây — %s. Chạy lại sau, hoặc bỏ qua bước nghe lại này."
                               % (toi_da, "không mở được file khoá %s (%s)" % (may.GPU_LOCK, loi_mo) if loi_mo else "tiến trình khác đang giữ card"))
        if not da_bao:
            print("  đang chờ card đồ hoạ (%s) — tối đa %d giây" % ("không mở được file khoá" if loi_mo else "tiến trình khác đang dùng", toi_da), flush=True)
            da_bao = True
        time.sleep(0.5)


def _dll_nvidia():
    """Cho ctranslate2 thấy thư viện CUDA cài bằng pip (nvidia-cublas-cu12, nvidia-cudnn-cu12)."""
    if not may.WIN:
        return
    import pathlib, sysconfig
    goc = pathlib.Path(sysconfig.get_paths()["purelib"]) / "nvidia"
    for con in ("cublas/bin", "cudnn/bin", "cuda_nvrtc/bin"):
        p = goc / con
        if p.exists():
            os.add_dll_directory(str(p)); os.environ["PATH"] = str(p) + os.pathsep + os.environ["PATH"]


def nap(ten="v3"):
    """Nạp mô hình (mỗi tiến trình chỉ giữ MỘT mô hình trong bộ nhớ card — nạp cái khác thì nhả cái cũ)."""
    if MLX:
        return REPO_MLX[ten]
    if ten in _model:
        return _model[ten]
    _model.clear()
    import gc; gc.collect()
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    _dll_nvidia()
    from faster_whisper import WhisperModel
    thu = [(_cd.get("device", "cuda"), _cd.get("compute", "int8_float32")), ("cuda", "int8"), ("cpu", "int8")]
    loi = None
    for dev, comp in thu:
        try:
            m = WhisperModel(TEN[ten], device=dev, compute_type=comp, **({"cpu_threads": os.cpu_count() or 8} if dev == "cpu" else {}))
            print("whisper %s: %s / %s" % (TEN[ten], dev, comp), file=sys.stderr)
            _model[ten] = m
            return m
        except Exception as e:                               # noqa: BLE001 — không có card / thiếu thư viện CUDA: thử cấu hình sau
            loi = e
    raise RuntimeError("Không nạp được mô hình Whisper %s: %s" % (TEN[ten], loi))


def nhan(ten, am, prompt=None, bo_bia=None):
    """Nhận giọng tiếng Việt, có mốc từng từ. am = đường dẫn wav hoặc mảng float32 16 kHz. bo_bia = số giây lặng để bỏ câu Whisper bịa."""
    if MLX:
        import mlx_whisper
        kw = {"hallucination_silence_threshold": bo_bia} if bo_bia else {}
        r = mlx_whisper.transcribe(am, path_or_hf_repo=REPO_MLX[ten], language="vi", word_timestamps=True,
                                   condition_on_previous_text=False, initial_prompt=prompt, **kw)
        return {"text": r["text"].strip(), "segments": [{"start": s["start"], "end": s["end"], "text": s["text"].strip(),
                "words": [{"word": w["word"], "start": w["start"], "end": w["end"], "probability": w.get("probability", 0)} for w in s.get("words", [])]}
                for s in r["segments"]]}
    m = nap(ten)
    segs, _ = m.transcribe(am, language="vi", word_timestamps=True, condition_on_previous_text=False, initial_prompt=prompt, beam_size=5,
                           vad_filter=False, hallucination_silence_threshold=bo_bia)
    kq = []
    for s in segs:
        kq.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                   "words": [{"word": w.word, "start": w.start, "end": w.end, "probability": w.probability} for w in (s.words or [])]})
    return {"text": " ".join(s["text"] for s in kq).strip(), "segments": kq}
