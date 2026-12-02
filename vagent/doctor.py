"""Check that every tool the agent relies on is installed.  python -m vagent.doctor"""
from __future__ import annotations

import importlib
import shutil
import subprocess

from .common import FONTS

CHECKS = {
    "bins": ["ffmpeg", "ffprobe", "node", "npx", "sox", "espeak-ng", "yt-dlp", "auto-editor", "manim", "latex"],
    "py": ["manim", "moviepy", "pydub", "edge_tts", "gtts", "faster_whisper", "librosa", "pysubs2", "scenedetect", "yaml", "PIL", "cv2"],
}


def main():
    ok = True
    print("== Binaries")
    for b in CHECKS["bins"]:
        found = shutil.which(b)
        ok &= bool(found) or b in ("espeak-ng", "latex")
        print(f"  {'✔' if found else '✘'} {b}")
    print("== Python packages")
    for m in CHECKS["py"]:
        try:
            importlib.import_module(m)
            print(f"  ✔ {m}")
        except Exception:  # noqa: BLE001
            ok = False
            print(f"  ✘ {m}")
    print("== Fonts")
    fonts = sorted(p.name for p in FONTS.glob("*.ttf"))
    print(f"  {'✔' if fonts else '✘'} {len(fonts)} file(s) in assets/fonts")
    fc = subprocess.run(["fc-list"], capture_output=True, text=True).stdout if shutil.which("fc-list") else ""
    print(f"  {'✔' if 'Be Vietnam Pro' in fc else '!'} Be Vietnam Pro registered with system (needed by Manim)")
    print("\nREADY" if ok else "\nMissing items above — run setup/install.sh")


if __name__ == "__main__":
    main()
