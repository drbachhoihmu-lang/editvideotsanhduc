#!/bin/zsh
# macOS: mở cửa sổ "Dựng video Anh Đức" (Windows thì mở "Mo App Dung Video.pyw"). Dùng python của .venv ở thư mục gốc kho mã.
# python thay chỗ script trong cùng tiến trình nên Dock chỉ có một biểu tượng, không có cửa sổ Terminal.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")" || exit 1
exec "../.venv/bin/python" -X utf8 app_gui.py > /tmp/dung_video_anh_duc.log 2>&1
