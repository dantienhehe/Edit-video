# Phong cách: Visual Math (video thuần hình ảnh)

Nguồn học: dạng video "Visual Math" tiếng Việt (vd. *Bản chất toán học đằng sau Cờ tỷ phú*, kênh nganj | Visual Math & AI, 9 phút 16, ~62 nghìn lượt xem).
Lấy **cách dựng**, không lấy hình, chữ, nhân vật, nhạc, chủ đề của video gốc. Màu, font, nền quy về brand kit.

## 1. Quan sát (xem 10 khung + bản chép lời)
- **Không người, không B-roll, không stock.** 100% hình vẽ bằng code (Manim): ô, cột, chấm, biểu tượng phẳng, chữ.
- **Một vật thể xuyên suốt**: bàn cờ/bảng/hình được dựng 1 lần rồi biến đổi theo lời nói (đổi màu, mọc cột, mờ đi, thu nhỏ vào góc)
  thay vì cắt sang hình mới. Chuyển ý = làm mờ / thu nhỏ cái cũ, dựng cái mới tại chỗ.
- **Màu mã hoá khái niệm**: mỗi đại lượng 1 màu và giữ nguyên cả video (vd. "lượng khách" xanh, "tiền mỗi khách" vàng, kết quả xanh lá).
  Vàng = nhấn / câu hỏi / số quan trọng.
- **Làm mờ để dẫn mắt**: phần không còn là trọng tâm giảm còn ~20–30% độ đậm; ô quan trọng viền sáng.
- **HUD nhỏ ở góc** (biểu đồ tóm tắt trong khung viền) giữ ngữ cảnh khi màn chính đổi.
- **Bộ đếm** ("Lượt 4", "Bước k") cho quá trình lặp; cột/nhiệt độ cập nhật mỗi bước.
- **Phương trình bằng chữ**, ghép từng vế, mỗi vế đúng màu khái niệm: `lượng khách × tiền mỗi khách = tiền thu trung bình…`.
- **Chương rõ** (8 chương / 9 phút, ~60–80 s/chương) + mục lục trong mô tả; mở bằng 1 câu hỏi bí ẩn, kết bằng "3 câu hỏi" tổng kết.
- **Lời dẫn**: ngôi thứ nhất ("mình là…"), kể tình huống quen thuộc trước rồi mới vào toán; ~4 từ/giây; câu ngắn, nhiều câu hỏi tu từ.
- **Âm thanh**: lời là chính, nhạc nền rất nhỏ hoặc không; gần như không SFX.
- **Nhãn kênh mờ** giữa khung (watermark chữ nhạt) và logo tròn góc phải dưới.

## 2. Quy đổi sang brand UniGroup
| Gốc | Theo brand |
|---|---|
| Nền đen | Nền trắng + lưới phối cảnh (`bgStyle: grid`) hoặc giấy ấm `#FFEFDA` (`paper`) — không dùng nền đen (ngoài brand kit) |
| Font serif LaTeX | Montserrat (đậm cho số và nhãn, thường cho chú thích) |
| Vàng nhấn | `accent2` #FF9101 (cam vàng) cho câu hỏi/nhấn; `accent` #F60354 cho kết quả/trọng tâm |
| Xanh / vàng mã hoá 2 khái niệm | `accent3` #316DD3 và `accent2` #FF9101; `fg` #B7192F cho chữ chính |
| Watermark kênh | Logo thương hiệu con góc phải trên (pipeline tự gắn) |

## 3. Bộ công cụ (`templates/manim/visual_math.py`)
| Scene | Dùng khi |
|---|---|
| `VMHook` | câu hỏi mở đầu, gạch chân từ khoá rồi thu lên đầu khung |
| `VMChapter` | sang chương mới (số + tên) |
| `VMEquation` | công thức bằng chữ, từng vế 1 màu, khoanh kết quả |
| `VMGridToBars` | đếm mọi khả năng (bảng) → gom thành phân phối (cột), làm mờ phần còn lại, nhấn đỉnh |
| `VMBarsMorph` | một biểu đồ biến hình qua nhiều bộ số (năm, bước, kịch bản) |
| `VMLoopHeat` | chu trình khép kín (vòng ô, 12 tháng, quy trình) + cột nhiệt mọc ra từng ô, bộ đếm lượt, HUD góc |
| `VMCompare` | lượng × giá trị (2 phương án) → cột tổng, nhấn bên thắng |
| `VMRecap` | tổng kết, tích ✓ từng ý |

## 4. Luật dựng
1. Một video = 1 câu hỏi lớn → 4–8 chương, mỗi chương 1 phép đo/1 hình chính.
2. Mỗi cảnh 6–14 s; cùng một hình được tái dùng ở cảnh sau (truyền lại cùng `labels`/`steps`) để cảm giác liền mạch.
3. Số liệu phải tính ra được (đếm, xác suất, Markov, kỳ vọng, lãi kép…). Tính bằng code trong lúc viết kịch bản; ghi cách tính trong mô tả video.
4. Chuyển cảnh `fade` nhẹ; không whip/glitch. **Không đốt phụ đề vào hình** (che đồ hoạ, như video gốc dùng CC): `captions: false`, giao file `.srt` để bật phụ đề trên YouTube/Facebook. Bản dọc mạng xã hội cần phụ đề thì dùng `caption_style: brand` và đẩy hình lên trên.
5. Chủ đề hợp brand: tài chính (lãi kép, NPV, rủi ro), ACCA/CFA (xác suất qua môn, phân bổ thời gian học), nghiên cứu (mẫu, p-value, sai số), tiếng Trung (tần suất chữ Hán).
