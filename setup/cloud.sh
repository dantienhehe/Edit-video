#!/usr/bin/env bash
# Bootstrap a fresh Claude cloud session (or any Ubuntu box) for the Video Studio.
# Idempotent: safe to run at the start of every session; skips what is already there.
#   bash setup/cloud.sh          # full
#   bash setup/cloud.sh --check  # only report what is missing
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
SUDO=""; [ "$(id -u)" != "0" ] && SUDO="sudo"
CHECK=${1:-}
say() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }

say "System packages"
PKGS="ffmpeg sox libsox-fmt-mp3 espeak-ng libcairo2-dev libpango1.0-dev pkg-config fluidsynth fluid-soundfont-gm fontconfig texlive-latex-base texlive-latex-extra texlive-fonts-extra dvisvgm"
MISSING=""
for p in $PKGS; do dpkg -s "$p" >/dev/null 2>&1 || MISSING="$MISSING $p"; done
if [ -n "$MISSING" ]; then
  echo "missing:$MISSING"
  [ "$CHECK" = "--check" ] || { $SUDO apt-get update -qq && $SUDO apt-get install -y -qq $MISSING >/dev/null; }
fi

say "Python packages"
if ! python3 -c "import manim, edge_tts, piper, sherpa_onnx, midiutil, yaml, soundfile, cv2, onnxruntime, mediapipe" 2>/dev/null; then
  [ "$CHECK" = "--check" ] && echo "python deps missing" || pip install -q --break-system-packages -r requirements.txt 2>&1 | grep -v -E "WARNING|dependency resolver|which is incompatible|requires" || true
fi

say "Fonts (brand + Be Vietnam Pro)"
FD="$HOME/.local/share/fonts"; mkdir -p "$FD"
n=0; for f in assets/fonts/*.ttf brands/*/fonts/*.ttf; do [ -f "$FD/$(basename "$f")" ] || { cp "$f" "$FD/"; n=$((n+1)); }; done
[ $n -gt 0 ] && fc-cache -f >/dev/null && echo "installed $n font files"

say "Remotion"
if [ ! -d templates/remotion/node_modules ]; then
  [ "$CHECK" = "--check" ] && echo "node_modules missing" || (cd templates/remotion && npm install --silent >/dev/null 2>&1)
fi
if [ -z "${REMOTION_BROWSER:-}" ]; then
  C=$(ls /opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell 2>/dev/null | head -1)
  if [ -n "$C" ]; then echo "export REMOTION_BROWSER=$C" > .studio_env; echo "browser: $C";
  else (cd templates/remotion && npx remotion browser ensure >/dev/null 2>&1) && echo "browser: remotion managed"; fi
fi

say "Offline models (Piper voice, Vietnamese ASR)"
[ -d models/piper-vi-vais1000 ] && [ -d models/asr-vi-zipformer ] && [ -f models/u2net_human_seg.onnx ] && [ -f models/face_yunet.onnx ] && [ -f models/hand_landmarker.task ] || { [ "$CHECK" = "--check" ] && echo "models missing" || bash setup/download_models.sh >/dev/null; }

say "Network (premium voices / AI visuals need these domains allowed in claude.ai Settings > Capabilities)"
for h in generativelanguage.googleapis.com api.elevenlabs.io api.higgsfield.ai speech.platform.bing.com; do
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 6 "https://$h/" 2>/dev/null)
  [ "$code" = "000" ] && echo "  blocked  $h" || echo "  ok       $h ($code)"
done

say "Keys (.env or environment)"
[ -f .env ] && set -a && . ./.env && set +a
for k in GEMINI_API_KEY ELEVENLABS_API_KEY HF_API_KEY; do [ -n "${!k:-}" ] && echo "  set      $k" || echo "  missing  $k"; done

python3 -m vagent.doctor 2>/dev/null | tail -1
say "Studio ready. Start with: python3 -m vagent.new <brand>/<recipe> \"<tên video>\""
