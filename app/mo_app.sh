#!/bin/zsh
# Mở cửa sổ "Theo dõi video Anh Đức" — ~/Applications/Theo dõi video Anh Đức.app exec script này; Desktop + Dock chỉ là lối tắt tới app đó
# (.app thật KHÔNG được nằm trên Desktop: mở lại lần sau macOS chặn im lặng việc đọc ~/Desktop).
# python thay chỗ script trong cùng tiến trình nên Dock chỉ có một biểu tượng, không có cửa sổ Terminal. Dùng python của Ghép video Flow (có pywebview + thư viện Google).
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")" || exit 1
exec "$HOME/bachoiAI/GetLinktoText/venv/bin/python" app_gui.py > /tmp/theo_doi_anh_duc.log 2>&1
