# -*- coding: utf-8 -*-
"""Lấy hình biểu tượng nằm trong một file .exe ra file .ico (đủ mọi cỡ, giữ nguyên chất lượng) — KHÔNG chạy file .exe đó,
chỉ mở nó như một file dữ liệu để đọc phần tài nguyên hình.
Dùng: python lay_icon_exe.py <file.exe> <ra.ico>
"""
import ctypes, struct, sys
from ctypes import wintypes

k = ctypes.windll.kernel32
k.LoadLibraryExW.restype = wintypes.HMODULE
k.LoadLibraryExW.argtypes = [wintypes.LPCWSTR, wintypes.HANDLE, wintypes.DWORD]
k.FindResourceW.restype = wintypes.HRSRC
k.FindResourceW.argtypes = [wintypes.HMODULE, ctypes.c_void_p, ctypes.c_void_p]
k.LoadResource.restype = wintypes.HGLOBAL
k.LoadResource.argtypes = [wintypes.HMODULE, wintypes.HRSRC]
k.LockResource.restype = ctypes.c_void_p
k.LockResource.argtypes = [wintypes.HGLOBAL]
k.SizeofResource.restype = wintypes.DWORD
k.SizeofResource.argtypes = [wintypes.HMODULE, wintypes.HRSRC]
k.FreeLibrary.argtypes = [wintypes.HMODULE]
RT_ICON, RT_GROUP_ICON = 3, 14
ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMODULE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
k.EnumResourceNamesW.argtypes = [wintypes.HMODULE, ctypes.c_void_p, ENUM, ctypes.c_void_p]


def doc(h, loai, ten):
    r = k.FindResourceW(h, ten, loai)
    if not r:
        return b""
    return ctypes.string_at(k.LockResource(k.LoadResource(h, r)), k.SizeofResource(h, r))


def lay(exe, ra):
    h = k.LoadLibraryExW(exe, None, 0x2 | 0x20)             # LOAD_LIBRARY_AS_DATAFILE | AS_IMAGE_RESOURCE: chỉ đọc, không chạy mã
    if not h:
        sys.exit("Không mở được %s" % exe)
    nhom = []
    k.EnumResourceNamesW(h, RT_GROUP_ICON, ENUM(lambda hm, lt, ten, lp: nhom.append(ten) or True), None)
    if not nhom:
        sys.exit("File này không có biểu tượng.")
    g = doc(h, RT_GROUP_ICON, nhom[0])                       # nhóm đầu tiên = biểu tượng chính của chương trình
    _, _, so = struct.unpack_from("<HHH", g, 0)
    muc, anh = [], []
    for i in range(so):
        w, hh, mau, _, planes, bpp, kich, idd = struct.unpack_from("<BBBBHHIH", g, 6 + 14 * i)
        d = doc(h, RT_ICON, idd)
        muc.append((w, hh, mau, planes, bpp, len(d))); anh.append(d)
    k.FreeLibrary(h)
    with open(ra, "wb") as f:
        f.write(struct.pack("<HHH", 0, 1, so))
        vi_tri = 6 + 16 * so
        for (w, hh, mau, planes, bpp, kich) in muc:
            f.write(struct.pack("<BBBBHHII", w, hh, mau, 0, planes, bpp, kich, vi_tri)); vi_tri += kich
        for d in anh:
            f.write(d)
    return [(w or 256, hh or 256, bpp) for (w, hh, mau, planes, bpp, kich) in muc]


if __name__ == "__main__":
    for c in lay(sys.argv[1], sys.argv[2]):
        print("  cỡ %dx%d, %d bit" % c)
    print("Đã ghi %s" % sys.argv[2])
