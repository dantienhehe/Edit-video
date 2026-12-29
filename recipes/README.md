# Công thức video (recipes)

Recipe = thương hiệu gợi ý + phong cách + cấu trúc cảnh + độ dài + CTA. Nhân viên chỉ cần nói tên recipe (hoặc để Claude đoán).
Tạo dự án mới: `python3 -m vagent.new <recipe> "<Tên video>" [--brand unigroup/uniwrite]` → `projects/<slug>/project.yaml` với khung cảnh sẵn,
Claude chỉ điền lời dẫn + props. Build sẽ từ chối chạy khi còn chữ `TODO`.

| Recipe | Thương hiệu mặc định | Style | Khung | Độ dài |
|---|---|---|---|---|
| nckh-60s | unigroup/uniwrite | grid-academic | 16:9 | 45–75 s |
| acca-tip-30s | unigroup/unitutor | kinetic-short | 9:16 | 20–40 s |
| explainer-long | (theo nội dung) | paper-explainer | 16:9 | 5–20 phút, chia chương |
| story-stickman | (theo nội dung) | stickman | 16:9 | 45–90 s |
| uni-giai-dap-40s | unigroup/uniwrite | uni-giai-dap | 9:16 | 30–45 s |
| concept-puzzle-60s | unigroup/uniwrite | grid-academic | 9:16 | 50–60 s |
| myth-fact-45s | unigroup (đổi sub-brand) | myth-buster | 9:16 | 35–50 s |
| worked-example | unigroup/unitutor | grid-academic | 16:9 / 9:16 | 60–150 s (bài giải nghĩ thành lời, bước cuối tự làm) |
| erroneous-example | unigroup/unitutor | myth-buster | 9:16 | 30–60 s (lời giải sai → sửa) |
| retrieval-quiz | unigroup | kinetic-short | 9:16 | 40–75 s (3 câu hỏi ôn) |
| visual-math | unigroup (đổi sub-brand) | visual-math | 16:9 | 1–10 phút, chia chương |
| top3-countdown-40s | unigroup (đổi sub-brand) | kinetic-short | 9:16 | 30–45 s |
