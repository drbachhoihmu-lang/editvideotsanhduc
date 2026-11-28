# -*- coding: utf-8 -*-
"""Ngắt dòng tiếng Việt cho chữ trên màn hình.

- Cân độ dài hai dòng cho đều, không để một chữ lẻ rơi xuống dòng cuối.
- Không kết thúc dòng bằng nửa đầu của một từ ghép (ví dụ "huyết" của "huyết áp").
- Tự chọn cỡ chữ để giữ tối đa 2 dòng.
"""
import itertools, unicodedata

# nửa đầu của từ ghép hoặc từ chức năng -> không nên đứng cuối dòng
BINDERS = set("""có sẽ đã đang vẫn cũng rất không chưa phải nên cần được bị
là thì mà và với của cho để khi nếu dù vì do trong ngoài trên dưới theo
một những các này kia đó mỗi cả mọi tất hay hoặc nhưng còn chỉ vừa mới
cơ tương bình huyết mạch tuần điều tái chẩn đột thói sai con thước cảm
nguy hiệu tác thần triệu phương mục kiểm tiểu định tình trạng thăng cầu
gập duỗi chấn dấu khớp vận chức khả hoạt biên sức bàn cổ quãng phản
chuỗi ánh chuyên nhiệm nỗi bóng giới lập hỗ méo chóng thị đầu bắt kế
liều đánh loại cấp khẩn nghiêm tổn bối hoàn lạo trơn dựng yên giày lối
tốc ổn mốc phẳng biến sưng hệ gợi sinh mô phổ quy kết tưởng đôi bảo
nhịp hụt trụ vịn thiếu tắc xuất tăng giảm ngưng aspirin thuốc bác dược
tự ăn uống đo tim thay dạ xương mỡ nhồi tế hạ sốt viêm nhiều ít máu
trào thực ung tiêu nóng lồng barrett ợ đau dịch vi hơi âm nuốt dân phác phục cá lâu mạn trực kê đúng bệnh gần cam chất quan đơn""".split())

NARROW = set("iíìỉĩịlIÍÌỈĨỊ1.,;:!|'\"()[]jrt ")
WIDE = set("MWmwĐĂÂÔƠƯÊmwGQO0@%&")


def text_px(s, font_px):
    """Ước lượng bề ngang chuỗi chữ in hoa, theo cỡ chữ."""
    w = 0.0
    for ch in s:
        base = unicodedata.normalize("NFD", ch)[0]
        if ch == " ":
            w += 0.26
        elif base in NARROW or ch in NARROW:
            w += 0.36
        elif base in WIDE or ch in WIDE:
            w += 0.74
        else:
            w += 0.575
    return w * font_px


def _split_two(words, font_px):
    """Chia 2 dòng sao cho đều nhau nhất, ưu tiên không cắt từ ghép."""
    best, best_score = None, None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        wa, wb = text_px(a, font_px), text_px(b, font_px)
        score = abs(wa - wb)
        last = words[i - 1].lower().strip(",.!?:;\"'")
        if last in BINDERS:
            score += 420          # phạt nặng: đừng kết dòng ở nửa đầu từ ghép
        if len(words[i:]) == 1 and len(words) > 3:
            score += 260          # đừng để một chữ lẻ ở dòng dưới
        if a.rstrip()[-1:] in ",:;":
            score -= 250          # ngắt ngay sau dấu phẩy, dấu hai chấm thì dễ đọc
        if best_score is None or score < best_score:
            best, best_score = (a, b), score
    return list(best) if best else [" ".join(words)]


def wrap(text, max_px, font_px, max_lines=2):
    """Trả về danh sách dòng."""
    words = text.split()
    if len(words) < 2 or text_px(text, font_px) <= max_px:
        return [text]
    lines = _split_two(words, font_px)
    if max(text_px(l, font_px) for l in lines) <= max_px or max_lines <= 2:
        return lines
    # cần 3 dòng: chia đôi dòng dài hơn
    out = []
    for l in lines:
        if text_px(l, font_px) > max_px and len(l.split()) > 1:
            out += _split_two(l.split(), font_px)
        else:
            out.append(l)
    return out


def balance(text, max_px, font_px, max_lines=3):
    """Ít dòng nhất mà mọi dòng vừa max_px, các dòng dài đều nhau (thẻ tiêu đề 3 dòng).
    wrap() chia đôi rồi chia đôi tiếp nên 3 dòng có thể thành 4; hàm này thử mọi cách cắt."""
    words = text.split()
    kmax = min(max_lines, len(words))
    # vong cuoi (k = kmax, khong gioi han be ngang): cau qua dai -> van 3 dong deu, the tu thu co chu
    for k, limit in [(k, max_px) for k in range(1, kmax + 1)] + [(kmax, float("inf"))]:
        best, best_score = None, None
        for cut in itertools.combinations(range(1, len(words)), k - 1):
            idx = (0,) + cut + (len(words),)
            lines = [" ".join(words[idx[j]:idx[j + 1]]) for j in range(k)]
            ws = [text_px(l, font_px) for l in lines]
            if max(ws) > limit:
                continue
            score = max(ws) - min(ws)
            for j in range(1, k):
                if words[idx[j] - 1].lower().strip(",.!?:;\"'") in BINDERS:
                    score += 420          # đừng kết dòng ở nửa đầu từ ghép
            if best_score is None or score < best_score:
                best, best_score = lines, score
        if best:
            return best
    return [text]


def fit(text, max_px, sizes=(58, 54, 50, 46, 42), max_lines=2):
    """Chọn cỡ chữ lớn nhất mà vẫn nằm trong 2 dòng, trả về (lines, font_px)."""
    for fp in sizes:
        lines = wrap(text, max_px, fp, max_lines=max_lines)
        if len(lines) <= max_lines and max(text_px(l, fp) for l in lines) <= max_px:
            return lines, fp
    fp = sizes[-1]
    return wrap(text, max_px, fp, max_lines=max_lines + 1), fp
