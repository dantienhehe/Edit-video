# Thư viện giọng đọc
Mỗi file `<key>.yaml` là một giọng đã duyệt. Dùng trong project.yaml: `voice: <key>` (hoặc `voice: {preset: <key>, rate: ...}` để chỉnh thêm).
Phiếu studio có `voice: <key>` → đặt đúng như vậy vào project.yaml. Không ghi gì → giọng mặc định của brand kit.
Giọng mới: thử bằng `tools/voice_audition.py`, người dùng duyệt → thêm file ở đây + chip trong `studio/index.html` (mảng VOICES).

## Trường nhịp đọc (thêm 29/12/2026)
- `max_pause`: khoảng nghỉ dài nhất (giây), dài hơn thì rút lại. `speed`: đổi tốc độ, giữ cao độ. Dùng được với mọi engine.
- `status: duyet` = đã duyệt, có trên chip studio. Giọng mới để `status: thu` cho tới khi người dùng nghe và duyệt.

| Giọng | Học cách đọc từ | Hợp với |
|---|---|---|
| nam-ke-chuyen | Trạm Dừng Tri Thức | Chia sẻ góc nhìn, kỹ năng, định hướng nghề |
| nam-tinh-bo | Sự Thật Man | Kể chuyện hài, đời sinh viên |
| nam-binh-luan | Dọc Ngang Xứ Mình | Tình huống, bắt trend, bình luận clip |
| nam-giang-bai | ResWay | So sánh khái niệm, giải thích nhanh |
