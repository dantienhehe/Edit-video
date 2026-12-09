# Edit footage người nói: `vagent.reel`

Dùng khi có **video quay người nói** (KOC, phỏng vấn, giảng viên, tư vấn viên, CTA) cần thành video marketing hoàn chỉnh.
Rút từ cách dựng video MNS-003 (anh Kiên): cắt theo lời, camera động, chữ sau người, thẻ câu hỏi, phụ đề tô từ khoá, SFX, outro.
Khác với bản trước: mọi thứ **tự động hoặc khai báo trong 1 file `reel.yaml`**, không viết code riêng cho từng video.

## Lệnh

```bash
python3 -m vagent.reel draft input/a.mp4 input/b.mp4 -o projects/<slug>/reel.yaml --brand unigroup --sub unitutor --title "..."
python3 -m vagent.reel transcript projects/<slug>/reel.yaml   # lời sau khi cắt → output/<tên>.edit.txt (đọc để đặt nhịp)
python3 -m vagent.reel sheet projects/<slug>/reel.yaml        # contact sheet các mốc đồ hoạ (~40 s) → duyệt bố cục
python3 -m vagent.reel build projects/<slug>/reel.yaml        # mp4 + .srt + transcript + edl.json + timeline.json + proxy.mp4
python3 -m vagent.reel build projects/<slug>/reel.yaml --quality preview  # bản xem trước 720p đủ đồ hoạ (nhanh hơn ~2 lần), để duyệt
python3 -m vagent.preview make projects/<slug>/reel.yaml      # = build preview + gói output/preview/ (preview.mp4, board.json, sprite.jpg) cho trang studio
python3 -m vagent.preview final projects/<slug>/reel.yaml --quality 1080p   # bản cuối, một lần, sau khi duyệt (720p | 1080p | 4k)
python3 -m vagent.reel editor projects/<slug>/reel.yaml       # chỉ dữ liệu Bàn dựng (timeline.json + proxy.mp4), ~15 s, chưa render đồ hoạ
```
Tốc độ máy cloud 2 nhân: render ≈ 4–5 s cho mỗi giây video (2 phút ≈ 9–10 phút). Hình được cache theo nội dung spec:
chỉ đổi nhạc/SFX thì không phải render hình lại.

## Máy tự làm
| Việc | Cách |
|---|---|
| Nhận lời từng từ | ASR tiếng Việt offline (sherpa-onnx) + điểm cuối từ theo năng lượng âm thanh |
| Sửa tên riêng ASR nghe nhầm | `vagent/reel/asr_fix.yaml` (chung) + `asr_fix:` trong brand.yaml + `fix:` trong reel.yaml. **Thấy lỗi lặp lại thì thêm vào file chung.** |
| Cắt | bỏ khoảng lặng > 0,35 s, từ đệm (ờ, ừm), **câu nói lại (retake): giữ lần nói sau cùng** |
| Che jump cut | zoom xen kẽ 100% / 108% giữa các đoạn (như đổi góc máy) + đẩy máy chậm + rung tay nhẹ |
| Punch-in | tự zoom nhẹ vào từ khoá (cách nhau ≥ 5 s) |
| Dò mặt | OpenCV YuNet → zoom neo vào mặt, **đồ hoạ tự né mặt**, chữ sau người tự đặt phía trống |
| Tránh đè | đồ hoạ cùng lúc tự xếp không chồng nhau; hết chỗ thì xuống vùng phụ đề và tạm ẩn phụ đề |
| Phụ đề | khớp từng từ (từ đang nói đổi màu nhấn), từ khoá luôn tô màu, ngắt theo cụm nghĩa (sau "nhé/nha", trước "hãy/nhưng…") |
| Chuyển cảnh giữa clip | whip / zoom / flash / glitch luân phiên + loé sáng màu thương hiệu + tiếng swoosh |
| Âm thanh | lọc ồn, EQ giọng, nén, nhạc nền tự sinh (duck dưới giọng), SFX theo từng đồ hoạ, −16 LUFS |
| Look | chỉnh màu ấm, tối viền, hạt phim |

## reel.yaml

```yaml
name: inbox-unitutor
title: Chưa biết bắt đầu ACCA từ đâu?
brand: unigroup
sub_brand: unitutor            # logo góc + outro + liên hệ
format: vertical               # vertical 1080x1920 | horizontal 1920x1080 | square | portrait (4:5)
mirror: false                  # true nếu quay camera trước bị lật gương (chữ trên áo/bảng bị ngược)
sources: {k1: input/k1.mp4, k2: input/k2.mp4}
clips:                         # thứ tự trong video; mặc định mỗi nguồn 1 clip, cắt tự động
  - {src: k2, from: "có chứ", to: "chuyên ngành khác"}         # from/to: lời nói hoặc giây
  - {src: k1, transition: whip, camera: {shake: 0}}
  - {src: k3, raw: true}       # không cắt tự động
cut: {silence: 0.35, fillers: true, retakes: true}
camera: {auto: true, shake: 0.8, zoom: [1.0, 1.08], push: 0.04, punch_every: 5}
fix: {"lớp unic": "lớp ACCA"}  # sửa lời riêng cho video này
voice_gain: [[k1, 1.2, 7.4, -3]]   # hạ giọng người hỏi (nguồn, từ giây, đến giây, dB)
beats:                         # đồ hoạ neo theo LỜI NÓI (sau khi cắt)
  - {at: "start+0.1", do: hook, text: "CHƯA BIẾT BẮT ĐẦU TỪ ĐÂU?", until: "thì"}
  - {at: "anh Kiên", do: lower_third, name: "Anh Kiên", role: "4/4 offer Big4"}
  - {at: "ACCA có khó", do: question, n: 1, text: "Học ACCA có khó không?"}
  - {at: "inbox", do: behind, text: "INBOX", until: "tư vấn"}
  - {at: "tư vấn", do: chips, items: ["Tư vấn lộ trình", "Hỗ trợ lớp ACCA"], until: "nhé+0.3"}
  - {at: "kiến thức", do: checks, items: [...]}
  - {at: "Big4", do: logos, files: [brand:unitutor, assets/logos/pwc.png], title: "4/4 OFFER BIG4", until: "end"}
  - {at: "Big4#2", do: logos, files: [...], style: burst, origin: [0.5, 0.62]}   # bung ra từ tay rồi nảy vào chỗ (mặc định: rơi nảy)
  - {at: "inbox", do: popup, text: "Inbox ngay!", follow: hand}                  # chữ bám theo bàn tay (hand · hand_l · hand_r)
  - {at: "sửa CV", do: video, path: input/cv-record.mp4, until: "+4"}   # dọc: chia đôi khung, đẩy người xuống
  - {at: "90%", do: stat, value: "90%", label: "đạt điểm 8+"}
  - {at: "Big4#2", do: popup, text: "BIG4", color: accent}
  - {at: "tích lũy", do: punch}      # zoom giật vào mặt
  - {at: "offer", do: flash}         # loé trắng + impact
  - {at: "sau này", do: leak}        # loé sáng màu thương hiệu
  - {at: "ACCA", do: sfx, name: ding, db: -10}
  - {at: "start", do: timer, until: "end", label: "GIÂY"}        # đồng hồ LED đếm ngược hết video (start/end để tuỳ chỉnh)
  - {at: "comment", do: comment_cta, keyword: ACCA, note: "để nhận lộ trình", anim: bounce}
  - {at: "thứ nhất", do: board, title: "Lộ trình ACCA", items: [...], marks: ["thứ nhất", "thứ hai", ...], until: "end"}  # dòng đang nói tô màu
  - {at: "học đều", do: checks, items: [...], marks: ["thứ nhất", "thứ hai"], anim: arc_r}   # mỗi mục hiện đúng lúc được nói
captions: {style: box, keywords: [ACCA, Big4, offer], max_words: 6, y: 0.75}   # style: box | bold | none
music: {style: upbeat, gain: -21}  # curious | lofi | upbeat | calm | corporate, hoặc {path: file.mp3}
look: {grade: true, vignette: true, grain: true}
avoid_face: true
outro: {headline: "Luyện ACCA lớp nhỏ cùng UniTutor", cta: "Inbox ngay", contact: auto, dur: 3.5}
```

**Chuyển động:** mỗi beat nhận `anim:` (vào) và `exit:` (ra) — danh sách và nguyên lý ở `docs/EDITOR.md` §8. Mặc định đã có
nén/giãn, lấy đà, đường cong, quá đà rồi về; nhịp vào 0,36 s.

**Mốc thời gian:** `at`/`until` nhận lời nói (`"inbox"`, `"Big4#2"` = lần thứ 2, `"nhé+0.3"` = lệch 0,3 s), `start`, `end`, số giây,
hoặc `until: "+2.5"` (2,5 s sau `at`). Không tìm thấy lời → báo lỗi kèm gợi ý mở `*.transcript.txt`.
Chỉ đặt `y:`/`x:` khi muốn cố định vị trí; mặc định để máy tự né mặt và né nhau.

## Bàn dựng (sửa tay trên trang studio)
- `output/<tên>.timeline.json`: `W,H,fps,total,speech_end`; `segs` [{i,out0,dur,tin,tout,src,zoom,ax,ay,dx,dy,mirror}];
  `overlays` [{beat (chỉ số trong `beats`), kind, t0,t1, x,y (tâm lớp đầu, tỉ lệ khung), cx,cy,w,h (khung bao, px), text/items/value/label…, color, behind}];
  `cues` [{i,t0,t1,words:[[chữ,t0,t1]]}]; `captions` {style,size,y}; `music` {gain,style}; `outro` {t0,t1,headline,cta}.
- `output/<tên>.proxy.mp4`: footage đã cắt (chưa đồ hoạ) + tiếng đã trộn, 540x960 / 960x540, bitrate tự hạ để ≤ 19 MB. Trang vẽ đồ hoạ/phụ đề lên trên theo timeline.
- Chỉnh sửa: `edits.json` cạnh reel.yaml (trang ghi vào `jobs/<id>.edits`, phiên Claude chép ra file) hoặc khoá `edits:` trong reel.yaml (file ghi đè khoá):
```json
{"beats":    {"0": {"text": "CHỮ MỚI"}, "2": {"x": 0.3, "y": 0.4, "scale": 0.8, "t0": 5.0, "t1": 7.5}, "4": {"hidden": true}},
 "captions": {"size": 60, "y": 0.7, "style": "box", "cues": {"1": "chữ phụ đề mới"}},
 "segs":     {"0": {"zoom": 1.15, "dx": 0.0, "dy": 0.02, "mirror": false}, "3": {"removed": true}},
 "music":    {"gain": -26}, "outro": {"headline": "...", "cta": "..."}}
```
  Chỉ số `beats` = vị trí trong `beats:` của reel.yaml; chỉ số `segs` = `segs[].i` (đánh số toàn cục theo các đoạn sau cắt);
  `t0/t1` là giây trên video đã cắt; `x/y` = tâm lớp đầu theo tỉ lệ khung — đồ hoạ có x/y thì không tự né mặt nữa.
  Phụ đề sửa chữ thì thời gian từng từ chia lại theo độ dài. Đoạn bị xoá → đồ hoạ neo vào lời trong đoạn đó tự bỏ (có cảnh báo).
  Lưu ý: đổi `beats`/`clips` trong reel.yaml sau khi đã có edits có thể làm lệch chỉ số → chạy `editor` lại và kiểm tra.

## Mẫu có sẵn
`templates/reels/`: `phong-van-hoi-dap.yaml` (thẻ câu hỏi #n, tên, số liệu), `review-khoa-hoc.yaml` (kết quả lên đầu, checks, logos), `cta-15s.yaml` (nhịp nhanh, chips, popup + flash). Copy rồi thay các `TODO` bằng lời thật.

## Kiểm thử không có footage thật
`projects/reel-test-inbox/reel-synth.yaml` dùng clip tổng hợp: giọng piper + `testsrc2` →
`echo "<lời>" | python3 -m piper -m models/piper-vi-vais1000/vi_VN-vais1000-medium.onnx -c ...onnx.json -f k5.wav` rồi
`ffmpeg -f lavfi -i testsrc2=s=1080x1920:r=30:d=<giây> -i k5.wav -shortest input/k5.mp4` (`pip install piper-tts`).

## Giao qua trang studio (phiếu footage)
1. `python3 -m vagent.fetch <link Drive> -o projects/<slug>/input` → `draft` → `suggest --write` → `sheet` → `build`.
2. `python3 -m vagent.deliver split output/<tên>.mp4` → Artifact publish `asset: true` các mảnh (đúng thứ tự) → `vagent.deliver record` → phiếu `deliver`.
3. Upload `output/<tên>.proxy.mp4` và `output/<tên>.timeline.json` (asset) → phiếu `editor: {proxy, timeline}` → nút "Mở Bàn dựng" hiện trên Hàng chờ.
4. Phiếu `render` (người dùng bấm "Xuất video" ở Bàn dựng): chép `editorEdits` thành `edits.json` cạnh reel.yaml → `build` → giao lại (v2, v3…).
Kiểm thử đầu-cuối (03/12): `reel-synth.yaml` + edits.json mẫu → build 15,5 s mất ~65 s trên cloud 2 nhân; mp4 40 MB → 3 mảnh; ghép khớp sha1.

## Quy trình cho Claude
1. `draft` → đọc transcript in ra, xác định câu hỏi/đoạn hay/đoạn hỏng, viết `clips` + `beats` (mỗi 3–6 s một nhịp đồ hoạ, đừng dày hơn).
2. `transcript` → soát `*.edit.txt`: lời nhầm thì thêm `fix:` (lỗi chung → `asr_fix.yaml`), đoạn cắt sai thì chỉnh `from/to` hoặc `raw`.
3. `sheet` → xem: chữ không che mặt, không tràn, không chồng; sửa beats.
4. `build` → xem 3–4 khung từ mp4 + đọc dòng DONE (LUFS ≈ −16).
5. Giao theo quy trình studio (đóng gói, Drive, Sổ dự án). Giữ `reel.yaml` trong `source/` để sửa sau: sửa beat rồi `build` lại.

## Chữ theo tay, thẻ câu hỏi kiểu anh Kiên, logo bung ra
- `follow: hand` (hoặc `hand_l` / `hand_r`) gắn vào bất kỳ beat nào: chữ/nhóm đồ hoạ đi theo lòng bàn tay, hơi trễ cho mềm, không tràn khung;
  mất dấu tay thì đứng yên. Cần `models/hand_landmarker.task` + `pip install mediapipe` (`setup/download_models.sh`). Dữ liệu tay cache trong `.reel-cache/hand_*.npy`.
- `question` có nhãn "CÂU HỎI #n" (đổi chữ bằng `label: "HỎI NHANH"`), giống video anh Kiên.
- `logos` có `style: burst` (bung ra từ `origin` = [x, y] tỉ lệ khung) bên cạnh kiểu mặc định rơi nảy; `anim: burst` dùng được cho mọi beat.
- Bản xem thử các hiệu ứng trong studio (Tạo video → Tuỳ chọn thêm → Hiệu ứng người nói): `python3 tools/reel_fx_previews.py [footage] [--only ...] [--force]` → `studio/media/fx/`.
