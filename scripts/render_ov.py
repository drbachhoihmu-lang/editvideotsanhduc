# -*- coding: utf-8 -*-
"""Render overlay chữ (Remotion, kiểu thẻ trắng V3) cho từng clip."""
import json, os, subprocess, sys
import os
import cfg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vnwrap

RM = cfg.RM
OUT = cfg.W + "/ov"
TOP_PHRASE = 7
TOP_LIST = 45
TOP_COUNT = 10
PHRASE_PX = 720     # da hieu chinh theo be ngang that do tu ban render (xem ovcheck)
TITLE_PX = 830      # trong dau de danh sach
ITEM_PX = 700       # tru so thu tu
SUB_TOP = 1430      # the danh sach khong duoc cham phu de
# the tieu de cua so (kieu Anh Duc): Montserrat ExtraBold rong hon uoc luong vnwrap ~1,24-1,29 lan
# -> ngan dong theo 700 px uoc luong = ~900 px that; Remotion tu thu co neu van tran
WIN_TITLE_SIZE, WIN_TITLE_PX = 83, 700
CHIN = json.load(open(cfg.W + "/chin.json", encoding="utf-8"))     if os.path.exists(cfg.W + "/chin.json") else {}


def card_height(title_lines, title_size, item_lines, item_size, has_step):
    h = title_size * 1.3 * len(title_lines) + 28 + (10 if has_step else 0) + 22
    for ls in item_lines:
        h += item_size * 1.3 * len(ls) + 18
    return h


def render(name, comp, props):
    os.makedirs(OUT, exist_ok=True)
    dst = "%s/%s.mov" % (OUT, name)
    if os.path.exists(dst):
        # chi bo qua khi thoi luong file cu khop yeu cau (dur the doi sau khi doi moc cat -> phai render lai)
        have = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                              capture_output=True, text=True).stdout.strip()
        # 02/01/2027 MVI_4247: sua tieu de ma do dai khong doi -> the cu (chu cu) van duoc dung lai. Nay nho ca noi dung the (<ten>.json canh file .mov);
        # the cu chua co file .json: so gio sua voi overlays.json
        ndung = json.dumps(props, ensure_ascii=False, sort_keys=True); nho = dst[:-4] + ".json"
        khop = open(nho, encoding="utf-8").read() == ndung if os.path.exists(nho) else os.path.getmtime(dst) >= os.path.getmtime(cfg.W + "/overlays.json")
        if have and khop and abs(float(have) - float(props["durationSec"])) < 0.05:
            print("bo qua", name, flush=True)
            return
        os.unlink(dst)
    cmd = ["npx", "remotion", "render", "src/index.ts", comp, dst,
           "--codec=prores", "--prores-profile=4444",
           "--pixel-format=yuva444p10le", "--image-format=png", "--log=error",
           "--props=" + json.dumps(props, ensure_ascii=False)]
    subprocess.run(cmd, cwd=RM, check=True, shell=(os.name == "nt"))
    open(dst[:-4] + ".json", "w", encoding="utf-8").write(json.dumps(props, ensure_ascii=False, sort_keys=True))
    print("xong", name, flush=True)


if __name__ == "__main__":
    OV = json.load(open(cfg.W + "/overlays.json", encoding="utf-8"))
    for c in (sys.argv[1:] or sorted(OV, key=int)):
        for i, o in enumerate(OV[str(c)], 1):
            name = "c%s_%d" % (c, i)
            ty = o["type"]
            if ty == "phrase":
                lines, fp = vnwrap.fit(o["text"], PHRASE_PX)
                render(name, "PhraseV3", {
                    "text": o["text"], "lines": lines, "fontSize": fp,
                    "durationSec": o["dur"],
                    "top": o.get("top", TOP_PHRASE), "step": o.get("step", "")})
            elif ty == "lower":
                # bang ten bac si khi tu gioi thieu (references/ads-style.md muc 4)
                render(name, "LowerThird", {
                    "name": o.get("name", "BS.CKI NGUYỄN BÁCH HỘI"),
                    "title": o.get("title", "Trung tâm Tiêu hóa\nBệnh viện Ung bướu Hưng Việt"),
                    "durationSec": o["dur"], "top": o.get("top", 70)})
            elif ty == "title":
                # the tieu de mo video kieu Anh Duc (references/kenh-thac-si-anh-duc.md)
                lines = o.get("lines") or vnwrap.balance(o["text"].upper(), WIN_TITLE_PX, WIN_TITLE_SIZE)
                render(name, "TitleWindow", {
                    "lines": lines, "fontSize": o.get("size", WIN_TITLE_SIZE),
                    "durationSec": o["dur"], "cover": o.get("cover", float(o["t"]) < 0.05)})
            elif ty in ("like", "follow"):
                render(name, "CtaSticker", {
                    "kind": ty, "durationSec": o["dur"], "top": o.get("top", 65.0 if ty == "like" else 67.8)})
            elif ty == "count":
                render(name, "CountV3", {
                    "label": o["label"], "value": o["value"],
                    "suffix": o.get("suffix", ""), "durationSec": o["dur"],
                    "top": o.get("top", TOP_COUNT)})
            else:
                tl, tfp = vnwrap.fit(o["title"], TITLE_PX, sizes=(46, 43, 40, 37))
                top = o.get("top", CHIN.get(str(c), TOP_LIST))
                # chon co chu item sao cho the nam gon giua cam va phu de
                isz, il = 42, None
                for cand in (42, 40, 38, 36, 34):
                    lines = [vnwrap.wrap(x, ITEM_PX, cand) for x in o["items"]]
                    h = card_height(tl, tfp, lines, cand, bool(o.get("step")))
                    isz, il = cand, lines
                    if all(len(x) == 1 for x in lines) and top / 100.0 * 1920 + h <= SUB_TOP:
                        break
                render(name, "ListV3", {
                    "title": o["title"], "titleLines": tl, "titleSize": tfp,
                    "items": o["items"], "itemLines": il, "itemSize": isz,
                    "durationSec": o["dur"], "top": top,
                    "step": o.get("step", "")})
