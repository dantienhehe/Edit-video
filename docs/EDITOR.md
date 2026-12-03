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
