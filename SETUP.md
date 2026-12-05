# Cài đặt ứng dụng Dựng video Anh Đức (Windows)

Bản độc lập: mở bằng biểu tượng Desktop, AI gọi qua CLI. Cách dùng hằng ngày: `HUONG-DAN-SU-DUNG.md`.

## 1. Phần mềm cần có

| Thứ | Ghi chú |
|---|---|
| ffmpeg bản **full** (gyan.dev "full_build") | cần libass (phụ đề), zscale (đổi màu HDR iPhone), libx264. `winget install Gyan.FFmpeg` |
| Python 3.10+ (đã chạy thật trên 3.12) | `pip install -r requirements.txt` |
| Node.js 18+ | render thẻ chữ bằng Remotion: vào thư mục `remotion` chạy `npm install` |
| Git for Windows | CLI Claude chạy lệnh qua Git Bash |
| Card NVIDIA + driver (tuỳ chọn) | nhận giọng nhanh; không có thì chạy CPU, chậm hơn nhiều |
| pywebview, gdown, google-api-python-client, google-auth-oauthlib | cửa sổ ứng dụng, tải file Drive công khai, đăng nhập Google |

Card NVIDIA: cài thêm `pip install nvidia-cublas-cu12 nvidia-cudnn-cu12`. Dòng GTX 16xx tính float16 ra chữ rác nên ứng dụng
mặc định dùng `int8_float32`; đổi ở `cai-dat.json` → `"whisper": {"compute": "float16"}` nếu card đời mới.

## 2. AI (ít nhất một cái dùng được)

| AI | Cài | Đăng nhập |
|---|---|---|
| Claude | `npm install -g @anthropic-ai/claude-code` hoặc tiện ích Claude Code của VS Code | `claude auth login` |
| GPT | tiện ích ChatGPT/Codex của VS Code, hoặc `npm install -g @openai/codex` | `codex login` |
| Gemini | Antigravity CLI: `winget install Google.AntigravityCLI` (lệnh `agy`) | gõ `agy` rồi đăng nhập Google |

## 3. Kiểm tra máy

```powershell
python scripts\kiemtra.py remotion sfx-anhduc
```

```powershell
python scripts\nao.py kiem-tra
```

Lệnh đầu in từng mục ĐẠT / THIẾU; lệnh sau hỏi thử từng AI một câu và in lý do nếu chưa dùng được.

## 4. Biểu tượng Desktop

```powershell
python scripts\tao_loi_tat.py
```

## 5. Google (chỉ cần khi giao video lên Drive / ghi cảnh thiếu vào Sheet)

Xem `HUONG-DAN-GOOGLE.md`.

## 6. Ghi chú

- Phông phụ đề kiểu Anh Đức (Montserrat Black / ExtraBold) nằm sẵn trong `fonts/`, không cần cài vào Windows.
- Dữ liệu (lô, nhạc, bảng chữ kho cảnh, đăng nhập Google) ở `du-lieu/`; cài đặt riêng của máy ở `cai-dat.json`. Cả hai không lên GitHub.
- Đổi nơi để dữ liệu sang ổ khác: ghi `"du_lieu": "D:/dung-video"` vào `cai-dat.json` trước khi làm lô đầu tiên.
- `SKILL.md` là quy trình gốc (viết cho lúc còn điều khiển bằng chat trên máy Mac); ứng dụng làm đúng các bước đó qua `scripts/dieu_phoi.py`.
