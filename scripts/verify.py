# -*- coding: utf-8 -*-
"""Nhận giọng lại một file wav ngắn (đoạn nghi nghe nhầm, hoặc bản cuối cho subcheck).

Dùng: python verify.py <file.wav> [<ra.json>] [--model large-v3]

- In câu nghe được ra màn hình, kèm mốc từng từ.
- Nếu có <ra.json>: ghi danh sách [[từ, giây_bắt_đầu], ...] (subcheck.py đọc dạng này).

Cùng model và tham số với transcribe.py để kết quả so được với nhau. Nếu nghe ra
câu kiểu "đừng quên like share đăng ký kênh" thì đó là Whisper bịa, đừng tin.
"""
import sys, json, os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
# make pip-installed nvidia libs visible to ctranslate2 (giống transcribe.py)
import sysconfig, pathlib
_sp = pathlib.Path(sysconfig.get_paths()["purelib"]) / "nvidia"
for _sub in ("cublas/bin", "cudnn/bin", "cuda_nvrtc/bin"):
    _p = _sp / _sub
    if _p.exists():
        os.add_dll_directory(str(_p))
        os.environ["PATH"] = str(_p) + os.pathsep + os.environ["PATH"]

args = sys.argv[1:]
model_name = "large-v3"
if "--model" in args:
    i = args.index("--model")
    model_name = args[i + 1]
    del args[i:i + 2]
if not args:
    sys.exit(__doc__)
wav = args[0]
dst = args[1] if len(args) > 1 else None

from faster_whisper import WhisperModel

try:
    model = WhisperModel(model_name, device="cuda", compute_type="float16")
except Exception as e:
    print("CUDA failed -> CPU int8:", e, file=sys.stderr)
    model = WhisperModel(model_name, device="cpu", compute_type="int8",
                         cpu_threads=os.cpu_count() or 4)

segs, info = model.transcribe(wav, language="vi", word_timestamps=True,
                              vad_filter=True,
                              vad_parameters=dict(min_silence_duration_ms=400),
                              beam_size=5, condition_on_previous_text=False)
words, texts = [], []
for s in segs:
    texts.append(s.text.strip())
    for w in (s.words or []):
        words.append([w.word.strip(), round(w.start, 3)])

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
print(" ".join(texts))
print(" ".join("%s@%.2f" % (w, t) for w, t in words))
if dst:
    json.dump(words, open(dst, "w", encoding="utf-8"), ensure_ascii=False)
