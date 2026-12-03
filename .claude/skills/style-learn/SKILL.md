---
name: style-learn
description: Xem một video tham khảo (link Drive/TikTok/YouTube hoặc file), phân tích phong cách dựng (nhịp cắt, chuyển cảnh, chữ động, góc máy, look, bố cục, âm thanh) và lưu thành phong cách mới trong thư viện studio, quy đổi về brand kit. Dùng khi phiếu có `ref`/`learn`, hoặc người dùng nói "học style video này", "làm giống video này", "lưu phong cách".
---

# Học phong cách từ video tham khảo

Mục tiêu: lấy **cách dựng**, không lấy **tài sản** của video mẫu. Không copy nhạc, hình, nhân vật, logo, chữ của người khác. Màu và font luôn quy về brand kit (vai trò màu `$fg`, `$accent`…, không mã hex).

## 1. Lấy video
- Link Drive → Google Drive connector (download_file_content) vào `projects/<slug>/input/ref/`.
- Link YouTube/TikTok/IG → thử skill `watch` (yt-dlp). Máy chủ cloud thường bị chặn: khi đó ghi `reply` nhờ người gửi tải video lên Drive, đặt phiếu `can`. Có Claude in Chrome thì xem trực tiếp (tua bằng `video.currentTime`, chụp khung).
- File tải lên trang studio → `read_asset`.

## 2. Đo đạc (số liệu thật, không đoán)
```bash
python3 -m vagent.footage scenes ref.mp4          # điểm cắt → độ dài shot trung bình, nhịp
ffmpeg -i ref.mp4 -vf "select='gt(scene,0.3)',scale=480:-1,tile=6x4" -frames:v 1 ref_contact.jpg
```
Mở contact sheet + 6–10 khung quanh các điểm cắt. Có lời thoại thì `python3 -m vagent.footage transcribe` để đo tốc độ nói (từ/giây).

## 3. Phân tích → bảng quy đổi
| Quan sát | Ghi vào style |
|---|---|
| Kiểu chuyển cảnh | `defaults.transition`: wipe · fade · flash · iris · zoom · slide · whip · glitch (gần nhất) |
| Máy quay | `defaults.camera`: push_in · pull_out · pan_left · pan_right · tilt_up · drift · handheld · punch |
| Chữ xuất hiện | `defaults.typo`: pop · typewriter · rise · slam · blur · stagger · scramble |
| Màu/ánh sáng | `defaults.look`: film · letterbox · grain · vignette · light_leak; `theme.bgStyle` grid/paper |
| Bố cục | `compositions:` các composition sẵn có gần nhất; thiếu thì ghi `needs:` (khối HyperFrames hoặc composition mới cần viết) |
| Nhịp | `pacing: {avg_shot_s, words_per_s}` + `notes` (hook mấy giây, CTA ở đâu) |
| Phụ đề | `defaults.caption_style`: brand · box · tiktok · clean |
| Âm thanh | `defaults.music.style` (curious/lofi/upbeat/calm/corporate), `sfx:` map dùng SFX trong `assets/sfx` |

Hiệu ứng không có sẵn → tra `.claude/skills/hyperframes-registry` (448 khối) và ghi tên khối trong `needs.hyperframes`.

## 4. Lưu
1. `styles/<key>.yaml` (key = slug tên, tiếng Việt không dấu), cùng định dạng các style có sẵn, thêm:
   `source: <link>`, `learned: <ngày>`, `pacing: {...}`, `needs: {...}`. Thêm 1 dòng vào `styles/README.md`.
2. Ghi vào thư viện của trang studio: `db_write` slug `761a197e-26d1-459d-b542-ba1197bfeff1`, document `styles/<key>`:
   `{key, name, desc (1 câu), source, compositions[], defaults{transition,camera,typo,look}, createdAt}` → hiện ở mục Phong cách với dấu ★.
3. Tải `ref_contact.jpg` + `styles/<key>.yaml` lên Drive "Marketing ngủ sớm/Phong cách" (tạo thư mục nếu chưa có).
4. Phiên chat có người: commit `styles/<key>.yaml` lên GitHub. Phiên lịch ban đêm: KHÔNG push — style vẫn dùng được qua database + Drive, phiên chat sau sẽ commit.

## 5. Áp dụng
Video của phiếu dùng `style: <key>` và các `defaults` vừa học; `reply` ghi "Đã học phong cách <tên> từ video mẫu". Luôn QC: chữ đọc được, phụ đề không che, màu đúng brand.
