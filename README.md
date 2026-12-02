# Edit-video — Video Agent cho Claude

Bộ công cụ để Claude (Claude Code hoặc Claude app có quyền chạy lệnh) dựng video từ đầu đến cuối:
**kịch bản → giọng đọc AI → hoạt hình (Manim / Remotion) → ảnh/footage → nhạc + SFX → phụ đề → kiểm tra chất lượng → MP4**.

Hỗ trợ: video giải thích kiến thức (kiểu YouTube nền giấy + người dẫn), video giảng bài, motion graphics, video ngắn dọc, biên tập footage quay sẵn.

**Thương hiệu:** brand kit UniGroup (`brands/unigroup`) — chỉ dùng màu thương hiệu, font Montserrat, logo đúng thương hiệu con (UniTutor / UniWrite / UniConnect / UniNetwork), mascot 6 tư thế, watermark tự động.
**Âm thanh:** giọng Edge neural (online) / Piper neural (offline) / FPT.AI / ElevenLabs; nhạc nền 5 phong cách tự sinh đúng độ dài từ nhạc cụ thật; 19 SFX.
**Đồ hoạ:** Remotion explainer kit (11 composition), Manim lecture kit (7 scene), icon Lucide, 16 skill mã nguồn mở (MIT) về explainer, chart, whiteboard, motion design.

## Cài đặt
```bash
git clone https://github.com/dantienhehe/Edit-video && cd Edit-video
bash setup/install.sh          # macOS / Linux / WSL
# Windows: powershell -ExecutionPolicy Bypass -File setup/install.ps1
python -m vagent.doctor        # kiểm tra
```

## Dùng nhanh
```bash
# Dựng video mẫu (≈40 giây, 16:9)
python -m vagent.build projects/demo/project.yaml
# Bản nháp nhanh, không cần mạng
VAGENT_TTS=piper VAGENT_MANIM_Q=l python -m vagent.build projects/demo/project.yaml
# Chỉ dựng lại 1 cảnh
python -m vagent.build projects/demo/project.yaml --only s03
# Biên tập footage
python -m vagent.footage cut-silence raw.mp4 cut.mp4
python -m vagent.footage transcribe cut.mp4 cut.srt
python -m vagent.footage burn-subs cut.mp4 cut.srt final.mp4 --style box
```

Hoặc chỉ cần mở repo bằng Claude Code và nói: *"Làm video giải thích 2 phút về giá trị thời gian của tiền, giọng nữ, 16:9"* — Claude đọc `CLAUDE.md` và các skill trong `.claude/skills/`.

## Cấu trúc
```
CLAUDE.md                 # "bộ não" của agent: quy trình, chọn công cụ, quy tắc kỹ thuật
.claude/skills/           # make-explainer, edit-lecture-footage, make-short-vertical
vagent/                   # pipeline Python
  build.py                #   project.yaml → video hoàn chỉnh
  tts.py                  #   giọng đọc: edge / openai / elevenlabs / gtts / espeak / file ghi âm
  renderers.py            #   cảnh: manim, remotion, image (Ken Burns), video, color
  audio.py                #   ghép giọng, duck nhạc, SFX, chuẩn hoá −16 LUFS
  captions.py             #   phụ đề Whisper / canh theo chữ, .srt + .ass, burn-in
  footage.py              #   cắt lặng, trim, ghép, lọc ồn, dọc hoá, PiP, logo
  qc.py, doctor.py        #   kiểm tra chất lượng, kiểm tra cài đặt
templates/
  manim/lecture_kit.py    # TitleCard, Bullets, Formula, Process, BarChart_, Compare, Quote
  remotion/               # KineticTitle, StatReveal, LowerThird (React)
  projects/*.yaml         # mẫu: bài giảng 16:9, short 9:16, footage quay sẵn
brands/                   # brand kit: màu, font, logo, mascot, phát âm (xem brands/README.md)
assets/                   # font Be Vietnam Pro, 19 SFX, 5 nhạc nền mẫu (tự tạo, dùng tự do)
models/                   # (không commit) giọng Piper + ASR tiếng Việt — setup/download_models.sh
references/resources.md   # thư viện GitHub, kho stock/nhạc/SFX miễn phí, nguyên tắc dựng
projects/demo/            # dự án mẫu
```

## Plugin Claude nên bật
Remotion · animation-studio · Video Cleanup · watch-video (trong thư mục plugin của Claude).
