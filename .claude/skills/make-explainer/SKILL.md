---
name: make-explainer
description: Dựng video giải thích kiến thức / video bài giảng từ một chủ đề, dàn ý, slide hoặc tài liệu (16:9 hoặc dọc). Dùng khi người dùng muốn "làm video giải thích", "video bài giảng", "explainer", "video dạy học" mà chưa có footage quay sẵn.
---
# Dựng video giải thích / bài giảng

1. **Brief** (hỏi nếu thiếu, tối đa 3 câu): người xem & mục tiêu, độ dài, tỉ lệ khung, giọng nam/nữ hay file ghi âm.
2. **Đọc tài liệu nguồn** (PDF/slide/docx nếu có) → rút 3–6 ý chính. Mỗi ý = 1 cảnh.
3. **Kịch bản**: Hook (câu hỏi/số liệu gây tò mò, ≤ 8s) → Mục tiêu → Ý chính (mỗi ý: khái niệm → ví dụ) → Tóm tắt → CTA. 150–170 từ/phút. Câu ngắn, văn nói, đọc thành tiếng thấy tự nhiên. Số viết bằng chữ trong `narration` ("mười phần trăm") để TTS đọc đúng.
4. **Chọn cảnh** cho từng ý (bảng trong CLAUDE.md). Ưu tiên đa dạng: không quá 2 cảnh `Bullets` liền nhau; xen `Process`, `BarChart_`, `Compare`, `StatReveal`, ảnh minh hoạ.
5. Copy `templates/projects/lecture_16x9.yaml` → `projects/<slug>/project.yaml`, điền nội dung.
6. **Nháp**: `VAGENT_TTS=espeak VAGENT_MANIM_Q=l python -m vagent.build projects/<slug>/project.yaml`. Xem contact sheet; sửa chữ tràn, cảnh trống quá lâu.
7. **Render thật** bỏ hai biến môi trường. Sửa cảnh lẻ bằng `--only <id>`.
8. **QC** theo CLAUDE.md, giao `.mp4` + `.srt`.

Cần hình phức tạp hơn kit (đồ thị hàm, hình học, mô phỏng): viết class Manim riêng trong `projects/<slug>/scenes.py`, kế thừa `Base` từ `templates/manim/lecture_kit.py` (dùng `self.hold()` ở cuối), gọi bằng `type: manim, params: {file: scenes.py, scene: TênClass}`.
Cần motion graphics mới: thêm composition vào `templates/remotion/src/` (đọc skill `remotion:remotion-best-practices` trước), đăng ký trong `Root.tsx` với `calculateMetadata`.
