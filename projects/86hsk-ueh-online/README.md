# MNS-003 · 86HSK — Học tiếng Trung online cho sinh viên UEH

- Thương hiệu: 86HSK (brand kit tạm `brands/86hsk/`, logo + màu từ ảnh cover fanpage; font Montserrat)
- **v5 (05/12/2026)**: 72,6 s — bỏ âm "deadline" nói nuốt nghe như "ba" (0:34,3 thô) và vế "ẵm trọn 250+ HSK 3, HSK 4" bị chồng tiếng gốc (1:48,7–1:51,7 thô); 250+ giữ bằng chữ + Bảng vàng.
- v4: phủ B-roll đoạn cảnh gốc nói "thứ 4" lệch lời (1:46,4–1:50,4 thô) — cô chữa bài tua nhanh → Bảng vàng.
- v3: 9:16 · 1080x1920 · 30 fps · 75,6 s · x1.3 · LUFS −14,3 (v3: bỏ giọng nền chen + "được học online" lặp ở 1:46–1:48 thô, giới hạn độ dài từ ≤ 0,5 s, gate −34 dB, chữ nổi: trắng viền đỏ / nền trắng / hộp vàng, hình CV + chứng chỉ HSK minh hoạ)
- Phiếu studio: `p0ezfknt43r0b5vxbspb`

## Quy trình dựng (chạy theo thứ tự)
1. `prep_fill.py` — phủ 4 đoạn màn hình xám của video thô bằng B-roll **tĩnh** (lớp online HSK1 buổi 3, Bảng vàng) → `input/filled_x100.mp4`.
   (v1 dùng zoompan → khung quay màn hình bị rung; đã bỏ.)
2. `words_raw.json` — lời video thô, ASR **theo cụm ≤ 8 s** (sherpa trên cả file trôi ~1 s → v1 cắt dính tiếng thừa).
3. `cut_edit.py` — danh sách câu giữ (RANGES, đã đối chiếu kịch bản), nén khoảng lặng, x1.3 → `input/edit_x130.mp4`
   + `words_edit.json` (nạp sẵn vào `.reel-cache`). Đã bỏ: "hai" 0:00, lần nói đầu 0:07–0:14, "hai ba" 0:15, "…lại" 0:20–0:23,
   "một hai bạn" 0:58, "dạ" 1:13, câu "thứ tư" nói vấp 1:28, "ừ" 1:19, "ạ" 1:40, im lặng 2:01–2:13.
4. `visuals.py` — 6 minh hoạ động (CV + HSK, lịch kín, lịch 2 buổi, lưu trên hệ thống, domino 木→林→森, lộ trình HSK) → `broll/vis_*.mp4`.
5. `python3 -m vagent.reel build projects/86hsk-ueh-online/reel.yaml` — clip theo câu (raw), chuyển cảnh lens/spin/push/burn/dip,
   chữ sau người (CV, CÂN BẰNG?, 86HSK, UEH ƠI!), số lớn 01–05, phụ đề bold + hộp đỏ từ khoá.

## Còn biết
- Tiếng gốc mono: chỗ voice-over chồng tiếng gốc video (nền cao ở 0:21–0:30, 0:36–0:42, 1:21–1:27, 1:45–1:51 video thô) không tách được;
  đã cắt sát câu để bớt. Cần file voice-over riêng nếu muốn sạch hẳn.
- Outro CTA_86HSK pageonl.mp4 chưa có → outro dựng sẵn (logo + hotline).
