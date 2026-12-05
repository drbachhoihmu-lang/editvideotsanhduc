# -*- coding: utf-8 -*-
"""Nhận ra ĐOẠN LÀM MẪU trong lời nói (người dùng 30/11/2026: video có người nói tự làm động tác xoa tay, xoa bụng, bấm huyệt…
thì không được để cảnh minh hoạ che mất động tác). Chỉ dựa vào LỜI (đo cử động trên hình đã thử 30/11/2026: người nói khua tay
liên tục nên không tách được đoạn làm mẫu). So trên chữ CÓ DẤU, viết thường (bỏ dấu thì "ăn" thành "ấn", "đấy" thành "day").
Ba dấu hiệu:
  A. chỉ trỏ / bảo nhìn: "như thế này", "như này", "làm theo", "nhìn đây", "các bạn nhìn"…
  B. bảo người xem làm thao tác LÊN CƠ THỂ: (hãy / mình / chúng ta / cô bác / anh chị …) + động tác (xoa, xát, bóp, bấm, ấn, day,
     vuốt, đặt, co duỗi, vươn, xoay, nghiêng, gập, ưỡn, ngửa, nhấn, gõ, vỗ, kéo giãn…) + trong vài chữ sau có BỘ PHẬN CƠ THỂ
     ("đặt tay lên bụng", "xoa khép hai lòng bàn tay", "co duỗi các khớp") — "hãy xoa bóp" chung chung thì không tính.
  B'. chỉ vào bộ phận: "<bộ phận> này" (cổ tay này, bàn chân này…)
  C. nhịp tập: "hít vào", "thở ra", "hít sâu", "nín thở", "giữ … giây", "lặp lại … lần"
Thử 30/11/2026 trên 33 khe của 7 video: chặn đúng 3 khe che động tác của MVI_3935, không chặn nhầm khe nào khác.
Dùng: lam_mau.tim(chu) → cụm chữ khớp hoặc "" ; nop_bt.py chặn khe cảnh minh hoạ có lời như vậy trong 8 giây của khe.
"""
import re
import unicodedata

_BO_PHAN = (r"tay|bàn tay|lòng bàn tay|ngón tay|ngón|cổ tay|chân|bàn chân|cổ chân|vai|cổ|gáy|bụng|rốn|lưng|đầu|da đầu|trán|thái dương|"
            r"mắt|tai|mũi|eo|hông|gối|đầu gối|khuỷu tay|huyệt|khớp|ngực|cằm|má|tóc|người|mình")
_A = r"như (thế|vậy) (này|nè)|như này|làm theo|nhìn (đây|này|vào đây)|các (bạn|bác) nhìn|mình làm (như|thế)"
_VERB = (r"xoa|xát|bóp|bấm|ấn|day|vuốt|đặt|co duỗi|duỗi|vươn|xoay|nghiêng|gập|ưỡn|ngửa|nhấn|ép|gõ|vỗ|kéo giãn|lắc|chắp|nắm|xoè|xòe|"
         r"siết|giơ|nâng|hạ|khép|úp|ngả|cúi|vặn")
_B = r"\b(hãy|mình|chúng ta|cô bác|cô chú|anh chị|bà con|các bạn)\b(?:\s+\S+){0,3}?\s+\b(%s)\b(?:\s+\S+){0,4}?\s+\b(%s)\b" % (_VERB, _BO_PHAN)
_B2 = r"\b(%s) này\b" % _BO_PHAN.replace("|mình", "").replace("|người", "")
_C = r"hít vào|thở ra|hít sâu|nín thở|giữ (trong |nguyên )?(\S+ ){0,2}giây|lặp lại (\S+ ){0,2}lần"
_MAU = re.compile("(%s)|(%s)|(%s)|(%s)" % (_A, _B, _B2, _C))


def _chuan(chu):
    s = unicodedata.normalize("NFC", chu).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


def tim(chu):
    """Cụm chữ cho thấy đang làm mẫu / hướng dẫn thao tác lên cơ thể, hoặc "" nếu không có."""
    m = _MAU.search(" " + _chuan(chu) + " ")
    return m.group(0).strip() if m else ""


def kiem_khe(words, src_a, dai=8.0):
    """words = [{"w","s","e"}] (giây gốc). → cụm làm mẫu trong 8 giây của khe, hoặc ""."""
    return tim(" ".join(w["w"] for w in words if src_a <= w["s"] < src_a + dai))
