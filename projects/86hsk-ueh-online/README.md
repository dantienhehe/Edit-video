# MNS-003 · 86HSK — Học tiếng Trung online cho sinh viên UEH

- Thương hiệu: 86HSK (brand kit tạm `brands/86hsk/`, lấy logo + màu từ ảnh cover fanpage; font Montserrat)
- Khung 9:16 · 1080x1920 · 30 fps · 85,2 s · tăng tốc x1.3 (brief cho phép x1.1–x1.3) · LUFS −14,3
- Phiếu studio: `p0ezfknt43r0b5vxbspb` · thư mục repo: `projects/86hsk-ueh-online/`
- Bản đầy đủ (92 MB): nút **Tải video** trên trang studio (5 mảnh asset). Drive chỉ giữ phụ đề, contact sheet, nguồn (connector giới hạn ~7,5 MB/file).

## Nguồn
- Video thô: `VID_THÔ.mp4` (2:26, gửi qua chat) — có 4 đoạn màn hình xám.
- B-roll: `HSK1 - BUỔI 3.mp4` (Drive 1tS0d1HrOhhNWHr-BOhbD06wK3-tSF__M, link trong brief KB) + nửa phải ảnh cover (Bảng vàng thành tích).
- `prep_fill.py` phủ đoạn xám rồi tăng tốc → `input/filled_x130.mp4`:
  | giây (thô) | lời | phủ bằng |
  |---|---|---|
  | 50.9–58.1 | 2 buổi/tuần, học tại nhà | lớp online 40:05 (Biến điệu thanh 3) |
  | 96.4–100.5 | chữ Hán… theo hệ thống | lớp online 1:00:04 (Chữ Hán phồn → giản) |
  | 100.5–105.6 | nhờ vậy dù học online | lớp online 1:49:20, tua x12 (cô chữa bài) |
  | 110.4–117.1 | làm đẹp CV… mức lương | Bảng vàng thành tích học viên |
  | 121.4–133.6 | (im lặng, bị cắt) + "bạn sinh viên UEH ơi" | giữ khung người nói |

## Cấu trúc (reel.yaml)
Hook (CV nổi bật) → săn thực tập/đa quốc gia → chứng chỉ HSK → deadline → câu hỏi cân bằng → 86HSK online →
#1 chủ động thời gian → #2 tương tác trực tiếp → #3 theo sát → #4 chữ Hán/Domino → #5 lộ trình + cam kết
(đã đưa lên trước "Nhờ vậy" cho đúng kịch bản) → 250+ HSK3/HSK4 → đừng đợi năm cuối → Comment "HSK" → outro 86HSK + hotline.

## Sửa
1. Clone repo, chép `source/` vào `projects/86hsk-ueh-online/`, tải lại video thô + B-roll vào `input/`, `broll/`.
2. `python3 projects/86hsk-ueh-online/prep_fill.py` → `python3 -m vagent.reel build projects/86hsk-ueh-online/reel.yaml`.
3. ASR ở x1.3 nghe nhầm nhiều: dùng `source_words_x130.json` (lời bản x1.1 × 1.1/1.3, mỗi từ ≤ 0,7 s) — chép vào `.reel-cache/filled_x130.<size>.<mtime>.words.json` trước khi build.
4. Sửa chữ/đồ hoạ nhanh: Bàn dựng trên trang studio (proxy + timeline đã tải).
