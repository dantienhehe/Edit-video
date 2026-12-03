---
name: edit-lecture-footage
description: Biên tập video bài giảng / talking-head / screen recording đã quay sẵn — cắt khoảng lặng, lọc ồn, phụ đề, logo, intro/outro, xuất bản dọc. Dùng khi người dùng gửi file video quay sẵn cần edit.
---
# Biên tập footage bài giảng

**Video marketing từ footage người nói (KOC, phỏng vấn, tư vấn, CTA, quay dọc điện thoại):** dùng `python3 -m vagent.reel`
(cắt theo lời + bỏ câu nói lại, camera động, đồ hoạ thương hiệu neo theo lời nói, chữ sau người, phụ đề khớp từng từ, SFX, outro).
Hướng dẫn đầy đủ: `docs/REEL.md`. Thứ tự: `draft` → `transcript` (soát lời) → `sheet` (duyệt bố cục) → `build`.
Bài giảng dài chỉ cần sạch tiếng + phụ đề + logo: dùng `vagent.footage auto` như dưới.

**Nhanh nhất:** `python3 -m vagent.footage auto <file> <out_dir> --brand unigroup/<sub> [--vertical]` làm trọn bước 2–6 dưới đây trong một lệnh
(phụ đề dùng ASR tiếng Việt offline khi không có Whisper). Dự án có intro/outro/B-roll: `python3 -m vagent.new footage-edit "<tên>"`.

1. **Kiểm tra file**: `ffprobe` (độ phân giải, fps, thời lượng, có audio không). Xem nhanh nội dung bằng skill `watch` nếu cần hiểu video.
2. **Âm thanh**: `python -m vagent.footage clean-audio in.mp4 a.mp4` (khử ồn, EQ giọng, −16 LUFS). Ồn nặng/vang → dùng skill `video-cleanup:video-cleanup`.
3. **Cắt lặng**: `python -m vagent.footage cut-silence a.mp4 b.mp4 --margin 0.2`. Margin 0.3–0.4 cho giảng chậm, 0.1 cho nhịp nhanh.
4. **Cắt đoạn hỏng** theo yêu cầu: `trim`, rồi `concat`.
5. **Phụ đề**: `transcribe b.mp4 b.srt` → đọc .srt, sửa chính tả/thuật ngữ chuyên ngành → `burn-subs b.mp4 b.srt c.mp4 --style box`.
6. **Thương hiệu**: `logo c.mp4 logo.png d.mp4 --pos tr`; intro/outro: dùng `templates/projects/recorded_lecture.yaml` (cảnh `video` với `keep_audio: true`).
7. **Bản dọc** (clip ngắn cho TikTok): `trim` đoạn hay 30–60s → `vertical` → burn-subs `--style tiktok`.
8. **QC**: `python -m vagent.qc d.mp4` + xem contact sheet.
