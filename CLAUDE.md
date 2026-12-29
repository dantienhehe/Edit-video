# Video Agent — hướng dẫn cho Claude

> Chat mới: đọc thêm `docs/CONTEXT.md` (quyết định, sở thích, link hệ thống đã chốt). Edit hay như editor: `docs/EDITOR.md`.

Repo này biến Claude thành một **agent dựng video**: video giải thích kiến thức, video giảng bài, motion graphics, hoạt hình, và chỉnh sửa footage có sẵn. Ngôn ngữ mặc định: **tiếng Việt**.

## ⚠️ Thương hiệu (bắt buộc)
- Video cho **UniGroup / UniTutor / UniWrite / UniConnect / UniNetwork** luôn có `brand: unigroup` trong `project.yaml`. Chỉ dùng màu trong `brands/unigroup/brand.yaml` (Fire Brick #B7192F, Neon Pink #F60354, Yellow #FF9101, Blue #316DD3, các tint và trắng). Không tự thêm mã màu khác. Build cảnh báo nếu có.
- Nhắc đến thương hiệu nào → dùng logo thương hiệu đó (`sub_brand`, hoặc để pipeline tự nhận diện từ tiêu đề/lời dẫn). Logo tự gắn góc phải trên, `EndCard` hiện logo lớn và thông tin liên hệ (`contact: auto`).
- Font thương hiệu: Montserrat. Mascot (cô bé tóc cam) dùng cho mở đầu, câu hỏi, khen ngợi, CTA: tư thế `thinking`, `point`, `thumbs_up`, `cheer`, `student`, `happy`.
- Nền mặc định theo brand guideline: **trắng + lưới phối cảnh** (`bgStyle: grid`), hạt trang trí màu thương hiệu ở hai mép (`decor`). Nền giấy ấm: `theme: {bgStyle: paper, bg: "#FFEFDA"}` trong project.yaml.
- Mascot "giảng bài": thêm `presenter: <tư thế>` (hoặc `mascot:`) vào props, pipeline truyền độ lớn giọng từng frame (`voiceEnv`) để mascot nhún/nói theo lời dẫn.
- Chuyển cảnh: `transition: wipe` ở đầu project.yaml → dải màu thương hiệu quét qua giữa các cảnh Remotion + tiếng `swoosh_fast` tự động.
- **Lớp điện ảnh** (`templates/remotion/src/cinema.tsx`, mọi composition dùng Paper + KineticTitle), đặt ở đầu project.yaml hoặc từng cảnh:
  `transition:` wipe · fade · flash · iris · zoom · slide · whip · glitch (SFX tự chọn theo kiểu) ·
  `camera:` push_in · pull_out · pan_left · pan_right · tilt_up · drift · handheld · punch ·
  `typo:` pop · typewriter · rise · slam · blur · stagger · scramble · bounce · arc · anticipate ·
  `look:` film | letterbox, grain, vignette, light_leak (viền/hạt/loé đều màu brand).
  Hiệu ứng ngoài danh sách → khối HyperFrames (skill `hyperframes-registry`, render riêng rồi ghép `type: video`).
- Lưu ý: áo mascot in logo UniTutor — với video UniWrite/khác, nhắc người dùng nếu cần mascot áo riêng.
- Brand kit mới: tạo `brands/<key>/` theo `brands/README.md`.

## Quy trình chuẩn (luôn theo thứ tự)

1. **Brief** — hỏi tối đa 3 điều nếu thiếu: mục tiêu & người xem, độ dài, tỉ lệ khung hình (16:9 / 9:16 / 1:1 / 4:5), giọng đọc (AI hay file ghi âm), có footage/ảnh/logo sẵn không.
2. **Kịch bản** — viết lời dẫn theo từng cảnh. Tốc độ đọc tiếng Việt ≈ 2,5–3 từ/giây → 1 phút ≈ 150–170 từ. Mỗi cảnh 1 ý, 5–15 giây.
3. **Storyboard = `project.yaml`** — mỗi cảnh chọn `type` (bảng dưới). Copy từ `projects/demo/project.yaml` hoặc `templates/projects/*.yaml`.
4. **Nháp nhanh** — `VAGENT_TTS=piper VAGENT_MANIM_Q=l python -m vagent.build <project.yaml>` → xem `output/*_contact.jpg` + vài frame (`python -m vagent.qc`). Sửa bố cục trước khi render thật.
4b. **Bản xem trước 720p (mặc định cho phiếu studio)** — `python3 -m vagent.preview make <project.yaml|reel.yaml>` → `output/preview/` (preview.mp4 ≤ 19 MB, board.json, sprite.jpg) → tải lên trang, phiếu `status: "xem"`. Người duyệt xem, ghim góp ý theo mốc giây; Claude **không** tự soi khung hình bản xem trước. Góp ý → `vagent.preview notes` (gom theo cảnh) → `--only` đúng cảnh. Video **đã dựng xong** muốn quay lại bước duyệt: `python3 -m vagent.preview from-video <video.mp4> [--spec reel.yaml]` (chỉ nén 720p + chia cảnh, không render lại) → phiếu `preview.fromVideo: true`; duyệt không góp ý thì giữ nguyên bản cũ, không render.
5. **Render thật** — `python -m vagent.build <project.yaml> [--quality 720p|1080p|4k]` (hoặc `vagent.preview final … --quality`), **một lần**, sau khi đã duyệt. Sửa 1 cảnh: `--only s03` (các cảnh khác dùng lại). Giọng/phụ đề dùng chung cache giữa các mức nên bản cuối khớp từng giây với bản xem trước.
6. **QC (trợ lý soi lỗi)** — build tự chạy `vagent.qc audit` → `<tên>_qc.md` (kỹ thuật, khung đen/đứng hình, im lặng, LUFS/đỉnh; video reel thêm: đồ hoạ tràn khung, đè nhau, che mặt, đọc không kịp, đè phụ đề; có `style` → so nhịp/độ sáng với hồ sơ phong cách). Còn [lỗi] → sửa rồi dựng lại. Sau đó gọi agent `critic` soi bằng mắt (contact sheet + khung ở các mốc audit báo). Tối đa 2 vòng sửa trước khi giao.
7. **Giao** — file `output/<tên>.mp4` + `.srt`. Bản dọc cho TikTok: đổi `format: vertical` và render lại (không crop bản ngang).

## Chọn công cụ theo dạng video

| Cần | Dùng | `type` trong yaml |
|---|---|---|
| Tiêu đề, gạch đầu dòng, công thức, sơ đồ quy trình, biểu đồ cột, so sánh, trích dẫn | Manim lecture kit | `manim` + `scene: TitleCard/Bullets/Formula/Process/BarChart_/Compare/Quote` |
| **Video thuần hình ảnh kiểu Visual Math** (không người: bảng khả năng → phân phối, vòng/chu trình + cột nhiệt, phương trình chữ nhiều màu, lượng × giá trị, chương, tổng kết) | Manim visual kit, recipe `visual-math`, style `visual-math` | `manim` + `file: templates/manim/visual_math.py` + `scene: VMHook/VMChapter/VMEquation/VMGridToBars/VMBarsMorph/VMLoopHeat/VMCompare/VMRecap` |
| Toán/khoa học động phức tạp (đồ thị hàm, hình học, biến đổi) | Viết Manim scene riêng | `manim` + `file: my_scene.py` + `scene: TênClass` |
| **B-roll kiểu video giải thích nền giấy** (sticker tiêu đề, biểu đồ động, mũi tên vẽ tay, mascot nói, trích dẫn) | Remotion explainer kit | `remotion` + `composition: SectionCard / MascotSay / Bars / Donut / Lines / TermEquation / QuoteCard / IconCards / StatChips / ImageCallout / EndCard` (props mẫu: `templates/remotion/src/Root.tsx`) |
| **Giải thích học thuật / cấu trúc văn bản** (6 phần → 3 câu hỏi, nhãn + câu ví dụ có highlight, phát hiện → hàm ý, checklist) | Remotion academic kit | `remotion` + `composition: SixToThree / AbstractPart / FindingsMap / CheckChain` (mẫu: `projects/abstract-uniwrite/project.yaml`) |
| **Mascot Uni diễn hoạt** (chạy, nhảy, khóc, choáng; tự diễn ẩn dụ, nhép miệng theo giọng) | Remotion + `vagent/uni`, recipe `uni-giai-dap-40s`, xem `docs/UNI.md` | `remotion` + `composition: UniScene` |
| Chữ động kiểu kinetic typography, số liệu đếm, lower-third | Remotion | `remotion` + `composition: KineticTitle/StatReveal/LowerThird` |
| Video giải thích dài kiểu YouTube (người dẫn + đồ hoạ) | skill `paper-explainer` | xen kẽ `video` (A-roll) và `remotion` (B-roll) |
| Motion graphics mới / phức tạp (React) | Remotion + skill `remotion:*` | thêm composition vào `templates/remotion/src/` |
| Ảnh minh hoạ có chuyển động Ken Burns | ffmpeg zoompan | `image` + `motion: zoom_in/zoom_out/pan_left/pan_right/none` |
| Footage có sẵn (quay giảng, screen record) | ffmpeg | `video` + `start`, `end`, `keep_audio: true` |
| **Footage người nói → video marketing** (KOC, phỏng vấn, CTA, quay dọc): cắt theo lời, bỏ câu nói lại, đồ hoạ neo theo lời, chữ sau người, phụ đề từng từ | `python3 -m vagent.reel` — xem `docs/REEL.md` | file riêng `reel.yaml` |
| Phim hoạt hình vẽ tay + nhạc tổng hợp | plugin `animation-studio` | (dự án riêng, ghép vào bằng `type: video`) |
| Làm sạch âm thanh, logo, lower third cho video quay người nói | plugin `video-cleanup` hoặc `python -m vagent.footage` | — |
| Xem/hiểu một video tham khảo (URL hoặc file) | skill `watch` / `watch-video` | — |
| **Học phong cách từ 2–3 video mẫu** (phân tích ngược từng cú máy → hồ sơ phong cách + ảnh mẫu → demo 10–15 s trước) | `python3 -m vagent.stylepack` + skill `style-learn`, từ vựng `docs/SHOTS.md` | `style: <key>` |
| Quảng cáo dọc kiểu hook số liệu | skill `vstep-ads-video-edit` | — |
| **Video dạy kiến thức có cơ sở học tập**: giải bài mẫu nghĩ thành lời (`worked-example`), lời giải sai → sửa (`erroneous-example`), 3 câu hỏi ôn (`retrieval-quiz`) | recipe tương ứng + 12 skill `edu-*` (CC BY-SA 4.0) · luật dựng `docs/EDU_VIDEO.md` (10 nguyên tắc Mayer, checklist 8 mục) | theo recipe |

## Footage người nói → video marketing (`python3 -m vagent.reel ...`)
`draft` (tạo reel.yaml + in lời, tự gợi ý beats) · `suggest` · `transcript` (lời sau cắt) · `sheet` (contact sheet mốc đồ hoạ) · `build` (+ timeline.json, proxy.mp4 cho Bàn dựng) · `editor` (chỉ dữ liệu Bàn dựng). Chỉnh sửa tay từ Bàn dựng: `edits.json` cạnh reel.yaml. Chi tiết: `docs/REEL.md`.
- Đồ hoạ khai báo trong `beats:` với `at: "<lời nói>"` → không lệch khi cắt lại. Loại: hook, lower_third, question, behind (chữ sau người),
  popup, chips, checks, logos, image/video (chia đôi khung), stat, timer (đồng hồ đếm giờ), comment_cta ("Comment “X”"), board (bảng danh sách dày),
  punch, flash, leak, sfx. Mỗi beat chọn chuyển động `anim:` pop · bounce · slam · arc_l · arc_r · slide_* · drop · zoom_in (12 nguyên lý chuyển động: `docs/EDITOR.md` §8).
- ASR nghe nhầm tên riêng → thêm vào `vagent/reel/asr_fix.yaml` (chung) hoặc `asr_fix:` trong brand.yaml, không sửa tay từng video.
- Footage quay camera trước bị lật gương (chữ ngược) → `mirror: true`.
- Cần `models/` (u2net + YuNet + ASR): `bash setup/download_models.sh`.
- **Mọi video giao xong đều phải mở được Bàn dựng** (kể cả video giải thích, hoạt hình, video dựng tay): video không dựng bằng `vagent.reel` →
  `python3 -m vagent.reel wrap <video.mp4> -o projects/wrap-<mã>/reel.yaml --sub <brand con> --title "<tên>"` (chia cảnh + chia theo câu, giữ tiếng gốc,
  không thêm phụ đề/logo/nhạc) → `python3 -m vagent.reel editor <reel.yaml>` → upload `proxy.mp4` + `timeline.json` (asset) → ghi
  `jobs/<id>.editor = {kind: "wrap"|"reel", proxy, timeline, spec: "<đường dẫn reel.yaml trong repo>", src: {drive: <id file Drive>, name}}` và commit reel.yaml.
- Footage từ link Drive: `python3 -m vagent.fetch <link file/thư mục> -o projects/<slug>/input` (link phải để "Bất kỳ ai có đường liên kết").

## Chỉnh sửa footage có sẵn (`python -m vagent.footage ...`)
`cut-silence` (cắt khoảng lặng) · `trim` · `concat` · `clean-audio` (khử ồn + loudnorm) · `transcribe` (Whisper → .srt) · `burn-subs` · `scenes` (dò điểm cắt) · `vertical` (16:9 → 9:16 nền mờ) · `pip` (webcam góc màn hình) · `logo`.

Bài giảng quay sẵn thường theo thứ tự: `clean-audio` → `cut-silence` → `transcribe` → sửa .srt → `burn-subs` → `logo`.

## Quy tắc kỹ thuật (đừng phá)
- Chất lượng (`vagent.common.QUALITY`): `preview` 720p crf 26 · `720p` crf 20 · `1080p` crf 18 (mặc định, khung gốc) · `4k` crf 18. Cảnh mỗi mức ở thư mục riêng (`build/`, `build-preview/`, `build-4k/`…); file ra thêm hậu tố `_preview`, `_720p`, `_4k`. Remotion giữ bố cục 1080p và đổi độ phân giải bằng `--scale`; reel co đồ hoạ theo cạnh ngắn.
- Mọi cảnh: cùng kích thước, **30 fps**, libx264 `-crf 18 -preset veryfast` (theo mức chất lượng), yuv420p → ghép bằng concat `-c copy`. Hàm `normalize_video` lo việc này.
- Thời lượng cảnh = độ dài giọng đọc + `lead` 0,35s + `tail` 0,6s, làm tròn theo frame. Visual phải dựng **theo** thời lượng đó (Manim đọc `VAGENT_DURATION`, Remotion nhận `durationInFrames`).
- Ghi file tạm có đuôi `.tmp.mp4`, đổi tên khi ffmpeg thoát 0.
- Âm thanh: nhạc nền tự duck dưới giọng (sidechain), tổng −16 LUFS, peak −1,5 dBTP. YouTube/Facebook đều ổn ở mức này.
- Font: theo brand kit (UniGroup = **Montserrat**); không có brand → **Be Vietnam Pro**. Không dùng font không có dấu tiếng Việt.
- Phụ đề: tối đa 8 từ/dòng, không để 1–2 chữ mồ côi; style `brand` (mặc định khi có brand), `box`, `tiktok` (video dọc), `clean`. Đồ hoạ chừa ~12% đáy khung cho phụ đề.
- Chỉ dùng tài nguyên có giấy phép rõ ràng (xem `references/resources.md`). Không dùng nhạc/nhân vật có bản quyền.

## Môi trường
- Cài đặt trên máy: `bash setup/install.sh` (macOS/Linux) hoặc `setup/install.ps1` (Windows). Kiểm tra: `python -m vagent.doctor`.
- Giọng đọc khuyên dùng: `gemini` (Gemini Flash TTS, có chỉnh phong cách, ~350đ/phút; `VAGENT_GEMINI_TTS_MODEL` chọn model) hoặc `chirp` (Google Chirp 3 HD `vi-VN-Chirp3-HD-*`, ~1 triệu ký tự/tháng miễn phí; key `GOOGLE_TTS_API_KEY` hoặc `GEMINI_API_KEY`). Cần cho phép domain `generativelanguage.googleapis.com` / `texttospeech.googleapis.com`.
- Giọng đọc: `edge` (Edge HoaiMy/NamMinh, miễn phí, cần internet). Không có mạng thì tự lùi về `piper` (giọng neural tiếng Việt chạy offline), rồi `gtts`, rồi `espeak`. Giọng cao cấp: `fpt` (FPT.AI), `eleven` (ElevenLabs, clone được giọng giảng viên), `openai`. Key đặt trong `.env` (build tự đọc). Môi trường cloud chặn các API giọng đọc → chỉ có piper; trên máy người dùng mới gọi được Edge/ElevenLabs/FPT. Tên thương hiệu được đọc theo `pronunciations` trong brand kit.
- Phụ đề: ASR tiếng Việt offline (sherpa-onnx) căn thời gian **từng từ** cho lời dẫn gốc. Không có model thì dùng Whisper; không có cả hai thì chia theo độ dài chữ. Tải model bằng `bash setup/download_models.sh`.
- Nhạc nền: `music: {style: curious|lofi|upbeat|calm|corporate, gain: -24}` tự sinh đúng độ dài video từ nhạc cụ thật (FluidSynth + soundfont GM), được dùng thương mại. Cũng có thể dùng `music: {path: file.mp3}`.
- SFX (`assets/sfx`): pop, pop_high, ding, sparkle, success, error, tick, click, clap, impact, taiko, orchestra_hit, riser, question, notification, page_turn, whoosh, swoosh_fast, whoosh_low. Tạo lại bằng `python -m vagent.music sfx assets/sfx`.
- Skill ngoài (MIT) ở `.claude/skills/ext-*`, xem `.claude/skills/EXTERNAL_SKILLS.md`. Khi mâu thuẫn, CLAUDE.md và brand kit được ưu tiên.
- Xem video tham khảo trên YouTube: môi trường cloud không vào được YouTube, nên dùng Claude in Chrome (tua bằng JS `video.currentTime`, chụp khung hình) hoặc nhờ người dùng tải file lên.
- Remotion cần Chrome headless: tự tải lần đầu, hoặc đặt `REMOTION_BROWSER=/đường/dẫn/chrome`.

## Studio "Marketing ngủ sớm" (trang web cho nhân sự) & hàng chờ
- Trang: https://claude.ai/artifact/FargD7S8XKNENED1cmt3EY (mã nguồn `studio/`; slug `761a197e-26d1-459d-b542-ba1197bfeff1`). 5 tab: Tạo video (thương hiệu, loại, link/nội dung; tuỳ chọn gập) · Bàn dựng · Hàng chờ (Tải video, Mở Bàn dựng, Edit ngay, Yêu cầu sửa, Dựng lại) · Thư viện (video mẫu + tư liệu `library`, `python3 -m vagent.library seed`) · Hướng dẫn. Capability: assets(upload interact), db, user(profile), downloads, sample.
- Phiếu nằm trong database của artifact, collection `jobs`: `title, content, link, files[{id,name}], brand, recipe, style, format, dur, voice, mode (new|footage), foot[], note, who, prompt` + do Claude ghi: `status (moi|dang|sua|xong|can), progress (1 dòng), pct (0–100), output (link https), reply (1 câu), chat (link phiên dựng nếu có), project (thư mục projects/<slug>), projectFile (id project.yaml trên Drive, để sửa ở phiên khác)`; do trang ghi: `priority (true = Dựng ngay), edits[{t,at,by}]` (yêu cầu sửa), `editorEdits` (chỉnh sửa Bàn dựng → chép thành `edits.json` cạnh reel.yaml), `rebuild` (dựng lại từ đầu); Claude ghi thêm `deliver {name,size,mime,sha1,parts[]}`, `editor {proxy,timeline}` (id asset). Trạng thái thêm `xem` = đã giao bản xem trước 720p, chờ duyệt (`preview {video, board, sprite, dur, quality, at, v}` = id asset); `duyet` = người duyệt bấm "Duyệt, xuất bản cuối" (`quality` 720p|1080p|4k, `approvedBy`, `approvedAt`) → render bản cuối một lần; góp ý từ bản xem trước nằm trong `edits[]` với `ts` (giây), `scene` (id cảnh), `src: "preview"`. Chỉ phiếu có `previewFirst: true` mới qua bản xem trước; phiếu cũ/không có trường này xuất thẳng như trước. Đổi mặc định ô tick: `id="pvFirst"` trong `studio/index.html`; đổi thông số các mức: `QUALITY` trong `vagent/common.py` (một chỗ duy nhất). `render` = Bàn dựng bấm Xuất video; `demo` = đã giao demo 10–15 s, chờ duyệt (phiếu có `demo: true`; trang ghi `demoOk: true` + `status: moi` khi duyệt → dựng cả video). `ref` có thể là nhiều link (mỗi dòng một link) → `vagent.stylepack`.
- Phiếu có `local: true` (link là thư mục trên máy người dùng, bấm "Edit ngay" lưu phiếu, chép lệnh và hiện hướng dẫn: app Claude → Project "Edit video" → chat mới → + Thêm thư mục → dán lệnh; trang artifact không mở được link claude://): đọc footage qua công cụ `mcp__remote-devices__` (stage vào workspace), dựng trên cloud, ghi video xong vào thư mục con `da-dung` trên máy + giao trong trang; ca đêm trên cloud **bỏ qua** các phiếu này.
- Lệnh trong chat: "xử lý hàng chờ studio" (mọi phiếu `moi` + `sua`, `priority` trước, rồi cũ trước) · "xử lý phiếu <id>" (một phiếu) · "sửa phiếu <id>" (áp yêu cầu mới nhất trong `edits`).
- Xử lý: `db_get`/`db_query` slug trên → `status: "dang"`, `progress`, `pct` → dựng theo `prompt` (studio-intake / footage auto), cập nhật `progress`/`pct` ở các mốc: kịch bản 20 · giọng 40 · render 60–90 · QC/tải Drive 95 → `status: "xong"`, `pct: 100`, `output` (link Drive), `reply`, `project`. Thiếu thông tin → `status: "can"` + `reply` hỏi lại. File tải lên đọc bằng `read_asset`.
- Phiếu có `adv` (transition/camera/typo/look/hf; mỗi trường có thể là danh sách nhiều kiểu → dùng xen kẽ giữa các cảnh, không lặp một kiểu cả video) → đặt vào project.yaml; `adv.hf` = tên khối HyperFrames cần dùng. Phiếu có `ref` → skill `style-learn` (xem video mẫu, áp phong cách); `learn: true` → lưu style mới (`styles/<key>.yaml` + db `styles/<key>` để trang hiện ★ + Drive "Marketing ngủ sớm/Phong cách").
- Phiếu `sua`: mở lại `projects/<project>/`, sửa đúng cảnh được nêu, `vagent.build --only <cảnh>` (cache giữ cảnh khác), tải bản mới lên Drive (tên thêm `v2`, `v3`…), cập nhật `output` + `reply` ghi rõ đã sửa gì. Lịch ban đêm làm việc trên máy mới, nên nếu không còn thư mục dự án thì dựng lại từ `prompt` + toàn bộ `edits`.
- **Giao video (mặc định): link chat** — SendUserFile file mp4 trong phiên dựng, ghi `jobs/<id>.chat` = link phiên (`Claude-Session: …`); trang hiện nút "Mở chat lấy video". Bàn dựng đang **tạm ẩn** (`SHOW_BD=false` trong `studio/index.html`, code giữ nguyên) nên không cần upload proxy/timeline.
- (Cách cũ, giữ để dùng khi cần) Giao video trong trang: `python3 -m vagent.deliver split output/<tên>.mp4` → mảnh ≤ 19 MB (`.partNN.mp4`) → Artifact publish `asset: true`, `file_paths` (đúng thứ tự) lên trang studio → `python3 -m vagent.deliver record <manifest> <id...>` → ghi `jobs/<id>.deliver`. Bàn dựng: upload `proxy.mp4` + `timeline.json` (asset, timeline gửi riêng một lần gọi) → `jobs/<id>.editor = {proxy, timeline}` (id asset).
- Giao video: Google Drive "Marketing ngủ sớm/Đã dựng" (id `1PckOHuwDbQSdSStoQLyNWzYQmRM3HCH7`), `output` = link Drive.
- Lịch tự động: mỗi giờ từ 1h–7h sáng (giờ VN+1, Asia/Shanghai) một phiên cloud xử lý các phiếu `moi`.
- Công thức → `recipes/`, phong cách → `styles/`, video quay sẵn → `python3 -m vagent.footage auto <file> --brand <brand> [--vertical]` (bài giảng dài) hoặc `python3 -m vagent.reel` (footage người nói → video marketing, xem `docs/REEL.md`).

## Lưu trữ dự án & Sổ dự án (bắt buộc mỗi lần giao)
Mục tiêu: sửa video sau này chỉ cần mã dự án, không đọc lại chat, không dựng lại từ đầu.
1. **Mã dự án** `MNS-xxx`: lấy `meta/counter.lastCode + 1` trong database studio (slug `761a197e-…`), ghi lại counter.
2. **Đóng gói**: `python3 -m vagent.archive pack projects/<slug>/project.yaml --version N --code MNS-xxx` → `dist/` gồm `xuat-ban/` (mp4 vừa giới hạn tải, .srt, contact sheet), `source/` (project.yaml, script.txt, `build-cache.tar.gz.partNN` = cảnh đã render + giọng đã đọc), `README.md` (bảng cảnh + cách sửa), `project.json`.
3. **Drive**: `Marketing ngủ sớm/Dự án/<MNS-xxx - Tên>/` (thư mục Dự án id `17DHbDZEPGQQP8KGoxgSIaiuMhJrsf4AJ`) với 2 thư mục con `xuat-ban`, `source`; README.md + project.json ở gốc. Connector Drive nhận tối đa ~7,5 MB/file (archive đã nén/chia sẵn). Bản sửa: thêm file `v2`, `v3`… vào cùng thư mục, không tạo thư mục mới.
4. **Database** `projects/<MNS-xxx>`: title, brand, status (moi|dang|dang_giao|xong|can_sua|huy), version, format, duration_s, style, slug, job, scenes [{id,c,t}], drive {folder, xuatBan, source, projectYaml, readme, projectJson, video, srt, cacheParts[]}, feedback[], createdAt, updatedAt. Đây là "backend": đọc 1 document là đủ ngữ cảnh để sửa.
5. **Sổ dự án** (Sheet https://claude.ai/artifact/UKV5gkmtogrQ6AUFjQqXQy, node `baa84923-4657`, qua Claude Docs `topic.sheets`): sheet "Dự án" 1 dòng/dự án (cập nhật trạng thái, phiên bản, link), sheet "Nhật ký" 1 dòng/sự kiện (dựng, feedback, sửa, giao, huỷ).
6. **Sửa dự án** ("sửa dự án MNS-xxx: …"): `db_get projects/MNS-xxx` → tải `source/project.yaml` + các phần cache từ Drive → `vagent.archive restore` → sửa đúng cảnh → `vagent.build --only <cảnh>` → pack `--version N+1` → tải bản mới vào cùng thư mục → cập nhật database + Sổ dự án.

## Lệnh nhanh (mới)
- `python3 -m vagent.new --list` · `python3 -m vagent.new <recipe> "<tiêu đề>" --brand unigroup/uniwrite` → tạo `projects/<slug>/` có khung kịch bản.
- `python3 -m vagent.longform video.yaml` → video dài chia chương, một nhạc nền liền mạch, `chapters.txt` cho YouTube.
- `python3 -m vagent.build ... --jobs 3` render song song; cache TTS/phụ đề/cảnh → sửa 1 cảnh chỉ dựng lại cảnh đó (~40s).
- Đội agent: `.claude/agents/` (researcher, fact-checker, scriptwriter, director, critic, chapter-builder); điểm vào: skill `studio-intake`.
- Cloud mới: `bash setup/cloud.sh` (cài đủ, kiểm tra mạng/key giọng đọc).
