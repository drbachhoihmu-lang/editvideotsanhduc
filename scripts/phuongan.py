# -*- coding: utf-8 -*-
"""Dung MOT PHUONG AN nhip khac (toc do / tham so cat) tu mot lo da dung xong, de nguoi dung chon A/B.

Sao chep lo goc sang <lo>-<tag> (dung chung prep/, ov/, audio/, v1.json, drops/fixes, map.json; deliver rieng),
ghi speed + cut vao config, dung lai: build -> quy doi overlays/slots tu ban goc (giay-ra-goc -> giay-nguon ->
giay-ra-moi) -> render lai the tieu de neu doi dai -> mapbroll (trim theo khe moi) -> final -> evenout -> remeasure
-> neu |bu| > 25 ms thi ghi avdelay, dung lai, do lai -> clickcheck, envsync -> chep ket qua ra <deliver_goc>/final/clip1_<tag>.mp4.

Dung: python phuongan.py <tag> --speed 1.10 [--max-gap 0.30 --pad-head 0.08 --pad-tail 0.10]
(chay voi DSV_BATCH = lo goc; moi script con chay voi DSV_BATCH = lo moi)
"""
import argparse, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def sh(args, env, **kw):
    r = subprocess.run([PY, os.path.join(HERE, args[0])] + args[1:], env=env, capture_output=True, text=True, **kw)
    out = "\n".join(l for l in (r.stdout + r.stderr).split("\n") if l and "objc[" not in l and "AVF" not in l)
    if r.returncode:
        sys.exit("LOI %s:\n%s" % (args[0], out[-2000:]))
    return out


def remap_factory(keeps, sp):
    def remap(t):
        acc = 0.0
        for a, b in keeps:
            if t < a: return acc / sp
            if t <= b: return (acc + t - a) / sp
            acc += b - a
        return acc / sp
    def unmap(t_out):
        acc = t_out * sp
        for a, b in keeps:
            if acc <= b - a: return a + acc
            acc -= b - a
        return keeps[-1][1]
    return remap, unmap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag"); ap.add_argument("--speed", type=float, required=True)
    ap.add_argument("--max-gap", type=float); ap.add_argument("--pad-head", type=float); ap.add_argument("--pad-tail", type=float)
    a = ap.parse_args()
    src = os.path.abspath(os.environ["DSV_BATCH"]); dst = src + "-" + a.tag
    cfg0 = json.load(open(src + "/config.json", encoding="utf-8"))
    os.makedirs(dst, exist_ok=True)
    for f in ("v1.json", "drops.json", "fixes.json", "map.json", "overlays.json", "slots.json", "ds_key.cube", "nhac_tam_im_lang.mp3"):
        if os.path.exists(src + "/" + f):
            shutil.copy(src + "/" + f, dst + "/" + f)
    for d in ("prep", "audio", "ov", "thumbtmp"):
        if os.path.exists(src + "/" + d) and not os.path.exists(dst + "/" + d):
            os.symlink(os.path.realpath(src + "/" + d), dst + "/" + d)
    deliver = dst + "/giao"
    for d in ("final", "sub", "thumb", "broll"):
        os.makedirs(deliver + "/" + d, exist_ok=True)
    if os.path.exists(cfg0["deliver"] + "/thumb/clip1.jpg"):
        shutil.copy(cfg0["deliver"] + "/thumb/clip1.jpg", deliver + "/thumb/clip1.jpg")
    cfg = dict(cfg0); cfg["deliver"] = deliver; cfg["speed"] = a.speed
    cut = dict(cfg.get("cut", {}))
    for k, v in (("max_gap", a.max_gap), ("pad_head", a.pad_head), ("pad_tail", a.pad_tail)):
        if v is not None: cut[k] = v
    cfg["cut"] = cut
    json.dump(cfg, open(dst + "/config.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(dst + "/avdelay.json", "w").write("{}")
    env = dict(os.environ, DSV_BATCH=dst)
    print("== %s: speed %.2f cut %s" % (a.tag, a.speed, cut), flush=True)
    print(sh(["build.py", dst + "/v1.json", dst + "/v1.ass", dst + "/v1.meta.json"], env), flush=True)

    # quy doi overlays/slots: giay-ra (lo goc) -> giay nguon -> giay-ra (lo moi)
    k0 = json.load(open(src + "/v1.meta.json"))["keeps"]; k1 = json.load(open(dst + "/v1.meta.json"))["keeps"]
    _, unmap0 = remap_factory(k0, cfg0["speed"]); remap1, _ = remap_factory(k1, a.speed)
    conv = lambda t: round(remap1(unmap0(t)), 2)
    d = json.load(open(dst + "/v1.json", encoding="utf-8"))
    W = [w for s in d["segments"] for w in s["words"] if any(x - 0.02 <= w["s"] <= y + 0.02 for x, y in k1)]
    ov = json.load(open(dst + "/overlays.json", encoding="utf-8")); sl = json.load(open(dst + "/slots.json", encoding="utf-8"))
    for c, L in ov.items():
        for o in L:
            t0 = float(o["t"]); o["t"] = conv(t0) if t0 > 0 else 0.0
            if o["type"] == "title":
                end_x = max(w["e"] for w in W if w["s"] < 9.0 and w["w"].strip().lower().startswith("xuống"))
                va = min(w["s"] for w in W if w["s"] >= 11.5 and w["w"].strip().lower() == "và")
                o["dur"] = round(min(remap1(end_x) + 0.15, remap1(va) - 0.02), 2)
    for c in sl:
        sl[c] = [[conv(x), conv(y)] for x, y in sl[c]]
    json.dump(ov, open(dst + "/overlays.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(sl, open(dst + "/slots.json", "w"), indent=1)
    m = json.load(open(dst + "/map.json", encoding="utf-8"))
    for c in sl:
        for i, (x, y) in enumerate(sl[c], 1):
            m.setdefault("trim", {})["%s_%d" % (c, i)] = [1.0, round(1.0 + (y - x) + 0.3, 2)]
    json.dump(m, open(dst + "/map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot = sum(y - x for x, y in k1) / a.speed
    print("overlays: %s | ban dung %.1f s, %d tu -> %.2f tu/s" % ([(o["type"], o["t"], o.get("dur")) for o in ov["1"]], tot, len(W), len(W) / tot), flush=True)

    # the tieu de: ov/ dung chung -> neu dur khac thi render rieng
    os.unlink(dst + "/ov"); os.makedirs(dst + "/ov", exist_ok=True)
    for f in os.listdir(src + "/ov"):
        if f.endswith(".mov") and not f.startswith("c1_1."):
            os.symlink(os.path.realpath(src + "/ov/" + f), dst + "/ov/" + f)
    print(sh(["render_ov.py"], env), flush=True)
    print(sh(["ovcheck.py"], env), flush=True)
    print(sh(["mapbroll.py"], env).split("\n")[-1], flush=True)
    print(sh(["final.py"], env).split("\n")[-1], flush=True)
    print(sh(["evenout.py"], env).split("\n")[-1], flush=True)
    rm = sh(["remeasure_dense.py"], env)
    mb = re.search(r"clip1: ([+-]\d+) ms", rm.split("== ket qua ==")[-1]); bu = int(mb.group(1)) if mb else 0
    print("lech hinh-tieng: %+d ms" % bu, flush=True)
    if abs(bu) > 25:
        json.dump({"1": bu}, open(dst + "/avdelay.json", "w"))
        print(sh(["final.py"], env).split("\n")[-1], flush=True)
        print(sh(["evenout.py"], env).split("\n")[-1], flush=True)
        rm = sh(["remeasure_dense.py"], env)
        mb = re.search(r"clip1: ([+-]\d+) ms", rm.split("== ket qua ==")[-1])
        print("sau bu %+d ms: lech %s ms" % (bu, mb.group(1) if mb else "?"), flush=True)
    print(sh(["clickcheck.py", "1"], env).split("\n")[-1], flush=True)
    print(sh(["envsync.py", "1"], env), flush=True)
    print(sh(["srt.py", "1"], env), flush=True)
    out = cfg0["deliver"] + "/final/clip1_%s.mp4" % a.tag
    shutil.copy(deliver + "/../final_ok/clip1.mp4", out)
    shutil.copy(deliver + "/sub/clip1.srt", cfg0["deliver"] + "/sub/clip1_%s.srt" % a.tag)
    print("-> %s" % out, flush=True)


if __name__ == "__main__":
    main()
