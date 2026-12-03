# Edit footage người nói: `vagent.reel`

Dùng khi có **video quay người nói** (KOC, phỏng vấn, giảng viên, tư vấn viên, CTA) cần thành video marketing hoàn chỉnh.
Rút từ cách dựng video MNS-003 (anh Kiên): cắt theo lời, camera động, chữ sau người, thẻ câu hỏi, phụ đề tô từ khoá, SFX, outro.
Khác với bản trước: mọi thứ **tự động hoặc khai báo trong 1 file `reel.yaml`**, không viết code riêng cho từng video.

## Lệnh

```bash
python3 -m vagent.reel draft input/a.mp4 input/b.mp4 -o projects/<slug>/reel.yaml --brand unigroup --sub unitutor --title "..."
python3 -m vagent.reel transcript projects/<slug>/reel.yaml   # lời sau khi cắt → output/<tên>.edit.txt (đọc để đặt nhịp)
python3 -m vagent.reel sheet projects/<slug>/reel.yaml        # contact sheet các mốc đồ hoạ (~40 s) → duyệt bố cục
python3 -m vagent.reel build projects/<slug>/reel.yaml        # mp4 + .srt + transcript + edl.json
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
  - {at: "sửa CV", do: video, path: input/cv-record.mp4, until: "+4"}   # dọc: chia đôi khung, đẩy người xuống
  - {at: "90%", do: stat, value: "90%", label: "đạt điểm 8+"}
  - {at: "Big4#2", do: popup, text: "BIG4", color: accent}
  - {at: "tích lũy", do: punch}      # zoom giật vào mặt
  - {at: "offer", do: flash}         # loé trắng + impact
  - {at: "sau này", do: leak}        # loé sáng màu thương hiệu
  - {at: "ACCA", do: sfx, name: ding, db: -10}
captions: {style: box, keywords: [ACCA, Big4, offer], max_words: 6, y: 0.75}   # style: box | bold | none
music: {style: upbeat, gain: -21}  # curious | lofi | upbeat | calm | corporate, hoặc {path: file.mp3}
look: {grade: true, vignette: true, grain: true}
avoid_face: true
outro: {headline: "Luyện ACCA lớp nhỏ cùng UniTutor", cta: "Inbox ngay", contact: auto, dur: 3.5}
```

**Mốc thời gian:** `at`/`until` nhận lời nói (`"inbox"`, `"Big4#2"` = lần thứ 2, `"nhé+0.3"` = lệch 0,3 s), `start`, `end`, số giây,
hoặc `until: "+2.5"` (2,5 s sau `at`). Không tìm thấy lời → báo lỗi kèm gợi ý mở `*.transcript.txt`.
Chỉ đặt `y:`/`x:` khi muốn cố định vị trí; mặc định để máy tự né mặt và né nhau.

## Quy trình cho Claude
1. `draft` → đọc transcript in ra, xác định câu hỏi/đoạn hay/đoạn hỏng, viết `clips` + `beats` (mỗi 3–6 s một nhịp đồ hoạ, đừng dày hơn).
2. `transcript` → soát `*.edit.txt`: lời nhầm thì thêm `fix:` (lỗi chung → `asr_fix.yaml`), đoạn cắt sai thì chỉnh `from/to` hoặc `raw`.
3. `sheet` → xem: chữ không che mặt, không tràn, không chồng; sửa beats.
4. `build` → xem 3–4 khung từ mp4 + đọc dòng DONE (LUFS ≈ −16).
5. Giao theo quy trình studio (đóng gói, Drive, Sổ dự án). Giữ `reel.yaml` trong `source/` để sửa sau: sửa beat rồi `build` lại.
