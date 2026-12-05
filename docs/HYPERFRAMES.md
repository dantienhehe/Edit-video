# Hiệu ứng HyperFrames trong studio

Trang studio có hai lớp:
- **31 hiệu ứng tuyển chọn**, có bản xem thử theo màu UniGroup (`studio/media/hf/<tên>.jpg|mp4`, danh sách `curated.json`), chia 5 nhóm: Chuyển cảnh · Chữ & phụ đề · Biểu đồ & số liệu · Giao diện & con trỏ · Khác.
- **Toàn bộ 448 khối** HyperFrames (`media/hf-registry.json`), nằm trong "Xem thêm", tên tiếng Anh, chưa có bản xem thử.

Phiếu ghi `adv.hf = [tên khối]` → Claude dựng khối đó (skill `hyperframes-registry`), render riêng rồi ghép `type: video`. Màu chỉ trong brand kit, font Montserrat.

## Làm lại hoặc thêm bản xem thử
```bash
node .claude/skills/ext-heygen-com-hyperframes/scripts/plugin-cli.mjs --cli-version 0.10.15 init /tmp/hf/p1
cp brands/unigroup/fonts/Montserrat-*.ttf /tmp/hf/p1/assets/
# thêm hoặc sửa mục trong CURATED của tools/hf_previews.py (nhóm, tên Việt, mô tả, biến, slot, thời lượng)
python3 -u tools/hf_previews.py /tmp/hf/p1          # bỏ qua mục đã có; --force để làm lại tất cả
```
Script tự `add` khối, đổi màu về brand, đổi chữ mẫu sang tiếng Việt (`TEXT_SWAP`), render 540×960 @15fps (~10 s/mục), xuất mp4 360×640 + jpg, ghi `curated.json`. Sau đó publish `index.html` + `media/hf/*` lên trang studio.

Đã loại vì lỗi render hoặc ra khung trống: flowchart, logo-sting, caption-emoji-pop, mk-progress-stat, caption-highlight, caption-pill-karaoke, hw-arrow, hw-callout-circle, hw-write-title, lt-color-block, bar-chart-race, và 9 khối "snippet" không có `data-composition-id`.
