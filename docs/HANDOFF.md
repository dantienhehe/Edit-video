# Bàn giao: đợt build "studio dùng lâu dài" (bắt đầu 04/12/2026)

Phiên tự động đọc file này, làm tiếp phần chưa xong theo thứ tự, đánh dấu [x] khi xong, commit + push sau mỗi mục.
Danh sách đã được người dùng chốt; không hỏi lại, không thêm phạm vi. Ngữ cảnh: `docs/CONTEXT.md`, `docs/REEL.md`, `docs/EDITOR.md`.

## Đã xong
- [x] `vagent.reel` (cắt theo lời, engine, đồ hoạ, phụ đề từng từ, né mặt) — `docs/REEL.md`
- [x] `docs/EDITOR.md` (sổ tay editor), `docs/CONTEXT.md`, `docs/PROJECT_INSTRUCTIONS.md`
- [x] `vagent/reel/suggest.py` + lệnh `python3 -m vagent.reel suggest <reel.yaml> [--write]`; `draft` tự chạy suggest.
  Đã thử trên `projects/reel-test-inbox` (clip 12 s). Còn có thể tinh chỉnh luật (chips cho "tư vấn và hỗ trợ…").

## Còn làm (theo thứ tự)
1. [x] **Dữ liệu Bàn dựng** (`vagent/reel/build.py`):
   - Xuất `output/<tên>.timeline.json`: W,H,fps,total; segs [{i,out0,dur,tin,tout,src,zoom,ax,ay,mirror}];
     overlays [{beat (chỉ số trong beats), kind, t0,t1, x,y (tỉ lệ khung), w,h (px), text/items/value/label, color}];
     cues [{i,t0,t1,words:[[w,t0,t1]]}]; captions {style,size,y}; music {gain}; outro {...}.
   - Bản xem trước nhẹ `output/<tên>.proxy.mp4`: footage đã cắt (trim+concat theo EDL, chưa đồ hoạ, có tiếng đã trộn),
     dọc 540x960 / ngang 960x540, bitrate tự hạ để ≤ 30 MB.
   - Áp chỉnh sửa: `edits.json` cạnh reel.yaml (hoặc khoá `edits:` trong reel.yaml):
     `beats: {"<i>": {text?, items?, value?, label?, x?, y?, scale?, t0?, t1?, hidden?}}`,
     `captions: {size?, y?, style?, cues: {"<i>": "chữ mới"}}`, `segs: {"<i>": {zoom?, dx?, dy?, mirror?, removed?}}`,
     `music: {gain?}`, `outro: {headline?, cta?}`. Đồ hoạ có x/y từ edits thì không tự né (free).
   - ✅ Xong (03/12): `load_edits`, `write_timeline`, `make_proxy` + lệnh `vagent.reel editor`; thử trên `reel-synth.yaml` (clip tổng hợp).
     Chưa chắc: `scale` không áp cho image/video (VidOv); chỉ số beats/segs lệch nếu sửa reel.yaml sau khi đã có edits.
2. [x] **Footage từ Drive**: `vagent/fetch.py` — link file/thư mục Drive → tải về `input/` (gdown hoặc
   `drive.usercontent.google.com/download?id=..&confirm=t`). Lỗi quyền → thông báo rõ "đổi chia sẻ thành Bất kỳ ai có đường liên kết".
   - ✅ Xong: `python3 -m vagent.fetch <link...> -o <thư mục>`; đã thử tải file công khai (header OK) + báo lỗi quyền cho file/thư mục riêng tư.
     Chưa chắc: tải thư mục công khai chưa thử thật (gdown 6.5 liệt kê ≤ 50 file/thư mục).
3. [x] **Giao video bằng mảnh**: `vagent/deliver.py` — cắt mp4 thành mảnh byte ≤ 30 MB (`<tên>.part01`…), manifest {name,size,parts[]}.
   Phiên Claude tải từng mảnh bằng tool `upload_asset` lên artifact studio, ghi `jobs/<id>.deliver = {name,size,mime,parts:[assetId]}`.
   Trang ghép bằng fetch("/_blob/"+id) → Blob → `downloads.save`. Bản proxy + timeline.json cũng upload asset → `jobs/<id>.editor = {proxy, timeline}`.
   - ✅ Xong: `vagent.deliver split|record|join`. Giới hạn asset thật là **20 MiB** → mảnh 19 MB (không phải 30), đuôi `.partNN.mp4`.
     Đã thử: tải 3 mảnh lên trang studio (id 804cc703…, 2fde42c1…, 13b319b5… = proxy synth-test 2,5 MB), tải về khớp sha256.
     Proxy Bàn dựng nên ≤ 19 MB → `make_proxy` hạ giới hạn xuống 19 MB.
4. [x] **Trang studio mới** (`studio/index.html`, viết lại, giữ màu/font/brand): tab Tạo video · Bàn dựng · Hàng chờ · Thư viện · Hướng dẫn.
   - Tạo video: 3 ô chính (thương hiệu, loại video mới/footage, link + nội dung + ghi chú); công thức/phong cách/khung/giọng/nâng cao gập vào
     "Tuỳ chọn thêm"; mỗi nhóm chip tối đa 2 dòng + "Xem thêm"; bỏ ô Người nhận; ghi `by` = user.id().
   - Hàng chờ: nút Tải video (ghép mảnh), Mở Bàn dựng, **Edit ngay** (mở `https://claude.ai/new?q=` + lệnh: gắn repo, đọc CLAUDE.md, "xử lý phiếu <id>"),
     Yêu cầu sửa, Dựng lại từ đầu; hiện tên người tạo/sửa (user.profiles).
   - Bàn dựng: chọn phiếu có `editor`; video proxy + canvas vẽ đồ hoạ/phụ đề theo timeline; kéo đồ hoạ đổi vị trí; sửa chữ, cỡ, thời gian, ẩn;
     sửa chữ phụ đề, cỡ/độ cao phụ đề; từng đoạn: zoom, lật gương, xoá; âm lượng nhạc; "Gợi ý như editor" (capability `sample`, gửi transcript +
     tóm tắt EDITOR.md, nhận JSON beats để chấp nhận từng cái); "Xuất video" → lưu `jobs/<id>.edits` + `status: "render"`.
   - Thư viện: video mẫu (như cũ) + **Thư viện tư liệu** (collection `library`: {kind: music|meme|sticker|image|sfx, name, tags[], asset, by, license, createdAt}),
     tải lên (assets ≤ 20 MB), lọc theo loại/nhãn, nghe/xem thử.
   - Khai báo capability trước khi publish: `{assets:{upload:"interact"}, db:{}, user:{scopes:["profile"]}, downloads:true, sample:{}}`.
     Publish bằng `publish_files` (list_files trước), slug `761a197e-26d1-459d-b542-ba1197bfeff1`. Gọi `guide` (pages) trước lần publish đầu.
   - ✅ Xong (bản 9 của artifact): 5 tab, hash `#tao #ban-dung #hang-cho #thu-vien #huong-dan`; đã thử Playwright với db giả (gửi phiếu, kéo đồ hoạ, gợi ý, xuất).
     **Khác HANDOFF:** chỉnh sửa Bàn dựng lưu ở `jobs/<id>.editorEdits` (+ `editorBy`, `editorAt`) chứ không phải `edits`, vì `edits` đang là
     lịch sử "Yêu cầu sửa" [{t,at,by}] — ghi đè sẽ mất dữ liệu. Xuất video thêm 1 dòng vào `edits` và đặt `status: "render"`.
     "Dựng lại từ đầu" đặt `status: "moi", rebuild: true`. Gợi ý được chấp nhận → `editorEdits.add_beats` (build.py đã hỗ trợ).
     Chưa chắc: tua video proxy phụ thuộc `/_blob/` hỗ trợ Range (máy thử không kiểm được); 3 asset thử ở mục 3 vẫn còn trong kho (xoá được).
5. [~] **Lịch ban đêm** (prompt đã viết, CHƯA áp): cập nhật prompt scheduled task "Marketing ngủ sớm – xử lý hàng chờ ban đêm" (list_triggers → update_trigger):
   xử lý `moi`, `sua`, `render` (render = áp `edits` rồi dựng lại, giao mảnh); footage → `vagent.reel` (draft→suggest→sheet→build);
   sau khi xong: PushNotification "Video <tên> xong"; xoá asset mảnh của phiếu `xong` > 30 ngày (delete_asset) và ghi `deliver.expired: true`.
   - ⏸ Prompt mới ở `docs/NIGHT_PROMPT.md`. Phiên tự động bị chặn sửa scheduled task (cần người dùng duyệt trong chat).
     Người dùng nhắn "cập nhật prompt lịch ban đêm theo docs/NIGHT_PROMPT.md" trong một chat là xong → đổi thành [x].
6. [x] **Thư viện có sẵn**: emoji động Fluent (MIT, GitHub microsoft/fluentui-emoji — qua api.github.com / media.githubusercontent.com),
   5 nhạc nền tự sinh (`vagent.music bed`) → upload asset + ghi `library`. Mixkit (`assets.mixkit.co`) và Pexels (`api.pexels.com`, cần key
   `PEXELS_API_KEY`) chỉ bật khi domain mở — viết code tự kiểm tra, không có thì bỏ qua.
   - ✅ Xong: `python3 -m vagent.library seed|check`; đã tải 19 emoji Fluent (15 bản động APNG + 4 bản 3D tĩnh; "Star-struck" không có) và
     5 nhạc nền 40 s lên trang, ghi `library/seed-*` (24 doc). Kho asset không nhận .mp3 → nhạc là AAC trong vỏ .mp4.
     Mixkit: domain mở nhưng chưa có danh sách id (`references/library_sources.yaml` để trống). Pexels: domain chặn + chưa có key → bỏ qua.
7. [x] Kiểm thử đầu-cuối trên `projects/reel-test-inbox` (footage ở `input/k5.mp4` không có trên GitHub — nếu thiếu thì tạo clip thử
   bằng ffmpeg + piper, hoặc bỏ qua bước cần footage), cập nhật CLAUDE.md + docs/REEL.md, commit, push.
   - ✅ Xong: `reel-synth.yaml` + edits (sửa chữ, dời chips, thêm popup, cỡ phụ đề, nhạc) → build OK (LUFS −14,9 với giọng piper), proxy 2,5 MB,
     deliver 3 mảnh ghép khớp sha1. Chưa thử với footage người thật (k5.mp4 gốc không có trên GitHub).
8. [x] (Nếu còn dư) Học thêm thiết kế từ video TikTok/YouTube (Claude in Chrome nếu có, không thì WebSearch bài phân tích) → thêm 2–3
   công thức/phong cách mới trong `recipes/`, `styles/` + mẫu `reel.yaml` cho footage người nói (vd. phỏng vấn hỏi–đáp, review khoá học, CTA 15 s).
   - ✅ Một phần: 3 mẫu `templates/reels/` (phong-van-hoi-dap, review-khoa-hoc, cta-15s) dựa trên docs/EDITOR.md, đã thử `sheet` mẫu CTA.
     CHƯA làm phần học từ video TikTok/YouTube (phiên này không có Claude in Chrome) và chưa thêm recipe/style mới — để ca sau nếu cần.
   - ✅ Ca 03/12 tối: thêm style `myth-buster` + recipe `myth-fact-45s` (Hiểu lầm vs Sự thật) và `top3-countdown-40s` (đếm ngược 3→1, hook "Ngừng làm X"),
     dựa trên bài phân tích định dạng short edu (WebSearch; vẫn không có Claude in Chrome để xem video). Đã dựng nháp `projects/test-myth-fact`
     (1080×1920, −16,4 LUFS, 0 khung đen); sửa: bỏ mascot ở cảnh CheckChain khung dọc vì đè chuỗi. Lưu ý: `--jobs 3` Remotion trên cloud bị hết RAM → dùng `--jobs 1`.
   - Mục 5: ca này thử update_trigger lần nữa → vẫn bị chặn (cần người dùng duyệt trong chat).
   - Kiểm tra trang studio (xem thử 5 tab): không lỗi console (chỉ font Google bị mạng phiên chặn). Đã thêm style + 2 recipe mới vào
     danh sách Tuỳ chọn thêm, publish bản 10 (giữ capability + database).

## Ghi chú kỹ thuật
- Môi trường cloud mới cần: `pip install --break-system-packages sherpa-onnx onnxruntime opencv-python-headless pysubs2 pyyaml soundfile midiutil`,
  `apt-get install -y fluidsynth`, `bash setup/download_models.sh` (u2net, YuNet, ASR, piper).
- Commit cuối thư: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
