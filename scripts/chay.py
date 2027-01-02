# -*- coding: utf-8 -*-
"""Chạy MỘT script của bộ công cụ cho một lô — lệnh duy nhất AI biên tập / xem lại cần nhớ, giống nhau trên mọi máy và mọi
loại cửa sổ lệnh (không cần đặt biến môi trường, không cần cú pháp bash):

  python chay.py <thư mục lô> <tên script> [tham số …]
  vd:  python chay.py E:/…/lo-2811/lo nghe_lai.py audio/v3.wav bt/tmp3/viec.json bt/tmp3/kq.jsonl
       python chay.py E:/…/lo-2811/lo tai_canh.py 187 299 TK279
       python chay.py E:/…/lo-2811/lo/bt/tmp3/sim va_tu.py 3 --thu          (chạy trên bản sao)

Đặt DSV_BATCH = thư mục lô, thư mục làm việc = thư mục lô (đường dẫn tương đối trong tham số tính từ đó), in ra bằng UTF-8.
Chỉ chạy script nằm trong thư mục scripts/ của bộ công cụ.
"""
import os, re, subprocess, sys
import may

HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 3 or not re.fullmatch(r"\w+\.py", sys.argv[2]) or not os.path.exists(os.path.join(HERE, sys.argv[2])):
    sys.exit(__doc__)
lo = os.path.abspath(sys.argv[1])
if not os.path.exists(lo + "/config.json"):
    sys.exit("Không thấy config.json trong %s" % lo)
py = may.PY_WHISPER if sys.argv[2] == "nghe_lai.py" else sys.executable   # Mac: nghe lại bằng GPU Apple nằm ở môi trường Python riêng
sys.exit(subprocess.call([py, os.path.join(HERE, sys.argv[2])] + sys.argv[3:], cwd=lo, env=dict(os.environ, DSV_BATCH=lo)))
