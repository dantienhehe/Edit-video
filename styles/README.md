# Phong cách hình ảnh (style packs)

Mỗi phong cách = ngữ pháp hình ảnh, **không chứa mã màu**. Màu luôn lấy từ brand kit; style chỉ trỏ vào vai màu bằng `$<vai>` (ví dụ `$bg_warm`).
Dùng: `style: <tên>` trong project.yaml hoặc trong recipe. Thứ tự ghi đè: style < recipe < project.yaml.

| Style | Hợp với | Cảnh chủ đạo |
|---|---|---|
| grid-academic | Học thuật, NCKH, cấu trúc văn bản | SectionCard, SixToThree, AbstractPart, FindingsMap, CheckChain |
| paper-explainer | Giải thích kinh tế/tài chính, số liệu | Bars, Donut, Lines, TermEquation, QuoteCard, ImageCallout |
| stickman | Kể chuyện, tình huống, mẹo học | StickScene (nhân vật que + đạo cụ + thoại) |
| kinetic-short | Video dọc ngắn, quảng cáo | KineticTitle, StatReveal, IconCards, MascotSay |
| visual-math ★ | Giải thích toán/tài chính/khái niệm thuần hình ảnh, không người (học từ dạng video Visual Math) | Manim `templates/manim/visual_math.py` |
| talkinghead-big4 ★ | Footage người nói dạng hỏi–đáp (học từ video anh Kiên; hồ sơ `styles/talkinghead-big4/`) | reel: behind, question, chips, image, logos |
| uni-giai-dap | Mascot Uni thật tự diễn ẩn dụ của kiến thức, nét mặt lố, chữ bật truyện tranh (docs/UNI.md) | UniScene · giọng `nu-saigon` |
| myth-buster | Dọc "Hiểu lầm vs Sự thật", ngắt nhịp mạnh | KineticTitle (slam), MascotSay, IconCards, CheckChain |
| mascot-tinh-huong ★ | Nhân vật hoạt hình đầu to diễn từng câu trên phông nền thật làm mờ, nhãn giấy bật theo từ khoá, vạch tiến độ 4 cách. | StickScene, MascotSay, IconCards, SectionCard · giọng `nam-ke-chuyen` |
| giong-ke-canh-tinh ★ | Chỉ giọng kể và cảnh thiên nhiên quay chậm, phụ đề nhỏ 2 dòng tô từng từ; toàn bộ sức hút nằm ở kịch bản. | KineticTitle, EndCard · giọng `nam-tinh-bo` |
| collage-tap-chi ★ | Ảnh cắt viền trắng, nền tia hoặc giấy, nhãn băng dính nghiêng, đạo cụ theo chủ đề; đổi khung mỗi 2-3 giây, xen clip gốc. | KineticTitle, ImageCallout, IconCards, QuoteCard · giọng `nam-binh-luan` |
| thay-giao-so-sanh ★ | Một mascot thầy giáo cầm que chỉ, hai vật thể A và B phía trên; đang nói vế nào thì vế đó sáng màu, vế kia tối đi. | MascotSay, IconCards, EndCard · giọng `nam-giang-bai` |
| phim-hoat-hinh-doi-di-lam ★ | Truyện ngắn ngôi "bạn", nhân vật phẳng viền đậm diễn trong các phòng dùng lại, xen thẻ giấy tờ, tin nhắn, bảng tiền; đổi cảnh khoảng 2,3 giây, kết bằng cú lật. | StickScene, IconCards, StatReveal, EndCard (cần thêm RoomScene) · giọng `nam-tinh-bo` |


## Phong cách học từ video tham khảo
Tạo bằng skill `style-learn` (trường `source`, `learned`, `pacing`, `needs`). Trang studio đọc thêm danh sách từ database `styles` (đánh dấu ★).
