"""Nghe thử giọng Gemini (thư viện giọng Việt bản ngữ). python3 tools/voice_audition.py [out_dir]"""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
for l in open(Path(__file__).resolve().parents[1] / ".env"):
    if l.startswith("GEMINI_API_KEY="): os.environ["GEMINI_API_KEY"] = l.split("=", 1)[1].strip()
from vagent import tts
out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/voice2"); out.mkdir(parents=True, exist_ok=True)
TEXT = "Hãy tưởng tượng kiến thức của loài người là một bức tranh xếp hình khổng lồ. Mỗi nghiên cứu là một mảnh ghép."
SOUTH = "Giọng miền Nam, Sài Gòn. Nói chuyện tự nhiên, thoải mái như đang kể cho bạn nghe, không đọc như đọc bài, không cường điệu."
VOICES = ["vi-vn-tutor-4", "vi-vn-assistant-5", "vi-vn-advisor-5", "vi-vn-training-8",
          "vi-vn-assistant-8", "vi-vn-advisor-6", "vi-vn-tutor-5", "vi-vn-assistant-2"]
for v in VOICES:
    f = out / f"{v}.wav"
    if f.exists(): continue
    try:
        tts.ENGINES["gemini"](TEXT, f, {"gemini_model": "gemini-3.8-flash-tts", "gemini_voice": v, "style": SOUTH}); print(v, "OK")
    except Exception as e:
        print(v, "FAIL", (getattr(getattr(e, "response", None), "text", "") or str(e))[:200]); break
    time.sleep(7)
