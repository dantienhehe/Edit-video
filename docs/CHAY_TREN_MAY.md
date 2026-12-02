# Chạy Video Agent trên máy (giọng đọc thật, miễn phí)

Môi trường đám mây của Claude không gọi được các dịch vụ giọng đọc, nên muốn có giọng tự nhiên thì dựng trên máy bạn.

## 1. Cài một lần (Windows)
1. Cài Git: https://git-scm.com/download/win
2. Mở **PowerShell (Run as Administrator)**:
   ```powershell
   git clone https://github.com/dantienhehe/Edit-video
   cd Edit-video
   powershell -ExecutionPolicy Bypass -File setup\install.ps1
   ```
3. Mở **Git Bash** trong thư mục `Edit-video` và chạy `bash setup/download_models.sh` (tải model phụ đề offline).
4. Tải soundfont `FluidR3_GM.sf2` (General MIDI, miễn phí) vào thư mục `models\` nếu muốn nhạc nền tự sinh.

## 2. Cách A — giọng Edge HoaiMy (miễn phí, tự động)
```powershell
.\.venv\Scripts\Activate.ps1
python -m vagent.build projects\abstract-uniwrite\project.yaml
```
Kết quả: `projects\abstract-uniwrite\output\abstract_250_tu_uniwrite.mp4` (+ `.srt`).
Giọng nam: đổi `name: vi-VN-NamMinhNeural`. Nhanh/chậm: `rate: "+10%"` / `"-10%"`.

## 3. Cách B — giọng GenMax / ElevenLabs (tạo trên web, miễn phí theo hạn mức của họ)
1. `python -m vagent.script projects\abstract-uniwrite\project.yaml` → mở `script_for_voice.txt`.
2. Trên https://genmax.io (hoặc elevenlabs.io): chọn **một** giọng tiếng Việt, dán từng đoạn `=== id ===`, tải về.
3. Lưu đúng tên: `projects\abstract-uniwrite\voice\hook.mp3`, `tip.mp3`, `map.mp3`, `q1.mp3`, `q2.mp3`, `q3.mp3`, `check.mp3`, `outro.mp3`.
4. Trong `project.yaml` đổi: `engine: files` và `dir: voice` → chạy lại lệnh build ở trên.
   Thời lượng từng cảnh, phụ đề, mascot nhún theo giọng đều tự khớp lại theo file mới.

## 4. Cách C — ElevenLabs API (chất lượng cao nhất, tự động)
`.env`: `ELEVENLABS_API_KEY=...` · `project.yaml`: `engine: eleven`, `eleven_voice: <voice_id>` · chạy build.
