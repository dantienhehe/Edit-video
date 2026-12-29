# Ngữ cảnh dự án (đọc khi mở chat mới)

Mọi chat làm video đều bắt đầu từ repo này, không cần đọc lại chat cũ. File này gom các quyết định và sở thích đã chốt.

## Mục tiêu
- Xây **công cụ dùng lâu dài**, không phải edit từng video bằng tay trong chat. Nhân sự gửi phiếu trên trang studio, Claude dựng.
- Chạy được **từ bất kỳ máy nào** (đăng nhập claude.ai là làm được), không phụ thuộc laptop riêng. Footage lấy từ link Drive.
- Có **Bàn dựng** (sửa tay kiểu CapCut) cho chỉnh nhỏ, không cần prompt. Gợi ý edit kiểu editor chuyên nghiệp: `docs/EDITOR.md`.
- Chat dài tốn token: mỗi phiếu/việc mở **chat mới** trong Project "Edit video", lệnh điền sẵn từ nút trên trang studio.

## Hệ thống
| Thành phần | Ở đâu |
|---|---|
| Mã nguồn, brand kit, công thức, phong cách | GitHub `dantienhehe/Edit-video` (đọc `CLAUDE.md` trước) |
| Studio "Marketing ngủ sớm" (form, Bàn dựng, hàng chờ, thư viện) | artifact https://claude.ai/artifact/FargD7S8XKNENED1cmt3EY · slug `761a197e-26d1-459d-b542-ba1197bfeff1` (db: `jobs`, `projects`, `library`, `styles`, `meta`) |
| Sổ dự án | https://claude.ai/artifact/UKV5gkmtogrQ6AUFjQqXQy |
| Video đã dựng | Drive "Marketing ngủ sớm/Đã dựng" `1PckOHuwDbQSdSStoQLyNWzYQmRM3HCH7`, dự án `17DHbDZEPGQQP8KGoxgSIaiuMhJrsf4AJ` |
| Lịch tự động | scheduled task "Marketing ngủ sớm – xử lý hàng chờ ban đêm" (mỗi giờ 1h–7h, giờ Asia/Shanghai) |
| Project Claude | "Edit video" https://claude.ai/project/01a23d05-5657-7694-9513-dbd174906b44 |

## Thương hiệu
- UniGroup và các thương hiệu con (UniTutor, UniWrite, UniConnect, UniNetwork): **chỉ màu brand kit** (Fire Brick #B7192F, Neon Pink #F60354,
  Yellow #FF9101, Blue #316DD3, các tint, trắng), font Montserrat, logo của thương hiệu được nhắc tới, mascot cô bé tóc cam (6 tư thế). `brands/unigroup`.
- Nhiều thương hiệu khác sẽ được thêm sau (brand kit mới: skill `brand-intake`).

## Giọng đọc (đã duyệt)
- Mặc định **Nam Sài Gòn** (Gemini "Nam 2"): miền Nam, nhấn nhá nhẹ, hơi nhanh, có từ đệm tự nhiên (á, nè, nha, zị đó). Không đọc kiểu phát thanh viên/"Google dịch".
- Thêm: Nữ Sài Gòn, Nữ Bắc. Duyệt 29/12/2026: Nam kể chuyện, Nam Bắc tỉnh bơ, Nam Sài Gòn bình luận, Nam giảng bài (`voices/README.md`). Giọng phải chuyên nghiệp vì video dùng cho công việc. ElevenLabs bị đánh giá đắt; ưu tiên Gemini TTS.

## Phong cách
- Video giải thích tham khảo "Giải thích đơn giản Nobel Kinh tế 2026" (kênh quynhrinko): kể chuyện, minh hoạ bằng hình chứ không chỉ chữ,
  chuyển cảnh và chuyển động máy đa dạng. Không thích kiểu liệt kê khô.
- Quan tâm stickman và các kiểu hoạt hình khác. Ảnh AI: Higgsfield / Gemini.

## Xem trước rồi mới xuất (12/2026)
- Mặc định mỗi phiếu dựng **bản xem trước 720p** trước (`vagent.preview make`), giao trong trang, phiếu "Chờ duyệt xem trước". Người duyệt (hoặc sếp, qua "Chép link gửi người duyệt") xem và **ghim góp ý theo mốc giây**; gom nhiều ghim một lần gửi.
- Claude không soi khung hình bản xem trước (người xem bằng mắt) → ít token; góp ý gắn cảnh → chỉ dựng lại cảnh đó.
- Duyệt xong mới render bản cuối **một lần**, chọn chất lượng: 720p (nháp, gửi duyệt nhanh) · 1080p (mặc định, đăng MXH/quảng cáo) · 4K (chỉ khi cần, lâu và nặng).

## Giao video & lưu trữ
- Mỗi video một thư mục dự án (`MNS-xxx`: xuất bản + source + README) để sửa sau không phải dựng lại từ đầu; có Sổ dự án.
- Tải file về máy người dùng rất chậm → video giao thẳng từ cloud: các mảnh lưu trong trang studio (nút "Tải video") và/hoặc Drive.
- Đã mở domain tải Drive trong cài đặt mạng của Claude để lấy footage nặng từ link Drive (link cần để "Bất kỳ ai có đường liên kết").

## Giao diện studio (đã chốt)
- 5 tab: Tạo video · Bàn dựng · Hàng chờ · Thư viện · Hướng dẫn. Form gọn, nhóm lựa chọn tối đa 2 dòng + "Xem thêm". Không có ô "Người nhận".
- Nút "Edit ngay" (gấp) mở chat mới kèm lệnh sẵn. Thư viện tư liệu chung: nhạc nền, meme/sticker, ảnh minh hoạ (team tự tải lên + nguồn có giấy phép).

## Tạm gác (sẽ nhắn sau)
- Brand 86HSK (trung tâm tiếng Trung, màu đỏ; video KOC có kịch bản trong sheet brief), dựng lại video anh Kiên (MNS-003) bằng `vagent.reel`, giọng nam miền Bắc.
