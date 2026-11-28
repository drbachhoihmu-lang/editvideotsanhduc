import sys, json, os, glob
os.environ.setdefault("KMP_DUPLICATE_LIB_OK","TRUE")
# make pip-installed nvidia libs visible to ctranslate2
import sysconfig, pathlib
_sp = pathlib.Path(sysconfig.get_paths()["purelib"]) / "nvidia"
for _sub in ("cublas/bin", "cudnn/bin", "cuda_nvrtc/bin"):
    _p = _sp / _sub
    if _p.exists():
        os.add_dll_directory(str(_p))
        os.environ["PATH"] = str(_p) + os.pathsep + os.environ["PATH"]
        print("dll dir:", _p, file=sys.stderr)

from faster_whisper import WhisperModel

device, compute = "cuda", "float16"
try:
    model = WhisperModel("large-v3", device=device, compute_type=compute)
except Exception as e:
    print("CUDA failed -> CPU int8:", e, file=sys.stderr)
    device, compute = "cpu", "int8"
    model = WhisperModel("large-v3", device=device, compute_type=compute, cpu_threads=16)
print("device:", device, file=sys.stderr)

outdir = sys.argv[1]
for wav in sorted(glob.glob(os.path.join(outdir,"audio","*.wav")), key=lambda p:int(''.join(c for c in os.path.basename(p) if c.isdigit()))):
    name = os.path.splitext(os.path.basename(wav))[0]
    dst = os.path.join(outdir, f"{name}.json")
    if os.path.exists(dst):
        print("skip", name, file=sys.stderr); continue
    segs, info = model.transcribe(wav, language="vi", word_timestamps=True,
                                  vad_filter=True, vad_parameters=dict(min_silence_duration_ms=400),
                                  beam_size=5, condition_on_previous_text=False)
    out = []
    for s in segs:
        out.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                    "words": [{"w": w.word, "s": w.start, "e": w.end} for w in (s.words or [])]})
    json.dump({"file": name, "duration": info.duration, "segments": out},
              open(dst,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done", name, len(out), "segments", file=sys.stderr)
