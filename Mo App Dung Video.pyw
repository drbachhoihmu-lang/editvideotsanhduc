# -*- coding: utf-8 -*-
"""Bấm đúp để mở ứng dụng "Dựng video Anh Đức" trên Windows — không hiện cửa sổ đen.
Chạy app/app_gui.py bằng python.exe ở chế độ UTF-8 với cửa sổ lệnh ẩn; mọi tiến trình con (ffmpeg, AI…) thừa hưởng cửa sổ ẩn đó.
Lỗi khi mở ghi vào du-lieu/mo_app.log.
"""
import os, subprocess, sys

GOC = os.path.dirname(os.path.abspath(__file__))
py = os.path.join(os.path.dirname(sys.executable), "python.exe")
if not os.path.exists(py):
    py = sys.executable
os.makedirs(os.path.join(GOC, "du-lieu"), exist_ok=True)
log = open(os.path.join(GOC, "du-lieu", "mo_app.log"), "w", encoding="utf-8")
subprocess.Popen([py, "-X", "utf8", os.path.join(GOC, "app", "app_gui.py")], cwd=GOC, stdout=log, stderr=subprocess.STDOUT,
                 stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONUTF8="1"), creationflags=0x08000000)   # CREATE_NO_WINDOW
