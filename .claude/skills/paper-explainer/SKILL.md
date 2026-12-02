---
name: paper-explainer
description: Dựng video giải thích kiến thức dài (5–20 phút) kiểu YouTube "người dẫn + đồ hoạ nền giấy" — xen kẽ A-roll người nói với B-roll biểu đồ động, sticker tiêu đề, trích dẫn, công thức. Dùng khi người dùng muốn "video giải thích đơn giản", "giải thích Nobel/kinh tế/tài chính", "video kiến thức dài kiểu quynhrinko", hoặc gửi video quay người nói cần chèn đồ hoạ minh hoạ.
---
# Paper explainer — người dẫn + đồ hoạ nền giấy

Rút ra từ video mẫu *"Giải thích đơn giản Nobel Kinh tế 2026"* (kênh quynhrinko, 14:21, 1080p; dựng bằng Final Cut Pro, nhạc Epidemic Sound). Agent tái tạo **ngữ pháp dựng phim**, không sao chép nội dung hay hình ảnh của kênh đó.

## Ngữ pháp hình ảnh của video mẫu
| Thành phần | Trong video mẫu | Cách dựng ở repo này |
|---|---|---|
| **A-roll** | Người dẫn trung cận, đèn ấm phía sau, nền tối, mic cài áo; jump-cut bỏ khoảng lặng | Footage của người dùng → `python -m vagent.footage clean-audio` → `cut-silence` → cảnh `type: video, keep_audio: true` |
| **B-roll toàn màn hình** | Nền giấy be có vân, mọi đồ hoạ đặt trên nền này | Remotion `Paper` (nền `theme.bg`, vân giấy, vignette) |
| **Tiêu đề sticker** | Chữ đậm, khối màu, viền/đổ bóng cứng, hơi nghiêng | `Sticker` (trong mọi composition có `title`) |
| **Thẻ câu hỏi chuyển phần** | Một câu hỏi lớn giữa nền giấy ("VN có dùng mô hình này không?") | `SectionCard` (+ mascot `thinking`) |
| **Biểu đồ cột / tròn / đường** | Cột mọc dần, một cột nổi màu khác; donut có mũi tên vẽ tay chỉ nhãn; đường vẽ dần với vạch đứt đánh dấu sự kiện | `Bars` (highlight), `Donut` (calloutText), `Lines` (events) |
| **Phương trình bằng khối chữ** | Mỗi vế là một khối màu, toán tử xen giữa | `TermEquation` |
| **Trích dẫn nhân vật** | Ảnh chân dung tách nền đen trắng + thẻ tên + câu trích có tô highlight | `QuoteCard` (photo đã tách nền bằng `rembg`, `grayscale: true`) |
| **Ảnh tư liệu** | Ảnh chụp thông cáo/website, ghi nguồn nhỏ | `ImageCallout` (circle + label + source) |
| **Phụ đề** | (CC của YouTube, không đốt cứng) | Đốt cứng style `brand`, hoặc `burn_captions: false` + upload `.srt` |
| **Âm thanh** | Giọng thật là chính, nhạc nền nhẹ | `music: {style: curious, gain: -24}`; SFX tiết chế: `pop` khi thẻ hiện, `whoosh` khi chuyển, `ding` khi chốt ý |

## Nhịp dựng
- A-roll chiếm ~50–60% thời lượng; **mỗi khi nói đến số liệu, công thức, khái niệm mới → cắt sang B-roll** 5–15 giây, rồi quay lại người dẫn.
- Mỗi phần mở bằng `SectionCard` dạng câu hỏi. 1 phần ≈ 1–3 phút.
- B-roll giữ đủ lâu để đọc: ≥ 1 giây cho mỗi 3 từ trên màn hình.
- Không quá 1 hiệu ứng âm thanh mỗi cảnh B-roll.

## Quy trình
1. Có video quay người dẫn: `clean-audio` → `cut-silence` → `transcribe` (Whisper/ASR) → đọc transcript, đánh dấu chỗ cần B-roll (số liệu, thuật ngữ, trích dẫn, so sánh).
2. Chưa có người dẫn: dùng giọng AI. Thay A-roll bằng `MascotSay` (mascot thương hiệu nói) hoặc ảnh key visual + `Character` để giữ "người dẫn".
3. Lập `project.yaml` với `brand:` (bắt buộc với video của UniGroup). Xen kẽ `video` (A-roll) và `remotion` (B-roll). Mẫu: `projects/demo/project.yaml`.
4. Nháp: `VAGENT_TTS=piper python -m vagent.build ...` → xem contact sheet → render thật.
5. Kiểm tra: mọi con số có nguồn (ghi vào `projects/<slug>/SOURCES.md`); chỉ dùng màu trong brand kit; logo đúng thương hiệu con.

## Overlay B-roll lên A-roll (picture-in-picture)
Để giữ tiếng người dẫn khi hiện biểu đồ, render B-roll ra file rồi chồng lên A-roll:
`ffmpeg -i aroll.mp4 -i broll.mp4 -filter_complex "[0:v][1:v]overlay=enable='between(t,12,20)'" -c:a copy out.mp4`
(hoặc tách A-roll thành nhiều cảnh `video` nối với cảnh `remotion` có `narration` trống và `duration`).
