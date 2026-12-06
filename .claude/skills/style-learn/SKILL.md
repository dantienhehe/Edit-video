---
name: style-learn
description: Xem một video tham khảo (link Drive/TikTok/YouTube hoặc file), phân tích phong cách dựng (nhịp cắt, chuyển cảnh, chữ động, góc máy, look, bố cục, âm thanh) và lưu thành phong cách mới trong thư viện studio, quy đổi về brand kit. Dùng khi phiếu có `ref`/`learn`, hoặc người dùng nói "học style video này", "làm giống video này", "lưu phong cách".
---

# Học phong cách từ video tham khảo

Mục tiêu: lấy **cách dựng**, không lấy **tài sản** của video mẫu. Không copy nhạc, hình, nhân vật, logo, chữ của người khác. Màu và font luôn quy về brand kit (vai trò màu `$fg`, `$accent`…, không mã hex).

## 1. Lấy 2–3 video mẫu (không phải 1, không quá 4)
Một video thì học vẹt, quá nhiều thì loãng. Lấy các video tiêu biểu nhất của cùng một kênh/phong cách.
- Link Drive → `python3 -m vagent.fetch <link> -o projects/<slug>/input/ref` (hoặc Google Drive connector) .
- Link YouTube/TikTok/IG → skill `watch` (yt-dlp). Máy chủ cloud thường bị chặn → có Claude in Chrome thì mở trang, đọc tiêu đề,
  mô tả, bản chép lời (bảng "Bản chép lời"), xem vài khung; nhưng `vagent.stylepack` cần **file video** → nhờ người gửi tải video lên
  Drive / trang studio, hoặc (chat trong app Claude có thư mục máy tính) tải bằng yt-dlp trên máy họ qua cầu nối rồi stage vào workspace.
  Thiếu file thì đặt phiếu `can` + `reply` xin file.
- File tải lên trang studio → `read_asset`.

## 2. Đo đạc bằng máy (số liệu thật, không đoán)
```bash
python3 -m vagent.stylepack ref1.mp4 ref2.mp4 ref3.mp4 -o styles/<key> --name "<Tên>" --source <link1> --source <link2>
```
Ra `styles/<key>/`: `shots.csv` (từng cú máy: thời điểm, độ dài, chuyển động máy, cỡ cảnh, chuyển cảnh, cắt theo nhịp, sáng/tương phản/
bão hoà, 3 màu + màu brand gần nhất), `stats.json`, `refs/` (ảnh giữa mỗi cú máy = **thư mục ảnh mẫu**), `contact_*.jpg`,
`guide.md` (mục số liệu + gợi ý preset đã điền). Gọi tên cú máy theo `docs/SHOTS.md`.

## 2b. Xem và viết phần định tính (bắt buộc)
Mở `contact_*.jpg` và 6–10 ảnh trong `refs/` (ưu tiên cú máy đầu, cú máy có đồ hoạ, cú máy cuối). Có lời thoại thì chép lời
(`python3 -m vagent.reel words` hoặc `vagent.footage transcribe`) để đo hook, cấu trúc, tốc độ nói. Điền mục 3 của `guide.md`:
hook 3 giây, cấu trúc kịch bản, chữ trên hình, đồ hoạ/B-roll, ánh sáng/màu, âm thanh, **2–3 điều làm nên chất riêng**.
Số liệu máy đo sai rõ ràng (vd. "rung tay" ở cảnh đồ hoạ tĩnh) → sửa trong guide, ghi chú lý do.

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

## 4. Lưu (hồ sơ phong cách = guide.md + refs/ + yaml)
0. Giữ nguyên thư mục `styles/<key>/` (guide.md, shots.csv, stats.json, refs/, contact). Ảnh refs chỉ để đối chiếu nội bộ, không đưa vào video.
1. `styles/<key>.yaml` (key = slug tên, tiếng Việt không dấu), cùng định dạng các style có sẵn, thêm:
   `source: <link>`, `learned: <ngày>`, `pacing: {...}`, `needs: {...}`. Thêm 1 dòng vào `styles/README.md`.
2. Ghi vào thư viện của trang studio: `db_write` slug `761a197e-26d1-459d-b542-ba1197bfeff1`, document `styles/<key>`:
   `{key, name, desc (1 câu), source, compositions[], defaults{transition,camera,typo,look}, createdAt}` → hiện ở mục Phong cách với dấu ★.
3. Tải `ref_contact.jpg` + `styles/<key>.yaml` lên Drive "Marketing ngủ sớm/Phong cách" (tạo thư mục nếu chưa có).
4. Phiên chat có người: commit `styles/<key>.yaml` lên GitHub. Phiên lịch ban đêm: KHÔNG push — style vẫn dùng được qua database + Drive, phiên chat sau sẽ commit.

## 5. Demo trước, video sau
1. Mở phiên/ngữ cảnh sạch, đọc `styles/<key>/guide.md` + `contact_*.jpg`, dựng **demo 10–15 giây** (nội dung thật của phiếu, đoạn mở đầu).
2. Đặt demo cạnh ảnh refs cùng vị trí (`python3 -m vagent.qc` contact sheet demo vs `contact_*.jpg`): sai nhịp, sai cỡ cảnh, chữ sai vị trí,
   thiếu "chất riêng" → sửa, tối đa 2 vòng, rồi mới dựng cả video.
3. Phiếu có `demo: true` → giao demo, đặt `status: "demo"` + `reply` tóm tắt cần duyệt gì; chờ người duyệt (trang ghi `demoOk: true`,
   `status: "moi"`) mới dựng cả video, giữ nguyên các chỉnh sửa trong `edits`.
4. Video của phiếu dùng `style: <key>` và các `defaults` vừa học; `reply` ghi "Đã học phong cách <tên> từ video mẫu".
   Luôn QC: chữ đọc được, phụ đề không che, màu đúng brand.
