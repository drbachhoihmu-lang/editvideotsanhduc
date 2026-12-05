# -*- coding: utf-8 -*-
"""Tạo biểu tượng "Dựng video Anh Đức" (Windows) trỏ tới "Mo App Dung Video.pyw" ở hai chỗ:
  - Desktop
  - Start Menu (gõ "Dựng video" ở ô tìm của Windows là thấy; bấm chuột phải → Pin to taskbar / Ghim vào thanh tác vụ)
Chạy lại được nhiều lần (đè lối tắt cũ, lấy biểu tượng mới ở app/icon.ico).
Dùng: python tao_loi_tat.py
"""
import os, subprocess, sys
import may

if not may.WIN:
    sys.exit("Chỉ dùng trên Windows (macOS mở bằng app/mo_app.sh).")
TEN = "Dựng video Anh Đức.lnk"
pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
goc = os.path.normpath(may.GOC)
start = os.path.join(os.environ["APPDATA"], "Microsoft", "Windows", "Start Menu", "Programs")
for thu_muc in (os.path.normpath(may.DESKTOP), start):
    tam = os.path.join(thu_muc, "Dung video Anh Duc.lnk")   # WScript.Shell không lưu được tên file có dấu → tạo tên không dấu rồi đổi tên
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';$s.Arguments='\"%s\"';"
          "$s.WorkingDirectory='%s';$s.IconLocation='%s,0';$s.Description='Dung video Thac si Anh Duc';$s.Save()"
          % (tam, pyw, os.path.join(goc, "Mo App Dung Video.pyw"), goc, os.path.join(goc, "app", "icon.ico")))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, creationflags=may.KHONG_CUA_SO)
    os.replace(tam, os.path.join(thu_muc, TEN))
    print("Đã tạo: %s" % os.path.join(thu_muc, TEN))
subprocess.run(["ie4uinit.exe", "-show"], capture_output=True, creationflags=may.KHONG_CUA_SO)   # nhắc Windows vẽ lại biểu tượng (bộ đệm icon)
