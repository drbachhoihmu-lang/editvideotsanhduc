# -*- coding: utf-8 -*-
"""Gõ một dòng chữ (rồi Enter) vào cửa sổ lệnh ẨN của một tiến trình khác:  python go_console.py <pid> <chữ>

Dùng cho đăng nhập Antigravity (agy): nó chỉ nhận mã đăng nhập Google khi mã được "gõ" vào cửa sổ lệnh của chính nó,
đưa qua ống (stdin) thì nó bỏ qua. Ứng dụng cho agy chạy trong một cửa sổ lệnh ẩn rồi gọi script này để gõ mã hộ người dùng.
Mã thoát: 0 = đã gõ, 2 = không vào được cửa sổ lệnh đó, 3 = gõ không trọn."""
import ctypes
import sys
from ctypes import wintypes


class _Phim(ctypes.Structure):
    _fields_ = [("bKeyDown", wintypes.BOOL), ("wRepeatCount", wintypes.WORD), ("wVirtualKeyCode", wintypes.WORD),
                ("wVirtualScanCode", wintypes.WORD), ("uChar", wintypes.WCHAR), ("dwControlKeyState", wintypes.DWORD)]


class _BanGhi(ctypes.Structure):
    _fields_ = [("EventType", wintypes.WORD), ("_dem", wintypes.WORD), ("Event", _Phim)]


def go(pid, chu):
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.FreeConsole()
    if not k.AttachConsole(int(pid)):
        return 2
    k.CreateFileW.restype = wintypes.HANDLE
    h = k.CreateFileW("CONIN$", 0xC0000000, 3, None, 3, 0, None)
    s = chu + "\r"
    bg = (_BanGhi * (2 * len(s)))()
    for i, c in enumerate(s):
        for j, nhan in enumerate((1, 0)):                    # mỗi ký tự: nhấn phím rồi nhả phím
            bg[2 * i + j].EventType = 1                      # KEY_EVENT
            bg[2 * i + j].Event = _Phim(nhan, 1, 0x0D if c == "\r" else 0, 0, c, 0)
    n = wintypes.DWORD()
    ok = k.WriteConsoleInputW(h, bg, len(bg), ctypes.byref(n))
    return 0 if ok and n.value == len(bg) else 3


if __name__ == "__main__":
    sys.exit(go(sys.argv[1], sys.argv[2]))
