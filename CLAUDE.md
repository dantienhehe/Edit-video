# Video Agent — hướng dẫn cho Claude

Repo này biến Claude thành một **agent dựng video**: video giải thích kiến thức, video giảng bài, motion graphics, hoạt hình, và chỉnh sửa footage có sẵn. Ngôn ngữ mặc định: **tiếng Việt**.

## Quy trình chuẩn (luôn theo thứ tự)

1. **Brief** — hỏi tối đa 3 điều nếu thiếu: mục tiêu & người xem, độ dài, tỉ lệ khung hình (16:9 / 9:16 / 1:1 / 4:5), giọng đọc (AI hay file ghi âm), có footage/ảnh/logo sẵn không.
2. **Kịch bản** — viết lời dẫn theo từng cảnh. Tốc độ đọc tiếng Việt ≈ 2,5–3 từ/giây → 1 phút ≈ 150–170 từ. Mỗi cảnh 1 ý, 5–15 giây.
3. **Storyboard = `project.yaml`** — mỗi cảnh chọn `type` (bảng dưới). Copy từ `projects/demo/project.yaml` hoặc `templates/projects/*.yaml`.
4. **Nháp nhanh** — `VAGENT_TTS=espeak VAGENT_MANIM_Q=l python -m vagent.build <project.yaml>` → xem `output/*_contact.jpg` + vài frame (`python -m vagent.qc`). Sửa bố cục trước khi render thật.
5. **Render thật** — `python -m vagent.build <project.yaml>`. Sửa 1 cảnh: `--only s03` (các cảnh khác dùng lại).
6. **QC** — đọc dòng `DONE` (độ phân giải, LUFS ≈ -16, black_segments = 0), xem contact sheet, mở 2–3 frame ở khoảnh khắc nhiều chữ nhất. Kiểm tra dấu tiếng Việt, chữ tràn khung, phụ đề che nội dung.
7. **Giao** — file `output/<tên>.mp4` + `.srt`. Bản dọc cho TikTok: đổi `format: vertical` và render lại (không crop bản ngang).

## Chọn công cụ theo dạng video

| Cần | Dùng | `type` trong yaml |
|---|---|---|
| Tiêu đề, gạch đầu dòng, công thức, sơ đồ quy trình, biểu đồ cột, so sánh, trích dẫn | Manim lecture kit | `manim` + `scene: TitleCard/Bullets/Formula/Process/BarChart_/Compare/Quote` |
| Toán/khoa học động phức tạp (đồ thị hàm, hình học, biến đổi) | Viết Manim scene riêng | `manim` + `file: my_scene.py` + `scene: TênClass` |
| Chữ động kiểu kinetic typography, số liệu đếm, lower-third, motion graphics UI | Remotion | `remotion` + `composition: KineticTitle/StatReveal/LowerThird` |
| Motion graphics mới / phức tạp (React) | Remotion + skill `remotion:*` | thêm composition vào `templates/remotion/src/` |
| Ảnh minh hoạ có chuyển động Ken Burns | ffmpeg zoompan | `image` + `motion: zoom_in/zoom_out/pan_left/pan_right/none` |
| Footage có sẵn (quay giảng, screen record) | ffmpeg | `video` + `start`, `end`, `keep_audio: true` |
| Phim hoạt hình vẽ tay + nhạc tổng hợp | plugin `animation-studio` | (dự án riêng, ghép vào bằng `type: video`) |
| Làm sạch âm thanh, logo, lower third cho video quay người nói | plugin `video-cleanup` hoặc `python -m vagent.footage` | — |
| Xem/hiểu một video tham khảo (URL hoặc file) | skill `watch` / `watch-video` | — |
| Quảng cáo dọc kiểu hook số liệu | skill `vstep-ads-video-edit` | — |

## Chỉnh sửa footage có sẵn (`python -m vagent.footage ...`)
`cut-silence` (cắt khoảng lặng) · `trim` · `concat` · `clean-audio` (khử ồn + loudnorm) · `transcribe` (Whisper → .srt) · `burn-subs` · `scenes` (dò điểm cắt) · `vertical` (16:9 → 9:16 nền mờ) · `pip` (webcam góc màn hình) · `logo`.

Bài giảng quay sẵn thường theo thứ tự: `clean-audio` → `cut-silence` → `transcribe` → sửa .srt → `burn-subs` → `logo`.

## Quy tắc kỹ thuật (đừng phá)
- Mọi cảnh: cùng kích thước, **30 fps**, libx264 `-crf 18 -preset veryfast`, yuv420p → ghép bằng concat `-c copy`. Hàm `normalize_video` lo việc này.
- Thời lượng cảnh = độ dài giọng đọc + `lead` 0,35s + `tail` 0,6s, làm tròn theo frame. Visual phải dựng **theo** thời lượng đó (Manim đọc `VAGENT_DURATION`, Remotion nhận `durationInFrames`).
- Ghi file tạm có đuôi `.tmp.mp4`, đổi tên khi ffmpeg thoát 0.
- Âm thanh: nhạc nền tự duck dưới giọng (sidechain), tổng −16 LUFS, peak −1,5 dBTP. YouTube/Facebook đều ổn ở mức này.
- Font: **Be Vietnam Pro** (assets/fonts) cho mọi chữ, kể cả phụ đề. Không dùng font không có dấu tiếng Việt.
- Phụ đề: tối đa 8 từ/dòng; style `box` cho giảng bài, `tiktok` cho video dọc, `clean` cho phim.
- Chỉ dùng tài nguyên có giấy phép rõ ràng (xem `references/resources.md`). Không dùng nhạc/nhân vật có bản quyền.

## Môi trường
- Cài đặt trên máy: `bash setup/install.sh` (macOS/Linux) hoặc `setup/install.ps1` (Windows). Kiểm tra: `python -m vagent.doctor`.
- Giọng đọc: `edge` (miễn phí, cần internet) → tự lùi về `gtts` → `espeak` (offline, chỉ để nháp). OpenAI/ElevenLabs cần API key trong `.env`.
- Whisper tải model lần đầu (~500 MB cho `small`). Không có mạng → phụ đề canh thời gian theo độ dài chữ.
- Remotion cần Chrome headless: tự tải lần đầu, hoặc đặt `REMOTION_BROWSER=/đường/dẫn/chrome`.
