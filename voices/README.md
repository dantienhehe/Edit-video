# Thư viện giọng đọc
Mỗi file `<key>.yaml` là một giọng đã duyệt. Dùng trong project.yaml: `voice: <key>` (hoặc `voice: {preset: <key>, rate: ...}` để chỉnh thêm).
Phiếu studio có `voice: <key>` → đặt đúng như vậy vào project.yaml. Không ghi gì → giọng mặc định của brand kit.
Giọng mới: thử bằng `tools/voice_audition.py`, người dùng duyệt → thêm file ở đây + chip trong `studio/index.html` (mảng VOICES).
