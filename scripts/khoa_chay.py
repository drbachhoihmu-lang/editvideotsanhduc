# -*- coding: utf-8 -*-
"""Chạy một lệnh trong khi giữ khoá chung của máy:  python khoa_chay.py <tên khoá> -- <lệnh…>
Dùng cho việc nặng (làm đẹp hình, dựng video): nhiều video chạy song song nhưng mỗi lúc chỉ một việc nặng."""
import subprocess
import sys
import may

ten, lenh = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
with may.giu(ten):
    sys.exit(subprocess.run(lenh).returncode)
