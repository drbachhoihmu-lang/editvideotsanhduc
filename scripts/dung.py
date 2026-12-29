# -*- coding: utf-8 -*-
"""Dung MOT clip tron goi kieu Anh Duc, sau khi da co: prep_dep/clipN.mp4 (khop mau), vN.json (da fix), vN.meta.json +
vN.ass (build), overlays.json / slots.json / map.json (ghep_bt.py). Chuoi: locon (loc on, mau on that) -> prep/clipN ->
avsync --goc (tieng cua prep lech file goc > 40 ms thi DUNG LAI) -> render_ov -> ovcheck -> tai_canh (tai canh tu Drive) -> mapbroll -> thumb_cuaso -> final -> music_bed -> evenout -> remeasure (|bu| > 25 ms thi ghi
avdelay, dung lai, do lai) -> clickcheck -> envsync -> soat_cuoi (mat) -> srt -> vuong (chi khi cfg.VUONG: nguon quay ngang dong vao khung 1:1) -> chep ra <deliver>/final|sub|thumb.
In mot dong tong ket co so do. Dung: python dung.py N [N ...]   (DSV_BATCH = lo)
"""
import json, os, re, shutil, subprocess, sys, time
import cfg, may, claude_lam

HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; W = cfg.W


GIO = {}                                                   # thời gian từng bước con (giây) — in trong dòng XONG


def sh(args, check=True):
    t0 = time.time()
    r = subprocess.run([PY, os.path.join(HERE, args[0])] + [str(a) for a in args[1:]], capture_output=True, text=True,
                       env=dict(os.environ, DSV_BATCH=W))
    out = "\n".join(l for l in (r.stdout + r.stderr).split("\n") if l and "objc[" not in l and "AVF" not in l
                    and not l.startswith(("I0000", "W0000", "INFO:")))
    k = args[0].replace(".py", ""); GIO[k] = round(GIO.get(k, 0) + time.time() - t0)
    if r.returncode and check:
        raise SystemExit("LOI %s %s:\n%s" % (args[0], args[1:], out[-3000:]))
    return out


def run(n):
    rep = {"clip": n}
    tho = claude_lam.bat_dau_dung(W, n)                    # ô "Claude làm": bản thô không phụ đề, không tiếng hiệu ứng (final.py tự bỏ)
    if not os.path.exists("%s/prep_dn/clip%d.mp4" % (W, n)):
        out = sh(["locon.py", n]); rep["locon"] = " | ".join(l.strip() for l in out.split("\n") if "kenh micro" in l or "nen:" in l)
    os.makedirs(W + "/prep", exist_ok=True)
    link = "%s/prep/clip%d.mp4" % (W, n)
    may.noi("%s/prep_dn/clip%d.mp4" % (W, n), link)   # symlink (macOS) / hardlink (Windows)
    # chặn trước khi dựng: tiếng của prep phải còn khớp hình như FILE GỐC (remeasure phía dưới chỉ so bản cuối với prep)
    lg = re.search(r"([+-]\d+) ms", sh(["avsync.py", "--goc", n])); rep["lech_goc"] = int(lg.group(1)) if lg else None
    if lg and abs(int(lg.group(1))) > 40:
        raise SystemExit("LOI clip%d: tieng cua prep_dn lech %s ms so voi file goc (se lech khuon mieng) -> xoa prep_dn/clip%d.mp4 de "
                         "locon.py ghep lai, van lech thi xem tre_tieng trong locon.py" % (n, lg.group(1), n))
    sh(["render_ov.py", n]); ov = sh(["ovcheck.py", n], check=False); rep["ovcheck"] = ov.split("\n")[-1]
    m = json.load(open(W + "/map.json", encoding="utf-8"))
    keys = [k for k in m if re.match(r"^%d_\d+$" % n, k)]
    if keys:
        t0 = time.time()
        r = subprocess.run([may.PY_GOOGLE, os.path.join(HERE, "tai_canh.py"), "--clip", str(n)], capture_output=True, text=True,
                           env=dict(os.environ, DSV_BATCH=W))   # cảnh minh hoạ nằm ở Drive: tải các cảnh clip này dùng về <lô>/canh
        if r.returncode:
            raise SystemExit("LOI tai_canh.py --clip %d:\n%s" % (n, (r.stdout + r.stderr)[-1500:]))
        GIO["tai_canh"] = round(time.time() - t0)
        sh(["mapbroll.py", W + "/canh"] + keys)   # chỉ rõ thư mục: map.json của lô dựng trước 22/11/2026 còn ghi thư mục kho cũ
    sh(["thumb_cuaso.py", n])
    music = cfg.C.get("music_map", {}).get(str(n)) or cfg.C.get("music_bed")   # nhac rieng tung clip (ghep_bt.py) hoac chung
    rep["nhac"] = os.path.basename(music) if music else None
    sh(["final.py", n])
    if music:
        sh(["music_bed.py", n, music])
    sh(["evenout.py", n])
    rm = sh(["remeasure_dense.py", n]); mb = re.search(r"clip%d: ([+-]\d+) ms" % n, rm.split("== ket qua ==")[-1]); bu = int(mb.group(1)) if mb else 0
    rep["av_truoc"] = bu
    if abs(bu) > 25:
        p = W + "/avdelay.json"; d = json.load(open(p)) if os.path.exists(p) else {}
        d[str(n)] = bu; json.dump(d, open(p, "w"))
        sh(["final.py", n])
        if music:
            sh(["music_bed.py", n, music])
        sh(["evenout.py", n])
        rm = sh(["remeasure_dense.py", n]); mb = re.search(r"clip%d: ([+-]\d+) ms" % n, rm.split("== ket qua ==")[-1])
        rep["av_sau"] = int(mb.group(1)) if mb else None
    ck = sh(["clickcheck.py", n], check=False); rep["cach"] = ck.split("\n")[-1]
    es = sh(["envsync.py", n]); rep["phu_de"] = es.split("|")[0].strip()
    sc = sh(["soat_cuoi.py", n], check=False); rep["cuoi"] = [l.strip() for l in sc.split("\n") if re.match(r"^\s+\d+\.\d+-", l)][:3]
    sh(["srt.py", n])
    src = "%s/final_ok/clip%d.mp4" % (W, n)
    if cfg.VUONG:                                          # nguồn quay ngang: bản ngang dựng xong mới đóng vào khung vuông 1:1
        rep["vuong"] = sh(["vuong.py", n]).split("\n")[-1].split(" -> ")[0]
        src = "%s/final_vuong/clip%d.mp4" % (W, n)
    os.makedirs(cfg.OUT_FINAL, exist_ok=True); shutil.copy(src, "%s/clip%d.mp4" % (cfg.OUT_FINAL, n))
    if tho:
        claude_lam.xuat(n); rep["claude_lam"] = True
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    rep["dai_s"] = round(dur, 1)
    rep["giay"] = dict(GIO)
    print("XONG clip%d: %s" % (n, json.dumps(rep, ensure_ascii=False)), flush=True)
    return rep


if __name__ == "__main__":
    for a in sys.argv[1:]:
        run(int(a))
