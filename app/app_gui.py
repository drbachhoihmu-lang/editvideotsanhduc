# -*- coding: utf-8 -*-
"""Cửa sổ riêng cho Bảng theo dõi Anh Đức (pywebview nạp trang của app.py) — ứng dụng ~/Applications/Theo dõi video Anh Đức.app (lối tắt trên Desktop + Dock)
gọi mo_app.sh → file này. Server chạy ngay trong tiến trình này; đóng cửa sổ là tắt (việc dựng video của Claude không liên
quan, vẫn chạy). Đã có server ở cổng 8770 (mở lần hai) thì chỉ mở thêm cửa sổ.
"""
import os, sys, threading, urllib.request
import webview
import app

TIEU_DE = "Theo dõi video Anh Đức"


def main():
    url = "http://127.0.0.1:%d" % app.CONG
    try:
        urllib.request.urlopen(url + "/api/state", timeout=2).read()
    except OSError:
        httpd, url = app.make_server()
        threading.Thread(target=httpd.serve_forever, daemon=True, name="http").start()
    try:                                                   # Dock hiện tên app thay cho "Python"
        from AppKit import NSBundle
        info = NSBundle.mainBundle().localizedInfoDictionary() or NSBundle.mainBundle().infoDictionary()
        if info is not None:
            info["CFBundleName"] = TIEU_DE
    except Exception:                                      # noqa: BLE001 — chỉ là tên hiển thị
        pass
    webview.create_window(TIEU_DE, url=url, width=1240, height=800, min_size=(960, 620), background_color="#f3f4f6")
    webview.start(private_mode=False)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
