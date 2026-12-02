# Brand kits

Mỗi thương hiệu là một thư mục `brands/<key>/` gồm:
- `brand.yaml`: bảng màu (**chỉ được dùng các màu này**), font, vai trò màu (`theme`), thương hiệu con + logo + alias để tự nhận diện, mascot, phát âm cho giọng AI, watermark.
- `logos/`, `mascot/`, `people/`: PNG đã tách nền (logo: nền trắng → trong suốt; mascot: `python -m vagent.cutout`; ảnh người: `rembg i -m u2net_human_seg`).
- `fonts/`: font thương hiệu (.ttf, cài tự động cho Manim; copy sang Remotion khi build).
- `raw/`: file gốc người dùng gửi.

Dùng trong `project.yaml`:
```yaml
brand: unigroup
sub_brand: uniwrite        # bỏ trống → tự nhận diện từ tiêu đề / lời dẫn (UniTutor, UniWrite, UniConnect, UniNetwork)
```
Tham số Remotion có thể viết tắt: `mascot: thinking` (tên tư thế), `photo: key_visual`, `contact: auto`.
Build sẽ cảnh báo nếu `project.yaml` chứa mã màu ngoài bảng màu.

## UniGroup (`brands/unigroup`)
Màu: Fire Brick #B7192F · Neon Pink #F60354 · Yellow #FF9101 · Blue #316DD3 · White, cùng các tint trong `brand.yaml`.
Font: Montserrat. Logo: UniGroup, UniTutor, UniWrite, UniConnect, UniNetwork. Mascot 6 tư thế. Key visual 1 ảnh.
