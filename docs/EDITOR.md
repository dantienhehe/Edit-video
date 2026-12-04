# Sổ tay editor — edit footage người nói cho hay

Dùng cho `vagent.reel suggest` (máy tự đề xuất), cho nút "Gợi ý như editor" trên Bàn dựng, và cho Claude khi soát kế hoạch.
Mục tiêu: người xem **không lướt qua** trong 3 giây đầu và **không thấy chán** ở giữa. Chỉ đồ hoạ những gì người nói nói.

## 1. Mở đầu (0–3 giây)
- Câu đầu phải là **hook**: câu hỏi, nỗi đau, con số, hoặc lời hứa. Nếu câu đầu trong footage yếu ("Xin chào các bạn, hôm nay…")
  thì cắt bỏ, đưa câu mạnh nhất lên đầu (clip `from:`) hoặc đặt **hook chữ** lên màn hình bằng ý chính của video.
- Hook chữ: ≤ 8 từ, viết hoa, màu nhấn, hiện ngay từ 0,1 s, giữ đến hết câu đầu.
- Không mở bằng logo, intro dài, hay khoảng lặng.

## 2. Nhịp
- **Mỗi 3–5 giây phải có một thay đổi thị giác**: đồ hoạ mới, punch-in, đổi góc (zoom xen kẽ ở chỗ cắt), chèn B-roll.
- Không quá **2 lớp đồ hoạ cùng lúc** (không tính logo góc và phụ đề). Các đồ hoạ cách nhau ≥ 1,2 s.
- Cắt sạch: bỏ ờ/ừm, khoảng lặng > 0,35 s, câu nói lại (giữ lần sau). Video marketing: không để người xem chờ.
- Độ dài: Reels/TikTok 20–60 s; mỗi câu hỏi phỏng vấn 15–30 s.

## 3. Đồ hoạ theo lời nói (máy tự nhận)
| Người nói nói… | Dùng | Ghi chú |
|---|---|---|
| Câu hỏi ("…không?", "tại sao", "làm sao", "bao nhiêu", "có nên") | `question` (thẻ #n) | phụ đề tự ẩn khi thẻ hiện |
| Con số, %, năm, điểm số, "4/4" | `stat` | số to màu nhấn + nhãn ngắn |
| Tên thương hiệu / từ khoá chính (lần đầu) | `behind` (chữ sau người) | ≤ 1 lần mỗi 15–20 s, chữ ≤ 7 ký tự là đẹp nhất |
| Liệt kê ("thứ nhất…", "một là…", 3 vế song song) | `chips` hoặc `checks` | mỗi vế ≤ 4 từ |
| Kêu gọi (inbox, nhắn tin, đăng ký, liên hệ, follow, comment) | `popup` màu nhấn + `flash` | đặt sát cuối video, kèm outro |
| Tên người nói (lần đầu xuất hiện) | `lower_third` | tên viết hoa + chức danh/thành tích |
| Logo công ty, trường, đối tác (Big4, ĐH…) | `logos` | hiện lần lượt, có tiêu đề |
| Nói về thứ nhìn thấy được (lớp học, tài liệu, CV, màn hình) | `video`/`image` (chia khung) | dùng footage/ảnh thật nếu có; không có thì để Claude/AI minh hoạ |
| Câu nhấn mạnh ("rất", "cực kỳ", "quan trọng nhất", "bí quyết") | `punch` | zoom giật vào mặt |
| Bước ngoặt câu chuyện ("nhưng", "thế mà", "bất ngờ là") | `flash` hoặc `leak` | dùng tiết chế |

## 4. Bố cục khung dọc 9:16
- Mặt người nói là vùng cấm: đồ hoạ né mặt (máy tự làm). Hook và thẻ đặt **trên đầu** hoặc **ngang ngực**.
- Phụ đề ở ~75% chiều cao, chữ ≤ 6 từ/dòng, tô màu từ khoá và từ đang nói.
- Chữ sau người: đặt phía không có mặt, cỡ lớn, chỉ khuất một phần.
- Chia khung (B-roll): nửa trên là hình chèn, người nói đẩy xuống nửa dưới.

## 5. Âm thanh
- Giọng là vua: nhạc nền −21 dB, tự hạ khi có tiếng nói. Tổng −16 LUFS.
- Mỗi đồ hoạ có 1 tiếng (pop, whoosh, ding…), không chồng 3 tiếng trong 0,5 s.
- Người hỏi thu to hơn người trả lời → `voice_gain` hạ 3–6 dB đoạn người hỏi.

## 6. Kết
- CTA nói rõ hành động + nơi làm (Inbox fanpage, link bio), outro 3–4 s có logo + nút + liên hệ.
- Không để video kết thúc giữa chừng câu nói; cắt sau từ cuối 0,3–0,5 s.

## 7. Không được
- Màu ngoài brand kit, font khác Montserrat (UniGroup).
- Đồ hoạ nói điều người nói không nói (số liệu bịa, hứa hẹn thêm).
- Meme/nhạc/hình có bản quyền không rõ nguồn — chỉ lấy từ Thư viện tư liệu (đã có giấy phép hoặc do team tự tải lên).

## 8. Nguyên lý chuyển động (20 nguyên lý UX & Animation) — đã cài vào studio
| # | Nguyên lý | Trong studio |
|---|---|---|
| 1 | Squash & stretch (nén/giãn) | Mọi đồ hoạ nén/giãn khi bật, chạm đất, bay (`vagent.reel` engine; Remotion `TypoText`, `KineticTitle`) |
| 2 | Anticipation (lấy đà) | Trượt vào lùi nhẹ trước; zoom giật lùi máy 0,12 s trước; thoát ra phồng nhẹ rồi mới biến; chữ `anticipate` |
| 3 | Staging (một điểm nhìn) | Đồ hoạ né mặt, tối đa 2 lớp cùng lúc, nhóm tự xếp không chồng |
| 4 | Pose to pose | Keyframe vào/giữ/ra cho mọi lớp |
| 5 | Follow through (quá đà rồi về) | Lò xo khi bật, `ease_out_back` khi trượt/zoom giật, rung tắt dần sau khi chạm |
| 6 | Slow in & slow out | Mọi chuyển động dùng đường cong tăng/giảm tốc, không tuyến tính |
| 7 | Arcs (đường cong) | `arc_l`/`arc_r` bay vòng cung; trượt ngang vồng lên giữa đường; chữ `arc` |
| 8 | Secondary action | Chữ sau người lơ lửng, thẻ lắc nhẹ, bóng chat CTA nảy, tiếng SFX đi kèm |
| 9 | Snappy timing | Vào mặc định 0,36 s, ra 0,28 s (CapCut/TikTok nhanh hơn After Effects mặc định) |
| 10 | Exaggerated feedback | Punch zoom, loé sáng, slam nén bẹp, tiếng impact |
| 11 | Solid drawing (khối) | Bóng đổ mềm cho mọi thẻ, đèn LED "88.88" chìm sau số đồng hồ |
| 12 | Appeal | Brand kit, mascot, đa dạng kiểu chuyển động (đừng dùng 1 kiểu cả video) |
| 13–14 | Fitts's law / hit area | Nút CTA outro to, giữa khung, có con trỏ bấm |
| 15 | Hick's law | 1 CTA mỗi video; 1 thông điệp mỗi khung |
| 16 | Miller's law | Danh sách tick ≤ 5 mục; bảng dài (`board`) chỉ khi cố ý để người xem dừng/lưu |
| 17 | Doherty threshold | Thay đổi thị giác mỗi ≤ ~4 s (máy tự chèn punch giữ nhịp) |
| 18 | Postel's law | Bàn dựng nhận chỉnh sửa lỏng (chữ trống, thời gian lệch) nhưng render ra chuẩn |
| 19 | Jakob's law | Định dạng quen của TikTok/Reels: phụ đề từng từ, "Comment “X”", đồng hồ đếm giờ |
| 20 | Frequency of use | Mẫu/công thức hay dùng đặt đầu danh sách, 1 bấm "Edit ngay" |

**Kiểu chuyển động vào (`anim:` trong beat, hoặc chọn ở Bàn dựng):** `pop` (lò xo, mặc định) · `bounce` (rơi nảy — câu hỏi, CTA) ·
`slam` (đập mạnh — số liệu, hook mạnh) · `arc_l`/`arc_r` (bay vòng cung — nhãn, danh sách) · `slide_up`/`slide_down` · `drop` · `zoom_in` · `blur` · `fade`.
**Kiểu ra (`exit:`):** `shrink` · `fade` · `blur` · `slide_l`/`slide_r` · `up`.
**Chữ động Remotion (`typo:`):** thêm `bounce`, `arc`, `anticipate`; `pop` mặc định đã có nén/giãn.

**Mẹo giữ chân từ video "20 Principles in 30 seconds":** đồng hồ đếm giờ (`timer`) tạo áp lực xem hết; bảng danh sách dày (`board`)
khiến người xem dừng, tua lại, lưu; CTA "Comment “từ khoá”" (`comment_cta`) đổi tài liệu lấy bình luận — kéo tương tác mạnh.
