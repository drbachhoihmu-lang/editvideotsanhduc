# Cài đặt ứng dụng Dựng video Anh Đức (Windows và Mac)

Một bộ code chạy cho cả hai: `scripts/may.py` tự nhận máy đang chạy. Mục 1–6 viết theo Windows; máy Mac xem thêm mục 7.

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

## 7. Máy Mac (chip Apple)

Cần Homebrew, `uv`, Node.js 18+ và ffmpeg bản có libass + zscale (thiếu thì lệnh kiểm tra ở dưới báo). Mở Terminal ở thư mục gốc:

```bash
uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -r requirements.txt
```

```bash
cd remotion && npm install
```

Nghe giọng bằng chip đồ hoạ Apple (nhanh, nhẹ CPU; không cài thì tự chạy CPU). Để riêng vì thư viện này đòi phiên bản khác với phần còn lại:

```bash
uv venv -p 3.11 du-lieu/.venv-mlx && uv pip install -p du-lieu/.venv-mlx/bin/python mlx-whisper
```

Kiểm tra máy, rồi mở ứng dụng:

```bash
.venv/bin/python scripts/kiemtra.py remotion sfx-anhduc
```

```bash
zsh app/mo_app.sh
```

Khác Windows: nén video trung gian bằng chip Apple thay card NVIDIA, phụ đề kiểu cũ dùng phông Be Vietnam Pro Black (cài vào máy) thay Segoe UI Black.
