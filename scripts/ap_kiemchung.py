# -*- coding: utf-8 -*-
"""Ap de xuat cua 2 agent kiem chung vao bt/clipN.json roi va_tu + ghep_bt + kiem mat tu (chua dung video).

kiemtra/mep_cN_dexuat.json   {"drop_moi": [[a, b, "ly do"]], "doi_drop": [[a_cu, b_cu, a_moi, b_moi, "ly do"]],
                              "bo_drop": [[a, b]], "va_tu": [{"muc": "A"|"B"|"C", "doi"/"them"/"xoa", "ly_do"}]}
kiemtra/phude_cN_dexuat_va_tu.json  [{"muc", "ten", "doi"/"them"/"xoa", "ly_do"}]
kiemtra/phude_cN_dexuat_khe.json    {"doi": [{"stt": i (1..), "src_a"?, "clip"?, "ly_do"}], "bo": [i, ...]}
Nhom va_tu them TUNG NHOM, moi nhom thu `va_tu.py --thu`; nhom dung do (hai agent sua cung mot tu) -> bo ra, in "XUNG DOT"
de nguoi dieu phoi gop tay (lo lo-0410: gop tay 15 clip ton nhieu gio). Mep truoc, phu de sau.
Dung: python ap_kiemchung.py N [--muc AB]   (mac dinh ABC; DSV_BATCH = lo)
"""
import json, os, shutil, subprocess, sys
import cfg

HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; W = cfg.W
n = int(sys.argv[1]); MUC = sys.argv[sys.argv.index("--muc") + 1] if "--muc" in sys.argv else "ABC"
p_bt = "%s/bt/clip%d.json" % (W, n)
load = lambda p, d: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d
bt = json.load(open(p_bt, encoding="utf-8"))
os.makedirs("%s/bt/tmp%d" % (W, n), exist_ok=True); shutil.copy(p_bt, "%s/bt/tmp%d/clip%d.truoc-kc.json" % (W, n, n))
mep = load("%s/kiemtra/mep_c%d_dexuat.json" % (W, n), {})
pd_vt = load("%s/kiemtra/phude_c%d_dexuat_va_tu.json" % (W, n), [])
pd_khe = load("%s/kiemtra/phude_c%d_dexuat_khe.json" % (W, n), {})
log = []
same = lambda d, a, b: abs(d[0] - a) < 0.02 and abs(d[1] - b) < 0.02
# Chay lai (dung bi ngat giua chung: may treo 31/10) KHONG duoc ap de xuat lan 2 (drop_moi/khe "bo"/nhom va_tu se nhan doi)
import hashlib
dau_vet = hashlib.md5(json.dumps([mep, pd_vt, pd_khe], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
if bt.get("kc_da_ap") == dau_vet:
    mep, pd_vt, pd_khe = {}, [], {}
    log.append("de xuat da ap tu lan truoc -> bo qua, chi va_tu + ghep_bt")
bt["kc_da_ap"] = dau_vet

# 1. drop
for a, b, *_ in mep.get("bo_drop", []):
    k = len(bt["drops"]); bt["drops"] = [d for d in bt["drops"] if not same(d, a, b)]
    log.append("bo drop %.2f-%.2f%s" % (a, b, "" if len(bt["drops"]) < k else " (KHONG THAY)"))
for a, b, a2, b2, *ly in mep.get("doi_drop", []):
    m = [d for d in bt["drops"] if same(d, a, b)]
    if m:
        m[0][0], m[0][1] = a2, b2; m[0][2:] = ["kc mep: %s | %s" % ((ly or [""])[0], (m[0][2:] or [""])[0])]
    log.append("doi drop %.2f-%.2f -> %.2f-%.2f%s" % (a, b, a2, b2, "" if m else " (KHONG THAY)"))
for d in mep.get("drop_moi", []):
    bt["drops"].append([d[0], d[1], "kc mep: " + (d[2] if len(d) > 2 else "")]); log.append("drop moi %.2f-%.2f" % (d[0], d[1]))
bt["drops"].sort(key=lambda d: d[0])

# 2. khe b-roll
for i in sorted(pd_khe.get("bo", []), reverse=True):
    if 0 < i <= len(bt["slots"]): log.append("bo khe %d (%s)" % (i, bt["slots"].pop(i - 1)["clip"]))
for e in pd_khe.get("doi", []):
    i = e["stt"]
    if 0 < i <= len(bt["slots"]):
        s = bt["slots"][i - 1]; s.update({k: e[k] for k in ("src_a", "clip", "can") if k in e})
        if "can" in e:                                      # 15/12/2026: đổi cảnh bằng mô tả -> máy khớp lại (bỏ kết quả cũ)
            for k in ("clip", "thieu", "khop", "goi_y", "khop_xong", "ai_chon_xong"):
                s.pop(k, None)
            s["clip"] = ""
        s["ly_do"] = "kc phu de: %s" % e.get("ly_do", s.get("ly_do", "")); log.append("doi khe %d -> %s @%.2f" % (i, s["clip"], s["src_a"]))
for e in pd_khe.get("them", []):   # khe moi {"src_a", "clip", "ly_do"} (lo lo-0510 clip 19: chi 3 b-roll, 33 s khong co)
    if not any(abs(s["src_a"] - e["src_a"]) < 0.05 for s in bt["slots"]):
        moi = {"src_a": e["src_a"], "clip": e.get("clip", ""), "ly_do": "kc phu de: %s" % e.get("ly_do", "")}
        if isinstance(e.get("can"), dict):                 # 15/12/2026: thêm khe bằng mô tả -> máy khớp kho
            moi["can"] = e["can"]
        bt["slots"].append(moi)
        bt["slots"].sort(key=lambda s: s["src_a"]); log.append("them khe %s @%.2f" % (moi["clip"] or moi.get("can", {}).get("ten", ""), e["src_a"]))
if any(isinstance(s.get("can"), dict) and not s.get("khop_xong") for s in bt["slots"]):
    import khop_canh, may
    try:
        khop_canh.khop(bt, in_ra=lambda m: log.append(m.strip()))
        if may.cai_dat().get("dung_canh_co_san"):          # chế độ dùng cảnh có sẵn: khe thiếu không dùng cảnh tạm
            for s in bt["slots"]:
                if s.get("thieu"):
                    s["clip"] = ""
    except Exception as ex:                                # noqa: BLE001
        log.append("chua khop duoc canh moi: %s" % str(ex)[:150])

# 3. va_tu: tung nhom, thu truoc
def thu():
    json.dump(bt, open(p_bt, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run([PY, HERE + "/va_tu.py", str(n), "--thu"], capture_output=True, text=True, env=dict(os.environ, DSV_BATCH=W))
    return r.returncode == 0, (r.stdout + r.stderr).strip().split("\n")[-1]
nguon = [("mep", g) for g in mep.get("va_tu", [])] + [("phude", g) for g in pd_vt]
for src, g in nguon:
    if g.get("muc", "A") not in MUC:
        continue
    g2 = {k: g[k] for k in ("xoa", "them", "doi") if g.get(k)}
    if not g2:
        continue
    g2["ly_do"] = "kc %s %s: %s" % (src, g.get("ten", g.get("muc", "")), g.get("ly_do", ""))
    bt["va_tu"].append(g2)
    ok, msg = thu()
    if not ok:
        bt["va_tu"].pop(); log.append("XUNG DOT %s %s: %s" % (src, g.get("ten", ""), msg))
    else:
        log.append("them nhom %s %s" % (src, g.get("ten", g.get("muc", ""))))
json.dump(bt, open(p_bt, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for l in log:
    print("  clip%d: %s" % (n, l))

# 4. ap that + ghep + kiem mat tu
env = dict(os.environ, DSV_BATCH=W)
for cmd in (["va_tu.py", str(n)], ["ghep_bt.py", str(n)]):
    r = subprocess.run([PY, HERE + "/" + cmd[0]] + cmd[1:], capture_output=True, text=True, env=env)
    print("\n".join(l for l in (r.stdout + r.stderr).split("\n") if l.startswith(("clip", "  clip", "  LOI"))))
    if r.returncode:
        sys.exit("LOI %s" % cmd[0])
k = json.load(open("%s/v%d.meta.json" % (W, n)))["keeps"]; dr = json.load(open(W + "/drops.json"))[str(n)]
d = json.load(open("%s/v%d.json" % (W, n), encoding="utf-8"))
lost = [(w["w"].strip(), round(w["s"], 2)) for s in d["segments"] for w in s["words"]
        if not any(a - 0.05 <= w["s"] and w["e"] <= b + 0.05 for a, b in k) and not any(x - 0.05 <= w["s"] and w["e"] <= y + 0.05 for x, y in dr)]
print("clip%d: tu ngoai keep+drop: %s" % (n, lost or "-"))
sys.exit(1 if lost else 0)
