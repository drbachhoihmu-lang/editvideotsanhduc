# -*- coding: utf-8 -*-
"""Cửa sổ riêng của ứng dụng "Dựng video Anh Đức" (pywebview nạp trang của app.py) — mở bằng biểu tượng Desktop
(Windows: "Mo App Dung Video.pyw" ở thư mục gốc; macOS: mo_app.sh). Server chạy ngay trong tiến trình này; đóng cửa sổ là
tắt ứng dụng, còn các lô đang chạy (dieu_phoi.py, day_chuyen.py) là tiến trình riêng nên vẫn chạy tiếp.
Đã có server ở cổng 8770 (mở lần hai) thì chỉ mở thêm cửa sổ.
"""
import os, sys, threading, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import may  # noqa: E402,F401 — UTF-8 cho Windows
import webview  # noqa: E402
import app  # noqa: E402

TIEU_DE = "Dựng video Anh Đức"


def giua_man_hinh(u, h):
    """Đặt cửa sổ vào chính giữa vùng làm việc của màn hình (trừ thanh tác vụ); cửa sổ to hơn màn hình thì thu lại cho vừa."""
    import ctypes
    from ctypes import wintypes
    try:
        vung, cs = wintypes.RECT(), wintypes.RECT()
        u.SystemParametersInfoW(0x0030, 0, ctypes.byref(vung), 0)             # SPI_GETWORKAREA
        u.GetWindowRect(ctypes.c_void_p(h), ctypes.byref(cs))
        rong, cao = min(cs.right - cs.left, vung.right - vung.left), min(cs.bottom - cs.top, vung.bottom - vung.top)
        x = vung.left + (vung.right - vung.left - rong) // 2
        y = vung.top + (vung.bottom - vung.top - cao) // 2
        u.SetWindowPos(ctypes.c_void_p(h), None, x, y, rong, cao, 0x0004 | 0x0010)   # SWP_NOZORDER | SWP_NOACTIVATE
    except Exception:                                      # noqa: BLE001 — chỉ là vị trí cửa sổ
        pass


def bieu_tuong_windows(ico):
    """Windows: cho cửa sổ và ô trên thanh tác vụ mang biểu tượng của ứng dụng thay cho biểu tượng Python."""
    import ctypes, time
    u = ctypes.windll.user32
    u.FindWindowW.restype = ctypes.c_void_p; u.LoadImageW.restype = ctypes.c_void_p
    u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    for _ in range(40):                                    # chờ cửa sổ hiện (tối đa ~10 giây)
        h = u.FindWindowW(None, TIEU_DE)
        if h:
            giua_man_hinh(u, h)
            for loai, co in ((1, 256), (0, 32)):           # ICON_BIG, ICON_SMALL
                anh = u.LoadImageW(None, ico, 1, co, co, 0x10)   # IMAGE_ICON, LR_LOADFROMFILE
                if anh:
                    u.SendMessageW(h, 0x80, loai, anh)     # WM_SETICON
            return
        time.sleep(0.25)


def main():
    if may.WIN:                                            # ô riêng trên thanh tác vụ (không gộp chung với các chương trình Python khác)
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("HongHai.DungVideoAnhDuc")
        except Exception:                                  # noqa: BLE001
            pass
    url = "http://127.0.0.1:%d" % app.CONG
    try:
        urllib.request.urlopen(url + "/api/state", timeout=2).read()
    except OSError:
        httpd, url = app.make_server()
        threading.Thread(target=httpd.serve_forever, daemon=True, name="http").start()
    try:                                                   # macOS: Dock hiện tên app thay cho "Python"
        from AppKit import NSBundle
        info = NSBundle.mainBundle().localizedInfoDictionary() or NSBundle.mainBundle().infoDictionary()
        if info is not None:
            info["CFBundleName"] = TIEU_DE
    except Exception:                                      # noqa: BLE001 — chỉ là tên hiển thị
        pass
    app.CUA_SO = webview.create_window(TIEU_DE, url=url, width=1280, height=820, min_size=(980, 640), background_color="#f3f4f6")
    bieu_tuong = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
    if may.WIN and os.path.exists(bieu_tuong):
        threading.Thread(target=bieu_tuong_windows, args=(bieu_tuong,), daemon=True, name="icon").start()
    try:
        webview.start(private_mode=False, icon=bieu_tuong if os.path.exists(bieu_tuong) else None)
    except TypeError:                                      # pywebview cũ không có tham số icon
        webview.start(private_mode=False)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
