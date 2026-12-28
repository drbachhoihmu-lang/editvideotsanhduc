# -*- coding: utf-8 -*-
"""Doc cau hinh cua mot lo video.

Moi lo la mot thu muc lam viec co file config.json. Cac script deu lay duong
dan tu day thay vi viet cung, nho vay chay duoc tren may khac va lo khac.

Thu tu tim thu muc lo: bien moi truong DSV_BATCH -> thu muc hien tai.
"""
import json, os, sys
import may  # noqa: F401 — đặt UTF-8 cho Windows + đường dẫn của máy

BATCH = os.environ.get("DSV_BATCH") or os.getcwd()
BATCH = os.path.abspath(BATCH)
_P = os.path.join(BATCH, "config.json")
if not os.path.exists(_P):
    sys.exit("Khong thay config.json trong %s\n"
             "Chay scripts/newbatch.py de tao lo moi." % BATCH)
C = json.load(open(_P, encoding="utf-8"))

W = BATCH.replace("\\", "/")                  # thu muc lam viec cua lo
SRC = C["src"]                                # thu muc .mov goc tu dien thoai
DELIVER = C["deliver"]                        # thu muc giao hang
BROLL = DELIVER + "/broll"
OUT_THUMB = DELIVER + "/thumb"
OUT_SUB = DELIVER + "/sub"
OUT_FINAL = DELIVER + "/final"
BG = C["background"]                          # anh nen 9:16
MUSIC = C["music"]
SFXDIR = C["sfx_dir"]
RM = C["remotion"]                            # thu muc du an Remotion
LUT = C.get("lut", W + "/ds_key.cube")
NCLIPS = int(C.get("clips", 5))
SPEED = float(C.get("speed", 1.10))
BR_LEN = float(C.get("broll_len", 10.0))      # do dai that cua clip b-roll
KEY = {int(k): v for k, v in C.get("key", {}).items()}
SKINCAL = W + "/skincal.json"
# Khung hinh: mac dinh doc 1080x1920; config "khung": "ngang" -> 1920x1080 (video dai YouTube, lo 18-11 quay ngang)
NGANG = C.get("khung") == "ngang"
FW, FH = (1920, 1080) if NGANG else (1080, 1920)
# Khung VUÔNG 1:1 (người dùng 22/11/2026): nguồn quay ngang vẫn dựng thành video ngang như thường, bước cuối vuong.py đóng
# vào khung 1080x1080 — video phóng 125 % nằm giữa (cắt hai mép), hai dải màu trên/dưới chứa tiêu đề. Vì tiêu đề đã nằm ở
# dải suốt video nên final.py bỏ thẻ tiêu đề đầu video và ảnh bìa 3 khung đầu. config "vuong": false -> giao bản ngang 16:9.
VUONG = NGANG and C.get("vuong", True) is not False
# The tieu de cua so (Remotion ve tren khung doc 1080x1920, the nam y 1227-1718): khung ngang cat vung the
# roi thu nho TITLE_SCALE, dat giua, cach day TITLE_BOTTOM px.
TITLE_CROP = (0, 1200, 1080, 540)
TITLE_SCALE, TITLE_BOTTOM = 0.85, 40


def title_place():
    """(bo loc ffmpeg cat+thu the tieu de, x, y) cho khung ngang."""
    cx, cy, cw, ch = TITLE_CROP
    w, h = int(cw * TITLE_SCALE) // 2 * 2, int(ch * TITLE_SCALE) // 2 * 2
    return "crop=%d:%d:%d:%d,scale=%d:%d" % (cw, ch, cx, cy, w, h), (FW - w) // 2, FH - h - TITLE_BOTTOM


def save(**kw):
    """Ghi them vao config.json (vi du mau key do duoc)."""
    C.update(kw)
    json.dump(C, open(_P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# CHUẨN MÀU HD của file xuất (17/12/2026): các bước ghép hình của ffmpeg ra điểm ảnh kiểu bt601, máy phát nào bỏ qua nhãn thì đọc video HD theo
# bt709 -> da và nền ngả vàng so với ảnh "Xem thử". Đổi thật điểm ảnh sang bt709 rồi ghi đủ nhãn. MAU_HD = đoạn lọc cuối, NHAN_HD = tham số xuất.
MAU_HD = "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709"
NHAN_HD = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
