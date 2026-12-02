# Phong cách hình ảnh (style packs)

Mỗi phong cách = ngữ pháp hình ảnh, **không chứa mã màu**. Màu luôn lấy từ brand kit; style chỉ trỏ vào vai màu bằng `$<vai>` (ví dụ `$bg_warm`).
Dùng: `style: <tên>` trong project.yaml hoặc trong recipe. Thứ tự ghi đè: style < recipe < project.yaml.

| Style | Hợp với | Cảnh chủ đạo |
|---|---|---|
| grid-academic | Học thuật, NCKH, cấu trúc văn bản | SectionCard, SixToThree, AbstractPart, FindingsMap, CheckChain |
| paper-explainer | Giải thích kinh tế/tài chính, số liệu | Bars, Donut, Lines, TermEquation, QuoteCard, ImageCallout |
| stickman | Kể chuyện, tình huống, mẹo học | StickScene (nhân vật que + đạo cụ + thoại) |
| kinetic-short | Video dọc ngắn, quảng cáo | KineticTitle, StatReveal, IconCards, MascotSay |
