# Nguồn tài nguyên & mẫu tham khảo

> Luôn đọc lại giấy phép của từng file trước khi dùng cho mục đích thương mại; điều khoản có thể thay đổi. Ghi nguồn vào `projects/<slug>/CREDITS.md`.

## Có sẵn trong repo (tự tạo / giấy phép mở)
- `assets/fonts/` — Be Vietnam Pro (SIL Open Font License, `OFL.txt`).
- `assets/sfx/` — whoosh, pop, ding, riser, click: tổng hợp bằng SoX trong repo, dùng tự do.
- `assets/music/calm_pad_loop.mp3` — nhạc nền ambient tổng hợp bằng SoX, dùng tự do.

## Thư viện mã nguồn mở (GitHub)
| Công cụ | Dùng cho | Repo |
|---|---|---|
| Manim Community | Hoạt hình toán/khoa học, bài giảng | ManimCommunity/manim |
| 3b1b videos | Mẫu cảnh Manim kinh điển để học cách dựng | 3b1b/videos |
| Remotion | Motion graphics bằng React | remotion-dev/remotion |
| Remotion templates | Mẫu dựng sẵn (TikTok captions, audiogram...) | remotion-dev/template-* |
| MoviePy | Dựng/ghép bằng Python | Zulko/moviepy |
| FFmpeg | Mọi thao tác encode/cắt/ghép/lọc | FFmpeg/FFmpeg |
| auto-editor | Cắt khoảng lặng tự động | WyattBlue/auto-editor |
| faster-whisper | Nhận dạng giọng nói → phụ đề | SYSTRAN/faster-whisper |
| edge-tts | Giọng đọc neural miễn phí (có tiếng Việt) | rany2/edge-tts |
| PySceneDetect | Dò điểm cắt cảnh | Breakthrough/PySceneDetect |
| Motion Canvas | Thay thế Remotion, hợp animation giải thích | motion-canvas/motion-canvas |
| Lottie (lottie-web) | Chèn icon/animation vector từ LottieFiles | airbnb/lottie-web |

## Kho tài nguyên miễn phí (kiểm tra giấy phép từng file)
- **Video/ảnh stock**: Pexels, Pixabay, Unsplash (ảnh), Mixkit, Coverr.
- **Nhạc nền**: YouTube Audio Library, Pixabay Music, Free Music Archive (chọn CC0/CC-BY), Incompetech (CC-BY, cần ghi nguồn).
- **Hiệu ứng âm thanh**: Freesound (lọc CC0), Pixabay Sound Effects, Mixkit SFX.
- **Icon & minh hoạ**: unDraw, Storyset, Lucide, Tabler Icons, Heroicons, Google Material Symbols.
- **Animation vector**: LottieFiles (bản free), IconScout (free tier).

## Nguyên tắc dựng (tóm tắt)
- Video giảng bài: 1 ý / cảnh, chữ ≤ 7 dòng / khung, độ tương phản cao, nhạc nền ≤ −22 dB so với giọng.
- Video dọc: hook ≤ 3s, cảnh 2–6s, phụ đề lớn, nội dung chính ở 60% phía trên.
- Hoạt hình: thống nhất 1 bảng màu (THEME), 1 font, chuyển động ease-out; tránh quá 2 kiểu chuyển cảnh.
- Âm thanh: giọng −16 LUFS, peak −1,5 dBTP; duck nhạc khi có lời.
