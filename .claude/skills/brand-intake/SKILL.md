---
name: brand-intake
description: Nạp một thương hiệu mới (hoặc thương hiệu con) vào studio từ brand guideline (PDF/ảnh), logo, mascot — tạo brands/<key>/brand.yaml, cắt logo/mascot nền trong suốt, font, rồi dựng video thử để duyệt. Dùng khi người dùng gửi bộ nhận diện hoặc nói "thêm thương hiệu".
---
# Brand intake
1. **Đọc guideline**: mã màu (HEX chính xác, chính + tint), font (tên, độ đậm), logo (các biến thể), mascot/nhân vật, key visual, quy tắc nên/không nên. Không đoán màu từ ảnh nén nếu guideline có mã — dùng mã.
2. **Cấu trúc**: thương hiệu con của một họ đã có → chỉ thêm vào `sub_brands` (logo, accent, aliases, voice nếu khác). Họ mới → `brands/<key>/brand.yaml` (mẫu: brands/unigroup/brand.yaml), có thể `extends: <họ khác>` nếu dùng chung phần lớn.
3. **Theme = vai màu** (bg, bg_alt, paper, fg, muted, accent, accent2, accent3, highlight, series, grid_line, bg_warm, bg_warm_alt) — mọi template chỉ đọc vai, nên đặt đủ vai.
4. **Tài sản**:
   - Logo trên nền trắng → chuyển trắng thành trong suốt (xem cách làm trong lịch sử repo: alpha theo độ "xa trắng").
   - Mascot vẽ (sticker) → `python3 -m vagent.cutout in.png out.png [--no-bottom]` (giữ áo trắng); kiểm tra trên nền màu, tư thế cắt cụt đáy cần `--no-bottom`.
   - Ảnh người → `rembg i -m u2net_human_seg in.jpg out.png`.
   - Font .ttf vào `brands/<key>/fonts/` (kiểm tra đủ dấu tiếng Việt: ổ ữ ặ đ ư ơ). Thiếu font → tìm trên google/fonts (GitHub) bản OFL.
5. **Giọng & phát âm**: `voice` mặc định của thương hiệu; `pronunciations` cho tên thương hiệu, viết tắt.
6. **Kiểm tra**: tạo dự án thử 3 cảnh (SectionCard + IconCards + EndCard) với brand mới, build nháp, xem contact sheet. `b.check_colors` không được báo màu lạ.
7. Commit `brands/<key>/` + cập nhật bảng trong brands/README.md.
