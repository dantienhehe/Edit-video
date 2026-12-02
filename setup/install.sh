#!/usr/bin/env bash
# Cài toàn bộ công cụ cho Video Agent (macOS / Ubuntu / Debian / WSL).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> System packages"
if [[ "$OSTYPE" == darwin* ]]; then
  command -v brew >/dev/null || { echo "Cần Homebrew: https://brew.sh"; exit 1; }
  brew install ffmpeg sox espeak-ng pango cairo pkg-config node python@3.12 yt-dlp fluid-synth
  mkdir -p models && [ -f models/FluidR3_GM.sf2 ] || echo '!! Tải soundfont FluidR3_GM.sf2 (General MIDI, miễn phí) và đặt vào models/ để tạo nhạc nền'
  brew install --cask mactex-no-gui || echo "(Bỏ qua LaTeX — chỉ cần cho cảnh công thức Manim)"
  FONT_DIR="$HOME/Library/Fonts"
else
  sudo apt-get update
  sudo apt-get install -y ffmpeg sox libsox-fmt-mp3 espeak-ng libcairo2-dev libpango1.0-dev pkg-config \
    python3-pip python3-venv nodejs npm fluidsynth fluid-soundfont-gm texlive-latex-base texlive-latex-extra texlive-fonts-extra dvisvgm fontconfig
  FONT_DIR="$HOME/.local/share/fonts"
fi

echo "==> Fonts (Be Vietnam Pro)"
mkdir -p "$FONT_DIR" && cp assets/fonts/*.ttf brands/*/fonts/*.ttf "$FONT_DIR"/ && (command -v fc-cache >/dev/null && fc-cache -f >/dev/null || true)

echo "==> Python (virtualenv .venv)"
python3 -m venv .venv
. .venv/bin/activate
pip install -U pip
pip install -r requirements.txt

echo "==> Offline models (giọng Piper + ASR tiếng Việt)"
bash setup/download_models.sh

echo "==> Remotion"
(cd templates/remotion && npm install && npx remotion browser ensure)

echo "==> Check"
python -m vagent.doctor
echo "Xong. Mỗi lần làm việc: source .venv/bin/activate"
